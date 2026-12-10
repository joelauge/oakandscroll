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
           "tire": 1200, "cottage": 25000, "rv": 30000, "boat": 20000, "kids": 2000, "back to school": 800}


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
    from archetypes import challenges as CH_
    cspec = CH_.spec_for(book)
    # goal rows that a challenge sheet sizes: {goal index: python total}
    linked = {}
    if cspec and cspec["kind"] == "pack":
        for i, (t, s_) in enumerate(CH_.pack_specs()):
            if CH_.py_total(s_):
                linked[i] = CH_.py_total(s_)
        goals = [t + " Challenge" for t, _ in CH_.pack_specs()]
    elif cspec and CH_.py_total(cspec):
        linked[0] = CH_.py_total(cspec)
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
        tgt = (linked[i] if i in linked else target_for(goals[i])) if has else None
        start = (0 if i in linked else round(tgt * rng.uniform(0.05, 0.35), -1)) if has else None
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
    if cspec:
        built = CH_.build(book, cspec)
        steps[3] = built[-1]["step"] if cspec["kind"] == "pack" else built[0]["step"]
        for i, o in enumerate(built):
            gi = i if cspec["kind"] == "pack" else 0
            if o.get("total") and gi in linked:
                book.inp(ws, g0 + gi, 3, f"={o['total']}", book.cur0)
        if linked:
            book.note(ws, gN + 4, 2, "A challenge goal's target is linked to its challenge sheet total; type over it "
                                     "to set your own.")
    book.build_start(steps)
    return book

