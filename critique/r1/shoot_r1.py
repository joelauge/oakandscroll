import asyncio
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8811"; OUT="/home/claude/oakandscroll/critique/r1"
PAGES=[("index","/"),("templates","/templates.html"),("detail","/template.html?slug=biweekly-paycheck-budget"),("collections","/collections.html"),("about","/about.html"),("journal","/journal/")]
async def main():
  errs=[]
  async with async_playwright() as p:
    b=await p.chromium.launch()
    for w,h,tag in ((1440,900,"d"),(390,844,"m")):
      ctx=await b.new_context(viewport={"width":w,"height":h})
      for n,path in PAGES:
        pg=await ctx.new_page()
        pg.on("console",lambda m,n=n:m.type=="error" and errs.append(f"{tag}/{n}: {m.text}"))
        pg.on("pageerror",lambda e,n=n:errs.append(f"{tag}/{n}: {e}"))
        await pg.goto(BASE+path,wait_until="networkidle")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=f"{OUT}/{n}-{tag}-fold.png")
        # scroll through to trigger reveals
        H=await pg.evaluate("document.body.scrollHeight")
        y=0
        while y<H:
          y+=600; await pg.mouse.wheel(0,600); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(800)
        await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/{n}-{tag}-full.png",full_page=True)
        ov=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth")
        if ov: errs.append(f"{tag}/{n} overflow")
        await pg.close()
      await ctx.close()
    await b.close()
  print("\n".join(errs) or "clean")
asyncio.run(main())
