"""Arrears catch-up planners and exit calculators (each matches the template's name).

  arrears          missed payments + fees = arrears balance; catch-up payment on top of the regular payment;
                   interest / penalty on arrears; months to catch up, caught-up date; contact log.
                   debt_type: mortgage-arrears, rent-arrears, cra-tax-debt, irs-tax-debt
  overdraft_exit   overdraft balance, interest + monthly fee; months to exit, cost of staying, cushion rebuild
  title_loan_exit  keep rolling over vs pay down vs refinance; months to exit and total cost of each
  timeshare_exit   cost of keeping (fees rising, assessments, loan) vs deed-back / resale / exit company
"""
import datetime as dt

from openpyxl.chart import Reference
from openpyxl.chart.series import SeriesLabel

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R, RNG

MONTHS = 120


def _d(book, y_off, m):
    y = book.anchor.year + y_off
    return dt.date(y, m, 1)


ARREARS = {
    "mortgage": dict(
        regular=("Regular mortgage payment", 2190), apr=0.0489, pen=0.0, catch=450, months=12,
        who="lender", table=("Due date", "Payment due", "Paid"), dates=True,
        missed=[(-1, 10, 2190, 0), (-1, 11, 2190, 1000), (-1, 12, 2190, 2190)],
        fees=[("Late charges", 150), ("Lender arrears admin fee", 250)],
        apr_note="Most lenders charge the mortgage rate on arrears; check your statement.",
        log=[("Lender collections", "Asked for a repayment agreement: arrears over 12 months.", "Send budget by Friday")]),
    "rent": dict(
        regular=("Monthly rent", 1850), apr=0.0, pen=0.0, catch=300, months=10,
        who="landlord", table=("Rent due date", "Rent due", "Paid"), dates=True,
        missed=[(-1, 10, 1850, 900), (-1, 11, 1850, 0), (-1, 12, 1850, 1850)],
        fees=[("Late fee (October)", 50), ("Late fee (November)", 50)],
        apr_note="Rent arrears usually carry no interest; enter a rate only if your lease or agreement sets one.",
        log=[("Landlord", "Agreed: full rent on the 1st plus 300 a month toward arrears.", "Get it in writing")]),
    "cra": dict(
        regular=("Current-year tax instalments (per month)", 400), apr=0.09, pen=0.0, catch=600, months=18,
        who="CRA", table=("Tax year", "Balance assessed", "Paid"), dates=False,
        missed=[("2024", 6800, 1500), ("2025", 3200, 0)],
        fees=[("Late-filing penalty", 320)],
        apr_note="Use the rate on your notice. CRA sets it each quarter and compounds daily; this sheet compounds "
                 "monthly, so treat the result as an estimate.",
        log=[("CRA collections", "Proposed 600 a month by pre-authorized debit.", "Confirm agreement letter")]),
    "irs": dict(
        regular=("Current-year estimated tax (per month)", 350), apr=0.07, pen=0.0025, catch=400, months=24,
        who="IRS", table=("Tax year", "Balance assessed", "Paid"), dates=False,
        missed=[("2023", 5400, 1000), ("2024", 2900, 0)],
        fees=[("Penalties assessed", 610), ("Installment agreement setup fee", 22)],
        apr_note="Use the rates on your notice. Interest compounds daily at the IRS; this sheet compounds monthly, "
                 "so treat the result as an estimate. The failure-to-pay penalty is charged monthly on the unpaid tax.",
        log=[("IRS (phone)", "Requested installment agreement at 400 a month.", "Watch for confirmation notice")]),
    "utility": dict(
        regular=("Current monthly utility bills", 310), apr=0.0, pen=0.0, catch=150, months=6,
        who="utility", table=("Bill due date", "Amount billed", "Paid"), dates=True,
        missed=[(-1, 10, 285, 100), (-1, 11, 330, 0), (-1, 12, 360, 200)],
        fees=[("Late payment charges", 28), ("Reconnection fee (if disconnected)", 0)],
        apr_note="Most utilities charge a late fee, not interest; enter a rate only if your bill shows one.",
        log=[("Utility customer service", "Arrangement: current bill + 150 a month. Shut-off notice date: Jan 20.",
              "Confirm arrangement number")]),
}


def _kind(book):
    k = " ".join(str(book.params.get(x) or "") for x in ("debt_type", "variant")) + " " + book.slug
    for key in ("mortgage", "rent", "cra", "irs", "utility"):
        if key in k:
            return key
    return "mortgage"


def arrears(book):
    cfg = ARREARS[_kind(book)]
    A, P, D, L = "Arrears", "Catch-Up Plan", "Dashboard", "Contact Log"
    who = cfg["who"]
    ws = book.sheet(A, "Your Arrears", "What is behind, and the catch-up payment that clears it",
                    desc="Missed or short payments plus fees and charges make the arrears balance; set the catch-up "
                         "payment you will add on top of the regular payment.",
                    widths=[30, 15, 15, 15, 3, 30, 14], ncols=8)
    book.section(ws, 6, 2, "Your plan", 4)
    rows = [(cfg["regular"][0], cfg["regular"][1], book.cur),
            ("Interest rate on arrears (APR)", cfg["apr"], "0.00%"),
            ("Monthly penalty rate on arrears", cfg["pen"], "0.00%"),
            ("Catch-up payment per month", cfg["catch"], book.cur),
            ("First catch-up month", book.anchor, book.month),
            ("Months you want to clear it in", cfg["months"], "0")]
    book.input_block(ws, 7, 2, rows)
    book.note(ws, 8, 4, cfg["apr_note"][:95])
    book.note(ws, 10, 4, "Paid on top of the regular payment, until the arrears are cleared.")
    book.section(ws, 14, 2, "Missed or short payments", 4)
    book.section(ws, 14, 7, "Fees and charges", 2)
    t = cfg["table"]
    book.header(ws, 15, 2, [t[0], t[1], t[2], "Shortfall"])
    book.header(ws, 15, 7, ["Fee or charge", "Amount"])
    for i in range(12):
        r = 16 + i
        m = cfg["missed"][i] if i < len(cfg["missed"]) else None
        if cfg["dates"]:
            book.inp(ws, r, 2, _d(book, m[0], m[1]) if m else None, book.date)
            due, paid = (m[2], m[3]) if m else (None, None)
        else:
            book.inp(ws, r, 2, m[0] if m else None)
            due, paid = (m[1], m[2]) if m else (None, None)
        book.inp(ws, r, 3, due, book.cur)
        book.inp(ws, r, 4, paid, book.cur)
        book.calc(ws, r, 5, f'=IF(C{r}="","",MAX(0,C{r}-N(D{r})))', book.cur)
        f = cfg["fees"][i] if i < len(cfg["fees"]) else (None, None)
        book.inp(ws, r, 7, f[0])
        book.inp(ws, r, 8, f[1], book.cur)
    book.dv_number(ws, "C16:D27")
    book.dv_number(ws, "H16:H27")
    book.label(ws, 28, 2, "Total", bold=True)
    for c in (3, 4, 5):
        book.total(ws, 28, c, f"=SUM({CL(c)}16:{CL(c)}27)", book.cur)
    book.label(ws, 28, 7, "Total fees", bold=True)
    book.total(ws, 28, 8, "=SUM(H16:H27)", book.cur)
    book.section(ws, 30, 2, "Where you stand", 4)
    book.label(ws, 31, 2, "Arrears balance", bold=True)
    book.total(ws, 31, 3, "=E28+H28", book.cur)
    book.label(ws, 32, 2, "Catch-up payment to clear it in your months")
    book.calc(ws, 32, 3, "=IF(C31<=0,0,IF(C8/12+C9=0,C31/MAX(1,C12),PMT(C8/12+C9,MAX(1,C12),-C31)))", book.cur,
              bold=True)
    book.label(ws, 33, 2, "Total to pay each month while catching up")
    book.calc(ws, 33, 3, "=C7+C10", book.cur, bold=True)
    book.label(ws, 34, 2, "Interest and penalty, first month")
    book.calc(ws, 34, 3, "=ROUND(C31*C8/12,2)+ROUND(C31*C9,2)", book.cur)
    book.cf_expr(ws, "C10", "AND(C31>0,C10<=C34)", CLAY, CLAY_TINT, True)
    book.note(ws, 35, 2, "Clay catch-up payment = it does not cover the monthly interest and penalty, so the arrears grow.")
    ws.freeze_panes = "A6"

    wp = book.sheet(P, "Catch-Up Plan", "Regular payment plus catch-up, month by month",
                    desc="Month-by-month plan: the regular payment, interest and penalty on the arrears, the catch-up "
                         "payment and the arrears left. Nothing to type here.",
                    widths=[8, 11, 14, 14, 14, 14, 14, 14], ncols=9)
    book.header(wp, 7, 2, ["Month", "Date", cfg["regular"][0].split(" (")[0], "Arrears at start", "Interest & penalty",
                           "Catch-up paid", "Total paid", "Arrears left"])
    f0, fN = 8, 8 + MONTHS - 1
    for i in range(MONTHS):
        r = f0 + i
        prev = R(A, 3, 31) if i == 0 else f"I{r - 1}"
        book.calc(wp, r, 2, i + 1, align="center", border=False)
        book.calc(wp, r, 3, f"=EDATE({R(A, 3, 11)},B{r}-1)", book.month, border=False)
        book.calc(wp, r, 4, f"={R(A, 3, 7)}", book.cur, border=False)
        book.calc(wp, r, 5, f"=MAX(0,{prev})", book.cur, border=False)
        book.calc(wp, r, 6, f"=IF(E{r}<=0,0,ROUND(E{r}*{R(A, 3, 8)}/12,2)+ROUND(E{r}*{R(A, 3, 9)},2))", book.cur,
                  border=False)
        book.calc(wp, r, 7, f"=IF(E{r}<=0,0,MIN(E{r}+F{r},{R(A, 3, 10)}))", book.cur, border=False)
        book.calc(wp, r, 8, f"=D{r}+G{r}", book.cur, border=False)
        book.calc(wp, r, 9, f"=IF(E{r}<=0,0,ROUND(E{r}+F{r}-G{r},2))", book.cur, border=False, bold=True)
    book.cf_cell(wp, f"I{f0}:I{fN}", "equal", [0], MOSS)
    wp.freeze_panes = "A8"

    wd = book.sheet(D, "Catch-Up Dashboard", f"When you are caught up with the {who}",
                    desc="Arrears today, the monthly total, months to catch up, the caught-up month and the interest "
                         "and penalties paid on the way.", widths=[22, 14, 22, 14, 22, 14], ncols=8)
    cr = lambda c: RNG(P, c, f0, c, fN)
    book.kpi(wd, 6, 2, "Arrears today", f"={R(A, 3, 31)}", book.cur0)
    book.kpi(wd, 6, 4, "Each month while catching up", f"={R(A, 3, 33)}", book.cur0)
    book.kpi(wd, 6, 6, "Months to catch up",
             f'=IF({R(A, 3, 31)}<=0,0,IF({R(P, 9, fN)}>0,"10+ yrs",COUNTIF({cr(9)},">0")+1))', book.num)
    book.kpi(wd, 9, 2, "Caught up by", f'=IF(ISNUMBER(F7),IF(F7=0,{R(A, 3, 11)},EDATE({R(A, 3, 11)},F7-1)),"—")',
             book.month)
    book.kpi(wd, 9, 4, "Interest & penalty in the plan", f"=SUM({cr(6)})", book.cur0)
    book.kpi(wd, 9, 6, "Catch-up total paid", f"=SUM({cr(7)})", book.cur0)
    book.line_chart(wd, "B13", Reference(wp, min_col=3, min_row=f0, max_row=f0 + 35), [(wp, 9, 7, f0 + 35)],
                    "Arrears left, first 3 years", w=20, h=8, colors=[CLAY], numfmt=book.cur0)
    wd._charts[-1].x_axis.number_format = "mmm yy"

    wl = book.sheet(L, f"{who[:1].upper() + who[1:]} Contact Log", "Every call, letter and agreement, in writing",
                    desc=f"Date, who you spoke with at the {who}, what was said or agreed, and the next step.",
                    widths=[14, 22, 50, 28], ncols=6)
    book.header(wl, 6, 2, ["Date", "Who", "What was said or agreed", "Next step / by when"])
    for i in range(40):
        r = 7 + i
        s = cfg["log"][i] if i < len(cfg["log"]) else None
        book.inp(wl, r, 2, book.anchor - dt.timedelta(days=5) if s else None, book.date)
        book.inp(wl, r, 3, s[0] if s else None)
        book.inp(wl, r, 4, s[1] if s else None)
        book.inp(wl, r, 5, s[2] if s else None)
    wl.freeze_panes = "A7"

    book.build_start([
        ("List what was missed", f"On Arrears, enter each missed or short payment and any fees the {who} added."),
        ("Set the catch-up payment", "Type the extra you can pay each month on top of the regular payment, or use "
                                     "the suggested amount for the months you want."),
        ("Follow the plan", "Catch-Up Plan shows the total to pay each month and the arrears left."),
        ("Keep a record", f"Log every call and letter on the contact log; get any agreement with the {who} in writing."),
    ])
    return book


# ---------------------------------------------------------------- overdraft
def overdraft_exit(book):
    O, P, D = "Overdraft", "Exit Plan", "Dashboard"
    ws = book.sheet(O, "Your Overdraft", "Clear it with a set monthly amount, then rebuild a cushion",
                    desc="Overdraft balance, limit, interest rate and monthly fee, the amount you can put toward it, and "
                         "the cash cushion to rebuild afterwards.", widths=[34, 15, 48], ncols=6)
    book.section(ws, 6, 2, "Overdraft", 3)
    book.input_block(ws, 7, 2, [("Overdraft balance (amount below zero)", 1400, book.cur),
                                ("Overdraft limit", 2000, book.cur),
                                ("Overdraft interest rate (APR)", 0.21, "0.00%"),
                                ("Monthly overdraft fee", 5, book.cur),
                                ("Amount you can put toward it each month", 200, book.cur),
                                ("First month", book.anchor, book.month),
                                ("Cushion to rebuild after (so you don't slip back)", 500, book.cur)])
    book.section(ws, 15, 2, "Where you stand", 3)
    book.label(ws, 16, 2, "Limit still available")
    book.calc(ws, 16, 3, "=MAX(0,C8-C7)", book.cur)
    book.label(ws, 17, 2, "Interest + fee this month")
    book.calc(ws, 17, 3, "=ROUND(C7*C9/12,2)+IF(C7>0,C10,0)", book.cur)
    book.label(ws, 18, 2, "Cost of staying overdrawn for a year", bold=True)
    book.calc(ws, 18, 3, "=ROUND(C7*C9,2)+12*IF(C7>0,C10,0)", book.cur, bold=True)
    book.note(ws, 18, 4, "If the balance stays where it is and you only cover interest and fees.")
    book.cf_expr(ws, "C11", "C11<=C17", CLAY, CLAY_TINT, True)
    book.note(ws, 11, 4, "Must be more than interest + fee, or the balance never falls.")

    wp = book.sheet(P, "Exit Plan", "Month by month out of the overdraft, then into a cushion",
                    desc="Each month: interest, fee, your payment, the overdraft left, and what goes to the cushion "
                         "once the overdraft is cleared.", widths=[8, 11, 14, 12, 10, 13, 14, 13, 13], ncols=10)
    book.header(wp, 7, 2, ["Month", "Date", "Overdraft at start", "Interest", "Fee", "Payment", "Overdraft left",
                           "To cushion", "Cushion"])
    f0, fN = 8, 8 + 59
    for i in range(60):
        r = f0 + i
        prev = R(O, 3, 7) if i == 0 else f"H{r - 1}"
        pc = "0" if i == 0 else f"J{r - 1}"
        book.calc(wp, r, 2, i + 1, align="center", border=False)
        book.calc(wp, r, 3, f"=EDATE({R(O, 3, 12)},B{r}-1)", book.month, border=False)
        book.calc(wp, r, 4, f"=MAX(0,{prev})", book.cur, border=False)
        book.calc(wp, r, 5, f"=IF(D{r}<=0,0,ROUND(D{r}*{R(O, 3, 9)}/12,2))", book.cur, border=False)
        book.calc(wp, r, 6, f"=IF(D{r}<=0,0,{R(O, 3, 10)})", book.cur, border=False)
        book.calc(wp, r, 7, f"=IF(D{r}<=0,0,MIN(D{r}+E{r}+F{r},{R(O, 3, 11)}))", book.cur, border=False)
        book.calc(wp, r, 8, f"=IF(D{r}<=0,0,ROUND(D{r}+E{r}+F{r}-G{r},2))", book.cur, border=False, bold=True)
        book.calc(wp, r, 9, f"=IF(H{r}>0,0,MIN({R(O, 3, 11)}-G{r},MAX(0,{R(O, 3, 13)}-{pc})))", book.cur, border=False)
        book.calc(wp, r, 10, f"={pc}+I{r}", book.cur, border=False)
    book.cf_cell(wp, f"H{f0}:H{fN}", "equal", [0], MOSS)
    wp.freeze_panes = "A8"

    wd = book.sheet(D, "Overdraft Exit Dashboard", "The month you're out, and what it cost",
                    desc="Months to clear the overdraft, the month you're out, interest and fees paid on the way, "
                         "and when the cushion is rebuilt.", widths=[22, 14, 22, 14, 22, 14], ncols=8)
    cr = lambda c: RNG(P, c, f0, c, fN)
    book.kpi(wd, 6, 2, "Months to exit", f'=IF({R(O, 3, 7)}<=0,0,IF({R(P, 8, fN)}>0,"5+ yrs",COUNTIF({cr(8)},">0")+1))',
             book.num)
    book.kpi(wd, 6, 4, "Out of overdraft by", f'=IF(ISNUMBER(B7),EDATE({R(O, 3, 12)},MAX(0,B7-1)),"—")', book.month)
    book.kpi(wd, 6, 6, "Interest + fees on the way out", f"=SUM({cr(5)})+SUM({cr(6)})", book.cur0)
    book.kpi(wd, 9, 2, "Cost of staying a year", f"={R(O, 3, 18)}", book.cur0)
    book.kpi(wd, 9, 4, "Cushion rebuilt by",
             f'=IF({R(P, 10, fN)}<{R(O, 3, 13)},"5+ yrs",EDATE({R(O, 3, 12)},COUNTIF({cr(10)},"<"&{R(O, 3, 13)})))',
             book.month)
    book.line_chart(wd, "B13", Reference(wp, min_col=3, min_row=f0, max_row=f0 + 23),
                    [(wp, 8, 7, f0 + 23), (wp, 10, 7, f0 + 23)], "Overdraft left and cushion, first 2 years",
                    w=20, h=8, colors=[CLAY, MOSS], numfmt=book.cur0)
    wd._charts[-1].x_axis.number_format = "mmm yy"
    book.build_start([
        ("Enter your overdraft", "On Overdraft, type the balance below zero, the limit, the rate and any monthly fee."),
        ("Set a monthly amount", "Type what you can put toward it each month; it must beat interest + fee."),
        ("Follow the plan", "Exit Plan shows the month you're out; after that the same amount builds a cushion."),
        ("Stay out", "Once the cushion is built, consider asking the bank to lower or remove the limit."),
    ])
    return book


# ---------------------------------------------------------------- car title loan
def title_loan_exit(book):
    T, S, X = "Title Loan", "Payoff Schedule", "Exit Options"
    ws = book.sheet(T, "Your Title Loan", "Three ways out, compared",
                    desc="What you owe, the monthly finance charge, the vehicle's value, your pay-down amount and a "
                         "refinance offer to compare.", widths=[38, 15, 46], ncols=6)
    book.section(ws, 6, 2, "The loan", 3)
    book.input_block(ws, 7, 2, [("Amount owed", 1500, book.cur),
                                ("Monthly finance charge (% of balance)", 0.25, "0.00%"),
                                ("Vehicle value", 6000, book.cur),
                                ("Fees paid so far", 1125, book.cur),
                                ("First month", book.anchor, book.month)])
    book.note(ws, 8, 4, "Title loans usually quote a monthly rate; 25% a month is about 300% a year.")
    book.section(ws, 13, 2, "Option A: keep renewing", 3)
    book.input_block(ws, 14, 2, [("Months you might keep renewing", 12, "0")])
    book.section(ws, 16, 2, "Option B: pay it down", 3)
    book.input_block(ws, 17, 2, [("Monthly payment (finance charge + principal)", 600, book.cur)])
    book.section(ws, 19, 2, "Option C: refinance with a lower-rate loan", 3)
    book.input_block(ws, 20, 2, [("Refinance APR", 0.18, "0.00%"), ("Refinance term (months)", 12, "0"),
                                 ("Refinance fees", 50, book.cur)])
    book.note(ws, 20, 4, "For example a credit-union small-dollar loan; use the offer you're given.")
    book.label(ws, 24, 2, "Annual rate of the title loan (monthly x 12)")
    book.calc(ws, 24, 3, "=C8*12", "0%")
    book.cf_expr(ws, "C17", "C17<=ROUND(C7*C8,2)", CLAY, CLAY_TINT, True)
    book.note(ws, 17, 4, "Must be more than this month's finance charge, or the balance never falls.")

    wp = book.sheet(S, "Payoff Schedule", "Option B, month by month",
                    desc="Option B month by month: finance charge, payment and balance left.",
                    widths=[8, 11, 14, 14, 14, 14], ncols=7)
    book.header(wp, 7, 2, ["Month", "Date", "Owed at start", "Finance charge", "Payment", "Owed after"])
    f0, fN = 8, 8 + 47
    for i in range(48):
        r = f0 + i
        prev = R(T, 3, 7) if i == 0 else f"G{r - 1}"
        book.calc(wp, r, 2, i + 1, align="center", border=False)
        book.calc(wp, r, 3, f"=EDATE({R(T, 3, 11)},B{r}-1)", book.month, border=False)
        book.calc(wp, r, 4, f"=MAX(0,{prev})", book.cur, border=False)
        book.calc(wp, r, 5, f"=IF(D{r}<=0,0,ROUND(D{r}*{R(T, 3, 8)},2))", book.cur, border=False)
        book.calc(wp, r, 6, f"=IF(D{r}<=0,0,MIN(D{r}+E{r},{R(T, 3, 17)}))", book.cur, border=False)
        book.calc(wp, r, 7, f"=IF(D{r}<=0,0,ROUND(D{r}+E{r}-F{r},2))", book.cur, border=False, bold=True)
    book.cf_cell(wp, f"G{f0}:G{fN}", "equal", [0], MOSS)
    wp.freeze_panes = "A8"

    wx = book.sheet(X, "Exit Options", "Monthly payment, months to exit and total cost of each way out",
                    desc="The three options side by side: monthly payment, months until the title is back, total "
                         "finance charges and fees, and the cheapest option.", widths=[40, 16, 16, 16], ncols=6)
    book.header(wx, 6, 2, ["", "A: keep renewing", "B: pay it down", "C: refinance"])
    cr = lambda c: RNG(S, c, f0, c, fN)
    owed, rate = R(T, 3, 7), R(T, 3, 8)
    ra, rn, rf = R(T, 3, 20), R(T, 3, 21), R(T, 3, 22)
    rows = [("Monthly payment", f"=ROUND({owed}*{rate},2)", f"={R(T, 3, 17)}",
             f"=IF({ra}=0,{owed}/{rn},PMT({ra}/12,{rn},-{owed}))", book.cur),
            ("Months until the title is back", f'="Not while renewing"',
             f'=IF({R(S, 7, fN)}>0,"4+ yrs",COUNTIF({cr(7)},">0")+1)', f"={rn}", book.num),
            ("Still owed at the end", f"={owed}", "=0", "=0", book.cur),
            ("Finance charges, interest and fees", f"=ROUND({owed}*{rate},2)*{R(T, 3, 14)}", f"=SUM({cr(5)})",
             f"=E7*{rn}-{owed}+{rf}", book.cur)]
    for i, (lab, a, b, c, fmt) in enumerate(rows):
        r = 7 + i
        book.label(wx, r, 2, lab)
        book.calc(wx, r, 3, a, fmt, align="right")
        book.calc(wx, r, 4, b, fmt, align="right")
        book.calc(wx, r, 5, c, fmt, align="right")
    book.note(wx, 11, 2, "Option A cost covers only the months you entered, and the full balance is still owed after.")
    book.label(wx, 13, 2, "Cheapest way out (B or C)", bold=True)
    book.calc(wx, 13, 3, '=IF(D10<=E10,"B: pay it down","C: refinance")', bold=True, color=MOSS)
    book.kpi(wx, 15, 2, "Saved vs renewing (cheapest option)", "=C10-MIN(D10,E10)", book.cur0)
    book.kpi(wx, 15, 4, "Fees paid so far", f"={R(T, 3, 10)}", book.cur0)
    book.build_start([
        ("Enter the loan", "On Title Loan, type what you owe and the monthly finance charge from your agreement."),
        ("Add your options", "Type a monthly pay-down amount and any refinance offer you have."),
        ("Compare", "Exit Options shows the monthly payment, months to get your title back and the total cost of each."),
        ("Get out", "Pick the cheapest way out and follow Payoff Schedule if you pay it down."),
    ])
    return book


# ---------------------------------------------------------------- timeshare
def timeshare_exit(book):
    T, Y, X = "Timeshare", "Year by Year", "Keep vs Exit"
    ws = book.sheet(T, "Your Timeshare", "What it costs to keep, and what each exit costs",
                    desc="Maintenance fee and yearly increase, special assessments, the loan, and the cost of each "
                         "exit route.", widths=[40, 15, 46], ncols=6)
    book.section(ws, 6, 2, "Cost of keeping", 3)
    book.input_block(ws, 7, 2, [("Annual maintenance fee", 1450, book.cur),
                                ("Fee increase per year", 0.05, "0.0%"),
                                ("Special assessments (average per year)", 200, book.cur),
                                ("Loan balance today", 8500, book.cur),
                                ("Loan interest rate (APR)", 0.149, "0.00%"),
                                ("Loan monthly payment", 210, book.cur),
                                ("Years to compare", 10, "0")])
    book.section(ws, 15, 2, "Cost of each exit", 3)
    book.input_block(ws, 16, 2, [("Developer deed-back: fee", 1500, book.cur),
                                 ("Resale: expected sale price", 1000, book.cur),
                                 ("Resale: commission and closing costs", 700, book.cur),
                                 ("Exit company: fee", 4000, book.cur)])
    book.note(ws, 16, 4, "Most deed-back programs require the loan to be paid off first.")
    book.note(ws, 19, 4, "Get any exit company's terms and refund conditions in writing before paying.")
    book.label(ws, 21, 2, "Months left on the loan")
    book.calc(ws, 21, 3, '=IF(C10<=0,0,IF(C12<=C10*C11/12,"Never",NPER(C11/12,-C12,C10)))', "0.0")
    book.cf_expr(ws, "C12", "AND(C10>0,C12<=C10*C11/12)", CLAY, CLAY_TINT, True)

    wy = book.sheet(Y, "Year by Year", "Cumulative cost of keeping it",
                    desc="Each year: maintenance (rising), assessments, loan payments and the running total of "
                         "keeping the timeshare.", widths=[8, 15, 15, 15, 15, 16], ncols=7)
    book.header(wy, 6, 2, ["Year", "Maintenance", "Assessments", "Loan payments", "Year total", "Cumulative cost"])
    ml = f'IF(ISNUMBER({R(T, 3, 21)}),{R(T, 3, 21)},1200)'
    for i in range(20):
        r = 7 + i
        book.calc(wy, r, 2, i + 1, align="center")
        on = f"B{r}<={R(T, 3, 13)}"
        book.calc(wy, r, 3, f'=IF({on},ROUND({R(T, 3, 7)}*(1+{R(T, 3, 8)})^(B{r}-1),2),"")', book.cur)
        book.calc(wy, r, 4, f'=IF({on},{R(T, 3, 9)},"")', book.cur)
        book.calc(wy, r, 5, f'=IF({on},ROUND({R(T, 3, 12)}*MAX(0,MIN(12,{ml}-12*(B{r}-1))),2),"")', book.cur)
        book.calc(wy, r, 6, f'=IF({on},C{r}+D{r}+E{r},"")', book.cur)
        book.calc(wy, r, 7, f'=IF({on},SUM($F$7:F{r}),"")', book.cur, bold=True)
    book.note(wy, 28, 2, "Loan payments stop when the loan is paid off. Fee growth is compounded once a year.")

    wx = book.sheet(X, "Keep vs Exit", "Net cost of each route over the years you chose",
                    desc="Cost of keeping over your horizon against the net cost of a deed-back, a resale and an exit "
                         "company (each including paying off the loan), with the saving and breakeven year.",
                    widths=[34, 16, 16, 16], ncols=6)
    cum = RNG(Y, 7, 7, 7, 26)
    keep = f"MAX({cum})"
    bal = R(T, 3, 10)
    book.header(wx, 6, 2, ["Route", "Net cost", "Saving vs keeping", "Breakeven year"])
    routes = [("Keep it", f"={keep}"),
              ("Developer deed-back", f"={R(T, 3, 16)}+{bal}"),
              ("Resale", f"=MAX(0,{bal}+{R(T, 3, 18)}-{R(T, 3, 17)})"),
              ("Exit company", f"={R(T, 3, 19)}+{bal}")]
    for i, (lab, f) in enumerate(routes):
        r = 7 + i
        book.label(wx, r, 2, lab, bold=(i == 0))
        book.calc(wx, r, 3, f, book.cur, align="right")
        if i:
            book.calc(wx, r, 4, f"=$C$7-C{r}", book.cur, align="right")
            book.calc(wx, r, 5, f'=IF(C{r}>$C$7,"Not within horizon",COUNTIF({cum},"<"&C{r})+1)', book.num,
                      align="center")
    book.cf_signed(wx, "D8:D10")
    book.note(wx, 12, 2, "Breakeven year = the year in which the running cost of keeping passes that exit's cost.")
    book.label(wx, 14, 2, "Cheapest route", bold=True)
    book.calc(wx, 14, 3, "=INDEX(B7:B10,MATCH(MIN(C7:C10),C7:C10,0))", bold=True, color=MOSS)
    book.kpi(wx, 16, 2, "Cost of keeping (horizon)", "=C7", book.cur0)
    book.kpi(wx, 16, 4, "Largest saving by exiting", "=MAX(D8:D10)", book.cur0)
    book.bar_chart(wx, "B20", Reference(wx, min_col=2, min_row=7, max_row=10), [(wx, 3, 6, 10)],
                   "Net cost by route", w=16, h=7, horizontal=True, colors=[OAK], numfmt=book.cur0)
    book.build_start([
        ("Enter what it costs to keep", "On Timeshare, type the maintenance fee, its yearly increase, assessments and "
                                        "the loan."),
        ("Price each exit", "Add the deed-back fee, a realistic resale price and costs, and any exit company quote."),
        ("Compare", "Keep vs Exit shows the net cost of each route, the saving and the breakeven year."),
        ("Check the details", "Year by Year shows the cost of keeping, year by year."),
    ])
    return book
