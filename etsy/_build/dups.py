"""Find top-100 entries whose Etsy-edition workbooks are identical to another top-100 entry.
Signature = sheet names + every formula (sheet, cell, text) outside Start Here. Cross-checked with engine/AUDIT.csv twins."""
import json, hashlib, openpyxl
from common import *
AUDIT_EV = json.load(open(ROOT + '/engine/audit_evidence.json'))
top = {x['slug']: x['rank'] for x in CATALOG}
sig = {}
for x in CATALOG:
    wb = openpyxl.load_workbook(f"{TDIR}/{x['slug']}.xlsx")
    forms = sorted((ws.title, c.coordinate, c.value) for ws in wb.worksheets if ws.title != 'Start Here'
                   for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith('='))
    sig[x['slug']] = (tuple(wb.sheetnames), hashlib.md5(repr(forms).encode()).hexdigest(), len(forms))
groups = {}
for s, v in sig.items(): groups.setdefault(v[:2], []).append(s)
out = {'formula_identical_groups': [], 'audit_marked_top100_twins': []}
for g in groups.values():
    if len(g) > 1: out['formula_identical_groups'].append([(top[s], s) for s in g])
for s in top:
    for t in AUDIT_EV[s].get('twins', []):
        if t in top:
            out['audit_marked_top100_twins'].append({'slug': s, 'twin': t, 'formulas_match': sig[s][:2] == sig[t][:2], 'n_formulas': sig[s][2]})
json.dump(out, open(WORK + '/dups.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
