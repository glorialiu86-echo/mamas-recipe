# Mama’s Recipe

**Come for the recipes. Stay for the love.**

我可能永远学不会妈妈的拿手菜。可只要有人记下来，世界另一头的一家人也能尝到我小时候的味道。

A noncommercial, self-hostable family cookbook. Each household keeps an album. Each dish credits the person who makes it. The recorder writes one line about what makes them proud. Ask before recording and again before sharing. Keep the cook’s words, even when measurements are unknown.

## Run locally

Use Python 3.13. The local setting is for loopback development only.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
export LOCAL_DEV=1
python manage.py migrate
python manage.py runserver 127.0.0.1:8765
```

Open [the interview](http://127.0.0.1:8765/start/). Copy the [English](static/interview.txt) or [Chinese](static/interview-zh.txt) instructions into an ordinary new chat. After the family agrees, answer in everyday language. Ask for a draft at any time. Paste the whole reply or upload its text file. Review it with the cook, write your own line of pride and save privately. Add a complete updated document later, keeping each version. No extensions, agent, API key or knowledge of the file format required. A second household can leave a Star, share a recreation, raise a clarification or propose a variation. Use separate browser profiles. No demo families are seeded.

A family can request private correspondence from a public recipe. The other family sees a preset reason and decides whether to accept. Only then can the two managers exchange asynchronous letters. No presence indicators, read receipts or instant chat. Private mail is excluded from recipe exports and machine translation.

## Check the release

```sh
python -m playwright install chromium
python manage.py collectstatic --noinput
python manage.py makemigrations --check --dry-run
python manage.py test kitchen.tests kitchen.test_mail kitchen.browser
python ops/smoke.py
ruff check album kitchen ops
```

Browser tests use throwaway households and a simulated provider. The smoke test creates a temporary database, verifies a backup restore, then runs Gunicorn on loopback with production settings and a simulated TLS proxy header.

- [Protocol and content permissions](docs/protocol.md) · [External interview skill](static/SKILL.md)
- [Deployment and recovery](docs/operations.md)
- [MIT license for software](LICENSE). Family content stays outside the repository. Never commit photos, notes, secrets or production data.

The editor supports Chinese and English. Core browsing labels also support Spanish, Italian, French, Japanese, Portuguese, German and Korean. Other labels fall back to English. Public pages prefer a family-reviewed translation in the visitor’s language, then use an installed browser translator if available. Otherwise they show the original. BYOK is optional and requires a browser-accessible HTTPS chat completions provider. The browser asks before sending interview notes to that provider. Keys are never needed for recording by hand.

## Contribute

Open a focused issue or pull request with reproduction steps and tests. Keep feedback kind and specific. Do not publish personal information. Preserve provenance, positive-only recognition, consent and original measurements. Use the in-site report form for family content concerns.
