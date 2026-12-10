# Oak & Scroll: fixes for the round-2 critiques

Date: 9 December 2026. Sources: `critic_conversion_r2.md`, `critic_design_r2.md`, plus three coordinator updates that arrived during the work:
1. Policy pages frozen.
2. New prices from `catalog/prices.json`.
3. A second agent rebuilt the engine and the templates during this round.

Evidence is in `critique/r3/`:
- screenshots at 1440 and 390: `*-fold.png`, `*-full.png` and `*-scrolled.png` for 19 pages, plus `hero-t1500-*.png`, `filters-sheet-m.png` and `lightbox-d.png`
- scripts: `shoot_r3.py`, `axe_r3.py`, `linkcheck_r3.py`

## Final checks (on the published `docs/`)
- **Console and overflow:** none, on 19 pages at 1440 and 390.
- **axe-core** (WCAG 2.1 A/AA plus best-practice): **0 violations** across 21 pages at both widths.
- **Internal link and asset crawl:** 1,062 HTML files and 60,229 links and assets, **0 broken**.
- **Sitemap:** 303 URLs, and none of them is noindex.
- **`publish.sh`:** run. `docs/` is current at 131 MB, of which about 104 MB is WebP previews.
- **Banned constructions:** a scan of all site copy finds no "X, not Y" constructions. The one remaining hit is in the frozen refunds page. No hype words, and no "Most used", "most-bought" or "opened in Excel".
- **Titles:** none longer than 60 characters.

## 1. Accuracy
- **Copy comes from the file.**
  - `engine/facts.py` (new) reads every `.xlsx` and writes `catalog/workbook_facts.json`. It records sheet names in tab order, the Start Here "What's inside" text and steps, each sheet's subtitle, input-cell labels (unlocked or shaded cells), formula-cell labels, sample rows and chart count. Results are cached by file stamp.
  - `site/scripts/describe.py` (new) writes the summary, card line, sheet notes and the "You enter / It calculates" lists from those facts.
  - The catalog's planning text is no longer used for product claims. It overclaimed widely: for example a "3/6/12-month target" emergency fund, "side by side" snowball and avalanche, and "up to 15 debts" where the file holds 8.
- **The build stops on a mismatch.** `sync_catalog.py` stops if:
  - an item has no built `.xlsx`
  - the facts are stale
  - a bundle component is missing
  - a rendered page's sheet list differs from the file's `xl/workbook.xml`
- **Bundles:**
  - `templates/bundles/<slug>.zip` is built for all 57 bundles. Each holds the contents workbook plus every component.
  - Bundle pages now say "A .zip of N+1 separate .xlsx files". They list the files in the zip and say that the files do not share data.
  - The bundle savings are recomputed from the components' launch prices.
- **Testing claims now match the tests.**
  - `engine/tests/worked_examples.py` (new) copies each shipped file, types known inputs, recalculates in LibreOffice and compares the results with answers worked out separately (arithmetic, closed-form NPER/FV, or a month-by-month loop).
  - I wrote the cases for the top 20 templates (21 cases). The other agent later extended the file. The current run covers **67 templates, 74 cases and 360 checks, with 0 failures.**
  - `engine/verify.py --json` scanned all 1,000 files on 9 December 2026: **1,000 clean**, 786,230 formula cells.
  - Where the results appear: `/testing.html` (new) has every table in full, with a "what these tests do not cover" section. Tested product pages have a "Tested on…" section, and the home page has a summary table.
  - The site no longer claims files were opened in Excel or Google Sheets, or that edge cases were tested.

Top-20 results from my run (each row is checks passed out of checks run; all match). Debt Snowball & Avalanche covers 2 cases.

| Template | Checks |
|---|---|
| biweekly-paycheck-budget | 9/9 |
| monthly-budget-spreadsheet | 8/8 |
| all-in-one-finance-planner (contents workbook) | 6/6 |
| debt-snowball-avalanche-planner | 8/8 |
| sinking-funds-tracker | 10/10 |
| zero-based-budget | 9/9 |
| annual-budget-dashboard | 8/8 |
| expense-tracker | 7/7 |
| net-worth-tracker | 6/6 |
| 50-30-20-budget | 12/12 |
| savings-goals-tracker | 10/10 |
| bill-calendar-tracker | 4/4 |
| weekly-budget-planner | 9/9 |
| emergency-fund-tracker | 10/10 |
| subscription-tracker | 4/4 |
| credit-card-payoff-calculator | 6/6 |
| fire-calculator | 7/7 |
| wedding-budget-planner | 8/8 |
| cash-envelope-budget | 11/11 |
| couples-budget | 8/8 |

Debt figures from the snowball and avalanche case:
- snowball total interest $2,870.50 over 26 months
- avalanche total interest $2,090.49 over 25 months

The avalanche figure is with interest rounded to the cent each month. The journal's full-precision figure is $2,090.48.

## 2. Trust language
- **Popularity labels removed:**
  - "Most used" is now "Start here" on the home page, "Recommended" as the library sort, and "Good places to start" on the 404 and not-found pages.
  - "Most-bought" is gone with the catalog text.
- **Etsy wording:** "Etsy's buyer protection applies" is replaced everywhere outside the frozen policy pages with "Paid through Etsy checkout. Etsy handles payment, receipts and sales tax where required; our fix-it promise covers the file."
- **Footer:** now says "This site is operated by Oak & Scroll and is not affiliated with or endorsed by Etsy, Inc. Etsy is a trademark of Etsy, Inc."
- **Journal voice fixes:**
  - The "not into thin air" line is now "Move money between categories; the total stays at zero."
  - The debt article's "side by side" claim now says the planner switches order with one dropdown.
  - The TFSA article's claim about the RRSP vs TFSA Calculator is reworded.

## 3. Buying before listings exist
- `catalog/etsy_urls.json` (empty for now) is merged in. Only `https://www.etsy.com/listing/…` URLs are accepted.
- **With a listing URL**, a page shows "Buy on Etsy — $X" linking to the listing, and emits Product and Offer JSON-LD.
- **Without one**, the page shows "Coming to our Etsy shop": email, a CASL consent line that includes the mailing address, and the slug, posted to `/api/subscribe` with consent id `etsy-listing-notify-v1`. Below it is a secondary "Visit our Etsy shop ↗" link. JSON-LD is BreadcrumbList only.

## 4. SEO
- **Families:** `families.py` defines 36 near-duplicate families holding 813 templates.
  - Each family has a page at `/templates/<family>/`. It carries hand-written guide copy, a variant table (key output, region, the sample rows each file opens with, price), what every version includes, flagship cards and CollectionPage/ItemList JSON-LD.
  - Family pages run 338 to 602+ words of copy. The build requires at least 300.
  - Family members ranked above the top 100 get `noindex,follow`, a breadcrumb up to the family page and "Other versions" links, and are left out of the sitemap.
- **Indexable pages:** 243 product pages, 36 family pages, 12 hubs and 12 static pages (303 in the sitemap).
- **Titles:** "{Name} Template | Oak & Scroll", 60 characters or fewer.
- **Hubs:**
  - Buyer's-guide copy runs 312 to 420 words, including a generated "Which template answers which question" list.
  - Each hub has FAQPage JSON-LD (3 questions), H2 groups by type capped at 24 cards with "Show all N in the library" links, links to the families in that hub, and the slug-aware email capture.

## 5. Design
- **Real renders for all 1,000 templates.** `engine/render_batch.py` (new) batches LibreOffice into PDF and then PNG. It produces:
  - 1,000 hero sheets
  - 1,000 card crops at 4:3 (KPI band plus first chart)
  - per-sheet gallery images for the top 100 (437 sheets)

  The site serves WebP, plus JPEG social images for indexable pages. The `art.js` illustrations are no longer used, so there is no switch in style at card 101.
- **Product pages:**
  - the full render at its own aspect ratio (no cropping)
  - a sheet gallery with a "View" button on each worksheet row
  - a `<dialog>` lightbox
  - the buy bar starts hidden, appears only when the buy block and footer are off screen, and is `inert` while hidden; its earlier `aria-hidden` focus trap is gone
- **Home page:**
  - The inventory strip is replaced by the worked-example table and a summary under the hero.
  - Featured shows one template from each of six collections.
  - The "full library" tile spans 2 columns, so the grid has no gap.
  - The ledger fills in about 1.2s, and "Left to assign" counts down from $5,200 to a moss $0. Reduced-motion is respected.
  - The rings art is removed.
- **Library:**
  - Filters open as a bottom sheet with a sticky "Show N templates" button.
  - The region control no longer wraps.
  - Cards under 600px are compact and horizontal.
  - Card footers show the key output in place of "Excel + Google Sheets".
  - Price filter bands now match $3.99–$29.99.
- **Collections page:** each row has a thumbnail.
- **Typography:**
  - Serif headings below about 28px use letter-spacing 0.
  - Display names use non-breaking hyphens.
  - Fonts are self-hosted (Latin subsets) and preloaded; Google Fonts is removed.
- **Header:** the button reads "Etsy shop ↗" on library and product pages.
- **Journal:** the index shows one date ("First three guides published 9 December 2026"); the articles keep their real publication date.
- **Founder portrait:** the JA monogram stays. If you add `site/assets/img/joel.jpg` and run the sync, the portrait replaces the monogram on the home and About pages.

## 6. Email capture
Slug-aware forms with CASL consent (address included) are now on all 3 journal articles, all 12 hubs and every unlisted product page.

## Coordinator updates applied
- **Policy pages frozen.**
  - `terms.html`, `privacy.html` and `refunds.html`: only the "Draft for review" note and its TODO legal comment were removed. "Last updated" was already 9 December 2026.
  - The body text is unchanged, including refunds' "buyer protection" line.
  - The shared header and footer partials (font preload, footer "How we test" link and Etsy line) were applied to them as to every page.
  - Note: `terms.html` says "We test our formulas against worked examples". That is now true for 67 templates; it is not true for all of them.
- **Prices.**
  - `catalog/prices.json` `launch_usd` is now the only price shown: cards, product pages, Buy buttons, JSON-LD (when present), the library sort, the filter bands and "from $3.99".
  - Regular prices are never displayed.
  - `portfolio1000.json` is untouched.

## Running the build
`./rebuild_site.sh` (new) runs the full sequence: renders, error scan, tests, pages, publish. Re-run it whenever the engine rewrites `templates/*.xlsx`; the other agent was still writing files at 22:00. Some previews may predate the last engine write. Hard-coded family and hub copy now states only what holds across versions and points to each page's details, which are read from the file.

## Owner decisions and open items
1. **Name and file mismatches to review before Etsy listing** (as of this build):
   - `emergency-fund-size` is a savings-rate calculator.
   - Several "pure" and duplicate variants are the same layout under different names, for example the Lean, Fat and Barista FIRE calculators. Product pages describe what each file contains.
2. **Partial translations.** 20 templates with French or Spanish titles have mostly English worksheets (listed in `site/data/build_report.json`). Their pages now say so. Translate them, or hold them from Etsy.
3. **Prices.** The critic's suggested tiers were singles at $9/$14/$19 and bundles at $34/$59. The owner has since approved `prices.json` ($3.99–$24.99 launch). A "buy 2+" Etsy promotion is still undecided.
4. **Founder portrait:** add `site/assets/img/joel.jpg`.
5. **Etsy listing URLs:** fill `catalog/etsy_urls.json` as listings go live.
6. **Newsletter:** choose the email provider, which the privacy page names. The forms post to `/api/subscribe` with consent ids `etsy-listing-notify-v1` and `newsletter-monthly-v1`.
7. **Etsy disclosure:** disclose AI or automated assistance on listings, per Etsy's creativity rules, and launch with the top 100 listings first.
