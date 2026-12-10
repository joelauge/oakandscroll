"""Build listing.json, delivery files (xlsx, Start-Here.pdf, zips) and then compose images for every kept template."""
import json, os, shutil, sys, zipfile, html
from playwright.sync_api import sync_playwright
from common import *
from copy_data import C
import compose

PLAN = json.load(open(WORK + '/plan.json'))
E = html.escape
CATEGORY = "Paper & Party Supplies > Paper > Stationery > Design & Templates > Templates > Personal Finance Templates"
PAYMENT_LINE = 'Paid through Etsy checkout; Etsy handles payment, receipts and sales tax where required. Our fix-it promise covers the file.'
_R = json.load(open(ROOT + '/engine/tests/results.json'))
TESTED = {r['slug'] for r in _R['results']}  # templates with a worked example in engine/tests (LibreOffice recalculation)

AI_DISCLOSURE = ("How this was made: Oak & Scroll designs each template: what it tracks, the sheet layout, the formulas and the sample data. "
                 "We build the workbooks with software, including AI tools, and then check them: each workbook is recalculated and scanned for "
                 "formula errors before release. The spreadsheet screenshots in the listing photos are real renders of the file you download.")

BUNDLE_FILES = {
    'all-in-one-finance-planner': ['monthly-budget-spreadsheet', 'biweekly-paycheck-budget', 'expense-tracker', 'bill-calendar-tracker',
                                   'debt-snowball-avalanche-planner', 'sinking-funds-tracker', 'savings-goals-tracker', 'net-worth-tracker',
                                   'subscription-tracker', 'annual-financial-plan'],
    'budget-starter-bundle': ['monthly-budget-spreadsheet', 'debt-snowball-avalanche-planner', 'sinking-funds-tracker', 'subscription-tracker'],
}
NAMES = {x['slug']: x['name'] for x in CATALOG}

def limitations(x, p):
    s = x['slug']; a = x['archetype']; out = []
    if s.startswith('paycheck-calculator'):
        out.append('Tax figures are estimates from the example brackets and rates on the Tax Tables sheet (2027 edition). Update them each year from current government figures. Results are for planning; your pay stub can differ.')
    if s in ('tfsa-contribution-room-tracker', 'us-retirement-contribution-limits-tracker'):
        out.append('Government limits are typed into the file as published for the 2027 edition. Check them each year and update the limit cells when new figures are announced.')
    if a == 'business_side' and s != 'realtor-commission-income-planner':
        out.append('The tax set-aside and the Quarterly Tax sheet use rates you enter (example values included). Treat them as a savings guide and confirm what you owe with a tax professional.')
    if s == 'realtor-commission-income-planner':
        out.append('The tax set-aside is a percentage of net commission that you choose. Treat it as a savings guide and confirm what you owe with a tax professional.')
    if s in ('rrsp-contribution-deduction-tracker',):
        out.append('Tax figures are estimates from the example brackets on the Tax Tables sheet (2027 edition). Update them each year; credits other than the RRSP deduction are not modelled.')
    if s in ('resp-cesg-planner',):
        out.append('Grant rate and limits are example values you can edit on the Calculator. Additional CESG for lower incomes and provincial grants are not included.')
    if s in ('fhsa-home-savings-tracker', 'rrsp-vs-tfsa-calculator'):
        out.append('Limits and tax rates are values you enter (examples included). Check them against current CRA figures.')
    if s == 'student-loan-payoff-planner':
        out.append('Income-driven rules vary by plan and lender. The payment %, protected income, poverty guideline and forgiveness years are inputs you set to match your plan.')
    if s in ('retirement-savings-projection-us', 'retirement-savings-projection-canada'):
        out.append('Returns, salary growth and inflation are fixed rates you enter, and government benefits are your own estimates. Tax on withdrawals uses one average rate you enter.')
    if s in ('parental-leave-budget-canada',):
        out.append('EI benefit rates, weeks and maximum insurable earnings are example values you can edit. Check them against current Service Canada figures.')
    if s in ('parental-leave-budget-us',):
        out.append('Leave pay and state benefit amounts are values you enter from your employer and state program.')
    if s in ('mortgage-affordability-calculator-canada',):
        out.append('GDS/TDS limits, the stress-test floor, minimum down payment rules and CMHC premiums are example values you can edit. A lender makes the final decision.')
    if s in ('home-affordability-calculator-us',):
        out.append('DTI limits, PMI and tax rates are values you enter (28/36 is a common guideline). A lender makes the final decision.')
    if s == 'cross-border-cad-usd-budget':
        out.append('Exchange rates are typed into the Rates sheet; there is no live rate feed.')
    if s == 'car-lease-vs-buy-calculator':
        out.append("The car's value at the end comes from a yearly depreciation rate you enter.")
    if s == 'portfolio-rebalancing-calculator':
        out.append('Prices and values are typed in; there is no live price feed. Taxes and trading costs are not included.')
    if s == 'mortgage-payoff-extra-payments-us':
        out.append('Fixed-rate loans only. PMI uses the rate and the loan-to-value cut-off you enter.')
    if s in ('fire-calculator', 'compound-interest-calculator', 'financial-goals-dashboard', 'rent-vs-buy-calculator-canada', 'rent-vs-buy-calculator-us'):
        out.append('Projections use the fixed return and inflation rates you enter. Real returns change from year to year.')
    if s == 'cpp-oas-retirement-income-planner':
        out.append('Taxes and RRIF minimum withdrawals are not modelled (the file says so on the Calculator sheet). Returns are a fixed rate you enter.')
    if s == 'social-security-retirement-income-planner':
        out.append('Taxes and required minimum distributions are not modelled. Returns are a fixed rate you enter.')
    if s == 'safe-withdrawal-rate-calculator':
        out.append('Taxes are not modelled. Returns are one fixed rate, so the plan does not show sequence-of-returns risk.')
    if s == 'coast-fire-calculator':
        out.append('Uses one fixed real return (after inflation) that you enter.')
    if (s.startswith('mortgage') and s not in ('mortgage-affordability-calculator-canada', 'mortgage-payoff-extra-payments-us')) or s == 'credit-card-payoff-calculator':
        out.append('Fixed-rate loans only. Rate changes and renewals are not modelled.')
    if s == 'car-loan-calculator':
        out.append('Compares loan offers only. Leases are not modelled.')
    if s == 'debt-snowball-avalanche-planner':
        out.append('Room for 8 debts. Minimum payments are fixed amounts you enter.')
    if s in ('investment-portfolio-tracker', 'dividend-tracker'):
        out.append('Prices are typed in; there is no live price feed. In Google Sheets you can replace a price with a GOOGLEFINANCE formula yourself.')
    if a in ('budget', 'tracker', 'net_worth', 'event_budget', 'business_side', 'savings_goal') or s == 'roommate-expense-splitter':
        out.append('Nothing connects to your bank. You type or paste your own entries.')
    if s in BUNDLE_FILES:
        out.append('Each template is its own workbook; the files do not link to each other.')
    return out

def files_for(x):
    d = folder(x) + '/files'; os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        p = os.path.join(d, f); (shutil.rmtree(p) if os.path.isdir(p) else os.remove(p))
    s = x['slug']; out = []
    pdf = f"{d}/Start-Here.pdf"
    if s in BUNDLE_FILES:
        z = f"{d}/{s}.zip"
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(f"{TDIR}/{s}.xlsx", f"{s}.xlsx")
            for b in BUNDLE_FILES[s]: zf.write(f"{TDIR}/{b}.xlsx", f"{b}.xlsx")
        out = [z]
        zipped_pdf = True
    else:
        shutil.copy(f"{TDIR}/{s}.xlsx", f"{d}/{s}.xlsx"); out = [f"{d}/{s}.xlsx"]
    return d, out, pdf

def start_pdf_html(x, p, L):
    inside = ''.join(f"<li><b>{E(i['sheet'])}</b>: {E(i['text'])}</li>" for i in p['start']['inside'])
    steps = ''.join(f"<li><b>{E(i['title'])}.</b> {E(i['text'])}</li>" for i in p['start']['steps'])
    fname = f"{x['slug']}.zip" if x['slug'] in BUNDLE_FILES else f"{x['slug']}.xlsx"
    bundle = ''
    if x['slug'] in BUNDLE_FILES:
        bundle = f"<p class='note'>Unzip <b>{fname}</b> first (double-click it on Mac; right-click &gt; Extract All on Windows). Inside are {len(BUNDLE_FILES[x['slug']]) + 1} workbooks. Open <b>{x['slug']}.xlsx</b> first: its Contents sheet lists the others.</p>"
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>{compose.CSS.split('* {')[0]}
    @page {{ size: Letter; margin: 0; }}
    html,body {{ width: 8.5in; height: 11in; margin:0; background:#F6F2EA; color:#14130F; font-family:'IT'; }}
    .wrap {{ padding: 0.6in 0.7in; }}
    h1 {{ font-family:'IS'; font-weight:400; font-size: 34pt; margin: 18pt 0 2pt; line-height:1.05 }}
    h2 {{ font: 600 9pt 'IT'; letter-spacing:.14em; text-transform:uppercase; color:#6B4E2E; margin: 16pt 0 5pt; }}
    p, li {{ font: 400 9.6pt/1.45 'IT'; margin: 0 0 3pt; }}
    ol, ul {{ margin: 0; padding-left: 15pt; }}
    .cols {{ display:flex; gap: 0.35in; }} .cols > div {{ flex:1 }}
    .note {{ background:#EDE7DA; border-radius:6pt; padding:8pt 10pt; margin-top:8pt }}
    .foot {{ position:absolute; bottom:0.5in; left:0.7in; right:0.7in; border-top:1px solid #DCD5C7; padding-top:7pt; font: 400 8pt/1.4 'IT'; color:#5E584D }}
    svg {{ height: 30pt; width:auto }}
    </style></head><body><div class='wrap'>
    {compose.LOGO}
    <h1>{E(L['display_name'])}</h1>
    <p style='color:#5E584D'>Start here. One page, two ways to open your file.</p>
    {bundle}
    <div class='cols'><div>
      <h2>Open in Microsoft Excel</h2>
      <ol><li>Download <b>{fname}</b> from Etsy: You &gt; Purchases and reviews &gt; Download files.</li>
      <li>Double-click the file. It opens in Excel 2016 or later, Microsoft 365, or Excel for the web.</li>
      <li>If Excel shows a yellow <i>Protected View</i> bar, click <b>Enable Editing</b>. There are no macros to enable.</li></ol>
    </div><div>
      <h2>Open in Google Sheets</h2>
      <ol><li>Open Google Drive and choose <b>New &gt; File upload</b>. Pick the .xlsx file.</li>
      <li>Open it, then choose <b>File &gt; Save as Google Sheets</b>.</li>
      <li>Work in the new Google Sheets copy. Dropdowns, formulas and charts carry over.</li></ol>
    </div></div>
    <h2>Then, inside the workbook</h2><ol>{steps}</ol>
    <h2>What's inside</h2><ul>{inside}</ul>
    <p class='note'>Shaded cells are yours to type in. Unshaded cells hold formulas; leave them as they are. The file opens with sample data so you can see it working: select the shaded cells and press Delete to start fresh.</p>
    <h2>Need a hand?</h2>
    <p>Send us a message through Etsy. If a formula is wrong or the file will not open for you, we will fix it and send you the corrected file.</p>
    </div><div class='foot'>Oak &amp; Scroll · Personal Finance Tools · For personal use; please do not resell or share the file. For personal planning and education. Not financial, tax or legal advice.</div></body></html>"""

def kb(n):
    return f"{n/1024:.0f} KB" if n < 1024 * 1024 else f"{n/1024/1024:.1f} MB"

def description(x, p, L, files):
    t, lines, tags, _ = C[x['slug']]
    inside = '\n'.join(f"  - {i['sheet']}: {i['text']}" for i in [{'sheet': 'Start Here', 'text': 'setup steps, colour key and Google Sheets notes'}] + p['start']['inside'])
    if x['slug'] in BUNDLE_FILES:
        inc = (f"- 1 ZIP file ({files[0][1]}) holding {len(BUNDLE_FILES[x['slug']])} separate template workbooks plus a contents and planner workbook (.xlsx), and Start-Here.pdf:\n"
               f"  - {L['display_name']} hub workbook, {len(p['sheets'])} sheets:\n" + '\n'.join('    ' + l.strip() for l in inside.split('\n')) + '\n'
               + '\n'.join(f"  - {NAMES[b]}" for b in BUNDLE_FILES[x['slug']]))
    else:
        inc = f"- 1 Excel workbook (.xlsx, {files[0][1]}) with {len(p['sheets'])} sheets:\n{inside}"
    inc += "\n- Start-Here.pdf: one page on opening the file in Excel or Google Sheets"
    worked = ''
    if x['slug'] in TESTED:
        worked = ('\n- The hub workbook is checked against a worked example: a sample scenario with results worked out separately and compared with the workbook.' if x['slug'] in BUNDLE_FILES else
                  '\n- This template is checked against a worked example: a sample scenario with results worked out separately and compared with the workbook.')
    lim = '\n'.join('- ' + l for l in [
        'The file opens with sample data so you can see it working. Clear the shaded cells to start.',
        p['currency_note'] or 'Amounts use a currency format you can change via Format > Number.'] + limitations(x, p) + [
        'Built for a computer screen. Phone apps can open it, but the dashboards are hard to read on a phone.',
        'Apple Numbers is not supported. Charts can look slightly different in Google Sheets than in Excel.',
        'For your personal use. Please do not resell or share the file.'])
    return f"""{lines[0]}
{lines[1]}

WHAT'S INCLUDED
{inc}

WORKS IN
- Microsoft Excel 2016 or later: Microsoft 365, Excel 2019 and 2021, on Windows and Mac, plus Excel for the web
- Google Sheets, with a free Google account
- No macros, add-ins or scripts. Formulas are limited to functions available in both Excel 2016 and Google Sheets. Every file is recalculated and scanned for formula errors before release.{worked}

HOW DELIVERY WORKS
This is a digital download; nothing is shipped. Once payment clears, Etsy shows a Download files button under You > Purchases and reviews, and emails you a link. Download on a computer for the easiest setup.
{PAYMENT_LINE}

HOW TO OPEN IN GOOGLE SHEETS
1. Download the {'ZIP and unzip it' if x['slug'] in BUNDLE_FILES else '.xlsx file'} on your computer.
2. In Google Drive, choose New > File upload and pick the .xlsx file.
3. Open it and choose File > Save as Google Sheets. Work in that copy.

WHAT YOU NEED
- A computer with Excel 2016 or later, or a free Google account
- Your own numbers to replace the sample data

GOOD TO KNOW
{lim}

NOT FINANCIAL ADVICE
This template is for personal planning and education. It is not financial, tax, legal or investment advice. Check important decisions with a qualified professional.

OUR FIX-IT PROMISE
If a formula gives a wrong result or the file will not open for you, send us a message through Etsy. We will help you get it working, or fix the file and send you the corrected version.

{AI_DISCLOSURE}"""

def build(slugs=None, images=True):
    rows = []; listings = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page()
        for x in kept():
            if slugs and x['slug'] not in slugs: continue
            p = PLAN[x['slug']]; t, lines, tags, disp = C[x['slug']]
            d, deliver, pdf = files_for(x)
            L = {'display_name': disp or p['start']['title'] or x['name']}
            n_sheets = len(p['sheets'])
            hp = WORK + '/crops/_start.html'; open(hp, 'w').write(start_pdf_html(x, p, L))
            pg.goto('file://' + hp); pg.evaluate('document.fonts.ready'); pg.pdf(path=pdf, format='Letter', print_background=True, margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'})
            if x['slug'] in BUNDLE_FILES:
                with zipfile.ZipFile(deliver[0], 'a', zipfile.ZIP_DEFLATED) as zf: zf.write(pdf, 'Start-Here.pdf')
            files = [(os.path.basename(f), kb(os.path.getsize(f))) for f in deliver + [pdf]]
            # fallback zip of everything (for when .xlsx upload is refused)
            if x['slug'] not in BUNDLE_FILES:
                os.makedirs(d + '/fallback', exist_ok=True)
                with zipfile.ZipFile(f"{d}/fallback/{x['slug']}.zip", 'w', zipfile.ZIP_DEFLATED) as zf:
                    for f in deliver + [pdf]: zf.write(f, os.path.basename(f))
            charts = p['charts']
            hl0 = f"{len(BUNDLE_FILES[x['slug']]) + 1} workbooks in one ZIP" if x['slug'] in BUNDLE_FILES else f"{n_sheets} sheets"
            L.update({'hero_line': hl0 + (f" · {charts} chart{'s' if charts > 1 else ''}" if charts else '') + " · sample data included · no macros",
                      'inside_line': f"A Start Here guide plus {n_sheets - 1} working sheet{'s' if n_sheets > 2 else ''}, with sample data filled in.",
                      'files': files, 'bundle_files': [NAMES[b] for b in BUNDLE_FILES.get(x['slug'], [])]})
            listings[x['slug']] = L
            sec = SECTIONS[x['collection']]
            lj = {
                'rank': x['rank'], 'slug': x['slug'], 'shop': 'oakandscrollstudio',
                'title': t, 'title_chars': len(t),
                'description': description(x, p, L, files),
                'tags': tags,
                'price_usd': PRICES[x['slug']]['launch_usd'],
                'regular_usd': PRICES[x['slug']]['regular_usd'],
                'price_tier': PRICES[x['slug']]['tier'],
                'price_note': 'Launch price until about 25 reviews or 90 days, then regular_usd (catalog/prices.json).',
                'checked_against_worked_example': x['slug'] in TESTED,
                'section': sec,
                'category_path': CATEGORY,
                'core_details': {'who_made_it': 'I did', 'what_is_it': 'A finished product', 'when_made': '2020 - 2026', 'type': 'Digital'},
                'attributes_suggested': {'software': ['Microsoft Excel', 'Google Sheets'], 'file_format': 'XLSX', 'orientation': 'Landscape',
                                         'number_of_sheets': n_sheets, 'region': {'CA': 'Canada', 'US': 'United States'}.get(x['region'], 'Any')},
                'materials': ['Microsoft Excel workbook (.xlsx)', 'Google Sheets compatible', 'PDF quick-start guide'],
                'ai_disclosure': AI_DISCLOSURE,
                'production_partner': None,
                'digital_files_to_upload': [f for f, _ in files],
                'fallback_upload_if_xlsx_refused': None if x['slug'] in BUNDLE_FILES else f"files/fallback/{x['slug']}.zip",
                'images': [n + '.jpg' for n, _ in compose.BUILDERS],
                'unedited_image': '02-unedited-sheet.jpg (plain render of the workbook, no overlays or retouching)',
                'image_alt_text': [f"{L['display_name']} spreadsheet: {p['main']} sheet with sample data",
                                   f"Unedited render of the {p['main']} sheet as it opens",
                                   f"What's inside: {', '.join(p['sheets'])}",
                                   f"Close-up of the {p['features'][0]['sheet'] if p['features'] else p['main']} sheet",
                                   'Second feature close-up', 'How it works', 'Works in Excel and Google Sheets; files you download'],
                'source_workbook': f"templates/etsy/{x['slug']}.xlsx",
                'catalog_name': x['name'],
                'owner_review': ['Confirm the AI disclosure wording matches how the files were made.',
                                 'Read the Start Here sheet and Start-Here.pdf so the instructions are your own work (Etsy bans AI-generated instructions).',
                                 'Publish by hand after review; Etsy removes bot-generated listings with no human involvement.'],
            }
            json.dump(lj, open(folder(x) + '/listing.json', 'w'), indent=2, ensure_ascii=False)
            rows.append((x, lj, files))
            print('built', x['rank'], x['slug'], files, flush=True)
        b.close()
    json.dump(listings, open(WORK + '/listings_runtime.json', 'w'))
    if images:
        compose.run([r[0]['slug'] for r in rows], listings)
    return rows

if __name__ == '__main__':
    sl = sys.argv[1:] or None
    build(sl, images=True)
