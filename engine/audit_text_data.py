"""Catalog text corrections for entries whose builder does not (yet) do what the old name/summary said.
Each value describes the file as built. Used by catalog_fixes.py (via audit_text_fixes.json) and audit_rules.py."""

HOLD = ("Tracks holdings across accounts: shares, average cost, price, gain/loss, weight vs target with the "
        "buy/sell to reach it, and allocation by asset class.")
DRAW = ("Plans retirement drawdown year by year to age 100: inflation-adjusted spending, government benefits from "
        "a chosen age, pension income and portfolio returns, and the age your money lasts.")
LOAN4 = ("Compares up to four loan offers side by side on monthly payment, total interest, fees, effective APR and "
         "true cost, and picks the cheapest.")
GROW = ("Projects savings from a starting balance and monthly contributions that rise each year at a chosen return, "
        "with contributions vs growth and an inflation-adjusted view.")
RVB = ("Compares net worth from buying vs renting and investing the difference, year by year for up to 30 years, "
       "with closing, selling, maintenance, property tax and insurance costs.")
TFSA = ("Tracks TFSA contribution room year by year (withdrawals added back the next year), RRSP deduction room and "
        "FHSA room, with a dashboard of room left in each account.")
LIM = ("Tracks year-to-date contributions to 401(k), IRA, HSA and other accounts against annual and catch-up "
       "limits, with the amount per paycheck needed to max out.")
SRATE = ("Tracks your monthly savings rate against a target and shows roughly how many years to financial "
         "independence at each savings rate.")
AMORT = ("Calculates the payment for monthly, bi-weekly or weekly schedules with Canadian or monthly compounding, "
         "extra payments and interest saved, with a full amortization schedule.")
SINGLE = ("Plans payoff of one balance: regular payment vs regular plus extra, with payoff dates, interest saved "
          "and a side-by-side schedule.")
MULTI = ("Plans payoff of several debts by snowball, avalanche or your own order, with a notes column, a "
         "month-by-month schedule, payoff dates and total interest.")
BINDER = ("Organizes accounts, insurance policies, contacts and document locations in one binder with a summary "
          "page, so a partner or executor can find them.")
ANNUAL = "A 12-month cash-flow plan, yearly goals with progress against target dates, and a month-by-month money calendar."
PROJ = "Projects income, spending, savings and net worth year by year, with dated milestones and whether each is funded."

T = {
    # FIRE family
    "fire-calculator-canada": ("FIRE Calculator (Canada)", "FIRE number, years and age to financial independence, Lean, "
                               "Coast and Fat variants and a year-by-year path, in CAD."),
    "fire-calculator-us": ("FIRE Calculator (US)", "FIRE number, years and age to financial independence, Lean, Coast "
                           "and Fat variants and a year-by-year path, in USD."),
    "fire-couples-calculator": ("FIRE Calculator for Couples", "Household FIRE number from combined spending, years and "
                                "age to financial independence from combined savings, with Lean, Coast and Fat variants."),
    "lean-fire-calculator": (None, "FIRE number, years and age to financial independence for a minimal-spending "
                             "retirement (pre-set to lean spending), with Coast and Fat variants."),
    "fat-fire-calculator": (None, "FIRE number, years and age to financial independence for a higher-spending "
                            "retirement (pre-set to generous spending), with Lean and Coast variants."),
    # amortization family
    "biweekly-mortgage-calculator": ("Bi-weekly Mortgage Calculator", AMORT),
    "mortgage-vs-invest": ("Mortgage Prepayment Calculator", "Shows how extra payments shorten a mortgage and the "
                           "interest they save, with a full amortization schedule. " + "(Investing the money instead "
                           "is not modelled.)"),
    "heloc-calculator": ("Line of Credit Payment Calculator", AMORT),
    "personal-loan-calculator": (None, AMORT),
    "minimum-payment-trap": ("Loan Payoff Calculator with Extra Payments", AMORT),
    "mortgage-prepayment-calculator-canada": (None, "Shows how an extra payment each period shortens a mortgage, using "
                                              "semi-annual compounding, with interest saved and a full schedule."),
    # holdings tracker family
    "investment-portfolio-tracker": (None, HOLD),
    "portfolio-performance-tracker": ("Portfolio Holdings & Gain Tracker", HOLD),
    "rsu-espp-tracker": ("Employer Stock Holdings Tracker", HOLD),
    "real-estate-portfolio": ("Real Estate & Investment Holdings Tracker", HOLD),
    "asset-location-planner": ("Holdings by Account Tracker", HOLD),
    "etf-overlap-checker": ("ETF Holdings & Allocation Tracker", HOLD),
    "kids-investment-tracker": (None, HOLD),
    "robo-advisor-tracker": ("Managed Account Holdings Tracker", HOLD),
    "precious-metals-tracker": ("Holdings Tracker", HOLD),
    "tfsa-portfolio-tracker": (None, HOLD),
    "rrsp-portfolio-tracker": (None, HOLD),
    "acb-tracker-canada": ("Average Cost & Gain Tracker", HOLD),
    "couch-potato-portfolio": (None, HOLD),
    "fhsa-investment-tracker": (None, HOLD),
    "resp-investment-tracker": (None, HOLD),
    "three-fund-portfolio": (None, HOLD),
    "cost-basis-tracker-us": ("Cost Basis & Gain Tracker", HOLD),
    "hsa-investment-tracker": (None, HOLD),
    "roth-ira-tracker": ("Roth IRA Holdings Tracker", HOLD),
    "401k-fund-tracker": (None, HOLD),
    # TFSA / limits family
    "childcare-cost-canada": ("TFSA, RRSP & FHSA Room Tracker", TFSA),
    "tfsa-withdrawal-planner": (None, TFSA),
    "tfsa-vs-fhsa-vs-rrsp-home": ("TFSA, RRSP & FHSA Room Tracker", TFSA),
    "rrsp-hbp-repayment": ("TFSA, RRSP & FHSA Room Tracker", TFSA),
    "spousal-rrsp-calculator": ("TFSA, RRSP & FHSA Room Tracker", TFSA),
    "rdsp-grant-planner": ("TFSA, RRSP & FHSA Room Tracker", TFSA),
    "ccb-estimator": ("TFSA, RRSP & FHSA Room Tracker", TFSA),
    "ira-vs-roth-calculator": ("Retirement Contribution Limits Tracker", LIM),
    "hsa-fsa-limit-tracker": ("HSA & Retirement Contribution Limits Tracker", LIM),
    "backdoor-roth-tracker": ("IRA Contribution Limits Tracker", LIM),
    "529-to-roth-rollover": ("IRA Contribution Limits Tracker", LIM),
    # growth family
    "lump-sum-vs-dca": ("Investment Growth Calculator", GROW),
    "tfsa-growth-calculator": (None, GROW),
    "resp-growth-calculator": ("Education Savings Growth Calculator", GROW),
    "roth-ira-growth-calculator": (None, GROW),
    "hsa-retirement-calculator": ("HSA Growth Calculator", GROW),
    "inflation-calculator": ("Savings Growth & Inflation Calculator", GROW),
    "millionaire-date-calculator": ("Compound Growth Calculator", GROW),
    # rent vs buy family
    "rent-vs-buy-calculator-canada": (None, RVB),
    "rent-vs-buy-calculator-us": (None, RVB),
    "rent-increase-calculator": ("Rent vs Buy Calculator", RVB),
    "rent-vs-buy-condo": (None, RVB + " Condo fees are an input."),
    "rent-and-invest-calculator": (None, RVB),
    "buy-vs-lease-home-office": ("Rent vs Buy Calculator", RVB),
    # loan comparison family
    "car-loan-calculator": (None, LOAN4),
    "mortgage-renewal-comparison-canada": (None, LOAN4),
    "mortgage-penalty-calculator-canada": ("Mortgage Offer Comparison", LOAN4),
    "refinance-breakeven-us": ("Loan Offer Comparison", LOAN4),
    "pay-debt-vs-invest": ("Loan Offer Comparison", LOAN4),
    "arm-vs-fixed-us": ("Mortgage Offer Comparison", LOAN4),
    "variable-vs-fixed-canada": ("Mortgage Offer Comparison (Canada)", LOAN4),
    "pslf-tracker": ("Loan Offer Comparison", LOAN4),
    "balance-transfer-calculator": ("Loan Offer Comparison", LOAN4),
    "college-roi": ("Student Loan Offer Comparison", LOAN4),
    "second-car-cost": ("Car Loan Offer Comparison", LOAN4),
    "dti-calculator-us": ("Loan Offer Comparison", LOAN4),
    "car-affordability": ("Car Loan Offer Comparison", LOAN4),
    "car-total-cost-ownership": ("Car Loan Offer Comparison", LOAN4),
    "ev-vs-gas": ("Car Loan Offer Comparison", LOAN4),
    # drawdown family
    "cpp-oas-retirement-income-planner": ("CPP & OAS Retirement Drawdown Planner", DRAW),
    "social-security-retirement-income-planner": ("Social Security Retirement Drawdown Planner", DRAW),
    "safe-withdrawal-rate-calculator": ("Retirement Withdrawal Planner", DRAW),
    "commuted-value-vs-pension": ("Retirement Drawdown Planner (Canada)", DRAW),
    "rrsp-meltdown": ("Retirement Drawdown Planner (Canada)", DRAW),
    "annuity-calculator": ("Retirement Drawdown Planner", DRAW),
    "life-insurance-needs": ("Retirement Drawdown Planner", DRAW),
    "bucket-strategy-planner": ("Retirement Drawdown Planner", DRAW),
    "lira-lif-calculator": ("Retirement Drawdown Planner (Canada)", DRAW),
    "retirement-age-calculator": ("How Long Will My Money Last Calculator", DRAW),
    "guardrails-withdrawal": ("Retirement Withdrawal Planner", DRAW),
    "rrif-withdrawal-calculator": ("Retirement Drawdown Planner (Canada)", DRAW),
    "aca-early-retirement": ("Retirement Drawdown Planner (US)", DRAW),
    "cpp-timing-calculator": ("Retirement Drawdown Planner (Canada)", DRAW),
    "oas-clawback-calculator": ("Retirement Drawdown Planner (Canada)", DRAW),
    "pension-bridge-canada": ("Retirement Drawdown Planner (Canada)", DRAW),
    "pension-income-splitting": ("Retirement Drawdown Planner (Canada)", DRAW),
    "social-security-breakeven": ("Retirement Drawdown Planner (US)", DRAW),
    "rmd-calculator": ("Retirement Drawdown Planner (US)", DRAW),
    "roth-conversion-planner": ("Retirement Drawdown Planner (US)", DRAW),
    "medicare-irmaa-budget": ("Retirement Drawdown Planner (US)", DRAW),
    # savings rate family
    "emergency-fund-size": ("Savings Rate Tracker", SRATE),
    "household-savings-rate": ("Household Savings Rate Tracker", SRATE),
    "savings-rate-to-fi": (None, SRATE),
    "cost-of-living-comparison": ("Savings Rate Tracker", SRATE),
    # planners
    "small-business-annual-plan": ("Annual Money Plan for a One-Person Business", ANNUAL),
    "snowbird-planner": ("Snowbird Annual Money Plan", ANNUAL),
    "financial-vision-board": (None, ANNUAL),
    "annual-fee-renewal-calendar": ("Annual Money Plan & Calendar", ANNUAL),
    "insurance-policy-review": (None, BINDER),
    "beneficiary-tracker": ("Family Accounts & Documents Binder", BINDER),
    "marriage-money-planner": ("Couples Money Binder", BINDER),
    "aging-parent-financial-plan": (None, BINDER),
    "financial-goals-dashboard": ("Multi-Year Financial Plan", PROJ),
    "open-enrollment-planner": ("Open Enrollment Checklist", "A dated checklist for open enrollment: compare plan "
                                "premiums, deductibles and coverage, choose HSA / FSA elections and update dependents."),
    # single-loan payoff family
    "auto-loan-payoff-planner": (None, SINGLE),
    "heloc-payoff-planner": ("Line of Credit Payoff Planner", SINGLE),
    "timeshare-exit-planner": ("Timeshare Loan Payoff Planner", SINGLE),
    "balance-transfer-payoff-planner": (None, SINGLE),
    "overdraft-exit-planner": (None, SINGLE),
    # multi-debt family
    "family-loan-payoff-planner": (None, MULTI),
    "promo-financing-payoff-planner": (None, MULTI),
    "debt-snowflake": ("Debt Payoff Planner", MULTI),
    "custom-order-debt": (None, "Plans payoff of several debts in your own priority order (or snowball / avalanche), "
                          "with a notes column, month-by-month schedule, payoff dates and total interest."),
    "couples-debt-payoff": (None, MULTI),
    "debt-and-savings-balance": ("Debt Payoff Planner", MULTI),
    "debt-free-countdown": (None, MULTI),
    "private-student-loans-payoff-planner": (None, MULTI),
    "canada-student-loans-payoff-planner": (None, "Compares standard, extended and income-based (RAP-style) repayment "
                                            "for your student loans: payment, months to finish, total interest and "
                                            "any balance forgiven, plus the effect of paying extra."),
    "federal-student-loans-payoff-planner": (None, "Compares standard, extended and income-driven repayment across "
                                             "your federal loans: payment, months to finish, total interest and any "
                                             "balance forgiven, plus the effect of paying extra."),
    # event budgets with extra promises
    "vacation-budget-planner": (None, "Plans trip costs by category with estimated vs actual, amounts paid, due dates "
                                "and the remaining budget."),
    "back-to-school-budget": (None, "Budgets supplies, clothes, tech and fees with estimated vs actual, amounts paid "
                              "and the remaining budget."),
    "birthday-party-budget": (None, "Plans party costs with estimated vs actual, amounts paid, due dates, a guest list "
                              "with RSVPs and the remaining budget."),
    "girls-trip-bachelorette-budget": ("Bachelorette & Group Trip Budget", None),
    "bachelor-party-budget": ("Bachelor Party Budget", None),
}

EXTRA_BUILDERS = {"federal-student-loans-payoff-planner": "student_loan_compare",
                  "canada-student-loans-payoff-planner": "student_loan_compare"}


T.update({
    "subscription-tracker": (None, "Lists every subscription with its renewal date and converts each to a monthly and "
                             "yearly cost, with a keep / cancel column."),
    "self-employed-tax-set-aside-canada": (None, "Tracks business income, GST/HST collected and expenses with a monthly "
                                           "P&L, a tax set-aside, and a quarterly sheet for income tax and both halves "
                                           "of CPP."),
    "income-tracker": (None, "Records every income deposit by source with totals by category and month."),
    "christmas-holiday-budget": (None, "Tracks gifts, food, decor and travel with estimated vs actual cost, amounts "
                                 "paid and the remaining holiday budget."),
    "baby-budget-planner": (None, "Plans one-time baby costs with estimated vs actual spending, amounts paid and the "
                            "remaining budget."),
    "moving-budget-planner": (None, "Tracks movers, deposits, setup fees and moving-day costs with estimated vs actual, "
                              "due dates and the remaining budget."),
    "home-renovation-budget": (None, "Tracks renovation costs line by line with estimated vs actual, deposits paid, due "
                               "dates and the remaining budget."),
    "grocery-budget-tracker": (None, "Logs grocery trips by store with totals by category and month."),
    "rental-property-tracker": (None, "Tracks rent and expenses with a monthly P&L, tax-ready expense categories, a tax "
                                "set-aside and a quarterly tax sheet."),
    "gig-driver-mileage-expense-tracker": (None, "Logs platform earnings, expenses and mileage across apps with a "
                                           "monthly P&L, mileage deduction and tax set-aside."),
    "us-tax-deduction-organizer": (None, "Collects deductible and credit-eligible expenses through the year with receipt "
                                   "links and totals by category."),
    "canada-tax-receipts-organizer": (None, "Collects medical, charitable, childcare, RRSP and other receipts per family "
                                      "member with totals by category."),
    "medical-bills-tracker": (None, "Logs each medical bill with amounts billed, paid and owed, and totals by category."),
    "utility-bills-tracker": (None, "Records each utility bill's usage and cost with totals by month and category."),
    "credit-card-rewards-tracker": (None, "Logs card spending and rewards by card with totals by category and month."),
    "grocery-receipt-split": ("Grocery & Shared Cost Splitter", "Splits shared grocery items between up to four people, "
                              "equally or by weight, and shows who owes whom."),
})


def _pay_logs():
    import json, os
    from archetypes.logs import OTHER
    here = os.path.dirname(os.path.abspath(__file__))
    for e in json.load(open(os.path.join(os.path.dirname(here), "catalog", "portfolio1000.json"), encoding="utf-8")):
        if e["slug"].endswith("-pay-log") and e["slug"] != "babysitter-payment-log":
            oth = OTHER.get(str((e.get("params") or {}).get("occupation") or ""), "other pay").lower()
            T.setdefault(e["slug"], (None, f"Logs each shift or pay period with hours, rate, overtime and {oth}, works "
                                           "out the expected gross pay and flags any difference from the pay stub."))


CALC_WORDS = ("compares", "converts", "calculates", "matches", "highest", "per meal", "month-over-month",
              "per-person", "per child", "checklist", "headcount", "splitter", "quotes", "gross-to-net",
              "same month last year", "standard vs", "cost per", "net value", "price comparison")


def _auto(entries):
    """Generic trackers and event budgets whose summaries claim a calculation the shared builder lacks:
    describe the file from its own columns / line items instead."""
    for e in entries:
        s, a, p = e["slug"], e["archetype"], e.get("params") or {}
        if s in T or p.get("builder"):
            continue
        low = e["summary"].lower()
        if not any(w in low for w in CALC_WORDS):
            continue
        if a == "tracker":
            cols = [c for c in (p.get("columns") or []) if c.lower() not in ("notes", "note")][:5]
            if cols:
                T[s] = (None, "Logs " + ", ".join(c.lower() for c in cols[:-1]) + f" and {cols[-1].lower()} for each "
                              "entry, with totals by category and month.")
        elif a == "event_budget" and "wedding-budget-planner" != s:
            items = [str(x) for x in (p.get("line_items") or [])][:3]
            if items:
                T[s] = (None, "Tracks " + ", ".join(x.lower() for x in items) + " and more, with estimated vs actual "
                              "cost, amounts paid, due dates and the remaining budget.")


_loaded = False


def text_fixes():
    global _loaded
    import json, os
    if not _loaded:
        here = os.path.dirname(os.path.abspath(__file__))
        entries = json.load(open(os.path.join(os.path.dirname(here), "catalog", "portfolio1000.json"), encoding="utf-8"))
        _pay_logs()
        _bundles(entries)
        _auto(entries)
        _loaded = True
    out = {}
    for slug, (name, summary) in T.items():
        d = {}
        if name:
            d["name"] = name
        if summary:
            d["summary"] = summary
        out[slug] = d
    return out

NW = "Records each asset and debt month by month{x}, with net worth, change over time and an allocation chart."
T.update({
    "etsy-seller-profit-tracker": (None, "Logs every Etsy order with fees and sales tax, expenses by category, a monthly "
                                   "P&L with profit margin, and a quarterly tax set-aside."),
    "couples-net-worth": ("Couples Net Worth Tracker", NW.format(x=" for a couple's combined accounts")),
    "retiree-net-worth": (None, NW.format(x=" with retirement-account and income-asset rows")),
    "business-owner-net-worth": (None, NW.format(x=" with personal and business asset rows")),
    "farm-net-worth": (None, NW.format(x=" with farm asset classes (land, equipment, livestock, inventory)")),
    "landlord-net-worth": (None, NW.format(x=" with a row per rental property and its mortgage")),
    "debt-to-wealth-tracker": (None, NW.format(x="") + " Watch it cross from negative to positive."),
    "fi-net-worth-tracker": (None, NW.format(x=" grouped by account type")),
})


def _bundles(entries):
    idx = {e["slug"]: e["name"] for e in entries}
    for e in entries:
        b = (e.get("params") or {}).get("bundle_of")
        if not b:
            continue
        names = [idx.get(s, s) for s in b]
        lead = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
        T.setdefault(e["slug"], (None, f"{len(names)} templates in one download ({lead}), plus a planner workbook with "
                                       "a contents page, a 12-month cash-flow plan, yearly goals and a money calendar."))
