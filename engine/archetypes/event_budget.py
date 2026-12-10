"""event_budget archetype: line-item budget for an event, dashboard, optional guest list."""
import datetime as dt

from openpyxl.chart import Reference

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, Book, R, RNG, as_list

ROWS = 60

EVENTS = {
    "wedding": (42000, 120, [("Venue", "Venue & rentals", 9500), ("Catering", "Food & drink", 8400),
                             ("Bar service", "Food & drink", 2600), ("Photographer", "Photo & video", 3200),
                             ("Videographer", "Photo & video", 2400), ("Wedding dress", "Attire", 1800),
                             ("Suit / tux", "Attire", 650), ("Flowers", "Decor & flowers", 1700),
                             ("DJ / band", "Music & entertainment", 1500), ("Officiant", "Ceremony", 450),
                             ("Invitations & stationery", "Stationery", 520), ("Cake", "Food & drink", 650),
                             ("Rings", "Attire", 2200), ("Hair & makeup", "Attire", 700),
                             ("Favours", "Gifts & favours", 300), ("Transportation", "Transport", 600)]),
    "baby": (6500, 0, [("Crib & mattress", "Nursery", 650), ("Stroller", "Gear", 550), ("Car seat", "Gear", 320),
                       ("Diapers (first 3 months)", "Essentials", 300), ("Clothing", "Essentials", 250),
                       ("Nursery decor", "Nursery", 400), ("Breast pump / bottles", "Feeding", 280),
                       ("Monitor", "Gear", 180), ("Change table", "Nursery", 220), ("Baby shower", "Celebration", 400)]),
    "holiday": (1800, 0, [("Gifts: family", "Gifts", 600), ("Gifts: friends", "Gifts", 200),
                          ("Holiday dinner", "Food", 250), ("Decorations", "Decor", 120),
                          ("Cards & postage", "Cards", 60), ("Travel to family", "Travel", 400),
                          ("Hosting & party", "Food", 150), ("Charity", "Giving", 100)]),
    "vacation": (5200, 0, [("Flights", "Travel", 1800), ("Accommodation", "Lodging", 1600),
                           ("Car rental", "Travel", 420), ("Food & dining", "Food", 700),
                           ("Activities & tours", "Activities", 450), ("Travel insurance", "Insurance", 140),
                           ("Souvenirs", "Shopping", 150), ("Airport parking", "Travel", 120)]),
    "birthday": (900, 30, [("Venue / space", "Venue", 200), ("Food", "Food & drink", 250), ("Cake", "Food & drink", 80),
                           ("Decorations", "Decor", 80), ("Entertainment", "Entertainment", 150),
                           ("Party favours", "Favours", 60), ("Invitations", "Stationery", 30)]),
    "moving": (4200, 0, [("Movers", "Moving", 1800), ("Truck rental", "Moving", 350), ("Packing supplies", "Supplies", 180),
                         ("Cleaning", "Services", 250), ("Utility set-up", "Utilities", 120),
                         ("Storage", "Moving", 300), ("New furniture", "Home", 900), ("Takeout during move", "Food", 120)]),
    "renovation": (18000, 0, [("Contractor labour", "Labour", 7500), ("Materials", "Materials", 5200),
                              ("Permits", "Permits", 450), ("Fixtures", "Materials", 1800), ("Appliances", "Appliances", 1900),
                              ("Disposal / bin", "Services", 400), ("Contingency", "Contingency", 1500)]),
    "graduation": (2500, 50, [("Venue", "Venue", 500), ("Catering", "Food & drink", 900), ("Cake", "Food & drink", 120),
                              ("Decorations", "Decor", 180), ("Photographer", "Photo", 350), ("Invitations", "Stationery", 80),
                              ("Gift", "Gifts", 300)]),
    "home_purchase": (24000, 0, [("Down payment top-up", "Down payment", 10000),
                                 ("Land transfer / transfer tax", "Taxes", 6500), ("Legal / closing fees", "Legal", 1800),
                                 ("Home inspection", "Inspections", 550), ("Appraisal", "Inspections", 400),
                                 ("Title insurance", "Insurance", 350), ("Home insurance (first year)", "Insurance", 1600),
                                 ("Moving costs", "Moving", 1800), ("Utility hook-ups", "Set-up", 250),
                                 ("Furniture & essentials", "Set-up", 2500)]),
    "back_to_school": (900, 0, [("Backpacks & supplies", "Supplies", 160), ("Clothing", "Clothing", 280),
                                ("Shoes", "Clothing", 140), ("Lunch gear", "Supplies", 60),
                                ("Electronics / calculator", "Tech", 180), ("Fees & field trips", "Fees", 120),
                                ("Activities sign-up", "Activities", 200)]),
    "party": (1500, 40, [("Venue", "Venue", 300), ("Food", "Food & drink", 450), ("Drinks", "Food & drink", 300),
                         ("Decorations", "Decor", 120), ("Music", "Entertainment", 200), ("Supplies", "Supplies", 80)]),
}
KEYS = [("home_purchase", "home_purchase"), ("closing", "home_purchase"), ("back_to_school", "back_to_school"),
        ("school", "back_to_school"), ("wedding", "wedding"), ("bride", "wedding"), ("baby", "baby"), ("nursery", "baby"),
        ("christmas", "holiday"), ("holiday", "holiday"), ("gift", "holiday"), ("vacation", "vacation"),
        ("travel", "vacation"), ("trip", "vacation"), ("honeymoon", "vacation"), ("birthday", "birthday"),
        ("moving", "moving"), ("move", "moving"), ("renovat", "renovation"), ("reno", "renovation"),
        ("graduat", "graduation"), ("party", "party"), ("shower", "party"), ("anniversary", "party")]
STATUS = ["Not booked", "Booked", "Deposit paid", "Paid in full"]


def build(book: Book):
    raw = str(book.params.get("event") or "")
    text = (raw + " " + book.name).lower()
    ev = next((v for k, v in KEYS if k in text), "party")
    total, guests, defaults = EVENTS[ev]
    items = as_list(book.params.get("line_items"))
    dmap = {d[0].lower(): d for d in defaults}
    if items:
        lines = []
        for it in items[:ROWS]:
            d = dmap.get(it.lower())
            lines.append(d if d else (it, _guess_cat(it, defaults), round(total / max(8, len(items)), -1)))
    else:
        lines = defaults
    cats = []
    for l in lines:
        if l[1] not in cats:
            cats.append(l[1])
    rng = book.rng
    event_label = raw.strip().title() if raw.strip() else ev.title()
    has_guests = guests > 0
    B, D = "Budget", "Dashboard"
    cat_rng = book.add_list("Categories", cats + (["Other"] if "Other" not in cats else []))
    book.add_list("Status", STATUS)

    ws = book.sheet(B, f"{event_label} Budget", "Every line item, estimated vs actual",
                    desc="Each line item with estimate, actual, amount paid and status.",
                    widths=[28, 20, 22, 13, 13, 13, 13, 14, 14, 24], ncols=11)
    s = book.input_block(ws, 6, 2, [("Total budget", total, book.cur0),
                                    ("Event date", dt.date(book.anchor.year, 9 if ev == "wedding" else 7, 18), book.date)]
                         + ([("Guest count", guests, book.num)] if has_guests else []))
    hr = 10
    book.header(ws, hr, 2, ["Item", "Category", "Vendor", "Estimated", "Actual", "Paid", "Balance due",
                            "Due date", "Status", "Notes"])
    r0, rN = hr + 1, hr + ROWS
    for i in range(ROWS):
        r = r0 + i
        l = lines[i] if i < len(lines) else None
        est = act = paid = due = st = None
        if l:
            est = l[2]
            booked = rng.random() < 0.7
            if booked:
                act = round(est * rng.uniform(0.88, 1.18), -1)
                frac = rng.choice([0.25, 0.5, 1.0, 1.0])
                paid = round(act * frac, -1)
                st = "Paid in full" if frac == 1.0 else "Deposit paid"
            else:
                st = "Not booked"
            due = book.anchor + dt.timedelta(days=rng.randint(20, 160))
        book.inp(ws, r, 2, l[0] if l else None)
        book.inp(ws, r, 3, l[1] if l else None)
        book.inp(ws, r, 4, None)
        book.inp(ws, r, 5, est, book.cur0)
        book.inp(ws, r, 6, act, book.cur0)
        book.inp(ws, r, 7, paid, book.cur0)
        book.calc(ws, r, 8, f'=IF(B{r}="","",MAX(0,IF(F{r}="",E{r},F{r})-G{r}))', book.cur0)
        book.inp(ws, r, 9, due if (st and st != "Paid in full") else None, book.date)
        book.inp(ws, r, 10, st, align="center")
        book.inp(ws, r, 11)
    book.dv_list(ws, f"C{r0}:C{rN}", cat_rng)
    book.dv_list(ws, f"J{r0}:J{rN}", RNG("Lists", 4, 9, 4, 48))
    book.dv_number(ws, f"E{r0}:G{rN}")
    book.cf_expr(ws, f"F{r0}:F{rN}", f'AND(F{r0}<>"",F{r0}>E{r0})', CLAY)
    book.cf_expr(ws, f"F{r0}:F{rN}", f'AND(F{r0}<>"",F{r0}<=E{r0})', MOSS)
    book.cf_expr(ws, f"J{r0}:J{rN}", f'J{r0}="Paid in full"', MOSS, MOSS_TINT)
    book.cf_expr(ws, f"J{r0}:J{rN}", f'J{r0}="Not booked"', CLAY)
    book.cf_expr(ws, f"I{r0}:I{rN}", f'AND(I{r0}<>"",H{r0}>0,I{r0}-TODAY()<=30)', CLAY, CLAY_TINT, True)
    book.label(ws, rN + 1, 2, "Total", bold=True)
    for c in (5, 6, 7, 8):
        book.total(ws, rN + 1, c, f"=SUM({CL(c)}{r0}:{CL(c)}{rN})", book.cur0)
    book.note(ws, 6, 5, "Actual column: leave blank until you have a quote or invoice; the estimate "
                        "is used until then.")
    ws.freeze_panes = f"A{r0}"

    wd = book.sheet(D, f"{event_label} Dashboard", "Where the money is going",
                    desc="Budget vs committed, what's paid, what's due, and spend by category.",
                    widths=[24, 14, 14, 14, 13, 3, 14, 14, 14, 14], ncols=11)
    # committed = sum over items of actual if present else estimate
    comm = (f"=SUMIF({RNG(B, 6, r0, 6, rN)},\"<>\")+SUMIFS({RNG(B, 5, r0, 5, rN)},"
            f"{RNG(B, 6, r0, 6, rN)},\"\")")
    book.kpi(wd, 6, 2, "Total budget", f"={R(B, 3, 6)}", book.cur0)
    book.kpi(wd, 6, 4, "Expected total", comm, book.cur0)
    book.kpi(wd, 6, 6, "Paid so far", f"={R(B, 7, rN + 1)}", book.cur0, span=2)
    book.kpi(wd, 6, 8, "Left in budget", "=B7-D7", book.cur0)
    book.cf_cell(wd, "H7", "lessThan", [0], CLAY)
    book.cf_cell(wd, "H7", "greaterThanOrEqual", [0], MOSS)
    book.kpi(wd, 9, 2, "Still to pay", f"={R(B, 8, rN + 1)}", book.cur0)
    book.kpi(wd, 9, 4, "Days to go", f"=MAX(0,{R(B, 3, 7)}-TODAY())", book.num)
    if has_guests:
        book.kpi(wd, 9, 6, "Cost per guest", f"=IF({R(B, 3, 8)}=0,0,D7/{R(B, 3, 8)})", book.cur0, span=2)
    book.kpi(wd, 9, 8, "Items booked", f'=COUNTIF({RNG(B, 10, r0, 10, rN)},"<>Not booked")-'
                                       f'COUNTBLANK({RNG(B, 10, r0, 10, rN)})&" of "&COUNTA({RNG(B, 2, r0, 2, rN)})',
             None)
    k0 = 32
    book.header(wd, k0, 2, ["Category", "Estimated", "Expected", "Paid", "Variance"])
    catB, estB, actB, paidB = (RNG(B, 3, r0, 3, rN), RNG(B, 5, r0, 5, rN), RNG(B, 6, r0, 6, rN),
                               RNG(B, 7, r0, 7, rN))
    n = len(cats)
    for i in range(max(n, 10)):
        r = k0 + 1 + i
        book.calc(wd, r, 2, f'=IF({R("Lists", 2, 9 + i)}="","",{R("Lists", 2, 9 + i)})')
        book.calc(wd, r, 3, f'=IF(B{r}="","",SUMIFS({estB},{catB},B{r}))', book.cur0)
        book.calc(wd, r, 4, f'=IF(B{r}="","",SUMIFS({actB},{catB},B{r})+SUMIFS({estB},{catB},B{r},{actB},""))',
                  book.cur0)
        book.calc(wd, r, 5, f'=IF(B{r}="","",SUMIFS({paidB},{catB},B{r}))', book.cur0)
        book.calc(wd, r, 6, f'=IF(B{r}="","",C{r}-D{r})', book.cur0)
    book.cf_signed(wd, f"F{k0 + 1}:F{k0 + max(n, 10)}")
    book.bar_chart(wd, "B12", Reference(wd, min_col=2, min_row=k0 + 1, max_row=k0 + n),
                   [(wd, 3, k0, k0 + n), (wd, 4, k0, k0 + n)], "Estimated vs expected by category",
                   w=17, h=9.5, horizontal=True, colors=["C9BBA0", OAK], numfmt=book.cur0)
    book.pie_chart(wd, "G12", Reference(wd, min_col=2, min_row=k0 + 1, max_row=k0 + n),
                   Reference(wd, min_col=4, min_row=k0, max_row=k0 + n), "Share of budget",
                   w=12, h=9.5, n=n)
    wd.freeze_panes = "A6"

    if has_guests:
        _guests(book, guests)
    book.build_start([
        ("Set the basics", "On Budget, enter your total budget and the event date"
                           + (" and guest count." if has_guests else ".")),
        ("List every item", "Add line items with an estimate. Edit categories on Lists."),
        ("Track quotes & payments", "Enter the actual cost and what you've paid; Status keeps "
                                    "vendors straight."),
        ("Watch the Dashboard", "See expected total vs budget, what's still due, and days to go."),
    ])
    return book


def _guess_cat(item, defaults):
    il = item.lower()
    for d in defaults:
        if any(w in il for w in d[0].lower().split() if len(w) > 3):
            return d[1]
    return "Other"


def _guests(book, n):
    G = "Guest List"
    ws = book.sheet(G, "Guest List", "RSVPs, meals and thank-you notes",
                    desc="Guests, RSVPs, meal choices and thank-you notes, with live counts.",
                    widths=[26, 16, 12, 10, 16, 20, 14, 3, 18, 10], ncols=11)
    book.header(ws, 6, 2, ["Guest", "Party / side", "RSVP", "Party size", "Meal", "Gift", "Thank-you sent"])
    rng = book.rng
    first = ["Alex", "Sam", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery", "Quinn",
             "Drew", "Robin", "Charlie", "Emerson", "Hayden", "Reese"]
    last = ["Martin", "Chen", "Singh", "Okafor", "Novak", "Roy", "Silva", "Bennett", "Kowalski", "Ahmed"]
    for i in range(200):
        r = 7 + i
        has = i < 24
        book.inp(ws, r, 2, f"{rng.choice(first)} {rng.choice(last)}" if has else None)
        book.inp(ws, r, 3, rng.choice(["Family", "Friends", "Work", "Partner's family"]) if has else None)
        book.inp(ws, r, 4, rng.choice(["Yes", "Yes", "Yes", "No", "Pending"]) if has else None, align="center")
        book.inp(ws, r, 5, rng.choice([1, 2, 2, 2, 3, 4]) if has else None, book.num, align="center")
        book.inp(ws, r, 6, rng.choice(["Chicken", "Beef", "Vegetarian", "Fish"]) if has else None)
        book.inp(ws, r, 7)
        book.inp(ws, r, 8, None, align="center")
    book.dv_list(ws, "D7:D206", ["Yes", "No", "Pending"], strict=True)
    book.dv_list(ws, "F7:F206", ["Chicken", "Beef", "Fish", "Vegetarian", "Vegan", "Kids"])
    book.dv_list(ws, "H7:H206", ["Yes", "No"])
    book.cf_expr(ws, "D7:D206", 'D7="Yes"', MOSS)
    book.cf_expr(ws, "D7:D206", 'D7="No"', CLAY)
    ws.freeze_panes = "A7"
    book.header(ws, 6, 10, ["Summary", ""])
    rows = [("Invited (people)", "=SUM(E7:E206)"), ("Attending", '=SUMIF(D7:D206,"Yes",E7:E206)'),
            ("Declined", '=SUMIF(D7:D206,"No",E7:E206)'), ("Awaiting reply", '=SUMIF(D7:D206,"Pending",E7:E206)'),
            ("Thank-yous to write", '=COUNTIFS(D7:D206,"Yes",H7:H206,"<>Yes")')]
    for i, (lab, f) in enumerate(rows):
        book.label(ws, 7 + i, 10, lab)
        book.calc(ws, 7 + i, 11, f, book.num, bold=True, align="center")
    book.header(ws, 13, 10, ["Meal", "Count"])
    for i, m in enumerate(["Chicken", "Beef", "Fish", "Vegetarian", "Vegan", "Kids"]):
        book.label(ws, 14 + i, 10, m)
        book.calc(ws, 14 + i, 11, f'=SUMIFS(E7:E206,F7:F206,J{14 + i},D7:D206,"Yes")', book.num, align="center")
    ws.column_dimensions["J"].width = 20
    ws.column_dimensions["K"].width = 10
