# Internet Meeter

Painel web simples para monitorar qualidade de internet em tempo real, com foco em uso doméstico/pequeno escritório e hardware leve (ex.: Raspberry Pi).

Projeto pensado para ser fácil de instalar e operar, mesmo por quem não é técnico.

---

## O que ele faz

- Monitora múltiplos destinos (IP/host) por ping.
- Detecta **queda de internet** com regra de falhas/sucessos consecutivos.
- Detecta **degradação de qualidade** por destino usando limites próprios:
  - latência máxima por destino (`max latency`)
  - perda máxima por destino (`max loss`)
- Mostra painel web com:
  - status atual
  - latência média / P95 / perda
  - gráfico por destino
  - histórico de quedas
- Envia alertas por:
  - Telegram
  - WhatsApp (CallMeBot)
- Suporte PT/EN na interface.
- Modo **low write** para reduzir escrita em SD (recomendado para Raspberry Pi).

---

## Stack

- Python 3
- Flask
- SQLite
- Chart.js

---

## Requisitos

- Linux (recomendado: Raspberry Pi OS)
- Python 3.9+
- `iputils-ping`
- Git

Instalar dependências de sistema:

```bash
sudo apt-get update
sudo apt-get install -y git python3 python3-venv python3-pip iputils-ping
```

---

## Instalação rápida (Raspberry Pi)

> Troque `SEU_USUARIO` se necessário.

```bash
cd /home/SEU_USUARIO
git clone https://github.com/SEU_USUARIO/internet-meeter.git
cd internet-meeter

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python app.py
```

Acesse no navegador:

- local: `http://127.0.0.1:8080`
- rede local: `http://IP_DO_RASPBERRY:8080`

Para descobrir IP:

```bash
hostname -I
```

---

## Instruções para agente de IA (instalação e configuração automática)

Use este bloco quando a instalação for feita por agente (Hermes, Claude Code, etc.).

### Objetivo do agente

- Instalar e iniciar Internet Meeter no Raspberry.
- Configurar serviço automático (`systemd`).
- Validar API e painel.
- Configurar notificações sem vazar segredos em logs públicos.

### Regras obrigatórias

1. Nunca commitar token/chave/telefone/chat_id em repositório.
2. Não sobrescrever banco existente sem confirmação explícita.
3. Antes de restart de serviço, informar ação para usuário.
4. Após qualquer alteração, validar com `/health`.
5. Se falhar, coletar erro real (`systemctl status` + `journalctl`) e reportar.

### Sequência mínima (runbook)

```bash
# 1) dependências
sudo apt-get update
sudo apt-get install -y git python3 python3-venv python3-pip iputils-ping

# 2) código
cd /home/pi
git clone https://github.com/SEU_USUARIO/internet-meeter.git
cd internet-meeter

# 3) ambiente python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4) teste rápido da app
python app.py &
sleep 3
curl -fsS http://127.0.0.1:8080/health
pkill -f "python app.py" || true
```

### Criar serviço e subir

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

### Configurar via API (sem UI)

```bash
# exemplo: idioma, timezone, low write
curl -fsS -X POST http://127.0.0.1:8080/api/config \
  -H 'Content-Type: application/json' \
  --data-binary '{
    "alert_language": "pt",
    "timezone": "America/Sao_Paulo",
    "low_write_mode": true
  }'

# exemplo: criar destino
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

### Checklist final do agente

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/api/config
curl -fsS http://127.0.0.1:8080/api/destinations
systemctl is-active internet-meeter.service
```

---

## Subir como serviço (iniciar automático)

Crie serviço `systemd`:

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

> Se seu usuário não for `pi`, altere `User`, `Group` e caminhos.

Ativar serviço:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now internet-meeter.service
sudo systemctl status internet-meeter.service
```

Teste health:

```bash
curl -s http://127.0.0.1:8080/health
```

---

## Rotação de logs (recomendado)

Instalar política de logrotate incluída no projeto:

```bash
sudo cp deploy/internet-meeter.logrotate /etc/logrotate.d/internet-meeter
sudo logrotate -d /etc/logrotate.d/internet-meeter
```

Log principal:

- `/var/log/internet_meeter/meeter.log`

Ver logs ao vivo:

```bash
tail -f /var/log/internet_meeter/meeter.log
```

---

## Configuração inicial no painel

1. Abra `Configurações`.
2. Em **Destinos monitorados**, adicione seus hosts (ex.: gateway, DNS público, site crítico).
3. Para cada destino, ajuste:
   - `max latency (ms)`
   - `max loss (%)`
4. Configure Telegram e/ou WhatsApp (opcional).
5. Em **Proteção de escrita**, habilite **low write** se estiver em Raspberry/SD.
6. Clique **Save** (canto superior direito do modal).

---

## Telegram do zero (bot + Chat ID) — passo a passo

### 1) Criar bot com BotFather

1. No Telegram, procure por `@BotFather`.
2. Abra conversa e envie: `/start`
3. Envie: `/newbot`
4. Escolha um nome para o bot (ex.: `Internet Meeter Alertas`).
5. Escolha um username terminando em `bot` (ex.: `internet_meeter_alert_bot`).
6. O BotFather vai retornar um **token** (formato parecido com `123456789:ABC...`).

Esse token vai no campo **Bot Token** do Internet Meeter.

---

### 2) Permitir que bot te encontre

No Telegram, procure seu bot (pelo username) e clique em **Start**.

Sem esse passo, muitas vezes o Telegram não entrega mensagens para chat privado.

---

### 3) Descobrir Chat ID (pessoa)

Com token em mãos, rode no terminal:

```bash
curl -s "https://api.telegram.org/botSEU_TOKEN/getUpdates"
```

No JSON de resposta, procure:

- `"chat": { ... "id": 123456789 ... }`

Esse número é seu **Chat ID** para conversa privada.

> Se vier `"result": []`, envie qualquer mensagem para o bot e rode comando de novo.

---

### 4) Descobrir Chat ID (grupo)

Se quiser alertar em grupo:

1. Crie grupo no Telegram.
2. Adicione seu bot ao grupo.
3. Envie uma mensagem no grupo (ex.: `teste alerta`).
4. Rode de novo:

```bash
curl -s "https://api.telegram.org/botSEU_TOKEN/getUpdates"
```

No JSON, o `chat.id` do grupo costuma ser **negativo** (ex.: `-1001234567890`).

Use esse valor no campo **Chat ID**.

---

### 5) Testar envio Telegram

```bash
curl -s -X POST "https://api.telegram.org/botSEU_TOKEN/sendMessage" \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"SEU_CHAT_ID","text":"Teste Internet Meeter"}'
```

Se retornar `"ok": true`, está certo.

---

## WhatsApp do zero (CallMeBot) — passo a passo

> O projeto usa CallMeBot para envio WhatsApp.

### 1) Ativar API no seu número

No WhatsApp do número que receberá alertas, envie para o contato oficial do CallMeBot:

- número: `+34 644 56 94 87`
- mensagem: `I allow callmebot to send me messages`

Depois disso, você recebe instruções e sua **API key**.

> Se esse número/mensagem mudar, use as instruções oficiais:
> https://www.callmebot.com/blog/free-api-whatsapp-messages/

---

### 2) Identificar dados para o painel

No Internet Meeter, preencher:

- **Telefone (com DDI)**: só números (ex.: `5511999999999`)
- **API Key**: chave recebida do CallMeBot

---

### 3) Testar envio WhatsApp

```bash
curl -G "https://api.callmebot.com/whatsapp.php" \
  --data-urlencode "phone=5511999999999" \
  --data-urlencode "text=Teste Internet Meeter" \
  --data-urlencode "apikey=SUA_API_KEY"
```

Se retornar `Message queued`, está certo.

---

## Alerta por canal + notificação ao ligar

Na área de configuração:

- Telegram:
  - `Ativar Telegram`
  - `Notificar quando equipamento ligar`
  - botão `Testar alerta` abaixo do Chat ID (testa só Telegram)
- WhatsApp:
  - `Ativar WhatsApp`
  - `Notificar quando equipamento ligar`
  - botão `Testar alerta` abaixo da API Key (testa só WhatsApp)

### Regra da notificação ao ligar

Para evitar alerta repetido em todo restart de serviço:

- envia alerta só quando detecta **novo boot real do sistema**
- restart do `internet-meeter.service` no mesmo boot **não envia**
- na primeira execução após atualização de feature, sistema só grava marcador e não envia alerta histórico

### Formato da mensagem ao ligar (PT)

```text
Equipamento ligado
- nome do equipamento: <hostname>
- ligado em: <dd/mm/aaaa hh:mm:ss>
- rede (interface/ip): <interface> <ip>
- status do tailscale: <online|offline|not_installed> (<ip, se houver>)
```

> Observação: se o relógio ainda estiver sincronizando após ligar, o envio pode levar até ~3 minutos para garantir horário correto.

---

## Quedas recentes (duração humana)

A coluna de duração mostra formato legível para pessoa comum, por exemplo:

- `34m 40s`
- `1h 02m 09s`

---

## Modo low write (importante)

Quando habilitado, o sistema reduz agressividade de escrita para proteger SD:

- força `probe_interval_sec >= 10`
- limita `history_hours <= 24`

Recomendado para Raspberry com cartão SD.

---

## Atualizar sem perder configurações

As configurações e histórico ficam no banco SQLite (`data/internet_meter.db`).

Atualização comum:

```bash
cd /home/pi/internet-meeter
git pull
source .venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart internet-meeter.service
```

Verificar:

```bash
systemctl is-active internet-meeter.service
curl -s http://127.0.0.1:8080/health
```

---

## Backup e restore do banco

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
cp backup/SEU_BACKUP.db data/internet_meter.db
sudo systemctl start internet-meeter.service
```

---

## Solução de problemas

### Serviço não sobe

```bash
sudo systemctl status internet-meeter.service
journalctl -u internet-meeter.service -n 100 --no-pager
```

### Porta ocupada

```bash
ss -ltnp | grep 8080
```

### API responde mas painel vazio

- force refresh (`Ctrl+F5`)
- cheque console do navegador
- cheque logs:

```bash
tail -n 100 /var/log/internet_meeter/meeter.log
```

### Notificação não chega

1. Clique `Testar alerta` no painel.
2. Veja logs:

```bash
tail -n 100 /var/log/internet_meeter/meeter.log
```

3. Telegram:
   - confirme Bot Token e Chat ID
   - confirme que clicou `Start` no bot
4. WhatsApp:
   - confirme telefone com DDI
   - confirme API key
   - confirme que ativou CallMeBot no número correto

---

## Variáveis de ambiente

- `HOST` (default: `0.0.0.0`)
- `PORT` (default: `8080`)
- `INTERNET_METER_DB` (default: `./data/internet_meter.db`)

---

## Endpoints úteis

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

## Segurança para repositório público

- **Não publique tokens/chaves reais** (Telegram, WhatsApp).
- Não faça commit de banco de dados pessoal.
- O projeto já ignora `data/` e arquivos `.db` no `.gitignore`.
- Leia também: [`SECURITY.md`](SECURITY.md)

### Arquivos úteis para público

- Exemplo de variáveis: [`.env.example`](.env.example)
- Guia de contribuição: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Política de segurança: [`SECURITY.md`](SECURITY.md)

---

## Versão em inglês

Veja também: [`README.en.md`](README.en.md)

---

## Licença

MIT (arquivo `LICENSE`).
