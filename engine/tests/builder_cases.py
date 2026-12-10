"""Worked examples for the purpose-built templates (imported by worked_examples.py).

Every expected value is computed here in plain Python (closed-form formulas or month-by-month loops),
never read back from a workbook.
"""
import datetime as dt
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from archetypes.taxmodel import CA_FED, PROV, STATE, US_FED, US_STD, py_bracket  # noqa: E402

D = dt.datetime


def clear(ws, rows, cols):
    for r in rows:
        for c in cols:
            cell = ws[f"{c}{r}"]
            if not (isinstance(cell.value, str) and cell.value.startswith("=")):
                cell.value = None


def clear_all(ws, rows, cols):
    for r in rows:
        for c in cols:
            ws[f"{c}{r}"] = None


def cols(a, b):
    from openpyxl.utils import column_index_from_string as ci, get_column_letter as gl
    return [gl(i) for i in range(ci(a), ci(b) + 1)]


def chk(label, ref, expected, tol=0.01, kind="money"):
    return {"label": label, "ref": ref, "expected": expected, "tol": tol, "kind": kind}


def put_all(ws, mapping):
    for k, v in mapping.items():
        ws[k] = v


def fv(r, n, pmt, pv=0.0):
    """Excel FV sign convention collapsed: future value of paying `pmt` per period and `pv` now (both positive)."""
    if r == 0:
        return pv + pmt * n
    return pv * (1 + r) ** n + pmt * ((1 + r) ** n - 1) / r


def pmt(r, n, pv):
    return pv / n if r == 0 else pv * r / (1 - (1 + r) ** -n)


def pv_annuity(r, n, p, due=False):
    v = p * n if r == 0 else p * (1 - (1 + r) ** -n) / r
    return v * (1 + r) if due else v


def nper(r, p, pv):
    return pv / p if r == 0 else -math.log(1 - r * pv / p) / math.log(1 + r)


def cents(x):
    return round(x + 1e-9, 2)


# ---------------------------------------------------------------- tax references
def ca_tax(x, prov):
    fed = max(0.0, py_bracket(x, CA_FED) - 16452 * 0.14)
    th, rt, pa, ab = PROV[prov]
    tbl = list(zip(th, [r / 100 for r in rt]))
    return fed * (1 - ab) + max(0.0, py_bracket(x, tbl) - pa * tbl[0][1])


def ca_payroll(g, qc=False):
    rate = 0.064 if qc else 0.0595
    return (max(0, min(g, 74600) - 3500) * rate + max(0, min(g, 85000) - 74600) * 0.04 +
            min(g, 68900) * (0.0131 if qc else 0.0163) + (min(g, 103000) * 0.00494 if qc else 0))


def us_fed(x):
    return py_bracket(max(0.0, x - US_STD), US_FED)


def us_state(x, st):
    th, rt, ded, _ = STATE[st]
    return py_bracket(max(0.0, x - ded), list(zip(th, [r / 100 for r in rt])))


def us_payroll(g, st):
    return min(g, 184500) * 0.062 + g * 0.0145 + max(0, g - 200000) * 0.009 + g * STATE[st][3] / 100


# ================================================================ paycheck family
def paycheck_us():
    sal = 60000.0
    fed, payroll = us_fed(sal), us_payroll(sal, "Texas")

    def setup(wb):
        put_all(wb["Calculator"], {"C7": sal, "C8": "Texas", "C9": "Monthly", "C10": 0, "C11": 0, "C12": 0, "C13": 0})
    net = sal - fed - payroll
    return {"slug": "paycheck-calculator-us", "setup": setup,
            "scenario": "Salary 60,000 in Texas, monthly pay, no deductions. Federal tax on 60,000 - 16,100 standard deduction.",
            "checks": [chk("Federal income tax", "Calculator!G13", fed), chk("State tax (Texas)", "Calculator!G14", 0.0),
                       chk("Social Security + Medicare", "Calculator!G15", payroll),
                       chk("Take-home per year", "Calculator!G18", net), chk("Take-home per month", "Calculator!F18", net / 12),
                       chk("By State: Texas row equals the calculator", f"By State!F{7 + list(STATE).index('Texas')}", net),
                       chk("By State: Illinois take-home", f"By State!F{7 + list(STATE).index('Illinois')}",
                           sal - fed - us_state(sal, "Illinois") - us_payroll(sal, "Illinois"))]}


def paycheck_ny():
    sal = 90000.0
    fed, st, payroll = us_fed(sal), us_state(sal, "New York"), us_payroll(sal, "New York")

    def setup(wb):
        put_all(wb["Calculator"], {"C7": sal, "C8": "New York", "C9": "Bi-weekly", "C10": 0, "C11": 0, "C12": 0, "C13": 0})
    return {"slug": "paycheck-calculator-new-york", "setup": setup,
            "scenario": "Salary 90,000 in New York (8,000 state deduction, 4%-6% brackets), bi-weekly.",
            "checks": [chk("New York income tax", "Calculator!G14", st), chk("Federal income tax", "Calculator!G13", fed),
                       chk("Take-home per pay", "Calculator!F18", (sal - fed - st - payroll) / 26)]}


def paycheque_on():
    sal, ret = 75000.0, 0.05
    x = sal * (1 - ret)
    tax, pay = ca_tax(x, "Ontario"), ca_payroll(sal)
    fed = max(0.0, py_bracket(x, CA_FED) - 16452 * 0.14)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": sal, "C8": "Ontario", "C9": "Bi-weekly", "C10": ret, "C11": 0, "C12": 0})
    return {"slug": "paycheque-calculator-ontario", "setup": setup,
            "scenario": "Salary 75,000 in Ontario, 5% RRSP, bi-weekly. Taxable 71,250.",
            "checks": [chk("Federal tax", "Calculator!G13", fed), chk("Ontario tax", "Calculator!G14", tax - fed),
                       chk("CPP + EI", "Calculator!G15", pay),
                       chk("Take-home per pay", "Calculator!F18", (sal - sal * ret - tax - pay) / 26)]}


def paycheque_qc():
    sal = 60000.0
    tax, pay = ca_tax(sal, "Quebec"), ca_payroll(sal, qc=True)
    fed = max(0.0, py_bracket(sal, CA_FED) - 16452 * 0.14) * (1 - 0.165)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": sal, "C8": "Quebec", "C9": "Monthly", "C10": 0, "C11": 0, "C12": 0})
    return {"slug": "paycheque-calculator-quebec", "setup": setup,
            "scenario": "Salary 60,000 in Quebec: 16.5% federal abatement, QPP 6.4%, EI 1.31%, QPIP 0.494%.",
            "checks": [chk("Federal tax after the 16.5% abatement", "Calculator!G13", fed),
                       chk("Quebec tax", "Calculator!G14", tax - fed), chk("QPP + EI + QPIP", "Calculator!G15", pay),
                       chk("Take-home per year", "Calculator!G18", sal - tax - pay)]}


def se_on():
    net = 70000.0
    cpp = 2 * 0.0595 * (net - 3500)
    half = 0.0595 * (net - 3500)
    tax = ca_tax(net - half, "Ontario")

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 80000, "C8": "Ontario", "C9": 10000, "C10": 0, "C11": 0, "C12": 0})
    return {"slug": "self-employed-tax-calculator-ontario", "setup": setup,
            "scenario": "Revenue 80,000, expenses 10,000 in Ontario: CPP both halves on 70,000, employer half deducted.",
            "checks": [chk("Net business income", "Calculator!F7", net), chk("CPP both halves", "Calculator!F8", cpp),
                       chk("Taxable income", "Calculator!F11", net - half),
                       chk("Total tax & CPP", "Calculator!F14", tax + cpp),
                       chk("Quarterly instalment", "Calculator!F16", (tax + cpp) / 4)]}


def se_tx():
    net = 80000.0
    base = net * 0.9235
    se = base * 0.124 + base * 0.029
    ti = net - se / 2
    fed = us_fed(ti)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 100000, "C8": "Texas", "C9": 20000, "C10": 0, "C11": 0, "C12": "No", "C13": 0})
    return {"slug": "self-employed-tax-calculator-texas", "setup": setup,
            "scenario": "1099 revenue 100,000, expenses 20,000 in Texas, no QBI: SE tax on 92.35% of 80,000, half deducted.",
            "checks": [chk("Self-employment tax", "Calculator!F8", se), chk("Taxable income", "Calculator!F11", ti),
                       chk("Federal income tax", "Calculator!F12", fed),
                       chk("Quarterly payment", "Calculator!F16", (se + fed) / 4)]}


def overtime_us():
    base, ot = 20 * 40 * 52.0, 20 * 5 * 1.5 * 52.0

    def net(g):
        return g - us_fed(g) - us_payroll(g, "Texas")

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 20, "C8": "Texas", "C9": "Weekly", "C10": 40, "C11": 5, "C12": 1.5, "C13": 0,
                                   "C14": 52, "C15": 0})
    return {"slug": "overtime-calculator-us", "setup": setup,
            "scenario": "20/hour, 40 regular + 5 overtime hours a week at 1.5x, Texas, weekly pay.",
            "checks": [chk("Overtime gross per year", "Calculator!G20", ot),
                       chk("Overtime take-home per year", "Calculator!G21", net(base + ot) - net(base)),
                       chk("Take-home per pay with overtime", "Calculator!G24", net(base + ot) / 52)]}


def bonus_us():
    sal, bonus = 80000.0, 10000.0

    def tax(g):
        return us_fed(g) + us_payroll(g, "Texas")

    def setup(wb):
        put_all(wb["Calculator"], {"C7": sal, "C8": "Texas", "C9": bonus, "C10": 0, "C11": 0})
    extra = tax(sal + bonus) - tax(sal)
    return {"slug": "bonus-calculator-us", "setup": setup,
            "scenario": "Salary 80,000 plus a 10,000 bonus in Texas; nothing sheltered.",
            "checks": [chk("Extra tax & payroll on the bonus", "Calculator!G22", extra),
                       chk("Bonus cash kept", "Calculator!G23", bonus - extra)]}


def reverse_ca():
    target = 2500.0

    def setup(wb):
        put_all(wb["Calculator"], {"C7": target, "C8": "Ontario", "C9": "Bi-weekly", "C10": 0})
    return {"slug": "reverse-paycheck-canada", "setup": setup,
            "scenario": "Need 2,500 take-home every two weeks in Ontario; the check row recomputes take-home at the answer.",
            "checks": [chk("Take-home at the gross found (per pay)", "Calculator!F24", target, tol=2.0)]}


def marginal_ca():
    x = 95000.0
    m = (ca_tax(x + 1000, "Ontario") - ca_tax(x, "Ontario")) / 1000

    def setup(wb):
        put_all(wb["Calculator"], {"C7": x, "C8": "Ontario", "C9": 1000})
    return {"slug": "marginal-tax-rate-canada", "setup": setup,
            "scenario": "Taxable income 95,000 in Ontario: 20.5% federal + 9.15% Ontario bracket.",
            "checks": [chk("Total income tax", "Calculator!F9", ca_tax(x, "Ontario")),
                       chk("Combined marginal rate", "Calculator!F12", m, tol=1e-6, kind="pct"),
                       chk("Average rate", "Calculator!F10", ca_tax(x, "Ontario") / x, tol=1e-6, kind="pct")]}


def refund_ca():
    def setup(wb):
        put_all(wb["Calculator"], {"C7": 60000, "C8": "Ontario", "C9": 0, "C10": 5000, "C11": 0, "C12": 0, "C13": 9000,
                                   "C14": 0})
    owed = ca_tax(55000, "Ontario")
    return {"slug": "tax-refund-estimator-canada", "setup": setup,
            "scenario": "Employment income 60,000, RRSP deduction 5,000, tax withheld 9,000, Ontario.",
            "checks": [chk("Tax owed", "Calculator!F11", owed), chk("Refund / (owing)", "Calculator!F13", 9000 - owed)]}


def capgains_ca():
    def setup(wb):
        put_all(wb["Calculator"], {"C7": 20000, "C8": "Ontario", "C9": 10000, "C10": 0, "C11": 50000, "C12": 0.5})
    return {"slug": "capital-gains-canada", "setup": setup,
            "scenario": "Sell for 20,000 with ACB 10,000; other income 50,000; 50% inclusion, Ontario.",
            "checks": [chk("Taxable capital gain", "Calculator!F8", 5000.0),
                       chk("Tax on the gain", "Calculator!F11", ca_tax(55000, "Ontario") - ca_tax(50000, "Ontario"))]}


# ================================================================ calculators
def rrsp_tfsa(reinvest):
    now, later, cash, yrs, r = 0.30, 0.20, 4900.0, 20, 0.05
    rc = cash / (1 - now) if reinvest else cash
    rg = fv(r, yrs, rc)
    ra = rg * (1 - later)
    ta = fv(r, yrs, cash)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": now, "C8": later, "C9": cash, "C10": yrs, "C11": r,
                                   "C12": "Yes" if reinvest else "No"})
    return {"slug": "rrsp-vs-tfsa-calculator", "setup": setup,
            "scenario": f"4,900 after-tax cash a year for 20 years at 5%; 30% rate now, 20% in retirement; refund "
                        f"{'recycled into the RRSP (7,000 gross contribution)' if reinvest else 'spent'}.",
            "checks": [chk("RRSP contribution per year", "Calculator!F7", rc), chk("RRSP after tax", "Calculator!F13", ra),
                       chk("TFSA after tax", "Calculator!F14", ta), chk("Difference", "Calculator!F15", ra - ta),
                       chk("Winner", "Calculator!F16", "RRSP" if ra > ta else "TFSA", kind="text"),
                       chk("Breakeven retirement rate", "Calculator!F17", 1 - ta / rg, tol=1e-6, kind="pct")]}


def lease_buy():
    price, tax, hor, dep = 30000.0, 0.10, 36, 0.15
    resale = price * (1 - dep) ** 3
    lease_ret = 2000 + 500 + 400 * 1.1 * 36 + 300
    lease_bo = 2000 + 500 + 400 * 1.1 * 36 + 18000 * 1.1 - resale
    loan = price * 1.1 - 3000
    p = pmt(0.005, 60, loan)
    bal = pv_annuity(0.005, 24, p)
    fin = 3000 + p * 36 + bal - resale

    def setup(wb):
        put_all(wb["Calculator"], {"C7": price, "C8": tax, "C9": hor, "C10": dep, "C13": 36, "C14": 400, "C15": 2000,
                                   "C16": 500, "C17": 300, "C18": 0, "C19": 18000, "C20": "Yes", "C23": 3000,
                                   "C24": 0.06, "C25": 60, "C26": 0})
    best = min([("Lease & return", lease_ret), ("Lease & buy out", lease_bo), ("Finance & own", fin)], key=lambda t: t[1])
    return {"slug": "car-lease-vs-buy-calculator", "setup": setup,
            "scenario": "30,000 car, 10% tax, 36-month horizon, 15%/yr depreciation. Lease 400/mo, 2,000 down, 500 fees, "
                        "300 disposition, 18,000 residual. Finance 3,000 down at 6% over 60 months.",
            "checks": [chk("Lease & return, net cost", "Calculator!F13", lease_ret),
                       chk("Lease & buy out, net cost", "Calculator!G13", lease_bo),
                       chk("Finance & own, net cost", "Calculator!H13", fin),
                       chk("Cheapest", "Calculator!F17", best[0], kind="text")]}


def consolidation():
    debts = [(5000, 0.18, 200), (3000, 0.24, 150)]
    n = [nper(a / 12, p, b) for b, a, p in debts]
    intr = sum(p * k - b for (b, a, p), k in zip(debts, n))
    amt = 8000 / 0.98
    lp = pmt(0.10 / 12, 36, amt)
    li = lp * 36 - amt

    def setup(wb):
        ws = wb["Calculator"]
        clear(ws, range(8, 16), "BCDE")
        for i, (b, a, p) in enumerate(debts):
            put_all(ws, {f"B{8 + i}": f"Debt {i + 1}", f"C{8 + i}": b, f"D{8 + i}": a, f"E{8 + i}": p})
        put_all(ws, {"J5": D(2027, 1, 1), "J7": 0.10, "J8": 36, "J9": 0.02, "J10": "Yes"})
    return {"slug": "debt-consolidation-calculator", "setup": setup,
            "scenario": "5,000 at 18% paying 200 and 3,000 at 24% paying 150, vs a 10% 36-month loan with a 2% fee rolled in.",
            "checks": [chk("Months left, debt 1", "Calculator!F8", n[0], tol=0.01, kind="number"),
                       chk("Interest to go, today", "Calculator!H16", intr),
                       chk("Loan amount (fee rolled in)", "Calculator!J12", amt),
                       chk("New monthly payment", "Calculator!J14", lp),
                       chk("Interest + fees difference", "Calculator!E24", li + amt * 0.02 - intr)]}


def afford_ca_case():
    inc, ptax, heat, debt, down, rate, am = 100000.0, 300.0, 100.0, 400.0, 50000.0, 0.05, 25
    qr = max(0.0525, rate + 0.02)
    gds = inc / 12 * 0.39 - ptax - heat
    tds = inc / 12 * 0.44 - ptax - heat - debt
    mp = min(gds, tds)
    i = (1 + qr / 2) ** (1 / 6) - 1
    maxloan = pv_annuity(i, am * 12, mp)
    bands = [(0.65, 0.006), (0.75, 0.017), (0.80, 0.024), (0.85, 0.028), (0.90, 0.031), (0.95, 0.04)]
    best = 0
    for k in range(600):
        p = 50000 + 5000 * k
        mind = p * 0.2 if p >= 1500000 else min(p, 500000) * 0.05 + max(0, p - 500000) * 0.10
        d = min(down, p)
        ltv = (p - d) / p
        prem = 0 if ltv <= 0.8 else (0 if ltv > 0.95 else next(v for u, v in bands if u >= ltv - 1e-12))
        loan = (p - d) * (1 + prem)
        if d >= mind and loan <= maxloan and (ltv <= 0.8 or (p < 1500000 and ltv <= 0.95)):
            best = p
    ltv = (best - down) / best
    prem = 0 if ltv <= 0.8 else next(v for u, v in bands if u >= ltv - 1e-12)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": inc, "C8": ptax, "C9": heat, "C10": 0, "C11": debt, "C12": down, "C13": rate,
                                   "C14": am})
    return {"slug": "mortgage-affordability-calculator-canada", "setup": setup,
            "scenario": "Income 100,000; tax 300 + heat 100 a month; debts 400; 50,000 down; 5% rate -> 7% qualifying rate.",
            "checks": [chk("Qualifying rate", "Calculator!F7", qr, tol=1e-9, kind="pct"),
                       chk("Max mortgage payment", "Calculator!F10", mp),
                       chk("Max mortgage at qualifying rate", "Calculator!F12", maxloan, tol=0.05),
                       chk("Maximum home price (5,000 steps)", "Calculator!F13", best),
                       chk("CMHC premium", "Calculator!F16", (best - down) * prem)]}


def afford_us_case():
    inc, debt, down, rate, ptax, ins, pmi = 90000.0, 500.0, 30000.0, 0.06, 0.012, 1200.0, 0.005
    mx = min(inc / 12 * 0.28, inc / 12 * 0.36 - debt)
    k = pmt(rate / 12, 360, 1)
    t, c = ptax / 12, ins / 12
    p1 = (mx - c + k * down) / (k + t)
    p2 = (mx - c + (k + pmi / 12) * down) / (k + pmi / 12 + t)
    price = p1 if down >= 0.2 * p1 else max(p2, min(p1, down / 0.2))
    loan = price - down
    piti = loan * k + price * t + c + (loan * pmi / 12 if loan / price > 0.8 else 0)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": inc, "C8": debt, "C9": down, "C10": rate, "C11": 30, "C12": ptax, "C13": ins,
                                   "C14": 0, "C15": pmi, "C16": 0.28, "C17": 0.36})
    return {"slug": "home-affordability-calculator-us", "setup": setup,
            "scenario": "Income 90,000, debts 500/mo, 30,000 down, 6% 30-year, 1.2% tax, 1,200 insurance, PMI 0.5%, 28/36 DTI.",
            "checks": [chk("Max housing payment", "Calculator!F9", mx), chk("Maximum home price", "Calculator!F13", price),
                       chk("Total payment at that price", "Calculator!F19", piti)]}


def retirement_us():
    bal = fv(0.05, 5, 100000 * (0.10 + 0.5 * 0.06), 100000)
    real = 1.04 / 1.02 - 1
    br = bal / 1.02 ** 5
    inc = br / pv_annuity(real, 30, 1, due=True)
    after = inc * (1 - 0.10)
    total = after + 20000

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 40, "C8": 45, "C9": 75, "C10": 100000, "C11": 0, "C12": 0.05, "C13": 0.04,
                                   "C14": 0.02, "C15": 50000, "C16": 20000, "C17": 67, "C18": 0, "C19": 65, "C20": 0.10})
        a = wb["Accounts"]
        clear(a, range(7, 13), "BCDEFG")
        put_all(a, {"B7": "401(k)", "C7": "Pre-tax", "D7": 100000, "E7": 0.10, "F7": 0.5, "G7": 0.06})
    return {"slug": "retirement-savings-projection-us", "setup": setup,
            "scenario": "Age 40 to 45, salary 100,000 flat, 401(k) 100,000 + 10% with 50% match up to 6%, 5% return; "
                        "4% in retirement, 2% inflation, to age 75; Social Security 20,000; 10% tax.",
            "checks": [chk("401(k) at retirement", "Accounts!H7", bal),
                       chk("Income savings support (today's $)", "Calculator!F11", inc),
                       chk("Total retirement income", "Calculator!F14", total),
                       chk("Income gap", "Calculator!F16", 50000 - total)]}


def realtor():
    def setup(wb):
        put_all(wb["Plan"], {"C7": 0.70, "C8": 10000, "C9": 395, "C10": 150, "C11": 0, "C13": 0.30, "C14": 2027})
        d = wb["Deals"]
        clear(d, range(7, 157), ["B", "C", "D", "E", "F", "H", "J"])
        put_all(d, {"B7": D(2027, 1, 10), "E7": 500000, "F7": 0.025, "B8": D(2027, 2, 20), "E8": 1000000, "F8": 0.03})
    net1 = 12500 - 3750 - 395
    net2 = 30000 - (10000 - 3750) - 395
    return {"slug": "realtor-commission-income-planner", "setup": setup,
            "scenario": "70/30 split, 10,000 cap, 395 per deal, 150/month desk fee. Deals: 500,000 at 2.5% and 1,000,000 at 3%.",
            "checks": [chk("Deal 1 brokerage paid", "Deals!N7", 3750.0),
                       chk("Deal 2 brokerage paid (capped)", "Deals!N8", 6250.0),
                       chk("Deal 2 net", "Deals!P8", net2),
                       chk("Cap remaining", "Summary!C13", 0.0),
                       chk("Net commission income (after desk fees)", "Summary!C16", net1 + net2 - 1800),
                       chk("Tax set-aside", "Summary!C17", (net1 + net2 - 1800) * 0.3)]}


def resp():
    contrib = {2: 5000, 3: 2500, 10: 7500}
    room, paid, bal, rows = 0, 0.0, 0.0, []
    for y in range(18):
        c = contrib.get(y, 0)
        room += 500
        g = max(0, min(c * 0.2, 1000, room, 7200 - paid))
        room -= g
        paid += g
        bal = (bal + c + g) * 1.05
        rows.append(g)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 2020, "C8": 0.2, "C9": 500, "C10": 1000, "C11": 7200, "C12": 50000, "C13": 0.05})
        p = wb["Plan"]
        for y in range(18):
            p[f"D{7 + y}"] = contrib.get(y, 0)
    return {"slug": "resp-cesg-planner", "setup": setup,
            "scenario": "Born 2020. Contributions: 5,000 at age 2, 2,500 at age 3, 7,500 at age 10; 5% return.",
            "checks": [chk("CESG at age 2 (catch-up, capped at 1,000)", "Plan!F9", rows[2]),
                       chk("CESG at age 10", "Plan!F17", rows[10]),
                       chk("Total CESG", "Calculator!F8", paid), chk("Balance at 18", "Calculator!F10", bal)]}


def fhsa_case():
    contrib = [8000, 3000, 10000, 0]
    cf, cum, bal, room_rows = 0.0, 0.0, 0.0, []
    for y, c in enumerate(contrib):
        avail = max(0, min(8000 + cf, 40000 - cum))
        room_rows.append(avail)
        cf = min(8000, max(0, avail - c))
        cum += c
        if y <= 3:
            bal = (bal + c) * 1.04

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 2025, "C8": 2027, "C9": 8000, "C10": 40000, "C11": 8000, "C12": 0.3,
                                   "C13": 0.04, "C14": 2028, "C15": 500000, "C16": 0.1, "C17": 10000, "C18": 20000})
        f = wb["FHSA Room"]
        clear_all(f, range(7, 22), ["E", "G"])
        for i, c in enumerate(contrib):
            f[f"E{7 + i}"] = c
            f[f"G{7 + i}"] = c
    return {"slug": "fhsa-home-savings-tracker", "setup": setup,
            "scenario": "Opened 2025: contribute 8,000, 3,000, then 10,000 in 2027 (8,000 + 5,000 carried); 30% rate, 4%.",
            "checks": [chk("Room in 2027", "Calculator!F7", room_rows[2]),
                       chk("Room left in 2027", "Calculator!F8", room_rows[2] - 10000),
                       chk("Lifetime room left", "Calculator!F9", 40000 - 21000),
                       chk("Tax saved", "Calculator!F11", 21000 * 0.3), chk("FHSA at purchase (2028)", "Calculator!F12", bal),
                       chk("Still to save", "Calculator!F15", max(0, 60000 - (bal + 20000)))]}


def coast():
    fire = 40000 / 0.04
    coast_now = fire / 1.05 ** 30
    port, age = 50000.0, None
    for k in range(31):
        if port >= fire / 1.05 ** (30 - k):
            age = 30 + k
            break
        port = port * 1.05 + 20000

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 30, "C8": 60, "C9": 40000, "C10": 0.04, "C11": 50000, "C12": 20000, "C13": 0.05})
    return {"slug": "coast-fire-calculator", "setup": setup,
            "scenario": "Age 30, retire at 60 on 40,000 (4% rule), 50,000 invested, 20,000 a year, 5% real.",
            "checks": [chk("FIRE number", "Calculator!F7", fire), chk("Coast FIRE number today", "Calculator!F8", coast_now),
                       chk("Coast FIRE age", "Calculator!F11", age, kind="number", tol=0)]}


def rebal(mode):
    cur, tgt, cash = [6000, 3000, 1000], [0.5, 0.3, 0.2], 1000
    T = sum(cur) + cash
    full = [T * t - c for c, t in zip(cur, tgt)]
    sh = [max(0, x) for x in full]
    s = sum(sh)
    newc = [cash * x / s for x in sh] if s >= cash else [x + (cash - s) * t for x, t in zip(sh, tgt)]
    exp = full if mode == "Full rebalance" else newc

    def setup(wb):
        ws = wb["Calculator"]
        clear(ws, range(12, 24), ["B", "C", "D", "E", "L"])
        put_all(ws, {"C7": cash, "C8": mode, "C9": 0.05})
        for i, (c, t) in enumerate(zip(cur, tgt)):
            put_all(ws, {f"B{12 + i}": f"Fund {i + 1}", f"D{12 + i}": c, f"E{12 + i}": t})
    return {"slug": "portfolio-rebalancing-calculator", "setup": setup,
            "scenario": f"Holdings 6,000 / 3,000 / 1,000 with targets 50/30/20 and 1,000 new cash; {mode}.",
            "checks": [chk(f"Trade, fund {i + 1}", f"Calculator!K{12 + i}", v) for i, v in enumerate(exp)]}


def mortgage_us():
    val, loan, r, extra = 250000.0, 225000.0, 0.06 / 12, 200.0
    p = pmt(r, 360, loan)

    def sim(x):
        bal, months, intr, pmi_m = loan, 0, 0.0, 0
        while bal > 0 and months < 360:
            months += 1
            i = cents(bal * r)
            pr = min(p - i, bal)
            ex = min(x, bal - pr)
            if bal > 0.8 * val:
                pmi_m += 1
            bal = cents(bal - pr - ex)
            intr += i
        return months, intr, pmi_m
    m0, i0, pm0 = sim(0)
    m1, i1, pm1 = sim(extra)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": val, "C8": loan, "C9": 0.06, "C10": 30, "C11": D(2027, 1, 1), "C12": 0.005,
                                   "C13": 0.8, "C14": 0, "C15": extra, "C16": 0, "C17": 1})
    return {"slug": "mortgage-payoff-extra-payments-us", "setup": setup,
            "scenario": "225,000 on a 250,000 home at 6% for 30 years; 200 extra a month; PMI 0.5% until 80% LTV.",
            "checks": [chk("Months with extra", "Calculator!F10", m1, kind="number", tol=0),
                       chk("Interest regular", "Calculator!F13", i0, tol=1.0),
                       chk("Interest with extra", "Calculator!F14", i1, tol=1.0),
                       chk("PMI months regular", "Calculator!F16", pm0, kind="number", tol=0),
                       chk("PMI months with extra", "Calculator!F17", pm1, kind="number", tol=0)]}


def rrsp_ded():
    t0, t1 = ca_tax(80000, "Ontario"), ca_tax(72000, "Ontario")

    def setup(wb):
        put_all(wb["Calculator"], {"C7": "Ontario", "C8": 80000, "C9": 15000, "C10": 20000, "C11": 0, "C12": 5000,
                                   "C13": 3000, "C14": None})
    return {"slug": "rrsp-contribution-deduction-tracker", "setup": setup,
            "scenario": "Income 80,000 in Ontario, 15,000 withheld, limit 20,000; contributions 5,000 + 3,000 (first 60 days).",
            "checks": [chk("Deduction claimed", "Calculator!F9", 8000.0), chk("Tax saved", "Calculator!F13", t0 - t1),
                       chk("Overall refund", "Calculator!F15", 15000 - t1)]}


def student_loan():
    bal, r = 30000.0, 0.06
    std = pmt(r / 12, 120, bal)
    ext = pmt(r / 12, 300, bal)
    raw = (40000 - 15000 * 1.5) * 0.10 / 12
    b, paid, months = bal, 0.0, 0
    for m in range(240):
        if b <= 0:
            break
        i = cents(b * r / 12)
        p = min(b + i, min(raw, std))
        b = b + i - p
        paid += p
        months += 1 if p > 0 else 0
    nx = nper(r / 12, std + 100, bal)

    def setup(wb):
        ws = wb["Calculator"]
        clear(ws, range(8, 16), "BCD")
        put_all(ws, {"B8": "Loan", "C8": bal, "D8": r, "C19": 10, "C20": 25, "C21": 100, "C22": 40000, "C23": 0,
                     "C24": 15000, "C25": 1.5, "C26": 0.10, "C27": "Yes", "C28": 20, "C29": 0})
    return {"slug": "student-loan-payoff-planner", "setup": setup,
            "scenario": "30,000 at 6%: standard 10 years, extended 25, income-driven at 10% of (40,000 - 150% x 15,000), "
                        "forgiveness after 20 years; extra 100/month on standard.",
            "checks": [chk("Standard payment", "Calculator!F7", std), chk("Extended payment", "Calculator!G7", ext),
                       chk("Income-driven payment", "Calculator!H7", raw),
                       chk("Income-driven total paid", "Calculator!H9", paid, tol=0.05),
                       chk("Forgiven", "Calculator!H11", b, tol=0.05),
                       chk("Months with extra", "Calculator!I8", nx, tol=0.01, kind="number")]}


def commission():
    tiers = [(0, 0.04), (25000, 0.07), (50000, 0.10), (100000, 0.12)]
    sales = [10000] * 11 + [60000]

    def tiered(s):
        return py_bracket(s, tiers)
    draw, rate = 3000, 0.08
    owed, pays = 0.0, []
    for s in sales:
        avail = s * rate - owed
        pays.append(max(draw, avail))
        owed = max(0, draw - avail)

    def setup(wb):
        ws = wb["Calculator"]
        put_all(ws, {"C7": 0.05, "C8": draw, "C9": rate, "C10": "Yes"})
        for i, s in enumerate(sales):
            ws[f"F{7 + i}"] = s
    return {"slug": "commission-calculator", "setup": setup,
            "scenario": "Sales 10,000 a month for 11 months then 60,000; tiers 4/7/10/12%; recoverable 3,000 draw at 8%.",
            "checks": [chk("Tiered, year", "Calculator!G19", sum(tiered(s) for s in sales)),
                       chk("Flat 5%, year", "Calculator!H19", sum(sales) * 0.05),
                       chk("Paid under draw, year", "Calculator!J19", sum(pays)),
                       chk("Owed back at year end", "Calculator!G22", owed)]}


def ei_budget():
    wk = min(1000 * 0.55, 695)

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 1000, "C8": 0.55, "C9": 695, "C10": 20, "C11": 1, "C12": 0.1, "C13": 0, "C14": 0})
    return {"slug": "ei-benefits-budget", "setup": setup,
            "scenario": "Average weekly insurable earnings 1,000 at 55% (max 695), 20 weeks, 10% tax.",
            "checks": [chk("Weekly benefit", "Calculator!C17", wk), chk("Benefit per month after tax", "Calculator!C19",
                                                                         wk * 0.9 * 52 / 12),
                       chk("Total benefits", "Calculator!C20", wk * 0.9 * 20)]}


def qpip_case():
    w = 52000 / 52

    def setup(wb):
        put_all(wb["Calculator"], {"C7": 52000, "C8": 103000, "C9": "Yes", "C10": "Yes", "C11": 0})
    return {"slug": "quebec-paycheque-qpip", "setup": setup,
            "scenario": "Insured earnings 52,000 (1,000 a week); birth parent and paternity weeks taken.",
            "checks": [chk("Basic plan total", "Calculator!H18", (18 + 5 + 7) * w * 0.7 + 25 * w * 0.55),
                       chk("Special plan total", "Calculator!I18", (15 + 3 + 25) * w * 0.75)]}


# ================================================================ budget methods
def paycheck_plan():
    def setup(wb):
        s = wb["Setup"]
        s["C7"] = D(2027, 1, 1)
        clear(s, range(13, 19), "BCD")
        s["B13"], s["C13"] = "Pay", 2500
        b = wb["Bills"]
        clear(b, range(7, 47), "BCDEF")
        for i, (n, a, d) in enumerate([("Rent", 1500, 1), ("Phone", 80, 15), ("Insurance", 120, 30)]):
            put_all(b, {f"B{7 + i}": n, f"C{7 + i}": a, f"D{7 + i}": d})
    return {"slug": "biweekly-paycheck-budget", "setup": setup,
            "scenario": "Paid 2,500 every two weeks from 1 Jan 2027. Rent 1,500 due 1st, phone 80 due 15th, insurance 120 "
                        "due 30th (28 Feb in February).",
            "checks": [chk("Paycheck 1 (Jan 1): rent", "Paycheck Plan!F7", 1500.0),
                       chk("Paycheck 2 (Jan 15): phone", "Paycheck Plan!F8", 80.0),
                       chk("Paycheck 3 (Jan 29): insurance Jan 30 + rent Feb 1", "Paycheck Plan!F9", 1620.0),
                       chk("Paycheck 5 (Feb 26): insurance Feb 28 + rent Mar 1", "Paycheck Plan!F11", 1620.0),
                       chk("Left after bills, paycheck 3", "Paycheck Plan!G9", 880.0),
                       chk("Insurance is paid from the Jan 29 paycheck", "Bills!H9", D(2027, 1, 29), kind="date")]}


def couples():
    def setup(wb):
        s = wb["Setup"]
        s["C7"] = D(2027, 1, 1)
        t = wb["Transactions"]
        clear(t, range(7, 507), ["B", "C", "D", "E", "F", "G", "H", "I", "J"])
        rows = [(D(2027, 1, 3), "Rent", "Expense", 2000, "Alex", "Default"),
                (D(2027, 1, 9), "Groceries", "Expense", 200, "Sam", "50/50"),
                (D(2027, 1, 20), "Dining Out", "Expense", 60, "Sam", "A only"),
                (D(2027, 2, 2), "Groceries", "Expense", 100, "Sam", "Default")]
        for i, (d, c, ty, a, who, sp) in enumerate(rows):
            put_all(t, {f"B{7 + i}": d, f"D{7 + i}": c, f"F{7 + i}": ty, f"G{7 + i}": a, f"I{7 + i}": who, f"J{7 + i}": sp})
        put_all(wb["Split"], {"C7": "Alex", "C8": "Sam", "C9": 6000, "C10": 4000, "C11": "By income",
                              "C13": D(2027, 1, 1)})
    a_share = 2000 * 0.6 + 100 + 60
    return {"slug": "couples-budget", "setup": setup,
            "scenario": "Alex earns 6,000, Sam 4,000 (split by income = 60/40). January: Alex pays rent 2,000; Sam pays "
                        "groceries 200 (50/50) and dining 60 (Alex only).",
            "checks": [chk("Alex's share in January", "Split!F10", a_share),
                       chk("Balance (Alex paid - Alex's share)", "Split!F12", 2000 - a_share),
                       chk("Settle-up", "Split!F14", "Sam owes Alex", kind="text"),
                       chk("February: Alex's share of 100 groceries", "Split!F21", 60.0)]}


def irregular():
    inc = [2500, 4000, 3000, 3500]

    def setup(wb):
        ws = wb["Income Plan"]
        put_all(ws, {"C7": "Lowest month", "C8": 3000, "C9": 3, "C10": 1000})
        clear(ws, range(7, 31), ["E", "F"])
        for i, v in enumerate(inc):
            put_all(ws, {f"E{7 + i}": D(2026, i + 1, 1), f"F{7 + i}": v})
    buf = 1000
    for v in inc:
        buf += v - 2500
    return {"slug": "irregular-income-budget", "setup": setup,
            "scenario": "Monthly budget 3,000; income 2,500, 4,000, 3,000, 3,500; baseline = lowest month; buffer starts at 1,000.",
            "checks": [chk("Baseline (lowest month)", "Income Plan!C15", 2500.0),
                       chk("Pay yourself each month", "Income Plan!C17", 2500.0),
                       chk("Buffer target (3 x 3,000)", "Income Plan!C18", 9000.0),
                       chk("Buffer now", "Income Plan!C19", float(buf)),
                       chk("Months of pay in the buffer", "Income Plan!C20", buf / 2500, tol=1e-6, kind="number"),
                       chk("Budget gap", "Income Plan!C21", 500.0)]}


def single_income():
    def setup(wb):
        s = wb["Setup"]
        clear(s, range(23, 53), "BCDE")
        for i, (n, a) in enumerate([("Rent", 1500), ("Groceries", 600), ("Fun", 300), ("Savings", 500)]):
            put_all(s, {f"B{23 + i}": n, f"C{23 + i}": "Fixed", f"D{23 + i}": a})
        p = wb["Priorities"]
        clear_all(p, range(10, 40), ["D"])
        for i in range(4):
            p[f"D{10 + i}"] = i + 1
        p["I6"] = 2500
        put_all(wb["Safety Net"], {"C7": 3, "C9": 6300, "C10": 6, "C11": 300})
    return {"slug": "single-income-family-budget", "setup": setup,
            "scenario": "Income 2,500 assigned in order to rent 1,500, groceries 600, fun 300, savings 500. Essentials = "
                        "priorities 1-2 (2,100/month); emergency fund 6,300, target 6 months, adding 300/month.",
            "checks": [chk("Savings funded (what's left)", "Priorities!E13", 100.0),
                       chk("Savings status", "Priorities!G13", "Partly funded", kind="text"),
                       chk("Shortfall", "Priorities!I13", 400.0),
                       chk("Essential costs per month", "Safety Net!C8", 2100.0),
                       chk("Months covered", "Safety Net!C13", 3.0, tol=1e-6, kind="number"),
                       chk("Months to target", "Safety Net!C16", 21, kind="number", tol=0)]}


def cross_border():
    def setup(wb):
        wb["Setup"]["C7"] = D(2027, 1, 1)
        r = wb["Rates"]
        clear(r, range(12, 72), "BC")
        put_all(r, {"C7": "CAD", "C8": "USD", "B12": D(2027, 1, 1), "C12": 1.40, "B13": D(2027, 2, 1), "C13": 1.35})
        t = wb["Transactions"]
        clear(t, range(7, 507), ["B", "C", "D", "E", "F", "G", "H", "I"])
        rows = [(D(2027, 1, 2), None, "Income", 3000, "CAD"), (D(2027, 1, 3), "Rent / Mortgage", "Expense", 1000, "CAD"),
                (D(2027, 1, 10), "Groceries", "Expense", 100, "USD"), (D(2027, 2, 5), "Groceries", "Expense", 100, "USD")]
        for i, (d, c, ty, a, cur) in enumerate(rows):
            put_all(t, {f"B{7 + i}": d, f"D{7 + i}": c, f"F{7 + i}": ty, f"G{7 + i}": a, f"I{7 + i}": cur})
    return {"slug": "cross-border-cad-usd-budget", "setup": setup,
            "scenario": "Home CAD. Rates: 1 USD = 1.40 CAD from 1 Jan, 1.35 from 1 Feb. Rent 1,000 CAD; groceries 100 USD "
                        "in January and in February.",
            "checks": [chk("January groceries in CAD", "Transactions!K9", 140.0),
                       chk("February groceries in CAD", "Transactions!K10", 135.0),
                       chk("Spent in January (CAD)", "Dashboard!F7", 1140.0),
                       chk("USD spending converted", "Rates!G8", 275.0)]}


def leave_ca():
    start = dt.date(2027, 3, 1)
    wk = min(52000, 65700) / 52 * 0.55
    phases = []
    s = start
    for weeks, w in ((1, 0.0), (15, wk), (35, wk)):
        e = s + dt.timedelta(days=weeks * 7 - 1)
        phases.append((s, e, w))
        s = e + dt.timedelta(days=1)
    end = phases[-1][1]
    cum, low, rows = 0.0, 0.0, []
    m = dt.date(2027, 3, 1)
    for _ in range(18):
        nm = dt.date(m.year + (m.month // 12), m.month % 12 + 1, 1)
        me = nm - dt.timedelta(days=1)
        gross = sum(max(0, (min(e, me) - max(s_, m)).days + 1) / 7 * w for s_, e, w in phases)
        back = max(0, (me - max(end, m - dt.timedelta(days=1))).days) / me.day * 3500
        net = gross * 0.9 + 2000 + back - 4000
        cum += net
        low = min(low, cum)
        rows.append((gross, net))
        m = nm

    def setup(wb):
        put_all(wb["Leave Plan"], {"C7": D(2027, 3, 1), "C8": 52000, "C9": "Standard", "C10": "Yes", "C11": 65700,
                                   "C12": 0.55, "C13": 35, "C16": 0.55, "C17": 15, "C18": 1, "C19": 0, "C20": 0,
                                   "C21": 0.10, "C22": 2000, "C23": 0, "C24": 4000, "C25": 3500})
    return {"slug": "parental-leave-budget-canada", "setup": setup,
            "scenario": "Leave from 1 Mar 2027 on 52,000 salary: 1 waiting week, 15 maternity + 35 standard parental weeks at "
                        "55%; partner 2,000/month; spending 4,000; 3,500/month once back at work; 10% tax on benefits.",
            "checks": [chk("Weekly benefit", "Leave Plan!I9", wk),
                       chk("March leave income (24 days of maternity)", "Leave Plan!F22", rows[0][0]),
                       chk("July surplus / shortfall", "Leave Plan!L26", rows[4][1]),
                       chk("Savings needed before leave", "Leave Plan!F18", max(0, -low))]}


def goals_not_started():
    def setup(wb):
        g = wb["Goals"]
        put_all(g, {"B7": "Future goal", "C7": 1000, "D7": 100, "E7": D(2100, 12, 31), "H7": D(2099, 1, 1)})
    return {"slug": "all-in-one-finance-planner", "setup": setup,
            "scenario": "A goal that starts in 2099 reads 'Not started' instead of 'Behind'.",
            "checks": [chk("Status of a future-dated goal", "Goals!G7", "Not started", kind="text")]}


def all_builder_cases():
    return [paycheck_us(), paycheck_ny(), paycheque_on(), paycheque_qc(), se_on(), se_tx(), overtime_us(), bonus_us(),
            reverse_ca(), marginal_ca(), refund_ca(), capgains_ca(), rrsp_tfsa(True), rrsp_tfsa(False), lease_buy(),
            consolidation(), afford_ca_case(), afford_us_case(), retirement_us(), realtor(), resp(), fhsa_case(), coast(),
            rebal("Full rebalance"), rebal("New cash only"), mortgage_us(), rrsp_ded(), student_loan(), commission(),
            ei_budget(), qpip_case(), paycheck_plan(), couples(), irregular(), single_income(), cross_border(), leave_ca(),
            goals_not_started()]


# ================================================================ wave 2: more purpose-built templates
def roadmap_case():
    def setup(wb):
        ws = wb["Roadmap"]
        ws["D6"] = D(2020, 1, 1)
        ws["G12"] = "Done"
    n = 16 + 4  # core tasks + newlywed tasks
    return {"slug": "newlywed-money-roadmap", "setup": setup,
            "scenario": "Start date moved back to 1 Jan 2020 so every task is past due; the first task is marked Done.",
            "checks": [chk("Tasks", "Roadmap!H7", n, kind="number", tol=0), chk("Done", "Roadmap!H8", 1, kind="number", tol=0),
                       chk("Overdue", "Roadmap!H9", n - 1, kind="number", tol=0),
                       chk("First target date = start date", "Roadmap!F12", D(2020, 1, 1), kind="date"),
                       chk("First task status flag cleared once done", "Roadmap!H12", "", kind="text")]}


def ladder_case():
    def setup(wb):
        ws = wb["Ladder"]
        clear(ws, range(10, 30), ["B", "C", "D", "E", "F", "G"])
        put_all(ws, {"C7": 10000, "B10": "Bank A", "C10": "2-year GIC", "D10": 10000, "E10": 0.04, "F10": D(2027, 1, 15),
                     "G10": 24})
        clear(ws, range(32, 38), ["B"])
        ws["B32"] = "Bank A"
    v = 10000 * 1.04 ** 2
    return {"slug": "gic-ladder", "setup": setup,
            "scenario": "One 2-year GIC of 10,000 at 4% bought 15 Jan 2027; coverage limit set to 10,000.",
            "checks": [chk("Maturity date", "Ladder!H10", D(2029, 1, 15), kind="date"),
                       chk("Value at maturity", "Ladder!I10", v),
                       chk("Coverage check", "Ladder!F32", f"Over by {round(v - 10000)}", kind="text")]}


def fee_case():
    def setup(wb):
        put_all(wb["Calculator"], {"C7": 10000, "C8": 0, "C9": 0.06, "C10": 0.01, "C11": 0.0, "C12": 10})
    a, b = 10000 * (1 + 0.05 / 12) ** 120, 10000 * (1 + 0.06 / 12) ** 120
    return {"slug": "fund-fee-impact", "setup": setup,
            "scenario": "10,000 for 10 years at 6% before fees: 1% fee vs no fee, compounded monthly.",
            "checks": [chk("Higher-fee balance", "Calculator!F7", a), chk("Lower-fee balance", "Calculator!F8", b),
                       chk("Cost of the fee", "Calculator!F9", b - a)]}


def rental_case():
    def setup(wb):
        put_all(wb["Calculator"], {"C7": 200000, "C8": 0, "C9": 0, "C10": 0.25, "C11": 0.06, "C12": 25, "C13": 2000,
                                   "C14": 0, "C15": 0.05, "C16": 2400, "C17": 1200, "C18": 0.05, "C19": 0.05, "C20": 0,
                                   "C21": 0})
    gpi = 24000.0
    opex = 2400 + 1200 + 2000 * 12 * 0.10
    noi = gpi * 0.95 - opex
    ds = pmt(0.005, 300, 150000) * 12
    return {"slug": "rental-deal-analyzer", "setup": setup,
            "scenario": "200,000 rental, 25% down at 6% over 25 years; rent 2,000, 5% vacancy, tax 2,400, insurance 1,200, "
                        "maintenance and capital reserve 5% each.",
            "checks": [chk("NOI", "Calculator!F12", noi), chk("Cap rate", "Calculator!F13", noi / 200000, tol=1e-6, kind="pct"),
                       chk("Cash flow per year", "Calculator!F15", noi - ds),
                       chk("Cash-on-cash", "Calculator!F17", (noi - ds) / 50000, tol=1e-6, kind="pct"),
                       chk("Break-even occupancy", "Calculator!F18", (opex + ds) / gpi, tol=1e-6, kind="pct")]}


def closing_case():
    def setup(wb):
        ws = wb["Calculator"]
        put_all(ws, {"C7": "Ontario", "C8": 500000, "C9": 50000, "C10": "Yes", "C11": 0, "C12": 0})
        for r in range(15, 23):
            ws[f"C{r}"] = 0
    ltt = 55000 * 0.005 + 195000 * 0.01 + 150000 * 0.015 + 100000 * 0.02
    return {"slug": "closing-costs-ontario", "setup": setup,
            "scenario": "Ontario, 500,000 price, 50,000 down, first-time buyer, no other costs.",
            "checks": [chk("Ontario land transfer tax", "Calculator!F7", ltt),
                       chk("First-time buyer rebate (max 4,000)", "Calculator!F8", 4000.0),
                       chk("Cash needed to close", "Calculator!F13", 50000 + ltt - 4000)]}


def paylog_case():
    def setup(wb):
        ws = wb["Pay Log"]
        clear(ws, range(10, 310), ["B", "C", "D", "E", "F", "G", "I"])
        put_all(ws, {"C6": 1.5, "C7": 1, "B10": D(2027, 1, 8), "D10": 80, "E10": 40, "F10": 5, "G10": 100, "I10": 3500})
    exp = 80 * 40 + 5 * 40 * 1.5 + 100
    return {"slug": "nurse-pay-log", "setup": setup,
            "scenario": "80 hours at 40 plus 5 overtime hours at 1.5x and a 100 premium; the stub shows 3,500.",
            "checks": [chk("Expected gross", "Pay Log!H10", exp), chk("Difference", "Pay Log!J10", 3500 - exp),
                       chk("Check", "Pay Log!K10", "Short", kind="text"),
                       chk("Short-paid periods", "Pay Log!J7", 1, kind="number", tol=0)]}


def split_case():
    def setup(wb):
        p = wb["People"]
        put_all(p, {"B7": "Jordan", "B8": "Priya", "B9": "Sam", "B10": "Lee", "C7": 2, "C8": 1, "C9": 1, "C10": 0,
                    "D5": None})
        x = wb["Shared Costs"]
        clear(x, range(9, 409), ["B", "C", "D", "E", "F", "G", "H", "I", "J"])
        put_all(x, {"B9": D(2027, 1, 1), "C9": "Rent", "D9": 1000, "E9": "Jordan", "F9": "By weight", "G9": "Y", "H9": "Y",
                    "I9": "Y", "J9": "Y", "B10": D(2027, 1, 5), "C10": "Groceries", "D10": 100, "E10": "Priya",
                    "F10": "Equal", "G10": "Y", "H10": "Y"})
    return {"slug": "roommate-expense-splitter", "setup": setup,
            "scenario": "Rent 1,000 paid by Jordan, split by weights 2/1/1/0; groceries 100 paid by Priya, split equally "
                        "between Jordan and Priya.",
            "checks": [chk("Jordan's balance", "People!G7", 1000 - 500 - 50), chk("Priya's balance", "People!G8", 100 - 250 - 50),
                       chk("Sam's balance", "People!G9", -250.0), chk("Lee's balance", "People!G10", 0.0)]}


def quarterly_case():
    def setup(wb):
        i, e, m = wb["Income"], wb["Expenses"], wb["Mileage"]
        clear(i, range(7, 407), cols("B", "J"))
        clear(e, range(7, 407), cols("B", "J"))
        clear(m, range(7, 407), cols("B", "H"))
        put_all(i, {"B7": D(2027, 1, 15), "C7": "Client", "F7": 20000, "G7": 0})
        put_all(wb["P&L"], {"C6": 2027})
        put_all(wb["Quarterly Tax"], {"C7": 0.15, "C13": "Yes"})
    se = 20000 * 0.9235 * 0.153
    return {"slug": "freelancer-tax-set-aside-us", "setup": setup,
            "scenario": "One 20,000 payment in January, no expenses; 15% income-tax estimate plus SE tax.",
            "checks": [chk("Q1 profit", "Quarterly Tax!G7", 20000.0), chk("Q1 self-employment tax", "Quarterly Tax!I7", se),
                       chk("Q1 total to set aside", "Quarterly Tax!K7", se + 3000)]}


def fund_size_case():
    def setup(wb):
        f = wb["Fund Size"]
        clear(f, range(7, 19), ["B", "C"])
        put_all(f, {"B7": "Rent", "C7": 1000, "B8": "Food", "C8": 500, "F13": 6})
    return {"slug": "emergency-fund-tracker", "setup": setup,
            "scenario": "Essentials 1,500 a month, 6 months of cover.",
            "checks": [chk("Target", "Fund Size!F14", 9000.0), chk("Goal target on Goals", "Goals!C9", 9000.0)]}


def home_target_case():
    def setup(wb):
        put_all(wb["Home Target"], {"C7": 500000, "C8": 0.10, "C9": 0.02})
    return {"slug": "house-down-payment-savings-planner", "setup": setup,
            "scenario": "500,000 home, 10% down, 2% closing costs.",
            "checks": [chk("Down payment", "Home Target!C11", 50000.0), chk("Total cash", "Home Target!C13", 60000.0),
                       chk("Goal target", "Goals!C9", 50000.0)]}


def college_case():
    r, n = 0.05 / 12, 120
    cost = 20000 * 1.03 ** 10 * ((1.03 ** 4 - 1) / 0.03)
    bal = fv(r, n, 200, 10000)
    need = (cost - 10000 * (1 + r) ** n) * r / ((1 + r) ** n - 1)

    def setup(wb):
        ws = wb["College Projection"]
        clear(ws, range(9, 13), ["B", "C", "D", "E", "F", "G", "H"])
        put_all(ws, {"D6": 0.03, "B9": "Kid", "C9": 8, "D9": 10000, "E9": 200, "F9": 0.05, "G9": 20000, "H9": 4})
    return {"slug": "529-college-savings-planner", "setup": setup,
            "scenario": "Age 8 (10 years to go), 10,000 saved, 200 a month at 5%; 20,000 a year today for 4 years, 3% cost inflation.",
            "checks": [chk("Projected cost", "College Projection!J9", cost), chk("Projected balance", "College Projection!K9", bal),
                       chk("Deposit needed per month", "College Projection!M9", need)]}


def allowance_case():
    def setup(wb):
        a = wb["Allowance"]
        clear(a, range(7, 13), ["B", "C", "D", "E", "F", "J"])
        put_all(a, {"B7": "Ana", "C7": 10, "D7": 0.5, "E7": 0.4, "F7": 0.1, "J7": 60})
        l_ = wb["Jar Ledger"]
        clear(l_, range(7, 407), ["B", "C", "D", "E", "F"])
        put_all(l_, {"B7": D(2027, 1, 1), "C7": "Ana", "D7": "Allowance", "E7": 6, "F7": "Save",
                     "B8": D(2027, 1, 2), "C8": "Ana", "D8": "Spend", "E8": 2, "F8": "Spend"})
    return {"slug": "kids-savings-allowance-tracker", "setup": setup,
            "scenario": "Ana puts 6 in the save jar and spends 2 from the spend jar; goal 60.",
            "checks": [chk("Save jar", "Allowance!H7", 6.0), chk("Spend jar", "Allowance!G7", -2.0),
                       chk("Goal progress", "Allowance!K7", 0.1, tol=1e-6, kind="pct")]}


def custom_debt_case():
    from worked_examples import debt_plan
    debts = [{"name": "A", "balance": 1000, "apr": 0.10, "min": 100}, {"name": "B", "balance": 500, "apr": 0.20, "min": 50}]
    months, interest, _ = debt_plan(debts, 300, ["B", "A"])

    def setup(wb):
        ws = wb["Debts"]
        put_all(ws, {"C7": "Custom", "C8": 150, "C9": D(2027, 1, 1)})
        clear(ws, range(14, 22), ["B", "C", "D", "E", "M", "N"])
        put_all(ws, {"B14": "A", "C14": 1000, "D14": 0.10, "E14": 100, "N14": 2,
                     "B15": "B", "C15": 500, "D15": 0.20, "E15": 50, "N15": 1})
    return {"slug": "custom-order-debt", "setup": setup,
            "scenario": "Custom order: B first, then A; 150 extra on top of minimums (300 a month).",
            "checks": [chk("Priority of A", "Debts!G14", 2, kind="number", tol=0), chk("Priority of B", "Debts!G15", 1, kind="number", tol=0),
                       chk("Months to debt-free", "Dashboard!F7", months, kind="number", tol=0),
                       chk("Total interest", "Dashboard!J7", interest, tol=0.011)]}


def barista_case():
    def setup(wb):
        put_all(wb["Calculator"], {"C8": 50000, "C9": 0.04, "C14": 20000})
    return {"slug": "barista-fire-calculator", "setup": setup,
            "scenario": "Spending 50,000, part-time income 20,000, 4% withdrawal rate.",
            "checks": [chk("FIRE number", "Calculator!F7", 750000.0)]}


def bucket_labels_case():
    return {"slug": "monthly-70-20-10-budget", "setup": lambda wb: None,
            "scenario": "70/20/10 buckets are labelled spending, savings, debt & giving.",
            "checks": [chk("Bucket 1", "Setup!G8", "Spending", kind="text"), chk("Bucket 2", "Setup!G9", "Savings", kind="text"),
                       chk("Bucket 3", "Setup!G10", "Debt & giving", kind="text"),
                       chk("Spending target %", "Setup!H8", 0.7, tol=1e-9, kind="pct")]}


def wave2_cases():
    return [roadmap_case(), ladder_case(), fee_case(), rental_case(), closing_case(), paylog_case(), split_case(),
            quarterly_case(), fund_size_case(), home_target_case(), college_case(), allowance_case(), custom_debt_case(),
            barista_case(), bucket_labels_case()]
