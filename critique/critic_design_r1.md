# Oak & Scroll: adversarial design critique, round 1

Benchmark: legora.com (home and /customers, fetched 2026-12-09) = 10.
Evidence: fresh Playwright captures at 1440 and 390 in `/home/claude/oakandscroll/critique/r1/`
(`*-fold.png`, `*-full.png`, sliced `*-s*.png`, plus `hover-collection.png`, `hover-card.png`,
`index-t300.png`, `menu-open.png`, `filters-open-m.png`, `detail-bad.png`, `uk.png`).
Script: `critique/r1/shoot_r1.py`, `critique/r1/probe.py`. No site files were edited.

## Verdict in one paragraph

The type system and palette are tasteful, and the hero ledger is the best moment on the site. Everything after the fold falls back to a template-shop pattern. The site sells a visual product, yet it shows no real spreadsheet anywhere: 1,000 products share one grey skeleton thumbnail. It shows no proof (no reviews, buyer count, Etsy rating, named person or face). Its own data leaks onto the page: `savings_goal`, `net_worth`, `ALL`, a "Five ledgers" heading over 11 tiles, a UK footer link that filters nothing, and a Download button that returns a 404. Legora's craft comes from evidence (logos, before/after stats, certifications, a founder with a face) inside a disciplined system. Oak & Scroll has the system and lacks the evidence.

## Scores (Legora = 10)

| Dimension | Score | Why |
|---|---|---|
| Typography | 6.5 | Instrument Serif + Inter Tight is a good pairing, and the hero display is strong. Problems: the italic-accent formula ("X. *Y.*") appears on every heading on every page (14+ times), so it no longer adds emphasis. Instrument Serif is condensed, so at 22–28px card and H3 sizes it looks spindly and the hyphens in "All-in-One" and "Zero-Based" look spaced out. The About page uses browser-default `ol`/`ul` with bold run-ins. |
| Layout & rhythm | 6 | Good max-width and hairlines. But the section-head lede floats top-right, out of line with the heading baseline. Collection tile titles sit at different heights (`margin:auto` on h3). The rings art leaves about 400px of dead left column in "Our standard". Newsletter and footer form one unbroken black slab of about 900px. |
| Visual identity / distinctiveness | 5.5 | The warm paper, oak and ink look is pleasant but generic "editorial DTC". The tree-ring motif shows up as a thin, floating, decorative circle with no job to do. Strip the logo and the site could be any Notion-template shop. |
| Imagery & product visuals | 3 | The weakest area. Every card and detail preview uses the same procedurally drawn grey bar skeleton with no numbers, so a Debt Snowball looks identical to a Net Worth Tracker. There are no real screenshots, no chart previews, no sheet-by-sheet gallery and no people or context photography. Legora uses portraits, product UI and video throughout. |
| Motion & interaction | 4.5 | The hero ledger fill animation is nice. Everything else is a basic fade-in reveal. Product-card hover is a 2.5% thumbnail scale that is barely visible. The first collection tile is permanently black and reads as "selected". There are no animated counters, tabs or carousels, and no interactive preview. |
| Proof & credibility | 2.5 | The proof strip shows inventory counts ("1,000 / 11 / 5,926 / 0"), which signal a content farm more than quality. No reviews, star rating, Etsy sales or "N households", no testimonial, and no person on About. Legora puts proof right under the hero and repeats it in three forms. |
| IA & navigation | 5 | The nav is flat and short, which is good. But the taxonomy is mixed: "Canada" and "United States" sit as collections beside "Debt Freedom", which contradicts "Grouped by the question they answer". The "Format" filter lists raw archetype enums instead of file format. The footer advertises United Kingdom, and `?region=UK` silently returns all 1,000. A bad slug sticks on "Loading template". |
| Mobile | 5 | No overflow and a clean menu. But the hero ledger drops below the fold at about 8px type. The collection grid stacks into about 2,400px of text tiles. Each step icon has a different left offset. The rings art eats about 300px. The open menu has no CTA. |
| Polish / detail | 4.5 | Raw enums (`savings_goal · ALL`, `net_worth`, chips `budget`/`ALL`). Hard-coded HTML fallbacks ("12 / 5 / 65", "Five ledgers") contradict the rendered data. The Download CTA returns a 404 on a $19 product with no purchase step. Price and currency logic is unclear ("USD" on region ALL). |
| Overall: would a design-literate visitor trust and remember it | 4.5 | They would remember the hero headline and nothing else. Trust breaks as soon as they open a product page: a $19 item with a grey placeholder image, no reviews and a raw `budget` tag. |

## Top 15 fixes, ranked by impact

1. **Replace the skeleton thumbnails with real product renders.** `assets/js/site.js` (thumb render at about line 133, `.card .thumb` / `[data-preview]`), `template.html` hero preview, `previews/manifest.json`. Render each template's actual Dashboard sheet with worked-example numbers, real labels and its own chart (debt = payoff curve, net worth = stacked area, sinking funds = progress bars). Use one PNG or WebP per slug at 1200×900 and fall back to the skeleton only when missing. Cards need at least 6 archetype-specific layouts so the grid stops looking cloned.

2. **Add a real proof layer directly under the hero.** `index.html` `section.proof`, around line 156. Replace the inventory counts with buyer-facing evidence: Etsy star rating and review count, "Sold to N households since 20XX", and "Opened in Excel and Google Sheets before every release". Follow it with 3 short attributed buyer quotes (first name, city, template bought) in a quiet row. Move "1,000 templates / 0 macros" lower or drop it, because 1,000 reads as volume more than craft.

3. **Fix the dead purchase path on the product page.** `template.html` and `assets/js/product.js`: the CTAs point at `/api/download/<slug>`, which returns 404 on this static host. For a priced item, the primary CTA must read "Buy for $19" and go to checkout (Etsy, Shopify or Gumroad). Add a secondary "Preview the Start Here sheet" link. Never label a paid item "Download". Add a delivery line under the button: "Instant .xlsx download · 30-day fix-or-refund".

4. **Kill every raw data leak.** `assets/js/library.js` `group("archetype")` and the labels around lines 31–36 and 112. `site.js` card meta. `product.js` chips. Map `event_budget → Event budget`, `savings_goal → Savings goal`, `business_side → Side business`, `net_worth → Net worth`, `ALL → Any country` (or hide it), `CA → Canada`, `US → United States`. Rename the "Format" filter to "Type" and add a real Format filter (Excel / Google Sheets) only if it differs per item. Remove the "· ALL" suffix on card meta and the thumbnail sub-line.

5. **Make static fallbacks match the data.** `index.html` line 173 `#col-title` "Five ledgers for the whole household" sits over 11 tiles. Write a count-agnostic line, for example "Every household question, *its own ledger.*". Lines 159–161: set the `data-stat` fallbacks to the real values (1,000 / 11 / 5,926) so no-JS and first paint don't show 12 / 5 / 65.

6. **Remove or ship the UK region.** `partials/footer.html` line 13 and `index.html` line 323: `?region=UK` returns all 1,000 unfiltered. Either drop the link or add UK items. Also make `library.js` show an explicit "No templates for United Kingdom yet" empty state when a URL filter value has zero matches, rather than ignoring it.

7. **Give About a person and a face.** `about.html`. Add a founder block (portrait, name, one paragraph on why they build these, signature), as Legora does with its CEO vision note. Replace the browser-default `ol`/`ul` with the same `.standard-list` § clause component used on the home page, and remove the orphan centred "Browse the library" button.

8. **Ration the italic-accent device.** Every `h1 em, h2 em` across `index.html`, `templates.html`, `collections.html`, `about.html`, `journal/*.html`, `template.html`, `partials/footer.html`. Keep the italic oak accent only on the H1 of each page and the closing statement. Set section H2s in plain roman. Journal titles in particular ("How to build a *zero-based* budget") should drop it.

9. **Fix the collection grid.** `assets/css/site.css` lines 172–184. (a) Remove the permanent dark state: `.collection-card.lead` should only apply on hover, or should mark a featured tile with a reason label ("Start here"). (b) Align titles: change `.collection-card h3 { margin: auto 0 .6rem }` to a fixed top offset (`margin: 2.5rem 0 .6rem`) and push the count down with `margin-top:auto`. (c) Add a small representative thumbnail or mini chart glyph per collection. (d) On mobile (`@media (max-width:600px)`), convert to a 2-column compact grid or a horizontal scroll-snap row so the section stops taking about 2,400px.

10. **Separate the taxonomy axes.** `data/collections.json`, `collections.html`, and the home collection grid: move "Canada" and "United States" out of the collection list into a region switch (a segmented control at the top of `/templates.html` and a "Built for Canada / Built for the US" band). Collections then really are "grouped by the question they answer".

11. **Add a closing purchase CTA and separate newsletter from footer.** `index.html` `#newsletter` (line 290) plus the footer. Insert a closing band before the footer, as Legora does with its demo CTA. Use one sentence, the primary button, and one real product render. Put the newsletter on `--paper-2` rather than `band-ink` so the page does not end in about 900px of solid black.

12. **Make the product page earn $19.** `template.html`. Add a sheet gallery (one image per worksheet in "What's inside", clickable). Add a "Worked example" strip showing the real numbers the template produces. Add a 3-item product FAQ (Excel version, Mac/Numbers, refunds), a reviews block, and a sticky buy bar on mobile below 860px. Replace the chip row `Foundations · budget · ALL` with one linked collection crumb.

13. **Handle missing slugs properly.** `assets/js/product.js` lines 29–30: on not-found, replace the whole layout with a not-found state ("We couldn't find that template", search box, 3 popular cards). The current page stays on "Loading template" with live Download buttons and an empty grey preview.

14. **Fix the "How it works" art and "Our standard" dead space.** `index.html` lines 211–223 `.step-art`: each SVG uses a different internal x-offset, so the icons don't share a left edge. Set `viewBox` content to start at x=0, use a fixed 120×80 box and `display:block`. Lines 239–241 `.rings-art`: replace the decorative rings with something that proves the claim, such as a cropped real formula-test table ("Expected $780.02 · Actual $780.02 ✓"). Hide the rings below 860px.

15. **Mobile hero and menu.** `site.css` hero rules and `.ledger` below 860px: put a cropped ledger (5 rows, 13px minimum text, scaled with `font-size` rather than SVG shrink) above the CTAs, or remove it, so the 8px-text SVG stops sitting below the fold. Put the three hero checkmarks on one line (`gap:.75rem; font-size:.8125rem`) or turn them into a single sentence. Add the "Browse the library" button and the footer email to the open mobile menu (`.nav` when `[aria-expanded=true]`), which is currently 70% empty.

## Smaller notes (not ranked)
- Product-card hover is too weak to notice (`.card:hover .thumb > svg { transform: scale(1.025) }`). Add a border-colour shift, a lift of 2–4px, and an arrow reveal on the title.
- `.section-head .lede` sits top-aligned against the eyebrow. Align it to the heading baseline (`align-self:end`).
- Fonts load from Google Fonts with no `preload` for the display face, so the hero shifts from Iowan to Instrument Serif. Self-host and preload `InstrumentSerif-Regular.woff2` and the italic.
- The journal index has three entries and no imagery. Add one worked-number chart per article card and a date, because Legora's resources carry dates and visuals.
- The footer disclaimer line is fine, but it currently sits closer to the logo than to the copyright. Distribute it with `justify-content:space-between` and a set max-width.
