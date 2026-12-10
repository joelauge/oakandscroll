# Hero product: Debt Payoff Tracker — Plan + Payment Log

Built 10 Dec 2026 from the launch spec in `framework/BUYERS.md` (section 4). Every must-have below traces to a buyer complaint in `framework/evidence.csv`.

## 1. What ships

| Slug | Edition | File (site / Etsy) | Price (launch / regular) |
|---|---|---|---|
| `debt-payoff-tracker` | General (US labels, USD) | `templates/debt-payoff-tracker.xlsx` / `templates/etsy/debt-payoff-tracker.xlsx` | $19.00 / $24.00 |
| `debt-payoff-tracker-canada` | Canada (CAD) | `templates/debt-payoff-tracker-canada.xlsx` / `templates/etsy/debt-payoff-tracker-canada.xlsx` | $19.00 / $24.00 |
| `debt-free-kit` | Bundle: tracker + Credit Card Payoff Calculator + Sinking Funds Tracker + Biweekly Paycheck Budget | `templates/debt-free-kit.xlsx` (contents workbook) | $34.00 / $39.00 |
| `debt-free-kit-canada` | Bundle (CAD): Canada tracker + `credit-card-payoff-calculator-canada` + `sinking-funds-tracker-canada` + `biweekly-paycheque-budget-canada` | `templates/debt-free-kit-canada.xlsx` (contents workbook) / `templates/etsy/debt-free-kit-canada.xlsx`; zip `templates/bundles/debt-free-kit-canada.zip` | $34.00 / $39.00 |

All four are tier `hero` in `catalog/prices.json`. Catalog entries are at the top of `catalog/portfolio1000.json` and `catalog/top100.json` with `"hero": true` and ranks 1 to 4. Those ranks repeat existing ranks 1 to 4; nothing was renumbered. Both trackers are in the existing `debt-freedom` collection; there is no collection called `debt`.

The Canada kit (rank 4, `"hero": true`, collection `bundles` like the US kit) has no CA catalog entries to reuse for its other three parts, so they are new CA-region entries at the end of `portfolio1000.json` (ranks 1001 to 1003) built by the same archetypes via `region: CA`: CAD, "paycheque", "Chequing", a Visa sample and a statement note on the card calculator, Canadian sinking funds (winter tires, property tax, dental & vision), and a take-home estimate after income tax, CPP and EI on the budget (`params.preset_net_pay`). Worked-example cases: `ca_kit_cases()` in `engine/tests/worked_examples.py`.

Builder: `engine/archetypes/debt_tracker_v2.py` (`params.builder = "debt_tracker_v2"`, `params.edition = "us" | "ca"`). Both editions come from the same code; the Canada edition changes debt types, sample data, semi-annual mortgage compounding, CAD labels and "paycheque".

Build:

```
python engine/build.py --catalog catalog/top100.json --slug debt-payoff-tracker --slug debt-payoff-tracker-canada --slug debt-free-kit
python engine/build.py --catalog catalog/top100.json --edition etsy --slug debt-payoff-tracker --slug debt-payoff-tracker-canada --slug debt-free-kit
python engine/build.py --catalog catalog/portfolio1000.json --slug debt-free-kit-canada --slug credit-card-payoff-calculator-canada --slug sinking-funds-tracker-canada --slug biweekly-paycheque-budget-canada
python engine/build.py --catalog catalog/portfolio1000.json --edition etsy --slug debt-free-kit-canada --slug credit-card-payoff-calculator-canada --slug sinking-funds-tracker-canada --slug biweekly-paycheque-budget-canada
```

Previews: `templates/previews/{catalog,cards}/<slug>.png` and `templates/previews/sheets/<slug>/NN-<sheet>.png`. The Etsy editions have the same set under `templates/etsy/previews/`, with no site address in the header.

## 2. Compatibility contract (must-have 14)

- **Functions:** the file uses only these 35 functions: ABS, AND, COUNTA, COUNTIF, COUNTIFS, DATE, DAY, EDATE, EOMONTH, IF, IFERROR, INDEX, INT, ISNUMBER, LEFT, MATCH, MAX, MIN, MONTH, N, NOT, OR, PMT, REPT, ROUND, ROUNDUP, ROW, SUM, SUMIF, SUMIFS, SUMPRODUCT, TEXT, TODAY, UPPER and YEAR. All of them exist in Excel 2007+ and Google Sheets.
- **Not used:** LET, LAMBDA, XLOOKUP, SORTBY, SEQUENCE, FILTER or UNIQUE, and none of the Excel 2019 additions (IFS, MAXIFS, MINIFS, SWITCH, TEXTJOIN, CONCAT).
- **Formula scan:** the scan covers every cell, conditional format, validation and defined name. It found no array formulas, no spill or `@` references, and no `_xlfn.` or `_xlws.` tags in the XML.
- **No macros, no external links, no bank connection.** Checkboxes are replaced by a "Y" dropdown, because checkboxes fail in the mobile apps.
- **Conditional formats** use same-sheet references only, because Google Sheets drops cross-sheet references in conditional formats.
- **Charts** take their data from visible cells, because charts skip hidden rows and columns.
- **`kit.ALLOWED_FUNCTIONS` change:** `REPT` was added. It is 2016-safe and Sheets-safe, and it draws the progress bars.

## 3. How it calculates

The same row means the same month on every month-indexed sheet: row 19 + n is month n. Hidden calculation sheets:

| Sheet | Role |
|---|---|
| `cMon` | Per-month shared inputs:<br>• extra for the month (monthly, or per biweekly paycheck × paydays in the month, or the one-month override)<br>• "extra goes to"<br>• lump sums (plan order, and per debt)<br>• each debt's annual rate after rate changes<br>• each debt's monthly rate (the promo rate while the month starts before the promo end date; semi-annual `(1+APR/2)^(1/6)-1` for Canadian mortgages) |
| `cPlan` | The plan from the plan start date (the baseline you mark Y against). |
| `cProj` | Your real track. Months before today are the actual balances. In the current month it assumes the rest of this month's plan gets paid: `min(actual, actual + logged - planned)`. After that it follows your plan from those real balances. It drives the debt-free date, "plan order now" and the payoff months. |
| `cS2`, `cS3` | Two configurable scenarios (strategy, extra +/-, lump sums on or off) from the plan start. |
| `cMin` | Minimums only. |
| `cAct` | Actual balances from the log, for 120 tracked months. For each debt and month: paid by due date, paid by calendar month, Y amounts, and the balance. The balance is `round(prev + max(0,prev)*rate, 2) + fees/adjustments - payments`, or a statement result when one exists. |

The engine works out each month and each debt (30 debts × 360 months, all non-array formulas):

1. `owed = ROUND(prev × (1 + monthly rate), 2)`.
2. `base = MIN(owed, minimum + direct lump)`. The minimum is `MAX(min $, ROUND(min % × owed, 2))`, and is 0 while the debt is paused.
3. `room = owed - base`, but 0 for debts that are excluded, paused or paid off.
4. `pool = budget + plan-order lumps + direct lumps - SUMIF(not excluded, base)`. The budget is the minimums at plan start of debts not excluded, plus the extra. Because the budget stays the same, paid-off minimums roll forward, and a direct lump bigger than its debt overflows into the pool.
5. Priority key:
   - Snowball: this month's balance.
   - Avalanche: this month's rate, so a 0% promo moves up the month it ends.
   - Custom: your order.

   Keys are made unique by debt number.
6. `extra = MAX(0, MIN(room, pool - SUMIF(keys,"<"&key,rooms)))`. This is a greedy waterfall with no sorting functions. "Extra goes to" puts that month's chosen debt first.
7. `balance = ROUND(owed - base - extra, 2)`.

Size: about 340,000 formulas and 5.3 MB per edition. Building takes about 10 seconds. A full LibreOffice recalculation takes about 20 seconds.

## 4. Sheets, and the complaint each feature answers

Numbers in brackets are the must-have rows in BUYERS.md §4. Sources are from evidence.csv.

### Start Here
- **Four steps:** clear the sample, list debts and pick a plan, pay then mark or log, check in monthly. **[16]** Broken or confusing files and no support are the top 1-2 star themes (SpreadsheetsHub, SpreadsheetsCrafter Trustpilot).
- **Clearing the sample:**
  - Each input sheet shows a clay "SAMPLE: select B8:F1507 and press Delete" line. The line disappears once the block is empty.
  - Six defined names (`Sample_Debts`, `Sample_PaymentLog`, `Sample_PaidMarks`, `Sample_LumpSums`, `Sample_Statements`, `Sample_RateChanges`) select each block from the Excel Name Box.
  - A cleared file recalculates with zero errors and shows "—" in place of dates.
- **Tips:**
  - How the money moves
  - Pause and exclude
  - 0% promos
  - "Missed a few weeks?" **[10]** (ADHD and neglect threads; Substack "zero days to maintain")
  - Re-plan
  - Excel 2016+, Mac and Google Sheets **[14]**
  - Private by design (no bank login, no subscription) **[15]**: subscription fatigue (r/ynab ×4, ChooseFI) and refusal to link banks (myFICO)
  - Canadian details (Canada edition only)

### Dashboard
- **Headline:** "Debt-free date (from what you paid)", next to the planned date and "N mo ahead/behind". **[2]** Tiller "Budget vs Actual" request; real vs projected date.
- **KPIs:** owed now, debts cleared, paid off so far, % of the way, interest and fees so far, interest still to come, pay this month and focus debt. **[9]** No starting balance, so no progress (Debt Payoff Planner). Also: interest saved against minimums only.
- **Visuals:**
  - Progress bar
  - Native charts: plan vs real balance (line), paid off vs still owed (doughnut), paid and owed by debt (stacked bars, first 12 debts)
  - "Your debts" table with status, payoff month and plan order

  These answer the wish for visual progress (ADHD restarters).
- **Mortgage:** the headline excludes any debt whose type starts with "Mortgage", in the Ramsey style. The Canada edition adds a "Mortgage-free" line.

### Debts (30 rows) **[12]**
More than 20 creditors (Vertex42), debt owed to a person (Tiller 9300) and DMPs (Tiller 11919) are covered:
- **Type list (Lists sheet, editable):**
  - General edition: credit card, store card, personal loan, auto, student, medical, debt management plan, loan from family/friend, LOC, HELOC, BNPL, tax, mortgage, other.
  - Canada edition: credit card, store card, line of credit, HELOC, car loan, Canada student loan (federal, 0%), provincial student loan, CRA balance owing, personal loan, DMP, family loan, BNPL, mortgage (semi-annual), other.
- **Original balance and balance on start date → Balance now, Paid so far, % paid off, progress bar.** **[9]**
- **Minimum $ plus optional "Min % of balance"** (card rule). This reuses the min-rule idea in the credit-card calculator's spec. **[1]** Only minimums could be recorded (Debt Free Box).
- **Due day → Status:** Paid for {date} / Due {date} / Overdue? / Below minimum / Paused / Paid off / No due day. The status uses each payment's date against due-date cycles, so a payment made early covers the next due date and is never flagged. **[11]** Paid-on-time debts flagged past due (Debt Payoff Planner reviews).
- **Promo APR and Promo ends:** the regular APR applies from the month after. "To clear before promo ends" gives the monthly payment needed. It shows moss if your plan clears the balance in time and clay if it won't. **[7]** Vertex42 reader request; a Debt Free Box reviewer left for an app that had it.
- **Order (Custom), Pause until, Exclude from rollover.** **[4][5]** Forced snowball or avalanche (Debt Payoff Planner); "pause some debts"; keep a paid-off bill's payment from rolling forward.
- **"Plan order now"** ranks on the real current balance (or this month's rate). **[4]** Tiller 8129 sorted on the starting balance and picked the wrong debt.
- **Paid-off debts stay listed, greyed, with their history and payoff month.** **[9]** Debt Free Box only lets you delete.
- **Plan settings:**
  - Start month and strategy
  - Extra amount, monthly or every biweekly paycheck/paycheque, with the first payday
  - "Today's date" (blank = today), plus the resulting monthly debt budget
- **Interest & fees so far:** `balance now - start + paid`.

### Payment Log (phone-sized) **[1][17]**
- **Four input columns:** Date, Debt (dropdown), Amount, Type. Optional Note.
- **"Counts for" column:** shows the month each payment covers.
- **Types:**
  - Regular, Extra and Lump sum are payments.
  - Fee and Interest adj. (+/-) change the balance without being a payment.
  - Refund/credit lowers the balance.
- **1,500 rows.** Helper columns are hidden. The sheet prints in portrait.
- Answers: can't enter payments and editing balances by hand (Debt Free Box); actuals missing (Tiller 8129); a wish for a phone version (TheWeeklyCrew reviews); Google Form workaround (r/ynab).

### Payoff Plan **[3][4][6]**
- **Grid:** 360 months × 30 debts, each with "Pay" and a "Paid?" dropdown.
  - Y records the planned amount in one step.
  - Any logged payment for that debt and due month replaces the Y, so nothing is counted twice.
  - Answers: tedious entry (Debt Payoff Planner) and checkboxes that fail on mobile (Etsy 1573451680).
- **Per month:**
  - "Extra (this month)" replaces the usual extra for that one month.
  - "Extra goes to" puts that debt first for the month whatever the strategy. **[4]**
- **Shown for each month:** planned total and focus debt.
- **KPIs:** this month, plan says pay, focus, planned debt-free date.

### Plan vs Actual **[2]**
- **Monthly table (120 months):**
  - Planned, paid (by the due date each payment covers), difference and running difference
  - Planned balance and real-track balance
  - Ahead / On plan / Behind
- **Summary:** "Through last month" totals, plus "This month so far: paid X of Y planned". The current month never reads as behind before its due dates.
- **Month picker:** every debt's planned, paid, difference, planned balance and actual balance for any month, with notes such as "Paid 29 more", "Short 343" or "Not paid yet".
- Answers: Tiller "Budget vs Actual" request; a Vertex42 reader wants the paid date and amount recorded.

### Scenarios **[13][8]**
- **One table, no file copying:**
  - Your plan
  - Scenario 2 and Scenario 3 (each with strategy, extra +/- and lump sums Y/N; defaults are "+$100 a month" and "Avalanche")
  - Minimums only
  - Your real track
- **Columns:** debt-free month, months, total interest, interest saved vs minimums, and difference vs your plan.
- **Chart:** balance by scenario over 15 years.
- Answers: Tiller 24011 scenario request.
- **Target date:** "I want to be debt-free by" gives the months (this month through the target) and the monthly payment needed. It sums PMT for each debt from its start-of-month balance at its current rate. It also shows your plan now and the extra needed. Answers: Debt Free Box review.

### Lump Sums **[6]**
- **Inputs:** date, amount, goes to (a debt, or "Plan order (focus debt)"), what it is. 60 rows.
- **Overflow:** a lump bigger than its debt flows on to the focus debt.
- Answers: tax refund and bonus requests (Debt Free Box; Tiller 24011 ×2).

### Statement Checks **[10]**
- **Inputs:** statement date, debt, statement balance. 200 rows.
- **Outputs:**
  - Sheet expected, difference, and what the difference means: "interest or fees the sheet did not have" / "a payment or credit not logged?"
- **Rules:**
  - The latest check in a month wins.
  - Payments and fees dated after the statement (same month) are applied on top.
  - The corrected balance is used from then on.
- **Catch-up:** after weeks away, add today's balance for each debt.
- Answers: manual balance updates for unsynced banks (Tiller 23521); surviving neglect (ADHD and Substack evidence).

### Rate Changes (both editions; featured in Canada)
- **Inputs:** date, debt, new APR, why. 100 rows.
- **Rule:** the new rate applies from the month of the date onward. A running promo still wins.
- **Used for:** LOC and HELOC prime moves, variable card APRs and the CRA prescribed rate (quarterly). Canada edition spec: "HELOC (variable rate with a rate-change log)".

### Canada edition additions
- **CAD labels** on balance headers and KPIs. "Paycheque" throughout.
- **Types:**
  - Line of credit
  - HELOC
  - CRA balance owing (prescribed rate; log quarterly changes)
  - Canada student loan (federal, 0%), alongside a provincial student loan with interest
  - Family loan
  - Mortgage (semi-annual)
- **Mortgage compounding:** `(1+APR/2)^(1/6)-1` a month, the same formula as `mortgage-prepayment-calculator-canada` and `calculator.py`.
- **Biweekly cadence:** "Every paycheque (biweekly)" counts the paydays in each month, so 3-paycheque months get 3× the extra.
- **Sample household:**
  - Visa, LOC, HELOC, car loan, federal and Ontario student loans, CRA arrangement, store card on a 0% plan, loan from parents
  - Mortgage excluded from rollover
  - Rate changes for prime and CRA
  - $125 extra per paycheque

## 5. Worked-example tests

`engine/tests/hero_cases.py` holds 12 cases and 80 checks, run by `engine/tests/worked_examples.py`. Each case:

1. Clears the shipped sample.
2. Types a scenario.
3. Recalculates headless in LibreOffice.
4. Compares named cells with values from hand arithmetic, closed forms (PMT, `(1.025)^(1/6)`) or `Model`.

`Model` is a month-by-month reference written in plain Python from the rules in section 3. Nothing is read back from a workbook to build an expected value. Two cases also assert their premise in Python: that Card A is the smallest *current* balance, and that the promo card becomes the avalanche focus in July.

Run: `python engine/tests/worked_examples.py --slug debt-payoff-tracker debt-payoff-tracker-canada`

**12 cases, 80 checks, 0 failed** (LibreOffice 24.2.7.2, run 2026-12-10). The full suite (`python engine/tests/worked_examples.py`, which writes `engine/tests/results.json`) went from 100 cases / 450 checks to 112 cases / 530 checks, with 0 failed.

| # | Case | Edition | Scenario | Checks | Result |
|---|---|---|---|---|---|
| 1 | Snowball ranks on the current balance | General | Snowball, 200 extra. Start balances A 3,000 / B 2,000 / C 1,200, so the plan starts on C. A 2,500 lump sum on A in January makes A the smallest current balance: it must be first now. | 8 | PASS |
| 2 | Avalanche ranks on this month's rate (0% promo) | General | Avalanche, 300 extra: a 23.99% card at 0% until Jun 30, a 15% card, a 9% car loan. Avalanche ranks by this month's rate, so the 15% card is first until the promo ends. | 6 | PASS |
| 3 | Payment log, Paid? marks, plan vs actual, due status | General | Two debts. January marked Y for both. February: Visa 250 logged plus a 35 fee; Loan marked Y. Loan's March payment made Feb 25 (due the 5th). Today Mar 3. | 11 | PASS |
| 4 | Lump sums (direct, overflow, plan order) | General | Three debts, 150 extra. Lump sums: 2,000 to Small in Feb (more than it owes), 1,000 to the plan order in Apr, 500 to Big in Jun. | 8 | PASS |
| 5 | 0% promo expiry and payment to clear it | General | One store card, 2,400 at 0% until Mar 31 then 29.99%, paying 150 a month. | 5 | PASS |
| 6 | Pause and exclude from rollover | General | Card 2,500 (focus), student loan paused until Apr 1, a 380 DMP excluded from rollover; 100 extra. | 7 | PASS |
| 7 | Target date to monthly payment | General | Debt-free by Dec 2029 from Jan 2027 (36 payments): Visa 5,000 at 21.99%, family loan 2,000 at 0%, car 12,000 at 6.9%. | 4 | PASS |
| 8 | Statement reconciliation | General | One card: Y in Jan and Feb, 120 on Mar 5, statement 2,850.00 on Mar 20, 200 extra on Mar 25. | 5 | PASS |
| 9 | Scenario comparison | General | Four debts, Snowball with 150 extra (Visa minimum 3% of balance, at least 35) against +100 a month, Avalanche, and minimums only. | 9 | PASS |
| 10 | 'Extra goes to' override and Paid? quick entry | General | Snowball with 200 extra; in February, 500 extra goes to C (override). Jan and Feb marked Y for every debt. | 6 | PASS |
| 11 | Canada: semi-annual mortgage + LOC rate change | Canada | Canada: 300,000 mortgage at 5% compounded semi-annually over 25 years (excluded from rollover) and a 10,000 line of credit at 9% that drops to 8.5% on Apr 11. | 5 | PASS |
| 12 | Canada: biweekly paycheque cadence | Canada | Canada: 100 extra per biweekly paycheque from Jan 8, 2027; CRA balance 3,000 at 8% and a 0% federal student loan. | 6 | PASS |

Every check:

**1. Snowball ranks on the current balance**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Plan month 1 focus (smallest start balance: Loan C) | `Payoff Plan!G20` | Loan C | Loan C |
| Card A balance now (after the 2,500 lump sum) | `Debts!P14` | 438.76 | 438.76 |
| Snowball order now: Card A first (smallest CURRENT balance) | `Debts!W14` | 1 | 1 |
| Order now: Loan C second | `Debts!W16` | 2 | 2 |
| Order now: Card B last | `Debts!W15` | 3 | 3 |
| Card A paid off by (projected) | `Debts!U14` | 2027-04-01 | 2027-04-01 |
| Debt-free month count from plan start (real track) | `Scenarios!G14` | 13 | 13 |
| Interest still to come (real track) | `Dashboard!G10` | 302.61 | 302.61 |

**2. Avalanche ranks on this month's rate (0% promo)**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Month 1 focus (highest rate this month: promo card is at 0%) | `Payoff Plan!G20` | Card 15% | Card 15% |
| Month 7 focus (promo has ended: 23.99% now highest) | `Payoff Plan!G26` | Promo card | Promo card |
| Month 1 payment, Card 15% | `Payoff Plan!J20` | 350.00 | 350 |
| Month 7 payment, Promo card | `Payoff Plan!H26` | 360.00 | 360 |
| Plan: months to debt-free | `Scenarios!G10` | 22 | 22 |
| Plan: total interest | `Scenarios!H10` | 1,074.81 | 1,074.81 |

**3. Payment log, Paid? marks, plan vs actual, due status**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Visa balance now | `Debts!P14` | 3,881.41 | 3,881.41 |
| Loan balance now | `Debts!P15` | 2,509.12 | 2,509.12 |
| Visa paid so far (Y in Jan + 250 logged) | `Debts!Q14` | 350.00 | 350 |
| Loan status: Feb 25 payment counts for Mar 5 (paid early, not overdue) | `Debts!T15` | Paid for Mar 5 | Paid for Mar 5 |
| Visa status | `Debts!T14` | Due Mar 15 | Due Mar 15 |
| Feb planned total | `Plan vs Actual!D21` | 320.00 | 320 |
| Feb paid total (by due date) | `Plan vs Actual!E21` | 470.00 | 470 |
| Running difference after Feb | `Plan vs Actual!G21` | 150.00 | 150 |
| Month view (Feb) Visa: planned | `Plan vs Actual!M20` | 100.00 | 100 |
| Month view (Feb) Visa: paid | `Plan vs Actual!N20` | 250 | 250 |
| Month view (Feb) Loan: paid (Y + early March payment belongs to March) | `Plan vs Actual!N21` | 220.00 | 220 |

**4. Lump sums (direct, overflow, plan order)**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Feb: Small gets its lump (capped at what it owes) | `Payoff Plan!H21` | 738.45 | 738.45 |
| Feb: the overflow goes to the next focus (Middle) | `Payoff Plan!J21` | 1,561.55 | 1,561.55 |
| Apr: plan-order lump goes to the focus debt | `Payoff Plan!J23` | 1,300.00 | 1300 |
| Jun: lump to Big on top of its minimum | `Payoff Plan!L25` | 760.00 | 760 |
| Jun planned total | `Payoff Plan!F25` | 1,060.00 | 1060 |
| Plan: months to debt-free | `Scenarios!G10` | 21 | 21 |
| Plan: total interest | `Scenarios!H10` | 907.22 | 907.22 |
| Without lump sums (Scenario 2, N) | `Scenarios!G11` | 29 | 29 |

**5. 0% promo expiry and payment to clear it**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Interest in March (promo, 0%) | `Payoff Plan!BR22` | 0.00 | 0 |
| Interest in April (29.99% from the month after the end date) | `Payoff Plan!BR23` | 48.73 | 48.73 |
| To clear before promo ends (2 months left) | `Debts!V14` | 1,200.00 | 1200 |
| Paid off by | `Debts!U14` | 2028-07-01 | 2028-07-01 |
| Plan: total interest | `Scenarios!H10` | 437.54 | 437.54 |

**6. Pause and exclude from rollover**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Jan: paused student loan pays 0 | `Payoff Plan!J20` | 0.00 | 0 |
| Jan: its 120 goes to the focus (Card = 75 + 100 + 120) | `Payoff Plan!H20` | 295.00 | 295 |
| Apr: student loan resumes | `Payoff Plan!J23` | 120.00 | 120 |
| Apr: DMP final payment (excluded, minimum only) | `Payoff Plan!L23` | 80.00 | 80 |
| May: DMP paid off, its 100 does not roll (total = 75+120+100 only) | `Payoff Plan!F24` | 295.00 | 295 |
| Card paid off by | `Debts!U14` | 2028-02-01 | 2028-02-01 |
| Plan: months to debt-free | `Scenarios!G10` | 40 | 40 |

**7. Target date to monthly payment**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Months to target (this month through Dec 2029) | `Scenarios!D17` | 36 | 36 |
| Monthly payment needed (sum of PMT per debt) | `Scenarios!C18` | 616.46 | 616.46 |
| Your plan now (minimums + extra) | `Scenarios!F18` | 750 | 750 |
| Extra needed | `Scenarios!H18` | 0 | 0 |

**8. Statement reconciliation**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Sheet expected on the statement date | `Statement Checks!E8` | 2,786.41 | 2,786.41 |
| Difference (interest/fees the sheet did not have) | `Statement Checks!F8` | 63.59 | 63.59 |
| Balance now = statement - payment made after it | `Debts!P14` | 2,650.00 | 2650 |
| Paid off by (projected from the corrected balance) | `Debts!U14` | 2029-07-01 | 2029-07-01 |
| Interest still to come | `Dashboard!G10` | 729.23 | 729.23 |

**9. Scenario comparison**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Your plan: months | `Scenarios!G10` | 33 | 33 |
| Your plan: interest | `Scenarios!H10` | 3,593.33 | 3,593.33 |
| +100 a month: months | `Scenarios!G11` | 29 | 29 |
| +100 a month: interest | `Scenarios!H11` | 2,983.27 | 2,983.27 |
| Avalanche: months | `Scenarios!G12` | 33 | 33 |
| Avalanche: interest | `Scenarios!H12` | 3,593.33 | 3,593.33 |
| Minimums only: months | `Scenarios!G13` | 166 | 166 |
| Minimums only: interest | `Scenarios!H13` | 9,237.98 | 9,237.98 |
| Interest saved vs minimums (your plan) | `Scenarios!I10` | 5,644.65 | 5,644.65 |

**10. 'Extra goes to' override and Paid? quick entry**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Feb: 'extra goes to' C, with a one-month extra of 500 | `Payoff Plan!L21` | 650.00 | 650 |
| Feb: A only gets its minimum | `Payoff Plan!H21` | 45.00 | 45 |
| Feb focus shown | `Payoff Plan!G21` | C | C |
| C balance now (Y = paid as planned, both months) | `Debts!P16` | 4,299.00 | 4299 |
| Paid so far, all debts | `Debts!Q44` | 1,230.00 | 1230 |
| A status (Feb 10 due date covered by the Y) | `Debts!T14` | Due Mar 10 | Due Mar 10 |

**11. Canada: semi-annual mortgage + LOC rate change**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| Mortgage payment (semi-annual compounding, 25 yrs) | `Payoff Plan!H20` | 1,744.81 | 1,744.81 |
| Planned balance after month 1 (mortgage at (1.025)^(1/6)-1 a month + LOC) | `Payoff Plan!BQ20` | 309,367.36 | 309,367.36 |
| Mortgage planned balance after 12 months | `Plan vs Actual!P20` | 293,768.29 | 293,768.29 |
| LOC interest in March (9%) | `Payoff Plan!BR22` | 73.12 | 73.12 |
| LOC interest in April (8.5% from the change) | `Payoff Plan!BR23` | 68.16 | 68.16 |

**12. Canada: biweekly paycheque cadence**

| Check | Cell | Expected | Actual |
|---|---|---|---|
| January: 2 paycheques (Jan 8, 22) | `Payoff Plan!F20` | 460 | 460 |
| April: 3 paycheques (Apr 2, 16, 30) | `Payoff Plan!F23` | 560 | 560 |
| March: extra overridden to 0 | `Payoff Plan!F22` | 260 | 260 |
| Federal student loan: no interest | `Debts!X15` | 0.00 | 0 |
| Plan: months to debt-free | `Scenarios!G10` | 26 | 26 |
| Plan: total interest (CRA only) | `Scenarios!H10` | 104.68 | 104.68 |

Tolerances:
- Money: 1 cent.
- Multi-year interest totals: 5 to 10 cents, because 30+ months of per-month rounding stack up.
- Target payment: 2 cents.
- Months, dates and text: exact.

Other checks on the shipped files:

| Check | debt-payoff-tracker | debt-payoff-tracker-canada |
|---|---|---|
| `engine/verify.py`: openpyxl reload, function allow-list lint, LibreOffice recalculation, every formula cell scanned for errors (site and Etsy files) | 339,763 formulas, 0 errors, 0 lint | 339,764 formulas, 0 errors, 0 lint |
| Same, on a copy with all sample data cleared | 0 errors; dates show "—" | 0 errors; dates show "—" |
| Stress copy: 30 debts, 210 log rows of every type, statement checks, rate change, lumps (incl. one far larger than its debt), overrides, Y marks | — | 0 errors |
| Formula scan (cells, conditional formats, validations, defined names; raw XML for `_xlfn.`/`_xlws.`) | 0 post-2016 functions, 0 array formulas, 0 spill refs | same |
| `engine/namecheck.py --slug debt-payoff-tracker debt-payoff-tracker-canada debt-free-kit` | pass | pass (kit: pass) |
| Etsy editions: no "oakandscroll" in any XML part | clean | clean |

## 6. Known limits

1. **Monthly interest.** Interest is charged once a month on the month-start balance at APR/12 (semi-annual equivalent for Canadian mortgages). Daily-interest cards and CRA's daily compounding are therefore estimates; Statement Checks true them up. Deferred-interest ("no interest if paid in full") promos that charge back interest are not modelled.
2. **Rate timing.** A rate change applies to the whole month of its date. A promo applies to every month that starts before the end date.
3. **Horizons.**
   - The plan runs 360 months (longer shows "30+ yrs").
   - Actuals are tracked for 120 months from the plan start. After 10 years, re-plan.
   - Charts show the first 120 months (dashboard), the first 180 months (scenarios) and the first 12 debts (bar chart).
4. **Capacity.** 30 debts, 1,500 log rows, 60 lump sums, 200 statement checks, 100 rate changes.
5. **Snowball focus.** Snowball ranks by this month's balance, re-ranked every month. If a non-focus debt with a large minimum falls below the focus debt, it becomes the focus. That is consistent with "smallest balance first", but it can differ from a list frozen on day one. Avalanche breaks ties by the smaller balance.
6. **The plan is a baseline.** Plan vs Actual compares against the plan from your start date. Re-planning is manual: copy Balance now, paste values into Balance on start date, then set a new start month. The real-track date and the Dashboard always use real balances, so day-to-day use needs no re-plan.
7. **Scenarios.** Scenarios 2 and 3 and Minimums only run from the plan start, not from today. "Your real track" is the from-today line. This keeps log edits from recalculating four engines.
8. **Target-date payment.** This is the sum of each debt's level payment at its current rate. It ignores a promo that ends inside the window and the effect of rollover. Avalanche with that budget should finish on or before the target. Check by typing the extra needed into Scenario 2.
9. **Paid? marks.**
   - Y has no date.
   - If a statement check falls in the same month, the Y payment is assumed to be in the statement.
   - Y counts for the due month of its row. A logged payment for the same debt and due month replaces it.
10. **Late payments.** A payment made after its due date counts toward the next due date, as card cycles do. Status then shows "Paid for {next date}" rather than flagging the late month; Plan vs Actual shows that month short and the next one over.
11. **Statement timing.** Interest between a statement date and month end is not added for that month.
12. **Log entries outside the plan.** Payments dated before the plan start, or more than 360 months after it, are ignored and flagged "Outside the plan". Statement checks outside the 120 tracked months are flagged.
13. **Exclude and pause override "extra goes to".** An excluded debt never takes extra, even when "extra goes to" names it. A lump sum sent to an excluded debt that is larger than its balance does not overflow to other debts. A paused debt picked as "extra goes to" is skipped until its pause ends.
14. **Mortgages.** The debt-free headline leaves out any debt whose type starts with "Mortgage", so keep that word in the type name.
15. **Not tested on real Excel or Google Sheets.** Recalculation was tested in LibreOffice only. Spec item 14 asks for a manual pass on Excel for Mac and the Google Sheets mobile app before launch. Expect Google Sheets' first import of a 340k-formula file to take a while. After that, a log edit recalculates about 70k cells (the actuals plus the real track).
16. **Currency format.** Both editions use "$" formats; the Canada edition labels balances "(CAD)".
17. **Outside the file.** The 3-minute video and the reply-within-24h promise (spec item 16) are listing and operations items.
18. **Bundle contents workbook.** The Debt-Free Kit uses the standard bundle contents workbook (contents, cash-flow plan, goals, money calendar), like the other bundles. It is not linked to the tracker.

## 7. Files changed

- **New:**
  - `engine/archetypes/debt_tracker_v2.py`
  - `engine/tests/hero_cases.py`
  - `framework/HERO_SPEC.md`
- **Edited:**
  - `engine/archetypes/registry.py`: registers `debt_tracker_v2`.
  - `engine/kit.py`: `REPT` added to `ALLOWED_FUNCTIONS`.
  - `engine/tests/worked_examples.py`: imports `hero_cases()`.
  - `catalog/portfolio1000.json` and `catalog/top100.json`: 3 entries added at the top; no others changed.
  - `catalog/prices.json`: 3 prices added.
- **Built:**
  - `templates/{debt-payoff-tracker,debt-payoff-tracker-canada,debt-free-kit}.xlsx`
  - `templates/etsy/` (same three files)
  - Previews
  - Both `manifest.json` files, updated by build.py
