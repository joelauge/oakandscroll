# Oak & Scroll

Personal-finance spreadsheet templates for Excel and Google Sheets — oakandscroll.com.

- `site/` — website source (static). `./publish.sh` copies the public part to `docs/`, which GitHub Pages serves.
- `worker/` — Cloudflare Worker for `/api/*` (downloads from KnowDrive, newsletter).
- `catalog/` — the 1,000-template catalog and its build script.
- `engine/` — the .xlsx template generator.
