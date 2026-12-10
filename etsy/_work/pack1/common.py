import json, os, re
ROOT = '/home/claude/oakandscroll'
ETSY = ROOT + '/etsy'
WORK = ETSY + '/_work'
CATALOG = json.load(open(ROOT + '/catalog/top100.json'))

# Templates not listed at launch, with the reason (checked against the actual workbook content).
SKIP = {
 'couples-budget': 'Workbook is the standard monthly budget; it has no cost-splitting or who-owes-whom logic the name implies (same layout as #2 Monthly Budget).',
 'student-loan-payoff-planner': 'Same Snowball/Avalanche debt planner as #4 with generic sample debts (credit cards, auto loan); nothing student-loan specific. Folded into #4.',
 'rrsp-vs-tfsa-calculator': 'Workbook is the TFSA/RRSP/FHSA room tracker; it does not compare after-tax RRSP vs TFSA outcomes.',
 'retirement-savings-projection-us': 'Workbook is the single-balance Compound Growth Calculator (#36); no 401(k)/IRA/HSA split or employer match.',
 'retirement-savings-projection-canada': 'Workbook is the single-balance Compound Growth Calculator (#36); no RRSP/TFSA/pension split.',
 'resp-cesg-planner': 'Generic savings-goals tracker; no CESG grant or carry-forward calculation.',
 'fhsa-home-savings-tracker': 'Generic savings-goals tracker with an FHSA goal; no FHSA annual/lifetime limit logic. FHSA room is covered by #26.',
 'rrsp-contribution-deduction-tracker': 'Same workbook as #26 TFSA room tracker (different sample numbers). RRSP keywords folded into #26.',
 'mortgage-payoff-extra-payments-us': 'Byte-for-byte same workbook as #21 Mortgage Amortization Calculator.',
 'single-income-family-budget': 'Same workbook as #2 Monthly Budget with different sample rows; no single-income features.',
 'irregular-income-budget': 'Standard monthly budget; no baseline-month or income-buffer logic the name promises.',
 'portfolio-rebalancing-calculator': 'Byte-for-byte same workbook as #25 Investment Portfolio Tracker (which already has target, drift and buy/sell columns). Keywords folded into #25.',
 'realtor-commission-income-planner': 'Generic side-income P&L workbook; no commission split or brokerage-fee logic.',
 'car-lease-vs-buy-calculator': 'Workbook is the 4-offer car loan comparison (#47); no lease modelling.',
 'debt-consolidation-calculator': 'Workbook is the 4-offer car loan comparison (#47); no current-debts vs consolidation comparison.',
 'coast-fire-calculator': 'Byte-for-byte same workbook as #17 FIRE Calculator (which already shows the Coast FIRE number). Keywords folded into #17.',
 'cross-border-cad-usd-budget': 'Standard monthly budget; no currency conversion.',
 'parental-leave-budget-canada': 'Canadian household budget with different sample rows; no EI benefit estimate.',
 'parental-leave-budget-us': 'Standard monthly budget; no leave-income modelling.',
 'mortgage-affordability-calculator-canada': 'Workbook is the mortgage amortization calculator; no GDS/TDS, stress test or CMHC logic.',
 'home-affordability-calculator-us': 'Byte-for-byte same workbook as #21; no DTI-based affordability logic.',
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
