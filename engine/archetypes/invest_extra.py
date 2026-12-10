"""Investment builders beyond the holdings tracker: deposit/bond ladders, fee impact, rental deal (incl. BRRRR)."""
import datetime as dt

from openpyxl.chart import Reference

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R
from archetypes.calculator import _calc_sheet, _inputs, _results


# ------------------------------------------------------------------ ladder (GIC / CD / Treasury / I bond)
def ladder(book):
    ibond = "i-bond" in book.slug
    ca = book.region["key"] == "CA"
    L = "Ladder"
    title = "I Bond Tracker" if ibond else ("GIC Ladder" if ca else "CD & Treasury Ladder")
    ws = book.sheet(L, title, "Every rung: maturity, value and what's coming due",
                    desc="Each deposit or bond with its rate, maturity date, value at maturity and status.",
                    widths=[22, 16, 13, 9, 13, 9, 13, 14, 11, 14] + ([14, 12] if ibond else []), ncols=13)
    book.label(ws, 6, 2, "Today")
    book.calc(ws, 6, 3, "=TODAY()", book.date, border=False)
    if not ibond:
        book.label(ws, 7, 2, "Deposit insurance limit per institution")
        book.inp(ws, 7, 3, 100000 if ca else 250000, book.cur0)
        book.note(ws, 7, 4, ("CDIC" if ca else "FDIC") + " limit (example value; Treasuries are government-backed).")
    h = 9
    if ibond:
        book.header(ws, h, 2, ["Bond", "Amount", "Purchase date", "Rate", "Months held", "", "Lockup ends",
                               "Penalty-free", "Status", "Value now (est.)", "Penalty if cashed", "Net if cashed"])
    else:
        book.header(ws, h, 2, ["Institution", "Product", "Principal", "Rate", "Purchase date", "Months",
                               "Maturity date", "Value at maturity", "Days left", "Status"])
    yr = book.anchor.year
    if ibond:
        rows = [("I bond May", 5000, dt.date(yr - 3, 5, 1), 0.043), ("I bond Nov", 5000, dt.date(yr - 2, 11, 1), 0.0428),
                ("I bond Jan", 10000, dt.date(yr - 1, 1, 15), 0.0397), ("I bond Jun", 2000, dt.date(yr, 6, 1), 0.0398)]
    else:
        inst = ["Maple Credit Union", "Harbour Bank", "North Trust Co."] if ca else ["Treasury (direct)", "First Bank", "Online Bank"]
        prods = ["1-year GIC", "2-year GIC", "3-year GIC", "4-year GIC", "5-year GIC"] if ca else \
            ["26-week T-bill", "1-year CD", "2-year CD", "3-year CD", "5-year Treasury note"]
        rows = [(inst[i % 3], prods[i], 10000, [0.038, 0.037, 0.036, 0.036, 0.037][i], dt.date(yr, 1, 15), [12, 24, 36, 48, 60][i]
                 if ca else [6, 12, 24, 36, 60][i]) for i in range(5)]
    r0, rN = h + 1, h + 20
    for i in range(20):
        r = r0 + i
        d = rows[i] if i < len(rows) else None
        if ibond:
            book.inp(ws, r, 2, d[0] if d else None)
            book.inp(ws, r, 3, d[1] if d else None, book.cur0)
            book.inp(ws, r, 4, d[2] if d else None, book.date)
            book.inp(ws, r, 5, d[3] if d else None, "0.00%")
            book.calc(ws, r, 6, f'=IF(D{r}="","",MAX(0,(YEAR($C$6)-YEAR(D{r}))*12+MONTH($C$6)-MONTH(D{r})))', "0")
            book.calc(ws, r, 8, f'=IF(D{r}="","",EDATE(D{r},12))', book.date)
            book.calc(ws, r, 9, f'=IF(D{r}="","",EDATE(D{r},60))', book.date)
            book.calc(ws, r, 10, f'=IF(D{r}="","",IF($C$6<H{r},"Locked",IF($C$6<I{r},"3-mo penalty","Penalty-free")))',
                      align="center")
            book.calc(ws, r, 11, f'=IF(D{r}="","",C{r}*(1+E{r}/2)^INT(F{r}/6))', book.cur0)
            book.calc(ws, r, 12, f'=IF(D{r}="","",IF(J{r}="3-mo penalty",K{r}*E{r}/4,0))', book.cur0)
            book.calc(ws, r, 13, f'=IF(D{r}="","",IF(J{r}="Locked",0,K{r}-L{r}))', book.cur0, bold=True)
        else:
            book.inp(ws, r, 2, d[0] if d else None)
            book.inp(ws, r, 3, d[1] if d else None)
            book.inp(ws, r, 4, d[2] if d else None, book.cur0)
            book.inp(ws, r, 5, d[3] if d else None, "0.00%")
            book.inp(ws, r, 6, d[4] if d else None, book.date)
            book.inp(ws, r, 7, d[5] if d else None, "0", align="center")
            book.calc(ws, r, 8, f'=IF(OR(F{r}="",G{r}=""),"",EDATE(F{r},G{r}))', book.date)
            book.calc(ws, r, 9, f'=IF(H{r}="","",D{r}*(1+E{r})^(G{r}/12))', book.cur0, bold=True)
            book.calc(ws, r, 10, f'=IF(H{r}="","",H{r}-$C$6)', "0", align="center")
            book.calc(ws, r, 11, f'=IF(H{r}="","",IF(J{r}<0,"Matured",IF(J{r}<=60,"Due soon","Growing")))', align="center")
    if ibond:
        book.cf_status(ws, f"J{r0}:J{rN}", f"$J{r0}", good=("Penalty-free",), bad=("Locked",), warn=("3-mo penalty",))
        book.note(ws, rN + 1, 2, "Composite rate is yours to update every May and November. Value is estimated with "
                                 "semi-annual compounding; the penalty is the last three months' interest.")
        book.label(ws, rN + 3, 2, "Total value now", bold=True)
        book.total(ws, rN + 3, 3, f"=SUM(K{r0}:K{rN})", book.cur0)
        book.label(ws, rN + 4, 2, "Cashable today (net)", bold=True)
        book.total(ws, rN + 4, 3, f"=SUM(M{r0}:M{rN})", book.cur0)
        book.kpi(ws, 6, 6, "Total value now", f"=C{rN + 3}", book.cur0, span=3)
    else:
        book.cf_status(ws, f"K{r0}:K{rN}", f"$K{r0}", good=("Growing",), bad=("Matured",), warn=("Due soon",))
        book.header(ws, rN + 2, 2, ["Institution", "Principal", "Value at maturity", "", "Over the limit?"])
        insts = sorted({d[0] for d in rows})
        for i in range(6):
            r = rN + 3 + i
            book.inp(ws, r, 2, insts[i] if i < len(insts) else None)
            book.calc(ws, r, 3, f'=IF(B{r}="","",SUMIF($B${r0}:$B${rN},B{r},$D${r0}:$D${rN}))', book.cur0)
            book.calc(ws, r, 4, f'=IF(B{r}="","",SUMIF($B${r0}:$B${rN},B{r},$I${r0}:$I${rN}))', book.cur0)
            book.calc(ws, r, 6, f'=IF(B{r}="","",IF(D{r}>$C$7,"Over by "&ROUND(D{r}-$C$7,0),"Covered"))')
        book.cf_expr(ws, f"F{rN + 3}:F{rN + 8}", f'LEFT(F{rN + 3},4)="Over"', CLAY, CLAY_TINT, True)
        book.label(ws, rN + 10, 2, "Total principal", bold=True)
        book.total(ws, rN + 10, 3, f"=SUM(D{r0}:D{rN})", book.cur0)
        book.label(ws, rN + 11, 2, "Average rate (weighted)")
        book.calc(ws, rN + 11, 3, f"=IF(C{rN + 10}=0,0,SUMPRODUCT(D{r0}:D{rN},E{r0}:E{rN})/C{rN + 10})", "0.00%")
        book.label(ws, rN + 12, 2, "Next maturity")
        book.calc(ws, rN + 12, 3, f'=IF(COUNTIF(J{r0}:J{rN},">=0")=0,"",MIN(H{r0}:H{rN}))', book.date)
        book.kpi(ws, 6, 6, "Total at maturity", f"=SUM(I{r0}:I{rN})", book.cur0, span=3)
    ws.freeze_panes = f"A{r0}"
    book.build_start([
        ("List each rung", "Type each deposit or bond: amount, rate, purchase date" + (" (I bonds: composite rate)."
                                                                                     if ibond else " and term in months.")),
        ("Watch the dates", "Status shows what is locked, due soon or ready." if ibond else
         "Maturity date, value at maturity and days left calculate automatically."),
        ("Check coverage" if not ibond else "Before cashing", "Totals by institution are compared with the deposit "
                                                              "insurance limit." if not ibond else
         "Net if cashed shows the value after the 3-month interest penalty."),
        ("Reinvest", "When a rung matures, extend the ladder with a new longest-term rung."),
    ])


# ------------------------------------------------------------------ fee impact
def fee_impact(book):
    ws = _calc_sheet(book, "Fund Fee Impact Calculator", "What a higher fee costs over 10 to 40 years",
                     "Two fee levels side by side: balances, fees paid and the gap, year by year.")
    ca = book.region["key"] == "CA"
    a, end = _inputs(book, ws, [
        ("init", "Starting balance", 50000, book.cur0),
        ("mon", "Monthly contribution", 500, book.cur0),
        ("ret", "Return before fees", 0.065, "0.00%"),
        ("fa", ("MER" if ca else "Expense ratio") + ": higher-fee option", 0.0200, "0.00%"),
        ("fb", ("MER" if ca else "Expense ratio") + ": lower-fee option", 0.0020, "0.00%"),
        ("yrs", "Years", 30, book.num),
    ])
    P = "By Year"
    pr = book.sheet(P, "Year by Year", "Both fee levels, every year", desc="Balances under each fee and the gap.",
                    widths=[8, 16, 16, 16, 16, 16], ncols=8)
    book.header(pr, 6, 2, ["Year", "Higher fee", "Lower fee", "Gap", "Fees paid (higher)", "Fees paid (lower)"])
    Cq = lambda k: f"'Calculator'!{a[k]}"
    for y in range(41):
        r = 7 + y
        book.calc(pr, r, 2, y, align="center")
        if y == 0:
            for c in (3, 4):
                book.calc(pr, r, c, f"={Cq('init')}", book.cur0)
            book.calc(pr, r, 6, 0, book.cur0)
            book.calc(pr, r, 7, 0, book.cur0)
        else:
            for c, fk, fc in ((3, "fa", 6), (4, "fb", 7)):
                L = CL(c)
                bal = f"FV(({Cq('ret')}-{Cq(fk)})/12,12,-{Cq('mon')},-{L}{r - 1})"
                gross = f"FV({Cq('ret')}/12,12,-{Cq('mon')},-{L}{r - 1})"
                book.calc(pr, r, c, f"={bal}", book.cur0)
                book.calc(pr, r, fc, f"={CL(fc)}{r - 1}+({gross})-({bal})", book.cur0)
        book.calc(pr, r, 5, f"=D{r}-C{r}", book.cur0, bold=True)
    pr.freeze_panes = "A7"
    idx = f"MIN(40,MAX(0,{a['yrs']}))+1"
    _results(book, ws, [
        ("a", "Balance, higher fee", f"=INDEX('{P}'!$C$7:$C$47,{idx})", book.cur0),
        ("b", "Balance, lower fee", f"=INDEX('{P}'!$D$7:$D$47,{idx})", book.cur0),
        ("gap", "Cost of the higher fee", "=F8-F7", book.cur0),
        ("pct", "Share of the lower-fee balance lost", "=IF(F8=0,0,F9/F8)", "0.0%"),
        ("f10", "Gap after 10 years", f"='{P}'!$E$17", book.cur0),
        ("f20", "Gap after 20 years", f"='{P}'!$E$27", book.cur0),
        ("f40", "Gap after 40 years", f"='{P}'!$E$47", book.cur0),
    ])
    book.kpi(ws, 16, 5, "Cost of the higher fee", "=F9", book.cur0, span=2)
    book.line_chart(ws, "B19", Reference(pr, min_col=2, min_row=7, max_row=47), [(pr, 3, 6, 47), (pr, 4, 6, 47)],
                    "Balance under each fee", w=22, h=8.5, colors=[CLAY, MOSS], numfmt=book.cur0)
    book.build_start([
        ("Enter your savings", "Starting balance, monthly contribution and return before fees."),
        ("Enter two fees", "The fund you hold and a cheaper alternative."),
        ("Read the gap", "How much the higher fee costs after your chosen years, and at 10, 20 and 40."),
        ("See every year", "By Year shows both balances and the fees paid."),
    ])


# ------------------------------------------------------------------ rental deal / BRRRR
def rental_deal(book):
    brrrr = "brrrr" in book.slug
    ws = book.sheet("Calculator", "BRRRR Analyzer" if brrrr else "Rental Property Deal Analyzer",
                    "Cash flow, cap rate, cash-on-cash" + (" and cash left after the refinance" if brrrr else
                                                          " and break-even occupancy"),
                    desc="Purchase, financing, income and expenses in; NOI, cap rate, cash flow and returns out.",
                    widths=[40, 16, 3, 40, 16], ncols=8)
    rows = [("price", "Purchase price", 320000, book.cur0), ("close", "Closing costs", 9000, book.cur0),
            ("rehab", "Renovation budget", 45000 if brrrr else 0, book.cur0),
            ("down", "Down payment (% of price)", 0.20 if not brrrr else 0.25, "0%"),
            ("rate", "Mortgage rate", 0.065, "0.00%"), ("amort", "Amortization (years)", 30, book.num),
            ("rent", "Monthly rent (all units)", 2650 if not brrrr else 2900, book.cur0),
            ("oth", "Other monthly income (parking, laundry)", 50, book.cur0),
            ("vac", "Vacancy allowance", 0.05, "0%"), ("tax", "Property tax (per year)", 3600, book.cur0),
            ("ins", "Insurance (per year)", 1500, book.cur0), ("maint", "Maintenance (% of rent)", 0.08, "0%"),
            ("capex", "Capital reserve (% of rent)", 0.05, "0%"), ("mgmt", "Property management (% of rent)", 0.08, "0%"),
            ("util", "Utilities & HOA paid by you (per month)", 120, book.cur0)]
    if brrrr:
        rows += [("arv", "After-repair value (ARV)", 420000, book.cur0), ("ltv", "Refinance loan-to-value", 0.75, "0%"),
                 ("rrate", "Refinance rate", 0.068, "0.00%"), ("rcost", "Refinance costs", 4500, book.cur0)]
    a = {}
    book.section(ws, 6, 2, "The deal", 2)
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    gpi = f"(({a['rent']}+{a['oth']})*12)"
    res = [("loan", "Loan amount", f"={a['price']}*(1-{a['down']})", book.cur0),
           ("cash", "Cash invested (down + closing + reno)", f"={a['price']}*{a['down']}+{a['close']}+{a['rehab']}", book.cur0),
           ("gpi", "Gross potential income (per year)", f"={gpi}", book.cur0),
           ("egi", "Effective income after vacancy", f"=F9*(1-{a['vac']})", book.cur0),
           ("opex", "Operating expenses (per year)",
            f"={a['tax']}+{a['ins']}+{a['rent']}*12*({a['maint']}+{a['capex']}+{a['mgmt']})+{a['util']}*12", book.cur0),
           ("noi", "Net operating income (NOI)", "=F10-F11", book.cur0),
           ("cap", "Cap rate (NOI / price)", f"=IF({a['price']}=0,0,F12/{a['price']})", "0.00%"),
           ("ds", "Mortgage payments (per year)", f"=PMT({a['rate']}/12,{a['amort']}*12,-F7)*12", book.cur0),
           ("cf", "Cash flow (per year)", "=F12-F14", book.cur0),
           ("cfm", "Cash flow per month", "=F15/12", book.cur0),
           ("coc", "Cash-on-cash return", "=IF(F8=0,0,F15/F8)", "0.00%"),
           ("beo", "Break-even occupancy", "=IF(F9=0,0,(F11+F14)/F9)", "0.0%"),
           ("dscr", "Debt service coverage (NOI / payments)", "=IF(F14=0,0,F12/F14)", "0.00")]
    if brrrr:
        res += [("newloan", "Refinance loan (ARV x LTV)", f"={a['arv']}*{a['ltv']}", book.cur0),
                ("out", "Cash out after paying off the first loan", f"=F20-F7-{a['rcost']}", book.cur0),
                ("left", "Cash left in the deal", "=MAX(0,F8-F21)", book.cur0),
                ("nds", "New mortgage payments (per year)", f"=PMT({a['rrate']}/12,{a['amort']}*12,-F20)*12", book.cur0),
                ("ncf", "Cash flow after refinance (per year)", "=F12-F23", book.cur0),
                ("ncoc", "Cash-on-cash on cash left", '=IF(F22=0,"All cash back",F24/F22)', "0.0%")]
    book.section(ws, 6, 5, "Results", 2)
    for i, (k, lab, f, fmt) in enumerate(res):
        book.label(ws, 7 + i, 5, lab, bold=k in ("cf", "coc", "left", "ncf"))
        book.calc(ws, 7 + i, 6, f, fmt, bold=k in ("cf", "coc", "left", "ncf"))
    book.cf_cell(ws, "F15:F16", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.cf_cell(ws, "F15:F16", "greaterThan", [0], MOSS, MOSS_TINT, True)
    book.cf_cell(ws, "F18", "greaterThan", [0.85], CLAY, None, True)
    book.note(ws, 7 + len(res), 5, "Break-even occupancy above ~85% leaves little room for a bad year.")
    kr = 9 + len(rows)
    book.kpi(ws, kr, 2, "Cash flow per month", "=F16", book.cur0, span=2)
    book.build_start([
        ("Enter the purchase", "Price, closing costs" + (", renovation budget" if brrrr else "") + " and financing."),
        ("Enter income & expenses", "Rent, vacancy, taxes, insurance and reserves."),
        ("Read the returns", "NOI, cap rate, cash flow, cash-on-cash and break-even occupancy."),
        ("Refinance" if brrrr else "Stress-test", "ARV, loan-to-value and rate show cash pulled out and cash left in."
         if brrrr else "Raise vacancy or the rate and watch cash flow and break-even occupancy."),
    ])
