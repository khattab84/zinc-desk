# CYPRO METAL — Zinc Desk
Static dashboard (GitHub Pages) + daily GitHub Action that refreshes `data/*.json`.

1. Push this folder to a repo → Settings → Pages → Deploy from branch `main` / root.
2. Actions → *daily-update* → Run workflow once to test (check the log for `WARN` lines).
3. Fonts: Cabinet Grotesk loads from Fontshare. DIN Next LT Arabic is licensed: put `DINNextLTArabic-Regular.woff2` and `DINNextLTArabic-Bold.woff2` in `assets/fonts/`.
4. `data/fundamentals.json` (ILZSG, forecasts, drivers with `u`/`d` source link+date) is edited by hand after each ILZSG release; items older than their limit show "Need to be updated".
5. `data/status.json` is written by the Action; a failed/changed source page turns the top banner on.
Price source: LME official prices via westmetall.com (check their terms of use). News: headlines + links only.

## Alerts and Egypt section
- Each run writes `data/alerts.json` and sends NEW alerts as a GitHub Issue that @mentions you (GitHub emails you / pushes to the GitHub mobile app).
- Optional Telegram push: create a bot with @BotFather, add repository secrets `TG_TOKEN` and `TG_CHAT`.
- Rules live in `scripts/update.py` (daily move >=2%, LME stocks +-5%, cash/3M flip, 30-reading high/low, USD/EGP +-1%, source down, Egypt/Suez/tariff news).
- USD/EGP from open.er-api.com (free; attribution: "Rates by Exchange Rate API").
- Import calculator: you enter premium, freight, insurance, duty and VAT; nothing is assumed.

## Email and WhatsApp notifications
Recipient addresses, phone numbers and keys are **never stored in the repo** (it is public). Create them under Settings → Secrets and variables → Actions → New repository secret:

| Secret | Meaning |
|---|---|
| `ALERT_EMAIL_TO` | recipient email |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS` | SMTP login (e.g. Gmail `smtp.gmail.com` / `465` with an App Password) |
| `MAIL_FROM` | optional sender (defaults to `SMTP_USER`) |
| `WA_TO` | WhatsApp number in international format, e.g. `+20XXXXXXXXXX` |
| `CALLMEBOT_APIKEY` | key received from the CallMeBot bot (free, personal use) |

- Daily digest (email + WhatsApp) with the 06:00 UTC run. Instant message only for new **high** alerts. Items without secrets are skipped silently.
- Test: Actions → daily-update → Run workflow → tick "Send a TEST email + WhatsApp now".

## News classification
`scripts/classify.py` decides each headline's group (zinc / other metals / Egypt / shipping), tags (China, Africa) and the bilingual "relevance to zinc" note. Edit its word lists to tune; items matching nothing are dropped. Headlines stay in their original language (no translation service is used).
