"""Describe a template from its built workbook (catalog/workbook_facts.json, written by engine/facts.py).

Every sentence here is assembled from what the .xlsx contains: its worksheet names, the
descriptions the engine prints on the Start Here sheet, the subtitle of each sheet, the labels of
shaded input cells and of formula cells, and the sample rows. The catalog's planning text is not
used for product claims, because the plan and the built file differ for many items.

Capacities quoted (8 debts, 12 goals, 30 categories, 60 line items, 400 log rows, 30 accounts,
40 holdings) are the engine's row counts (engine/archetypes/*.py).
"""
import re

NOISE = {"j", "f", "m", "a", "s", "o", "n", "d", "sun", "mon", "tue", "wed", "thu", "fri", "sat", "notes", "note",
         "month", "year", "#", "total", "status", "date", "done", "count", "share"}
MONTHS = {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"}
PERIOD_WORD = {"Monthly": "month", "Bi-weekly": "two-week pay", "Weekly": "week", "Semi-monthly": "half-month pay",
               "Annual": "year", "Semester": "semester"}
CAPACITY = {"budget": "30 categories", "savings_goal": "12 goals", "debt": "8 debts", "event_budget": "60 line items",
            "tracker": "400 entries", "net_worth": "30 accounts", "investment": "40 holdings"}


def lc(s):
    return s[:1].lower() + s[1:] if s and not (len(s) > 1 and s[1].isupper()) else s


def oxford(xs):
    xs = [x for x in xs if x]
    if len(xs) <= 1:
        return "".join(xs)
    return ", ".join(xs[:-1]) + " and " + xs[-1]


def fields(f, kind, sheet, cap=8):
    out = []
    for x in (f.get(kind) or {}).get(sheet, []):
        k = x.lower().strip()
        if k in NOISE or k in MONTHS or len(k) < 2:
            continue
        x = re.sub(r"\b(jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\b", lambda m: m.group(1).title(), x).rstrip("?")
        if x not in out:
            out.append(x)
    return out[:cap]


def samples(f, sheet, field=None):
    for blk in (f.get("samples") or {}).get(sheet, []):
        if field is None or blk["field"].lower() == field.lower():
            return [v for v in blk["values"] if v.lower() not in ("vendor", "item", "goal")]
    return []


def budget_parts(f):
    sub = f.get("subtitles", {}).get("Setup", "")
    m = re.match(r"(.+?) · (.+?) method", sub)
    period, method = (m.group(1), m.group(2)) if m else ("Monthly", "Classic")
    return period, method


def _lead(it, f):
    a = it["archetype"]
    sheets = f["sheets"]
    inside = f.get("inside", {})
    if it.get("collection") == "bundles" and it.get("components"):
        return None  # bundles are described by sync_catalog (they ship as a .zip)
    if a == "budget" and "Setup" in sheets:
        period, method = budget_parts(f)
        extra = {"Zero-Based": ", with a Left to assign figure that reads $0 when every dollar has a job",
                 "Envelope": ", with the cash to withdraw for your envelope categories",
                 "Classic": ", with the planned surplus"}.get(method)
        if extra is None:  # 50/30/20, 60/30/10, 70/20/10, 80/20
            extra = f", with {method} targets for needs, wants and savings & debt"
        s = (f"{period} budget, {method.lower() if method in ('Classic', 'Envelope') else method} method. "
             f"Set income and a planned amount for up to 30 categories, log each transaction, "
             f"and compare planned with actual on the Dashboard{extra}.")
        if "Periods" in sheets:
            s += f" A Periods sheet totals income and spending for each {PERIOD_WORD.get(period, 'pay')} period of the year."
        elif "Year View" in sheets:
            s += " A Year View shows actual spending by category for each month."
        return s
    if a == "savings_goal" and "Goals" in sheets and ("Challenge" in inside or "Pack Total" in inside):
        if "Pack Total" in inside:
            ch = [x for x in sheets if x not in ("Start Here", "Goals", "Contributions", "Dashboard", "Pack Total", "Lists")]
            return (f"Five challenge sheets in one file: {oxford(ch)}, each with its own deposits and ✓ boxes, plus Pack "
                    f"Total, which adds them up. Goals and Contributions log deposits toward each challenge.")
        c = inside["Challenge"]
        return (c[:1].upper() + c[1:] + " The Goals sheet's target is linked to the challenge total, and Contributions "
                "logs each deposit.")
    if a == "savings_goal" and "Goals" in sheets:
        s = ("Tracks up to 12 savings goals with a target, starting balance, target date and planned monthly amount. "
             "Log each deposit; every goal shows what is saved, progress, months left, the monthly amount still needed "
             "and a status of On track, Behind or Funded.")
        if "Challenge" in inside:
            s += f" Challenge sheet: {lc(inside['Challenge'])}"
        return s
    if a == "debt" and "Debts" in sheets:
        return ("Lists up to 8 debts with balance, APR and minimum payment, and orders them by snowball or avalanche "
                "with one dropdown. The Payoff Plan shows each month's payment on every debt; the Dashboard shows "
                "months to debt-free, the debt-free month and total interest.")
    if a == "debt" and "Loan" in sheets:
        return ("One loan or card balance with its APR, regular payment and an optional extra payment. A month-by-month "
                "schedule and a Dashboard compare payoff time, total interest and total paid with and without the extra.")
    if a == "tracker" and "Log" in sheets:
        fl = [lc(x) for x in fields(f, "inputs", "Log", 6)]
        s = f"A log with one row per entry ({oxford(fl)}), room for 400 rows, and a Summary of totals by category and by month"
        if "Monthly limit" in (f.get("inputs") or {}).get("Summary", []):
            s += ", with an optional monthly limit for each category"
        derived = [lc(x) for x in fields(f, "outputs", "Log", 3)]
        if derived:
            s += f". Each row also works out {oxford(derived)}"
        return s + "."
    if a == "event_budget" and "Budget" in sheets:
        s = ("Up to 60 line items with estimated cost, actual cost, amount paid, due date and status. The Dashboard shows "
             "the expected total against your budget, what is paid and what is still owed")
        outs = (f.get("outputs") or {}).get("Dashboard", [])
        if "Cost per guest" in outs:
            s += ", plus cost per guest"
        s += "."
        if "Guest List" in sheets:
            s += " A Guest List tracks RSVPs, party size and meal choices, with live counts."
        return s
    if a == "net_worth" and "Balances" in sheets:
        return ("One row per account or debt (up to 30), with a balance for each month of the year. The Dashboard shows "
                "net worth, assets, liabilities, the change this year and a monthly trend.")
    if a == "business_side" and "P&L" in sheets:
        tax = "GST/HST collected" if any("GST" in x for x in (f.get("inputs") or {}).get("Income", [])) else "sales tax collected"
        unit = "km" if any("km" in x for x in (f.get("inputs") or {}).get("Mileage", [])) else "miles"
        return (f"Logs income (gross, fees and {tax}), business expenses by category with a business-use %, and "
                f"business trips in {unit}. A monthly P&L shows net profit and a tax set-aside at the rate you choose, "
                "and a Dashboard totals the year to date.")
    if a == "investment" and "Holdings" in sheets:
        s = "Up to 40 holdings with ticker, account, shares, average cost and a price you type in. " + inside.get("Holdings", "")
        if "Dividends" in inside:
            s += " " + inside["Dividends"]
        return s.strip()
    # calculators, planners and anything else: subtitle of the main sheet + its inputs and results
    main = next((s for s in sheets if s not in ("Start Here", "Lists", "Contents")), sheets[0])
    ins = [lc(x) for x in fields(f, "inputs", main, 5)]
    outs = [lc(x) for x in fields(f, "outputs", main, 4)]
    parts = []
    sub = f.get("subtitles", {}).get(main)
    if sub:
        parts.append(sub if sub.endswith(("?", "!", ".")) else sub + ".")
    if ins:
        parts.append(f"You enter {oxford(ins)}.")
    if outs:
        parts.append(f"It works out {oxford(outs)}.")
    others = [inside[s] for s in sheets if s in inside and s not in (main, "Lists")]
    if others:
        parts.append(others[0])
    return " ".join(parts)


def card_line(it, f):
    """The template's key output, for the card footer (replaces the repeated 'Excel + Google Sheets')."""
    a, sheets = it["archetype"], f["sheets"]
    if it.get("collection") == "bundles" and it.get("components"):
        return f"{len(it['components'])} workbooks + contents file"
    if a == "budget":
        period, method = budget_parts(f)
        return {"Zero-Based": "Left to assign → $0", "Envelope": "Cash per envelope",
                "Classic": "Planned vs actual"}.get(method, f"{method} targets")
    if a == "debt":
        for sh, line in (("Arrears", "Caught-up month + arrears left"), ("Overdraft", "Month you're out + cost"),
                         ("Exit Options", "Cheapest way out + its cost"), ("Keep vs Exit", "Keep vs exit, net cost")):
            if sh in sheets:
                return line
        return "Debt-free month + interest" if "Debts" in sheets else "Payoff date, with and without extra"
    if a == "savings_goal":
        if "Challenge" in sheets or "Pack Total" in sheets:
            return "Challenge total + saved so far"
        return "Monthly amount needed per goal"
    if a == "tracker":
        return "Totals by category and month"
    if a == "event_budget":
        return "Expected total vs budget"
    if a == "net_worth":
        return "Net worth, month by month"
    if a == "business_side":
        return "Monthly profit + tax set-aside"
    if a == "investment":
        return "Gain/loss and allocation"
    main = "Dashboard" if fields(f, "outputs", "Dashboard", 2) else next((s for s in sheets if s not in ("Start Here", "Lists", "Contents")), sheets[0])
    outs = [x for x in fields(f, "outputs", main, 3) if len(x) <= 34]
    if not outs:
        return (f.get("subtitles", {}).get(main) or main)[:40]
    line = outs[0]
    if len(outs) > 1 and len(line) + len(outs[1]) + 3 <= 40:
        line += " + " + lc(outs[1])
    return line


def short_summary(it, f, maxlen=110):
    """First sentence of the lead, cut at a word boundary, for cards (2-line clamp)."""
    s = lead(it, f) or it.get("summary", "")
    first = re.split(r"(?<=\.)\s", s, maxsplit=1)[0]
    if len(first) <= maxlen:
        return first
    cut = first[:maxlen].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


REWRITE = {"Record locations, not secrets": "Record where things are kept; leave passwords out"}


def _rw(t):
    for a, b in REWRITE.items():
        t = t.replace(a, b)
    return t


def sheet_note(sheet, f):
    if sheet == "Start Here":
        return "How to use the file, the colour key and what each sheet does"
    return _rw((f.get("inside") or {}).get(sheet) or "Shaded cells for your figures; the rest calculates")


def io_lists(f):
    """[(sheet, [input fields])], [(sheet, [calculated fields])] in tab order."""
    ins, outs = [], []
    for s in f["sheets"]:
        if s in ("Start Here", "Lists"):
            continue
        a = fields(f, "inputs", s)
        b = fields(f, "outputs", s)
        if a:
            ins.append((s, a))
        if b:
            outs.append((s, b))
    return ins, outs


GENERIC = {"calculator", "tracker", "budget", "planner", "template", "canada", "us", "and", "the", "for", "of", "vs",
           "plan", "log", "with", "a", "to", "my", "your", "spreadsheet", "dashboard", "organizer", "bundle", "fund",
           "savings", "tracker", "payoff", "money", "household", "canadian", "personal", "monthly", "annual", "&", "in",
           "on", "s"}


def name_gaps(it, f):
    """Distinctive words in the product name that appear nowhere in the workbook (sheet names, subtitles,
    Start Here descriptions, field labels or sample rows). Used to flag names the file does not back up."""
    text = " ".join(f["sheets"]) + " " + " ".join(f.get("subtitles", {}).values()) + " " + \
        " ".join(f.get("inside", {}).values()) + " " + \
        " ".join(x for v in (f.get("inputs") or {}).values() for x in v) + " " + \
        " ".join(x for v in (f.get("outputs") or {}).values() for x in v) + " " + \
        " ".join(v for blks in (f.get("samples") or {}).values() for b in blks for v in b["values"])
    text = text.lower()
    words = [w for w in re.findall(r"[a-z0-9]+", it["name"].lower()) if w not in GENERIC and len(w) > 2]
    return [w for w in words if w not in text and w.rstrip("s") not in text]


STANDARD = {"Start Here", "Lists", "Setup", "Transactions", "Dashboard", "Year View", "Periods", "Goals", "Contributions",
            "Debts", "Payoff Plan", "Log", "Summary", "Budget", "Balances", "Income", "Expenses", "Mileage", "P&L",
            "Holdings", "Loan", "Schedule", "Contents"}


def lead(it, f):
    t = _lead(it, f)
    if not t:
        return t
    # sheets that set this file apart (added by the engine for this template) are named in the summary too
    if it["archetype"] not in ("calculator", "planner"):
        for sh in f["sheets"]:
            ins = (f.get("inside") or {}).get(sh)
            if sh not in STANDARD and sh not in t and ins and lc(ins)[:40].lower() not in t.lower():
                t += f" {sh} sheet: {lc(f['inside'][sh]).rstrip('.')}."
    return _rw(t)
