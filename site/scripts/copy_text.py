"""Buyer's-guide copy for collection hubs and family pages.

House style: concrete, checkable statements about what the files do; no hype adjectives; no
"X, not Y" constructions. Figures such as row counts come from the engine (engine/archetypes/*.py).
Placeholders filled at build time: {count} {min} {max} {variants}.
"""

COLLECTIONS = {
    "foundations": {
        "guide": [
            ("Start with the budget that matches your pay",
             "Every budget in this collection has the same four working parts: a Setup sheet for income and up to 30 "
             "categories, a Transactions log with room for 500 entries, a Dashboard that sets planned against actual for "
             "each category, and either a Year View (monthly budgets) or a Periods sheet (weekly, bi-weekly and semi-monthly "
             "budgets) that totals each period. Pick the period that matches how often you are paid, then the method: "
             "classic shows a planned surplus, zero-based shows how much is left to assign, the percentage budgets "
             "(50/30/20, 60/30/10, 70/20/10, 80/20) compare each group with its share of income, and the envelope budget "
             "totals the cash to withdraw."),
            ("Add a tracker when one kind of spending needs a closer look",
             "The trackers are single-purpose logs with 400 rows and a Summary sheet that totals by category and by month. "
             "Use the Expense Tracker for everything, or a narrower one (subscriptions, groceries, dining out, fuel) when a "
             "single line in your budget keeps running over. A monthly limit per category turns the status column to Over "
             "when the month's total passes it."),
            ("Planners for the calendar",
             "The Bill Calendar places each bill on the day it is due and subtracts the month's bills from the income you "
             "enter. The annual and quarterly plans hold a 12-month cash-flow plan, a goals list and a money calendar of "
             "review tasks."),
            ("Prices and formats",
             "Templates here cost {min} to {max}. Each is one .xlsx file that opens in Excel 2016 or later and in Google "
             "Sheets through File, then Import. Every file opens on a Start Here sheet that lists each worksheet and the "
             "shading convention: shaded cells are yours, the rest is formulas."),
        ],
        "faq": [
            ("Which budget should I start with?",
             "Match the budget period to your pay schedule. If you are paid every two weeks, the bi-weekly budget totals each "
             "pay period on its Periods sheet. If you want every dollar assigned before the month starts, use a zero-based budget."),
            ("Can I rename or add categories?",
             "Yes. Category names on the Setup sheet are shaded input cells, and the Dashboard and Year View read whatever you type. "
             "There are 30 category rows."),
            ("Do the budgets connect to my bank?",
             "No. The files have no connections or macros. You type or paste transactions into the Transactions sheet."),
        ],
    },
    "debt-freedom": {
        "guide": [
            ("Updating balances",
             "When a statement arrives, type the new balances on the Debts sheet and the plan recalculates from the first "
             "payment month you set. The extra payment is one cell, so testing a larger payment takes a second."),
            
            ("Several debts: use a payoff planner",
             "The payoff planners take up to 8 debts, each with a balance, APR and minimum payment, plus one extra monthly "
             "amount. A dropdown switches the order between snowball (smallest balance first) and avalanche (highest rate "
             "first). The Payoff Plan sheet then shows the payment on each debt for every month, with interest charged at "
             "APR ÷ 12 and rounded to the cent, and the Dashboard shows the months to debt-free, the debt-free month and the "
             "total interest. When a debt is paid off, its minimum moves to the next debt in line."),
            ("One loan or card: use a calculator",
             "The single-loan calculators compare a regular payment with the same payment plus an extra amount, month by "
             "month, and report the payoff month, total interest and interest saved. The loan comparison calculators set up "
             "to four offers side by side by monthly payment, total interest and true cost including fees. Mortgage "
             "calculators cover amortization, prepayment and affordability, with Canadian and US versions where the rules differ."),
            ("Checking the arithmetic",
             "The Debt Snowball & Avalanche Planner and the Credit Card Payoff Calculator are among the templates we test "
             "against worked examples, with the expected answers computed separately; the results are published on the home "
             "page. Every template in this collection is also recalculated and scanned for formula errors before release."),
            ("Prices",
             "Debt templates cost {min} to {max}. Each is one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("Snowball or avalanche: which does the planner use?",
             "Either. One dropdown on the Debts sheet switches the order, and the plan and Dashboard recalculate."),
            ("How many debts can I enter?",
             "Eight in the payoff planners. The single-loan calculators handle one balance at a time."),
            ("Does it handle a 0% promotional rate?",
             "Enter 0% as the APR and the payment goes entirely to principal. A rate that changes on a date has to be updated by hand on that date."),
        ],
    },
    "savings-goals": {
        "guide": [
            ("Using it month to month",
             "Log each deposit with its date and goal on the Contributions sheet. The Goals sheet updates the saved amount "
             "and the monthly figure still needed, so a month where you save less shows up as a higher amount needed next "
             "month."),
            
            ("Goals and sinking funds share one layout",
             "Every goal tracker here has a Goals sheet for up to 12 goals (target, starting balance, target date and the "
             "amount you plan to set aside each month), a Contributions log with 300 rows, and a Dashboard. For each goal the "
             "file works out what is saved, the percentage reached, the months left, the monthly amount still needed to hit "
             "the date, and a status: On track when your planned amount covers what is needed, Behind when it does not, "
             "Funded when the target is reached."),
            ("Choosing a version",
             "The versions differ in the goals they come set up with (for example car repairs, gifts and annual fees in the "
             "Sinking Funds Tracker) and in their names. The layout and formulas are the same, so choose the one whose sample "
             "goals are closest to yours, or the general Savings Goals Tracker and type your own."),
            ("Savings challenges",
             "The challenge templates add a Challenge sheet to the same layout: a 52-week grid where each week's deposit rises "
             "by a set amount, numbered envelopes, a penny-a-day grid or a no-spend calendar, depending on the challenge."),
            ("Prices",
             "Savings templates cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("What is a sinking fund?",
             "Money set aside each month for a cost you know is coming, such as car repairs or annual fees, so it does not land on one month's budget."),
            ("How is the monthly amount needed worked out?",
             "Target minus what is saved, divided by the whole months between today and the target date (at least one)."),
            ("Can I track more than 12 goals?",
             "Twelve goal rows are built in. Use a second copy of the file for more."),
        ],
    },
    "wealth-investing": {
        "guide": [
            ("Keeping it current",
             "Pick one day a month to update balances and prices. The net worth Dashboard reads the latest month with data, "
             "so a missed month does not break the totals, and the trend chart shows the gap."),
            
            ("Net worth first",
             "The net worth trackers hold up to 30 accounts and debts, one row each, with a balance for every month of the "
             "year. The Dashboard reads the latest month you filled in and shows net worth, total assets, total liabilities, "
             "the change since January and a monthly trend. The versions differ in their sample accounts and names."),
            ("Portfolio and dividend trackers",
             "The holdings trackers take up to 40 positions with ticker, account, shares, average cost and a price you type "
             "in. Prices are entered by hand; the files have no live data feeds. Each holding shows market value, gain, weight "
             "and drift from your target weight, and the Dashboard totals allocation by class and account. Dividend versions "
             "add a log of payouts with income by month."),
            ("Projection calculators",
             "The growth and FIRE calculators project a balance year by year from a starting amount, yearly contributions and "
             "a return you choose. The FIRE Calculator is tested against a worked example: with "
             "40,000 of spending and a 4% withdrawal rate it shows a FIRE number of 1,000,000."),
            ("Prices",
             "Templates here cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("Do prices update automatically?",
             "No. You type the price and the date you checked it. This keeps the file free of connections and identical in Excel and Google Sheets."),
            ("What return should I use in a projection?",
             "The files use whatever rate you enter. Projections are planning estimates; they make no forecast and give no advice."),
            ("Can I track accounts in two currencies?",
             "Enter every balance in one currency. The files do not convert currencies."),
        ],
    },
    "life-events": {
        "guide": [
            ("Planning the timing",
             "Each line has a due date, and the Dashboard counts the days to the event from the event date you enter. Sort "
             "the Budget sheet by due date to see which payments come next."),
            
            ("One layout for every event",
             "Each event budget has a Budget sheet for up to 60 line items with an estimated cost, actual cost, amount paid, "
             "due date and status, and a Dashboard that shows the expected total against your budget (actual where you have "
             "it, otherwise the estimate), what is paid, what is still owed and the days until the event. Wedding and party "
             "versions add a Guest List with RSVP, party size and meal counts, and a cost per guest."),
            ("How the versions differ",
             "The versions come set up with line items for their event: venue, catering and photography for a wedding; "
             "transfer tax, legal fees and title insurance for closing costs; supplies, clothing and fees for back to school. "
             "You can rename, add or clear any line."),
            ("Testing",
             "The Wedding Budget Planner is tested against a worked example (expected total, paid so "
             "far, still to pay and cost per guest). Every template is also recalculated and scanned for formula errors "
             "before release."),
            ("Prices",
             "Event budgets cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("What if I only have estimates so far?",
             "Leave Actual blank. The expected total uses the estimate for that line until you enter an actual cost."),
            ("Can two people share the budget?",
             "Upload the file to Google Sheets and share it, or keep it in a shared cloud folder for Excel."),
            ("Does it handle deposits?",
             "Yes. Enter what you have paid so far in Paid; the balance due is the actual (or estimate) minus Paid."),
        ],
    },
    "side-income": {
        "guide": [
            ("Canadian and US versions",
             "Most trackers come in a Canadian and a US version. Canadian files record GST/HST collected, use kilometres and "
             "group expenses in T2125-style categories; US files record sales tax, use miles and group expenses in Schedule "
             "C-style categories."),
            
            ("Profit and tax set-aside",
             "The side-business trackers have five working sheets: Income (gross, platform fees and sales tax collected), "
             "Expenses (by tax-form-style category, with a business-use percentage for mixed costs), Mileage, a monthly "
             "P&L that sets aside a share of profit for tax at the rate you choose, and a year-to-date Dashboard. Canadian "
             "versions use kilometres and GST/HST; US versions use miles and sales tax."),
            ("Budgets for irregular pay",
             "The occupation budgets in this collection are the standard monthly budget (Setup, Transactions, Dashboard, "
             "Year View) set up with categories that people in that work tend to have. Choose one for its starting "
             "categories; all of them can be renamed."),
            ("What the files do not do",
             "They do not file taxes or calculate an exact tax bill. The set-aside is a percentage of profit you choose, and "
             "the expense categories are a starting point to confirm with a tax professional."),
            ("Prices",
             "Templates here cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("Is this an accounting system?",
             "No. It is a record of income, expenses and mileage with monthly totals, for people who keep their own books or hand them to an accountant."),
            ("How much should I set aside for tax?",
             "The P&L uses the percentage you enter. Ask a tax professional which rate fits your situation."),
            ("Can I log sales from several platforms?",
             "Yes. The Channel column on the Income sheet is a dropdown you can edit on the Lists sheet."),
        ],
    },
    "households": {
        "guide": [
            ("Starting from a blank plan",
             "Every budget opens with sample income, categories and a month of sample transactions so you can see it working. "
             "Clear the shaded cells on Setup and Transactions, type your own figures, and the Dashboard and Year View follow."),
            ("Canadian and US pairs",
             "Most household budgets come in a Canadian and a US version. The pair is the same layout; the Canadian file "
             "uses paycheque and chequing and Canadian account lines such as TFSA, the US file uses paycheck and checking "
             "and lines such as 401(k). Pick by the terms you use."),
            
            ("A budget set up for your household",
             "The household budgets are the standard budget layout (Setup with up to 30 categories, a Transactions log, a "
             "Dashboard and a Year View) set up with categories that suit a household type: students, newlyweds, new "
             "parents, retirees, people living alone. They differ in their sample categories and names. Choose the one whose "
             "categories are closest to yours; any category can be renamed."),
            ("Logs and splitters",
             "The pay logs record shifts, hours and pay for jobs with variable hours. The expense splitters record shared "
             "costs and who paid them."),
            ("Roadmaps and planners",
             "The money roadmaps and planners hold a 12-month cash-flow plan, a goals list and a calendar of money tasks, or "
             "a year-by-year projection with milestone costs. The Family Financial Binder lists accounts, insurance, contacts "
             "and where documents are kept."),
            ("Prices",
             "Templates here cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("Is the couples budget different from the monthly budget?",
             "Check the sheet list on its page, which is read from the file: any sheet it adds for two people is listed there, with what it does."),
            ("Which currency do these use?",
             "Canadian versions use Canadian terms (paycheque, chequing, TFSA, RRSP); US versions use US terms. Amounts follow your spreadsheet's number format."),
            ("Can I use a household budget for a different household type?",
             "Yes. Rename the categories on the Setup sheet; every summary reads the names you type."),
        ],
    },
    "retirement": {
        "guide": [
            ("Reading the Drawdown sheet",
             "Each row is one year of retirement: the balance at the start, the spending you need (grown by your inflation "
             "rate), benefits and pension, the withdrawal that covers the gap, and growth at your return. The Calculator "
             "sheet reports the age the money lasts to and the first-year withdrawal rate, which is the number to compare "
             "with a 4% rule of thumb."),
            
            ("Drawdown calculators",
             "The retirement income calculators project a portfolio year by year after you stop working, from a starting "
             "balance, yearly spending, a return you choose and government benefits you enter. Canadian versions take CPP "
             "and OAS as one yearly amount and a start age; US versions take Social Security the same way. The Drawdown "
             "sheet shows the balance, spending, benefits, withdrawal and growth for every year."),
            ("Retirement budgets",
             "The retiree budgets use the standard monthly budget layout, set up with income lines for pensions and benefits "
             "and categories such as health and travel."),
            ("Limits",
             "Benefit amounts, tax rates and withdrawal minimums are typed in by you or pre-filled as editable examples. "
             "Confirm them each year with the official source. The files are planning tools; for advice, speak with a qualified professional."),
            ("Prices",
             "Templates here cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("Do the calculators know my CPP or Social Security amount?",
             "No. Enter the amount from your statement; the calculator uses it from the start age you choose."),
            ("What return does a projection assume?",
             "The rate you enter. Try a lower rate to see how the plan holds up."),
            ("Are tax rules built in?",
             "Some files include editable example rates or minimums. Check them against the current year's figures before relying on them."),
        ],
    },
    "bundles": {
        "guide": [
            ("Licence and delivery",
             "A bundle carries the same personal and household licence as a single template. Once listed, it arrives as one "
             "Etsy digital download that stays in your Etsy Purchases, so you can download the .zip again on another computer."),
            ("Opening a bundle",
             "Unzip the download, open the contents workbook first, then open each template from the list on its Contents "
             "sheet. Keep the files in one folder. In Google Sheets, upload each .xlsx separately with File, then Import."),
            ("What a bundle does not do",
             "There is no shared Setup sheet, and figures typed in one file do not appear in another. If you want one view "
             "across everything, the contents workbook's Cash Flow Plan is the place to copy monthly totals into."),
            
            ("What a bundle contains",
             "A bundle is one .zip download holding separate .xlsx workbooks: each template in full, plus a contents "
             "workbook. The contents workbook opens on Start Here and has a Contents sheet listing every file in the zip and "
             "what it is for, a 12-month Cash Flow Plan, a Goals list and a Money Calendar of review tasks. The templates are "
             "separate files; each works on its own and none depends on another."),
            ("How bundles are priced",
             "Each bundle page lists its templates with their single prices and shows the total if bought one by one. "
             "Bundles cost {min} to {max}."),
            ("Choosing a bundle",
             "The Budget Starter Bundle holds four core templates: a monthly budget, a debt payoff planner, a sinking funds "
             "tracker and a subscription tracker. The All-in-One Finance Planner holds ten. Occupation and life-stage bundles "
             "group the templates set up for that situation."),
        ],
        "faq": [
            ("Is a bundle one linked workbook?",
             "No. It is a .zip of separate workbooks plus a contents workbook. The files do not share data with each other."),
            ("Why a .zip?",
             "Etsy allows up to five files per digital listing, so bundles with more files are delivered as one .zip."),
            ("Can I buy one template from a bundle on its own?",
             "Yes. Each template in a bundle is also sold separately; the bundle page links to each one."),
        ],
    },
    "pay-and-tax": {
        "guide": [
            ("Checking a result",
             "Compare the take-home figure with a recent pay stub. If it differs, adjust the provincial or state rate and the "
             "deductions until it matches; after that the calculator is useful for testing a raise, a new pay frequency or a "
             "higher retirement contribution."),
            
            ("Take-home pay calculators",
             "The paycheck and paycheque calculators work from gross salary and pay frequency to take-home pay per pay and per year, after retirement contributions, other deductions, income tax and payroll taxes. Rates sit on a Tax Tables sheet as editable example figures. The province and state inputs differ by version and are listed on each page, read from the file. Check the figures against the current year's official tables before relying on a result."),
            ("Contribution-room trackers",
             "The Canadian room trackers rebuild TFSA room year by year from 2009, including withdrawals added back the next "
             "year, and track RRSP deduction limits and FHSA room. The US limit trackers compare year-to-date 401(k), IRA and "
             "HSA contributions with annual limits you can edit."),
            ("Self-employed tax estimates",
             "The self-employed calculators estimate tax on self-employment income from the figures on their Tax Tables sheet; each page lists the inputs and results read from its file. They are estimates for setting money aside, and they do not replace a tax return."),
            ("Prices",
             "Calculators here cost {min} to {max}, each one .xlsx file for Excel and Google Sheets."),
        ],
        "faq": [
            ("Are the tax rates current?",
             "They are example figures you can edit on the Tax Tables sheet. Rates change every year; confirm them with CRA, the IRS or your provincial or state tax authority."),
            ("Why is my result different from my pay stub?",
             "Payroll uses exact withholding tables and your own credits. The calculator is an estimate for planning."),
            ("Does it handle bonuses or overtime?",
             "Separate bonus and overtime calculators are in this collection."),
        ],
    },
    "canada": {
        "guide": [
            ("Spelling and terms",
             "Canadian files use Canadian spelling and labels in the sample rows: paycheque, chequing, RRSP purchase, TFSA "
             "purchase. Mileage is in kilometres. Currency is not converted anywhere; every amount is in whatever currency you "
             "type, so a CAD household simply enters CAD figures."),
            
            ("What makes a template Canadian",
             "Templates marked Canada are set up with Canadian terms and accounts: paycheque and chequing, TFSA, RRSP, FHSA "
             "and RESP lines, GST/HST on side-business income, kilometres for mileage, and CPP, OAS and RRIF in the "
             "retirement calculators. Amounts follow your spreadsheet's number format."),
            ("Province versions",
             "Paycheque calculators come in a version per province and territory, with example figures on an editable Tax Tables sheet; each page lists the inputs read from its file. Household budgets by province use the standard budget layout."),
            ("Room trackers",
             "The TFSA room tracker rebuilds your room year by year from 2009 (or the year you turned 18), adding "
             "withdrawals back the following January. Annual limits are pre-filled as examples to confirm on canada.ca."),
            ("Prices",
             "Canadian templates cost {min} to {max}."),
        ],
        "faq": [
            ("Do Canadian templates work in Google Sheets?",
             "Yes. Upload the .xlsx and choose File, then Import; the formulas carry over."),
            ("Is Quebec covered?",
             "There are Quebec paycheque and self-employed calculators. Some Quebec-titled templates have French titles and headings with most labels in English; each one says so on its page."),
            ("Are CRA limits kept up to date?",
             "Limits are editable example figures. Check them each year on canada.ca."),
        ],
    },
    "united-states": {
        "guide": [
            ("Spelling and terms",
             "US files use US labels in the sample rows: paycheck, checking, 401(k) and Roth IRA lines. Mileage is in miles "
             "and side-business income records sales tax collected. Amounts follow your spreadsheet's number format."),
            ("Where the US versions stop",
             "The calculators are planning estimates. They do not file returns, read your W-4 or pull data from your bank or "
             "brokerage, and the example rates on each Tax Tables sheet should be checked against the current year."),
            
            ("What makes a template American",
             "Templates marked United States are set up with US terms and accounts: paycheck and checking, 401(k), IRA, HSA "
             "and 529 lines, sales tax and miles on side-business income, and Social Security and required minimum "
             "distributions in the retirement calculators."),
            ("State versions",
             "Paycheck calculators come in a version for many states, with example figures on an editable Tax Tables sheet; each page lists the state and local inputs read from its file. Check the figures against the current year's tables."),
            ("Limit trackers",
             "The contribution-limit trackers compare year-to-date 401(k), IRA and HSA contributions with annual and catch-up "
             "limits you can edit."),
            ("Prices",
             "US templates cost {min} to {max}."),
        ],
        "faq": [
            ("Do the paycheck calculators use my W-4?",
             "They use a standard deduction and example brackets you can edit. Payroll withholding uses your W-4 and exact tables, so results will differ."),
            ("Are IRS limits kept up to date?",
             "Limits are editable example figures. Check them each year on irs.gov."),
            ("Do US templates work in Excel for Mac?",
             "Yes, in Excel 2016 or later on Windows and Mac, and in Google Sheets."),
        ],
    },
}

# Family pages: what the variants share and how to choose. The variant table adds each member's own
# sample categories, so every page also carries data no other page has.
FAMILIES = {
    "budget-by-salary": (
        "These budgets are named for six salary levels, from $35k to $150k a year, in Canadian and US versions. Inside, "
        "every band is the same monthly budget with the same sample income and planned amounts; the salary in the name is "
        "not built into the file. Replace the sample income and amounts with your own. If you have not bought one yet, the "
        "Monthly Budget Spreadsheet or the Canadian Household Budget is the same layout."),
    "household-budget-by-province": (
        "The provincial household budgets use the Canadian monthly budget layout: Setup, Transactions, a Dashboard and a "
        "Year View, in Canadian terms (paycheque, chequing). Apart from the Canadian Household Budget, which adds lines "
        "such as childcare and TFSA, the provincial versions come with the same sample categories; the province is in the "
        "name only. Provincial taxes are not calculated in these budgets."),
    "budget-by-occupation": (
        "Each occupation budget is the standard monthly budget set up with categories people in that work tend to need, "
        "such as licensing fees, uniforms, tools or a buffer for uneven pay. Canadian and US versions differ in terms and "
        "currency labels. The layout, the 30 category rows and the formulas are the same in every version, so choose by the "
        "starting categories and rename anything that does not fit."),
    "zero-based-budgets": (
        "A zero-based budget gives every dollar of expected income a category before the period starts. The Setup sheet "
        "shows income, the total assigned and the amount left to assign, with a status line that reads Every dollar has a "
        "job when the remainder is $0. The monthly version has a Year View; the weekly, bi-weekly and semi-monthly versions "
        "have a Periods sheet that totals each pay period. The Zero-Based Budget is tested against a worked example: with "
        "$5,000 of income and $5,000 assigned, the left-to-assign figure is $0."),
    "50-30-20-budgets": (
        "The 50/30/20 budget sorts categories into Needs, Wants and Savings & Debt and compares the planned total of each "
        "group with 50%, 30% and 20% of income. The percentages are editable. The versions differ in budget period: monthly "
        "with a Year View, or weekly, bi-weekly and semi-monthly with a Periods sheet. The monthly version is tested: $5,000 "
        "of income gives targets of $2,500, $1,500 and $1,000."),
    "percentage-rule-budgets": (
        "These budgets use the same group check as the 50/30/20 budget with different splits: 60/30/10, 70/20/10 or 80/20. "
        "Each comes in four budget periods. The split percentages are editable cells, so any version can be changed to "
        "another rule."),
    "cash-envelope-budgets": (
        "The cash envelope budget marks categories as Cash envelope, Bills (digital) or Savings, and the Setup sheet totals "
        "the cash to withdraw and the number of envelopes. The versions differ in budget period. The bi-weekly Cash "
        "Envelope Budget is tested: two cash categories planned at $800 and $400 give $1,200 to withdraw."),
    "pay-yourself-first-budgets": (
        "These are the classic budget (planned surplus check) under a pay-yourself-first name, in four budget periods. "
        "Savings is a category like any other; the file does not move it to the top or set it aside automatically, so "
        "type your savings categories first and plan them before spending."),
    "paycheck-budgets": (
        "The paycheck budgets plan one pay period at a time: weekly, bi-weekly, semi-monthly or monthly. The weekly, "
        "bi-weekly and semi-monthly versions have a Periods sheet that totals income, spending and the amount left for "
        "every pay period of the year. The Bi-weekly Paycheck Budget is tested against a worked example, including the "
        "totals for its first two pay periods."),
    "budget-by-life-stage": (
        "The life-stage budgets are the standard monthly budget (Setup, Transactions, Dashboard, Year View) set up with "
        "sample income and categories for a household type, from students and newlyweds to retirees. They do not add "
        "features for that household; the Couples Budget, for example, does not split costs between partners. Choose by "
        "the starting categories, or start from the Monthly Budget Spreadsheet and type your own."),
    "savings-challenges": (
        "Each savings challenge pairs the goal-tracker layout (Goals, Contributions, Dashboard) with a Challenge sheet for "
        "that challenge: a week-by-week grid with a rising deposit, numbered envelopes, a penny-a-day grid, a no-spend "
        "calendar or a fixed weekly amount. Deposits you log count toward the challenge goal and show on the Dashboard."),
    "sinking-funds-by-occupation": (
        "These are the Sinking Funds Tracker set up with funds people in each line of work commonly keep, such as tools, "
        "licensing, uniforms or a slow-season buffer. Every version tracks up to 12 funds with target, date, planned "
        "monthly amount, months left and the monthly amount still needed."),
    "savings-goals-by-life-stage": (
        "These are the Savings Goals Tracker set up with goals for a life stage, such as a first home, a new baby or "
        "retirement travel. Every version tracks up to 12 goals and works out the monthly amount needed to reach each one "
        "by its date."),
    "savings-funds-by-goal": (
        "Each fund tracker is the goal-tracker layout set up for one kind of saving, such as an emergency fund, a car "
        "replacement or a new roof. They share the Goals, Contributions and Dashboard sheets and the same status rules: "
        "On track, Behind or Funded. The Emergency Fund Tracker is tested against a worked example."),
    "debt-payoff-by-debt-type": (
        "Most planners here use the debt payoff layout: up to 8 debts, a snowball or avalanche order chosen from a dropdown, "
        "a month-by-month Payoff Plan and a Dashboard with the debt-free month and total interest. A few use the single-loan "
        "layout instead, which compares a regular payment with an extra payment. The versions differ in their sample debts "
        "and names. The Debt Snowball & Avalanche Planner and the Credit Card Payoff Calculator are tested against worked examples."),
    "income-and-tax-tracker-by-occupation": (
        "Each income and tax tracker is the side-business layout (Income, Expenses, Mileage, P&L, Dashboard) with expense "
        "categories set up for the occupation in its name. Canadian versions use kilometres, GST/HST and CRA-style "
        "categories; US versions use miles, sales tax and Schedule C-style categories. The tax set-aside is a percentage of "
        "profit you choose."),
    "small-business-trackers": (
        "These trackers use one side-business layout: Income with fees and sales tax, Expenses with a business-use "
        "percentage, Mileage, a monthly P&L with a tax set-aside, and a year-to-date Dashboard. The versions differ in "
        "their sample income channels, expense lines and names, and in Canadian or US terms."),
    "pay-logs-by-occupation": (
        "Each pay log is a 400-row log with a Summary by category and month, with a shift-type column (regular, overtime, "
        "premium) for shift or hourly work in the occupation named."),
    "paycheck-calculator-by-state": (
        "Each state paycheck calculator works from gross salary and pay frequency to take-home pay per pay and per year, "
        "with federal brackets, payroll taxes and the state's example rate on an editable Tax Tables sheet. The versions "
        "differ in their state figures. Rates change every year; confirm them before relying on a result."),
    "paycheque-calculator-by-province": (
        "Each provincial paycheque calculator works from gross salary and pay frequency to take-home pay, with federal and "
        "provincial example rates, CPP and EI on an editable Tax Tables sheet. The versions differ in their provincial "
        "figures. Confirm the rates each year with CRA and your province."),
    "self-employed-tax-calculator-by-region": (
        "Despite the name, these files use the paycheck calculator layout: annual gross amount, pay frequency, federal "
        "example brackets, employee payroll contributions and one effective provincial or state rate (pre-filled with the "
        "same example in every version). They do not calculate self-employment tax or both halves of CPP. We are reworking "
        "them; until then the side-income trackers are the better tool for a tax set-aside on business profit."),
    "closing-cost-budgets": (
        "The closing-cost budgets use the event budget layout (up to 60 line items with estimate, actual, paid and due "
        "date) set up with home-buying costs such as transfer tax, legal fees, title insurance, inspection and "
        "adjustments. Transfer tax is a line you fill in; it is not calculated for the province or city in the name."),
    "wedding-budgets": (
        "Every wedding budget has the event layout with up to 60 line items, a Dashboard with the expected total, what is "
        "paid and still owed, and in most versions a Guest List with RSVP and meal counts and a cost per guest. The "
        "versions differ in their sample lines: an elopement starts with fewer, a destination wedding adds travel. The "
        "Wedding Budget Planner is tested against a worked example."),
    "holiday-budgets": (
        "The holiday budgets use the event layout set up with line items for the occasion: gifts, food, decorations, "
        "travel or hosting. Each tracks estimate, actual and paid per line and shows the expected total against your "
        "budget."),
    "trip-budgets": (
        "The trip budgets use the event layout with lines for transport, lodging, food, activities and extras, set up for "
        "the kind of trip in the name. Each tracks estimate, actual and paid per line and the expected total against your "
        "budget. Spending in another currency has to be converted before you enter it."),
    "home-project-budgets": (
        "The renovation and project budgets use the event layout with lines for the project named, such as cabinets, "
        "counters, appliances, plumbing, electrical and labour for a kitchen. Enter quotes as estimates and invoices as actuals; the Dashboard "
        "shows what is paid and what is still owed."),
    "baby-budgets": (
        "These budgets use the event layout set up with one-time costs for a new baby, a nursery, twins, fertility "
        "treatment or adoption. They track estimate, actual and paid per line against a total budget."),
    "moving-budgets": (
        "The moving budgets use the event layout with lines for the move named, such as movers or a container, travel, "
        "vehicle shipping, temporary housing and deposits for a cross-country move."),
    "party-budgets": (
        "These budgets use the event layout for parties, milestones and one-time projects. Versions with guests add a "
        "Guest List with RSVP counts and a cost per guest."),
    "spending-trackers": (
        "Every tracker here is a 400-row log with a Summary of totals by category and by month, set up with columns and "
        "categories for one kind of record: groceries, dining out, fuel, subscriptions, gifts, receipts and more. The "
        "Expense Tracker and Subscription Tracker are tested against worked examples."),
    "money-roadmaps": (
        "The roadmaps use the projection layout: a year-by-year projection of income, spending, savings and net worth from "
        "your age, income, spending, inflation and return, with a Milestones sheet for big planned costs that flow into "
        "the projection. The versions differ in name; the sample milestones are the same."),
    "fire-calculators": (
        "The FIRE calculators work out a FIRE number from yearly spending and a withdrawal rate, the years to reach it from "
        "what you have invested and add each year, and a year-by-year projection. The Lean, Fat, Barista, couples and "
        "country versions are the same calculator: every version shows the Lean (75% of spending), Fat (150%) and Coast "
        "numbers next to the main FIRE number. The FIRE Calculator is tested: $40,000 of spending at 4% gives "
        "$1,000,000, reached in 21.1 years from $100,000 plus $20,000 a year at 5%."),
    "net-worth-trackers": (
        "Every net worth tracker holds up to 30 accounts and debts with a balance for each month, and a Dashboard with net "
        "worth, assets, liabilities and the change this year. The versions differ in the account types they come set up "
        "with. The Net Worth Tracker is tested against a worked example."),
    "bundles-by-occupation": (
        "Each occupation bundle is a .zip of four or five templates for that work (for example the hairstylist bundle "
        "holds a budget, an income and tax tracker, a sinking funds tracker and a tip log) plus a contents workbook. The "
        "templates are separate files and each also sells on its own."),
    "bundles-by-life-stage": (
        "Each life-stage bundle is a .zip of four to seven templates for that situation plus a contents workbook with a "
        "12-month cash-flow plan, goals and a money calendar. The templates are separate files; each also sells on its own."),
    "french-and-spanish": (
        "These templates have French or Spanish titles and Start Here headings, with most worksheet labels and "
        "instructions in English. Each product page says so. If you need a fully translated workbook, write to us before "
        "buying."),
}


# Round-3 revisions: the engine now builds several of these families with version-specific sheets and
# fields, so family copy states only what holds for every version and points to each page's file-read details.
FAMILIES.update({
    "budget-by-salary": "These budgets are named for salary levels from $35k to $150k a year, in Canadian and US versions. They share the monthly budget layout (Setup, Transactions, Dashboard, Year View); the method and starting figures differ by version, and the table below shows each one's key output and sample rows as read from its file. Each version's page lists its exact fields. Replace the sample income and amounts with your own.",
    "household-budget-by-province": "The provincial household budgets use the Canadian monthly budget layout: Setup, Transactions, a Dashboard and a Year View, in Canadian terms (paycheque, chequing). The table below shows the sample rows each file opens with. Provincial taxes are not calculated in these budgets; for take-home pay by province, use the paycheque calculators.",
    "pay-yourself-first-budgets": "These are the pay-yourself-first budgets in four budget periods. Each version's page lists the fields read from its file, including how savings are planned on the Setup sheet. Plan savings before spending, then compare planned with actual on the Dashboard.",
    "budget-by-life-stage": "The life-stage budgets share the monthly budget layout (Setup, Transactions, Dashboard, Year View), set up with sample income and categories for a household type, from students and newlyweds to retirees. Some versions add a sheet for their situation; the sheet list on each page is read from the file, so check it before you buy. Choose by the starting categories, or start from the Monthly Budget Spreadsheet and type your own.",
    "paycheck-calculator-by-state": "Each state paycheck calculator works from gross salary and pay frequency to take-home pay per pay and per year, with federal brackets and payroll taxes on an editable Tax Tables sheet. The inputs each version uses for state and local tax are listed on its page, read from the file. Tax figures change every year; confirm them before relying on a result.",
    "paycheque-calculator-by-province": "Each provincial paycheque calculator works from gross salary and pay frequency to take-home pay, with federal and provincial example figures, CPP and EI on an editable Tax Tables sheet. The inputs each version uses are listed on its page, read from the file. Confirm the figures each year with CRA and your province.",
    "self-employed-tax-calculator-by-region": "These calculators estimate tax on self-employment income for the province or state in the name, from figures on an editable Tax Tables sheet. Each page lists the inputs and results read from its file. Use the result to set money aside; it is an estimate and does not replace a tax return.",
    "fire-calculators": "The FIRE calculators work out a FIRE number from yearly spending and a withdrawal rate, the years to reach it from what you have invested and add each year, and a year-by-year projection. The versions differ in name and in some cases in layout; the table below and each page show the results read from each file. The FIRE Calculator is tested: $40,000 of spending at 4% gives $1,000,000, reached in 21.1 years from $100,000 plus $20,000 a year at 5%.",
    "money-roadmaps": "The roadmaps help plan a life stage over months or years. Most use a projection layout (income, spending, savings and net worth year by year, with a Milestones sheet for big planned costs); the sheet list and fields on each page are read from the file.",
    "debt-payoff-by-debt-type": "Most planners here use the debt payoff layout: up to 8 debts, a snowball or avalanche order chosen from a dropdown, a month-by-month Payoff Plan and a Dashboard with the debt-free month and total interest. Some use a different layout, such as a single-loan comparison; each page lists its sheets as read from the file. The Debt Snowball & Avalanche Planner and the Credit Card Payoff Calculator are tested against worked examples.",
})
