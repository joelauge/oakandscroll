"""Map every top-100 slug to a recommended price tier -> pricing/recommended_prices.csv"""
import json, csv, pathlib

HERE = pathlib.Path(__file__).parent
cat = json.load(open(HERE.parent / "catalog" / "top100.json"))
CAD_PER_USD = 1.39  # assumed; check the live rate before setting CAD listings

# tier: (regular USD, launch USD, rationale)
TIERS = {
    "A_flagship": (14.99, 9.99, "Flagship annual/paycheck system; incumbents' flagships sell at $12-17 after their sale price with 100-600 reviews"),
    "B_core": (9.99, 6.99, "Core budget/debt/savings/net-worth tool; established-shop median for these is ~$5-10"),
    "C_simple": (6.99, 4.99, "Single-purpose tracker/calculator; market cluster $2-6, priced at top of it"),
    "D_entry": (4.99, 3.99, "Entry/impulse item and traffic driver; under-$5 band holds the highest-review listings"),
    "E_canada_accounts": (8.99, 6.99, "Canada registered-account tool; thin competition (TFSA/FHSA trackers at $3-4 from a 146-sale shop)"),
    "F_retirement_planner": (12.99, 9.99, "Government-benefit retirement income planner; specialised, few direct competitors"),
    "G_business": (14.99, 11.99, "Side-income/business tool; comparable listings $10-25 (TheWeeklyCrew rental $24.96, bookkeeping $9.95-13.23)"),
    "G_business_premium": (19.99, 14.99, "Multi-sheet business/landlord tool; comparable $20-29, niche bookkeeping bundles to $149"),
    "H_starter_bundle": (19.99, 14.99, "4-template bundle at ~54% of singles total; big-shop 4-packs sell at ~$21"),
    "H_all_in_one": (29.99, 24.99, "10-template linked system at ~30% of singles total; market all-in-ones $11-22, only business bundles exceed $40"),
}
T = {}
def put(tier, *slugs):
    for s in slugs:
        T[s] = tier

put("A_flagship", "biweekly-paycheck-budget", "annual-budget-dashboard", "semi-monthly-paycheck-budget",
    "irregular-income-budget", "couples-budget", "family-budget", "canadian-household-budget",
    "annual-financial-plan", "family-financial-binder", "cross-border-cad-usd-budget")
put("B_core", "monthly-budget-spreadsheet", "zero-based-budget", "50-30-20-budget", "weekly-budget-planner",
    "debt-snowball-avalanche-planner", "sinking-funds-tracker", "net-worth-tracker", "cash-envelope-budget",
    "student-loan-payoff-planner", "dividend-tracker", "investment-portfolio-tracker", "fire-calculator",
    "wedding-budget-planner", "home-renovation-budget", "baby-budget-planner", "financial-goals-dashboard",
    "single-income-family-budget", "retirement-budget", "net-worth-tracker-canada", "net-worth-tracker-us",
    "mortgage-amortization-calculator", "rent-vs-buy-calculator-canada", "rent-vs-buy-calculator-us",
    "mortgage-prepayment-calculator-canada", "mortgage-payoff-extra-payments-us", "parental-leave-budget-canada",
    "parental-leave-budget-us", "safe-withdrawal-rate-calculator", "portfolio-rebalancing-calculator",
    "retirement-savings-projection-us", "retirement-savings-projection-canada")
put("C_simple", "expense-tracker", "savings-goals-tracker", "bill-calendar-tracker", "emergency-fund-tracker",
    "subscription-tracker", "credit-card-payoff-calculator", "income-tracker", "compound-interest-calculator",
    "christmas-holiday-budget", "vacation-budget-planner", "moving-budget-planner", "car-loan-calculator",
    "car-lease-vs-buy-calculator", "debt-consolidation-calculator", "house-down-payment-savings-planner",
    "home-closing-costs-budget", "coast-fire-calculator", "medical-bills-tracker", "utility-bills-tracker",
    "credit-card-rewards-tracker", "grocery-budget-tracker", "college-student-budget",
    "us-retirement-contribution-limits-tracker", "hsa-receipts-tracker", "529-college-savings-planner",
    "paycheck-calculator-us", "paycheck-calculator-canada", "mortgage-affordability-calculator-canada",
    "home-affordability-calculator-us", "us-tax-deduction-organizer", "canada-tax-receipts-organizer",
    "savings-challenge-bundle")
put("D_entry", "52-week-savings-challenge", "100-envelope-challenge", "no-spend-challenge-tracker",
    "savings-rate-calculator", "back-to-school-budget", "birthday-party-budget", "kids-savings-allowance-tracker",
    "teen-first-budget", "money-date-weekly-check-in", "roommate-expense-splitter")
put("E_canada_accounts", "tfsa-contribution-room-tracker", "rrsp-vs-tfsa-calculator", "fhsa-home-savings-tracker",
    "resp-cesg-planner", "rrsp-contribution-deduction-tracker")
put("F_retirement_planner", "cpp-oas-retirement-income-planner", "social-security-retirement-income-planner")
put("G_business", "etsy-seller-profit-tracker", "freelancer-tax-set-aside-us", "self-employed-tax-set-aside-canada",
    "realtor-commission-income-planner", "side-hustle-income-tracker", "gig-driver-mileage-expense-tracker")
put("G_business_premium", "rental-property-tracker", "small-business-bookkeeping")
put("H_starter_bundle", "budget-starter-bundle")
put("H_all_in_one", "all-in-one-finance-planner")

missing = [x["slug"] for x in cat if x["slug"] not in T]
assert not missing, missing
regular = {s: TIERS[t][0] for s, t in T.items()}

rows = []
for x in cat:
    s = x["slug"]; t = T[s]; reg, launch, why = TIERS[t]
    bundle_of = x["params"].get("bundle_of") if isinstance(x["params"], dict) else None
    sep = round(sum(regular[b] for b in bundle_of), 2) if bundle_of else ""
    rows.append(dict(rank=x["rank"], slug=s, name=x["name"], archetype=x["archetype"], collection=x["collection"],
                     region=x["region"], current_price_usd=x["price_usd"], tier=t,
                     launch_price_usd=launch, regular_price_usd=reg,
                     change_vs_current_usd=round(reg - x["price_usd"], 2),
                     regular_price_cad_if_cad_shop=round(round(reg * CAD_PER_USD) - 0.01, 2),
                     bundle_singles_total_usd=sep,
                     bundle_discount_vs_singles=f"{round(100*(1-reg/sep))}%" if sep else "",
                     rationale=why))
with open(HERE / "recommended_prices.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

from collections import Counter
print(Counter(T.values()))
cur = sum(x["price_usd"] for x in cat); new = sum(regular.values())
print("current sum", cur, "regular sum", round(new, 2), "launch sum", round(sum(TIERS[T[s]][1] for s in T), 2))
import statistics as st
print("current median", st.median(x["price_usd"] for x in cat), "regular median", st.median(regular.values()))
for r in rows:
    if r["bundle_singles_total_usd"]:
        print(r["slug"], r["regular_price_usd"], r["bundle_singles_total_usd"], r["bundle_discount_vs_singles"])
