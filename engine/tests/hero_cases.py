"""Worked examples for the hero Debt Payoff Tracker (debt-payoff-tracker and debt-payoff-tracker-canada).

Each case clears the shipped sample, types a small scenario, and compares named cells with values worked out here:
by hand arithmetic, closed-form formulas (PMT, semi-annual compounding), or `Model`, a month-by-month reference
written from the product spec in plain Python. Nothing is read back from a workbook to build an expected value.

Imported by worked_examples.py (hero_cases()).
"""
import datetime as dt
import math

D = dt.datetime
H, T = 360, 120

SL = "debt-payoff-tracker"
SLC = "debt-payoff-tracker-canada"


# ---------------------------------------------------------------- helpers
def r2(x):
    """Spreadsheet ROUND(x, 2): half away from zero."""
    s = -1 if x < 0 else 1
    return s * math.floor(abs(x) * 100 + 0.5 + 1e-9) / 100


def chk(label, ref, expected, tol=0.011, kind="money"):
    return {"label": label, "ref": ref, "expected": expected, "tol": tol, "kind": kind}


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def pay_col(d):
    return col(8 + 2 * (d - 1))


def y_col(d):
    return col(9 + 2 * (d - 1))


def edate(d, k):
    m = d.month - 1 + k
    return dt.date(d.year + m // 12, m % 12 + 1, 1)


def dim(d):
    return (edate(dt.date(d.year, d.month, 1), 1) - dt.timedelta(days=1)).day


def pmt(rate, n, pv):
    return pv / n if rate == 0 else pv * rate / (1 - (1 + rate) ** -n)


def as_date(x):
    return x.date() if isinstance(x, dt.datetime) else x


# ---------------------------------------------------------------- reference model
class Model:
    """Plain-Python statement of the tracker's rules (see framework/HERO_SPEC.md)."""

    def __init__(self, cfg):
        self.c = cfg
        self.start = dt.date(cfg["start"].year, cfg["start"].month, 1)
        self.debts = cfg["debts"]
        self.n = len(self.debts)
        self.idx = {d["name"]: i + 1 for i, d in enumerate(self.debts)}
        self.today = as_date(cfg["today"])
        self.a = max(1, min(T, self.cal(self.today)))
        self._rates()
        self._lumps()
        self.bbase = sum(self.start_min(d) for d in self.debts if not self.excl(d))
        self.plan = self.engine(kind="plan")
        self._actual()
        self.proj = self.engine(kind="proj")

    # -- inputs
    def cal(self, d):
        d = as_date(d)
        return (d.year - self.start.year) * 12 + d.month - self.start.month + 1

    def mdate(self, m):
        return edate(self.start, m - 1)

    @staticmethod
    def excl(d):
        return str(d.get("excl") or "").upper() == "Y"

    @staticmethod
    def mort(d):
        return 1 if str(d.get("type") or "").startswith("Mortgage") else 0

    def start_min(self, d):
        sb = d.get("start") or 0
        if sb <= 0:
            return 0
        return min(sb, max(d.get("min") or 0, r2((d.get("pct") or 0) * sb)))

    def pu(self, d):
        p = d.get("pause")
        if not p:
            return 0
        p = as_date(p)
        return self.cal(p) + (1 if p.day > 1 else 0)

    def paydays(self, m):
        fp = self.c.get("payday")
        if not fp:
            return 2
        fp = as_date(fp)
        ms = self.mdate(m)
        me = edate(ms, 1) - dt.timedelta(days=1)

        def cnt(x):
            return 0 if x < fp else (x - fp).days // 14 + 1
        return cnt(me) - cnt(ms - dt.timedelta(days=1))

    def extra(self, m):
        ov = self.c.get("overrides", {}).get(m, (None, None))[0]
        if ov is not None:
            return ov
        if str(self.c.get("cadence", "Monthly")).startswith("Every"):
            return self.c.get("extra", 0) * self.paydays(m)
        return self.c.get("extra", 0)

    def target(self, m):
        t = self.c.get("overrides", {}).get(m, (None, None))[1]
        return self.idx.get(t, 0) if t else 0

    def _rates(self):
        self.R = {}
        ca = self.c.get("ca", False)
        changes = {}
        for k, (dte, nm, apr) in enumerate(self.c.get("rates", [])):
            m = max(1, self.cal(dte))
            key = (self.idx[nm], m)
            if key not in changes or (as_date(dte), k) >= changes[key][0]:
                changes[key] = ((as_date(dte), k), apr)
        for i, d in enumerate(self.debts, start=1):
            ar = d.get("apr") or 0
            semi = ca and self.mort(d)
            for m in range(1, H + 1):
                if (i, m) in changes:
                    ar = changes[(i, m)][1]
                pe = d.get("pend")
                if pe and self.mdate(m) < as_date(pe):
                    self.R[(i, m)] = (d.get("papr") or 0) / 12
                elif semi:
                    self.R[(i, m)] = (1 + ar / 2) ** (1 / 6) - 1
                else:
                    self.R[(i, m)] = ar / 12

    def _lumps(self):
        self.L0, self.LS = {}, {}
        for (dte, amt, to) in self.c.get("lumps", []):
            m = self.cal(dte)
            if not 1 <= m <= H:
                continue
            if to:
                self.LS[(self.idx[to], m)] = self.LS.get((self.idx[to], m), 0) + amt
            else:
                self.L0[m] = self.L0.get(m, 0) + amt

    # -- engine
    def engine(self, kind="plan", code=None, delta=0, use_lumps=True, follow=True, minimums_only=False):
        if code is None:
            code = {"Avalanche": 2, "Custom": 3}.get(self.c.get("strategy", "Snowball"), 1)
        a = self.a if kind == "proj" else 1
        n = self.n
        bal = {0: {i: (d.get("start") or 0) for i, d in enumerate(self.debts, start=1)}}
        pays, interest, focus = {}, {}, {}
        for m in range(1, H + 1):
            prev = bal[m - 1]
            O, Bs, Rm, K = {}, {}, {}, {}
            for i, d in enumerate(self.debts, start=1):
                r = self.R[(i, m)]
                p = prev[i]
                O[i] = 0 if (m < a or p <= 0) else r2(p * (1 + r))
                if minimums_only:
                    continue
                pu = self.pu(d)
                mn = 0 if m < pu else max(d.get("min") or 0, r2((d.get("pct") or 0) * O[i]))
                Bs[i] = 0 if O[i] == 0 else min(O[i], mn + (self.LS.get((i, m), 0) if use_lumps else 0))
                Rm[i] = 0 if (O[i] == 0 or self.excl(d) or m < pu or code == 4) else O[i] - Bs[i]
                if Rm[i] == 0:
                    K[i] = 1e15 + i
                elif code == 2:
                    K[i] = p / 1e7 - r * 1e6 + i / 1e9
                elif code == 3:
                    K[i] = (d["order"] if d.get("order") is not None else 999) * 100 + i
                else:
                    K[i] = p + i / 1e6
            new = {}
            if minimums_only:
                for i, d in enumerate(self.debts, start=1):
                    if O[i] == 0:
                        new[i] = 0
                        continue
                    mn = 0 if m < self.pu(d) else max(d.get("min") or 0, r2((d.get("pct") or 0) * O[i]))
                    new[i] = r2(O[i] - min(O[i], mn))
                pays[m] = {i: (O[i] - new[i]) for i in O}
            else:
                t = self.target(m) if follow else 0
                rt = Rm.get(t, 0) if t else 0
                kt = K.get(t, 0) if t else 0
                lumps = (self.L0.get(m, 0) + sum(self.LS.get((i, m), 0) for i, d in enumerate(self.debts, start=1)
                                                  if not self.excl(d))) if use_lumps else 0
                pool = max(0, self.bbase + max(0, self.extra(m) + delta) + lumps
                           - sum(Bs[i] for i, d in enumerate(self.debts, start=1) if not self.excl(d)))
                pm = {}
                for i in range(1, n + 1):
                    if Rm[i] == 0:
                        ext = 0
                    else:
                        before = 0 if t == i else (rt + sum(Rm[j] for j in range(1, n + 1) if K[j] < K[i])
                                                   - (rt if (t > 0 and kt < K[i]) else 0))
                        ext = max(0, min(Rm[i], pool - before))
                    pm[i] = Bs[i] + ext
                    if kind == "proj" and m < a:
                        new[i] = self.act[m][i]
                    elif kind == "proj" and m == a:
                        new[i] = max(0, r2(min(self.act[m][i], self.act[m][i] + self.PC[m][i] - pm[i])))
                    else:
                        new[i] = r2(O[i] - pm[i])
                pays[m] = {i: O[i] - new[i] if not (kind == "proj" and m <= a) else pm[i] for i in pm}
                cand = [i for i in range(1, n + 1) if K[i] < 1e15]
                focus[m] = 0 if pool <= 0 else (t if (t > 0 and rt > 0) else (min(cand, key=lambda j: K[j])
                                                                               if cand else 0))
            interest[m] = sum(O[i] - prev[i] for i, d in enumerate(self.debts, start=1)
                              if not self.mort(d) and prev[i] > 0 and O[i] > 0) if not (kind == "proj" and m < a) \
                else 0
            bal[m] = new
        nm_tot = {m: sum(bal[m][i] for i, d in enumerate(self.debts, start=1) if not self.mort(d))
                  for m in range(1, H + 1)}
        free = 999 if nm_tot[H] > 0 else sum(1 for m in range(1, H + 1) if nm_tot[m] > 0) + 1
        payoff = {}
        for i in range(1, n + 1):
            payoff[i] = 999 if bal[H][i] > 0 else sum(1 for m in range(1, H + 1) if bal[m][i] > 0) + 1
        return {"bal": bal, "pay": pays, "interest": interest, "total_interest": sum(interest.values()),
                "free": free, "payoff": payoff, "nm_tot": nm_tot, "focus": focus}

    # -- actual balances from the log
    def due_idx(self, dte, i):
        dd = self.debts[i - 1].get("due") or 0
        c = self.cal(dte)
        if dd < 1:
            return c
        return c + (1 if as_date(dte).day > min(dd, dim(as_date(dte))) else 0)

    def _actual(self):
        PAY = ("", None, "Regular", "Extra", "Lump sum")
        logs = []
        for (dte, nm, amt, ty) in self.c.get("log", []):
            i = self.idx[nm]
            pay = amt if ty in PAY else 0
            adj = amt if ty in ("Fee", "Interest adj.") else (-amt if ty == "Refund/credit" else 0)
            logs.append(dict(date=as_date(dte), i=i, pay=pay, adj=adj, cal=self.cal(dte),
                             due=self.due_idx(dte, i)))
        self.logs = logs
        Y = self.c.get("y", set())
        self.Ya, self.PD, self.PC = {}, {}, {}
        for m in range(1, T + 1):
            self.Ya[m], self.PD[m], self.PC[m] = {}, {}, {}
            for i, d in enumerate(self.debts, start=1):
                logged_due = [x for x in logs if x["i"] == i and x["pay"] and x["due"] == m]
                ya = self.plan["pay"][m][i] if ((m, d["name"]) in Y and not logged_due) else 0
                self.Ya[m][i] = ya
                self.PD[m][i] = sum(x["pay"] for x in logged_due) + ya
                self.PC[m][i] = sum(x["pay"] for x in logs if x["i"] == i and x["cal"] == m) + ya
        stm = {}
        for k, (dte, nm, b) in enumerate(self.c.get("stmts", [])):
            i, m = self.idx[nm], self.cal(dte)
            if not 1 <= m <= T:
                continue
            key = (i, m)
            if key not in stm or (as_date(dte), k) >= stm[key][0]:
                stm[key] = ((as_date(dte), k), b, as_date(dte))
        self.stm = stm
        act = {0: {i: (d.get("start") or 0) for i, d in enumerate(self.debts, start=1)}}
        for m in range(1, T + 1):
            act[m] = {}
            for i in range(1, self.n + 1):
                if (i, m) in stm:
                    _, b, sd = stm[(i, m)]
                    after = [x for x in logs if x["i"] == i and x["cal"] == m and x["date"] > sd]
                    act[m][i] = b - sum(x["pay"] for x in after) + sum(x["adj"] for x in after)
                else:
                    p = act[m - 1][i]
                    adj = sum(x["adj"] for x in logs if x["i"] == i and x["cal"] == m)
                    act[m][i] = r2(p + max(0, p) * self.R[(i, m)]) + adj - self.PC[m][i]
        self.act = act

    def stmt_expected(self, k):
        dte, nm, b = self.c["stmts"][k]
        i, m = self.idx[nm], self.cal(dte)
        sd = as_date(dte)
        prev = self.debts[i - 1]["start"] if m == 1 else self.act[m - 1][i]
        before = [x for x in self.logs if x["i"] == i and x["cal"] == m and x["date"] <= sd]
        return r2(prev + max(0, prev) * self.R[(i, m)]) + sum(x["adj"] for x in before) - \
            sum(x["pay"] for x in before)

    # -- outputs the sheet shows
    def balance_now(self, nm):
        return self.act[self.a][self.idx[nm]]

    def paid_so_far(self, nm):
        i = self.idx[nm]
        return sum(self.PC[m][i] for m in range(1, self.a + 1))

    def date_of(self, idx):
        return self.mdate(idx)

    def status(self, nm):
        i = self.idx[nm]
        d = self.debts[i - 1]
        cur = self.balance_now(nm)
        if cur <= 0.005:
            return "Paid off"
        if d.get("pause") and self.today < as_date(d["pause"]):
            return "Paused"
        dd = d.get("due") or 0
        if dd < 1:
            return "No due day set"

        def due_in(y, mo):
            base = dt.date(y, mo, 1)
            return dt.date(y, mo, min(dd, dim(base)))
        t = self.today
        this = due_in(t.year, t.month)
        nxt, prv = edate(t, 1), edate(t, -1)
        if t <= this:
            up, prev = this, due_in(prv.year, prv.month)
        else:
            up, prev = due_in(nxt.year, nxt.month), this
        pp = edate(prev, -1)
        prevprev = due_in(pp.year, pp.month)

        def paid(lo, hi):
            s = sum(x["pay"] for x in self.logs if x["i"] == i and lo < x["date"] <= hi)
            k = self.cal(hi)
            return s + (self.Ya[k][i] if 1 <= k <= T else 0)
        mreq = min(max(0, cur), max(d.get("min") or 0, r2((d.get("pct") or 0) * max(0, cur))))
        fmt = lambda x: x.strftime("%b ") + str(x.day)  # noqa: E731
        if paid(prev, up) >= mreq - 0.005:
            return "Paid for " + fmt(up)
        pv = paid(prevprev, prev)
        if prev >= self.start and pv < mreq - 0.005:
            return ("Below minimum (due " if pv > 0 else "Overdue? (due ") + fmt(prev) + ")"
        return "Due " + fmt(up)


# ---------------------------------------------------------------- workbook setup
def clear_sample(wb):
    ws = wb["Debts"]
    for r in range(14, 44):
        for c in range(2, 16):
            ws.cell(r, c).value = None
    ws["G7"] = None
    lg = wb["Payment Log"]
    for r in range(8, 1508):
        for c in range(2, 7):
            lg.cell(r, c).value = None
    pp = wb["Payoff Plan"]
    for r in range(20, 380):
        pp.cell(r, 4).value = None
        pp.cell(r, 5).value = None
    for r in range(20, 140):
        for d in range(1, 31):
            pp.cell(r, 9 + 2 * (d - 1)).value = None
    for name, ncols, nrows in (("Lump Sums", 4, 60), ("Statement Checks", 3, 200), ("Rate Changes", 4, 100)):
        s = wb[name]
        for r in range(8, 8 + nrows):
            for c in range(2, 2 + ncols):
                s.cell(r, c).value = None


def apply(wb, cfg):
    clear_sample(wb)
    ws = wb["Debts"]
    ws["C7"] = D(cfg["start"].year, cfg["start"].month, cfg["start"].day)
    ws["C8"] = cfg.get("strategy", "Snowball")
    ws["C9"] = cfg.get("extra", 0)
    ws["C10"] = cfg.get("cadence", "Monthly")
    ws["C11"] = cfg.get("payday")
    ws["G7"] = cfg["today"]
    keys = ["name", "type", "orig", "start", "apr", "min", "pct", "due", "papr", "pend", "order", "pause", "excl"]
    for k, d in enumerate(cfg["debts"]):
        for j, key in enumerate(keys):
            ws.cell(14 + k, 2 + j).value = d.get(key)
    lg = wb["Payment Log"]
    for k, (dte, nm, amt, ty) in enumerate(cfg.get("log", [])):
        lg.cell(8 + k, 2).value, lg.cell(8 + k, 3).value = dte, nm
        lg.cell(8 + k, 4).value, lg.cell(8 + k, 5).value = amt, ty
    pp = wb["Payoff Plan"]
    idx = {d["name"]: i + 1 for i, d in enumerate(cfg["debts"])}
    for (m, nm) in cfg.get("y", set()):
        pp.cell(19 + m, 9 + 2 * (idx[nm] - 1)).value = "Y"
    for m, (amt, to) in cfg.get("overrides", {}).items():
        pp.cell(19 + m, 4).value = amt
        pp.cell(19 + m, 5).value = to
    lu = wb["Lump Sums"]
    for k, (dte, amt, to) in enumerate(cfg.get("lumps", [])):
        lu.cell(8 + k, 2).value, lu.cell(8 + k, 3).value = dte, amt
        lu.cell(8 + k, 4).value = to or "Plan order (focus debt)"
    st = wb["Statement Checks"]
    for k, (dte, nm, b) in enumerate(cfg.get("stmts", [])):
        st.cell(8 + k, 2).value, st.cell(8 + k, 3).value, st.cell(8 + k, 4).value = dte, nm, b
    rc = wb["Rate Changes"]
    for k, (dte, nm, apr) in enumerate(cfg.get("rates", [])):
        rc.cell(8 + k, 2).value, rc.cell(8 + k, 3).value, rc.cell(8 + k, 4).value = dte, nm, apr
    sc = wb["Scenarios"]
    for row, key in ((11, "scen2"), (12, "scen3")):
        if key in cfg:
            sc.cell(row, 3).value, sc.cell(row, 4).value, sc.cell(row, 5).value = cfg[key]
    if cfg.get("target"):
        sc["C17"] = cfg["target"]


def case(slug, cfg, scenario, checks_fn):
    model = Model(cfg)
    return {"slug": slug, "setup": lambda wb: apply(wb, cfg), "scenario": scenario, "checks": checks_fn(model)}


def debt(name, start, apr, mn, **kw):
    d = dict(name=name, type=kw.pop("type", "Credit card"), orig=kw.pop("orig", None), start=start, apr=apr, min=mn)
    d.update(kw)
    return d


def month_of(model, idx):
    return D(*model.date_of(idx).timetuple()[:3]) if idx < 999 else "30+ yrs"


# ---------------------------------------------------------------- cases
def c_snowball_current():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 3, 15), strategy="Snowball", extra=200,
               debts=[debt("Card A", 3000, 0.18, 60, due=10), debt("Card B", 2000, 0.22, 50, due=12),
                      debt("Loan C", 1200, 0.09, 30, due=20, type="Personal loan")],
               log=[(D(2027, 1, 5), "Card A", 2500, "Lump sum"), (D(2027, 1, 8), "Card A", 60, "Regular"),
                    (D(2027, 1, 12), "Card B", 50, "Regular"), (D(2027, 1, 18), "Loan C", 230, "Regular"),
                    (D(2027, 2, 9), "Card A", 60, "Regular"), (D(2027, 2, 11), "Card B", 50, "Regular"),
                    (D(2027, 2, 19), "Loan C", 230, "Regular")])

    def checks(M):
        a = M.a
        order_now = {}
        prev = {i: M.act[a - 1][i] for i in range(1, 4)}
        keys = {i: prev[i] + i / 1e6 for i in range(1, 4) if prev[i] > 0}
        for i in keys:
            order_now[i] = 1 + sum(1 for j in keys if keys[j] < keys[i])
        assert order_now == {1: 1, 3: 2, 2: 3}, order_now  # hand-check of the scenario's intent
        return [chk("Plan month 1 focus (smallest start balance: Loan C)", "Payoff Plan!G20", "Loan C", kind="text"),
                chk("Card A balance now (after the 2,500 lump sum)", "Debts!P14", M.balance_now("Card A")),
                chk("Snowball order now: Card A first (smallest CURRENT balance)", "Debts!W14", 1, kind="number"),
                chk("Order now: Loan C second", "Debts!W16", 2, kind="number"),
                chk("Order now: Card B last", "Debts!W15", 3, kind="number"),
                chk("Card A paid off by (projected)", "Debts!U14", month_of(M, M.proj["payoff"][1]), kind="date"),
                chk("Debt-free month count from plan start (real track)", "Scenarios!G14", M.proj["free"],
                    kind="number"),
                chk("Interest still to come (real track)", "Dashboard!G10", M.proj["total_interest"], tol=0.05)]
    return case(SL, cfg, "Snowball, 200 extra. Start balances A 3,000 / B 2,000 / C 1,200, so the plan starts on C. "
                         "A 2,500 lump sum on A in January makes A the smallest current balance: it must be first "
                         "now.", checks)


def c_avalanche_promo():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 1, 2), strategy="Avalanche", extra=300,
               debts=[debt("Promo card", 3000, 0.2399, 60, papr=0.0, pend=D(2027, 6, 30), due=5),
                      debt("Card 15%", 2500, 0.15, 50, due=6), debt("Car 9%", 6000, 0.09, 180, type="Auto loan",
                                                                    due=7)])

    def checks(M):
        f = M.plan["focus"]
        assert f[1] == 2 and f[7] == 1, f  # by rate: 15% first while the promo is 0%, then 23.99%
        name = {i: d["name"] for i, d in enumerate(cfg["debts"], start=1)}
        return [chk("Month 1 focus (highest rate this month: promo card is at 0%)", "Payoff Plan!G20", name[f[1]],
                    kind="text"),
                chk("Month 7 focus (promo has ended: 23.99% now highest)", "Payoff Plan!G26", name[f[7]],
                    kind="text"),
                chk("Month 1 payment, Card 15%", f"Payoff Plan!{pay_col(2)}20", M.plan["pay"][1][2]),
                chk("Month 7 payment, Promo card", f"Payoff Plan!{pay_col(1)}26", M.plan["pay"][7][1]),
                chk("Plan: months to debt-free", "Scenarios!G10", M.plan["free"], kind="number"),
                chk("Plan: total interest", "Scenarios!H10", M.plan["total_interest"], tol=0.05)]
    return case(SL, cfg, "Avalanche, 300 extra: a 23.99% card at 0% until Jun 30, a 15% card, a 9% car loan. "
                         "Avalanche ranks by this month's rate, so the 15% card is first until the promo ends.",
                checks)


def c_log_plan_vs_actual():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 3, 3), strategy="Snowball", extra=100,
               debts=[debt("Visa", 4000, 0.20, 100, due=15), debt("Loan", 3000, 0.10, 120, type="Personal loan",
                                                                   due=5)],
               y={(1, "Visa"), (1, "Loan"), (2, "Loan")},
               log=[(D(2027, 2, 14), "Visa", 250, "Regular"), (D(2027, 2, 20), "Visa", 35, "Fee"),
                    (D(2027, 2, 25), "Loan", 120, "Regular")])

    def checks(M):
        pv2, pd2 = M.plan["pay"][2], M.PD[2]
        return [chk("Visa balance now", "Debts!P14", M.balance_now("Visa")),
                chk("Loan balance now", "Debts!P15", M.balance_now("Loan")),
                chk("Visa paid so far (Y in Jan + 250 logged)", "Debts!Q14", M.paid_so_far("Visa")),
                chk("Loan status: Feb 25 payment counts for Mar 5 (paid early, so no overdue flag)", "Debts!T15",
                    M.status("Loan"), kind="text"),
                chk("Visa status", "Debts!T14", M.status("Visa"), kind="text"),
                chk("Feb planned total", "Plan vs Actual!D21", sum(pv2.values())),
                chk("Feb paid total (by due date)", "Plan vs Actual!E21", sum(pd2.values())),
                chk("Running difference after Feb", "Plan vs Actual!G21",
                    sum(M.PD[m][i] - M.plan["pay"][m][i] for m in (1, 2) for i in (1, 2))),
                chk("Month view (Feb) Visa: planned", "Plan vs Actual!M20", pv2[1]),
                chk("Month view (Feb) Visa: paid", "Plan vs Actual!N20", pd2[1]),
                chk("Month view (Feb) Loan: paid (Y + early March payment belongs to March)", "Plan vs Actual!N21",
                    pd2[2])]
    c = case(SL, cfg, "Two debts. January marked Y for both. February: Visa 250 logged plus a 35 fee; Loan marked Y. "
                      "Loan's March payment made Feb 25 (due the 5th). Today Mar 3.", checks)
    orig = c["setup"]

    def setup(wb):
        orig(wb)
        wb["Plan vs Actual"]["M7"] = D(2027, 2, 1)
    c["setup"] = setup
    return c


def c_lump_sums():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 1, 2), strategy="Snowball", extra=150,
               debts=[debt("Small", 900, 0.21, 40, due=3), debt("Middle", 4200, 0.17, 110, due=9),
                      debt("Big", 9000, 0.07, 260, type="Auto loan", due=15)],
               lumps=[(D(2027, 2, 10), 2000, "Small"), (D(2027, 4, 1), 1000, None), (D(2027, 6, 20), 500, "Big")])

    def checks(M):
        P = M.plan["pay"]
        return [chk("Feb: Small gets its lump (capped at what it owes)", f"Payoff Plan!{pay_col(1)}21", P[2][1]),
                chk("Feb: the overflow goes to the next focus (Middle)", f"Payoff Plan!{pay_col(2)}21", P[2][2]),
                chk("Apr: plan-order lump goes to the focus debt", f"Payoff Plan!{pay_col(2)}23", P[4][2]),
                chk("Jun: lump to Big on top of its minimum", f"Payoff Plan!{pay_col(3)}25", P[6][3]),
                chk("Jun planned total", "Payoff Plan!F25", sum(P[6].values())),
                chk("Plan: months to debt-free", "Scenarios!G10", M.plan["free"], kind="number"),
                chk("Plan: total interest", "Scenarios!H10", M.plan["total_interest"], tol=0.05),
                chk("Without lump sums (Scenario 2, N)", "Scenarios!G11",
                    M.engine(use_lumps=False)["free"], kind="number")]
    c = case(SL, cfg, "Three debts, 150 extra. Lump sums: 2,000 to Small in Feb (more than it owes), 1,000 to the plan "
                      "order in Apr, 500 to Big in Jun.", checks)
    cfg["scen2"] = ("Your plan", 0, "N")
    return c


def c_promo_expiry():
    bal, pend = 2400.0, D(2027, 3, 31)
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 1, 10), strategy="Snowball", extra=0,
               debts=[debt("Store card", bal, 0.2999, 150, papr=0.0, pend=pend, due=20, type="Store card")])
    b = bal
    for m in range(3):  # Jan-Mar at 0%: 150 a month
        b -= 150
    int4 = r2(b * 0.2999 / 12)  # first month at the regular rate (April)
    need = math.ceil(bal / 2 * 100) / 100  # Feb and Mar left before Mar 31 (as of Jan 10): 2 payments

    def checks(M):
        return [chk("Interest in March (promo, 0%)", "Payoff Plan!BR22", 0.0),
                chk("Interest in April (29.99% from the month after the end date)", "Payoff Plan!BR23", int4),
                chk("To clear before promo ends (2 months left)", "Debts!V14", need),
                chk("Paid off by", "Debts!U14", month_of(M, M.plan["payoff"][1]), kind="date"),
                chk("Plan: total interest", "Scenarios!H10", M.plan["total_interest"], tol=0.05)]
    return case(SL, cfg, "One store card, 2,400 at 0% until Mar 31 then 29.99%, paying 150 a month.", checks)


def c_pause_exclude():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 1, 2), strategy="Snowball", extra=100,
               debts=[debt("Card", 2500, 0.2, 75, due=4), debt("Student loan", 8000, 0.05, 120, type="Student loan",
                                                                 pause=D(2027, 4, 1), due=10),
                      debt("DMP", 380, 0.0, 100, type="Debt management plan", excl="Y", due=12)])

    def checks(M):
        P = M.plan["pay"]
        return [chk("Jan: paused student loan pays 0", f"Payoff Plan!{pay_col(2)}20", 0.0),
                chk("Jan: its 120 goes to the focus (Card = 75 + 100 + 120)", f"Payoff Plan!{pay_col(1)}20", P[1][1]),
                chk("Apr: student loan resumes", f"Payoff Plan!{pay_col(2)}23", P[4][2]),
                chk("Apr: DMP final payment (excluded, minimum only)", f"Payoff Plan!{pay_col(3)}23", P[4][3]),
                chk("May: DMP paid off, its 100 does not roll (total = 75+120+100 only)", "Payoff Plan!F24",
                    sum(P[5].values())),
                chk("Card paid off by", "Debts!U14", month_of(M, M.plan["payoff"][1]), kind="date"),
                chk("Plan: months to debt-free", "Scenarios!G10", M.plan["free"], kind="number")]
    c = case(SL, cfg, "Card 2,500 (focus), student loan paused until Apr 1, a 380 DMP excluded from rollover; "
                      "100 extra.", checks)
    return c


def c_target_date():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 1, 5), strategy="Avalanche", extra=200,
               debts=[debt("Visa", 5000, 0.2199, 150, due=8), debt("Family loan", 2000, 0.0, 100,
                                                                    type="Loan from family/friend"),
                      debt("Car", 12000, 0.069, 300, type="Auto loan", due=15)],
               target=D(2029, 12, 1))
    n = (2029 - 2027) * 12 + 12 - 1 + 1   # payments January 2027 through December 2029
    need = pmt(0.2199 / 12, n, 5000) + 2000 / n + pmt(0.069 / 12, n, 12000)
    plan_now = 150 + 100 + 300 + 200

    def checks(M):
        return [chk("Months to target (this month through Dec 2029)", "Scenarios!D17", n, kind="number"),
                chk("Monthly payment needed (sum of PMT per debt)", "Scenarios!C18", need, tol=0.02),
                chk("Your plan now (minimums + extra)", "Scenarios!F18", plan_now),
                chk("Extra needed", "Scenarios!H18", max(0, need - plan_now), tol=0.02)]
    return case(SL, cfg, "Debt-free by Dec 2029 from Jan 2027 (36 payments): Visa 5,000 at 21.99%, family loan 2,000 at "
                         "0%, car 12,000 at 6.9%.", checks)


def c_statement():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 3, 27), strategy="Snowball", extra=0,
               debts=[debt("Mastercard", 3000, 0.1999, 120, due=22)],
               y={(1, "Mastercard"), (2, "Mastercard")},
               log=[(D(2027, 3, 5), "Mastercard", 120, "Regular"), (D(2027, 3, 25), "Mastercard", 200, "Extra")],
               stmts=[(D(2027, 3, 20), "Mastercard", 2850.00)])

    def checks(M):
        exp = M.stmt_expected(0)
        return [chk("Sheet expected on the statement date", "Statement Checks!E8", exp),
                chk("Difference (interest/fees the sheet did not have)", "Statement Checks!F8", 2850.0 - exp),
                chk("Balance now = statement - payment made after it", "Debts!P14", 2850.0 - 200),
                chk("Paid off by (projected from the corrected balance)", "Debts!U14",
                    month_of(M, M.proj["payoff"][1]), kind="date"),
                chk("Interest still to come", "Dashboard!G10", M.proj["total_interest"], tol=0.05)]
    return case(SL, cfg, "One card: Y in Jan and Feb, 120 on Mar 5, statement 2,850.00 on Mar 20, 200 extra on "
                         "Mar 25.", checks)


def c_scenarios():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 1, 3), strategy="Snowball", extra=150,
               debts=[debt("Store", 800, 0.2999, 30, due=3), debt("Visa", 4200, 0.2299, 35, pct=0.03, due=9),
                      debt("Car", 11000, 0.0749, 280, type="Auto loan", due=12),
                      debt("Personal", 6000, 0.1199, 190, type="Personal loan", due=20)],
               scen2=("Your plan", 100, "Y"), scen3=("Avalanche", 0, "Y"))

    def checks(M):
        s2 = M.engine(delta=100)
        s3 = M.engine(code=2, follow=False)
        mo = M.engine(minimums_only=True)
        return [chk("Your plan: months", "Scenarios!G10", M.plan["free"], kind="number"),
                chk("Your plan: interest", "Scenarios!H10", M.plan["total_interest"], tol=0.05),
                chk("+100 a month: months", "Scenarios!G11", s2["free"], kind="number"),
                chk("+100 a month: interest", "Scenarios!H11", s2["total_interest"], tol=0.05),
                chk("Avalanche: months", "Scenarios!G12", s3["free"], kind="number"),
                chk("Avalanche: interest", "Scenarios!H12", s3["total_interest"], tol=0.05),
                chk("Minimums only: months", "Scenarios!G13", mo["free"] if mo["free"] < 999 else "360+",
                    kind="number" if mo["free"] < 999 else "text"),
                chk("Minimums only: interest", "Scenarios!H13", mo["total_interest"], tol=0.1),
                chk("Interest saved vs minimums (your plan)", "Scenarios!I10",
                    mo["total_interest"] - M.plan["total_interest"], tol=0.1)]
    return case(SL, cfg, "Four debts, Snowball with 150 extra (Visa minimum 3% of balance, at least 35) against "
                         "+100 a month, Avalanche, and minimums only.", checks)


def c_override_quick_entry():
    cfg = dict(start=D(2027, 1, 1), today=D(2027, 2, 16), strategy="Snowball", extra=200,
               debts=[debt("A", 1500, 0.19, 45, due=10), debt("B", 2600, 0.24, 70, due=11),
                      debt("C", 5000, 0.12, 150, type="Personal loan", due=12)],
               overrides={2: (500, "C")}, y={(1, "A"), (1, "B"), (1, "C"), (2, "A"), (2, "B"), (2, "C")})

    def checks(M):
        P = M.plan["pay"]
        return [chk("Feb: 'extra goes to' C, with a one-month extra of 500", f"Payoff Plan!{pay_col(3)}21", P[2][3]),
                chk("Feb: A only gets its minimum", f"Payoff Plan!{pay_col(1)}21", P[2][1]),
                chk("Feb focus shown", "Payoff Plan!G21", "C", kind="text"),
                chk("C balance now (Y = paid as planned, both months)", "Debts!P16", M.balance_now("C")),
                chk("Paid so far, all debts", "Debts!Q44", sum(M.paid_so_far(x) for x in ("A", "B", "C"))),
                chk("A status (Feb 10 due date covered by the Y)", "Debts!T14", M.status("A"), kind="text")]
    return case(SL, cfg, "Snowball with 200 extra; in February, 500 extra goes to C (override). Jan and Feb marked "
                         "Y for every debt.", checks)


def c_canada_mortgage_loc():
    P0, apr = 300000.0, 0.05
    rm = (1 + apr / 2) ** (1 / 6) - 1
    mp = round(pmt(rm, 300, P0), 2)
    b = P0
    for _ in range(12):
        b = r2(b * (1 + rm)) - mp
    closed = P0 * (1 + rm) ** 12 - mp * ((1 + rm) ** 12 - 1) / rm
    cfg = dict(ca=True, start=D(2027, 1, 1), today=D(2027, 1, 2), strategy="Snowball", extra=0,
               debts=[debt("Mortgage", P0, apr, mp, type="Mortgage (semi-annual)", excl="Y", due=1),
                      debt("Line of credit", 10000, 0.09, 200, type="Line of credit", due=25)],
               rates=[(D(2027, 4, 11), "Line of credit", 0.085)])
    loc = 10000.0
    ints = []
    for m in range(1, 5):
        i_ = r2(loc * (0.09 if m < 4 else 0.085) / 12)
        ints.append(i_)
        loc = loc + i_ - 200

    def checks(M):
        assert abs(b - closed) < 1.0
        return [chk("Mortgage payment (semi-annual compounding, 25 yrs)", f"Payoff Plan!{pay_col(1)}20", mp),
                chk("Planned balance after month 1 (mortgage at (1.025)^(1/6)-1 a month + LOC)", "Payoff Plan!BQ20",
                    10000 - 200 + ints[0] + r2(P0 * (1 + rm)) - mp),
                chk("Mortgage planned balance after 12 months", "Plan vs Actual!P20", b, tol=0.02),
                chk("LOC interest in March (9%)", "Payoff Plan!BR22", ints[2]),
                chk("LOC interest in April (8.5% from the change)", "Payoff Plan!BR23", ints[3])]
    c = case(SLC, cfg, "Canada: 300,000 mortgage at 5% compounded semi-annually over 25 years (excluded from rollover) "
                       "and a 10,000 line of credit at 9% that drops to 8.5% on Apr 11.", checks)
    orig = c["setup"]

    def setup(wb):
        orig(wb)
        wb["Plan vs Actual"]["M7"] = D(2027, 12, 1)
    c["setup"] = setup
    return c


def c_canada_biweekly():
    cfg = dict(ca=True, start=D(2027, 1, 1), today=D(2027, 1, 2), strategy="Snowball", extra=100,
               cadence="Every paycheque (biweekly)", payday=D(2027, 1, 8),
               debts=[debt("CRA balance owing", 3000, 0.08, 150, type="CRA balance owing", due=15),
                      debt("Canada student loan", 9000, 0.0, 110, type="Canada student loan (federal, 0%)", due=28)],
               overrides={3: (0, None)})
    base = 150 + 110

    def checks(M):
        return [chk("January: 2 paycheques (Jan 8, 22)", "Payoff Plan!F20", base + 200),
                chk("April: 3 paycheques (Apr 2, 16, 30)", "Payoff Plan!F23", base + 300),
                chk("March: extra overridden to 0", "Payoff Plan!F22", base),
                chk("Federal student loan: no interest", "Debts!X15", 0.0),
                chk("Plan: months to debt-free", "Scenarios!G10", M.plan["free"], kind="number"),
                chk("Plan: total interest (CRA only)", "Scenarios!H10", M.plan["total_interest"], tol=0.05)]
    return case(SLC, cfg, "Canada: 100 extra per biweekly paycheque from Jan 8, 2027; CRA balance 3,000 at 8% and a "
                          "0% federal student loan.", checks)


def hero_cases():
    return [c_snowball_current(), c_avalanche_promo(), c_log_plan_vs_actual(), c_lump_sums(), c_promo_expiry(),
            c_pause_exclude(), c_target_date(), c_statement(), c_scenarios(), c_override_quick_entry(),
            c_canada_mortgage_loc(), c_canada_biweekly()]
