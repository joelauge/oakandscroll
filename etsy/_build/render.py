"""Render workbooks with LibreOffice; derive exact cell geometry from invisible marker copies; rasterize sheets."""
import openpyxl, subprocess, re, json, os, sys, statistics, glob
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter as L
from common import *

CAL = WORK + '/cal'; CALPDF = WORK + '/calpdf'; PDF = WORK + '/pdf'; PNG = WORK + '/png'
for d in (CAL, CALPDF, PNG): os.makedirs(d, exist_ok=True)
LO = 'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}'
DPI = 288; S = DPI / 72.0

def make_cal(slug):
    wb = openpyxl.load_workbook(f"{TDIR}/{slug}.xlsx")
    for ws in wb:
        mr, mc = ws.max_row, ws.max_column
        f = Font(name='Arial', size=4, color='FFFFFF')
        for c in range(1, mc + 2):
            cell = ws.cell(mr + 1, c); cell.value = f"X{c}Q"; cell.font = f; cell.alignment = Alignment(horizontal='left')
        for r in range(1, mr + 2):
            cell = ws.cell(r, mc + 1); cell.value = f"Y{r}Q"; cell.font = f; cell.alignment = Alignment(horizontal='left', vertical='top')
        ws.column_dimensions[L(mc + 1)].width = 6
    wb.save(f"{CAL}/{slug}.xlsx")

def words(pdf, page):
    out = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    return [(float(a), float(b), float(c), float(d), t) for a, b, c, d, t in re.findall(r'xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">([^<]*)<', out)]

def pagesize(pdf, page):
    o = subprocess.run(['pdfinfo', '-f', str(page), '-l', str(page), pdf], capture_output=True, text=True).stdout
    m = re.search(r'Page\s+%d size:\s+([\d.]+) x ([\d.]+)' % page, o); return float(m.group(1)), float(m.group(2))

def geometry(slug):
    wb = openpyxl.load_workbook(f"{TDIR}/{slug}.xlsx", read_only=True)
    names = wb.sheetnames; geo = {}
    wbf = openpyxl.load_workbook(f"{TDIR}/{slug}.xlsx")
    for i, name in enumerate(names, 1):
        cw = words(f"{CALPDF}/{slug}.pdf", i); ow = words(f"{PDF}/{slug}.pdf", i)
        X = {int(t[1:-1]): x0 for x0, y0, x1, y1, t in cw if re.fullmatch(r'X\d+Q', t)}
        Y = {int(t[1:-1]): y0 for x0, y0, x1, y1, t in cw if re.fullmatch(r'Y\d+Q', t)}
        cnt = {}
        for w in cw: cnt[w[4]] = cnt.get(w[4], 0) + 1
        ocnt = {}
        for w in ow: ocnt[w[4]] = ocnt.get(w[4], 0) + 1
        cpos = {w[4]: w for w in cw if cnt[w[4]] == 1}
        dxs, dys = [], []
        for w in ow:
            if ocnt[w[4]] == 1 and w[4] in cpos and len(w[4]) > 3:
                c = cpos[w[4]]; dxs.append(w[0] - c[0]); dys.append(w[1] - c[1])
        dx = statistics.median(dxs) if dxs else 0.0; dy = statistics.median(dys) if dys else 0.0
        ws = wbf[name]; mc = ws.max_column; mr = ws.max_row
        cw_ = [0.0]
        for c in range(1, mc + 1):
            cd = ws.column_dimensions.get(L(c)); cw_.append(cw_[-1] + (cd.width if cd is not None and cd.width else 8.43))
        rh_ = [0.0]
        for r in range(1, mr + 1):
            rh_.append(rh_[-1] + (ws.row_dimensions[r].height or 15))
        # fill missing markers from the width/height model anchored on known markers
        def fill(M, cum, k, pad):
            out = []
            for j in range(1, len(cum) + 1):
                if j in M: out.append(M[j] - pad)
                else:
                    near = sorted(M, key=lambda q: abs(q - j))[:1]
                    if near: q = near[0]; out.append(M[q] - pad + k * (cum[j - 1] - cum[q - 1]))
                    else: out.append(k * cum[j - 1])
            return out
        cols = [None] + [v + dx for v in fill(X, cw_, 5.5436, 1.02)]
        rows = [None] + [v + dy for v in fill(Y, rh_, 0.99785, 1.0)]
        pw, ph = pagesize(f"{PDF}/{slug}.pdf", i)
        geo[name] = {'page': i, 'cols': cols, 'rows': rows, 'pw': pw, 'ph': ph, 'dx': dx, 'dy': dy, 'anchors': len(dxs), 'nx': len(X), 'ny': len(Y)}
    return geo

def raster(slug, geo, maxh=1700):
    os.makedirs(f"{PNG}/{slug}", exist_ok=True)
    for name, g in geo.items():
        w = g['pw']; h = min(g['ph'], maxh)
        top = max(0, g['rows'][1])
        subprocess.run(['pdftoppm', '-r', str(DPI), '-png', '-singlefile', '-f', str(g['page']), '-l', str(g['page']),
                        '-x', '0', '-y', str(int(top * S)), '-W', str(int(w * S)), '-H', str(int((h - top) * S)),
                        f"{PDF}/{slug}.pdf", f"{PNG}/{slug}/{g['page']}"], check=True)
        g['png'] = f"{PNG}/{slug}/{g['page']}.png"; g['png_top'] = top; g['png_w'] = w; g['png_h'] = h - top

if __name__ == '__main__':
    slugs = [x['slug'] for x in kept()]
    if 'pdf' in sys.argv:  # plain renders of the delivered (Etsy-edition) files
        os.makedirs(PDF, exist_ok=True)
        subprocess.run(['soffice', '--headless', '--convert-to', LO, '--outdir', PDF] + [f"{TDIR}/{s}.xlsx" for s in slugs], capture_output=True)
    if 'cal' in sys.argv:
        for s in slugs: make_cal(s)
        subprocess.run(['soffice', '--headless', '--convert-to', LO, '--outdir', CALPDF] + [f"{CAL}/{s}.xlsx" for s in slugs], capture_output=True)
    allgeo = {}
    for s in slugs:
        g = geometry(s); raster(s, g); allgeo[s] = g
        print(s, {k: (v['anchors'], round(v['dy'], 1), v['nx'], v['ny'], len(v['cols'])-1, len(v['rows'])-1) for k, v in g.items()}, flush=True)
    json.dump(allgeo, open(WORK + '/geo.json', 'w'))
