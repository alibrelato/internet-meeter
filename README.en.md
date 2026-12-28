# Internet Meeter

Simple web dashboard to monitor internet quality in real time, focused on home/small-office usage and lightweight hardware (for example: Raspberry Pi).

This guide is written for non-technical users.

---

## What it does

- Monitors multiple targets (IP/host) using ping.
- Detects **internet outage** using consecutive failure/success rules.
- Detects **quality degradation** per destination using per-target thresholds:
  - max latency per destination (`max latency`)
  - max packet loss per destination (`max loss`)
- Shows web dashboard with:
  - current status
  - average latency / P95 / loss
  - chart per destination
  - outage history
- Sends alerts to:
  - Telegram
  - WhatsApp (CallMeBot)
- PT/EN UI support.
- **Low write mode** to reduce SD card writes (recommended for Raspberry Pi).

---

## Stack

- Python 3
- Flask
- SQLite
- Chart.js

---

## Requirements

- Linux (Raspberry Pi OS recommended)
- Python 3.9+
- `iputils-ping`
- Git

Install system dependencies:

```bash
sudo apt-get update
sudo apt-get install -y git python3 python3-venv python3-pip iputils-ping
```

---

## Quick install (Raspberry Pi)

> Replace `YOUR_USER` if needed.

```bash
cd /home/YOUR_USER
git clone https://github.com/YOUR_USER/internet-meeter.git
cd internet-meeter

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python app.py
```

Open in browser:

- local: `http://127.0.0.1:8080`
- LAN: `http://RASPBERRY_IP:8080`

To find your IP:

```bash
hostname -I
```

---

## Instructions for AI agents (automated install and setup)

Use this section when deployment is done by an agent (Hermes, Claude Code, etc.).

### Agent objective

- Install and start Internet Meeter on Raspberry Pi.
- Configure auto-start service (`systemd`).
- Validate API and dashboard.
- Configure notifications without leaking secrets in public logs.

### Mandatory rules

1. Never commit tokens/keys/phone/chat_id to repository.
2. Do not overwrite existing DB without explicit user confirmation.
3. Before service restart, clearly inform user.
4. After every change, validate `/health`.
5. On failure, collect real error output (`systemctl status` + `journalctl`) and report.

### Minimum sequence (runbook)

```bash
# 1) dependencies
sudo apt-get update
sudo apt-get install -y git python3 python3-venv python3-pip iputils-ping

# 2) code
cd /home/pi
git clone https://github.com/YOUR_USER/internet-meeter.git
cd internet-meeter

# 3) python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4) quick app check
python app.py &
sleep 3
curl -fsS http://127.0.0.1:8080/health
pkill -f "python app.py" || true
```

### Create service and start

```bash
sudo tee /etc/systemd/system/internet-meeter.service >/dev/null <<'EOF'
[Unit]
Description=Internet Meeter
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
Group=pi
WorkingDirectory=/home/pi/internet-meeter
Environment=HOST=0.0.0.0
Environment=PORT=8080
Environment=INTERNET_METER_DB=/home/pi/internet-meeter/data/internet_meter.db
ExecStart=/home/pi/internet-meeter/.venv/bin/python /home/pi/internet-meeter/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now internet-meeter.service
sudo systemctl is-active internet-meeter.service
curl -fsS http://127.0.0.1:8080/health
```

### Configure via API (without UI)

```bash
# example: language, timezone, low write
curl -fsS -X POST http://127.0.0.1:8080/api/config \
  -H 'Content-Type: application/json' \
  --data-binary '{
    "alert_language": "en",
    "timezone": "America/Sao_Paulo",
    "low_write_mode": true
  }'

# example: add destination
curl -fsS -X POST http://127.0.0.1:8080/api/destinations \
  -H 'Content-Type: application/json' \
  --data-binary '{
    "label":"Cloudflare",
    "target":"1.1.1.1",
    "enabled":true,
    "max_latency_ms":80,
    "max_loss_pct":40
  }'
```

### Agent final checklist

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/api/config
curl -fsS http://127.0.0.1:8080/api/destinations
systemctl is-active internet-meeter.service
```

---

## Run as a service (auto-start)

Create `systemd` service:

```bash
sudo tee /etc/systemd/system/internet-meeter.service >/dev/null <<'EOF'
[Unit]
Description=Internet Meeter
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
Group=pi
WorkingDirectory=/home/pi/internet-meeter
Environment=HOST=0.0.0.0
Environment=PORT=8080
Environment=INTERNET_METER_DB=/home/pi/internet-meeter/data/internet_meter.db
ExecStart=/home/pi/internet-meeter/.venv/bin/python /home/pi/internet-meeter/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
```

> If your username is not `pi`, update `User`, `Group`, and paths.

Enable service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now internet-meeter.service
sudo systemctl status internet-meeter.service
```

Health check:

```bash
curl -s http://127.0.0.1:8080/health
```

---

## Log rotation (recommended)

Install included logrotate policy:

```bash
sudo cp deploy/internet-meeter.logrotate /etc/logrotate.d/internet-meeter
sudo logrotate -d /etc/logrotate.d/internet-meeter
```

Main log file:

- `/var/log/internet_meeter/meeter.log`

Live logs:

```bash
tail -f /var/log/internet_meeter/meeter.log
```

---

## First-time dashboard setup

1. Open `Settings`.
2. In **Monitored destinations**, add your targets (gateway, public DNS, critical site).
3. For each destination, set:
   - `max latency (ms)`
   - `max loss (%)`
4. Configure Telegram and/or WhatsApp (optional).
5. In **Write protection**, enable **low write** on Raspberry/SD environments.
6. Click **Save** (top-right in modal).

---

## Telegram from scratch (bot + Chat ID) — step by step

### 1) Create bot with BotFather

1. In Telegram, search for `@BotFather`.
2. Start chat and send: `/start`
3. Send: `/newbot`
4. Choose bot display name (example: `Internet Meeter Alerts`).
5. Choose bot username ending with `bot` (example: `internet_meeter_alert_bot`).
6. BotFather returns a **token** (looks like `123456789:ABC...`).

Put this token in Internet Meeter **Bot Token** field.

---

### 2) Allow bot to message you

Search your bot in Telegram and click **Start**.

Without this step, Telegram often blocks private messages from bot.

---

### 3) Get Chat ID (private chat)

Run:

```bash
curl -s "https://api.telegram.org/botYOUR_TOKEN/getUpdates"
```

In JSON response, find:

- `"chat": { ... "id": 123456789 ... }`

That value is your **Chat ID**.

> If response is `"result": []`, send any message to bot, then run command again.

---

### 4) Get Chat ID (group)

If you want alerts in group:

1. Create Telegram group.
2. Add bot to group.
3. Send one message in group (for example: `test alert`).
4. Run again:

```bash
curl -s "https://api.telegram.org/botYOUR_TOKEN/getUpdates"
```

Group `chat.id` is usually **negative** (example: `-1001234567890`).

Use this value in **Chat ID**.

---

### 5) Test Telegram delivery

```bash
curl -s -X POST "https://api.telegram.org/botYOUR_TOKEN/sendMessage" \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"YOUR_CHAT_ID","text":"Internet Meeter test"}'
```

If it returns `"ok": true`, setup is correct.

---

## WhatsApp from scratch (CallMeBot) — step by step

> This project uses CallMeBot for WhatsApp delivery.

### 1) Enable API for your number

From same WhatsApp number that will receive alerts, send to CallMeBot official contact:

- number: `+34 644 56 94 87`
- message: `I allow callmebot to send me messages`

You will receive instructions + your **API key**.

> If number/message changes, check official guide:
> https://www.callmebot.com/blog/free-api-whatsapp-messages/

---

### 2) Fill dashboard fields

In Internet Meeter:

- **Phone (with country code)**: digits only (example: `5511999999999`)
- **API Key**: key from CallMeBot

---

### 3) Test WhatsApp delivery

```bash
curl -G "https://api.callmebot.com/whatsapp.php" \
  --data-urlencode "phone=5511999999999" \
  --data-urlencode "text=Internet Meeter test" \
  --data-urlencode "apikey=YOUR_API_KEY"
```

If response contains `Message queued`, setup is correct.

---

## Per-channel alerts + startup notification

In settings:

- Telegram:
  - `Enable Telegram`
  - `Notify when device starts`
  - `Test alert` button below Chat ID (tests only Telegram)
- WhatsApp:
  - `Enable WhatsApp`
  - `Notify when device starts`
  - `Test alert` button below API Key (tests only WhatsApp)

### Startup-notification rule

To avoid repeated alerts on every service restart:

- alert is sent only on **new real OS boot event**
- restarting `internet-meeter.service` on same boot **does not send**
- on first run after feature migration, app only primes marker and does not send historical startup alert

### Startup message format (EN)

```text
Device startup
- hostname: <hostname>
- turned on at: <dd/mm/yyyy hh:mm:ss>
- network interface/ip: <interface> <ip>
- tailscale: <online|offline|not_installed> (<ip, if available>)
```

> Note: if system clock is still syncing right after boot, sending may wait up to ~3 minutes to keep timestamp accurate.

---

## Recent outages (human-readable duration)

Duration column is shown in human format, for example:

- `34m 40s`
- `1h 02m 09s`

---

## Low write mode (important)

When enabled, system reduces disk-write pressure:

- forces `probe_interval_sec >= 10`
- caps `history_hours <= 24`

Recommended for Raspberry Pi with SD cards.

---

## Update without losing settings

Settings/history are in SQLite DB (`data/internet_meter.db`).

Regular update:

```bash
cd /home/pi/internet-meeter
git pull
source .venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart internet-meeter.service
```

Verify:

```bash
systemctl is-active internet-meeter.service
curl -s http://127.0.0.1:8080/health
```

---

## Database backup and restore

### Backup

```bash
cd /home/pi/internet-meeter
mkdir -p backup
cp data/internet_meter.db backup/internet_meter.db.$(date +%Y%m%d_%H%M%S)
```

### Restore

```bash
cd /home/pi/internet-meeter
sudo systemctl stop internet-meeter.service
cp backup/YOUR_BACKUP.db data/internet_meter.db
sudo systemctl start internet-meeter.service
```

---

## Troubleshooting

### Service does not start

```bash
sudo systemctl status internet-meeter.service
journalctl -u internet-meeter.service -n 100 --no-pager
```

### Port already in use

```bash
ss -ltnp | grep 8080
```

### API works but dashboard looks empty

- hard refresh (`Ctrl+F5`)
- check browser console
- check logs:

```bash
tail -n 100 /var/log/internet_meeter/meeter.log
```

### Notifications not arriving

1. Click `Test alert` in dashboard.
2. Check logs:

```bash
tail -n 100 /var/log/internet_meeter/meeter.log
```

3. Telegram:
   - confirm Bot Token and Chat ID
   - confirm you clicked `Start` in bot chat
4. WhatsApp:
   - confirm phone with country code
   - confirm API key
   - confirm CallMeBot activation was done on same number

---

## Environment variables

- `HOST` (default: `0.0.0.0`)
- `PORT` (default: `8080`)
- `INTERNET_METER_DB` (default: `./data/internet_meter.db`)

---

## Useful API endpoints

- `GET /health`
- `GET /api/config`
- `POST /api/config`
- `GET /api/destinations`
- `POST /api/destinations`
- `PUT /api/destinations/<id>`
- `DELETE /api/destinations/<id>`
- `GET /api/summary?minutes=60`
- `GET /api/timeseries?minutes=60`
- `GET /api/outages?limit=20`
- `POST /api/test-notification`

---

## Public-repo safety checklist

- **Never commit real tokens/keys** (Telegram/WhatsApp).
- Do not commit personal database files.
- `.gitignore` already excludes `data/` and `.db` files.
- See also: [`SECURITY.md`](SECURITY.md)

### Useful public-repo files

- Environment template: [`.env.example`](.env.example)
- Contribution guide: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Security policy: [`SECURITY.md`](SECURITY.md)

---

## Portuguese version

See: [`README.md`](README.md)

---

## License

MIT (`LICENSE`).
