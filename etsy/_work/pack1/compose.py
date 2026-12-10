"""Compose the 7 Etsy listing images per template from real LibreOffice renders of each workbook."""
import json, os, sys, html, re, io
from PIL import Image
from playwright.sync_api import sync_playwright
from common import *

PLAN = json.load(open(WORK + '/plan.json'))
GEO = json.load(open(WORK + '/geo.json'))
TMP = WORK + '/crops'; os.makedirs(TMP, exist_ok=True)
W, H = 2700, 2025
S = 4.0  # px per pt in sheet PNGs
FONTS = '/root/.fonts/os'
MARK = open(ROOT + '/site/assets/mark.svg').read().split('?>')[-1]
LOGO = open(ROOT + '/site/assets/logo.svg').read().split('?>')[-1]
LOGO_TAG = open(ROOT + '/site/assets/logo-tagline.svg').read().split('?>')[-1]
E = html.escape

CSS = f"""
@font-face {{ font-family: 'IS'; src: url('file://{FONTS}/InstrumentSerif-Regular.ttf'); }}
@font-face {{ font-family: 'IS'; font-style: italic; src: url('file://{FONTS}/InstrumentSerif-Italic.ttf'); }}
@font-face {{ font-family: 'IT'; font-weight: 400; src: url('file://{FONTS}/gf_1.ttf'); }}
@font-face {{ font-family: 'IT'; font-weight: 500; src: url('file://{FONTS}/gf_2.ttf'); }}
@font-face {{ font-family: 'IT'; font-weight: 600; src: url('file://{FONTS}/gf_3.ttf'); }}
@font-face {{ font-family: 'IT'; font-weight: 700; src: url('file://{FONTS}/gf_4.ttf'); }}
@font-face {{ font-family: 'JB'; src: url('file://{FONTS}/JetBrainsMono-Regular.ttf'); }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: {W}px; height: {H}px; overflow: hidden; }}
body {{ background: #F6F2EA; color: #14130F; font-family: 'IT'; font-feature-settings: 'tnum'; position: relative; }}
.serif {{ font-family: 'IS'; font-weight: 400; letter-spacing: -0.01em; }}
.muted {{ color: #5E584D; }}
.top {{ position: absolute; left: 150px; right: 150px; top: 84px; display: flex; justify-content: space-between; align-items: center; }}
.top svg {{ height: 64px; width: auto; }}
.eyebrow {{ font: 600 30px 'IT'; letter-spacing: .16em; text-transform: uppercase; color: #6B4E2E; }}
.card {{ background: #fff; border: 2px solid #DCD5C7; border-radius: 22px; box-shadow: 0 30px 80px rgba(20,19,15,.12), 0 4px 14px rgba(20,19,15,.06); overflow: hidden; position: relative; }}
.card img {{ display: block; }}
.tabs {{ display: flex; gap: 0; background: #EDE7DA; border-top: 2px solid #DCD5C7; height: 64px; align-items: stretch; padding-left: 24px; }}
.tab {{ font: 500 26px 'IT'; color: #5E584D; padding: 0 30px; display: flex; align-items: center; border-right: 1px solid #DCD5C7; white-space: nowrap; }}
.tab.on {{ background: #fff; color: #14130F; font-weight: 600; box-shadow: inset 0 4px 0 #6B4E2E; }}
.pill {{ display: inline-flex; align-items: center; gap: 18px; padding: 20px 38px; border-radius: 999px; font: 600 36px 'IT'; }}
.pill.ink {{ background: #14130F; color: #F6F2EA; }}
.pill.line {{ border: 2px solid #CFC6B4; color: #14130F; background: #FBF9F4; }}
.foot {{ position: absolute; left: 150px; right: 150px; bottom: 70px; display: flex; justify-content: space-between; font: 500 28px 'IT'; color: #5E584D; }}
h1.serif {{ font-size: 132px; line-height: 1.0; }}
h2.serif {{ font-size: 112px; line-height: 1.02; }}
"""

def crop(slug, sheet, r1, c1, r2, c2, name, maxpx=None):
    g = GEO[slug][sheet]; im = Image.open(g['png'])
    r2 = min(r2, len(g['rows']) - 2); c2 = min(c2, len(g['cols']) - 2)
    x0 = max(0, g['cols'][c1] * S); x1 = min(im.width, g['cols'][c2 + 1] * S)
    y0 = max(0, (g['rows'][r1] - g['png_top']) * S); y1 = min(im.height, (g['rows'][r2 + 1] - g['png_top']) * S)
    c = im.crop((int(x0), int(y0), int(x1), int(y1))).convert('RGB')
    if maxpx and max(c.size) > maxpx: c.thumbnail((maxpx, maxpx), Image.LANCZOS)
    p = f"{TMP}/{slug}--{name}.png"; c.save(p); return p, c.size, (x0, y0)

def full(slug, sheet, name, max_h_pt=None, aspect=None):
    """Whole used area of a sheet, top-left anchored. Optional cap on height (pt) or a target aspect (w/h)."""
    g = GEO[slug][sheet]; im = Image.open(g['png']).convert('RGB')
    w = im.width; h = im.height
    if aspect: h = min(h, int(w / aspect))
    if max_h_pt: h = min(h, int(max_h_pt * S))
    c = im.crop((0, 0, w, h)); p = f"{TMP}/{slug}--{name}.png"; c.save(p); return p, c.size

def tabs_html(sheets, active):
    return '<div class="tabs">' + ''.join(f'<div class="tab{" on" if s == active else ""}">{E(s)}</div>' for s in sheets) + '</div>'

def page(body, extra_css=''):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}{extra_css}</style></head><body>{body}</body></html>"

def header(label):
    return f'<div class="top"><div>{LOGO}</div><div class="eyebrow">{E(label)}</div></div>'

# ---------------------------------------------------------------- images

def img_hero(x, p, L):
    slug = x['slug']; main = p['main']; g = GEO[slug][main]
    cw = 2260; top = 560; vis = H - top - 64
    scale = cw / (g['png_w'] * S)
    vis_pt = vis / scale / S
    # snap to a row boundary so no row is cut in half
    rows = [r - g['png_top'] for r in g['rows'][1:] if r is not None]
    cut = max([r for r in rows if r <= vis_pt] or [vis_pt])
    path, (iw, ih) = full(slug, main, 'hero', max_h_pt=cut)
    dh = int(ih * cw / iw)
    name = L['display_name']
    fs = 132 if len(name) <= 30 else (112 if len(name) <= 40 else 96)
    body = f"""
    <div style="position:absolute;left:0;right:0;top:70px;text-align:center">
      <div style="display:inline-block;height:66px">{LOGO.replace('<svg', '<svg style="height:66px;width:auto"')}</div>
      <h1 class="serif" style="font-size:{fs}px;margin-top:34px">{E(name)}</h1>
      <div class="muted" style="font:500 44px 'IT';margin-top:22px">{E(L['hero_line'])}</div>
      <div style="margin-top:32px;display:flex;gap:22px;justify-content:center">
        <span class="pill ink">Excel + Google Sheets</span><span class="pill line">Instant download</span>
      </div>
    </div>
    <div class="card" style="position:absolute;left:{(W-cw)//2}px;top:{top}px;width:{cw}px;height:{H-top+30}px;background:#fff">
      <img src="file://{path}" style="width:{cw}px;height:{dh}px">
      <div style="position:absolute;left:0;right:0;top:{vis}px">{tabs_html(p['sheets'], main)}</div>
    </div>"""
    return page(body)

def img_inside(x, p, L):
    slug = x['slug']; sheets = p['sheets']
    desc = {d['sheet']: d['text'] for d in p['start']['inside']}
    desc['Start Here'] = 'Four setup steps, the colour key and how to open the file in Google Sheets.'
    n = len(sheets)
    cols = 3 if n in (3, 5, 6) else (2 if n in (2, 4) else 4)
    if n <= 2: cols = n
    rows = (n + cols - 1) // cols
    gw = 2400; gap = 48; tw = (gw - gap * (cols - 1)) // cols
    th = int(tw * 0.62) if rows == 1 else (int(tw * 0.5) if rows == 2 else int(tw * 0.42))
    if rows == 1: th = min(th, 900)
    tiles = []
    for i, s in enumerate(sheets):
        path, (iw, ih) = full(slug, s, f'thumb{i}', aspect=tw / th)
        tiles.append(f"""<div><div class="card" style="width:{tw}px;height:{th}px;border-radius:16px"><img src="file://{path}" style="width:100%;height:100%;object-fit:cover;object-position:top left"></div>
          <div style="margin-top:22px;font:600 36px 'IT'">{E(s)}</div>
          <div class="muted" style="margin-top:8px;font:400 29px/1.35 'IT'">{E(desc.get(s, ''))}</div></div>""")
    extra = ''
    if L.get('bundle_files'):
        extra = f"<div class='muted' style='position:absolute;left:150px;right:150px;bottom:70px;font:500 30px/1.4 IT'>Plus {len(L['bundle_files'])} separate workbooks in the same download: {E(', '.join(L['bundle_files']))}.</div>"
    body = f"""{header("What's inside")}
    <div style="position:absolute;left:150px;top:210px"><h2 class="serif">{len(sheets)} sheets in one workbook</h2>
      <div class="muted" style="font:500 40px 'IT';margin-top:18px">{E(L['inside_line'])}</div></div>
    <div style="position:absolute;left:150px;top:{560 if rows < 3 else 520}px;width:{gw}px;display:grid;grid-template-columns:repeat({cols},{tw}px);column-gap:{gap}px;row-gap:56px">{''.join(tiles)}</div>{extra}"""
    return page(body)

def img_feature(x, p, L, k):
    slug = x['slug']
    feats = p['features']
    if k < len(feats):
        f = feats[k]; sheet = f['sheet']
        r1, r2, c1, c2 = max(1, f['r1'] - 1), f['r2'], max(1, f['c1'] - 1), f['c2'] + 1
        if f.get('full_width'): c1, c2 = 1, PLAN[slug]['dims'][sheet]['max_col']
        path, (iw, ih), (ox, oy) = crop(slug, sheet, r1, c1, r2, c2, f'feat{k}')
        g = GEO[slug][sheet]
        hr1, hc1, hr2, hc2 = f['hl']
        hx0 = g['cols'][hc1] * S - ox; hx1 = g['cols'][hc2 + 1] * S - ox
        hy0 = (g['rows'][hr1] - g['png_top']) * S - oy; hy1 = (g['rows'][hr2 + 1] - g['png_top']) * S - oy
        if f['kind'] == 'table':  # include header cell in the box
            hy0 = (g['rows'][f['r1']] - g['png_top']) * S - oy
        title = f['header']; line = f['explain']
        formula = f["formula"]
        if len(formula) > 118: formula = formula[:115] + '…'
        strip = f"""<div style="margin-top:34px;display:flex;gap:28px;align-items:center;background:#EDE7DA;border-radius:14px;padding:24px 32px;font:400 30px 'JB';color:#14130F;white-space:nowrap;overflow:hidden">
             <span style="font:600 28px 'IT';color:#6B4E2E;letter-spacing:.08em">{E(sheet.upper())}!{E(f['cell'])}</span><span>{E(formula)}</span></div>"""
    else:  # fallback: another sheet, captioned with the file's own description
        others = [s for s in p['sheets'] if s not in ('Start Here', 'Lists', p['main'])] or [p['main']]
        sheet = others[0]
        path, (iw, ih) = full(slug, sheet, f'feat{k}', aspect=2.0)
        hx0 = None
        title = sheet
        line = next((d['text'] for d in p['start']['inside'] if d['sheet'] == sheet), '')
        strip = ''
    # fit image into box
    bw, bh = 2400, 1230 if strip else 1380
    sc = min(bw / iw, bh / ih, 2.6)
    dw, dh = int(iw * sc), int(ih * sc)
    hl = ''
    if hx0 is not None:
        pad = 10
        hl = f"""<div style="position:absolute;left:{hx0*sc-pad}px;top:{hy0*sc-pad}px;width:{(hx1-hx0)*sc+2*pad}px;height:{(hy1-hy0)*sc+2*pad}px;border:7px solid #A8502F;border-radius:12px;box-shadow:0 0 0 9999px rgba(246,242,234,.42)"></div>"""
    body = f"""{header('Feature ' + str(k + 1) + ' · ' + sheet)}
    <div style="position:absolute;left:150px;right:150px;top:200px">
      <h2 class="serif" style="font-size:104px">{E(title)}</h2>
      <div style="font:500 44px/1.3 'IT';margin-top:16px;color:#14130F;max-width:2300px">{E(line)}</div>
    </div>
    <div style="position:absolute;left:150px;right:150px;top:500px;bottom:90px;display:flex;flex-direction:column;justify-content:center">
      <div style="display:flex;justify-content:center">
        <div class="card" style="width:{dw}px;height:{dh}px;border-radius:16px">
          <img src="file://{path}" style="width:{dw}px;height:{dh}px">{hl}
        </div></div>
      {strip}
    </div>"""
    return page(body)

def img_how(x, p, L):
    slug = x['slug']; st = p['start']['steps']
    groups = [[st[0]], st[1:3], st[3:4] or st[2:3]] if len(st) >= 4 else [[s] for s in st[:3]]
    sh = [s for s in p['sheets'] if s not in ('Start Here', 'Lists', 'Contents')]
    pics = [sh[0], sh[1] if len(sh) > 1 else sh[0], p['main']]
    if len(set(pics)) < 3 and len(sh) >= 3: pics = [sh[0], sh[1], sh[2]]
    if len(sh) == 1: pics = ['Start Here', sh[0], sh[0]]
    if 'Contents' in p['sheets']: pics = ['Contents', sh[0], sh[1] if len(sh) > 1 else sh[0]]
    cols = []
    for i, grp in enumerate(groups):
        path, _ = full(slug, pics[i], f'how{i}', aspect=740 / 470)
        txt = ''.join(f"<div style='margin-top:22px'><div style='font:600 40px IT'>{E(s['title'])}</div><div class='muted' style='font:400 32px/1.4 IT;margin-top:8px'>{E(s['text'])}</div></div>" for s in grp)
        cols.append(f"""<div style="width:740px"><div class="serif" style="font-size:150px;line-height:1;color:#6B4E2E">{i+1}</div>
           <div class="card" style="width:740px;height:470px;border-radius:16px;margin-top:20px"><img src="file://{path}" style="width:100%;height:100%;object-fit:cover;object-position:top left"></div>
           <div style="font:600 28px IT;letter-spacing:.12em;color:#6B4E2E;margin-top:30px;text-transform:uppercase">{E(pics[i])} sheet</div>{txt}</div>""")
    body = f"""{header('How it works')}
    <div style="position:absolute;left:150px;top:200px"><h2 class="serif">How it works</h2>
      <div class="muted" style="font:500 40px 'IT';margin-top:18px">The steps printed on the Start Here sheet inside the file.</div></div>
    <div style="position:absolute;left:150px;top:520px;display:flex;gap:90px">{''.join(cols)}</div>"""
    return page(body)

def img_compat(x, p, L):
    files = L['files']
    frows = ''.join(f"<div style='display:flex;justify-content:space-between;padding:26px 0;border-bottom:2px solid #DCD5C7;font:500 36px IT'><span>{E(n)}</span><span class='muted'>{E(s)}</span></div>" for n, s in files)
    ok = lambda t, sub='': f"<div style='display:flex;gap:26px;margin-top:34px'><div style='flex:none;width:52px;height:52px;border-radius:50%;background:#3F5B45;color:#F6F2EA;font:700 32px IT;display:flex;align-items:center;justify-content:center'>✓</div><div><div style='font:600 40px IT'>{E(t)}</div><div class='muted' style='font:400 31px/1.4 IT;margin-top:6px'>{E(sub)}</div></div></div>"
    cur = p['currency_note'] or ''
    body = f"""{header('Compatibility & delivery')}
    <div style="position:absolute;left:150px;top:200px"><h2 class="serif">Opens in Excel and Google Sheets</h2></div>
    <div style="position:absolute;left:150px;top:420px;width:1130px">
      <div class="eyebrow">Works in</div>
      {ok('Microsoft Excel 2016 or later', 'Microsoft 365, Excel 2019 and 2021, on Windows and Mac. Excel for the web works too.')}
      {ok('Google Sheets', 'Free Google account. Upload the .xlsx to Drive, then File > Save as Google Sheets.')}
      {ok('No macros, add-ins or scripts', 'Standard formulas only, so nothing to enable or trust.')}
      {ok('Sample data included', 'Every sheet opens filled in so you can see it working. Clear the shaded cells to start.')}
      <div class="muted" style="font:400 30px/1.45 IT;margin-top:44px;padding-top:30px;border-top:2px solid #DCD5C7">Built for a computer screen. Phone apps can open it, but the dashboards are easier to read on a laptop. Apple Numbers is not supported.</div>
    </div>
    <div style="position:absolute;left:1420px;top:420px;width:1130px">
      <div class="eyebrow">What you download</div>
      <div style="margin-top:20px">{frows}</div>
      <div style="margin-top:44px;background:#EDE7DA;border-radius:18px;padding:40px 44px">
        <div style="font:600 40px IT">Instant download on Etsy</div>
        <div class="muted" style="font:400 31px/1.45 IT;margin-top:10px">After checkout, open You > Purchases and reviews and choose Download files. Etsy also emails you a link.</div>
      </div>
      <div class="muted" style="font:400 30px/1.45 IT;margin-top:36px">{E(cur)}</div>
    </div>
    <div class="foot"><span>Digital file. Nothing is shipped.</span><span>For personal planning and education. Not financial, tax or legal advice.</span></div>"""
    return page(body)

def img_plain(x, p, L):
    slug = x['slug']; main = p['main']; g = GEO[slug][main]
    path, (iw, ih) = full(slug, main, 'plain', aspect=2580 / 1905)
    sc = min(2580 / iw, 1905 / ih); dw, dh = int(iw * sc), int(ih * sc)
    body = f"""<div style="position:absolute;inset:0;background:#EDE7DA"></div>
    <img src="file://{path}" style="position:absolute;left:{(W-dw)//2}px;top:{(H-dh)//2}px;width:{dw}px;height:{dh}px;box-shadow:0 10px 40px rgba(20,19,15,.10)">"""
    return page(body)

BUILDERS = [('01-hero', img_hero), ('02-unedited-sheet', img_plain), ('03-whats-inside', img_inside),
            ('04-feature', lambda x, p, L: img_feature(x, p, L, 0)), ('05-feature', lambda x, p, L: img_feature(x, p, L, 1)),
            ('06-how-it-works', img_how), ('07-compatibility-delivery', img_compat)]

def shoot(pg, htmls, outdir):
    os.makedirs(outdir, exist_ok=True); res = []
    for name, doc in htmls:
        hp = f"{TMP}/_page.html"; open(hp, 'w').write(doc)
        pg.goto('file://' + hp); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(60)
        png = pg.screenshot(type='png')
        im = Image.open(io.BytesIO(png)).convert('RGB')
        out = f"{outdir}/{name}.jpg"
        for q in (90, 86, 82, 78, 74, 70, 65):
            im.save(out, 'JPEG', quality=q, optimize=True, progressive=True)
            if os.path.getsize(out) < 990_000: break
        res.append((name + '.jpg', os.path.getsize(out), q))
    return res

def run(slugs, listings):
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        for x in CATALOG:
            if x['slug'] not in slugs: continue
            p = PLAN[x['slug']]; L = listings[x['slug']]
            htmls = [(n, fn(x, p, L)) for n, fn in BUILDERS]
            r = shoot(pg, htmls, folder(x) + '/images')
            print(x['rank'], x['slug'], r, flush=True)
        b.close()
