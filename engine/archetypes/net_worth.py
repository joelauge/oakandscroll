"""net_worth archetype: accounts x 12 monthly snapshots, class breakdown, charts."""
from openpyxl.chart import Reference, Series

from kit import CL, CLAY, MOSS, OAK, Book, R, RNG, as_list

ACCT_ROWS = 30


ASSET_VALUES = [(("home", "house", "real estate", "property", "maison", "casa", "propiedad"), 520000),
                (("vehicle", "car", "auto", "véhicule", "vehículo"), 18000),
                (("livestock", "equipment", "quota", "land", "farm"), 180000),
                (("business", "equity", "retained", "partner"), 90000),
                (("rrsp", "401", "ira", "pension", "rrif", "retire", "tax-deferred", "workplace", "reer"), 72000),
                (("tfsa", "roth", "isa", "tax-free", "celi"), 36000),
                (("resp", "529", "education", "reee"), 21000),
                (("fhsa", "hsa", "celiapp"), 8500),
                (("cash", "chequing", "checking", "savings", "bank", "bucket", "reserve", "épargne", "ahorro"), 14000),
                (("annuit", "invest", "brokerage", "non-registered", "taxable", "placement", "inversion"), 42000)]
LIAB_VALUES = [(("mortgage", "hypoth", "hipoteca"), 380000), (("heloc", "line of credit", "marge"), 14000),
               (("card", "carte", "tarjeta"), 3200), (("car", "auto", "vehicle"), 14500),
               (("student", "étudiant", "estudiant"), 18000),
               (("business", "farm", "operating", "equipment"), 85000)]


def _value(name, table, default):
    n = name.lower()
    for keys, v in table:
        if any(k in n for k in keys):
            return v
    return default


def sample_accounts(region, assets, liabs):
    """One sample account per class, so samples always line up with the catalog's class list."""
    out = []
    for cls in assets[:12]:
        out.append((cls, "Asset", cls, _value(cls, ASSET_VALUES, 15000)))
    for cls in liabs[:8]:
        if "other" in cls.lower() and len(liabs) > 2:
            continue
        out.append((cls, "Liability", cls, _value(cls, LIAB_VALUES, 8000)))
    return out


SYN = {
    "home": ("real estate", "property", "house", "home"), "vehicle": ("vehicle", "car", "auto"),
    "cash": ("cash", "bank", "chequing", "checking", "savings"),
    "tfsa": ("tfsa", "tax-free", "registered", "investment"), "rrsp": ("rrsp", "retire", "registered", "pension"),
    "fhsa": ("fhsa", "registered", "investment"), "resp": ("resp", "education", "registered", "investment"),
    "401": ("401", "retire", "pension"), "ira": ("ira", "retire"), "hsa": ("hsa", "health", "investment"),
    "529": ("529", "education", "college", "investment"), "brokerage": ("brokerage", "taxable", "investment"),
    "non-registered": ("non-registered", "taxable", "investment"), "pension": ("pension", "retire"),
    "mortgage": ("mortgage", "home loan"), "credit card": ("credit card", "card"),
    "car loan": ("car", "auto", "vehicle"), "auto loan": ("auto", "car", "vehicle"),
    "student": ("student",), "line of credit": ("line of credit", "heloc", "loc"),
}


def _closest(cls, options):
    c = cls.lower()
    for key, words in SYN.items():
        if key in c:
            for w in words:
                for o in options:
                    if w in o.lower():
                        return o
    for o in options:
        if any(w in o.lower() for w in c.replace("/", " ").split() if len(w) > 2):
            return o
    for o in options:
        if "other" in o.lower():
            return o
    return options[-1] if options else cls


def _combo_list(book):
    """Auto-built dropdown = asset classes followed by liability classes (no gaps)."""
    from kit import font
    wl = book.lists()
    c = book._lists_next_col
    book._lists_next_col += 2
    wl.column_dimensions[CL(c)].width = 26
    book.header(wl, 8, c, ["Class dropdown (auto)"])
    for i in range(35):
        r = 9 + i
        book.calc(wl, r, c, f'=IF(ROW()-8<=COUNTA($B$9:$B$28),INDEX($B$9:$B$28,ROW()-8),'
                            f'IFERROR(INDEX($D$9:$D$23,ROW()-8-COUNTA($B$9:$B$28)),""))')
    return RNG("Lists", c, 9, c, 43)


def build(book: Book):
    reg = book.region
    assets = as_list(book.params.get("asset_classes"), reg["asset_classes"])[:15]
    liabs = as_list(book.params.get("liability_classes"), reg["liability_classes"])[:10]
    rng = book.rng
    B, D = "Balances", "Dashboard"
    cls_rng = book.add_list("Asset classes", assets, 20)
    lia_rng = book.add_list("Liability classes", liabs, 15)
    combo = _combo_list(book)

    ws = book.sheet(B, "Balances", "One column per month; update on the same day each month",
                    desc="Every account and its balance, month by month.",
                    widths=[28, 11, 22] + [11.5] * 12, ncols=15)
    book.label(ws, 6, 2, "Year starting", color=OAK, size=9)
    book.inp(ws, 6, 3, book.anchor, book.month)
    book.header(ws, 8, 2, ["Account", "Type", "Class"] + [""] * 12)
    for m in range(12):
        c = 5 + m
        f = "=$C$6" if m == 0 else f"=EDATE({CL(c - 1)}8,1)"
        ws.cell(8, c, f).number_format = book.mon
    a0, aN = 9, 9 + ACCT_ROWS - 1
    accts = sample_accounts(reg, assets, liabs)
    for i in range(ACCT_ROWS):
        r = a0 + i
        acc = accts[i] if i < len(accts) else None
        book.inp(ws, r, 2, acc[0] if acc else None)
        book.inp(ws, r, 3, acc[1] if acc else None, align="center")
        book.inp(ws, r, 4, acc[2] if acc else None)
        bal = acc[3] if acc else None
        for m in range(12):
            v = None
            if acc:
                if acc[1] == "Asset":
                    drift = 1 + (0.012 if acc[2] not in ("Home", "Vehicle", "Cash") else 0.002)
                    if acc[2] == "Vehicle":
                        drift = 0.99
                    v = round(bal * (drift ** m) * rng.uniform(0.985, 1.015), -1)
                else:
                    v = round(max(0, bal * (1 - (0.008 if "ort" in acc[0] else 0.06) * m)), -1)
            book.inp(ws, r, 5 + m, v, book.cur0)
    book.dv_list(ws, f"C{a0}:C{aN}", ["Asset", "Liability"], strict=True)
    book.dv_list(ws, f"D{a0}:D{aN}", combo)
    book.dv_number(ws, f"E{a0}:P{aN}")
    book.cf_expr(ws, f"B{a0}:P{aN}", f'$C{a0}="Liability"', CLAY)
    t = aN + 1
    labels = ["Total assets", "Total liabilities", "Net worth", "Change vs last month"]
    for i, lab in enumerate(labels):
        book.label(ws, t + i, 2, lab, bold=True, serif=(i == 2))
    for m in range(12):
        c = 5 + m
        L = CL(c)
        book.total(ws, t, c, f'=SUMIF($C${a0}:$C${aN},"Asset",{L}{a0}:{L}{aN})', book.cur0)
        book.calc(ws, t + 1, c, f'=SUMIF($C${a0}:$C${aN},"Liability",{L}{a0}:{L}{aN})', book.cur0)
        book.total(ws, t + 2, c, f"={L}{t}-{L}{t + 1}", book.cur0)
        book.calc(ws, t + 3, c, "" if m == 0 else f'=IF({L}{t}=0,"",{L}{t + 2}-{CL(c - 1)}{t + 2})',
                  book.cur0)
    book.cf_signed(ws, f"F{t + 3}:P{t + 3}")
    ws.freeze_panes = "E9"
    tot_a, tot_l, nw = t, t + 1, t + 2

    # ------------------------------------------------------------- Dashboard
    wd = book.sheet(D, "Net Worth Dashboard", "Where you stand, and how it's trending",
                    desc="Latest net worth, change since the start of the year, breakdown by class "
                         "and a monthly trend chart.", widths=[26, 14, 12, 3, 24, 18, 10, 3, 14], ncols=10)
    latest = f'MAX(1,COUNTIF({RNG(B, 5, tot_a, 16, tot_a)},">0"))'
    book.label(wd, 9, 2, "Latest month with data", size=9, color=OAK)
    book.calc(wd, 9, 3, f"={latest}", book.num, align="center")
    book.calc(wd, 9, 4, f"=INDEX({RNG(B, 5, 8, 16, 8)},1,C9)", book.month, color=OAK)
    idx = lambda row: f"INDEX({RNG(B, 5, row, 16, row)},1,$C$9)"
    book.kpi(wd, 6, 2, "Net worth", f"={idx(nw)}", book.cur0)
    book.kpi(wd, 6, 5, "Assets", f"={idx(tot_a)}", book.cur0)
    book.kpi(wd, 6, 7, "Liabilities", f"={idx(tot_l)}", book.cur0, span=1)
    book.kpi(wd, 6, 9, "Change this year", f"=B7-{R(B, 5, nw)}", book.cur0, span=1)
    book.cf_cell(wd, "I7", "lessThan", [0], CLAY)
    book.cf_cell(wd, "I7", "greaterThan", [0], MOSS)
    wd.column_dimensions["I"].width = 18
    wd.column_dimensions["G"].width = 18

    # breakdowns
    k0 = 30
    book.header(wd, k0, 2, ["Asset class", "Balance", "Share"])
    col = f"INDEX({RNG(B, 5, a0, 16, aN)},0,$C$9)"
    for i in range(len(assets)):
        r = k0 + 1 + i
        book.calc(wd, r, 2, f"={R('Lists', 2, 9 + i)}")
        book.calc(wd, r, 3, f'=SUMIFS({col},{RNG(B, 3, a0, 3, aN)},"Asset",{RNG(B, 4, a0, 4, aN)},B{r})',
                  book.cur0)
        book.calc(wd, r, 4, f"=IF($E$7=0,0,C{r}/$E$7)", book.pct0)
    book.header(wd, k0, 6, ["Liability class", "Balance", "Share"])
    for i in range(len(liabs)):
        r = k0 + 1 + i
        book.calc(wd, r, 6, f"={R('Lists', 4, 9 + i)}")
        book.calc(wd, r, 7, f'=SUMIFS({col},{RNG(B, 3, a0, 3, aN)},"Liability",{RNG(B, 4, a0, 4, aN)},F{r})',
                  book.cur0)
        book.calc(wd, r, 8, f"=IF($G$7=0,0,G{r}/$G$7)", book.pct0)
    wd.column_dimensions["F"].width = 24
    # trend table
    tr = k0
    book.header(wd, tr, 10, ["Month", "Net worth"])
    for m in range(12):
        r = tr + 1 + m
        book.calc(wd, r, 10, f"={R(B, 5 + m, 8)}", book.mon)
        book.calc(wd, r, 11, f"={R(B, 5 + m, nw)}", book.cur0)
    wd.column_dimensions["J"].width = 10
    wd.column_dimensions["K"].width = 14
    book.bar_chart(wd, "B11", Reference(wd, min_col=10, min_row=tr + 1, max_row=tr + 12),
                   [(wd, 11, tr, tr + 12)], "Net worth by month", w=15, h=9, colors=[MOSS],
                   numfmt=book.cur0)
    book.pie_chart(wd, "G11", Reference(wd, min_col=2, min_row=k0 + 1, max_row=k0 + len(assets)),
                   Reference(wd, min_col=3, min_row=k0, max_row=k0 + len(assets)), "Assets by class",
                   w=13, h=9, n=len(assets))
    wd.freeze_panes = "A6"
    book.build_start([
        ("List your accounts", "On Balances, add every account: savings, investments, property, "
                               "loans and cards. Mark each as Asset or Liability."),
        ("Pick a class", "Choose a class for each account (edit the class lists on Lists)."),
        ("Update monthly", "Once a month, type each balance into that month's column."),
        ("Read the trend", "The Dashboard shows your latest net worth, the change this year and "
                           "where your money sits."),
    ], tips=[("Debts", "Enter loan and card balances as positive numbers; the Type column makes "
                       "them count against you.")])
    return book
