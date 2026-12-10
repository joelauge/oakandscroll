#!/usr/bin/env python3
"""Screenshot key pages at desktop (1440) and mobile (390). Serve site first:
   cd site && python3 -m http.server 8765"""
import asyncio, sys
from playwright.async_api import async_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
OUT = "/home/claude/oakandscroll/critique/screens"
PAGES = [("index", "/"), ("templates", "/templates.html"), ("template-detail", "/template.html?slug=zero-based-budget"),
         ("collections", "/collections.html"), ("about", "/about.html"), ("journal", "/journal/"),
         ("article-debt", "/journal/debt-snowball-vs-avalanche.html"), ("404", "/404.html")]
async def main():
    errors = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in ((1440, 900, "desktop"), (390, 844, "mobile")):
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            for name, path in PAGES:
                pg = await ctx.new_page()
                pg.on("console", lambda m, n=name: m.type == "error" and errors.append(f"{tag}/{n}: {m.text}"))
                pg.on("pageerror", lambda e, n=name: errors.append(f"{tag}/{n}: {e}"))
                await pg.goto(BASE + path, wait_until="networkidle")
                # reveal everything for full-page capture
                await pg.evaluate("document.querySelectorAll('.reveal,.rings-art').forEach(e=>e.classList.add('is-in'))")
                await pg.wait_for_timeout(3200 if name == "index" else 900)
                await pg.screenshot(path=f"{OUT}/{name}-{tag}.png", full_page=True)
                ow = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                if ow: errors.append(f"{tag}/{name}: horizontal overflow")
                await pg.close()
            await ctx.close()
        await b.close()
    print("\n".join(errors) or "no console errors / overflow")
asyncio.run(main())
