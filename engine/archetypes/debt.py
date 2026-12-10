"""debt archetype: snowball / avalanche multi-debt payoff simulator, or single-loan payoff."""
import re

from openpyxl.chart import Reference, Series
from openpyxl.chart.series import SeriesLabel, StrRef

from kit import CL, CLAY, CLAY_TINT, MOSS, OAK, Book, R, RNG, pick

SLOTS = 8
MONTHS = 360

SAMPLE = {
    "CA": [("Visa card", 4850, 0.2099, 145), ("Store card", 1280, 0.2999, 45),
           ("Car loan", 14600, 0.0749, 389), ("Line of credit", 6200, 0.092, 120),
           ("Student loan", 18900, 0.065, 215)],
    "US": [("Visa card", 4850, 0.2299, 145), ("Store card", 1280, 0.2999, 45),
           ("Auto loan", 14600, 0.0749, 389), ("Personal loan", 6200, 0.115, 160),
           ("Student loan", 18900, 0.055, 205)],
}


THEMED = {  # debt_type / variant keyword -> sample debts (name, balance, APR, minimum, note)
    "medical": [("Hospital bill (payment plan)", 3400, 0.0, 120, "0% plan; ask for itemized bill"),
                ("Lab & imaging", 860, 0.0, 50, "In collections? Ask for pay-for-delete"),
                ("Dental surgery financing", 2900, 0.1799, 110, "Promo ends in 9 months"),
                ("Credit card used for prescriptions", 1450, 0.2299, 45, "")],
    "bnpl": [("Phone (4 instalments)", 480, 0.0, 120, "Next instalment on the 3rd"),
             ("Couch (12 months)", 1650, 0.0, 138, "Due on the 15th"), ("Laptop (pay in 6)", 1200, 0.0, 200, ""),
             ("Clothes (pay in 4)", 260, 0.0, 65, "Late fee if missed")],
    "store": [("Department store card", 1840, 0.2999, 60, "Deferred interest ends in 5 months"),
              ("Home improvement card", 3200, 0.2699, 95, "Promo 0% ends in 11 months"),
              ("Electronics store card", 950, 0.2999, 35, ""), ("Furniture store card", 2400, 0.0, 100, "0% until month 8")],
    "payday": [("Payday loan A", 700, 3.90, 700, "Rolls over every 2 weeks: pay first"),
               ("Installment loan", 2400, 0.59, 210, ""), ("Overdraft", 450, 0.21, 50, ""),
               ("Credit card", 1800, 0.2299, 55, "")],
    "collection": [("Old phone bill (collections)", 640, 0.0, 50, "Settlement offer: 60%"),
                   ("Credit card charge-off", 4100, 0.0, 120, "Get agreement in writing"),
                   ("Medical collection", 900, 0.0, 40, "Ask for validation letter")],
    "family": [("Loan from parents", 6000, 0.0, 200, "Agreed: 200 a month"), ("Loan from sibling", 1500, 0.0, 100, ""),
               ("Credit card", 2300, 0.2099, 70, "")],
    "promo": [("Sofa: 0% for 18 months", 2700, 0.0, 150, "Promo ends month 18"),
              ("Fridge: 0% for 12 months", 1900, 0.0, 159, "Promo ends month 12"),
              ("TV: 0% for 6 months", 1100, 0.0, 184, "Promo ends month 6")],
    "utility": [("Electric (past due)", 640, 0.0, 120, "Arrangement: 6 months"), ("Gas (past due)", 380, 0.0, 65, ""),
                ("Water (past due)", 210, 0.0, 35, "Shut-off notice date on the bill")],
    "student": [("Subsidized loan", 12500, 0.0499, 135, ""), ("Unsubsidized loan", 18000, 0.0653, 205, ""),
                ("Private student loan", 9000, 0.089, 115, "Check refinance offers")],
    "business": [("Equipment financing", 18500, 0.089, 420, ""), ("Business credit card", 6200, 0.2199, 190, ""),
                 ("Line of credit", 15000, 0.1049, 300, ""), ("Term loan", 32000, 0.0799, 650, "")],
    "credit-cards": [("Visa", 5200, 0.2199, 156, ""), ("Mastercard", 3100, 0.1999, 93, ""),
                     ("Store card", 1400, 0.2999, 45, ""), ("Travel card", 2600, 0.2099, 78, "")],
}


def themed(book):
    key = " ".join(str(book.params.get(k) or "") for k in ("debt_type", "variant")) + " " + book.slug
    for k, rows in THEMED.items():
        if k in key:
            return rows
    return None


def build(book: Book):
    method = pick(book.params.get("method"), ["snowball", "avalanche", "single"], "snowball")
    if method == "single":
        return _single(book)
    return _multi(book, method)


FLAGSHIP = {  # the published worked example (journal + /testing.html) is what the flagship opens with
    "debt-snowball-avalanche-planner": [("Furniture plan", 1500, 0.099, 50, ""), ("Credit card", 7000, 0.2299, 175, ""),
                                        ("Line of credit", 4000, 0.085, 100, "")],
}
COUPLE = [("Visa", 5200, 0.2199, 156, "Alex"), ("Car loan", 16400, 0.0699, 410, "Jordan"),
          ("Student loan", 21000, 0.055, 230, "Jordan"), ("Line of credit", 6800, 0.095, 140, "Joint"),
          ("Store card", 900, 0.2999, 35, "Alex")]


def varied(book, rows):
    """Seeded per slug: scale balances and minimums, keep rates, sometimes drop a debt, so clones differ."""
    rng = __import__("random").Random(book.slug + ":debts")
    out = []
    for (n, bal, apr, mn, note) in rows:
        k = rng.uniform(0.6, 1.4)
        out.append((n, round(bal * k, -1), apr, max(25, round(mn * k / 5) * 5), note))
    if len(out) > 3 and rng.random() < 0.6:
        out.pop(rng.randrange(len(out)))
    return out


def _multi(book, method):
    reg = book.region
    couple = "couple" in book.slug
    debts = FLAGSHIP.get(book.slug) or (COUPLE if couple else None) or themed(book) or \
        varied(book, [d + ("",) for d in SAMPLE.get(reg["key"], SAMPLE["US"])])
    custom = "custom" in str(book.params.get("method", "")).lower()
    if custom:
        label = "Custom"
    DS, P, D = "Debts", "Payoff Plan", "Dashboard"
    label = "Snowball" if method == "snowball" else "Avalanche"
    if custom:
        label = "Custom"

    # ------------------------------------------------------------- Debts
    ws = book.sheet(DS, "Your Debts", f"Debt {label.lower()} plan",
                    desc="List each debt, choose Snowball or Avalanche and add any extra monthly "
                         "payment.", widths=[26, 14, 10, 14, 14, 10, 12, 14, 14, 3, 8], ncols=10)
    book.section(ws, 6, 2, "Your plan", 4)
    book.label(ws, 7, 2, "Strategy")
    book.inp(ws, 7, 3, label, align="center")
    book.dv_list(ws, "C7", ["Snowball", "Avalanche", "Custom"], strict=True)
    book.note(ws, 7, 4, "Snowball = smallest balance first. Avalanche = highest rate first. Custom = your order "
                        "(column 'Your order').")
    book.label(ws, 8, 2, "Extra payment each month")
    book.inp(ws, 8, 3, 275 if book.slug in FLAGSHIP else 250, book.cur)
    book.label(ws, 9, 2, "First payment month")
    book.inp(ws, 9, 3, book.anchor, book.month)
    book.label(ws, 10, 2, "Total monthly budget", bold=True)
    r0, rN = 14, 14 + SLOTS - 1
    book.total(ws, 10, 3, f"=SUM(E{r0}:E{rN})+C8", book.cur)
    book.note(ws, 10, 4, "Minimums + extra. Freed-up minimums roll into the next debt.")

    book.section(ws, 12, 2, "Debts", 9)
    book.header(ws, 13, 2, ["Debt", "Balance", "APR", "Minimum payment", "Interest / month",
                            "Priority", "Paid off in (months)", "Payoff month", "Interest paid"])
    for i in range(SLOTS):
        r = r0 + i
        d = debts[i] if i < len(debts) else (None, None, None, None, None)
        book.inp(ws, r, 2, d[0])
        book.inp(ws, r, 3, d[1], book.cur)
        book.inp(ws, r, 4, d[2], "0.00%")
        book.inp(ws, r, 5, d[3], book.cur)
        book.calc(ws, r, 6, f'=IF(B{r}="","",C{r}*D{r}/12)', book.cur)
        ws.cell(r, 12, f'=IF(B{r}="","",IF(C{r}<=0,"",IF($C$7="Avalanche",-D{r},IF($C$7="Custom",'
                       f'IF(ISNUMBER(N{r}),N{r},100)+C{r}/1E9,C{r}))))')
        book.inp(ws, r, 13, None if couple else (d[4] if d[4] else None))
        if couple:
            book.inp(ws, r, 15, d[4] if d[0] else None, align="center")
        book.inp(ws, r, 14, (i + 1) if (custom and d[0]) else None, "0", align="center")
        book.calc(ws, r, 7, f'=IF(L{r}="","",COUNTIF($L${r0}:$L${rN},"<"&L{r})+COUNTIF($L${r0}:L{r},L{r}))',
                  align="center")
        book.calc(ws, r, 8, f'=IF(G{r}="","",INDEX({RNG(P, 5, 10, 4 + 2 * SLOTS, 10)},1,2*G{r}-1))',
                  align="center")
        book.calc(ws, r, 9, f'=IF(G{r}="","",IF(ISNUMBER(H{r}),EDATE($C$9,H{r}-1),"—"))', book.month,
                  align="center")
        book.calc(ws, r, 10, f'=IF(G{r}="","",INDEX({RNG(P, 5, 11, 4 + 2 * SLOTS, 11)},1,2*G{r}-1))',
                  book.cur)
    ws.column_dimensions["L"].hidden = True
    ws.column_dimensions["M"].width = 34
    ws.column_dimensions["N"].width = 10
    book.header(ws, 13, 13, ["Notes / due dates", "Your order"])
    if couple:
        book.header(ws, 13, 15, ["Whose debt"])
        ws.column_dimensions["O"].width = 14
        ws.column_dimensions["Q"].width = 16
        ws.column_dimensions["R"].width = 14
        ws.column_dimensions["S"].width = 14
        book.section(ws, 6, 17, "Two partners", 3)
        book.input_block(ws, 7, 17, [("Partner 1", "Alex", None), ("Partner 2", "Jordan", None),
                                     ("Shared debts label", "Joint", None)])
        book.dv_list(ws, f"O{r0}:O{rN}", "$R$7:$R$9")
        book.header(ws, 13, 17, ["Whose", "Balance", "Minimums"])
        for i, who in enumerate(("R7", "R8", "R9")):
            rr = 14 + i
            book.calc(ws, rr, 17, f"={who}")
            book.calc(ws, rr, 18, f"=SUMIF($O${r0}:$O${rN},Q{rr},$C${r0}:$C${rN})", book.cur)
            book.calc(ws, rr, 19, f"=SUMIF($O${r0}:$O${rN},Q{rr},$E${r0}:$E${rN})", book.cur)
        book.note(ws, 17, 17, "One plan for the household: the order and payoff dates cover every debt.")
    book.label(ws, rN + 1, 2, "Total", bold=True)
    book.total(ws, rN + 1, 3, f"=SUM(C{r0}:C{rN})", book.cur)
    book.total(ws, rN + 1, 5, f"=SUM(E{r0}:E{rN})", book.cur)
    book.total(ws, rN + 1, 6, f"=SUM(F{r0}:F{rN})", book.cur)
    book.total(ws, rN + 1, 10, f"=SUM(J{r0}:J{rN})", book.cur)
    book.cf_expr(ws, f"E{r0}:E{rN}", f'AND(B{r0}<>"",E{r0}<=F{r0})', CLAY, CLAY_TINT, True)
    book.cf_expr(ws, f"G{r0}:G{rN}", f"G{r0}=1", MOSS, "E3EBE3", True)
    book.note(ws, rN + 2, 2, "Clay minimum = payment doesn't cover the monthly interest. "
                             "Priority 1 gets every spare dollar.")
    book.dv_number(ws, f"C{r0}:E{rN}")
    ws.freeze_panes = "A6"

    # ------------------------------------------------------------- Payoff Plan
    last_bal_col = 4 + 2 * SLOTS
    tot_paid, tot_bal = last_bal_col + 1, last_bal_col + 2
    minc0 = tot_bal + 2
    wp = book.sheet(P, "Payoff Plan", "Month-by-month schedule in priority order",
                    desc="The month-by-month schedule. Columns run in priority order; nothing to "
                         "type here.", widths=[8, 11, 12] + [11, 12] * SLOTS + [12, 13],
                    ncols=tot_bal)
    labels = {6: "Debt (priority order)", 7: "Starting balance", 8: "Monthly rate", 9: "Minimum",
              10: "Paid off in (months)", 11: "Interest paid"}
    for r, t in labels.items():
        book.label(wp, r, 2, t, size=9, color=OAK)
        wp.merge_cells(start_row=r, start_column=2, end_row=r, end_column=4)
    names, ranks = RNG(DS, 2, r0, 2, rN), RNG(DS, 7, r0, 7, rN)
    first, last = 14, 14 + MONTHS - 1
    for k in range(1, SLOTS + 1):
        pc, bc = 5 + 2 * (k - 1), 6 + 2 * (k - 1)
        PL, BL = CL(pc), CL(bc)
        for r in range(6, 12):
            wp.merge_cells(start_row=r, start_column=pc, end_row=r, end_column=bc)
        m = f"MATCH({k},{ranks},0)"
        book.calc(wp, 6, pc, f'=IFERROR(INDEX({names},{m}),"")', bold=True, align="center")
        book.calc(wp, 7, pc, f'=IF({PL}6="",0,INDEX({RNG(DS, 3, r0, 3, rN)},{m}))', book.cur,
                  align="center")
        book.calc(wp, 8, pc, f'=IF({PL}6="",0,INDEX({RNG(DS, 4, r0, 4, rN)},{m})/12)', "0.000%",
                  align="center")
        book.calc(wp, 9, pc, f'=IF({PL}6="",0,INDEX({RNG(DS, 5, r0, 5, rN)},{m}))', book.cur,
                  align="center")
        book.calc(wp, 10, pc, f'=IF({PL}6="","",IF({BL}{last}>0,"30+ yrs",COUNTIF({BL}{first}:{BL}{last},">0")+1))',
                  align="center", bold=True)
        book.calc(wp, 11, pc, f'=IF({PL}6="","",SUM({PL}{first}:{PL}{last})+{BL}{last}-{PL}7)', book.cur,
                  align="center")
    book.header(wp, 13, 2, ["Month", "Date", "Budget"] + ["Payment", "Balance"] * SLOTS +
                ["Total paid", "Total balance"])
    for k in range(SLOTS):
        book.label(wp, 13, minc0 + k, f"min{k + 1}", size=7, color="999999")
        wp.column_dimensions[CL(minc0 + k)].hidden = True
    MC0, MCL = CL(minc0), CL(minc0 + SLOTS - 1)
    for i in range(MONTHS):
        r = first + i
        book.calc(wp, r, 2, i + 1, align="center", border=False)
        book.calc(wp, r, 3, f"=EDATE({R(DS, 3, 9)},B{r}-1)", book.month, border=False)
        book.calc(wp, r, 4, f"={R(DS, 3, 10)}", book.cur0, border=False)
        pays, mins_prev = [], []
        for k in range(1, SLOTS + 1):
            pc, bc, mc = 5 + 2 * (k - 1), 6 + 2 * (k - 1), minc0 + k - 1
            PL, BL, ML = CL(pc), CL(bc), CL(mc)
            prev = f"${PL}$7" if i == 0 else f"{BL}{r - 1}"
            rate, mn = f"${PL}$8", f"${PL}$9"
            owed = f"ROUND({prev}*(1+{rate}),2)"
            wp.cell(r, mc, f"=IF({prev}<=0,0,MIN({mn},{owed}))")
            before = "0"
            if k > 1:
                before = f"({'+'.join(pays)}-SUM({MC0}{r}:{CL(mc - 1)}{r}))"
            pool = f"MAX(0,$D{r}-SUM({MC0}{r}:{MCL}{r})-{before})"
            book.calc(wp, r, pc, f"=IF({prev}<=0,0,MIN({owed},{ML}{r}+{pool}))", book.cur0, border=False)
            book.calc(wp, r, bc, f"=IF({prev}<=0,0,ROUND({owed}-{PL}{r},2))", book.cur0, border=False,
                      color="4A463E")
            pays.append(f"{PL}{r}")
        book.calc(wp, r, tot_paid, f"=SUM({','.join(pays)})", book.cur0, border=False)
        bals = ",".join(f"{CL(6 + 2 * k)}{r}" for k in range(SLOTS))
        book.calc(wp, r, tot_bal, f"=SUM({bals})", book.cur0, bold=True, border=False)
    book.cf_cell(wp, f"{CL(tot_bal)}{first}:{CL(tot_bal)}{last}", "equal", [0], MOSS)
    wp.freeze_panes = "E14"

    # ------------------------------------------------------------- Dashboard
    wd = book.sheet(D, "Debt-Free Dashboard", f"{label} method · your road to zero",
                    desc="Debt-free date, total interest, payoff order and a balance chart.",
                    widths=[10, 24, 14, 10, 14, 14, 6, 14, 14, 14], ncols=11)
    totbalR = RNG(P, tot_bal, first, tot_bal, last)
    book.kpi(wd, 6, 2, "Total debt today", f"={R(DS, 3, rN + 1)}", book.cur0)
    book.kpi(wd, 6, 4, "Monthly budget", f"={R(DS, 3, 10)}", book.cur0)
    book.kpi(wd, 6, 6, "Months to debt-free", f'=IFERROR(MATCH(0,{totbalR},0),"30+ yrs")', book.num)
    book.kpi(wd, 6, 8, "Debt-free month", f'=IFERROR(EDATE({R(DS, 3, 9)},F7-1),"—")', book.month)
    book.kpi(wd, 6, 10, "Total interest", f"={R(DS, 10, rN + 1)}", book.cur0, span=1)
    wd.column_dimensions["J"].width = 16

    book.header(wd, 28, 2, ["Order", "Debt", "Balance", "APR", "Paid off (months)", "Payoff month"])
    for k in range(1, SLOTS + 1):
        r = 28 + k
        pc = CL(5 + 2 * (k - 1))
        book.calc(wd, r, 2, k, align="center")
        book.calc(wd, r, 3, f"={R(P, pc, 6)}", bold=(k == 1))
        book.calc(wd, r, 4, f'=IF(C{r}="","",{R(P, pc, 7)})', book.cur)
        book.calc(wd, r, 5, f'=IF(C{r}="","",{R(P, pc, 8)}*12)', "0.00%")
        book.calc(wd, r, 6, f'=IF(C{r}="","",{R(P, pc, 10)})', align="center")
        book.calc(wd, r, 7, f'=IF(C{r}="","",IF(ISNUMBER(F{r}),EDATE({R(DS, 3, 9)},F{r}-1),"—"))',
                  book.month, align="center")
    book.cf_expr(wd, "B29:G29", '$C$29<>""', MOSS, "E3EBE3", True)
    book.note(wd, 38, 2, "Order 1 is the current focus debt: every spare dollar goes here until it "
                         "is gone, then rolls down the list.")

    # stacked balance chart (first 120 months)
    span = 72
    from openpyxl.chart import AreaChart
    ch = AreaChart()
    ch.grouping = "stacked"
    for k in range(max(1, len(debts))):
        bc = 6 + 2 * k
        s = Series(Reference(wp, min_col=bc, min_row=first, max_row=first + span - 1))
        s.tx = SeriesLabel(strRef=StrRef(f"{RNG(P, 5 + 2 * k, 6, 5 + 2 * k, 6)}"))
        ch.series.append(s)
    ch.set_categories(Reference(wp, min_col=3, min_row=first, max_row=first + span - 1))
    book._style_chart(ch, "Balance by debt over time (first 6 years)", 26, 9)
    book._color_series(ch)
    ch.y_axis.numFmt = book.cur0
    ch.x_axis.number_format = "mmm yy"
    ch.x_axis.tickLblSkip = 6
    ch.x_axis.tickMarkSkip = 6
    wd.add_chart(ch, "B10")
    wd.freeze_panes = "A6"

    book.build_start([
        ("List your debts", "On Debts, enter each balance, interest rate (APR) and minimum payment."),
        ("Pick a strategy", "Choose Snowball (quick wins) or Avalanche (least interest) and add "
                            "any extra you can pay each month."),
        ("Follow the plan", "Payoff Plan shows exactly what to pay on each debt, every month. "
                            "Pay those amounts."),
        ("Watch the date move", "Update balances as you go; the Dashboard recalculates your "
                                "debt-free month."),
    ], tips=[("How it works", "Every month each debt gets its minimum. Everything left in your budget "
                              "goes to the Priority 1 debt. When a debt is paid off, its minimum rolls "
                              "to the next one: the snowball.")])
    return book


def _single(book):
    reg = book.region
    L, S, D = "Loan", "Schedule", "Dashboard"
    nm = book.name.lower()
    dt_ = str(book.params.get("debt_type") or "")
    SINGLE = {"heloc": ("Home equity line of credit", 48000, 0.0745, 520, 200),
              "line-of-credit": ("Line of credit", 12500, 0.0945, 250, 150),
              "tuition": ("Tuition instalment plan", 7400, 0.069, 640, 120),
              "balance-transfer": ("Balance transfer card", 8600, 0.0399, 360, 140),
              "rv-boat": ("RV loan", 62000, 0.0849, 690, 150)}
    hit = next((v for k, v in SINGLE.items() if k in dt_ or k in book.slug), None)
    if hit:
        sample = hit
    elif re.search(r"\b(car|auto)\b", nm):  # word match: "credit card" is not a car loan
        sample = ("Car loan", 24500, 0.0699, 485, 100)
    elif "student" in nm:
        sample = ("Student loan", 32000, 0.055, 350, 150)
    elif "credit" in nm or "card" in nm:
        sample = (("Visa card", 6400, 0.2099, 200, 100) if reg["key"] == "CA"
                  else ("Credit card", 7800, 0.2199, 240, 160))
    elif "mortgage" in nm:
        sample = ("Mortgage", 385000, 0.0489, 2190, 300)
    else:
        sample = ("Personal loan", 15000, 0.099, 320, 100)
    ws = book.sheet(L, "Your Loan", "Pay it off faster with an extra payment",
                    desc="Enter the balance, rate and payment, then try different extra payments.",
                    widths=[30, 16, 40], ncols=8)
    book.section(ws, 6, 2, "Loan details", 3)
    rows = [("Loan name", sample[0], None), ("Current balance", sample[1], book.cur),
            ("Interest rate (APR)", sample[2], "0.00%"), ("Regular monthly payment", sample[3], book.cur),
            ("Extra monthly payment", sample[4], book.cur), ("First payment month", book.anchor, book.month)]
    book.input_block(ws, 7, 2, rows)
    book.cf_expr(ws, "C10", "C10<=C8*C9/12", CLAY, CLAY_TINT, True)
    book.note(ws, 10, 4, "Must be more than the monthly interest, or the balance grows.")
    book.calc(ws, 9, 4, '="Monthly interest today: "&ROUND(C8*C9/12,2)', color="6E675C", size=8)
    if reg["key"] == "CA" and ("credit" in nm or "card" in nm):
        book.note(ws, 14, 2, "Canada: each monthly statement shows your minimum payment and an estimate of how long "
                             "paying only the minimum would take. Compare it with the Regular column on the Dashboard.")

    wsch = book.sheet(S, "Payoff Schedule", "Regular payments vs with your extra payment",
                      desc="Side-by-side schedule: regular payment vs regular + extra.",
                      widths=[8, 11, 12, 12, 14, 3, 12, 12, 14], ncols=10)
    wsch.merge_cells("D6:F6")
    wsch.merge_cells("H6:J6")
    book.label(wsch, 6, 4, "Regular payment", serif=True, color=OAK, align="center")
    book.label(wsch, 6, 8, "With extra payment", serif=True, color=MOSS, align="center")
    book.header(wsch, 7, 2, ["Month", "Date", "Payment", "Interest", "Balance", "", "Payment",
                             "Interest", "Balance"])
    f0, fN = 8, 8 + MONTHS - 1
    bal, rate, pay, extra = R(L, 3, 8), R(L, 3, 9), R(L, 3, 10), R(L, 3, 11)
    for i in range(MONTHS):
        r = f0 + i
        book.calc(wsch, r, 2, i + 1, align="center", border=False)
        book.calc(wsch, r, 3, f"=EDATE({R(L, 3, 12)},B{r}-1)", book.month, border=False)
        for (pc, extra_add) in ((4, ""), (8, f"+{extra}")):
            P_, I_, B_ = CL(pc), CL(pc + 1), CL(pc + 2)
            prev = bal if i == 0 else f"{B_}{r - 1}"
            book.calc(wsch, r, pc + 1, f"=IF({prev}<=0,0,ROUND({prev}*{rate}/12,2))", book.cur, border=False)
            book.calc(wsch, r, pc, f"=IF({prev}<=0,0,MIN({prev}+{I_}{r},{pay}{extra_add}))", book.cur,
                      border=False)
            book.calc(wsch, r, pc + 2, f"=IF({prev}<=0,0,ROUND({prev}+{I_}{r}-{P_}{r},2))", book.cur,
                      border=False, bold=True)
    wsch.freeze_panes = "A8"

    wd = book.sheet(D, "Payoff Dashboard", "What your extra payment buys you",
                    desc="Months and interest saved by paying extra, with a balance chart.",
                    widths=[26, 16, 16, 3, 16, 16, 16], ncols=9)
    book.header(wd, 6, 2, ["", "Regular", "With extra"])
    colr = lambda c: RNG(S, c, f0, c, fN)
    lastc = lambda c: R(S, c, fN)
    start = R(L, 3, 12)
    rows = [("Months to pay off", f'=IF({lastc(6)}>0,"30+ yrs",COUNTIF({colr(6)},">0")+1)',
             f'=IF({lastc(10)}>0,"30+ yrs",COUNTIF({colr(10)},">0")+1)', book.num),
            ("Payoff month", f'=IFERROR(EDATE({start},C7-1),"—")', f'=IFERROR(EDATE({start},D7-1),"—")',
             book.month),
            ("Total interest", f"=SUM({colr(5)})", f"=SUM({colr(9)})", book.cur),
            ("Total paid", f"=SUM({colr(4)})", f"=SUM({colr(8)})", book.cur)]
    for i, (lab, a, b, fmt) in enumerate(rows):
        r = 7 + i
        book.label(wd, r, 2, lab)
        book.calc(wd, r, 3, a, fmt, align="right")
        book.calc(wd, r, 4, b, fmt, align="right", bold=True, color=MOSS)
    book.kpi(wd, 12, 2, "Interest saved", "=C9-D9", book.cur0)
    book.kpi(wd, 12, 4, "Months saved", '=IFERROR(C7-D7,"—")', book.num, span=1)
    book.cf_cell(wd, "B13", "greaterThan", [0], MOSS)
    book.line_chart(wd, "F6", Reference(wsch, min_col=3, min_row=f0, max_row=f0 + 179),
                    [(wsch, 6, 7, f0 + 179), (wsch, 10, 7, f0 + 179)], "Balance: regular vs with extra",
                    w=17, h=9, colors=["C9BBA0", MOSS], numfmt=book.cur0)
    ch = wd._charts[-1]
    ch.series[0].tx = SeriesLabel(v="Regular")
    ch.series[1].tx = SeriesLabel(v="With extra")
    ch.x_axis.number_format = "mmm yy"
    book.build_start([
        ("Enter your loan", "On Loan, type the balance, interest rate and your regular monthly payment."),
        ("Try an extra payment", "Change 'Extra monthly payment' and watch the Dashboard update."),
        ("See the schedule", "Schedule shows every payment, regular vs with extra, side by side."),
        ("Stay the course", "Update the balance every few months to keep the plan honest."),
    ])
    return book


