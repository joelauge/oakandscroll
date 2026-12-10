"""Round 2 screenshots at 1440 and 390, console-error + overflow check. Serve site on :8822 first."""
import asyncio
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8822"; OUT="/home/claude/oakandscroll/critique/r2"
PAGES=[("index","/"),("templates","/templates.html"),("detail","/templates/biweekly-paycheck-budget/"),
       ("detail-bundle","/templates/all-in-one-finance-planner/"),("collections","/collections.html"),
       ("collection-debt","/collections/debt-freedom/"),("region-ca","/collections/canada/"),("about","/about.html"),
       ("journal","/journal/"),("article-debt","/journal/debt-snowball-vs-avalanche.html"),
       ("refunds","/refunds.html"),("legacy-bad","/template.html?slug=does-not-exist"),
       ("uk","/templates.html?region=UK"),("search-401k","/templates.html?q=401(k)"),("404","/404.html")]
async def main():
  errs=[]
  async with async_playwright() as p:
    b=await p.chromium.launch()
    for w,h,tag in ((1440,900,"d"),(390,844,"m")):
      ctx=await b.new_context(viewport={"width":w,"height":h})
      for n,path in PAGES:
        pg=await ctx.new_page()
        pg.on("console",lambda m,n=n:m.type=="error" and "/api/" not in m.text and errs.append(f"{tag}/{n}: {m.text}"))
        pg.on("pageerror",lambda e,n=n:errs.append(f"{tag}/{n}: {e}"))
        await pg.goto(BASE+path,wait_until="networkidle"); await pg.wait_for_timeout(1200)
        await pg.screenshot(path=f"{OUT}/{n}-{tag}-fold.png")
        H=await pg.evaluate("document.body.scrollHeight"); y=0
        while y<H: y+=700; await pg.mouse.wheel(0,700); await pg.wait_for_timeout(80)
        await pg.wait_for_timeout(700); await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/{n}-{tag}-full.png",full_page=True)
        if await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth"): errs.append(f"{tag}/{n} overflow")
        await pg.close()
      if tag=="m":
        pg=await ctx.new_page(); await pg.goto(BASE+"/",wait_until="networkidle"); await pg.click("[data-menu]"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/menu-open-m.png"); await pg.close()
      else:
        pg=await ctx.new_page(); await pg.goto(BASE+"/",wait_until="networkidle")
        await pg.evaluate("document.querySelector('[data-featured]').scrollIntoView()"); await pg.wait_for_timeout(900)
        await pg.hover("[data-featured] .card"); await pg.wait_for_timeout(500); await pg.screenshot(path=f"{OUT}/hover-card-d.png")
        print("401k:",await (await ctx.new_page()).evaluate("1"))
        for q in ["401k","401(k)","paycheque","paycheck","excel","budget excel","us"]:
          q2=await ctx.new_page(); await q2.goto(BASE+"/templates.html?q="+q,wait_until="networkidle"); await q2.wait_for_timeout(400)
          print("search",q,await q2.inner_text("[data-count]")); await q2.close()
        await pg.close()
      await ctx.close()
    await b.close()
  print("\n".join(errs) or "clean: no console errors, no overflow")
asyncio.run(main())
