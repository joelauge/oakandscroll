"""Read each workbook and extract: sheets, Start Here text, main sheet, feature blocks with real formulas."""
import openpyxl, re, json, sys
from openpyxl.utils import get_column_letter as L
from common import *

def _qt(expl):
    return dict(sheet='Quarterly Tax', r1=6, r2=11, c1=5, c2=13, hl=[7, 9, 10, 11], header='Tax to set aside, by quarter', cell='I7', explain=expl)
QT_GEN = "Each quarter: profit from the P&L, contributions on year-to-date profit and income tax at your rate, with payments made and what is still to pay."
FEAT = {
 'emergency-fund-tracker': [dict(sheet='Fund Size', r1=6, r2=19, c1=2, c2=6, hl=[14, 5, 14, 6], header='Your emergency fund target', cell='F14',
                                 explain="Essential costs per month times the months of cover you choose; the result becomes your goal's target."),
                            ('Goals', 'M9')],
 'rrsp-vs-tfsa-calculator': [dict(sheet='Calculator', r1=6, r2=17, c1=5, c2=6, hl=[13, 5, 17, 6], header='RRSP route vs TFSA route, after tax', cell='F15',
                                  explain="Both routes start from the same after-tax cash. It compares what each is worth after tax at withdrawal, and the retirement tax rate where they break even."),
                             ('Projection', 'C7')],
 'retirement-savings-projection-us': [dict(sheet='Calculator', r1=6, r2=17, c1=5, c2=6, hl=[16, 5, 17, 6], header='Income gap', cell='F16',
                                           explain="Income your accounts can provide after tax, plus benefits, compared with your target; the last line is the extra yearly saving that closes the gap."),
                                      ('Accounts', 'H7')],
 'retirement-savings-projection-canada': [dict(sheet='Calculator', r1=6, r2=17, c1=5, c2=6, hl=[16, 5, 17, 6], header='Income gap', cell='F16',
                                               explain="Income your accounts can provide after tax, plus benefits, compared with your target; the last line is the extra yearly saving that closes the gap."),
                                          ('Accounts', 'H7')],
 'freelancer-tax-set-aside-us': [('P&L', 'C10'), _qt("Each quarter: profit from the P&L, self-employment tax on year-to-date profit and income tax at your rate, with the due date and what is still to pay.")],
 'self-employed-tax-set-aside-canada': [('P&L', 'C10'), _qt("Each quarter: profit from the P&L, CPP (both halves) on year-to-date profit and income tax at your rate, with instalments paid and what is still to pay.")],
 'etsy-seller-profit-tracker': [('P&L', 'C10'), _qt(QT_GEN)],
 'side-hustle-income-tracker': [('P&L', 'C10'), _qt(QT_GEN)],
 'gig-driver-mileage-expense-tracker': [('P&L', 'C33'), _qt(QT_GEN)],
 'small-business-bookkeeping': [('P&L', 'C10'), _qt(QT_GEN)],
 'rental-property-tracker': [('P&L', 'C10'), _qt(QT_GEN)],
 'house-down-payment-savings-planner': [dict(sheet='Home Target', r1=6, r2=13, c1=2, c2=3, hl=[11, 2, 13, 3], header='Total cash needed', cell='C13',
                                             explain="Down payment and closing costs worked out from the home price and the percentages you enter; Goals uses them as targets."),
                                        ('Goals', 'M9')],
 'couples-budget': [dict(sheet='Split', r1=6, r2=15, c1=2, c2=6, hl=[12, 5, 15, 6], header='Who owes whom', cell='F14',
                          explain="Shared spending for the month, what each partner paid, each one's share under your split, and who owes whom."), ('Transactions', 'K8')],
 'single-income-family-budget': [('Priorities', 'G10'), ('Safety Net', 'C16')],
 'irregular-income-budget': [('Income Plan', 'I7'), ('Income Plan', 'C15')],
 'parental-leave-budget-canada': [dict(sheet='Leave Plan', r1=21, r2=33, c1=5, c2=13, hl=[22, 12, 33, 12], header='Income during leave, month by month', cell='F22', explain="Each month: leave income, any top-up, tax, other household income and spending, with the surplus or shortfall and a running total."), ('Priorities', 'G10')],
 'parental-leave-budget-us': [dict(sheet='Leave Plan', r1=22, r2=34, c1=5, c2=13, hl=[23, 12, 34, 12], header='Income during leave, month by month', cell='F23', explain="Each month: leave income, any top-up, tax, other household income and spending, with the surplus or shortfall and a running total."), ('Priorities', 'G10')],
 'cross-border-cad-usd-budget': [('Transactions', 'J7'), ('Rates', 'F7')],
 'car-lease-vs-buy-calculator': [('Calculator', 'H11'), ('Calculator', 'G10')],
 'debt-consolidation-calculator': [('Calculator', 'F8'), dict(sheet='Calculator', r1=19, r2=27, c1=2, c2=9, hl=[26, 2, 26, 8], header='Verdict', cell='C26',
                                  explain="Payment, debt-free date and interest plus fees side by side, with a plain-language verdict.")],
 'resp-cesg-planner': [('Calculator', 'F11'), dict(sheet='Plan', r1=6, r2=18, c1=2, c2=9, hl=[7, 6, 18, 6], header='CESG Paid', cell='F7')],
 'mortgage-amortization-calculator': [('Calculator', 'E40'), dict(sheet='Calculator', r1=6, r2=14, c1=2, c2=6, hl=[13, 5, 14, 6], header='Interest saved by paying extra', cell='F14', explain="Interest with no extra payments minus the interest with your extra payment each period.")],
 'mortgage-prepayment-calculator-canada': [('Calculator', 'E40'), dict(sheet='Calculator', r1=6, r2=14, c1=2, c2=6, hl=[13, 5, 14, 6], header='Interest saved by paying extra', cell='F14', explain="Interest with no extra payments minus the interest with your extra payment each period.")],
 'student-loan-payoff-planner': [('Calculator', 'F15'), ('Income-Driven', 'G7')],
}
EXPLAIN = {
 'biweekly-paycheck-budget': {1: "Each bill is matched to the paycheck that lands before its due date."},
 'semi-monthly-paycheck-budget': {1: "Each bill is matched to the paycheck that lands before its due date."},
 'couples-budget': {0: "Shared spending each month, what each partner paid, each one's share under your split, and who owes whom.",
                    1: "Each shared cost is split by the default rule (50/50, by income or custom) or the rule you pick on that line."},
 'single-income-family-budget': {0: "Income is assigned to categories in the order you rank them; each line reads Funded, Partly funded or Not funded.",
                                 1: "Months until the emergency fund reaches its target at the monthly amount you set."},
 'irregular-income-budget': {0: "Each month reads Short, Building or Buffer full as extra income fills the buffer.",
                             1: "Your baseline: the lowest, average or median month you logged, whichever you choose."},
 'parental-leave-budget-canada': {0: "Leave income for each month, spread across the calendar days of each benefit phase.",
                                  1: "Income is assigned to categories in the order you rank them; each line reads Funded, Partly funded or Not funded."},
 'parental-leave-budget-us': {0: "Leave income for each month, spread across the calendar days of each paid-leave phase.",
                              1: "Income is assigned to categories in the order you rank them; each line reads Funded, Partly funded or Not funded."},
 'cross-border-cad-usd-budget': {0: "Each foreign-currency line uses the latest rate on or before its date from the Rates sheet.",
                                 1: "Spending by currency, in the original currency and converted to your home currency."},
 'car-lease-vs-buy-calculator': {0: "What you would still owe on the loan at the end of the comparison, from the rate, term and amount financed.",
                                 1: "The buyout price plus sales tax, counted only when the lease ends inside your horizon."},
 'debt-consolidation-calculator': {0: "Months left on each current debt at today's payment, or Never if the payment does not cover the interest.",
                                   1: "A plain-language verdict from the payment, debt-free date and interest plus fees."},
 'resp-cesg-planner': {0: "Grant room you have not used yet, carried forward from earlier years.",
                       1: "CESG for the year: your contribution times the grant rate, capped by the room available and the lifetime limit."},
 'student-loan-payoff-planner': {0: "Names the plan with the lowest total cost once any tax on forgiveness is included.",
                                 1: "Each year's income-driven payment from your income, the protected amount and the payment %, capped at the standard payment if you choose."},
 'portfolio-rebalancing-calculator': {0: "The buy (+) or sell (-) amount for each holding, from the full rebalance or the new-cash-only plan you choose."},
 'retirement-savings-projection-us': {1: "Each account's balance at retirement, from today's balance, your contributions, employer match, salary growth and return."},
 'retirement-savings-projection-canada': {1: "Each account's balance at retirement, from today's balance, your contributions, employer match, salary growth and return."},
}
HEADER = {('student-loan-payoff-planner', 'F15'): 'Lowest total cost', ('debt-consolidation-calculator', 'C26'): 'Verdict',
          ('couples-budget', 'K8'): 'Partner A share %', ('cross-border-cad-usd-budget', 'J7'): 'Rate used',
          ('car-lease-vs-buy-calculator', 'H11'): 'Loan balance still owed at the end', ('car-lease-vs-buy-calculator', 'G10'): 'Lease and buy out: buyout price'}
MAIN_PREF = ['Dashboard','Summary','Calculator','Savings Rate','Weekly Check-in','Projection','Cash Flow Plan','Calendar','Limits','Budget','Balances','Holdings','Debts']

def start_here(ws):
    out = {'title': ws['B5'].value, 'summary': ws['B6'].value, 'steps': [], 'inside': [], 'know': {}}
    sec = None
    for row in ws.iter_rows(min_row=7):
        v = {c.column_letter: c.value for c in row if c.value not in (None, '')}
        if not v: continue
        if 'B' in v and isinstance(v['B'], str) and len(v) == 1:
            sec = v['B']; continue
        if sec and sec.startswith('How to use') and 'C' in v:
            out['steps'].append({'title': v['C'], 'text': v.get('D', '')})
        elif sec == "What's inside" and 'C' in v:
            out['inside'].append({'sheet': v['C'], 'text': v.get('D', '')})
        elif sec == 'Good to know' and 'C' in v:
            out['know'][v['C']] = v.get('D', '')
    return out

def funcs(f):
    return re.findall(r'([A-Z][A-Z0-9\.]+)\(', f)

def trivial(f):
    g = re.sub(r'^=IF\([^,]+="",\s*"",\s*(.*)\)$', r'=\1', f.replace(' ', ''))
    return bool(re.fullmatch(r"=('[^']+'!|[A-Za-z&]+!)?\$?[A-Z]{1,3}\$?\d+(\+\d+)?", g))

KEYW = ['STATUS','PROGRESS','REMAINING','LEFT','INTEREST','BALANCE','NET','PROFIT','ROOM','DRIFT','BUY','NEEDED','SAVED','PAYOFF','DEBT-FREE','TAKE-HOME','GAIN','ACTUAL','TOTAL']

def score_formula(f, header=''):
    if trivial(f): return 0
    fs = set(funcs(f)); s = 1
    if any(k in str(header).upper() for k in KEYW): s += 3
    lits = [x for x in re.findall(r'"([^"]*)"', f) if x and not re.match(r'^[<>=&]', x)]
    if 'IF' in fs and lits: s += 5
    for k, w in {'NPER':7,'PMT':6,'FV':6,'RATE':6,'SUMIFS':4,'COUNTIFS':4,'SUMIF':3,'COUNTIF':3,'INDEX':3,'MATCH':2,'EDATE':2,'EOMONTH':2,'MIN':1,'MAX':1,'WEEKDAY':2,'IPMT':6,'PPMT':6}.items():
        if k in fs: s += w
    if '!' in f: s += 2
    if len(f) > 160: s -= 2
    return s

HDR_EXPL = [
 ('BALANCE DUE', 'IF(', "Actual cost (or the estimate until you have one) minus what you have paid."),
 ('PROGRESS', 'MIN(', "Saved divided by target, capped at 100%."),
 ('PROGRESS', '/', "Divides where you are by the target, year by year."),
 ('INTEREST', '/12', "Interest for the month: balance times the annual rate, divided by 12."),
 ('NEEDED', '/', "What is still to save, divided by the months you have left."),
 ('DRIFT', '-', "Current weight minus your target weight."),
 ('BUY', '-', "The amount to buy (or sell) to bring the holding back to its target weight."),
 ('REMAINING', '-', "Planned minus actual, updated with every entry."),
 ('ROOM LEFT', '-', "Room available minus what you have contributed."),
]
def explain(f, header):
    fs = set(funcs(f))
    if '(50%)' in f: return "Applies the business-use % you set and counts meals marked (50%) at half."
    if 'Weekly' in f and '52/12' in f: return "Converts weekly, bi-weekly, quarterly and yearly prices to one monthly cost."
    for k, op, t in HDR_EXPL:
        if k in str(header).upper() and op in f: return t
    lits = [x for x in re.findall(r'"([^"]*)"', f) if x and x.strip() and not re.match(r'^[<>=&]', x) and x not in ('—', '-')]
    sheets = list(dict.fromkeys(re.findall(r"'([^']+)'!", f) + re.findall(r'(?<![A-Za-z\'])([A-Z][A-Za-z&]+)!', f)))
    src = f" from {sheets[0]}" if sheets else ''
    if 'IF' in fs and len(set(lits)) >= 2:
        l = list(dict.fromkeys(lits))[:3]
        q = ', '.join(f'"{x}"' for x in l[:-1]) + f' or "{l[-1]}"'
        return f"Each row reads {q} on its own, so the lines that need attention stand out."
    if 'WEEKDAY' in fs: return "Lays out the month on a calendar from the date you pick."
    if 'COUNTIF' in fs and '">0"' in f: return f"Counts the months that still carry a balance{src}."
    if 'FV' in fs and 'PMT' in fs: return "Balance left at each year end, from the rate, term and payment."
    if 'NPER' in fs: return "Counts how many periods it takes to get there at your current pace."
    if 'PMT' in fs: return "Calculates the payment from the amount, rate and term you enter."
    if 'RATE' in fs: return "Works out the effective rate once fees are included."
    if 'FV' in fs: return "Projects the balance forward from your contributions and expected return."
    if 'SUMIFS' in fs or 'SUMIF' in fs: return f"Totals the matching rows{src} for you, so nothing is added up by hand."
    if 'COUNTIFS' in fs or 'COUNTIF' in fs: return f"Counts the matching entries{src} for you."
    if 'INDEX' in fs and 'MATCH' in fs: return "Looks up the right row for you, so nothing is copied by hand."
    if 'EDATE' in fs or 'EOMONTH' in fs or 'DATE' in fs: return "Builds the dates from your start date; change one cell and the rest follow."
    if 'MIN' in fs and '/' in f: return "Shows progress as a percentage, capped at 100%."
    if '/' in f: return "Calculated from your inputs as a ratio; nothing to type."
    if 'SUM' in fs: return "Adds up the rows above as you fill them in."
    return "Calculated from your inputs; nothing to type here."

def nice(h):
    h = str(h).strip()
    small = {'AND','OR','OF','TO','VS','IN','ON'}
    out = []
    for w in re.split(r'(\s+)', h.lower()):
        if w.upper() in ('P&L','YTD','APR','FI','FIRE','TFSA','RRSP','FHSA','RESP','HSA','IRA','EI','CPP','GST/HST','VAT'): out.append(w.upper())
        else: out.append(w.capitalize() if w.strip() and w.upper() not in small else w)
    s = ''.join(out); return s[:1].upper() + s[1:]

def is_hdr(v):
    return isinstance(v, str) and not v.startswith('=') and len(v) >= 2 and v.upper() == v and re.search(r'[A-Z]', v)

def blocks(ws):
    res = []
    mr = min(ws.max_row, 120); mc = ws.max_column
    grid = {(c.row, c.column): c.value for row in ws.iter_rows(max_row=mr) for c in row if c.value is not None}
    # table blocks
    for r in range(1, mr + 1):
        hcols = [c for c in range(1, mc + 1) if is_hdr(grid.get((r, c)))]
        if len(hcols) < 3: continue
        rows = []
        for rr in range(r + 1, min(r + 15, mr + 1)):
            if all(grid.get((rr, c)) is None for c in hcols): break
            rows.append(rr)
        if len(rows) < 2: continue
        best = None
        for c in hcols:
            for rr in rows[:3]:
                v = grid.get((rr, c))
                if isinstance(v, str) and v.startswith('='):
                    sc = score_formula(v, grid.get((r, c)))
                    if not best or sc > best[0]: best = (sc, c, rr, v)
                    break
        if not best or best[0] <= 1: continue
        sc, c, rr, f = best
        hdr = grid[(r, c)]
        if str(hdr).upper() in ('SUN','MON','TUE','WED','THU','FRI','SAT'): grid[(r, c)] = 'CALENDAR'
        res.append({'kind': 'table', 'sheet': ws.title, 'r1': r, 'r2': rows[-1], 'c1': hcols[0], 'c2': hcols[-1],
                    'hl': [rows[0], c, rows[-1], c], 'header': nice(grid[(r, c)]), 'cell': f"{L(c)}{rr}", 'formula': f,
                    'score': sc + min(len(rows), 8) * 0.3})
    # key/value blocks (calculators): formula cell with a text label to its left
    kv = []
    for (r, c), v in grid.items():
        if isinstance(v, str) and v.startswith('='):
            for lc in range(c - 1, max(0, c - 5), -1):
                lv = grid.get((r, lc))
                if isinstance(lv, str) and not lv.startswith('=') and not is_hdr(lv) and len(lv) > 3:
                    kv.append((c, r, lc, lv, v)); break
    bycol = {}
    for c, r, lc, lv, v in kv: bycol.setdefault(c, []).append((r, lc, lv, v))
    for c, items in bycol.items():
        items.sort(); groups = [[items[0]]]
        for it in items[1:]:
            (groups[-1].append(it) if it[0] - groups[-1][-1][0] <= 2 else groups.append([it]))
        for g in groups:
            if len(g) < 3: continue
            top = max(g, key=lambda t: score_formula(t[3], t[2]))
            if score_formula(top[3], top[2]) <= 1: continue
            r, lc, lv, v = top
            for ur in range(r - 1, max(0, r - 12), -1):
                if is_hdr(grid.get((ur, c))): lv = nice(grid[(ur, c)]) + ' · ' + lv.strip(); break
            res.append({'kind': 'kv', 'sheet': ws.title, 'r1': max(1, g[0][0] - 1), 'r2': g[-1][0], 'c1': min(t[1] for t in g), 'c2': c,
                        'hl': [r, min(t[1] for t in g), r, c], 'full_width': True, 'header': lv.strip().rstrip(':'), 'cell': f"{L(c)}{r}", 'formula': v,
                        'score': score_formula(v, lv) + 0.5 + min(len(g), 8) * 0.3})
    return res

def analyze(x):
    wb = openpyxl.load_workbook(f"{TDIR}/{x['slug']}.xlsx")
    sh = start_here(wb['Start Here'])
    names = wb.sheetnames
    main = next((n for n in MAIN_PREF if n in names), names[1])
    cands = []
    for ws in wb.worksheets[1:]:
        if ws.title in ('Lists', 'Contents', 'Tax Tables'): continue
        cands += blocks(ws)
    cands.sort(key=lambda b: -b['score'])
    if x['slug'] in FEAT:  # hand-picked features (sheet, cell) where the automatic pick misses the template's main logic
        pick = []
        for spec in FEAT[x['slug']]:
            if isinstance(spec, dict):  # hand-drawn block: sheet, r1, r2, c1, c2, hl, header, cell
                ws_ = wb[spec['sheet']]
                b = dict(kind='manual', score=99, **spec)
                b['formula'] = ws_[spec['cell']].value
                pick.append(b); continue
            sh_, cell_ = spec
            b = next((b for b in cands if b['sheet'] == sh_ and b['cell'] == cell_), None)
            if b is None:
                b = next((b for b in cands if b['sheet'] == sh_ and cell_.lower() in b['header'].lower()), None)
            if b is None: raise SystemExit(f"FEAT not found {x['slug']} {sh_} {cell_}")
            pick.append(b)
        cands = pick + [b for b in cands if b not in pick]
    f1 = cands[0] if x['slug'] in FEAT else next((b for b in cands if b['sheet'] == main and b['score'] >= 5), cands[0] if cands else None)
    if x['slug'] in FEAT and len(FEAT[x['slug']]) > 1:
        f2 = cands[1]
        return finish(x, wb, sh, names, main, f1, f2, cands)
    f2 = next((b for b in cands if f1 and b['sheet'] != f1['sheet']), None)
    if not f2:
        base = lambda b: b['header'].split('·')[-1].strip()
        f2 = next((b for b in cands if f1 and b is not f1 and base(b) != base(f1) and b['cell'][0] != f1['cell'][0]), None)
    return finish(x, wb, sh, names, main, f1, f2, cands)

def finish(x, wb, sh, names, main, f1, f2, cands):
    dims = {}
    for ws in wb.worksheets:
        widths = []
        for c in range(1, ws.max_column + 2):
            cd = ws.column_dimensions.get(L(c)); widths.append(cd.width if cd is not None and cd.width else None)
        dims[ws.title] = {'max_row': ws.max_row, 'max_col': ws.max_column}
    know = sh['know']
    return {'rank': x['rank'], 'slug': x['slug'], 'sheets': names, 'main': main, 'start': sh,
            'features': [dict(b, header=HEADER.get((x['slug'], b['cell']), b['header']), explain=b.get('explain') or EXPLAIN.get(x['slug'], {}).get(i) or explain(b['formula'], b['header'])) for i, b in enumerate([f for f in (f1, f2) if f])], 'dims': dims,
            'currency_note': know.get('Currency', ''), 'charts': sum(len(ws._charts) for ws in wb.worksheets),
            'cands': [(b['sheet'], b['cell'], b['header'], round(b['score'], 1), b['formula'][:90]) for b in cands[:25]]}

if __name__ == '__main__':
    out = {}
    for x in kept():
        out[x['slug']] = analyze(x)
    json.dump(out, open(WORK + '/plan.json', 'w'), indent=1, default=str)
    for s, p in out.items():
        print(p['rank'], s, '| main', p['main'], '| charts', p['charts'])
        for f in p['features']:
            print('    ', f['kind'], f['sheet'], f['cell'], f['header'], '::', f['formula'][:90])
