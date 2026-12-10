"""Pay-stub check log and shared-expense splitter."""
import datetime as dt

from openpyxl.chart import Reference

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R

OTHER = {"nurse": "Shift premium", "teacher": "Other pay", "server-bartender": "Cash tips", "clergy":
         "Housing allowance & honorariums", "medical-resident": "Moonlighting", "tech-worker": "Bonus / RSU",
         "first-responder": "Other premiums", "service-member": "BAH + BAS", "flight-attendant": "Per diem",
         "rotational-worker": "Allowances", "seasonal-worker": "Other pay", "retail-hourly": "Other pay",
         "apprentice": "Other pay", "pilot": "Per diem", "social-worker": "Mileage reimbursed",
         "ece-childcare-worker": "Top-up / grant", "sales-rep": "Commission & bonus"}


def other_label(book):
    return OTHER.get(str(book.params.get("occupation") or ""), "Other pay")


def pay_log(book):
    L = "Pay Log"
    oth = other_label(book)
    ws = book.sheet(L, "Pay Check Log", "Expected gross pay vs what the pay stub says",
                    desc="Each shift or pay period: hours, rate, overtime and other pay, expected gross and the "
                         "difference from your pay stub.",
                    widths=[13, 22, 9, 11, 9, 14, 15, 15, 13, 12, 24], ncols=12)
    book.label(ws, 6, 2, "Overtime multiplier")
    book.inp(ws, 6, 3, 1.5, '0.00"x"')
    book.label(ws, 7, 2, "Flag differences over")
    book.inp(ws, 7, 3, 1.0, book.cur)
    h = 9
    book.header(ws, h, 2, ["Date", "Shift / period", "Hours", "Rate", "OT hours", oth, "Expected gross",
                           "Gross on stub", "Difference", "Check", "Note"])
    rng = book.rng
    r0, rN = h + 1, h + 300
    for i in range(300):
        r = r0 + i
        sample = i < 10
        d = book.anchor + dt.timedelta(days=14 * i) if sample else None
        hrs = [75, 72, 80, 75, 78, 70, 75, 80, 76, 75][i] if sample else None
        rate = 38.5 if sample else None
        ot = [0, 4, 6, 0, 2, 0, 8, 0, 3, 0][i] if sample else None
        other = [120, 0, 95, 60, 0, 140, 0, 80, 0, 110][i] if sample else None
        stub = None
        if sample:
            exp_ = hrs * rate + ot * rate * 1.5 + other
            stub = round(exp_ - (57.75 if i == 6 else 0), 2)
        book.inp(ws, r, 2, d, book.date)
        book.inp(ws, r, 3, ("Regular" if not ot else "Regular + OT") if sample else None)
        book.inp(ws, r, 4, hrs, "0.0")
        book.inp(ws, r, 5, rate, book.cur)
        book.inp(ws, r, 6, ot, "0.0")
        book.inp(ws, r, 7, other, book.cur)
        book.calc(ws, r, 8, f'=IF(AND(D{r}="",G{r}=""),"",N(D{r})*N(E{r})+N(F{r})*N(E{r})*$C$6+N(G{r}))', book.cur,
                  bold=True)
        book.inp(ws, r, 9, stub, book.cur)
        book.calc(ws, r, 10, f'=IF(OR(H{r}="",I{r}=""),"",I{r}-H{r})', book.cur)
        book.calc(ws, r, 11, f'=IF(J{r}="","",IF(ABS(J{r})<=$C$7,"Matches",IF(J{r}<0,"Short","Over")))', align="center")
        book.inp(ws, r, 12)
    book.cf_status(ws, f"K{r0}:K{rN}", f"$K{r0}", good=("Matches",), bad=("Short",), warn=("Over",))
    ws.freeze_panes = f"A{r0}"
    book.section(ws, 6, 6, "Year to date", 4)
    kp = [("Expected gross", f"=SUM(H{r0}:H{rN})"), ("Gross on stubs", f"=SUM(I{r0}:I{rN})"),
          ("Difference", f"=SUM(J{r0}:J{rN})")]
    for i, (lab, f) in enumerate(kp):
        book.label(ws, 7 + i if i < 2 else 7, 6 if i < 2 else 9, lab)
    ws["F7"], ws["F8"] = "Expected gross", "Gross on stubs"
    book.calc(ws, 7, 7, kp[0][1], book.cur0)
    book.calc(ws, 8, 7, kp[1][1], book.cur0)
    ws["I7"] = "Short-paid periods"
    book.calc(ws, 7, 10, f'=COUNTIF(K{r0}:K{rN},"Short")', "0", bold=True)
    ws["I8"] = "Net difference"
    book.calc(ws, 8, 10, kp[2][1], book.cur0, bold=True)
    book.cf_cell(ws, "J7", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.build_start([
        ("Set the rules", "Type your overtime multiplier and how big a difference should be flagged."),
        ("Log each period", f"Date, hours, rate, overtime hours and {oth.lower()}; expected gross calculates."),
        ("Copy the stub", "Type the gross from your pay stub; Check shows Matches, Short or Over."),
        ("Follow up", "Short-paid periods are counted at the top; take them to payroll."),
    ])


def expense_split(book):
    S, X = "People", "Shared Costs"
    sl = book.slug
    two = "couple" in sl
    names = ["Alex", "Sam"] if two else ["Jordan", "Priya", "Sam", "Lee"]
    ws = book.sheet(S, "People & Settle-Up", "Who's in, their share, and who owes whom",
                    desc="Each person's weight (for uneven splits), what they paid, their share and their balance.",
                    widths=[18, 12, 3, 15, 15, 15, 22], ncols=9)
    book.header(ws, 6, 2, ["Name", "Weight", "", "Paid", "Share", "Balance", "Settle-up"])
    book.label(ws, 4, 2, "Settle-up month (blank = all time)", size=9, color=OAK)
    book.inp(ws, 5, 4, None, book.month)
    weights = [1, 1] if two else [1.2, 1.0, 1.0, 0.8]
    xr = lambda c: f"'{X}'!${c}$9:${c}$408"
    for i in range(4):
        r = 7 + i
        book.inp(ws, r, 2, names[i] if i < len(names) else None)
        book.inp(ws, r, 3, weights[i] if i < len(names) else None, "0.00")
        col_paid = "I"
        share_col = CL(11 + i)
        win = f'{xr("B")},">="&$D$5,{xr("B")},"<="&EOMONTH($D$5,0)'
        book.calc(ws, r, 5, f'=IF(B{r}="","",IF($D$5="",SUMIFS({xr("D")},{xr("E")},B{r}),SUMIFS({xr("D")},{xr("E")},B{r},{win})))',
                  book.cur)
        book.calc(ws, r, 6, f'=IF(B{r}="","",IF($D$5="",SUM({xr(share_col)}),SUMIFS({xr(share_col)},{win})))', book.cur)
        book.calc(ws, r, 7, f'=IF(B{r}="","",ROUND(E{r}-F{r},2))', book.cur, bold=True)
        book.calc(ws, r, 8, f'=IF(B{r}="","",IF(G{r}>0,"Gets back "&ROUND(G{r},2),IF(G{r}<0,"Owes "&ROUND(-G{r},2),"Square")))')
    book.cf_signed(ws, "G7:G10")
    book.note(ws, 12, 2, "Balance = paid minus share. Positive balances are owed money; negative balances owe. "
                         "Weights are used when a cost's split is 'By weight' (e.g. room size).")
    if two:
        book.label(ws, 14, 2, "Settle up", bold=True, serif=True)
        book.calc(ws, 14, 4, '=IF(G7>0,B8&" pays "&B7&" "&ROUND(G7,2),IF(G7<0,B7&" pays "&B8&" "&ROUND(-G7,2),"All square"))',
                  bold=True, color=OAK, size=12)
    wx = book.sheet(X, "Shared Costs", "Every shared cost: who paid and who's in",
                    desc="Log each shared cost, who paid and how it's split; each person's share is calculated.",
                    widths=[13, 26, 12, 13, 12, 9, 9, 9, 9] + [12] * 4, ncols=15)
    book.header(wx, 8, 2, ["Date", "Description", "Amount", "Paid by", "Split",
                           "=IF(People!$B$7=\"\",\"-\",LEFT(People!$B$7,6))", "", "", "", ""] +
                [f"Share {i + 1}" for i in range(4)])
    for i in range(4):
        wx.cell(8, 7 + i).value = f'=IF(People!$B${7 + i}="","-",LEFT(People!$B${7 + i},8)&" in?")'
        wx.cell(8, 11 + i).value = f'=IF(People!$B${7 + i}="","-",LEFT(People!$B${7 + i},8)&" share")'
    wx.cell(8, 6).value = "SPLIT"
    book.note(wx, 6, 2, "Split: Equal (everyone marked 'in') or By weight (uses weights on People). Mark who's in with Y.")
    items = (["Rent", "Hydro / electric", "Internet", "Groceries", "Cleaning supplies", "Streaming"] if not two else
             ["Flights to visit", "Dinner out", "Hotel", "Groceries", "Concert tickets", "Train"])
    amts = [2400, 140, 75, 310, 45, 22] if not two else [460, 120, 380, 140, 180, 95]
    for i in range(400):
        r = 9 + i
        sample = i < len(items) * 2
        k = i % len(items)
        d = book.anchor + dt.timedelta(days=(i // len(items)) * 31 + k * 3) if sample else None
        book.inp(wx, r, 2, d, book.date)
        book.inp(wx, r, 3, items[k] if sample else None)
        book.inp(wx, r, 4, amts[k] if sample else None, book.cur)
        book.inp(wx, r, 5, names[(i * 3 + k) % len(names)] if sample else None)
        book.inp(wx, r, 6, ("By weight" if items[k] == "Rent" else "Equal") if sample else None)
        for j in range(4):
            book.inp(wx, r, 7 + j, "Y" if (sample and j < len(names)) else None, align="center")
        ins = "+".join(f'(UPPER({CL(7 + j)}{r})="Y")*N(People!$C${7 + j})' for j in range(4))
        cnt = "+".join(f'(UPPER({CL(7 + j)}{r})="Y")' for j in range(4))
        for j in range(4):
            me_in = f'(UPPER({CL(7 + j)}{r})="Y")'
            f = (f'=IF(OR(D{r}="",People!$B${7 + j}=""),0,IF(F{r}="By weight",IF(({ins})=0,0,D{r}*{me_in}*N(People!$C${7 + j})/({ins})),'
                 f'IF(({cnt})=0,0,D{r}*{me_in}/({cnt}))))')
            book.calc(wx, r, 11 + j, f, book.cur, border=False)
    book.dv_list(wx, "E9:E408", f"'{S}'!$B$7:$B$10")
    book.dv_list(wx, "F9:F408", ["Equal", "By weight"], strict=True)
    book.dv_list(wx, "G9:J408", ["Y", ""])
    wx.freeze_panes = "A9"
    book.header(ws, 17, 2, ["Month", "Total shared"] + [""] * 2)
    for m in range(12):
        r = 18 + m
        book.calc(ws, r, 2, f"=DATE({book.anchor.year},{m + 1},1)", book.month)
        book.calc(ws, r, 3, f'=SUMIFS({xr("D")},{xr("B")},">="&B{r},{xr("B")},"<="&EOMONTH(B{r},0))', book.cur0)
    book.bar_chart(ws, "I6", Reference(ws, min_col=2, min_row=7, max_row=6 + len(names)), [(ws, 5, 6, 6 + len(names)),
                   (ws, 6, 6, 6 + len(names))], "Paid vs share", w=14, h=7.5, colors=[OAK, MOSS], numfmt=book.cur0)
    book.build_start([
        ("Add the people", "On People, type names and (optional) weights such as room size."),
        ("Log shared costs", "On Shared Costs, enter each cost, who paid, the split and who's in."),
        ("Settle up", "People shows each person's balance; pick a month or leave it blank for all time."),
        ("Keep it fair", "Use 'By weight' for rent split by room size; 'Equal' for everything else."),
    ])
