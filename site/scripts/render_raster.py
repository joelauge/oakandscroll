#!/usr/bin/env python3
"""Render raster brand assets with headless Chromium (Playwright):
  assets/img/og.png               1200x630 Open Graph card
  assets/img/apple-touch-icon.png 180x180
  assets/img/icon-512.png         512x512
Usage: python3 scripts/render_raster.py   (needs: pip install playwright && python -m playwright install chromium)
Uses Google Fonts over the network for the OG card typography.
"""
import asyncio, os, pathlib
from playwright.async_api import async_playwright
SITE = pathlib.Path(__file__).resolve().parent.parent
OUT = SITE / "assets" / "img"

OG = """<!doctype html><html><head>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter+Tight:wght@400;500&display=block">
<style>
html,body{margin:0;width:1200px;height:630px;background:#F6F2EA;color:#14130F;overflow:hidden}
.w{position:relative;height:100%;padding:72px 80px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between}
h1{font:400 104px/.95 'Instrument Serif',serif;letter-spacing:-.02em;margin:0;max-width:760px}
h1 em{color:#6B4E2E}
p{font:400 26px/1.4 'Inter Tight',sans-serif;color:#5E584D;margin:0;max-width:640px}
.logo{height:52px;align-self:flex-start}
.rings{position:absolute;right:-140px;bottom:-170px;width:620px;height:620px}
.rings circle{fill:none;stroke:#6B4E2E;stroke-opacity:.35}
.rule{position:absolute;left:80px;right:80px;top:150px;height:1px;background:#DCD5C7}
</style></head><body><div class="w">
<img class="logo" src="LOGO">
<div class="rule"></div>
<div><h1>Money, kept in <em>good order.</em></h1></div>
<p>Spreadsheet templates for Excel and Google Sheets. Every formula tested.</p>
<svg class="rings" viewBox="0 0 320 320"><circle cx="160" cy="160" r="150"/><circle cx="154" cy="166" r="124"/><circle cx="149" cy="171" r="100"/><circle cx="145" cy="175" r="78"/><circle cx="142" cy="178" r="58"/><circle cx="140" cy="180" r="40"/><circle cx="139" cy="181" r="24"/><circle cx="138" cy="182" r="10"/></svg>
</div></body></html>"""

async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        tmp = OUT / "_og.html"
        tmp.write_text(OG.replace("LOGO", (SITE / "assets" / "logo.svg").as_uri()))
        await pg.goto(tmp.as_uri()); await pg.wait_for_timeout(800)
        await pg.screenshot(path=str(OUT / "og.png")); tmp.unlink()
        for size, name in ((180, "apple-touch-icon.png"), (512, "icon-512.png")):
            pg2 = await b.new_page(viewport={"width": size, "height": size})
            h = OUT / "_icon.html"
            h.write_text(f'<body style="margin:0;background:#14130F"><img src="{(SITE / "assets" / "favicon.svg").as_uri()}" width="{size}" height="{size}" style="display:block"></body>')
            await pg2.goto(h.as_uri()); await pg2.wait_for_timeout(200)
            await pg2.screenshot(path=str(OUT / name)); h.unlink()
        await b.close()
    print("rendered", [f.name for f in OUT.iterdir()])

asyncio.run(main())
