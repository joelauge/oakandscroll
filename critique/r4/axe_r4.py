"""axe-core WCAG 2.1 AA scan of key pages (desktop + mobile). Serve site on :8834 first."""
import asyncio, json
from playwright.async_api import async_playwright
AXE=open("/tmp/axe/node_modules/axe-core/axe.min.js").read()
B="http://127.0.0.1:8834"
PAGES=["/templates/debt-snowball-avalanche-planner/","/templates/budget-for-50k-salary-us/","/templates/budget-by-salary/","/templates/savings-challenges/","/collections/debt-freedom/","/testing.html","/journal/zero-based-budget.html","/","/templates.html","/templates/biweekly-paycheck-budget/","/templates/all-in-one-finance-planner/","/collections.html",
       "/collections/canada/","/about.html","/journal/","/journal/debt-snowball-vs-avalanche.html","/refunds.html","/terms.html",
       "/privacy.html","/template.html?slug=nope","/404.html","/templates/10k-savings-challenge/","/templates/mortgage-arrears-planner/","/templates/timeshare-exit-planner/","/templates/365-day-penny/"]
async def main():
  out={}
  async with async_playwright() as p:
    b=await p.chromium.launch()
    for w in (1440,390):
      ctx=await b.new_context(viewport={"width":w,"height":900}, reduced_motion="reduce")
      for path in PAGES:
        pg=await ctx.new_page(); await pg.goto(B+path,wait_until="networkidle"); await pg.wait_for_timeout(700)
        await pg.evaluate("document.querySelectorAll('.reveal').forEach(e=>e.classList.add('is-in'))")
        await pg.add_script_tag(content=AXE)
        r=await pg.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}})")
        for v in r["violations"]:
          k=f'{v["id"]} ({v["impact"]})'
          out.setdefault(k,set()).add(f"{w}:{path} x{len(v['nodes'])} e.g. {v['nodes'][0]['target']}")
        await pg.close()
      await ctx.close()
    await b.close()
  if not out: print("axe: 0 violations"); return
  for k,v in out.items(): print(k); [print("   ",x) for x in sorted(v)]
asyncio.run(main())
