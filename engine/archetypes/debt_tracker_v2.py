"""Debt Payoff Tracker: Plan + Payment Log (hero product; general/US and Canada editions).

params.builder = "debt_tracker_v2", params.edition = "us" | "ca" (default from region).

Visible sheets
  Dashboard         debt-free date (projected from what you actually paid), planned date, ahead/behind, progress, charts
  Debts             30 debts: type, original + start balance, APR, minimum ($ and % rule), due day, 0% promo + end date,
                    custom order, pause until, exclude from rollover; plan settings; current balance, % paid, status
  Payment Log       narrow 4-column log (date, debt, amount, type) that phones can fill; drives actual balances
  Payoff Plan       month-by-month plan per debt + a "Paid?" (Y) cell per debt-month; per-month extra and "extra goes to"
  Plan vs Actual    monthly plan vs paid with running difference; a month picker for per-debt plan vs actual
  Scenarios         your plan vs 2 configurable scenarios vs minimums only vs your real track; target date -> payment
  Lump Sums         dated lump sums to a chosen debt or to the plan order
  Statement Checks  statement balance -> gap vs the sheet; the balance is used from then on (catch-up after neglect)
  Rate Changes      variable-rate log (lines of credit, HELOCs, variable cards, CRA prescribed rate)
Hidden calculation sheets (same row = same month on every one: row 19 + month number)
  cMon   per-month shared inputs: extra, paydays, "extra goes to", lump sums, annual and monthly rate per debt
  cPlan  the plan from the start date          cProj  actual history, then the plan from today ("real track")
  cS2/3  scenarios from the start date         cMin   minimums only          cAct   actual balances from the log

Engine (one month, one debt): owed = round(prev * (1 + monthly rate), 2); base = min(owed, minimum + direct lump);
pool = monthly budget + plan-order lumps + direct lumps - base payments (non-excluded debts); the pool is poured in
priority order (key row + SUMIF waterfall). Snowball key = this month's balance, avalanche key = this month's rate
(so a 0% promo moves up when it ends), custom key = your order. "Extra goes to" puts one debt first that month.
Only Excel 2016 / Google Sheets functions; no arrays, no macros.
"""
import datetime as dt
import math

from openpyxl.chart import BarChart, DoughnutChart, LineChart, Reference
from openpyxl.chart.series import DataPoint, SeriesLabel
from openpyxl.styles import Alignment, Border
from openpyxl.workbook.defined_name import DefinedName

from kit import (CL, CLAY, CLAY_TINT, INK, MOSS, MOSS_TINT, MUTED, OAK, OAK_TINT, PAPER, S_LINE, S_OAK, Book, font,
                 solid)

N = 30            # debts
H = 360           # months simulated
T = 120           # months tracked against the log
R1 = 20           # row of month 1 on every month-indexed sheet
RL = 19 + H       # 379
TL = 19 + T       # 139
LOGN, LUMPN, STMTN, RCN = 1500, 60, 200, 100
LOG0, LUMP0, STMT0, RC0 = 8, 8, 8, 8
DR0 = 14          # Debts row of debt 1
DRN = DR0 + N - 1

# engine block starts (column of debt 1)
OB, KB, BB, RB, LB = 16, 47, 78, 109, 140
# cMon blocks
LSB, ARB, RRB = 10, 41, 72
# cAct blocks
YAB, PDB, PCB = 16, 47, 78

DS, LG, PP, PV, SC, LU, ST, RC, DB = ("Debts", "Payment Log", "Payoff Plan", "Plan vs Actual", "Scenarios",
                                      "Lump Sums", "Statement Checks", "Rate Changes", "Dashboard")
CMON, CPLAN, CPROJ, CS2, CS3, CMIN, CACT = "cMon", "cPlan", "cProj", "cS2", "cS3", "cMin", "cAct"

PAY_TYPES = ["Regular", "Extra", "Lump sum", "Fee", "Interest adj.", "Refund/credit"]
STRATS = ["Snowball", "Avalanche", "Custom"]
SCEN_STRATS = ["Your plan", "Snowball", "Avalanche", "Custom", "Minimums only"]

US_TYPES = ["Credit card", "Store card", "Personal loan", "Auto loan", "Student loan", "Medical bill",
            "Debt management plan", "Loan from family/friend", "Line of credit", "HELOC", "Buy now, pay later",
            "Tax debt", "Mortgage", "Other"]
CA_TYPES = ["Credit card", "Store card", "Line of credit", "HELOC", "Car loan", "Canada student loan (federal, 0%)",
            "Provincial student loan", "CRA balance owing", "Personal loan", "Debt management plan",
            "Loan from family/friend", "Buy now, pay later", "Mortgage (semi-annual)", "Other"]


def q(s):
    return "'" + s.replace("'", "''") + "'"


def X(sheet, col, row, ac=True, ar=True):
    c = CL(col) if isinstance(col, int) else col
    return f"{q(sheet)}!{'$' if ac else ''}{c}{'$' if ar else ''}{row}"


def XR(sheet, c1, r1, c2, r2):
    return f"{q(sheet)}!${CL(c1)}${r1}:${CL(c2)}${r2}"


def L(col):
    return CL(col)


def dr(d):
    return DR0 + d - 1


# ------------------------------------------------------------------ sample data
def _sample(book, ca):
    a = book.anchor
    start = dt.date(a.year - (1 if a.month <= 4 else 0), (a.month - 5) % 12 + 1, 1)  # 4 months before the anchor
    today = a + dt.timedelta(days=13)
    D = dt.date
    y0, y1 = start.year, start.year + 1
    if not ca:
        debts = [  # name, type, original, start, apr, min$, min%, due, promo apr, promo end, order, pause, excl, note
            ("Visa", "Credit card", 7200, 6150, 0.2499, 35, 0.03, 12, None, None, 4, None, None,
             "Minimum = 3% of balance, at least $35. Variable APR (see Rate Changes)."),
            ("Mastercard (balance transfer)", "Credit card", 4800, 4500, 0.2199, 90, None, 20, 0.0, D(y1, 6, 30), 1,
             None, None, "0% until Jun 30; 21.99% after."),
            ("Store card", "Store card", 1100, 780, 0.2999, 35, None, 22, None, None, 2, None, None, ""),
            ("Medical bill", "Medical bill", 1600, 1240, 0.0, 50, None, 1, None, None, 3, None, None,
             "Payment plan, no interest."),
            ("Auto loan", "Auto loan", 22000, 14200, 0.069, 389, None, 15, None, None, 6, None, None, ""),
            ("Personal loan", "Personal loan", 8000, 5600, 0.125, 210, None, 5, None, None, 5, None, None, ""),
            ("Student loan", "Student loan", 26000, 18900, 0.055, 205, None, 28, None, None, 7, D(y1, 3, 1), None,
             "Forbearance until Mar 1: its $205 goes to the focus debt until then."),
            ("Old cards (DMP)", "Debt management plan", 5200, 3900, 0.08, 145, None, 10, None, None, 8, None, "Y",
             "Fixed payment through the agency; kept out of the rollover."),
            ("Loan from Mom", "Loan from family/friend", 2500, 2000, 0.0, 100, None, None, None, None, 9, None, None,
             "No fixed due date."),
        ]
        settings = dict(strategy="Snowball", extra=250, cadence="Monthly", payday=None)
        lumps = [(D(y1, 4, 2), 2400, "Plan order (focus debt)", "Tax refund"),
                 (D(y1, 12, 15), 1000, "Personal loan", "Holiday bonus")]
        overrides = [(D(y1, 5, 1), "Mastercard (balance transfer)"), (D(y1, 6, 1), "Mastercard (balance transfer)")]
        rate_changes = [(D(y1, 2, 1), "Visa", 0.2474, "Prime rate cut passed through")]
        # log rows (date, debt, amount, type, note); Y marks: (month index, debt numbers)
        log = [
            (D(y0, 10, 10), "Visa", 250, "Regular", "Paid more than the minimum"),
            (D(y0, 11, 10), "Visa", 150, "Regular", "Short month"),
            (D(y0, 11, 14), "Visa", 95, "Fee", "Annual fee"),
            (D(y0, 11, 16), "Mastercard (balance transfer)", 300, "Regular", "Overtime week"),
            (D(y0, 12, 28), "Visa", 210, "Regular", "Paid early for January"),
            (D(y1, 1, 4), "Personal loan", 210, "Regular", ""),
            (D(y1, 1, 6), "Loan from Mom", 300, "Regular", "Rest at the end of the month"),
            (D(y1, 1, 9), "Old cards (DMP)", 145, "Regular", ""),
            (D(y1, 1, 10), "Auto loan", 389, "Regular", ""),
        ]
        ymarks = [(1, range(1, 10)), (2, [2, 3, 4, 5, 6, 7, 8, 9]), (3, [3, 4, 5, 6, 7, 8, 9]),
                  (4, [2, 3, 4, 5, 6, 7, 8, 9])]
        stmt = [(D(y0, 12, 18), "Visa", None)]  # balance filled in from a quick estimate below
    else:
        r = (1 + 0.0479 / 2) ** (1 / 6) - 1
        mort_pay = round(412000 * r / (1 - (1 + r) ** -264), 2)
        debts = [
            ("Visa", "Credit card", 7000, 5400, 0.2099, 10, 0.03, 8, None, None, 3, None, None,
             "Minimum = 3% of balance, at least $10."),
            ("Line of credit", "Line of credit", 12000, 9800, 0.0995, 150, None, 25, None, None, 4, None, None,
             "Variable: prime + 3.5% (changes on Rate Changes)."),
            ("HELOC", "HELOC", 40000, 32000, 0.0645, 175, None, 5, None, None, 6, None, None,
             "Variable: prime + 1%; interest-only minimum."),
            ("Car loan", "Car loan", 26000, 16400, 0.0749, 410, None, 15, None, None, 5, None, None, ""),
            ("Canada student loan", "Canada student loan (federal, 0%)", 18000, 14000, 0.0, 160, None, 28, None, None,
             8, None, None, "Federal portion is interest-free."),
            ("Ontario student loan", "Provincial student loan", 8000, 6000, 0.0545, 70, None, 28, None, None, 7,
             None, None, "Provincial portion: prime + 1%."),
            ("CRA balance owing", "CRA balance owing", 3100, 2300, 0.09, 200, None, 15, None, None, 1, None, None,
             "Payment arrangement. Prescribed rate changes each quarter."),
            ("Store card", "Store card", 1200, 900, 0.2999, 25, None, 20, 0.0, D(y1, 3, 31), 2, None, None,
             "0% plan until Mar 31."),
            ("Loan from parents", "Loan from family/friend", 4000, 3000, 0.0, 150, None, None, None, None, 9, None,
             None, "No fixed due date."),
            ("Mortgage", "Mortgage (semi-annual)", 450000, 412000, 0.0479, mort_pay, None, 1, None, None, 10, None,
             "Y", "Fixed 4.79%, compounded semi-annually; paid on its own schedule."),
        ]
        settings = dict(strategy="Snowball", extra=125, cadence="Every paycheque (biweekly)", payday=D(y0, 9, 4))
        lumps = [(D(y1, 4, 30), 1800, "Plan order (focus debt)", "Tax refund"),
                 (D(y1, 12, 10), 1000, "Line of credit", "Year-end bonus")]
        overrides = [(D(y1, 3, 1), "Store card")]
        rate_changes = [(D(y0, 12, 11), "Line of credit", 0.0970, "Prime -0.25%"),
                        (D(y0, 12, 11), "HELOC", 0.0620, "Prime -0.25%"),
                        (D(y0, 12, 11), "Ontario student loan", 0.0520, "Prime -0.25%"),
                        (D(y1, 1, 1), "CRA balance owing", 0.08, "New quarterly prescribed rate")]
        log = [
            (D(y0, 10, 8), "Visa", 162, "Regular", ""),
            (D(y0, 10, 8), "Visa", 15, "Interest adj.", "Interest a little higher than the sheet's"),
            (D(y0, 11, 14), "CRA balance owing", 700, "Lump sum", "GST credit + savings"),
            (D(y0, 12, 30), "Line of credit", 150, "Regular", "Paid early for January"),
            (D(y1, 1, 2), "HELOC", 175, "Regular", ""),
            (D(y1, 1, 7), "Visa", 160, "Regular", ""),
        ]
        ymarks = [(1, range(1, 11)), (2, [2, 3, 4, 5, 6, 7, 8, 9, 10]), (3, range(1, 11)),
                  (4, range(1, 11)), (5, [10])]
        stmt = [(D(y0, 12, 20), "Visa", None)]
    return dict(start=start, today=today, debts=debts, settings=settings, lumps=lumps, overrides=overrides,
                rate_changes=rate_changes, log=log, ymarks=ymarks, stmt=stmt)


def _stmt_value(S):
    """Sample statement balance for the first debt (Visa): its balance on the statement date following the sample
    log and Y marks (the Visa is never the focus debt in the sample months, so its planned payment is the minimum
    rule), plus 18.40 of interest the sheet did not know about."""
    sdt, snm, _ = S["stmt"][0]
    d = [x[0] for x in S["debts"]].index(snm) + 1
    _, _, _, sb, apr, mn, mp, *_ = S["debts"][d - 1]
    r = apr / 12
    plan = act = float(sb)
    months = (sdt.year - S["start"].year) * 12 + sdt.month - S["start"].month + 1
    yset = {(m, dd) for (m, ds_) in S["ymarks"] for dd in ds_}
    for m in range(1, months):
        p_owed = round(plan * (1 + r), 2)
        p_pay = min(p_owed, max(mn, round((mp or 0) * p_owed, 2)))
        plan = round(p_owed - p_pay, 2)
        y, mo = S["start"].year + (S["start"].month - 1 + m - 1) // 12, (S["start"].month - 1 + m - 1) % 12 + 1
        logged = [x for x in S["log"] if x[1] == snm and x[0].year == y and x[0].month == mo]
        pays = sum(x[2] for x in logged if x[3] in ("Regular", "Extra", "Lump sum"))
        adj = sum(x[2] for x in logged if x[3] in ("Fee", "Interest adj."))
        if (m, d) in yset and not pays:
            pays = p_pay
        act = round(act + max(0.0, act) * r, 2) + adj - pays
    est = round(act + max(0.0, act) * r, 2)
    return round(est + 18.40, 2)


# ------------------------------------------------------------------ builder
def build(book: Book):
    ca = str(book.params.get("edition") or "").lower() == "ca" or book.region["key"] == "CA"
    S = _sample(book, ca)
    cur, cur0, pct = book.cur, book.cur0, "0.00%"
    pay_word = "paycheque" if ca else "paycheck"
    unit = " (CAD)" if ca else ""
    month_fmt, date_fmt = "mmm yyyy", "mmm d, yyyy"
    wb = book.wb

    # ---------------- sheets in tab order
    wd = book.sheet(DB, "Debt-Free Dashboard", "Your real debt-free date, from what you actually paid",
                    desc="Debt-free date projected from your real payments, against the plan; progress and charts.",
                    widths=[14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14, 14], ncols=13)
    ws = book.sheet(DS, "Your Debts", "Up to 30 debts, your plan settings and where each debt stands today",
                    desc="List every debt (cards, loans, family, DMP" + (", LOC, HELOC, CRA, mortgage" if ca else "")
                         + "), pick Snowball, Avalanche or Custom, and set your extra payment.",
                    widths={2: 26, 3: 20, 4: 12, 5: 13, 6: 9, 7: 11, 8: 9, 9: 7, 10: 9, 11: 12, 12: 8, 13: 12,
                            14: 10, 15: 30, 16: 13, 17: 12, 18: 9, 19: 13, 20: 24, 21: 11, 22: 13, 23: 9, 24: 12},
                    ncols=24)
    wl = book.sheet(LG, "Payment Log", "Date, debt, amount, type: four columns, phone-sized",
                    desc="Log every payment (and any fee or refund). This is what moves your real balances. "
                         "Narrow enough to fill in on a phone.",
                    widths={2: 11, 3: 20, 4: 11, 5: 12, 6: 22, 7: 16}, ncols=6)
    wp = book.sheet(PP, "Payoff Plan", "What to pay on each debt, every month. Type Y when you paid it.",
                    desc="Month-by-month amounts per debt. Type Y in Paid? to record the planned amount in one "
                         "step; choose where extra goes in any month.",
                    widths={2: 6, 3: 10, 4: 18, 5: 22, 6: 12, 7: 22}, ncols=12)
    wv = book.sheet(PV, "Plan vs Actual", "Planned against paid, month by month and debt by debt",
                    desc="Planned vs paid each month with a running difference, and a month picker for every debt.",
                    widths={2: 6, 3: 10, 4: 12, 5: 12, 6: 12, 7: 12, 8: 14, 9: 14, 10: 11, 11: 3, 12: 24, 13: 12,
                            14: 12, 15: 12, 16: 13, 17: 13, 18: 18}, ncols=18)
    wsn = book.sheet(SC, "Scenarios", "Compare strategies on one sheet, and find the payment for a target date",
                     desc="Your plan vs two what-ifs (e.g. +$100 a month, Avalanche) vs minimums only; and the "
                          "monthly payment needed for a target debt-free date.",
                     widths={2: 26, 3: 15, 4: 12, 5: 9, 6: 12, 7: 9, 8: 13, 9: 14, 10: 13}, ncols=12)
    wu = book.sheet(LU, "Lump Sums", "Tax refunds, bonuses, gifts: dated, to a debt or to the plan order",
                    desc="Scheduled lump sums. Send each to a chosen debt or to the plan's focus debt.",
                    widths={2: 12, 3: 12, 4: 28, 5: 28}, ncols=6)
    wt = book.sheet(ST, "Statement Checks", "Type a statement balance; the sheet shows the gap and uses it",
                    desc="Reconcile with a statement or app balance; also the way to catch up after weeks away.",
                    widths={2: 12, 3: 24, 4: 13, 5: 13, 6: 12, 7: 44}, ncols=7)
    wr = book.sheet(RC, "Rate Changes", "Variable rates: lines of credit, HELOCs, variable cards"
                    + (", CRA prescribed rate" if ca else ""),
                    desc="A new rate from its date on (prime changes, " + ("CRA quarterly rate, " if ca else "")
                         + "card APR changes).", widths={2: 12, 3: 24, 4: 10, 5: 34}, ncols=6)
    calc = {}
    for name in (CMON, CPLAN, CPROJ, CS2, CS3, CMIN, CACT):
        c = wb.create_sheet(name)
        c.sheet_state = "hidden"
        c.sheet_properties.tabColor = "C9BBA0"
        c["B2"] = f"Calculation sheet ({name}). Row 19 + n = month n. Leave as is."
        calc[name] = c

    types = CA_TYPES if ca else US_TYPES
    types_rng = book.add_list("Debt types", types, capacity=24)
    wlst = book.lists()
    lump_col = book._lists_next_col
    book._lists_next_col += 2
    wlst.column_dimensions[CL(lump_col)].width = 30
    book.header(wlst, 8, lump_col, ["Lump sum goes to"])
    wlst.cell(9, lump_col, "Plan order (focus debt)")
    for d in range(1, N + 1):
        wlst.cell(9 + d, lump_col, f'=IF({X(DS, 2, dr(d))}="","",{X(DS, 2, dr(d))})')
    lump_rng = XR("Lists", lump_col, 9, lump_col, 9 + N)

    names = XR(DS, 2, DR0, 2, DRN)
    START, CODE, ASOF, AIDX, BBASE, XTRA, CAD = (X(DS, "Z", 7), X(DS, "Z", 8), X(DS, "Z", 9), X(DS, "Z", 10),
                                                X(DS, "Z", 11), X(DS, "Z", 12), X(DS, "Z", 13))

    def cal_idx(ref):
        return f"((YEAR({ref})-YEAR({START}))*12+MONTH({ref})-MONTH({START})+1)"

    # ================================================================== Debts
    book.section(ws, 6, 2, "Your plan", 2)
    book.section(ws, 6, 5, "Today", 4)
    rows = [("Plan start month", S["start"], month_fmt), ("Strategy", S["settings"]["strategy"], None),
            ("Extra each month" + (" / " + pay_word if True else ""), S["settings"]["extra"], cur),
            ("Extra comes", S["settings"]["cadence"], None),
            ("First " + pay_word + " date", S["settings"]["payday"], date_fmt)]
    for i, (lab, val, fmt) in enumerate(rows):
        book.label(ws, 7 + i, 2, lab)
        book.inp(ws, 7 + i, 3, val, fmt, align="center")
    book.dv_list(ws, "C8", STRATS, strict=True)
    book.dv_list(ws, "C10", ["Monthly", f"Every {pay_word} (biweekly)"], strict=True)
    book.label(ws, 7, 5, "Today's date (blank = today)")
    book.inp(ws, 7, 7, S["today"], date_fmt, align="center")
    book.label(ws, 8, 5, "Using date")
    book.calc(ws, 8, 7, f"={ASOF}", date_fmt, align="center")
    book.label(ws, 9, 5, "Monthly debt budget", bold=True)
    book.total(ws, 9, 7, f"={BBASE}+{XTRA}", cur)
    book.label(ws, 10, 5, "  of which minimums")
    book.calc(ws, 10, 7, f"={BBASE}", cur)
    book.label(ws, 11, 5, "Months into the plan")
    book.calc(ws, 11, 7, f"={AIDX}", "0", align="center")
    book.note(ws, 7, 8, "Snowball: smallest current balance first. Avalanche: highest rate this month first. "
                        "Custom: your Order column.")
    book.note(ws, 8, 8, f"Extra by {pay_word}: each month gets the extra once per {pay_word} that lands in it "
                        "(2 or 3).")
    book.note(ws, 9, 8, "Budget = minimums of debts in the plan + extra. Paid-off minimums roll to the focus debt.")
    book.note(ws, 10, 8, "Debts marked Exclude are paid on their own and do not count here.")
    ws["Z7"] = f'=IF(ISNUMBER(C7),DATE(YEAR(C7),MONTH(C7),1),DATE(YEAR(TODAY()),MONTH(TODAY()),1))'
    ws["Z8"] = '=IF(C8="Avalanche",2,IF(C8="Custom",3,1))'
    ws["Z9"] = "=IF(ISNUMBER(G7),G7,TODAY())"
    ws["Z10"] = "=MAX(1,MIN(120,(YEAR(Z9)-YEAR(Z7))*12+MONTH(Z9)-MONTH(Z7)+1))"
    ws["Z11"] = f"=SUMIF(AB{DR0}:AB{DRN},0,AA{DR0}:AA{DRN})"
    ws["Z12"] = "=IF(Z13=1,N(C9)*26/12,N(C9))"
    ws["Z13"] = '=IF(LEFT(C10,5)="Every",1,0)'

    book.section(ws, 12, 2, "Debts", 14)
    ws.cell(12, 16, f'=IF(COUNTA(B{DR0}:B{DRN})>0,"SAMPLE DATA: to start fresh select B{DR0}:O{DRN}, press Delete, '
                    f'and clear G7 (sample date)","")')
    ws.cell(12, 16).font = font(9, bold=True, color=CLAY)
    heads = ["Debt", "Type", "Original balance" + unit, "Balance on start date" + unit, "APR", "Minimum payment",
             "Min % of balance", "Due day", "Promo APR", "Promo ends", "Order (Custom)", "Pause until",
             "Exclude from rollover", "Notes",
             "Balance now" + unit, "Paid so far", "% paid off", "Progress", "Status", "Paid off by",
             "To clear before promo ends", "Plan order now", "Interest & fees so far"]
    book.header(ws, 13, 2, heads, height=42)
    for d in range(1, N + 1):
        r = dr(d)
        row = S["debts"][d - 1] if d <= len(S["debts"]) else (None,) * 14
        (nm, ty, orig, sb, apr, mn, mp, due, papr, pend, order, pause, excl, note) = row
        book.inp(ws, r, 2, nm)
        book.inp(ws, r, 3, ty)
        book.inp(ws, r, 4, orig, cur)
        book.inp(ws, r, 5, sb, cur)
        book.inp(ws, r, 6, apr, pct)
        book.inp(ws, r, 7, mn, cur)
        book.inp(ws, r, 8, mp, "0.0%")
        book.inp(ws, r, 9, due, "0", align="center")
        book.inp(ws, r, 10, papr, pct)
        book.inp(ws, r, 11, pend, date_fmt)
        book.inp(ws, r, 12, order, "0", align="center")
        book.inp(ws, r, 13, pause, date_fmt)
        book.inp(ws, r, 14, excl, align="center")
        book.inp(ws, r, 15, note or None)
        B = f"B{r}"
        # hidden helpers
        ws[f"Z{r}"] = d
        ws[f"AA{r}"] = f"=IF(N(E{r})<=0,0,MIN(E{r},MAX(N(G{r}),ROUND(N(H{r})*E{r},2))))"
        ws[f"AB{r}"] = f'=IF(UPPER(N{r})="Y",1,0)'
        ws[f"AC{r}"] = (f"=IF(ISNUMBER(M{r}),(YEAR(M{r})-YEAR($Z$7))*12+MONTH(M{r})-MONTH($Z$7)+1"
                        f"+IF(DAY(M{r})>1,1,0),0)")
        ws[f"AD{r}"] = f"=IF(ISNUMBER(L{r}),L{r},999)"
        ws[f"AE{r}"] = f'=IF(LEFT(C{r},8)="Mortgage",1,0)'
        ws[f"AF{r}"] = f"=AE{r}" if ca else "=0"
        # status helpers: due this month, upcoming due, previous due, the one before, paid in each cycle
        ws[f"AG{r}"] = f'=IF(N(I{r})<1,"",DATE(YEAR($Z$9),MONTH($Z$9),MIN(I{r},DAY(EOMONTH($Z$9,0)))))'
        nxt = f"EDATE($Z$9,1)"
        prv = f"EDATE($Z$9,-1)"
        ws[f"AH{r}"] = (f'=IF(AG{r}="","",IF($Z$9<=AG{r},AG{r},DATE(YEAR({nxt}),MONTH({nxt}),'
                        f'MIN(I{r},DAY(EOMONTH($Z$9,1))))))')
        ws[f"AI{r}"] = (f'=IF(AG{r}="","",IF($Z$9<=AG{r},DATE(YEAR({prv}),MONTH({prv}),'
                        f'MIN(I{r},DAY(EOMONTH($Z$9,-1)))),AG{r}))')
        ws[f"AJ{r}"] = (f'=IF(AG{r}="","",DATE(YEAR(EDATE(AI{r},-1)),MONTH(EDATE(AI{r},-1)),'
                        f'MIN(I{r},DAY(EOMONTH(AI{r},-1)))))')
        ya_col = XR(CACT, YAB + d - 1, R1, YAB + d - 1, TL)
        lpay, lidx, ldate = (XR(LG, 14, LOG0, 14, LOG0 + LOGN - 1), XR(LG, 10, LOG0, 10, LOG0 + LOGN - 1),
                             XR(LG, 2, LOG0, 2, LOG0 + LOGN - 1))

        def paid_cycle(lo, hi):
            idx = f"((YEAR({hi})-YEAR($Z$7))*12+MONTH({hi})-MONTH($Z$7)+1)"
            return (f'=IF(AG{r}="",0,SUMIFS({lpay},{lidx},$Z{r},{ldate},">"&{lo},{ldate},"<="&{hi})'
                    f'+IF(AND({idx}>=1,{idx}<={T}),INDEX({ya_col},{idx}),0))')
        ws[f"AK{r}"] = paid_cycle(f"AI{r}", f"AH{r}")
        ws[f"AL{r}"] = paid_cycle(f"AJ{r}", f"AI{r}")
        ws[f"AM{r}"] = f'=IF(P{r}="",0,MIN(MAX(0,P{r}),MAX(N(G{r}),ROUND(N(H{r})*MAX(0,P{r}),2))))'
        lp = f"(({cal_idx(f'K{r}').replace(START, '$Z$7')})-IF(DAY(K{r})=1,1,0))"
        ws[f"AN{r}"] = (f'=IF(OR({B}="",NOT(ISNUMBER(K{r}))),"",IF({lp}<1,1,IF({lp}>{H},0,'
                        f'IF(INDEX({XR(CPROJ, LB + d - 1, R1, LB + d - 1, RL)},{lp})<=0.005,1,0))))')
        rate_now = f"INDEX({XR(CMON, RRB + d - 1, R1, RRB + d - 1, RL)},$Z$10)"
        nt = X(SC, "D", 17)
        bal0 = f"IF($Z$10=1,N(E{r}),INDEX({XR(CACT, LB + d - 1, R1, LB + d - 1, TL)},$Z$10-1))"
        ws[f"AO{r}"] = (f'=IF(OR({B}="",AE{r}=1,{bal0}<=0,{nt}<1),0,'
                        f'IF({rate_now}=0,{bal0}/{nt},PMT({rate_now},{nt},-{bal0})))')
        ws[f"AP{r}"] = f'=IF({B}="","",COUNTIF($B${DR0}:B{r},"?*"))'
        # visible calculations
        bal_a = f"INDEX({XR(CACT, LB + d - 1, R1, LB + d - 1, TL)},$Z$10)"
        book.calc(ws, r, 16, f'=IF({B}="","",{bal_a})', cur, bold=True)
        book.calc(ws, r, 17, f'=IF({B}="","",SUMIF({XR(CACT, 2, R1, 2, TL)},"<="&$Z$10,'
                             f'{XR(CACT, PCB + d - 1, R1, PCB + d - 1, TL)}))', cur)
        book.calc(ws, r, 18, f'=IF(OR({B}="",MAX(N(D{r}),N(E{r}))<=0),"",'
                             f'MAX(0,MIN(1,1-P{r}/IF(N(D{r})>0,D{r},E{r}))))', "0%", align="center")
        book.calc(ws, r, 19, f'=IF(R{r}="","",REPT("■",ROUND(R{r}*10,0))&REPT("□",10-ROUND(R{r}*10,0)))',
                  color=MOSS)
        book.calc(ws, r, 20, (
            f'=IF({B}="","",IF(N(P{r})<=0.005,"Paid off",IF(AND(ISNUMBER(M{r}),$Z$9<M{r}),"Paused",'
            f'IF(AG{r}="","No due day set",IF(AK{r}>=AM{r}-0.005,"Paid for "&TEXT(AH{r},"mmm d"),'
            f'IF(AND(AI{r}>=$Z$7,AL{r}<AM{r}-0.005),IF(AL{r}>0,"Below minimum (due ","Overdue? (due ")'
            f'&TEXT(AI{r},"mmm d")&")",'
            f'"Due "&TEXT(AH{r},"mmm d")))))))'))
        payoff = X(CPROJ, LB + d - 1, 16)
        book.calc(ws, r, 21, f'=IF({B}="","",IF({payoff}>={H},"30+ yrs",EDATE($Z$7,{payoff}-1)))', month_fmt,
                  align="center")
        n_p = f"MAX(1,(YEAR(K{r})-YEAR($Z$9))*12+MONTH(K{r})-MONTH($Z$9))"
        book.calc(ws, r, 22, f'=IF(OR({B}="",NOT(ISNUMBER(K{r})),N(P{r})<=0),"",IF(K{r}<=$Z$9,"Ended",'
                             f'ROUNDUP(IF(N(J{r})>0,PMT(J{r}/12,{n_p},-P{r}),P{r}/{n_p}),2)))', cur)
        kk = X(CPROJ, KB + d - 1, 15)
        book.calc(ws, r, 23, f'=IF({B}="","",IF({kk}>=1E+15,"—",COUNTIF({XR(CPROJ, KB, 15, KB + N - 1, 15)},'
                             f'"<"&{kk})+1))', align="center")
        book.calc(ws, r, 24, f'=IF({B}="","",P{r}-N(E{r})+Q{r})', cur)
    for col in range(26, 43):
        ws.column_dimensions[CL(col)].hidden = True
    book.dv_list(ws, f"C{DR0}:C{DRN}", types_rng)
    book.dv_list(ws, f"N{DR0}:N{DRN}", ["Y"])
    book.dv_number(ws, f"D{DR0}:H{DRN}")
    book.label(ws, DRN + 1, 2, "Total", bold=True)
    for c in (4, 5, 16, 17, 24):
        book.total(ws, DRN + 1, c, f"=SUM({CL(c)}{DR0}:{CL(c)}{DRN})", cur)
    book.note(ws, DRN + 2, 2, "Balance now = start balance + interest (estimated monthly) + fees - your logged "
                              "payments, reset by any Statement Check. Paid-off debts stay listed with their history.")
    book.note(ws, DRN + 3, 2, "Status uses each payment's date and the due day: a payment made early counts for the "
                              "next due date, so it is never flagged as overdue.")
    book.note(ws, DRN + 4, 2, "To clear before promo ends: the monthly payment that clears it by the promo end date. "
                              "Clay = your plan won't clear it in time; moss = it will.")
    book.cf_expr(ws, f"B{DR0}:X{DRN}", f'$T{DR0}="Paid off"', MUTED, "EEEEEA")
    book.cf_expr(ws, f"T{DR0}:T{DRN}", f'LEFT($T{DR0},7)="Overdue"', CLAY, CLAY_TINT, True)
    book.cf_expr(ws, f"T{DR0}:T{DRN}", f'LEFT($T{DR0},5)="Below"', CLAY, CLAY_TINT, True)
    book.cf_expr(ws, f"T{DR0}:T{DRN}", f'LEFT($T{DR0},4)="Paid"', MOSS, MOSS_TINT, True)
    book.cf_expr(ws, f"T{DR0}:T{DRN}", f'$T{DR0}="Paused"', OAK, OAK_TINT, True)
    book.cf_expr(ws, f"W{DR0}:W{DRN}", f"$W{DR0}=1", MOSS, MOSS_TINT, True)
    book.cf_expr(ws, f"V{DR0}:V{DRN}", f'AND(ISNUMBER($V{DR0}),$AN{DR0}=0)', CLAY, CLAY_TINT, True)
    book.cf_expr(ws, f"V{DR0}:V{DRN}", f'AND(ISNUMBER($V{DR0}),$AN{DR0}=1)', MOSS, MOSS_TINT, True)
    ws.freeze_panes = f"C{DR0}"

    for w_ in (wl, wu, wt, wr):
        w_.row_dimensions[5].height = 15
    # ================================================================== Payment Log
    book.note(wl, 5, 2, "Type: Regular, Extra or Lump sum = a payment. Fee, Interest adj. (+/-) and Refund/credit "
                        "change the balance without being a payment.")
    wl.cell(6, 2, f'=IF(COUNTA(B{LOG0}:B{LOG0 + LOGN - 1})>0,"SAMPLE: select B{LOG0}:F{LOG0 + LOGN - 1} and press '
                  f'Delete","")').font = font(9, bold=True, color=CLAY)
    book.header(wl, 7, 2, ["Date", "Debt", "Amount", "Type", "Note", "Counts for"], height=24)
    lg = sorted(S["log"], key=lambda x: x[0])
    for i in range(LOGN):
        r = LOG0 + i
        e = lg[i] if i < len(lg) else (None,) * 5
        book.inp(wl, r, 2, e[0], "m/d/yy" if not ca else "yyyy-mm-dd")
        book.inp(wl, r, 3, e[1])
        book.inp(wl, r, 4, e[2], cur)
        book.inp(wl, r, 5, e[3])
        book.inp(wl, r, 6, e[4] or None)
        wl.cell(r, 7, f'=IF(B{r}="","",IF(J{r}=0,"Debt not on Debts",IF(OR(M{r}<1,M{r}>{H}),"Outside the plan",'
                      f'TEXT(EDATE($Z$5,M{r}-1),"mmm yyyy"))))').font = font(9, color=MUTED)
        wl[f"J{r}"] = f'=IF(C{r}="",0,IFERROR(MATCH(C{r},{names},0),0))'
        wl[f"K{r}"] = f"=IF(ISNUMBER(B{r}),(YEAR(B{r})-YEAR($Z$5))*12+MONTH(B{r})-MONTH($Z$5)+1,0)"
        wl[f"L{r}"] = f"=IF(J{r}=0,0,N(INDEX({XR(DS, 9, DR0, 9, DRN)},J{r})))"
        wl[f"M{r}"] = f"=IF(L{r}<1,K{r},K{r}+IF(DAY(B{r})>MIN(L{r},DAY(EOMONTH(B{r},0))),1,0))"
        wl[f"N{r}"] = (f'=IF(OR(J{r}=0,NOT(ISNUMBER(D{r}))),0,IF(OR(E{r}="",E{r}="Regular",E{r}="Extra",'
                       f'E{r}="Lump sum"),D{r},0))')
        wl[f"O{r}"] = (f'=IF(OR(J{r}=0,NOT(ISNUMBER(D{r}))),0,IF(OR(E{r}="Fee",E{r}="Interest adj."),D{r},'
                       f'IF(E{r}="Refund/credit",-D{r},0)))')
        wl[f"P{r}"] = f"=IF(OR(J{r}=0,K{r}<1,K{r}>{H}),0,J{r}*1000+K{r})"
        wl[f"Q{r}"] = f"=IF(OR(N{r}=0,M{r}<1,M{r}>{H}),0,J{r}*1000+M{r})"
    wl["Z5"] = f"={START}"
    for col in range(9, 27):
        wl.column_dimensions[CL(col)].hidden = True
    book.dv_list(wl, f"C{LOG0}:C{LOG0 + LOGN - 1}", names, strict=True)
    book.dv_list(wl, f"E{LOG0}:E{LOG0 + LOGN - 1}", PAY_TYPES, strict=True)
    book.dv_number(wl, f"D{LOG0}:D{LOG0 + LOGN - 1}", minimum=-1e9)
    wl.freeze_panes = f"A{LOG0}"
    wl.page_setup.orientation = "portrait"
    LOGPAY, LOGADJ = XR(LG, 14, LOG0, 14, LOG0 + LOGN - 1), XR(LG, 15, LOG0, 15, LOG0 + LOGN - 1)
    LOGKC, LOGKDP = XR(LG, 16, LOG0, 16, LOG0 + LOGN - 1), XR(LG, 17, LOG0, 17, LOG0 + LOGN - 1)
    LOGIDX, LOGDATE, LOGCAL = (XR(LG, 10, LOG0, 10, LOG0 + LOGN - 1), XR(LG, 2, LOG0, 2, LOG0 + LOGN - 1),
                               XR(LG, 11, LOG0, 11, LOG0 + LOGN - 1))

    # ================================================================== Lump Sums
    book.note(wu, 5, 2, "Planned lump sums go into the plan. When the money actually goes out, log it on Payment Log "
                        "as Lump sum.")
    wu.cell(6, 2, f'=IF(COUNTA(B{LUMP0}:B{LUMP0 + LUMPN - 1})>0,"SAMPLE: select B{LUMP0}:E{LUMP0 + LUMPN - 1} and '
                  f'press Delete","")').font = font(9, bold=True, color=CLAY)
    book.header(wu, 7, 2, ["Date", "Amount", "Goes to", "What it is"], height=24)
    for i in range(LUMPN):
        r = LUMP0 + i
        e = S["lumps"][i] if i < len(S["lumps"]) else (None,) * 4
        book.inp(wu, r, 2, e[0], date_fmt)
        book.inp(wu, r, 3, e[1], cur)
        book.inp(wu, r, 4, e[2])
        book.inp(wu, r, 5, e[3])
        wu[f"H{r}"] = (f'=IF(OR(D{r}="",LEFT(D{r},10)="Plan order"),0,IFERROR(MATCH(D{r},{names},0),-1))')
        wu[f"I{r}"] = f"=IF(ISNUMBER(B{r}),{cal_idx(f'B{r}')},0)"
        wu[f"J{r}"] = f"=IF(OR(NOT(ISNUMBER(C{r})),H{r}<0,I{r}<1,I{r}>{H}),-1,H{r}*1000+I{r})"
        wu.cell(r, 6, f'=IF(B{r}="","",IF(H{r}<0,"Pick a debt from the list",IF(OR(I{r}<1,I{r}>{H}),'
                      f'"Outside the plan",TEXT(B{r},"mmm yyyy"))))').font = font(9, color=MUTED)
    for col in range(8, 11):
        wu.column_dimensions[CL(col)].hidden = True
    book.dv_list(wu, f"D{LUMP0}:D{LUMP0 + LUMPN - 1}", lump_rng)
    wu.freeze_panes = f"A{LUMP0}"
    LUMPKEY, LUMPAMT = XR(LU, 10, LUMP0, 10, LUMP0 + LUMPN - 1), XR(LU, 3, LUMP0, 3, LUMP0 + LUMPN - 1)

    # ================================================================== Rate Changes
    book.note(wr, 5, 2, "The new APR is used from the month of its date onward. Promo rates on Debts still win "
                        "while a promo is running.")
    wr.cell(6, 2, f'=IF(COUNTA(B{RC0}:B{RC0 + RCN - 1})>0,"SAMPLE: select B{RC0}:E{RC0 + RCN - 1} and press '
                  f'Delete","")').font = font(9, bold=True, color=CLAY)
    book.header(wr, 7, 2, ["Date", "Debt", "New APR", "Why"], height=24)
    for i in range(RCN):
        r = RC0 + i
        e = S["rate_changes"][i] if i < len(S["rate_changes"]) else (None,) * 4
        book.inp(wr, r, 2, e[0], date_fmt)
        book.inp(wr, r, 3, e[1])
        book.inp(wr, r, 4, e[2], pct)
        book.inp(wr, r, 5, e[3])
        wr[f"H{r}"] = f'=IF(C{r}="",0,IFERROR(MATCH(C{r},{names},0),0))'
        wr[f"I{r}"] = f"=IF(ISNUMBER(B{r}),MAX(1,{cal_idx(f'B{r}')}),0)"
        wr[f"J{r}"] = f"=IF(OR(H{r}=0,I{r}<1,I{r}>{H},NOT(ISNUMBER(D{r}))),0,H{r}*1000+I{r})"
        wr[f"K{r}"] = f"=ROW()"
        rk, rb, rr = (f"$J${RC0}:$J${RC0 + RCN - 1}", f"$B${RC0}:$B${RC0 + RCN - 1}",
                      f"$K${RC0}:$K${RC0 + RCN - 1}")
        wr[f"L{r}"] = (f'=IF(J{r}=0,0,IF(COUNTIFS({rk},J{r},{rb},">"&B{r})+COUNTIFS({rk},J{r},{rb},B{r},{rr},">"&K{r})'
                       f'=0,1,0))')
        wr[f"M{r}"] = f"=IF(L{r}=1,J{r},0)"
    for col in range(8, 14):
        wr.column_dimensions[CL(col)].hidden = True
    book.dv_list(wr, f"C{RC0}:C{RC0 + RCN - 1}", names, strict=True)
    wr.freeze_panes = f"A{RC0}"
    RCKEY2, RCRATE = XR(RC, 13, RC0, 13, RC0 + RCN - 1), XR(RC, 4, RC0, 4, RC0 + RCN - 1)

    # ================================================================== cMon (shared per-month inputs)
    cm = calc[CMON]
    for d in range(1, N + 1):
        r_ = dr(d)
        cm.cell(18, LSB + d - 1, f"={X(DS, 'AB', r_)}")
        cm.cell(19, ARB + d - 1, f"=N({X(DS, 'F', r_)})")
        cm.cell(14, RRB + d - 1, f"={X(DS, 'AF', r_)}")
        cm.cell(15, RRB + d - 1, f"=N({X(DS, 'J', r_)})")
        cm.cell(16, RRB + d - 1, f"={X(DS, 'K', r_)}")
    fp = X(DS, "C", 11)
    for m in range(1, H + 1):
        r = 19 + m
        cm.cell(r, 2, m)
        cm.cell(r, 3, f"=EDATE({START},B{r}-1)")
        me = f"EOMONTH(C{r},0)"
        cm.cell(r, 4, f'=IF(NOT(ISNUMBER({fp})),2,IF({me}<{fp},0,INT(({me}-{fp})/14)+1)'
                      f'-IF(C{r}-1<{fp},0,INT((C{r}-1-{fp})/14)+1))')
        cm.cell(r, 5, f"=IF(ISNUMBER({X(PP, 'D', r)}),{X(PP, 'D', r)},IF({CAD}=1,N({X(DS, 'C', 9)})*D{r},"
                      f"N({X(DS, 'C', 9)})))")
        cm.cell(r, 6, f'=IF({X(PP, "E", r)}="",0,IFERROR(MATCH({X(PP, "E", r)},{names},0),0))')
        cm.cell(r, 7, f"=SUMIF({LUMPKEY},B{r},{LUMPAMT})")
        cm.cell(r, 8, f"=SUMIF(${L(LSB)}$18:${L(LSB + N - 1)}$18,0,{L(LSB)}{r}:{L(LSB + N - 1)}{r})")
        for d in range(1, N + 1):
            ls, ar, rr = L(LSB + d - 1), L(ARB + d - 1), L(RRB + d - 1)
            cm[f"{ls}{r}"] = f"=SUMIF({LUMPKEY},{1000 * d}+$B{r},{LUMPAMT})"
            cm[f"{ar}{r}"] = (f"=IF(COUNTIF({RCKEY2},{1000 * d}+$B{r})>0,SUMIF({RCKEY2},{1000 * d}+$B{r},{RCRATE}),"
                              f"{ar}{r - 1})")
            cm[f"{rr}{r}"] = (f"=IF(AND(ISNUMBER({rr}$16),$C{r}<{rr}$16),{rr}$15/12,"
                              f"IF({rr}$14=1,(1+{ar}{r}/2)^(1/6)-1,{ar}{r}/12))")

    # ================================================================== engines
    def engine(name, kind):
        e = calc[name]
        proj = kind == "proj"
        e["B6"], e["B7"], e["B8"], e["B9"], e["B10"], e["B11"] = ("strategy code", "start month (a)",
                                                                  "extra change", "use lump sums",
                                                                  "follow 'extra goes to'", "base budget")
        e["D6"], e["D7"], e["D8"], e["D9"] = "debt-free month (excl. mortgage)", "all debts", "interest", "paid"
        e["C11"] = f"={BBASE}"
        if kind in ("plan", "proj"):
            e["C6"] = f"={CODE}"
            e["C7"] = f"={AIDX}" if proj else 1
            e["C8"], e["C9"], e["C10"] = 0, 1, 1
        else:
            row = 11 if name == CS2 else 12
            st, dl, lu = X(SC, "C", row), X(SC, "D", row), X(SC, "E", row)
            e["C6"] = (f'=IF({st}="Snowball",1,IF({st}="Avalanche",2,IF({st}="Custom",3,'
                       f'IF({st}="Minimums only",4,{CODE}))))')
            e["C7"] = 1
            e["C8"] = f"=N({dl})"
            e["C9"] = f'=IF(UPPER({lu})="N",0,1)'
            e["C10"] = f'=IF(OR({st}="Your plan",{st}=""),1,0)'
        e["E6"] = (f"=IF(SUMIF(${L(BB)}$12:${L(BB + N - 1)}$12,0,${L(LB)}$19:${L(LB + N - 1)}$19)<=0,0,"
                   f"IF(J{RL}>0,999,COUNTIF(J{R1}:J{RL},\">0\")+1))")
        e["E7"] = (f"=IF(SUM(${L(LB)}$19:${L(LB + N - 1)}$19)<=0,0,"
                   f"IF(I{RL}>0,999,COUNTIF(I{R1}:I{RL},\">0\")+1))")
        e["E8"] = f"=SUM(L{R1}:L{RL})"
        e["E9"] = f"=SUM(K{R1}:K{RL})"
        for d in range(1, N + 1):
            r_ = dr(d)
            bc = L(BB + d - 1)
            e[f"{bc}7"] = f"=N({X(DS, 'G', r_)})"
            e[f"{bc}8"] = f"=N({X(DS, 'H', r_)})"
            e[f"{bc}9"] = f"={X(DS, 'AB', r_)}"
            e[f"{bc}10"] = f"={X(DS, 'AC', r_)}"
            e[f"{bc}11"] = f"={X(DS, 'AD', r_)}"
            e[f"{bc}12"] = f"={X(DS, 'AE', r_)}"
            e[f"{bc}13"] = d
            lc = L(LB + d - 1)
            e[f"{lc}19"] = f"=N({X(DS, 'E', r_)})"
            e[f"{lc}16"] = f'=IF({lc}{RL}>0,999,COUNTIF({lc}{R1}:{lc}{RL},">0")+1)'
            kc = L(KB + d - 1)
            e[f"{kc}15"] = f"=INDEX({kc}{R1}:{kc}{RL},$C$7)"
            if proj:
                e[f"{lc}14"] = f"=INDEX({XR(CACT, PCB + d - 1, R1, PCB + d - 1, TL)},$C$7)"
        K0, K1, R0_, R1_, B0, B1, O0, O1, L0, L1 = (L(KB), L(KB + N - 1), L(RB), L(RB + N - 1), L(BB), L(BB + N - 1),
                                                    L(OB), L(OB + N - 1), L(LB), L(LB + N - 1))
        for m in range(1, H + 1):
            r = 19 + m
            e.cell(r, 2, m)
            e.cell(r, 3, f"=$C$11+MAX(0,{X(CMON, 'E', r, ar=False)}+$C$8)")
            e.cell(r, 4, f"=$C$9*({X(CMON, 'G', r, ar=False)}+{X(CMON, 'H', r, ar=False)})")
            e.cell(r, 5, f"=$C$10*{X(CMON, 'F', r, ar=False)}")
            e.cell(r, 6, f"=IF($E{r}=0,0,INDEX(${R0_}{r}:${R1_}{r},$E{r}))")
            e.cell(r, 7, f"=IF($E{r}=0,0,INDEX(${K0}{r}:${K1}{r},$E{r}))")
            e.cell(r, 8, f"=MAX(0,$C{r}+$D{r}-SUMIF(${B0}$9:${B1}$9,0,${B0}{r}:${B1}{r}))")
            e.cell(r, 9, f"=SUM(${L0}{r}:${L1}{r})")
            e.cell(r, 10, f"=SUMIF(${B0}$12:${B1}$12,0,${L0}{r}:${L1}{r})")
            sum_o = f"SUM(${O0}{r}:${O1}{r})"
            int_nm = (f'SUMIF(${B0}$12:${B1}$12,0,${O0}{r}:${O1}{r})'
                      f'-SUMIFS(${L0}{r - 1}:${L1}{r - 1},${B0}$12:${B1}$12,0,${L0}{r - 1}:${L1}{r - 1},">0")')
            if proj:
                e.cell(r, 11, f"=IF($B{r}<$C$7,0,{sum_o}-$I{r})")
                e.cell(r, 12, f'=IF($B{r}<$C$7,0,{int_nm})')
            else:
                e.cell(r, 11, f"={sum_o}-$I{r}")
                e.cell(r, 12, f'={int_nm}')
            e.cell(r, 13, f"=IF($H{r}<=0,0,IF($F{r}>0,$E{r},IF(MIN(${K0}{r}:${K1}{r})>=1E+15,0,"
                          f"MATCH(MIN(${K0}{r}:${K1}{r}),${K0}{r}:${K1}{r},0))))")
            for d in range(1, N + 1):
                oc, kc, bc, rc, lc = (L(OB + d - 1), L(KB + d - 1), L(BB + d - 1), L(RB + d - 1), L(LB + d - 1))
                prev = f"{lc}{r - 1}"
                rate = X(CMON, RRB + d - 1, r, ac=False, ar=False)
                ls = X(CMON, LSB + d - 1, r, ac=False, ar=False)
                O, K, Bs, Rm = f"{oc}{r}", f"{kc}{r}", f"{bc}{r}", f"{rc}{r}"
                pu, mn, pc, ex, ck = f"{bc}$10", f"{bc}$7", f"{bc}$8", f"{bc}$9", f"{bc}$11"
                if proj:
                    e[O] = f"=IF(OR($B{r}<$C$7,{prev}<=0),0,ROUND({prev}*(1+{rate}),2))"
                else:
                    e[O] = f"=IF({prev}<=0,0,ROUND({prev}*(1+{rate}),2))"
                e[Bs] = f"=IF({O}=0,0,MIN({O},IF($B{r}<{pu},0,MAX({mn},ROUND({pc}*{O},2)))+$C$9*{ls}))"
                e[Rm] = f"=IF(OR({O}=0,{ex}=1,$B{r}<{pu},$C$6=4),0,{O}-{Bs})"
                e[K] = (f"=IF({Rm}=0,1E+15+{d},IF($C$6=2,{prev}/1E+7-{rate}*1E+6+{d}/1E+9,"
                        f"IF($C$6=3,{ck}*100+{d},{prev}+{d}/1E+6)))")
                ext = (f"IF({Rm}=0,0,MAX(0,MIN({Rm},$H{r}-IF($E{r}={d},0,$F{r}+SUMIF(${K0}{r}:${K1}{r},\"<\"&{K},"
                       f"${R0_}{r}:${R1_}{r})-IF(AND($E{r}>0,$G{r}<{K}),$F{r},0)))))")
                if proj and m <= T:
                    act = X(CACT, LB + d - 1, r, ac=False, ar=False)
                    e[f"{lc}{r}"] = (f"=IF($B{r}<$C$7,{act},MAX(0,ROUND(MIN(IF($B{r}=$C$7,{act},1E+15),"
                                     f"IF($B{r}=$C$7,{act}+{lc}$14,{O})-{Bs}-{ext}),2)))")
                else:
                    e[f"{lc}{r}"] = f"=ROUND({O}-{Bs}-{ext},2)"
        return e

    engine(CPLAN, "plan")
    engine(CPROJ, "proj")
    engine(CS2, "scen")
    engine(CS3, "scen")

    # minimums only (light engine: owed and balance only)
    e = calc[CMIN]
    e["E6"] = (f"=IF(SUMIF(${L(BB)}$12:${L(BB + N - 1)}$12,0,${L(LB)}$19:${L(LB + N - 1)}$19)<=0,0,"
               f"IF(J{RL}>0,999,COUNTIF(J{R1}:J{RL},\">0\")+1))")
    e["E7"] = (f"=IF(SUM(${L(LB)}$19:${L(LB + N - 1)}$19)<=0,0,"
               f"IF(I{RL}>0,999,COUNTIF(I{R1}:I{RL},\">0\")+1))")
    e["E8"] = f"=SUM(L{R1}:L{RL})"
    for d in range(1, N + 1):
        r_ = dr(d)
        bc, lc = L(BB + d - 1), L(LB + d - 1)
        e[f"{bc}7"], e[f"{bc}8"], e[f"{bc}10"], e[f"{bc}12"] = (f"=N({X(DS, 'G', r_)})", f"=N({X(DS, 'H', r_)})",
                                                              f"={X(DS, 'AC', r_)}", f"={X(DS, 'AE', r_)}")
        e[f"{lc}19"] = f"=N({X(DS, 'E', r_)})"
    O0, O1, L0, L1, B0, B1 = L(OB), L(OB + N - 1), L(LB), L(LB + N - 1), L(BB), L(BB + N - 1)
    for m in range(1, H + 1):
        r = 19 + m
        e.cell(r, 2, m)
        e.cell(r, 9, f"=SUM(${L0}{r}:${L1}{r})")
        e.cell(r, 10, f"=SUMIF(${B0}$12:${B1}$12,0,${L0}{r}:${L1}{r})")
        e.cell(r, 12, f'=SUMIF(${B0}$12:${B1}$12,0,${O0}{r}:${O1}{r})'
                      f'-SUMIFS(${L0}{r - 1}:${L1}{r - 1},${B0}$12:${B1}$12,0,${L0}{r - 1}:${L1}{r - 1},">0")')
        for d in range(1, N + 1):
            oc, bc, lc = L(OB + d - 1), L(BB + d - 1), L(LB + d - 1)
            prev = f"{lc}{r - 1}"
            rate = X(CMON, RRB + d - 1, r, ac=False, ar=False)
            e[f"{oc}{r}"] = f"=IF({prev}<=0,0,ROUND({prev}*(1+{rate}),2))"
            e[f"{lc}{r}"] = (f"=IF({oc}{r}=0,0,ROUND({oc}{r}-MIN({oc}{r},IF($B{r}<{bc}$10,0,MAX({bc}$7,"
                             f"ROUND({bc}$8*{oc}{r},2)))),2))")

    # ================================================================== cAct (actual balances from the log)
    ca_ = calc[CACT]
    SCKEY2, SCRES = XR(ST, 14, STMT0, 14, STMT0 + STMTN - 1), XR(ST, 17, STMT0, 17, STMT0 + STMTN - 1)
    for d in range(1, N + 1):
        ca_.cell(19, LB + d - 1, f"=N({X(DS, 'E', dr(d))})")
    for m in range(1, T + 1):
        r = 19 + m
        ca_.cell(r, 2, m)
        ca_.cell(r, 3, f"={X(CMON, 'C', r, ar=False)}")
        ca_.cell(r, 4, f"=SUM({L(LB)}{r}:{L(LB + N - 1)}{r})")
        ca_.cell(r, 5, f"=SUM({L(PCB)}{r}:{L(PCB + N - 1)}{r})")
        ca_.cell(r, 6, f"={X(CPLAN, 'K', r, ar=False)}")
        ca_.cell(r, 7, f"=SUM({L(PDB)}{r}:{L(PDB + N - 1)}{r})")
        for d in range(1, N + 1):
            k = f"{1000 * d}+$B{r}"
            ya, pd_, pc_, lc = L(YAB + d - 1), L(PDB + d - 1), L(PCB + d - 1), L(LB + d - 1)
            ycell = X(PP, 9 + 2 * (d - 1), r, ac=False, ar=False)
            pcell = X(PP, 8 + 2 * (d - 1), r, ac=False, ar=False)
            ca_[f"{ya}{r}"] = f'=IF(AND(UPPER({ycell})="Y",COUNTIF({LOGKDP},{k})=0),N({pcell}),0)'
            ca_[f"{pd_}{r}"] = f"=SUMIF({LOGKDP},{k},{LOGPAY})+{ya}{r}"
            ca_[f"{pc_}{r}"] = f"=SUMIF({LOGKC},{k},{LOGPAY})+{ya}{r}"
            prev = f"{lc}{r - 1}"
            rate = X(CMON, RRB + d - 1, r, ac=False, ar=False)
            ca_[f"{lc}{r}"] = (f"=IF(COUNTIF({SCKEY2},{k})>0,SUMIF({SCKEY2},{k},{SCRES}),ROUND({prev}+MAX(0,{prev})"
                               f"*{rate},2)+SUMIF({LOGKC},{k},{LOGADJ})-{pc_}{r})")

    # ================================================================== Statement Checks
    book.note(wt, 5, 2, "Payments and fees dated after the statement (same month) are applied on top. Away for a "
                        "few weeks? Add today's balance for each debt here and carry on.")
    wt.cell(6, 2, f'=IF(COUNTA(B{STMT0}:B{STMT0 + STMTN - 1})>0,"SAMPLE: select B{STMT0}:D{STMT0 + STMTN - 1} '
                  f'and press Delete","")').font = font(9, bold=True, color=CLAY)
    book.header(wt, 7, 2, ["Statement date", "Debt", "Statement balance", "Sheet expected", "Difference",
                           "What it means"], height=24)
    sk, sb, sl = (f"$K${STMT0}:$K${STMT0 + STMTN - 1}", f"$B${STMT0}:$B${STMT0 + STMTN - 1}",
                  f"$L${STMT0}:$L${STMT0 + STMTN - 1}")
    bal_blk = XR(CACT, LB, R1, LB + N - 1, TL)
    rate_blk = XR(CMON, RRB, R1, RRB + N - 1, RL)
    stmts = []
    for (sdt, snm, sv) in S["stmt"]:
        stmts.append((sdt, snm, sv))
    for i in range(STMTN):
        r = STMT0 + i
        e_ = stmts[i] if i < len(stmts) else (None,) * 3
        book.inp(wt, r, 2, e_[0], date_fmt)
        book.inp(wt, r, 3, e_[1])
        book.inp(wt, r, 4, e_[2], cur)
        wt[f"I{r}"] = f'=IF(C{r}="",0,IFERROR(MATCH(C{r},{names},0),0))'
        wt[f"J{r}"] = f"=IF(ISNUMBER(B{r}),{cal_idx(f'B{r}')},0)"
        wt[f"K{r}"] = f"=IF(OR(I{r}=0,J{r}<1,J{r}>{T},NOT(ISNUMBER(D{r}))),0,I{r}*1000+J{r})"
        wt[f"L{r}"] = "=ROW()"
        wt[f"M{r}"] = (f'=IF(K{r}=0,0,IF(COUNTIFS({sk},K{r},{sb},">"&B{r})+COUNTIFS({sk},K{r},{sb},B{r},{sl},">"&L{r})'
                       f'=0,1,0))')
        wt[f"N{r}"] = f"=IF(M{r}=1,K{r},0)"
        wt[f"O{r}"] = f'=IF(K{r}=0,0,SUMIFS({LOGPAY},{LOGIDX},I{r},{LOGDATE},">"&B{r},{LOGCAL},J{r}))'
        wt[f"P{r}"] = f'=IF(K{r}=0,0,SUMIFS({LOGADJ},{LOGIDX},I{r},{LOGDATE},">"&B{r},{LOGCAL},J{r}))'
        wt[f"Q{r}"] = f"=IF(K{r}=0,0,D{r}-O{r}+P{r})"
        wt[f"R{r}"] = (f"=IF(K{r}=0,0,IF(J{r}=1,N(INDEX({XR(DS, 5, DR0, 5, DRN)},I{r})),"
                       f"INDEX({bal_blk},J{r}-1,I{r})))")
        wt[f"S{r}"] = f"=IF(K{r}=0,0,INDEX({rate_blk},J{r},I{r}))"
        book.calc(wt, r, 5, (f'=IF(K{r}=0,"",ROUND(R{r}+MAX(0,R{r})*S{r},2)'
                             f'+SUMIFS({LOGADJ},{LOGIDX},I{r},{LOGDATE},"<="&B{r},{LOGCAL},J{r})'
                             f'-SUMIFS({LOGPAY},{LOGIDX},I{r},{LOGDATE},"<="&B{r},{LOGCAL},J{r}))'), cur)
        book.calc(wt, r, 6, f'=IF(K{r}=0,"",D{r}-E{r})', cur)
        book.calc(wt, r, 7, (f'=IF(K{r}=0,IF(AND(C{r}<>"",I{r}=0),"Debt name not found",IF(AND(ISNUMBER(B{r}),'
                             f'OR(J{r}<1,J{r}>{T})),"Date outside the tracked months","")),IF(M{r}=0,"A later check '
                             f'this month is used",IF(ABS(F{r})<1,"Matches: nothing to fix",IF(F{r}>0,"Statement '
                             f'higher: interest or fees the sheet did not have","Statement lower: a payment or '
                             f'credit not logged?"))))'), color=MUTED)
    for col in range(9, 20):
        wt.column_dimensions[CL(col)].hidden = True
    book.dv_list(wt, f"C{STMT0}:C{STMT0 + STMTN - 1}", names, strict=True)
    book.cf_cell(wt, f"F{STMT0}:F{STMT0 + STMTN - 1}", "greaterThan", [0.99], CLAY)
    wt.freeze_panes = f"A{STMT0}"

    # ================================================================== Payoff Plan
    a_local = "$BT$6"
    wp["BT6"] = f"={AIDX}"
    wp.column_dimensions["BT"].hidden = True
    book.kpi(wp, 6, 2, "This month", f"=EDATE({START},{a_local}-1)", month_fmt, span=2)
    book.kpi(wp, 6, 4, "Plan says pay" + unit, f"=INDEX(F{R1}:F{RL},{a_local})", cur, span=1)
    book.kpi(wp, 6, 5, "Focus debt this month", f'=INDEX(G{R1}:G{RL},{a_local})', span=1)
    wp["E7"].font = font(13, color=INK, serif=True)
    book.kpi(wp, 6, 6, "Planned debt-free", f'=IF({X(CPLAN, "E", 6)}=0,"—",IF({X(CPLAN, "E", 6)}>={H},"30+ yrs",'
                                           f'EDATE({START},{X(CPLAN, "E", 6)}-1)))', month_fmt, span=2)
    book.note(wp, 9, 2, "1. Pay the amount under each debt. 2. Paid exactly that? Type Y under Paid?. "
                        "Paid something else? Log it on Payment Log instead (a logged payment replaces the Y).")
    book.note(wp, 10, 2, "3. Optional: an Extra amount for one month (replaces your usual extra) and Extra goes to "
                         "(that debt gets the extra first that month, whatever the strategy).")
    book.note(wp, 11, 2, "Excluded debts get only their minimum. Paused debts get nothing until their date. "
                         "The current month is shaded.")
    wp.cell(12, 2, f'=IF(COUNTA(I{R1}:BO{TL})>0,"SAMPLE: Y marks in I{R1}:BO{TL} and the overrides in D{R1}:E{TL}'
                   f' are sample data; select and Delete","")').font = font(9, bold=True, color=CLAY)
    book.header(wp, 19, 2, ["Month #", "Month", "Extra (this month)", "Extra goes to", "Planned total" + unit,
                            "Focus debt"], height=30)
    for d in range(1, N + 1):
        pc_, yc = 8 + 2 * (d - 1), 9 + 2 * (d - 1)
        wp.merge_cells(start_row=18, start_column=pc_, end_row=18, end_column=yc)
        h = wp.cell(18, pc_, f'=IF({X(DS, 2, dr(d))}="","",{X(DS, 2, dr(d))})')
        h.font = font(8, bold=True, color=INK)
        h.alignment = Alignment(horizontal="center", vertical="bottom", wrap_text=True)
        book.header(wp, 19, pc_, ["Pay", "Paid?"], height=30)
        wp.cell(19, pc_).alignment = Alignment(horizontal="center", vertical="center")
        wp.column_dimensions[CL(pc_)].width = 10
        wp.column_dimensions[CL(yc)].width = 6
    wp.row_dimensions[18].height = 30
    tcol = 8 + 2 * N + 1   # BQ
    book.header(wp, 19, tcol, ["Planned balance" + unit, "Interest (plan)"], height=30)
    wp.column_dimensions[CL(tcol)].width = 14
    wp.column_dimensions[CL(tcol + 1)].width = 12
    ov = {dt.date(o[0].year, o[0].month, 1): o[1] for o in S["overrides"]}
    ym = {}
    for (mi, ds_) in S["ymarks"]:
        for d in ds_:
            ym[(mi, d)] = "Y"
    zero = '#,##0;-#,##0;"–"'
    for m in range(1, H + 1):
        r = 19 + m
        book.calc(wp, r, 2, m, align="center", border=False, color=MUTED)
        book.calc(wp, r, 3, f"={X(CMON, 'C', r, ar=False)}", month_fmt, border=False)
        mdate = dt.date(S["start"].year + (S["start"].month - 1 + m - 1) // 12, (S["start"].month - 1 + m - 1) % 12 + 1, 1)
        book.inp(wp, r, 4, None, cur0)
        book.inp(wp, r, 5, ov.get(mdate))
        book.calc(wp, r, 6, f"={X(CPLAN, 'K', r, ar=False)}", cur0, border=False, bold=True)
        book.calc(wp, r, 7, f'=IF({X(CPLAN, "M", r, ar=False)}=0,"",INDEX({names},{X(CPLAN, "M", r, ar=False)}))',
                  border=False, color=MOSS)
        for d in range(1, N + 1):
            pc_, yc = 8 + 2 * (d - 1), 9 + 2 * (d - 1)
            o = X(CPLAN, OB + d - 1, r, ac=False, ar=False)
            b = X(CPLAN, LB + d - 1, r, ac=False, ar=False)
            book.calc(wp, r, pc_, f'=IF({CL(pc_)}$18="","",{o}-{b})', zero, border=False)
            if m <= T:
                book.inp(wp, r, yc, ym.get((m, d)), align="center")
            else:
                wp.cell(r, yc).fill = solid("F3F1EC")
        book.calc(wp, r, tcol, f"={X(CPLAN, 'I', r, ar=False)}", cur0, border=False)
        book.calc(wp, r, tcol + 1, f"={X(CPLAN, 'L', r, ar=False)}", cur0, border=False, color=MUTED)
    ycols = " ".join(f"{CL(9 + 2 * (d - 1))}{R1}:{CL(9 + 2 * (d - 1))}{TL}" for d in range(1, N + 1))
    ydv = book.dv_list(wp, ycols.split()[0], ["Y"])
    for rng_ in ycols.split()[1:]:
        ydv.add(rng_)
    book.dv_list(wp, f"E{R1}:E{RL}", names)
    book.cf_expr(wp, ycols, f'UPPER(I{R1})="Y"', MOSS, MOSS_TINT, True)
    book.cf_expr(wp, f"B{R1}:G{RL}", f"$B{R1}={a_local}", INK, OAK_TINT, True)
    wp.freeze_panes = f"H{R1}"

    # ================================================================== Plan vs Actual
    va = "$T$6"
    wv["T6"] = f"={AIDX}"
    wv.column_dimensions["T"].hidden = True
    book.section(wv, 6, 2, "Through last month", 4)
    book.label(wv, 7, 2, "Planned payments")
    book.calc(wv, 7, 5, f'=SUMIF(B{R1}:B{TL},"<"&{va},D{R1}:D{TL})', cur)
    book.label(wv, 8, 2, "Paid")
    book.calc(wv, 8, 5, f'=SUMIF(B{R1}:B{TL},"<"&{va},E{R1}:E{TL})', cur)
    book.label(wv, 9, 2, "Difference", bold=True)
    book.total(wv, 9, 5, "=E8-E7", cur)
    book.label(wv, 10, 2, "This month so far")
    book.calc(wv, 10, 5, f'="Paid "&TEXT(INDEX(E{R1}:E{TL},{va}),"#,##0")&" of "&TEXT(INDEX(D{R1}:D{TL},{va}),'
                         f'"#,##0")&" planned"', border=False)
    book.section(wv, 11, 2, "At the end of this month", 4)
    book.label(wv, 12, 2, "Balance on plan")
    book.calc(wv, 12, 5, f"=INDEX(H{R1}:H{TL},{va})", cur)
    book.label(wv, 13, 2, "Balance on your real track", bold=True)
    book.calc(wv, 13, 5, f"=INDEX(I{R1}:I{TL},{va})", cur, bold=True)
    book.label(wv, 14, 2, "Debt-free on plan")
    book.calc(wv, 14, 5, f'=IF({X(CPLAN, "E", 6)}=0,"—",IF({X(CPLAN, "E", 6)}>={H},"30+ yrs",EDATE({START},{X(CPLAN, "E", 6)}-1)))', month_fmt)
    book.label(wv, 15, 2, "Debt-free on your real track", bold=True)
    book.calc(wv, 15, 5, f'=IF({X(CPROJ, "E", 6)}=0,"—",IF({X(CPROJ, "E", 6)}>={H},"30+ yrs",EDATE({START},{X(CPROJ, "E", 6)}-1)))', month_fmt,
              bold=True)
    book.cf_signed(wv, "E9")
    book.note(wv, 16, 2, "Paid counts each payment toward the due date it covers (a payment made early counts for the "
                         "next due date). Balances exclude any mortgage.")
    book.note(wv, 17, 2, "Real track = your real balances up to now; for this month and later it assumes the rest of "
                         "this month's plan gets paid.")
    book.header(wv, 19, 2, ["Month #", "Month", "Planned", "Paid", "Difference", "Running difference",
                            "Planned balance", "Actual then projected", "Where you are"], height=30)
    for m in range(1, T + 1):
        r = 19 + m
        book.calc(wv, r, 2, m, align="center", border=False, color=MUTED)
        book.calc(wv, r, 3, f"={X(CMON, 'C', r, ar=False)}", month_fmt, border=False)
        book.calc(wv, r, 4, f"={X(CACT, 'F', r, ar=False)}", cur0, border=False)
        book.calc(wv, r, 5, f'=IF($B{r}>{va},"",{X(CACT, "G", r, ar=False)})', cur0, border=False)
        book.calc(wv, r, 6, f'=IF(E{r}="","",E{r}-D{r})', cur0, border=False)
        book.calc(wv, r, 7, f'=IF(E{r}="","",SUM($F${R1}:F{r}))', cur0, border=False)
        book.calc(wv, r, 8, f"={X(CPLAN, 'J', r, ar=False)}", cur0, border=False)
        book.calc(wv, r, 9, f"={X(CPROJ, 'J', r, ar=False)}", cur0, border=False, bold=True)
        book.calc(wv, r, 10, f'=IF($B{r}>{va},"",IF(I{r}<H{r}-0.5,"Ahead",IF(I{r}>H{r}+0.5,"Behind","On plan")))',
                  border=False, align="center")
    book.cf_signed(wv, f"F{R1}:G{TL}")
    book.cf_status(wv, f"J{R1}:J{TL}", f"J{R1}", good=("Ahead", "On plan"), bad=("Behind",))
    book.cf_expr(wv, f"B{R1}:J{TL}", f"$B{R1}={va}", INK, OAK_TINT, True)
    # month picker
    book.section(wv, 6, 12, "One month, every debt", 7)
    book.label(wv, 7, 12, "Month to look at (blank = this month)")
    book.inp(wv, 7, 13, None, month_fmt, align="center")
    book.label(wv, 8, 12, "Showing")
    wv["T7"] = f"=IF(ISNUMBER(M7),MAX(1,MIN({T},{cal_idx('M7')})),{va})"
    book.calc(wv, 8, 13, f"=EDATE({START},$T$7-1)", month_fmt, bold=True, align="center")
    book.header(wv, 19, 12, ["Debt", "Planned", "Paid", "Difference", "Planned balance", "Actual balance", "Note"],
                height=30)
    for d in range(1, N + 1):
        r = 19 + d
        nm = X(DS, 2, dr(d))
        book.calc(wv, r, 12, f'=IF({nm}="","",{nm})')
        book.calc(wv, r, 13, f'=IF(L{r}="","",N(INDEX({XR(PP, 8 + 2 * (d - 1), R1, 8 + 2 * (d - 1), RL)},$T$7)))',
                  cur)
        book.calc(wv, r, 14, f'=IF(L{r}="","",INDEX({XR(CACT, PDB + d - 1, R1, PDB + d - 1, TL)},$T$7))', cur)
        book.calc(wv, r, 15, f'=IF(L{r}="","",N{r}-M{r})', cur)
        book.calc(wv, r, 16, f'=IF(L{r}="","",INDEX({XR(CPLAN, LB + d - 1, R1, LB + d - 1, RL)},$T$7))', cur)
        book.calc(wv, r, 17, f'=IF(L{r}="","",IF($T$7<={va},INDEX({XR(CACT, LB + d - 1, R1, LB + d - 1, TL)},$T$7),'
                             f'INDEX({XR(CPROJ, LB + d - 1, R1, LB + d - 1, RL)},$T$7)))', cur)
        book.calc(wv, r, 18, f'=IF(L{r}="","",IF(AND(M{r}=0,N{r}=0),"—",IF(ABS(O{r})<0.5,"As planned",'
                             f'IF(AND($T$7={va},N{r}=0),"Not paid yet",'
                             f'IF(O{r}>0,"Paid "&TEXT(O{r},"#,##0")&" more","Short "&TEXT(-O{r},"#,##0"))))))',
                  color=MUTED)
    book.label(wv, 20 + N, 12, "Total", bold=True)
    for c in (13, 14, 15):
        book.total(wv, 20 + N, c, f"=SUM({CL(c)}20:{CL(c)}{19 + N})", cur)
    book.cf_signed(wv, f"O20:O{19 + N}")
    wv.freeze_panes = f"A{R1}"

    # ================================================================== Scenarios
    book.section(wsn, 6, 2, "Compare", 9)
    book.note(wsn, 7, 2, "Scenarios run from your plan start with your debts, budget and lump sums. Change the shaded "
                         "cells in rows 10-11.")
    book.header(wsn, 9, 2, ["Scenario", "Strategy", "Extra +/- a month", "Lump sums", "Debt-free",
                            "Months", "Total interest", "Interest saved vs minimums", "vs your plan"], height=34)
    rows = [("Your plan", f"={X(DS, 'C', 8)}", 0, "Y", CPLAN, "calc"),
            ("Scenario 2", "Your plan", 100, "Y", CS2, "inp"),
            ("Scenario 3", "Avalanche", 0, "Y", CS3, "inp"),
            ("Minimums only", "Minimums only", 0, "N", CMIN, "calc"),
            ("Your real track (from today)", "Your plan, from your real balances", None, "Y", CPROJ, "calc")]
    for i, (lab, stv, dlt, lus, eng, kind) in enumerate(rows):
        r = 10 + i
        book.label(wsn, r, 2, lab, bold=(i == 0))
        if kind == "inp":
            book.inp(wsn, r, 3, stv, align="center")
            book.inp(wsn, r, 4, dlt, cur0, align="center")
            book.inp(wsn, r, 5, lus, align="center")
        else:
            book.calc(wsn, r, 3, stv, align="center")
            book.calc(wsn, r, 4, dlt if dlt is not None else "—", cur0, align="center")
            book.calc(wsn, r, 5, lus, align="center")
        idx = X(eng, "E", 6)
        book.calc(wsn, r, 6, f'=IF({idx}=0,"—",IF({idx}>={H},"30+ yrs",EDATE({START},{idx}-1)))', month_fmt, align="center",
                  bold=True)
        book.calc(wsn, r, 7, f'=IF({idx}=0,"—",IF({idx}>={H},"360+",{idx}))', "0", align="center")
        if eng == CPROJ:
            book.calc(wsn, r, 8, f"={X(eng, 'E', 8)}+SUMIF({XR(DS, 31, DR0, 31, DRN)},0,{XR(DS, 24, DR0, 24, DRN)})",
                      cur0)
        else:
            book.calc(wsn, r, 8, f"={X(eng, 'E', 8)}", cur0)
        book.calc(wsn, r, 9, f"=$H$13-H{r}", cur0)
        book.calc(wsn, r, 10, f"=$H$10-H{r}", cur0)
    book.dv_list(wsn, "C11:C12", SCEN_STRATS, strict=True)
    book.dv_list(wsn, "E11:E12", ["Y", "N"], strict=True)
    book.cf_signed(wsn, "I10:J14")
    book.note(wsn, 15, 2, "Total interest counts every debt except a mortgage only when it is in the plan; the real "
                          "track adds interest and fees so far to what is still to come.")
    book.section(wsn, 16, 2, "Target debt-free date", 4)
    book.label(wsn, 17, 2, "I want to be debt-free by")
    tgt = dt.date(S["start"].year + 3, 12, 1)
    book.inp(wsn, 17, 3, tgt, month_fmt, align="center")
    wsn["D17"] = f"=IF(ISNUMBER(C17),(YEAR(C17)-YEAR({ASOF}))*12+MONTH(C17)-MONTH({ASOF})+1,0)"
    wsn["D17"].number_format = '0" months"'
    wsn["D17"].font = font(9, color=MUTED)
    book.label(wsn, 18, 2, "Monthly payment needed", bold=True)
    book.total(wsn, 18, 3, f"=SUM({XR(DS, 41, DR0, 41, DRN)})", cur)
    book.label(wsn, 18, 5, "Your plan now")
    book.calc(wsn, 18, 6, f"=SUMIF({XR(DS, 31, DR0, 31, DRN)},0,{XR(DS, 27, DR0, 27, DRN)})+{XTRA}", cur)
    book.label(wsn, 18, 7, "Extra needed")
    book.calc(wsn, 18, 8, "=MAX(0,C18-F18)", cur, bold=True)
    book.cf_cell(wsn, "H18", "greaterThan", [0], CLAY)
    book.note(wsn, 17, 5, "Starting this month, from each debt's balance at the start of the month: every debt "
                          "(not a mortgage) paid off evenly through the target month at its current rate. Put the "
                          "extra needed in Scenario 2 to check it.")
    # per-month comparison table (also feeds the chart)
    book.header(wsn, 19, 2, ["Month #", "Month", "Your plan", "Scenario 2", "Scenario 3", "Minimums only",
                             "Real track"], height=26)
    for m in range(1, H + 1):
        r = 19 + m
        book.calc(wsn, r, 2, m, align="center", border=False, color=MUTED)
        book.calc(wsn, r, 3, f"={X(CMON, 'C', r, ar=False)}", month_fmt, border=False)
        for j, eng in enumerate((CPLAN, CS2, CS3, CMIN, CPROJ)):
            book.calc(wsn, r, 4 + j, f"={X(eng, 'J', r, ar=False)}", cur0, border=False)
    wsn.freeze_panes = "A10"

    # ================================================================== Dashboard
    E6 = X(CPROJ, "E", 6)
    debt_free = f'=IF(SUMIF({XR(DS, 31, DR0, 31, DRN)},0,{XR(DS, 5, DR0, 5, DRN)})<=0,"—",IF({E6}>={H},"30+ yrs",' \
                f'EDATE({START},{E6}-1)))'
    book.kpi(wd, 6, 2, "Debt-free date (from what you paid)", debt_free, "mmmm yyyy", span=3, color=MOSS)
    book.kpi(wd, 6, 5, "Planned debt-free", f'=IF({X(CPLAN, "E", 6)}=0,"—",IF({X(CPLAN, "E", 6)}>={H},"30+ yrs",EDATE({START},'
                                           f'{X(CPLAN, "E", 6)}-1)))', "mmm yyyy", span=2)
    book.kpi(wd, 6, 7, "Ahead or behind", f'=IF(OR({E6}>={H},{X(CPLAN, "E", 6)}>={H},{E6}=0),"—",'
                                         f'IF({X(CPLAN, "E", 6)}-{E6}>0,{X(CPLAN, "E", 6)}-{E6}&" mo ahead",'
                                         f'IF({X(CPLAN, "E", 6)}-{E6}<0,{E6}-{X(CPLAN, "E", 6)}&" mo behind",'
                                         f'"On plan")))', span=2)
    owed = f"SUMIF({XR(DS, 31, DR0, 31, DRN)},0,{XR(DS, 16, DR0, 16, DRN)})"
    orig = (f"SUMPRODUCT(({XR(DS, 31, DR0, 31, DRN)}=0)*({XR(DS, 2, DR0, 2, DRN)}<>\"\")*"
            f"(({XR(DS, 4, DR0, 4, DRN)}>0)*{XR(DS, 4, DR0, 4, DRN)}+({XR(DS, 4, DR0, 4, DRN)}<=0)*"
            f"{XR(DS, 5, DR0, 5, DRN)}))")
    book.kpi(wd, 6, 9, "Owed now" + unit, f"={owed}", cur0, span=2)
    book.kpi(wd, 6, 11, "Debts cleared", f'=COUNTIF({XR(DS, 20, DR0, 20, DRN)},"Paid off")&" of "&'
                                         f'COUNTIF({XR(DS, 2, DR0, 2, DRN)},"?*")', span=2)
    wd["P6"] = f"={orig}"
    wd["P7"] = f"={owed}"
    wd.column_dimensions["P"].hidden = True
    book.kpi(wd, 9, 2, "Paid off so far" + unit, "=MAX(0,P6-P7)", cur0, span=2)
    book.kpi(wd, 9, 4, "% of the way", '=IF(P6>0,MAX(0,1-P7/P6),0)', "0%", span=1)
    book.kpi(wd, 9, 5, "Interest & fees so far", f"=SUMIF({XR(DS, 31, DR0, 31, DRN)},0,{XR(DS, 24, DR0, 24, DRN)})",
             cur0, span=2)
    book.kpi(wd, 9, 7, "Interest still to come", f"={X(CPROJ, 'E', 8)}", cur0, span=2)
    book.kpi(wd, 9, 9, "Pay this month", f"=INDEX({XR(PP, 6, R1, 6, RL)},{AIDX})", cur0, span=2)
    book.kpi(wd, 9, 11, "Focus debt", f'=INDEX({XR(PP, 7, R1, 7, RL)},{AIDX})', span=2)
    wd["K10"].font = font(12, color=INK, serif=True)
    wd["K10"].alignment = Alignment(horizontal="left", vertical="center", indent=1, wrap_text=True)
    bar = wd.cell(12, 2, '=REPT("■",ROUND(MAX(0,MIN(1,IF(P6>0,1-P7/P6,0)))*40,0))&'
                         'REPT("□",40-ROUND(MAX(0,MIN(1,IF(P6>0,1-P7/P6,0)))*40,0))')
    bar.font = font(12, color=MOSS)
    wd.merge_cells("B12:I12")

    book.note(wd, 13, 2, f'="Excludes any mortgage. Debt-free date = your real balances today, then your plan from '
                         f'here. Your plan saves "&TEXT({X(SC, "I", 10)},"$#,##0")&" in interest against paying '
                         f'minimums only."')
    if ca:
        book.label(wd, 14, 2, "Mortgage-free (if a mortgage is listed):", size=9, color=MUTED)
        wd.cell(14, 5, f'=IF(SUMIF({XR(DS, 31, DR0, 31, DRN)},1,{XR(DS, 5, DR0, 5, DRN)})<=0,"—",IF({X(CPROJ, "E", 7)}'
                       f'>={H},"30+ yrs",EDATE({START},{X(CPROJ, "E", 7)}-1)))').number_format = "mmm yyyy"
        wd.cell(14, 5).font = font(9, bold=True)
    # debts at a glance (compact list of named debts)
    book.section(wd, 34, 2, "Your debts", 11)
    book.header(wd, 35, 2, ["Debt", "", "Owed now", "Paid off", "%", "Progress", "", "Status", "", "Paid off by",
                            "Plan order"], height=24)
    for k in range(1, N + 1):
        r = 35 + k
        idx = f"MATCH({k},{XR(DS, 42, DR0, 42, DRN)},0)"
        book.calc(wd, r, 2, f'=IFERROR(INDEX({names},{idx}),"")', bold=True)
        wd.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        book.calc(wd, r, 4, f'=IF(B{r}="","",INDEX({XR(DS, 16, DR0, 16, DRN)},{idx}))', cur0)
        book.calc(wd, r, 5, f'=IF(B{r}="","",MAX(0,N(INDEX({XR(DS, 4, DR0, 4, DRN)},{idx}))-D{r}))', cur0)
        book.calc(wd, r, 6, f'=IF(B{r}="","",INDEX({XR(DS, 18, DR0, 18, DRN)},{idx}))', "0%", align="center")
        book.calc(wd, r, 7, f'=IF(B{r}="","",INDEX({XR(DS, 19, DR0, 19, DRN)},{idx}))', color=MOSS)
        wd.merge_cells(start_row=r, start_column=7, end_row=r, end_column=8)
        book.calc(wd, r, 9, f'=IF(B{r}="","",INDEX({XR(DS, 20, DR0, 20, DRN)},{idx}))')
        wd.merge_cells(start_row=r, start_column=9, end_row=r, end_column=10)
        book.calc(wd, r, 11, f'=IF(B{r}="","",INDEX({XR(DS, 21, DR0, 21, DRN)},{idx}))', month_fmt, align="center")
        book.calc(wd, r, 12, f'=IF(B{r}="","",INDEX({XR(DS, 23, DR0, 23, DRN)},{idx}))', align="center")
    book.cf_expr(wd, f"I36:I{35 + N}", 'LEFT($I36,7)="Overdue"', CLAY, CLAY_TINT, True)
    book.cf_expr(wd, f"I36:I{35 + N}", 'LEFT($I36,5)="Below"', CLAY, CLAY_TINT, True)
    book.cf_expr(wd, f"I36:I{35 + N}", 'LEFT($I36,4)="Paid"', MOSS, MOSS_TINT, True)
    book.cf_expr(wd, f"L36:L{35 + N}", "$L36=1", MOSS, MOSS_TINT, True)
    # charts
    ch = LineChart()
    ch.add_data(Reference(wv, min_col=8, min_row=19, max_row=TL), titles_from_data=True)
    ch.add_data(Reference(wv, min_col=9, min_row=19, max_row=TL), titles_from_data=True)
    ch.set_categories(Reference(wv, min_col=3, min_row=R1, max_row=TL))
    book._style_chart(ch, "Balance: plan vs real (excl. mortgage)", 19, 9)
    book._color_series(ch, ["C9BBA0", MOSS], line=True)
    for s in ch.series:
        s.marker.symbol = "none"
    ch.y_axis.numFmt = cur0
    ch.x_axis.number_format = "mmm yy"
    ch.x_axis.tickLblSkip = 6
    wd.add_chart(ch, "B16")
    dn = DoughnutChart(holeSize=60)
    for j, (lab, f_) in enumerate((("Paid off", "=MAX(0,P6-P7)"), ("Still owed", "=MAX(0,P7)"))):
        book.label(wd, 12, 11 + j, lab, size=8, color=MUTED, align="right")
        book.calc(wd, 13, 11 + j, f_, cur0, size=9, align="right", border=False)
    dn.add_data(Reference(wd, min_col=11, max_col=12, min_row=13), from_rows=True)
    dn.set_categories(Reference(wd, min_col=11, max_col=12, min_row=12))
    dn.title = "Paid off vs still owed"
    dn.width, dn.height = 10, 9
    dn.legend.position = "b"
    for i, col in enumerate((MOSS, "E4DCCD")):
        pt = DataPoint(idx=i)
        pt.graphicalProperties.solidFill = col
        pt.graphicalProperties.line.solidFill = "FFFFFF"
        dn.series[0].dPt.append(pt)
    book.charts += 1
    wd.add_chart(dn, "J16")
    bc = BarChart()
    bc.type = "bar"
    bc.grouping = "stacked"
    bc.overlap = 100
    bc.gapWidth = 50
    bc.add_data(Reference(wd, min_col=5, min_row=35, max_row=35 + 12), titles_from_data=True)
    bc.add_data(Reference(wd, min_col=4, min_row=35, max_row=35 + 12), titles_from_data=True)
    bc.set_categories(Reference(wd, min_col=2, min_row=36, max_row=35 + 12))
    book._style_chart(bc, "Paid off and still owed, by debt (first 12)", 19, 9)
    book._color_series(bc, [MOSS, "D8CDB8"])
    bc.x_axis.scaling.orientation = "maxMin"
    bc.y_axis.numFmt = cur0
    wd.add_chart(bc, "B67")
    # scenario chart
    sc = LineChart()
    for j in range(4):
        sc.add_data(Reference(wsn, min_col=4 + j, min_row=19, max_row=19 + 180), titles_from_data=True)
    sc.set_categories(Reference(wsn, min_col=3, min_row=R1, max_row=19 + 180))
    book._style_chart(sc, "Balance by scenario (first 15 years)", 17, 8.5)
    book._color_series(sc, [OAK, MOSS, CLAY, "B8B0A2"], line=True)
    for s in sc.series:
        s.marker.symbol = "none"
    sc.y_axis.numFmt = cur0
    sc.x_axis.number_format = "mmm yy"
    sc.x_axis.tickLblSkip = 12
    wsn.add_chart(sc, "L6")
    wd.freeze_panes = "A6"

    # ---------------- sample statement: the sheet's own estimate plus a small gap, so the check shows a difference
    wt.cell(STMT0, 4, _stmt_value(S))

    # ---------------- defined names for the sample blocks (Excel Name Box / Sheets Named ranges)
    blocks = {"Sample_Debts": f"{q(DS)}!$B${DR0}:$O${DRN}",
              "Sample_PaymentLog": f"{q(LG)}!$B${LOG0}:$F${LOG0 + LOGN - 1}",
              "Sample_PaidMarks": f"{q(PP)}!$D${R1}:$BO${TL}",
              "Sample_LumpSums": f"{q(LU)}!$B${LUMP0}:$E${LUMP0 + LUMPN - 1}",
              "Sample_Statements": f"{q(ST)}!$B${STMT0}:$D${STMT0 + STMTN - 1}",
              "Sample_RateChanges": f"{q(RC)}!$B${RC0}:$E${RC0 + RCN - 1}"}
    for nm, ref in blocks.items():
        try:
            wb.defined_names[nm] = DefinedName(nm, attr_text=ref)
        except TypeError:
            wb.defined_names.append(DefinedName(nm, attr_text=ref))

    # ---------------- Start Here
    book.build_start([
        ("Clear the sample", "Every input sheet shows a clay SAMPLE line naming its block (Debts B14:O43, Payment "
                             "Log, Paid? marks, Lump Sums, Statement Checks, Rate Changes). Select it and press "
                             "Delete. Also clear Debts G7 (the sample's 'today'). Excel: type a name such as "
                             "Sample_Debts in the Name Box to select a block."),
        ("List your debts and pick a plan", "On Debts: name, type, balance on your start date, APR, minimum and "
                                            "due day for each debt (up to 30). Choose Snowball, Avalanche or Custom "
                                            "and type your extra. Optional: original balance, promo end, pause, "
                                            "exclude."),
        ("Pay, then mark or log it", f"Payoff Plan shows what to pay on each debt each month. Paid exactly that? "
                                     f"Type Y under Paid?. Paid something else, a lump sum or a fee? Add a row on "
                                     f"Payment Log (date, debt, amount, type). It fits a phone screen."),
        ("Check in once a month", "Dashboard shows your debt-free date from what you really paid, against the plan. "
                                  "Got a statement? Type its balance on Statement Checks and the sheet resets to it. "
                                  "Scenarios compares strategies and finds the payment for a target date."),
    ], tips=[
        ("How the money moves", "Each month every debt in the plan gets its minimum. The rest of your budget (your "
                                "extra plus the minimums of debts already paid off) goes to the focus debt: smallest "
                                "balance this month (Snowball), highest rate this month (Avalanche) or your order "
                                "(Custom). 'Extra goes to' on Payoff Plan overrides the focus for one month."),
        ("Pause and exclude", "Pause until: no payment until that date (its minimum goes to the focus debt). Exclude "
                              "from rollover: paid its minimum on its own; it never gets extra and its payment does "
                              "not roll forward when it is paid off."),
        ("0% promos", "Give the promo APR and its end date. The regular APR applies from the month after. Debts "
                      "shows the monthly payment that clears the balance before the promo ends, in moss if your "
                      "plan already does."),
        ("Missed a few weeks?", "Nothing breaks. Add today's balance for each debt on Statement Checks; the sheet "
                                "uses it from there, and the debt-free date updates."),
        ("Start over with a new plan", "Copy Debts 'Balance now', paste as values into 'Balance on start date', "
                                       "set a new plan start month, then clear older Paid? marks and log rows."),
        ("Excel 2016+, Mac, Google Sheets", "No macros, no add-ins and no 365-only functions, so it works in Excel "
                                            "2016 or later (Windows and Mac) and in Google Sheets, including the "
                                            "phone apps. Dropdowns are used instead of checkboxes."),
        ("Private by design", "No bank login and no subscription. Your numbers stay in your own file."),
    ] + ([("Canadian details", "Mortgages compound semi-annually (Interest Act). The federal Canada Student Loan "
                               "portion is interest-free. Lines of credit, HELOCs and the CRA prescribed rate change "
                               "with prime or each quarter: log each change on Rate Changes.")] if ca else []),
        headline=("Plan your payoff, log what you really pay, and see your real debt-free date. Snowball, Avalanche "
                  "or your own order; lump sums, 0% promos, pauses, statement checks; up to 30 debts."
                  + (" Canadian edition: CAD, lines of credit, HELOCs, CRA, semi-annual mortgages." if ca else "")))
    return book
