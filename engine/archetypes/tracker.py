"""tracker archetype: a typed log (columns from params) + summary dashboard with charts."""
import datetime as dt

from kit import CL, CLAY, MOSS, OAK, Book, Reference, R, RNG, as_list
from archetypes.common import merchants_for, typical_amount

ROWS = 400

PRESETS = {
    "subscription": (["Service", "Category", "Amount", "Frequency", "Next Renewal", "Payment Method",
                      "Keep?", "Notes"],
                     ["Streaming", "Music", "Software", "News & Magazines", "Fitness", "Cloud Storage",
                      "Gaming", "Memberships"]),
    "bill": (["Bill", "Category", "Due Date", "Amount", "Autopay?", "Status", "Notes"],
             ["Housing", "Utilities", "Phone & Internet", "Insurance", "Loans", "Subscriptions",
              "Childcare", "Other"]),
    "mileage": (["Date", "Purpose", "From", "To", "Distance", "Category", "Notes"],
                ["Business", "Client visit", "Medical", "Charity", "Personal"]),
    "income": (["Date", "Source", "Category", "Amount", "Paid?", "Notes"],
               ["Salary", "Freelance", "Side hustle", "Interest", "Dividends", "Gifts", "Other"]),
    "default": (["Date", "Description", "Category", "Amount", "Payment Method", "Notes"],
                ["Groceries", "Dining Out", "Transportation", "Shopping", "Entertainment", "Health",
                 "Household", "Personal Care", "Gifts", "Other"]),
}

STATUS = ["Paid", "Due", "Overdue", "Scheduled"]
FREQ = ["Weekly", "Bi-weekly", "Monthly", "Quarterly", "Semi-annually", "Annually"]
SUB_AMTS = {"Streaming": 17.99, "Music": 11.99, "Software": 14.99, "News & Magazines": 9.99,
            "Fitness": 39.0, "Cloud Storage": 3.99, "Gaming": 19.99, "Memberships": 120.0}


def col_type(name):
    n = name.lower().strip()
    if n.endswith("?") or any(k in n for k in ("autopay", "cancel", "done", "keep", "reimbursed",
                                                  "tax deductible", "receipt")):
        return "yesno"
    if any(k in n for k in ("frequency", "billing cycle", "cycle", "how often")):
        return "frequency"
    if "status" in n:
        return "status"
    if any(k in n for k in ("payment method", "paid with", "account", "card")):
        return "method"
    if any(k in n for k in ("category", "type", "group", "tag")):
        return "category"
    if any(k in n for k in ("date", "renewal", "due", "day", "when", "purchased", "start")):
        return "date"
    if any(k in n for k in ("rate", "apr", "%", "percent")):
        return "percent"
    if any(k in n for k in ("distance", "miles", "km", "kilomet", "qty", "quantity", "hours",
                            "units", "count", "odometer", "litres", "liters", "gallons")):
        return "number"
    if any(k in n for k in ("amount", "cost", "price", "value", "balance", "payment", "total",
                            "fee", "spent", "income", "paid", "budget", "earned", "refund", "$")):
        return "currency"
    return "text"


def build(book: Book):
    p = book.params
    nm = (book.name + " " + book.slug).lower()
    key = next((k for k in ("subscription", "bill", "mileage", "income") if k in nm), "default")
    preset_cols, preset_cats = PRESETS[key]
    cols = as_list(p.get("columns"), preset_cols)[:12]
    cats = as_list(p.get("categories"), preset_cats)[:40]
    types = [col_type(c) for c in cols]
    if "category" not in types:
        cols.insert(min(2, len(cols)), "Category")
        types.insert(min(2, len(types)), "category")
    if "currency" not in types and key != "mileage":
        cols.insert(min(3, len(cols)), "Amount")
        types.insert(min(3, len(types)), "currency")
    if "distance" in " ".join(cols).lower() and key == "mileage":
        idx = next(i for i, c in enumerate(cols) if "distance" in c.lower())
        cols[idx] = f"Distance ({book.region['distance']})"
    ci = types.index("category")
    ai = types.index("currency") if "currency" in types else None
    di = types.index("date") if "date" in types else None
    fi = types.index("frequency") if "frequency" in types else None
    num_i = types.index("number") if "number" in types else None

    # lists
    cat_rng = book.add_list("Categories", cats)
    methods = [book.region["chequing"], "Credit card", "Debit card", "Cash", "PayPal / e-transfer"
               if book.region["key"] == "CA" else "PayPal / Venmo"]
    lists = {"category": cat_rng, "status": book.add_list("Status", STATUS),
             "method": book.add_list("Payment methods", methods),
             "frequency": book.add_list("Frequencies", FREQ)}

    # ------------------------------------------------------------- Log
    LOG = "Log"
    title = book.name.replace(" Tracker", "").replace(" tracker", "")
    widths = []
    for t, c in zip(types, cols):
        widths.append({"date": 14, "currency": 14, "number": 12, "percent": 10, "yesno": 10,
                       "status": 12, "frequency": 14, "category": 20, "method": 18}.get(
            t, 32 if "note" in c.lower() else 26))
    extra = ["Monthly cost", "Annual cost"] if (fi is not None and ai is not None) else []
    if key == "mileage" and num_i is not None:
        extra = ["Deduction"]
    widths += [14] * len(extra)
    wl = book.sheet(LOG, f"{title} Log", "One row per entry; dropdowns keep categories consistent",
                    desc="Your log. Add one row per entry; pick from the dropdowns.", widths=widths,
                    ncols=len(cols) + len(extra) + 1)
    book.header(wl, 6, 2, cols + extra)
    r0, rN = 7, 7 + ROWS - 1
    samples = _samples(book, cols, types, cats, key)
    fmts = {"date": book.date, "currency": book.cur, "number": book.num1, "percent": book.pct}
    for i in range(ROWS):
        r = r0 + i
        row = samples[i] if i < len(samples) else [None] * len(cols)
        for j, t in enumerate(types):
            book.inp(wl, r, 2 + j, row[j], fmts.get(t), align="center" if t == "yesno" else None)
    for j, t in enumerate(types):
        col = CL(2 + j)
        sq = f"{col}{r0}:{col}{rN}"
        if t in lists:
            book.dv_list(wl, sq, lists[t])
        elif t == "yesno":
            book.dv_list(wl, sq, ["Yes", "No"])
        elif t in ("currency", "number"):
            book.dv_number(wl, sq)
        if t == "status":
            book.cf_expr(wl, sq, f'{col}{r0}="Overdue"', CLAY, "F4E2DA", True)
            book.cf_expr(wl, sq, f'{col}{r0}="Paid"', MOSS, "E3EBE3", True)
        if t == "yesno":
            book.cf_expr(wl, sq, f'{col}{r0}="No"', CLAY)
    ecol = 2 + len(cols)
    if extra and key != "mileage":
        A_, F_ = CL(2 + ai), CL(2 + fi)
        for i in range(ROWS):
            r = r0 + i
            book.calc(wl, r, ecol, f'=IF({A_}{r}="","",{A_}{r}*IF({F_}{r}="Weekly",52/12,'
                                   f'IF({F_}{r}="Bi-weekly",26/12,IF({F_}{r}="Quarterly",1/3,'
                                   f'IF({F_}{r}="Semi-annually",1/6,IF({F_}{r}="Annually",1/12,1))))))',
                      book.cur)
            book.calc(wl, r, ecol + 1, f'=IF({CL(ecol)}{r}="","",{CL(ecol)}{r}*12)', book.cur)
    if key == "mileage" and num_i is not None:
        book.label(wl, 4, ecol - 1, f"Rate per {book.region['distance']}", size=8, color=OAK,
                   align="right")
        book.inp(wl, 4, ecol, book.region["mileage_rate"], book.cur)
        book.label(wl, 4, ecol + 1, "example rate: update yearly", size=8, italic=True, color=CLAY)
        N_ = CL(2 + num_i)
        for i in range(ROWS):
            r = r0 + i
            book.calc(wl, r, ecol, f'=IF({N_}{r}="","",{N_}{r}*${CL(ecol)}$4)', book.cur)
    wl.freeze_panes = "A7"

    # ------------------------------------------------------------- Summary
    S = "Summary"
    ws = book.sheet(S, "Summary", "Totals by category and month",
                    desc="Totals by category and by month, with charts. Set the month to review.",
                    widths=[24, 12, 15, 12, 15, 15, 12, 3, 12, 15], ncols=11)
    catR = RNG(LOG, 2 + ci, r0, 2 + ci, rN)
    if key == "mileage" and num_i is not None:
        valR, vlabel, vfmt = RNG(LOG, ecol, r0, ecol, rN), "Deduction", book.cur
        distR = RNG(LOG, 2 + num_i, r0, 2 + num_i, rN)
    elif extra:
        valR, vlabel, vfmt = RNG(LOG, ecol, r0, ecol, rN), "Monthly cost", book.cur
    elif ai is not None:
        valR, vlabel, vfmt = RNG(LOG, 2 + ai, r0, 2 + ai, rN), cols[ai], book.cur
    else:
        valR = None
        vlabel, vfmt = "Entries", book.num
    firstR = RNG(LOG, 2, r0, 2, rN)
    dateR = RNG(LOG, 2 + di, r0, 2 + di, rN) if di is not None else None

    book.kpi(ws, 6, 2, "Entries", f"=COUNTA({firstR})", book.num)
    if valR:
        book.kpi(ws, 6, 4, f"Total {vlabel.lower()}", f"=SUM({valR})", book.cur0)
        if extra and key != "mileage":
            book.kpi(ws, 6, 6, "Per year", f"=SUM({RNG(LOG, ecol + 1, r0, ecol + 1, rN)})", book.cur0)
        else:
            book.kpi(ws, 6, 6, "Average entry", f"=IFERROR(AVERAGE({valR}),0)", book.cur)
    if key == "mileage" and num_i is not None:
        book.kpi(ws, 6, 9, f"Total {book.region['distance']}", f"=SUM({distR})", book.num, span=2)
    elif dateR:
        book.kpi(ws, 6, 9, "Month to review", None, book.month, span=2)
        book.inp(ws, 7, 9, book.anchor, book.month)

    h = 26
    track_month = dateR is not None and valR is not None and not (key == "mileage")
    hdr = ["Category", "Entries", vlabel, "Share"]
    if valR:
        hdr += ["Monthly limit", "This month" if track_month else "vs limit", "Status"]
    book.header(ws, h, 2, hdr)
    c0 = h + 1
    n = len(cats)
    cN = c0 + max(n, 12) - 1
    lims = {}
    for i in range(cN - c0 + 1):
        r = c0 + i
        book.calc(ws, r, 2, f'=IF({R("Lists", 2, 9 + i)}="","",{R("Lists", 2, 9 + i)})')
        book.calc(ws, r, 3, f'=IF(B{r}="","",COUNTIFS({catR},B{r}))', book.num, align="center")
        if valR:
            book.calc(ws, r, 4, f'=IF(B{r}="","",SUMIFS({valR},{catR},B{r}))', vfmt)
            book.calc(ws, r, 5, f'=IF(OR(B{r}="",$D${cN + 1}=0),"",D{r}/$D${cN + 1})', book.pct0)
            lim = None
            if i < n:
                lim = round(typical_amount(cats[i], 80) * (1.1 if key == "default" else 1.5), -1)
            book.inp(ws, r, 6, lim, book.cur0)
            if track_month:
                book.calc(ws, r, 7, f'=IF(B{r}="","",SUMIFS({valR},{catR},B{r},{dateR},">="&$I$7,'
                                    f'{dateR},"<="&EOMONTH($I$7,0)))', book.cur)
            else:
                book.calc(ws, r, 7, f'=IF(B{r}="","",D{r})', book.cur)
            book.calc(ws, r, 8, f'=IF(OR(B{r}="",F{r}=""),"",IF(G{r}>F{r},"Over","On track"))',
                      align="center")
        else:
            book.calc(ws, r, 4, f'=IF(B{r}="","",C{r})', book.num)
            book.calc(ws, r, 5, f'=IF(OR(B{r}="",$D${cN + 1}=0),"",D{r}/$D${cN + 1})', book.pct0)
    if valR:
        book.cf_status(ws, f"H{c0}:H{cN}", f"$H{c0}")
    book.label(ws, cN + 1, 2, "Total", bold=True)
    book.total(ws, cN + 1, 3, f"=SUM(C{c0}:C{cN})", book.num)
    book.total(ws, cN + 1, 4, f"=SUM(D{c0}:D{cN})", vfmt)
    book.bar_chart(ws, "B11", Reference(ws, min_col=2, min_row=c0, max_row=c0 + n - 1),
                   [(ws, 4, h, c0 + n - 1)], f"{vlabel} by category", w=15.5, h=7.5,
                   horizontal=True, numfmt=book.cur0 if valR else None)

    # months table
    if dateR and valR:
        m0 = h
        book.header(ws, m0, 10, ["Month", "Total"])
        for m in range(12):
            r = m0 + 1 + m
            book.calc(ws, r, 10, f"=DATE(YEAR($I$7),1,1)" if (m == 0 and track_month) else
                      (f"=DATE({book.anchor.year},1,1)" if m == 0 else f"=EDATE(J{r - 1},1)"), book.mon)
            book.calc(ws, r, 11, f'=SUMIFS({valR},{dateR},">="&J{r},{dateR},"<="&EOMONTH(J{r},0))', vfmt)
        book.total(ws, m0 + 13, 10, "Year")
        book.total(ws, m0 + 13, 11, f"=SUM(K{m0 + 1}:K{m0 + 12})", vfmt)
        book.bar_chart(ws, "I11", Reference(ws, min_col=10, min_row=m0 + 1, max_row=m0 + 12),
                       [(ws, 11, m0, m0 + 12)], f"{vlabel} by month", w=13, h=7.5,
                       colors=["8FA894"], numfmt=book.cur0)
        ws.column_dimensions["J"].width = 12
        ws.column_dimensions["K"].width = 15
    ws.freeze_panes = "A6"

    noun = {"subscription": "subscription", "bill": "bill", "mileage": "trip", "income": "payment"}.get(
        key, "entry")
    book.build_start([
        ("Tune your lists", "Open Lists and edit the categories (and other dropdowns) to match "
                            "your life."),
        (f"Log each {noun}", f"Add one row per {noun} on the Log sheet. Shaded cells only."),
        ("Set limits", "On Summary, type a monthly limit per category (optional) and choose the "
                       "month to review."),
        ("Read the Summary", "Totals, shares and charts update instantly. Clay flags anything over "
                             "its limit."),
    ])
    return book


def _samples(book, cols, types, cats, key):
    rng = book.rng
    n = {"subscription": 12, "bill": 14, "mileage": 26, "income": 18}.get(key, 34)
    rows = []
    span = 85 if key in ("default", "mileage", "income") else 28
    places = ["Home", "Office", "Client site", "Warehouse", "Clinic", "Downtown", "Airport"]
    used_services = set()
    for i in range(n):
        cat = cats[i % len(cats)] if key == "subscription" else rng.choice(cats)
        row = []
        d = book.anchor + dt.timedelta(days=rng.randint(0, span))
        for c, t in zip(cols, types):
            lc = c.lower()
            if t == "date":
                row.append(d)
            elif t == "currency":
                if key == "subscription":
                    v = SUB_AMTS.get(cat, rng.choice([7.99, 12.99, 15.0]))
                elif key == "bill":
                    v = round(typical_amount(cat, 140) * rng.uniform(0.8, 1.15), 2)
                elif key == "income":
                    v = round(rng.uniform(120, 2400), 2)
                else:
                    v = round(typical_amount(cat, 60) / rng.uniform(2.5, 6), 2)
                row.append(v)
            elif t == "category":
                row.append(cat)
            elif t == "status":
                row.append(rng.choice(STATUS[:2] * 3 + ["Overdue", "Scheduled"]))
            elif t == "frequency":
                row.append("Annually" if cat == "Memberships" else rng.choice(["Monthly"] * 5 + ["Annually"]))
            elif t == "method":
                row.append(rng.choice([book.region["chequing"], "Credit card", "Credit card", "Debit card"]))
            elif t == "yesno":
                row.append(rng.choice(["Yes", "Yes", "Yes", "No"]))
            elif t == "number":
                row.append(round(rng.uniform(4, 65), 1) if key == "mileage" else rng.randint(1, 4))
            elif t == "percent":
                row.append(round(rng.uniform(0.03, 0.22), 3))
            else:
                if "note" in lc:
                    row.append(None)
                elif lc in ("from",):
                    row.append("Home")
                elif lc in ("to",):
                    row.append(rng.choice(places[1:]))
                elif "purpose" in lc:
                    row.append(rng.choice(["Client meeting", "Supplies run", "Site visit", "Bank deposit",
                                           "Training"]))
                else:
                    names = merchants_for(cat) if key != "subscription" else [cat + " plan"]
                    nm = rng.choice(names)
                    if key == "subscription":
                        nm = {"Streaming": "StreamBox", "Music": "TuneWave", "Software": "PixelSuite",
                              "News & Magazines": "Daily Ledger", "Fitness": "Fit Club",
                              "Cloud Storage": "CloudSafe", "Gaming": "PlayVault",
                              "Memberships": "Warehouse Club"}.get(cat, nm)
                        if nm in used_services:
                            nm += " Plus"
                        used_services.add(nm)
                    row.append(nm)
        rows.append(row)
    if types and types[0] == "date":
        rows.sort(key=lambda r: r[0])
    return rows
