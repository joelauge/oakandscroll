"""budget archetype: period x method budgets with transactions, dashboard and year/period view."""
import datetime as dt

from kit import (A, CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, Book, Reference, RNG, R, as_list,
                 month_starts, pick)
from archetypes.common import (days_in, group_503020, group_standard, is_one_shot, merchants_for,
                               typical_amount)

DEFAULT_CATS = {
    "standard": ["Rent / Mortgage", "Utilities", "Groceries", "Transportation", "Insurance",
                 "Phone & Internet", "Dining Out", "Entertainment", "Personal Care", "Clothing",
                 "Health", "Gifts & Giving", "Savings", "Debt Payments", "Miscellaneous"],
    "zero_based": ["Rent / Mortgage", "Utilities", "Groceries", "Transportation", "Insurance",
                   "Phone & Internet", "Dining Out", "Fun Money", "Personal Care", "Giving",
                   "Emergency Fund", "Retirement Savings", "Debt Payoff", "Sinking Funds",
                   "Miscellaneous"],
    "50_30_20": ["Rent / Mortgage", "Utilities", "Groceries", "Transportation", "Insurance",
                 "Phone & Internet", "Minimum Debt Payments", "Dining Out", "Entertainment",
                 "Shopping", "Travel", "Subscriptions", "Emergency Fund", "Retirement Savings",
                 "Extra Debt Payments"],
    "envelope": ["Groceries", "Dining Out", "Gas", "Entertainment", "Clothing", "Personal Care",
                 "Household", "Gifts", "Fun Money", "Kids", "Rent / Mortgage", "Utilities",
                 "Insurance", "Phone & Internet", "Savings"],
}

PERIOD_LABEL = {"monthly": "Monthly", "biweekly": "Bi-weekly", "weekly": "Weekly", "annual": "Annual",
                "semester": "Semester", "semi_monthly": "Semi-monthly"}
PERIOD_SCALE = {"monthly": 1.0, "biweekly": 12 / 26, "weekly": 12 / 52, "annual": 12.0, "semester": 4.0,
                "semi_monthly": 0.5}
METHOD_LABEL = {"standard": "Classic", "zero_based": "Zero-Based", "50_30_20": "50/30/20",
                "envelope": "Envelope"}

CAT_ROWS = 30
TX_ROWS = 500


def build(book: Book):
    p = book.params
    period = pick(p.get("period"), ["monthly", "biweekly", "weekly", "annual", "semester", "semi_monthly"],
                  "monthly")
    method = pick(p.get("method"), ["zero_based", "50_30_20", "envelope", "standard"], "standard")
    m_raw = str(p.get("method", "")).lower().replace(" ", "")
    if m_raw in ("50/30/20", "503020", "60_30_10", "70_20_10", "80_20"):
        method = "50_30_20"
    elif m_raw in ("pay_yourself_first",):
        method = "standard"
    splits = {"60_30_10": [0.6, 0.3, 0.1], "70_20_10": [0.7, 0.2, 0.1], "80_20": [0.8, 0.0, 0.2]}.get(
        m_raw, [0.5, 0.3, 0.2])
    rule_label = {"60_30_10": "60/30/10", "70_20_10": "70/20/10", "80_20": "80/20"}.get(m_raw)
    cats = as_list(p.get("categories"), DEFAULT_CATS[method])[:CAT_ROWS]
    if len(cats) < 4:
        cats = cats + [c for c in DEFAULT_CATS[method] if c not in cats][: 8 - len(cats)]
    reg = book.region
    scale = PERIOD_SCALE[period]
    start = book.anchor

    # groups
    if method == "50_30_20" and m_raw == "70_20_10":
        groups = ["Spending", "Savings", "Debt & giving"]
        gfun = lambda n: ("Debt & giving" if any(k in n.lower() for k in ("debt", "loan", "giving", "gift", "charit",
                                                                            "tith", "donat")) else
                          "Savings" if group_503020(n) == "Savings & Debt" else "Spending")
    elif method == "50_30_20":
        groups = ["Needs", "Wants", "Savings & Debt"]
        gfun = group_503020
    elif method == "envelope":
        groups = ["Cash envelope", "Bills (digital)", "Savings"]
        gfun = lambda n: ("Savings" if group_standard(n) == "Savings" else
                          "Bills (digital)" if group_standard(n) == "Fixed" else "Cash envelope")
    else:
        groups = ["Fixed", "Variable", "Savings"]
        gfun = group_standard

    planned = []
    for c in cats:
        amt = typical_amount(c) * scale
        step = 5 if amt < 400 else 10
        planned.append(round(round(amt / step) * step, 2))
    total_planned = sum(planned)
    if method == "zero_based":
        incomes = [round(total_planned * 0.82, 2)]
        incomes.append(round(total_planned - incomes[0], 2))
    else:
        base = round(total_planned * 1.06 / 10) * 10
        incomes = [round(base * 0.84, 2), round(base - round(base * 0.84, 2), 2)]
    pay = "Paycheque" if reg["key"] == "CA" else "Paycheck"
    income_names = [f"{pay} (primary)", "Side income"]
    lines = as_list(p.get("income_lines"))
    if lines:
        base_total = sum(incomes)
        shares = [0.80] + [round(0.20 / len(lines), 4)] * len(lines)
        income_names = [f"{pay} (primary)"] + lines[:5]
        incomes = [round(base_total * sh, 2) for sh in shares[:len(income_names)]]
    mode = str(p.get("method", "")).lower().replace(" ", "")
    if mode in ("pay_yourself_first", "80_20"):
        mode = "pay_yourself_first"
    dual = [c for c in as_list(p.get("currencies")) if c][:2]
    dual = dual if len(dual) == 2 else None
    shared = mode == "shared"

    # ------------------------------------------------------------- Setup
    S = "Setup"
    mlabel = rule_label or METHOD_LABEL[method]
    ws = book.sheet(S, "Budget Setup", f"{PERIOD_LABEL[period]} · {mlabel} method",
                    desc="Set your period start date, income and the planned amount for each "
                         "category.", widths=[28, 16, 16, 30, 3, 28, 16, 16, 16], ncols=10)
    book.section(ws, 6, 2, "Budget period", 4)
    book.label(ws, 7, 2, "Period starts")
    book.inp(ws, 7, 3, start, book.date)
    book.label(ws, 8, 2, "Budget type")
    book.calc(ws, 8, 3, PERIOD_LABEL[period], align="right")
    book.label(ws, 9, 2, "Period ends")
    end_f = {"monthly": "=EOMONTH(C7,0)", "biweekly": "=C7+13", "weekly": "=C7+6",
             "annual": "=EDATE(C7,12)-1", "semester": "=EDATE(C7,4)-1",
             "semi_monthly": "=IF(DAY(C7)<16,DATE(YEAR(C7),MONTH(C7),15),EOMONTH(C7,0))"}[period]
    book.calc(ws, 9, 3, end_f, book.date)
    book.note(ws, 7, 4, "Change this each period (or keep a copy per period).")

    book.section(ws, 11, 2, "Income", 4)
    book.header(ws, 12, 2, ["Source", "Expected", "Notes"])
    for i in range(6):
        r = 13 + i
        book.inp(ws, r, 2, income_names[i] if i < len(incomes) else None)
        book.inp(ws, r, 3, incomes[i] if i < len(incomes) else None, book.cur)
        book.inp(ws, r, 4)
    book.label(ws, 19, 2, "Total expected income", bold=True)
    book.total(ws, 19, 3, "=SUM(C13:C18)", book.cur)

    book.section(ws, 21, 2, "Categories", 4)
    book.header(ws, 22, 2, ["Category", "Group", "Planned", "Notes"])
    c0 = 23
    cN = c0 + CAT_ROWS - 1
    for i in range(CAT_ROWS):
        r = c0 + i
        book.inp(ws, r, 2, cats[i] if i < len(cats) else None)
        book.inp(ws, r, 3, gfun(cats[i]) if i < len(cats) else None)
        book.inp(ws, r, 4, planned[i] if i < len(cats) else None, book.cur)
        book.inp(ws, r, 5)
    book.label(ws, cN + 1, 2, "Total planned", bold=True)
    book.total(ws, cN + 1, 4, f"=SUM(D{c0}:D{cN})", book.cur)
    tot_plan = R(S, 4, cN + 1)
    tot_inc = R(S, 3, 19)
    ws.freeze_panes = "A6"

    # groups & accounts lists (right column)
    book.section(ws, 21, 7, "Groups", 3)
    book.header(ws, 22, 7, ["Group"])
    for i in range(6):
        book.inp(ws, 23 + i, 7, groups[i] if i < len(groups) else None)
    book.dv_list(ws, f"C{c0}:C{cN}", RNG(S, 7, 23, 7, 28))
    book.section(ws, 31, 7, "Accounts & payment methods", 3)
    book.header(ws, 32, 7, ["Account"])
    accts = [reg["chequing"], "Credit card", "Cash", "Savings", "Debit card"]
    for i in range(10):
        book.inp(ws, 33 + i, 7, accts[i] if i < len(accts) else None)

    # method block
    book.section(ws, 6, 7, f"{mlabel} check", 3)
    if method == "zero_based":
        book.label(ws, 7, 7, "Expected income")
        book.calc(ws, 7, 8, "=C19", book.cur)
        book.label(ws, 8, 7, "Assigned to categories")
        book.calc(ws, 8, 8, f"=D{cN + 1}", book.cur)
        book.label(ws, 9, 7, "Left to assign", bold=True)
        book.total(ws, 9, 8, "=ROUND(H7-H8,2)", book.cur)
        book.calc(ws, 10, 7, '=IF(H9=0,"Every dollar has a job",IF(H9>0,"Still to assign",'
                             '"Over-assigned"))', bold=True)
        book.cf_cell(ws, "H9", "equal", [0], MOSS, MOSS_TINT, True)
        book.cf_cell(ws, "H9", "notEqual", [0], CLAY, CLAY_TINT, True)
        book.cf_expr(ws, "G10", "$H$9=0", MOSS, None, True)
        book.cf_expr(ws, "G10", "$H$9<>0", CLAY, None, True)
        book.note(ws, 11, 7, "Goal: Left to assign = 0. Give every dollar a job.")
    elif method == "50_30_20":
        book.header(ws, 7, 7, ["Bucket", "Target %", "Target", "Planned"])
        for i, (g, t) in enumerate(zip(groups, splits)):
            r = 8 + i
            book.calc(ws, r, 7, g)
            book.inp(ws, r, 8, t, book.pct0)
            book.calc(ws, r, 9, f"=$C$19*H{r}", book.cur)
            book.calc(ws, r, 10, f"=SUMIFS($D${c0}:$D${cN},$C${c0}:$C${cN},G{r})", book.cur)
            book.cf_expr(ws, f"J{r}", f"J{r}>I{r}", CLAY, CLAY_TINT, True)
            book.cf_expr(ws, f"J{r}", f"J{r}<=I{r}", MOSS, MOSS_TINT, True)
        book.label(ws, 11, 7, "Total", bold=True)
        book.total(ws, 11, 8, "=SUM(H8:H10)", book.pct0)
        book.total(ws, 11, 9, "=SUM(I8:I10)", book.cur)
        book.total(ws, 11, 10, "=SUM(J8:J10)", book.cur)
        book.note(ws, 12, 7, "Group names must stay " + " / ".join(groups) + ".")
        ws.column_dimensions["J"].width = 16
    elif method == "envelope":
        book.label(ws, 7, 7, "Cash to withdraw")
        book.calc(ws, 7, 8, f'=SUMIFS($D${c0}:$D${cN},$C${c0}:$C${cN},"Cash envelope")', book.cur)
        book.label(ws, 8, 7, "Number of cash envelopes")
        book.calc(ws, 8, 8, f'=COUNTIFS($C${c0}:$C${cN},"Cash envelope")', book.num)
        book.label(ws, 9, 7, "Unallocated income", bold=True)
        book.total(ws, 9, 8, f"=C19-D{cN + 1}", book.cur)
        book.cf_signed(ws, "H9")
        book.note(ws, 10, 7, "Fill each envelope on payday; when it's empty, it's empty.")
    elif mode == "pay_yourself_first":
        book.label(ws, 7, 7, "Save first (% of income)")
        book.inp(ws, 7, 8, 0.2 if m_raw == "80_20" else 0.15, book.pct0)
        book.label(ws, 8, 7, "Move to savings on payday", bold=True)
        book.total(ws, 8, 8, "=ROUND(C19*H7,2)", book.cur)
        book.label(ws, 9, 7, "Planned in Savings group")
        book.calc(ws, 9, 8, f'=SUMIFS($D${c0}:$D${cN},$C${c0}:$C${cN},"Savings")', book.cur)
        book.label(ws, 10, 7, "Left for everything else")
        book.calc(ws, 10, 8, "=C19-H8", book.cur)
        book.label(ws, 11, 7, "Planned spending (non-savings)")
        book.calc(ws, 11, 8, f"=D{cN + 1}-H9", book.cur)
        book.label(ws, 12, 7, "Spending room left", bold=True)
        book.total(ws, 12, 8, "=H10-H11", book.cur)
        book.calc(ws, 13, 7, '=IF(H9<H8,"Savings lines are below your save-first target",'
                             'IF(H12<0,"Spending plan exceeds what is left","Savings first, then spend the rest"))',
                  bold=True)
        book.cf_signed(ws, "H12")
        book.cf_expr(ws, "G13", "AND($H$9>=$H$8,$H$12>=0)", MOSS, None, True)
        book.cf_expr(ws, "G13", "OR($H$9<$H$8,$H$12<0)", CLAY, None, True)
        ws.column_dimensions["G"].width = 30
    else:
        book.label(ws, 7, 7, "Expected income")
        book.calc(ws, 7, 8, "=C19", book.cur)
        book.label(ws, 8, 7, "Planned spending & saving")
        book.calc(ws, 8, 8, f"=D{cN + 1}", book.cur)
        book.label(ws, 9, 7, "Planned surplus", bold=True)
        book.total(ws, 9, 8, "=H7-H8", book.cur)
        book.cf_signed(ws, "H9")

    # ------------------------------------------------------------- Transactions
    T = "Transactions"
    wt = book.sheet(T, "Transactions", "Log every purchase and paycheque" if reg["key"] == "CA"
                    else "Log every purchase and paycheck",
                    desc="Your running log. Pick a category and type (Expense or Income) for each line.",
                    widths=[14, 30, 22, 18, 12, 14, 30], ncols=8)
    book.header(wt, 6, 2, ["Date", "Description", "Category", "Account", "Type", "Amount", "Notes"])
    t0, tN = 7, 7 + TX_ROWS - 1
    tx = _sample_transactions(book, cats, planned, incomes, income_names, period, start, accts)
    for i in range(TX_ROWS):
        r = t0 + i
        row = tx[i] if i < len(tx) else (None,) * 6
        book.inp(wt, r, 2, row[0], book.date)
        book.inp(wt, r, 3, row[1])
        book.inp(wt, r, 4, row[2])
        book.inp(wt, r, 5, row[3])
        book.inp(wt, r, 6, row[4])
        book.inp(wt, r, 7, row[5], book.cur)
        book.inp(wt, r, 8)
    wt.freeze_panes = "A7"
    ctx = dict(S=S, c0=c0, cN=cN, T=T, t0=t0, tN=tN, cats=cats, planned=planned, period=period, start=start,
               groups=groups, accts=accts, tx=tx, wt=wt, ws=ws, incomes=incomes, income_names=income_names,
               mode=mode, method=method)
    from archetypes import budget_extras as BX
    if dual:
        BX.dual_currency_columns(book, ctx, dual)
    if shared:
        BX.shared_columns(book, ctx)
    cat_list = RNG(S, 2, c0, 2, cN)
    book.dv_list(wt, f"D{t0}:D{tN}", cat_list)
    book.dv_list(wt, f"E{t0}:E{tN}", RNG(S, 7, 33, 7, 42))
    book.dv_list(wt, f"F{t0}:F{tN}", ["Expense", "Income"], strict=True)
    book.dv_number(wt, f"G{t0}:G{tN}")
    book.cf_expr(wt, f"G{t0}:G{tN}", f'$F{t0}="Income"', MOSS)
    tD, tC, tT, tA = (RNG(T, 2, t0, 2, tN), RNG(T, 4, t0, 4, tN), RNG(T, 6, t0, 6, tN),
                      RNG(T, ctx.get("amount_col", 7), t0, ctx.get("amount_col", 7), tN))
    ctx.update(tD=tD, tC=tC, tT=tT, tA=tA, tot_plan=tot_plan, tot_inc=tot_inc)
    sd, ed = R(S, 3, 7), R(S, 3, 9)

    # ------------------------------------------------------------- Dashboard
    D = "Dashboard"
    wd = book.sheet(D, "Dashboard", f"{PERIOD_LABEL[period]} snapshot",
                    desc="Planned vs actual for the current period, with status by category.",
                    widths=[24, 16, 14, 14, 14, 11, 12, 3, 16, 14, 14, 14], ncols=13)
    book.kpi(wd, 6, 2, "Income received", f'=SUMIFS({tA},{tT},"Income",{tD},">="&{sd},{tD},"<="&{ed})',
             book.cur0)
    book.kpi(wd, 6, 4, "Planned", f"={tot_plan}", book.cur0)
    book.kpi(wd, 6, 6, "Spent", f'=SUMIFS({tA},{tT},"Expense",{tD},">="&{sd},{tD},"<="&{ed})',
             book.cur0)
    rem = book.kpi(wd, 6, 9, "Left in plan", "=D7-F7", book.cur0, span=2)
    book.kpi(wd, 6, 11, "Net (in - out)", "=B7-F7", book.cur0, span=2)
    book.cf_cell(wd, "I7", "lessThan", [0], CLAY)
    book.cf_cell(wd, "K7", "lessThan", [0], CLAY)
    book.label(wd, 9, 2, "Period", color=OAK, size=9)
    book.calc(wd, 9, 3, f"={sd}", book.date, border=False)
    book.calc(wd, 9, 4, f"={ed}", book.date, border=False)

    k0 = 30
    book.header(wd, k0, 2, ["Category", "Group", "Planned", "Actual", "Remaining", "% used", "Status"])
    d0, dN = k0 + 1, k0 + CAT_ROWS
    for i in range(CAT_ROWS):
        r, sr = d0 + i, c0 + i
        book.calc(wd, r, 2, f'=IF({R(S, 2, sr)}="","",{R(S, 2, sr)})')
        book.calc(wd, r, 3, f'=IF(B{r}="","",{R(S, 3, sr)})')
        book.calc(wd, r, 4, f'=IF(B{r}="","",{R(S, 4, sr)})', book.cur)
        book.calc(wd, r, 5, f'=IF(B{r}="","",SUMIFS({tA},{tC},B{r},{tT},"Expense",{tD},">="&{sd},'
                            f'{tD},"<="&{ed}))', book.cur)
        book.calc(wd, r, 6, f'=IF(B{r}="","",D{r}-E{r})', book.cur)
        book.calc(wd, r, 7, f'=IF(B{r}="","",IF(D{r}=0,"",E{r}/D{r}))', book.pct0)
        book.calc(wd, r, 8, f'=IF(B{r}="","",IF(E{r}>D{r},"Over",IF(AND(E{r}<D{r},E{r}>=0.9*D{r}),'
                            f'"Close","On track")))', align="center")
    book.cf_status(wd, f"H{d0}:H{dN}", f"$H{d0}", warn=("Close",))
    book.cf_cell(wd, f"F{d0}:F{dN}", "lessThan", [0], CLAY)
    book.cf_cell(wd, f"G{d0}:G{dN}", "greaterThan", [1], CLAY, None, True)
    book.label(wd, dN + 1, 2, "Total", bold=True)
    book.total(wd, dN + 1, 4, f"=SUM(D{d0}:D{dN})", book.cur)
    book.total(wd, dN + 1, 5, f"=SUM(E{d0}:E{dN})", book.cur)
    book.total(wd, dN + 1, 6, f"=D{dN + 1}-E{dN + 1}", book.cur)

    # group summary
    book.header(wd, k0, 10, ["Group", "Planned", "Actual", "Left"])
    for i in range(len(groups)):
        r = d0 + i
        book.calc(wd, r, 10, f'={R(S, 7, 23 + i)}')
        book.calc(wd, r, 11, f"=SUMIFS($D${d0}:$D${dN},$C${d0}:$C${dN},J{r})", book.cur)
        book.calc(wd, r, 12, f"=SUMIFS($E${d0}:$E${dN},$C${d0}:$C${dN},J{r})", book.cur)
        book.calc(wd, r, 13, f"=K{r}-L{r}", book.cur)
    book.cf_cell(wd, f"M{d0}:M{d0 + len(groups) - 1}", "lessThan", [0], CLAY)
    wd.freeze_panes = "A6"

    n = len(cats)
    book.bar_chart(wd, "B11", Reference(wd, min_col=2, min_row=d0, max_row=d0 + n - 1),
                   [(wd, 4, k0, d0 + n - 1), (wd, 5, k0, d0 + n - 1)],
                   "Planned vs actual by category", w=19, h=9.5, colors=["C9BBA0", OAK],
                   numfmt=book.cur0)
    book.pie_chart(wd, "J11", Reference(wd, min_col=10, min_row=d0, max_row=d0 + len(groups) - 1),
                   Reference(wd, min_col=12, min_row=k0, max_row=d0 + len(groups) - 1),
                   "Spending by group", w=11.5, h=9.5, n=len(groups))

    # ------------------------------------------------------------- Year / Periods view
    if period in ("monthly", "annual", "semester"):
        Y = "Year View"
        wy = book.sheet(Y, "Year at a Glance", "Actual spending by category, month by month",
                        desc="Twelve months of actual spending by category (calendar year of the "
                             "period start date).", widths=[24] + [10.5] * 12 + [12], ncols=15)
        book.header(wy, 6, 2, ["Category"] + [""] * 12 + ["Year total"])
        for m in range(12):
            col = 3 + m
            f = f"=DATE(YEAR({sd}),1,1)" if m == 0 else f"=EDATE({CL(col - 1)}6,1)"
            cell = wy.cell(6, col, f)
            cell.number_format = book.mon
        y0, yN = 7, 7 + CAT_ROWS - 1
        for i in range(CAT_ROWS):
            r = y0 + i
            book.calc(wy, r, 2, f'={R(D, 2, d0 + i)}')
            for m in range(12):
                col = 3 + m
                L = CL(col)
                book.calc(wy, r, col, f'=IF($B{r}="","",SUMIFS({tA},{tC},$B{r},{tT},"Expense",'
                                      f'{tD},">="&{L}$6,{tD},"<="&EOMONTH({L}$6,0)))', book.cur0)
            book.calc(wy, r, 15, f'=IF($B{r}="","",SUM(C{r}:N{r}))', book.cur0, bold=True)
        book.label(wy, yN + 1, 2, "Total spent", bold=True)
        book.label(wy, yN + 2, 2, "Income received", bold=True)
        book.label(wy, yN + 3, 2, "Net", bold=True)
        for m in range(13):
            col = 3 + m
            L = CL(col)
            book.total(wy, yN + 1, col, f"=SUM({L}{y0}:{L}{yN})", book.cur0)
            if m < 12:
                book.calc(wy, yN + 2, col, f'=SUMIFS({tA},{tT},"Income",{tD},">="&{L}$6,'
                                           f'{tD},"<="&EOMONTH({L}$6,0))', book.cur0)
            else:
                book.calc(wy, yN + 2, col, f"=SUM(C{yN + 2}:N{yN + 2})", book.cur0)
            book.calc(wy, yN + 3, col, f"={L}{yN + 2}-{L}{yN + 1}", book.cur0, bold=True)
        book.cf_signed(wy, f"C{yN + 3}:O{yN + 3}")
        wy.freeze_panes = "C7"
        book.bar_chart(wy, f"B{yN + 6}", Reference(wy, min_col=3, max_col=14, min_row=6),
                       [], "Monthly spending vs income", w=24, h=8, numfmt=book.cur0)
        ch = wy._charts[-1]
        from openpyxl.chart import Series
        s1 = Series(Reference(wy, min_col=3, max_col=14, min_row=yN + 1), title="Spent")
        s2 = Series(Reference(wy, min_col=3, max_col=14, min_row=yN + 2), title="Income")
        ch.series.extend([s2, s1])
        book._color_series(ch, ["C9BBA0", OAK])
    else:
        P = "Periods"
        plen = 7 if period == "weekly" else 14
        nper = {"weekly": 52, "biweekly": 26, "semi_monthly": 24}[period]
        wp = book.sheet(P, "Pay Periods", f"Every {PERIOD_LABEL[period].lower()} period of the year",
                        desc=f"All {nper} periods at a glance: income, spending and what's left.",
                        widths=[8, 14, 14, 14, 14, 14, 14, 12], ncols=10)
        book.header(wp, 6, 2, ["#", "Starts", "Ends", "Income", "Spent", "Planned", "Left", "Status"])
        for i in range(nper):
            r = 7 + i
            book.calc(wp, r, 2, i + 1, align="center")
            if period == "semi_monthly":
                book.calc(wp, r, 3, f"=IF(MOD(B{r},2)=1,EDATE({sd},(B{r}-1)/2),EDATE({sd},(B{r}-2)/2)+15)",
                          book.date)
                book.calc(wp, r, 4, f"=IF(MOD(B{r},2)=1,C{r}+14,EOMONTH(C{r},0))", book.date)
            else:
                book.calc(wp, r, 3, f"={sd}+{plen}*(B{r}-1)", book.date)
                book.calc(wp, r, 4, f"=C{r}+{plen - 1}", book.date)
            book.calc(wp, r, 5, f'=SUMIFS({tA},{tT},"Income",{tD},">="&C{r},{tD},"<="&D{r})', book.cur0)
            book.calc(wp, r, 6, f'=SUMIFS({tA},{tT},"Expense",{tD},">="&C{r},{tD},"<="&D{r})', book.cur0)
            book.calc(wp, r, 7, f"={tot_plan}", book.cur0)
            book.calc(wp, r, 8, f"=G{r}-F{r}", book.cur0)
            book.calc(wp, r, 9, f'=IF(F{r}=0,"",IF(F{r}>G{r},"Over","On track"))', align="center")
        book.cf_status(wp, f"I7:I{6 + nper}", "$I7")
        book.cf_cell(wp, f"H7:H{6 + nper}", "lessThan", [0], CLAY)
        wp.freeze_panes = "A7"
        book.bar_chart(wp, "K6", Reference(wp, min_col=2, min_row=7, max_row=6 + nper),
                       [(wp, 6, 6, 6 + nper), (wp, 7, 6, 6 + nper)], "Spent vs planned, by period",
                       w=20, h=9, colors=[OAK, "C9BBA0"], numfmt=book.cur0)

    extra_steps = BX.extras(book, ctx)

    unit = {"monthly": "month", "biweekly": "two weeks", "weekly": "week", "annual": "year",
            "semester": "semester (four months)", "semi_monthly": "half-month"}[period]
    method_step = {
        "zero_based": "Assign income to categories until 'Left to assign' on Setup reads zero.",
        "50_30_20": "Tag each category Needs, Wants or Savings & Debt; Setup shows how close you "
                    "are to 50/30/20.",
        "envelope": "Mark spending categories as 'Cash envelope'; Setup tells you how much cash "
                    "to withdraw.",
        "standard": "Enter a planned amount for each category; aim for a positive planned surplus.",
    }[method]
    if mode == "pay_yourself_first":
        method_step = "Set the save-first percentage; Setup moves that amount to savings before spending."
    steps = [
        ("Set the period", f"On Setup, enter the start date. The budget covers one {unit}."),
        ("Add income & categories", "List expected income and your categories. " + method_step),
        ("Log transactions", "On Transactions, add each purchase (and income) with a category "
                             "from the dropdown."),
        ("Check the Dashboard", "Planned vs actual updates instantly. Moss = on track, "
                                "Clay = over."),
    ]
    if extra_steps:
        steps = steps[:2] + extra_steps[:1] + steps[3:] if len(extra_steps) == 1 else steps[:2] + extra_steps[:2]
    book.build_start(steps)
    return book


def _sample_transactions(book, cats, planned, incomes, income_names, period, start, accts):
    rng = book.rng
    out = []
    months = {"annual": 12, "semester": 4}.get(period, 1)
    span = days_in(start, "monthly" if months > 1 else period)
    over = set(rng.sample(range(len(cats)), k=min(2, len(cats))))
    for m in range(months):
        mstart = month_starts(start.year, 12, start.month)[m] if months > 1 else start
        mspan = days_in(mstart, "monthly") if months > 1 else span
        # income
        for nm, inc in zip(income_names, incomes):
            amt = inc / months
            out.append((mstart + dt.timedelta(days=min(mspan - 1, rng.randint(0, 2))), nm, None,
                        accts[0], "Income", round(amt, 2)))
        for i, (c, p) in enumerate(zip(cats, planned)):
            p = p / months
            if is_one_shot(c):
                factor = 1.0
                k = 1
            else:
                factor = rng.uniform(1.08, 1.22) if i in over else rng.uniform(0.45, 0.88)
                k = max(1, min(6, int(p // 70) + 1)) if period != "weekly" else max(1, min(3, int(p // 50) + 1))
            total = p * factor
            weights = [rng.uniform(0.6, 1.4) for _ in range(k)]
            sw = sum(weights)
            names = merchants_for(c)
            for j in range(k):
                d = mstart + dt.timedelta(days=rng.randint(0, mspan - 1))
                acct = accts[0] if is_one_shot(c) else rng.choice(accts[:3])
                if "envelope" in str(book.params.get("method", "")).lower() and not is_one_shot(c):
                    acct = "Cash"
                out.append((d, rng.choice(names), c, acct, "Expense", round(total * weights[j] / sw, 2)))
    out.sort(key=lambda t: t[0])
    return out[:TX_ROWS]
