# Oak & Scroll: Who Buys Finance Spreadsheets, and Who We Launch For

Research date: 9 Dec 2026. Raw evidence: `framework/evidence.csv` (82 rows, each with source URL).

## 1. Method and limits

- **Reviews and complaints (50+ data points):** Tiller Community debt-planner threads, App Store and Google Play reviews of debt apps (via JustUseApp and Grand Screen), Trustpilot pages for template sellers (SpreadsheetsHub, SpreadsheetsCrafter) and EveryDollar, Vertex42 reader comments, the EveryDollar community, and Etsy listings and shop review pages.
- **Discussions (26 threads and aggregates):** six r/ynab threads, two r/PersonalFinanceCanada threads, one r/Frugal thread (all through Reddit mirrors), two Reddit threads summarized by NerdWallet and MoneyLion, the ChooseFI, myFICO and Mumsnet (x2) forums, a Lemmy thread, the EveryDollar community, Tiller Community (x7), and two Reddit aggregators (GummySearch, 92 posts; AIToolDiscovery).
- **Limits:**
  - **Reddit:** the search proxy blocks reddit.com, and mirror search pages return junk. Subreddit coverage is uneven: r/ynab and r/PersonalFinanceCanada are well covered. r/povertyfinance is covered only through secondary summaries. r/ADHD, r/DaveRamsey and r/debtfree are covered only through adjacent forums.
  - **Etsy:** listing pages show only the top four reviews. Low-star text was not visible, although rating splits were (about 1% one-star on two bestsellers). Etsy evidence is therefore mostly seller-stated limitations and rating distributions.
  - **Quotes:** these came through a page-summarizing fetch tool. Treat them as close paraphrase-level quotes and check them before using them in public copy.

## 2. What the evidence says, by niche

### Debt payoff (strongest signal: 38 rows)
People who pay down several debts find that tools handle the **plan** and drop the **reality**:
- **No way to log what was actually paid, on the date it was paid.**
  - Debt Free Box users can't enter a monthly payment and have to edit balances by hand. They can record only minimums.
  - Tiller users find that actuals don't show up unless naming matches exactly.
- **Rigid ordering.** Apps force snowball or avalanche onto every bill, and Tiller's snowball sorted on the starting balance and so picked the wrong debt. Users want a custom order, a way to pause a debt, and the option to keep a paid-off bill's payment from rolling forward.
- **Missing inputs:**
  - Lump sums such as a tax refund (requested in 3 sources)
  - 0% balance-transfer periods
  - A target date that gives the monthly payment needed
  - A starting balance so progress shows
  - Debts owed to people
  - More than 20 debts
  - Debt management plans
- **Wrong or alarming output:**
  - Paid-on-time debts flagged "past due"
  - Inconsistent payoff months
  - Circular-reference and #VALUE errors
  - Negative interest
- **Paywalls and fragility:**
  - Debt Free Box charges once you have more than two debts.
  - A $6/mo Pro tier is hidden until after install.
  - One app refreshes at random and loses work.
- **Spreadsheet compatibility:**
  - Etsy sellers warn that their files need Excel 365.
  - Mac users get unstable Excel or broken Google Sheets conversions.
  - Checkboxes fail in mobile apps.

### Paycheck and biweekly budgets (6 rows plus prior demand research)
- Bills cluster before the first paycheck, and people run short before the second (NerdWallet Reddit summary).
- Moving every bill to one date gave immediate relief (r/povertyfinance thread via MoneyLion).
- Canadian sheet users asked for a biweekly view.
- Three-paycheque months need a plan (Waypoint).
- The bestseller (10.9k ratings) is one Google-Sheets-only tab, so demand is proven and the product bar is low.

### Monthly and annual dashboards (13 rows)
Complaints are mostly about **build quality and support**:
- Broken templates
- Cells that can't be edited
- Sheets that freeze once data is in
- Errors in Office 2016
- Hard-to-read colours
- Wishes for a phone-sized view

Most bestsellers (Abby Organizes, the 10.9k-rating Etsy listing) are Google Sheets only, which leaves Excel buyers underserved.

### Sinking funds (2 rows, thin)
- EveryDollar users can't spend from a fund's balance without it counting as this month's spending.
- ADHD posters say irregular costs (vet, car, annual fees) are the ones they forget.
- The pain is real but rarely the main reason someone buys.

### Canadian-specific (17 rows)
- US tools bill in USD. One commenter put YNAB at about CAD $170 a year.
- Canadian bank sync is patchy, and some US apps don't support Canadian banks.
- Apps don't track TFSA or RRSP room.
- People say little was available to Canadians after Mint closed in March 2024.
- Sellers who serve Canada lead with CAD, TFSA/RRSP/FHSA, net pay after CPP/EI, semi-annual mortgage compounding, lines of credit and HELOCs.
- **Demand caveat:** both Canadian debt planners found on Etsy have 0 to 11 sales and no reviews. Competition is thin, and so is proven demand.

### Cross-cutting
- **Subscription fatigue** (9 rows): YNAB price rises, broken grandfathering, and spreadsheets as the most common exit.
- **Privacy and refusal to link banks** (3 or more rows).
- **Manual entry is the cost:** mobile entry is awkward and reconciliation is missing.
- **ADHD and neglect:** a system has to survive being ignored for weeks.

## 3. Buyer types

Quotes are 15 words or fewer, at most one per source.

### A. The Debt Payoff Doer
- **Who:** an adult or couple paying down 3 to 12 debts: credit cards, a line of credit, a car loan, student loans, sometimes a loan from family. They follow Ramsey-style snowball or are maths-minded avalanche people. In Canada the mix is often lines of credit (one r/PFC poster had two totalling about $21.7K on roughly $42K income).
- **Trigger moment:**
  - New Year
  - A tax refund arriving
  - A card statement shock
  - A free app that hits a paywall or loses data
  - A debt-free plan being set up after a budgeting reset
- **What they've tried:**
  - Free calculators (Ramsey, Vertex42)
  - Debt apps (Debt Payoff Planner, Debt Free Box, Undebt.it)
  - Tiller's planner
  - Cheap Etsy snowball sheets
- **What failed:**
  - They can't log real payments, so they edit balances by hand. One Debt Free Box reviewer: "There's no way to do that." ([JustUseApp](https://justuseapp.com/en/app/1240710873/debt-free-box-snowball-payoff/reviews))
  - Forced ordering: "It forces you to snowball or avalanche all bills." ([JustUseApp, Debt Payoff Planner](https://justuseapp.com/en/app/1009323715/debt-payoff-planner-tracker/reviews))
  - The wrong debt chosen. Tiller's snowball "is still prioritizing items that have a larger balance." ([Tiller](https://community.tiller.com/t/debt-planner-wrong-order-for-snowball-model/8129))
  - False "past due" flags, no lump sums, no 0% promos, a two-debt free tier, and lost work.
- **Features and promises that win them:**
  - Log each payment with its date and amount, and see real balance against plan.
  - Choose which debt gets the extra, every month if you like.
  - Lump sums, 0% promo end dates, pause a debt, a target date.
  - Mark a debt paid off and keep its history.
  - One-time price, no bank login, works in Excel and Sheets.
- **Objections:**
  - "Free calculators exist."
  - "I'm bad at spreadsheets."
  - "Will it work on my Mac or phone?"
  - "Last template broke."
- **Their words:** debt-free date, snowball, avalanche, extra payment, tax refund, lump sum, mark as paid, payoff order, paid off, tedious, past due, line of credit, balance transfer.
- **Reachability:**
  - Etsy searches: "debt snowball spreadsheet", "debt payoff tracker", "debt tracker google sheets", "credit card payoff tracker", "debt snowball excel", "debt payoff planner", "debt free tracker", "line of credit payoff" (Canada).
  - Facebook audiences: interest in Dave Ramsey, EveryDollar, The Total Money Makeover, Rachel Cruze, and debt-free communities, ages 25 to 50. Meta has narrowed detailed targeting over time, so confirm these interests in Ads Manager.
  - Organic: debt-free journey content (TikTok/Instagram "debt payoff update" videos).
  - **Highest reachability of the five.**

### B. The Paycheque Juggler
- **Who:** paid biweekly (or on two irregular dates), with rent and bills bunched early in the month, and little buffer.
- **Trigger moment:** overdraft or near-miss, the first job with biweekly pay, a three-paycheque month.
- **Tried:** monthly templates (wrong shape), a notes app, calendar alerts, asking billers to move due dates.
- **What failed:** monthly sheets hide the gap between paydays. Commenters on the r/povertyfinance bills-on-the-1st thread said "the mental load reduction was immediate" once timing was fixed ([MoneyLion summary](https://moneylion.com/trending/money/struggling-renters-on-reddit-budgeting-rule)).
- **What wins them:**
  - Every bill assigned to the paycheque before its due date.
  - "Left after bills" per cheque.
  - Three-paycheque months flagged with a plan for the extra cheque.
  - A running balance that flags negative days.
- **Objections:** "My pay dates move", "I have two incomes on different schedules."
- **Their words:** paycheck to paycheck, bills before payday, budget by paycheck, biweekly, third paycheck, left to spend.
- **Reachability:**
  - Etsy: "paycheck budget spreadsheet", "biweekly budget", "budget by paycheck", "paycheck budget google sheets". This is the top proven Etsy category.
  - Facebook: broad audiences, ages 22 to 45, with creative about the "rent week" squeeze.

### C. The Subscription Refugee
- **Who:** an ex-YNAB, ex-Mint or ex-EveryDollar user who understands envelope or zero-based budgeting, often enters data by hand, and is privacy-minded.
- **Trigger moment:** renewal email (YNAB near $109 USD a year), an app shutting down (Mint, March 2024), a broken bank sync.
- **Tried:** YNAB, Monarch, Actual Budget, Aspire, a home-made Google Sheet.
- **What failed:**
  - Price. One ChooseFI poster: "I just didn't think it was worth $109 for a manual entry user." ([ChooseFI](https://choosefi.com/forums/spending-smarter/i-finally-ditched-ynab))
  - Broken trust after price changes.
  - DIY sheets that mishandle credit card payments or have no reconciliation.
  - Mobile entry that needs a Google Form hack.
- **What wins them:**
  - Zero-based budgeting with category rollovers and sinking funds.
  - Credit cards handled correctly.
  - Account reconciliation.
  - A quick-entry sheet that works on a phone.
  - One-time price; your data stays in your own file.
- **Objections:** "Manual entry costs time", "Spreadsheets need discipline", "I'll just build my own."
- **Their words:** give every dollar a job, rollover, reconcile, no bank linking, one-time purchase, YNAB alternative.
- **Reachability:**
  - Etsy: "zero based budget spreadsheet", "YNAB alternative" (low volume), "envelope budget spreadsheet".
  - Facebook: interest audiences for YNAB, Mint, budgeting apps.
  - Content: comparison posts on oakandscroll.com.
  - Medium reachability.

### D. The Canadian Household
- **Who:** a Canadian family or individual who has tried US tools, wants CAD, and has TFSA/RRSP/FHSA/RESP contributions, Canada Child Benefit income, lines of credit, and mortgages with semi-annual compounding.
- **Trigger moment:** Mint closing, a YNAB renewal priced in USD, opening an FHSA, a new baby (CCB), mortgage renewal.
- **Tried:** US Etsy templates, YNAB, bank apps, KOHO, MoneySense's free sheet.
- **What failed:**
  - US categories (401k, HSA) and USD billing.
  - Patchy bank sync and no registered-account room.
  - A summary of Canadians' view of US apps: "half the categories don't apply to you" ([Waypoint](https://waypointbudget.com/blog/budget-categories-canada-2026)).
- **What wins them:**
  - CAD by default.
  - TFSA/RRSP/FHSA lines with room tracking.
  - Lines of credit and HELOCs as first-class debts.
  - Semi-annual mortgage compounding.
  - Net pay after CPP/EI.
  - A "made in Ontario" maker.
- **Objections:** "Will the limits be out of date next year?"
- **Their words:** paycheque, TFSA room, RRSP refund, FHSA, CCB, line of credit, HELOC, CAD.
- **Reachability:**
  - Etsy volume is low and unproven (Canadian debt planners at 0 to 11 sales). Searches: "Canadian budget spreadsheet", "budget template Canada", "TFSA tracker", "FHSA tracker".
  - Facebook geo-targeting to Canada is precise and cheap to test.
  - Best used as an **edition** layered on a proven product.

### E. The Overwhelmed Restarter (ADHD or neurodivergent)
- **Who:** has started and abandoned budgets many times and is overwhelmed by tables and percentages. Their incomes and bills fall on scattered dates.
- **Trigger moment:** a missed bill, a debt surprise, a fresh start (new month or diagnosis).
- **Tried:** colour-coded sheets, apps that "yell at you", envelopes, bank pots.
- **What failed:**
  - Setup effort with no maintenance: "four hours to set up and zero days to maintain" ([Substack](https://sreset.substack.com/p/i-tried-every-budget-method-none)).
  - Systems that break after a skipped week.
- **What wins them:**
  - Few inputs and a "catch up from today" step that resets from current balances.
  - Visual progress.
  - Bills tied to payday.
  - Named funds for forgotten irregular costs.
- **Objections:** "I'll abandon it like the rest."
- **Their words:** overwhelmed, simple, low effort, out of sight out of mind, fresh start.
- **Reachability:** weak on Etsy search ("ADHD budget planner" exists but is small). Stronger on TikTok and Instagram. Treat this group's needs as design constraints for every product.

**Couples (a modifier on the types above):** Unequal incomes make 50/50 splits unfair (National Bank). Separate or hybrid accounts don't fit apps (Tiller). Oak & Scroll's `couples-budget` already covers proportional splits. Evidence for couples as the main buyer was thin in this sample.

## 4. Recommendation

### Launch buyer: A. The Debt Payoff Doer
**Product:** *Debt Payoff Tracker: Plan + Payment Log* (Excel + Google Sheets), sold as two listings from one engine: a general edition and a **Canada edition**.

Why this buyer:
1. **The most specific, repeated complaints.** 38 evidence rows, and the same five gaps appear across Tiller, two apps' review pages and Vertex42.
2. **The gaps are spreadsheet-shaped.** Logging payments, custom order, lump sums and promo dates are formulas. The apps that fail at them charge subscriptions, and buyers say a spreadsheet does the job.
3. **Proven Etsy demand.** Debt snowball is a top seller per the prior research, with established listings at 87 to 105 reviews and shops at 178k sales.
4. **Oak & Scroll is close already.** The existing planner covers strategy, custom order and the schedule. The missing piece is the actual-payment layer, which no visible competitor listing advertises. New Etsy listings already advertise custom order, 0% simulators and windfalls (listing 4578719465), so those features are now expected. The payment log is where Oak & Scroll can stand out.
5. **The Canadian edition costs little.** It adds lines of credit, HELOCs, semi-annual mortgage compounding, CAD and a "made in Ontario" story on top of the same engine. It enters the thin Canadian niche without depending on it.

### Feature spec (each must-have traces to a complaint)

| # | Must-have | Complaint it answers (evidence.csv) |
|---|---|---|
| 1 | **Payment Log** sheet: date, debt (dropdown), amount, type (Minimum / Extra / Lump sum / Fee / Interest charge / Refund). Balances = starting balance minus logged payments plus interest. | Can't enter payments; edits balances by hand; only minimums recordable (Debt Free Box); actuals missing (Tiller 8129) |
| 2 | **Plan vs actual** per debt and month: planned payment, paid, difference, real vs projected debt-free date. | Tiller "Budget vs Actual" request; Vertex42 reader wants paid date and amount recorded |
| 3 | **"Paid as planned" quick entry:** a one-cell dropdown (Y) per debt-month that counts the planned amount as paid. Use data validation rather than checkboxes so it works on mobile and older Excel. | Entry is tedious; wants one action to mark the month done (Debt Payoff Planner); checkboxes fail on mobile (Etsy 1573451680) |
| 4 | **Strategy picker:** Snowball / Avalanche / Custom order / **Manual target per month** ("Extra goes to" dropdown on each month row). Snowball ranks on **current** balance. | Forced snowball or avalanche (Debt Payoff Planner); wrong order from starting balance (Tiller 8129) |
| 5 | **Pause** and **Exclude from rollover** per debt. | "Pause some debts"; keep a paid-off bill's payment separate (Debt Payoff Planner) |
| 6 | **Lump sums on dates** (tax refund, bonus, gift), applied to the chosen debt or the current target. | Requested in 3 sources (Debt Free Box, Tiller 24011 x2) |
| 7 | **Promo APR with end date** (0% balance transfer), with the payment needed to clear the balance before the promo ends. | Vertex42 reader request; Debt Free Box reviewer left for an app that had it |
| 8 | **Target debt-free date to required monthly payment.** | Debt Free Box review |
| 9 | **Original balance and % paid off**, plus a **Paid off** status that keeps history (never delete). | No starting balance (Debt Payoff Planner); can only delete (Debt Free Box) |
| 10 | **Statement check rows:** type the balance from a statement; the sheet shows the gap (interest or fees) and uses it from then on. Supports catching up after skipped weeks. | Manual balance updates for unsynced banks (Tiller 23521); survive neglect (Substack, ADHD threads) |
| 11 | **Due day per debt; status based on the logged payment date in that cycle.** No "overdue" flag when a payment was made early. | False past-due flags (Debt Payoff Planner) |
| 12 | **25+ debts**, any lender including people (Mom, a friend) and debt management plan accounts. | >20 creditors (Vertex42); debt owed to a person (Tiller 9300); DMP (Tiller 11919) |
| 13 | **Scenario compare** on one sheet (minimums only / snowball / avalanche / custom): months, interest, date. No copying the file. | Tiller 24011 scenario request |
| 14 | **Compatibility contract:** works in Excel 2016+ (Windows and Mac) and Google Sheets with no macros. Avoid 365-only functions (SORTBY, SEQUENCE, LET, FILTER) or provide fallbacks. Test on Excel for Mac and the Google Sheets mobile app. | Office 2016 errors (SpreadsheetsHub); Excel 365 required, Mac unstable (Etsy 1844117537); Sheets conversion broke on Mac (Vertex42) |
| 15 | **No bank login, no subscription, file stays with the buyer**, stated in the listing. | Subscription fatigue (r/ynab x4, ChooseFI); refusal to link banks (myFICO, dev.to) |
| 16 | **Start Here + sample data + 3-minute video + reply-within-24h promise.** | Broken files and no support are the top 1-2 star themes (SpreadsheetsHub, SpreadsheetsCrafter) |
| 17 | **Mobile log view:** a narrow 4-column Log sheet for phone entry. | Wish for a phone version (TheWeeklyCrew reviews); Google Form workaround (r/ynab) |

**Canada edition adds:**
- CAD default
- Debt types: Line of credit, HELOC (variable rate with a rate-change log), Credit card, Car loan, Student loan (including a 0% federal portion), CRA balance owing, Family loan
- Mortgage with semi-annual compounding (reuse `mortgage-prepayment-calculator-canada` logic)
- "Biweekly paycheque" extra-payment cadence
- Copy uses "paycheque"

**Nice-to-have later:** credit utilization per card (Vertex42 request, also offered by an Etsy competitor), a paycheque-aligned payment calendar (link to `biweekly-paycheck-budget`), and a milestone/celebration panel.

**Pricing (inside the existing research range):** $17 to $19 single. Bundle with the Credit Card Payoff Calculator, Debt Consolidation Calculator and Biweekly Paycheck Budget at $34 to $39 as a "Debt-Free Kit".

### What Oak & Scroll already covers

| Existing template | Covers | Gap vs spec |
|---|---|---|
| `debt-snowball-avalanche-planner` (rank 4) | Debts (balance, APR, min), Snowball/Avalanche, extra per month, "Your order" custom priority, month-by-month plan, dashboard with debt-free month and interest | No payment log, plan vs actual, pause or exclude, promo APR, target date, statement check or paid-off history. Capped at 15 debts. Uses **SORTBY** (Excel 2021/365 only). The catalog lists "one-time windfall payments" as an input, but workbook_facts shows no windfall field, so confirm before listing. |
| `credit-card-payoff-calculator` (16) | Lump sums by date, card minimum-payment rule | Single card only. Reuse its lump-sum and min-rule logic. |
| `debt-consolidation-calculator` (83) | Balance transfer / loan offer comparison | Promo end-date payoff not modelled per debt |
| `student-loan-payoff-planner` (23) | US repayment plans | US-centric; the Canada edition needs its own student-loan row type |
| `mortgage-prepayment-calculator-canada` (58) | Semi-annual compounding | Reuse for the Canada edition's mortgage row |
| `biweekly-paycheck-budget` (1) | Bills to paycheque, 26 periods | Uses **SEQUENCE** (365-only); check Excel 2016/2019 behaviour |
| `net-worth-tracker-canada` (71) | HELOC and line-of-credit rows | Can link debt balances later |

**Build path:** extend `debt-snowball-avalanche-planner` into v2. Add the Payment Log, Plan vs Actual, the per-month target dropdown, the Pause/Exclude/Promo/Original columns, and the statement check. Replace SORTBY with a COUNTIFS rank helper column.

### Runners-up
1. **B. Paycheque Juggler, Canadian Biweekly Paycheque Budget.** This is the proven Etsy volume category, and `biweekly-paycheck-budget` already does bills-to-paycheque. Add:
   - A running-balance-by-date view that flags short days
   - A three-paycheque-month plan
   - Two-earner pay schedules
   - A Canada skin: CCB on the 20th, GST/HST credit quarters, CPP/EI-aware net pay linking to `paycheck-calculator-canada`

   It ranks below A because complaints here are thinner and the product bar is already met by $2 listings, so differentiation is weaker.
2. **C. Subscription Refugee, "No Bank Login" Zero-Based Budget + Sinking Funds.** Needs:
   - Correct credit-card handling
   - Reconciliation
   - Rollovers
   - Spend-from-fund-balance sinking funds (the EveryDollar gap)
   - A phone Log sheet

   It ranks below A because these buyers compare against full apps (mobile, sync), so the bar is high and returns are more likely.

## 5. Confidence

**Medium.**
- **High** that debt trackers fail on payment logging, ordering control, lump sums and promo rates. The same gaps recur across 6+ independent sources.
- **Medium** that Etsy buyers will pay a premium ($17 to $19) for those features over $2 to $5 listings. No Etsy low-star text was visible to confirm that buyers notice these gaps before purchase.
- **Low to medium** on Canadian demand as a standalone. Competition is thin, but the Canadian debt listings show almost no sales. The Canadian angle works best as an edition plus Facebook geo-targeting.
- **Gaps to close:** direct Reddit sampling of r/debtfree, r/DaveRamsey, r/povertyfinance and r/ADHD (blocked here), and Etsy 1-3 star review text (try a logged-in browser session or the review sort on shop pages).

### Cheap validation before a full build
1. Rewrite the existing debt planner listing title and photos around "log real payments, choose which debt gets the extra" and compare views and favourites against the current title for 2 weeks.
2. Run Facebook ads ($5/day, Canada vs US geo) with three hooks: payment log, no subscription, made for lines of credit. Measure click-through to the Etsy listing.
3. Message the first 20 buyers: "What did your last debt tracker not do?"
