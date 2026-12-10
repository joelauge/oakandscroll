"""Shared helpers for the Oak & Scroll catalog builders.

Builds the derived fields (inputs, outputs, key_formulas, sheets, etsy_title,
etsy_tags) for an entry from its archetype + params, so every product carries a
spec a code generator can consume.
"""
import re

ARCHETYPES = {
    "budget", "tracker", "debt", "savings_goal", "net_worth", "calculator",
    "event_budget", "investment", "business_side", "planner",
}
CALC_TYPES = {
    "amortization", "compound_growth", "fire", "retirement_drawdown", "rent_vs_buy",
    "loan_compare", "tax_room", "paycheck", "savings_rate",
}

CORE_CATEGORIES = [
    "Housing", "Utilities", "Groceries", "Transportation", "Insurance", "Debt Payments",
    "Health", "Personal Care", "Dining Out", "Entertainment", "Subscriptions",
    "Gifts & Giving", "Savings", "Sinking Funds", "Miscellaneous",
]
CA_SAVINGS = ["TFSA", "RRSP", "FHSA", "RESP"]
US_SAVINGS = ["401(k)", "Roth IRA", "HSA", "529"]

CURRENCY = {"CA": "CAD", "US": "USD", "ALL": "any currency (symbol selectable)"}


def slugify(s):
    s = s.lower().replace("&", "and").replace("401(k)", "401k").replace("'", "")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def region_savings(region):
    return CA_SAVINGS if region == "CA" else US_SAVINGS if region == "US" else []


# --------------------------------------------------------------------------
# Archetype specs
# --------------------------------------------------------------------------

def _budget(p, region):
    period = p.get("period", "monthly")
    method = p.get("method", "planned_vs_actual")
    cats = p.get("categories") or CORE_CATEGORIES
    inputs = [
        "Net pay amounts and pay dates",
        f"Planned amount per category ({len(cats)} editable categories)",
        "Transactions: date, payee, amount, category",
        "Starting account balance",
    ]
    outputs = [
        f"Planned vs actual by category per {period.replace('_', '-')} period",
        "Left-to-budget and left-to-spend balances",
        "Savings rate for the period",
        "Spending by category chart",
        "Year-to-date summary across all periods",
    ]
    f = [
        "Actual =SUMIFS(Transactions[Amount],Transactions[Category],[@Category],Transactions[Period],SelPeriod)",
        "Remaining =[@Planned]-[@Actual]",
        "SavingsRate =SUMIFS(Transactions[Amount],Transactions[Type],\"Savings\")/TotalIncome",
        "OverFlag =IF([@Actual]>[@Planned],\"Over\",\"\")",
    ]
    sheets = ["Start Here", "Setup", "Budget", "Transactions", "Dashboard", "Year Summary"]
    if method == "zero_based":
        f.insert(0, "LeftToAssign =TotalIncome-SUM(Budget[Planned])  (target 0)")
        outputs.insert(0, "Left-to-assign check that reaches zero")
    elif method in ("50_30_20", "60_30_10", "70_20_10", "80_20"):
        split = p.get("split") or {"50_30_20": [50, 30, 20], "60_30_10": [60, 30, 10],
                                    "70_20_10": [70, 20, 10], "80_20": [80, 20]}[method]
        f.insert(0, f"BucketTarget =TotalIncome*XLOOKUP([@Bucket],Buckets[Name],Buckets[Pct])  (default {'/'.join(map(str, split))})")
        outputs.insert(0, "Target vs actual for each bucket (needs, wants, savings)")
        inputs.append("Bucket assignment per category and bucket percentages")
    elif method == "envelope":
        f.insert(0, "EnvelopeBalance =[@StartBalance]+[@Fills]-SUMIFS(Transactions[Amount],Transactions[Envelope],[@Envelope])")
        outputs.insert(0, "Running balance per envelope with cash-stuffing fill plan")
        sheets.insert(3, "Envelopes")
    elif method == "paycheck":
        f.insert(0, "BillsThisCheck =SUMIFS(Bills[Amount],Bills[DueDate],\">=\"&[@PayDate],Bills[DueDate],\"<\"&[@NextPayDate])")
        outputs.insert(0, "Bills assigned to the paycheck that covers each due date")
        inputs.append("Bill list with amounts and due days")
        sheets.insert(2, "Paycheck Plan")
    elif method == "irregular":
        f.insert(0, "BaselineIncome =MIN(INDEX(IncomeHistory,,2))  (lowest of last 12 months)")
        f.insert(1, "BufferTransfer =MAX(0,[@Income]-BaselineIncome)")
        outputs.insert(0, "Baseline budget funded from lowest expected month, surplus routed to a buffer")
        inputs.append("Last 12 months of income")
        sheets.insert(2, "Income Smoothing")
    elif method == "pay_yourself_first":
        f.insert(0, "SaveFirst =TotalIncome*SaveRate  (moved before any category is funded)")
        outputs.insert(0, "Savings transfer amount set before spending categories")
    elif method == "shared":
        f.insert(0, "ShareA =TotalShared*IncomeA/(IncomeA+IncomeB)  (or 50/50 toggle)")
        f.insert(1, "Settle =PaidA-ShareA")
        outputs.insert(0, "Who-owes-whom settlement each period")
        inputs.append("Each partner's income and who paid each transaction")
        sheets.insert(3, "Shared Split")
    elif method == "conscious_spending":
        f.insert(0, "GuiltFree =TotalIncome-FixedCosts-Investments-Savings")
        outputs.insert(0, "Fixed costs, investments, savings and guilt-free spending shares")
    elif method == "priority":
        f.insert(0, "Funded =IF(CumulativePlanned<=TotalIncome,[@Planned],MAX(0,TotalIncome-PrevCumulative))")
        outputs.insert(0, "Categories funded in priority order until income runs out")
    if period in ("biweekly", "weekly", "semi_monthly"):
        n = {"biweekly": 26, "weekly": 52, "semi_monthly": 24}[period]
        f.append(f"PayDates =SEQUENCE({n},1,FirstPayDate,{14 if period=='biweekly' else 7 if period=='weekly' else 15})")
        outputs.append(f"{n} pay periods with three-paycheck months flagged" if period == "biweekly" else f"{n} pay periods")
    if region in ("CA", "US"):
        inputs.append(f"Contributions to {', '.join(region_savings(region))}")
    return inputs, outputs, f, sheets


def _tracker(p, region):
    cols = p.get("columns") or ["Date", "Description", "Category", "Amount", "Payment Method"]
    cats = p.get("categories") or CORE_CATEGORIES[:10]
    inputs = [f"Rows with columns: {', '.join(cols)}", f"Category list ({len(cats)} editable)"]
    outputs = ["Totals by category and month", "Monthly trend chart", "Top 5 categories or payees",
               "Year-to-date total and monthly average"]
    f = [
        "MonthTotal =SUMIFS(Log[Amount],Log[Category],$A2,Log[Month],B$1)",
        "Month =TEXT([@Date],\"yyyy-mm\")",
        "Avg =AVERAGEIFS(Log[Amount],Log[Category],$A2)",
        "Top5 =TAKE(SORTBY(UNIQUE(Log[Category]),SUMIFS(Log[Amount],Log[Category],UNIQUE(Log[Category])),-1),5)",
    ]
    sheets = ["Start Here", "Setup", "Log", "Monthly Summary", "Dashboard"]
    return inputs, outputs, f, sheets


def _debt(p, region):
    method = p.get("method", "snowball")
    inputs = ["Debt name, balance, APR, minimum payment", "Extra monthly payment amount",
              "Start month", "One-time windfall payments (optional)"]
    outputs = ["Payoff order and payoff month for each debt", "Debt-free date",
               "Total interest paid", "Month-by-month payment schedule", "Balance-over-time chart"]
    f = [
        "MonthlyInterest =[@Balance]*[@APR]/12",
        "MonthsToPayoff =NPER([@APR]/12,-[@Payment],[@Balance])",
        "Rollover =SUM(PaidOffMinimums)+ExtraPayment",
        "TotalInterest =SUM(Schedule[Interest])",
    ]
    if method in ("snowball", "snowball_vs_avalanche"):
        f.append("SnowballOrder =SORTBY(Debts,Debts[Balance],1)")
    if method in ("avalanche", "snowball_vs_avalanche"):
        f.append("AvalancheOrder =SORTBY(Debts,Debts[APR],-1)")
    if method == "snowball_vs_avalanche":
        outputs.insert(0, "Side-by-side snowball vs avalanche: months and interest saved")
    if method == "single":
        inputs = ["Loan balance, APR, required payment", "Extra payment per month", "Lump-sum payments by date"]
        outputs = ["Payoff date with and without extra payments", "Interest saved", "Amortization schedule",
                   "Balance chart"]
        f = ["Payment =PMT(APR/12,Term,-Balance)", "Interest =PrevBalance*APR/12",
             "Principal =Payment+Extra-Interest", "MonthsSaved =NPER(APR/12,-Payment,Balance)-NPER(APR/12,-(Payment+Extra),Balance)"]
    if method == "snowflake":
        f.append("SnowflakeApplied =SUMIFS(Snowflakes[Amount],Snowflakes[Month],[@Month])")
        inputs.append("Small irregular extra payments (snowflakes) log")
    if method == "custom":
        f.append("CustomOrder =SORTBY(Debts,Debts[Priority],1)")
        inputs.append("Your own priority rank per debt")
    sheets = ["Start Here", "Debts", "Strategy", "Payment Schedule", "Progress", "Dashboard"]
    return inputs, outputs, f, sheets


def _savings(p, region):
    goals = p.get("goals") or ["Emergency Fund"]
    ch = p.get("challenge_type", "none")
    inputs = [f"Goals with target amount and target date ({', '.join(goals[:4])}{'...' if len(goals) > 4 else ''})",
              "Deposits log: date, goal, amount", "Starting balance per goal"]
    outputs = ["Progress percent and progress bar per goal", "Required monthly contribution to hit each date",
               "On-track / behind status", "Total saved across goals"]
    f = ["Progress =SUMIFS(Deposits[Amount],Deposits[Goal],[@Goal])/[@Target]",
         "MonthlyNeeded =([@Target]-[@Saved])/MAX(1,DATEDIF(TODAY(),[@TargetDate],\"m\"))",
         "Status =IF([@Saved]>=[@ExpectedByNow],\"On track\",\"Behind\")"]
    sheets = ["Start Here", "Goals", "Deposits", "Progress", "Dashboard"]
    if ch != "none":
        rule = {
            "52_week": "Deposit =WeekNumber*BaseAmount",
            "reverse_52_week": "Deposit =(53-WeekNumber)*BaseAmount",
            "26_biweekly": "Deposit =PeriodNumber*BaseAmount  (26 paydays)",
            "100_envelope": "Envelope amounts =SEQUENCE(100); draw marks a cell; Total =SUMIF(Drawn,TRUE,Amounts)",
            "365_day_penny": "Deposit =DayNumber*0.01",
            "no_spend": "NoSpendDays =COUNTIF(Days[Spent],FALSE); Saved =NoSpendDays*AvgDailySpend",
            "fixed_amount": "Deposit =TargetTotal/Periods",
            "round_up": "RoundUp =CEILING([@Amount],1)-[@Amount]",
            "multi": "Each challenge tab uses its own deposit rule; Total =SUM(ChallengeTotals)",
            "dice_or_grid": "Grid cells =RANDARRAY-free fixed amounts; Filled =SUMIF(Grid[Done],TRUE,Grid[Amount])",
        }.get(ch, "Deposit =TargetTotal/Periods")
        f.insert(0, rule)
        sheets.insert(2, "Challenge Grid")
        outputs.insert(0, "Fill-in challenge grid with running total")
    if region == "CA" and any(g in ("FHSA", "TFSA", "RESP") for g in goals):
        outputs.append("Registered-account room check per goal")
    return inputs, outputs, f, sheets


def _net_worth(p, region):
    a = p.get("asset_classes") or ["Cash", "Investments", "Retirement", "Home", "Vehicles"]
    l = p.get("liability_classes") or ["Mortgage", "Credit Cards", "Loans"]
    inputs = [f"Account balances by asset class ({', '.join(a)})",
              f"Balances by liability class ({', '.join(l)})", "Snapshot date (monthly or quarterly)"]
    outputs = ["Net worth per snapshot", "Change since last snapshot and year-over-year",
               "Asset allocation chart", "Debt-to-asset ratio", "Net worth trend line"]
    f = ["NetWorth =SUM(Assets[Balance])-SUM(Liabilities[Balance])",
         "Change =[@NetWorth]-OFFSET([@NetWorth],-1,0)",
         "DebtToAsset =SUM(Liabilities[Balance])/SUM(Assets[Balance])",
         "ClassTotal =SUMIFS(Accounts[Balance],Accounts[Class],[@Class],Accounts[Date],SelDate)"]
    sheets = ["Start Here", "Accounts", "Snapshots", "Dashboard", "Goals"]
    return inputs, outputs, f, sheets


_CALC = {
    "amortization": (
        ["Principal, annual rate, amortization years", "Payment frequency", "Extra or lump-sum payments"],
        ["Payment amount", "Full amortization schedule", "Interest vs principal split by year", "Payoff date and total interest"],
        ["Payment =PMT(PeriodicRate,NPer,-Principal)", "Interest =IPMT(PeriodicRate,Period,NPer,-Principal)",
         "Principal =PPMT(PeriodicRate,Period,NPer,-Principal)", "Balance =PrevBalance-Principal-Extra"],
        ["Start Here", "Inputs", "Schedule", "Yearly Summary", "Dashboard"]),
    "compound_growth": (
        ["Starting balance", "Contribution amount and frequency", "Expected annual return", "Years", "Inflation rate"],
        ["Future value by year", "Contributions vs growth chart", "Inflation-adjusted value"],
        ["FutureValue =FV(Rate/12,Years*12,-Contribution,-Start)", "RealValue =FutureValue/(1+Inflation)^Years",
         "Growth =FutureValue-Start-Contribution*Years*12"],
        ["Start Here", "Inputs", "Year by Year", "Dashboard"]),
    "fire": (
        ["Annual spending", "Current invested assets", "Annual savings", "Expected return", "Safe withdrawal rate"],
        ["FIRE number", "Years to financial independence", "FI date", "Progress percent", "Scenario table by savings rate"],
        ["FIRENumber =AnnualSpend/SWR", "YearsToFI =NPER(RealReturn,-AnnualSavings,-Invested,FIRENumber)",
         "Progress =Invested/FIRENumber"],
        ["Start Here", "Inputs", "Projection", "Scenarios", "Dashboard"]),
    "retirement_drawdown": (
        ["Retirement balances by account", "Annual spending need", "Pension and government benefit income",
         "Return and inflation assumptions", "Withdrawal order"],
        ["Year-by-year withdrawals and balances", "Age money runs out (if any)", "Income sources chart"],
        ["Withdrawal =MAX(0,Spending*(1+Inflation)^Year-GovBenefits-Pension)",
         "EndBalance =(StartBalance-Withdrawal)*(1+Return)", "Depletion =XLOOKUP(TRUE,EndBalance<=0,Age,\"Never\")"],
        ["Start Here", "Inputs", "Income Sources", "Drawdown", "Dashboard"]),
    "rent_vs_buy": (
        ["Home price, down payment, mortgage rate", "Property tax, insurance, maintenance %", "Monthly rent and rent increase",
         "Investment return on the down payment", "Years to compare"],
        ["Net cost of owning vs renting by year", "Break-even year", "Wealth comparison chart"],
        ["OwnCost =MortgageInterest+PropertyTax+Insurance+Maintenance+OpportunityCost",
         "RentCost =Rent*12*(1+RentIncrease)^(Year-1)", "BreakEven =XLOOKUP(TRUE,OwnWealth>RentWealth,Year)"],
        ["Start Here", "Inputs", "Own", "Rent", "Comparison"]),
    "loan_compare": (
        ["Up to 4 offers: amount, rate, term, fees", "Down payment or trade-in", "Residual value (for leases)"],
        ["Monthly payment per offer", "Total cost of each offer", "Cheapest option and savings"],
        ["Payment =PMT(Rate/12,Term,-Amount)", "TotalCost =Payment*Term+Fees+DownPayment",
         "Best =INDEX(Offers[Name],MATCH(MIN(Offers[TotalCost]),Offers[TotalCost],0))"],
        ["Start Here", "Offers", "Comparison", "Dashboard"]),
    "tax_room": (
        ["Annual limits table (editable each year)", "Contributions and withdrawals by year", "Prior-year earned income or eligibility"],
        ["Available room this year", "Over-contribution warning", "Room history by year"],
        ["Room =PriorRoom+AnnualLimit-Contributions+PriorYearWithdrawals",
         "OverFlag =IF(Contributions>Room,\"Over limit\",\"\")"],
        ["Start Here", "Limits", "Contributions", "Room", "Dashboard"]),
    "paycheck": (
        ["Gross pay and pay frequency", "Pre-tax deductions", "Filing details / tax credits", "Editable tax bracket tables"],
        ["Net pay per cheque", "Tax and payroll deductions breakdown", "Annual totals", "Marginal and average tax rate"],
        ["Tax =SUMPRODUCT((Taxable>Brackets[Floor])*(Taxable-Brackets[Floor])*Brackets[RateDiff])",
         "NetPay =Gross-PreTax-IncomeTax-PayrollTaxes-PostTax", "AvgRate =TotalTax/AnnualGross"],
        ["Start Here", "Pay Inputs", "Tax Tables", "Net Pay", "Annual Summary"]),
    "savings_rate": (
        ["Gross and net income", "Savings and investment contributions", "Debt principal paid", "Employer match"],
        ["Savings rate (gross and net)", "Monthly trend", "Years-to-FI estimate from savings rate"],
        ["SavingsRate =(Saved+Invested+DebtPrincipal+Match)/GrossIncome",
         "YearsToFI =NPER(Return,-(Rate*Income),0,(1-Rate)*Income/SWR)"],
        ["Start Here", "Monthly Log", "Dashboard"]),
}


def _calculator(p, region):
    ct = p["calc_type"]
    i, o, f, s = (list(x) for x in _CALC[ct])
    if ct == "amortization" and region == "CA":
        f.insert(0, "PeriodicRate =(1+AnnualRate/2)^(2/PaymentsPerYear)-1  (semi-annual compounding, Canadian fixed mortgages)")
    elif ct == "amortization":
        f.insert(0, "PeriodicRate =AnnualRate/PaymentsPerYear")
    if ct == "tax_room":
        acct = p.get("account", "")
        if acct == "TFSA":
            f[0] = "Room =PriorRoom+AnnualLimit-Contributions+PriorYearWithdrawals  (TFSA)"
        elif acct == "RRSP":
            f[0] = "Room =MIN(0.18*PriorEarnedIncome,AnnualMax)-PensionAdjustment+UnusedRoom"
        elif acct == "FHSA":
            f[0] = "Room =MIN(AnnualLimit+CarryForward,LifetimeLimit-LifetimeContrib)  (carry-forward capped at one year)"
        elif acct == "RESP":
            f[0] = "CESG =MIN(0.20*Contribution,GrantCap+CarryForwardGrant); LifetimeCheck =MIN(Lifetime,SUM(CESG))"
        elif acct in ("401k", "IRA", "HSA"):
            f[0] = "Remaining =AnnualLimit+IF(Age>=50,CatchUp,0)-YTDContributions"
    if ct == "retirement_drawdown":
        if region == "CA":
            f.append("RRIFMin =Balance*XLOOKUP(Age,RRIFTable[Age],RRIFTable[Factor])")
            i.append("CPP and OAS start ages and amounts")
        elif region == "US":
            f.append("RMD =PriorYearEndBalance/XLOOKUP(Age,UniformTable[Age],UniformTable[Divisor])")
            i.append("Social Security claiming age and benefit estimate")
    if ct == "paycheck":
        if region == "CA":
            s = ["Start Here", "Pay Inputs", "Federal Tax", "Provincial Tax", "CPP & EI", "Net Pay", "Annual Summary"]
            f.append("CPP =MIN((PensionableEarnings-BasicExemption/PayPeriods)*CPPRate,MaxCPP-YTDCPP)")
        elif region == "US":
            s = ["Start Here", "Pay Inputs", "Federal Withholding", "State Tax", "FICA", "Net Pay", "Annual Summary"]
            f.append("FICA =MIN(Gross,SSWageBase-YTDGross)*SSRate+Gross*MedicareRate")
    return i, o, f, s


def _event(p, region):
    items = p.get("line_items") or ["Venue", "Food", "Decor", "Misc"]
    inputs = ["Total budget", f"Line items ({', '.join(items[:6])}{'...' if len(items) > 6 else ''})",
              "Estimated cost, actual cost, deposit, due date per item", "Vendor contacts"]
    outputs = ["Estimated vs actual by line item", "Remaining budget", "Payment due-date schedule",
               "Spend by category chart"]
    f = ["Remaining =TotalBudget-SUM(Items[Actual])", "Variance =[@Actual]-[@Estimate]",
         "BalanceDue =[@Actual]-[@Paid]", "NextDue =MINIFS(Items[DueDate],Items[BalanceDue],\">0\")"]
    sheets = ["Start Here", "Budget", "Payments", "Vendors", "Dashboard"]
    ev = p.get("event", "")
    if ev in ("wedding", "party", "celebration", "holiday_party"):
        f.append("PerGuest =SUM(Items[Actual])/GuestCount")
        inputs.append("Guest count")
        sheets.insert(3, "Guest List")
    if ev in ("holiday", "gifts"):
        sheets.insert(3, "Gift List")
        f.append("PerPersonSpent =SUMIFS(Gifts[Cost],Gifts[Recipient],[@Recipient])")
        inputs.append("Recipient list with per-person limit")
    if ev in ("vacation", "trip"):
        f.append("PerDay =SUM(Items[Actual])/TripDays")
        f.append("Converted =[@LocalAmount]*FXRate")
        inputs.append("Trip days, travellers, exchange rate")
        sheets.insert(3, "Daily Spend")
    if ev == "renovation":
        f.append("Contingency =SUM(Items[Estimate])*ContingencyPct")
        inputs.append("Contingency percent and contractor quotes")
        sheets.insert(3, "Quotes")
    return inputs, outputs, f, sheets


def _investment(p, region):
    ht = p.get("holdings_type", "stocks_etfs")
    inputs = ["Holdings: ticker, account, shares, cost basis", "Target allocation (optional)",
              "Price source: GOOGLEFINANCE in Sheets, manual or STOCKHISTORY in Excel"]
    outputs = ["Market value and gain/loss per holding", "Allocation by asset class and account",
               "Portfolio total and change", "Allocation chart"]
    f = ["MarketValue =[@Shares]*[@Price]", "GainLoss =[@MarketValue]-[@CostBasis]",
         "Weight =[@MarketValue]/SUM(Holdings[MarketValue])",
         "Price =GOOGLEFINANCE([@Ticker],\"price\")  (Sheets) / manual column (Excel)"]
    sheets = ["Start Here", "Holdings", "Transactions", "Allocation", "Dashboard"]
    if "dividend" in ht:
        f += ["AnnualDividend =[@Shares]*[@DividendPerShare]", "YieldOnCost =[@AnnualDividend]/[@CostBasis]"]
        outputs += ["Projected annual and monthly dividend income", "Dividend calendar by month"]
        sheets.insert(3, "Dividend Calendar")
    if ht in ("rebalance", "asset_location") or "rebalanc" in ht:
        f.append("TradeNeeded =[@TargetPct]*TotalValue-[@MarketValue]")
        outputs.insert(0, "Buy/sell amounts to return to target allocation")
        inputs.append("New cash to invest")
    if ht in ("acb", "cost_basis"):
        f.append("ACBPerShare =TotalACB/TotalShares; CapitalGain =Proceeds-ACBPerShare*SharesSold-Costs")
        outputs.insert(0, "Adjusted cost base and realized gains per disposition")
    if ht in ("ladder",):
        f.append("MaturityValue =FV(Rate,TermYears,0,-Principal); NextMaturity =MINIFS(Rungs[Maturity],Rungs[Maturity],\">\"&TODAY())")
        outputs.insert(0, "Maturity calendar and reinvestment schedule")
    return inputs, outputs, f, sheets


def _business(p, region):
    kind = p.get("kind", "side_hustle")
    inputs = ["Income log: date, source, gross, fees", "Expense log: date, vendor, category, amount",
              "Tax set-aside percent"]
    outputs = ["Monthly and year-to-date profit", "Tax set-aside balance", "Expense breakdown by category",
               "Income by source chart"]
    f = ["Profit =SUM(Income[Net])-SUM(Expenses[Amount])", "SetAside =MAX(0,Profit)*SetAsideRate",
         "Net =[@Gross]-[@Fees]", "Margin =Profit/SUM(Income[Gross])"]
    sheets = ["Start Here", "Income", "Expenses", "Monthly P&L", "Tax Set-Aside", "Dashboard"]
    if kind in ("etsy", "shopify", "amazon", "reseller", "craft_fair"):
        f.append("UnitProfit =[@Price]-[@MaterialCost]-[@Price]*FeePct-FixedFee-[@Shipping]")
        inputs.append("Product list with material cost, price and platform fee rates (editable)")
        sheets.insert(3, "Products")
    if kind in ("gig_driver", "trucker", "realtor", "mileage", "delivery"):
        f.append("MileageDeduction =SUM(Trips[BusinessKm or Miles])*RatePerUnit")
        inputs.append("Trip log with odometer start/end and purpose")
        sheets.insert(3, "Mileage Log")
    if kind in ("rental", "airbnb"):
        f.append("CashFlow =Rent-Mortgage-Taxes-Insurance-Repairs-Management; CapRate =NOI/PropertyValue")
        sheets.insert(3, "Properties")
    if region == "US":
        f.append("QuarterlyEstimate =AnnualTaxEstimate/4  (due dates table)")
        outputs.append("Quarterly estimated tax amounts and due dates")
    elif region == "CA":
        f.append("GST_HST_Owing =SUM(Income[TaxCollected])-SUM(Expenses[ITC])")
        outputs.append("GST/HST collected vs input tax credits and CPP self-employed estimate")
    return inputs, outputs, f, sheets


def _planner(p, region):
    hz = p.get("horizon", "annual")
    inputs = ["Goals with target and date", "Recurring bills and renewals", "Key dates (paydays, tax deadlines)"]
    outputs = ["Calendar view of bills and paydays", "Goal progress summary", "Checklist completion",
               "Annual review page"]
    f = ["NextDue =EDATE([@LastDue],[@FrequencyMonths])", "GoalProgress =[@Current]/[@Target]",
         "DaysUntil =[@DueDate]-TODAY()", "Done% =COUNTIF(Checklist[Done],TRUE)/ROWS(Checklist)"]
    sheets = ["Start Here", "Goals", "Calendar", "Checklist", "Review", "Dashboard"]
    if p.get("bundle_of"):
        inputs = [f"Includes {len(p['bundle_of'])} linked templates: " + ", ".join(p["bundle_of"])]
        outputs = ["One shared Setup tab feeding every included template", "Combined dashboard across templates"]
        f = ["Shared settings via named ranges (Currency, StartMonth, Categories)",
             "Dashboard pulls totals from each module with SUMIFS / XLOOKUP"]
        sheets = ["Start Here", "Setup"] + [s.replace("-", " ").title() for s in p["bundle_of"]][:10] + ["Dashboard"]
    return inputs, outputs, f, sheets


BUILDERS = {"budget": _budget, "tracker": _tracker, "debt": _debt, "savings_goal": _savings,
            "net_worth": _net_worth, "calculator": _calculator, "event_budget": _event,
            "investment": _investment, "business_side": _business, "planner": _planner}

# --------------------------------------------------------------------------
# Etsy title + tags
# --------------------------------------------------------------------------
ARCH_TAGS = {
    "budget": ["budget spreadsheet", "budget template", "budget planner", "monthly budget", "money planner"],
    "tracker": ["expense tracker", "spending tracker", "finance tracker", "budget tracker", "money tracker"],
    "debt": ["debt payoff", "debt tracker", "debt snowball", "debt free", "payoff planner"],
    "savings_goal": ["savings tracker", "savings goal", "sinking funds", "savings planner", "money saving"],
    "net_worth": ["net worth tracker", "net worth", "wealth tracker", "asset tracker", "finance tracker"],
    "calculator": ["finance calculator", "calculator excel", "money calculator", "financial planner", "planning tool"],
    "event_budget": ["event budget", "budget planner", "cost tracker", "planning template", "expense tracker"],
    "investment": ["portfolio tracker", "stock tracker", "investing tracker", "investment sheet", "dividend income"],
    "business_side": ["small business", "profit tracker", "bookkeeping", "income tracker", "self employed"],
    "planner": ["finance planner", "financial planner", "money planner", "goal planner", "budget planner"],
}
GENERIC_TAGS = ["google sheets", "excel template", "digital download", "personal finance", "spreadsheet",
                "budget spreadsheet", "finance planner", "money management"]
REGION_TAGS = {"CA": ["canada budget", "canadian finance", "cad budget"],
               "US": ["usa budget", "us personal finance"], "ALL": []}


def make_tags(kw, archetype, region):
    out = []
    for t in list(kw) + REGION_TAGS[region] + ARCH_TAGS[archetype] + GENERIC_TAGS:
        t = re.sub(r"[^a-z0-9 &'/+-]", "", t.lower()).strip()
        t = re.sub(r"\s+", " ", t)
        if not t or len(t) > 20 or t in out:
            continue
        out.append(t)
        if len(out) == 13:
            break
    filler = ["printable budget", "finance template", "household budget", "money goals", "budget sheet",
              "financial tracker", "planner template"]
    for t in filler:
        if len(out) == 13:
            break
        if t not in out:
            out.append(t)
    assert len(out) == 13
    return out


def make_title(head, feats):
    base = f"{head} | Google Sheets & Excel"
    title = base
    for ft in feats:
        cand = title + (" | " if title == base else ", ") + ft
        if len(cand) <= 140:
            title = cand
    return title[:140]


def build_entry(rank, slug, name, collection, archetype, params, region, audience, summary, price,
                head, feats, kw, extra=None):
    assert archetype in ARCHETYPES, archetype
    if archetype == "calculator":
        assert params.get("calc_type") in CALC_TYPES, params
    inputs, outputs, f, sheets = BUILDERS[archetype](params, region)
    extra = extra or {}
    inputs = inputs + extra.get("inputs", [])
    outputs = extra.get("outputs", []) + outputs
    f = extra.get("formulas", []) + f
    if extra.get("sheets"):
        sheets = extra["sheets"]
    inputs.append(f"Currency: {CURRENCY[region]}")
    return {
        "rank": rank,
        "slug": slug,
        "name": name,
        "collection": collection,
        "archetype": archetype,
        "params": params,
        "summary": summary,
        "audience": audience,
        "region": region,
        "inputs": inputs,
        "outputs": outputs,
        "key_formulas": f,
        "sheets": sheets,
        "etsy_title": make_title(head, feats),
        "etsy_tags": make_tags(kw, archetype, region),
        "price_usd": price,
    }
