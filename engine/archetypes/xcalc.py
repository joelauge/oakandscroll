"""Purpose-built calculators (one function per builder name; see registry.py)."""
import datetime as dt

from openpyxl.chart import Reference, Series

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R, RNG
from archetypes.calculator import _calc_sheet, _inputs, _results


def C(a, k, sheet="Calculator"):
    """Sheet-qualified reference for an _inputs address."""
    return f"'{sheet}'!{a[k]}"


def example_flag(book, ws, r, c=2, text="EXAMPLE VALUES: update for the current year. Not official figures."):
    book.label(ws, r, c, text, size=9, bold=True, color=CLAY)


# ================================================================== RRSP vs TFSA
def rrsp_vs_tfsa(book):
    ws = _calc_sheet(book, "RRSP vs TFSA Calculator", "Same pre-tax dollars, two accounts: which leaves more after tax?",
                     "Side-by-side after-tax value of contributing to an RRSP (refund, tax on withdrawal) vs a TFSA.")
    a, end = _inputs(book, ws, [
        ("now", "Marginal tax rate today", 0.3148, "0.00%"),
        ("later", "Tax rate on RRSP withdrawals in retirement", 0.2005, "0.00%"),
        ("amt", "Cash you can set aside each year (after tax)", 4500, book.cur0),
        ("yrs", "Years until you withdraw", 25, book.num),
        ("r", "Expected annual return", 0.06, "0.0%"),
        ("reinv", "Put the RRSP refund back into the RRSP?", "Yes", None, ["Yes", "No"]),
    ])
    book.note(ws, end, 2, "Equal footing: both routes cost you the same cash. Recycling the refund grosses the RRSP "
                          "contribution up to the pre-tax amount.")
    _results(book, ws, [
        ("rc", "RRSP contribution per year", f'=IF({a["reinv"]}="Yes",{a["amt"]}/(1-{a["now"]}),{a["amt"]})',
         book.cur0),
        ("ref", "Tax refund per year (deduction x today's rate)", f"=F7*{a['now']}", book.cur0),
        ("tc", "TFSA contribution per year", f"={a['amt']}", book.cur0),
        ("rg", "RRSP value at withdrawal (before tax)", f"=FV({a['r']},{a['yrs']},-F7)", book.cur0),
        ("rt", "Tax due on the RRSP withdrawal", f"=F10*{a['later']}", book.cur0),
        ("ri", "Refunds spent (total)", f'=IF({a["reinv"]}="Yes",0,F8*{a["yrs"]})', book.cur0),
        ("ra", "RRSP route, after tax", "=F10-F11", book.cur0),
        ("ta", "TFSA route, after tax (tax-free)", f"=FV({a['r']},{a['yrs']},-F9)", book.cur0),
        ("diff", "Difference (RRSP - TFSA)", "=F13-F14", book.cur0),
        ("win", "Comes out ahead", '=IF(ABS(F15)<1,"Tie",IF(F15>0,"RRSP","TFSA"))', None),
        ("be", "Breakeven retirement tax rate", "=IF(F10=0,0,1-F14/F10)", "0.00%"),
    ])
    book.cf_cell(ws, "F15", "greaterThan", [0], MOSS)
    book.cf_cell(ws, "F15", "lessThan", [0], CLAY)
    book.kpi(ws, 19, 5, "Comes out ahead", "=F16", None, span=2)
    ws.merge_cells("B21:C24")
    msg = ('=IF(F16="Tie","It is a tie: your retirement rate equals today\'s rate, so both accounts leave the same '
           'after tax.",IF(F16="RRSP","RRSP wins by "&ROUND(ABS(F15),0)&" because your retirement rate ("'
           '&ROUND(' + a['later'] + '*100,1)&"%) is below the breakeven of "&ROUND(F17*100,1)&"%.","TFSA wins by "'
           '&ROUND(ABS(F15),0)&" because your retirement rate ("&ROUND(' + a['later'] + '*100,1)&"%) is above the '
           'breakeven of "&ROUND(F17*100,1)&"%."))')
    cell = book.calc(ws, 21, 2, msg, border=False)
    cell.alignment = cell.alignment.copy(wrap_text=True, vertical="top")
    book.note(ws, 25, 2, "Recycle the refund and the RRSP wins whenever your retirement rate is below today's. Spend it "
                         "and the TFSA wins unless withdrawals are untaxed. OAS clawback and GIS are not modelled.")
    P = "Projection"
    pr = book.sheet(P, "Year-by-Year", "Both routes, every year", desc="Each year's balances for both routes.",
                    widths=[8, 16, 16, 16, 16, 16], ncols=8)
    book.header(pr, 6, 2, ["Year", "RRSP balance", "Tax if withdrawn", "", "RRSP after tax", "TFSA balance"])
    cr = lambda k: C(a, k)
    for y in range(1, 41):
        r = 6 + y
        book.calc(pr, r, 2, y, align="center")
        book.calc(pr, r, 3, f"=IF(B{r}>{cr('yrs')},\"\",FV({cr('r')},B{r},-'Calculator'!$F$7))", book.cur0)
        book.calc(pr, r, 4, f'=IF(C{r}="","",C{r}*{cr("later")})', book.cur0)
        book.calc(pr, r, 6, f'=IF(C{r}="","",C{r}-D{r})', book.cur0, bold=True)
        book.calc(pr, r, 7, f'=IF(C{r}="","",FV({cr("r")},B{r},-{cr("amt")}))', book.cur0, bold=True)
    pr.freeze_panes = "A7"
    book.line_chart(ws, "E22", Reference(pr, min_col=2, min_row=7, max_row=46), [(pr, 6, 6, 46), (pr, 7, 6, 46)],
                    "After-tax value: RRSP route vs TFSA", w=16, h=8, colors=[OAK, MOSS], numfmt=book.cur0)
    book.build_start([
        ("Enter your tax rates", "Type your marginal rate today and the rate you expect on withdrawals."),
        ("Enter the amount", "Type the pre-tax dollars you can set aside each year and the years to withdrawal."),
        ("Refund choice", "Choose whether you invest the RRSP refund. Spending it changes the answer."),
        ("Read the verdict", "The comparison, the breakeven retirement rate and a plain-language explanation."),
    ])


# ================================================================== lease vs buy
def lease_vs_buy(book):
    ws = book.sheet("Calculator", "Car Lease vs Buy", "Total cost over the same horizon",
                    desc="Lease (return or buy out) vs finance-and-own: total cost and cost per month over your horizon.",
                    widths=[38, 16, 3, 36, 16, 16, 16], ncols=9)
    book.section(ws, 6, 2, "Vehicle & horizon", 2)
    rows = [("price", "Vehicle price (negotiated)", 42000, book.cur0),
            ("tax", "Sales tax rate", 0.13 if book.region["key"] == "CA" else 0.07, "0.00%"),
            ("hor", "Horizon to compare (months)", 60, book.num),
            ("dep", "Depreciation per year (for resale value)", 0.15, "0.0%")]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    book.section(ws, 12, 2, "Lease", 2)
    rows = [("lt", "Lease term (months)", 36, book.num), ("lp", "Monthly lease payment (before tax)", 489, book.cur),
            ("ld", "Down payment / cap cost reduction", 2500, book.cur0),
            ("lf", "Fees at signing (acquisition, etc.)", 895, book.cur0),
            ("ldisp", "Disposition fee at lease end", 395, book.cur0),
            ("lex", "Excess mileage / wear charges (est.)", 0, book.cur0),
            ("res", "Residual (buyout) price", 23500, book.cur0),
            ("bo", "Buy the car at lease end?", "Yes", None)]
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 13 + i, 2, lab)
        book.inp(ws, 13 + i, 3, v, fmt, align="right")
        a[k] = f"$C${13 + i}"
    book.dv_list(ws, a["bo"], ["Yes", "No"], strict=True)
    book.section(ws, 22, 2, "Finance & own", 2)
    rows = [("fd", "Down payment", 5000, book.cur0), ("fr", "Loan rate (APR)", 0.0649, "0.00%"),
            ("ft", "Loan term (months)", 60, book.num), ("ff", "Loan / registration fees", 400, book.cur0)]
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 23 + i, 2, lab)
        book.inp(ws, 23 + i, 3, v, fmt, align="right")
        a[k] = f"$C${23 + i}"
    book.note(ws, 28, 2, "With 'buy at lease end', the horizon should be at least the lease term; with 'return', "
                         "you lease again on the same terms for the rest of the horizon.")
    book.header(ws, 6, 5, ["", "Lease & return", "Lease & buy out", "Finance & own"])
    ws.column_dimensions["G"].width = 16
    n_leases = f"ROUNDUP({a['hor']}/{a['lt']},0)"
    resale_h = f"{a['price']}*(1-{a['dep']})^({a['hor']}/12)"
    bo_loan = f"{a['res']}*(1+{a['tax']})"
    loan = f"MAX(0,{a['price']}*(1+{a['tax']})+{a['ff']}-{a['fd']})"
    pmt = f"PMT({a['fr']}/12,{a['ft']},-{loan})"
    labs = ["Up-front (down + fees)", "Payments made in the horizon (incl. tax)", "Lease-end fees", "Buyout price (incl. tax)",
            "Loan balance still owed at horizon end", "Less: car's value at horizon end", "Net cost over the horizon",
            "Net cost per month", "Monthly payment"]
    for i, lab in enumerate(labs):
        book.label(ws, 7 + i, 5, lab, bold=i == 6)
    f = {
        "E": [f"=({a['ld']}+{a['lf']})*{n_leases}", f"={a['lp']}*(1+{a['tax']})*{a['hor']}",
              f"=({a['ldisp']}+{a['lex']})*{n_leases}", "=0", "=0", "=0", "=SUM(F7:F10)+F11-F12", f"=F13/{a['hor']}",
              f"={a['lp']}*(1+{a['tax']})"],
        "G": [f"={a['ld']}+{a['lf']}", f"={a['lp']}*(1+{a['tax']})*MIN({a['hor']},{a['lt']})", f"={a['lex']}",
              f"=IF({a['hor']}>={a['lt']},{bo_loan},0)", "=0", f"=IF({a['hor']}>={a['lt']},{resale_h},0)",
              "=SUM(G7:G10)+G11-G12", f"=G13/{a['hor']}", f"={a['lp']}*(1+{a['tax']})"],
        "H": [f"={a['fd']}", f"={pmt}*MIN({a['hor']},{a['ft']})", "=0", "=0",
              f"=IF({a['hor']}>={a['ft']},0,-FV({a['fr']}/12,{a['hor']},-{pmt},{loan}))", f"={resale_h}",
              "=SUM(H7:H10)+H11-H12", f"=H13/{a['hor']}", f"={pmt}"],
    }
    cols = {"E": 6, "G": 7, "H": 8}
    for k, fs in f.items():
        for i, ff in enumerate(fs):
            book.calc(ws, 7 + i, cols[k], ff, book.cur if i in (7, 8) else book.cur0, bold=i == 6)
    book.label(ws, 17, 5, "Cheapest over the horizon", bold=True, serif=True)
    book.calc(ws, 17, 6, f'=IF({a["bo"]}="Yes",IF(G13<=H13,IF(G13<=F13,"Lease & buy out","Lease & return"),'
                         f'IF(H13<=F13,"Finance & own","Lease & return")),IF(F13<=H13,"Lease & return","Finance & own"))',
              bold=True, color=MOSS, size=12)
    book.label(ws, 18, 5, "Lease & return vs finance & own")
    book.calc(ws, 18, 6, "=F13-H13", book.cur0)
    book.note(ws, 19, 5, "Positive = leasing costs more. The buy-out column only counts when 'Buy at lease end' is Yes.")
    book.cf_expr(ws, "F13:H13", "F13=MIN($F$13,$H$13,IF($C$20=\"Yes\",$G$13,$F$13))", MOSS, MOSS_TINT, True)
    book.kpi(ws, 21, 5, "Cheapest", "=F17", None, span=3)
    book.bar_chart(ws, "E25", Reference(ws, min_col=6, max_col=8, min_row=6), [], "Net cost over the horizon",
                   w=16, h=8, numfmt=book.cur0)
    ch = ws._charts[-1]
    ch.series.append(Series(Reference(ws, min_col=6, max_col=8, min_row=13), title="Net cost"))
    book._color_series(ch, [OAK])
    book.build_start([
        ("Set the horizon", "Enter the vehicle price, sales tax and how many months you want to compare."),
        ("Enter the lease", "Payment, down payment, fees, residual and whether you'd buy it out."),
        ("Enter the loan", "Down payment, rate and term for financing the same car."),
        ("Compare", "Net cost = everything you pay minus what the car is worth at the end."),
    ])


# ================================================================== debt consolidation
def debt_consolidation(book):
    ws = book.sheet("Calculator", "Debt Consolidation Calculator", "Your debts today vs one consolidation loan",
                    desc="Current debts (balance, APR, payment) vs a consolidation loan: payment, payoff date and interest.",
                    widths=[24, 14, 11, 14, 12, 14, 14, 3, 34, 16], ncols=11)
    book.section(ws, 6, 2, "Your debts today", 6)
    book.header(ws, 7, 2, ["Debt", "Balance", "APR", "Monthly payment", "Months left", "Payoff date", "Interest to go"])
    debts = [("Credit card", 8400, 0.2199, 260), ("Store card", 2100, 0.2899, 90), ("Line of credit", 6500, 0.1145, 180),
             ("Personal loan", 4200, 0.1399, 165)]
    book.label(ws, 5, 9, "Start date")
    book.inp(ws, 5, 10, book.anchor, book.date)
    for i in range(8):
        r = 8 + i
        d = debts[i] if i < len(debts) else (None,) * 4
        book.inp(ws, r, 2, d[0])
        book.inp(ws, r, 3, d[1], book.cur0)
        book.inp(ws, r, 4, d[2], "0.00%")
        book.inp(ws, r, 5, d[3], book.cur0)
        n = f"NPER(D{r}/12,-E{r},C{r})"
        book.calc(ws, r, 6, f'=IF(C{r}="","",IF(E{r}<=C{r}*D{r}/12,"Never",IF(D{r}=0,C{r}/E{r},{n})))', book.num1)
        book.calc(ws, r, 7, f'=IF(OR(F{r}="",F{r}="Never"),"",EDATE($J$5,ROUNDUP(F{r},0)))', book.month)
        book.calc(ws, r, 8, f'=IF(OR(F{r}="",F{r}="Never"),"",E{r}*F{r}-C{r})', book.cur0)
    book.cf_expr(ws, "F8:F15", 'F8="Never"', CLAY, CLAY_TINT, True)
    book.label(ws, 16, 2, "Total", bold=True)
    book.total(ws, 16, 3, "=SUM(C8:C15)", book.cur0)
    book.total(ws, 16, 4, "=IF(C16=0,0,SUMPRODUCT(C8:C15,D8:D15)/C16)", "0.00%")
    book.total(ws, 16, 5, "=SUM(E8:E15)", book.cur0)
    book.total(ws, 16, 6, "=MAX(F8:F15)", book.num1)
    book.total(ws, 16, 7, '=IF(F16=0,"",EDATE($J$5,ROUNDUP(F16,0)))', book.month)
    book.total(ws, 16, 8, "=SUM(H8:H15)", book.cur0)
    book.note(ws, 17, 2, "Average APR is weighted by balance. A payment that doesn't cover the interest never pays off.")
    book.section(ws, 6, 9, "Consolidation loan", 2)
    rows = [("rate", "Loan APR", 0.0999, "0.00%"), ("term", "Term (months)", 48, book.num),
            ("fee", "Origination fee (% of loan)", 0.03, "0.0%"), ("roll", "Add the fee to the loan?", "Yes", None)]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 9, lab)
        book.inp(ws, 7 + i, 10, v, fmt, align="right")
        a[k] = f"$J${7 + i}"
    book.dv_list(ws, a["roll"], ["Yes", "No"], strict=True)
    res = [("Loan amount", f'=IF({a["roll"]}="Yes",C16/(1-{a["fee"]}),C16)', book.cur0),
           ("Fee", f"=J12*{a['fee']}", book.cur0),
           ("New monthly payment", f"=IFERROR(PMT({a['rate']}/12,{a['term']},-J12),0)", book.cur),
           ("Total interest", f"=J14*{a['term']}-J12", book.cur0),
           ("Fee paid up front (if not rolled in)", f'=IF({a["roll"]}="Yes",0,J13)', book.cur0),
           ("Payoff date", f"=EDATE($J$5,{a['term']})", book.month)]
    for i, (lab, f, fmt) in enumerate(res):
        book.label(ws, 12 + i, 9, lab)
        book.calc(ws, 12 + i, 10, f, fmt)
    book.section(ws, 19, 2, "Side by side", 6)
    book.header(ws, 20, 2, ["", "Today", "Consolidated", "Difference"])
    cmp_ = [("Monthly payment", "=E16", "=J14", book.cur),
            ("Months to debt-free", "=F16", f"={a['term']}", book.num1),
            ("Debt-free date", "=G16", "=J17", book.month),
            ("Interest + fees", "=H16", "=J15+J13", book.cur0)]
    for i, (lab, f1, f2, fmt) in enumerate(cmp_):
        r = 21 + i
        book.label(ws, r, 2, lab, bold=True)
        book.calc(ws, r, 3, f1, fmt)
        book.calc(ws, r, 4, f2, fmt)
        book.calc(ws, r, 5, f"=IF(OR(C{r}=\"\",D{r}=\"\"),\"\",D{r}-C{r})" if i != 2 else "=\"\"",
                  fmt if i != 2 else None, bold=True)
    book.cf_cell(ws, "E21:E24", "lessThan", [0], MOSS, MOSS_TINT, True)
    book.cf_cell(ws, "E21:E24", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.label(ws, 26, 2, "Verdict", bold=True, serif=True)
    book.calc(ws, 26, 3, '=IF(COUNTIF(F8:F15,"Never")>0,"Consolidate: at least one debt never pays off as is",'
                         f'IF(E24<0,"Consolidating saves "&TEXT(-E24,"{book.region['symbol']}#,##0")&" in interest and fees",'
                         f'"Consolidating costs "&TEXT(E24,"{book.region['symbol']}#,##0")&" more in interest and fees"))', bold=True, color=OAK)
    book.label(ws, 28, 2, "Keep paying today's total on the new loan:")
    book.calc(ws, 29, 2, "Months to debt-free")
    book.calc(ws, 29, 3, f"=IFERROR(NPER({a['rate']}/12,-E16,J12),\"\")", book.num1, bold=True)
    book.calc(ws, 30, 2, "Interest + fees")
    book.calc(ws, 30, 3, '=IF(C29="","",E16*C29-J12+J13)', book.cur0, bold=True)
    book.kpi(ws, 19, 9, "Interest + fees saved", "=-E24", book.cur0, span=2)
    book.build_start([
        ("List your debts", "Enter each balance, APR and the monthly payment you make today."),
        ("Enter the loan offer", "Rate, term and origination fee; choose whether the fee is added to the loan."),
        ("Compare", "Payment, debt-free date and total interest + fees, side by side."),
        ("Try the hybrid", "Keep paying today's total on the new loan to finish even sooner."),
    ])


def _band(vals, uppers, x):
    """Value from `vals` for the first upper bound in ascending `uppers` that is >= x (no array formulas)."""
    m = f"MATCH({x},{uppers},1)"
    return f"INDEX({vals},IFERROR(IF(INDEX({uppers},{m})<{x},{m}+1,{m}),1))"


# ================================================================== affordability (Canada)
def afford_ca(book):
    ws = book.sheet("Calculator", "Mortgage Affordability & Stress Test", "GDS / TDS at the qualifying rate",
                    desc="Maximum mortgage and home price that pass GDS/TDS at the stress-test rate, with CMHC premium.",
                    widths=[40, 16, 3, 40, 16], ncols=8)
    book.section(ws, 6, 2, "Household & debts", 2)
    rows = [("inc", "Gross household income (per year)", 145000, book.cur0),
            ("ptax", "Property tax (per month)", 450, book.cur0),
            ("heat", "Heating (per month)", 120, book.cur0),
            ("condo", "Condo fees (per month)", 0, book.cur0),
            ("debt", "Other debt payments (per month)", 650, book.cur0),
            ("down", "Down payment available", 90000, book.cur0),
            ("rate", "Contract mortgage rate", 0.0459, "0.00%"),
            ("amort", "Amortization (years)", 25, book.num)]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    book.section(ws, 16, 2, "Lender rules", 2)
    example_flag(book, ws, 15, 2, "EXAMPLE VALUES: confirm current rules with your lender.")
    rows = [("gds", "GDS limit", 0.39, "0%"), ("tds", "TDS limit", 0.44, "0%"),
            ("floor", "Stress-test floor rate", 0.0525, "0.00%"), ("buf", "Stress-test buffer over contract rate", 0.02, "0.00%"),
            ("cap", "Insured-mortgage price cap", 1500000, book.cur0),
            ("t1", "Min down: % of the first", 0.05, "0%"), ("t1a", "   ...up to", 500000, book.cur0),
            ("t2", "Min down: % of the portion above", 0.10, "0%"),
            ("t3", "Min down at or above the price cap", 0.20, "0%")]
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 17 + i, 2, lab)
        book.inp(ws, 17 + i, 3, v, fmt, align="right")
        a[k] = f"$C${17 + i}"
    book.header(ws, 27, 2, ["Loan-to-value up to", "CMHC premium"])
    prem = [(0.65, 0.006), (0.75, 0.017), (0.80, 0.024), (0.85, 0.028), (0.90, 0.031), (0.95, 0.04)]
    for i, (l, p) in enumerate(prem):
        book.inp(ws, 28 + i, 2, l, "0%", align="right")
        book.inp(ws, 28 + i, 3, p, "0.00%", align="right")
    LT, PT = "$B$28:$B$33", "$C$28:$C$33"
    book.note(ws, 34, 2, "Premium applies to the whole loan when down payment is under 20%; it is added to the mortgage.")
    G = "Price Grid"
    qr = f"MAX({a['floor']},{a['rate']}+{a['buf']})"
    book.section(ws, 6, 5, "Results", 2)
    res = [("qr", "Qualifying (stress-test) rate", f"={qr}", "0.00%"),
           ("gdsp", "Max housing payment under GDS", f"={a['inc']}/12*{a['gds']}-{a['ptax']}-{a['heat']}-{a['condo']}*0.5",
            book.cur0),
           ("tdsp", "Max housing payment under TDS",
            f"={a['inc']}/12*{a['tds']}-{a['ptax']}-{a['heat']}-{a['condo']}*0.5-{a['debt']}", book.cur0),
           ("maxp", "Max mortgage payment (lower of the two)", "=MAX(0,MIN(F8,F9))", book.cur0),
           ("bind", "Limited by", '=IF(F9<F8,"TDS (other debts)","GDS")', None),
           ("ml", "Max mortgage at the qualifying rate", f"=PV((1+F7/2)^(1/6)-1,{a['amort']}*12,-F10)", book.cur0),
           ("price", "Maximum home price", f"=MAX('{G}'!$H$7:$H$606)", book.cur0),
           ("mind", "Minimum down payment at that price",
            f"=IF(F13>={a['cap']},F13*{a['t3']},MIN(F13,{a['t1a']})*{a['t1']}+MAX(0,F13-{a['t1a']})*{a['t2']})", book.cur0),
           ("ltv", "Loan-to-value", f"=IF(F13=0,0,(F13-MIN({a['down']},F13))/F13)", "0.0%"),
           ("prem", "CMHC premium", f'=IF(F15<=0.8,0,{_band(PT, LT, "F15")}*(F13-MIN({a["down"]},F13)))', book.cur0),
           ("tot", "Total mortgage (incl. premium)", f"=F13-MIN({a['down']},F13)+F16", book.cur0),
           ("pay", "Payment at your contract rate", f"=PMT((1+{a['rate']}/2)^(1/6)-1,{a['amort']}*12,-F17)", book.cur0),
           ("g2", "GDS at that price (at qualifying rate)",
            f"=(PMT((1+F7/2)^(1/6)-1,{a['amort']}*12,-F17)+{a['ptax']}+{a['heat']}+{a['condo']}*0.5)/({a['inc']}/12)", "0.0%"),
           ("t2", "TDS at that price (at qualifying rate)", f"=F19+{a['debt']}/({a['inc']}/12)", "0.0%")]
    for i, (k, lab, f, fmt) in enumerate(res):
        r = 7 + i
        book.label(ws, r, 5, lab, bold=k in ("price",))
        book.calc(ws, r, 6, f, fmt, bold=k in ("price", "maxp"))
    book.note(ws, 21, 5, "Max price is searched in 5,000 steps and is the highest price that passes every rule.")
    book.kpi(ws, 23, 5, "Maximum home price", "=F13", book.cur0, span=2)
    # price grid
    gw = book.sheet(G, "Price Grid", "Every price from 50,000 in 5,000 steps, tested against the rules",
                    desc="The search behind the maximum price: down payment rules, CMHC premium and payment limit.",
                    widths=[14, 14, 14, 10, 12, 16, 14], ncols=9)
    book.header(gw, 6, 2, ["Price", "Min down", "Down used", "LTV", "Premium", "Total loan", "Passes: price"])
    Cq = lambda k: f"'Calculator'!{a[k]}"
    for i in range(600):
        r = 7 + i
        book.calc(gw, r, 2, 50000 + 5000 * i, book.cur0, border=False)
        book.calc(gw, r, 3, f"=IF(B{r}>={Cq('cap')},B{r}*{Cq('t3')},MIN(B{r},{Cq('t1a')})*{Cq('t1')}+MAX(0,B{r}-{Cq('t1a')})*{Cq('t2')})",
                  book.cur0, border=False)
        book.calc(gw, r, 4, f"=MIN({Cq('down')},B{r})", book.cur0, border=False)
        book.calc(gw, r, 5, f"=(B{r}-D{r})/B{r}", "0.0%", border=False)
        book.calc(gw, r, 6, f"=IF(E{r}<=0.8,0,IF(E{r}>INDEX('Calculator'!{LT},6),0,"
                            f"{_band(chr(39) + 'Calculator' + chr(39) + '!' + PT, chr(39) + 'Calculator' + chr(39) + '!' + LT, f'E{r}')}))",
                  "0.00%", border=False)
        book.calc(gw, r, 7, f"=(B{r}-D{r})*(1+F{r})", book.cur0, border=False)
        ok = (f"AND(D{r}>=C{r},G{r}<='Calculator'!$F$12,OR(E{r}<=0.8,AND(B{r}<{Cq('cap')},"
              f"E{r}<=INDEX('Calculator'!{LT},6))))")
        book.calc(gw, r, 8, f"=IF({ok},B{r},0)", book.cur0, border=False, bold=True)
    gw.freeze_panes = "A7"
    book.build_start([
        ("Enter your household", "Income, property tax, heating, condo fees and other debt payments."),
        ("Enter down payment & rate", "Your down payment and the contract rate you've been offered."),
        ("Check the rules", "GDS/TDS limits, stress-test floor, minimum down payment and CMHC premiums are example values."),
        ("Read the result", "Max mortgage, max price, minimum down payment and the premium at that price."),
    ])


# ================================================================== affordability (US)
def afford_us(book):
    ws = book.sheet("Calculator", "Home Affordability Calculator", "Front-end and back-end DTI, with taxes, insurance and PMI",
                    desc="Maximum home price from income and debts using front- and back-end DTI limits.",
                    widths=[40, 16, 3, 40, 16], ncols=8)
    book.section(ws, 6, 2, "Your numbers", 2)
    rows = [("inc", "Gross household income (per year)", 110000, book.cur0),
            ("debt", "Monthly debt payments (car, student, cards)", 550, book.cur0),
            ("down", "Down payment available", 45000, book.cur0),
            ("rate", "Mortgage rate", 0.0665, "0.000%"),
            ("term", "Term (years)", 30, book.num),
            ("ptax", "Property tax (% of price per year)", 0.011, "0.00%"),
            ("ins", "Homeowners insurance (per year)", 1800, book.cur0),
            ("hoa", "HOA dues (per month)", 0, book.cur0),
            ("pmi", "PMI (% of loan per year, if under 20% down)", 0.0065, "0.00%"),
            ("fe", "Front-end DTI limit (housing)", 0.28, "0%"),
            ("be", "Back-end DTI limit (housing + debts)", 0.36, "0%")]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    example_flag(book, ws, 19, 2, "EXAMPLE VALUES: lender limits and PMI rates vary.")
    k = f"(-PMT({a['rate']}/12,{a['term']}*12,1))"
    t = f"({a['ptax']}/12)"
    c = f"({a['ins']}/12+{a['hoa']})"
    book.section(ws, 6, 5, "Results", 2)
    res = [("fe", "Max housing payment (front-end)", f"={a['inc']}/12*{a['fe']}", book.cur0),
           ("be", "Max housing payment (back-end)", f"={a['inc']}/12*{a['be']}-{a['debt']}", book.cur0),
           ("max", "Max total housing payment (PITI + HOA)", "=MAX(0,MIN(F7,F8))", book.cur0),
           ("bind", "Limited by", '=IF(F8<F7,"Back-end (debts)","Front-end")', None),
           ("p1", "Max price without PMI", f"=(F9-{c}+{k}*{a['down']})/({k}+{t})", book.cur0),
           ("p2", "Max price with PMI", f"=(F9-{c}+({k}+{a['pmi']}/12)*{a['down']})/({k}+{a['pmi']}/12+{t})", book.cur0),
           ("price", "Maximum home price", f"=MAX(0,IF({a['down']}>=0.2*F11,F11,MAX(F12,MIN(F11,{a['down']}/0.2))))",
            book.cur0),
           ("loan", "Loan amount", f"=MAX(0,F13-{a['down']})", book.cur0),
           ("pi", "Principal & interest", f"=F14*{k}", book.cur0),
           ("tx", "Property tax", f"=F13*{t}", book.cur0),
           ("in", "Insurance + HOA", f"={c}", book.cur0),
           ("pm", "PMI", f"=IF(F13=0,0,IF(F14/F13>0.8,F14*{a['pmi']}/12,0))", book.cur0),
           ("piti", "Total monthly housing payment", "=SUM(F15:F18)", book.cur0),
           ("fr", "Front-end ratio at that price", f"=F19/({a['inc']}/12)", "0.0%"),
           ("br", "Back-end ratio at that price", f"=(F19+{a['debt']})/({a['inc']}/12)", "0.0%"),
           ("dp", "Down payment %", "=IF(F13=0,0,MIN(1,{d}/F13))".format(d=a["down"]), "0.0%")]
    for i, (kk, lab, f, fmt) in enumerate(res):
        book.label(ws, 7 + i, 5, lab, bold=kk in ("price", "piti"))
        book.calc(ws, 7 + i, 6, f, fmt, bold=kk in ("price", "piti"))
    book.kpi(ws, 25, 5, "Maximum home price", "=F13", book.cur0, span=2)
    book.header(ws, 29, 2, ["Home price", "Monthly payment", "", "Front-end", "Back-end"])
    for i in range(9):
        r = 30 + i
        book.calc(ws, r, 2, f"=ROUND($F$13*{0.8 + 0.05 * i},-3)", book.cur0)
        loan = f"MAX(0,B{r}-{a['down']})"
        book.calc(ws, r, 3, f"={loan}*{k}+B{r}*{t}+{c}+IF(B{r}=0,0,IF({loan}/B{r}>0.8,{loan}*{a['pmi']}/12,0))",
                  book.cur0)
        book.calc(ws, r, 5, f"=C{r}/({a['inc']}/12)", "0.0%")
        book.calc(ws, r, 6, f"=(C{r}+{a['debt']})/({a['inc']}/12)", "0.0%")
    book.cf_expr(ws, "E30:F38", f"E30>{a['fe']}", CLAY)
    book.note(ws, 39, 2, "Prices from 80% to 120% of your maximum. Clay ratios are over your limits.")
    book.build_start([
        ("Enter income & debts", "Gross household income and monthly debt payments."),
        ("Enter the costs", "Down payment, rate, property tax, insurance, HOA and PMI."),
        ("Set the limits", "Front-end and back-end DTI limits (28/36 is a common guideline)."),
        ("Read the result", "Max price and its full monthly payment, PITI + HOA + PMI."),
    ])


# ================================================================== retirement projection (multi-account)
def retirement_projection(book):
    ca = book.region["key"] == "CA"
    us = book.region["key"] == "US"
    ws = book.sheet("Calculator", "Retirement Savings Projector",
                    "Every account, employer match, salary growth and the income gap",
                    desc="Your assumptions and the retirement income gap in today's dollars.",
                    widths=[44, 16, 3, 48, 17], ncols=8)
    book.section(ws, 6, 2, "You", 2)
    b1 = "CPP estimate (per year, today's $)" if ca else "Social Security estimate (per year, today's $)"
    b1a = "CPP start age" if ca else "Social Security claiming age"
    rows = [("age", "Current age", 35, book.num), ("ret", "Retirement age", 65, book.num),
            ("end", "Plan to age", 92, book.num), ("sal", "Salary today", 85000, book.cur0),
            ("g", "Salary growth per year", 0.025, "0.0%"), ("rpre", "Return before retirement", 0.06, "0.0%"),
            ("rpost", "Return in retirement", 0.045, "0.0%"), ("inf", "Inflation", 0.025, "0.0%"),
            ("target", "Retirement income target (per year, today's $)", 60000, book.cur0),
            ("b1", b1, 11000 if ca else 24000, book.cur0), ("b1a", b1a, 65 if ca else 67, book.num)]
    if ca:
        rows += [("b2", "OAS estimate (per year, today's $)", 8800, book.cur0), ("b2a", "OAS start age", 65, book.num)]
    else:
        rows += [("b2", "Pension or other income (per year, today's $)", 0, book.cur0),
                 ("b2a", "Pension start age", 65, book.num)]
    rows.append(("tax", "Average tax rate on pre-tax withdrawals", 0.15 if ca else 0.12, "0.0%"))
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    book.note(ws, 7 + len(rows), 2, "Benefit amounts are your own estimates" + (" (My Service Canada Account)."
                                    if ca else " (your Social Security Statement)."))
    AC = "Accounts"
    acw = book.sheet(AC, "Accounts", "Balances, your contributions and employer match",
                     desc="Each account: tax treatment, balance, your contribution % and employer match.",
                     widths=[26, 13, 15, 14, 14, 14, 17], ncols=9)
    a0 = 6
    book.header(acw, a0, 2, ["Account", "Tax treatment", "Balance today", "You contribute (% of salary)",
                             "Employer match (% of yours)", "Match up to (% of salary)", "Balance at retirement"])
    if ca:
        accts = [("RRSP", "Pre-tax", 42000, 0.05, 0, 0), ("Workplace pension (DC)", "Pre-tax", 28000, 0.05, 1.0, 0.05),
                 ("TFSA", "Tax-free", 31000, 0.04, 0, 0), ("Non-registered", "Taxable", 8000, 0.01, 0, 0)]
    else:
        accts = [("401(k)", "Pre-tax", 64000, 0.08, 0.5, 0.06), ("Roth IRA", "Tax-free", 22000, 0.05, 0, 0),
                 ("HSA", "Tax-free", 6000, 0.03, 0, 0), ("Traditional IRA", "Pre-tax", 9000, 0, 0, 0),
                 ("Brokerage", "Taxable", 12000, 0.02, 0, 0)]
    P = "Projection"
    nyears = 50
    Cq = lambda k: f"'Calculator'!{a[k]}"
    for i in range(6):
        r = a0 + 1 + i
        ac = accts[i] if i < len(accts) else (None,) * 6
        book.inp(acw, r, 2, ac[0])
        book.inp(acw, r, 3, ac[1], align="center")
        book.inp(acw, r, 4, ac[2], book.cur0)
        book.inp(acw, r, 5, ac[3], "0.0%")
        book.inp(acw, r, 6, ac[4], "0%")
        book.inp(acw, r, 7, ac[5], "0.0%")
        col = CL(4 + i)
        book.calc(acw, r, 8, f'=IF(B{r}="","",INDEX(\'{P}\'!${col}$7:${col}${7 + nyears},{Cq("ret")}-{Cq("age")}+1))',
                  book.cur0, bold=True)
    book.dv_list(acw, f"C{a0 + 1}:C{a0 + 6}", ["Pre-tax", "Tax-free", "Taxable"], strict=True)
    book.label(acw, a0 + 7, 2, "Total", bold=True)
    book.total(acw, a0 + 7, 4, f"=SUM(D{a0 + 1}:D{a0 + 6})", book.cur0)
    book.total(acw, a0 + 7, 8, f"=SUM(H{a0 + 1}:H{a0 + 6})", book.cur0)
    book.note(acw, a0 + 9, 2, "Match: e.g. 50% of what you put in, on contributions up to 6% of salary.")
    # projection sheet
    pr = book.sheet(P, "Year-by-Year Projection", "Salary, contributions and every account to retirement",
                    desc="Each year to retirement: salary, contributions with match, and each account's balance.",
                    widths=[7, 13] + [14] * 6 + [15, 15, 14], ncols=13)
    book.header(pr, 6, 2, ["Age", "Salary"] + [f"Account {i + 1}" for i in range(6)] +
                ["Total", "In today's $", "Contributions"])
    for i in range(6):
        pr.cell(6, 4 + i).value = f"=IF('{AC}'!B{a0 + 1 + i}=\"\",\"(empty slot)\",'{AC}'!B{a0 + 1 + i})"
    for y in range(nyears + 1):
        r = 7 + y
        book.calc(pr, r, 2, f"={Cq('age')}+{y}", book.num, align="center")
        book.calc(pr, r, 3, f"={Cq('sal')}*(1+{Cq('g')})^{max(0, y - 1)}" if y else f"={Cq('sal')}", book.cur0)
        for i in range(6):
            col = 4 + i
            ar = a0 + 1 + i
            cR = lambda c, ar=ar: f"'{AC}'!${c}${ar}"
            contrib = f"C{r}*({cR('E')}+{cR('F')}*MIN({cR('E')},{cR('G')}))"
            if y == 0:
                f = f'=IF({cR("B")}="",0,{cR("D")})'
            else:
                L = CL(col)
                f = f'=IF({cR("B")}="",0,IF(B{r}>{Cq("ret")},{L}{r - 1},{L}{r - 1}*(1+{Cq("rpre")})+{contrib}))'
            book.calc(pr, r, col, f, book.cur0, border=False)
        book.calc(pr, r, 10, f"=SUM(D{r}:I{r})", book.cur0, bold=True)
        book.calc(pr, r, 11, f"=J{r}/(1+{Cq('inf')})^{y}", book.cur0)
        if y == 0:
            book.calc(pr, r, 12, 0, book.cur0)
        else:
            book.calc(pr, r, 12, f"=IF(B{r}>{Cq('ret')},0,J{r}-J{r - 1}*(1+{Cq('rpre')}))", book.cur0)
    pr.freeze_panes = "C7"
    yrs = f"({a['ret']}-{a['age']})"
    real = f"((1+{a['rpost']})/(1+{a['inf']})-1)"
    n_ret = f"({a['end']}-{a['ret']})"
    pretax = f"SUMIF('{AC}'!C{a0 + 1}:C{a0 + 6},\"Pre-tax\",'{AC}'!H{a0 + 1}:H{a0 + 6})"
    book.section(ws, 6, 5, "At retirement", 5)
    res = [("Years to retirement", f"={yrs}", book.num),
           ("Savings at retirement", f"='{AC}'!H{a0 + 7}", book.cur0),
           ("...in today's dollars", f"=F8/(1+{a['inf']})^F7", book.cur0),
           ("Share in pre-tax accounts", f"=IF(F8=0,0,{pretax}/F8)", "0%"),
           ("Income savings can provide (today's $, before tax)", f"=IF(F9=0,0,PMT({real},{n_ret},-F9,0,1))", book.cur0),
           ("...after tax on pre-tax withdrawals", f"=F11*(1-{a['tax']}*F10)", book.cur0),
           ("Government benefits & pension (today's $)", f"={a['b1']}+{a['b2']}", book.cur0),
           ("Total retirement income", "=F12+F13", book.cur0),
           ("Your target", f"={a['target']}", book.cur0),
           ("Income gap (target - total)", "=F15-F14", book.cur0),
           ("Extra savings needed per year to close the gap",
            f"=IF(F16<=0,0,PMT({a['rpre']},F7,0,-PV({real},{n_ret},-F16/(1-{a['tax']}*F10),0,1)*(1+{a['inf']})^F7))",
            book.cur0)]
    for i, (lab, f, fmt) in enumerate(res):
        book.label(ws, 7 + i, 5, lab, bold=i in (9, 10))
        book.calc(ws, 7 + i, 6, f, fmt, bold=i in (9, 10))
    book.cf_cell(ws, "F16", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.cf_cell(ws, "F16", "lessThanOrEqual", [0], MOSS, MOSS_TINT, True)
    book.note(ws, 18, 5, "Income assumes balances are drawn down evenly (inflation-indexed) from retirement to the "
                         "plan-to age. Benefits count once they start; bridge any years before.")
    book.kpi(ws, 20, 5, "Income gap per year (today's $)", "=F16", book.cur0, span=4)
    book.line_chart(ws, "B24", Reference(pr, min_col=2, min_row=7, max_row=7 + nyears),
                    [(pr, 10, 6, 7 + nyears), (pr, 11, 6, 7 + nyears)], "Savings: nominal and in today's dollars",
                    w=22, h=8.5, colors=[OAK, MOSS], numfmt=book.cur0)
    book.build_start([
        ("Describe yourself", "Age, retirement age, salary, growth, returns and inflation."),
        ("List your accounts", "Each account's balance, your contribution % and any employer match."),
        ("Add benefits", ("CPP and OAS" if ca else "Social Security" if us else "Government benefits") +
         " as your own estimates in today's dollars."),
        ("Read the gap", "Projected income vs your target, and the extra savings per year to close the gap."),
    ])


# ================================================================== realtor commission
def realtor_commission(book):
    ca = book.region["key"] == "CA"
    S, D, M = "Plan", "Deals", "Summary"
    ws = book.sheet(S, "Commission Plan", "Your brokerage split, cap, fees and tax set-aside",
                    desc="Your brokerage terms: split, annual cap, fees, team split and tax set-aside rate.",
                    widths=[44, 16, 3, 40], ncols=6)
    rows = [("Your share of commission (after team, before cap)", 0.70, "0%", "e.g. 70/30 split = 70%"),
            ("Annual cap (most you pay the brokerage per year)", 21000, book.cur0, "0 = no cap"),
            ("Brokerage transaction fee per deal", 395, book.cur0, ""),
            ("Monthly desk / franchise fee", 150, book.cur0, ""),
            ("Default team split to team lead", 0.0, "0%", "if you're on a team"),
            ("Default commission rate (your side)", 0.025, "0.00%", ""),
            ("Tax set-aside rate", 0.30, "0%", "income tax + " + ("CPP" if ca else "self-employment tax")),
            ("Year to report", book.anchor.year, "0", ""),
            ("Income goal for the year (net)", 120000, book.cur0, "")]
    book.section(ws, 6, 2, "Your terms", 2)
    for i, (lab, v, fmt, nt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        if nt:
            book.note(ws, 7 + i, 4, nt)
    P = lambda r: f"'{S}'!$C${r}"
    wd = book.sheet(D, "Deal Log", "Every closing: commission, splits, cap and your net",
                    desc="One row per closing; splits, cap and fees calculate automatically.",
                    widths=[13, 24, 9, 14, 9, 13, 9, 12, 9, 12, 9, 13, 13, 11, 13, 12, 7], ncols=19)
    book.header(wd, 6, 2, ["Close date", "Property / client", "Side", "Sale price", "Comm. %", "Gross commission",
                           "Referral %", "Referral fee", "Team %", "Team share", "Your split", "Brokerage (before cap)",
                           "Brokerage paid", "Deal fee", "Net to you", "Tax set-aside", "Year"])
    deals = [(dt.date(book.anchor.year, 1, 24), "12 Birch Lane", "Buyer", 615000, 0.025, 0.0),
             (dt.date(book.anchor.year, 2, 18), "88 Harbour St #1402", "Seller", 498000, 0.025, 0.25),
             (dt.date(book.anchor.year, 3, 30), "7 Orchard Crt", "Seller", 879000, 0.025, 0.0),
             (dt.date(book.anchor.year, 5, 9), "301 King Rd", "Buyer", 725000, 0.025, 0.0),
             (dt.date(book.anchor.year, 6, 21), "45 Maple Ave", "Buyer", 560000, 0.02, 0.0),
             (dt.date(book.anchor.year, 7, 30), "19 Ridge Dr", "Seller", 1150000, 0.025, 0.0),
             (dt.date(book.anchor.year, 9, 12), "5 Elm St", "Buyer", 640000, 0.025, 0.0)]
    n = 150
    for i in range(n):
        r = 7 + i
        d = deals[i] if i < len(deals) else None
        book.inp(wd, r, 2, d[0] if d else None, book.date)
        book.inp(wd, r, 3, d[1] if d else None)
        book.inp(wd, r, 4, d[2] if d else None, align="center")
        book.inp(wd, r, 5, d[3] if d else None, book.cur0)
        book.inp(wd, r, 6, d[4] if d else None, "0.00%")
        book.calc(wd, r, 7, f'=IF(E{r}="","",E{r}*F{r})', book.cur0, border=False)
        book.inp(wd, r, 8, d[5] if d else None, "0%")
        book.calc(wd, r, 9, f'=IF(G{r}="","",G{r}*N(H{r}))', book.cur0, border=False)
        book.inp(wd, r, 10, f'=IF(B{r}="","",{P(11)})' if d else None, "0%")
        book.calc(wd, r, 11, f'=IF(G{r}="","",(G{r}-I{r})*N(J{r}))', book.cur0, border=False)
        book.calc(wd, r, 12, f'=IF(G{r}="","",{P(7)})', "0%", border=False)
        book.calc(wd, r, 13, f'=IF(G{r}="","",(G{r}-I{r}-K{r})*(1-L{r}))', book.cur0, border=False)
        prior = "0" if i == 0 else f"SUMIFS($N$7:N{r - 1},$R$7:R{r - 1},R{r})"
        book.calc(wd, r, 14, f'=IF(G{r}="","",IF({P(8)}<=0,M{r},MIN(M{r},MAX(0,{P(8)}-{prior}))))', book.cur0,
                  border=False)
        book.calc(wd, r, 15, f'=IF(G{r}="","",{P(9)})', book.cur0, border=False)
        book.calc(wd, r, 16, f'=IF(G{r}="","",G{r}-I{r}-K{r}-N{r}-O{r})', book.cur0, border=False, bold=True)
        book.calc(wd, r, 17, f'=IF(P{r}="","",P{r}*{P(13)})', book.cur0, border=False)
        book.calc(wd, r, 18, f'=IF(B{r}="","",YEAR(B{r}))', "0", border=False, color="9A917F")
    book.dv_list(wd, f"D7:D{6 + n}", ["Buyer", "Seller", "Both", "Referral", "Lease"])
    book.note(wd, 8 + n, 2, "Enter deals in date order: the cap uses brokerage paid on earlier deals in the same year.")
    wd.freeze_panes = "D7"
    rng = lambda c: RNG(D, c, 7, c, 6 + n)
    yr = P(14)
    wm = book.sheet(M, "Commission Summary", "Year to date: gross, splits, cap, net and tax set-aside",
                    desc="Year-to-date gross commission, brokerage paid vs cap, net income and tax set-aside.",
                    widths=[34, 16, 3, 13, 14, 14, 14, 14, 14], ncols=10)
    inyr = f"{rng(18)},{yr}"
    kp = [("Deals closed", f"=COUNTIFS({inyr})", book.num), ("Sales volume", f"=SUMIFS({rng(5)},{inyr})", book.cur0),
          ("Gross commission income", f"=SUMIFS({rng(7)},{inyr})", book.cur0),
          ("Referral fees paid", f"=SUMIFS({rng(9)},{inyr})", book.cur0),
          ("Team share paid", f"=SUMIFS({rng(11)},{inyr})", book.cur0),
          ("Brokerage paid", f"=SUMIFS({rng(14)},{inyr})", book.cur0),
          ("Cap remaining", f"=IF({P(8)}<=0,0,MAX(0,{P(8)}-C12))", book.cur0),
          ("Deal fees", f"=SUMIFS({rng(15)},{inyr})", book.cur0),
          ("Desk fees (12 months)", f"={P(10)}*12", book.cur0),
          ("Net commission income", "=SUMIFS(" + rng(16) + "," + inyr + ")-C15", book.cur0),
          ("Tax set-aside", f"=C16*{P(13)}", book.cur0),
          ("Take-home after tax set-aside", "=C16-C17", book.cur0),
          ("Average net per deal", "=IF(C7=0,0,(C16+C15)/C7)", book.cur0),
          ("Deals still needed for your goal", f"=IF(C19<=0,0,MAX(0,ROUNDUP(({P(15)}-C16)/C19,0)))", book.num)]
    book.section(ws=wm, r=6, c=2, text="Year to date", span=2)
    for i, (lab, f, fmt) in enumerate(kp):
        book.label(wm, 7 + i, 2, lab, bold=lab.startswith("Net"))
        book.calc(wm, 7 + i, 3, f, fmt, bold=lab.startswith("Net"))
    book.cf_expr(wm, "C13", f"AND({P(8)}>0,C13=0)", MOSS, MOSS_TINT, True)
    book.header(wm, 6, 5, ["Month", "Gross", "Brokerage", "Net", "Tax set-aside"])
    for m in range(12):
        r = 7 + m
        book.calc(wm, r, 5, f"=DATE({yr},{m + 1},1)", book.mon)
        w_ = f'{rng(2)},">="&E{r},{rng(2)},"<="&EOMONTH(E{r},0)'
        book.calc(wm, r, 6, f"=SUMIFS({rng(7)},{w_})", book.cur0)
        book.calc(wm, r, 7, f"=SUMIFS({rng(14)},{w_})", book.cur0)
        book.calc(wm, r, 8, f"=SUMIFS({rng(16)},{w_})-{P(10)}", book.cur0, bold=True)
        book.calc(wm, r, 9, f"=MAX(0,H{r})*{P(13)}", book.cur0)
    book.total(wm, 19, 5, "Year")
    for c in (6, 7, 8, 9):
        book.total(wm, 19, c, f"=SUM({CL(c)}7:{CL(c)}18)", book.cur0)
    book.kpi(wm, 22, 2, "Net commission income", "=C16", book.cur0, span=2)
    book.bar_chart(wm, "E22", Reference(wm, min_col=5, min_row=7, max_row=18), [(wm, 6, 6, 18), (wm, 8, 6, 18)],
                   "Gross vs net by month", w=16, h=8, colors=["C9BBA0", MOSS], numfmt=book.cur0)
    book.build_start([
        ("Set your terms", "On Plan, enter your split, annual cap, fees, team split and tax set-aside rate."),
        ("Log each closing", "On Deal Log, add the date, price and commission %; splits and cap apply automatically."),
        ("Watch the cap", "Summary shows brokerage paid vs your cap and when you hit 100%."),
        ("Set aside tax", "Net income and the tax set-aside, by month and for the year."),
    ])


# ================================================================== RESP + CESG
def resp_cesg(book):
    ws = _calc_sheet(book, "RESP & CESG Grant Planner", "Capture the full Canada Education Savings Grant",
                     "Contributions by year, CESG with carry-forward, lifetime limits and growth to age 18.")
    a, end = _inputs(book, ws, [
        ("by", "Child's birth year", book.anchor.year - 6, "0"),
        ("rate", "CESG rate", 0.20, "0%"),
        ("basic", "Basic grant room added each year", 500, book.cur0),
        ("amax", "Most CESG paid in one year (with carry-forward)", 1000, book.cur0),
        ("life", "Lifetime CESG limit", 7200, book.cur0),
        ("clife", "Lifetime contribution limit", 50000, book.cur0),
        ("r", "Expected annual return", 0.05, "0.0%"),
    ])
    example_flag(book, ws, end, 2)
    book.note(ws, end + 1, 2, "Grant room builds from birth even before the RESP is opened. Additional CESG for "
                              "lower incomes and provincial grants are not included.")
    P = "Plan"
    pw = book.sheet(P, "Contribution & Grant Plan", "One row per calendar year until the child turns 17",
                    desc="Year by year: contributions, grant room, CESG paid, unused room carried forward and balance.",
                    widths=[9, 7, 15, 15, 14, 15, 16, 15], ncols=10)
    book.header(pw, 6, 2, ["Year", "Age", "Contribution", "Grant room", "CESG paid", "Room carried", "Balance (year end)",
                           "Total contributed"])
    Cq = lambda k: f"'Calculator'!{a[k]}"
    contribs = [0, 0, 0, 0, 2500, 2500, 5000, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500, 2500]
    for y in range(18):
        r = 7 + y
        book.calc(pw, r, 2, f"={Cq('by')}+{y}", "0", align="center")
        book.calc(pw, r, 3, y, "0", align="center")
        book.inp(pw, r, 4, contribs[y], book.cur0)
        prev_room = "0" if y == 0 else f"G{r - 1}"
        book.calc(pw, r, 5, f"={prev_room}+{Cq('basic')}", book.cur0)
        prior = "0" if y == 0 else f"SUM($F$7:F{r - 1})"
        book.calc(pw, r, 6, f"=MAX(0,MIN(N(D{r})*{Cq('rate')},{Cq('amax')},E{r},{Cq('life')}-{prior}))", book.cur0,
                  bold=True)
        book.calc(pw, r, 7, f"=E{r}-F{r}", book.cur0)
        prev_bal = "0" if y == 0 else f"H{r - 1}"
        book.calc(pw, r, 8, f"=({prev_bal}+N(D{r})+F{r})*(1+{Cq('r')})", book.cur0, bold=True)
        book.calc(pw, r, 9, f"=SUM($D$7:D{r})", book.cur0)
    book.cf_expr(pw, "I7:I24", f"I7>{Cq('clife')}", CLAY, CLAY_TINT, True)
    book.cf_expr(pw, "F7:F24", "AND(N(D7)>0,F7<N(D7)*" + Cq("rate") + ")", OAK, None, True)
    pw.freeze_panes = "A7"
    book.note(pw, 26, 2, "Tip: 2,500 a year earns the full 500. With unused room, up to 5,000 in one year earns 1,000.")
    res = _results(book, ws, [
        ("tc", "Total contributed", f"=SUM('{P}'!$D$7:$D$24)", book.cur0),
        ("tg", "Total CESG received", f"=SUM('{P}'!$F$7:$F$24)", book.cur0),
        ("miss", "Lifetime grant not yet received", f"=MAX(0,{a['life']}-F8)", book.cur0),
        ("bal", "Balance when the child turns 18", f"='{P}'!$H$24", book.cur0),
        ("room", "Unused grant room now (carry-forward)",
         f"=IFERROR(INDEX('{P}'!$G$7:$G$24,{book.anchor.year}-{a['by']}+1),0)", book.cur0),
        ("need", "Contribution this year for the most grant",
         f"=IFERROR(MIN({a['amax']},INDEX('{P}'!$E$7:$E$24,{book.anchor.year}-{a['by']}+1))/{a['rate']},0)", book.cur0),
        ("over", "Over the lifetime contribution limit?", f'=IF(F7>{a["clife"]},"Yes: reduce contributions","No")', None),
    ])
    book.cf_expr(ws, "F13", 'LEFT(F13,3)="Yes"', CLAY, CLAY_TINT, True)
    book.kpi(ws, 17, 5, "Total CESG received", "=F8", book.cur0, span=2)
    book.bar_chart(ws, "B20", Reference(pw, min_col=2, min_row=7, max_row=24), [(pw, 4, 6, 24), (pw, 6, 6, 24)],
                   "Contributions and CESG by year", w=22, h=8, colors=["C9BBA0", MOSS], numfmt=book.cur0)
    book.build_start([
        ("Enter the child", "Type the birth year; grant room starts building from then."),
        ("Plan contributions", "On Plan, type what you'll contribute each year."),
        ("Catch up", "Unused room carries forward; up to 1,000 of grant a year."),
        ("Check the limits", "Example values for grant rate and limits are editable on the Calculator."),
    ])


# ================================================================== FHSA
def fhsa(book):
    ws = _calc_sheet(book, "FHSA First Home Savings Tracker", "Room, deductions and growth to your purchase date",
                     "FHSA annual and lifetime limits, carry-forward, deductions, growth and your down payment gap.")
    yr = book.anchor.year
    a, end = _inputs(book, ws, [
        ("open", "Year you opened the FHSA", yr - 2, "0"),
        ("cur", "Current year", yr, "0"),
        ("annual", "Annual participation room", 8000, book.cur0),
        ("life", "Lifetime contribution limit", 40000, book.cur0),
        ("cf", "Most room carried forward", 8000, book.cur0),
        ("mtr", "Your marginal tax rate", 0.2965, "0.00%"),
        ("r", "Expected annual return", 0.04, "0.0%"),
        ("buy", "Planned purchase year", yr + 3, "0"),
        ("price", "Target home price", 650000, book.cur0),
        ("dp", "Down payment (% of price)", 0.10, "0%"),
        ("close", "Closing costs (est.)", 15000, book.cur0),
        ("other", "Other savings for the home (TFSA, savings)", 22000, book.cur0),
    ])
    example_flag(book, ws, end, 2)
    P = "FHSA Room"
    pw = book.sheet(P, "FHSA Room & Contributions", "Year by year for up to 15 years",
                    desc="Room, carry-forward, contributions, deductions, tax saved and balance by year.",
                    widths=[9, 14, 14, 14, 14, 14, 14, 14, 15, 12], ncols=12)
    book.header(pw, 6, 2, ["Year", "Carried in", "Room available", "Contribution", "Unused room", "Deduction claimed",
                           "Tax saved", "Total contributed", "Balance (year end)", "Check"])
    Cq = lambda k: f"'Calculator'!{a[k]}"
    contribs = [8000, 6000, 8000, 8000, 8000, 2000]
    for y in range(15):
        r = 7 + y
        book.calc(pw, r, 2, f"={Cq('open')}+{y}", "0", align="center")
        book.calc(pw, r, 3, "=0" if y == 0 else f"=MIN({Cq('cf')},MAX(0,F{r - 1}))", book.cur0)
        before = "0" if y == 0 else f"SUM($E$7:E{r - 1})"
        book.calc(pw, r, 4, f"=MAX(0,MIN({Cq('annual')}+C{r},{Cq('life')}-{before}))", book.cur0)
        book.inp(pw, r, 5, contribs[y] if y < len(contribs) else None, book.cur0)
        book.calc(pw, r, 6, f"=D{r}-N(E{r})", book.cur0)
        book.inp(pw, r, 7, f"=N(E{r})" if y < len(contribs) else None, book.cur0)
        book.calc(pw, r, 8, f"=N(G{r})*{Cq('mtr')}", book.cur0)
        book.calc(pw, r, 9, f"=SUM($E$7:E{r})", book.cur0)
        prev = "0" if y == 0 else f"J{r - 1}"
        book.calc(pw, r, 10, f'=IF(B{r}>{Cq("buy")},"",(N({prev})+N(E{r}))*(1+{Cq("r")}))', book.cur0, bold=True)
        book.calc(pw, r, 11, f'=IF(N(E{r})>D{r},"Over",IF(SUM($G$7:G{r})>I{r},"Deduction > contributions",""))',
                  align="center")
    book.cf_expr(pw, "K7:K21", 'K7<>""', CLAY, CLAY_TINT, True)
    book.cf_cell(pw, "F7:F21", "lessThan", [0], CLAY)
    pw.freeze_panes = "A7"
    book.note(pw, 23, 2, "Contributions above room are taxed 1% a month. Unused room carries forward (up to the "
                         "limit); undeducted contributions can be deducted in a later year.")
    idx = f"MAX(1,MIN(15,{a['cur']}-{a['open']}+1))"
    bidx = f"MAX(1,MIN(15,{a['buy']}-{a['open']}+1))"
    _results(book, ws, [
        ("room", "Room available this year", f"=INDEX('{P}'!$D$7:$D$21,{idx})", book.cur0),
        ("left", "Room left this year", f"=INDEX('{P}'!$F$7:$F$21,{idx})", book.cur0),
        ("life", "Lifetime room left", f"=MAX(0,{a['life']}-SUM('{P}'!$E$7:$E$21))", book.cur0),
        ("ded", "Deductions claimed (all years)", f"=SUM('{P}'!$G$7:$G$21)", book.cur0),
        ("tax", "Tax saved by deductions", f"=SUM('{P}'!$H$7:$H$21)", book.cur0),
        ("bal", "FHSA at purchase", f"=INDEX('{P}'!$J$7:$J$21,{bidx})", book.cur0),
        ("need", "Down payment + closing costs", f"={a['price']}*{a['dp']}+{a['close']}", book.cur0),
        ("have", "FHSA + other savings", f"=F12+{a['other']}", book.cur0),
        ("gap", "Still to save", "=MAX(0,F13-F14)", book.cur0),
    ])
    book.cf_cell(ws, "F15", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.cf_cell(ws, "F15", "equal", [0], MOSS, MOSS_TINT, True)
    book.kpi(ws, 18, 5, "FHSA at purchase", "=F12", book.cur0, span=2)
    book.bar_chart(ws, "B22", Reference(pw, min_col=2, min_row=7, max_row=21), [(pw, 5, 6, 21), (pw, 10, 6, 21)],
                   "Contributions and balance", w=22, h=8, colors=["C9BBA0", MOSS], numfmt=book.cur0)
    book.build_start([
        ("Enter your FHSA", "Year opened, limits (example values), tax rate and return."),
        ("Log contributions", "On FHSA Room, type each year's contribution and the deduction you claim."),
        ("Set the target", "Home price, down payment %, closing costs and other savings."),
        ("Read the gap", "Projected FHSA at purchase and what's still to save."),
    ])


# ================================================================== Coast FIRE
def coast_fire(book):
    ws = _calc_sheet(book, "Coast FIRE Calculator", "When you can stop saving and still retire on time",
                     "Your Coast FIRE number today and the age at which you can stop contributing.")
    a, end = _inputs(book, ws, [
        ("age", "Current age", 31, book.num),
        ("ret", "Age you want to retire", 60, book.num),
        ("spend", "Annual spending in retirement (today's $)", 52000, book.cur0),
        ("wr", "Safe withdrawal rate", 0.04, "0.0%"),
        ("inv", "Invested today", 95000, book.cur0),
        ("save", "You invest per year until you coast", 18000, book.cur0),
        ("r", "Expected real return (after inflation)", 0.05, "0.0%"),
    ])
    P = "Coast Path"
    _results(book, ws, [
        ("fire", "FIRE number at retirement (today's $)", f"={a['spend']}/{a['wr']}", book.cur0),
        ("coast", "Coast FIRE number today", f"=F7/(1+{a['r']})^MAX(0,{a['ret']}-{a['age']})", book.cur0),
        ("gap", "Gap to Coast FIRE today", f"=MAX(0,F8-{a['inv']})", book.cur0),
        ("ok", "Coasting already?", f'=IF({a["inv"]}>=F8,"Yes: you can stop contributing","Not yet")', None),
        ("cage", "Coast FIRE age (stop saving at)", f'=IFERROR(IF(INDEX(\'{P}\'!$C$7:$C$57,MATCH("Yes",\'{P}\'!$G$7:$G$57,0))>{a["ret"]},"Not before retirement",INDEX(\'{P}\'!$C$7:$C$57,MATCH("Yes",\'{P}\'!$G$7:$G$57,0))),"Not before retirement")', None),
        ("cyrs", "Years of saving left", f'=IF(ISNUMBER(F11),F11-{a["age"]},"—")', book.num),
        ("atret", "Portfolio at retirement if you stop at that age",
         f'=IF(ISNUMBER(F11),INDEX(\'{P}\'!$D$7:$D$57,F12+1)*(1+{a["r"]})^({a["ret"]}-F11),"—")', book.cur0),
        ("full", "Portfolio at retirement if you keep saving",
         f"=FV({a['r']},MAX(0,{a['ret']}-{a['age']}),-{a['save']},-{a['inv']})", book.cur0),
    ])
    book.cf_expr(ws, "F10", 'LEFT(F10,3)="Yes"', MOSS, MOSS_TINT, True)
    book.kpi(ws, 17, 5, "Coast FIRE age", "=F11", "0", span=2)
    pr = book.sheet(P, "Coast Path", "Your portfolio vs the coast number at each age",
                    desc="Each age: portfolio with contributions, the coast number at that age, and whether you can coast.",
                    widths=[7, 8, 16, 16, 16, 10], ncols=8)
    book.header(pr, 6, 2, ["Year", "Age", "Portfolio (saving)", "Coast number", "Gap", "Can coast?"])
    Cq = lambda k: f"'Calculator'!{a[k]}"
    for y in range(51):
        r = 7 + y
        book.calc(pr, r, 2, y, align="center")
        book.calc(pr, r, 3, f"={Cq('age')}+B{r}", book.num, align="center")
        book.calc(pr, r, 4, f"={Cq('inv')}" if y == 0 else f"=D{r - 1}*(1+{Cq('r')})+{Cq('save')}", book.cur0)
        book.calc(pr, r, 5, f"=IF(C{r}>={Cq('ret')},'Calculator'!$F$7,'Calculator'!$F$7/(1+{Cq('r')})^({Cq('ret')}-C{r}))", book.cur0)
        book.calc(pr, r, 6, f'=IF(E{r}="","",D{r}-E{r})', book.cur0)
        book.calc(pr, r, 7, f'=IF(D{r}>=E{r},"Yes","No")', None, align="center")
    book.cf_expr(pr, "G7:G57", 'G7="Yes"', MOSS, MOSS_TINT, True)
    pr.freeze_panes = "A7"
    book.line_chart(ws, "B21", Reference(pr, min_col=3, min_row=7, max_row=57), [(pr, 4, 6, 57), (pr, 5, 6, 57)],
                    "Portfolio vs Coast FIRE number, by age", w=24, h=9, colors=[MOSS, CLAY], numfmt=book.cur0)
    book.build_start([
        ("Set the target", "Retirement age, spending and withdrawal rate give your FIRE number."),
        ("Enter where you are", "What you've invested and what you invest each year."),
        ("Read the coast age", "The first age your portfolio can grow to the target with no more contributions."),
        ("See the path", "Coast Path shows the portfolio and the coast number at every age."),
    ])


# ================================================================== portfolio rebalancing
def rebalance(book):
    ca = book.region["key"] == "CA"
    ws = book.sheet("Calculator", "Portfolio Rebalancing Calculator", "Buy and sell amounts to get back to target",
                    desc="Current holdings vs target weights: drift, and the trades to rebalance (full or new cash only).",
                    widths=[24, 16, 14, 10, 10, 10, 14, 14, 14, 14, 11, 12, 14, 10], ncols=15)
    book.section(ws, 6, 2, "Settings", 3)
    book.label(ws, 7, 2, "New cash to invest")
    book.inp(ws, 7, 3, 5000, book.cur0)
    book.label(ws, 8, 2, "Method")
    book.inp(ws, 8, 3, "Full rebalance", align="center")
    book.dv_list(ws, "C8", ["Full rebalance", "New cash only"], strict=True)
    book.label(ws, 9, 2, "Drift band (flag beyond)")
    book.inp(ws, 9, 3, 0.05, "0.0%")
    hold = ([("XEQT / VEQT-style equity ETF", "Global equity", 61200, 0.50, 36.4), ("Canadian equity ETF", "Canadian equity", 24800, 0.20, 33.1),
             ("Bond ETF", "Bonds", 28500, 0.25, 23.8), ("Cash / HISA ETF", "Cash", 3500, 0.05, 50.0)] if ca else
            [("Total US market fund", "US equity", 68400, 0.50, 285.0), ("Total international fund", "International", 21900, 0.25, 64.2),
             ("Total bond fund", "Bonds", 30100, 0.20, 72.5), ("Money market", "Cash", 2600, 0.05, 1.0)])
    book.header(ws, 11, 2, ["Holding", "Asset class", "Current value", "Target %", "Current %", "Drift", "Target value",
                            "Full rebalance", "New cash only", "Trade", "Price", "Units to trade", "Value after", "Weight after"])
    r0, rN = 12, 23
    for i in range(12):
        r = r0 + i
        h = hold[i] if i < len(hold) else (None,) * 5
        book.inp(ws, r, 2, h[0])
        book.inp(ws, r, 3, h[1])
        book.inp(ws, r, 4, h[2], book.cur0)
        book.inp(ws, r, 5, h[3], "0.0%")
        book.calc(ws, r, 6, f'=IF(B{r}="","",IF($D$24=0,0,D{r}/$D$24))', "0.0%")
        book.calc(ws, r, 7, f'=IF(B{r}="","",F{r}-E{r})', "+0.0%;-0.0%;0.0%")
        book.calc(ws, r, 8, f'=IF(B{r}="",0,($D$24+$C$7)*E{r})', book.cur0.split(";")[0] + ";-" + book.cur0.split(";")[0] + ';""')
        book.calc(ws, r, 9, f'=IF(B{r}="","",H{r}-D{r})', book.cur0)
        sh = f"MAX(0,H{r}-D{r})"
        book.calc(ws, r, 10, f'=IF(B{r}="","",IF($C$7<=0,0,IF($J$24>=$C$7,$C$7*{sh}/$J$24,{sh}+($C$7-$J$24)*E{r})))',
                  book.cur0)
        book.calc(ws, r, 11, f'=IF(B{r}="","",IF($C$8="Full rebalance",I{r},J{r}))', book.cur0, bold=True)
        book.inp(ws, r, 12, h[4], book.cur)
        book.calc(ws, r, 13, f'=IF(OR(B{r}="",N(L{r})=0),"",ROUND(K{r}/L{r},2))', "+#,##0.00;-#,##0.00;0")
        book.calc(ws, r, 14, f'=IF(B{r}="","",D{r}+K{r})', book.cur0)
        book.calc(ws, r, 15, f'=IF(B{r}="","",IF($N$24=0,0,N{r}/$N$24))', "0.0%")
    book.label(ws, 24, 2, "Total", bold=True)
    book.total(ws, 24, 4, f"=SUM(D{r0}:D{rN})", book.cur0)
    book.total(ws, 24, 5, f"=SUM(E{r0}:E{rN})", "0.0%")
    book.calc(ws, 24, 10, f"=SUMPRODUCT((B{r0}:B{rN}<>\"\")*(H{r0}:H{rN}>D{r0}:D{rN})*(H{r0}:H{rN}-D{r0}:D{rN}))",
              book.cur0)
    ws.cell(24, 10).font = ws.cell(24, 10).font.copy(color="9A917F", size=8)
    book.total(ws, 24, 11, f"=SUM(K{r0}:K{rN})", book.cur0)
    book.total(ws, 24, 14, f"=SUM(N{r0}:N{rN})", book.cur0)
    book.cf_expr(ws, "E24", "ROUND($E$24,4)<>1", CLAY, CLAY_TINT, True)
    book.cf_expr(ws, f"G{r0}:G{rN}", f"AND(G{r0}<>\"\",ABS(G{r0})>$C$9)", CLAY, CLAY_TINT, True)
    book.cf_cell(ws, f"K{r0}:K{rN}", "greaterThan", [0], MOSS)
    book.cf_cell(ws, f"K{r0}:K{rN}", "lessThan", [0], CLAY)
    book.note(ws, 25, 2, "Targets must total 100%. Positive trade = buy, negative = sell. 'New cash only' never sells: "
                         "it fills the most underweight holdings first (row 24, column J is the total shortfall).")
    book.section(ws, 6, 6, "At a glance", 4)
    book.label(ws, 7, 6, "Holdings outside the band")
    book.calc(ws, 7, 9, f'=COUNTIFS(G{r0}:G{rN},">"&$C$9)+COUNTIFS(G{r0}:G{rN},"<"&-$C$9)', "0")
    book.label(ws, 8, 6, "Largest drift")
    book.calc(ws, 8, 9, f"=MAX(MAX(G{r0}:G{rN}),-MIN(G{r0}:G{rN}))", "0.0%")
    book.label(ws, 9, 6, "Total to sell")
    book.calc(ws, 9, 9, f'=-SUMIF(K{r0}:K{rN},"<0")', book.cur0)
    book.kpi(ws, 27, 2, "Holdings outside the band", "=I7", "0", span=2)
    book.bar_chart(ws, "E27", Reference(ws, min_col=2, min_row=r0, max_row=r0 + len(hold) - 1),
                   [(ws, 6, 11, r0 + len(hold) - 1), (ws, 5, 11, r0 + len(hold) - 1)], "Current vs target weight",
                   w=18, h=8, colors=[OAK, "C9BBA0"], numfmt="0%")
    book.build_start([
        ("List holdings", "Enter each holding's current value and its target %. Targets must total 100%."),
        ("Add new cash", "Type any new money to invest and choose Full rebalance or New cash only."),
        ("Read the trades", "Trade shows buy (+) or sell (-) amounts; add prices to see units."),
        ("Check drift", "Holdings beyond your drift band are flagged in clay."),
    ])


# ================================================================== US mortgage payoff + PMI
def mortgage_payoff_us(book):
    ws = _calc_sheet(book, "Mortgage Payoff & Extra Principal", "Extra payments, payoff date, interest and PMI removal",
                     "Payoff date, interest saved and the month PMI drops off, with and without extra principal.")
    a, end = _inputs(book, ws, [
        ("val", "Home value at purchase", 400000, book.cur0),
        ("loan", "Loan amount", 360000, book.cur0),
        ("rate", "Interest rate", 0.0665, "0.000%"),
        ("term", "Term (years)", 30, book.num, ["30", "20", "15"]),
        ("start", "First payment date", book.anchor, book.date),
        ("pmi", "PMI (% of loan per year)", 0.0055, "0.00%"),
        ("ltv", "PMI removed at loan-to-value of", 0.80, "0%"),
        ("esc", "Escrow: property tax + insurance (per month)", 540, book.cur0),
        ("extra", "Extra principal every month", 250, book.cur0),
        ("lump", "One-time lump sum", 5000, book.cur0),
        ("lm", "...paid in month #", 12, book.num),
    ])
    S = "Schedule"
    Cq = lambda k: f"'Calculator'!{a[k]}"
    i = f"{Cq('rate')}/12"
    _results(book, ws, [
        ("pmt", "Principal & interest payment", f"=PMT({a['rate']}/12,{a['term']}*12,-{a['loan']})", book.cur),
        ("piti", "First payment incl. escrow & PMI", f"=F7+{a['esc']}+'{S}'!G7", book.cur),
        ("m0", "Months to payoff: regular", f"=COUNTIF('{S}'!E7:E366,\">0\")", book.num),
        ("m1", "Months to payoff: with extra", f"=COUNTIF('{S}'!I7:I366,\">0\")", book.num),
        ("d1", "Payoff date with extra", f"=EDATE({a['start']},F10-1)", book.month),
        ("saved", "Time saved", '=INT((F9-F10)/12)&" yrs "&MOD(F9-F10,12)&" mos"', None),
        ("i0", "Total interest: regular", f"=SUM('{S}'!D7:D366)", book.cur0),
        ("i1", "Total interest: with extra", f"=SUM('{S}'!H7:H366)", book.cur0),
        ("isv", "Interest saved", "=F13-F14", book.cur0),
        ("p0", "PMI months: regular", f"=COUNTIF('{S}'!G7:G366,\">0\")", book.num),
        ("p1", "PMI months: with extra", f"=COUNTIF('{S}'!L7:L366,\">0\")", book.num),
        ("pd", "PMI ends (with extra)", f'=IF(F17=0,"No PMI",EDATE({a["start"]},F17))', book.month),
        ("psv", "PMI saved", f"=SUM('{S}'!G7:G366)-SUM('{S}'!L7:L366)", book.cur0),
        ("p15", "15-year loan: payment", f"=PMT({a['rate']}/12,180,-{a['loan']})", book.cur),
        ("i15", "15-year loan: total interest", f"=F20*180-{a['loan']}", book.cur0),
    ])
    book.cf_cell(ws, "F15", "greaterThan", [0], MOSS, MOSS_TINT, True)
    book.note(ws, end, 2, "PMI stops once the balance falls to the LTV above (of the original value); many lenders "
                          "also cancel automatically at 78%.")
    book.kpi(ws, 23, 5, "Interest saved", "=F15", book.cur0, span=2)
    sc = book.sheet(S, "Payment Schedule", "Regular schedule vs with extra principal, month by month",
                    desc="Month by month for both scenarios: interest, principal, balance and PMI.",
                    widths=[6, 12, 12, 12, 13, 10, 3, 12, 12, 11, 13, 10], ncols=13)
    book.header(sc, 6, 2, ["#", "Date", "Interest", "Principal", "Balance", "PMI", "", "Interest", "Principal",
                           "Extra", "Balance", "PMI"])
    book.label(sc, 5, 4, "REGULAR", size=8, bold=True, color=OAK)
    book.label(sc, 5, 9, "WITH EXTRA", size=8, bold=True, color=MOSS)
    pmt = "'Calculator'!$F$7"
    thr = f"{Cq('ltv')}*{Cq('val')}"
    pmi_m = f"{Cq('loan')}*{Cq('pmi')}/12"
    z = book.cur0.split(";")[0] + ";-" + book.cur0.split(";")[0] + ';""'
    for k in range(360):
        r = 7 + k
        p0 = Cq("loan") if k == 0 else f"F{r - 1}"
        p1 = Cq("loan") if k == 0 else f"L{r - 1}"
        book.calc(sc, r, 2, k + 1, align="center", border=False)
        book.calc(sc, r, 3, f"=EDATE({Cq('start')},B{r}-1)", book.month, border=False)
        book.calc(sc, r, 4, f"=IF({p0}<=0,0,ROUND({p0}*{i},2))", z, border=False)
        book.calc(sc, r, 5, f"=IF({p0}<=0,0,MIN({pmt}-D{r},{p0}))", z, border=False)
        book.calc(sc, r, 6, f"=IF({p0}<=0,0,ROUND({p0}-E{r},2))", z, border=False, bold=True)
        book.calc(sc, r, 7, f"=IF({p0}<=0,0,IF({p0}>{thr},ROUND({pmi_m},2),0))", z, border=False)
        book.calc(sc, r, 9, f"=IF({p1}<=0,0,ROUND({p1}*{i},2))", z, border=False)
        book.calc(sc, r, 10, f"=IF({p1}<=0,0,MIN({pmt}-I{r},{p1}))", z, border=False)
        book.calc(sc, r, 11, f"=IF({p1}<=0,0,MIN({Cq('extra')}+IF(B{r}={Cq('lm')},{Cq('lump')},0),{p1}-J{r}))", z,
                  border=False)
        book.calc(sc, r, 12, f"=IF({p1}<=0,0,ROUND({p1}-J{r}-K{r},2))", z, border=False, bold=True)
        book.calc(sc, r, 13, f"=IF({p1}<=0,0,IF({p1}>{thr},ROUND({pmi_m},2),0))", z, border=False)
    sc.freeze_panes = "A7"
    # fix column letters used in results: regular principal E, PMI G; extra principal J? (I is interest)
    ws["F9"] = f"=COUNTIF('{S}'!E7:E366,\">0\")"
    ws["F10"] = f"=COUNTIF('{S}'!J7:J366,\">0\")"
    ws["F13"] = f"=SUM('{S}'!D7:D366)"
    ws["F14"] = f"=SUM('{S}'!I7:I366)"
    ws["F16"] = f"=COUNTIF('{S}'!G7:G366,\">0\")"
    ws["F17"] = f"=COUNTIF('{S}'!M7:M366,\">0\")"
    ws["F19"] = f"=SUM('{S}'!G7:G366)-SUM('{S}'!M7:M366)"
    yrs = 31
    book.header(ws, 27, 2, ["Year", "Balance: regular", "", "Balance: with extra"])
    for y in range(1, yrs):
        r = 27 + y
        book.calc(ws, r, 2, y, align="center")
        book.calc(ws, r, 3, f"=INDEX('{S}'!$F$7:$F$366,{y}*12)", book.cur0)
        book.calc(ws, r, 5, f"=INDEX('{S}'!$L$7:$L$366,{y}*12)", book.cur0)
    book.line_chart(ws, "G27", Reference(ws, min_col=2, min_row=28, max_row=27 + yrs - 1),
                    [(ws, 3, 27, 27 + yrs - 1), (ws, 5, 27, 27 + yrs - 1)], "Balance: regular vs with extra",
                    w=14, h=8, colors=[OAK, MOSS], numfmt=book.cur0)
    book.build_start([
        ("Enter the loan", "Home value, loan amount, rate, term and first payment date."),
        ("Add PMI and escrow", "PMI rate and the LTV at which it's removed; monthly escrow."),
        ("Try extra principal", "A monthly extra amount and an optional one-time lump sum."),
        ("Compare", "Payoff date, interest saved, PMI months saved, and a 15-year comparison."),
    ])


# ================================================================== RRSP deduction & refund (Canada)
def rrsp_deduction(book):
    from archetypes.taxmodel import TaxModel
    ws = _calc_sheet(book, "RRSP Deduction & Refund Estimator", "What your RRSP contribution is worth at tax time",
                     "Deduction you can claim, the refund it creates, and what carries forward.")
    tm = TaxModel(book, book.params.get("jurisdiction") or "CA-Ontario")
    a, end = _inputs(book, ws, [
        ("prov", "Province / territory", tm.default, None, tm.hdr),
        ("inc", "Employment & other taxable income", 92000, book.cur0),
        ("wh", "Income tax withheld (T4 box 22)", 21500, book.cur0),
        ("lim", "RRSP deduction limit (Notice of Assessment)", 24000, book.cur0),
        ("unused", "Unused contributions from earlier years", 0, book.cur0),
        ("c1", "Contributions Mar-Dec this year", 6000, book.cur0),
        ("c2", "Contributions in the first 60 days of next year", 4000, book.cur0),
        ("claim", "Deduction to claim (blank = the most allowed)", None, book.cur0),
    ])
    tm.bind("'Calculator'!" + a["prov"])
    _results(book, ws, [
        ("avail", "Contributions available to deduct", f"={a['unused']}+{a['c1']}+{a['c2']}", book.cur0),
        ("max", "Most you can deduct this year", f"=MIN(F7,{a['lim']})", book.cur0),
        ("claim", "Deduction claimed", f"=IF(ISNUMBER({a['claim']}),MIN({a['claim']},F8),F8)", book.cur0),
        ("carry", "Carried forward (undeducted)", "=F7-F9", book.cur0),
        ("tb", "Income tax without the deduction", "=" + tm.income_tax(a["inc"]), book.cur0),
        ("ta", "Income tax with the deduction", "=" + tm.income_tax(f"MAX(0,{a['inc']}-$F$9)"), book.cur0),
        ("ref", "Tax saved by the deduction", "=F11-F12", book.cur0),
        ("rate", "Saving per dollar deducted", "=IF(F9=0,0,F13/F9)", book.pct),
        ("net", "Refund (+) / balance owing (-) overall", f"={a['wh']}-F12", book.cur0),
        ("room", "Deduction room left after this claim", f"={a['lim']}-F9", book.cur0),
        ("over", "Over-contribution beyond the 2,000 buffer",
         f"=MAX(0,F7-{a['lim']}-2000)", book.cur0),
    ])
    book.cf_cell(ws, "F15", "greaterThanOrEqual", [0], MOSS, MOSS_TINT, True)
    book.cf_cell(ws, "F15", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.cf_cell(ws, "F17", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.note(ws, end, 2, "Over-contributions above the 2,000 buffer are taxed 1% a month.")
    book.kpi(ws, 20, 5, "Tax saved by your RRSP", "=F13", book.cur0, span=2)
    book.header(ws, 24, 2, ["Deduction", "Tax saved", "", "Saving rate"])
    for k in range(11):
        r = 25 + k
        book.calc(ws, r, 2, f"=ROUND($F$8*{k}/10,0)", book.cur0)
        book.calc(ws, r, 3, f"=$F$11-({tm.income_tax(f'MAX(0,{a[chr(105)+chr(110)+chr(99)]}-B{r})')})", book.cur0)
        book.calc(ws, r, 5, f"=IF(B{r}=0,0,C{r}/B{r})", book.pct)
    book.note(ws, 36, 2, "Each row shows the tax saved by deducting that amount; the rate falls as the deduction "
                         "pulls income into lower brackets.")
    book.build_start([
        ("Enter your income", "Income, tax withheld and your province."),
        ("Enter your room", "Deduction limit from your Notice of Assessment and any unused contributions."),
        ("Enter contributions", "Contributions this year and in the first 60 days of next year."),
        ("Read your refund", "Tax saved by the deduction, your overall refund, and what carries forward."),
    ])


# ================================================================== student loan repayment comparison
def student_loan_compare(book):
    us = book.region["key"] == "US"
    ws = book.sheet("Calculator", "Student Loan Repayment Comparison", "Standard vs extended vs income-driven",
                    desc="Your loans, and repayment plans side by side: payment, time, total paid and amount forgiven.",
                    widths=[34, 15, 12, 3, 30, 16, 16, 16, 16], ncols=10)
    book.section(ws, 6, 2, "Your loans", 3)
    book.header(ws, 7, 2, ["Loan", "Balance", "Rate"])
    ca = book.region["key"] == "CA"
    if us:
        names = ("Direct subsidized", "Direct unsubsidized", "Grad PLUS")
    elif ca:
        names = ("Canada Student Loan", "Provincial student loan", "Student line of credit")
    else:
        names = ("Government loan A", "Government loan B", "Private loan")
    loans = [(names[0], 12500, 0.0499), (names[1], 18000, 0.0653), (names[2], 9000, 0.0808)]
    for i in range(8):
        r = 8 + i
        ln = loans[i] if i < len(loans) else (None,) * 3
        book.inp(ws, r, 2, ln[0])
        book.inp(ws, r, 3, ln[1], book.cur0)
        book.inp(ws, r, 4, ln[2], "0.00%")
    book.label(ws, 16, 2, "Total / weighted rate", bold=True)
    book.total(ws, 16, 3, "=SUM(C8:C15)", book.cur0)
    book.total(ws, 16, 4, "=IF(C16=0,0,SUMPRODUCT(C8:C15,D8:D15)/C16)", "0.00%")
    book.section(ws, 18, 2, "Plan settings", 3)
    rows = [("std", "Standard term (years)", 10, book.num), ("ext", "Extended term (years)", 25, book.num),
            ("extra", "Extra payment per month (standard plan)", 100, book.cur0),
            ("agi", "Income (AGI) this year" if us else "Income this year", 52000, book.cur0),
            ("g", "Income growth per year", 0.03, "0.0%"),
            ("pov", "Poverty guideline for your household" if us else "Income threshold set by your plan", 15650, book.cur0),
            ("mult", "Protected income (% of guideline)" if us else "Protected income (% of threshold)", 1.5, "0%"),
            ("pct", "Payment (% of discretionary income)", 0.10, "0%"),
            ("cap", "Cap payment at the standard amount?", "Yes", None),
            ("fy", "Forgiveness after (years)", 20, book.num),
            ("ftax", "Tax on forgiven balance (rate)", 0.0, "0%")]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 19 + i, 2, lab)
        book.inp(ws, 19 + i, 3, v, fmt, align="right")
        a[k] = f"$C${19 + i}"
    book.dv_list(ws, a["cap"], ["Yes", "No"], strict=True)
    example_flag(book, ws, 31, 2, "EXAMPLE VALUES: income-driven rules vary by plan; enter your plan's figures.")
    I = "Income-Driven"
    rr = f"$D$16/12"
    std_p = f"PMT({rr},{a['std']}*12,-$C$16)"
    book.header(ws, 6, 5, ["", "Standard", "Extended", "Income-driven", "Standard + extra"])
    labs = ["First monthly payment", "Months to finish", "Total paid", "Total interest", "Forgiven at the end",
            "Tax on forgiveness", "Total cost (paid + tax)"]
    for i, lab in enumerate(labs):
        book.label(ws, 7 + i, 5, lab, bold=i == 6)
    nx = f"NPER({rr},-({std_p}+{a['extra']}),$C$16)"
    f = {
        6: [f"={std_p}", f"={a['std']}*12", "=F7*F8", "=F9-$C$16", "=0", "=0", "=F9+F12"],
        7: [f"=PMT({rr},{a['ext']}*12,-$C$16)", f"={a['ext']}*12", "=G7*G8", "=G9-$C$16", "=0", "=0", "=G9+G12"],
        8: [f"='{I}'!F7", f"=COUNTIF('{I}'!F7:F306,\">0\")", f"=SUM('{I}'!F7:F306)",
            f"=H9-($C$16-H11)", f"='{I}'!$H$4", f"=H11*{a['ftax']}", "=H9+H12"],
        9: [f"={std_p}+{a['extra']}", f"=IF($D$16=0,$C$16/I7,{nx})", f"=IF($D$16=0,$C$16,I7*I8)", "=I9-$C$16", "=0", "=0",
            "=I9+I12"],
    }
    for c, fs in f.items():
        for i, ff in enumerate(fs):
            book.calc(ws, 7 + i, c, ff, book.num1 if i == 1 else book.cur if i == 0 else book.cur0, bold=i == 6)
    book.cf_expr(ws, "F13:I13", "F13=MIN($F$13:$I$13)", MOSS, MOSS_TINT, True)
    book.label(ws, 15, 5, "Lowest total cost", bold=True, serif=True)
    book.calc(ws, 15, 6, '=INDEX({"Standard","Extended","Income-driven","Standard + extra"},MATCH(MIN(F13:I13),F13:I13,0))',
              bold=True, color=MOSS, size=12)
    book.note(ws, 16, 5, "Income-driven payments are recalculated each year from income; unpaid interest is added to "
                         "the balance and the remainder is forgiven after the set number of years.")
    book.kpi(ws, 18, 5, "Lowest total cost", "=F15", None, span=3)
    iw = book.sheet(I, "Income-Driven Schedule", "Payment set from income each year; forgiveness at the end",
                    desc="Month-by-month income-driven repayment: payment from income, interest, balance and forgiveness.",
                    widths=[7, 7, 14, 14, 12, 12, 14], ncols=9)
    book.label(iw, 4, 7, "Forgiven:", size=9, bold=True, color=OAK)
    book.header(iw, 6, 2, ["Month", "Year", "Income", "Start balance", "Interest", "Payment", "End balance"])
    Cq = lambda k: f"'Calculator'!{a[k]}"
    stdq = f"PMT('Calculator'!$D$16/12,{Cq('std')}*12,-'Calculator'!$C$16)"
    for k in range(300):
        r = 7 + k
        book.calc(iw, r, 2, k + 1, align="center", border=False)
        book.calc(iw, r, 3, f"=INT((B{r}-1)/12)+1", "0", align="center", border=False)
        book.calc(iw, r, 4, f"={Cq('agi')}*(1+{Cq('g')})^(C{r}-1)", book.cur0, border=False)
        prev = "'Calculator'!$C$16" if k == 0 else f"H{r - 1}"
        live = f"AND(B{r}<={Cq('fy')}*12,{prev}>0)"
        book.calc(iw, r, 5, f"=IF({live},{prev},0)", book.cur0, border=False)
        book.calc(iw, r, 6, f"=IF(E{r}=0,0,ROUND(E{r}*'Calculator'!$D$16/12,2))", book.cur, border=False)
        raw = f"MAX(0,(D{r}-{Cq('pov')}*{Cq('mult')})*{Cq('pct')}/12)"
        book.calc(iw, r, 7, f'=IF(E{r}=0,0,MIN(E{r}+F{r},IF({Cq("cap")}="Yes",MIN({raw},{stdq}),{raw})))', book.cur,
                  border=False)
        book.calc(iw, r, 8, f"=IF(E{r}=0,0,E{r}+F{r}-G{r})", book.cur0, border=False, bold=True)
    iw.freeze_panes = "A7"
    iw["H4"] = f"=IFERROR(INDEX(H7:H306,{Cq('fy')}*12),0)"
    iw["H4"].number_format = book.cur0
    # fix: payment column is G on the schedule
    ws["H7"] = f"='{I}'!G7"
    ws["H8"] = f"=COUNTIF('{I}'!G7:G306,\">0\")"
    ws["H9"] = f"=SUM('{I}'!G7:G306)"
    book.build_start([
        ("List your loans", "Each loan's balance and rate; the sheet totals them and weights the rate."),
        ("Set the plans", "Standard and extended terms, and an extra monthly payment to test."),
        ("Enter income-driven inputs", "Income, growth, poverty guideline, percentage and forgiveness years."),
        ("Compare", "Payment, months, total paid, interest and forgiveness, side by side."),
    ])


# ================================================================== commission plans
def commission_plans(book):
    ws = book.sheet("Calculator", "Commission Calculator", "Tiered, flat and draw-against-commission plans",
                    desc="Monthly sales under three commission plans, including a recoverable or non-recoverable draw.",
                    widths=[30, 14, 3, 12, 14, 14, 14, 14, 14, 14], ncols=11)
    book.section(ws, 6, 2, "Plans", 2)
    rows = [("flat", "Flat commission rate", 0.06, "0.0%"), ("draw", "Monthly draw", 3000, book.cur0),
            ("drate", "Commission rate under the draw", 0.08, "0.0%"), ("rec", "Draw is recoverable?", "Yes", None)]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    book.dv_list(ws, a["rec"], ["Yes", "No"], strict=True)
    book.header(ws, 12, 2, ["Tier: sales over", "Rate on that slice"])
    tiers = [(0, 0.04), (25000, 0.07), (50000, 0.10), (100000, 0.12)]
    for i in range(6):
        r = 13 + i
        t = tiers[i] if i < len(tiers) else (None, None)
        book.inp(ws, r, 2, t[0], book.cur0)
        book.inp(ws, r, 3, t[1], "0.0%")
        book.calc(ws, r, 4, f'=IF(B{r}="",0,C{r})' if i == 0 else f'=IF(B{r}="",0,C{r}-C{r - 1})', "0.0%")
    ws.column_dimensions["D"].width = 9
    book.note(ws, 19, 2, "Tiers are marginal: each rate applies to the slice of monthly sales above its threshold.")
    book.header(ws, 6, 5, ["Month", "Sales", "Tiered", "Flat", "Commission (draw plan)", "Paid under draw", "Owed back"])
    sales = [42000, 18000, 65000, 30000, 22000, 110000, 48000, 39000, 15000, 72000, 51000, 60000]
    lo, st = "$B$13:$B$18", "$D$13:$D$18"
    for m in range(12):
        r = 7 + m
        book.calc(ws, r, 5, f"=DATE({book.anchor.year},{m + 1},1)", book.mon)
        book.inp(ws, r, 6, sales[m], book.cur0)
        book.calc(ws, r, 7, f"=SUMPRODUCT((F{r}>{lo})*(F{r}-{lo})*{st})", book.cur0)
        book.calc(ws, r, 8, f"=F{r}*{a['flat']}", book.cur0)
        book.calc(ws, r, 9, f"=F{r}*{a['drate']}", book.cur0)
        prev = "0" if m == 0 else f"K{r - 1}"
        avail = f"(I{r}-{prev})"
        book.calc(ws, r, 10, f'=IF({a["rec"]}="Yes",MAX({a["draw"]},{avail}),MAX({a["draw"]},I{r}))', book.cur0, bold=True)
        book.calc(ws, r, 11, f'=IF({a["rec"]}="Yes",MAX(0,{a["draw"]}-{avail}),0)', book.cur0)
    book.total(ws, 19, 5, "Year")
    for c in (6, 7, 8, 9, 10):
        book.total(ws, 19, c, f"=SUM({CL(c)}7:{CL(c)}18)", book.cur0)
    book.label(ws, 21, 5, "Best plan for the year", bold=True, serif=True)
    book.calc(ws, 21, 7, '=IF(AND(G19>=H19,G19>=J19),"Tiered",IF(H19>=J19,"Flat","Draw"))', bold=True, color=MOSS, size=12)
    book.label(ws, 22, 5, "Owed back on the draw at year end")
    book.calc(ws, 22, 7, "=K18", book.cur0)
    book.kpi(ws, 24, 5, "Best plan", "=G21", None, span=3)
    book.bar_chart(ws, "B24", Reference(ws, min_col=5, min_row=7, max_row=18), [(ws, 7, 6, 18), (ws, 8, 6, 18),
                   (ws, 10, 6, 18)], "Monthly pay under each plan", w=14, h=8, numfmt=book.cur0)
    book.build_start([
        ("Set the plans", "Flat rate, the draw amount and rate, and whether the draw is recoverable."),
        ("Set the tiers", "Thresholds and rates for the tiered plan."),
        ("Enter sales", "Monthly sales; every plan recalculates."),
        ("Compare", "Year totals for each plan and any draw still owed back."),
    ])


# ================================================================== benefit-period budget (EI / UI)
def benefit_budget(book):
    ca = book.region["key"] == "CA"
    ws = book.sheet("Calculator", "EI Benefits Budget" if ca else "Unemployment Budget",
                    "Benefit estimate and a bare-bones budget for the benefit period",
                    desc="Weekly benefit estimate, benefit weeks, and a normal vs bare-bones budget with your runway.",
                    widths=[38, 16, 3, 28, 14, 14, 14], ncols=9)
    book.section(ws, 6, 2, "Benefit", 2)
    if ca:
        rows = [("earn", "Average weekly insurable earnings", 1250, book.cur0), ("rate", "Benefit rate", 0.55, "0%"),
                ("max", "Maximum weekly benefit", 695, book.cur0), ("wks", "Benefit weeks", 24, book.num),
                ("wait", "Waiting period (weeks)", 1, book.num), ("tax", "Tax withheld on benefits", 0.10, "0%"),
                ("sev", "Severance / vacation pay", 4000, book.cur0), ("sav", "Savings you can draw on", 8000, book.cur0)]
    else:
        rows = [("wba", "Weekly benefit amount (from your state)", 520, book.cur0),
                ("wks", "Benefit weeks", 26, book.num), ("wait", "Waiting week(s)", 1, book.num),
                ("tax", "Tax withheld on benefits", 0.10, "0%"), ("sev", "Severance (after tax)", 6000, book.cur0),
                ("sav", "Savings you can draw on", 8000, book.cur0)]
    a = {}
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    example_flag(book, ws, 7 + len(rows), 2, "EXAMPLE VALUES: confirm your benefit amount with " +
                 ("Service Canada." if ca else "your state agency."))
    r = 9 + len(rows)
    weekly = f"MIN({a['earn']}*{a['rate']},{a['max']})" if ca else a["wba"]
    res = [("Weekly benefit (gross)", f"={weekly}"), ("Weekly benefit after tax", f"=C{r}*(1-{a['tax']})"),
           ("Benefit per month (after tax)", f"=C{r + 1}*52/12"),
           ("Total benefits over the period", f"=C{r + 1}*{a['wks']}"),
           ("Months of benefits", f"=({a['wks']}+{a['wait']})*7/30.4")]
    for i, (lab, f) in enumerate(res):
        book.label(ws, r + i, 2, lab, bold=i == 2)
        book.calc(ws, r + i, 3, f, "0.0" if i == 4 else book.cur0, bold=i == 2)
    inc_m = f"$C${r + 2}"
    book.header(ws, 6, 5, ["Category", "Normal month", "Bare-bones", "Cut"])
    cats = [("Rent / mortgage", 1700, 1700), ("Utilities", 210, 190), ("Groceries", 650, 480), ("Transportation", 260, 140),
            ("Insurance", 190, 190), ("Phone & internet", 145, 90), ("Debt minimums", 300, 300), ("Dining out", 220, 0),
            ("Subscriptions", 60, 15), ("Entertainment", 120, 20), ("Clothing", 100, 0), ("Personal care", 80, 40),
            ("Health", 90, 90), ("Savings", 400, 0)]
    for i in range(20):
        rr = 7 + i
        c = cats[i] if i < len(cats) else (None, None, None)
        book.inp(ws, rr, 5, c[0])
        book.inp(ws, rr, 6, c[1], book.cur0)
        book.inp(ws, rr, 7, c[2], book.cur0)
        book.calc(ws, rr, 8, f'=IF(E{rr}="","",F{rr}-G{rr})', book.cur0)
    book.total(ws, 27, 5, "Total")
    for c in (6, 7, 8):
        book.total(ws, 27, c, f"=SUM({CL(c)}7:{CL(c)}26)", book.cur0)
    book.section(ws, 29, 5, "Runway", 3)
    rw = [("Monthly gap: normal budget", f"=F27-{inc_m}"), ("Monthly gap: bare-bones", f"=G27-{inc_m}"),
          ("Cushion (severance + savings)", f"={a['sev']}+{a['sav']}"),
          ("Months the cushion lasts: normal", '=IF(F30<=0,"Covered",F32/F30)'),
          ("Months the cushion lasts: bare-bones", '=IF(F31<=0,"Covered",F32/F31)')]
    for i, (lab, f) in enumerate(rw):
        book.label(ws, 30 + i, 5, lab, bold=i == 4)
        book.calc(ws, 30 + i, 6, f, "0.0" if i >= 3 else book.cur0, bold=i == 4)
    book.cf_cell(ws, "F30:F31", "greaterThan", [0], CLAY)
    book.kpi(ws, 36, 5, "Bare-bones runway (months)", "=F34", "0.0", span=2)
    book.build_start([
        ("Estimate the benefit", "Average weekly earnings (or your state's weekly amount) and benefit weeks."
         if ca else "Your weekly benefit amount, benefit weeks and any severance."),
        ("Build two budgets", "Your normal month and a bare-bones month, category by category."),
        ("Read the runway", "Monthly gap after benefits and how long savings and severance last."),
        ("Adjust", "Cut more or add income until the bare-bones gap closes."),
    ])


# ================================================================== QPIP basic vs special
def qpip(book):
    ws = book.sheet("Calculator", "QPIP Benefits Calculator", "Basic plan vs special plan, week by week",
                    desc="Quebec Parental Insurance Plan weekly benefits under the basic and special plans.",
                    widths=[36, 16, 3, 18, 8, 8, 13, 14, 3, 18, 8, 8, 13, 14], ncols=15)
    rows = [("earn", "Annual insured earnings", 68000, book.cur0), ("max", "Maximum insurable earnings", 103000, book.cur0),
            ("birth", "Birth parent (maternity weeks)?", "Yes", None), ("pat", "Other parent takes paternity weeks?", "Yes", None),
            ("tax", "Tax withheld on benefits", 0.15, "0%")]
    a = {}
    book.section(ws, 6, 2, "You", 2)
    for i, (k, lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
        a[k] = f"$C${7 + i}"
    book.dv_list(ws, "C9:C10", ["Yes", "No"], strict=True)
    example_flag(book, ws, 13, 2, "EXAMPLE VALUES: confirm weeks and rates with the RQAP / QPIP.")
    wk = f"(MIN({a['earn']},{a['max']})/52)"
    plans = [("Basic", 5, [("Maternity", 18, 0.70, "birth"), ("Paternity", 5, 0.70, "pat"),
                           ("Parental (70%)", 7, 0.70, None), ("Parental (55%)", 25, 0.55, None)]),
             ("Special", 11, [("Maternity", 15, 0.75, "birth"), ("Paternity", 3, 0.75, "pat"),
                              ("Parental", 25, 0.75, None)])]
    for pn, c0, ph in plans:
        book.section(ws, 6, c0, f"{pn} plan", 5)
        book.header(ws, 7, c0, ["Benefit", "Weeks", "Rate", "Weekly", "Total"])
        for i, p in enumerate(ph):
            r = 8 + i
            book.calc(ws, r, c0, p[0])
            cond = f'IF({a[p[3]]}="Yes",{p[1]},0)' if p[3] else str(p[1])
            book.inp(ws, r, c0 + 1, f"={cond}", "0", align="center")
            book.inp(ws, r, c0 + 2, p[2], "0%", align="center")
            book.calc(ws, r, c0 + 3, f"={wk}*{CL(c0 + 2)}{r}", book.cur0)
            book.calc(ws, r, c0 + 4, f"={CL(c0 + 1)}{r}*{CL(c0 + 3)}{r}", book.cur0, bold=True)
        book.label(ws, 12, c0, "Total", bold=True)
        book.total(ws, 12, c0 + 1, f"=SUM({CL(c0 + 1)}8:{CL(c0 + 1)}11)", "0")
        book.total(ws, 12, c0 + 4, f"=SUM({CL(c0 + 4)}8:{CL(c0 + 4)}11)", book.cur0)
    book.section(ws, 15, 5, "Compare", 4)
    book.header(ws, 16, 5, ["", "", "", "Basic", "Special"])
    cmp_ = [("Weeks of benefits", "=F12", "=L12", "0"), ("Total benefits (gross)", "=I12", "=O12", book.cur0),
            ("After tax", f"=I12*(1-{a['tax']})", f"=O12*(1-{a['tax']})", book.cur0),
            ("Average per week", "=IF(F12=0,0,I12/F12)", "=IF(L12=0,0,O12/L12)", book.cur0)]
    for i, (lab, f1, f2, fmt) in enumerate(cmp_):
        r = 17 + i
        book.label(ws, r, 5, lab)
        book.calc(ws, r, 8, f1, fmt, bold=True)
        book.calc(ws, r, 9, f2, fmt, bold=True)
    book.label(ws, 22, 5, "More money in total", bold=True, serif=True)
    book.calc(ws, 22, 8, '=IF(H18>=I18,"Basic plan (longer, lower rate)","Special plan (shorter, higher rate)")',
              bold=True, color=MOSS)
    book.kpi(ws, 24, 5, "Basic: total benefits", "=H18", book.cur0, span=4)
    book.kpi(ws, 24, 11, "Special: total benefits", "=I18", book.cur0, span=4)
    book.build_start([
        ("Enter your earnings", "Annual insured earnings; benefits are capped at the maximum."),
        ("Who takes leave", "Birth-parent maternity weeks and the other parent's paternity weeks."),
        ("Compare plans", "Basic = more weeks at a lower rate; Special = fewer weeks at a higher rate."),
        ("Check the totals", "Total and average weekly benefits for each plan, before and after tax."),
    ])


# ================================================================== closing costs (Canada, by province)
LTT = {  # name: (brackets [(over, rate)], flat fee, first-time-buyer rebate max, mortgage reg. rate, mortgage reg. fee)
    "Ontario": ([(0, 0.005), (55000, 0.01), (250000, 0.015), (400000, 0.02), (2000000, 0.025)], 0, 4000, 0, 0),
    "Toronto (Ontario + municipal)": ([(0, 0.01), (55000, 0.02), (250000, 0.03), (400000, 0.04), (2000000, 0.05),
                                       (3000000, 0.06), (4000000, 0.07), (5000000, 0.08)], 0, 8475, 0, 0),
    "British Columbia": ([(0, 0.01), (200000, 0.02), (2000000, 0.03), (3000000, 0.05)], 0, 8000, 0, 0),
    "Quebec": ([(0, 0.005), (62900, 0.01), (315000, 0.015)], 0, 0, 0, 0),
    "Manitoba": ([(0, 0.0), (30000, 0.005), (90000, 0.01), (150000, 0.015), (200000, 0.02)], 0, 0, 0, 0),
    "Nova Scotia": ([(0, 0.015)], 0, 0, 0, 0),
    "New Brunswick": ([(0, 0.01)], 0, 0, 0, 0),
    "Prince Edward Island": ([(0, 0.01)], 0, 1000000, 0, 0),
    "Alberta": ([(0, 0.001)], 50, 0, 0.001, 50),
    "Saskatchewan": ([(0, 0.0), (6300, 0.004)], 0, 0, 0, 0),
    "Newfoundland and Labrador": ([(0, 0.004)], 100, 0, 0.004, 100),
}


def closing_costs(book):
    sl = book.slug
    prov = next((k for k in LTT if k.split(" (")[0].lower().replace(" ", "-") in sl), None) or \
        ("Toronto (Ontario + municipal)" if "toronto" in sl else "Ontario")
    names = list(LTT)
    ws = book.sheet("Calculator", "Closing Costs Calculator", "Cash needed to close, including transfer tax",
                    desc="Land / property transfer tax by province (example brackets), rebates, and every other "
                         "closing cost, adding up to the cash you need on closing day.",
                    widths=[40, 16, 3, 36, 16], ncols=8)
    T = "Transfer Tax Tables"
    rows = [("prov", "Province / city", prov, None, f"'{T}'!$C$6:${CL(2 + len(names))}$6"),
            ("price", "Purchase price", 650000, book.cur0), ("down", "Down payment", 65000, book.cur0),
            ("ftb", "First-time buyer?", "Yes", None, ["Yes", "No"]),
            ("prem", "Mortgage insurance premium (added to loan)", 18135, book.cur0),
            ("pst", "Sales tax on that premium (ON, QC, SK; paid at closing)", 1451 if "Ontario" in prov or "Toronto" in prov else 0,
             book.cur0)]
    a, end = _inputs(book, ws, rows, title="The purchase")
    book.section(ws, end + 1, 2, "Other closing costs", 2)
    items = [("Legal fees & disbursements", 1800), ("Title insurance", 350), ("Home inspection", 550),
             ("Appraisal", 400), ("Property tax & utility adjustments", 900), ("Moving costs", 1500),
             ("Home insurance (first year)", 1400), ("Other", 0)]
    o0 = end + 2
    for i, (lab, v) in enumerate(items):
        book.inp(ws, o0 + i, 2, lab)
        book.inp(ws, o0 + i, 3, v, book.cur0)
    oN = o0 + len(items) - 1
    k = f"MATCH({a['prov']},'{T}'!$C$6:${CL(2 + len(names))}$6,0)"
    th = f"INDEX('{T}'!$C$11:${CL(2 + len(names))}$18,0,{k})"
    st = f"INDEX('{T}'!$C$27:${CL(2 + len(names))}$34,0,{k})"
    one = lambda r: f"INDEX('{T}'!$C${r}:${CL(2 + len(names))}${r},1,{k})"
    _results(book, ws, [
        ("ltt", "Transfer tax / registration fee",
         f"=SUMPRODUCT(({a['price']}>{th})*({a['price']}-{th})*{st})+{one(7)}", book.cur0),
        ("reb", "First-time buyer rebate / exemption", f'=IF({a["ftb"]}="Yes",MIN(F7,{one(8)}),0)', book.cur0),
        ("mreg", "Mortgage registration fee",
         f"=({a['price']}-{a['down']}+{a['prem']})*{one(9)}+IF({one(9)}>0,{one(10)},0)", book.cur0),
        ("net", "Transfer tax after rebate", "=F7-F8+F9", book.cur0),
        ("other", "Other closing costs", f"=SUM(C{o0}:C{oN})+{a['pst']}", book.cur0),
        ("close", "Closing costs total", "=F10+F11", book.cur0),
        ("cash", "Cash needed to close (incl. down payment)", f"={a['down']}+F12", book.cur0),
        ("pct", "Closing costs as % of price", f"=IF({a['price']}=0,0,F12/{a['price']})", "0.0%"),
    ])
    book.kpi(ws, 17, 5, "Cash needed to close", "=F13", book.cur0, span=2)
    book.note(ws, 20, 5, "Rebate rules have price limits and conditions (e.g. BC's exemption phases out); check "
                         "your province's rules. Brackets are on Transfer Tax Tables.")
    tw = book.sheet(T, "Transfer Tax Tables", "Example brackets by province: edit when rules change",
                    desc="Transfer-tax brackets, flat fees, first-time-buyer rebates and mortgage registration fees.",
                    widths=[30] + [14] * len(names), ncols=2 + len(names))
    example_flag(book, tw, 4, 2)
    labs = ["Flat fee", "First-time buyer rebate (max)", "Mortgage registration rate", "Mortgage registration fee"]
    book.label(tw, 6, 2, "Province / city", bold=True)
    for i, lab in enumerate(labs):
        book.label(tw, 7 + i, 2, lab)
    for i in range(8):
        book.label(tw, 11 + i, 2, f"Bracket {i + 1}: price over", size=9)
        book.label(tw, 19 + i, 2, f"Bracket {i + 1}: rate", size=9)
        book.label(tw, 27 + i, 2, f"Bracket {i + 1}: rate step", size=9)
    for j, nm in enumerate(names):
        c = 3 + j
        L = CL(c)
        br, fee, reb, mr, mf = LTT[nm]
        h = book.calc(tw, 6, c, nm, bold=True, align="center")
        h.alignment = h.alignment.copy(wrap_text=True)
        book.inp(tw, 7, c, fee, book.cur0)
        book.inp(tw, 8, c, reb, book.cur0)
        book.inp(tw, 9, c, mr, "0.00%")
        book.inp(tw, 10, c, mf, book.cur0)
        for i in range(8):
            b = br[i] if i < len(br) else (None, None)
            book.inp(tw, 11 + i, c, b[0], book.cur0)
            book.inp(tw, 19 + i, c, b[1], "0.00%")
            prev = "0" if i == 0 else f"{L}{18 + i}"
            book.calc(tw, 27 + i, c, f'=IF({L}{11 + i}="",0,{L}{19 + i}-{prev})', "0.00%")
    tw.row_dimensions[6].height = 42
    book.note(tw, 36, 2, "Toronto column = Ontario + municipal tax combined (and both first-time-buyer rebates). "
                         "Alberta, Saskatchewan and Newfoundland and Labrador charge registration fees instead of a tax.")
    book.build_start([
        ("Pick your province", "Choose the province (or Toronto) and type the price and down payment."),
        ("First-time buyer?", "Rebates and exemptions are applied up to their maximum."),
        ("Add other costs", "Legal fees, inspection, adjustments, moving and insurance."),
        ("Read the total", "Cash needed on closing day, including the down payment."),
    ])
