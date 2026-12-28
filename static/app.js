let chart;
let currentLang = 'pt';
let destinationDrafts = new Map();
let destinationRows = [];
let lowWriteModeState = false;

const I18N = {
  pt: {
    appSubtitle: 'Qualidade de internet em tempo real',
    settingsBtn: 'Configurações',
    closeBtn: 'Fechar',
    saveAllBtn: 'Salvar',
    statusUp: 'INTERNET UP',
    statusDown: 'INTERNET DOWN',
    statusUnknown: 'INDEFINIDO',
    kpiAvg: 'Latência média',
    kpiP95: 'P95',
    kpiLoss: 'Perda',
    kpiSamples: 'Amostras',
    ttlLatencyByDest: 'Latência por destino',
    ttlSummaryByDest: 'Resumo por destino',
    thDest: 'Destino',
    thAvg: 'Média',
    thP95: 'P95',
    thLoss: 'Perda',
    thJitter: 'Jitter',
    ttlSettings: 'Configurações',
    ttlMonitoredDest: 'Destinos monitorados',
    addDestBtn: 'Adicionar',
    ttlAlerts: 'Alertas',
    lblProbeInterval: 'Intervalo de coleta (seg)',
    lblPingTimeout: 'Timeout ping (seg)',
    lblLowWriteMode: 'Modo low write',
    lowWriteDesc: 'Recomendado para dispositivos como Raspberry para reduzir escrita no SD.',
    lblFailDown: 'Falhas seguidas p/ DOWN',
    lblOkUp: 'Sucessos seguidos p/ UP',
    lblQualityDegradedCycles: 'Ciclos p/ alerta de degradação',
    lblQualityRecoveredCycles: 'Ciclos p/ normalizar degradação',
    lblAlertLanguage: 'Idioma do sistema',
    lblTimezone: 'Timezone',
    optTimezoneCustom: 'Outro (IANA)',
    lblTimezoneCustom: 'Timezone custom (IANA)',
    subheadTelegram: 'Telegram',
    lblEnableTelegram: 'Ativar Telegram',
    lblTelegramBootNotify: 'Notificar quando equipamento ligar',
    lblBotToken: 'Bot Token',
    lblChatId: 'Chat ID',
    subheadWhatsapp: 'WhatsApp (CallMeBot)',
    subheadLowWrite: 'Proteção de escrita',
    lblEnableWhatsapp: 'Ativar WhatsApp',
    lblWhatsappBootNotify: 'Notificar quando equipamento ligar',
    lblPhone: 'Telefone (com DDI)',
    lblApiKey: 'API Key',
    saveCfgBtn: 'Salvar',
    testTelegramBtn: 'Testar alerta',
    testWhatsappBtn: 'Testar alerta',
    ttlRecentOutages: 'Quedas recentes',
    thOutageStart: 'Início',
    thOutageEnd: 'Fim',
    thOutageDuration: 'Duração',
    destEnabled: 'Habilitado',
    destDisabled: 'Desabilitado',
    lowWriteEnabled: 'Habilitado',
    lowWriteDisabled: 'Desabilitado',
    remove: 'Remover',
    cfgSaved: 'Configuração salva',
    testSent: 'Teste enviado (verifique logs/conta)',
    phDestLabel: 'Nome (ex: Cloudflare)',
    phDestTarget: 'IP/host (ex: 1.1.1.1)',
    phDestMaxLatency: 'latência max (ms)',
    phDestMaxLoss: 'perda de pacote max (%)',
    saveLimit: 'Salvar limites',
    maxLatencyLabel: 'latência max (ms)',
    maxLossLabel: 'perda de pacote max (%)',
    phTimezoneCustom: 'Ex: America/Fortaleza',
    optLangPt: 'Português',
    optLangEn: 'Inglês',
    helpDest: 'Nome e host/IP monitorado.',
    helpAvg: 'Média da latência (ms) no período selecionado. Menor = melhor.',
    helpP95: '95% das medições ficaram abaixo deste valor (ms). Mostra picos de latência.',
    helpLoss: 'Percentual de pacotes perdidos no período. Ideal próximo de 0%.',
    helpJitter: 'Variação da latência entre amostras (ms). Menor = conexão mais estável.',
  },
  en: {
    appSubtitle: 'Real-time internet quality monitoring',
    settingsBtn: 'Settings',
    closeBtn: 'Close',
    saveAllBtn: 'Save',
    statusUp: 'INTERNET UP',
    statusDown: 'INTERNET DOWN',
    statusUnknown: 'UNKNOWN',
    kpiAvg: 'Average latency',
    kpiP95: 'P95',
    kpiLoss: 'Loss',
    kpiSamples: 'Samples',
    ttlLatencyByDest: 'Latency by destination',
    ttlSummaryByDest: 'Destination summary',
    thDest: 'Destination',
    thAvg: 'Average',
    thP95: 'P95',
    thLoss: 'Loss',
    thJitter: 'Jitter',
    ttlSettings: 'Settings',
    ttlMonitoredDest: 'Monitored destinations',
    addDestBtn: 'Add',
    ttlAlerts: 'Alerts',
    lblProbeInterval: 'Probe interval (sec)',
    lblPingTimeout: 'Ping timeout (sec)',
    lblLowWriteMode: 'Low write mode',
    lowWriteDesc: 'Recommended for devices like Raspberry to reduce SD card writes.',
    lblFailDown: 'Consecutive failures for DOWN',
    lblOkUp: 'Consecutive successes for UP',
    lblQualityDegradedCycles: 'Cycles for degraded alert',
    lblQualityRecoveredCycles: 'Cycles to recover degraded alert',
    lblAlertLanguage: 'System language',
    lblTimezone: 'Timezone',
    optTimezoneCustom: 'Custom (IANA)',
    lblTimezoneCustom: 'Custom timezone (IANA)',
    subheadTelegram: 'Telegram',
    lblEnableTelegram: 'Enable Telegram',
    lblTelegramBootNotify: 'Notify when device starts',
    lblBotToken: 'Bot Token',
    lblChatId: 'Chat ID',
    subheadWhatsapp: 'WhatsApp (CallMeBot)',
    subheadLowWrite: 'Write protection',
    lblEnableWhatsapp: 'Enable WhatsApp',
    lblWhatsappBootNotify: 'Notify when device starts',
    lblPhone: 'Phone (with country code)',
    lblApiKey: 'API Key',
    saveCfgBtn: 'Save',
    testTelegramBtn: 'Test alert',
    testWhatsappBtn: 'Test alert',
    ttlRecentOutages: 'Recent outages',
    thOutageStart: 'Start',
    thOutageEnd: 'End',
    thOutageDuration: 'Duration',
    destEnabled: 'Enabled',
    destDisabled: 'Disabled',
    lowWriteEnabled: 'Enabled',
    lowWriteDisabled: 'Disabled',
    remove: 'Remove',
    cfgSaved: 'Settings saved',
    testSent: 'Test sent (check logs/account)',
    phDestLabel: 'Name (e.g. Cloudflare)',
    phDestTarget: 'IP/host (e.g. 1.1.1.1)',
    phDestMaxLatency: 'max latency (ms)',
    phDestMaxLoss: 'max loss (%)',
    saveLimit: 'Save limits',
    maxLatencyLabel: 'max latency (ms)',
    maxLossLabel: 'max loss (%)',
    phTimezoneCustom: 'e.g. America/Fortaleza',
    optLangPt: 'Portuguese',
    optLangEn: 'English',
    helpDest: 'Monitored name and host/IP.',
    helpAvg: 'Average latency (ms) in selected range. Lower is better.',
    helpP95: '95% of measurements were below this value (ms). Captures spikes.',
    helpLoss: 'Packet loss percentage in selected range. Ideal is near 0%.',
    helpJitter: 'Latency variation between samples (ms). Lower is more stable.',
  },
};

async function api(url, opts = {}) {
  const res = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

function t(key) {
  return (I18N[currentLang] && I18N[currentLang][key]) || I18N.pt[key] || key;
}

function applyI18nToUi() {
  document.documentElement.lang = currentLang === 'en' ? 'en' : 'pt-BR';

  const map = {
    appSubtitle: 'appSubtitle',
    toggleSettingsBtn: 'settingsBtn',
    saveAllBtn: 'saveAllBtn',
    closeSettingsBtn: 'closeBtn',
    kpiLblAvg: 'kpiAvg',
    kpiLblP95: 'kpiP95',
    kpiLblLoss: 'kpiLoss',
    kpiLblSamples: 'kpiSamples',
    ttlLatencyByDest: 'ttlLatencyByDest',
    ttlSummaryByDest: 'ttlSummaryByDest',
    thDest: 'thDest',
    thAvg: 'thAvg',
    thP95: 'thP95',
    thLoss: 'thLoss',
    thJitter: 'thJitter',
    ttlSettings: 'ttlSettings',
    ttlMonitoredDest: 'ttlMonitoredDest',
    addDestBtn: 'addDestBtn',
    ttlAlerts: 'ttlAlerts',
    lblProbeInterval: 'lblProbeInterval',
    lblPingTimeout: 'lblPingTimeout',
    lblLowWriteMode: 'lblLowWriteMode',
    lowWriteDesc: 'lowWriteDesc',
    lblFailDown: 'lblFailDown',
    lblOkUp: 'lblOkUp',
    lblQualityDegradedCycles: 'lblQualityDegradedCycles',
    lblQualityRecoveredCycles: 'lblQualityRecoveredCycles',
    lblAlertLanguage: 'lblAlertLanguage',
    lblTimezone: 'lblTimezone',
    optTimezoneCustom: 'optTimezoneCustom',
    lblTimezoneCustom: 'lblTimezoneCustom',
    subheadTelegram: 'subheadTelegram',
    subheadLowWrite: 'subheadLowWrite',
    lblEnableTelegram: 'lblEnableTelegram',
    lblTelegramBootNotify: 'lblTelegramBootNotify',
    lblBotToken: 'lblBotToken',
    lblChatId: 'lblChatId',
    subheadWhatsapp: 'subheadWhatsapp',
    lblEnableWhatsapp: 'lblEnableWhatsapp',
    lblWhatsappBootNotify: 'lblWhatsappBootNotify',
    lblPhone: 'lblPhone',
    lblApiKey: 'lblApiKey',
    saveCfgBtn: 'saveCfgBtn',
    testTelegramBtn: 'testTelegramBtn',
    testWhatsappBtn: 'testWhatsappBtn',
    ttlRecentOutages: 'ttlRecentOutages',
    thOutageStart: 'thOutageStart',
    thOutageEnd: 'thOutageEnd',
    thOutageDuration: 'thOutageDuration',
  };

  Object.entries(map).forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (el) el.textContent = t(key);
  });

  const titleMap = {
    helpDest: 'helpDest',
    helpAvg: 'helpAvg',
    helpP95: 'helpP95',
    helpLoss: 'helpLoss',
    helpJitter: 'helpJitter',
  };

  Object.entries(titleMap).forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (el) el.title = t(key);
  });

  const destLabel = document.getElementById('destLabel');
  const destTarget = document.getElementById('destTarget');
  const destMaxLatency = document.getElementById('destMaxLatency');
  const destMaxLoss = document.getElementById('destMaxLoss');
  const tzCustom = document.getElementById('alertTimezoneCustom');
  if (destLabel) destLabel.placeholder = t('phDestLabel');
  if (destTarget) destTarget.placeholder = t('phDestTarget');
  if (destMaxLatency) destMaxLatency.placeholder = t('phDestMaxLatency');
  if (destMaxLoss) destMaxLoss.placeholder = t('phDestMaxLoss');
  if (tzCustom) tzCustom.placeholder = t('phTimezoneCustom');

  const ptBtn = document.getElementById('langPtBtn');
  const enBtn = document.getElementById('langEnBtn');
  if (ptBtn) ptBtn.classList.toggle('active', currentLang === 'pt');
  if (enBtn) enBtn.classList.toggle('active', currentLang === 'en');

  statusBadge((document.getElementById('statusBadge').dataset.state || 'unknown'));
  syncLowWriteToggle();
}

function fmtMs(v) {
  if (v === null || v === undefined) return '--';
  return `${Number(v).toFixed(1)} ms`;
}

function fmtPct(v) {
  if (v === null || v === undefined) return '--';
  return `${Number(v).toFixed(2)}%`;
}

function fmtDurationExact(secondsRaw) {
  if (secondsRaw === null || secondsRaw === undefined || Number.isNaN(Number(secondsRaw))) return '--';
  const total = Math.max(0, Math.round(Number(secondsRaw)));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;

  const parts = [];
  if (h > 0) parts.push(`${h}h`);
  if (m > 0 || h > 0) parts.push(`${m}m`);
  parts.push(`${s}s`);
  return parts.join(' ');
}

const KNOWN_TIMEZONES = [
  'America/Sao_Paulo',
  'UTC',
  'America/New_York',
  'Europe/London',
  'Europe/Berlin',
  'Asia/Tokyo',
];

function fmtTs(ts) {
  if (!ts) return '--';
  return new Date(ts).toLocaleString(currentLang === 'en' ? 'en-US' : 'pt-BR');
}

function applyTimezoneUI(tzValue) {
  const select = document.getElementById('alertTimezone');
  const customWrap = document.getElementById('timezoneCustomWrap');
  const customInput = document.getElementById('alertTimezoneCustom');
  const tz = (tzValue || 'America/Sao_Paulo').trim();

  if (KNOWN_TIMEZONES.includes(tz)) {
    select.value = tz;
    customWrap.classList.add('hidden');
    customInput.value = '';
    return;
  }

  select.value = 'custom';
  customWrap.classList.remove('hidden');
  customInput.value = tz;
}

function getSelectedTimezone() {
  const select = document.getElementById('alertTimezone');
  if (select.value !== 'custom') return select.value;
  const custom = document.getElementById('alertTimezoneCustom').value.trim();
  return custom || 'America/Sao_Paulo';
}

function bindTimezoneSelector() {
  const select = document.getElementById('alertTimezone');
  const customWrap = document.getElementById('timezoneCustomWrap');
  select.addEventListener('change', () => {
    if (select.value === 'custom') customWrap.classList.remove('hidden');
    else customWrap.classList.add('hidden');
  });
}

function statusBadge(status) {
  const el = document.getElementById('statusBadge');
  el.dataset.state = status;
  el.className = `badge ${status}`;
  if (status === 'up') el.textContent = t('statusUp');
  else if (status === 'down') el.textContent = t('statusDown');
  else el.textContent = t('statusUnknown');
}

function syncLowWriteToggle() {
  const btn = document.getElementById('lowWriteToggleBtn');
  if (!btn) return;
  btn.textContent = lowWriteModeState ? t('lowWriteEnabled') : t('lowWriteDisabled');
  btn.classList.toggle('enabled', lowWriteModeState);
  btn.classList.toggle('disabled', !lowWriteModeState);
}

function buildChartData(rows) {
  const byDest = new Map();
  for (const r of rows) {
    const key = `${r.destination_id}:${r.label} (${r.target})`;
    if (!byDest.has(key)) byDest.set(key, []);
    byDest.get(key).push({ x: r.ts, y: r.success ? r.rtt_ms : null });
  }

  const probeSec = Number(document.getElementById('probeInterval')?.value || 5);
  const gapThresholdMs = Math.max(15000, probeSec * 1000 * 3);

  const palette = ['#6ea8fe', '#2dd36f', '#ffca55', '#ff5d73', '#9d7bff', '#00d1d1'];
  return [...byDest.entries()].map(([key, rawPoints], idx) => {
    const points = [...rawPoints].sort((a, b) => new Date(a.x) - new Date(b.x));
    const pointsWithGaps = [];

    for (let i = 0; i < points.length; i += 1) {
      const curr = points[i];
      if (i > 0) {
        const prev = points[i - 1];
        const prevMs = new Date(prev.x).getTime();
        const currMs = new Date(curr.x).getTime();
        if (Number.isFinite(prevMs) && Number.isFinite(currMs) && (currMs - prevMs) > gapThresholdMs) {
          pointsWithGaps.push({ x: new Date(prevMs + Math.floor((currMs - prevMs) / 2)).toISOString(), y: null });
        }
      }
      pointsWithGaps.push(curr);
    }

    return {
      label: key,
      data: pointsWithGaps,
      borderColor: palette[idx % palette.length],
      backgroundColor: `${palette[idx % palette.length]}66`,
      borderWidth: 2,
      spanGaps: false,
      tension: 0.25,
      pointRadius: 0,
      pointHoverRadius: 3,
    };
  });
}

function renderChart(rows) {
  const datasets = buildChartData(rows);
  const ctx = document.getElementById('latencyChart');

  if (!chart) {
    chart = new Chart(ctx, {
      type: 'line',
      data: { datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        scales: {
          x: { type: 'time', time: { tooltipFormat: 'dd/LL HH:mm:ss' }, ticks: { color: '#b7c4e7' } },
          y: { title: { display: true, text: 'ms', color: '#b7c4e7' }, ticks: { color: '#b7c4e7' }, grace: '5%' },
        },
        plugins: {
          legend: { labels: { color: '#dce4ff' } },
          tooltip: { mode: 'nearest', intersect: false },
        },
        interaction: { mode: 'index', intersect: false },
      },
    });
    return;
  }

  chart.data.datasets = datasets;
  chart.update('none');
}

function renderOutages(rows) {
  const body = document.getElementById('outageTable');
  body.innerHTML = '';
  for (const row of rows) {
    const tr = document.createElement('tr');
    const dur = fmtDurationExact(row.duration_sec);
    tr.innerHTML = `<td>${fmtTs(row.started_at)}</td><td>${fmtTs(row.ended_at)}</td><td>${dur}</td>`;
    body.appendChild(tr);
  }
}

function renderDestinationSummary(destinations) {
  const body = document.getElementById('destSummaryTable');
  body.innerHTML = '';
  for (const d of destinations) {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${d.label} <span class="chip">(${d.target})</span></td>
      <td>${fmtMs(d.avg_ms)}</td>
      <td>${fmtMs(d.p95_ms)}</td>
      <td>${fmtPct(d.loss_pct)}</td>
      <td>${fmtMs(d.jitter_ms)}</td>
    `;
    body.appendChild(tr);
  }
}

async function loadDestinations() {
  const rows = await api('/api/destinations');
  destinationRows = rows;

  for (const r of rows) {
    if (!destinationDrafts.has(r.id)) {
      destinationDrafts.set(r.id, {
        id: r.id,
        enabled: !!r.enabled,
        max_latency_ms: Number(r.max_latency_ms || 120),
        max_loss_pct: Number(r.max_loss_pct || 40),
      });
    }
  }

  const validIds = new Set(rows.map((r) => r.id));
  for (const k of [...destinationDrafts.keys()]) {
    if (!validIds.has(k)) destinationDrafts.delete(k);
  }

  const list = document.getElementById('destList');
  list.innerHTML = '';

  for (const d of rows) {
    const draft = destinationDrafts.get(d.id) || {
      id: d.id,
      enabled: !!d.enabled,
      max_latency_ms: Number(d.max_latency_ms || 120),
      max_loss_pct: Number(d.max_loss_pct || 40),
    };

    const item = document.createElement('div');
    item.className = 'dest-item';
    item.innerHTML = `
      <div class="dest-row head">
        <div class="dest-name-wrap"><strong>${d.label}</strong></div>
        <button class="dest-enabled-btn ${draft.enabled ? 'enabled' : 'disabled'}" type="button">${draft.enabled ? t('destEnabled') : t('destDisabled')}</button>
        <button class="del dest-remove-btn" type="button">${t('remove')}</button>
        <span class="chip">${d.target}</span>
      </div>
      <div class="dest-row limits">
        <label>${t('maxLatencyLabel')} <input class="dest-max" type="number" min="1" value="${draft.max_latency_ms}" /></label>
        <label>${t('maxLossLabel')} <input class="dest-loss" type="number" min="1" max="100" value="${draft.max_loss_pct}" /></label>
      </div>
    `;

    const toggleBtn = item.querySelector('.dest-enabled-btn');
    toggleBtn.addEventListener('click', () => {
      const cur = destinationDrafts.get(d.id) || draft;
      const next = { ...cur, enabled: !cur.enabled };
      destinationDrafts.set(d.id, next);
      toggleBtn.textContent = next.enabled ? t('destEnabled') : t('destDisabled');
      toggleBtn.classList.toggle('enabled', next.enabled);
      toggleBtn.classList.toggle('disabled', !next.enabled);
    });

    item.querySelector('.dest-max').addEventListener('input', (e) => {
      const cur = destinationDrafts.get(d.id) || draft;
      const v = Number(e.target.value || 120);
      destinationDrafts.set(d.id, { ...cur, max_latency_ms: Math.max(1, v) });
    });

    item.querySelector('.dest-loss').addEventListener('input', (e) => {
      const cur = destinationDrafts.get(d.id) || draft;
      const v = Number(e.target.value || 40);
      destinationDrafts.set(d.id, { ...cur, max_loss_pct: Math.min(100, Math.max(1, v)) });
    });

    item.querySelector('.del').addEventListener('click', async () => {
      await api(`/api/destinations/${d.id}`, { method: 'DELETE' });
      destinationDrafts.delete(d.id);
      await loadDestinations();
      await refresh();
    });

    list.appendChild(item);
  }
}

async function loadConfig() {
  const cfg = await api('/api/config');
  currentLang = cfg.alert_language === 'en' ? 'en' : 'pt';

  document.getElementById('probeInterval').value = cfg.probe_interval_sec;
  document.getElementById('pingTimeout').value = cfg.ping_timeout_sec;
  lowWriteModeState = !!cfg.low_write_mode;
  syncLowWriteToggle();
  document.getElementById('failDown').value = cfg.consecutive_failures_for_down;
  document.getElementById('okUp').value = cfg.consecutive_successes_for_up;
  document.getElementById('qualityDegradedCycles').value = cfg.quality_degraded_cycles || 3;
  document.getElementById('qualityRecoveredCycles').value = cfg.quality_recovered_cycles || 3;
  applyTimezoneUI(cfg.timezone || 'America/Sao_Paulo');

  document.getElementById('telegramEnabled').checked = cfg.telegram_enabled;
  document.getElementById('telegramBootNotify').checked = !!cfg.telegram_boot_notify;
  document.getElementById('telegramToken').value = cfg.telegram_bot_token || '';
  document.getElementById('telegramChatId').value = cfg.telegram_chat_id || '';

  document.getElementById('whatsappEnabled').checked = cfg.whatsapp_enabled;
  document.getElementById('whatsappBootNotify').checked = !!cfg.whatsapp_boot_notify;
  document.getElementById('whatsappPhone').value = cfg.whatsapp_phone || '';
  document.getElementById('whatsappApiKey').value = cfg.whatsapp_apikey || '';

  applyI18nToUi();
}

async function refresh() {
  const range = Number(document.getElementById('rangeSelect').value || 60);
  const currentY = window.scrollY;

  const [summary, timeseries, outages] = await Promise.all([
    api(`/api/summary?minutes=${range}`),
    api(`/api/timeseries?minutes=${range}`),
    api('/api/outages?limit=20'),
  ]);

  statusBadge(summary.status.internet || 'unknown');
  document.getElementById('kpiAvg').textContent = fmtMs(summary.overall.avg_ms);
  document.getElementById('kpiP95').textContent = fmtMs(summary.overall.p95_ms);
  document.getElementById('kpiLoss').textContent = fmtPct(summary.overall.loss_pct);
  document.getElementById('kpiSamples').textContent = summary.overall.samples ?? '--';

  renderDestinationSummary(summary.destinations || []);
  renderChart(timeseries);
  renderOutages(outages);

  window.scrollTo({ top: currentY, left: 0, behavior: 'auto' });
}

function setLanguage(lang) {
  currentLang = lang === 'en' ? 'en' : 'pt';
  applyI18nToUi();
}

function bindLanguageButtons() {
  const ptBtn = document.getElementById('langPtBtn');
  const enBtn = document.getElementById('langEnBtn');

  if (ptBtn) {
    ptBtn.addEventListener('click', async () => {
      setLanguage('pt');
      await api('/api/config', { method: 'POST', body: JSON.stringify({ alert_language: 'pt' }) });
      await loadDestinations();
      await refresh();
    });
  }

  if (enBtn) {
    enBtn.addEventListener('click', async () => {
      setLanguage('en');
      await api('/api/config', { method: 'POST', body: JSON.stringify({ alert_language: 'en' }) });
      await loadDestinations();
      await refresh();
    });
  }
}

function bindSettingsToggle() {
  const section = document.getElementById('settingsSection');
  const openBtn = document.getElementById('toggleSettingsBtn');
  const closeBtn = document.getElementById('closeSettingsBtn');

  const closeModal = () => {
    section.classList.add('hidden');
    document.body.style.overflow = '';
  };

  const openModal = () => {
    section.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
  };

  openBtn.addEventListener('click', openModal);
  closeBtn.addEventListener('click', closeModal);

  section.addEventListener('click', (e) => {
    if (e.target === section) closeModal();
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !section.classList.contains('hidden')) closeModal();
  });
}

async function saveAllSettingsAndDestinations() {
  const cfgPayload = {
    probe_interval_sec: Number(document.getElementById('probeInterval').value),
    ping_timeout_sec: Number(document.getElementById('pingTimeout').value),
    low_write_mode: !!lowWriteModeState,
    consecutive_failures_for_down: Number(document.getElementById('failDown').value),
    consecutive_successes_for_up: Number(document.getElementById('okUp').value),
    quality_degraded_cycles: Number(document.getElementById('qualityDegradedCycles').value),
    quality_recovered_cycles: Number(document.getElementById('qualityRecoveredCycles').value),
    alert_language: currentLang,
    timezone: getSelectedTimezone(),
    telegram_enabled: document.getElementById('telegramEnabled').checked,
    telegram_boot_notify: document.getElementById('telegramBootNotify').checked,
    telegram_bot_token: document.getElementById('telegramToken').value.trim(),
    telegram_chat_id: document.getElementById('telegramChatId').value.trim(),
    whatsapp_enabled: document.getElementById('whatsappEnabled').checked,
    whatsapp_boot_notify: document.getElementById('whatsappBootNotify').checked,
    whatsapp_phone: document.getElementById('whatsappPhone').value.trim(),
    whatsapp_apikey: document.getElementById('whatsappApiKey').value.trim(),
  };

  await api('/api/config', { method: 'POST', body: JSON.stringify(cfgPayload) });

  const updates = destinationRows.map((d) => {
    const draft = destinationDrafts.get(d.id) || {};
    return api(`/api/destinations/${d.id}`, {
      method: 'PUT',
      body: JSON.stringify({
        enabled: !!draft.enabled,
        max_latency_ms: Math.max(1, Number(draft.max_latency_ms || d.max_latency_ms || 120)),
        max_loss_pct: Math.min(100, Math.max(1, Number(draft.max_loss_pct || d.max_loss_pct || 40))),
      }),
    });
  });

  await Promise.all(updates);
  applyI18nToUi();
  await loadDestinations();
  await refresh();
  alert(t('cfgSaved'));
}

function bindForms() {
  document.getElementById('addDestForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const label = document.getElementById('destLabel').value.trim();
    const target = document.getElementById('destTarget').value.trim();
    const maxLatency = Number(document.getElementById('destMaxLatency').value || 120);
    const maxLoss = Number(document.getElementById('destMaxLoss').value || 40);
    if (!label || !target) return;
    await api('/api/destinations', {
      method: 'POST',
      body: JSON.stringify({
        label,
        target,
        enabled: true,
        max_latency_ms: Math.max(1, maxLatency),
        max_loss_pct: Math.min(100, Math.max(1, maxLoss)),
      }),
    });
    document.getElementById('destLabel').value = '';
    document.getElementById('destTarget').value = '';
    document.getElementById('destMaxLatency').value = '';
    document.getElementById('destMaxLoss').value = '';
    await loadDestinations();
    await refresh();
  });

  document.getElementById('cfgForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    await saveAllSettingsAndDestinations();
  });

  document.getElementById('saveAllBtn').addEventListener('click', async () => {
    await saveAllSettingsAndDestinations();
  });

  document.getElementById('testTelegramBtn').addEventListener('click', async () => {
    await saveAllSettingsAndDestinations();
    await api('/api/test-notification', { method: 'POST', body: JSON.stringify({ channel: 'telegram' }) });
    alert(t('testSent'));
  });

  document.getElementById('testWhatsappBtn').addEventListener('click', async () => {
    await saveAllSettingsAndDestinations();
    await api('/api/test-notification', { method: 'POST', body: JSON.stringify({ channel: 'whatsapp' }) });
    alert(t('testSent'));
  });

  document.getElementById('lowWriteToggleBtn').addEventListener('click', () => {
    lowWriteModeState = !lowWriteModeState;
    syncLowWriteToggle();
  });

  document.getElementById('rangeSelect').addEventListener('change', refresh);
}

(async function init() {
  bindSettingsToggle();
  bindLanguageButtons();
  bindTimezoneSelector();
  bindForms();
  await Promise.all([loadConfig(), loadDestinations()]);
  await refresh();
  setInterval(refresh, 10000);
})();
