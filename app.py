from __future__ import annotations

import json
import logging
import os
import re
import socket
import sqlite3
import statistics
import subprocess
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.environ.get("INTERNET_METER_DB", os.path.join(DATA_DIR, "internet_meter.db"))
LOG_DIR = "/var/log/internet_meeter"
LOG_PATH = os.path.join(LOG_DIR, "meeter.log")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def setup_file_logger() -> logging.Logger:
    logger = logging.getLogger("internet_meeter")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    handler: logging.Handler
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        handler = logging.FileHandler(LOG_PATH)
    except Exception:
        fallback = os.path.join(BASE_DIR, "meeter.log")
        handler = logging.FileHandler(fallback)

    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False
    return logger


LOGGER = setup_file_logger()


DEFAULT_CONFIG = {
    "probe_interval_sec": 5,
    "ping_timeout_sec": 1,
    "low_write_mode": False,
    "history_hours": 72,
    "consecutive_failures_for_down": 2,
    "consecutive_successes_for_up": 2,
    "quality_degraded_cycles": 3,
    "quality_recovered_cycles": 3,
    "quality_loss_warn_pct": 40,
    "quality_loss_window_minutes": 5,
    "alert_language": "pt",
    "timezone": "America/Sao_Paulo",
    "boot_notify_last_boot_at": "",
    "boot_notify_last_boot_id": "",
    "telegram_enabled": False,
    "telegram_boot_notify": False,
    "telegram_bot_token": "",
    "telegram_chat_id": "",
    "whatsapp_enabled": False,
    "whatsapp_boot_notify": False,
    "whatsapp_phone": "",
    "whatsapp_apikey": "",
}

DEFAULT_DESTINATIONS = [
    {"label": "Cloudflare", "target": "1.1.1.1", "enabled": 1, "max_latency_ms": 80, "max_loss_pct": 40},
    {"label": "Google DNS", "target": "8.8.8.8", "enabled": 1, "max_latency_ms": 90, "max_loss_pct": 40},
    {"label": "Quad9", "target": "9.9.9.9", "enabled": 1, "max_latency_ms": 100, "max_loss_pct": 40},
]


class Store:
    def __init__(self, path: str):
        self.path = path
        self.lock = threading.Lock()
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._connect() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS destinations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    label TEXT NOT NULL,
                    target TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    max_latency_ms INTEGER NOT NULL DEFAULT 120,
                    max_loss_pct INTEGER NOT NULL DEFAULT 40,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS measurements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    destination_id INTEGER NOT NULL,
                    success INTEGER NOT NULL,
                    rtt_ms REAL,
                    error TEXT,
                    FOREIGN KEY(destination_id) REFERENCES destinations(id)
                );

                CREATE INDEX IF NOT EXISTS idx_measurements_ts ON measurements(ts);
                CREATE INDEX IF NOT EXISTS idx_measurements_dest_ts ON measurements(destination_id, ts);

                CREATE TABLE IF NOT EXISTS outages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    duration_sec REAL
                );

                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    success INTEGER NOT NULL,
                    message TEXT NOT NULL,
                    response TEXT
                );
                """
            )

            cols = {r[1] for r in conn.execute("PRAGMA table_info(destinations)").fetchall()}
            if "max_latency_ms" not in cols:
                conn.execute("ALTER TABLE destinations ADD COLUMN max_latency_ms INTEGER NOT NULL DEFAULT 120")
            if "max_loss_pct" not in cols:
                conn.execute("ALTER TABLE destinations ADD COLUMN max_loss_pct INTEGER NOT NULL DEFAULT 40")

            existing = conn.execute("SELECT key, value FROM config").fetchall()
            if not existing:
                for key, value in DEFAULT_CONFIG.items():
                    conn.execute("INSERT INTO config(key, value) VALUES (?, ?)", (key, json.dumps(value)))

            d_count = conn.execute("SELECT COUNT(*) AS c FROM destinations").fetchone()["c"]
            if d_count == 0:
                now = utc_now_iso()
                for d in DEFAULT_DESTINATIONS:
                    conn.execute(
                        "INSERT INTO destinations(label, target, enabled, max_latency_ms, max_loss_pct, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            d["label"],
                            d["target"],
                            d["enabled"],
                            int(d.get("max_latency_ms", 120)),
                            int(d.get("max_loss_pct", 40)),
                            now,
                            now,
                        ),
                    )
            conn.commit()

    def get_config(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM config").fetchall()
            out = dict(DEFAULT_CONFIG)
            for r in rows:
                out[r["key"]] = json.loads(r["value"])
            return out

    def update_config(self, partial: dict[str, Any]) -> dict[str, Any]:
        cfg = self.get_config()
        cfg.update(partial)
        now_cfg = self._sanitize_config(cfg)
        with self._connect() as conn:
            for k, v in now_cfg.items():
                conn.execute(
                    "INSERT INTO config(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (k, json.dumps(v)),
                )
            conn.commit()
        return now_cfg

    @staticmethod
    def _sanitize_config(cfg: dict[str, Any]) -> dict[str, Any]:
        out = dict(DEFAULT_CONFIG)
        out.update(cfg)
        out["probe_interval_sec"] = max(1, int(out["probe_interval_sec"]))
        out["ping_timeout_sec"] = max(1, min(5, int(out["ping_timeout_sec"])))
        out["low_write_mode"] = bool(out.get("low_write_mode", False))
        out["history_hours"] = max(1, min(720, int(out["history_hours"])))

        if out["low_write_mode"]:
            out["probe_interval_sec"] = max(10, out["probe_interval_sec"])
            out["history_hours"] = min(out["history_hours"], 24)
        out["consecutive_failures_for_down"] = max(1, int(out["consecutive_failures_for_down"]))
        out["consecutive_successes_for_up"] = max(1, int(out["consecutive_successes_for_up"]))
        out["quality_degraded_cycles"] = max(1, int(out.get("quality_degraded_cycles", 3)))
        out["quality_recovered_cycles"] = max(1, int(out.get("quality_recovered_cycles", 3)))
        out["quality_loss_warn_pct"] = max(1, min(100, int(out.get("quality_loss_warn_pct", 40))))
        out["quality_loss_window_minutes"] = max(1, min(120, int(out.get("quality_loss_window_minutes", 5))))
        out["alert_language"] = str(out.get("alert_language", "pt")).strip().lower()
        if out["alert_language"] not in ("pt", "en"):
            out["alert_language"] = "pt"
        tz_name = str(out.get("timezone", "America/Sao_Paulo")).strip()
        try:
            ZoneInfo(tz_name)
            out["timezone"] = tz_name
        except ZoneInfoNotFoundError:
            out["timezone"] = "America/Sao_Paulo"
        out["boot_notify_last_boot_at"] = str(out.get("boot_notify_last_boot_at", "") or "").strip()
        out["boot_notify_last_boot_id"] = str(out.get("boot_notify_last_boot_id", "") or "").strip()
        out["telegram_enabled"] = bool(out["telegram_enabled"])
        out["telegram_boot_notify"] = bool(out.get("telegram_boot_notify", False))
        out["whatsapp_enabled"] = bool(out["whatsapp_enabled"])
        out["whatsapp_boot_notify"] = bool(out.get("whatsapp_boot_notify", False))
        return out

    def list_destinations(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        q = "SELECT * FROM destinations"
        params = []
        if enabled_only:
            q += " WHERE enabled = 1"
        q += " ORDER BY id"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(q, params).fetchall()]

    def add_destination(
        self,
        label: str,
        target: str,
        enabled: int = 1,
        max_latency_ms: int = 120,
        max_loss_pct: int = 40,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        max_latency = max(1, int(max_latency_ms))
        max_loss = max(1, min(100, int(max_loss_pct)))
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO destinations(label, target, enabled, max_latency_ms, max_loss_pct, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (label.strip(), target.strip(), int(bool(enabled)), max_latency, max_loss, now, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM destinations WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

    def update_destination(self, dest_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM destinations WHERE id = ?", (dest_id,)).fetchone()
            if not row:
                return None
            current = dict(row)
            new_label = payload.get("label", current["label"]).strip()
            new_target = payload.get("target", current["target"]).strip()
            new_enabled = int(bool(payload.get("enabled", current["enabled"])))
            new_max_latency = max(1, int(payload.get("max_latency_ms", current.get("max_latency_ms", 120))))
            new_max_loss = max(1, min(100, int(payload.get("max_loss_pct", current.get("max_loss_pct", 40)))))
            now = utc_now_iso()
            conn.execute(
                "UPDATE destinations SET label=?, target=?, enabled=?, max_latency_ms=?, max_loss_pct=?, updated_at=? WHERE id=?",
                (new_label, new_target, new_enabled, new_max_latency, new_max_loss, now, dest_id),
            )
            conn.commit()
            out = conn.execute("SELECT * FROM destinations WHERE id = ?", (dest_id,)).fetchone()
            return dict(out)

    def delete_destination(self, dest_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM destinations WHERE id = ?", (dest_id,))
            conn.commit()
            return cur.rowcount > 0

    def insert_measurement(self, ts: str, destination_id: int, success: int, rtt_ms: float | None, error: str | None):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO measurements(ts, destination_id, success, rtt_ms, error) VALUES (?, ?, ?, ?, ?)",
                (ts, destination_id, success, rtt_ms, error),
            )
            conn.commit()

    def open_outage(self, started_at: str) -> int:
        with self._connect() as conn:
            cur = conn.execute("INSERT INTO outages(started_at) VALUES (?)", (started_at,))
            conn.commit()
            if cur.lastrowid is None:
                raise RuntimeError("falha ao criar outage")
            return int(cur.lastrowid)

    def close_outage(self, outage_id: int, ended_at: str):
        with self._connect() as conn:
            started = conn.execute("SELECT started_at FROM outages WHERE id = ?", (outage_id,)).fetchone()
            duration = None
            if started:
                duration = (parse_iso(ended_at) - parse_iso(started["started_at"])).total_seconds()
            conn.execute(
                "UPDATE outages SET ended_at=?, duration_sec=? WHERE id=?",
                (ended_at, duration, outage_id),
            )
            conn.commit()

    def list_outages(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM outages ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def log_notification(self, channel: str, success: bool, message: str, response: str | None):
        ts = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO notifications(ts, channel, success, message, response) VALUES (?, ?, ?, ?, ?)",
                (ts, channel, int(success), message, response),
            )
            conn.commit()
        resp_txt = (response or "").replace("\n", " ")[:500]
        LOGGER.info(
            "notification channel=%s success=%s ts=%s message=%s response=%s",
            channel,
            int(success),
            ts,
            message,
            resp_txt,
        )

    def fetch_timeseries(self, minutes: int = 180) -> list[dict[str, Any]]:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=max(1, minutes))).isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT m.ts, m.destination_id, d.label, d.target, m.success, m.rtt_ms
                FROM measurements m
                JOIN destinations d ON d.id = m.destination_id
                WHERE m.ts >= ?
                ORDER BY m.ts ASC
                """,
                (cutoff,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_destination_loss_pct(self, minutes: int = 5) -> dict[int, float]:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=max(1, minutes))).isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT destination_id, COUNT(*) AS total, SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) AS ok_count
                FROM measurements
                WHERE ts >= ?
                GROUP BY destination_id
                """,
                (cutoff,),
            ).fetchall()
        out: dict[int, float] = {}
        for r in rows:
            total = int(r["total"] or 0)
            ok_count = int(r["ok_count"] or 0)
            loss = 0.0 if total <= 0 else (100.0 * (total - ok_count) / total)
            out[int(r["destination_id"])] = loss
        return out

    def compute_summary(self, minutes: int = 60) -> dict[str, Any]:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=max(1, minutes))).isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT d.id as destination_id, d.label, d.target, d.max_latency_ms, d.max_loss_pct, m.success, m.rtt_ms, m.ts
                FROM measurements m
                JOIN destinations d ON d.id = m.destination_id
                WHERE m.ts >= ?
                ORDER BY d.id, m.ts
                """,
                (cutoff,),
            ).fetchall()

        grouped: dict[int, dict[str, Any]] = {}
        for r in rows:
            did = r["destination_id"]
            grouped.setdefault(
                did,
                {
                    "destination_id": did,
                    "label": r["label"],
                    "target": r["target"],
                    "max_latency_ms": int(r["max_latency_ms"] or 120),
                    "max_loss_pct": int(r["max_loss_pct"] or 40),
                    "total": 0,
                    "ok": 0,
                    "rtts": [],
                },
            )
            g = grouped[did]
            g["total"] += 1
            if r["success"] == 1 and r["rtt_ms"] is not None:
                g["ok"] += 1
                g["rtts"].append(float(r["rtt_ms"]))

        destinations = []
        all_rtts = []
        losses = []
        for g in grouped.values():
            loss_pct = 100.0
            if g["total"] > 0:
                loss_pct = 100.0 * (g["total"] - g["ok"]) / g["total"]
            losses.append(loss_pct)
            rtts = g["rtts"]
            all_rtts.extend(rtts)
            p95 = percentile(rtts, 95)
            jitter = avg_abs_diff(rtts)
            destinations.append(
                {
                    "destination_id": g["destination_id"],
                    "label": g["label"],
                    "target": g["target"],
                    "max_latency_ms": g.get("max_latency_ms", 120),
                    "max_loss_pct": g.get("max_loss_pct", 40),
                    "samples": g["total"],
                    "loss_pct": round(loss_pct, 2),
                    "avg_ms": round(statistics.mean(rtts), 2) if rtts else None,
                    "p95_ms": round(p95, 2) if p95 is not None else None,
                    "jitter_ms": round(jitter, 2) if jitter is not None else None,
                }
            )

        overall_p95 = percentile(all_rtts, 95)
        overall = {
            "avg_ms": round(statistics.mean(all_rtts), 2) if all_rtts else None,
            "p95_ms": round(overall_p95, 2) if overall_p95 is not None else None,
            "loss_pct": round(statistics.mean(losses), 2) if losses else None,
            "samples": len(rows),
        }
        return {"overall": overall, "destinations": destinations}

    def cleanup_old_data(self):
        cfg = self.get_config()
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=int(cfg["history_hours"]))).isoformat()
        with self._connect() as conn:
            conn.execute("DELETE FROM measurements WHERE ts < ?", (cutoff,))
            conn.commit()


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[int(k)]
    return s[f] + (s[c] - s[f]) * (k - f)


def avg_abs_diff(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    diffs = [abs(values[i] - values[i - 1]) for i in range(1, len(values))]
    return statistics.mean(diffs) if diffs else None


@dataclass
class RuntimeState:
    internet_status: str = "unknown"  # unknown|up|down
    quality_status: str = "unknown"  # unknown|normal|degraded
    down_streak: int = 0
    up_streak: int = 0
    degraded_streak: int = 0
    recovered_streak: int = 0
    current_outage_id: int | None = None
    last_change_at: str | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)


class Notifier:
    def __init__(self, store: Store):
        self.store = store

    def send(self, message: str):
        cfg = self.store.get_config()
        tg = bool(cfg.get("telegram_enabled"))
        wa = bool(cfg.get("whatsapp_enabled"))
        if not tg and not wa:
            LOGGER.info("notification skipped reason=no_channel_enabled message=%s", message)
            return
        if tg:
            self._send_telegram(cfg, message)
        if wa:
            self._send_whatsapp(cfg, message)

    def send_channel(self, channel: str, message: str):
        cfg = self.store.get_config()
        ch = str(channel or "").strip().lower()
        if ch == "telegram":
            self._send_telegram(cfg, message)
            return
        if ch == "whatsapp":
            self._send_whatsapp(cfg, message)
            return
        self.send(message)

    def _send_telegram(self, cfg: dict[str, Any], message: str):
        token = cfg.get("telegram_bot_token", "").strip()
        chat_id = str(cfg.get("telegram_chat_id", "")).strip()
        if not token or not chat_id:
            self.store.log_notification("telegram", False, message, "missing token/chat_id")
            return
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        try:
            resp = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=10)
            ok = resp.status_code == 200
            self.store.log_notification("telegram", ok, message, resp.text[:4000])
        except Exception as exc:
            self.store.log_notification("telegram", False, message, str(exc))

    def _send_whatsapp(self, cfg: dict[str, Any], message: str):
        phone = str(cfg.get("whatsapp_phone", "")).strip()
        apikey = str(cfg.get("whatsapp_apikey", "")).strip()
        if not phone or not apikey:
            self.store.log_notification("whatsapp", False, message, "missing phone/apikey")
            return
        try:
            # CallMeBot format (community option)
            url = "https://api.callmebot.com/whatsapp.php"
            params = {"phone": phone, "text": message, "apikey": apikey}
            resp = requests.get(url, params=params, timeout=10)
            ok = resp.status_code == 200
            self.store.log_notification("whatsapp", ok, message, resp.text[:4000])
        except Exception as exc:
            self.store.log_notification("whatsapp", False, message, str(exc))


def ping_target(target: str, timeout_sec: int) -> tuple[bool, float | None, str | None]:
    cmd = ["ping", "-n", "-c", "1", "-W", str(timeout_sec), target]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec + 2)
        output = f"{proc.stdout}\n{proc.stderr}"
        if proc.returncode == 0:
            m = re.search(r"time[=<]([\d.]+)\s*ms", output)
            if m:
                return True, float(m.group(1)), None
            return True, None, None
        return False, None, (output.strip() or f"ping rc={proc.returncode}")[:500]
    except subprocess.TimeoutExpired:
        return False, None, "timeout"
    except Exception as exc:
        return False, None, str(exc)


def fmt_alert_ts(ts: str, tz_name: str) -> str:
    dt = parse_iso(ts)
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = ZoneInfo("America/Sao_Paulo")
    return dt.astimezone(tz).strftime("%d/%m/%Y %H:%M:%S")


def format_offline_total(seconds: float | None) -> str:
    if seconds is None:
        return "--"
    total = max(0, int(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def build_down_message(ts: str, lang: str, tz_name: str) -> str:
    when = fmt_alert_ts(ts, tz_name)
    if lang == "en":
        return f"{when} Internet down"
    return f"{when} Internet down"


def build_up_message(started_ts: str | None, up_ts: str, lang: str, tz_name: str) -> str:
    up_when = fmt_alert_ts(up_ts, tz_name)
    if not started_ts:
        if lang == "en":
            return f"{up_when} Internet up\nTotal time offline = --"
        return f"{up_when} Internet up\nTempo total offline = --"

    down_when = fmt_alert_ts(started_ts, tz_name)
    duration = (parse_iso(up_ts) - parse_iso(started_ts)).total_seconds()
    total_txt = format_offline_total(duration)

    if lang == "en":
        return (
            f"{down_when} Internet down\n"
            f"{up_when} Internet up\n"
            f"Total time offline = {total_txt}"
        )
    return (
        f"{down_when} Internet down\n"
        f"{up_when} Internet up\n"
        f"Tempo total offline = {total_txt}"
    )


def build_quality_degraded_message(
    ts: str,
    lang: str,
    tz_name: str,
    bad_items: list[dict[str, Any]],
) -> str:
    when = fmt_alert_ts(ts, tz_name)
    if lang == "en":
        header = f"{when} Internet quality degraded"
    else:
        header = f"{when} Qualidade da internet degradada"

    lines = [header]
    for item in bad_items:
        reasons: list[str] = []
        if item.get("latency_bad"):
            if lang == "en":
                reasons.append(f"RTT {item['rtt_ms']:.1f}ms > limit {item['max_latency_ms']}ms")
            else:
                reasons.append(f"RTT {item['rtt_ms']:.1f}ms > limite {item['max_latency_ms']}ms")
        if item.get("loss_bad"):
            if lang == "en":
                reasons.append(f"loss {item['loss_pct']:.1f}% > limit {item['max_loss_pct']}%")
            else:
                reasons.append(f"perda {item['loss_pct']:.1f}% > limite {item['max_loss_pct']}%")

        if reasons:
            lines.append(f"- {item['label']} ({item['target']}): {'; '.join(reasons)}")

    return "\n".join(lines) if len(lines) > 1 else header


def build_quality_recovered_message(ts: str, lang: str, tz_name: str) -> str:
    when = fmt_alert_ts(ts, tz_name)
    if lang == "en":
        return f"{when} Internet quality normalized"
    return f"{when} Qualidade da internet normalizada"


def _get_primary_iface_ip() -> tuple[str | None, str | None]:
    try:
        proc = subprocess.run(
            ["ip", "route", "get", "1.1.1.1"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if proc.returncode == 0:
            out = proc.stdout.strip()
            dev_match = re.search(r"\bdev\s+(\S+)", out)
            src_match = re.search(r"\bsrc\s+(\S+)", out)
            iface = dev_match.group(1) if dev_match else None
            ip_addr = src_match.group(1) if src_match else None
            if iface or ip_addr:
                return iface, ip_addr
    except Exception:
        pass

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("1.1.1.1", 80))
        ip_addr = s.getsockname()[0]
        s.close()
        return None, ip_addr
    except Exception:
        return None, None


def _get_system_boot_iso() -> str | None:
    # Prefer uptime-based calculation because NTP corrections after boot can make
    # /proc/stat btime look stale relative to current wall-clock time.
    try:
        with open("/proc/uptime", "r", encoding="utf-8") as f:
            up_sec = float((f.read().strip().split() or ["0"])[0])
        boot_dt = datetime.now(timezone.utc) - timedelta(seconds=up_sec)
        return boot_dt.isoformat()
    except Exception:
        pass

    try:
        with open("/proc/stat", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("btime "):
                    ts = int(line.split()[1])
                    return datetime.fromtimestamp(ts, timezone.utc).isoformat()
    except Exception:
        return None
    return None


def _get_tailscale_status() -> tuple[str, str | None]:
    try:
        proc = subprocess.run(["tailscale", "status", "--json"], capture_output=True, text=True, timeout=5)
        if proc.returncode != 0:
            return "error", None
        data = json.loads(proc.stdout or "{}")
        self_node = data.get("Self") or {}
        online = bool(self_node.get("Online"))
        ips = self_node.get("TailscaleIPs") or []
        ip_addr = ips[0] if ips else None
        return ("online" if online else "offline"), ip_addr
    except FileNotFoundError:
        return "not_installed", None
    except Exception:
        return "error", None


def _get_boot_id() -> str | None:
    try:
        with open("/proc/sys/kernel/random/boot_id", "r", encoding="utf-8") as f:
            return f.read().strip() or None
    except Exception:
        return None


def _wait_for_ntp_sync(max_wait_sec: int = 180, step_sec: int = 5) -> bool:
    end_at = time.time() + max_wait_sec
    while time.time() < end_at:
        try:
            proc = subprocess.run(
                ["timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if proc.returncode == 0 and proc.stdout.strip().lower() == "yes":
                return True
        except FileNotFoundError:
            return False
        except Exception:
            pass
        time.sleep(step_sec)
    return False


def build_boot_message(now_ts: str, lang: str, tz_name: str) -> str:
    hostname = socket.gethostname()
    boot_iso = _get_system_boot_iso()
    boot_when = fmt_alert_ts(boot_iso, tz_name) if boot_iso else "--"
    iface, ip_addr = _get_primary_iface_ip()
    net_text = f"{iface or '--'} {ip_addr or '--'}".strip()
    ts_status, ts_ip = _get_tailscale_status()

    if lang == "en":
        lines = [
            "Device startup",
            f"- hostname: {hostname}",
            f"- turned on at: {boot_when}",
            f"- network interface/ip: {net_text}",
            f"- tailscale: {ts_status}" + (f" ({ts_ip})" if ts_ip else ""),
        ]
        return "\n".join(lines)

    lines = [
        "Equipamento ligado",
        f"- nome do equipamento: {hostname}",
        f"- ligado em: {boot_when}",
        f"- rede (interface/ip): {net_text}",
        f"- status do tailscale: {ts_status}" + (f" ({ts_ip})" if ts_ip else ""),
    ]
    return "\n".join(lines)


class ProbeWorker:
    def __init__(self, store: Store, state: RuntimeState, notifier: Notifier):
        self.store = store
        self.state = state
        self.notifier = notifier
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.cycles = 0

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=5)

    def _run(self):
        while not self.stop_event.is_set():
            cfg = self.store.get_config()
            destinations = self.store.list_destinations(enabled_only=True)
            now = utc_now_iso()

            any_success = False
            cycle_results = []
            for d in destinations:
                ok, rtt, err = ping_target(d["target"], int(cfg["ping_timeout_sec"]))
                if ok:
                    any_success = True
                self.store.insert_measurement(now, d["id"], 1 if ok else 0, rtt, err)
                cycle_results.append(
                    {
                        "id": int(d["id"]),
                        "label": d["label"],
                        "target": d["target"],
                        "ok": ok,
                        "rtt_ms": rtt,
                        "max_latency_ms": int(d.get("max_latency_ms", 120) or 120),
                        "max_loss_pct": int(d.get("max_loss_pct", 40) or 40),
                    }
                )

            self._update_status(any_success, now, cfg, cycle_results)

            self.cycles += 1
            if self.cycles % 20 == 0:
                self.store.cleanup_old_data()

            sleep_s = max(1, int(cfg["probe_interval_sec"]))
            self.stop_event.wait(sleep_s)

    def _update_status(self, cycle_up: bool, ts: str, cfg: dict[str, Any], cycle_results: list[dict[str, Any]]):
        lang = str(cfg.get("alert_language", "pt")).strip().lower()
        tz_name = str(cfg.get("timezone", "America/Sao_Paulo"))
        down_n = int(cfg["consecutive_failures_for_down"])
        up_n = int(cfg["consecutive_successes_for_up"])
        degraded_n = int(cfg.get("quality_degraded_cycles", 3))
        recovered_n = int(cfg.get("quality_recovered_cycles", 3))
        loss_window_minutes = int(cfg.get("quality_loss_window_minutes", 5))

        loss_by_dest = self.store.get_destination_loss_pct(minutes=loss_window_minutes)

        bad_quality_items: list[dict[str, Any]] = []
        for r in cycle_results:
            latency_bad = bool(
                r["ok"] and r["rtt_ms"] is not None and float(r["rtt_ms"]) > float(r["max_latency_ms"])
            )
            loss_pct = float(loss_by_dest.get(int(r["id"]), 0.0))
            loss_bad = bool(loss_pct > float(r.get("max_loss_pct", 40)))
            if latency_bad or loss_bad:
                item = dict(r)
                item["latency_bad"] = latency_bad
                item["loss_bad"] = loss_bad
                item["loss_pct"] = loss_pct
                bad_quality_items.append(item)

        cycle_degraded = len(bad_quality_items) > 0

        with self.state.lock:
            if cycle_up:
                self.state.down_streak = 0
                self.state.up_streak += 1
            else:
                self.state.up_streak = 0
                self.state.down_streak += 1

            if cycle_degraded:
                self.state.degraded_streak += 1
                self.state.recovered_streak = 0
            else:
                self.state.recovered_streak += 1
                self.state.degraded_streak = 0

            if self.state.internet_status == "unknown":
                self.state.internet_status = "up" if cycle_up else "down"
                self.state.last_change_at = ts
                if self.state.internet_status == "down":
                    self.state.current_outage_id = self.store.open_outage(ts)
                self.state.quality_status = "degraded" if cycle_degraded else "normal"
                return

            should_down = (
                self.state.internet_status == "up"
                and (not cycle_up)
                and self.state.down_streak >= down_n
            )
            should_up = (
                self.state.internet_status == "down"
                and cycle_up
                and self.state.up_streak >= up_n
            )

            if should_down:
                self.state.internet_status = "down"
                self.state.last_change_at = ts
                self.state.current_outage_id = self.store.open_outage(ts)
                self.notifier.send(build_down_message(ts, lang, tz_name))

            elif should_up:
                prev_started = None
                if self.state.current_outage_id is not None:
                    outages = self.store.list_outages(limit=1)
                    if outages:
                        prev_started = outages[0]["started_at"]
                    self.store.close_outage(self.state.current_outage_id, ts)
                self.state.current_outage_id = None
                self.state.internet_status = "up"
                self.state.last_change_at = ts
                self.notifier.send(build_up_message(prev_started, ts, lang, tz_name))

            should_degrade_alert = (
                self.state.internet_status == "up"
                and self.state.quality_status != "degraded"
                and self.state.degraded_streak >= degraded_n
            )
            should_recover_alert = (
                self.state.internet_status == "up"
                and self.state.quality_status == "degraded"
                and self.state.recovered_streak >= recovered_n
            )

            if should_degrade_alert:
                self.state.quality_status = "degraded"
                self.notifier.send(
                    build_quality_degraded_message(
                        ts,
                        lang,
                        tz_name,
                        bad_quality_items,
                    )
                )
            elif should_recover_alert:
                self.state.quality_status = "normal"
                self.notifier.send(build_quality_recovered_message(ts, lang, tz_name))

            if self.state.internet_status == "down":
                self.state.quality_status = "unknown"
                self.state.degraded_streak = 0
                self.state.recovered_streak = 0


app = Flask(__name__)
store = Store(DB_PATH)
state = RuntimeState()
notifier = Notifier(store)
worker = ProbeWorker(store, state, notifier)
worker.start()
LOGGER.info("internet-meeter started db=%s log=%s", DB_PATH, LOG_PATH)


def send_startup_notifications_once():
    try:
        cfg = store.get_config()
        boot_id = _get_boot_id()
        boot_at = _get_system_boot_iso()
        if not boot_id or not boot_at:
            LOGGER.info("startup notification skipped reason=boot_info_unavailable")
            return

        last_boot_id = str(cfg.get("boot_notify_last_boot_id", "") or "").strip()

        # First run after feature deploy/migration: prime marker only, no historical alert.
        if not last_boot_id:
            store.update_config({"boot_notify_last_boot_id": boot_id, "boot_notify_last_boot_at": boot_at})
            LOGGER.info("startup notification marker primed boot_id=%s boot_at=%s", boot_id, boot_at)
            return

        # Same OS boot event: app/service restart only, skip alert.
        if last_boot_id == boot_id:
            LOGGER.info("startup notification skipped reason=same_boot_event boot_id=%s", boot_id)
            return

        # New OS boot detected. Wait for NTP sync to avoid wrong local time in message.
        ntp_synced = _wait_for_ntp_sync(max_wait_sec=180, step_sec=5)
        if ntp_synced:
            boot_at = _get_system_boot_iso() or boot_at

        store.update_config({"boot_notify_last_boot_id": boot_id, "boot_notify_last_boot_at": boot_at})

        lang = str(cfg.get("alert_language", "pt")).strip().lower()
        tz_name = str(cfg.get("timezone", "America/Sao_Paulo"))
        msg = build_boot_message(utc_now_iso(), lang, tz_name)

        if bool(cfg.get("telegram_enabled")) and bool(cfg.get("telegram_boot_notify")):
            notifier.send_channel("telegram", msg)
        if bool(cfg.get("whatsapp_enabled")) and bool(cfg.get("whatsapp_boot_notify")):
            notifier.send_channel("whatsapp", msg)
    except Exception as exc:
        LOGGER.warning("startup notification failed err=%s", exc)


threading.Thread(target=send_startup_notifications_once, daemon=True).start()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"ok": True, "status": state.internet_status, "db": DB_PATH})


@app.route("/api/config", methods=["GET", "POST"])
def api_config():
    if request.method == "GET":
        return jsonify(store.get_config())
    payload = request.get_json(force=True, silent=True) or {}
    cfg = store.update_config(payload)
    return jsonify(cfg)


@app.route("/api/destinations", methods=["GET", "POST"])
def api_destinations():
    if request.method == "GET":
        return jsonify(store.list_destinations())
    payload = request.get_json(force=True, silent=True) or {}
    label = str(payload.get("label", "")).strip()
    target = str(payload.get("target", "")).strip()
    if not label or not target:
        return jsonify({"error": "label e target obrigatórios"}), 400
    max_latency_ms = int(payload.get("max_latency_ms", 120) or 120)
    max_loss_pct = int(payload.get("max_loss_pct", 40) or 40)
    row = store.add_destination(
        label=label,
        target=target,
        enabled=int(bool(payload.get("enabled", True))),
        max_latency_ms=max_latency_ms,
        max_loss_pct=max_loss_pct,
    )
    return jsonify(row), 201


@app.route("/api/destinations/<int:dest_id>", methods=["PUT", "DELETE"])
def api_destination_id(dest_id: int):
    if request.method == "DELETE":
        ok = store.delete_destination(dest_id)
        return jsonify({"ok": ok})

    payload = request.get_json(force=True, silent=True) or {}
    row = store.update_destination(dest_id, payload)
    if not row:
        return jsonify({"error": "destino não encontrado"}), 404
    return jsonify(row)


@app.route("/api/summary")
def api_summary():
    minutes = int(request.args.get("minutes", 60))
    data = store.compute_summary(minutes=minutes)
    with state.lock:
        data["status"] = {
            "internet": state.internet_status,
            "quality": state.quality_status,
            "last_change_at": state.last_change_at,
            "down_streak": state.down_streak,
            "up_streak": state.up_streak,
            "degraded_streak": state.degraded_streak,
            "recovered_streak": state.recovered_streak,
        }
    return jsonify(data)


@app.route("/api/timeseries")
def api_timeseries():
    minutes = int(request.args.get("minutes", 180))
    return jsonify(store.fetch_timeseries(minutes=minutes))


@app.route("/api/outages")
def api_outages():
    limit = int(request.args.get("limit", 50))
    return jsonify(store.list_outages(limit=limit))


@app.route("/api/test-notification", methods=["POST"])
def api_test_notification():
    payload = request.get_json(force=True, silent=True) or {}
    msg = payload.get("message") or f"Teste internet-meeter {utc_now_iso()}"
    channel = str(payload.get("channel") or "").strip().lower()
    if channel in ("telegram", "whatsapp"):
        notifier.send_channel(channel, msg)
    else:
        notifier.send(msg)
    return jsonify({"ok": True})


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    app.run(host=host, port=port, debug=False)
