# Etsy launch pack: changes since the first pack

Rebuilt 9 Dec 2026 against the upgraded engine. The first pack's INDEX.csv, SKIPPED.csv, listing.json files and build scripts are kept in `_work/pack1/` for comparison.

## Counts

| | Pack 1 | Pack 2 |
|---|---|---|
| Listings | 79 | 99 |
| Skipped | 21 | 1 |
| Images per listing | 7 | 7 (all regenerated) |
| Listings with a worked-example line | 0 | 44 |

## What changed

**Source files.** Every listing now delivers the Etsy edition of its workbook (`templates/etsy/<slug>.xlsx`, no oakandscroll.com mentions). Renders, crops, Start-Here PDFs, fallback zips and both bundle zips (All-in-One, Budget Starter) are built from those files. Each bundle zip contains Etsy-edition copies of every component, byte-identical to `templates/etsy/`.

**21 new listings.** These are templates skipped in pack 1 that now implement what their names promise: #20 Couples Budget, #23 Student Loan Repayment, #27 RRSP vs TFSA, #28 FHSA, #37/#38 Retirement Savings Projector (US/Canada), #51 RESP & CESG, #52 RRSP Deduction & Refund, #59 Mortgage Payoff (US), #61 Single-Income Family Budget, #65 Irregular Income Budget, #73 Portfolio Rebalancing, #75 Realtor Commission, #80 Car Lease vs Buy, #83 Debt Consolidation, #87 Coast FIRE, #95 Cross-Border CAD/USD, #96/#97 Parental Leave (Canada/US), #99 Mortgage Affordability (Canada), #100 Home Affordability (US). Copy, tags and feature images were written from each workbook's sheets, labels and formulas.

**Rewritten copy (pack-1 listings whose workbook changed).** I wrote 23 entries again from the new workbook facts:
- Paycheck budgets #1 and #66: added the Bills and Paycheck Plan sheets (each bill matched to the paycheck before it is due).
- #14 Emergency Fund: Fund Size sheet (essential costs times months of cover).
- #30, #31, #32, #33, #74, #76, #77 (business trackers): new Quarterly Tax sheet. The US edition shows self-employment tax and the Apr/Jun/Sep/Jan dates. The Canada edition shows both halves of CPP and the instalments.
- #56 and #57 Paycheck calculators: state and province bracket tables plus By State / By Province sheets. The old "single effective rate" limitation was removed.
- #50 529 (College Projection sheet), #78 Down Payment (Home Target sheet), #89 Kids Allowance (Allowance + Jar Ledger), #90 Teen Budget (save-first block) and #98 Roommate Splitter (rebuilt as a weighted splitter with settle-up).
- Catalog renames carried into titles and display names: #39 Multi-Year Financial Plan, #53/#54 Drawdown Planners and #88 Retirement Withdrawal Planner.
- #3 and #22 bundles: component list re-checked against the Etsy-edition zips.

The other 55 carried-over entries were re-checked against `catalog/workbook_facts.json` (sheets, Start Here text, inputs, outputs) and kept as they were.

**Prices.** These now come from `catalog/prices.json`: `price_usd` = `launch_usd`, and `regular_usd` and `price_tier` are stored in each listing.json. The total across listed items fell from $1,095 to $706.01. Examples: Biweekly Paycheck Budget went from 19 to 9.99, and the All-in-One bundle from 59 to 24.99.

**Feature images.** Hand-picked features (`FEAT` in `_build/analyze.py`) now show each template's main logic, such as Quarterly Tax, Fund Size, Leave Plan, Split settle-up, Income gap and the RRSP vs TFSA verdict. Pack 1 used automatic picks for these. The mortgage #21/#58 schedule close-up had a misplaced highlight box because the 1,000-row schedule has no column markers. It was replaced with the Calculator's interest-saved block.

**Copy rules applied to every listing.**
- Added this line to every description: "Paid through Etsy checkout; Etsy handles payment, receipts and sales tax where required. Our fix-it promise covers the file." There is no buyer-protection claim anywhere.
- No claim of testing in Excel or Google Sheets. "Works in" lists compatibility only. The statement "Formulas are limited to functions available in both Excel 2016 and Google Sheets" was checked: every function used across the 100 files is in both.
- "Checked against a worked example" appears only for the 44 templates in `engine/tests/results.json`. For the All-in-One bundle it is worded as covering the hub workbook only.
- Removed the "not mockups" ending from the AI disclosure and the "not a tax return" limitation, so no "X, not Y" constructions are left. A scan of all 99 descriptions finds no popularity claims, links, email addresses or hype adjectives.
- Start-Here.pdf no longer shows the support email or "drive.google.com". Help goes through Etsy messages only.
- New limitation lines for the new calculators: example tax and benefit values, inputs you set, and what each calculator leaves out.

**New files.** `_build/dups.py` checks for duplicates and writes `_work/dups.json`. `_build/index.py` writes INDEX.csv and SKIPPED.csv and saves the pack-1 vs pack-2 diff to `_work/changes.json`. INDEX.csv gained `regular_usd`, `worked_example` and `status` columns.

## Skipped

- #46 Rent vs Buy Calculator (US). AUDIT.csv marks it as identical to #45. Its sheet names and all 277 formulas match #45; only the sample numbers, currency format and spelling differ. It is listed once as #45 (Canada).
