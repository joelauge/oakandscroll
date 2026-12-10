import sys; sys.path.insert(0,'.')
from playwright.sync_api import sync_playwright
import compose, io
from PIL import Image
OUT='/home/claude/oakandscroll/etsy/shop'
MARKP=open('/home/claude/oakandscroll/site/assets/mark-paper.svg').read().split('?>')[-1]
LOGOP=open('/home/claude/oakandscroll/site/assets/logo-paper.svg').read().split('?>')[-1]
def doc(w,h,body):
    css=compose.CSS.replace('width: 2700px; height: 2025px','width: %dpx; height: %dpx'%(w,h))
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>"
banner=lambda s: f"""<div style='position:absolute;inset:0;background:#14130F'></div>
<div style='position:absolute;left:{110*s}px;top:0;bottom:0;display:flex;align-items:center;gap:{40*s}px'>
 <div style='height:{150*s}px'>{MARKP.replace('<svg','<svg style="height:%dpx;width:auto"'%(150*s))}</div>
 <div><div class='serif' style='color:#F6F2EA;font-size:{86*s}px;line-height:1'>Oak <span style='color:#C9A57A;font-style:italic'>&amp;</span> Scroll</div>
 <div style='color:#C9A57A;font:600 {19*s}px IT;letter-spacing:.2em;text-transform:uppercase;margin-top:{16*s}px'>Personal Finance Tools</div></div></div>
<div style='position:absolute;right:{110*s}px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;text-align:right;color:#F6F2EA;font:500 {24*s}px/1.55 IT'>
 <div>Budgets, debt payoff, savings and net worth</div><div style='color:#C9A57A'>Excel + Google Sheets · no macros · instant download</div></div>"""
icon=f"""<div style='position:absolute;inset:0;background:#14130F;display:flex;align-items:center;justify-content:center'>{MARKP.replace('<svg','<svg style="height:340px;width:auto"')}</div>"""
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for name,w,h,body in [('banner-1600x400',1600,400,banner(1)),('banner-3200x800',3200,800,banner(2)),('shop-icon-500x500',500,500,icon)]:
        pg=b.new_page(viewport={'width':w,'height':h}); open('/tmp/_shop.html','w').write(doc(w,h,body)); pg.goto('file:///tmp/_shop.html'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(200)
        Image.open(io.BytesIO(pg.screenshot())).convert('RGB').save(f'{OUT}/{name}.jpg',quality=92)
    b.close()
