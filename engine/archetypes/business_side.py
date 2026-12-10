"""business_side archetype: income + expense logs, mileage, monthly P&L and dashboard."""
import datetime as dt

from openpyxl.chart import Reference, Series

from kit import CL, CLAY, MOSS, OAK, Book, R, RNG, as_list

ROWS = 400

CATS_CA = ["Advertising", "Meals & entertainment (50%)", "Insurance", "Interest & bank charges",
           "Business taxes, licences & memberships", "Office expenses", "Supplies",
           "Legal, accounting & professional fees", "Rent", "Repairs & maintenance", "Travel",
           "Telephone & utilities", "Software & subscriptions", "Platform & payment fees",
           "Business-use-of-home", "Other"]
CATS_US = ["Advertising", "Car & truck", "Commissions & fees", "Contract labor", "Insurance",
           "Interest", "Legal & professional", "Office expense", "Rent or lease", "Repairs & maintenance",
           "Supplies", "Taxes & licenses", "Travel", "Meals (50%)", "Utilities",
           "Software & subscriptions", "Home office", "Other"]
CATS_RENTAL = ["Mortgage interest", "Property tax", "Insurance", "Repairs & maintenance", "Utilities",
               "Property management", "Condo / HOA fees", "Advertising", "Legal & professional",
               "Supplies", "Travel", "Other"]

KINDS = {
    "rental": (["Rent", "Parking", "Laundry", "Late fees", "Other"], "Tenant / unit"),
    "shop": (["Etsy", "Own website", "Markets & fairs", "Wholesale", "Other"], "Order / customer"),
    "creator": (["Sponsorships", "Ad revenue", "Affiliate", "Memberships", "Merch", "Other"], "Brand / platform"),
    "freelance": (["Client project", "Retainer", "Consulting", "Workshop", "Other"], "Client"),
}


def build(book: Book):
    kind_raw = str(book.params.get("kind") or "").lower()
    text = kind_raw + " " + (book.name + " " + book.slug).lower()
    if any(k in text for k in ("rental", "landlord", "property", "airbnb", "tenant")):
        kind = "rental"
    elif any(k in text for k in ("etsy", "shop", "resell", "store", "craft", "product", "seller")):
        kind = "shop"
    elif any(k in text for k in ("creator", "youtube", "influenc", "podcast", "content")):
        kind = "creator"
    else:
        kind = "freelance"
    reg = book.region
    ca = reg["key"] == "CA"
    channels, who = KINDS[kind]
    cats = CATS_RENTAL if kind == "rental" else (CATS_CA if ca else CATS_US)
    cats = as_list(book.params.get("categories"), cats)[:24]
    rng = book.rng
    I, E, M, P, D = "Income", "Expenses", "Mileage", "P&L", "Dashboard"
    ch_rng = book.add_list("Income channels", channels)
    cat_rng = book.add_list("Expense categories", cats)

    # ------------------------------------------------------------- Income
    wi = book.sheet(I, "Income", "Every sale, invoice or rent payment",
                    desc="Log every payment received, with fees and " + reg["sales_tax"] + " collected.",
                    widths=[13, 22, 26, 18, 13, 11, 13, 13, 9], ncols=10)
    book.header(wi, 6, 2, ["Date", who, "Description", "Channel", "Gross", "Fees",
                           f"{reg['sales_tax']} collected", "Net", "Paid?"])
    i0, iN = 7, 7 + ROWS - 1
    inc = []
    clients = ["Northwind Studio", "Bluebird Bakery", "Harbour Dental", "Pine & Co.", "Atlas Outfitters",
               "Kettle Café", "Summit Realty"]
    for m in range(6):
        if kind == "rental":
            for u in ("Unit A", "Unit B"):
                inc.append((dt.date(book.anchor.year, m + 1, 1), u, "Monthly rent", "Rent",
                            1850.0 if u == "Unit A" else 1650.0, 0.0, None, "Yes"))
            if m % 2 == 0:
                inc.append((dt.date(book.anchor.year, m + 1, 3), "Unit A", "Parking spot", "Parking", 75.0, 0.0, None, "Yes"))
        else:
            for _ in range(rng.randint(3, 6)):
                ch = rng.choice(channels[:-1])
                gross = round(rng.uniform(60, 320) if kind == "shop" else rng.uniform(450, 2600), 2)
                fees = round(gross * (0.095 if ch == "Etsy" else 0.03 if kind == "shop" else 0.029), 2)
                tax = round(gross * 0.13, 2) if (ca and kind == "freelance") else None
                nm = rng.choice(clients) if kind != "shop" else f"Order #{rng.randint(1000, 9999)}"
                desc = {"shop": "Product sale", "creator": "Campaign", "freelance": "Invoice"}[kind]
                inc.append((dt.date(book.anchor.year, m + 1, rng.randint(1, 27)), nm, desc, ch, gross, fees,
                            tax, "Yes" if m < 5 else rng.choice(["Yes", "No"])))
    inc.sort(key=lambda t: t[0])
    for i in range(ROWS):
        r = i0 + i
        row = inc[i] if i < len(inc) else (None,) * 8
        book.inp(wi, r, 2, row[0], book.date)
        book.inp(wi, r, 3, row[1])
        book.inp(wi, r, 4, row[2])
        book.inp(wi, r, 5, row[3])
        book.inp(wi, r, 6, row[4], book.cur)
        book.inp(wi, r, 7, row[5], book.cur)
        book.inp(wi, r, 8, row[6], book.cur)
        book.calc(wi, r, 9, f'=IF(F{r}="","",F{r}-G{r})', book.cur)
        book.inp(wi, r, 10, row[7], align="center")
    book.dv_list(wi, f"E{i0}:E{iN}", ch_rng)
    book.dv_list(wi, f"J{i0}:J{iN}", ["Yes", "No"])
    book.cf_expr(wi, f"J{i0}:J{iN}", f'J{i0}="No"', CLAY, "F4E2DA", True)
    book.dv_number(wi, f"F{i0}:H{iN}")
    wi.freeze_panes = "A7"

    # ------------------------------------------------------------- Expenses
    we = book.sheet(E, "Expenses", f"Business expenses, sorted into {reg['biz_form']}-style categories",
                    desc="Log each business expense; set business-use % for mixed personal/business costs.",
                    widths=[13, 22, 26, 30, 13, 11, 13, 10], ncols=9)
    book.header(we, 6, 2, ["Date", "Vendor", "Description", "Category", "Amount", "Business use",
                           "Deductible", "Receipt?"])
    e0, eN = 7, 7 + ROWS - 1
    exp = []
    vendors = {"Software": "CloudSuite", "Supplies": "Office Depot-ish", "Advertising": "Social ads",
               "Telephone": "Mobile plan", "Utilities": "Mobile plan", "Insurance": "Evergreen Insurance",
               "Repairs": "Handy Repairs", "Property tax": "City tax office", "Mortgage": "Mortgage lender",
               "Meals": "Client lunch", "Travel": "Rail & hotel", "Platform": "Payment processor",
               "Office": "Stationery shop", "Legal": "Bookkeeper", "Condo": "Condo corp.",
               "Property management": "Management co."}
    def vend(c):
        for k, v in vendors.items():
            if k.lower() in c.lower():
                return v
        return "Vendor"
    pick_cats = [c for c in cats if c != "Other"][:10]
    for m in range(6):
        for c in pick_cats:
            if rng.random() < (0.9 if kind == "rental" else 0.45):
                base = {"Mortgage interest": 980, "Property tax": 410, "Insurance": 120,
                        "Repairs & maintenance": 260, "Utilities": 140, "Property management": 290,
                        "Condo / HOA fees": 380}.get(c, rng.uniform(25, 260))
                amt = round(base * rng.uniform(0.85, 1.15), 2)
                use = 0.5 if ("Telephone" in c or "Utilities" in c and kind != "rental"
                              or "Car" in c) else 1.0
                exp.append((dt.date(book.anchor.year, m + 1, rng.randint(1, 27)), vend(c),
                            c.split(" (")[0], c, amt, use, rng.choice(["Yes", "Yes", "No"])))
    exp.sort(key=lambda t: t[0])
    for i in range(ROWS):
        r = e0 + i
        row = exp[i] if i < len(exp) else (None,) * 7
        book.inp(we, r, 2, row[0], book.date)
        book.inp(we, r, 3, row[1])
        book.inp(we, r, 4, row[2])
        book.inp(we, r, 5, row[3])
        book.inp(we, r, 6, row[4], book.cur)
        book.inp(we, r, 7, row[5], book.pct0)
        book.calc(we, r, 8, f'=IF(F{r}="","",F{r}*IF(G{r}="",1,G{r})*IF(RIGHT(E{r},5)="(50%)",0.5,1))',
                  book.cur)
        book.inp(we, r, 9, row[6], align="center")
    book.dv_list(we, f"E{e0}:E{eN}", cat_rng)
    book.dv_list(we, f"I{e0}:I{eN}", ["Yes", "No"])
    book.cf_expr(we, f"I{e0}:I{eN}", f'I{e0}="No"', CLAY)
    book.dv_number(we, f"F{e0}:G{eN}")
    we.freeze_panes = "A7"
    book.note(we, 4, 9, "Meals marked (50%) are halved automatically.")

    # ------------------------------------------------------------- Mileage
    wm = book.sheet(M, "Mileage Log", f"Business trips in {reg['distance']}",
                    desc=f"Business trips and the {reg['agency']} per-{reg['distance']} deduction.",
                    widths=[13, 30, 18, 18, 12, 13], ncols=8)
    book.label(wm, 6, 2, f"Rate per {reg['distance']}", size=9, color=OAK)
    book.inp(wm, 6, 3, reg["mileage_rate"], book.cur)
    book.label(wm, 6, 4, "Example rate: update for the current year (not official).", size=8, bold=True,
               color=CLAY)
    book.header(wm, 8, 2, ["Date", "Purpose", "From", "To", f"Distance ({reg['distance']})", "Deduction"])
    m0, mN = 9, 9 + ROWS - 1
    trips = []
    for i in range(14):
        trips.append((book.anchor + dt.timedelta(days=rng.randint(0, 170)),
                      rng.choice(["Client meeting", "Supplies run", "Bank deposit", "Site visit", "Post office"]
                                 if kind != "rental" else ["Property inspection", "Hardware store", "Showing"]),
                      "Home office" if kind != "rental" else "Home",
                      rng.choice(["Client site", "Downtown", "Supplier", "Bank"]) if kind != "rental" else "Rental property",
                      round(rng.uniform(6, 48), 1)))
    trips.sort()
    for i in range(ROWS):
        r = m0 + i
        row = trips[i] if i < len(trips) else (None,) * 5
        book.inp(wm, r, 2, row[0], book.date)
        book.inp(wm, r, 3, row[1])
        book.inp(wm, r, 4, row[2])
        book.inp(wm, r, 5, row[3])
        book.inp(wm, r, 6, row[4], book.num1)
        book.calc(wm, r, 7, f'=IF(F{r}="","",F{r}*$C$6)', book.cur)
    wm.freeze_panes = "A9"

    # ------------------------------------------------------------- P&L
    wp = book.sheet(P, "Profit & Loss", "Month by month, with a tax set-aside",
                    desc="Monthly revenue, expenses by category, net profit and tax to set aside.",
                    widths=[34] + [10.5] * 12 + [12], ncols=15)
    book.input_block(wp, 6, 2, [("Year", book.anchor.year, "0"),
                                ("Set aside for tax (% of profit)", 0.25 if not ca else 0.22, book.pct0)])
    hr = 9
    book.header(wp, hr, 2, ["", *[""] * 12, "Year"])
    for m in range(12):
        c = 3 + m
        wp.cell(hr, c, f"=DATE($C$6,{m + 1},1)").number_format = book.mon
    iD, iG, iF = RNG(I, 2, i0, 2, iN), RNG(I, 6, i0, 6, iN), RNG(I, 7, i0, 7, iN)
    eD, eC, eX = RNG(E, 2, e0, 2, eN), RNG(E, 5, e0, 5, eN), RNG(E, 8, e0, 8, eN)
    mD, mX = RNG(M, 2, m0, 2, mN), RNG(M, 7, m0, 7, mN)
    inm = lambda rngD, L: f'{rngD},">="&{L}${hr},{rngD},"<="&EOMONTH({L}${hr},0)'
    r = hr + 1
    rows_map = {}

    def line(label, fn, bold=False, fmt=None, key=None, total=True):
        nonlocal r
        book.label(wp, r, 2, label, bold=bold, serif=bold)
        for m in range(12):
            L = CL(3 + m)
            (book.total if bold else book.calc)(wp, r, 3 + m, "=" + fn(L), fmt or book.cur0)
        if total:
            (book.total if bold else book.calc)(wp, r, 15, f"=SUM(C{r}:N{r})", fmt or book.cur0)
        if key:
            rows_map[key] = r
        r += 1

    line("Gross revenue", lambda L: f"SUMIFS({iG},{inm(iD, L)})", key="gross")
    line("Fees & commissions", lambda L: f"SUMIFS({iF},{inm(iD, L)})", key="fees")
    line("Net revenue", lambda L: f"{L}{rows_map['gross']}-{L}{rows_map['fees']}", bold=True, key="net")
    r += 1
    book.label(wp, r, 2, "Expenses", size=9, color=OAK, bold=True)
    r += 1
    c_first = r
    for i in range(len(cats)):
        lr = r
        book.calc(wp, r, 2, f'={R("Lists", 4, 9 + i)}')
        for m in range(12):
            L = CL(3 + m)
            book.calc(wp, r, 3 + m, f'=IF($B{lr}="",0,SUMIFS({eX},{eC},$B{lr},{inm(eD, L)}))', book.cur0)
        book.calc(wp, r, 15, f"=SUM(C{r}:N{r})", book.cur0)
        r += 1
    c_last = r - 1
    line(f"Mileage deduction", lambda L: f"SUMIFS({mX},{inm(mD, L)})", key="miles")
    line("Total expenses", lambda L: f"SUM({L}{c_first}:{L}{c_last})+{L}{rows_map['miles']}", bold=True,
         key="exp")
    r += 1
    line("Net profit", lambda L: f"{L}{rows_map['net']}-{L}{rows_map['exp']}", bold=True, key="profit")
    line("Tax set-aside", lambda L: f"MAX(0,{L}{rows_map['profit']})*$C$7", key="tax")
    line("Profit margin", lambda L: f"IF({L}{rows_map['gross']}=0,0,{L}{rows_map['profit']}/{L}{rows_map['gross']})",
         fmt=book.pct0, total=False)
    pm = r - 1
    book.calc(wp, pm, 15, f"=IF(O{rows_map['gross']}=0,0,O{rows_map['profit']}/O{rows_map['gross']})", book.pct0)
    book.cf_signed(wp, f"C{rows_map['profit']}:O{rows_map['profit']}")
    wp.freeze_panes = f"C{hr + 1}"

    # ------------------------------------------------------------- Dashboard
    wd = book.sheet(D, "Business Dashboard", "Year to date",
                    desc="Year-to-date revenue, expenses, profit and tax set-aside, with charts.",
                    widths=[26, 14, 14, 14, 14, 3, 14, 14, 14, 14], ncols=11)
    Y = lambda key: R(P, 15, rows_map[key])
    book.kpi(wd, 6, 2, "Revenue", f"={Y('gross')}", book.cur0)
    book.kpi(wd, 6, 4, "Expenses", f"={Y('exp')}", book.cur0)
    book.kpi(wd, 6, 7, "Net profit", f"={Y('profit')}", book.cur0)
    book.kpi(wd, 6, 9, "Set aside for tax", f"={Y('tax')}", book.cur0)
    book.cf_signed(wd, "G7")
    book.kpi(wd, 9, 2, "Profit margin", f"={R(P, 15, pm)}", book.pct0)
    book.kpi(wd, 9, 4, "Unpaid invoices", f'=SUMIFS({iG},{RNG(I, 10, i0, 10, iN)},"No")', book.cur0)
    book.kpi(wd, 9, 7, "Missing receipts", f'=COUNTIFS({RNG(E, 9, e0, 9, eN)},"No")', book.num)
    book.cf_cell(wd, "D10", "greaterThan", [0], CLAY)
    book.cf_cell(wd, "G10", "greaterThan", [0], CLAY)
    if kind == "rental":
        book.label(wd, 9, 9, "PROPERTY VALUE", size=8, bold=True, color=OAK)
        book.inp(wd, 10, 9, 520000 if ca else 385000, book.cur0)
        book.label(wd, 9, 10, "CAP RATE (EST.)", size=8, bold=True, color=OAK)
        mi = next((i for i, c in enumerate(cats) if "interest" in c.lower()), None)
        excl = f"-{R(P, 15, c_first + mi)}" if mi is not None else ""
        book.calc(wd, 10, 10, f"=IF(I10=0,0,({Y('net')}-({Y('exp')}{excl}))/I10)", book.pct, size=14,
                  serif=True)
    # chart helper table
    t0 = 34
    book.header(wd, t0, 2, ["Month", "Revenue", "Expenses", "Profit"])
    for m in range(12):
        rr = t0 + 1 + m
        L = CL(3 + m)
        book.calc(wd, rr, 2, f"={R(P, L, hr)}", book.mon)
        book.calc(wd, rr, 3, f"={R(P, L, rows_map['gross'])}", book.cur0)
        book.calc(wd, rr, 4, f"={R(P, L, rows_map['exp'])}", book.cur0)
        book.calc(wd, rr, 5, f"={R(P, L, rows_map['profit'])}", book.cur0)
    book.cf_signed(wd, f"E{t0 + 1}:E{t0 + 12}")
    book.header(wd, t0, 7, ["Expense category", "Year"])
    for i in range(len(cats)):
        rr = t0 + 1 + i
        book.calc(wd, rr, 7, f"={R(P, 2, c_first + i)}")
        book.calc(wd, rr, 8, f"={R(P, 15, c_first + i)}", book.cur0)
    wd.column_dimensions["G"].width = 30
    book.bar_chart(wd, "B13", Reference(wd, min_col=2, min_row=t0 + 1, max_row=t0 + 12),
                   [(wd, 3, t0, t0 + 12), (wd, 4, t0, t0 + 12)], "Revenue vs expenses by month",
                   w=17, h=9.5, colors=[MOSS, "D19A7C"], numfmt=book.cur0)
    book.bar_chart(wd, "G13", Reference(wd, min_col=7, min_row=t0 + 1, max_row=t0 + len(cats)),
                   [(wd, 8, t0, t0 + len(cats))], "Expenses by category", w=15, h=9.5, horizontal=True,
                   colors=[OAK], numfmt=book.cur0)
    wd.freeze_panes = "A6"
    book.build_start([
        ("Log income", "Add each payment on Income, with any platform fees and "
                       f"{reg['sales_tax']} collected."),
        ("Log expenses", f"Add each expense on Expenses and pick a {reg['biz_form']}-style category."),
        ("Track mileage", f"Record business trips; the {reg['agency']} rate converts "
                          f"{reg['distance']} to a deduction."),
        ("Read your P&L", "Profit & Loss and the Dashboard show profit by month and what to set "
                          "aside for tax."),
    ], tips=[("Tax note", f"Categories mirror the {reg['biz_form']} layout to make filing easier. "
                          "Confirm deductibility with a tax professional.")])
    return book
