"""planner archetype: horizon-driven plans (weekly check-in, monthly bill calendar, annual plan,
multi-year projection, reference binder) plus bundle contents pages."""
import datetime as dt

from openpyxl.chart import Reference, Series
from openpyxl.styles import Alignment

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, Book, R, RNG, as_list, font, pick
from archetypes.common import typical_amount


def build(book: Book):
    p = book.params
    h = str(p.get("horizon") or "").lower().replace("-", "_")
    if h in ("multi_year", "multiyear", "5_year", "10_year", "3_year", "long_term", "lifetime") or "year" in h and h != "annual":
        horizon = "multi_year"
    else:
        horizon = pick(h, ["weekly", "monthly", "quarterly", "annual", "reference"], "annual")
    bundle = as_list(p.get("bundle_of"))
    if bundle:
        _contents(book, bundle)
    steps = {"weekly": _weekly, "monthly": _monthly, "quarterly": _annual, "annual": _annual,
             "multi_year": _multi_year, "reference": _reference}[horizon](book)
    if bundle:
        steps = [("Start with Contents", f"This bundle includes {len(bundle)} templates. Contents lists each "
                                         "file and what it's for.")] + steps[:3]
    book.build_start(steps)
    return book


def _contents(book, slugs):
    idx = book.spec.get("_catalog_index") or {}
    ws = book.sheet("Contents", "What's in this bundle", f"{len(slugs)} templates that work together",
                    desc="Every template in the bundle and what it does.", widths=[6, 40, 34, 60],
                    ncols=6, legend=False)
    book.header(ws, 6, 2, ["#", "Template", "File", "What it's for"])
    for i, s in enumerate(slugs):
        r = 7 + i
        info = idx.get(s, {})
        for cc in (book.calc(ws, r, 2, i + 1, align="center"),
                   book.calc(ws, r, 3, info.get("name") or s.replace("-", " ").title(), bold=True),
                   book.calc(ws, r, 4, f"{i + 1:02d}-{s}.xlsx", color="6E675C")):
            cc.alignment = Alignment(horizontal=cc.alignment.horizontal, vertical="top", wrap_text=True)
        c = book.calc(ws, r, 5, info.get("summary") or "")
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = max(30, 15 * -(-len(info.get("summary") or "") // 62) + 6)
    book.note(ws, 8 + len(slugs), 2, "Each template ships as its own .xlsx in the same download. "
                                     "Open this planner first, then work through the list.")


# ------------------------------------------------------------------ weekly
def _weekly(book):
    W = "Weekly Check-in"
    ws = book.sheet(W, "Weekly Money Check-in", "Fifteen minutes, once a week",
                    desc="One row per week: spending vs plan, money moved to savings, and a note.",
                    widths=[13, 14, 14, 13, 14, 12, 40], ncols=12)
    book.input_block(ws, 6, 10, [("Weekly spending plan", 650, book.cur0), ("First week starts", book.anchor, book.date)])
    ws.column_dimensions["J"].width = 24
    ws.column_dimensions["K"].width = 14
    book.header(ws, 6, 2, ["Week of", "Spending plan", "Actual spending", "Left", "Moved to savings",
                           "Status", "Win / note for the week"])
    rng = book.rng
    for i in range(52):
        r = 7 + i
        book.calc(ws, r, 2, f"=$K$7+7*{i}", book.date)
        book.calc(ws, r, 3, "=$K$6", book.cur0)
        book.inp(ws, r, 4, round(650 * rng.uniform(0.75, 1.15), -1) if i < 8 else None, book.cur0)
        book.calc(ws, r, 5, f'=IF(D{r}="","",C{r}-D{r})', book.cur0)
        book.inp(ws, r, 6, rng.choice([50, 100, 150]) if i < 8 else None, book.cur0)
        book.calc(ws, r, 7, f'=IF(D{r}="","",IF(D{r}>C{r},"Over","On track"))', align="center")
        book.inp(ws, r, 8, ["Meal-planned all week", "Cancelled an unused app", None, "Paid card in full",
                            None, "Sold old bike", None, None][i] if i < 8 else None)
    book.cf_status(ws, "G7:G58", "$G7")
    book.cf_cell(ws, "E7:E58", "lessThan", [0], CLAY)
    ws.freeze_panes = "A7"
    book.kpi(ws, 10, 10, "Weeks on track", '=COUNTIF(G7:G58,"On track")&" / "&COUNT(D7:D58)', None)
    book.kpi(ws, 13, 10, "Saved this year", "=SUM(F7:F58)", book.cur0)
    book.section(ws, 17, 10, "Weekly agenda", 2)
    for i, t in enumerate(["Check balances", "Review last week's spending", "Pay / schedule bills",
                           "Move money to savings", "Plan meals & big purchases", "Celebrate one win"]):
        book.inp(ws, 18 + i, 10, None, align="center")
        book.label(ws, 18 + i, 11, t)
    book.dv_list(ws, "J18:J23", ["✓"])
    book.line_chart(ws, "J26", Reference(ws, min_col=2, min_row=7, max_row=20),
                    [(ws, 3, 6, 20), (ws, 4, 6, 20)], "Plan vs actual (first 14 weeks)", w=13, h=7,
                    colors=["C9BBA0", OAK], numfmt=book.cur0)
    return [("Set your weekly plan", "Type your weekly spending plan and the first week's date."),
            ("Check in weekly", "Each week, add actual spending and what you moved to savings."),
            ("Run the agenda", "Tick through the six-point agenda; it takes about fifteen minutes."),
            ("Watch the streak", "Count your on-track weeks and total saved for the year.")]


# ------------------------------------------------------------------ monthly bill calendar
def _monthly(book):
    B, C = "Bills", "Calendar"
    ws = book.sheet(B, "Bills & Due Dates", "Every recurring bill, its due day and whether it's paid",
                    desc="Recurring bills with due day, amount and a paid tick for each month.",
                    widths=[26, 18, 9, 12, 10] + [5] * 12, ncols=18)
    book.header(ws, 6, 2, ["Bill", "Category", "Due day", "Amount", "Autopay?"] +
                ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    bills = [("Rent / mortgage", "Housing", 1), ("Electricity", "Utilities", 12), ("Water", "Utilities", 18),
             ("Internet", "Phone & internet", 5), ("Mobile phone", "Phone & internet", 22),
             ("Car insurance", "Insurance", 15), ("Home insurance", "Insurance", 15),
             ("Car loan", "Debt", 9), ("Credit card", "Debt", 25), ("Streaming", "Subscriptions", 3),
             ("Gym", "Subscriptions", 1), ("Childcare", "Family", 1)]
    for i in range(40):
        r = 7 + i
        b = bills[i] if i < len(bills) else None
        book.inp(ws, r, 2, b[0] if b else None)
        book.inp(ws, r, 3, b[1] if b else None)
        book.inp(ws, r, 4, b[2] if b else None, book.num, align="center")
        book.inp(ws, r, 5, round(typical_amount(b[0], 90), 0) if b else None, book.cur0)
        book.inp(ws, r, 6, ("Yes" if b and b[2] in (1, 15, 3) else "No") if b else None, align="center")
        for m in range(12):
            book.inp(ws, r, 7 + m, "✓" if (b and m == 0) else None, align="center")
    book.dv_list(ws, "F7:F46", ["Yes", "No"])
    book.dv_list(ws, "G7:R46", ["✓"])
    book.cf_expr(ws, "G7:R46", 'G7="✓"', MOSS, MOSS_TINT, True)
    book.label(ws, 47, 2, "Total per month", bold=True)
    book.total(ws, 47, 5, "=SUM(E7:E46)", book.cur0)
    book.label(ws, 48, 2, "Paid each month", bold=True)
    for m in range(12):
        L = CL(7 + m)
        book.calc(ws, 48, 7 + m, f'=COUNTIF({L}7:{L}46,"✓")&"/"&COUNTA($B$7:$B$46)', align="center", size=8)
    ws.freeze_panes = "C7"

    wc = book.sheet(C, "Bill Calendar", "Which days money goes out",
                    desc="A month calendar showing the total due each day.", widths=[15] * 7 + [3, 22, 14],
                    ncols=10)
    book.input_block(wc, 6, 9, [("Month", book.anchor, book.month), ("Income this month", 5600, book.cur0)])
    book.header(wc, 8, 2, ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], height=20)
    for w in range(6):
        for d in range(7):
            r, c = 9 + w * 2, 2 + d
            off = w * 7 + d
            cell = wc.cell(r, c, f'=IF(MONTH($J$6-WEEKDAY($J$6)+1+{off})=MONTH($J$6),$J$6-WEEKDAY($J$6)+1+{off},"")')
            cell.number_format = "d"
            cell.font = font(9, color=OAK)
            cell.alignment = Alignment(horizontal="left", indent=1)
            v = wc.cell(r + 1, c, f'=IF({CL(c)}{r}="","",SUMIF({RNG(B, 4, 7, 4, 46)},DAY({CL(c)}{r}),{RNG(B, 5, 7, 5, 46)}))')
            v.number_format = book.cur0.split(";")[0] + ";;\"\""
            v.font = font(12, serif=True)
            v.alignment = Alignment(horizontal="center", vertical="center")
        wc.row_dimensions[9 + w * 2].height = 15
        wc.row_dimensions[10 + w * 2].height = 30
    book.cf_cell(wc, "B10:H20", "greaterThan", [500], CLAY, CLAY_TINT, True)
    book.kpi(wc, 9, 9, "Bills this month", f"={R(B, 5, 47)}", book.cur0)
    book.kpi(wc, 12, 9, "Left after bills", "=J7-I10", book.cur0)
    book.cf_cell(wc, "I13", "lessThan", [0], CLAY)
    book.header(wc, 23, 2, ["Category", "Monthly"])
    cats = []
    for b in bills:
        if b[1] not in cats:
            cats.append(b[1])
    for i, c in enumerate(cats):
        book.calc(wc, 24 + i, 2, c)
        book.calc(wc, 24 + i, 3, f"=SUMIF({RNG(B, 3, 7, 3, 46)},B{24 + i},{RNG(B, 5, 7, 5, 46)})", book.cur0)
    book.pie_chart(wc, "E23", Reference(wc, min_col=2, min_row=24, max_row=23 + len(cats)),
                   Reference(wc, min_col=3, min_row=23, max_row=23 + len(cats)), "Bills by category",
                   w=13, h=8, n=len(cats))
    return [("List your bills", "On Bills, add each recurring bill with its due day and amount."),
            ("Pick the month", "On Bill Calendar, choose the month and enter expected income."),
            ("See the crunch days", "Each day shows what's due; Clay days are heavy."),
            ("Tick them off", "Mark ✓ under each month on Bills as you pay.")]


# ------------------------------------------------------------------ annual plan
def _annual(book):
    reg = book.region
    CF, G, MC = "Cash Flow Plan", "Goals", "Money Calendar"
    ws = book.sheet(CF, "Annual Cash Flow Plan", "Twelve months of planned income and spending",
                    desc="Plan income and spending for each month of the year; see the surplus.",
                    widths=[28] + [10.5] * 12 + [12], ncols=15)
    book.input_block(ws, 6, 2, [("Year", book.anchor.year, "0")])
    book.header(ws, 8, 2, ["", *[""] * 12, "Year"])
    for m in range(12):
        ws.cell(8, 3 + m, f"=DATE($C$6,{m + 1},1)").number_format = book.mon
    income = [("Take-home pay", 5200), ("Side income", 350), ("Other income", 0)]
    spend = ["Housing", "Utilities", "Groceries", "Transportation", "Insurance", "Debt payments",
             "Dining & fun", "Subscriptions", "Gifts & holidays", "Travel", "Savings", "Investing"]
    rng = book.rng
    r = 9
    book.label(ws, r, 2, "Income", size=9, color=OAK, bold=True)
    r += 1
    i0 = r
    for name, amt in income:
        book.inp(ws, r, 2, name)
        for m in range(12):
            book.inp(ws, r, 3 + m, amt if amt else None, book.cur0)
        book.calc(ws, r, 15, f"=SUM(C{r}:N{r})", book.cur0)
        r += 1
    iN = r - 1
    tot_i = r
    book.label(ws, r, 2, "Total income", bold=True)
    for c in range(3, 16):
        book.total(ws, r, c, f"=SUM({CL(c)}{i0}:{CL(c)}{iN})", book.cur0)
    r += 2
    book.label(ws, r, 2, "Spending & saving", size=9, color=OAK, bold=True)
    r += 1
    s0 = r
    for name in spend + [None] * 3:
        book.inp(ws, r, 2, name)
        base = typical_amount(name, 150) if name else None
        for m in range(12):
            v = None
            if base:
                v = base
                if name == "Gifts & holidays":
                    v = 600 if m == 11 else 40
                elif name == "Travel":
                    v = 1400 if m == 6 else 0
            book.inp(ws, r, 3 + m, v, book.cur0)
        book.calc(ws, r, 15, f"=SUM(C{r}:N{r})", book.cur0)
        r += 1
    sN = r - 1
    tot_s = r
    book.label(ws, r, 2, "Total out", bold=True)
    for c in range(3, 16):
        book.total(ws, r, c, f"=SUM({CL(c)}{s0}:{CL(c)}{sN})", book.cur0)
    r += 2
    net = r
    book.label(ws, r, 2, "Surplus / (shortfall)", bold=True, serif=True)
    for c in range(3, 16):
        book.total(ws, r, c, f"={CL(c)}{tot_i}-{CL(c)}{tot_s}", book.cur0)
    r += 1
    cum = r
    book.label(ws, r, 2, "Running total")
    for m in range(12):
        c = 3 + m
        book.calc(ws, r, c, f"={CL(c)}{net}" if m == 0 else f"={CL(c - 1)}{r}+{CL(c)}{net}", book.cur0)
    book.cf_signed(ws, f"C{net}:O{cum}")
    ws.freeze_panes = "C9"
    book.bar_chart(ws, f"B{cum + 3}", Reference(ws, min_col=3, max_col=14, min_row=8), [],
                   "Monthly surplus / shortfall", w=24, h=8, numfmt=book.cur0)
    ch = ws._charts[-1]
    ch.series.append(Series(Reference(ws, min_col=3, max_col=14, min_row=net), title="Surplus"))
    book._color_series(ch, [MOSS])

    wg = book.sheet(G, "Goals for the Year", "Three to seven goals, with a number and a date",
                    desc="This year's goals, targets, progress and status.",
                    widths=[34, 14, 14, 14, 12, 14, 14, 14], ncols=9)
    book.header(wg, 6, 2, ["Goal", "Target", "Progress", "By", "% done", "Status", "Starts", "Expected by now"])
    goals = [("Build emergency fund to 3 months", 9000, 4200), ("Pay off credit card", 3800, 2100),
             ("Max out " + ("TFSA" if reg["key"] == "CA" else "Roth IRA" if reg["key"] == "US" else "tax-free account"), 7000, 2500),
             ("Save for summer trip", 2800, 1900), ("Give 5% of income", 3300, 1100)]
    for i in range(10):
        rr = 7 + i
        g = goals[i] if i < len(goals) else None
        book.inp(wg, rr, 2, g[0] if g else None)
        book.inp(wg, rr, 3, g[1] if g else None, book.cur0)
        book.inp(wg, rr, 4, g[2] if g else None, book.cur0)
        book.inp(wg, rr, 5, dt.date(book.anchor.year, 12, 31) if g else None, book.date)
        book.calc(wg, rr, 6, f'=IF(OR(B{rr}="",C{rr}=0),"",MIN(1,D{rr}/C{rr}))', book.pct0, align="center")
        book.inp(wg, rr, 8, dt.date(book.anchor.year, 1, 1) if g else None, book.date)
        # share of the goal's window that has passed (0 before it starts, 1 after the deadline)
        book.calc(wg, rr, 9, f'=IF(OR(F{rr}="",E{rr}="",H{rr}=""),"",MAX(0,MIN(1,(TODAY()-H{rr})/MAX(1,E{rr}-H{rr}))))',
                  book.pct0, align="center")
        book.calc(wg, rr, 7, f'=IF(F{rr}="","",IF(F{rr}>=1,"Done",IF(TODAY()<H{rr},"Not started",'
                             f'IF(F{rr}>=I{rr}*0.9,"On track","Behind"))))', align="center")
    book.cf_status(wg, "G7:G16", "$G7", good=("On track", "Done"), bad=("Behind",), warn=("Not started",))
    book.note(wg, 17, 2, "Status compares % done with the share of time passed between Starts and By. Before a goal "
                         "starts it reads 'Not started'.")
    book.bar_chart(wg, "B19", Reference(wg, min_col=2, min_row=7, max_row=6 + len(goals)),
                   [(wg, 6, 6, 6 + len(goals))], "Progress by goal", w=18, h=7, horizontal=True,
                   colors=[MOSS], numfmt="0%")

    wm = book.sheet(MC, "Money Calendar", "Dates that matter, month by month",
                    desc="Key money dates and recurring tasks, with a done column.",
                    widths=[12, 48, 10], ncols=6)
    book.header(wm, 6, 2, ["Month", "Task", "Done"])
    if reg["key"] == "CA":
        tasks = [(1, "New TFSA room opens: plan contributions"), (2, "RRSP deadline (around Mar 1): confirm contributions"),
                 (4, "File taxes (deadline Apr 30; self-employed Jun 15, pay by Apr 30)"), (5, "Review insurance coverage"),
                 (6, "Mid-year budget check"), (9, "Back-to-school costs; RESP contribution for grant"),
                 (11, "Open benefits / review group plans"), (12, "Charitable donations & FHSA contributions by Dec 31")]
    elif reg["key"] == "US":
        tasks = [(1, "Set new 401(k)/IRA contribution amounts"), (1, "Q4 estimated tax payment (mid-Jan)"),
                 (4, "File taxes and fund prior-year IRA/HSA by Tax Day"), (5, "Review insurance coverage"),
                 (6, "Q2 estimated tax; mid-year budget check"), (9, "Q3 estimated tax"),
                 (11, "Open enrollment: review benefits & FSA"), (12, "Charitable giving & RMDs by Dec 31")]
    else:
        tasks = [(1, "Set this year's savings targets"), (3, "Review subscriptions"), (4, "Gather tax documents"),
                 (6, "Mid-year budget check"), (9, "Review insurance"), (12, "Year-end review and giving")]
    tasks += [(m, "Monthly: reconcile accounts & update net worth") for m in (2, 3, 7, 8, 10)]
    tasks.sort()
    for i in range(40):
        rr = 7 + i
        t = tasks[i] if i < len(tasks) else None
        if t:
            book.calc(wm, rr, 2, f"=DATE({R(CF, 3, 6)},{t[0]},1)", book.mon)
        else:
            book.inp(wm, rr, 2, None, book.mon)
        book.inp(wm, rr, 3, t[1] if t else None)
        book.inp(wm, rr, 4, None, align="center")
    book.dv_list(wm, "D7:D46", ["✓"])
    book.cf_expr(wm, "B7:D46", '$D7="✓"', MOSS, MOSS_TINT)
    book.note(wm, 48, 2, "Dates are general reminders; confirm deadlines with your tax authority each year.")
    last = ("Follow the calendar", "Money Calendar lists the dates that matter; tick them off.")
    if not book.params.get("bundle_of") and ("net worth" in book.summary.lower() or "insurance" in book.summary.lower()):
        _year_review(book)
        last = ("Review the year", "Tick off Money Calendar dates; on Year Review, compare net worth with January "
                                   "and review insurance and accounts.")
    return [("Plan the year", "On Cash Flow Plan, enter expected income and spending for each month."),
            ("Find the gaps", "Clay months are shortfalls; move spending or build a buffer."),
            ("Set goals", "List this year's goals with a target and track progress."), last]


def _year_review(book):
    """Yearly review: net worth start vs end, insurance check, accounts check."""
    ca = book.region["key"] == "CA"
    ws = book.sheet("Year Review", "Year Review", "Net worth, insurance and accounts, once a year",
                    desc="Net worth at the start and end of the year, an insurance review and an accounts review.",
                    widths=[30, 15, 15, 15, 3, 26, 18, 14, 12], ncols=10)
    book.section(ws, 6, 2, "Net worth", 4)
    book.header(ws, 7, 2, ["Item", "Start of year", "End of year", "Change"])
    items = [("Chequing & savings" if ca else "Checking & savings", 14500, 18200),
             ("TFSA" if ca else "Roth IRA", 21000, 27800), ("RRSP" if ca else "401(k)", 46000, 53500),
             ("Home value", 610000, 625000), ("Car value", 16000, 13500),
             ("Mortgage", -402000, -391500), ("Credit card", -3800, -1700), ("Car loan", -9800, -6200)]
    for i in range(12):
        r = 8 + i
        it = items[i] if i < len(items) else (None, None, None)
        book.inp(ws, r, 2, it[0])
        book.inp(ws, r, 3, it[1], book.cur0)
        book.inp(ws, r, 4, it[2], book.cur0)
        book.calc(ws, r, 5, f'=IF(B{r}="","",D{r}-C{r})', book.cur0)
    book.label(ws, 20, 2, "Net worth", bold=True)
    for c in (3, 4, 5):
        book.total(ws, 20, c, f"=SUM({CL(c)}8:{CL(c)}19)", book.cur0)
    book.cf_signed(ws, "E8:E20")
    book.note(ws, 21, 2, "Enter debts as negative numbers.")
    book.section(ws, 6, 7, "Insurance review", 4)
    book.header(ws, 7, 7, ["Policy", "Coverage", "Renewal", "Reviewed"])
    pol = [("Home", 650000, dt.date(book.anchor.year, 4, 1)), ("Auto", 1000000, dt.date(book.anchor.year, 8, 15)),
           ("Term life", 500000, dt.date(book.anchor.year, 2, 1)), ("Disability", None, None)]
    for i in range(8):
        r = 8 + i
        x = pol[i] if i < len(pol) else (None, None, None)
        book.inp(ws, r, 7, x[0])
        book.inp(ws, r, 8, x[1], book.cur0)
        book.inp(ws, r, 9, x[2], book.date)
        book.inp(ws, r, 10, None, align="center")
    book.dv_list(ws, "J8:J15", ["✓"])
    book.section(ws, 23, 2, "Accounts review", 4)
    book.header(ws, 24, 2, ["Account", "Purpose", "Balance", "Decision"])
    acc = [("Everyday chequing" if ca else "Everyday checking", "Bills", 4200, "Keep"),
           ("High-interest savings", "Emergency fund", 14000, "Keep"),
           ("Old savings account", "None", 310, "Close")]
    for i in range(10):
        r = 25 + i
        x = acc[i] if i < len(acc) else (None, None, None, None)
        book.inp(ws, r, 2, x[0])
        book.inp(ws, r, 3, x[1])
        book.inp(ws, r, 4, x[2], book.cur0)
        book.inp(ws, r, 5, x[3], align="center")
    book.dv_list(ws, "E25:E34", ["Keep", "Consolidate", "Close"])
    book.kpi(ws, 23, 7, "Net worth change this year", "=E20", book.cur0)
    book.kpi(ws, 26, 7, "Policies reviewed", '=COUNTIF(J8:J15,"✓")&" of "&COUNTA(G8:G15)', None)


# ------------------------------------------------------------------ multi-year
def _multi_year(book):
    P, M = "Projection", "Milestones"
    ws = book.sheet(P, "Multi-Year Financial Plan", "Income, spending, savings and net worth over time",
                    desc="Year-by-year projection of income, spending, savings and net worth.",
                    widths=[8, 8, 14, 14, 14, 14, 14, 15, 3, 32, 14], ncols=12)
    a = book.input_block(ws, 6, 10, [("Starting year", book.anchor.year, "0"), ("Your age now", 34, book.num),
                                     ("Take-home income", 78000, book.cur0), ("Income growth / yr", 0.03, "0.0%"),
                                     ("Annual spending", 61000, book.cur0), ("Inflation", 0.025, "0.0%"),
                                     ("Net worth today", 95000, book.cur0), ("Return on savings", 0.05, "0.0%")])
    book.header(ws, 6, 2, ["Year", "Age", "Income", "Spending", "Milestones", "Saved", "Growth", "Net worth"])
    for i in range(30):
        r = 7 + i
        book.calc(ws, r, 2, f"=$K$6+{i}", "0", align="center")
        book.calc(ws, r, 3, f"=$K$7+{i}", book.num, align="center")
        book.calc(ws, r, 4, f"=$K$8*(1+$K$9)^{i}", book.cur0)
        book.calc(ws, r, 5, f"=$K$10*(1+$K$11)^{i}", book.cur0)
        book.calc(ws, r, 6, f"=SUMIF({RNG(M, 3, 7, 3, 36)},B{r},{RNG(M, 4, 7, 4, 36)})", book.cur0)
        book.calc(ws, r, 7, f"=D{r}-E{r}-F{r}", book.cur0)
        prev = "$K$12" if i == 0 else f"I{r - 1}"
        book.calc(ws, r, 8, f"={prev}*$K$13", book.cur0)
        book.calc(ws, r, 9, f"={prev}+G{r}+H{r}", book.cur0, bold=True)
    book.cf_signed(ws, "G7:G36")
    ws.freeze_panes = "A7"
    book.line_chart(ws, "J16", Reference(ws, min_col=2, min_row=7, max_row=36), [(ws, 9, 6, 36)],
                    "Projected net worth", w=14, h=8, colors=[MOSS], numfmt=book.cur0)
    wm = book.sheet(M, "Life Milestones", "Big costs on the horizon",
                    desc="Big planned costs by year; they flow into the projection.",
                    widths=[34, 10, 14, 16], ncols=6)
    book.header(wm, 6, 2, ["Milestone", "Year", "Cost", "Funded?"])
    ms = [("New car", 2, 14000), ("Home renovation", 4, 30000), ("Family trip", 3, 8000),
          ("Kids' education top-up", 9, 20000)]
    for i in range(30):
        r = 7 + i
        m = ms[i] if i < len(ms) else None
        book.inp(wm, r, 2, m[0] if m else None)
        book.inp(wm, r, 3, book.anchor.year + m[1] if m else None, "0", align="center")
        book.inp(wm, r, 4, m[2] if m else None, book.cur0)
        book.inp(wm, r, 5, None, align="center")
    book.dv_list(wm, "E7:E36", ["Yes", "Partly", "No"])
    book.cf_expr(wm, "E7:E36", 'E7="Yes"', MOSS)
    book.cf_expr(wm, "E7:E36", 'E7="No"', CLAY)
    return [("Set assumptions", "On Projection, enter income, spending, net worth and growth rates."),
            ("Add milestones", "List big future costs and the year you expect them."),
            ("Read the projection", "See savings and net worth each year; Clay years spend more than they earn."),
            ("Revisit yearly", "Update the starting numbers once a year.")]


# ------------------------------------------------------------------ reference binder
def _reference(book):
    sheets = [
        ("Accounts", "Bank & Investment Accounts", ["Institution", "Account type", "Owner", "Where login is kept",
                                                    "Approx. balance", "Notes"],
         [("Maple Bank", "Chequing" if book.region["key"] == "CA" else "Checking", "Joint", "Password manager", 4200, None),
          ("Maple Bank", "Savings", "Joint", "Password manager", 12500, None),
          ("Brokerage Co.", book.region["accounts"][0], "Partner A", "Password manager", 38000, None)]),
        ("Insurance", "Insurance Policies", ["Insurer", "Type", "Covers", "Renewal date", "Annual premium", "Agent / phone"],
         [("Evergreen Insurance", "Home", "House & contents", dt.date(book.anchor.year, 4, 1), 1450, None),
          ("Evergreen Insurance", "Auto", "Car", dt.date(book.anchor.year, 8, 15), 1680, None),
          ("Northern Life", "Term life", "Partner A", dt.date(book.anchor.year, 2, 1), 540, None)]),
        ("Contacts", "Key Contacts", ["Name", "Role", "Phone", "Email", "Notes", ""],
         [("Jordan Lee", "Accountant", None, None, None, None), ("Sam Patel", "Lawyer (wills)", None, None, None, None),
          ("Riley Chen", "Financial advisor", None, None, None, None)]),
        ("Documents", "Where Things Are", ["Document", "Location", "Last updated", "Notes", "", ""],
         [("Wills", "Fire safe, top shelf", dt.date(2025, 6, 1), None, None, None),
          ("Power of attorney", "Lawyer's office", dt.date(2025, 6, 1), None, None, None),
          ("Tax returns (7 yrs)", "Cloud drive /Taxes", None, None, None, None),
          ("Home deed / mortgage", "Fire safe", None, None, None, None)]),
    ]
    if "bill" in book.summary.lower():
        sheets.insert(2, ("Bills", "Recurring Bills", ["Bill", "Paid from", "Amount", "Frequency", "Due day", "Autopay?"],
                          [("Mortgage / rent", "Joint chequing" if book.region["key"] == "CA" else "Joint checking", 2190, "Monthly", 1, "Yes"),
                           ("Electricity", "Joint chequing" if book.region["key"] == "CA" else "Joint checking", 140, "Monthly", 18, "Yes"),
                           ("Internet & phone", "Credit card", 115, "Monthly", 9, "Yes"),
                           ("Home insurance", "Joint chequing" if book.region["key"] == "CA" else "Joint checking", 1450, "Yearly", 1, "No"),
                           ("Property tax", "Joint chequing" if book.region["key"] == "CA" else "Joint checking", 1200, "Quarterly", 30, "No")]))
    for title, heading, cols, rows in sheets:
        cols = [c for c in cols if c]
        ws = book.sheet(title, heading, "Keep it current; review once a year",
                        desc=f"{heading}: one row each.", widths=[24, 20, 18, 20, 16, 30][:len(cols)],
                        ncols=len(cols) + 1)
        book.header(ws, 6, 2, cols)
        for i in range(40):
            r = 7 + i
            row = rows[i] if i < len(rows) else [None] * 6
            for j in range(len(cols)):
                v = row[j]
                fmt = book.date if isinstance(v, dt.date) or "date" in cols[j].lower() or "updated" in cols[j].lower() \
                    else (book.cur0 if ("balance" in cols[j].lower() or "premium" in cols[j].lower()
                                        or cols[j] == "Amount") else None)
                book.inp(ws, r, 2 + j, v, fmt)
        if title == "Bills":
            book.header(ws, 6, 8, ["Per month"])
            ws.column_dimensions["H"].width = 14
            for i in range(40):
                r = 7 + i
                book.calc(ws, r, 8, f'=IF(D{r}="","",D{r}*IF(E{r}="Yearly",1/12,IF(E{r}="Quarterly",1/3,'
                                    f'IF(E{r}="Biweekly",26/12,IF(E{r}="Weekly",52/12,1)))))', book.cur0)
            book.dv_list(ws, "E7:E46", ["Monthly", "Biweekly", "Weekly", "Quarterly", "Yearly"])
            book.dv_list(ws, "G7:G46", ["Yes", "No"])
        ws.freeze_panes = "A7"
    wsum = book.sheet("Summary", "Binder Summary", "Totals from every section",
                      desc="Totals and upcoming renewals.", widths=[30, 16], ncols=6)
    book.kpi(wsum, 6, 2, "Accounts listed", f"=COUNTA({RNG('Accounts', 2, 7, 2, 46)})", book.num)
    book.kpi(wsum, 6, 4, "Approx. balances", f"=SUM({RNG('Accounts', 6, 7, 6, 46)})", book.cur0)
    book.kpi(wsum, 9, 2, "Insurance premiums / yr", f"=SUM({RNG('Insurance', 6, 7, 6, 46)})", book.cur0)
    book.kpi(wsum, 9, 4, "Renewals in next 60 days",
             f'=COUNTIFS({RNG("Insurance", 5, 7, 5, 46)},">="&TODAY(),{RNG("Insurance", 5, 7, 5, 46)},"<="&(TODAY()+60))',
             book.num)
    book.cf_cell(wsum, "D10", "greaterThan", [0], CLAY)
    if "Bills" in book.wb.sheetnames:
        book.kpi(wsum, 6, 6, "Recurring bills / month", f"=SUM({RNG('Bills', 8, 7, 8, 46)})", book.cur0)
    book.note(wsum, 12, 2, "Never store passwords or full account numbers here; note where they're kept instead.")
    book.header(wsum, 14, 2, ["Policy type", "Premium"])
    for i, t in enumerate(["Home", "Auto", "Term life"]):
        book.inp(wsum, 15 + i, 2, t)
        book.calc(wsum, 15 + i, 3, f"=SUMIF({RNG('Insurance', 3, 7, 3, 46)},B{15 + i},{RNG('Insurance', 6, 7, 6, 46)})", book.cur0)
    book.bar_chart(wsum, "E14", Reference(wsum, min_col=2, min_row=15, max_row=17), [(wsum, 3, 14, 17)],
                   "Premiums by policy type", w=12, h=7, colors=[OAK], numfmt=book.cur0)
    return [("Fill one section at a time", "Start with Accounts, then Insurance, "
                                           + ("Bills, " if "Bills" in book.wb.sheetnames else "") + "Contacts and Documents."),
            ("Record locations only", "Write where logins and papers are kept, never passwords."),
            ("Share it", "Tell your partner or executor where this file lives."),
            ("Review yearly", "Summary flags insurance renewals coming up in the next 60 days.")]
