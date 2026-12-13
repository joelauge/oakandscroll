#!/usr/bin/env python3
"""Worked-example tests: the top 20 templates (by catalog rank) plus every purpose-built template
(builder_cases.py: paycheck/tax family, RRSP vs TFSA, affordability, lease vs buy, consolidation, retirement
projection, realtor commission, RESP/CESG, FHSA, Coast FIRE, rebalancing, US mortgage + PMI, RRSP deduction,
student loans, commission plans, EI/QPIP, and the budget methods: paycheck bills, couples split, irregular income,
priorities + safety net, dual currency, parental leave, goal status).

Each case opens the shipped .xlsx, clears the sample data, types a small set of known inputs,
recalculates the copy headless in LibreOffice and compares named output cells with answers
worked out independently below (plain arithmetic, a closed-form formula or a month-by-month
loop written here, never read back from the workbook).

    python engine/tests/worked_examples.py            # run all, write engine/tests/results.json
    python engine/tests/worked_examples.py --slug fire-calculator

Exit code 1 if any check fails. The shipped files are never modified.
"""
import datetime as dt
import json
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(HERE)
ROOT = os.path.dirname(ENGINE)
sys.path.insert(0, ENGINE)
sys.path.insert(0, HERE)

import openpyxl  # noqa: E402

import verify  # noqa: E402

TDIR = os.path.join(ROOT, "templates")
D = dt.datetime


# ---------------------------------------------------------------- helpers
def clear(ws, rows, cols):
    """Empty input cells in a block, leaving formula cells alone."""
    for r in rows:
        for c in cols:
            cell = ws[f"{c}{r}"]
            if not (isinstance(cell.value, str) and cell.value.startswith("=")):
                cell.value = None


def put(ws, ref, value):
    ws[ref] = value


def cols(a, b):
    from openpyxl.utils import column_index_from_string as ci, get_column_letter as gl
    return [gl(i) for i in range(ci(a), ci(b) + 1)]


def chk(label, ref, expected, tol=0.005, kind="money"):
    return {"label": label, "ref": ref, "expected": expected, "tol": tol, "kind": kind}


def cents(x):
    return round(x + 1e-9, 2)


# ---------------------------------------------------------------- independent reference calculations
def loan_schedule(balance, apr, payment):
    """Month-by-month payoff with interest charged at APR/12 and rounded to the cent each month."""
    months, interest = 0, 0.0
    while balance > 0 and months < 1000:
        i = cents(balance * apr / 12)
        pay = min(payment, balance + i)
        balance = cents(balance + i - pay)
        interest += i
        months += 1
    return months, cents(interest)


def nper(rate, pmt, pv):
    """Closed-form number of payments (same as Excel NPER) for a level payment."""
    return -math.log(1 - rate * pv / pmt) / math.log(1 + rate)


def debt_plan(debts, budget, order):
    """Snowball/avalanche reference: each month every debt accrues interest (rounded to the cent),
    gets its minimum, and every dollar left in the budget goes to the first unpaid debt in `order`."""
    bal = {d["name"]: d["balance"] for d in debts}
    mins = {d["name"]: d["min"] for d in debts}
    rate = {d["name"]: d["apr"] / 12 for d in debts}
    paid_total, month, payoff = 0.0, 0, {}
    start = sum(bal.values())
    while any(b > 0 for b in bal.values()) and month < 600:
        month += 1
        owed = {n: (cents(b * (1 + rate[n])) if b > 0 else 0) for n, b in bal.items()}
        pay = {n: min(mins[n], owed[n]) for n in bal}
        left = budget - sum(pay.values())
        for n in order:
            extra = min(left, owed[n] - pay[n])
            if extra > 0:
                pay[n] += extra
                left -= extra
        for n in bal:
            if bal[n] > 0:
                bal[n] = cents(owed[n] - pay[n])
                paid_total += pay[n]
                if bal[n] <= 0 and n not in payoff:
                    payoff[n] = month
    return month, cents(paid_total - start), payoff


# ---------------------------------------------------------------- budget family (8 templates share this layout)
BUDGET_TX = [  # date, description, category, type, amount
    (D(2027, 1, 2), "Pay", None, "Income", 4000.00),
    (D(2027, 1, 3), "Rent", "Rent", "Expense", 2000.00),
    (D(2027, 1, 10), "Grocer", "Groceries", "Expense", 123.45),
    (D(2027, 1, 16), "Side work", None, "Income", 1000.00),
    (D(2027, 1, 20), "Grocer", "Groceries", "Expense", 76.55),
    (D(2027, 1, 21), "Diner", "Dining Out", "Expense", 60.00),
    (D(2027, 2, 5), "Grocer", "Groceries", "Expense", 50.00),
]
BUDGET_PLAN = [("Rent", 2000.0), ("Groceries", 800.0), ("Dining Out", 400.0), ("Savings", 1800.0)]


def budget_case(slug, method, period):
    groups = {"zero": ["Fixed", "Variable", "Variable", "Savings"],
              "classic": ["Fixed", "Variable", "Variable", "Savings"],
              "503020": ["Needs", "Needs", "Wants", "Savings & Debt"],
              "envelope": ["Bills (digital)", "Cash envelope", "Cash envelope", "Savings"]}[method]

    def setup(wb):
        s = wb["Setup"]
        put(s, "C7", D(2027, 1, 1))
        clear(s, range(13, 19), "BCD")
        put(s, "B13", "Pay"); put(s, "C13", 4000)
        put(s, "B14", "Side work"); put(s, "C14", 1000)
        clear(s, range(23, 53), "BCDE")
        for i, ((name, amt), g) in enumerate(zip(BUDGET_PLAN, groups)):
            put(s, f"B{23 + i}", name); put(s, f"C{23 + i}", g); put(s, f"D{23 + i}", amt)
        t = wb["Transactions"]
        clear(t, range(7, 507), "BCDEFGH")
        for i, (d, desc, cat, typ, amt) in enumerate(BUDGET_TX):
            r = 7 + i
            put(t, f"B{r}", d); put(t, f"C{r}", desc); put(t, f"D{r}", cat)
            put(t, f"E{r}", "Checking"); put(t, f"F{r}", typ); put(t, f"G{r}", amt)

    start = D(2027, 1, 1)
    end = {"monthly": D(2027, 1, 31), "biweekly": D(2027, 1, 14), "weekly": D(2027, 1, 7),
           "annual": D(2027, 12, 31)}[period]
    inc = sum(a for d, _, _, t, a in BUDGET_TX if t == "Income" and start <= d <= end)
    spent = sum(a for d, _, _, t, a in BUDGET_TX if t == "Expense" and start <= d <= end)
    groc = sum(a for d, _, c, t, a in BUDGET_TX if c == "Groceries" and start <= d <= end)
    planned = sum(a for _, a in BUDGET_PLAN)
    checks = [
        chk("Total planned", "Dashboard!D7", planned),
        chk("Income received in the period", "Dashboard!B7", inc),
        chk("Spent in the period", "Dashboard!F7", cents(spent)),
        chk("Left in plan", "Dashboard!I7", cents(planned - spent)),
        chk("Groceries, actual in the period", "Dashboard!E32", cents(groc)),
    ]
    if method == "zero":
        checks.append(chk("Left to assign (income 5,000 minus 5,000 assigned)", "Setup!H9", 0.0))
        checks.append(chk("Status line", "Setup!G10", "Every dollar has a job", kind="text"))
    elif method == "503020":
        checks += [chk("Needs target, 50% of 5,000", "Setup!I8", 2500.0),
                   chk("Wants target, 30% of 5,000", "Setup!I9", 1500.0),
                   chk("Savings & debt target, 20% of 5,000", "Setup!I10", 1000.0),
                   chk("Needs planned (rent + groceries)", "Setup!J8", 2800.0),
                   chk("Wants planned (dining out)", "Setup!J9", 400.0)]
    elif method == "envelope":
        checks += [chk("Cash to withdraw (two cash envelopes)", "Setup!H7", 1200.0),
                   chk("Number of cash envelopes", "Setup!H8", 2, kind="number"),
                   chk("Unallocated income", "Setup!H9", 0.0)]
    else:
        checks.append(chk("Planned surplus (5,000 income minus 5,000 planned)", "Setup!H9", 0.0))
    if period in ("biweekly", "weekly"):
        days = 14 if period == "biweekly" else 7
        p2s, p2e = start + dt.timedelta(days=days), start + dt.timedelta(days=2 * days - 1)
        checks += [chk("Period 1 income", "Periods!E7", inc),
                   chk("Period 1 spent", "Periods!F7", cents(spent)),
                   chk("Period 2 spent", "Periods!F8",
                       cents(sum(a for d, _, _, t, a in BUDGET_TX if t == "Expense" and p2s <= d <= p2e)))]
    else:
        checks += [chk("Year view: groceries in January", "Year View!C8", 200.0),
                   chk("Year view: groceries in February", "Year View!D8", 50.0)]
    label = {"zero": "zero-based", "classic": "classic", "503020": "50/30/20", "envelope": "envelope"}[method]
    return {"slug": slug, "setup": setup, "checks": checks,
            "scenario": f"{period.capitalize()} {label} budget starting 1 Jan 2027: income 4,000 + 1,000; plan rent 2,000, "
                        "groceries 800, dining 400, savings 1,800; seven transactions in January and February."}


# ---------------------------------------------------------------- cases
def debt_case(strategy):
    debts = [{"name": "Furniture plan", "balance": 1500, "apr": 0.099, "min": 50},
             {"name": "Credit card", "balance": 7000, "apr": 0.2299, "min": 175},
             {"name": "Line of credit", "balance": 4000, "apr": 0.085, "min": 100}]
    order = (sorted(debts, key=lambda d: d["balance"]) if strategy == "Snowball"
             else sorted(debts, key=lambda d: -d["apr"]))
    months, interest, _ = debt_plan(debts, 600, [d["name"] for d in order])

    def setup(wb):
        s = wb["Debts"]
        put(s, "C7", strategy); put(s, "C8", 275); put(s, "C9", D(2027, 1, 1))
        clear(s, range(14, 22), "BCDE")
        for i, d in enumerate(debts):
            r = 14 + i
            put(s, f"B{r}", d["name"]); put(s, f"C{r}", d["balance"]); put(s, f"D{r}", d["apr"]); put(s, f"E{r}", d["min"])

    return {"slug": "debt-snowball-avalanche-planner", "setup": setup,
            "scenario": f"{strategy}: furniture 1,500 at 9.90%, card 7,000 at 22.99%, line of credit 4,000 at 8.50%; "
                        "minimums 325 plus 275 extra = 600 a month (the journal example).",
            "checks": [chk("Total debt today", "Dashboard!B7", 12500.0),
                       chk("Monthly budget (minimums + extra)", "Dashboard!D7", 600.0),
                       chk("Months to debt-free", "Dashboard!F7", months, kind="number"),
                       chk("Total interest (cents rounded monthly)", "Dashboard!J7", interest, tol=0.011)]}


def savings_case(slug):
    def setup(wb):
        g = wb["Goals"]
        put(g, "C6", D(2027, 1, 15))  # pin "today" so the months-left figure is fixed
        clear(g, range(9, 21), "BCDEF")
        put(g, "B9", "Car repairs"); put(g, "C9", 2000); put(g, "D9", 500); put(g, "E9", D(2027, 12, 1)); put(g, "F9", 150)
        put(g, "B10", "Annual fees"); put(g, "C10", 600); put(g, "D10", 600); put(g, "E10", D(2027, 6, 1)); put(g, "F10", 0)
        c = wb["Contributions"]
        clear(c, range(7, 307), "BCDE")
        put(c, "B7", D(2027, 1, 5)); put(c, "C7", "Car repairs"); put(c, "D7", 100)
        put(c, "B8", D(2027, 1, 20)); put(c, "C8", "Car repairs"); put(c, "D8", 150)

    months_left = (2027 - 2027) * 12 + 12 - 1
    return {"slug": slug, "setup": setup,
            "scenario": "Car repairs: target 2,000, 500 already saved, due Dec 2027, 150 a month planned, deposits of 100 and 150. "
                        "Annual fees: 600 of 600 saved. Today pinned to 15 Jan 2027.",
            "checks": [chk("Car repairs, deposits logged", "Goals!G9", 250.0),
                       chk("Car repairs, saved", "Goals!H9", 750.0),
                       chk("Car repairs, progress", "Goals!I9", 750 / 2000, tol=0.0001, kind="pct"),
                       chk("Car repairs, months left", "Goals!J9", months_left, kind="number"),
                       chk("Car repairs, needed per month", "Goals!K9", 1250 / months_left, tol=0.005),
                       chk("Car repairs, status", "Goals!M9", "On track", kind="text"),
                       chk("Annual fees, status", "Goals!M10", "Funded", kind="text"),
                       chk("Saved so far, all goals", "Dashboard!B7", 1350.0),
                       chk("Overall progress", "Dashboard!F7", 1350 / 2600, tol=0.0001, kind="pct"),
                       chk("Goals funded", "Dashboard!H7", "1 of 2", kind="text")]}


def expense_case():
    def setup(wb):
        lst = wb["Lists"]
        c1, c2 = lst["B9"].value, lst["B11"].value
        log = wb["Log"]
        clear(log, range(7, 407), "BCDEFG")
        rows = [(D(2027, 1, 5), "Shop A", c1, 100.00), (D(2027, 1, 20), "Shop B", c1, 50.50), (D(2027, 2, 3), "Shop C", c2, 30.25)]
        for i, (d, p, c, a) in enumerate(rows):
            r = 7 + i
            put(log, f"B{r}", d); put(log, f"C{r}", p); put(log, f"D{r}", c); put(log, f"E{r}", a); put(log, f"F{r}", "Checking")
        put(wb["Summary"], "I7", D(2027, 1, 1))

    return {"slug": "expense-tracker", "setup": setup,
            "scenario": "Three entries: 100.00 and 50.50 in January (first category), 30.25 in February (third category).",
            "checks": [chk("Entries", "Summary!B7", 3, kind="number"),
                       chk("Total amount", "Summary!D7", 180.75),
                       chk("Average entry", "Summary!F7", 60.25),
                       chk("First category, all time", "Summary!D27", 150.50),
                       chk("First category, January", "Summary!G27", 150.50),
                       chk("January total", "Summary!K27", 150.50),
                       chk("February total", "Summary!K28", 30.25)]}


def subscription_case():
    subs = [("Music", "Monthly", 10.0, 1.0), ("Storage", "Annually", 120.0, 1 / 12), ("Paper", "Weekly", 6.0, 52 / 12),
            ("Box", "Quarterly", 30.0, 1 / 3)]
    monthly = sum(c * f for _, _, c, f in subs)

    def setup(wb):
        log = wb["Log"]
        clear(log, range(7, 407), "BCDEFGH")
        for i, (n, cyc, cost, _) in enumerate(subs):
            r = 7 + i
            put(log, f"B{r}", n); put(log, f"D{r}", cost); put(log, f"E{r}", cyc); put(log, f"H{r}", "Keep")

    return {"slug": "subscription-tracker", "setup": setup,
            "scenario": "Four subscriptions: 10 monthly, 120 a year, 6 a week, 30 a quarter.",
            "checks": [chk("Weekly 6.00 as a monthly cost (x 52 / 12)", "Log!I9", 6 * 52 / 12),
                       chk("Annual 120 as a monthly cost", "Log!I8", 10.0),
                       chk("Total monthly cost", "Summary!D7", monthly),
                       chk("Per year", "Summary!F7", monthly * 12)]}


def net_worth_case():
    rows = [("Chequing", "Asset", "Cash", 10000, 11000), ("Brokerage", "Asset", "Investments", 50000, 52000),
            ("Mortgage", "Liability", "Mortgage", 200000, 199000)]

    def setup(wb):
        b = wb["Balances"]
        put(b, "C6", D(2027, 1, 1))
        clear(b, range(9, 39), cols("B", "P"))
        for i, (n, t, c, jan, feb) in enumerate(rows):
            r = 9 + i
            put(b, f"B{r}", n); put(b, f"C{r}", t); put(b, f"D{r}", c); put(b, f"E{r}", jan); put(b, f"F{r}", feb)

    return {"slug": "net-worth-tracker", "setup": setup,
            "scenario": "January: cash 10,000, investments 50,000, mortgage 200,000. February: 11,000, 52,000, 199,000.",
            "checks": [chk("Total assets, January", "Balances!E39", 60000.0),
                       chk("Net worth, January", "Balances!E41", -140000.0),
                       chk("Change vs last month, February", "Balances!F42", 4000.0),
                       chk("Latest month with data", "Dashboard!C9", 2, kind="number"),
                       chk("Net worth, latest", "Dashboard!B7", -136000.0),
                       chk("Change this year", "Dashboard!I7", 4000.0)]}


def bill_calendar_case():
    def setup(wb):
        b = wb["Bills"]
        clear(b, range(7, 47), cols("B", "S"))
        for i, (n, day, amt) in enumerate([("Rent", 1, 1500), ("Phone", 15, 80), ("Insurance", 15, 120)]):
            r = 7 + i
            put(b, f"B{r}", n); put(b, f"C{r}", "Housing"); put(b, f"D{r}", day); put(b, f"E{r}", amt); put(b, f"F{r}", "No")
        c = wb["Calendar"]
        put(c, "J6", D(2027, 1, 1)); put(c, "J7", 5000)

    return {"slug": "bill-calendar-tracker", "setup": setup,
            "scenario": "January 2027 (starts on a Friday), income 5,000; rent 1,500 due on the 1st, phone 80 and insurance 120 due on the 15th.",
            "checks": [chk("Friday 1 Jan: bills due", "Calendar!G10", 1500.0),
                       chk("Friday 15 Jan: bills due (phone + insurance)", "Calendar!G14", 200.0),
                       chk("Bills this month", "Calendar!I10", 1700.0),
                       chk("Left after bills", "Calendar!I13", 3300.0)]}


def loan_case(slug="credit-card-payoff-calculator"):
    reg_m, reg_i = loan_schedule(1000, 0.12, 100)
    ext_m, ext_i = loan_schedule(1000, 0.12, 150)

    def setup(wb):
        s = wb["Loan"]
        put(s, "C8", 1000); put(s, "C9", 0.12); put(s, "C10", 100); put(s, "C11", 50); put(s, "C12", D(2027, 1, 1))

    return {"slug": slug, "setup": setup,
            "scenario": f"Balance 1,000 at 12% APR, 100 a month, plus 50 extra. Closed form: NPER = {nper(0.01, 100, 1000):.2f} "
                        f"and {nper(0.01, 150, 1000):.2f} payments.",
            "checks": [chk("Months to pay off, regular", "Dashboard!C7", math.ceil(nper(0.01, 100, 1000)), kind="number"),
                       chk("Months to pay off, with extra", "Dashboard!D7", math.ceil(nper(0.01, 150, 1000)), kind="number"),
                       chk("Total interest, regular", "Dashboard!C9", reg_i, tol=0.011),
                       chk("Total interest, with extra", "Dashboard!D9", ext_i, tol=0.011),
                       chk("Interest saved", "Dashboard!B13", cents(reg_i - ext_i), tol=0.011),
                       chk("First month's interest (1% of 1,000)", "Schedule!E8", 10.0)]}


def fire_case():
    years = math.log((1_000_000 * 0.05 + 20000) / (100000 * 0.05 + 20000)) / math.log(1.05)

    def setup(wb):
        s = wb["Calculator"]
        for ref, v in {"C7": 30, "C8": 40000, "C9": 0.04, "C10": 100000, "C11": 20000, "C12": 0.05, "C13": 65}.items():
            put(s, ref, v)

    return {"slug": "fire-calculator", "setup": setup,
            "scenario": "Age 30, spending 40,000 a year, 4% withdrawal rate, 100,000 invested, 20,000 added a year, 5% real return.",
            "checks": [chk("FIRE number (40,000 / 4%)", "Calculator!F7", 1_000_000.0),
                       chk("Years to financial independence", "Calculator!F8", years, tol=0.01, kind="number"),
                       chk("Age at FI", "Calculator!F9", 30 + years, tol=0.01, kind="number"),
                       chk("Coast FIRE number today (1,000,000 / 1.05^35)", "Calculator!F12", 1_000_000 / 1.05 ** 35, tol=0.01),
                       chk("Progress to FIRE number", "Calculator!F14", 0.10, tol=0.0001, kind="pct"),
                       chk("Portfolio after year 1", "Projection!D8", 125000.0),
                       chk("Portfolio after year 2", "Projection!D9", 151250.0)]}


def wedding_case():
    def setup(wb):
        b = wb["Budget"]
        put(b, "C6", 30000); put(b, "C8", 100)
        clear(b, range(11, 71), ["B", "C", "D", "E", "F", "G", "I", "J", "K"])
        lines = [("Venue", 10000, None, 2000, "Deposit paid"), ("Catering", 8000, 8500, 8500, "Paid in full"),
                 ("Photography", 3000, None, 0, "Booked")]
        for i, (n, est, act, paid, st) in enumerate(lines):
            r = 11 + i
            put(b, f"B{r}", n); put(b, f"C{r}", "Other"); put(b, f"E{r}", est); put(b, f"F{r}", act); put(b, f"G{r}", paid); put(b, f"J{r}", st)
        g = wb["Guest List"]
        clear(g, range(7, 207), cols("B", "H"))
        for i, (n, rsvp, size) in enumerate([("A", "Yes", 2), ("B", "No", 1), ("C", "Pending", 3), ("D", "Yes", 1)]):
            r = 7 + i
            put(g, f"B{r}", n); put(g, f"D{r}", rsvp); put(g, f"E{r}", size); put(g, f"F{r}", "Chicken")

    return {"slug": "wedding-budget-planner", "setup": setup,
            "scenario": "Budget 30,000 for 100 guests. Venue 10,000 estimated (2,000 paid); catering 8,000 estimated, 8,500 actual and paid; "
                        "photography 3,000 estimated. Four invitations totalling 7 people.",
            "checks": [chk("Expected total (actual where known, else estimate)", "Dashboard!D7", 21500.0),
                       chk("Paid so far", "Dashboard!F7", 10500.0),
                       chk("Left in budget", "Dashboard!H7", 8500.0),
                       chk("Still to pay", "Dashboard!B10", 11000.0),
                       chk("Cost per guest", "Dashboard!F10", 215.0),
                       chk("People invited", "Guest List!K7", 7, kind="number"),
                       chk("People attending", "Guest List!K8", 3, kind="number"),
                       chk("Awaiting reply", "Guest List!K10", 3, kind="number")]}


def planner_case():
    def setup(wb):
        s = wb["Cash Flow Plan"]
        put(s, "C6", 2027)
        clear(s, range(10, 13), cols("C", "N"))
        clear(s, range(16, 31), cols("C", "N"))
        for col in cols("C", "N"):
            put(s, f"{col}10", 5000); put(s, f"{col}16", 2000); put(s, f"{col}18", 800)
        put(s, "I25", 1500)  # travel in July
        g = wb["Goals"]
        put(g, "C7", 9000); put(g, "D7", 4500)

    return {"slug": "all-in-one-finance-planner", "setup": setup,
            "scenario": "Contents workbook of the bundle. Cash Flow Plan for 2027: take-home 5,000 a month; housing 2,000 and groceries 800 a month; "
                        "travel 1,500 in July.",
            "checks": [chk("January total out", "Cash Flow Plan!C31", 2800.0),
                       chk("January surplus", "Cash Flow Plan!C33", 2200.0),
                       chk("July surplus (with travel)", "Cash Flow Plan!I33", 700.0),
                       chk("Year surplus", "Cash Flow Plan!O33", 60000.0 - (12 * 2800 + 1500)),
                       chk("Running total, December", "Cash Flow Plan!N34", 60000.0 - (12 * 2800 + 1500)),
                       chk("Goal progress (4,500 of 9,000)", "Goals!F7", 0.5, tol=0.0001, kind="pct")]}


def ca_take_home_case():
    """Debt-Free Kit (Canada): the paycheque budget's take-home estimate after income tax, CPP and EI."""
    gross, rate = 72000, 0.26

    def setup(wb):
        s = wb["Setup"]
        put(s, "H16", gross); put(s, "H17", rate)

    per_cheque = cents(gross * (1 - rate) / 26)
    return {"slug": "biweekly-paycheque-budget-canada", "setup": setup,
            "scenario": "Canada edition: gross salary 72,000 a year, 26% estimated for income tax, CPP and EI, paid every "
                        "two weeks (26 paycheques). The primary paycheque line reads the estimate.",
            "checks": [chk("Estimated take-home per paycheque (72,000 x 74% / 26)", "Setup!H18", per_cheque),
                       chk("Paycheque (primary) uses the estimate", "Setup!C13", per_cheque)]}


def ca_kit_cases():
    """Canadian components of the Debt-Free Kit (Canada) built from the region param (the tracker is in hero_cases)."""
    from builder_cases import paycheck_plan
    return [budget_case("biweekly-paycheque-budget-canada", "classic", "biweekly"),
            paycheck_plan("biweekly-paycheque-budget-canada", "Paycheque Plan", "Paycheque"),
            ca_take_home_case(),
            savings_case("sinking-funds-tracker-canada"),
            loan_case("credit-card-payoff-calculator-canada")]


def all_cases():
    cases = [
        budget_case("biweekly-paycheck-budget", "classic", "biweekly"),
        budget_case("monthly-budget-spreadsheet", "classic", "monthly"),
        planner_case(),
        debt_case("Snowball"),
        debt_case("Avalanche"),
        savings_case("sinking-funds-tracker"),
        budget_case("zero-based-budget", "zero", "monthly"),
        budget_case("annual-budget-dashboard", "classic", "annual"),
        expense_case(),
        net_worth_case(),
        budget_case("50-30-20-budget", "503020", "monthly"),
        savings_case("savings-goals-tracker"),
        bill_calendar_case(),
        budget_case("weekly-budget-planner", "classic", "weekly"),
        savings_case("emergency-fund-tracker"),
        subscription_case(),
        loan_case(),
        fire_case(),
        wedding_case(),
        budget_case("cash-envelope-budget", "envelope", "biweekly"),
        budget_case("couples-budget", "classic", "monthly"),
    ]
    from builder_cases import all_builder_cases, wave2_cases, r3_cases
    from hero_cases import hero_cases
    cases += all_builder_cases() + wave2_cases() + r3_cases() + hero_cases() + ca_kit_cases()
    from archetype_cases import archetype_cases  # generic per-archetype cases for templates without a hand-written one
    cases += archetype_cases({c["slug"] for c in cases})
    for i, c in enumerate(cases):
        c["id"] = f"c{i + 1:02d}"
    return cases


# ---------------------------------------------------------------- runner
def _read(vals, ref):
    sheet, cell = ref.split("!")
    return vals[sheet][cell].value


def _compare(c, actual):
    exp = c["expected"]
    if c["kind"] == "text":
        return str("" if actual is None else actual).strip() == str(exp), actual
    if c["kind"] == "date":
        a = actual.date() if hasattr(actual, "date") else actual
        e = exp.date() if hasattr(exp, "date") else exp
        return a == e, actual
    if isinstance(actual, (int, float)) and not isinstance(actual, bool):
        return abs(actual - exp) <= c["tol"], actual
    return False, actual


def run(only=None):
    cases = [c for c in all_cases() if not only or c["slug"] in only]
    tmp = tempfile.mkdtemp(prefix="oas_tests_")
    srcs = []
    for c in cases:
        wb = openpyxl.load_workbook(os.path.join(TDIR, c["slug"] + ".xlsx"))
        c["setup"](wb)
        p = os.path.join(tmp, f'{c["id"]}.xlsx')
        wb.save(p)
        srcs.append(p)
    out = os.path.join(tmp, "out")
    if not verify.lo_convert(srcs, out, profile=verify.PROFILE + "_tests"):
        raise SystemExit("LibreOffice not found")
    results, failed = [], 0
    for c in cases:
        p = os.path.join(out, f'{c["id"]}.xlsx')
        vals = openpyxl.load_workbook(p, data_only=True) if os.path.exists(p) else None
        rows = []
        for k in c["checks"]:
            actual = _read(vals, k["ref"]) if vals else None
            ok, actual = _compare(k, actual)
            failed += 0 if ok else 1
            rows.append({"label": k["label"], "ref": k["ref"], "expected": k["expected"], "actual": actual,
                         "kind": k["kind"], "pass": ok})
        results.append({"id": c["id"], "slug": c["slug"], "scenario": c["scenario"], "checks": rows,
                        "pass": all(r["pass"] for r in rows)})
    shutil.rmtree(tmp, ignore_errors=True)
    soffice_ver = ""
    try:
        import subprocess
        soffice_ver = subprocess.run([verify.soffice(), "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:  # noqa: BLE001
        pass
    report = {"run_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "engine": "LibreOffice headless recalculation", "libreoffice": soffice_ver,
              "templates": len({c["slug"] for c in cases}), "cases": len(cases),
              "checks": sum(len(c["checks"]) for c in results), "failed": failed, "results": results}
    return report


def main(argv):
    only = None
    if argv[:1] == ["--slug"]:
        only = set(argv[1:])
    rep = run(only)
    for r in rep["results"]:
        print(("PASS " if r["pass"] else "FAIL ") + r["slug"])
        for k in r["checks"]:
            if not k["pass"]:
                print(f'     {k["label"]}: expected {k["expected"]!r}, got {k["actual"]!r} ({k["ref"]})')
    print(f'{rep["cases"]} cases, {rep["checks"]} checks, {rep["failed"]} failed')
    if not only:
        with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1, default=str)
    return 1 if rep["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
