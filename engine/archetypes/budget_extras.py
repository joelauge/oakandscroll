"""Method-specific sheets layered on the standard budget workbook.

  paycheck      Bills + Paycheck Plan: every bill assigned to the paycheck that lands before it is due
  irregular     Income Plan: income log, baseline month, buffer target and a "pay yourself" amount
  shared        Split: who paid, each partner's share (50/50, by income, custom) and who owes whom
  priority      Priorities: categories funded in your order until income runs out
                (+ Safety Net for one-income households: emergency-fund months and an income-protection checklist)
  dual currency Rates: dated exchange-rate table; every transaction converted to the home currency
  leave         Leave Plan: month-by-month income during parental leave vs spending, shortfall and savings needed
  preset_net_pay  take-home estimate from a gross salary feeding the income line
"""
import datetime as dt

from openpyxl.chart import Reference

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R, RNG, as_list
from archetypes.common import is_one_shot, typical_amount

PER_YEAR = {"monthly": 12, "biweekly": 26, "weekly": 52, "semi_monthly": 24, "annual": 1, "semester": 3}

SINGLE_INCOME = ("single-income", "single-parent", "surviving-spouse", "separating", "solo-living")


def extras(book, ctx):
    p = book.params
    steps = []
    mode = ctx["mode"]
    if p.get("preset_net_pay"):
        _net_pay_estimate(book, ctx)
    if mode == "paycheck":
        steps.append(_paycheck_plan(book, ctx))
    if mode == "irregular":
        steps.append(_income_plan(book, ctx))
    if mode == "shared":
        steps.append(_split_sheet(book, ctx))
    if ctx.get("dual"):
        steps.append(_rates_summary(book, ctx))
    if mode == "priority":
        steps.append(_priorities(book, ctx))
        tag = " ".join(str(p.get(k) or "") for k in ("household", "life_stage")) + " " + book.slug
        if any(k in tag for k in SINGLE_INCOME):
            _safety_net(book, ctx)
    if p.get("leave"):
        steps.insert(0, _leave_plan(book, ctx))
    return [s for s in steps if s]


# ---------------------------------------------------------------- net pay preset
def _net_pay_estimate(book, ctx):
    ws = ctx["ws"]
    band = book.params.get("income_band") or 50000
    ca = book.region["key"] == "CA"
    # rough share of gross lost to income tax + payroll at each band (example values, editable)
    rate = {35000: 0.17, 50000: 0.21, 65000: 0.24, 80000: 0.27, 100000: 0.29, 150000: 0.33}.get(int(band), 0.25)
    if not ca:
        rate = {35000: 0.15, 50000: 0.18, 65000: 0.21, 80000: 0.23, 100000: 0.25, 150000: 0.29}.get(int(band), 0.22)
    scale = 12 / PER_YEAR.get(ctx["period"], 12)
    book.section(ws, 15, 7, "Take-home estimate", 3)
    book.label(ws, 16, 7, "Gross salary (per year)")
    book.inp(ws, 16, 8, int(band), book.cur0)
    book.label(ws, 17, 7, "Income tax, CPP & EI (est. %)" if ca else "Tax & payroll deductions (est. %)")
    book.inp(ws, 17, 8, rate, book.pct0)
    book.label(ws, 18, 7, "Estimated take-home per period", bold=True)
    book.total(ws, 18, 8, f"=ROUND(H16*(1-H17)/12*{scale},2)", book.cur)
    book.note(ws, 19, 7, "Example rate; use a paycheque calculator or your pay stub for your figure."
              if ca else "Example rate; use a paycheck calculator or your pay stub for your figure.")
    book.inp(ws, 13, 3, "=H18", book.cur)


# ---------------------------------------------------------------- transactions extras
def dual_currency_columns(book, ctx, curs):
    wt, t0, tN = ctx["wt"], ctx["t0"], ctx["tN"]
    home, foreign = curs[0], curs[1]
    ctx["dual"] = (home, foreign)
    book.header(wt, 6, 9, ["Currency", "Rate used", f"Amount (home)"])
    for c, w in ((9, 11), (10, 11), (11, 15)):
        wt.column_dimensions[CL(c)].width = w
    rates = RNG("Rates", 2, 12, 3, 71)
    for i in range(tN - t0 + 1):
        r = t0 + i
        tx = ctx["tx"][i] if i < len(ctx["tx"]) else None
        cur = None
        if tx:
            cur = foreign if (tx[2] and book.rng.random() < 0.3 and not is_one_shot(tx[2])) else home
        book.inp(wt, r, 9, cur, align="center")
        book.calc(wt, r, 10, f'=IF(OR(G{r}="",I{r}<>{R("Rates", 3, 8)}),1,IFERROR(VLOOKUP(B{r},{rates},2,TRUE),'
                             f'{R("Rates", 3, 12)}))', "0.0000", border=False)
        book.calc(wt, r, 11, f'=IF(G{r}="","",ROUND(G{r}*J{r},2))', book.cur, border=False, bold=True)
    book.dv_list(wt, f"I{t0}:I{tN}", [home, foreign], strict=True)
    ctx["amount_col"] = 11
    # Rates sheet
    ws = book.sheet("Rates", "Exchange Rates", f"Every amount converted to {home}",
                    desc=f"Dated {foreign} to {home} rates; transactions use the latest rate on or before their date.",
                    widths=[16, 18, 3, 26, 16, 16, 16], ncols=8)
    book.label(ws, 7, 2, "Home currency")
    book.inp(ws, 7, 3, home, align="center")
    book.label(ws, 8, 2, "Foreign currency")
    book.inp(ws, 8, 3, foreign, align="center")
    book.header(ws, 11, 2, ["Date", f"1 {foreign} = ? {home}"])
    base = 1.38 if home == "CAD" else 0.72
    for i in range(60):
        r = 12 + i
        d = dt.date(book.anchor.year, 1, 1) + dt.timedelta(days=7 * i) if i < 53 else None
        book.inp(ws, r, 2, d, book.date)
        book.inp(ws, r, 3, round(base * (1 + 0.012 * ((i % 9) - 4) / 4), 4) if d else None, "0.0000")
    book.note(ws, 72, 2, "Keep dates in ascending order. Example weekly rates: replace with your bank's rates.")
    ws.freeze_panes = "A12"


def shared_columns(book, ctx):
    wt, t0, tN = ctx["wt"], ctx["t0"], ctx["tN"]
    book.header(wt, 6, 9, ["Paid by", "Split", "Partner A share %", "Partner A share", "Partner A paid"])
    for c, w in ((9, 14), (10, 13), (11, 12), (12, 13), (13, 13)):
        wt.column_dimensions[CL(c)].width = w
    SP = "Split"
    A, B = R(SP, 3, 7), R(SP, 3, 8)
    inc_a, inc_b, dflt, cust = R(SP, 3, 9), R(SP, 3, 10), R(SP, 3, 11), R(SP, 3, 12)
    names = ["Alex", "Sam"]
    for i in range(tN - t0 + 1):
        r = t0 + i
        tx = ctx["tx"][i] if i < len(ctx["tx"]) else None
        who = (names[0] if book.rng.random() < 0.55 else names[1]) if tx and tx[4] == "Expense" else None
        book.inp(wt, r, 9, who, align="center")
        book.inp(wt, r, 10, "Default" if who else None, align="center")
        mode = f'IF(OR(J{r}="",J{r}="Default"),{dflt},J{r})'
        pct = (f'IF({mode}="50/50",0.5,IF({mode}="By income",IF({inc_a}+{inc_b}=0,0.5,{inc_a}/({inc_a}+{inc_b})),'
               f'IF({mode}="Custom",{cust},IF({mode}="A only",1,IF({mode}="B only",0,0.5)))))')
        book.calc(wt, r, 11, f'=IF(OR(F{r}<>"Expense",G{r}=""),"",{pct})', "0%", border=False)
        book.calc(wt, r, 12, f'=IF(K{r}="","",ROUND(G{r}*K{r},2))', book.cur, border=False)
        book.calc(wt, r, 13, f'=IF(OR(F{r}<>"Expense",G{r}=""),"",IF(I{r}={A},G{r},0))', book.cur, border=False)
    book.dv_list(wt, f"I{t0}:I{tN}", RNG(SP, 3, 7, 3, 8), strict=True)
    book.dv_list(wt, f"J{t0}:J{tN}", ["Default", "50/50", "By income", "Custom", "A only", "B only"], strict=True)


# ---------------------------------------------------------------- paycheck plan
def _paycheck_plan(book, ctx):
    period, S = ctx["period"], ctx["S"]
    pay = "Paycheque" if book.region["key"] == "CA" else "Paycheck"
    BL, PP = "Bills", "Paycheck Plan" if pay == "Paycheck" else "Paycheque Plan"
    wb_ = book.sheet(BL, "Bills", "Every recurring bill, its amount and due day",
                     desc=f"Your monthly bills with due days; each one is matched to the {pay.lower()} that "
                          "lands before it.", widths=[28, 14, 10, 22, 12, 16, 16], ncols=9)
    book.header(wb_, 6, 2, ["Bill", "Amount", "Due day", "Category", "Autopay?", "Next due", f"Paid from {pay.lower()}"])
    bills = []
    days = [1, 5, 8, 12, 15, 18, 20, 22, 25, 28]
    for c, pl in zip(ctx["cats"], ctx["planned"]):
        if is_one_shot(c):
            monthly = round(pl * PER_YEAR.get(period, 12) / 12, 0)
            bills.append((c, monthly))
    if len(bills) < 4:
        bills += [("Phone", 75.0), ("Internet", 70.0), ("Insurance", 190.0)][: 4 - len(bills)]
    nb = 40
    PD = RNG(PP, 3, 7, 3, 6 + 60)
    for i in range(nb):
        r = 7 + i
        bl = bills[i] if i < len(bills) else None
        book.inp(wb_, r, 2, bl[0] if bl else None)
        book.inp(wb_, r, 3, bl[1] if bl else None, book.cur)
        book.inp(wb_, r, 4, days[i % len(days)] if bl else None, "0", align="center")
        book.inp(wb_, r, 5, bl[0] if bl and bl[0] in ctx["cats"] else None)
        book.inp(wb_, r, 6, ("Yes" if i % 2 == 0 else "No") if bl else None, align="center")
        s0 = R(S, 3, 7)
        due = (f"DATE(YEAR({s0}),MONTH({s0})+IF(D{r}<DAY({s0}),1,0),MIN(D{r},DAY(EOMONTH(DATE(YEAR({s0}),"
               f"MONTH({s0})+IF(D{r}<DAY({s0}),1,0),1),0))))")
        book.calc(wb_, r, 7, f'=IF(OR(B{r}="",D{r}=""),"",{due})', book.date, border=False)
        book.calc(wb_, r, 8, f'=IF(G{r}="","",IFERROR(INDEX({PD},MATCH(G{r},{PD},1)),"before plan start"))',
                  book.date, border=False)
    book.dv_list(wb_, "E7:E46", RNG(S, 2, ctx["c0"], 2, ctx["cN"]))
    book.dv_list(wb_, "F7:F46", ["Yes", "No"])
    book.dv_number(wb_, "D7:D46", 1)
    book.label(wb_, 48, 2, "Total monthly bills", bold=True)
    book.total(wb_, 48, 3, "=SUM(C7:C46)", book.cur)
    book.note(wb_, 49, 2, "Due days past the end of a short month fall on its last day.")
    wb_.freeze_panes = "A7"

    n = {"weekly": 52, "biweekly": 26, "semi_monthly": 24, "monthly": 12}.get(period, 26)
    wp = book.sheet(PP, f"{pay} Plan", f"Which bills each {pay.lower()} covers, all {n} of them",
                    desc=f"All {n} pay dates: the bills due before the next {pay.lower()}, and what's left.",
                    widths=[7, 14, 14, 15, 15, 15, 18], ncols=9)
    book.header(wp, 6, 2, ["#", "Pay date", "Next pay date", f"{pay} amount", "Bills due", "Left after bills",
                           "Note"])
    s0 = R(S, 3, 7)
    amt = RNG(BL, 3, 7, 3, 46)
    dd = RNG(BL, 4, 7, 4, 46)

    def due_in(month_of):
        d = f"DATE(YEAR({month_of}),MONTH({month_of}),{dd})"
        return f"({d}-(DAY({d})<{dd})*DAY({d}))"

    for i in range(60):
        r = 7 + i
        if i >= n:
            break
        book.calc(wp, r, 2, i + 1, align="center")
        if period == "semi_monthly":
            pd_ = f"=IF(MOD(B{r},2)=1,EDATE({s0},(B{r}-1)/2),EDATE({s0},(B{r}-2)/2)+15)"
            nx = f"=IF(MOD(B{r},2)=1,C{r}+15,EDATE({s0},B{r}/2))"
        elif period == "monthly":
            pd_ = f"=EDATE({s0},B{r}-1)"
            nx = f"=EDATE({s0},B{r})"
        else:
            step = 7 if period == "weekly" else 14
            pd_ = f"={s0}+{step}*(B{r}-1)"
            nx = f"=C{r}+{step}"
        book.calc(wp, r, 3, pd_, book.date)
        book.calc(wp, r, 4, nx, book.date)
        book.inp(wp, r, 5, f"={R(S, 3, 19)}", book.cur)
        s, e = f"$C{r}", f"($D{r}-1)"
        f1 = f"SUMPRODUCT(({due_in(s)}>={s})*({due_in(s)}<={e})*{amt})"
        f2 = f"SUMPRODUCT((MONTH({e})<>MONTH({s}))*({due_in(e)}>={s})*({due_in(e)}<={e})*{amt})"
        book.calc(wp, r, 6, f"={f1}+{f2}", book.cur, bold=True)
        book.calc(wp, r, 7, f"=E{r}-F{r}", book.cur)
        if period in ("weekly", "biweekly"):
            pdr = f"$C$7:$C${6 + n}"
            book.calc(wp, r, 8, f'=IF(COUNTIFS({pdr},">="&DATE(YEAR(C{r}),MONTH(C{r}),1),{pdr},"<="&C{r})=3,'
                                f'"3rd {pay.lower()} this month","")', color=MOSS)
        else:
            book.calc(wp, r, 8, f'=IF(F{r}>E{r},"Short: move a bill","")', color=CLAY)
    last = 6 + n
    book.cf_cell(wp, f"G7:G{last}", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.label(wp, last + 2, 2, "Year", bold=True)
    for c in (5, 6, 7):
        book.total(wp, last + 2, c, f"=SUM({CL(c)}7:{CL(c)}{last})", book.cur0)
    book.note(wp, last + 3, 2, f"A bill is assigned to the {pay.lower()} dated on or before its due date and "
                               f"before the next {pay.lower()}.")
    wp.freeze_panes = "A7"
    book.bar_chart(wp, "J6", Reference(wp, min_col=2, min_row=7, max_row=last),
                   [(wp, 6, 6, last), (wp, 7, 6, last)], f"Bills and money left, per {pay.lower()}", w=20, h=9,
                   colors=[CLAY, MOSS], numfmt=book.cur0)
    return ("List your bills", f"On Bills, enter each bill's amount and due day. {pay} Plan assigns every bill "
                               f"to the {pay.lower()} that lands before it is due.")


# ---------------------------------------------------------------- irregular income
def _income_plan(book, ctx):
    period = ctx["period"]
    IP = "Income Plan"
    ws = book.sheet(IP, "Irregular Income Plan", "Pay yourself a steady amount from uneven income",
                    desc="Log monthly income; get a baseline, a buffer target and a steady 'pay yourself' amount.",
                    widths=[34, 16, 3, 14, 16, 16, 16, 16, 14], ncols=10)
    per_month = PER_YEAR.get(period, 12) / 12
    book.section(ws, 6, 2, "Settings", 2)
    rows = [("Baseline method", "Lowest month", None),
            ("Monthly budget (from Setup)", f"={R(ctx['S'], 4, ctx['cN'] + 1)}*{per_month:.6f}", book.cur0),
            ("Buffer target (months of budget)", 3, "0.0"),
            ("Buffer balance at start of log", 4000, book.cur0)]
    for i, (lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
    book.dv_list(ws, "C7", ["Lowest month", "Average month", "Median month"], strict=True)
    book.header(ws, 6, 5, ["Month", "Income received", "Paid to yourself", "Buffer at month end", "Status"])
    base = sum(ctx["planned"]) * per_month
    vals = [round(base * f, -1) for f in (0.92, 1.35, 0.71, 1.05, 1.22, 0.88, 0.64, 1.18, 1.07, 0.95, 0.83, 1.2)]
    for i in range(24):
        r = 7 + i
        d = dt.date(book.anchor.year - 1 + (i // 12), (i % 12) + 1, 1)
        book.inp(ws, r, 5, d if i < 12 else None, book.month)
        book.inp(ws, r, 6, vals[i] if i < 12 else None, book.cur0)
        book.calc(ws, r, 7, f'=IF(F{r}="","",$C$17)', book.cur0)
        prev = "$C$10" if i == 0 else f"H{r - 1}"
        book.calc(ws, r, 8, f'=IF(F{r}="","",{prev}+F{r}-G{r})', book.cur0, bold=True)
        book.calc(ws, r, 9, f'=IF(H{r}="","",IF(H{r}<0,"Short",IF(H{r}>=$C$18,"Buffer full","Building")))',
                  align="center")
    book.cf_status(ws, "I7:I30", "$I7", good=("Buffer full",), bad=("Short",), warn=("Building",))
    inc = "$F$7:$F$30"
    book.section(ws, 13, 2, "Your plan", 2)
    res = [("Months logged", f"=COUNT({inc})", book.num),
           ("Lowest / average / median month", f'=IF(C14=0,0,IF(C7="Lowest month",MIN({inc}),'
                                               f'IF(C7="Average month",AVERAGE({inc}),MEDIAN({inc}))))', book.cur0),
           ("Average month (for reference)", f"=IF(C14=0,0,AVERAGE({inc}))", book.cur0),
           ("Pay yourself each month", "=ROUND(MIN(C15,C8),0)", book.cur0),
           ("Buffer target", "=C8*C9", book.cur0),
           ("Buffer now (last logged month)", "=IF(COUNT(H7:H30)=0,C10,INDEX(H7:H30,COUNT(H7:H30)))", book.cur0),
           ("Months of pay in the buffer", "=IF(C17=0,0,C19/C17)", "0.0"),
           ("Budget gap (budget - pay yourself)", "=C8-C17", book.cur0),
           ("Extra above target: send to goals", "=MAX(0,C19-C18)", book.cur0),
           (f"Pay yourself per {'week' if period == 'weekly' else 'budget period'}", f"=C17/{per_month:.6f}",
            book.cur0)]
    for i, (lab, f, fmt) in enumerate(res):
        r = 14 + i
        book.label(ws, r, 2, lab, bold=i in (3, 4))
        (book.total if i == 3 else book.calc)(ws, r, 3, f, fmt)
    book.cf_cell(ws, "C21", "greaterThan", [0], CLAY, None, True)
    book.note(ws, 25, 2, "How it works: every payment lands in a buffer account; you pay yourself the same amount "
                         "each month. Good months refill the buffer, lean months draw on it.")
    book.note(ws, 26, 2, "Log months in order without gaps (the buffer balance runs down the column).")
    book.kpi(ws, 28, 2, "Pay yourself each month", "=C17", book.cur0, span=2)
    book.line_chart(ws, "E33", Reference(ws, min_col=5, min_row=7, max_row=18),
                    [(ws, 6, 6, 18), (ws, 7, 6, 18), (ws, 8, 6, 18)], "Income, pay and buffer", w=18, h=8,
                    colors=[OAK, MOSS, CLAY], numfmt=book.cur0)
    ws.freeze_panes = "A7"
    return ("Smooth your income", "On Income Plan, log what you earned each month; it sets a baseline, a buffer "
                                  "target and the steady amount to pay yourself.")


# ---------------------------------------------------------------- couples split
def _split_sheet(book, ctx):
    SP = "Split"
    T, t0, tN = ctx["T"], ctx["t0"], ctx["tN"]
    ws = book.sheet(SP, "Shared Expenses & Settle-Up", "Who paid, who owes, and how much",
                    desc="Split mode for shared costs (50/50, by income or custom %) and who owes whom each month.",
                    widths=[30, 16, 3, 16, 16, 16, 16, 16, 22], ncols=10)
    inc = sum(ctx["incomes"])
    rows = [("Partner A name", "Alex", None), ("Partner B name", "Sam", None),
            ("Partner A monthly income", round(inc * 0.58, -1), book.cur0),
            ("Partner B monthly income", round(inc * 0.42, -1), book.cur0),
            ("Default split", "By income", None), ("Custom: Partner A pays", 0.6, "0%"),
            ("Settle-up month", dt.date(book.anchor.year, book.anchor.month, 1), book.month)]
    book.section(ws, 6, 2, "Settings", 2)
    for i, (lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
    book.dv_list(ws, "C11", ["50/50", "By income", "Custom"], strict=True)
    book.label(ws, 15, 2, "Partner A share under the default")
    book.calc(ws, 15, 3, '=IF(C11="50/50",0.5,IF(C11="Custom",C12,IF(C9+C10=0,0.5,C9/(C9+C10))))', "0.0%")
    book.note(ws, 16, 2, "Per transaction, choose Default, 50/50, By income, Custom, A only or B only in the Split "
                         "column on Transactions.")
    tD = RNG(T, 2, t0, 2, tN)
    tT = RNG(T, 6, t0, 6, tN)
    tA = RNG(T, ctx.get("amount_col", 7), t0, ctx.get("amount_col", 7), tN)
    sh, pa = RNG(T, 12, t0, 12, tN), RNG(T, 13, t0, 13, tN)
    win = lambda m: f'{tD},">="&{m},{tD},"<="&EOMONTH({m},0)'
    book.section(ws, 6, 5, "This month", 4)
    res = [("Shared spending", f'=SUMIFS({tA},{tT},"Expense",{win("$C$13")})'),
           ("Partner A paid", f"=SUMIFS({pa},{win('$C$13')})"),
           ("Partner B paid", "=F7-F8"),
           ("Partner A's share", f"=SUMIFS({sh},{win('$C$13')})"),
           ("Partner B's share", "=F7-F10"),
           ("Balance (A paid - A's share)", "=ROUND(F8-F10,2)")]
    for i, (lab, f) in enumerate(res):
        book.label(ws, 7 + i, 5, lab)
        book.calc(ws, 7 + i, 6, f, book.cur, bold=i == 5)
    book.label(ws, 14, 5, "Settle up", bold=True, serif=True)
    book.calc(ws, 14, 6, '=IF(F12>0,C8&" owes "&C7,IF(F12<0,C7&" owes "&C8,"All square"))', bold=True,
              color=OAK, size=12)
    book.label(ws, 15, 5, "Amount")
    book.total(ws, 15, 6, "=ABS(F12)", book.cur)
    ws.merge_cells("F14:H14")
    book.header(ws, 19, 2, ["Month", "Shared spending", "", "A paid", "A's share", "B paid", "B's share",
                            "Balance", "Who owes whom"])
    for m in range(12):
        r = 20 + m
        book.calc(ws, r, 2, f"=DATE(YEAR($C$13),{m + 1},1)", book.month)
        book.calc(ws, r, 3, f'=SUMIFS({tA},{tT},"Expense",{win(f"$B{r}")})', book.cur0)
        book.calc(ws, r, 5, f"=SUMIFS({pa},{win(f'$B{r}')})", book.cur0)
        book.calc(ws, r, 6, f"=SUMIFS({sh},{win(f'$B{r}')})", book.cur0)
        book.calc(ws, r, 7, f"=C{r}-E{r}", book.cur0)
        book.calc(ws, r, 8, f"=C{r}-F{r}", book.cur0)
        book.calc(ws, r, 9, f"=ROUND(E{r}-F{r},2)", book.cur0, bold=True)
        book.calc(ws, r, 10, f'=IF(C{r}=0,"",IF(I{r}>0,$C$8&" owes "&$C$7,IF(I{r}<0,$C$7&" owes "&$C$8,'
                             f'"All square")))')
    ws.column_dimensions["J"].width = 20
    book.total(ws, 32, 2, "Year")
    for c in (3, 5, 6, 7, 8, 9):
        book.total(ws, 32, c, f"=SUM({CL(c)}20:{CL(c)}31)", book.cur0)
    book.cf_signed(ws, "I20:I32")
    book.bar_chart(ws, "L6", Reference(ws, min_col=2, min_row=20, max_row=31),
                   [(ws, 5, 19, 31), (ws, 7, 19, 31)], "Who paid, by month", w=16, h=8, colors=[OAK, MOSS],
                   numfmt=book.cur0)
    return ("Split shared costs", "On Split, set names, incomes and the default split. On Transactions, pick who "
                                  "paid; Split shows who owes whom.")


# ---------------------------------------------------------------- dual currency summary
def _rates_summary(book, ctx):
    ws = book.wb["Rates"]
    home, foreign = ctx["dual"]
    T, t0, tN = ctx["T"], ctx["t0"], ctx["tN"]
    tI, tT = RNG(T, 9, t0, 9, tN), RNG(T, 6, t0, 6, tN)
    tG, tK = RNG(T, 7, t0, 7, tN), RNG(T, 11, t0, 11, tN)
    book.header(ws, 6, 5, ["Spending by currency", "Original amount", f"In {home}"])
    for i, cur in enumerate((home, foreign)):
        r = 7 + i
        book.calc(ws, r, 5, f"=C{7 + i}", bold=True)
        book.calc(ws, r, 6, f'=SUMIFS({tG},{tI},E{r},{tT},"Expense")', book.cur)
        book.calc(ws, r, 7, f'=SUMIFS({tK},{tI},E{r},{tT},"Expense")', book.cur)
    book.total(ws, 9, 5, "Total")
    book.total(ws, 9, 7, "=SUM(G7:G8)", book.cur)
    book.label(ws, 10, 5, "Latest rate in the table")
    book.calc(ws, 10, 7, "=IF(COUNT(C12:C71)=0,0,INDEX(C12:C71,COUNT(C12:C71)))", "0.0000")
    return ("Record each currency", f"On Transactions, pick {home} or {foreign} per line; Rates converts every "
                                    f"amount to {home} with the rate on or before its date.")


# ---------------------------------------------------------------- priorities
ESSENTIAL_ORDER = ["rent", "mortgage", "housing", "util", "hydro", "electric", "heat", "grocer", "food", "insur",
                   "child", "daycare", "care", "medical", "health", "transport", "transit", "car", "gas", "fuel",
                   "phone", "internet", "debt", "loan", "minimum"]


def _prio(name, i):
    n = name.lower()
    for k, kw in enumerate(ESSENTIAL_ORDER):
        if kw in n:
            return k + 1
    if any(x in n for x in ("saving", "emergency", "fund")):
        return 40 + i
    return 30 + i


def _priorities(book, ctx):
    PR = "Priorities"
    S = ctx["S"]
    ws = book.sheet(PR, "Priority Funding", "Fund the essentials first; see what's covered if income falls short",
                    desc="Rank categories; income is assigned in that order and shows what is covered.",
                    widths=[28, 14, 10, 14, 14, 13, 3, 26, 16], ncols=10)
    book.label(ws, 6, 8, "Income to assign")
    book.inp(ws, 6, 9, f"={R(S, 3, 19)}", book.cur0)
    book.note(ws, 7, 8, "Defaults to expected income on Setup. Type a lower figure to test a lean month.")
    book.header(ws, 9, 2, ["Category", "Planned", "Priority", "Funded", "Unfunded", "Status"])
    n = ctx["cN"] - ctx["c0"] + 1
    r0, rN = 10, 10 + n - 1
    P, C = f"$D${r0}:$D${rN}", f"$C${r0}:$C${rN}"
    for i in range(n):
        r = r0 + i
        sr = ctx["c0"] + i
        book.calc(ws, r, 2, f'=IF({R(S, 2, sr)}="","",{R(S, 2, sr)})')
        book.calc(ws, r, 3, f'=IF(B{r}="",0,{R(S, 4, sr)})', book.cur0)
        name = ctx["cats"][i] if i < len(ctx["cats"]) else None
        book.inp(ws, r, 4, _prio(name, i) if name else None, "0", align="center")
        before = (f"SUMPRODUCT(({P}<D{r})*{C})+SUMPRODUCT(({P}=D{r})*(ROW({P})<ROW(D{r}))*{C})")
        book.calc(ws, r, 5, f'=IF(B{r}="","",MAX(0,MIN(C{r},$I$6-{before})))', book.cur0, bold=True)
        book.calc(ws, r, 6, f'=IF(B{r}="","",C{r}-E{r})', book.cur0)
        book.calc(ws, r, 7, f'=IF(B{r}="","",IF(C{r}=0,"",IF(E{r}>=C{r},"Funded",IF(E{r}>0,"Partly funded",'
                            f'"Not funded"))))', align="center")
    book.cf_status(ws, f"G{r0}:G{rN}", f"$G{r0}", good=("Funded",), bad=("Not funded",), warn=("Partly funded",))
    book.label(ws, rN + 1, 2, "Total", bold=True)
    for c in (3, 5, 6):
        book.total(ws, rN + 1, c, f"=SUM({CL(c)}{r0}:{CL(c)}{rN})", book.cur0)
    book.section(ws, 9, 8, "Summary", 2)
    res = [("Categories fully funded", f'=COUNTIF(G{r0}:G{rN},"Funded")&" of "&COUNTIF(B{r0}:B{rN},"?*")'),
           ("Planned total", f"=C{rN + 1}"), ("Funded", f"=E{rN + 1}"), ("Shortfall", f"=F{rN + 1}"),
           ("Left after every category", f"=MAX(0,I6-C{rN + 1})"),
           ("Categories not fully funded", f'=COUNTIF(G{r0}:G{rN},"Partly funded")+COUNTIF(G{r0}:G{rN},"Not funded")')]
    for i, (lab, f) in enumerate(res):
        book.label(ws, 10 + i, 8, lab, bold=i == 3)
        book.calc(ws, 10 + i, 9, f, None if i == 0 else "0" if i == 5 else book.cur0, bold=i == 3)
    book.cf_cell(ws, "I13", "greaterThan", [0], CLAY, CLAY_TINT, True)
    ws.freeze_panes = "A10"
    book.bar_chart(ws, "H18", Reference(ws, min_col=2, min_row=r0, max_row=r0 + len(ctx["cats"]) - 1),
                   [(ws, 5, 9, r0 + len(ctx["cats"]) - 1), (ws, 6, 9, r0 + len(ctx["cats"]) - 1)],
                   "Funded vs unfunded", w=16, h=9, horizontal=True, stacked=True, colors=[MOSS, CLAY],
                   numfmt=book.cur0)
    return ("Rank your priorities", "On Priorities, number categories 1, 2, 3... Income is assigned in that order, "
                                    "so essentials are covered first.")


def _safety_net(book, ctx):
    SN = "Safety Net"
    ws = book.sheet(SN, "One-Income Safety Net", "Emergency-fund months and income protection for one earner",
                    desc="Emergency fund in months of essentials, plus an income-protection checklist.",
                    widths=[44, 16, 3, 44, 16], ncols=7)
    pr = "Priorities"
    n = ctx["cN"] - ctx["c0"] + 1
    book.section(ws, 6, 2, "Emergency fund", 2)
    rows = [("Essentials cutoff (priority number and above count as optional)", 10, "0"),
            ("Essential costs per month", f"=SUMIFS('{pr}'!$C$10:$C${9 + n},'{pr}'!$D$10:$D${9 + n},\"<\"&C7)"
                                          f"*{PER_YEAR.get(ctx['period'], 12) / 12:.6f}", book.cur0),
            ("Emergency fund balance today", 6500, book.cur0),
            ("Target (months of essentials)", 6, "0"),
            ("Monthly amount you can add", 300, book.cur0)]
    for i, (lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
    res = [("Months of essentials covered now", "=IF(C8=0,0,C9/C8)", "0.0"),
           ("Target amount", "=C8*C10", book.cur0),
           ("Still to save", "=MAX(0,C14-C9)", book.cur0),
           ("Months to reach the target", '=IF(C15=0,0,IF(C11<=0,"Add a monthly amount",ROUNDUP(C15/C11,0)))',
            "0")]
    for i, (lab, f, fmt) in enumerate(res):
        book.label(ws, 13 + i, 2, lab, bold=i == 0)
        book.calc(ws, 13 + i, 3, f, fmt, bold=i == 0)
    book.cf_expr(ws, "C13", "$C$13>=$C$10", MOSS, MOSS_TINT, True)
    book.cf_expr(ws, "C13", "$C$13<$C$10", CLAY, CLAY_TINT, True)
    book.note(ws, 18, 2, "With one income, 6 months of essentials is a common floor; many aim for 9 to 12.")
    book.section(ws, 6, 5, "Income-protection checklist", 2)
    book.header(ws, 7, 5, ["Item", "Status"])
    items = ["Life insurance on the earner (often 10x income)", "Disability insurance (about 60% of income)",
             "Will and guardian for the children named", "Beneficiaries current on every account and policy",
             ("Spousal RRSP / TFSA for the at-home partner" if book.region["key"] == "CA" else
              "Spousal IRA for the at-home partner"),
             "Health and dental coverage for everyone", "At-home partner can access accounts and passwords",
             "At-home partner keeps a credit card in their own name", "Emergency fund at target",
             "Employer benefits reviewed this year"]
    st = ["Done", "To do", "Done", "To do", "In progress", "Done", "To do", "Done", "In progress", "To do"]
    for i, it in enumerate(items):
        r = 8 + i
        book.calc(ws, r, 5, it)
        book.inp(ws, r, 6, st[i], align="center")
    book.dv_list(ws, "F8:F17", ["Done", "In progress", "To do", "N/A"], strict=True)
    book.cf_status(ws, "F8:F17", "$F8", good=("Done",), bad=("To do",), warn=("In progress",))
    book.label(ws, 19, 5, "Protection items done", bold=True)
    book.calc(ws, 19, 6, '=COUNTIF(F8:F17,"Done")&" of "&(10-COUNTIF(F8:F17,"N/A"))', bold=True, align="center")
    book.kpi(ws, 21, 2, "Months of essentials covered", "=C13", "0.0", span=2)


# ---------------------------------------------------------------- parental leave
def _leave_plan(book, ctx):
    ca = book.region["key"] == "CA"
    LP = "Leave Plan"
    ws = book.sheet(LP, "Parental Leave Plan", ("EI maternity and parental benefits, month by month" if ca else
                                                "Paid and unpaid leave, month by month"),
                    desc="Income during leave month by month against your spending: shortfall and savings needed.",
                    widths=[40, 16, 3, 22, 13, 13, 14, 15, 13, 13, 14, 14, 14], ncols=14)
    per_month = PER_YEAR.get(ctx["period"], 12) / 12
    book.label(ws, 4, 12, "EXAMPLE VALUES: confirm current benefit rates and maximums.", size=9, bold=True,
               color=CLAY)
    book.section(ws, 6, 2, "Your leave", 2)
    if ca:
        rows = [("Leave starts", dt.date(book.anchor.year, 3, 1), book.date),
                ("Annual insurable earnings (your salary)", 72000, book.cur0),
                ("Option", "Standard", None),
                ("Birth parent (adds maternity weeks)?", "Yes", None),
                ("Maximum insurable earnings (per year)", 65700, book.cur0),
                ("Standard parental: benefit rate", 0.55, "0%"), ("Standard parental: weeks", 35, "0"),
                ("Extended parental: benefit rate", 0.33, "0%"), ("Extended parental: weeks", 61, "0"),
                ("Maternity: benefit rate", 0.55, "0%"), ("Maternity: weeks", 15, "0"),
                ("Waiting period (weeks, unpaid)", 1, "0"),
                ("Employer top-up (% of salary incl. EI)", 0.0, "0%"), ("Top-up weeks", 0, "0"),
                ("Tax withheld on benefits (est.)", 0.10, "0%"),
                ("Partner's take-home per month", 1900, book.cur0),
                ("Other income per month (e.g. child benefit)", 450, book.cur0),
                ("Spending per month during leave", f"={R(ctx['S'], 4, ctx['cN'] + 1)}*{per_month:.6f}", book.cur0),
                ("Your take-home per month after you return", 4100, book.cur0)]
    else:
        rows = [("Leave starts", dt.date(book.anchor.year, 3, 1), book.date),
                ("Annual salary", 68000, book.cur0),
                ("Employer paid leave: weeks", 6, "0"), ("Employer paid leave: % of pay", 1.0, "0%"),
                ("State paid leave: weeks", 6, "0"), ("State paid leave: weekly benefit", 850, book.cur0),
                ("Short-term disability: weeks", 0, "0"), ("Short-term disability: % of pay", 0.6, "0%"),
                ("Unpaid FMLA weeks", 4, "0"),
                ("Tax withheld on leave pay (est.)", 0.15, "0%"),
                ("Partner's take-home per month", 2600, book.cur0),
                ("Other income per month", 0, book.cur0),
                ("Spending per month during leave", f"={R(ctx['S'], 4, ctx['cN'] + 1)}*{per_month:.6f}", book.cur0),
                ("Your take-home per month after you return", 4000, book.cur0)]
    addr = {}
    for i, (lab, v, fmt) in enumerate(rows):
        r = 7 + i
        if lab:
            book.label(ws, r, 2, lab)
        book.inp(ws, r, 3, v, fmt, align="right")
        addr[i] = f"$C${r}"
    if ca:
        book.dv_list(ws, "C9", ["Standard", "Extended"], strict=True)
        book.dv_list(ws, "C10", ["Yes", "No"], strict=True)
        wk = "($C$8/52)"
        cap = "($C$11/52)"
        mat_w = '(IF($C$10="Yes",$C$17,0))'
        par_rate = '(IF($C$9="Standard",$C$12,$C$14))'
        par_w = '(IF($C$9="Standard",$C$13,$C$15))'
        phases = [("Waiting period", "$C$18", "0"),
                  ("Maternity", mat_w, f"MIN({wk},{cap})*$C$16"),
                  ("Parental", par_w, f"MIN({wk},{cap})*{par_rate}")]
        tax, partner, other, spend, back = "$C$21", "$C$22", "$C$23", "$C$24", "$C$25"
        topup = f"MAX(0,{wk}*$C$19-INDEX($G$8:$G$10,2))"
        topup_w = "$C$20"
    else:
        wk = "($C$8/52)"
        phases = [("Employer paid leave", "$C$9", f"{wk}*$C$10"), ("State paid leave", "$C$11", "$C$12"),
                  ("Short-term disability", "$C$13", f"{wk}*$C$14"), ("Unpaid FMLA", "$C$15", "0")]
        tax, partner, other, spend, back = "$C$16", "$C$17", "$C$18", "$C$19", "$C$20"
        topup, topup_w = "0", "0"
    book.header(ws, 7, 5, ["Phase", "Weeks", "Starts", "Ends", "Weekly (gross)"])
    ws.column_dimensions["E"].width = 22
    for i, (nm, weeks, weekly) in enumerate(phases):
        r = 8 + i
        book.calc(ws, r, 5, nm, bold=True)
        book.calc(ws, r, 6, f"={weeks}", "0")
        book.calc(ws, r, 7, "=$C$7" if i == 0 else f"=H{r - 1}+1", book.date)
        book.calc(ws, r, 8, f"=G{r}+F{r}*7-1", book.date)
        book.calc(ws, r, 9, f"={weekly}", book.cur0)
    # weekly column is I; topup references INDEX of weekly column for maternity (row 9)
    if ca:
        topup = f"MAX(0,{wk}*$C$19-$I$9)"
    lastp = 8 + len(phases) - 1
    book.label(ws, lastp + 1, 5, "Total weeks", bold=True)
    book.total(ws, lastp + 1, 6, f"=SUM(F8:F{lastp})", "0")
    book.label(ws, lastp + 2, 5, "Leave ends")
    book.calc(ws, lastp + 2, 7, f"=H{lastp}", book.date)
    hdr = ["Month", "Leave income (gross)", "Top-up", "Tax on leave pay", "Partner, other & return pay", "Total income",
           "Spending", "Surplus / shortfall", "Running total"]
    h0 = lastp + 11
    book.header(ws, h0, 5, hdr)
    for m in range(18):
        r = h0 + 1 + m
        book.calc(ws, r, 5, "=DATE(YEAR($C$7),MONTH($C$7),1)" if m == 0 else f"=EDATE(E{r - 1},1)", book.month)
        parts = []
        for i in range(len(phases)):
            pr_ = 8 + i
            ov = f"MAX(0,MIN($H${pr_},EOMONTH(E{r},0))-MAX($G${pr_},E{r})+1)"
            parts.append(f"{ov}/7*$I${pr_}")
        book.calc(ws, r, 6, "=" + "+".join(parts), book.cur0)
        tov = f"MAX(0,MIN($C$7+{topup_w}*7-1,EOMONTH(E{r},0))-MAX($C$7,E{r})+1)"
        book.calc(ws, r, 7, f"={tov}/7*{topup}" if ca else "=0", book.cur0)
        book.calc(ws, r, 8, f"=-(F{r}+G{r})*{tax}", book.cur0)
        endl = f"$H${lastp}"
        days_back = f"MAX(0,EOMONTH(E{r},0)-MAX({endl},E{r}-1))"
        book.calc(ws, r, 9, f"={partner}+{other}+{back}*{days_back}/DAY(EOMONTH(E{r},0))", book.cur0)
        book.calc(ws, r, 10, f"=F{r}+G{r}+H{r}+I{r}", book.cur0, bold=True)
        book.calc(ws, r, 11, f"={spend}", book.cur0)
        book.calc(ws, r, 12, f"=J{r}-K{r}", book.cur0, bold=True)
        book.calc(ws, r, 13, f"=L{r}" if m == 0 else f"=M{r - 1}+L{r}", book.cur0)
    rN = h0 + 18
    book.cf_signed(ws, f"L{h0 + 1}:M{rN}")
    book.section(ws, lastp + 4, 5, "Bottom line", 3)
    res = [("Total leave income (gross)", f"=SUM(F{h0 + 1}:G{rN})"),
           ("Months with a shortfall", f'=COUNTIF(L{h0 + 1}:L{rN},"<0")'),
           ("Total shortfall", f'=-SUMIF(L{h0 + 1}:L{rN},"<0")'),
           ("Savings needed before leave", f"=MAX(0,-MIN(M{h0 + 1}:M{rN}))")]
    for i, (lab, f) in enumerate(res):
        r = lastp + 5 + i
        book.label(ws, r, 5, lab, bold=i == 3)
        book.calc(ws, r, 6, f, "0" if i == 1 else book.cur0, bold=i == 3)
    book.kpi(ws, 33, 2, "Savings needed before leave", f"=F{lastp + 8}", book.cur0, span=2)
    note = ("Benefits are estimated from salary / 52, capped at the maximum, and spread across the calendar days "
            "of each month. Service Canada calculates the official amount from your best weeks."
            if ca else "Leave pay is spread across the calendar days of each month. Check your state's program and "
                       "employer policy for actual amounts; FMLA protects your job; pay during leave depends on your employer and state.")
    book.note(ws, 36, 2, note)
    book.line_chart(ws, f"E{rN + 3}", Reference(ws, min_col=5, min_row=h0 + 1, max_row=rN),
                    [(ws, 10, h0, rN), (ws, 11, h0, rN)], "Income vs spending during leave", w=20, h=8,
                    colors=[MOSS, CLAY], numfmt=book.cur0)
    ws.freeze_panes = "A6"
    return ("Plan the leave", "On Leave Plan, enter the start date, salary and benefit option; it shows income "
                              "month by month and the savings you need before leave.")


def budget_paycheck(book):
    """Year-long paycheck calendar: the budget's Bills + Paycheck Plan sheets on a bi-weekly schedule."""
    from archetypes import budget
    book.params = dict(book.params, period=book.params.get("period") or "biweekly", method="paycheck")
    return budget.build(book)
