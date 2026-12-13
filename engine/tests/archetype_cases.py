"""Worked-example cases for every catalog template that has no hand-written case yet, one generator per archetype.

Each generator opens the template's own layout (its sheet names, its category names and groups), types a small
set of known inputs, and states the expected outputs from plain arithmetic done here. Nothing expected is read
back from the workbook's formulas; only labels and list values (category names, groups, period length setting)
are read from the file, because those are inputs the buyer would type or pick.

A template gets a case only when its layout matches what the generator knows; anything else is left without a
case and stays held back from release.
"""
import datetime as dt
import json
import os

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TDIR = os.path.join(ROOT, "templates")
D = dt.datetime


def put(ws, ref, value):
    ws[ref].value = value


def clear(ws, rows, cols_):
    for r in rows:
        for c in cols_:
            cell = ws[f"{c}{r}"]
            if not (isinstance(cell.value, str) and cell.value.startswith("=")):
                cell.value = None


def chk(label, ref, expected, tol=0.006, kind="money"):
    return {"label": label, "ref": ref, "expected": expected, "tol": tol, "kind": kind}


def portfolio():
    return {i["slug"]: i for i in json.load(open(os.path.join(ROOT, "catalog", "portfolio1000.json")))}


# ---------------------------------------------------------------- budget (shared Setup / Transactions / Dashboard layout)
# Period lengths, in days from the period start (1 Jan 2027). Semester and annual both reach past 20 Feb.
PERIOD_DAYS = {"weekly": 7, "biweekly": 14, "semi_monthly": 15, "monthly": 31, "semester": None, "annual": 365}


def budget_generic(slug, spec):
    path = os.path.join(TDIR, slug + ".xlsx")
    wb = openpyxl.load_workbook(path)
    need = {"Setup", "Transactions", "Dashboard"}
    if not need <= set(wb.sheetnames):
        return None
    s, tx, dash = wb["Setup"], wb["Transactions"], wb["Dashboard"]
    if (str(s["B22"].value).upper(), str(tx["B6"].value).upper(), str(dash["B6"].value).upper()) != ("CATEGORY", "DATE", "INCOME RECEIVED"):
        return None
    if not (isinstance(dash["B31"].value, str) and "Setup'!$B$23" in dash["B31"].value):
        return None
    cats = [(s[f"B{r}"].value, s[f"C{r}"].value) for r in range(23, 27)]
    if any(not n for n, _ in cats):
        return None
    period = spec["params"]["period"]
    days = PERIOD_DAYS.get(period, "?")
    if days == "?":
        return None
    plan = [1500.0, 600.0, 250.0, 400.0]
    income = [("Pay", 3000.0), ("Side work", 500.0)]
    # (date, category index or None for income, type, amount)
    rows = [(D(2027, 1, 2), None, "Income", 3000.00),
            (D(2027, 1, 3), 0, "Expense", 1500.00),
            (D(2027, 1, 4), 1, "Expense", 82.45),
            (D(2027, 1, 6), 1, "Expense", 41.10),
            (D(2027, 1, 6), 2, "Expense", 19.99),
            (D(2027, 2, 20), 1, "Expense", 64.30)]
    end = D(2027, 1, 1) + dt.timedelta(days=(days or 120) - 1)

    def setup(w):
        st = w["Setup"]
        put(st, "C7", D(2027, 1, 1))
        clear(st, range(13, 19), "BC")
        for i, (n, a) in enumerate(income):
            put(st, f"B{13 + i}", n); put(st, f"C{13 + i}", a)
        clear(st, range(27, 53), "BCD")
        for i, a in enumerate(plan):
            put(st, f"D{23 + i}", a)
        t = w["Transactions"]
        clear(t, range(7, 507), "BCDEFGH")
        for i, (d, ci, typ, amt) in enumerate(rows):
            r = 7 + i
            put(t, f"B{r}", d); put(t, f"C{r}", "Test entry")
            put(t, f"D{r}", cats[ci][0] if ci is not None else None)
            put(t, f"E{r}", "Checking"); put(t, f"F{r}", typ); put(t, f"G{r}", amt)

    inside = [r for r in rows if D(2027, 1, 1) <= r[0] <= end]
    inc = sum(a for _, ci, ty, a in inside if ty == "Income")
    spent = sum(a for _, ci, ty, a in inside if ty == "Expense")
    cat1 = sum(a for _, ci, ty, a in inside if ci == 1)
    planned = sum(plan)
    checks = [chk("Total planned (1,500 + 600 + 250 + 400)", "Dashboard!D7", planned),
              chk("Income received in the period", "Dashboard!B7", inc),
              chk("Spent in the period", "Dashboard!F7", round(spent, 2)),
              chk("Left in plan", "Dashboard!I7", round(planned - spent, 2)),
              chk(f"{cats[1][0]}, actual in the period", "Dashboard!E32", round(cat1, 2)),
              chk(f"{cats[0][0]}, actual in the period", "Dashboard!E31", 1500.0)]
    lab = {str(s[f"G{r}"].value or "").strip(): f"Setup!H{r}" for r in (7, 8, 9)}
    if "Expected income" in lab:
        checks.append(chk("Expected income (3,000 + 500)", lab["Expected income"], 3500.0))
    for k in ("Planned spending & saving", "Assigned to categories"):
        if k in lab:
            checks.append(chk(k, lab[k], planned))
    for k in ("Planned surplus", "Left to assign"):
        if k in lab:
            checks.append(chk(f"{k} (3,500 income minus {planned:,.0f})", lab[k], 3500.0 - planned))
    return {"slug": slug, "setup": setup, "checks": checks,
            "scenario": (f"{period.replace('_', '-').capitalize()} period from 1 Jan 2027: expected income 3,000 + 500; "
                         f"plan 1,500 / 600 / 250 / 400 on the first four categories ({', '.join(n for n, _ in cats)}); "
                         "pay of 3,000 on 2 Jan, five expenses in the first week and one on 20 Feb.")}


def _row(ws, row, c0, c1):
    return [ws.cell(row, c).value for c in range(c0, c1)]


# ---------------------------------------------------------------- savings goals (Goals / Contributions / Dashboard)
SAVINGS_HDR = ["GOAL", "TARGET", "STARTING BALANCE", "TARGET DATE", "PLANNED / MONTH", "CONTRIBUTED", "SAVED", "PROGRESS",
               "MONTHS LEFT", "NEEDED / MONTH", "STILL TO SAVE", "STATUS"]


def savings_generic(slug, spec):
    wb = openpyxl.load_workbook(os.path.join(TDIR, slug + ".xlsx"))
    if not {"Goals", "Contributions", "Dashboard"} <= set(wb.sheetnames) or _row(wb["Goals"], 8, 2, 14) != SAVINGS_HDR:
        return None

    def setup(w):
        g = w["Goals"]
        put(g, "C6", D(2027, 1, 15))
        clear(g, range(9, 21), "BCDEF")
        put(g, "B9", "Goal A"); put(g, "C9", 2000); put(g, "D9", 500); put(g, "E9", D(2027, 12, 1)); put(g, "F9", 150)
        put(g, "B10", "Goal B"); put(g, "C10", 600); put(g, "D10", 600); put(g, "E10", D(2027, 6, 1)); put(g, "F10", 0)
        c = w["Contributions"]
        clear(c, range(7, 307), "BCDE")
        put(c, "B7", D(2027, 1, 5)); put(c, "C7", "Goal A"); put(c, "D7", 100)
        put(c, "B8", D(2027, 1, 20)); put(c, "C8", "Goal A"); put(c, "D8", 150)

    months_left = 11  # 15 Jan 2027 to 1 Dec 2027, whole months
    return {"slug": slug, "setup": setup,
            "scenario": "Goal A: target 2,000, 500 already saved, due Dec 2027, 150 a month planned, deposits of 100 and 150. "
                        "Goal B: 600 of 600 saved. Today pinned to 15 Jan 2027.",
            "checks": [chk("Goal A, deposits logged", "Goals!G9", 250.0),
                       chk("Goal A, saved (500 + 250)", "Goals!H9", 750.0),
                       chk("Goal A, progress (750 of 2,000)", "Goals!I9", 0.375, tol=0.0001, kind="pct"),
                       chk("Goal A, months left", "Goals!J9", months_left, kind="number"),
                       chk("Goal A, needed per month (1,250 / 11)", "Goals!K9", 1250 / months_left),
                       chk("Goal A, still to save", "Goals!L9", 1250.0),
                       chk("Goal B, status", "Goals!M10", "Funded", kind="text"),
                       chk("Saved so far, all goals", "Dashboard!B7", 1350.0),
                       chk("Overall progress (1,350 of 2,600)", "Dashboard!F7", 1350 / 2600, tol=0.0001, kind="pct")]}


# ---------------------------------------------------------------- event budgets (Budget / Dashboard)
EVENT_HDR = ["ITEM", "CATEGORY", "VENDOR", "ESTIMATED", "ACTUAL", "PAID", "BALANCE DUE", "DUE DATE", "STATUS", "NOTES"]


def event_generic(slug, spec):
    wb = openpyxl.load_workbook(os.path.join(TDIR, slug + ".xlsx"))
    if not {"Budget", "Dashboard"} <= set(wb.sheetnames) or _row(wb["Budget"], 10, 2, 12) != EVENT_HDR:
        return None
    b = wb["Budget"]
    cat = b["C11"].value or b["C12"].value
    status = [b[f"J{r}"].value for r in range(11, 71) if b[f"J{r}"].value]
    if not cat:
        return None

    def setup(w):
        bb = w["Budget"]
        put(bb, "C6", 30000)
        clear(bb, range(11, 71), ["B", "C", "D", "E", "F", "G", "I", "J", "K"])
        lines = [("Item A", 10000, None, 2000), ("Item B", 8000, 8500, 8500), ("Item C", 3000, None, 0)]
        for i, (n, est, act, paid) in enumerate(lines):
            r = 11 + i
            put(bb, f"B{r}", n); put(bb, f"C{r}", cat); put(bb, f"E{r}", est); put(bb, f"F{r}", act); put(bb, f"G{r}", paid)
            if status:
                put(bb, f"J{r}", status[0])

    return {"slug": slug, "setup": setup,
            "scenario": "Budget 30,000. Item A 10,000 estimated with 2,000 paid; item B 8,000 estimated, 8,500 actual and paid; "
                        "item C 3,000 estimated.",
            "checks": [chk("Balance due on item A (10,000 - 2,000)", "Budget!H11", 8000.0),
                       chk("Balance due on item B (8,500 - 8,500)", "Budget!H12", 0.0),
                       chk("Expected total (actual where known, else estimate)", "Dashboard!D7", 21500.0),
                       chk("Paid so far", "Dashboard!F7", 10500.0),
                       chk("Left in budget (30,000 - 21,500)", "Dashboard!H7", 8500.0),
                       chk("Still to pay", "Dashboard!B10", 11000.0)]}


# ---------------------------------------------------------------- net worth (Balances / Dashboard)
def net_worth_generic(slug, spec):
    wb = openpyxl.load_workbook(os.path.join(TDIR, slug + ".xlsx"))
    if "Balances" not in wb.sheetnames or _row(wb["Balances"], 8, 2, 5) != ["ACCOUNT", "TYPE", "CLASS"]:
        return None
    bal = wb["Balances"]
    sample = [(bal[f"C{r}"].value, bal[f"D{r}"].value) for r in range(9, 39) if bal[f"B{r}"].value]
    a = next((x for x in sample if x[0] == "Asset"), None)
    l = next((x for x in sample if x[0] == "Liability"), None)
    if not (a and l):
        return None
    rows = [("Account 1", "Asset", a[1], 10000, 11000), ("Account 2", "Asset", a[1], 50000, 52000),
            ("Loan", "Liability", l[1], 200000, 199000)]

    def setup(w):
        b = w["Balances"]
        put(b, "C6", D(2027, 1, 1))
        clear(b, range(9, 39), [chr(c) for c in range(ord("B"), ord("Q"))])
        for i, (n, t, c, jan, feb) in enumerate(rows):
            r = 9 + i
            put(b, f"B{r}", n); put(b, f"C{r}", t); put(b, f"D{r}", c); put(b, f"E{r}", jan); put(b, f"F{r}", feb)

    return {"slug": slug, "setup": setup,
            "scenario": "January: assets 10,000 and 50,000, a loan of 200,000. February: 11,000, 52,000 and 199,000.",
            "checks": [chk("Total assets, January", "Balances!E39", 60000.0),
                       chk("Net worth, January", "Balances!E41", -140000.0),
                       chk("Change vs last month, February", "Balances!F42", 4000.0),
                       chk("Net worth, latest", "Dashboard!B7", -136000.0)]}


# ---------------------------------------------------------------- bundle contents workbooks (Cash Flow Plan / Goals)
def planner_generic(slug, spec):
    path = os.path.join(TDIR, slug + ".xlsx")
    wb = openpyxl.load_workbook(path)
    if not {"Cash Flow Plan", "Goals"} <= set(wb.sheetnames) or wb["Cash Flow Plan"]["B9"].value != "Income":
        return None
    months = [chr(c) for c in range(ord("C"), ord("O"))]

    def setup(w):
        s = w["Cash Flow Plan"]
        put(s, "C6", 2027)
        clear(s, range(10, 13), months)
        clear(s, range(16, 31), months)
        for col in months:
            put(s, f"{col}10", 5000); put(s, f"{col}16", 2000); put(s, f"{col}18", 800)
        put(s, "I25", 1500)
        g = w["Goals"]
        put(g, "C7", 9000); put(g, "D7", 4500)

    year = 60000.0 - (12 * 2800 + 1500)
    return {"slug": slug, "setup": setup,
            "scenario": "Contents workbook: take-home 5,000 a month; two lines of 2,000 and 800 a month; 1,500 extra in July.",
            "checks": [chk("January total out", "Cash Flow Plan!C31", 2800.0),
                       chk("January surplus", "Cash Flow Plan!C33", 2200.0),
                       chk("July surplus (with the extra 1,500)", "Cash Flow Plan!I33", 700.0),
                       chk("Year surplus", "Cash Flow Plan!O33", year),
                       chk("Goal progress (4,500 of 9,000)", "Goals!F7", 0.5, tol=0.0001, kind="pct")]}


GENERATORS = {"budget": budget_generic, "savings_goal": savings_generic, "event_budget": event_generic,
              "net_worth": net_worth_generic, "planner": planner_generic}


def archetype_cases(covered):
    """Cases for templates not in `covered` (slugs that already have hand-written cases)."""
    out = []
    for slug, spec in portfolio().items():
        if slug in covered:
            continue
        g = GENERATORS.get(spec["archetype"])
        if not g or not os.path.exists(os.path.join(TDIR, slug + ".xlsx")):
            continue
        c = g(slug, spec)
        if c:
            out.append(c)
    return out
