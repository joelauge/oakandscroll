"""calculator archetype: nine single-purpose financial calculators."""
import datetime as dt

from openpyxl.chart import Reference, Series
from openpyxl.chart.series import SeriesLabel

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, Book, R, RNG, pick

TYPES = ["amortization", "compound_growth", "fire", "retirement_drawdown", "rent_vs_buy",
         "loan_compare", "tax_room", "paycheck", "savings_rate"]

KEYWORDS = [("mortgage", "amortization"), ("amortiz", "amortization"), ("loan comp", "loan_compare"),
            ("compare", "loan_compare"), ("compound", "compound_growth"), ("fire", "fire"),
            ("drawdown", "retirement_drawdown"), ("retirement", "retirement_drawdown"),
            ("rent", "rent_vs_buy"), ("tfsa", "tax_room"), ("rrsp", "tax_room"),
            ("contribution", "tax_room"), ("paycheck", "paycheck"), ("paycheque", "paycheck"),
            ("salary", "paycheck"), ("savings rate", "savings_rate")]


def build(book: Book):
    ct = pick(book.params.get("calc_type"), TYPES, None)
    if ct is None:
        text = (book.name + " " + book.slug).lower()
        ct = next((v for k, v in KEYWORDS if k in text), "compound_growth")
    return globals()["_" + ct](book)


def _calc_sheet(book, heading, subtitle, desc, ncols=12):
    return book.sheet("Calculator", heading, subtitle, desc=desc,
                      widths=[34, 22, 3, 30, 16, 16, 14, 14, 14, 14], ncols=ncols)


def _inputs(book, ws, rows, r=7, title="Your numbers"):
    book.section(ws, r - 1, 2, title, 2)
    addr = {}
    for i, row in enumerate(rows):
        key, lab, val, fmt = row[:4]
        rr = r + i
        book.label(ws, rr, 2, lab)
        book.inp(ws, rr, 3, val, fmt, align="right")
        if len(row) > 4 and row[4]:
            book.dv_list(ws, f"C{rr}", row[4], strict=True)
        addr[key] = f"$C${rr}"
    return addr, r + len(rows)


def _results(book, ws, rows, r=7, c=6, title="Results"):
    book.section(ws, r - 1, c - 1, title, 3)
    out = {}
    for i, (key, lab, f, fmt) in enumerate(rows):
        rr = r + i
        book.label(ws, rr, c - 1, lab)
        book.calc(ws, rr, c, f, fmt, bold=True, align="right")
        out[key] = f"${CL(c)}${rr}"
    return out


# ------------------------------------------------------------------ amortization
def _amortization(book):
    ca = book.region["key"] == "CA"
    nm = book.name.lower()
    car = "car" in nm or "auto" in nm
    ws = _calc_sheet(book, "Mortgage & Loan Calculator" if not car else "Car Loan Calculator",
                     "Payment, total interest and a full amortization schedule",
                     "Enter the loan details; payment, interest and payoff date calculate instantly.")
    amt = 28500 if car else (520000 if ca else 360000)
    yrs = 6 if car else (25 if ca else 30)
    rate = 0.0699 if car else (0.0479 if ca else 0.0625)
    comp_default = "Semi-annual (Canadian)" if (ca and not car) else "Monthly"
    prepay = bool(book.params.get("prepayment"))
    a, end = _inputs(book, ws, [
        ("amt", "Loan amount", amt, book.cur0),
        ("rate", "Interest rate (annual)", rate, "0.00%"),
        ("yrs", "Amortization (years)", yrs, book.num),
        ("ppy", "Payments per year", 12, book.num, ["12", "26", "52"]),
        ("comp", "Interest compounding", comp_default, None, ["Monthly", "Semi-annual (Canadian)"]),
        ("start", "First payment date", book.anchor, book.date),
        ("extra", "Extra payment each period", 100 if not car else 50, book.cur),
    ] + ([
        ("lump", "Lump sum on each anniversary", 10000, book.cur0),
        ("inc", "Increase regular payment by", 0.10, book.pct0),
        ("lim", "Lender's yearly prepayment limit (% of original amount)", 0.15, book.pct0),
    ] if prepay else []))
    book.note(ws, end, 2, "Canadian fixed-rate mortgages compound semi-annually by law; most other "
                          "loans compound monthly.")
    S = "Schedule"
    pr = f"IF({a['comp']}=\"Monthly\",{a['rate']}/{a['ppy']},(1+{a['rate']}/2)^(2/{a['ppy']})-1)"
    res = _results(book, ws, [
        ("pr", "Interest rate per payment", f"={pr}", "0.0000%"),
        ("pmt", "Regular payment", f"=PMT(F7,{a['yrs']}*{a['ppy']},-{a['amt']})" + (f"*(1+{a['inc']})" if prepay else ""),
         book.cur),
        ("n", "Payments to pay off", f'=IFERROR(MATCH(0,{RNG(S, 8, 7, 8, 1046)},0),"40+ yrs")', book.num),
        ("payoff", "Payoff date", f'=IFERROR(INDEX({RNG(S, 3, 7, 3, 1046)},F9),"—")', book.date),
        ("int", "Total interest", f"=SUM({RNG(S, 6, 7, 6, 1046)})", book.cur0),
        ("paid", "Total paid", f"={a['amt']}+F11", book.cur0),
        ("base", "Interest with no extra payments", f"=PMT(F7,{a['yrs']}*{a['ppy']},-{a['amt']})*{a['yrs']}*{a['ppy']}-{a['amt']}", book.cur0),
        ("saved", "Interest saved by paying extra", "=MAX(0,F13-F11)", book.cur0),
    ])
    book.cf_cell(ws, "F14", "greaterThan", [0], MOSS, MOSS_TINT, True)
    if prepay:
        book.label(ws, 15, 5, "Prepaid in year 1 vs your limit")
        book.calc(ws, 15, 6, f'=IF(SUMIFS({RNG(S, 7, 7, 7, 1046)},{RNG(S, 10, 7, 10, 1046)},1)+'
                             f'(F8-PMT(F7,{a["yrs"]}*{a["ppy"]},-{a["amt"]}))*{a["ppy"]}<={a["lim"]}*{a["amt"]},'
                             f'"Within limit","Over limit")')
        book.cf_status(ws, "F15", "F15", good=("Within limit",), bad=("Over limit",))
    book.kpi(ws, 17, 5, "Your payment", "=F8+" + a["extra"], book.cur, span=1)
    book.kpi(ws, 17, 6, "Debt-free", "=F10", book.month, span=2)

    sc = book.sheet(S, "Amortization Schedule", "Every payment, split into principal and interest",
                    desc="Every payment: principal, interest, extra and balance.",
                    widths=[7, 13, 13, 13, 13, 12, 15, 15, 8], ncols=10)
    book.header(sc, 6, 2, ["#", "Date", "Payment", "Principal", "Interest", "Extra", "Balance",
                           "Total interest", "Year"])
    zfmt = book.cur.split(";")[0] + ";" + book.cur.split(";")[1] + ';""'
    C = lambda k: R("Calculator", 3, int(a[k].split("$")[2]))
    for i in range(1040):
        r = 7 + i
        prev = C("amt") if i == 0 else f"H{r - 1}"
        sc.cell(r, 2, i + 1)
        book.calc(sc, r, 2, i + 1, align="center", border=False)
        book.calc(sc, r, 3, f'=IF({prev}<=0,"",IF({C("ppy")}=12,EDATE({C("start")},B{r}-1),'
                            f'{C("start")}+(B{r}-1)*ROUND(365/{C("ppy")},0)))', book.date, border=False)
        book.calc(sc, r, 6, f"=IF({prev}<=0,0,ROUND({prev}*{R('Calculator', 6, 7)},2))", zfmt, border=False)
        book.calc(sc, r, 4, f"=IF({prev}<=0,0,MIN({R('Calculator', 6, 8)},{prev}+F{r}))", zfmt, border=False)
        lump = f"+IF(MOD(B{r},{C('ppy')})=0,{C('lump')},0)" if prepay else ""
        book.calc(sc, r, 7, f"=IF({prev}<=0,0,MIN({C('extra')}{lump},{prev}+F{r}-D{r}))", zfmt, border=False)
        book.calc(sc, r, 5, f"=D{r}+G{r}-F{r}", zfmt, border=False)
        book.calc(sc, r, 8, f"=IF({prev}<=0,0,ROUND({prev}-E{r},2))", zfmt, border=False, bold=True)
        book.calc(sc, r, 9, f"=F{r}" if i == 0 else f"=I{r - 1}+F{r}", zfmt, border=False)
        book.calc(sc, r, 10, f"=INT((B{r}-1)/{C('ppy')})+1", book.num, border=False, color="9A917F")
    sc.freeze_panes = "A7"

    # yearly summary on calculator
    y0 = 39
    book.header(ws, y0, 2, ["Year", "Principal paid", "", "Interest paid", "End balance"])
    yN = y0 + yrs
    for y in range(1, 41):
        r = y0 + y
        book.calc(ws, r, 2, y, align="center")
        book.calc(ws, r, 3, f"=SUMIFS({RNG(S, 5, 7, 5, 1046)},{RNG(S, 10, 7, 10, 1046)},B{r})+0", book.cur0)
        book.calc(ws, r, 5, f"=SUMIFS({RNG(S, 6, 7, 6, 1046)},{RNG(S, 10, 7, 10, 1046)},B{r})", book.cur0)
        book.calc(ws, r, 6, f"=IFERROR(INDEX({RNG(S, 8, 7, 8, 1046)},B{r}*{a['ppy']}),0)", book.cur0)
    book.bar_chart(ws, "B20", Reference(ws, min_col=2, min_row=y0 + 1, max_row=yN),
                   [(ws, 3, y0, yN), (ws, 5, y0, yN)], "Principal vs interest by year", w=10, h=8,
                   stacked=True, colors=[MOSS, "D19A7C"], numfmt=book.cur0)
    book.line_chart(ws, "E20", Reference(ws, min_col=2, min_row=y0 + 1, max_row=yN),
                    [(ws, 6, y0, yN)], "Balance at year end", w=13, h=8, colors=[OAK],
                    numfmt=book.cur0)
    ws.freeze_panes = "A6"
    book.build_start([
        ("Enter the loan", "On Calculator, type the amount, rate and amortization period."),
        ("Choose the schedule", "Pick payments per year (12 monthly, 26 bi-weekly, 52 weekly) and "
                                "compounding."),
        ("Try extra payments", "Add an extra amount per payment and see the interest you save."),
        ("Browse the schedule", "Schedule lists every payment until the loan is paid off."),
    ])


# ------------------------------------------------------------------ compound growth
def _compound_growth(book):
    ws = _calc_sheet(book, "Compound Growth Calculator", "Watch steady saving snowball over time",
                     "Starting amount, monthly contribution and return, compounded monthly.")
    yrs = 30
    a, end = _inputs(book, ws, [
        ("init", "Starting amount", 10000, book.cur0),
        ("mon", "Monthly contribution", 500, book.cur0),
        ("inc", "Increase contributions each year by", 0.02, "0.0%"),
        ("ret", "Expected annual return", 0.065, "0.0%"),
        ("yrs", "Years to grow", yrs, book.num),
        ("inf", "Inflation (for today's-dollars view)", 0.025, "0.0%"),
    ])
    acct = str(book.params.get("account") or "").strip()
    if acct in ("TFSA", "HSA", "RRSP", "Roth IRA", "IRA", "FHSA"):
        lim = {"TFSA": 7000, "HSA": 4400, "RRSP": 32490, "Roth IRA": 7000, "IRA": 7000, "FHSA": 8000}[acct]
        r0 = int(end) + 1 if str(end).isdigit() else 15
        book.section(ws, r0, 2, f"{acct} contribution limit", 2)
        book.label(ws, r0 + 1, 2, f"Your {acct} limit this year")
        book.inp(ws, r0 + 1, 3, lim, book.cur0)
        book.label(ws, r0 + 2, 2, "Year-1 contributions")
        book.calc(ws, r0 + 2, 3, f"={a['mon']}*12", book.cur0)
        book.label(ws, r0 + 3, 2, "Within your limit?", bold=True)
        book.calc(ws, r0 + 3, 3, f'=IF(C{r0 + 2}<=C{r0 + 1},"Yes","Over by "&TEXT(C{r0 + 2}-C{r0 + 1},"#,##0"))',
                  bold=True)
        book.cf_expr(ws, f"C{r0 + 3}", f'C{r0 + 3}="Yes"', MOSS, MOSS_TINT, True)
        book.cf_expr(ws, f"C{r0 + 3}", f'C{r0 + 3}<>"Yes"', CLAY, CLAY_TINT, True)
        book.note(ws, r0 + 4, 2, f"Type your own {acct} limit: it changes by year and by situation. "
                                 "Growth inside the account is not taxed.")
    P = "Projection"
    pr = book.sheet(P, "Year-by-Year Projection", "Contributions vs growth",
                    desc="Year-by-year balance, split into what you put in and what it earned.",
                    widths=[8, 15, 15, 15, 15, 15], ncols=8)
    book.header(pr, 6, 2, ["Year", "Contributed this year", "Total contributed", "Growth to date",
                           "Balance", "In today's dollars"])
    Cc = lambda k: R("Calculator", 3, int(a[k].split("$")[2]))
    for y in range(0, 51):
        r = 7 + y
        book.calc(pr, r, 2, y, align="center")
        if y == 0:
            book.calc(pr, r, 3, 0, book.cur0)
            book.calc(pr, r, 4, f"={Cc('init')}", book.cur0)
            book.calc(pr, r, 6, f"={Cc('init')}", book.cur0, bold=True)
        else:
            book.calc(pr, r, 3, f'=IF(B{r}>{Cc("yrs")},"",{Cc("mon")}*12*(1+{Cc("inc")})^(B{r}-1))', book.cur0)
            book.calc(pr, r, 4, f'=IF(B{r}>{Cc("yrs")},"",D{r - 1}+C{r})', book.cur0)
            book.calc(pr, r, 6, f'=IF(B{r}>{Cc("yrs")},"",FV({Cc("ret")}/12,12,-C{r}/12,-F{r - 1}))',
                      book.cur0, bold=True)
        book.calc(pr, r, 5, f'=IF(F{r}="","",F{r}-D{r})', book.cur0)
        book.calc(pr, r, 7, f'=IF(F{r}="","",F{r}/(1+{Cc("inf")})^B{r})', book.cur0)
    pr.freeze_panes = "A7"
    fin = f"INDEX({RNG(P, 6, 7, 6, 57)},{a['yrs']}+1)"
    _results(book, ws, [
        ("bal", "Balance at the end", f"={fin}", book.cur0),
        ("con", "Total you contributed", f"=INDEX({RNG(P, 4, 7, 4, 57)},{a['yrs']}+1)", book.cur0),
        ("gro", "Growth earned", "=F7-F8", book.cur0),
        ("share", "Share of balance from growth", "=IF(F7=0,0,F9/F7)", book.pct0),
        ("real", "Balance in today's dollars", f"=INDEX({RNG(P, 7, 7, 7, 57)},{a['yrs']}+1)", book.cur0),
    ])
    book.kpi(ws, 15, 5, "In " + str(yrs) + " years (edit above)", "=F7", book.cur0, span=2)
    book.label(ws, 15, 5, "YOUR BALANCE AT THE END", size=8, bold=True, color=OAK)
    book.bar_chart(ws, "B20" if acct in ("TFSA", "HSA", "RRSP", "Roth IRA", "IRA", "FHSA") else "B17", Reference(pr, min_col=2, min_row=8, max_row=7 + yrs),
                   [(pr, 4, 6, 7 + yrs), (pr, 5, 6, 7 + yrs)], "Contributions vs growth", w=24, h=9,
                   stacked=True, colors=["C9BBA0", MOSS], numfmt=book.cur0)
    book.build_start([
        ("Enter your starting point", "Type your starting amount and monthly contribution."),
        ("Set expectations", "Choose an annual return and how many years to grow."),
        ("Read the result", "See the final balance and how much of it came from growth."),
        ("Explore", "Projection shows every year. Try a higher contribution or a longer horizon."),
    ])


# ------------------------------------------------------------------ FIRE
def _fire(book):
    ws = _calc_sheet(book, "FIRE Calculator", "Financial independence, retire early: your number "
                     "and your date", "Your FIRE number, years to financial independence, and "
                     "Lean / Coast / Fat variants.")
    sl = book.slug
    spend = 30000 if "lean" in sl else 120000 if "fat" in sl else 48000
    part = 24000 if "barista" in sl else 0
    a, end = _inputs(book, ws, [
        ("age", "Current age", 32, book.num),
        ("spend", "Annual spending in retirement", spend, book.cur0),
        ("wr", "Safe withdrawal rate", 0.04, "0.0%"),
        ("inv", "Invested today", 85000, book.cur0),
        ("save", "Amount invested per year", 30000, book.cur0),
        ("ret", "Expected real return (after inflation)", 0.05, "0.0%"),
        ("trad", "Traditional retirement age (for Coast FIRE)", 65, book.num),
        ("part", "Part-time income in early retirement (per year)", part, book.cur0),
    ])
    book.note(ws, end, 2, "Part-time (barista) income lowers the portfolio you need: FIRE number = "
                          "(spending - part-time income) / withdrawal rate.")
    P = "Projection"
    _results(book, ws, [
        ("fire", "Your FIRE number", f"=MAX(0,{a['spend']}-{a['part']})/{a['wr']}", book.cur0),
        ("yrs", "Years to financial independence",
         f"=IF({a['inv']}>=F7,0,IFERROR(NPER({a['ret']},-{a['save']},-{a['inv']},F7),\"—\"))", book.num1),
        ("fiage", "Age at FI", '=IFERROR(' + a['age'] + '+F8,"—")', book.num1),
        ("lean", "Lean FIRE (75% of spending)", "=F7*0.75", book.cur0),
        ("fat", "Fat FIRE (150% of spending)", "=F7*1.5", book.cur0),
        ("coast", "Coast FIRE number today", f"=F7/(1+{a['ret']})^MAX(0,{a['trad']}-{a['age']})", book.cur0),
        ("coastok", "Coasting already?", f'=IF({a["inv"]}>=F12,"Yes, you could stop saving","Not yet")', None),
        ("pct", "Progress to FIRE number", f"=MIN(1,{a['inv']}/F7)", book.pct0),
    ])
    book.cf_expr(ws, "F13", 'LEFT(F13,3)="Yes"', MOSS, MOSS_TINT, True)
    book.kpi(ws, 17, 5, "FIRE number", "=F7", book.cur0)
    book.kpi(ws, 17, 7, "Age at FI", "=F9", book.num1)
    pr = book.sheet(P, "Path to FI", "Portfolio vs your FIRE number, year by year",
                    desc="Year-by-year portfolio growth against your FIRE number.",
                    widths=[8, 8, 16, 16, 12], ncols=7)
    book.header(pr, 6, 2, ["Year", "Age", "Portfolio", "FIRE number", "Progress"])
    Cc = lambda k: R("Calculator", 3, int(a[k].split("$")[2]))
    for y in range(0, 41):
        r = 7 + y
        book.calc(pr, r, 2, y, align="center")
        book.calc(pr, r, 3, f"={Cc('age')}+B{r}", book.num, align="center")
        book.calc(pr, r, 4, f"={Cc('inv')}" if y == 0 else f"=FV({Cc('ret')},1,-{Cc('save')},-D{r - 1})",
                  book.cur0, bold=True)
        book.calc(pr, r, 5, f"={R('Calculator', 6, 7)}", book.cur0)
        book.calc(pr, r, 6, f"=IF(E{r}=0,0,D{r}/E{r})", book.pct0, align="center")
    book.cf_cell(pr, "F7:F47", "greaterThanOrEqual", [1], MOSS, MOSS_TINT, True)
    pr.freeze_panes = "A7"
    book.line_chart(ws, "B21", Reference(pr, min_col=3, min_row=7, max_row=47),
                    [(pr, 4, 6, 47), (pr, 5, 6, 47)], "Portfolio vs FIRE number (by age)", w=24, h=9,
                    colors=[MOSS, CLAY], numfmt=book.cur0)
    book.build_start([
        ("Know your spending", "Enter what you expect to spend each year once you stop working."),
        ("Enter where you are", "Add what you've invested and how much you invest per year."),
        ("Read your number", "Your FIRE number is spending divided by the withdrawal rate."),
        ("See the path", "Path to FI charts your portfolio against the target, age by age."),
    ])


# ------------------------------------------------------------------ retirement drawdown
def _retirement_drawdown(book):
    reg = book.region
    ws = _calc_sheet(book, "Retirement Drawdown Planner", "How long will your savings last?",
                     "Inflation-adjusted spending, government benefits and portfolio returns, "
                     "year by year to age 100.")
    a, end = _inputs(book, ws, [
        ("age", "Retirement age", 65, book.num),
        ("port", "Portfolio at retirement", 900000, book.cur0),
        ("spend", "Annual spending (today's dollars)", 62000, book.cur0),
        ("ben", f"{reg['gov_benefit']} per year (today's dollars)", 24000 if reg["key"] == "CA" else 28000,
         book.cur0),
        ("benage", "Benefits start at age", 65, book.num),
        ("pen", "Workplace pension per year", 0, book.cur0),
        ("inf", "Inflation", 0.025, "0.0%"),
        ("ret", "Portfolio return (nominal)", 0.05, "0.0%"),
    ])
    note = ("RRIF minimum withdrawals and taxes aren't modelled; treat spending as after-tax." if
            reg["key"] == "CA" else "Required minimum distributions and taxes aren't modelled; "
                                    "treat spending as after-tax.")
    book.note(ws, end, 2, note)
    P = "Drawdown"
    pr = book.sheet(P, "Year-by-Year Drawdown", "Start balance, withdrawals, growth and end balance",
                    desc="Each year to age 100: spending, benefits, withdrawal and balance.",
                    widths=[7, 15, 15, 15, 15, 15, 15, 10], ncols=9)
    book.header(pr, 6, 2, ["Age", "Start balance", "Spending need", "Benefits & pension",
                           "Withdrawal", "Growth", "End balance", "Rate"])
    Cc = lambda k: R("Calculator", 3, int(a[k].split("$")[2]))
    for i in range(46):
        r = 7 + i
        book.calc(pr, r, 2, f"={Cc('age')}+{i}", book.num, align="center")
        book.calc(pr, r, 3, f"={Cc('port')}" if i == 0 else f"=H{r - 1}", book.cur0)
        book.calc(pr, r, 4, f"={Cc('spend')}*(1+{Cc('inf')})^{i}", book.cur0)
        book.calc(pr, r, 5, f"=(IF(B{r}>={Cc('benage')},{Cc('ben')},0)+{Cc('pen')})*(1+{Cc('inf')})^{i}",
                  book.cur0)
        book.calc(pr, r, 6, f"=MIN(C{r},MAX(0,D{r}-E{r}))", book.cur0)
        book.calc(pr, r, 7, f"=(C{r}-F{r})*{Cc('ret')}", book.cur0)
        book.calc(pr, r, 8, f"=MAX(0,C{r}-F{r}+G{r})", book.cur0, bold=True)
        book.calc(pr, r, 9, f"=IF(C{r}=0,\"\",F{r}/C{r})", book.pct, align="center")
    book.cf_cell(pr, "H7:H52", "equal", [0], CLAY, CLAY_TINT, True)
    pr.freeze_panes = "A7"
    endR = RNG(P, 8, 7, 8, 52)
    _results(book, ws, [
        ("last", "Money lasts until age",
         f'=IFERROR(INDEX({RNG(P, 2, 7, 2, 52)},MATCH(0,{endR},0)),"100+")', None),
        ("wr", "First-year withdrawal rate", f"={R(P, 9, 7)}", book.pct),
        ("leg", "Balance at age 90", f"=INDEX({endR},91-{a['age']})", book.cur0),
        ("tot", "Total withdrawn to age 100", f"=SUM({RNG(P, 6, 7, 6, 52)})", book.cur0),
    ])
    book.kpi(ws, 17, 5, "Money lasts until age", "=F7", None)
    book.cf_expr(ws, "E18", 'F7="100+"', MOSS)
    book.cf_expr(ws, "E18", 'F7<>"100+"', CLAY)
    book.line_chart(ws, "B21", Reference(pr, min_col=2, min_row=7, max_row=52),
                    [(pr, 8, 6, 52), (pr, 6, 6, 52)], "Portfolio balance and withdrawals by age",
                    w=24, h=9, colors=[MOSS, CLAY], numfmt=book.cur0)
    book.build_start([
        ("Start at retirement", "Enter your retirement age and portfolio value."),
        ("Add spending & benefits", f"Enter yearly spending and expected {reg['gov_benefit']} / pension."),
        ("Set assumptions", "Choose inflation and a return; be conservative."),
        ("Read the answer", "See the age your money lasts to, and the year-by-year drawdown."),
    ])


# ------------------------------------------------------------------ rent vs buy
def _rent_vs_buy(book):
    ca = book.region["key"] == "CA"
    ws = _calc_sheet(book, "Rent vs Buy Calculator", "Compare net worth after renting or buying",
                     "Side-by-side net worth of renting (and investing the difference) vs buying.")
    a, end = _inputs(book, ws, [
        ("price", "Home price", 725000 if ca else 425000, book.cur0),
        ("down", "Down payment", 0.20, book.pct0),
        ("rate", "Mortgage rate", 0.0479 if ca else 0.0625, "0.00%"),
        ("amort", "Amortization (years)", 25 if ca else 30, book.num),
        ("close", "Closing costs (% of price)", 0.025 if ca else 0.03, "0.0%"),
        ("tax", "Property tax (% of value / yr)", 0.008 if ca else 0.011, "0.00%"),
        ("maint", "Maintenance (% of value / yr)", 0.01, "0.0%"),
        ("ins", "Home insurance (per year)", 1900, book.cur0),
        ("hoa", "Condo / HOA fees (per month)", 0, book.cur0),
        ("app", "Home appreciation (per year)", 0.03, "0.0%"),
        ("sell", "Selling costs (% of price)", 0.05, "0.0%"),
        ("rent", "Monthly rent today", 2950 if ca else 2400, book.cur0),
        ("rinc", "Rent increase (per year)", 0.03, "0.0%"),
        ("rins", "Renter's insurance (per year)", 300, book.cur0),
        ("inv", "Investment return (per year)", 0.06, "0.0%"),
        ("hor", "Years you plan to stay", 10, book.num),
    ])
    P = "Comparison"
    pr = book.sheet(P, "Year-by-Year Comparison", "What each path is worth at the end of every year",
                    desc="Year-by-year costs and net worth for renting vs buying.",
                    widths=[7, 15, 15, 14, 14, 15, 15, 15, 15, 9], ncols=11)
    book.header(pr, 6, 2, ["Year", "Home value", "Mortgage balance", "Cost to own", "Cost to rent",
                           "Owner investments", "Renter investments", "Net worth: buy", "Net worth: rent",
                           "Buy ahead?"])
    Cc = lambda k: R("Calculator", 3, int(a[k].split("$")[2]))
    loan = f"({Cc('price')}*(1-{Cc('down')}))"
    # Canadian fixed-rate mortgages compound semi-annually (Interest Act); others monthly
    mr = f"((1+{Cc('rate')}/2)^(1/6)-1)" if ca else f"{Cc('rate')}/12"
    pmt = f"PMT({mr},{Cc('amort')}*12,-{loan})"
    for y in range(1, 31):
        r = 6 + y
        book.calc(pr, r, 2, y, align="center")
        book.calc(pr, r, 3, f"={Cc('price')}*(1+{Cc('app')})^B{r}", book.cur0)
        book.calc(pr, r, 4, f"=IF(B{r}*12>={Cc('amort')}*12,0,-FV({mr},B{r}*12,-{pmt},{loan}))",
                  book.cur0)
        prevval = f"{Cc('price')}*(1+{Cc('app')})^(B{r}-1)"
        book.calc(pr, r, 5, f"=IF(B{r}<={Cc('amort')},{pmt}*12,0)+{prevval}*({Cc('tax')}+{Cc('maint')})"
                            f"+{Cc('ins')}+{Cc('hoa')}*12", book.cur0)
        book.calc(pr, r, 6, f"={Cc('rent')}*12*(1+{Cc('rinc')})^(B{r}-1)+{Cc('rins')}", book.cur0)
        prev_o = "0" if y == 1 else f"G{r - 1}"
        prev_r = f"({Cc('price')}*({Cc('down')}+{Cc('close')}))" if y == 1 else f"H{r - 1}"
        book.calc(pr, r, 7, f"={prev_o}*(1+{Cc('inv')})+MAX(0,F{r}-E{r})", book.cur0)
        book.calc(pr, r, 8, f"={prev_r}*(1+{Cc('inv')})+MAX(0,E{r}-F{r})", book.cur0)
        book.calc(pr, r, 9, f"=C{r}*(1-{Cc('sell')})-D{r}+G{r}", book.cur0, bold=True)
        book.calc(pr, r, 10, f"=H{r}", book.cur0, bold=True)
        book.calc(pr, r, 11, f"=IF(I{r}>J{r},1,0)", book.num, align="center")
    book.cf_cell(pr, "K7:K36", "equal", [1], MOSS, MOSS_TINT, True)
    pr.freeze_panes = "A7"
    hor = f"MIN(30,MAX(1,{a['hor']}))"
    _results(book, ws, [
        ("pmt", "Monthly mortgage payment", f"={pmt}", book.cur0),
        ("buy", "Net worth if you buy", f"=INDEX({RNG(P, 9, 7, 9, 36)},{hor})", book.cur0),
        ("rent", "Net worth if you rent & invest", f"=INDEX({RNG(P, 10, 7, 10, 36)},{hor})", book.cur0),
        ("diff", "Buying ahead by", "=F8-F9", book.cur0),
        ("verdict", "Verdict", '=IF(F10>0,"Buying comes out ahead","Renting comes out ahead")', None),
        ("be", "Buying pulls ahead in year", f'=IFERROR(MATCH(1,{RNG(P, 11, 7, 11, 36)},0),"Not within 30 yrs")', None),
    ])
    book.cf_cell(ws, "F10", "greaterThan", [0], MOSS)
    book.cf_cell(ws, "F10", "lessThan", [0], CLAY)
    book.kpi(ws, 15, 5, "Over your horizon", "=F11", None, span=3)
    book.line_chart(ws, "E19", Reference(pr, min_col=2, min_row=7, max_row=36),
                    [(pr, 9, 6, 36), (pr, 10, 6, 36)], "Net worth: buy vs rent", w=16, h=8.5,
                    colors=[OAK, MOSS], numfmt=book.cur0)
    book.build_start([
        ("Describe the home", "Enter price, down payment, mortgage rate and ownership costs."),
        ("Describe the rental", "Enter today's rent and how fast it rises."),
        ("Set your horizon", "How many years will you stay? Investments earn the return you set."),
        ("Read the verdict", "Compare net worth either way, and the year buying pulls ahead."),
    ], tips=[("Method", "Whichever path costs less each year invests the difference. The renter "
                        "also invests the down payment and closing costs on day one.")]
       + ([("Compounding", "The mortgage compounds semi-annually, as Canadian fixed-rate mortgages do.")] if ca else []))


# ------------------------------------------------------------------ loan compare
def _loan_compare(book):
    ws = book.sheet("Calculator", "Loan Comparison", "Up to four offers, side by side",
                    desc="Compare up to four loan offers on payment, interest, fees and true cost.",
                    widths=[30, 17, 17, 17, 17, 3, 16], ncols=10)
    offers = [("Credit union", 30000, 0.0649, 60, 0), ("Big bank", 30000, 0.0599, 60, 495),
              ("Dealer financing", 30000, 0.0399, 72, 895), ("Online lender", 30000, 0.0749, 48, 0)]
    nm = book.name.lower()
    ca_mort = book.region["key"] == "CA" and "mortgage" in nm and "variable" not in nm
    if "mortgage" in nm:
        offers = [("Current lender renewal", 412000, 0.0479, 264, 0), ("Big bank switch", 412000, 0.0449, 264, 250),
                  ("Credit union", 412000, 0.0459, 264, 0), ("Mortgage broker", 412000, 0.0429, 264, 600)]
    rate_expr = "((1+{c}9/2)^(1/6)-1)" if ca_mort else "{c}9/12"
    book.header(ws, 6, 2, ["", "Offer A", "Offer B", "Offer C", "Offer D"])
    ins = [("Lender", None), ("Loan amount", book.cur0), ("Interest rate (APR)", "0.00%"),
           ("Amortization left (months)" if "mortgage" in nm else "Term (months)", book.num), ("Upfront fees", book.cur0)]
    for i, (lab, fmt) in enumerate(ins):
        r = 7 + i
        book.label(ws, r, 2, lab)
        for j, off in enumerate(offers):
            book.inp(ws, r, 3 + j, off[i], fmt, align="right" if i else "center", bold=(i == 0))
    calc_rows = [("Monthly payment", "=IFERROR(PMT(" + rate_expr + ",{c}10,-{c}8),0)", book.cur),
                 ("Total of payments", "={c}12*{c}10", book.cur0),
                 ("Total interest", "={c}13-{c}8", book.cur0),
                 ("True cost (interest + fees)", "={c}14+{c}11", book.cur0),
                 ("Effective APR incl. fees", "=IFERROR(RATE({c}10,-{c}12,{c}8-{c}11)*12,0)", "0.00%"),
                 ("Extra cost vs cheapest", "={c}15-MIN($C$15:$F$15)", book.cur0)]
    for i, (lab, f, fmt) in enumerate(calc_rows):
        r = 12 + i
        book.label(ws, r, 2, lab, bold=(i == 3))
        for j in range(4):
            c = CL(3 + j)
            cell = book.calc(ws, r, 3 + j, f.replace("{c}", c), fmt, align="right", bold=(i == 3))
    book.cf_expr(ws, "C15:F15", "C15=MIN($C$15:$F$15)", MOSS, MOSS_TINT, True)
    book.cf_expr(ws, "C15:F15", "C15=MAX($C$15:$F$15)", CLAY, CLAY_TINT, True)
    book.cf_expr(ws, "C6:F6", "C15=MIN($C$15:$F$15)", MOSS, MOSS_TINT, True)
    book.label(ws, 19, 2, "Best offer", bold=True, serif=True)
    book.calc(ws, 19, 3, "=INDEX(C7:F7,MATCH(MIN(C15:F15),C15:F15,0))", bold=True, color=MOSS, size=12)
    book.note(ws, 20, 2, "Best = lowest true cost. A lower payment over a longer term can cost more."
                         + (" Payments use semi-annual compounding, as Canadian fixed-rate mortgages do." if ca_mort else ""))
    book.bar_chart(ws, "B22", Reference(ws, min_col=3, max_col=6, min_row=7), [],
                   "True cost: interest + fees", w=20, h=8.5, stacked=True, numfmt=book.cur0)
    ch = ws._charts[-1]
    s1 = Series(Reference(ws, min_col=3, max_col=6, min_row=14), title="Interest")
    s2 = Series(Reference(ws, min_col=3, max_col=6, min_row=11), title="Fees")
    ch.series.extend([s1, s2])
    book._color_series(ch, [OAK, CLAY])
    book.build_start([
        ("Gather offers", "Collect the amount, APR, term and any fees from each lender."),
        ("Enter them", "Type each offer into a column on the Calculator sheet."),
        ("Compare true cost", "Interest plus fees is the honest comparison. Moss marks the cheapest."),
        ("Check the payment", "Make sure the monthly payment also fits your budget."),
    ])


# ------------------------------------------------------------------ tax room
def _tax_room(book):
    if book.region["key"] == "CA":
        return _tax_room_ca(book)
    if book.region["key"] != "US":
        return _tax_room_us(book, generic=True)
    return _tax_room_us(book)


def _tax_room_ca(book):
    T = "TFSA Room"
    limits = {2009: 5000, 2010: 5000, 2011: 5000, 2012: 5000, 2013: 5500, 2014: 5500, 2015: 10000,
              2016: 5500, 2017: 5500, 2018: 5500, 2019: 6000, 2020: 6000, 2021: 6000, 2022: 6000,
              2023: 6500, 2024: 7000, 2025: 7000, 2026: 7000, 2027: 7000}
    ws = book.sheet(T, "TFSA Contribution Room", "Year by year, including withdrawals added back",
                    desc="TFSA room from 2009 to today: limits, contributions and withdrawals.",
                    widths=[9, 12, 11, 15, 15, 16, 16, 3, 30, 14], ncols=11)
    book.input_block(ws, 6, 9, [("Year you turned 18 (or became resident)", 2012, "0"),
                                ("Current year", 2027, "0")])
    ws.column_dimensions["I"].width = 36
    book.header(ws, 9, 2, ["Year", "Annual limit", "Eligible?", "Contributions", "Withdrawals",
                           "Room on Jan 1", "Room left"])
    rng = book.rng
    for i, (y, lim) in enumerate(limits.items()):
        r = 10 + i
        book.calc(ws, r, 2, y, "0", align="center")
        book.inp(ws, r, 3, lim, book.cur0)
        book.calc(ws, r, 4, f'=IF(AND(B{r}>=$J$6,B{r}<=$J$7),"Yes","—")', align="center")
        contrib = None
        wd = None
        if 2012 <= y <= 2026:
            contrib = round(lim * rng.uniform(0.3, 1.0), -2)
            wd = 2500 if y in (2020, 2024) else None
        book.inp(ws, r, 5, contrib, book.cur0)
        book.inp(ws, r, 6, wd, book.cur0)
        prev = "0" if i == 0 else f"H{r - 1}+F{r - 1}"
        book.calc(ws, r, 7, f'=IF(D{r}="Yes",C{r},0)+{prev}', book.cur0)
        book.calc(ws, r, 8, f"=G{r}-E{r}", book.cur0, bold=True)
    last = 10 + len(limits) - 1
    book.cf_cell(ws, f"H10:H{last}", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.label(ws, last + 1, 2, "EXAMPLE VALUES: update for the current year. Not official figures.", size=9, bold=True, color=CLAY)
    book.note(ws, last + 2, 2, "Annual limits are pre-filled as examples; confirm each year with the CRA. Withdrawals are "
                               "added back the following January. Over-contributions are taxed 1% "
                               "a month. Your CRA My Account has the official number.")
    ws.freeze_panes = "A10"
    book.kpi(ws, 11, 9, "TFSA room available now",
             f"=INDEX(G10:G{last},MATCH($J$7,B10:B{last},0))-INDEX(E10:E{last},MATCH($J$7,B10:B{last},0))",
             book.cur0)

    RS = "RRSP & FHSA"
    w2 = book.sheet(RS, "RRSP & FHSA Room", "Deduction limit and first-home savings room",
                    desc="RRSP deduction limit and FHSA room, with what you've contributed.",
                    widths=[40, 16, 3, 9, 15, 15, 15, 15], ncols=10)
    book.section(w2, 6, 2, "RRSP", 2)
    rr = book.input_block(w2, 7, 2, [
        ("Deduction limit on your Notice of Assessment", 18400, book.cur0),
        ("Earned income last year (for next year's estimate)", 92000, book.cur0),
        ("RRSP dollar limit (next year)", 33810, book.cur0),
        ("Pension adjustment (if you have a workplace plan)", 0, book.cur0),
        ("Contributed so far this year", 6000, book.cur0)])
    book.label(w2, 13, 2, "RRSP room remaining", bold=True)
    book.total(w2, 13, 3, "=C7-C11", book.cur0)
    book.label(w2, 14, 2, "Estimated new room added next year")
    book.calc(w2, 14, 3, "=MAX(0,MIN(C8*0.18,C9)-C10)", book.cur0)
    book.cf_cell(w2, "C13", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.note(w2, 15, 2, "Dollar limits change yearly; confirm on canada.ca. A $2,000 lifetime "
                         "over-contribution buffer applies.")
    book.section(w2, 17, 2, "FHSA", 2)
    book.input_block(w2, 18, 2, [("Year FHSA opened", 2024, "0")])
    book.header(w2, 6, 5, ["Year", "New room", "Carry-forward", "Contributed", "Room left"])
    for i in range(5):
        r = 7 + i
        book.calc(w2, r, 5, f"=$C$18+{i}", "0", align="center")
        prev_left = "0" if i == 0 else f"I{r - 1}"
        cum = "0" if i == 0 else f"SUM($H$7:H{r - 1})"
        book.calc(w2, r, 6, f"=MIN(8000,MAX(0,40000-{cum}))", book.cur0)
        book.calc(w2, r, 7, f"=MIN(8000,MAX(0,{prev_left}))", book.cur0)
        book.inp(w2, r, 8, [8000, 5000, 6000, None, None][i], book.cur0)
        book.calc(w2, r, 9, f"=MIN(F{r}+G{r},MAX(0,40000-{cum}))-H{r}", book.cur0, bold=True)
    book.cf_cell(w2, "I7:I11", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.note(w2, 12, 5, "$8,000 a year, $40,000 lifetime; up to $8,000 unused room carries forward.")
    book.label(w2, 20, 2, "FHSA lifetime room left", bold=True)
    book.total(w2, 20, 3, "=40000-SUM(H7:H11)", book.cur0)

    D = "Dashboard"
    wd = book.sheet(D, "Contribution Room", "Your registered-account room at a glance",
                    desc="Room left in each account, side by side.", widths=[26, 16, 16], ncols=8)
    book.header(wd, 6, 2, ["Account", "Room available"])
    rows = [("TFSA", f"={R(T, 9, 12)}"), ("RRSP", f"={R(RS, 3, 13)}"),
            ("FHSA (this year)", f"=INDEX({RNG(RS, 9, 7, 9, 11)},MATCH({R(T, 10, 7)},{RNG(RS, 5, 7, 5, 11)},0))")]
    for i, (lab, f) in enumerate(rows):
        book.calc(wd, 7 + i, 2, lab, bold=True)
        book.calc(wd, 7 + i, 3, f'=IFERROR({f[1:]},0)', book.cur0)
    book.cf_cell(wd, "C7:C9", "greaterThan", [0], MOSS)
    book.cf_cell(wd, "C7:C9", "lessThan", [0], CLAY)
    book.total(wd, 10, 2, "Total room")
    book.total(wd, 10, 3, "=SUM(C7:C9)", book.cur0)
    book.bar_chart(wd, "E6", Reference(wd, min_col=2, min_row=7, max_row=9), [(wd, 3, 6, 9)],
                   "Room available by account", w=15, h=8, colors=[MOSS])
    book.build_start([
        ("Set your start year", "On TFSA Room, enter the year you turned 18 or became a resident."),
        ("Enter history", "Add your TFSA contributions and withdrawals for each year."),
        ("Add RRSP & FHSA", "Copy your RRSP deduction limit from your Notice of Assessment and log "
                            "FHSA contributions."),
        ("Check the Dashboard", "See room left in every account before you contribute."),
    ])


def _tax_room_us(book, generic=False):
    L = "Limits"
    ws = book.sheet(L, "Contribution Limits Tracker", "How close you are to maxing each account",
                    desc="Annual limits, catch-up contributions and what's left to contribute.",
                    widths=[24, 13, 13, 11, 13, 14, 14, 14, 13], ncols=10)
    g = book.input_block(ws, 6, 2, [("Your age at year end", 52, book.num),
                                    ("Paychecks left this year", 18, book.num),
                                    ("Tax year", book.anchor.year, "0")])
    book.header(ws, 10, 2, ["Account", "Annual limit", "Catch-up", "Catch-up age", "Your limit",
                            "Contributed", "Remaining", "Per paycheck", "Status"])
    accts = [("401(k) / 403(b)", 24500, 8000, 50), ("IRA (Roth + Traditional)", 7500, 1100, 50),
             ("HSA (self-only)", 4400, 1000, 55), ("HSA (family)", 8750, 1000, 55),
             ("529 Plan (gift-tax exclusion)", 19000, 0, 0)]
    if generic:
        accts = [("Workplace retirement plan", 20000, 5000, 50), ("Personal retirement account", 7000, 1000, 50),
                 ("Tax-free savings account", 6000, 0, 0), ("Health savings account", 4000, 1000, 55),
                 ("Education savings", 5000, 0, 0)]
    LOG = "Contributions"
    for i in range(8):
        r = 11 + i
        a = accts[i] if i < len(accts) else (None,) * 4
        book.inp(ws, r, 2, a[0])
        book.inp(ws, r, 3, a[1], book.cur0)
        book.inp(ws, r, 4, a[2], book.cur0)
        book.inp(ws, r, 5, a[3], book.num, align="center")
        book.calc(ws, r, 6, f'=IF(B{r}="","",C{r}+IF(AND(E{r}>0,$C$6>=E{r}),D{r},0))', book.cur0)
        book.calc(ws, r, 7, f'=IF(B{r}="","",SUMIFS({RNG(LOG, 4, 7, 4, 306)},{RNG(LOG, 3, 7, 3, 306)},B{r}))',
                  book.cur0)
        book.calc(ws, r, 8, f'=IF(B{r}="","",F{r}-G{r})', book.cur0, bold=True)
        book.calc(ws, r, 9, f'=IF(B{r}="","",IF($C$7<=0,"",MAX(0,H{r})/$C$7))', book.cur0)
        book.calc(ws, r, 10, f'=IF(B{r}="","",IF(H{r}<0,"Over",IF(H{r}=0,"Maxed","On track")))',
                  align="center")
    book.cf_status(ws, "J11:J18", "$J11", good=("Maxed", "On track"), bad=("Over",))
    book.label(ws, 21, 2, "EXAMPLE VALUES: update for the current year. Not official figures.", size=9, bold=True, color=CLAY)
    book.note(ws, 20, 2, "Limits are example placeholders; confirm with your tax authority each year. Some plans have a "
                         "higher catch-up; HSA limits depend on coverage. Edit any shaded figure.")
    lw = book.sheet(LOG, "Contributions", "Log each contribution by account",
                    desc="Log contributions; totals flow to Limits.", widths=[14, 28, 14, 30], ncols=6)
    book.header(lw, 6, 2, ["Date", "Account", "Amount", "Note"])
    rng = book.rng
    rows = []
    for m in range(6):
        d = dt.date(book.anchor.year, m + 1, 15)
        rows.append((d, accts[0][0], 1000.0))
        if m % 2 == 0:
            rows.append((d, accts[2][0], 350.0))
    rows.append((dt.date(book.anchor.year, 4, 1), accts[1][0], 3500.0))
    rows.sort()
    for i in range(300):
        r = 7 + i
        row = rows[i] if i < len(rows) else (None, None, None)
        book.inp(lw, r, 2, row[0], book.date)
        book.inp(lw, r, 3, row[1])
        book.inp(lw, r, 4, row[2], book.cur)
        book.inp(lw, r, 5)
    book.dv_list(lw, "C7:C306", RNG(L, 2, 11, 2, 18))
    lw.freeze_panes = "A7"
    book.bar_chart(ws, "B23", Reference(ws, min_col=2, min_row=11, max_row=10 + len(accts)),
                   [(ws, 7, 10, 10 + len(accts)), (ws, 8, 10, 10 + len(accts))],
                   "Contributed vs remaining", w=22, h=8, horizontal=True, stacked=True,
                   colors=[MOSS, "DCD5C7"], numfmt=book.cur0)
    book.build_start([
        ("Check the limits", "Confirm this year's limits on the Limits sheet (they change yearly)."),
        ("Enter your age", "Catch-up contributions switch on automatically at the right age."),
        ("Log contributions", "Add each contribution on the Contributions sheet."),
        ("Pace yourself", "'Per paycheck' tells you what to contribute to max out by December."),
    ])


# ------------------------------------------------------------------ paycheck
def _paycheck(book):
    ca = book.region["key"] == "CA"
    word = "Paycheque" if ca else "Paycheck"
    ws = _calc_sheet(book, f"{word} Calculator", "From gross salary to take-home pay",
                     "Estimate take-home pay per pay period from your salary and deductions.")
    a, end = _inputs(book, ws, [
        ("sal", "Annual gross salary", 85000, book.cur0),
        ("freq", "Pay frequency", "Bi-weekly", None, ["Weekly", "Bi-weekly", "Semi-monthly", "Monthly"]),
        ("ret", ("RRSP / pension" if ca else "401(k)" if book.region["key"] == "US" else "Retirement") + " contribution (% of pay)", 0.05, "0.0%"),
        ("pre", "Other pre-tax deductions per pay", 45 if not ca else 0, book.cur),
        ("post", "After-tax deductions per pay", 25, book.cur),
        ("sub", ("Provincial" if ca else "State" if book.region["key"] == "US" else "Regional") + " tax (effective rate, est.)", 0.055 if ca else 0.045,
         "0.0%"),
    ])
    B = "Tax Tables"
    tb = book.sheet(B, "Tax Tables", "Edit these when rates change",
                    desc="Federal brackets and payroll rates used by the calculator. Editable.",
                    widths=[34, 16, 12, 12, 3, 40, 16], ncols=9)
    if ca:
        brackets = [(0, 0.14), (58523, 0.205), (117045, 0.26), (181440, 0.29), (258482, 0.33)]
        payroll = [("Basic personal amount", 16452, book.cur0),
                   ("CPP rate", 0.0595, "0.00%"), ("CPP basic exemption", 3500, book.cur0),
                   ("CPP max pensionable earnings (YMPE)", 74600, book.cur0),
                   ("CPP2 rate", 0.04, "0.00%"), ("CPP2 upper limit (YAMPE)", 85000, book.cur0),
                   ("EI rate", 0.0163, "0.00%"), ("EI max insurable earnings", 68900, book.cur0)]
        src = "Example federal figures; confirm at canada.ca."
    else:
        brackets = [(0, 0.10), (12400, 0.12), (50400, 0.22), (105700, 0.24), (201775, 0.32),
                    (256225, 0.35), (640600, 0.37)]
        payroll = [("Standard deduction", 16100, book.cur0),
                   ("Social Security rate", 0.062, "0.00%"), ("Social Security wage base", 184500, book.cur0),
                   ("Medicare rate", 0.0145, "0.00%"),
                   ("Additional Medicare rate", 0.009, "0.00%"), ("Additional Medicare threshold", 200000, book.cur0)]
        src = "Example single-filer figures; confirm with your tax authority and edit for your filing status."
        if book.region["key"] != "US":
            brackets = [(0, 0.10), (15000, 0.20), (50000, 0.30), (120000, 0.40)]
            payroll = [("Standard deduction", 12000, book.cur0),
                       ("Social Security rate", 0.06, "0.00%"), ("Social Security wage base", 150000, book.cur0),
                       ("Medicare rate", 0.015, "0.00%"),
                       ("Additional Medicare rate", 0.0, "0.00%"), ("Additional Medicare threshold", 1000000, book.cur0)]
            src = "Generic example brackets; replace with your country's figures."
    book.label(tb, 4, 6, "EXAMPLE VALUES: update for the current year. Not official figures.", size=9, bold=True, color=CLAY)
    book.header(tb, 6, 2, ["Taxable income over", "Rate", "Rate step"])
    for i, (lo, rt) in enumerate(brackets):
        r = 7 + i
        book.inp(tb, r, 2, lo, book.cur0)
        book.inp(tb, r, 3, rt, "0.0%")
        book.calc(tb, r, 4, f"=C{r}" if i == 0 else f"=C{r}-C{r - 1}", "0.0%")
    bN = 6 + len(brackets)
    book.note(tb, bN + 1, 2, src)
    book.header(tb, 6, 7, ["Payroll & credits", "Value"])
    pv = {}
    for i, (lab, v, fmt) in enumerate(payroll):
        r = 7 + i
        disp = lab
        if not ca and book.region["key"] != "US":
            disp = (lab.replace("Social Security", "Social insurance").replace("Additional Medicare", "Extra levy")
                    .replace("Medicare", "Health levy").replace("Standard deduction", "Personal allowance"))
        book.label(tb, r, 7, disp)
        book.inp(tb, r, 8, v, fmt)
        pv[lab] = R(B, 8, r)
    tb.column_dimensions["G"].width = 38
    tb.column_dimensions["H"].width = 14

    per = f'IF({a["freq"]}="Weekly",52,IF({a["freq"]}="Bi-weekly",26,IF({a["freq"]}="Semi-monthly",24,12)))'
    lo, rt, st = RNG(B, 2, 7, 2, bN), RNG(B, 3, 7, 3, bN), RNG(B, 4, 7, 4, bN)
    # annual figures in column G (annual) and F (per pay)
    book.section(ws, 6, 5, "Take-home", 3)
    book.header(ws, 7, 5, ["", "Per pay", "Per year"])
    rows = [("Pay periods per year", None, f"={per}", book.num),
            ("Gross pay", "=G9/$G$8", f"={a['sal']}", book.cur),
            ("Retirement contribution", "=G10/$G$8", f"={a['sal']}*{a['ret']}", book.cur),
            ("Other pre-tax deductions", "=G11/$G$8", f"={a['pre']}*$G$8", book.cur)]
    if ca:
        taxable = "MAX(0,G9-G10-G11)"
        fed = (f"=MAX(0,SUMPRODUCT(({taxable}>{lo})*({taxable}-{lo})*{st})-{pv['Basic personal amount']}*"
               f"INDEX({rt},1))")
        payroll_f = (f"=MAX(0,MIN(G9,{pv['CPP max pensionable earnings (YMPE)']})-{pv['CPP basic exemption']})"
                     f"*{pv['CPP rate']}+MAX(0,MIN(G9,{pv['CPP2 upper limit (YAMPE)']})-"
                     f"{pv['CPP max pensionable earnings (YMPE)']})*{pv['CPP2 rate']}"
                     f"+MIN(G9,{pv['EI max insurable earnings']})*{pv['EI rate']}")
        plabel, slabel = "CPP & EI", "Provincial tax (est.)"
    else:
        taxable = f"MAX(0,G9-G10-G11-{pv['Standard deduction']})"
        fed = f"=SUMPRODUCT(({taxable}>{lo})*({taxable}-{lo})*{st})"
        payroll_f = (f"=MIN(G9-G11,{pv['Social Security wage base']})*{pv['Social Security rate']}"
                     f"+(G9-G11)*{pv['Medicare rate']}+MAX(0,G9-{pv['Additional Medicare threshold']})*"
                     f"{pv['Additional Medicare rate']}")
        plabel, slabel = "Social Security & Medicare", "State tax (est.)"
        if book.region["key"] != "US":
            plabel, slabel = "Social insurance & levies", "Regional tax (est.)"
    rows += [("Federal income tax", "=G12/$G$8", fed, book.cur),
             (slabel, "=G13/$G$8", f"=MAX(0,G9-G10-G11)*{a['sub']}", book.cur),
             (plabel, "=G14/$G$8", payroll_f, book.cur),
             ("After-tax deductions", "=G15/$G$8", f"={a['post']}*$G$8", book.cur),
             ("Take-home pay", "=G16/$G$8", "=G9-SUM(G10:G15)", book.cur)]
    for i, (lab, fp, fa, fmt) in enumerate(rows):
        r = 8 + i
        last = i == len(rows) - 1
        book.label(ws, r, 5, lab, bold=last, serif=last)
        if fp:
            (book.total if last else book.calc)(ws, r, 6, fp, fmt)
        (book.total if last else book.calc)(ws, r, 7, fa, fmt)
    book.cf_cell(ws, "F16:G16", "greaterThan", [0], MOSS)
    book.label(ws, 18, 5, "Effective tax rate (all taxes)")
    book.calc(ws, 18, 7, "=IF(G9=0,0,SUM(G12:G14)/G9)", book.pct)
    book.label(ws, 19, 5, "Federal marginal rate")
    book.calc(ws, 19, 7, f"=INDEX({rt},MATCH({taxable.replace('G9', '$G$9')},{lo},1))", book.pct)
    book.kpi(ws, 15, 2, "Take-home per pay", "=F16", book.cur, span=1)
    book.note(ws, 17, 2, "Estimates for planning; your pay stub is the final word. Credits and other "
                         "deductions vary.")
    # where it goes (for chart)
    book.header(ws, 22, 5, ["Where your pay goes", "", "Per year"])
    parts = [("Take-home", "=G16"), ("Federal tax", "=G12"), (slabel.replace(" (est.)", ""), "=G13"),
             (plabel, "=G14"), ("Retirement", "=G10"), ("Other deductions", "=G11+G15")]
    for i, (lab, f) in enumerate(parts):
        book.calc(ws, 23 + i, 5, lab)
        book.calc(ws, 23 + i, 7, f, book.cur0)
    book.pie_chart(ws, "B20", Reference(ws, min_col=5, min_row=23, max_row=28),
                   Reference(ws, min_col=7, min_row=22, max_row=28), "Where your gross pay goes",
                   w=9.5, h=8.5, n=6)
    book.build_start([
        ("Enter your salary", "Type your annual gross salary and pick your pay frequency."),
        ("Add deductions", "Enter retirement contributions and any other deductions."),
        ("Check tax tables", "Tax Tables holds this year's brackets and payroll rates. Update yearly."),
        ("Read take-home", "See net pay per paycheque and per year, and where every dollar goes."
         if ca else "See net pay per paycheck and per year, and where every dollar goes."),
    ])


# ------------------------------------------------------------------ savings rate
def _savings_rate(book):
    ws = book.sheet("Savings Rate", "Savings Rate Tracker", "The one number that predicts financial "
                    "independence", desc="Monthly income and savings, your savings rate, and what it "
                                         "means for years to financial independence.",
                    widths=[12, 16, 16, 13, 12, 3, 14, 16, 16], ncols=10)
    book.input_block(ws, 6, 7, [("Target savings rate", 0.25, book.pct0)])
    ws.column_dimensions["G"].width = 22
    book.header(ws, 8, 2, ["Month", "Take-home income", "Saved & invested", "Savings rate", "Status"])
    rng = book.rng
    for m in range(12):
        r = 9 + m
        book.calc(ws, r, 2, f"=DATE({book.anchor.year},{m + 1},1)", book.mon, align="center")
        inc = round(6200 * rng.uniform(0.95, 1.08), -1) if m < 9 else None
        sv = round(inc * rng.uniform(0.14, 0.34), -1) if inc else None
        book.inp(ws, r, 3, inc, book.cur0)
        book.inp(ws, r, 4, sv, book.cur0)
        book.calc(ws, r, 5, f'=IF(OR(C{r}="",C{r}=0),"",D{r}/C{r})', book.pct, align="center")
        book.calc(ws, r, 6, f'=IF(E{r}="","",IF(E{r}>=$H$6,"On track","Below"))', align="center")
    book.cf_status(ws, "F9:F20", "$F9", bad=("Below",))
    book.total(ws, 21, 2, "Year")
    book.total(ws, 21, 3, "=SUM(C9:C20)", book.cur0)
    book.total(ws, 21, 4, "=SUM(D9:D20)", book.cur0)
    book.total(ws, 21, 5, "=IF(C21=0,0,D21/C21)", book.pct)
    book.kpi(ws, 8, 7, "Your savings rate (YTD)", "=E21", book.pct, span=2)
    book.kpi(ws, 11, 7, "Saved this year", "=D21", book.cur0, span=2)
    book.cf_expr(ws, "G9", "$E$21>=$H$6", MOSS)
    book.cf_expr(ws, "G9", "$E$21<$H$6", CLAY)
    book.bar_chart(ws, "B24", Reference(ws, min_col=2, min_row=9, max_row=20), [(ws, 5, 8, 20)],
                   "Savings rate by month", w=14, h=7.5, colors=[MOSS], numfmt="0%")
    # years to FI table
    book.section(ws, 14, 7, "Savings rate → years to FI", 3)
    book.input_block(ws, 15, 7, [("Real return", 0.05, "0.0%"), ("Withdrawal rate", 0.04, "0.0%")])
    book.header(ws, 18, 7, ["Savings rate", "Years to FI"])
    for i, s in enumerate([0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70]):
        r = 19 + i
        book.calc(ws, r, 7, s, book.pct0, align="center")
        book.calc(ws, r, 8, f"=NPER($H$15,-G{r},0,(1-G{r})/$H$16)", book.num1, align="center")
    book.cf_expr(ws, "G19:H28", "ABS($G19-$E$21)<0.05", MOSS, MOSS_TINT, True)
    book.note(ws, 29, 7, "Starting from zero; highlighted row is closest to your rate.")
    ws.freeze_panes = "A9"
    book.build_start([
        ("Set a target", "Pick the savings rate you're aiming for (20–30% is a strong start)."),
        ("Log each month", "Enter take-home income and everything you saved or invested."),
        ("Watch the rate", "Moss months beat your target; Clay months fell short."),
        ("See what it means", "The table shows roughly how many years to financial independence "
                              "at each savings rate."),
    ])
