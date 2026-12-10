"""savings_goal archetype: goals + contribution log + dashboard + optional savings challenge."""
import datetime as dt

from openpyxl.chart import Reference
from openpyxl.styles import Alignment

from kit import (CL, CLAY, CLAY_TINT, LINE, MOSS, MOSS_TINT, OAK, OAK_TINT, PAPER, Book, R, RNG,
                 as_list, font, pick, solid)

GOAL_ROWS = 12
LOG_ROWS = 300


def default_goals(region):
    if region["key"] == "CA":
        return ["Emergency fund", "Vacation", "New car", "Home down payment (FHSA)", "Holiday gifts",
                "Wedding"]
    return ["Emergency fund", "Vacation", "New car", "Home down payment", "Holiday gifts", "Wedding"]


TARGETS = {"emergency": 15000, "vacation": 4500, "travel": 4500, "car": 12000, "down payment": 40000,
           "house": 40000, "home": 40000, "holiday": 1500, "christmas": 1500, "gift": 1200,
           "wedding": 20000, "baby": 6000, "education": 10000, "tuition": 10000, "laptop": 2200,
           "computer": 2200, "renovation": 15000, "furniture": 3000, "sinking": 2400, "pet": 2000,
           "fhsa": 40000, "retire": 50000, "maintenance": 3000, "repair": 2000, "annual fee": 600,
           "medical": 1500, "school": 800, "insurance": 1800, "property tax": 4000, "dental": 1200,
           "cottage": 25000, "rv": 30000, "boat": 20000, "kids": 2000, "back to school": 800}


def target_for(name):
    n = name.lower()
    best = None
    for k in TARGETS:
        if k in n and (best is None or len(k) > len(best)):
            best = k
    return TARGETS[best] if best else 3000


def build(book: Book):
    p = book.params
    goals = as_list(p.get("goals"), default_goals(book.region))[:GOAL_ROWS]
    challenge = pick(p.get("challenge_type") or p.get("challenge"),
                     ["none", "52_week", "100_envelope", "no_spend"], "none")
    raw = str(p.get("challenge_type") or "").lower()
    direction, weeks_label = "Ascending", "52-Week"
    if raw.startswith("52") or raw in ("multi", "round_up"):
        challenge = "52_week"
    elif raw.startswith("100") or raw in ("dice_or_grid", "365_day_penny"):
        challenge = "100_envelope"
    elif raw.startswith("reverse"):
        challenge, direction = "52_week", "Descending"
    elif raw in ("fixed_amount", "26_biweekly"):
        challenge, direction = "52_week", "Fixed"
    book._challenge_direction = direction
    rng = book.rng
    G, C, D = "Goals", "Contributions", "Dashboard"

    # ------------------------------------------------------------- Goals
    ws = book.sheet(G, "Savings Goals", "What you're saving for, and what it takes each month",
                    desc="Your goals: target, deadline, and how much to set aside each month.",
                    widths=[26, 13, 13, 13, 13, 13, 13, 10, 10, 13, 13, 12], ncols=13)
    book.label(ws, 6, 2, "Today", color=OAK, size=9)
    book.calc(ws, 6, 3, "=TODAY()", book.date, border=False)
    book.header(ws, 8, 2, ["Goal", "Target", "Starting balance", "Target date", "Planned / month",
                           "Contributed", "Saved", "Progress", "Months left", "Needed / month",
                           "Still to save", "Status"])
    g0, gN = 9, 9 + GOAL_ROWS - 1
    goal_list = RNG(G, 2, g0, 2, gN)
    logR = lambda c: RNG(C, c, 7, c, 6 + LOG_ROWS)
    for i in range(GOAL_ROWS):
        r = g0 + i
        has = i < len(goals)
        tgt = target_for(goals[i]) if has else None
        start = round(tgt * rng.uniform(0.05, 0.35), -1) if has else None
        months = rng.choice([8, 12, 18, 24, 36]) if has else None
        tdate = dt.date(book.anchor.year + (book.anchor.month - 1 + months) // 12,
                        (book.anchor.month - 1 + months) % 12 + 1, 1) if has else None
        planned = round((tgt - start) / months * rng.uniform(0.8, 1.2), -1) if has else None
        book.inp(ws, r, 2, goals[i] if has else None)
        book.inp(ws, r, 3, tgt, book.cur0)
        book.inp(ws, r, 4, start, book.cur0)
        book.inp(ws, r, 5, tdate, book.month)
        book.inp(ws, r, 6, planned, book.cur0)
        book.calc(ws, r, 7, f'=IF(B{r}="","",SUMIFS({logR(4)},{logR(3)},B{r}))', book.cur0)
        book.calc(ws, r, 8, f'=IF(B{r}="","",D{r}+G{r})', book.cur0, bold=True)
        book.calc(ws, r, 9, f'=IF(OR(B{r}="",C{r}=0),"",MIN(1,H{r}/C{r}))', book.pct0, align="center")
        book.calc(ws, r, 10, f'=IF(OR(B{r}="",E{r}=""),"",MAX(1,(YEAR(E{r})-YEAR($C$6))*12+MONTH(E{r})-MONTH($C$6)))',
                  book.num, align="center")
        book.calc(ws, r, 11, f'=IF(OR(B{r}="",J{r}=""),"",MAX(0,C{r}-H{r})/J{r})', book.cur0)
        book.calc(ws, r, 12, f'=IF(B{r}="","",MAX(0,C{r}-H{r}))', book.cur0)
        book.calc(ws, r, 13, f'=IF(B{r}="","",IF(H{r}>=C{r},"Funded",IF(F{r}="","",'
                             f'IF(F{r}>=K{r},"On track","Behind"))))', align="center")
    book.cf_status(ws, f"M{g0}:M{gN}", f"$M{g0}", good=("On track", "Funded"), bad=("Behind",))
    book.label(ws, gN + 1, 2, "Total", bold=True)
    for c, fmt in ((3, book.cur0), (4, book.cur0), (6, book.cur0), (7, book.cur0), (8, book.cur0),
                   (11, book.cur0), (12, book.cur0)):
        book.total(ws, gN + 1, c, f"=SUM({CL(c)}{g0}:{CL(c)}{gN})", fmt)
    book.total(ws, gN + 1, 9, f"=IF(C{gN + 1}=0,0,H{gN + 1}/C{gN + 1})", book.pct0)
    book.note(ws, gN + 3, 2, "Status compares 'Planned / month' to what you need each month to hit "
                             "the target date.")
    ws.freeze_panes = "A9"

    # ------------------------------------------------------------- Contributions
    wc = book.sheet(C, "Contributions", "Every deposit toward a goal",
                    desc="Log each deposit and which goal it was for.", widths=[14, 26, 14, 30],
                    ncols=6)
    book.header(wc, 6, 2, ["Date", "Goal", "Amount", "Note"])
    rows = []
    for m in range(3):
        for i, gname in enumerate(goals[:6]):
            if rng.random() < 0.8:
                d = book.anchor + dt.timedelta(days=30 * m + rng.randint(0, 27))
                amt = round(target_for(gname) / rng.choice([18, 24, 30, 36]), -1)
                rows.append((d, gname, amt))
    rows.sort()
    for i in range(LOG_ROWS):
        r = 7 + i
        row = rows[i] if i < len(rows) else (None, None, None)
        book.inp(wc, r, 2, row[0], book.date)
        book.inp(wc, r, 3, row[1])
        book.inp(wc, r, 4, row[2], book.cur)
        book.inp(wc, r, 5)
    book.dv_list(wc, f"C7:C{6 + LOG_ROWS}", goal_list)
    book.dv_number(wc, f"D7:D{6 + LOG_ROWS}")
    wc.freeze_panes = "A7"

    # ------------------------------------------------------------- Dashboard
    wd = book.sheet(D, "Savings Dashboard", "Progress across every goal",
                    desc="Overall progress and a saved-vs-remaining chart for each goal.",
                    widths=[24, 14, 14, 14, 14, 14, 14, 14], ncols=10)
    book.kpi(wd, 6, 2, "Saved so far", f"={R(G, 8, gN + 1)}", book.cur0)
    book.kpi(wd, 6, 4, "Total targets", f"={R(G, 3, gN + 1)}", book.cur0)
    book.kpi(wd, 6, 6, "Overall progress", f"={R(G, 9, gN + 1)}", book.pct0)
    book.kpi(wd, 6, 8, "Goals funded", f'=COUNTIF({RNG(G, 13, g0, 13, gN)},"Funded")&" of "&'
                                       f'COUNTA({goal_list})', None)
    t0 = 30
    book.header(wd, t0, 2, ["Goal", "Saved", "Still to save", "Progress", "Status"])
    n = max(1, len(goals))
    for i in range(GOAL_ROWS):
        r = t0 + 1 + i
        gr = g0 + i
        book.calc(wd, r, 2, f'=IF({R(G, 2, gr)}="","",{R(G, 2, gr)})')
        book.calc(wd, r, 3, f'=IF(B{r}="","",{R(G, 8, gr)})', book.cur0)
        book.calc(wd, r, 4, f'=IF(B{r}="","",{R(G, 12, gr)})', book.cur0)
        book.calc(wd, r, 5, f'=IF(B{r}="","",{R(G, 9, gr)})', book.pct0, align="center")
        book.calc(wd, r, 6, f'=IF(B{r}="","",{R(G, 13, gr)})', align="center")
    book.cf_status(wd, f"F{t0 + 1}:F{t0 + GOAL_ROWS}", f"$F{t0 + 1}", good=("On track", "Funded"),
                   bad=("Behind",))
    book.bar_chart(wd, "B10", Reference(wd, min_col=2, min_row=t0 + 1, max_row=t0 + n),
                   [(wd, 3, t0, t0 + n), (wd, 4, t0, t0 + n)], "Saved vs still to save", w=24, h=9.5,
                   horizontal=True, stacked=True, colors=[MOSS, "DCD5C7"], numfmt=book.cur0)
    wd.freeze_panes = "A6"

    steps = [
        ("Name your goals", "On Goals, list what you're saving for, the target amount and date."),
        ("Plan a monthly amount", "Type what you can set aside each month; Status shows if it's enough."),
        ("Log deposits", "Add each deposit on Contributions and pick the goal from the dropdown."),
        ("Watch progress", "The Dashboard fills in as you save. Moss = on track, Clay = behind."),
    ]
    from archetypes import savings_extras
    extra = savings_extras.extras(book, g0)
    if extra:
        steps = [steps[0]] + extra[:1] + steps[2:]
    if challenge != "none":
        _challenge(book, challenge)
        steps[3] = ("Play the challenge", "Mark each completed step on the Challenge sheet with ✓ "
                                          "and watch the total grow.")
    book.build_start(steps)
    return book


def _challenge(book, kind):
    rng = book.rng
    CH = "Challenge"
    if kind == "52_week":
        ws = book.sheet(CH, "52-Week Savings Challenge", "Save a little more each week",
                        desc="Week-by-week challenge. Mark ✓ when you make each deposit.",
                        widths=[8, 14, 12, 10, 14, 3, 26, 14], ncols=9)
        book.input_block(ws, 6, 7, [("Starting amount (week 1)", 50 if getattr(book, "_challenge_direction", "") == "Fixed" else 5,
                                     book.cur),
                                    ("Direction", getattr(book, "_challenge_direction", "Ascending"), None),
                                    ("Challenge start", book.anchor, book.date)])
        ws.column_dimensions["G"].width = 26
        book.dv_list(ws, "H7", ["Ascending", "Descending", "Fixed"], strict=True)
        book.header(ws, 6, 2, ["Week", "Week of", "Deposit", "Done", "Saved to date"])
        for i in range(52):
            r = 7 + i
            book.calc(ws, r, 2, i + 1, align="center")
            book.calc(ws, r, 3, f"=$H$8+7*(B{r}-1)", book.date)
            book.calc(ws, r, 4, f'=$H$6*IF($H$7="Descending",53-B{r},IF($H$7="Fixed",1,B{r}))', book.cur)
            book.inp(ws, r, 5, "✓" if i < 9 else None, align="center")
            book.calc(ws, r, 6, f'=SUMIF($E$7:E{r},"✓",$D$7:D{r})', book.cur)
        book.dv_list(ws, "E7:E58", ["✓"])
        book.cf_expr(ws, "B7:F58", '$E7="✓"', MOSS, "E3EBE3")
        book.kpi(ws, 11, 7, "Challenge total", "=SUM(D7:D58)", book.cur0)
        book.kpi(ws, 14, 7, "Saved so far", "=SUMIF(E7:E58,\"✓\",D7:D58)", book.cur0)
        book.kpi(ws, 17, 7, "Weeks done", "=COUNTIF(E7:E58,\"✓\")&\" / 52\"", None)
        ws.freeze_panes = "A7"
        book.line_chart(ws, "G21", Reference(ws, min_col=2, min_row=7, max_row=58),
                        [(ws, 6, 6, 58)], "Saved to date", w=12, h=7, colors=[MOSS],
                        numfmt=book.cur0)
    elif kind == "100_envelope":
        ws = book.sheet(CH, "100 Envelope Challenge", "Pick an envelope, deposit its number",
                        desc="100 envelopes: fill each one and mark it ✓.",
                        widths=[7, 4] * 10 + [3, 22], ncols=22)
        book.label(ws, 6, 2, "Amount per envelope number", size=9, color=OAK)
        book.inp(ws, 6, 8, 1, book.cur)
        book.inp(ws, 6, 9)
        ws.merge_cells("H6:I6")
        ws.merge_cells("B6:F6")
        for rr in range(10):
            for cc in range(10):
                n = rr * 10 + cc + 1
                r, c = 8 + rr * 2, 2 + cc * 2
                amt = ws.cell(r, c, f"={n}*$H$6")
                amt.number_format = '"$"#,##0' if book.region["symbol"] == "$" else book.cur0
                amt.font = font(11, serif=True)
                amt.alignment = Alignment(horizontal="center", vertical="center")
                amt.border = __import__("openpyxl").styles.Border(
                    left=__import__("openpyxl").styles.Side(style="thin", color=LINE),
                    top=__import__("openpyxl").styles.Side(style="thin", color=LINE),
                    bottom=__import__("openpyxl").styles.Side(style="thin", color=LINE))
                lab = ws.cell(r + 1, c, f"#{n}")
                lab.font = font(7, color="9A917F")
                lab.alignment = Alignment(horizontal="center")
                book.inp(ws, r, c + 1, "✓" if rng.random() < 0.22 else None, align="center")
                book.cf_expr(ws, f"{CL(c)}{r}", f'{CL(c + 1)}{r}="✓"', MOSS, "E3EBE3", True)
            ws.row_dimensions[8 + rr * 2].height = 24
            ws.row_dimensions[9 + rr * 2].height = 11
        marks = "C8:U27"
        amts = "B8:T27"
        book.dv_list(ws, marks, ["✓"])
        book.kpi(ws, 7, 23, "Challenge total", "=SUMIF(B8:T27,\">0\")", book.cur0, span=1)
        book.kpi(ws, 11, 23, "Saved so far", f'=SUMIF({marks},"✓",{amts})', book.cur0, span=1)
        book.kpi(ws, 15, 23, "Envelopes filled", f'=COUNTIF({marks},"✓")&" / 100"', None, span=1)
        book.kpi(ws, 19, 23, "Progress", "=W12/W8", book.pct0, span=1)
        for rr in range(10):
            ws.row_dimensions[8 + rr * 2].height = 26
            ws.row_dimensions[9 + rr * 2].height = 13
        ws.column_dimensions["W"].width = 22
    else:  # no_spend
        ws = book.sheet(CH, "No-Spend Challenge", "Mark each day you spend nothing extra",
                        desc="A month calendar: ✓ for a no-spend day, ✗ if you spent.",
                        widths=[14] * 7 + [3, 26, 14], ncols=10)
        book.input_block(ws, 6, 9, [("Challenge month", book.anchor, book.month),
                                    ("Typical daily spend", 35, book.cur)])
        days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        book.header(ws, 8, 2, days, height=20)
        for w in range(6):
            for d in range(7):
                r, c = 9 + w * 2, 2 + d
                off = w * 7 + d
                cell = ws.cell(r, c, f'=IF(MONTH($J$6-WEEKDAY($J$6)+1+{off})=MONTH($J$6),'
                                     f'$J$6-WEEKDAY($J$6)+1+{off},"")')
                cell.number_format = "d"
                cell.font = font(9, color=OAK)
                cell.alignment = Alignment(horizontal="left", vertical="top", indent=1)
                mark = None
                a0 = book.anchor.replace(day=1)
                first_sun = a0 - dt.timedelta(days=(a0.weekday() + 1) % 7)
                day = first_sun + dt.timedelta(days=off)
                if day.month == a0.month and day.day <= 20:
                    mark = "✓" if rng.random() < 0.7 else "✗"
                book.inp(ws, r + 1, c, mark, align="center")
                ws.cell(r + 1, c).font = font(16, serif=True)
            ws.row_dimensions[9 + w * 2].height = 16
            ws.row_dimensions[10 + w * 2].height = 30
        grid = "B10:H20"
        book.cf_expr(ws, "B9:H20", 'B9="✓"', MOSS, MOSS_TINT, True)
        book.cf_expr(ws, "B9:H20", 'B9="✗"', CLAY, CLAY_TINT, True)
        book.dv_list(ws, "B10:H20", ["✓", "✗"])
        book.kpi(ws, 9, 9, "No-spend days", f'=COUNTIF({grid},"✓")', book.num)
        book.kpi(ws, 12, 9, "Spend days", f'=COUNTIF({grid},"✗")', book.num)
        book.kpi(ws, 15, 9, "Estimated saved", "=I10*J7", book.cur0)
        book.kpi(ws, 18, 9, "Success rate", '=IF(I10+I13=0,0,I10/(I10+I13))', book.pct0)
        # year log
        book.header(ws, 23, 2, ["Month", "No-spend days", "Saved"])
        for m in range(12):
            r = 24 + m
            book.calc(ws, r, 2, f"=DATE(YEAR($J$6),{m + 1},1)", book.month)
            book.inp(ws, r, 3, (book.rng.randint(8, 18) if m < 1 else None), book.num)
            book.calc(ws, r, 4, f'=IF(C{r}="","",C{r}*$J$7)', book.cur0)
        book.total(ws, 36, 2, "Year")
        book.total(ws, 36, 3, "=SUM(C24:C35)", book.num)
        book.total(ws, 36, 4, "=SUM(D24:D35)", book.cur0)
        book.bar_chart(ws, "F23", Reference(ws, min_col=2, min_row=24, max_row=35),
                       [(ws, 3, 23, 35)], "No-spend days by month", w=14, h=7, colors=[MOSS])
        book.note(ws, 22, 2, "Copy each month's total from the calendar into this table.")
