"""Round 4 screenshots at 1440 and 390 with console-error and overflow checks. Serve docs/ on :8834 first."""
import asyncio, sys
from playwright.async_api import async_playwright
BASE = "http://127.0.0.1:8834"; OUT = "/home/claude/oakandscroll/critique/r4"
PAGES = [("index", "/"), ("templates", "/templates.html"), ("detail", "/templates/biweekly-paycheck-budget/"),
         ("detail-debt", "/templates/debt-snowball-avalanche-planner/"), ("detail-bundle", "/templates/all-in-one-finance-planner/"),
         ("detail-child", "/templates/budget-for-50k-salary-us/"), ("detail-giving", "/templates/giving-fund/"), ("detail-10k", "/templates/10k-savings-challenge/"), ("detail-penny", "/templates/365-day-penny/"), ("detail-arrears", "/templates/mortgage-arrears-planner/"), ("detail-timeshare", "/templates/timeshare-exit-planner/"), ("redirect-efs", "/templates/savings-rate-tracker/"),
         ("family-salary", "/templates/budget-by-salary/"), ("family-challenges", "/templates/savings-challenges/"),
         ("collections", "/collections.html"), ("collection-debt", "/collections/debt-freedom/"), ("region-ca", "/collections/canada/"),
         ("testing", "/testing.html"), ("about", "/about.html"), ("journal", "/journal/"),
         ("article-debt", "/journal/debt-snowball-vs-avalanche.html"), ("article-tfsa", "/journal/tfsa-vs-rrsp.html"), ("refunds", "/refunds.html"),
         ("legacy-bad", "/template.html?slug=does-not-exist"), ("404", "/404.html")]
ONLY = set(sys.argv[1:])
async def main():
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in ((1440, 900, "d"), (390, 844, "m")):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            for n, path in PAGES:
                if ONLY and n not in ONLY: continue
                pg = await ctx.new_page()
                pg.on("console", lambda m, n=n, tag=tag: m.type == "error" and errs.append(f"{tag}/{n}: {m.text}"))
                pg.on("pageerror", lambda e, n=n, tag=tag: errs.append(f"{tag}/{n}: {e}"))
                await pg.goto(BASE + path, wait_until="networkidle"); await pg.wait_for_timeout(1500)
                await pg.screenshot(path=f"{OUT}/{n}-{tag}-fold.png")
                H = await pg.evaluate("document.body.scrollHeight"); y = 0
                while y < H: y += 700; await pg.mouse.wheel(0, 700); await pg.wait_for_timeout(60)
                await pg.wait_for_timeout(600)
                if tag == "m" and n.startswith("detail"):
                    await pg.evaluate("window.scrollTo(0, 1600)"); await pg.wait_for_timeout(600)
                    await pg.screenshot(path=f"{OUT}/{n}-{tag}-scrolled.png")
                await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f"{OUT}/{n}-{tag}-full.png", full_page=True)
                if await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth"): errs.append(f"{tag}/{n} overflow")
                await pg.close()
            pg = await ctx.new_page(); await pg.goto(BASE + "/", wait_until="domcontentloaded")
            for t in (300, 700, 1500):
                await pg.wait_for_timeout(t if t == 300 else t - 300)
            await pg.screenshot(path=f"{OUT}/hero-t1500-{tag}.png"); await pg.close()
            if tag == "m":
                pg = await ctx.new_page(); await pg.goto(BASE + "/templates.html", wait_until="networkidle")
                await pg.click("[data-filters-toggle]"); await pg.wait_for_timeout(500)
                await pg.screenshot(path=f"{OUT}/filters-sheet-m.png"); await pg.close()
            else:
                pg = await ctx.new_page(); await pg.goto(BASE + "/templates/debt-snowball-avalanche-planner/", wait_until="networkidle")
                await pg.click("[data-zoom]"); await pg.wait_for_timeout(500)
                await pg.screenshot(path=f"{OUT}/lightbox-d.png"); await pg.close()
            await ctx.close()
        await b.close()
    print("\n".join(errs) or "clean: no console errors, no overflow")
asyncio.run(main())
