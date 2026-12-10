# Oak & Scroll: conversion, trust and content critique (round 1)

Reviewer stance: adversarial, no stake in the build. Benchmarks: legora.com (trust and single-action craft) and three template sellers:
- Etsy listing "Biweekly Budget Plan Spreadsheet" (etsy.com/listing/4628540150)
- Abby Organizes, Debt Snowball Spreadsheet (abbyorganizes.com)
- SpreadsheetsHub, Debt Snowball Spreadsheet (spreadsheetshub.com)

Method: read every HTML page, all JS and `data/catalog.json` (1,000 items). Took desktop and mobile screenshots with `critique/shoot.py` (no console errors, no overflow). Ran Playwright probes on library edge cases. Re-computed the debt article's numbers. Checked the TFSA figures against current news coverage.

---

## Scores (1–10, against Legora's trust and conversion craft)

| Area | Score | One-line reason |
|---|---|---|
| Clarity (hero, 5-second test) | 7 | The "what" is clear in 5 seconds. Price, the single action and who it's for are missing above the fold. |
| Product page | 3 | It gives away a paid file. There are no real screenshots, no "what you receive" list, no version or compatibility detail, and no bundle contents. |
| Library UX | 6 | It loads fast and its filters can be linked to. Search has no synonyms, filter labels are raw data, and the UK link silently shows all 1,000 items. |
| Trust | 3 | No named person or company, no refund policy, no privacy policy, no real previews and no proof of use. Legora leads with logos, named study figures and compliance badges. |
| SEO | 3 | All 1,000 product pages are one JS-rendered `template.html?slug=`. The static canonical points to `/templates.html`, and the JSON-LD image URLs return 404. |
| Content (Journal) | 6 | Accurate and well sourced (the maths checks out). There are only 3 articles, and 2 of 3 lead to "template not found". |
| Compliance | 2 | No Terms, Privacy, Refund or Licence pages. The email capture has no CASL/CAN-SPAM consent text. The seller has no legal identity. |
| **Overall** | **3.5** | The design shows craft, but the commerce side isn't built. Today the site cannot take money, and it gives the product away. |

---

## What works (keep it)

- The hero line and the ledger mock are restrained and on-brand. The proof bar (1,000 templates / 11 collections / 0 macros) is computed from the catalog.
- "Our standard" (five rules, with a fix-it promise) is a good trust device. It makes specific claims and no hype.
- The copy voice is clean. A grep for "not X, it's Y" constructions and hype words (amazing, powerful, seamless, ultimate, effortless, premium, perfect and similar) found **zero** hits. Keep it that way.
- The library is fast (load event around 30 ms locally on a 375 KB catalog), its URL state can be shared, and the no-JS fallback is sensible.
- The Journal is accurate. Checks:
  - Debt article: I re-simulated it and got snowball $2,870.50, debt-free in month 26, and avalanche $2,090.49, debt-free in month 25. The site's $2,090.48 is a 1-cent rounding difference.
  - TFSA article: the 2026 limit of $7,000, $109,000 cumulative room, and the 2027 limit of $7,500 all match recent coverage ([MoneySense](https://www.moneysense.ca/save/tfsa-contribution-limit-2027/), [Advisor.ca](https://www.advisor.ca/tax/tax-strategies/tfsa-dollar-limit-rises-to-7500-in-2027-cra/)).
  - The RRSP limit of $33,810 for 2026 is correct.
- Disclaimers are present in the footer, the FAQ and the end of each article.

---

## Findings by area

### 1. Hero and value proposition
- The H1 "Money, kept in good order." is pleasant but says nothing about buying. The supporting line does the work. A buyer can't see a price or a "from $X" anywhere above the fold.
- Legora uses one action everywhere ("Book a demo" in the header, hero and closing section). Oak & Scroll's equivalent is "Browse the library", which is fine. The page has no closing conversion block before the footer, though. The newsletter comes last.
- The proof bar stat "Worksheets, each with instructions: 5,926" is inaccurate. Only the Start Here sheet carries instructions. Use "Worksheets across the library".
- `index.html:173` says "Five ledgers for the whole household" above **11** collection cards. Copy and data contradict each other.
- The static HTML fallback (what a no-JS crawler or a slow first paint shows) says 12 templates, 5 collections and 65 worksheets. That's stale.

### 2. Product page (`template.html`, `assets/js/product.js`)
- **Revenue leak.** The primary button reads "Download for Excel (.xlsx)" and links straight to `/api/download/<slug>` on a **$15** product. Nothing gates it (README TODO(checkout)). Anyone who can read the page source gets every file. This is the single largest problem.
- **"Use in Google Sheets"** downloads the same .xlsx (`?for=sheets` is ignored). The label promises a Sheets copy and the result is a file download. Every competitor delivers a Google Sheets "Make a copy" link. That's the norm buyers expect. `gsheet_copy_url` is empty for all 1,000 items.
- **No real screenshots.** Every product shows the same generated SVG ledger placeholder, and `previews/manifest.json` is `{"slugs": []}`. Every competitor reviewed shows 9 to 12 real screenshots plus a video, and SpreadsheetsHub links a YouTube walkthrough. To a template buyer, real screenshots are the product. Without them, conversion will be very low.
- **"What you receive" is vague.** Competitors list exact files: SpreadsheetsHub ships a sample and a blank file for each app, and the Etsy seller ships a sample, a blank and a Start Here PDF. Oak & Scroll should say: one .xlsx file, the number of sheets, a sample-data version (if any), the delivery method, and a re-download policy.
- **Compatibility is under-specified.** SpreadsheetsHub states Microsoft 365 for Windows and Mac, Excel 2019 or earlier may lack formulas, and no Numbers or LibreOffice. Oak & Scroll says only "Excel and Google Sheets". Name the minimum Excel version, the Numbers and LibreOffice status, and the mobile caveat.
- **Raw data labels show to buyers.** The chips show `budget` and `ALL`, and the sheet list shows "budget · ALL". Archetypes like `event_budget`, `savings_goal` and `business_side` appear verbatim in the library filters.
- **Worksheets have no explanation.** Sheets such as Setup and Budget have empty notes because the regex in `product.js` only covers a few names. Half of a typical sheet list has no explanation.
- **Bundles don't list their contents.** The "Budget Starter Bundle" says it holds "four most-bought pieces" but never lists them as links or shows the saving. By my sum it's $55 of parts for $34. Bundles are the highest-AOV items. Show the components and "Save $21".
- **The licence isn't stated** ("for your own household" appears only in the FAQ). Competitors state single-user personal use.
- "Also on Etsy" links to the etsy.com home page for every item (`template.html:91`). It sends buyers off-site to an unrelated page at the moment of decision. Remove it until real `etsy_url` values exist.
- There's no sticky buy bar on mobile. On a 390 px screen the buy button scrolls away by the "What's inside" section.

### 3. Library UX (1,000 items)
- **The footer "United Kingdom" link** (`partials/footer.html:13` and every page) goes to `?region=UK`. No UK items exist, so the filter is silently dropped and **all 1,000** show with no notice. Remove the link.
- **Search has no normalisation.**
  - "401k" returns 2 results and "401(k)" returns 32.
  - "paycheque" returns 14 and "paycheck" 73. Canadian and US spellings split the results.
  - "excel" returns 0, although every template works in Excel.
  - The fix is a small synonym and punctuation-strip map.
- Filter labels are raw: `ALL / CA / US`, `event_budget`, `net_worth`. Use "Works anywhere / Canada / United States" and "Event budget", "Net worth".
- The empty state exists ("No templates match"). It should suggest the nearest collection and keep a "Clear all" button in view.
- Catalog quality:
  - 40 summaries are duplicated across items.
  - Some summaries have casing errors ("canadian families", "rdsp", "cpp and ei").
  - 116 names repeat (for example Net Worth Tracker CA, US and others) and look alike in the grid. Put the region in the card title or a chip.
- Prices run $7 to $59 across 19 price points (7, 8, 9 … 17, 18, 19, 22, 34, 40, 47, 54, 59). The spread looks arbitrary. Tier them, for example $9 / $14 / $19 singles and $39 / $59 bundles. Then "Maximum price" becomes three simple choices.

### 4. Pricing and bundles
- No price appears on the home page apart from the small card prices in the "most used" grid.
- No anchor pricing and no "all access" option. Abby Organizes and SpreadsheetsHub both anchor single items against a membership or all-access bundle. With 1,000 SKUs, an "All templates, one price" licence (for example $79 to $99) is the obvious high-AOV offer.
- Bundles don't state the saving anywhere.
- Prices are USD only, though a third of the catalog is Canadian-specific. Show approximate CAD, or charge in CAD for `region: CA`.

### 5. Trust signals
- **Nobody is behind it.** The About page tells the name story and the process. It doesn't name a person, company, country or year. Legora names its CEO. Abby Organizes has a "Meet Abby" page. Add the maker's name and a photo, and name the operating company (for example "Oak & Scroll is a business of <legal entity>, Ontario, Canada").
- **No refund or guarantee policy.** Etsy and Abby Organizes give no refunds on digital goods. SpreadsheetsHub offers to fix the file or refund it. Oak & Scroll already promises "we will fix it". Turn that into a stated guarantee, for example "If a template doesn't work as described, we fix it or refund you within 30 days." That would beat two of the three benchmarks.
- **No reviews.** Correct not to fabricate any. Honest substitutes:
  - real screenshots
  - a recorded 60-second walkthrough per top-10 template
  - a sample-data file or a free "lite" template
  - verifiable "how we test" evidence, such as publishing one template's worked-example test table
  - a review widget wired to the checkout so real reviews start collecting
- **Payment trust marks** will matter once checkout exists: the processor name, Apple Pay and Google Pay, and "secure checkout by Stripe/Lemon Squeezy".

### 6. Checkout path (missing)
What's needed, in order:
1. A merchant of record that handles VAT and GST/HST on digital goods. Lemon Squeezy, Paddle or Gumroad handle sales tax for you. Stripe needs Stripe Tax set up, plus GST/HST registration once Canadian sales pass the $30,000 small-supplier threshold.
2. A "Buy – $15" button (with the price in the label) that replaces the Download button. Hosted checkout, then a thank-you page with download links and the Google Sheets copy link, plus an emailed receipt with the links again.
3. A Worker change: `/api/download/<slug>` must verify a signed, expiring token tied to the order (README TODO). Until then, remove the public download route for paid items.
4. A cart, or at least "Buy 2+, save X%", which both independent competitors use. Bundles act as the cart substitute.
5. Order lookup and re-download ("Lost your file? Enter your email").

### 7. SEO
- **1,000 product pages are client-rendered from a single `template.html?slug=…`.**
  - The static HTML has `<title>Template: Oak & Scroll</title>` and a canonical to `https://oakandscroll.com/templates.html`.
  - The body says "Loading template".
  - Google may render the JS, but the first-wave index sees 1,000 identical pages, all canonicalised to the library.
  - Bing and the AI crawlers mostly don't run JS.
  - Fix: pre-render 1,000 static files at `/templates/<slug>/index.html` (or `/t/<slug>.html`) at sync time with `sync_catalog.py`. The pipeline is already Python. Each file gets its own title, meta, canonical, Product JSON-LD and body copy. Update `sitemap.xml` to those URLs.
- In the Product JSON-LD, `"image"` points to `/previews/<slug>.png`, which doesn't exist for any of the 1,000 items, so Google reports an invalid image. The Product schema also has no `seller`, `hasMerchantReturnPolicy` or `shippingDetails`. Google wants return-policy data on merchant listings.
- Collection pages don't exist as URLs. `collections.html` is one page, and collection views are `templates.html?collection=x` query strings. Build `/collections/canada/` and similar as static landing pages with intro copy. These are your keyword hubs ("canadian budget spreadsheet", "biweekly budget template").
- The Journal pages have good Article JSON-LD. Add a `Person` author with a bio (Google helpfulness guidance, especially for YMYL finance topics). Add `FAQPage` to the home FAQ.
- `og:image` is the same generic card on every product. Generate a per-template OG image once real screenshots exist.

### 8. Journal content
- The content is accurate, sourced (CRA links) and dated ("Limits checked December 2026"). This is the strongest part of the site.
- **There are 2 broken funnels.**
  - `journal/debt-snowball-vs-avalanche.html` links to `slug=debt-payoff-planner`, which doesn't exist. The real slug is `debt-snowball-avalanche-planner`.
  - `journal/tfsa-vs-rrsp.html` links to `slug=tfsa-rrsp-room-tracker`, which doesn't exist. The likely target is `tfsa-contribution-room-tracker` or `rrsp-vs-tfsa-calculator`.
  - Readers who click the in-article CTA land on "We could not find that template."
- The zero-based article names "Zero-Based Monthly Budget" but the product is "Zero-Based Budget". It also promises a cell that "turns green at zero", which you can't verify without a screenshot. Confirm the file does this.
- Three articles can't carry SEO for 1,000 SKUs. The priority topics with purchase intent are:
  - biweekly / paycheck budgeting
  - sinking funds
  - FHSA
  - RESP
  - 401(k) vs Roth IRA
  - Each should have an inline product card in the middle of the article as well as at the end.
- Articles are anonymous ("Oak & Scroll"). For finance (YMYL), name the author and a reviewer.

### 9. Legal and compliance gaps
| Gap | Why it matters | Fix |
|---|---|---|
| No Privacy Policy | PIPEDA (Canada) and US state laws (CCPA and others) apply once you collect emails or payment data. The footer has no link. | `privacy.html`: what you collect (email, order data), processors (Cloudflare, payment provider, email provider), retention, and a contact address |
| No Terms of Sale or Licence | Defines the digital-goods licence (personal use, no resale), the limits of liability and the governing law (Ontario) | `terms.html` |
| No Refund Policy | Ontario's Consumer Protection Act and most US states expect clear disclosure. Payment processors and Google merchant listings ask for it. | `refunds.html`, plus a one-line summary next to the buy button |
| Newsletter has no consent language | CASL requires express consent, sender identification (name plus mailing address) and an unsubscribe mechanism. The README itself lists double opt-in as a TODO. | Add under the field: "Monthly email from Oak & Scroll (<legal name, address>). Unsubscribe anytime." Turn on double opt-in. |
| No seller identity | Consumer law in Canada and the US, plus Etsy's own disclosure norms | Business name and city in the footer and on the About page |
| Financial disclaimer | Present in the footer, FAQ and articles. Good. | Add one line to each product page near the price: "A record-keeping tool. Not financial, tax or legal advice." |
| Accessibility | Products sold to consumers in Ontario fall under AODA expectations | Generally good semantics already. Make sure the placeholder SVG previews have meaningful alt text once replaced. |

### 10. Copy voice
- No banned "It's not X, it's Y" constructions and no hype adjectives were found in any page or article.
- Watch these:
  - "Five ledgers" vs 11 collections (factual error).
  - "One letter a month" vs "a short note with each new template" (contradictory cadence).
  - "What's inside: Every worksheets, in order." in the static fallback of `template.html` (grammar).
  - The section label "Pairs well with" sits above "Same collection" items, which are substitutes, not complements. Pair the Zero-Based Budget with the Sinking Funds tracker, not with two other budgets.

---

## Top 15 fixes, ranked by revenue impact

1. **Stop giving away paid files and add checkout.**
   - `template.html` buy block: replace the "Download for Excel (.xlsx)" link `[data-dl-excel]` with a "Buy – $15" button (price injected in `product.js`) that goes to hosted checkout (Lemon Squeezy, Paddle or Stripe Checkout).
   - `worker/src/index.js`: make `/api/download/<slug>` require a signed, expiring order token, and return 402 without one.
   - Add `thanks.html` with the download and Sheets links.
2. **Ship real screenshots for the top 100 SKUs.** Generate PNGs per slug (LibreOffice headless or Playwright on the rendered Sheets copy), save them to `site/previews/<slug>.png`, and re-run `scripts/sync_catalog.py` so `previews/manifest.json` lists them. In `template.html`, add a 3-to-5-image gallery (Start Here, input sheet, dashboard). Today all 1,000 show the same placeholder.
3. **Pre-render the 1,000 product pages as static HTML.**
   - Extend `scripts/sync_catalog.py` to write `site/templates/<slug>/index.html` from `template.html`. Each page gets its own title, meta description, canonical, body copy and JSON-LD at build time.
   - Point `sitemap.xml`, `OS.card` links and journal links to `/templates/<slug>/`.
   - Remove the static canonical to `/templates.html` in `template.html:~10`.
4. **Deliver a real Google Sheets copy link.**
   - Populate `gsheet_copy_url` (a `…/copy` link) in the catalog for purchased items, shown only on the thank-you page.
   - Change the product-page button label to "Excel and Google Sheets included".
   - `product.js` currently makes "Use in Google Sheets" download the .xlsx.
5. **Add an "All-access" licence and show bundle savings.**
   - New catalog item `all-access` (for example $89) shown on the home page, the library header and every product sidebar as "or get all 1,000 for $89".
   - In `product.js`, for `collection === 'bundles'`, render the component list with links and a "Save $X versus buying separately" line. This needs a `components: [slugs]` field from the catalog sync.
6. **State a guarantee and publish Refund, Terms and Privacy pages.**
   - Create `site/refunds.html`, `site/terms.html` and `site/privacy.html` and link them in `partials/footer.html`.
   - Under the buy button in `template.html`, add the one line: "If it doesn't work as described, we fix it or refund you within 30 days."
7. **Fix the two broken Journal CTAs.**
   - `journal/debt-snowball-vs-avalanche.html`: change `slug=debt-payoff-planner` to `slug=debt-snowball-avalanche-planner` and "Debt Payoff Planner" to "Debt Snowball & Avalanche Planner".
   - `journal/tfsa-vs-rrsp.html`: change `slug=tfsa-rrsp-room-tracker` to `slug=tfsa-contribution-room-tracker` and fix the product name to match.
   - Add an inline product card in the middle of each article.
8. **Add a "What you receive" and compatibility block** to `template.html` below the price.
   - What you receive: 1 .xlsx file (N sheets), a sample-data version, a Google Sheets copy link, instant download, and re-download by email.
   - Compatibility: Excel 2019+/Microsoft 365 (Windows and Mac), Google Sheets. Numbers and LibreOffice not supported. Best edited on desktop.
   - Licence: personal and household use.
9. **Name the people behind it.** In `about.html`, add a "Who makes these" section with the maker's name, photo, location (Ontario, Canada), the legal entity and the year started. Add the entity and city to the footer line in `partials/footer.html`, then run `scripts/partials.py`. In the Journal Article JSON-LD, change `author` to a `Person`.
10. **Replace raw data labels with human labels.**
    - In `product.js`, map `[data-p-arch]` and `[data-p-region]` through a label map (`ALL` → "Works anywhere", `CA` → "Canada", `US` → "United States", `event_budget` → "Event budget", and so on).
    - Apply the same map in `library.js` `group()` (pass `labels`) and in `OS.card` in `site.js`, where the card meta shows "· ALL".
11. **Fix library search normalisation.** In `library.js` `norm()`, strip punctuation (`401(k)` → `401k`), and add a synonym expansion on query terms: paycheque ↔ paycheck, cheque ↔ check, excel/sheets/google → match all, organise ↔ organize, snowball → debt.
12. **Remove the dead UK link and handle unknown filter values.** Delete the `United Kingdom` `<li>` from `partials/footer.html:13` and re-run `scripts/partials.py`. In `library.js` `readURL()`, when a URL value matches no checkbox, show "No templates for region UK yet" instead of silently showing all items.
13. **Add a sticky mobile buy bar and a closing CTA on the home page.**
    - In `template.html` and `site.css`, add a fixed bottom bar under 768 px with the name, the price and the Buy button.
    - In `index.html`, add a final "Find your template / From $9" block before the newsletter, matching Legora's repeated single action.
14. **Make the newsletter CASL-compliant and consistent.** In `index.html:293-305`:
    - Add consent text with the sender identity and "Unsubscribe anytime".
    - Pick one cadence: either "One letter a month" or "a note with each new template".
    - Enable double opt-in in the Worker or email provider.
    - Offer a free lead magnet, for example the free "Start Here" budget, to raise sign-ups.
15. **Correct the factual copy and catalog errors.**
    - `index.html:173`: change "Five ledgers" to "Eleven collections for the whole household" (or drop the number).
    - Proof bar: change "Worksheets, each with instructions" to "Worksheets across the library".
    - Update the stale static fallbacks (12 / 5 / 65).
    - In `template.html`, change "Every worksheets" to "Every worksheet".
    - Fix the summary casing in the catalog source (canadian, rdsp, cpp, ei) and de-duplicate the 40 repeated summaries.
    - Fix the JSON-LD `image` in `product.js` so it uses the manifest preview, or omit it when there's none, instead of a 404 URL. Add `hasMerchantReturnPolicy` and `seller`.

Not in the top 15 but worth queuing: tier prices to 3 singles and 2 bundle price points; show approximate CAD for `region: CA` items; build static collection landing pages at `/collections/<slug>/`; write more Journal articles with purchase intent; add privacy-friendly analytics (Plausible or Cloudflare Web Analytics) so conversion can be measured without contradicting "nothing connects back to us", which describes the files, not the site; remove "Also on Etsy" until per-item URLs exist.

---

## Benchmark summary: what template buyers see before buying

| Element | Etsy (UNVERCO) | Abby Organizes | SpreadsheetsHub | Oak & Scroll |
|---|---|---|---|---|
| Real screenshots | 9 images + 2 videos | ~12 + video | Gallery + YouTube tutorial | **None (placeholder)** |
| Files listed | Sample + blank .xlsx + Start Here PDF | PDF with access link | Sample + blank × 2 apps | "One .xlsx" (FAQ only) |
| Compatibility detail | Excel 2016 tested, Sheets, no app download | Sheets only, says not Excel | M365 Win/Mac, ≤2019 caveat, no Numbers/LibreOffice | "Excel and Google Sheets" |
| Price anchor / multi-buy | 25% off 2 items | Sale price + membership | 30% off, 40% off 2+, $3.99/mo membership | None |
| Reviews | 0 (new listing) | 4.97 / 420 | Separate page | None (correctly not faked) |
| Guarantee | None (Etsy protection) | No refunds | Fix or refund | "We'll fix it" (no refund stated) |
| Creator identity | Shop, country | "Meet Abby" | Company, contact, WhatsApp | **None** |
| Disclaimer | n/a | Not financial advice | n/a | Yes (footer, FAQ, articles) |
| Checkout | Etsy | Shopify, 14 payment methods | Store | **Missing; file is free** |

Oak & Scroll beats all three on brand restraint, testing claims and editorial accuracy. It trails all three on the basics a buyer checks before paying: seeing the product, knowing the files, knowing who sells it, and being able to pay.
