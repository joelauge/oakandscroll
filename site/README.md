# oakandscroll.com: static site

Plain HTML, CSS and vanilla JS. No build step and no framework. The site is hosted on
**GitHub Pages**, with **Cloudflare** in front for DNS and CDN, and a **Cloudflare Worker**
(`../worker/`) serving `/api/*`.

```
site/
  index.html  templates.html  template.html?slug=…  collections.html  about.html  404.html
  journal/    index + 3 articles
  assets/     css/site.css, js/{site,home,library,product,collections}.js,
              logo*.svg, mark*.svg, favicon.svg, img/{og.png,apple-touch-icon.png,icon-512.png}, brand.md
  data/       catalog.json, collections.json   (12-item sample until the catalog lands)
  previews/   <slug>.png (optional) + manifest.json
  partials/   header.html, footer.html          (source for scripts/partials.py)
  scripts/    sync_catalog.py, partials.py, build_brand.py, render_raster.py
  CNAME  .nojekyll  robots.txt  sitemap.xml  DESIGN_NOTES.md
worker/       Cloudflare Worker for /api/download/<slug> and /api/subscribe
```

## Run locally

```bash
cd site && python3 -m http.server 8765    # http://127.0.0.1:8765
```
`/api/*` is not available locally unless you also run the Worker (`cd worker && npx wrangler dev`).
Python's server does not serve `404.html` for missing paths; GitHub Pages does.

## Data

The library reads `/data/catalog.json` (`{generated, count, items: [...]}`, or a bare array) and
`/data/collections.json`. Item schema:

```json
{"rank":1,"slug":"zero-based-budget","name":"…","collection":"budgeting","archetype":"Planner",
 "summary":"…","region":"Global","price_usd":14,"sheets":["Start Here","…"],
 "gsheet_copy_url":"(optional)","etsy_url":"(optional)"}
```

When the catalog agent's files exist, run:

```bash
python3 scripts/sync_catalog.py      # reads ../catalog/portfolio1000.json + collections.json
```
This slims them into `data/`, regenerates `sitemap.xml` (static pages plus one URL per template) and
writes `previews/manifest.json` from the PNGs in `previews/`. A template whose slug is in the manifest
shows `/previews/<slug>.png`; the rest get a generated SVG ledger placeholder (no 404 probing).
Proof-bar counts on the home page are computed from the catalog, so they stay current.

## Editing shared chrome

Header and footer are inlined in every page between `<!-- @header -->` and `<!-- @footer -->` markers.
Edit `partials/*.html`, then run `python3 scripts/partials.py`. This is optional tooling; the committed
HTML is what's served.

Brand SVGs are generated from Instrument Serif outlines by `scripts/build_brand.py`; raster icons and
the OG card by `scripts/render_raster.py` (Playwright). See `assets/brand.md`.

## Deploy

### 1. GitHub Pages (static site)
1. Push the **contents of `site/`** to the publishing root of the repo (either the repo root of a
   dedicated repo, or a `/docs` folder, or a `gh-pages` branch).
2. Repo, then **Settings → Pages**: Source = *Deploy from a branch*, pick the branch and folder.
3. Custom domain: `oakandscroll.com` (already in the `CNAME` file). `.nojekyll` disables Jekyll so
   every file is served as-is. `404.html` uses root-absolute asset paths, so it renders at any depth.
4. After DNS resolves, tick **Enforce HTTPS** (set Cloudflare SSL to *Full* first; see below).

### 2. Cloudflare DNS / CDN
1. Add the `oakandscroll.com` zone to Cloudflare and switch the registrar's nameservers.
2. DNS records (proxied, orange cloud):
   - `A @ 185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` (GitHub Pages)
   - `CNAME www <your-github-user>.github.io`
3. SSL/TLS mode: **Full** (GitHub serves a valid certificate for the custom domain).
   If GitHub cannot issue its certificate while proxied, set the records to *DNS only* until
   the certificate is issued, then turn the proxy back on.
4. Optional: a redirect rule `www.oakandscroll.com/*` → `https://oakandscroll.com/$1` (301).
5. Optional caching: Cache Rule for `/assets/*` with a long Edge TTL; leave HTML at default.

### 3. Cloudflare Worker (`/api/*`)
```bash
cd worker
npm install
npx wrangler login
npx wrangler kv namespace create SUBSCRIBERS      # paste the id into wrangler.toml
npx wrangler secret put KNOWDRIVE_TOKEN           # KnowDrive bearer token, never committed
# edit wrangler.toml: KNOWDRIVE_BASE (and KNOWDRIVE_PREFIX if the folder differs)
npx wrangler deploy
```
`wrangler.toml` binds the Worker to the routes `oakandscroll.com/api/*` and `www.oakandscroll.com/api/*`.
Cloudflare runs the Worker for those paths; all other paths fall through to GitHub Pages.
Check with `curl -i https://oakandscroll.com/api/health`.

## Downloads

Buttons on `template.html` link to `/api/download/<slug>` (the Sheets button adds `?for=sheets`, which
the Worker ignores; it serves the same .xlsx). The Worker:
- validates the slug (`^[a-z0-9-]+$`)
- fetches `oakandscroll/templates/<slug>.xlsx` from KnowDrive with `Authorization: Bearer $KNOWDRIVE_TOKEN`
- caches the bytes at the edge for an hour, keyed on the public URL
- streams the file back with `Content-Type` xlsx and `Content-Disposition: attachment; filename="<slug>.xlsx"`.

All upstream specifics live in one function, `knowDriveRequest()` in `worker/src/index.js`.

## Newsletter

The form on the home page POSTs JSON `{email, source}` to `/api/subscribe`. The Worker validates the
address, checks the Origin header and stores `email:<address>` in the `SUBSCRIBERS` KV namespace. It
returns the same response for new and existing addresses, so the endpoint does not reveal who is subscribed.

## Open TODOs
- **TODO(knowdrive):** confirm the exact KnowDrive REST endpoint in `knowDriveRequest()`.
  It currently assumes `GET {KNOWDRIVE_BASE}/v1/files/content?path=<path>` returning raw bytes.
- **TODO(checkout):** paid templates are currently downloadable by anyone who knows the URL. Before
  launch, add checkout (Stripe, Lemon Squeezy, Shopify or similar) and have the Worker verify a
  signed, expiring purchase token before streaming.
- **TODO(newsletter):** connect an email provider, add double opt-in, and add a Cloudflare rate-limit
  rule on `/api/subscribe`.
- **TODO(etsy):** set `etsy_url` per template in the catalog, or the shop URL in `template.html`
  (it currently links to etsy.com).
- **TODO(previews):** drop `<slug>.png` files (800×600 or 4:3) into `previews/` and re-run `sync_catalog.py`.
- **TODO(seo):** template pages are client-rendered from `?slug=`. For best indexing at 1,000 templates,
  consider pre-rendering `templates/<slug>.html` with a small generator script; the sitemap already lists each one.
- **TODO(legal):** add Terms, Privacy and Refund pages before taking payments.
