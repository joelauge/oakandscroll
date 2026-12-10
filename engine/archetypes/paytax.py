"""Paycheck & tax calculator family, all driven by the editable TaxModel tables.

Variants (params.variant): standard (default), overtime, bonus, raise, hourly-to-salary,
net_to_gross, marginal_rate, refund, self_employed, capital_gains, offer_compare,
w2_vs_1099 / t4_vs_contract, childcare_vs_work.
"""
from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R, RNG, Reference
from archetypes.calculator import _calc_sheet, _inputs, _results
from archetypes.taxmodel import TaxModel

FREQS = ["Weekly", "Bi-weekly", "Semi-monthly", "Monthly"]


def _per(freq_ref):
    return f'IF({freq_ref}="Weekly",52,IF({freq_ref}="Bi-weekly",26,IF({freq_ref}="Semi-monthly",24,12)))'


def _words(book):
    ca, us = book.region["key"] == "CA", book.region["key"] == "US"
    return {
        "pay": "Paycheque" if ca else "Paycheck",
        "ret": "RRSP / pension" if ca else "401(k)" if us else "Retirement",
        "sub": "Provincial" if ca else "State" if us else "Regional",
        "payroll": ("CPP / QPP, EI & QPIP" if ca else "Social Security & Medicare" if us else
                    "Social insurance & levies"),
        "se": "CPP / QPP (both halves)" if ca else "Self-employment tax" if us else "Social insurance (both halves)",
    }


def stack(book, tm, ws, col, r0, gross, ret_pct=None, pre=None, post=None, local=None):
    """Annual take-home rows in one column. Returns {key: absolute ref}."""
    L = CL(col)
    rows = {}
    r = r0

    def put(key, f, bold=False, total=False):
        nonlocal r
        cell = (book.total if total else book.calc)(ws, r, col, f, book.cur0)
        if bold and not total:
            cell.font = cell.font.copy(bold=True)
        rows[key] = f"${L}${r}"
        r += 1

    put("gross", f"={gross}")
    put("ret", f"={rows['gross']}*{ret_pct}" if ret_pct else "=0")
    put("pre", f"={pre}" if pre else "=0")
    put("taxable", f"=MAX(0,{rows['gross']}-{rows['ret']}-{rows['pre']})")
    put("fed", "=" + tm.fed(rows["taxable"]))
    put("sub", "=" + tm.sub(rows["taxable"]))
    put("payroll", "=" + tm.payroll(rows["gross"]))
    put("local", f"={rows['taxable']}*{local}" if local else "=0")
    put("post", f"={post}" if post else "=0")
    put("net", f"={rows['gross']}-{rows['ret']}-{rows['pre']}-{rows['fed']}-{rows['sub']}-{rows['payroll']}"
               f"-{rows['local']}-{rows['post']}", total=True)
    rows["_end"] = r
    return rows


def stack_labels(book, ws, col, r0, w, local=True):
    labs = ["Gross pay", f"{w['ret']} contribution", "Other pre-tax deductions", "Taxable income",
            "Federal income tax", f"{w['sub']} income tax", w["payroll"],
            "Local income tax" if local else "Local income tax (n/a)", "After-tax deductions", "Take-home pay"]
    for i, lab in enumerate(labs):
        book.label(ws, r0 + i, col, lab, bold=(i == len(labs) - 1), serif=(i == len(labs) - 1))


def _juris_input(tm, default=None):
    return ("juris", tm.sub_word, default or tm.default, None, tm.hdr)


def build(book):
    v = str(book.params.get("variant") or "").lower().replace("-", "_")
    fn = {"overtime": _overtime, "bonus": _bonus, "raise": _raise, "hourly_to_salary": _hourly,
          "net_to_gross": _net_to_gross, "marginal_rate": _marginal, "refund": _refund,
          "self_employed": _self_employed, "capital_gains": _capital_gains, "offer_compare": _offers,
          "w2_vs_1099": _contract, "t4_vs_contract": _contract, "childcare_vs_work": _childcare}.get(v, _standard)
    return fn(book)


def _tm(book):
    return TaxModel(book, book.params.get("jurisdiction"))


def _start(book, w, extra=None):
    steps = extra or []
    base = [("Check the Tax Tables", "Tax Tables holds the federal brackets, payroll rates and a column for each "
                                     f"{'province' if book.region['key'] == 'CA' else 'state'}. They are example "
                                     "values: update them each year."),
            ("Read the result", "Results recalculate instantly. Estimates for planning; "
                                "your pay stub is the final word.")]
    book.build_start((steps + base)[:4])


# ------------------------------------------------------------------ standard take-home
def _standard(book):
    w = _words(book)
    ws = _calc_sheet(book, f"{w['pay']} Calculator", "From gross salary to take-home pay",
                     "Take-home pay per pay period and per year from salary, deductions and tax tables.")
    tm = None
    rows = [("sal", "Annual gross salary", 85000, book.cur0),
            ("freq", "Pay frequency", "Bi-weekly", None, FREQS),
            ("ret", f"{w['ret']} contribution (% of pay)", 0.05, "0.0%"),
            ("pre", "Other pre-tax deductions per pay", 0 if book.region["key"] == "CA" else 45, book.cur),
            ("post", "After-tax deductions per pay", 25, book.cur)]
    tm = _tm(book)
    rows.insert(1, _juris_input(tm))
    if book.region["key"] == "US":
        rows.append(("local", "Local / city income tax rate", 0.0, "0.00%"))
    a, end = _inputs(book, ws, rows)
    tm.bind("'Calculator'!" + a["juris"])
    book.section(ws, 6, 5, "Take-home", 3)
    book.header(ws, 7, 5, ["", "Per pay", "Per year"])
    book.label(ws, 8, 5, "Pay periods per year")
    book.calc(ws, 8, 7, f"={_per(a['freq'])}", book.num)
    st = stack(book, tm, ws, 7, 9, a["sal"], a["ret"], f"{a['pre']}*$G$8", f"{a['post']}*$G$8", a.get("local"))
    stack_labels(book, ws, 5, 9, w, local="local" in a)
    for r in range(9, st["_end"]):
        if r == 12:
            continue
        (book.total if r == st["_end"] - 1 else book.calc)(ws, r, 6, f"=G{r}/$G$8", book.cur)
    net_r = st["_end"] - 1
    book.cf_cell(ws, f"F{net_r}:G{net_r}", "greaterThan", [0], MOSS)
    r = net_r + 2
    book.label(ws, r, 5, "Effective rate (all taxes & payroll)")
    book.calc(ws, r, 7, "=IF(G9=0,0,(G13+G14+G15+G16)/G9)", book.pct)
    book.label(ws, r + 1, 5, "Combined marginal income-tax rate")
    book.calc(ws, r + 1, 7, f"=(({tm.income_tax('($G$12+100)')})-({tm.income_tax('$G$12')}))/100", book.pct)
    book.kpi(ws, end + 2, 2, f"Take-home per {w['pay'].lower()}", f"=F{net_r}", book.cur, span=1)
    book.note(ws, end + 5, 2, "Estimates for planning; your pay stub is the final word. Credits other than the basic "
                              "amounts are not modelled.")
    pr = r + 4
    book.header(ws, pr, 5, ["Where your pay goes", "", "Per year"])
    parts = [("Take-home", f"=G{net_r}"), ("Federal tax", "=G13"), (f"{w['sub']} tax", "=G14"),
             (w["payroll"], "=G15"), ("Retirement", "=G10"), ("Other deductions", "=G11+G16+G17")]
    for i, (lab, f) in enumerate(parts):
        book.calc(ws, pr + 1 + i, 5, lab)
        book.calc(ws, pr + 1 + i, 7, f, book.cur0)
    book.pie_chart(ws, f"B{end + 8}", Reference(ws, min_col=5, min_row=pr + 1, max_row=pr + 6),
                   Reference(ws, min_col=7, min_row=pr, max_row=pr + 6), "Where your gross pay goes",
                   w=9.5, h=8.5, n=6)
    if str(book.params.get("jurisdiction") or "").endswith("-ALL") and len(tm.names) > 1:
        _compare_all(book, tm, w, "$G$12", "$G$9", "'Calculator'!" + a["juris"])
    _start(book, w, [("Enter your salary", f"Type your annual gross salary, pick your {tm.sub_word.lower()} "
                                           "and pay frequency."),
                     ("Add deductions", "Enter retirement contributions and any other deductions.")])


# ------------------------------------------------------------------ overtime
def _overtime(book):
    w = _words(book)
    ws = _calc_sheet(book, "Overtime Pay Calculator", "What extra hours add to gross and take-home pay",
                     "Gross and take-home pay per pay period with and without overtime hours.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("rate", "Regular hourly rate", 28.0, book.cur),
        _juris_input(tm),
        ("freq", "Pay frequency", "Bi-weekly", None, FREQS),
        ("hrs", "Regular hours per week", 40, book.num1),
        ("ot", "Overtime hours per week", 6, book.num1),
        ("mult", "Overtime multiplier", 1.5, '0.00"x"'),
        ("dt", "Double-time hours per week", 0, book.num1),
        ("weeks", "Weeks with overtime per year", 52, book.num),
        ("ret", f"{w['ret']} contribution (% of pay)", 0.04, "0.0%"),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    book.section(ws, 6, 5, "Per year", 3)
    book.header(ws, 7, 5, ["", "Without overtime", "With overtime"])
    reg = f"{a['rate']}*{a['hrs']}*52"
    otp = f"{a['rate']}*({a['ot']}*{a['mult']}+{a['dt']}*2)*{a['weeks']}"
    s1 = stack(book, tm, ws, 6, 8, reg, a["ret"])
    s2 = stack(book, tm, ws, 7, 8, f"{reg}+{otp}", a["ret"])
    stack_labels(book, ws, 5, 8, w, local=False)
    r = s1["_end"] + 1
    book.label(ws, r, 5, "Pay periods per year")
    book.calc(ws, r, 7, f"={_per(a['freq'])}", book.num)
    per = f"$G${r}"
    res = [("Overtime gross per year", f"={s2['gross']}-{s1['gross']}", book.cur0),
           ("Overtime take-home per year", f"={s2['net']}-{s1['net']}", book.cur0),
           ("Share of overtime you keep", f"=IF(G{r + 1}=0,0,G{r + 2}/G{r + 1})", book.pct),
           ("Take-home per pay, without overtime", f"={s1['net']}/{per}", book.cur),
           ("Take-home per pay, with overtime", f"={s2['net']}/{per}", book.cur),
           ("Overtime hourly rate", f"={a['rate']}*{a['mult']}", book.cur)]
    for i, (lab, f, fmt) in enumerate(res):
        book.label(ws, r + 1 + i, 5, lab, bold=i in (1, 4))
        book.calc(ws, r + 1 + i, 7, f, fmt, bold=i in (1, 4))
    book.kpi(ws, end + 2, 2, "Extra take-home per pay", f"=G{r + 5}-G{r + 4}", book.cur, span=1)
    book.note(ws, end + 5, 2, "Overtime is taxed like any other pay; withholding may look higher on a single "
                              "cheque, but the annual tax is what's shown here.")
    _start(book, w, [("Enter your hours", "Type your hourly rate, regular hours and overtime hours per week."),
                     ("Set the multiplier", "1.5x is time-and-a-half; add any double-time hours.")])


# ------------------------------------------------------------------ bonus
def _bonus(book):
    w = _words(book)
    ws = _calc_sheet(book, "Bonus Tax Calculator", "How much of your bonus you actually keep",
                     "Tax on a bonus at your marginal rate, the net amount, and the effect of sheltering part of it.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("sal", "Annual salary (before the bonus)", 90000, book.cur0),
        _juris_input(tm),
        ("bonus", "Bonus amount (gross)", 10000, book.cur0),
        ("shelter", f"Share of bonus sent to {w['ret']}", 0.0, "0%"),
        ("ret", f"{w['ret']} contribution on salary (%)", 0.04, "0.0%"),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    book.section(ws, 6, 5, "Per year", 3)
    book.header(ws, 7, 5, ["", "Salary only", "Salary + bonus"])
    s1 = stack(book, tm, ws, 6, 8, a["sal"], a["ret"])
    s2 = stack(book, tm, ws, 7, 8, f"{a['sal']}+{a['bonus']}", None,
               f"{a['sal']}*{a['ret']}+{a['bonus']}*{a['shelter']}")
    stack_labels(book, ws, 5, 8, w, local=False)
    book.label(ws, 9, 5, f"{w['ret']} (salary share)")
    book.label(ws, 10, 5, f"{w['ret']} + sheltered bonus")
    r = s1["_end"] + 1
    res = [("Bonus, gross", f"={a['bonus']}", book.cur0),
           ("Sheltered in retirement account", f"={a['bonus']}*{a['shelter']}", book.cur0),
           ("Extra income tax & payroll on the bonus",
            f"=({s2['fed']}+{s2['sub']}+{s2['payroll']})-({s1['fed']}+{s1['sub']}+{s1['payroll']})", book.cur0),
           ("Bonus cash you keep", f"={s2['net']}-{s1['net']}", book.cur0),
           ("Effective tax rate on the bonus", f"=IF(G{r + 1}=0,0,G{r + 3}/G{r + 1})", book.pct)]
    for i, (lab, f, fmt) in enumerate(res):
        book.label(ws, r + i + 1, 5, lab, bold=i == 3)
        book.calc(ws, r + i + 1, 7, f, fmt, bold=i == 3)
    if book.region["key"] == "US":
        book.label(ws, r + 7, 5, "Flat supplemental withholding on the bonus")
        book.calc(ws, r + 7, 7, f"={a['bonus']}*{R(tm.S, 8, tm.P['Supplemental (bonus) flat withholding'])}",
                  book.cur0)
        book.note(ws, r + 8, 5, "Employers often withhold a flat 22% federal on bonuses; the true tax is "
                                "settled when you file.")
    book.kpi(ws, end + 2, 2, "Bonus cash you keep", f"=G{r + 4}", book.cur0, span=1)
    _start(book, w, [("Enter salary and bonus", "Type your salary and the bonus amount."),
                     ("Try sheltering", f"Send part of the bonus to your {w['ret']} and watch the tax drop.")])


# ------------------------------------------------------------------ raise
def _raise(book):
    w = _words(book)
    ws = _calc_sheet(book, "Raise Calculator", "What a raise really adds to each paycheque" if w["pay"] ==
                     "Paycheque" else "What a raise really adds to each paycheck",
                     "Take-home pay before and after a raise, per pay and per year.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("sal", "Current annual salary", 72000, book.cur0),
        _juris_input(tm),
        ("pct", "Raise (%)", 0.05, "0.0%"),
        ("amt", "Or raise amount (overrides %)", None, book.cur0),
        ("freq", "Pay frequency", "Bi-weekly", None, FREQS),
        ("ret", f"{w['ret']} contribution (% of pay)", 0.05, "0.0%"),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    book.section(ws, 6, 5, "Per year", 3)
    book.header(ws, 7, 5, ["", "Current", "After raise"])
    new = f"({a['sal']}+IF(ISNUMBER({a['amt']}),{a['amt']},{a['sal']}*{a['pct']}))"
    s1 = stack(book, tm, ws, 6, 8, a["sal"], a["ret"])
    s2 = stack(book, tm, ws, 7, 8, new, a["ret"])
    stack_labels(book, ws, 5, 8, w, local=False)
    r = s1["_end"] + 1
    book.label(ws, r, 5, "Pay periods per year")
    book.calc(ws, r, 7, f"={_per(a['freq'])}", book.num)
    res = [("Raise, gross per year", f"={s2['gross']}-{s1['gross']}", book.cur0),
           ("Raise, take-home per year", f"={s2['net']}-{s1['net']}", book.cur0),
           ("Take-home per pay, current", f"={s1['net']}/G{r}", book.cur),
           ("Take-home per pay, after raise", f"={s2['net']}/G{r}", book.cur),
           ("Extra take-home per pay", f"=G{r + 4}-G{r + 3}", book.cur),
           ("Share of the raise you keep", f"=IF(G{r + 1}=0,0,G{r + 2}/G{r + 1})", book.pct)]
    for i, (lab, f, fmt) in enumerate(res):
        book.label(ws, r + 1 + i, 5, lab, bold=i == 4)
        book.calc(ws, r + 1 + i, 7, f, fmt, bold=i == 4)
    book.kpi(ws, end + 2, 2, "Extra take-home per pay", f"=G{r + 5}", book.cur, span=1)
    _start(book, w, [("Enter your salary", "Type your current salary and the raise as % or a dollar amount."),
                     ("Compare", "See take-home before and after, per pay and per year.")])


# ------------------------------------------------------------------ hourly to salary
def _hourly(book):
    w = _words(book)
    ws = _calc_sheet(book, "Hourly to Salary Calculator", "Hourly, weekly, monthly and annual pay, before and "
                     "after tax", "Converts an hourly wage to every pay period, gross and after tax.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("rate", "Hourly rate", 25.0, book.cur),
        _juris_input(tm),
        ("hrs", "Hours per week", 37.5, book.num1),
        ("weeks", "Paid weeks per year", 52, book.num),
        ("ret", f"{w['ret']} contribution (% of pay)", 0.0, "0.0%"),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    book.section(ws, 6, 5, "Annual", 3)
    st = stack(book, tm, ws, 7, 8, f"{a['rate']}*{a['hrs']}*{a['weeks']}", a["ret"])
    stack_labels(book, ws, 5, 8, w, local=False)
    r = st["_end"] + 1
    book.header(ws, r, 5, ["Period", "Gross", "After tax"])
    periods = [("Hourly", f"1/({a['hrs']}*{a['weeks']})"), ("Daily (5-day week)", f"1/({a['weeks']}*5)"),
               ("Weekly", f"1/{a['weeks']}"), ("Bi-weekly", "1/26"), ("Semi-monthly", "1/24"),
               ("Monthly", "1/12"), ("Annual", "1")]
    for i, (lab, f) in enumerate(periods):
        rr = r + 1 + i
        book.calc(ws, rr, 5, lab, bold=lab in ("Monthly", "Annual"))
        book.calc(ws, rr, 6, f"={st['gross']}*{f}", book.cur)
        book.calc(ws, rr, 7, f"={st['net']}*{f}", book.cur, bold=True)
    book.kpi(ws, end + 2, 2, "Annual salary equivalent", f"={st['gross']}", book.cur0, span=1)
    _start(book, w, [("Enter your wage", "Type your hourly rate, weekly hours and paid weeks."),
                     ("Read the table", "Every pay period, gross and after tax.")])


# ------------------------------------------------------------------ net to gross
def _net_to_gross(book):
    w = _words(book)
    ws = _calc_sheet(book, "Reverse " + w["pay"] + " Calculator", "The gross salary you need for the take-home "
                     "you want", "Works backward from a take-home target to the gross salary required.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("target", "Take-home you need (per pay)", 2600, book.cur),
        _juris_input(tm),
        ("freq", "Pay frequency", "Bi-weekly", None, FREQS),
        ("ret", f"{w['ret']} contribution (% of pay)", 0.05, "0.0%"),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    T = "Solver"
    sv = book.sheet(T, "Gross-to-Net Table", "Take-home at every salary step; the calculator interpolates",
                    desc="Take-home pay for gross salaries from 0 to 600,000 in 1,500 steps.",
                    widths=[14, 14, 14, 14, 14, 14, 14, 14], ncols=10)
    book.header(sv, 6, 2, ["Gross", "Retirement", "Taxable", "Federal", w["sub"], "Payroll", "Take-home"])
    n = 401
    for i in range(n):
        r = 7 + i
        book.calc(sv, r, 2, i * 1500, book.cur0)
        book.calc(sv, r, 3, f"=B{r}*{R('Calculator', 3, int(a['ret'].split('$')[2]))}", book.cur0)
        book.calc(sv, r, 4, f"=MAX(0,B{r}-C{r})", book.cur0)
        book.calc(sv, r, 5, "=" + tm.fed(f"D{r}"), book.cur0)
        book.calc(sv, r, 6, "=" + tm.sub(f"D{r}"), book.cur0)
        book.calc(sv, r, 7, "=" + tm.payroll(f"B{r}"), book.cur0)
        book.calc(sv, r, 8, f"=B{r}-C{r}-E{r}-F{r}-G{r}", book.cur0, bold=True)
    sv.freeze_panes = "A7"
    G, N = RNG(T, 2, 7, 2, 6 + n), RNG(T, 8, 7, 8, 6 + n)
    per = _per(a["freq"])
    res = _results(book, ws, [
        ("per", "Pay periods per year", f"={per}", book.num),
        ("tnet", "Take-home needed per year", f"={a['target']}*F7", book.cur0),
        ("k", "Table row", f"=MATCH(F8,{N},1)", book.num),
        ("gross", "Gross salary required",
         f"=INDEX({G},F9)+(F8-INDEX({N},F9))*(INDEX({G},F9+1)-INDEX({G},F9))/(INDEX({N},F9+1)-INDEX({N},F9))",
         book.cur0),
        ("gper", "Gross per pay", "=F10/F7", book.cur),
    ])
    book.section(ws, 13, 5, "Check: take-home at that salary", 3)
    st = stack(book, tm, ws, 6, 14, "$F$10", a["ret"])
    stack_labels(book, ws, 5, 14, w, local=False)
    rr = st["_end"]
    book.label(ws, rr, 5, "Per pay")
    book.calc(ws, rr, 6, f"={st['net']}/F7", book.cur, bold=True)
    book.kpi(ws, end + 2, 2, "Gross salary required", "=F10", book.cur0, span=1)
    book.note(ws, end + 5, 2, "Interpolated between 1,500 salary steps; the check below confirms the take-home "
                              "at that salary.")
    _start(book, w, [("Enter your target", "Type the take-home you need per pay and your pay frequency."),
                     ("Read the answer", "Gross salary required, with a check of the take-home it produces.")])


# ------------------------------------------------------------------ marginal rate
def _marginal(book):
    w = _words(book)
    ws = _calc_sheet(book, "Marginal Tax Rate Calculator", "What the next dollar you earn is taxed at",
                     "Combined marginal and average income-tax rates, and the tax on your next 1,000 earned.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("inc", "Taxable income", 95000, book.cur0),
        _juris_input(tm),
        ("step", "Next amount earned", 1000, book.cur0),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    x, x2 = a["inc"], f"({a['inc']}+{a['step']})"
    _results(book, ws, [
        ("fed", "Federal tax", "=" + tm.fed(x), book.cur0),
        ("sub", f"{w['sub']} tax", "=" + tm.sub(x), book.cur0),
        ("tot", "Total income tax", "=F7+F8", book.cur0),
        ("avg", "Average rate", f"=IF({x}=0,0,F9/{x})", book.pct),
        ("next", "Tax on the next amount", f"=({tm.income_tax(x2)})-F9", book.cur0),
        ("marg", "Combined marginal rate", f"=IF({a['step']}=0,0,F11/{a['step']})", book.pct),
        ("fmarg", "Federal marginal rate", f"=(({tm.fed(x2)})-F7)/{a['step']}", book.pct),
        ("smarg", f"{w['sub']} marginal rate", f"=(({tm.sub(x2)})-F8)/{a['step']}", book.pct),
    ])
    book.kpi(ws, 17, 5, "Combined marginal rate", "=F12", book.pct, span=2)
    r0 = 22
    book.header(ws, r0, 5, ["Income", "Total tax", "Average rate", "Marginal rate"])
    for i in range(30):
        r = r0 + 1 + i
        inc = (i + 1) * 10000
        book.calc(ws, r, 5, inc, book.cur0)
        book.calc(ws, r, 6, "=" + tm.income_tax(f"E{r}"), book.cur0)
        book.calc(ws, r, 7, f"=IF(E{r}=0,0,F{r}/E{r})", book.pct)
        book.calc(ws, r, 8, f"=(({tm.income_tax(f'(E{r}+100)')})-F{r})/100", book.pct)
    book.cf_expr(ws, f"E{r0 + 1}:H{r0 + 30}", f"AND($E{r0 + 1}<={x},$E{r0 + 2}>{x})", OAK, MOSS_TINT, True)
    book.line_chart(ws, "B22", Reference(ws, min_col=5, min_row=r0 + 1, max_row=r0 + 30),
                    [(ws, 7, r0, r0 + 30), (ws, 8, r0, r0 + 30)], "Average vs marginal rate", w=9, h=9,
                    colors=[MOSS, CLAY], numfmt="0%")
    _start(book, w, [("Enter your income", "Type your taxable income and pick where you live."),
                     ("Read the rates", "Marginal = tax on the next dollar; average = total tax / income.")])


# ------------------------------------------------------------------ refund estimator
def _refund(book):
    w = _words(book)
    ca = book.region["key"] == "CA"
    ws = _calc_sheet(book, "Tax Refund Estimator", "Refund or balance owing, before you file",
                     "Estimates income tax owed from your slips and deductions and compares it with tax withheld.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("emp", "Employment income (T4 box 14)" if ca else "Wages (W-2 box 1)", 78000, book.cur0),
        _juris_input(tm),
        ("oth", "Other taxable income (interest, side work)", 1500, book.cur0),
        ("ded", "RRSP / FHSA deduction" if ca else "Pre-tax deductions not on W-2 (e.g. IRA, HSA)",
         5000 if ca else 0, book.cur0),
        ("ded2", "Other deductions (childcare, union dues, moving)" if ca else "Other above-the-line deductions",
         0, book.cur0),
        ("cred", "Extra tax credits (dollar value)", 0, book.cur0),
        ("wh", "Income tax withheld (T4 box 22)" if ca else "Federal tax withheld (W-2 box 2)", 14500, book.cur0),
        ("wh2", "Provincial / other tax withheld" if ca else "State tax withheld (W-2 box 17)", 0, book.cur0),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    book.note(ws, end, 2, "Canada: box 22 includes federal and provincial tax." if ca else
              "Federal and state results are combined below.")
    _results(book, ws, [
        ("tot", "Total income", f"={a['emp']}+{a['oth']}", book.cur0),
        ("ti", "Taxable income", f"=MAX(0,F7-{a['ded']}-{a['ded2']})", book.cur0),
        ("fed", "Federal tax", "=" + tm.fed("$F$8"), book.cur0),
        ("sub", f"{w['sub']} tax", "=" + tm.sub("$F$8"), book.cur0),
        ("owed", "Total tax after credits", f"=MAX(0,F9+F10-{a['cred']})", book.cur0),
        ("paid", "Total withheld", f"={a['wh']}+{a['wh2']}", book.cur0),
        ("res", "Refund (+) or balance owing (−)", "=F12-F11", book.cur0),
        ("what", "Result", '=IF(F13>=0,"Refund","Balance owing")', None),
        ("save", "Tax saved by your deductions",
         f"=({tm.income_tax('$F$7')})-F9-F10", book.cur0),
    ])
    book.cf_cell(ws, "F13", "greaterThanOrEqual", [0], MOSS, MOSS_TINT, True)
    book.cf_cell(ws, "F13", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.kpi(ws, 18, 5, "Estimated refund / (owing)", "=F13", book.cur0, span=2)
    _start(book, w, [("Gather your slips", "Copy income and tax withheld from your slips."),
                     ("Add deductions", "Enter retirement-account deductions and any other deductions.")])


# ------------------------------------------------------------------ self-employed
def _self_employed(book):
    w = _words(book)
    ca, us = book.region["key"] == "CA", book.region["key"] == "US"
    ws = _calc_sheet(book, "Self-Employed Tax Calculator", "Income tax, " + w["se"].lower() +
                     " and quarterly instalments", "Tax on net business income, both halves of contributions, "
                                                   "and the quarterly amounts to set aside.")
    tm = _tm(book)
    rows = [("rev", "Business revenue (before expenses)", 98000, book.cur0),
            _juris_input(tm),
            ("exp", "Deductible business expenses", 18000, book.cur0),
            ("oth", "Other income (employment, interest)", 0, book.cur0),
            ("ded", "RRSP / FHSA deduction" if ca else "Retirement deduction (SEP / solo 401(k))", 4000, book.cur0),
            ("paid", "Instalments / estimated payments already made", 0, book.cur0)]
    if us:
        rows.insert(5, ("qbi", "Apply 20% QBI deduction?", "Yes", None, ["Yes", "No"]))
    a, end = _inputs(book, ws, rows)
    tm.bind("'Calculator'!" + a["juris"])
    net = "$F$7"
    qbi = (f'IF({a["qbi"]}="Yes",0.2*MAX(0,F7-F9),0)') if us else "0"
    _results(book, ws, [
        ("net", "Net business income", f"=MAX(0,{a['rev']}-{a['exp']})", book.cur0),
        ("se", w["se"], "=" + tm.se_contrib(net), book.cur0),
        ("half", "Deductible part of contributions", "=" + tm.se_deductible_half(net), book.cur0),
        ("qbi", "QBI deduction (simplified)" if us else "Other deduction", f"={qbi}", book.cur0),
        ("ti", "Taxable income", f"=MAX(0,F7+{a['oth']}-F9-F10-{a['ded']})", book.cur0),
        ("fed", "Federal income tax", "=" + tm.fed("$F$11"), book.cur0),
        ("sub", f"{w['sub']} income tax", "=" + tm.sub("$F$11"), book.cur0),
        ("tot", "Total tax & contributions", "=F8+F12+F13", book.cur0),
        ("rate", "Effective rate on net income", "=IF(F7=0,0,F14/F7)", book.pct),
        ("q", "Quarterly instalment", f"=MAX(0,F14-{a['paid']})/4", book.cur0),
        ("set", "Set aside from each dollar of profit", "=F15", book.pct),
        ("keep", "Net income after tax", "=F7-F14", book.cur0),
    ])
    book.kpi(ws, 21, 5, "Quarterly instalment", "=F16", book.cur0, span=2)
    QS = "Quarterly"
    qs = book.sheet(QS, "Quarterly Set-Aside", "Profit by quarter and the amount to put away",
                    desc="Log profit each quarter; the sheet applies your effective rate and tracks payments.",
                    widths=[16, 16, 16, 16, 16, 14], ncols=8)
    book.header(qs, 6, 2, ["Quarter", "Profit", "Set aside", "Paid", "Balance to pay"])
    due = ["Mar 15", "Jun 15", "Sep 15", "Dec 15"] if ca else ["Apr 15", "Jun 15", "Sep 15", "Jan 15"]
    for i in range(4):
        r = 7 + i
        book.calc(qs, r, 2, f"Q{i + 1} (due {due[i]})")
        book.inp(qs, r, 3, [21000, 19500, 18000, 21500][i], book.cur0)
        book.calc(qs, r, 4, f"=C{r}*{R('Calculator', 6, 15)}", book.cur0)
        book.inp(qs, r, 5, None, book.cur0)
        book.calc(qs, r, 6, f"=D{r}-E{r}", book.cur0, bold=True)
    book.total(qs, 11, 2, "Year")
    for c in (3, 4, 5, 6):
        book.total(qs, 11, c, f"=SUM({CL(c)}7:{CL(c)}10)", book.cur0)
    book.note(qs, 13, 2, "Due dates shown are typical; confirm yours with the " + book.region["agency"] + ".")
    book.note(ws, end, 2, "Simplified: credits, safe-harbour rules and the full QBI limits are not modelled."
              if us else "Simplified: credits other than basic amounts and GST/HST are not modelled.")
    _start(book, w, [("Enter your business numbers", "Type revenue and deductible expenses."),
                     ("Read your instalment", "See total tax, contributions and the quarterly amount.")])


# ------------------------------------------------------------------ capital gains
def _capital_gains(book):
    w = _words(book)
    ca, us = book.region["key"] == "CA", book.region["key"] == "US"
    ws = _calc_sheet(book, "Capital Gains Tax Calculator", "Tax on a sale of shares, funds or property",
                     "Gain, taxable portion and the extra tax at your rates.")
    tm = _tm(book)
    rows = [("proc", "Sale proceeds", 40000, book.cur0), _juris_input(tm),
            ("cost", "Adjusted cost base (what you paid + costs)" if ca else "Cost basis", 25000, book.cur0),
            ("out", "Selling costs (commissions, fees)", 50, book.cur0),
            ("inc", "Other taxable income this year", 85000, book.cur0)]
    if ca:
        rows.append(("incl", "Inclusion rate", 0.5, "0%"))
    else:
        rows.append(("long", "Held more than one year?", "Yes", None, ["Yes", "No"]))
        rows += [("t0", "0% long-term rate up to (taxable income)", 48350, book.cur0),
                 ("t15", "15% long-term rate up to", 533400, book.cur0),
                 ("niit", "NIIT threshold (3.8%)", 200000, book.cur0)]
    a, end = _inputs(book, ws, rows)
    tm.bind("'Calculator'!" + a["juris"])
    book.label(ws, end, 2, "EXAMPLE VALUES: confirm the current rates.", size=9, bold=True, color=CLAY)
    if ca:
        _results(book, ws, [
            ("gain", "Capital gain (loss)", f"={a['proc']}-{a['cost']}-{a['out']}", book.cur0),
            ("tax", "Taxable capital gain", f"=MAX(0,F7)*{a['incl']}", book.cur0),
            ("before", "Income tax without the sale", "=" + tm.income_tax(a["inc"]), book.cur0),
            ("after", "Income tax with the sale", "=" + tm.income_tax(f"({a['inc']}+$F$8)"), book.cur0),
            ("extra", "Tax on the gain", "=F10-F9", book.cur0),
            ("eff", "Effective rate on the gain", "=IF(F7<=0,0,F11/F7)", book.pct),
            ("keep", "After-tax proceeds", f"={a['proc']}-{a['out']}-F11", book.cur0),
        ])
    else:
        ti = f"MAX(0,{a['inc']}-{R(tm.S, 8, tm.P['Standard deduction (single)'])})"
        _results(book, ws, [
            ("gain", "Capital gain (loss)", f"={a['proc']}-{a['cost']}-{a['out']}", book.cur0),
            ("ord", "Ordinary taxable income (after std deduction)", f"={ti}", book.cur0),
            ("b0", "Gain taxed at 0%", f'=IF({a["long"]}="Yes",MAX(0,MIN(MAX(0,F7),{a["t0"]}-F8)),0)', book.cur0),
            ("b15", "Gain taxed at 15%", f'=IF({a["long"]}="Yes",MAX(0,MIN(MAX(0,F7)-F9,{a["t15"]}-MAX(F8,{a["t0"]}))),0)', book.cur0),
            ("b20", "Gain taxed at 20%", f'=IF({a["long"]}="Yes",MAX(0,F7)-F9-F10,0)', book.cur0),
            ("fedcg", "Federal tax on the gain",
             f'=IF({a["long"]}="Yes",F10*0.15+F11*0.2,({tm.fed("(" + a["inc"] + "+MAX(0,$F$7))")})-({tm.fed(a["inc"])}))',
             book.cur0),
            ("niit", "Net investment income tax (3.8%)",
             f"=0.038*MIN(MAX(0,F7),MAX(0,{a['inc']}+MAX(0,F7)-{a['niit']}))", book.cur0),
            ("st", "State tax on the gain", f"=({tm.sub('(' + a['inc'] + '+MAX(0,$F$7))')})-({tm.sub(a['inc'])})",
             book.cur0),
            ("tot", "Total tax on the gain", "=F12+F13+F14", book.cur0),
            ("eff", "Effective rate on the gain", "=IF(F7<=0,0,F15/F7)", book.pct),
        ])
    book.kpi(ws, 19, 5, "Tax on this gain", "=F11" if ca else "=F15", book.cur0, span=2)
    _start(book, w, [("Enter the sale", "Type the proceeds, cost and selling costs."),
                     ("Add your other income", "The gain is taxed on top of your other income.")])


# ------------------------------------------------------------------ job offers
def _offers(book):
    w = _words(book)
    ws = book.sheet("Calculator", "Job Offer Comparison", "Up to three offers on take-home and total value",
                    desc="Compare offers on salary, bonus, retirement match, benefits and commute after tax.",
                    widths=[38, 17, 17, 17, 3, 30], ncols=8)
    tm = _tm(book)
    book.label(ws, 6, 2, tm.sub_word)
    book.inp(ws, 6, 3, tm.default)
    book.dv_list(ws, "C6", tm.hdr, strict=True)
    tm.bind("'Calculator'!$C$6")
    book.header(ws, 8, 2, ["", "Offer A", "Offer B", "Offer C"])
    ins = [("Employer", ["Current job", "Northwind Ltd.", "Harbour Group"], None),
           ("Base salary", [78000, 86000, 82000], book.cur0),
           ("Expected bonus", [3000, 0, 6000], book.cur0),
           ("Your retirement contribution (%)", [0.05, 0.05, 0.05], "0.0%"),
           ("Employer match (% of salary)", [0.03, 0.05, 0.04], "0.0%"),
           ("Benefits value per year (health, dental)", [3500, 5200, 4000], book.cur0),
           ("Commute days per year", [230, 100, 230], book.num),
           ("Commute cost per day", [14, 22, 9], book.cur),
           ("Paid vacation days", [15, 20, 15], book.num)]
    for i, (lab, vals, fmt) in enumerate(ins):
        r = 9 + i
        book.label(ws, r, 2, lab)
        for j in range(3):
            book.inp(ws, r, 3 + j, vals[j], fmt, align="center" if i == 0 else "right", bold=i == 0)
    r0 = 9 + len(ins) + 1
    book.section(ws, r0, 2, "Per year, after tax", 4)
    labs = ["Gross pay (salary + bonus)", "Retirement contribution", "Income tax", "Payroll contributions",
            "Take-home", "Employer match", "Benefits value", "Commute cost", "Total value",
            "Take-home per working hour"]
    for i, lab in enumerate(labs):
        book.label(ws, r0 + 1 + i, 2, lab, bold=lab == "Total value")
    for j in range(3):
        c = CL(3 + j)
        g = f"({c}10+{c}11)"
        f = [f"={g}", f"={c}10*{c}12", None, "=" + tm.payroll(f"{c}{r0 + 1}"), None,
             f"={c}10*{c}13", f"={c}14", f"={c}15*{c}16", None, None]
        taxable = f"MAX(0,{c}{r0 + 1}-{c}{r0 + 2})"
        f[2] = f"={tm.income_tax(taxable)}"
        f[4] = f"={c}{r0 + 1}-{c}{r0 + 2}-{c}{r0 + 3}-{c}{r0 + 4}"
        f[8] = f"={c}{r0 + 5}+{c}{r0 + 2}+{c}{r0 + 6}+{c}{r0 + 7}-{c}{r0 + 8}"
        f[9] = f"=IF({c}10=0,0,{c}{r0 + 9}/((260-{c}17)*8))"
        for i, ff in enumerate(f):
            fmt = book.cur if i == 9 else book.cur0
            book.calc(ws, r0 + 1 + i, 3 + j, ff, fmt, bold=i in (4, 8))
    tv = f"C{r0 + 9}:E{r0 + 9}"
    book.cf_expr(ws, tv, f"C{r0 + 9}=MAX($C${r0 + 9}:$E${r0 + 9})", MOSS, MOSS_TINT, True)
    book.label(ws, r0 + 12, 2, "Best total value", bold=True, serif=True)
    book.calc(ws, r0 + 12, 3, f"=INDEX(C9:E9,MATCH(MAX({tv}),{tv},0))", bold=True, color=MOSS, size=12)
    book.note(ws, r0 + 13, 2, "Total value = take-home + your own retirement savings + employer match + benefits "
                              "- commute. Per-hour figure assumes 8-hour days, 260 weekdays less vacation.")
    book.bar_chart(ws, f"B{r0 + 16}", Reference(ws, min_col=3, max_col=5, min_row=9), [], "Total value by offer",
                   w=18, h=8, numfmt=book.cur0)
    from openpyxl.chart import Series
    ch = ws._charts[-1]
    ch.series.append(Series(Reference(ws, min_col=3, max_col=5, min_row=r0 + 9), title="Total value"))
    book._color_series(ch, [MOSS])
    _start(book, w, [("Enter each offer", "Type salary, bonus, match, benefits and commute for each offer."),
                     ("Compare total value", "Moss marks the offer worth the most after tax and costs.")])


# ------------------------------------------------------------------ employee vs contractor
def _contract(book):
    w = _words(book)
    ca = book.region["key"] == "CA"
    ws = book.sheet("Calculator", ("T4 Employee vs Contractor" if ca else "W-2 vs 1099 Comparison"),
                    "Salary vs contract rate after tax, contributions and lost benefits",
                    desc="Compares a salaried job with a contract rate after both halves of contributions, "
                         "benefits and unpaid time off.", widths=[40, 18, 3, 34, 16, 16], ncols=8)
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("juris", tm.sub_word, tm.default, None, tm.hdr),
        ("sal", "Salary offer (employee)", 90000, book.cur0),
        ("match", "Employer retirement match (% of salary)", 0.04, "0.0%"),
        ("ben", "Employer benefits value per year", 6000, book.cur0),
        ("rate", "Contract rate per hour", 70.0, book.cur),
        ("hrs", "Billable hours per week", 35, book.num1),
        ("weeks", "Billable weeks per year", 46, book.num),
        ("exp", "Contractor business expenses per year", 4000, book.cur0),
        ("buy", "Cost to replace benefits yourself", 7000, book.cur0),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    book.header(ws, 6, 5, ["", "Employee", "Contractor"])
    labs = ["Gross income", "Business expenses", w["payroll"] + " / " + w["se"], "Deductible part",
            "Income tax", "Take-home", "Plus match & benefits", "Less cost to replace benefits",
            "Comparable value", "Effective hourly (take-home / hours)"]
    for i, lab in enumerate(labs):
        book.label(ws, 7 + i, 5, lab, bold=lab == "Comparable value")
    e = {7: f"={a['sal']}", 8: "=0", 9: "=" + tm.payroll("$F$7"), 10: "=0",
         11: "=" + tm.income_tax("MAX(0,$F$7)"), 12: "=F7-F9-F11",
         13: f"={a['sal']}*{a['match']}+{a['ben']}", 14: "=0", 15: "=F12+F13-F14",
         16: f"=F12/(MAX(1,{a['weeks']})*{a['hrs']})"}
    net = "MAX(0,$G$7-$G$8)"
    c = {7: f"={a['rate']}*{a['hrs']}*{a['weeks']}", 8: f"={a['exp']}", 9: "=" + tm.se_contrib(net),
         10: "=" + tm.se_deductible_half(net), 11: "=" + tm.income_tax("MAX(0,$G$7-$G$8-$G$10)"),
         12: "=G7-G8-G9-G11", 13: "=0", 14: f"={a['buy']}", 15: "=G12+G13-G14",
         16: f"=G12/(MAX(1,{a['weeks']})*{a['hrs']})"}
    for r in range(7, 17):
        fmt = book.cur if r == 16 else book.cur0
        book.calc(ws, r, 6, e[r], fmt, bold=r in (12, 15))
        book.calc(ws, r, 7, c[r], fmt, bold=r in (12, 15))
    book.label(ws, 18, 5, "Contract rate needed to match the job", bold=True)
    book.calc(ws, 18, 7, f"=IF(G15=0,0,{a['rate']}*F15/G15)", book.cur, bold=True)
    book.label(ws, 19, 5, "Better option at these numbers", bold=True)
    book.calc(ws, 19, 7, '=IF(G15>F15,"Contract","Employee")', bold=True, color=MOSS)
    book.note(ws, 20, 5, "The break-even rate scales your rate by the value gap (a close approximation).")
    book.kpi(ws, end + 2, 2, "Break-even contract rate", "=G18", book.cur, span=1)
    _start(book, w, [("Enter the job", "Type the salary, match and benefits value."),
                     ("Enter the contract", "Type the hourly rate, billable hours and weeks, and expenses.")])


# ------------------------------------------------------------------ second income vs childcare
def _childcare(book):
    w = _words(book)
    ws = _calc_sheet(book, "Return-to-Work Calculator", "Does a second income pay after childcare?",
                     "Second income after tax, commuting, work costs and childcare, compared with staying home.")
    tm = _tm(book)
    a, end = _inputs(book, ws, [
        ("sal", "Second earner's gross salary", 52000, book.cur0),
        _juris_input(tm),
        ("kids", "Children in paid care", 2, book.num),
        ("care", "Childcare cost per child per month", 950, book.cur0),
        ("credit", "Childcare deduction / credit value per year", 3000, book.cur0),
        ("days", "Work days per year", 230, book.num),
        ("commute", "Commute cost per day", 12, book.cur),
        ("other", "Other work costs per month (clothes, meals)", 150, book.cur0),
        ("ret", f"{w['ret']} contribution (% of pay)", 0.03, "0.0%"),
    ])
    tm.bind("'Calculator'!" + a["juris"])
    st = stack(book, tm, ws, 7, 8, a["sal"], a["ret"])
    book.section(ws, 6, 5, "Per year", 3)
    stack_labels(book, ws, 5, 8, w, local=False)
    r = st["_end"] + 1
    res = [("Childcare", f"={a['kids']}*{a['care']}*12"), ("Childcare deduction / credit", f"=-{a['credit']}"),
           ("Commuting", f"={a['days']}*{a['commute']}"), ("Other work costs", f"={a['other']}*12"),
           ("Net gain from working", f"={st['net']}-G{r}-G{r + 1}-G{r + 2}-G{r + 3}"),
           ("Net gain per month", f"=G{r + 4}/12"),
           ("Net gain per hour worked", f"=G{r + 4}/MAX(1,{a['days']}*8)")]
    for i, (lab, f) in enumerate(res):
        book.label(ws, r + i, 5, lab, bold=i >= 4)
        book.calc(ws, r + i, 7, f, book.cur if i == 6 else book.cur0, bold=i >= 4)
    book.cf_cell(ws, f"G{r + 4}:G{r + 6}", "lessThan", [0], CLAY, CLAY_TINT, True)
    book.cf_cell(ws, f"G{r + 4}:G{r + 6}", "greaterThan", [0], MOSS, MOSS_TINT, True)
    book.kpi(ws, end + 2, 2, "Net gain per month", f"=G{r + 5}", book.cur0, span=1)
    book.note(ws, end + 5, 2, "Tax is estimated on the second income alone. Retirement savings are counted as "
                              "a cost here; they still belong to you.")
    _start(book, w, [("Enter the job", "Type the salary and work costs."),
                     ("Enter childcare", "Type the number of children in care and the monthly cost.")])


def _compare_all(book, tm, w, taxable, gross, sel_ref):
    """Take-home for the same salary in every province / state (one row per Tax Tables column)."""
    nm = "By Province" if book.region["key"] == "CA" else "By State"
    ws = book.sheet(nm, f"Take-Home {nm}", "The same salary and deductions everywhere, side by side",
                    desc=f"Federal, {w['sub'].lower()} and payroll deductions and take-home for every "
                         f"{tm.sub_word.lower()} in the tax tables.", widths=[26, 15, 15, 15, 15, 15, 12], ncols=9)
    book.header(ws, 6, 2, [tm.sub_word, "Federal tax", f"{w['sub']} tax", w["payroll"], "Take-home / year",
                           "Difference vs yours"])
    G = lambda ref: "'Calculator'!" + ref
    for i, n in enumerate(tm.names):
        r = 7 + i
        book.calc(ws, r, 2, f"={R(tm.S, tm.c0 + i, tm.r0)}", bold=True)
        tm.bind(f"$B{r}")
        book.calc(ws, r, 3, "=" + tm.fed(G(taxable)), book.cur0)
        book.calc(ws, r, 4, "=" + tm.sub(G(taxable)), book.cur0)
        book.calc(ws, r, 5, "=" + tm.payroll(G(gross)), book.cur0)
        book.calc(ws, r, 6, f"={G(gross)}-{G('$G$10')}-{G('$G$11')}-C{r}-D{r}-E{r}-{G('$G$16')}-{G('$G$17')}", book.cur0,
                  bold=True)
        book.calc(ws, r, 7, f"=F{r}-{G('$G$18')}", book.cur0)
    tm.bind(sel_ref)
    last = 6 + len(tm.names)
    book.cf_expr(ws, f"B7:G{last}", f"$B7={sel_ref}", OAK, MOSS_TINT, True)
    book.cf_cell(ws, f"G7:G{last}", "greaterThan", [0], MOSS)
    book.cf_cell(ws, f"G7:G{last}", "lessThan", [0], CLAY)
    ws.freeze_panes = "A7"
