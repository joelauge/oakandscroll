"""Savings-challenge sheets. Each template gets the challenge its name describes.

spec_for(book) reads params.challenge_type / variant / slug and returns a spec; build(book, spec) adds the sheet(s)
and returns [{"title", "total", "saved", "label", "py_total"}] where total/saved are absolute references
(sheet-qualified) used to link the Goals target, and py_total is the sample total worked out in Python.

Kinds
  weeks      52 weeks (ascending / descending / fixed) or 26 biweekly paydays, deposit = base x week number
  penny      365 days, deposit = day number x 0.01 (reverse: (366 - day) x 0.01)
  envelopes  N numbered envelopes (100, 200, 50 for kids), deposit = envelope number x amount per number
  grid       N squares of mixed amounts that add up exactly to the target (10K, 5K, vacation, emergency fund)
  couples    shared grid; each square is claimed by one of two savers, with a running total per person
  months     yearly target split into 12 monthly deposits with check-offs
  days       N daily actions with deposits that add up exactly to the target ($1,000 in 30 days)
  countdown  holiday costs spread over the weeks left before a save-by date
  pct        savings rate rises by a fixed step each month (Save 1% More)
  roundup    purchase log; each purchase rounded up to the next dollar and the change saved
  nospend    month calendar of no-spend days
  weekends   52 weekends, Saturday and Sunday marked separately
  pack       52-week, 26-paycheck, 100-envelope, no-spend month and 365-day penny, plus a combined total
"""
import datetime as dt
import random

from openpyxl.chart import Reference
from openpyxl.styles import Alignment, Border, Side

from kit import CL, CLAY, CLAY_TINT, LINE, MOSS, MOSS_TINT, OAK, OAK_TINT, font, q

CHECK = "✓"
THIN = Side(style="thin", color=LINE)


def _ref(title, addr):
    col = "".join(ch for ch in addr if ch.isalpha())
    row = "".join(ch for ch in addr if ch.isdigit())
    return f"{q(title)}!${col}${row}"


# ---------------------------------------------------------------- spec
def spec_for(book):
    p, s = book.params, book.slug
    raw = str(p.get("challenge_type") or p.get("challenge") or "").strip().lower().replace("-", "_")
    if raw in ("", "none"):
        return None
    if raw == "multi":
        return {"kind": "pack"}
    if raw == "52_week":
        return {"kind": "weeks", "n": 52, "step": 7, "base": float(p.get("base_amount") or 1), "dir": "Ascending"}
    if raw.startswith("reverse"):
        return {"kind": "weeks", "n": 52, "step": 7, "base": float(p.get("base_amount") or 1), "dir": "Descending"}
    if raw == "26_biweekly":
        return {"kind": "weeks", "n": 26, "step": 14, "base": float(p.get("base_amount") or 10), "dir": "Ascending"}
    if raw == "round_up":
        return {"kind": "roundup"}
    if raw == "no_spend":
        return {"kind": "weekends" if "weekend" in s else "nospend"}
    if raw == "365_day_penny":
        return {"kind": "penny", "dir": "Reverse" if "reverse" in s else "Ascending"}
    if raw.startswith("100") or raw == "envelope":
        if "200" in s:
            return {"kind": "envelopes", "n": 200, "unit": 1}
        if "kid" in s or "50" in s:
            return {"kind": "envelopes", "n": 50, "unit": 0.10, "kids": True}
        return {"kind": "envelopes", "n": 100, "unit": 1}
    if raw == "dice_or_grid":
        if "couple" in s:
            return {"kind": "couples", "n": 100, "target": 5000}
        if "vacation" in s or "travel" in s:
            return {"kind": "grid", "n": 50, "target": 3000, "theme": "vacation"}
        if "emergency" in s:
            return {"kind": "grid", "n": 50, "target": None, "theme": "emergency"}
        k = 10000 if "10k" in s else 5000 if "5k" in s else int(p.get("target") or 5000)
        return {"kind": "grid", "n": 100, "target": k}
    if raw == "fixed_amount":
        if "12-month" in s or "12_month" in s:
            return {"kind": "months", "target": 6000}
        if "30-days" in s or "30_days" in s:
            return {"kind": "days", "n": 30, "target": 1000}
        if "christmas" in s or "holiday" in s:
            return {"kind": "countdown"}
        if "percent" in s or "1-more" in s:
            return {"kind": "pct"}
        amt = 20
        for tok in s.split("-"):
            if tok.isdigit():
                amt = int(tok)
                break
        return {"kind": "weeks", "n": 52, "step": 7, "base": float(amt), "dir": "Fixed"}
    return {"kind": "weeks", "n": 52, "step": 7, "base": 1.0, "dir": "Ascending"}


# ---------------------------------------------------------------- python totals (sample data)
EF_COSTS = [("Rent / mortgage", 1450), ("Utilities", 180), ("Groceries", 520), ("Insurance", 160),
            ("Transportation", 240), ("Phone & internet", 95)]
XMAS_COSTS = [("Gifts", 600), ("Food & hosting", 250), ("Travel", 300), ("Decorations", 100)]
PCT = {"pay": 4000, "start": 0.05, "step": 0.01}
ROUNDUP_SAMPLE = [("Groceries", 63.42), ("Coffee", 4.35), ("Gas", 51.18), ("Pharmacy", 12.79), ("Lunch", 14.50),
                  ("Hardware store", 27.06), ("Bookstore", 18.99), ("Groceries", 88.21), ("Takeout", 32.40),
                  ("Parking", 7.25), ("Gas", 47.63), ("Coffee", 3.95)]
DAY_ACTIONS = ["Sell one unused item", "Cook from the pantry", "Pause a subscription", "Brown-bag lunch",
               "Return an unworn purchase", "Pick up an extra shift", "Sell old electronics", "No takeout today",
               "Coffee at home", "Shop with a list only", "Walk or bike instead of driving", "Sell books or games",
               "Library instead of buying", "Call to lower a bill", "Free outing with family",
               "Sell clothes online", "Meal-prep for the week", "Skip a convenience buy", "Use a gift card",
               "Babysit or pet-sit", "Cancel an unused membership", "No-spend day", "Sell a piece of furniture",
               "Batch errands to save gas", "Freelance task or odd job", "Swap instead of buying",
               "Check unclaimed refunds", "Bulk-cook and freeze", "Garage-sale leftovers", "Count the jar and deposit"]


def py_total(spec):
    k = spec["kind"]
    if k == "weeks":
        n, b = spec["n"], spec["base"]
        return b * n if spec["dir"] == "Fixed" else b * n * (n + 1) / 2
    if k == "penny":
        return round(0.01 * 365 * 366 / 2, 2)
    if k == "envelopes":
        return round(spec["unit"] * spec["n"] * (spec["n"] + 1) / 2, 2)
    if k in ("grid", "couples", "months", "days"):
        if spec.get("theme") == "emergency":
            return float(sum(a for _, a in EF_COSTS))
        return float(spec["target"])
    if k == "countdown":
        return float(sum(a for _, a in XMAS_COSTS))
    if k == "pct":
        return round(sum(round(PCT["pay"] * (PCT["start"] + PCT["step"] * i), 2) for i in range(12)), 2)
    if k == "roundup":
        return None
    return None


def weights(book, n, units_total, lo=1, hi=None):
    """n positive integers summing to units_total, seeded by the slug (mixed sizes, no randomness at open)."""
    rng = random.Random(book.slug + ":grid")
    hi = hi or max(lo + 1, 3 * units_total // n)
    w = [units_total // n] * n
    for i in range(units_total - sum(w)):
        w[i] += 1
    for _ in range(n * 30):
        i, j = rng.randrange(n), rng.randrange(n)
        d = rng.choice([1, 1, 2, 3])
        if i != j and w[i] - d >= lo and w[j] + d <= hi:
            w[i] -= d
            w[j] += d
    return w


# ---------------------------------------------------------------- shared pieces
def _panel_kpis(book, ws, col, row, kpis):
    """Stack KPIs in a side panel; returns {label: value address}."""
    out = {}
    for i, (lab, f, fmt) in enumerate(kpis):
        r = row + 3 * i
        book.kpi(ws, r, col, lab, f, fmt, span=2)
        out[lab] = f"{CL(col)}{r + 1}"
    return out


def _grid(book, ws, n, amount, fmt, r0=7, per_row=10, sample_mark=None, label=lambda i: f"#{i + 1}",
          mark_list=(CHECK,), style=True):
    """Squares laid out per_row across: amount cell + mark cell, small label underneath.
    amount(i, r, c) -> value or formula. Returns (amount range, mark range, cell address list)."""
    rows = (n + per_row - 1) // per_row
    addrs = []
    for i in range(n):
        rr, cc = divmod(i, per_row)
        r, c = r0 + rr * 2, 2 + cc * 2
        cell = ws.cell(r, c, amount(i, r, c))
        cell.number_format = fmt
        cell.font = font(11, serif=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = Border(left=THIN, top=THIN, bottom=THIN)
        lab = ws.cell(r + 1, c, label(i))
        lab.font = font(7, color="9A917F")
        lab.alignment = Alignment(horizontal="center")
        book.inp(ws, r, c + 1, sample_mark(i) if sample_mark else None, align="center")
        addrs.append(f"{CL(c)}{r}")
    for rr in range(rows):
        ws.row_dimensions[r0 + rr * 2].height = 26
        ws.row_dimensions[r0 + rr * 2 + 1].height = 12
    last_amt_col, last_mark_col = CL(2 + 2 * (per_row - 1)), CL(3 + 2 * (per_row - 1))
    rN = r0 + rows * 2 - 1
    amts, marks = f"B{r0}:{last_amt_col}{rN}", f"C{r0}:{last_mark_col}{rN}"
    if not style:
        return amts, marks, addrs
    book.dv_list(ws, marks, list(mark_list))
    for i in range(n):
        rr, cc = divmod(i, per_row)
        r, c = r0 + rr * 2, 2 + cc * 2
        for j, mv in enumerate(mark_list):
            color, fill = (MOSS, MOSS_TINT) if j == 0 else (OAK, OAK_TINT)
            book.cf_expr(ws, f"{CL(c)}{r}", f'{CL(c + 1)}{r}="{mv}"', color, fill, True)
    return amts, marks, addrs


def _remainder_formula(addrs, i, target, r0, per_row):
    """Formula for the last square: target minus every other square (keeps the total exact)."""
    rr, cc = divmod(i, per_row)
    r = r0 + rr * 2
    parts = []
    if r > r0:
        parts.append(f"SUM(B{r0}:{CL(2 + 2 * (per_row - 1))}{r - 1})")
    if cc > 0:
        parts.append(f"SUM(B{r}:{CL(2 * cc)}{r})")
    return f"={target}-(" + ("+".join(parts) or "0") + ")"


def _side_widths(ws, per_row, label_w=26, val_w=14):
    for k in range(per_row):
        ws.column_dimensions[CL(2 + 2 * k)].width = 8
        ws.column_dimensions[CL(3 + 2 * k)].width = 4
    pc = 2 + 2 * per_row + 1
    ws.column_dimensions[CL(pc - 1)].width = 3
    ws.column_dimensions[CL(pc)].width = label_w
    ws.column_dimensions[CL(pc + 1)].width = val_w
    return pc


# ---------------------------------------------------------------- weeks / paydays / fixed
def weeks(book, spec, title="Challenge"):
    n, step, d = spec["n"], spec["step"], spec["dir"]
    unit = "Payday" if step == 14 else "Week"
    if d == "Fixed":
        heading = f"{book.region['symbol']}{spec['base']:,.0f} a Week Challenge"
        sub = "The same deposit every week for a year"
    elif d == "Descending":
        heading, sub = "Reverse 52-Week Challenge", "Largest deposit first, one step smaller each week"
    elif step == 14:
        heading, sub = "26-Paycheck Challenge", "A rising deposit on each of 26 biweekly paydays"
    else:
        heading, sub = "52-Week Savings Challenge", "Deposit a little more each week"
    ws = book.sheet(title, heading, sub,
                    desc=f"{n} {unit.lower()}s with the date and deposit for each; mark ✓ when you make it. "
                         f"Deposit = starting amount x {unit.lower()} number"
                         + (" (counting down)" if d == "Descending" else " (the same each week)" if d == "Fixed" else "")
                         + ".", widths=[8, 14, 12, 8, 14, 28, 14], ncols=9)
    book.input_block(ws, 6, 7, [(f"Starting amount ({unit.lower()} 1)" if d != "Descending" else "Step amount",
                                 spec["base"], book.cur),
                                ("Direction", d, None),
                                ("Challenge start", book.anchor, book.date)])
    book.dv_list(ws, "H7", ["Ascending", "Descending", "Fixed"], strict=True)
    book.header(ws, 6, 2, [unit, f"{unit} of", "Deposit", "Done", "Saved to date"])
    for i in range(n):
        r = 7 + i
        book.calc(ws, r, 2, i + 1, align="center")
        book.calc(ws, r, 3, f"=$H$8+{step}*(B{r}-1)", book.date)
        book.calc(ws, r, 4, f'=$H$6*IF($H$7="Descending",{n + 1}-B{r},IF($H$7="Fixed",1,B{r}))', book.cur)
        book.inp(ws, r, 5, CHECK if i < (4 if step == 14 else 9) else None, align="center")
        book.calc(ws, r, 6, f'=SUMIF($E$7:E{r},"{CHECK}",$D$7:D{r})', book.cur)
    rN = 6 + n
    book.dv_list(ws, f"E7:E{rN}", [CHECK])
    book.cf_expr(ws, f"B7:F{rN}", f'$E7="{CHECK}"', MOSS, MOSS_TINT)
    k = _panel_kpis(book, ws, 7, 11, [("Challenge total", f"=SUM(D7:D{rN})", book.cur0),
                                      ("Saved so far", f'=SUMIF(E7:E{rN},"{CHECK}",D7:D{rN})', book.cur0),
                                      (f"{unit}s done", f'=COUNTIF(E7:E{rN},"{CHECK}")&" / {n}"', None)])
    ws.freeze_panes = "A7"
    book.line_chart(ws, "G21", Reference(ws, min_col=2, min_row=7, max_row=rN), [(ws, 6, 6, rN)], "Saved to date",
                    w=12, h=7, colors=[MOSS], numfmt=book.cur0)
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": heading, "py_total": py_total(spec),
            "step": ("Play the challenge", f"Each {unit.lower()}, deposit the amount on {title} and mark it ✓. "
                                           "Change the starting amount or direction at the top right.")}


# ---------------------------------------------------------------- 365-day penny
def penny(book, spec, title="Challenge"):
    rev = spec["dir"] == "Reverse"
    heading = "Reverse 365-Day Penny Challenge" if rev else "365-Day Penny Challenge"
    sub = ("Start at 3.65 and save one cent less each day" if rev else "Save one cent more each day for a year")
    ws = book.sheet(title, heading, sub,
                    desc="All 365 days in five columns: date, deposit and a ✓ box. Deposit = day number x 0.01"
                         + (", counting down from day 365" if rev else "") + ".",
                    widths={}, ncols=31)
    block = 73
    for b in range(5):
        c0 = 2 + b * 5
        for k, w in enumerate([6, 11, 9, 5, 2]):
            ws.column_dimensions[CL(c0 + k)].width = w
        book.header(ws, 6, c0, ["Day", "Date", "Deposit", "Done"], height=24)
    pc = 28
    ws.column_dimensions[CL(pc)].width = 28
    ws.column_dimensions[CL(pc + 1)].width = 14
    P = CL(pc + 1)
    book.input_block(ws, 6, pc, [("Amount per day number", 0.01, book.cur),
                                 ("Order", "Reverse" if rev else "Ascending", None),
                                 ("Challenge start", book.anchor, book.date)])
    book.dv_list(ws, f"{P}7", ["Ascending", "Reverse"], strict=True)
    done_to = 60 if not rev else 21
    for day in range(1, 366):
        b, i = divmod(day - 1, block)
        c0, r = 2 + b * 5, 7 + i
        book.calc(ws, r, c0, day, align="center")
        book.calc(ws, r, c0 + 1, f"=${P}$8+{CL(c0)}{r}-1", "mmm d")
        book.calc(ws, r, c0 + 2, f'=IF(${P}$7="Reverse",366-{CL(c0)}{r},{CL(c0)}{r})*${P}$6', book.cur)
        book.inp(ws, r, c0 + 3, CHECK if day <= done_to else None, align="center")
    last = 6 + block
    for b in range(5):
        c0 = 2 + b * 5
        book.cf_expr(ws, f"{CL(c0)}7:{CL(c0 + 2)}{last}", f'${CL(c0 + 3)}7="{CHECK}"', MOSS, MOSS_TINT)
    amt = [f"{CL(4 + 5 * b)}7:{CL(4 + 5 * b)}{last}" for b in range(5)]
    mk = [f"{CL(5 + 5 * b)}7:{CL(5 + 5 * b)}{last}" for b in range(5)]
    for m in mk:
        book.dv_list(ws, m, [CHECK])
    total = "=" + "+".join(f"SUM({a})" for a in amt)
    saved = "=" + "+".join(f'SUMIF({m},"{CHECK}",{a})' for a, m in zip(amt, mk))
    done = "=(" + "+".join(f'COUNTIF({m},"{CHECK}")' for m in mk) + ')&" / 365"'
    k = _panel_kpis(book, ws, pc, 11, [("Challenge total", total, book.cur), ("Saved so far", saved, book.cur),
                                       ("Days done", done, None),
                                       ("Today's deposit", f'=IF(OR(TODAY()<{P}8,TODAY()>{P}8+364),0,'
                                                          f'IF({P}7="Reverse",366-(TODAY()-{P}8+1),TODAY()-{P}8+1)*{P}6)',
                                        book.cur)])
    ws.freeze_panes = "A7"
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": heading, "py_total": py_total(spec),
            "step": ("Play the challenge", f"Each day, deposit that day's amount from {title} and mark ✓. "
                                           "Any order works: pick a bigger day when you can.")}


# ---------------------------------------------------------------- numbered envelopes
def envelopes(book, spec, title="Challenge"):
    n, kids = spec["n"], spec.get("kids")
    heading = f"{n} Envelope Challenge" + (" for Kids" if kids else "")
    sub = ("Small envelopes sized for an allowance" if kids else "Pick an envelope, deposit its number")
    fmt = book.cur if kids else ('"$"#,##0' if book.region["symbol"] == "$" else book.cur0)
    ws = book.sheet(title, heading, sub,
                    desc=f"{n} numbered envelopes. Envelope n holds n x the amount per number; mark ✓ when it is "
                         "filled.", widths={}, ncols=24)
    pc = _side_widths(ws, 10)
    P = CL(pc + 1)
    rows = [("Amount per envelope number", spec["unit"], book.cur)]
    if kids:
        rows.append(("Saver's name", "Sam", None))
        rows.append(("Weekly allowance", 5, book.cur))
    book.input_block(ws, 6, pc, rows)
    rng = book.rng
    amts, marks, _ = _grid(book, ws, n, lambda i, r, c: f"={i + 1}*${P}$6", fmt, r0=8,
                           sample_mark=lambda i: CHECK if rng.random() < 0.22 else None)
    k = _panel_kpis(book, ws, pc, 9, [("Challenge total", f"=SUM({amts})", book.cur if kids else book.cur0),
                                      ("Saved so far", f'=SUMIF({marks},"{CHECK}",{amts})',
                                       book.cur if kids else book.cur0),
                                      ("Envelopes filled", f'=COUNTIF({marks},"{CHECK}")&" / {n}"', None)])
    book.kpi(ws, 18, pc, "Progress", f"={k['Saved so far']}/{k['Challenge total']}", book.pct0, span=2)
    if kids:
        book.label(ws, 21, pc, "Weeks of allowance to fill them all")
        book.calc(ws, 21, pc + 1, f"=IF({P}8<=0,\"\",ROUNDUP({k['Challenge total']}/{P}8,0))", book.num, bold=True)
        book.label(ws, 22, pc, "Allowance weeks left to finish")
        book.calc(ws, 22, pc + 1, f"=IF({P}8<=0,\"\",ROUNDUP(({k['Challenge total']}-{k['Saved so far']})/{P}8,0))",
                  book.num)
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": heading, "py_total": py_total(spec),
            "step": ("Play the challenge", f"Pick any envelope on {title}, deposit its amount and mark it ✓"
                                           + (" (a grown-up can help count)." if kids else "."))}


# ---------------------------------------------------------------- mixed-amount grids (10K, 5K, vacation, EF)
def grid(book, spec, title="Challenge"):
    n, theme = spec["n"], spec.get("theme")
    sym = book.region["symbol"]
    ws = book.sheet(title, "", "", widths={}, ncols=24)  # heading set below
    pc = _side_widths(ws, 10)
    P = CL(pc + 1)
    if theme == "emergency":
        heading, sub = "Emergency Fund Challenge", "Fill squares until one month of essentials is saved"
        book.section(ws, 6, pc, "One month of essentials", 2)
        for i, (lab, amt) in enumerate(EF_COSTS):
            book.label(ws, 7 + i, pc, lab)
            book.inp(ws, 7 + i, pc + 1, amt, book.cur0)
        tr = 7 + len(EF_COSTS)
        book.label(ws, tr, pc, "Target (one month)", bold=True)
        book.total(ws, tr, pc + 1, f"=SUM({P}7:{P}{tr - 1})", book.cur0)
        target, kr = f"${P}${tr}", tr + 2
        desc = (f"{n} squares of mixed amounts that add up exactly to one month of essential costs (listed on the "
                "right). Mark ✓ as you save each one.")
    elif theme == "vacation":
        heading, sub = "Vacation Savings Grid", "Squares that add up to the trip, with a countdown to departure"
        book.input_block(ws, 6, pc, [("Trip cost (target)", spec["target"], book.cur0),
                                     ("Departure date", dt.date(book.anchor.year, 7, 15), book.date)])
        book.label(ws, 8, pc, "Days to departure")
        book.calc(ws, 8, pc + 1, f"=MAX(0,{P}7-TODAY())", book.num)
        book.label(ws, 9, pc, "Needed per week from today")
        target, kr = f"${P}$6", 11
        desc = (f"{n} squares of mixed amounts that add up exactly to the trip cost, a countdown to the departure "
                "date and the weekly amount still needed. Mark ✓ as you save each one.")
    else:
        tgt = spec["target"]
        label = f"{tgt // 1000}K" if tgt % 1000 == 0 else f"{tgt:,}"
        heading, sub = f"{label} Savings Challenge", f"{n} squares of mixed amounts that add up to {sym}{tgt:,}"
        book.input_block(ws, 6, pc, [("Target", tgt, book.cur0)])
        target, kr = f"${P}$6", 8
        desc = (f"{n} squares of mixed amounts that add up exactly to the {sym}{tgt:,} target (change the target "
                "and every square rescales). Mark ✓ as you save each one.")
    ws.cell(2, 2).value = heading
    ws.cell(3, 2).value = sub
    book.notes.append((title, desc))
    py_t = py_total(spec)
    units = 400 if n == 100 and py_t >= 10000 else 200 if n == 100 else 120 if n == 50 else 4 * n
    w = weights(book, n, units)
    rng = book.rng
    addrs = []

    def amount(i, r, c):
        if i == n - 1:
            return _remainder_formula(addrs, i, target, 7, 10)
        return f"=ROUND({target}*{w[i]}/{units},2)"
    fmt = book.cur if theme == "emergency" else ('"$"#,##0' if sym == "$" else book.cur0)
    amts, marks, addrs[:] = _grid(book, ws, n, amount, fmt, r0=7,
                                  sample_mark=lambda i: CHECK if rng.random() < 0.18 else None)
    k = _panel_kpis(book, ws, pc, kr, [("Challenge total", f"=SUM({amts})", book.cur0),
                                       ("Saved so far", f'=SUMIF({marks},"{CHECK}",{amts})', book.cur0),
                                       ("Squares filled", f'=COUNTIF({marks},"{CHECK}")&" / {n}"', None),
                                       ("Still to save", f"=MAX(0,{target}-{CL(pc)}{kr + 4})", book.cur0)])
    if theme == "vacation":
        book.calc(ws, 9, pc + 1, f"=IF({P}8<=0,0,{CL(pc)}{kr + 10}/MAX(1,{P}8/7))", book.cur0)
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": heading, "py_total": py_t,
            "step": ("Play the challenge", f"Each time you save, pick a square on {title} with that amount and "
                                           "mark it ✓. The squares always add up to the target.")}


# ---------------------------------------------------------------- couples grid
def couples(book, spec, title="Challenge"):
    n, tgt = spec["n"], spec["target"]
    ws = book.sheet(title, "Couples Savings Challenge Grid", "One shared grid, two savers, a running total each",
                    desc=f"{n} squares of mixed amounts that add up to the shared target. Each saver claims a square by "
                         "picking their name in the box beside it; totals per person and together.",
                    widths={}, ncols=24)
    pc = _side_widths(ws, 10)
    P = CL(pc + 1)
    book.input_block(ws, 6, pc, [("Saver 1", "Alex", None), ("Saver 2", "Jordan", None),
                                 ("Shared target", tgt, book.cur0)])
    w = weights(book, n, 200)
    rng = book.rng
    target = f"${P}$8"

    def amount(i, r, c):
        if i == n - 1:
            return _remainder_formula([], i, target, 8, 10)
        return f"=ROUND({target}*{w[i]}/200,2)"

    def mark(i):
        x = rng.random()
        return "Alex" if x < 0.13 else "Jordan" if x < 0.24 else None
    amts, marks, _ = _grid(book, ws, n, amount, '"$"#,##0' if book.region["symbol"] == "$" else book.cur0, r0=8,
                           sample_mark=mark, style=False)
    # names come from the two input cells, so renaming a saver updates the dropdown and the totals
    book.dv_list(ws, marks, f"${P}$6:${P}$7")
    for i in range(n):
        rr, cc = divmod(i, 10)
        r, c = 8 + rr * 2, 2 + cc * 2
        book.cf_expr(ws, f"{CL(c)}{r}", f'AND({CL(c + 1)}{r}<>"",{CL(c + 1)}{r}=${P}$6)', MOSS, MOSS_TINT, True)
        book.cf_expr(ws, f"{CL(c)}{r}", f'AND({CL(c + 1)}{r}<>"",{CL(c + 1)}{r}=${P}$7)', OAK, OAK_TINT, True)
    k = _panel_kpis(book, ws, pc, 10, [("Challenge total", f"=SUM({amts})", book.cur0),
                                       ("Saver 1 so far", f"=SUMIF({marks},{P}6,{amts})", book.cur0),
                                       ("Saver 2 so far", f"=SUMIF({marks},{P}7,{amts})", book.cur0),
                                       ("Saved together", f"={CL(pc)}14+{CL(pc)}17", book.cur0)])
    book.kpi(ws, 22, pc, "Progress", f"={CL(pc)}20/{CL(pc)}11", book.pct0, span=2)
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved together"]),
            "label": "Couples Savings Challenge Grid", "py_total": py_total(spec),
            "step": ("Play the challenge", f"Type both names at the top right of {title}. When either of you saves, "
                                           "pick that square and choose your name: each person's total updates.")}


# ---------------------------------------------------------------- 12 months
def months(book, spec, title="Challenge"):
    ws = book.sheet(title, "12-Month Savings Challenge", "A yearly target split into 12 monthly deposits",
                    desc="Your yearly target split into 12 equal monthly deposits, with the amount you actually "
                         "deposited and a ✓ for each month.", widths=[8, 12, 14, 14, 8, 14, 3, 26, 14], ncols=10)
    book.input_block(ws, 6, 9, [("Yearly target", spec["target"], book.cur0), ("First month", book.anchor, book.month)])
    book.header(ws, 6, 2, ["Month", "Date", "Planned", "Deposited", "Done", "Saved to date"])
    for i in range(12):
        r = 7 + i
        book.calc(ws, r, 2, i + 1, align="center")
        book.calc(ws, r, 3, f"=EDATE($J$7,B{r}-1)", book.month)
        book.calc(ws, r, 4, f"=ROUND($J$6/12,2)" if i < 11 else "=$J$6-SUM(D7:D17)", book.cur)
        book.inp(ws, r, 5, spec["target"] / 12 if i < 2 else None, book.cur)
        book.inp(ws, r, 6, CHECK if i < 2 else None, align="center")
        book.calc(ws, r, 7, f"=SUM($E$7:E{r})", book.cur)
    book.dv_list(ws, "F7:F18", [CHECK])
    book.cf_expr(ws, "B7:G18", f'$F7="{CHECK}"', MOSS, MOSS_TINT)
    book.cf_expr(ws, "E7:E18", 'AND(E7<>"",E7<D7)', CLAY, CLAY_TINT, True)
    k = _panel_kpis(book, ws, 9, 10, [("Challenge total", "=SUM(D7:D18)", book.cur0),
                                      ("Saved so far", "=SUM(E7:E18)", book.cur0),
                                      ("Months done", f'=COUNTIF(F7:F18,"{CHECK}")&" / 12"', None)])
    book.note(ws, 20, 2, "Clay deposit = less than planned that month.")
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": "12-Month Savings Challenge", "py_total": py_total(spec),
            "step": ("Play the challenge", f"Each month, type what you deposited on {title} and mark ✓.")}


# ---------------------------------------------------------------- N days with actions
def days(book, spec, title="Challenge"):
    n, tgt = spec["n"], spec["target"]
    sym = book.region["symbol"]
    heading = f"{sym}{tgt:,} in {n} Days Challenge"
    ws = book.sheet(title, heading, f"A daily action and deposit; the {n} deposits add up to {sym}{tgt:,}",
                    desc=f"{n} days, each with an action idea (edit them) and a deposit; the deposits add up exactly "
                         "to the target. Mark ✓ each day.", widths=[7, 12, 36, 12, 8, 14, 3, 26, 14], ncols=10)
    book.input_block(ws, 6, 9, [("Target", tgt, book.cur0), ("Day 1", book.anchor, book.date)])
    book.header(ws, 6, 2, ["Day", "Date", "Action", "Deposit", "Done", "Saved to date"])
    units = 200
    w = weights(book, n, units, lo=2, hi=16)
    rN = 6 + n
    for i in range(n):
        r = 7 + i
        book.calc(ws, r, 2, i + 1, align="center")
        book.calc(ws, r, 3, f"=$J$7+B{r}-1", book.date)
        book.inp(ws, r, 4, DAY_ACTIONS[i % len(DAY_ACTIONS)])
        book.calc(ws, r, 5, f"=ROUND($J$6*{w[i]}/{units},2)" if i < n - 1 else f"=$J$6-SUM(E7:E{r - 1})", book.cur)
        book.inp(ws, r, 6, CHECK if i < 6 else None, align="center")
        book.calc(ws, r, 7, f'=SUMIF($F$7:F{r},"{CHECK}",$E$7:E{r})', book.cur)
    book.dv_list(ws, f"F7:F{rN}", [CHECK])
    book.cf_expr(ws, f"B7:G{rN}", f'$F7="{CHECK}"', MOSS, MOSS_TINT)
    k = _panel_kpis(book, ws, 9, 10, [("Challenge total", f"=SUM(E7:E{rN})", book.cur0),
                                      ("Saved so far", f'=SUMIF(F7:F{rN},"{CHECK}",E7:E{rN})', book.cur0),
                                      ("Days done", f'=COUNTIF(F7:F{rN},"{CHECK}")&" / {n}"', None)])
    ws.freeze_panes = "A7"
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": heading, "py_total": py_total(spec),
            "step": ("Play the challenge", f"Each day, do that day's action on {title}, deposit the amount and "
                                           "mark ✓. Rewrite any action that doesn't suit you.")}


# ---------------------------------------------------------------- holiday countdown
def countdown(book, spec, title="Challenge"):
    ws = book.sheet(title, "Christmas Countdown Challenge", "Holiday costs spread over the weeks you have left",
                    desc="List holiday costs, set a save-by date, and the sheet splits the total into equal weekly "
                         "deposits up to that date. Mark ✓ each week.", widths=[8, 14, 12, 8, 14, 28, 14],
                    ncols=9)
    book.header(ws, 6, 7, ["Holiday cost", "Amount"])
    for i in range(6):
        r = 7 + i
        lab, amt = XMAS_COSTS[i] if i < len(XMAS_COSTS) else (None, None)
        book.inp(ws, r, 7, lab)
        book.inp(ws, r, 8, amt, book.cur0)
    book.label(ws, 13, 7, "Holiday total (target)", bold=True)
    book.total(ws, 13, 8, "=SUM(H7:H12)", book.cur0)
    book.input_block(ws, 14, 7, [("Start saving", book.anchor, book.date),
                                 ("Save by", dt.date(book.anchor.year, 12, 1), book.date)])
    book.label(ws, 16, 7, "Weeks to save")
    book.calc(ws, 16, 8, "=MAX(1,INT((H15-H14)/7))", book.num)
    book.label(ws, 17, 7, "Weekly deposit")
    book.calc(ws, 17, 8, "=ROUND(H13/H16,2)", book.cur, bold=True)
    book.header(ws, 6, 2, ["Week", "Week of", "Deposit", "Done", "Saved to date"])
    for i in range(52):
        r = 7 + i
        book.calc(ws, r, 2, i + 1, align="center")
        book.calc(ws, r, 3, f'=IF(B{r}>$H$16,"",$H$14+7*(B{r}-1))', book.date)
        book.calc(ws, r, 4, f'=IF(B{r}>$H$16,"",IF(B{r}=$H$16,$H$13-$H$17*($H$16-1),$H$17))', book.cur)
        book.inp(ws, r, 5, CHECK if i < 8 else None, align="center")
        book.calc(ws, r, 6, f'=IF(C{r}="","",SUMIF($E$7:E{r},"{CHECK}",$D$7:D{r}))', book.cur)
    book.dv_list(ws, "E7:E58", [CHECK])
    book.cf_expr(ws, "B7:F58", f'$E7="{CHECK}"', MOSS, MOSS_TINT)
    k = _panel_kpis(book, ws, 7, 19, [("Challenge total", "=SUM(D7:D58)", book.cur0),
                                      ("Saved so far", f'=SUMIF(E7:E58,"{CHECK}",D7:D58)', book.cur0),
                                      ("Weeks done", f'=COUNTIF(E7:E58,"{CHECK}")&" / "&H16', None)])
    ws.freeze_panes = "A7"
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": "Christmas Countdown Challenge", "py_total": py_total(spec),
            "step": ("Play the challenge", f"List your holiday costs on {title} and set the save-by date; deposit "
                                           "the weekly amount and mark ✓.")}


# ---------------------------------------------------------------- savings rate +1 point a month
def pct(book, spec, title="Challenge"):
    ws = book.sheet(title, "Save 1% More Challenge", "Your savings rate goes up one point each month",
                    desc="Monthly take-home pay and a starting savings rate; the rate rises by one percentage point "
                         "each month and the sheet shows each month's deposit. Mark ✓ when saved.",
                    widths=[8, 12, 12, 14, 8, 14, 3, 28, 14], ncols=10)
    book.input_block(ws, 6, 9, [("Monthly take-home pay", PCT["pay"], book.cur0),
                                ("Starting savings rate", PCT["start"], "0%"),
                                ("Increase each month", PCT["step"], "0%"),
                                ("First month", book.anchor, book.month)])
    book.header(ws, 6, 2, ["Month", "Date", "Savings rate", "Deposit", "Done", "Saved to date"])
    for i in range(12):
        r = 7 + i
        book.calc(ws, r, 2, i + 1, align="center")
        book.calc(ws, r, 3, f"=EDATE($J$9,B{r}-1)", book.month)
        book.calc(ws, r, 4, f"=$J$7+$J$8*(B{r}-1)", "0%", align="center")
        book.calc(ws, r, 5, f"=ROUND($J$6*D{r},2)", book.cur)
        book.inp(ws, r, 6, CHECK if i < 2 else None, align="center")
        book.calc(ws, r, 7, f'=SUMIF($F$7:F{r},"{CHECK}",$E$7:E{r})', book.cur)
    book.dv_list(ws, "F7:F18", [CHECK])
    book.cf_expr(ws, "B7:G18", f'$F7="{CHECK}"', MOSS, MOSS_TINT)
    k = _panel_kpis(book, ws, 9, 12, [("Challenge total", "=SUM(E7:E18)", book.cur0),
                                      ("Saved so far", f'=SUMIF(F7:F18,"{CHECK}",E7:E18)', book.cur0),
                                      ("Rate in month 12", "=D18", "0%")])
    return {"title": title, "total": _ref(title, k["Challenge total"]), "saved": _ref(title, k["Saved so far"]),
            "label": "Save 1% More Challenge", "py_total": py_total(spec),
            "step": ("Play the challenge", f"Enter your take-home pay on {title}; each month save the amount shown "
                                           "(one point more than last month) and mark ✓.")}


# ---------------------------------------------------------------- round-ups
def roundup(book, spec, title="Challenge"):
    ws = book.sheet(title, "Round-Up Savings Challenge", "Round every purchase up and save the change",
                    desc="Log purchases; each one is rounded up to the next whole dollar (or the step you choose) and "
                         "the difference is the amount to move to savings. Mark ✓ once moved.",
                    widths=[13, 24, 12, 12, 9, 3, 28, 14], ncols=9)
    book.input_block(ws, 6, 8, [("Round up to the next", 1, book.cur0)])
    ws.column_dimensions["H"].width = 28
    ws.column_dimensions["I"].width = 14
    book.header(ws, 6, 2, ["Date", "Purchase", "Amount", "Round-up", "Moved"])
    N = 200
    for i in range(N):
        r = 7 + i
        s = ROUNDUP_SAMPLE[i] if i < len(ROUNDUP_SAMPLE) else None
        book.inp(ws, r, 2, book.anchor + dt.timedelta(days=i * 2) if s else None, book.date)
        book.inp(ws, r, 3, s[0] if s else None)
        book.inp(ws, r, 4, s[1] if s else None, book.cur)
        book.calc(ws, r, 5, f'=IF(D{r}="","",ROUND(CEILING(D{r},$I$6)-D{r},2))', book.cur)
        book.inp(ws, r, 6, CHECK if s and i < 8 else None, align="center")
    rN = 6 + N
    book.dv_list(ws, f"F7:F{rN}", [CHECK])
    book.dv_number(ws, f"D7:D{rN}")
    book.cf_expr(ws, f"B7:F{rN}", f'$F7="{CHECK}"', MOSS, MOSS_TINT)
    k = _panel_kpis(book, ws, 8, 8, [("Purchases logged", f"=COUNT(D7:D{rN})", book.num),
                                     ("Spare change total", f"=SUM(E7:E{rN})", book.cur),
                                     ("Moved to savings", f'=SUMIF(F7:F{rN},"{CHECK}",E7:E{rN})', book.cur),
                                     ("Waiting to move", f"=H12-H15", book.cur)])
    ws.freeze_panes = "A7"
    return {"title": title, "total": None, "saved": _ref(title, k["Moved to savings"]),
            "label": "Round-Up Savings Challenge", "py_total": None,
            "step": ("Play the challenge", f"Log each purchase on {title}; move the round-up total to savings "
                                           "and mark those rows ✓.")}


# ---------------------------------------------------------------- no-spend month
def nospend(book, spec, title="Challenge"):
    rng = book.rng
    ws = book.sheet(title, "No-Spend Challenge", "Mark each day you spend nothing extra",
                    desc="A month calendar: ✓ for a no-spend day, ✗ if you spent.", widths=[14] * 7 + [3, 26, 14],
                    ncols=10)
    book.input_block(ws, 6, 9, [("Challenge month", book.anchor, book.month), ("Typical daily spend", 35, book.cur)])
    days_ = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    book.header(ws, 8, 2, days_, height=20)
    for w in range(6):
        for d in range(7):
            r, c = 9 + w * 2, 2 + d
            off = w * 7 + d
            cell = ws.cell(r, c, f'=IF(MONTH($J$6-WEEKDAY($J$6)+1+{off})=MONTH($J$6),'
                                 f'$J$6-WEEKDAY($J$6)+1+{off},"")')
            cell.number_format = "d"
            cell.font = font(9, color=OAK)
            cell.alignment = Alignment(horizontal="left", vertical="top", indent=1)
            mark = None
            a0 = book.anchor.replace(day=1)
            first_sun = a0 - dt.timedelta(days=(a0.weekday() + 1) % 7)
            day = first_sun + dt.timedelta(days=off)
            if day.month == a0.month and day.day <= 20:
                mark = CHECK if rng.random() < 0.7 else "✗"
            book.inp(ws, r + 1, c, mark, align="center")
            ws.cell(r + 1, c).font = font(16, serif=True)
        ws.row_dimensions[9 + w * 2].height = 16
        ws.row_dimensions[10 + w * 2].height = 30
    g = "B10:H20"
    book.cf_expr(ws, "B9:H20", f'B9="{CHECK}"', MOSS, MOSS_TINT, True)
    book.cf_expr(ws, "B9:H20", 'B9="✗"', CLAY, CLAY_TINT, True)
    book.dv_list(ws, "B10:H20", [CHECK, "✗"])
    book.kpi(ws, 9, 9, "No-spend days", f'=COUNTIF({g},"{CHECK}")', book.num)
    book.kpi(ws, 12, 9, "Spend days", f'=COUNTIF({g},"✗")', book.num)
    book.kpi(ws, 15, 9, "Estimated saved", "=I10*J7", book.cur0)
    book.kpi(ws, 18, 9, "Success rate", '=IF(I10+I13=0,0,I10/(I10+I13))', book.pct0)
    book.header(ws, 23, 2, ["Month", "No-spend days", "Saved"])
    for m in range(12):
        r = 24 + m
        book.calc(ws, r, 2, f"=DATE(YEAR($J$6),{m + 1},1)", book.month)
        book.inp(ws, r, 3, (rng.randint(8, 18) if m < 1 else None), book.num)
        book.calc(ws, r, 4, f'=IF(C{r}="","",C{r}*$J$7)', book.cur0)
    book.total(ws, 36, 2, "Year")
    book.total(ws, 36, 3, "=SUM(C24:C35)", book.num)
    book.total(ws, 36, 4, "=SUM(D24:D35)", book.cur0)
    book.bar_chart(ws, "F23", Reference(ws, min_col=2, min_row=24, max_row=35), [(ws, 3, 23, 35)],
                   "No-spend days by month", w=14, h=7, colors=[MOSS])
    book.note(ws, 22, 2, "Copy each month's total from the calendar into this table.")
    return {"title": title, "total": None, "saved": _ref(title, "I16"), "label": "No-Spend Challenge",
            "py_total": None,
            "step": ("Play the challenge", f"Mark each day on {title}: ✓ for a no-spend day, ✗ if you spent.")}


# ---------------------------------------------------------------- no-spend weekends
def weekends(book, spec, title="Challenge"):
    rng = book.rng
    ws = book.sheet(title, "No-Spend Weekends", "Saturday and Sunday, marked separately, for a year",
                    desc="52 weekends: mark Saturday and Sunday ✓ (no extra spending) or ✗; counts no-spend days, "
                         "full no-spend weekends and the money kept at your typical weekend-day spend.",
                    widths=[8, 14, 10, 10, 12, 14, 3, 28, 14], ncols=10)
    first_sat = book.anchor + dt.timedelta(days=(5 - book.anchor.weekday()) % 7)
    book.input_block(ws, 6, 9, [("First Saturday", first_sat, book.date), ("Typical spend per weekend day", 60, book.cur0)])
    book.header(ws, 6, 2, ["Weekend", "Saturday", "Sat", "Sun", "No-spend days", "Kept"])
    for i in range(52):
        r = 7 + i
        book.calc(ws, r, 2, i + 1, align="center")
        book.calc(ws, r, 3, f"=$J$6+7*(B{r}-1)", "mmm d")
        sa = su = None
        if i < 10:
            sa = CHECK if rng.random() < 0.75 else "✗"
            su = CHECK if rng.random() < 0.6 else "✗"
        book.inp(ws, r, 4, sa, align="center")
        book.inp(ws, r, 5, su, align="center")
        book.calc(ws, r, 6, f'=COUNTIF(D{r}:E{r},"{CHECK}")', book.num, align="center")
        book.calc(ws, r, 7, f"=F{r}*$J$7", book.cur0)
    book.dv_list(ws, "D7:E58", [CHECK, "✗"])
    book.cf_expr(ws, "D7:E58", f'D7="{CHECK}"', MOSS, MOSS_TINT, True)
    book.cf_expr(ws, "D7:E58", 'D7="✗"', CLAY, CLAY_TINT, True)
    k = _panel_kpis(book, ws, 9, 9, [("No-spend days", f'=COUNTIF(D7:E58,"{CHECK}")', book.num),
                                     ("Full no-spend weekends", f'=COUNTIFS(D7:D58,"{CHECK}",E7:E58,"{CHECK}")', book.num),
                                     ("Estimated kept", "=SUM(G7:G58)", book.cur0),
                                     ("Success rate", f'=IF(COUNTA(D7:E58)=0,0,I10/COUNTA(D7:E58))', book.pct0)])
    ws.freeze_panes = "A7"
    return {"title": title, "total": None, "saved": _ref(title, k["Estimated kept"]), "label": "No-Spend Weekends",
            "py_total": None,
            "step": ("Play the challenge", f"Each weekend on {title}, mark Saturday and Sunday ✓ or ✗.")}


BUILD = {"weeks": weeks, "penny": penny, "envelopes": envelopes, "grid": grid, "couples": couples,
         "months": months, "days": days, "countdown": countdown, "pct": pct, "roundup": roundup,
         "nospend": nospend, "weekends": weekends}

PACK = [("52-Week", {"kind": "weeks", "n": 52, "step": 7, "base": 1.0, "dir": "Ascending"}),
        ("26-Paycheck", {"kind": "weeks", "n": 26, "step": 14, "base": 10.0, "dir": "Ascending"}),
        ("100 Envelope", {"kind": "envelopes", "n": 100, "unit": 1}),
        ("No-Spend Month", {"kind": "nospend"}),
        ("365-Day Penny", {"kind": "penny", "dir": "Ascending"})]


def pack_specs():
    return PACK


def build(book, spec):
    if spec["kind"] != "pack":
        return [BUILD[spec["kind"]](book, spec)]
    out = [BUILD[s["kind"]](book, s, title=t) for t, s in PACK]
    T = "Pack Total"
    ws = book.sheet(T, "Savings Challenge Pack", "All five challenges and one combined total",
                    desc="Each challenge's total and what you have saved on it, plus the combined total across the pack.",
                    widths=[24, 16, 16, 12], ncols=6)
    book.header(ws, 6, 2, ["Challenge", "Challenge total", "Saved so far", "Progress"])
    for i, o in enumerate(out):
        r = 7 + i
        book.calc(ws, r, 2, o["title"])
        book.calc(ws, r, 3, f"={o['total']}" if o["total"] else "—", book.cur0, align="right")
        book.calc(ws, r, 4, f"={o['saved']}", book.cur0)
        book.calc(ws, r, 5, f'=IF(ISNUMBER(C{r}),D{r}/C{r},"")', book.pct0, align="center")
    book.label(ws, 12, 2, "Combined", bold=True)
    book.total(ws, 12, 3, "=SUM(C7:C11)", book.cur0)
    book.total(ws, 12, 4, "=SUM(D7:D11)", book.cur0)
    book.total(ws, 12, 5, "=IF(C12=0,0,D12/C12)", book.pct0)
    book.note(ws, 13, 2, "No-Spend Month has no fixed total; its 'saved' figure is the estimate from your typical "
                         "daily spend.")
    book.kpi(ws, 15, 2, "Combined saved", "=D12", book.cur0)
    book.kpi(ws, 15, 4, "Combined challenge total", "=C12", book.cur0)
    out.append({"title": T, "total": None, "saved": None, "label": "Pack Total", "py_total": None,
                "step": ("Play the challenges", "Pick any of the five challenge sheets, deposit and mark ✓; Pack "
                                                "Total adds them up.")})
    return out
