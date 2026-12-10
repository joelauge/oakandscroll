# Oak & Scroll: fixes for the round-3 critique

Date: 9–10 December 2026. Sources: `critic_r3.md`, `fixes_r2.md`, `engine/AUDIT.csv`, plus two coordinator messages (top-100 Etsy-pack review items; Resend chosen as email provider — forms and policy pages untouched).

Evidence is in `critique/r4/`: 113 screenshots at 1440 and 390 (`*-fold.png`, `*-full.png`, `*-scrolled.png`, `hero-t1500-*`, `filters-sheet-m`, `lightbox-d`) and the scripts `shoot_r4.py`, `axe_r4.py`, `linkcheck_r4.py`.

## Final checks (on the published `docs/`)
| Check | Result |
|---|---|
| Name-vs-file check (`engine/namecheck.py`, 53 rules + 11 negative self-tests) | 1,000 templates, **0 failing** |
| Worked-example tests (`engine/tests/results.json`) | **93 templates, 100 cases, 450 checks, 0 failed** (was 67 / 74 / 362) |
| Recalculation + error scan (`engine/tests/verify_all.json`) | **1,000 of 1,000 clean**, 769,048 formula cells |
| axe-core (WCAG 2.1 A/AA + best practice), 25 pages × 2 widths | **0 violations** |
| Internal link + asset crawl | 1,063 HTML files, 59,477 links/assets, **0 broken** |
| Console errors / horizontal overflow, 26 pages × 2 widths | none |
| Indexed pages sharing a meta description | **0** of 273 (was 173 of 243 products) |
| JSON-LD blocks that fail to parse | 0 (FAQPage 1,013, BreadcrumbList 1,048, CollectionPage 48, Article 3, Person 1, Organization 2) |
| "most-requested" / "top 20" / "not payroll-exact" on site | 0 / 0 / 0 |
| `./publish.sh` | run; `docs/` 135 MB. **Not pushed.** |

## 1. Names true to files
**New engine modules**
- `engine/archetypes/challenges.py`: one builder per challenge, each matching its name. The Goals target of a challenge goal is now a formula linked to the challenge total.
  | Template | Sheet now | Total |
  |---|---|---|
  | 52-Week (asc), Reverse 52-Week (desc) | 52 dated weeks, deposit = step × week | 1,378 |
  | 26-Paycheck | 26 biweekly paydays, rising by 10 | 3,510 |
  | $20 a Week | 52 × fixed 20 | 1,040 |
  | 365-Day Penny / Reverse | 365 dated days in 5 blocks, 0.01 × day (reverse: 366 − day) | 667.95 |
  | 100 / 200 Envelope | numbered envelopes, n × amount per number | 5,050 / 20,100 |
  | 50 Envelope for Kids | 50 × 0.10 per number, saver's name, weekly allowance, weeks to finish | 127.50 |
  | 10K / 5K | 100 squares of seeded mixed amounts summing exactly to the target (last square absorbs rounding; change the target and all squares rescale) | 10,000 / 5,000 |
  | Vacation Savings Grid | 50 squares = trip cost, days to departure, needed per week | 3,000 |
  | Emergency Fund Challenge | 50 squares = one month of listed essentials | 2,645 |
  | Couples Savings Challenge Grid | shared grid, each square claimed by Saver 1 or 2 (names drive the dropdown), per-person and joint totals | 5,000 |
  | 12-Month | yearly target ÷ 12 with actual deposits and check-offs | 6,000 |
  | $1,000 in 30 Days | 30 days, an action idea and a deposit each, summing to the target | 1,000 |
  | Christmas Countdown | holiday costs spread over weeks to a save-by date | 1,250 |
  | Save 1% More | savings rate +1 point a month on take-home pay | 5,040 |
  | Round-Up | purchase log, CEILING round-up, moved vs waiting | n/a |
  | No-Spend Weekends | 52 weekends, Sat/Sun marked separately | n/a |
  | Savings Challenge Pack | 52-Week, 26-Paycheck, 100 Envelope, No-Spend Month, 365-Day Penny + Pack Total | 10,605.95 |
- `engine/archetypes/arrears.py`:
  - **arrears** builder (mortgage, rent, CRA, IRS, utility): missed/short payments + fees = arrears balance; interest and monthly penalty on arrears; catch-up payment on top of the regular payment (or current-year instalments for tax debts); suggested catch-up to clear in N months; month-by-month plan; caught-up month; contact log.
  - **overdraft_exit**: months to exit, interest + fees on the way out, cost of staying overdrawn a year, cushion rebuild.
  - **title_loan_exit**: keep renewing vs pay down vs refinance on payment, months to get the title back, total cost; cheapest route.
  - **timeshare_exit**: cost of keeping (rising fees, assessments, loan) vs net cost of deed-back, resale, exit company; saving and breakeven year.
- `engine/namecheck.py`: reads every .xlsx (sheet XML + shared strings, ignoring Start Here and the title band, which echo the name) and fails when a promise in a name or summary has no matching sheet, label, input or value: numbers (52/26/365/N envelopes/NK target/$N in N days), penny, reverse, arrears/catch-up, couples (name only), side-by-side, RRIF, annuity, overdraft, title loan, timeshare, X vs Y, mileage, RRSP/TFSA/FHSA/RESP/401(k)/HSA, CPP/OAS, Social Security, quarterly tax, lump sum/prepayment, forgiveness, PMI, CMHC, stress test and more. Bundles are judged on their components. Self-tests run first and prove each key rule catches a mislabelled file. Wired into `sync_catalog.py` (the build stops) and `rebuild_site.sh`.
- `engine/catalog_r3.py`: every catalog change, logged to `engine/catalog_changes.json` (37 entries this round).

**Namecheck failures fixed by implementing**
- Utility Arrears Catch-Up Planner → arrears builder.
- Couples Debt Payoff → "Whose debt" column, two partner names, balance and minimums per partner.
- DINK Couple Budget (CA, US) → shared method (split 50/50, by income or custom; who owes whom).
- Mortgage Prepayment Calculator (`mortgage-vs-invest`) and Mortgage Prepayment Calculator (Canada) → anniversary lump sum, payment increase, yearly-limit check.
- HSA Receipts & Reimbursement Tracker → "Not yet reimbursed from HSA" and "Already reimbursed" totals (also on other trackers with a Reimbursed column).
- TFSA / HSA / Roth IRA growth calculators → yearly contribution-limit check (editable figure).
- Commission Sales Rep Budget (CA, US) → Base salary / Commission / Bonus income lines.
- Family Financial Binder → Recurring Bills sheet with per-month conversion and Summary total.
- Annual Financial Plan → Year Review sheet (net worth start vs end, insurance review, accounts review).

**Renamed rather than implemented** (name or summary changed to match the file)
| Slug | Old | New |
|---|---|---|
| timeshare-exit-planner | Timeshare Loan Payoff Planner | Timeshare Exit Cost Calculator (also implemented) |
| fire-couples-calculator | FIRE Calculator for Couples | Household FIRE Calculator |
| dink-savings-goals | DINK Couple Savings Goals | DINK Savings Goals |
| balance-transfer-payoff-planner | Balance Transfer Countdown Payoff Planner | Balance Transfer Payoff Planner |
| summaries only | weekly-budget-planner (#13), tuition-payment-plan-planner, personal-loan-payoff-planner, retirement-readiness-checklist, plus the 8 arrears/exit/utility planners | rewritten to describe the file |

**Slug move**: `emergency-fund-size` → `savings-rate-tracker`. The old URL serves a meta-refresh page with a canonical link to the new one and `noindex,follow` (GitHub Pages has no 301). Price key moved in `catalog/prices.json`; old file and previews removed.

## Coordinator's top-100 items
1. **CA semi-annual compounding.** #21 and #58 already default to semi-annual for CA; #99 already used it. Fixed: #45 Rent vs Buy (Canada) and the CA fixed-rate mortgage comparisons (`mortgage-renewal-comparison-canada`, `mortgage-penalty-calculator-canada`, which now open with mortgage offers, not car loans). Tested: #45 payment, #58 rate per payment.
2. **#67** Year Review sheet added (net worth, insurance, accounts). Bundle contents workbooks deliberately excluded.
3. **#86** Recurring Bills sheet added; Summary shows bills per month. Tested.
4. **#23** region-neutral labels for the ALL version ("Income this year", "Income threshold set by your plan", generic loan names); US keeps AGI/poverty guideline; CA uses Canada Student Loan names.
5. **#37** typo fixed: "(your Social Security Statement)".
6. **#83** verdict formatted: "Consolidating saves $2,381 in interest and fees" (TEXT added to the allowed-function list; it exists in Excel, Sheets and LibreOffice).
7. **#87** "Can coast?" shows Yes/No; the coast-number line holds at the FIRE number after retirement age instead of dropping to 0; coast age ignores ages past retirement.
8. **#37/#38** empty account columns read "(empty slot)".
9. **Duplicate groups** (from `etsy/_work/dups.json`):
   - Made genuinely different this round: #35/#68 (pack now has five challenge sheets), #45/#46 (CA compounding), #21/#58 (prepayment logic).
   - Legitimately the same tool for different audiences (labels, categories, sample data, region). These are good candidates for one Etsy listing with variations: #2/#29/#60/#63 budgets; #3/#22 bundle contents workbooks; #5/#11 sinking funds vs savings goals; #18/#82 event budgets with guest list; #30/#31/#76/#77 side-business trackers (Income, Expenses, Mileage, P&L, Quarterly Tax); #34/#84/#85/#91 log trackers with themed columns; #37/#38 retirement projection US/CA; #40–44/#79/#81 event budgets; #53/#54/#88 retirement drawdown (CPP/OAS, Social Security, generic); #71/#72 net worth CA/US.

## 2. One source for every number
- "most-requested" removed (home, About). Every test count on hand-written pages is a marker filled from `engine/tests/results.json` at build time (home meta description and og/twitter descriptions, home §1, founder block, About). It now reads 93.
- `/testing.html` describes the tested set as "the highest-ranked in the catalog, plus the purpose-built calculators, challenges and catch-up planners".
- Journal inline cards are generated from the catalog and `catalog/prices.json`: name, sheet count, key output, price and listing state. The cards previously showed $17/$15/$12 and now show $6.99-style launch prices. No hard-coded prices remain.
- The flagship Debt Snowball & Avalanche Planner now opens with the published worked example (furniture 1,500, card 7,000, line of credit 4,000; 275 extra), so the render, test table and journal show the same household.

## 3. Less clone sameness
- **Sample data:** multi-debt clones get seeded per-slug balances and minimums (and sometimes one fewer debt). Single-loan variants open with their own loan: HELOC, line of credit, tuition plan, balance transfer, RV loan. Arrears and exit planners have their own data.
- **Hubs:** at most one card per family ("N versions", linking to the comparison page), 12 cards per group.
- **Meta descriptions:** shared summaries get the template's name in front, and the build fails on any duplicate. 30 pages whose name repeats a higher-ranked page's name (the same file under the same title) are now `noindex,follow`, leaving 213 indexed products and 273 sitemap URLs.
- **JSON-LD:**
  - FAQPage on every product page, from the visible FAQ.
  - Person + Organization + AboutPage on About.
  - Article already existed on the three articles, with Organization as author. I left it as is rather than attribute authorship to a person.
- **Family pages:**
  - Email capture band on all 36.
  - The variant table drops columns that are the same on every row (stated once above the table).
  - "Comes set up with" is replaced by "What's different", read from each file (added sheets, a distinctive sheet subtitle, else sample rows).
  - Rows stack as cards under 600px.

## 4. Pages and polish
- `/testing.html`: "Results at a glance" table first (93 templates, cases, checks, result, jump links), then each template's cases inside a collapsed `<details>`.
- Journal article header now aligns with the body column.
- One notify label everywhere: "Get notified".
- Mobile gallery is a single swipeable row; product pages reserve space for the buy bar.
- Challenge pages open on the Challenge sheet (hero render and gallery); challenge, arrears and exit cards show their own key output.
- "Everything is an estimate for planning, not payroll-exact" → "Estimates for planning; your pay stub is the final word." This is fixed in the engine (`paytax.py`, `calculator.py`), so it now appears in 91 product pages via the files. Also reworded: "Refunds spent, not invested" → "Refunds spent (total)"; "FMLA protects your job, not your pay"; "Record locations, not secrets".

## Top-100 files changed
Both editions were rebuilt for these 21 slugs: the site edition (`templates/<slug>.xlsx`) and the Etsy edition (`templates/etsy/<slug>.xlsx`, via `--edition etsy`). A fresh Etsy build of all 100 now matches `templates/etsy/` byte-for-byte in content.

`debt-snowball-avalanche-planner` (#4), `weekly-budget-planner` (#13), `mortgage-amortization-calculator` (#21), `student-loan-payoff-planner` (#23), `rrsp-vs-tfsa-calculator` (#27), `52-week-savings-challenge` (#35), `retirement-savings-projection-us` (#37), `retirement-savings-projection-canada` (#38), `rent-vs-buy-calculator-canada` (#45), `hsa-receipts-tracker` (#49), `paycheck-calculator-us` (#56), `paycheck-calculator-canada` (#57), `mortgage-prepayment-calculator-canada` (#58), `annual-financial-plan` (#67), `savings-challenge-bundle` (#68), `100-envelope-challenge` (#69), `no-spend-challenge-tracker` (#70), `debt-consolidation-calculator` (#83), `family-financial-binder` (#86), `coast-fire-calculator` (#87), `parental-leave-budget-us` (#97).

Also note for the Etsy pack: the hero render of #35, #68, #69 and #70 is now the Challenge sheet (or Pack Total) instead of the goals Dashboard.

In total, 181 site-edition files were rebuilt this round; all are verified clean.

## Open items (owner or next round)
1. **Slug promises.** Namecheck covers names and summaries. Run against URL slugs, 14 still promise what the file lacks: `annuity-calculator`, `arm-vs-fixed-us`, `buy-vs-lease-home-office`, `commuted-value-vs-pension`, `ev-vs-gas`, `fire-couples-calculator`, `lump-sum-vs-dca`, `mortgage-vs-invest`, `pay-debt-vs-invest`, `pension-income-splitting`, `resp-growth-calculator`, `rrsp-meltdown`, `variable-vs-fixed-canada`, `w2-vs-1099`. Most are now noindex duplicates. Move them (the redirect mechanism exists: `redirect_from` in the catalog) or build the tools.
2. **Same-name SKUs.** 13 names are shared by 2–8 SKUs with the same file, for example 8 × "Retirement Drawdown Planner (Canada)" and 5 × "Loan Offer Comparison". Only the top-ranked of each is indexed. Collapsing SKUs into Etsy variations is the owner's call.
3. Founder photo (`site/assets/img/joel.jpg`); the hook still exists.
4. Frozen policy pages are unchanged. `terms.html` §8 "We test our formulas against worked examples" is now true for 93 of 1,000 templates.
