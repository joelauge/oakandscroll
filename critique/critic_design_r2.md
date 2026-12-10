# Oak & Scroll: adversarial design critique, round 2

Benchmark: legora.com (fetched fresh 2026-12-09; Framer build; full-bleed 1920×1080 hero image, portrait industry tiles, an embedded product MP4, a "Trusted by" logo row shown twice, three before/after survey stats, five certification badges, and a CEO portrait with a vision note) = 10.
Site: local build `docs/` served on :8821. Captures at 1440 and 390 are in `/home/claude/oakandscroll/critique/r2design/`:
- `*-fold.png`, `*-full.png` and the sliced `*-s*.png` for /, /templates.html, /templates/biweekly-paycheck-budget/ (rank 1), /templates/giving-fund/ (rank 700), /collections.html, /about.html and /journal/
- probes: `probe-hero-t{100,600,1500,3000}.png`, `probe-hover-card.png`, `probe-hover-col.png`, `probe-lib-deep.png` (cards 100–120), `probe-m-filters.png`, `probe-m-menu.png`, `probe-m-deep-top.png`

No console errors and no horizontal overflow on any page or at either width. No site files were edited. The scripts are in `/tmp/critic_r2/`.

Purchase via Etsy is intended, so there is no penalty for the lack of on-site checkout. Proof is judged on what can honestly exist before the first review.

## Verdict

This round fixed what was clearly broken: real dashboard renders, no enum leaks, a "Buy on Etsy — $19" CTA, a founder byline, a published worked-example table, a closing CTA, regions split from collections, and a usable mobile hero. The site no longer embarrasses itself. It still does not look like a brand someone would remember. Three problems hold it back:

1. **Imagery has two styles.** Cards 1–100 are dense Excel screenshots shrunk to about 3px text. From card 101 the grid switches to stylised SVG mock-ups with fake A–L column headers.
2. **Proof is still an inventory list.** The strip reads "1,000 / 1 file / *Etsy* / 0", and the strongest asset, the worked-example check table, sits about 3,000px down the page.
3. **No human face, motion or signature interaction anywhere.** Legora's craft comes from real people, product shown in motion, and evidence repeated in several forms. Oak & Scroll has a tasteful system with very little to show inside it.

## Scores (Legora = 10)

| Dimension | R1 | R2 | Why |
|---|---|---|---|
| Typography | 6.5 | **7** | The italic accent is now rationed (2–3 per page: H1, closing line, footer). The serif/grotesk pairing is consistent and numbers are tabular. Instrument Serif is still spindly at card-h3 size (about 22px at 1440), and its hyphen still opens gaps: "Take‑Home Pay & Tax" and "All‑in‑One" in the collection tiles. The word "Etsy" is set at the size of a stat number (`.proof dd`), which misuses the display face. |
| Layout & rhythm | 6 | **6.5** | The closing CTA band and the separate newsletter band fix the black slab at the end of the page, and sticky product info and filters work. The home collection grid has 11 tiles in 3 columns, leaving an empty 12th cell next to the black "full library" tile (`index-d-s1.png`). Section spacing has no scale: about 150px of dead air sits between the product preview caption and "What's inside", while other sections are tight. The collections page is a 4,400px text list. |
| Visual identity | 5.5 | **6** | The § clauses, seal monogram, ledger hero and oak/ink palette now repeat consistently. Product imagery breaks the identity, though: the top 100 use Excel-looking renders and the other 900 use rounded-card SVG illustrations with decorative A–L headers. The rings art still does no work. Take away the wordmark and it still reads as a well-made template shop. |
| Imagery & product visuals | 3 | **5.5** | This is the biggest gain: real renders of each template's own Dashboard with worked numbers. At card size (about 390px wide from a 1230px PNG) every label is unreadable noise. Five budget dashboards (Biweekly, Monthly, Zero-Based, 50/30/20, Weekly) look nearly identical: the same bar chart and donut. `object-fit: cover` into 4:3 crops the right edge of a 1.47:1 render. The product page shows one image, with no per-sheet gallery and no zoom. There is no context or human photography anywhere. |
| Motion & interaction | 4.5 | **5** | The card hover is now real: a 3px lift, an oak border, a shadow, a 1.03 image zoom and an arrow reveal. The ledger fills row by row. Everything else is the same 12px fade-up. The ledger takes about 2.5s to reach its payoff "$0", so at 1s a visitor sees half-empty rows (`probe-hero-t600.png`). No interaction teaches the product, such as scrubbing worksheets or toggling snowball vs avalanche. |
| Proof & credibility | 2.5 | **4.5** | Honest gains: the published worked-example table ("Avalanche total interest $2,090.48 by hand / $2,090.48 recomputed ✓"), a named maker, the fix-it promise and Etsy buyer protection. Problems: the strip under the hero is still inventory ("1,000 templates", "1 file", "0 macros"), which signals volume more than care. The founder is a "JA" monogram rather than a face. All three journal posts carry the same date (9 Dec 2026), which looks bulk-published. The check table is buried below "How it works". |
| IA & navigation | 5 | **6.5** | Collections now answer questions, region is a segmented control with CA and US tiles, Type labels are human-readable, the product breadcrumb works, and the mobile menu has a CTA and email. But every "Buy on Etsy — $X" button on 1,000 pages links to the shop root (`etsy.com/shop/oakandscrollstudio`), not the listing. The intended purchase path therefore ends on a page of thumbnails where the buyer has to find the product again. The header CTA is "Browse the library" on the library page itself. |
| Mobile | 5 | **6** | The hero ledger is now a readable 6-row card above the CTAs. Collections are a swipe row. The mobile buybar exists. But the buybar shows from first paint and stacks directly over the in-page "Buy on Etsy — $10" button, so two identical CTAs show 20px apart (`detail-deep-m-s0.png`). The region pill wraps "Works anywhere" onto a second line inside its own capsule. Filters open inline as a block about 1,500px tall that pushes results off-screen. Each featured card is about 450px, giving about 2,700px of stacked dashboards. |
| Polish / detail | 4.5 | **6** | The leaks, fallbacks, UK link and dead Download button are all gone. What remains: the 2-line clamp cuts summaries mid-phrase ("where each month's money…"). "Excel + Google Sheets" repeats on all 1,000 cards, so it carries no information. The buybar is `aria-hidden="true"` with `tabindex="-1"` while visible and clickable. Bundles at ranks 100+ use calendar thumbnails (Canadian Household Finance Bundle, Debt Freedom Bundle). The first card hovers 3px out of line with its row. |
| **Overall** (would a design-literate visitor trust and remember it) | 4.5 | **5.5** | They would trust it enough to click through to Etsy. They would remember "Money, kept in good order." and the ledger, and nothing else. |

## Top 12 remaining fixes, ranked by impact

1. **Deep-link every Buy button to its Etsy listing.**
   - Files: `templates/<slug>/index.html` (3 links per page, e.g. lines 95–96 of `templates/giving-fund/index.html`), the product page generator, `data/catalog.json`.
   - Add `etsy_url` per item and render `href="https://www.etsy.com/listing/<id>/<slug>"` on the main CTA, the mobile `.buybar .btn` and the closing CTA.
   - Until a listing exists, change the label to "View in our Etsy shop" rather than "Buy on Etsy — $19". A priced button that lands on the shop grid breaks the only purchase path.

2. **One image style, readable at card size.**
   - Files: `previews/` pipeline; `site.css:228–232` `.card .thumb > img { object-fit: cover }` and `site.css:353–354` `.preview img`.
   - Generate a second, card-specific 2x crop per slug (800×600, scale 2). Crop it to the KPI band plus the one primary chart, so the payoff curve, progress bars or donut reads at 390px.
   - Keep the full render for the product page with `object-fit: contain` on `--paper-2`, so it is no longer cropped from 1.47:1 to 4:3.
   - Re-render ranks 101–1,000 through the same Excel-chrome renderer, or restyle the SVG illustrations (`assets/js/art.js`) to the same chrome: drop the fake A–L header row and rounded KPI cards, and use the same header strip, fonts and gridlines as the renders. The grid must not switch style at card 101.

3. **Replace the inventory strip with the worked-example evidence.**
   - File: `index.html:172–185` `section.proof`.
   - Move the "Worked-example checks, published" table (currently in "Our standard") up to sit directly under the hero, next to a single sentence such as "Every template ships only when its formulas reproduce the hand-worked answer."
   - Replace the four `dd` values with honest, specific proof: "5 checks published, all matching", "Tested in Excel 365 and Google Sheets · Dec 2026", "Fix-it promise · reply within 2 business days" and "No macros · 0".
   - Delete "1,000" from the hero-adjacent strip; the library page can carry it. Delete "*Etsy*" as a display number.

4. **Put a real face on the founder.**
   - Files: `about.html:52` and `index.html:292` `.founder-mark .seal`, plus `index.html:181` `.monogram`. CSS at `site.css:505`.
   - Replace the "JA" seal with a 4:5 portrait (duotone to oak/ink, 1px `--line` border, `border-radius: var(--radius)`). Use a 32px circular crop of the same photo in the proof byline.
   - Legora's CEO portrait does more trust work than any of its copy. A monogram reads as concealment.

5. **Product page: a sheet gallery with zoom.**
   - File: `.product-media` in `templates/<slug>/index.html` (`site.css:350–354`).
   - Under the main preview, add a 5–7 item thumbnail strip, one render per worksheet (Start Here, Setup, Transactions, Dashboard…). Clicking a thumbnail swaps the main image, and clicking the main image opens a 1:1 lightbox so the numbers are legible.
   - Link each row of the "N worksheets, in order" list (`.inside li`) to the same image swap. This is the single interaction that proves "what you get".

6. **Fix the mobile buybar.**
   - Files: `site.css:553–559`, product pages line ~95, `assets/js/product.js`.
   - Start it hidden (`.buybar{transform:translateY(100%);transition:transform .35s var(--ease)} .buybar.is-on{transform:none}`). Toggle `.is-on` with an IntersectionObserver when `.product-info .btn` leaves the viewport, and hide it again over the closing CTA and footer.
   - Remove `aria-hidden="true"` and `tabindex="-1"` from a visible control; use `inert` only while it is hidden.
   - Add `@media (max-width:860px){ body.has-buybar { padding-bottom: 68px } }` so it never covers the footer legal line.

7. **Break the clone grid of budget dashboards.**
   - Files: home featured `[data-featured]` and the library default sort in `assets/js/library.js`.
   - Biweekly, Monthly, Zero-Based, 50/30/20 and Weekly all show the same bar-plus-donut Dashboard. For each archetype, render the sheet that differs: the paycheck-to-bill assignment grid for Biweekly, the left-to-assign = $0 strip for Zero-Based, the 50/30/20 bucket bars, and the 52-column week view for Weekly.
   - On the home "Where most people begin" row, enforce one card per collection (Foundations, Debt, Savings, Wealth, Life Events, Bundles), so six cards show six different chart types.

8. **Close the home collection grid.**
   - File: `site.css:199–211` `.collection-card` / `.collection-card.all`.
   - 11 tiles in 3 columns leave a blank 12th cell next to the black tile. Set `.collection-card.all { grid-column: span 2 }` and use the extra width for a 3-up strip of real thumbnails from the library, or fold the CA and US region tiles into the grid as cells 11 and 12.
   - On `collections.html`, add the lead template's card crop (from fix 2) to the left of each collection row so the 4,400px page is not pure text.

9. **Hero motion that tells the story.**
   - Files: `home.js:22–27`, `site.css:174–178`.
   - Cut the total ledger fill from about 2.5s to 1.2s (stagger 60ms, not ~180ms).
   - Animate the "Left to assign" figure counting down from $5,200 to $0 as each row lands, ending on the green `$0`. That is the zero-based idea in one gesture.
   - Optional: after 6s, cross-fade the card to a "Debt-free date" ledger (balances to Sep 2030), then to "Net worth", using the same row component. Respect `prefers-reduced-motion` (already wired at `site.css:424`).

10. **Mobile library controls.**
    - Region control, `site.css:476`: `.segmented { flex-wrap: wrap }` breaks "Works anywhere" onto a second line inside the pill. Change it to `flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; max-width: 100%`, or shorten the label to "Anywhere".
    - Filters, `templates.html` `.filters` below 960px: render as a bottom sheet (`position: fixed; inset: auto 0 0; max-height: 85dvh; overflow: auto`) with a sticky footer button "Show 214 templates". The inline 1,500px block currently pushes results off-screen.
    - Cards below 600px: use a compact horizontal card (thumb 40% left, text right, about 150px tall) instead of 450px full-width stacks.

11. **Card text that earns its space.**
    - Files: `site.js` card render; `.card .meta` / summary clamp CSS.
    - Drop "Excel + Google Sheets" from every card; it is true for all 1,000, so it says nothing. State it once in the library lede. In that slot, show the template's key output in small caps, e.g. "→ debt-free date + interest saved" or "→ monthly deposit needed".
    - Rewrite `summary` to 110 characters or fewer in `catalog.json`, so the 2-line clamp never cuts mid-phrase ("where each month's money…").

12. **Typography tune-up at small serif sizes.**
    - File: `site.css:53` and the card and collection h3 rules.
    - Set `letter-spacing: 0` (not −.015em) for serif headings under 28px.
    - Raise `.card h3` to `clamp(1.375rem, 1.1rem + .6vw, 1.625rem)`.
    - In names, replace the hyphen with U+2011 (non-breaking hyphen) or use Inter Tight 500 for h3 below 22px. This removes the gaps in "Take‑Home" and "All‑in‑One" and the spindly look.
    - Set the "Etsy" proof item, if kept, in `--sans` at body size, not at the 4rem stat size.

## Smaller notes (not ranked)
- **Journal** (`journal/index.html:52–54`): all three posts show `9 Dec 2026`. Show dates only once there is a cadence, or show "Updated" dates inside each article. Replace the generic `.j-art` glyphs with a crop of each article's own worked chart (the $780.02 difference curve, the $0 strip).
- **Product page desktop:** about 150px of dead space between `.preview` caption and "What's inside". Tighten to the standard section gap or fill it with the sheet gallery from fix 5.
- **Bundles beyond rank 100** use a calendar illustration (Canadian Household Finance Bundle, Debt Freedom Bundle). Map bundles to the stacked-sheets art or to a composite of their member templates.
- **Rings art** next to the hero ledger and in "Our standard" still decorates without telling anything. Remove it, or turn it into the year-ring timeline of the "slow growth" story on About.
- **Header CTA:** the CTA reads "Browse the library" even on /templates.html. On library and product pages, swap it to "Etsy shop ↗" so the purchase destination is always one click away.
- **Fonts:** the Google Fonts stylesheet is preloaded but the woff2 files are not. Self-host `InstrumentSerif-Regular/Italic.woff2` with `<link rel=preload as=font crossorigin>` to remove the Georgia-to-Instrument swap on the hero.
