# Oak & Scroll: fixes for round-1 critiques

Date: 9 December 2026. Sources: `critic_design_r1.md`, `critic_conversion_r1.md`, plus three owner decisions that arrived during the work:
1. Add a "Personal Finance Tools" descriptor to the header lockup.
2. Sell on Etsy only, so the site has no checkout.
3. The Etsy shop is `oakandscrollstudio`.

Evidence: screenshots at 1440 and 390 are in `critique/r2/` (`*-fold.png`, `*-full.png`, `menu-open-m.png`, `hover-card-d.png`). The scripts that produced them are `critique/r2/shoot_r2.py` and `critique/r2/axe_r2.py`.

Final checks:
- No console errors and no horizontal overflow on any of the 15 pages, at either width.
- axe-core (WCAG 2.1 A/AA plus best-practice) finds **0 violations** across 14 pages at both widths.
- An internal-link crawl of 1,025 HTML files found 0 broken links.
- `publish.sh` has been run and `docs/` is current.

## Purchase path (final: Etsy)
- Every product page's primary button reads **"Buy on Etsy — $NN"**. It links to the item's `etsy_url` from the catalog when one exists. Otherwise it links to `ETSY_SHOP_URL = https://www.etsy.com/shop/oakandscrollstudio`, set in `scripts/sync_catalog.py` with a TODO.
- The line under the button reads: "Sold through Etsy — instant digital download after purchase, Etsy's buyer protection applies. If a template doesn't work as described, we fix it."
- A sticky buy bar appears on screens under 960px.
- The site does not serve paid files. The `/checkout.html` and `/thanks.html` pages were built, then removed after owner decision 2.
- **Worker** (`worker/src/index.js`), kept for free samples and later use:
  - `/api/download/<slug>` needs a signed, expiring link: `?e=&t=`, where `t` is HMAC-SHA256 over `slug.e` using `env.DOWNLOAD_SIGNING_KEY`. A bad token returns 403, an expired one 410. Signature comparison is constant-time.
  - Slugs listed in `FREE_SLUGS` stay open.
  - `/api/admin/sign` (Bearer `ADMIN_TOKEN`) mints links.
  - `/api/subscribe` now requires a consent-version id, keeps a CASL consent record, and accepts an optional slug.
  - All of this was tested with a Node harness: no token, free slug, bad admin token, valid link, wrong slug, tampered token, expired link, subscribe without consent, and subscribe with consent.
- `wrangler.toml` documents the new secrets and the `FREE_SLUGS` variable.
- The refund, terms and privacy pages say that Etsy handles payment, tax, delivery and refunds, and that we add a **fix-it promise**: we fix the file, or refund through Etsy if we can't.

## Product visuals
- `assets/js/art.js` draws the generated SVG dashboards. It has 12 archetype-matched layouts:
  - budget bars
  - debt payoff curve
  - net-worth stacked area
  - sinking-fund progress
  - amortization table and curve
  - take-home-pay waterfall
  - growth projection
  - transaction ledger
  - event budget
  - allocation donut
  - bill calendar
  - side-business revenue vs expenses
- Each dashboard is seeded by slug and uses the item's own categories, goals or line items from the catalog. Each one has a spreadsheet frame (column letters, KPI tiles, sheet tabs taken from the real sheet list) and is labelled "example figures". The same code runs in Node at build time and in the browser.
- **Real renders:** the engine wrote 100 slug-named PNGs to `templates/previews/catalog/`. The sync copies them to `site/previews/` and lists them in the manifest. Those 100 templates show the real Dashboard sheet on their cards, product pages, `og:image` and JSON-LD `image`. The other 900 use the generated art, and their JSON-LD has no image. The engine's 6 sample PNGs whose names are not slugs are ignored.

## SEO
- `scripts/sync_catalog.py` now writes:
  - 1,000 static pages at `/templates/<slug>/`. Each has its own title, meta description, canonical, OG and product price meta. Each also has Product JSON-LD (offer pointing at Etsy, seller) and a BreadcrumbList.
  - 10 topic pages and 2 region hub pages at `/collections/<slug>/`, with CollectionPage and ItemList JSON-LD.
  - `sitemap.xml` with 1,023 URLs.
- All internal links (cards, journal, collections) now point to `/templates/<slug>/`.
- `template.html?slug=` redirects known slugs. For unknown slugs it shows a not-found state with a search box and three popular cards. `404.html` does the same.
- The home page has FAQPage JSON-LD.

## Proof and trust (nothing fabricated)
- **Proof band** under the hero shows only verifiable facts: 1,000 templates, each with a Start Here sheet; 1 file for both apps; sold on Etsy with buyer protection; 0 macros. It also has a "Built near Toronto by Joel Augé" byline with a JA monogram.
- **Published checks table** replaces the decorative rings. It shows the debt and zero-based worked examples by hand and recomputed: $2,090.48 / $2,870.50 / $780.02, months 26 and 25, and $0 left to assign. I recomputed these myself in a script at full precision. (With per-month cent rounding, avalanche comes to $2,090.49, so the published figures are the full-precision ones.)
- **Founder sections** on the home page and About use a typographic JA seal; no photo. The copy is factual and in the third person, with an HTML comment asking the owner to review it.
- **REVIEWS SLOT** comments on the home page and every product page say to use real, linked reviews only.

## Data, bugs and labels
- Raw enums are gone everywhere:
  - archetype codes become human labels (Budget, Event budget, Savings goal, Side business, Net worth…)
  - region codes become Works anywhere / Canada / United States
  - the "Format" filter is renamed "Type"
- Region is now its own axis:
  - Items the catalog files under canada/usa are re-filed by topic (calculators by `calc_type`).
  - A new **Take-Home Pay & Tax** collection holds them.
  - Built for Canada and Built for the US hub pages exist.
  - The library has a segmented region switch.
  - Old `?collection=canada` and `?region=Canada` URLs still work.
- The UK footer link is removed. Unknown filter values in a URL now show a notice ("We have no templates for United Kingdom yet") and an empty state with collection suggestions and Clear all. The broken footer `?region=Canada` link is fixed.
- Search normalisation now gives matching counts for:
  - 401(k) and 401k: 33 each
  - paycheque and paycheck: 87 each
  - excel: 1,000, and "budget excel": 391
  - Short terms such as "us" match whole words only.
- Catalog clean-up at sync time: summary casing (Canadian, RDSP, CPP, EI, CE, OT, FIRE, US service/families, PCS, E&O, ABLE), and 40 duplicate summaries made distinct using the catalog's audience field.
- Static fallbacks now come from the data (1,000 templates, the collection tiles and rows). "Five ledgers" is replaced by "Every household question, its own ledger." "Every worksheets" is gone.
- Journal:
  - The broken links are fixed (debt-snowball-avalanche-planner, tfsa-contribution-room-tracker, and the RRSP vs TFSA Calculator).
  - The product names are corrected (Zero-Based Budget).
  - The unverifiable "turns green at zero" claim is removed.
  - Each article has an inline product card mid-article and a publication date.
  - The journal index has dates and small chart glyphs.
- Product page:
  - collection and region chips that link to their hubs
  - a "What you receive" list
  - compatibility details (Excel 2016+, which matches the engine's classic-function set; Sheets via import; Numbers not supported)
  - the licence link
  - a "not financial advice" line
  - better sheet notes
  - "You enter" and "It calculates" lists from the catalog
  - a 4-item FAQ
  - "Pairs well with" now shows complements (a budget pairs with sinking funds, debt and a tracker) instead of near-duplicates
  - bundle contents with a "You save $X" line when every component is known; the Budget Starter Bundle shows its parts adding to $55 against $34
  - the "Also on Etsy" link to etsy.com is removed

## Design
- Italic accents now appear only on page H1s, the closing CTA and the footer statement. Section H2s and article titles are plain roman.
- Collection grid:
  - the permanent dark tile is gone (only "The full library" tile is dark)
  - titles align at a fixed offset and counts sit at the bottom
  - each tile has a collection glyph and its question
  - on mobile the grid becomes a horizontal scroll-snap row
- Page ending: a closing CTA band ("Find the ledger for this month's question", from $7) with real art. After it comes a light newsletter band, so the page no longer ends in about 900px of black.
- Mobile:
  - an HTML mini-ledger at 14px replaces the 8px SVG
  - the hero checkmarks are tighter
  - the open menu shows the CTA and the email address
  - the checks table scrolls inside itself
- The step art now uses fixed 120×80 boxes that start at x=0, so the icons share a left edge.
- The section-head lede aligns to the baseline.
- Card hover: 3px lift, oak-light border, shadow, and an arrow on the title.
- Fonts: the font stylesheet is preloaded, and a size-adjusted Georgia fallback face reduces the swap shift.
- Footer has four columns (Library, Company, Help, Legal), an Etsy shop link, and "Ontario, Canada" with a `<!-- TODO legal entity -->` comment.
- **Owner lockup:** the header reads wordmark | PERSONAL FINANCE TOOLS, in letter-spaced Muted sans with a thin Line-coloured rule. It is one link with aria-label "Oak & Scroll — Personal Finance Tools", on every page including the generated pages and the 404.
  - At 1100px and below the descriptor stacks under the wordmark with no rule. I used 1100px rather than 640px because the nav, CTA and lockup would collide between 900 and 1100px.
  - New file: `assets/logo-tagline.svg`.
  - The home page title is now "Oak & Scroll — Personal Finance Tools: …".
  - The header logo is now an `<img>` (logo.svg / logo-paper.svg) rather than about 10 KB of inline SVG on every page.

## Legal and compliance
- New pages: `terms.html` (with a `#licence` section for personal and household use, no resale), `privacy.html` (processors: Etsy, Cloudflare, GitHub Pages, KnowDrive, email provider TBD), and `refunds.html` (Etsy process plus the fix-it promise).
- Each new page carries a visible "draft, not yet reviewed by a lawyer" note and `TODO legal` comments.
- "Not financial advice" now appears in the terms, on product pages, in the footer and in the FAQ.
- Newsletter:
  - one cadence (monthly)
  - an explicit consent checkbox
  - consent text naming the sender (Oak & Scroll, Ontario, Canada, the email address) and an unsubscribe statement, with a link to the privacy policy
  - a TODO for the mailing address, which CASL requires

## Not done, or left to the owner
- 900 templates still use generated art. Re-run `python3 site/scripts/sync_catalog.py` as the engine writes more PNGs.
- Legal entity name and mailing address (`TODO legal entity`); lawyer review of the three policy pages.
- Confirming `ETSY_SHOP_URL` and adding `etsy_url` to each catalog item.
- No reviews, ratings or buyer counts were added (by rule). The slots are ready.
- Self-hosting the fonts would mean downloading the woff2 files from Google Fonts, which I did not do; a preload and metric fallback are in place instead.
- Owner decisions: price tiers, an all-access bundle, CAD display, and whether articles should carry a Person author or reviewer (they still credit the Organization).
- The 116 near-identical names (for example the CA and US variants) are now told apart by a region chip on cards. The names themselves are unchanged.
- Repo weight: the generated pages add about 33 MB to `site/`, and `docs/` is 45 MB.
