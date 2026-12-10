"""Extra sheets for savings-goal templates whose names promise a calculation, not just a goal list."""
import datetime as dt

from openpyxl.chart import Reference

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, R
from archetypes.common import typical_amount


def extras(book, g0):
    p, sl = book.params, book.slug
    G = "Goals"
    ws = book.wb[G]
    steps = []
    if p.get("months_of_expenses"):
        steps.append(_fund_size(book, ws, g0))
    if "down-payment" in sl:
        steps.append(_home_target(book, ws, g0))
    if p.get("projection") or "529" in sl:
        steps.append(_college(book))
    if p.get("per_child") or "allowance" in sl:
        steps.append(_allowance(book))
    return [s for s in steps if s]


def _fund_size(book, wg, g0):
    F = "Fund Size"
    months = [int(m) for m in book.params.get("months_of_expenses") if str(m).isdigit()] or [3, 6, 12]
    ws = book.sheet(F, "Emergency Fund Size", "Essential costs x months of cover = your target",
                    desc="Essential monthly costs and the target for each number of months; the chosen target feeds Goals.",
                    widths=[34, 16, 3, 22, 16], ncols=7)
    book.header(ws, 6, 2, ["Essential cost", "Per month"])
    ess = ["Rent / mortgage", "Utilities", "Groceries", "Insurance", "Transportation", "Minimum debt payments",
           "Phone & internet", "Childcare / other essentials"]
    for i in range(12):
        r = 7 + i
        n = ess[i] if i < len(ess) else None
        book.inp(ws, r, 2, n)
        book.inp(ws, r, 3, typical_amount(n) if n else None, book.cur0)
    book.label(ws, 19, 2, "Essentials per month", bold=True)
    book.total(ws, 19, 3, "=SUM(C7:C18)", book.cur0)
    book.header(ws, 6, 5, ["Months of cover", "Target"])
    for i, m in enumerate(months[:4]):
        r = 7 + i
        book.inp(ws, r, 5, m, "0", align="center")
        book.calc(ws, r, 6, f"=E{r}*$C$19", book.cur0, bold=True)
    book.label(ws, 13, 5, "Months you're aiming for", bold=True)
    book.inp(ws, 13, 6, months[min(1, len(months) - 1)], "0", align="center")
    book.label(ws, 14, 5, "Your target", bold=True)
    book.total(ws, 14, 6, "=F13*C19", book.cur0)
    ws.column_dimensions["E"].width = 26
    book.kpi(ws, 22, 2, "Your emergency fund target", "=F14", book.cur0, span=2)
    book.inp(wg, g0, 2, "Emergency fund")
    book.inp(wg, g0, 3, f"='{F}'!$F$14", book.cur0)
    return ("Size the fund", "On Fund Size, list essential monthly costs and choose how many months to cover; "
                             "the target flows into Goals.")


def _home_target(book, wg, g0):
    H = "Home Target"
    ca = book.region["key"] == "CA"
    ws = book.sheet(H, "Down Payment Target", "From home price to the cash you need",
                    desc="Home price, down-payment % and closing costs give the targets used on Goals.",
                    widths=[36, 16, 3, 30], ncols=6)
    rows = [("Target home price", 550000 if ca else 400000, book.cur0), ("Down payment (%)", 0.10, "0%"),
            ("Closing costs (% of price)", 0.03, "0.0%")]
    for i, (lab, v, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, v, fmt, align="right")
    res = [("Down payment", "=C7*C8"), ("Closing costs", "=C7*C9"), ("Total cash needed", "=C11+C12")]
    for i, (lab, f) in enumerate(res):
        book.label(ws, 11 + i, 2, lab, bold=i == 2)
        (book.total if i == 2 else book.calc)(ws, 11 + i, 3, f, book.cur0)
    book.note(ws, 15, 2, "Under 20% down usually means mortgage insurance; check minimum down-payment rules.")
    book.kpi(ws, 17, 2, "Total cash needed", "=C13", book.cur0, span=2)
    book.inp(wg, g0, 2, "Down payment")
    book.inp(wg, g0, 3, f"='{H}'!$C$11", book.cur0)
    book.inp(wg, g0 + 1, 2, "Closing costs")
    book.inp(wg, g0 + 1, 3, f"='{H}'!$C$12", book.cur0)
    return ("Set the home target", "On Home Target, enter the price, down-payment % and closing costs; Goals uses them.")


def _college(book):
    C = "College Projection"
    us = book.region["key"] == "US"
    ws = book.sheet(C, "College Cost Projection", "Each child's projected balance vs projected cost",
                    desc="Per child: projected savings at 18 vs projected college cost, and the monthly deposit needed.",
                    widths=[16, 8, 14, 13, 10, 15, 12, 10, 15, 15, 14, 15], ncols=14)
    book.label(ws, 6, 2, "College cost inflation")
    book.inp(ws, 6, 4, 0.05, "0.0%")
    book.header(ws, 8, 2, ["Child", "Age", "Balance today", "Monthly deposit", "Return", "Annual cost today",
                           "Years of school", "Years to go", "Projected cost", "Projected balance", "Gap",
                           "Deposit needed / month"])
    kids = [("Child 1", 4, 12000, 250, 0.06, 26000 if us else 20000, 4), ("Child 2", 1, 3000, 150, 0.06, 26000 if us else 20000, 4)]
    for i in range(4):
        r = 9 + i
        k = kids[i] if i < len(kids) else (None,) * 7
        for j, fmt in enumerate([None, "0", book.cur0, book.cur0, "0.0%", book.cur0, "0"]):
            book.inp(ws, r, 2 + j, k[j], fmt, align="center" if j in (1, 6) else None)
        book.calc(ws, r, 9, f'=IF(B{r}="","",MAX(0,18-C{r}))', "0", align="center")
        book.calc(ws, r, 10, f'=IF(B{r}="","",G{r}*(1+$D$6)^I{r}*IF($D$6=0,H{r},((1+$D$6)^H{r}-1)/$D$6))', book.cur0)
        book.calc(ws, r, 11, f'=IF(B{r}="","",FV(F{r}/12,I{r}*12,-E{r},-D{r}))', book.cur0)
        book.calc(ws, r, 12, f'=IF(B{r}="","",MAX(0,J{r}-K{r}))', book.cur0, bold=True)
        book.calc(ws, r, 13, f'=IF(OR(B{r}="",I{r}=0),"",PMT(F{r}/12,I{r}*12,D{r},-J{r}))', book.cur0, bold=True)
    book.cf_cell(ws, "L9:L12", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.note(ws, 13, 2, "Projected cost = this year's cost grown by college inflation, for each year of school starting at 18.")
    book.bar_chart(ws, "B16", Reference(ws, min_col=2, min_row=9, max_row=10), [(ws, 10, 8, 10), (ws, 11, 8, 10)],
                   "Projected cost vs projected balance", w=18, h=8, colors=[CLAY, MOSS], numfmt=book.cur0)
    return ("Project the cost", "On College Projection, enter each child's age, balance, deposit and today's cost; "
                                "it shows the gap and the deposit needed.")


def _allowance(book):
    A, L = "Allowance", "Jar Ledger"
    ws = book.sheet(A, "Allowance & Jars", "Each child's allowance split into spend, save and give",
                    desc="Per child: weekly allowance, jar split, chores paid, jar balances and a savings goal.",
                    widths=[14, 12, 9, 9, 9, 13, 13, 13, 13, 14, 12], ncols=13)
    book.header(ws, 6, 2, ["Child", "Weekly allowance", "Spend %", "Save %", "Give %", "Spend jar", "Save jar",
                           "Give jar", "Savings goal", "Goal progress"])
    kids = [("Maya", 10, 0.5, 0.4, 0.1, 60), ("Leo", 6, 0.6, 0.3, 0.1, 40)]
    lg = lambda c: f"'{L}'!${c}$7:${c}$406"
    for i in range(6):
        r = 7 + i
        k = kids[i] if i < len(kids) else (None,) * 6
        book.inp(ws, r, 2, k[0])
        book.inp(ws, r, 3, k[1], book.cur)
        for j in range(3):
            book.inp(ws, r, 4 + j, k[2 + j], "0%", align="center")
        for j, jar in enumerate(("Spend", "Save", "Give")):
            book.calc(ws, r, 7 + j, f'=IF(B{r}="","",SUMIFS({lg("F")},{lg("C")},B{r},{lg("E")},"{jar}"))', book.cur)
        book.inp(ws, r, 10, k[5], book.cur0)
        book.calc(ws, r, 11, f'=IF(OR(B{r}="",N(J{r})=0),"",MIN(1,H{r}/J{r}))', "0%", align="center")
    book.cf_expr(ws, "D7:F12", "AND($B7<>\"\",ROUND($D7+$E7+$F7,4)<>1)", CLAY, CLAY_TINT, True)
    book.note(ws, 13, 2, "Split % must total 100%. Allowance and chore money are split into jars automatically on the "
                         "Jar Ledger; spending and giving come out of their jars.")
    lw = book.sheet(L, "Jar Ledger", "Allowance, chores, spending and giving, per child",
                    desc="Every allowance, chore payment, purchase and gift, posted to each child's jars.",
                    widths=[13, 14, 16, 12, 12, 13, 26], ncols=9)
    book.header(lw, 6, 2, ["Date", "Child", "Type", "Amount", "Jar", "Jar change", "Note"])
    rows = []
    for w in range(6):
        d = book.anchor + dt.timedelta(days=7 * w)
        for k in kids:
            rows += [(d, k[0], "Allowance", k[1], "Spend", k[2]), (d, k[0], "Allowance", k[1], "Save", k[3]),
                     (d, k[0], "Allowance", k[1], "Give", k[4])]
    rows += [(book.anchor + dt.timedelta(days=10), "Maya", "Chore", 5, "Save", 1.0),
             (book.anchor + dt.timedelta(days=20), "Leo", "Spend", 8, "Spend", -1.0),
             (book.anchor + dt.timedelta(days=30), "Maya", "Give", 4, "Give", -1.0)]
    rows.sort(key=lambda t: t[0])
    for i in range(400):
        r = 7 + i
        x = rows[i] if i < len(rows) else None
        book.inp(lw, r, 2, x[0] if x else None, book.date)
        book.inp(lw, r, 3, x[1] if x else None)
        book.inp(lw, r, 4, x[2] if x else None)
        book.inp(lw, r, 5, (x[3] * abs(x[5]) if x[2] == "Allowance" else x[3]) if x else None, book.cur)
        book.inp(lw, r, 6, x[4] if x else None, align="center")
        book.calc(lw, r, 7, f'=IF(E{r}="","",IF(OR(D{r}="Spend",D{r}="Give"),-E{r},E{r}))', book.cur, border=False)
    # jar balances use the signed change column
    for i in range(6):
        r = 7 + i
        for j, jar in enumerate(("Spend", "Save", "Give")):
            ws.cell(r, 7 + j).value = (f'=IF(B{r}="","",SUMIFS(\'{L}\'!$G$7:$G$406,\'{L}\'!$C$7:$C$406,B{r},'
                                       f'\'{L}\'!$F$7:$F$406,"{jar}"))')
    book.dv_list(lw, "C7:C406", f"'{A}'!$B$7:$B$12")
    book.dv_list(lw, "D7:D406", ["Allowance", "Chore", "Gift", "Spend", "Give"], strict=True)
    book.dv_list(lw, "F7:F406", ["Spend", "Save", "Give"], strict=True)
    lw.freeze_panes = "A7"
    book.note(lw, 4, 6, "Allowance rows: one row per jar (amount x that jar's %).", )
    return ("Set up the jars", "On Allowance, enter each child's weekly allowance and spend/save/give split; log money "
                               "in and out on the Jar Ledger.")
