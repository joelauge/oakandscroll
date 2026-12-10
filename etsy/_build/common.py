import json, os, re
ROOT = '/home/claude/oakandscroll'
ETSY = ROOT + '/etsy'
WORK = ETSY + '/_work'
CATALOG = json.load(open(ROOT + '/catalog/top100.json'))

# Etsy edition of each workbook (no oakandscroll.com mentions). All listings, renders and zips use these files.
TDIR = ROOT + '/templates/etsy'
PRICES = json.load(open(ROOT + '/catalog/prices.json'))['prices']

# Top-100 entries not listed, with the reason. Pack 2 rule: skip only where engine/AUDIT.csv still marks the
# workbook as identical to another top-100 entry AND sheet names + formulas match (checked in _build/dups.py).
SKIP = {
 'rent-vs-buy-calculator-us': 'Identical workbook to #45 Rent vs Buy Calculator (Canada): AUDIT.csv lists them as twins, and the sheet names and all 277 formulas match. Only the sample numbers, currency format and spelling differ. Listed once as #45.',
}

SECTIONS = {
 'foundations': 'Budgets & Trackers', 'debt-freedom': 'Debt Payoff', 'savings-goals': 'Savings & Sinking Funds',
 'wealth-investing': 'Investing & Retirement', 'retirement': 'Investing & Retirement', 'canada': 'Canada (CAD)',
 'usa': 'United States (USD)', 'life-events': 'Life Events', 'side-income': 'Side Income & Business',
 'households': 'Households & Families', 'bundles': 'Bundles',
}
SECTION_ORDER = ['Budgets & Trackers','Debt Payoff','Savings & Sinking Funds','Investing & Retirement','Side Income & Business',
                 'Life Events','Households & Families','Canada (CAD)','United States (USD)','Bundles']

def kept():
    return [x for x in CATALOG if x['slug'] not in SKIP]

def folder(x):
    return f"{ETSY}/listings/{x['rank']:03d}-{x['slug']}"
