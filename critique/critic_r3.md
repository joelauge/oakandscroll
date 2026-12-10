# Oak & Scroll: adversarial critique, round 3 (design + conversion/trust)

Reviewed 9 December 2026. Reviewer has no stake in the build. No site files were edited.

- **Benchmark:** legora.com = 10, fetched fresh. It has a full-bleed hero, a "Trusted by" row of ten logos, the layered aOS diagram, image tiles by industry, an ROI study with an embedded MP4 and three before→after stats ("70% → 97%"), a portrait and pull quote from the CEO, five certification cards, and a closing demo CTA.
- **Site:** local `docs/` served on :8831. Live oakandscroll.com is byte-identical: `index.html` has the same md5, and the journal bug below is live too.
- **Captures:** 1440 and 390 in `critique/r3critic/` (`*-fold.png`, `*-full.png`, sliced `*-s*.png`). Pages captured: home, library, indexed product (`debt-snowball-avalanche-planner`), noindex variant (`10k-savings-challenge`), family (`savings-challenges`), hub (`collections/debt-freedom`), `/testing.html`, about, and the debt journal article.
- **Probes:** `probe-hero-t400.png`, `probe-hero-t1500.png`, `probe-lightbox.png`, `probe-search-penny.png`.
- **Scripts:** in `/tmp/critic_r3/` (`shoot.py`, `acc.py`, `dup.py`, `voice.py`, `probe.py`).
- **Errors:** no console errors and no horizontal overflow on any captured page at either width.

---

## Scores: design (Legora = 10)

| Dimension | R1 | R2 | R3 | Why (R3) |
|---|---|---|---|---|
| Typography | 6.5 | 7 | **7.5** | The fonts are now self-hosted, so the hero no longer swaps faces. Non-breaking hyphens are fixed, and the italic accent is rationed. The article page breaks the axis: the H1 block is indented about 210px from the body column, and the right 40% of the page is empty. |
| Layout & rhythm | 6 | 6.5 | **7** | The home page now flows: hero, then proof, collections, start-here, how, standard, maker, FAQ, closing, and email. The collection grid closes. Some pages are still very long: `/testing.html` is 31,700px at 1440 (40,400px on mobile) with no summary or jump links, and the Debt Freedom hub is 11,600px. On the product page, the two test tables sit flush, with the second caption running straight off the first table. |
| Visual identity | 5.5 | 6 | **6.5** | Every render now carries the house chrome (an "OAK & SCROLL" header strip, the shaded and unshaded legend, the serif KPI band), so product and brand finally match. Remove the wordmark, though, and nothing about it is ownable: no signature illustration, no photography, no recurring device beyond the ledger. |
| Imagery & product visuals | 3 | 5.5 | **6.5** | Real renders for all 1,000, a per-sheet gallery and a lightbox that makes the numbers legible (`probe-lightbox.png`). The catch is the clones. Only 178 distinct formula structures exist across 1,000 files, and the imagery shows it: on the Debt Freedom hub, the same "$45,830 / $1,194 / 45" snowball chart appears on 10 or more cards, and the "$1,200 interest saved" payoff card repeats for Rent Arrears, Auto Loan and Line of Credit. Card-size text is still unreadable noise. There is no context or human imagery. |
| Motion & interaction | 4.5 | 5 | **6** | "Left to assign" counts down from $5,200 to $0 in about 1.2s. This is the first motion that tells the product story (`probe-hero-t400.png` shows $2,710 mid-fill). The lightbox and gallery swap work, and the buybar now appears based on scroll position. Everything else is the stock fade-up. |
| Proof & credibility | 2.5 | 4.5 | **6** | The worked-example table now sits directly under the hero. `/testing.html` publishes 362 checks and a "What these tests do not cover" section, which is more candid than most template sellers. It is undercut by contradictions between pages: "top 20" (home §1, home meta description, About §6) against "67" (the proof band, About lede, testing page). It is also undercut by an invented popularity claim, "most-requested", on home and About. The maker is still a "JA" monogram. |
| IA & navigation | 5 | 6.5 | **7** | Families, "Compare the versions", four-level breadcrumbs, "Other versions", a header CTA that changes per context, and an honest pre-listing state. The family table's "Key output" column repeats "Monthly amount needed per goal" on all 22 rows, and "Comes set up with" just repeats the name. |
| Mobile | 5 | 6 | **6.5** | Compact horizontal cards, a filter bottom sheet, a swipe row of collections, and a readable hero ledger. On the family table, 5 columns crushed into 390px clip "PRICE" to "PRIC". The product gallery wraps 3 + 1, and the 4th (selected) thumbnail sits under the buybar at the fold. The region pill clips "Works anywhere" to "Works" with no scroll cue. |
| Polish / detail | 4.5 | 6 | **6.5** | The journal's inline product cards show stale prices: **$17, $15 and $12** for templates priced at $6.99 on their own pages (all three articles, live). The buybar says "Get notified" while the in-page button says "Notify me". The showcase Dashboard (5 debts, $45,830) is not the example the page says was tested (3 debts, $12,500). |
| **Overall** | 4.5 | 5.5 | **6.5** | A design-literate visitor would now trust it, and would remember the ledger and the published test table. They would not remember a brand. |

## Scores: conversion and trust

| Area | R1 | R2 | R3 | Why (R3) |
|---|---|---|---|---|
| Clarity | 7 | 7 | **7.5** | What it is, which apps, "from $3.99", and a pre-launch state that tells the truth ("Coming to our Etsy shop"). The H1 is still decorative rather than descriptive. |
| Product page | 3 | 4 | **6.5** | Sheet lists match the files on 6 of 6 spot checks, and the gallery, lightbox, "You enter / It calculates" lists and per-template test tables add depth. Docked because the product names promise things the files do not deliver (F1). "One of 38 versions that share this layout" is honest, but it also tells a $6.99 buyer that the product is a relabel. |
| Library UX | 6 | 7 | **7.5** | Search, filters, regions and "Recommended" all work. A search for "penny" returns two "Penny Challenge" templates that ship a 100-envelope sheet. |
| Trust | 3 | 4 | **5.5** | The testing page and its limits section, the address, the footer Etsy disclaimer and the fix-it promise are real gains. Against that: invented "most-requested" popularity (2 places), 20 vs 67 contradictions (3 places), wrong prices in all journal cards, product names the files do not deliver, and no face. |
| SEO | 3 | 5 | **6** | 279 indexable pages (243 products and 36 families), 757 noindexed, a clean sitemap, titles of 60 characters or fewer after unescaping, and OG images on every product page. However, **173 of the 243 indexed product pages share their meta description with a sibling**: 23 clusters, the largest being 29 identical "Up to 40 holdings…" descriptions. Other gaps: no Article JSON-LD on the journal, no Person or Organization schema on About, no FAQPage on product pages, and 36 family pages with no email capture even though they are the pages built to rank. |
| Content | 6 | 6 | **6** | Still three articles, now with wrong prices inside them. The hub buyer's guides are real copy, and the Debt Freedom guide is good. |
| Compliance | 2 | 4 | **5** | CASL consent now carries the address, and the Etsy disclaimer is in the footer. The remaining issues: product names that misdescribe the file (Competition Act s.74.01 and an Etsy "not as described" risk); email forms collecting on about 1,050 pages while the privacy page says the email provider is "to be named here before the first newsletter"; and the policy-page issues listed below. |
| **Overall** | 3.5 | 4.5 | **5.5** | The architecture is honest now. The catalog is not: about 1 in 10 product names overstates what the file does. |

---

## Accuracy spot-checks (openpyxl against the rendered page)

| Slug | Index | Page sheets = file sheets? | Claim check |
|---|---|---|---|
| debt-snowball-avalanche-planner | index | Yes. 4 sheets: Start Here, Debts, Payoff Plan, Dashboard | Inputs and outputs match. Test table matches the journal ($2,870.50 / $2,090.49). The render shows a different 5-debt sample. |
| biweekly-paycheck-budget | index | Yes. 7 sheets, in tab order | Input labels match Setup, Transactions and Bills. |
| reseller-flipper-canada | noindex | Yes. 8 sheets including Mileage, P&L, Quarterly Tax and Lists | The R2 F1 mismatch is fixed. |
| **10k-savings-challenge** | noindex | Yes. 5 sheets | **Fails on the name.** The Goals target is **$3,000**, and the Challenge sheet is titled **"100 Envelope Challenge"** at $1 per envelope, which comes to $5,050 and is not $10K. The page summary honestly says "Challenge sheet: 100 envelopes", which contradicts its own H1. |
| **mortgage-arrears-planner** | noindex | Yes. 4 sheets | **Fails on the name.** The Loan sheet is a $385,000 mortgage prepayment calculator ("Pay it off faster with an extra payment"). It has no arrears, missed-payment or repayment-agreement inputs. The file's own Start Here says "Plans payoff of missed mortgage payments with a repayment pl…". The page meta is accurate ("One loan or card balance…"). |
| emergency-fund-size | index | Yes. 2 sheets | The H1 is now "Savings Rate Tracker", but the indexed URL slug still says `emergency-fund-size`. |
| all-in-one-finance-planner (bundle) | index | Yes. 5 sheets in the contents workbook | The zip holds 11 files as stated. The R2 F2 issue is fixed. |

**Wider scan (`dup.py`, formula-structure hash of every file):**
- 1,000 files contain 178 distinct structures. The largest groups are 82 savings funds, 77 event budgets and 38 bundles.
- In the envelope group, **10 products ship the identical "100 Envelope Challenge" sheet**: 100 Envelope, 10K, 5K, **200 Envelope**, **365-Day Penny**, **Reverse 365-Day Penny**, **50 Envelope for Kids**, Couples Grid, Vacation Grid and Emergency Fund Challenge.
- Across all 22 files with a Challenge sheet, only three types exist: 100 Envelope (10 files), 52-Week (10) and No-Spend (2).
- `templates/savings-challenges/` promises "a penny-a-day grid", and **no file has one**.
- The 15-member single-loan payoff group includes `rent-arrears-planner`, `timeshare-exit-planner`, `car-title-loan-exit-planner`, `overdraft-exit-planner`, `cra-tax-debt-payoff-planner` and `irs-tax-debt-payoff-planner`. Each is the same prepayment calculator under a name that implies different features.

## Copy voice scan (`voice.py`, all 1,062 HTML files, tags stripped)

- **"It's not X, it's Y" and em-dash "— not" forms:** 0.
- **"…, not Y" (the user's banned diad):**
  - 91 pages: "Everything is an estimate for planning, not payroll-exact." The line comes from the paycheque calculator files' own Start Here and Calculator sheets, so it needs fixing in `engine` and in the pages.
  - 1 sheet label, "Refunds spent, not invested", in `rrsp-vs-tfsa-calculator`. It is a file label and is borderline.
- **Hype adjectives:** 0. The only "premium" hit is "CMHC premium".
- **Invented popularity:** 2 hits.
  - `index.html:275` "the most-requested templates are tested…"
  - `about.html:89` "For the 20 most-requested templates…"
  - There have been no sales and no requests. The real basis is catalog rank.
- **Inconsistent counts:** `index.html:7` (meta), `index.html:259` and `about.html:89` say "top 20", while every other surface says 67.

## Frozen policy pages (noted separately; no edit recommended without legal review)
1. **`terms.html` §8:** "We test our formulas against worked examples". This is true for 67 of 1,000 templates.
2. **`refunds.html`:** "Etsy's buyer protection applies". This is still an overclaim for digital items (R2 F6).
3. **`refunds.html` fix-it promise:** it covers any template that "does not work as described". A buyer of "365-Day Penny Challenge" or "Mortgage Arrears Catch-Up Planner" qualifies on day one. Fix the products, not the policy.
4. **`privacy.html`:** "Email provider: to be named here before the first newsletter". Meanwhile email forms are live on every unlisted product page, 12 hubs, 3 articles and the home page. Either name the processor, through a legal amendment, or keep the forms off production until it is named.
5. **`terms.html`:** "Prices are shown in US dollars". Confirm the Etsy shop currency before launch.

---

## Top 10 remaining fixes, ranked by impact

1. **Make every product name true to its file, or hold it back.**
   - Savings challenges: build the real Challenge sheets (penny grid of 365 days at $0.01·n, reverse penny, 200 envelopes, 50 envelopes with kid-sized amounts, and 10K or 5K targets with matching Goals targets), or rename or merge those products into "100 Envelope Challenge".
   - Rewrite the `savings-challenges` family intro so it lists only the sheet types that exist.
   - Arrears and exit planners: add real arrears inputs (arrears balance, catch-up amount and term, alongside the regular payment), or rename them to "… Payoff Calculator".
   - Fix the `mortgage-arrears-planner` Start Here sentence inside the file.
   - Add a build assertion in `sync_catalog.py`: if a product name contains a challenge or arrears keyword, the matching sheet title or input label must exist.
   - Retire the `emergency-fund-size` slug with a 301 to a `savings-rate-tracker` URL.
   - This is the largest remaining refund, Etsy case and Competition Act exposure.
2. **Remove "most-requested" and the "top 20" counts.**
   - Change `index.html:275` to "the 67 templates with worked examples…".
   - Rewrite `about.html:89` as "Worked examples for 67 templates", "chosen from the top of the catalog".
   - Update the `index.html:7` meta and the `index.html:259` §1 copy.
   - Render all of these counts from the test-run JSON, as the proof band already is, so they cannot drift again.
3. **Fix the journal inline-card prices** ($17, $15 and $12 shown where the price is $6.99 in all three, and the error is live). Generate `.inline-product` from `catalog.json` at sync time, with no hard-coded text.
4. **Break the clone imagery and the clone signal.**
   - Give each variant its own sample data in the engine, so Rent Arrears opens with rent numbers and Auto Loan with a car loan, and the renders then differ.
   - On hubs, show one card per family with an "N versions" chip in place of 10 identical charts.
   - At Etsy launch, list each family as one listing with variations. That turns about 1,000 listings into about 250 and removes the near-duplicate and listing-fee risk.
5. **Put a face on the maker.** Add `site/assets/img/joel.jpg`; the hook already exists. This is the one Legora trust device that costs nothing and is still missing.
6. **SEO hygiene on the 279 indexed pages.**
   - Write unique meta descriptions for the 173 product pages that share them (23 clusters). Lead with the differentiator: region, debt type or occupation.
   - Add `Article` JSON-LD with `author` and `datePublished` to the journal.
   - Add `Person` and `Organization` schema to About.
   - Add `FAQPage` to product pages.
   - Add the email form to the 36 family pages, which are the pages built to rank.
7. **Resolve the email-processor gap.** Name the provider through a legal amendment to the privacy page, or set the forms to "coming soon" with no input until then. Collecting addresses under a privacy policy that has no processor named is a PIPEDA transparency problem.
8. **Family pages that compare something.**
   - Drop the "Key output" column when it holds the same value on every row.
   - Replace "Comes set up with" with what actually differs: challenge type, target, sample figures, region rules.
   - Below 600px, render the rows as stacked cards so they are not a 5-column table clipped at "PRIC".
9. **Tame the long pages.**
   - `/testing.html`: put a 67-row summary table at the top (template, cases, checks, result, anchor link), with the per-template tables in `<details>`. That takes 31,700px down to about 4,000.
   - Hubs: cap at 12 cards per group, plus the family chips.
10. **Polish pass.**
    - Align the article header to the body column.
    - Use one label for the notify button ("Notify me" in both places).
    - Show the gallery as a 4-column row or a horizontal scroller on mobile, and keep the buybar off the gallery.
    - Make each product's sample data equal its published worked example, so the image, the test table and the journal show the same household.
    - Fix "Everything is an estimate for planning, not payroll-exact" (91 pages and the paycheque files) to "Everything is an estimate for planning; payroll may differ by a few dollars."
    - Add a spacing token between stacked test tables.

## Verdict

Oak & Scroll is now about 6.5/10 on design and 5.5/10 on conversion and trust against Legora. That is up a full point on each since R2, and the gain is substance more than decoration. Every image is a real render, the worksheet lists match the files, the pre-launch state is honest, and `/testing.html` with its "what these tests do not cover" section is the most credible artifact on the site. The remaining gap to Legora is mostly one of integrity at the edges of the catalog, plus missing human presence:
- About 1 in 10 product names promise a sheet the file does not have.
- Ten "different" challenges ship the same 100-envelope grid.
- Two pages invent "most-requested" popularity.
- Three articles quote prices that are two to three times too high.
- The test count disagrees with itself.

Legora's proof works because every number is consistent and attached to a named person and a visible product. To get there:
1. Make the catalog true name by name, and fail the build otherwise.
2. Generate every count and price from one source.
3. Collapse the 1,000 SKUs into about 250 real products with variations, so the imagery stops cloning.
4. Add the founder's photograph.

Those four moves would put trust and conversion around 7 and design around 7.5. Reaching 9 and above, as Legora does, needs things that only time can supply: real reviews, a sales record, product shown in motion (a 20-second screen capture of typing into the shaded cells), and more than three articles.
