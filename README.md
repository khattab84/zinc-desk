# CYPRO METAL — Zinc Desk
Static dashboard (GitHub Pages) + daily GitHub Action that refreshes `data/*.json`.

1. Push this folder to a repo → Settings → Pages → Deploy from branch `main` / root.
2. Actions → *daily-update* → Run workflow once to test (check the log for `WARN` lines).
3. Fonts: Cabinet Grotesk loads from Fontshare. DIN Next LT Arabic is licensed: put `DINNextLTArabic-Regular.woff2` and `DINNextLTArabic-Bold.woff2` in `assets/fonts/`.
4. `data/fundamentals.json` (ILZSG, forecasts, drivers with `u`/`d` source link+date) is edited by hand after each ILZSG release; items older than their limit show "Need to be updated".
5. `data/status.json` is written by the Action; a failed/changed source page turns the top banner on.
Price source: LME official prices via westmetall.com (check their terms of use). News: headlines + links only.
