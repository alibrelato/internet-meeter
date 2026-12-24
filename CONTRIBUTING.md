# Contributing

Thanks for contributing.

## Ground rules

- Keep changes small and focused.
- Do not commit secrets or personal data.
- Keep PT/EN UI text parity when editing labels/messages.
- Preserve low-resource behavior (Raspberry Pi friendly).

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Before opening PR

Run minimum checks:

```bash
python3 -m py_compile app.py
node --check static/app.js
```

Then verify manually:

- dashboard loads (`/`)
- health endpoint returns OK (`/health`)
- settings save works
- destination CRUD works
- PT/EN switch updates UI strings

## Pull request checklist

- [ ] No secrets in code, docs, screenshots, logs, or DB files
- [ ] `.gitignore` still protects runtime data
- [ ] README updated if behavior changed
- [ ] Backward compatibility considered for existing DBs
- [ ] Feature tested on low-power target when relevant
