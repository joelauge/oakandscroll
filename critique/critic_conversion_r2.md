# Oak & Scroll: conversion, trust, SEO and compliance critique (round 2)

Reviewer stance: adversarial, no stake in the build. Read on 9 December 2026 against the local `docs/` build (served on :8822). I read the HTML, copy and JSON-LD directly, parsed all 1,000 product pages, opened the shipped `.xlsx` files in `templates/`, and read `engine/verify.py` to see what testing actually happens.

Benchmarks:
- legora.com: one repeated action, proof that can be verified, and named people.
- The Weekly Crew on Etsy (etsy.com/ca/shop/TheWeeklyCrew):
  - 158,756 sales, 4.8 stars from 12,745 reviews, Star Seller
  - short video previews on listings
  - "Buy 2 or more, 40% off" (code SAVE40)
  - a named owner ("Nica, Owner, Designer")
  - no returns on digital files
- SpreadsheetsHub, Debt Snowball product page:
  - 7 screenshots and a YouTube walkthrough
  - sample and blank files for each app
  - an exact compatibility statement
  - a fix-or-refund guarantee and a single-user licence
  - "Buy 2+, extra 40% off"

---

## Scores (1–10 against Legora's craft and what template buyers need)

| Area | R1 | R2 | Reason |
|---|---|---|---|
| Clarity | 7 | 7 | The hero says what, for whom, which apps and "from $7". "Buy on Etsy — $NN" is one clear action. The H1 is still decorative. |
| Product page | 3 | 4 | The structure is now good: what you receive, compatibility, FAQ, licence, sticky buy bar, bundle savings. The content is wrong, though. **None of the 1,000 worksheet lists matches the file it describes** (see F1). Bundle pages promise one file and deliver eleven. 900 of 1,000 pages show illustrations instead of screenshots. While listings are not live, every Buy button lands on a shop that has no listing for that item. |
| Library UX | 6 | 7 | Human labels, a region switch, synonym search (401k/401(k), paycheque/paycheck), an empty state with collection suggestions, and the dead UK link removed. The "Most used" sort is a false label (F5). |
| Trust | 3 | 4 | A named founder, a location, a fix-it promise and a published checks table are the right devices. Several of the claims behind them are not true today: per-template worked-example tests, "opened in Excel and in Google Sheets", "Most used", "most-bought", and "Etsy's buyer protection applies". A trust device that is false costs more than a missing one. |
| SEO | 3 | 5 | There are now 1,000 static pages with their own titles, canonicals and JSON-LD, plus static collection hubs and a sitemap. New risks: about 95% of product pages are near-duplicates of a sibling (scaled-content exposure), the hubs are thin (37–43 words of copy over 136–228 cards), Offers say `InStock` and point to the shop home page, all 1,000 titles run past 60 characters (median 92), and 900 pages have no image. |
| Content | 6 | 6 | Three accurate, sourced articles with inline product cards, which is not enough to carry 1,000 SKUs. One voice violation was found (F12). |
| Compliance | 2 | 4 | There are now Terms, Privacy and Refunds drafts, a CASL consent checkbox and "not advice" lines. The weak points are now these: product descriptions that don't match the files (misrepresentation, and it triggers your own refund promise), testing claims with no test behind them, no legal entity or mailing address, an overclaim about Etsy buyer protection, and Etsy rules the launch plan will run into (5-file limit, photo rule, bulk or automated listings). |
| **Overall** | **3.5** | **4.5** | The architecture now carries the scores above 3. Accuracy holds them down: the site describes files that differ from what a buyer will download. |

---

## Verified findings that drive the ranking

### F1. All 1,000 product pages list worksheets that are not in the file
I compared `<span class="s-name">` on every `/templates/<slug>/` page with the sheet names in `xl/workbook.xml` of `templates/<slug>.xlsx`. The sets differ on 1,000 of 1,000 pages, and the differences go beyond order. Examples:

| Slug | Page says | File contains |
|---|---|---|
| reseller-flipper-canada | Start Here, Income, Expenses, **Products**, **Monthly P&L**, **Tax Set-Aside**, Dashboard | Start Here, Income, Expenses, **Mileage**, **P&L**, Dashboard, **Lists** |
| 401k-fund-tracker | 5 sheets: Start Here, Holdings, **Transactions**, **Allocation**, Dashboard | 4 sheets: Start Here, Holdings, Dashboard, Lists |
| 52-week-savings-challenge (and every challenge) | Goals, **Challenge Grid**, **Deposits**, **Progress**, Dashboard | Goals, **Contributions**, Dashboard, **Challenge** |
| 50-30-20-budget | Setup, **Budget**, Transactions, Dashboard, **Year Summary** | Setup, Transactions, Dashboard, **Year View** |

Why this matters:
- The "You enter" lists also describe inputs that don't exist. For example, the reseller page promises a "Product list with material cost, price and platform fee rates".
- `refunds.html` says the fix-it promise covers a file that "is missing a worksheet listed on its product page". As published, every sale qualifies.
- On Etsy this produces "not as described" cases. Under Canada's Competition Act it is a misrepresentation about the product.
- The cause: `sync_catalog.py` renders `it["sheets"]` from `catalog.json`, which is the catalog plan. Nothing checks that list against the built file.

### F2. Bundles are described as one linked file but ship as eleven separate files
- The `all-in-one-finance-planner` ($59) page says:
  - "One .xlsx file with 13 worksheets"
  - "10 templates, one Setup sheet"
  - "Connects ten templates … through one setup tab"
- The actual planner file has 5 sheets: Start Here, Contents, Cash Flow Plan, Goals, Money Calendar. Its Contents sheet says "Each template ships as its own .xlsx in the same download."
- So the bundle is 11 files with no shared Setup. All 57 bundles use the same 5-sheet planner.
- Etsy digital listings allow at most 5 files per listing, so the bundles will need a .zip. The page should say so.

### F3. The testing claims are stronger than the testing
What the site says:
- `index.html` hero: "Each one is checked against a worked example."
- Our-standard card: "Each calculation is checked against worked examples with known answers, including empty rows, zero balances and negative numbers."
- `about.html`: "The file is opened in Excel and in Google Sheets, and the totals are compared before it is published."

What `engine/verify.py` does:
- reloads each file with openpyxl
- checks each formula's functions against an allow-list
- recalculates the file in **LibreOffice**
- scans the results for error codes

It has no per-template expected values, and it never opens a file in Excel or Google Sheets. The published checks table covers 2 of 1,000 templates. Section 74.01(1)(b) of the Competition Act requires an adequate and proper test *before* a performance claim is made.

### F4. Every Buy button leads to an Etsy shop with no listing for that item
- `etsy_url` is empty for 1,000 of 1,000 items. The main button and the buy bar on every product page go to `etsy.com/shop/oakandscrollstudio`.
- While listings are not live, a buyer who clicks "Buy on Etsy — $19" finds the item missing or the shop empty. Every SEO and journal visit ends there, and no email is captured.
- The JSON-LD Offer still says `availability: InStock`, with `url` set to the shop home page.

### F5. Popularity claims with no sales behind them
- The "Most used" eyebrow on the home page, the "Most used" heading on the 404 and not-found states, and the "Most used" default sort in `templates.html` all come from `rank`. `rank` is an editorial and demand-research order from `catalog/research.md`. It does not measure use.
- `budget-starter-bundle` says "Packages the four most-bought pieces". There have been zero sales.
- These are invented social proof, the same problem as an invented review.

### F6. "Etsy's buyer protection applies" overstates what Etsy says
- The phrase appears in the proof band, the closing CTA, the product buy note, the FAQ, `refunds.html` and `about.html`.
- Etsy's Purchase Protection criteria are written around items that don't arrive or arrive damaged. Etsy's buyer policy says "Etsy will decide, in its sole discretion, if a transaction is granted eligibility" and, for digital items, "For returns on digital items, please see seller listing."
- Etsy does not state that digital downloads are covered. You shouldn't promise it on Etsy's behalf.
- Etsy's trademark guidance also asks sellers to "make it clear both visually and in text that your site is run by you and is not run by Etsy". The footer has no such line.

### F7. Etsy launch-plan risks that touch the site
Per Etsy's AI and creativity rules (updated 22 Oct 2026, reported by Digital Commerce 360):
- **Photos:** every listing needs at least one unedited photo of the actual item. For a template that means a real screenshot. 900 items have only generated illustrations.
- **Bot listings:** bot-generated listings "with no human involvement" are removed.
- **Disclosure:** items created with AI must be disclosed.

What this means for the plan:
- Publishing 1,000 programmatic, near-duplicate listings at once is the highest-risk way to start a shop.
- The site's 1,000-template claim then shows a library that Etsy does not carry.
- Listing fees are US$0.20 per listing, renewing every 4 months. That is about US$200 per cycle for 1,000 listings.

### F8. Scaled near-duplicate product pages
Method: I removed shared boilerplate (FAQ, receive list, related cards), then compared 4-word shingles between pages.
- About 946 of 1,000 pages have at least one sibling with more than 60% overlap.
- Median unique copy is about 184 words.
- The closest pairs score 0.95:
  - `budget-for-35k/50k/65k/100k/150k-salary-{canada,us}`
  - `{photographer,musician,hairstylist,tradesperson,freelancer}-income-and-tax-tracker-canada`
  - every savings challenge
  - every event budget
- Google's scaled-content policy targets exactly this pattern: many pages, little unique value, all pointing to one outbound destination.
- Once listings go live, the Etsy listing copy will duplicate the site summaries across domains, and Etsy's domain will outrank this site.

### F9. Email capture is on 1 page out of about 1,025
The only `<form>` is on `index.html`. Product pages, collection hubs and journal articles (the pages search traffic lands on) have none. That matters most now, because nothing can be bought yet. The Worker's `/api/subscribe` already accepts a slug, so per-template "tell me when it's on Etsy" forms are cheap to add.

### F10. Smaller verified items
- **Titles:** all 1,000 exceed 60 characters (median 92, max 121). The template "…: side business template for Excel and Google Sheets · Oak & Scroll" pushes the differentiating word out of the SERP.
- **Hubs:** collection pages carry 37–43 words of copy above 136–228 cards. `collections/canada/index.html` is 234 KB of HTML.
- **Prices:** 19 price points, from $7 to $59. Both benchmarks run a "buy 2+, 40% off" offer, and Etsy supports that natively. Prices are in USD only. If the Etsy shop is set to CAD (a Canadian shop), the site's US$ price will not match what Etsy shows.
- **Legal identity:** the legal entity and mailing address are still TODO. CASL requires a mailing address in every commercial email, and the consent text names only "Ontario, Canada".
- **Voice:** `journal/zero-based-budget.html` contains "Move money between categories, not into thin air." That is an "X, not Y" construction. No hype adjectives were found. Hits on "premium" are insurance or CMHC premiums, and "best" appears only as "best-known" and "best edited on a computer", both factual.

---

## Top 12 fixes, ranked by revenue impact

**1. Generate the worksheet list and counts from the real file, and fail the build on mismatch.**
- `site/scripts/sync_catalog.py`, where `sheets` HTML is built (around line 420, `for s in it["sheets"]`), and every place `len(it["sheets"])` feeds "N sheets" (card meta, `facts`, JSON-LD description):
  - read the names from `templates/<slug>.xlsx` → `xl/workbook.xml`
  - hide `Lists` or label it "Dropdown lists"
  - `raise SystemExit` if `catalog.json` `sheets` ≠ file sheets
- Rewrite `sheet_note()` so it keys off the real names: Mileage, P&L, Contributions, Challenge, Year View, Lists.
- Drop any "You enter / It calculates" line whose sheet doesn't exist, for example "Product list with material cost…" on the reseller/flipper pages.
- This removes a refund trigger and an Etsy case trigger from every sale.

**2. Show the true state before listings are live: capture email instead of a Buy button that dead-ends.**
- In `sync_catalog.py`'s product template, when `etsy_url` is empty, replace both `data-buy` links (main and `.buybar`) with:
  - a heading: **"Coming to our Etsy shop: get an email when it's listed"**
  - an email field, the CASL checkbox, and `<input type=hidden name=slug value=…>` posting to `/api/subscribe`
- Keep the price line.
- When `etsy_url` is set, render "Buy on Etsy — $NN" linked to the **listing**, never the shop home page.
- JSON-LD: emit `offers` only when `etsy_url` exists, with `offers.url = etsy_url`. Until then, emit BreadcrumbList only.

**3. Correct every bundle claim to match what ships.**
- For the 57 bundle summaries in `catalog.json` (source in `catalog/build_portfolio.py`):
  - replace "Connects … through one setup tab" with "N templates as separate .xlsx files, plus a planner that maps them".
  - replace "Packages the four most-bought pieces" with "Packages four core templates".
- `sync_catalog.py`:
  - for bundles, change the first `facts` item to "A .zip of N .xlsx files: a 5-sheet planner and each template in full".
  - retitle the bundle section from "N templates, one Setup sheet" to "N templates in one download".
  - `sheet_note(…, is_bundle)`: delete "Linked module that shares the Setup sheet".
- `index.html` and `collections.html`, Bundles tile: replace "Linked sets of templates that share one setup tab" with "Sets of templates in one download, priced below the pieces."
- Package as a .zip, because of Etsy's 5-file limit.

**4. Make the testing claims match `verify.py`, or extend `verify.py` to match the claims.**
- `index.html` hero: replace "Each one is checked against a worked example and opens on" with "Each one opens on".
- Our-standard card "Every formula tested": "Every file is recalculated before release and scanned for formula errors. The debt and zero-based worked examples are published below."
- `about.html` steps:
  - "Both apps, side by side": "Formulas use only functions that exist in both Excel and Google Sheets."
  - "Edge cases": only keep it if a test exists.
- `refunds.html` can stay as it is: the promise covers what the tests miss.
- To earn the stronger claim back, add per-archetype expected-value fixtures to `engine/verify.py`, and record a Google Sheets import check for the top 100.

**5. Remove the popularity claims.**
- `index.html`: change the eyebrow "Most used" to "Start here".
- `templates.html`: change `<option value="rank">Most used</option>` to "Recommended".
- `404.html` and the product not-found state: change "Most used" to "Good places to start" and "most-used templates" to "starting templates".
- `budget-starter-bundle` summary: covered in fix 3.
- Keep `rank` as the sort key. Only the label changes.

**6. Put an email form wherever search traffic lands, with a reason to sign up and a full CASL footer.**
- Add the slug-aware form from fix 2 to the end of every `journal/*.html` article and under the intro of each `collections/*/index.html` hub.
- Lead magnet: list one real template in the Worker's `FREE_SLUGS`, for example `zero-based-budget` or a Start Here sample, and offer it as "Free: the Zero-Based Budget, by email".
- Consent copy (`index.html`, `site.js`): add the legal entity and a mailing address once they exist, as CASL requires. Until then, keep the TODO and keep the form off production.

**7. Consolidate near-duplicate families: index about 250, noindex the rest.**
- In `sync_catalog.py`, add a `family` key:
  - salary-band budgets → `budget-by-salary-{canada,us}`
  - occupation income-and-tax trackers → `self-employed-income-tax-tracker-{canada,us}`
  - savings challenges → `savings-challenges`
  - event budgets by type
- The family parent gets a variant table and at least 300 words of unique copy.
- Children get `<meta name="robots" content="noindex,follow">`, a link up to the parent, and no `sitemap.xml` entry.
- Etsy listings should get their own copy, so that site and Etsy don't share identical text.

**8. Turn the collection pages into landing pages.**
- In each `collections/<slug>/index.html` (generated in `sync_catalog.py`), add:
  - 300–600 words of buyer's-guide copy: which template answers which question, CA vs US, a price range
  - H2 sub-groups by type
  - 24 cards per group with "Show all" linking to the library filter
  - FAQPage JSON-LD of 3–4 questions
- This cuts `collections/canada/index.html` from 234 KB, and the hubs become the pages that rank for "canadian budget spreadsheet" and "sinking funds template".

**9. Make the Etsy launch compliant before the site promises 1,000.**
- Launch the 100 templates that already have real renders (`previews/manifest.json`) as hand-reviewed Etsy listings first.
- Each listing needs at least one unedited screenshot of the real file, a disclosure of automated or AI assistance as Etsy's creativity standards require, and listing copy written for Etsy.
- Add the rest in reviewed batches.
- Site: show "Buy on Etsy" only for items with an `etsy_url` (fix 2).
- `site/partials/footer.html`: add "Oak & Scroll is an independent shop. Etsy is a trademark of Etsy, Inc.; this site is not run by Etsy."
- Change the proof-band "1,000" to "1,000 templates in the library; N on Etsy now", computed from `etsy_url`.

**10. Replace "Etsy's buyer protection applies" everywhere.**
Files: the proof band and closing CTA in `index.html`, the `buy-note` in `sync_catalog.py`, the product FAQ "How does buying on Etsy work?", the home FAQ, `refunds.html` and `about.html`. Use these lines instead:
- **"Paid through Etsy checkout. Etsy handles payment, receipts and sales tax where required, and our fix-it promise covers the file."**
- In `refunds.html`: "Etsy decides which orders its Purchase Protection covers; see Etsy's policy."

**11. Collapse prices into tiers, match the Etsy listing currency, and promote a multi-buy.**
Owner decision first. Recommended:
- Singles at $9 / $14 / $19 and bundles at $34 / $59, instead of 19 price points.
- Confirm the shop currency. If Etsy lists in CAD, render "CA$NN on Etsy" from the listing, or "about US$NN; Etsy shows your currency".
- Set up an Etsy "Buy 2+, save X%" promotion and state it under every Buy button and in the closing CTA. Both benchmarks use 40% off 2+. This is the cheapest AOV lever available with no cart.
- Update `catalog.json` `price_usd`, the `price-line` in `sync_catalog.py`, `product:price:*` meta and JSON-LD.

**12. Shorten titles, add per-page images, and fix the voice slip.**
- `sync_catalog.py` title template: `{Name} Excel & Google Sheets Template | Oak & Scroll` (about 55–70 characters), dropping the "…: side business template for…" middle.
- Rasterise the existing `art.js` dashboard for the 900 items without renders (`site/scripts/render_raster.py` already exists). Use it as `og:image` only, labelled "illustration" in alt text. Leave it out of Product `image` until a real screenshot exists.
- `journal/zero-based-budget.html`: change "Move money between categories, not into thin air." to "Move money between categories; the total stays at zero."

---

## Sources
- Etsy Purchase Protection program: https://help.etsy.com/hc/articles/7471925990807
- Etsy buyer policy: https://www.etsy.com/legal/buyers/
- Etsy trademark guidance: https://www.etsy.com/legal/trademarks-examples/
- Etsy AI policy update (Digital Commerce 360, 26 Oct 2026): https://digitalcommerce360.com/2026/10/26/etsy-ai-policy
- The Weekly Crew shop: https://www.etsy.com/ca/shop/TheWeeklyCrew
- SpreadsheetsHub Debt Snowball: https://www.spreadsheetshub.com/products/debt-snowball-spreadsheet
