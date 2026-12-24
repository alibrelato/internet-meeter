# Security Policy

## Supported versions

This project is maintained on `main`.
Security fixes are applied to latest code.

## Reporting a vulnerability

Do **not** open public issue for security vulnerability.

Report privately to maintainer with:

- short summary
- impact
- reproduction steps
- suggested fix (if available)

Response target:

- first response: up to 7 days
- status update: every 14 days while issue open

## Secret handling rules

- Never commit real tokens, API keys, chat IDs, phone numbers, or credentials.
- Keep runtime secrets in local app config only (SQLite DB on target host).
- Never publish `data/internet_meter.db`, `*.db`, `*.sqlite`, or logs with sensitive payloads.

## Hardening checklist for operators

- Keep OS/packages updated.
- Restrict network exposure (LAN-only when possible).
- Use firewall rules for port `8080`.
- Enable low write mode on SD-card deployments.
- Backup DB before upgrades.
