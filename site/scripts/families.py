"""Near-duplicate families.

Many catalog items share one workbook layout and differ only in their name, region, period or a few
sample categories (salary bands, occupations, provinces, savings challenges, event types...).
Each family gets one indexable page at /templates/<family-slug>/ with a variant table and a buyer's
guide. Members keep their own product page for people who follow a link, but carry
`noindex,follow`, link up to the family page and stay out of sitemap.xml. A member ranked in the
top 100 (the first Etsy listings) stays indexable as the family's flagship.

RULES is ordered: the first matching rule wins. `match` gets the slim item and returns True/False.
"""
import re

OCCUPATIONS = ("nurse|teacher|server-bartender|medical-resident|tech-worker|first-responder|flight-attendant|"
               "rotational-worker|seasonal-worker|retail-hourly|clergy|apprentice|pilot|social-worker|"
               "ece-childcare-worker|sales-rep|service-member|trucker|freelancer|realtor|hairstylist|tradesperson|"
               "musician|photographer|farmer|virtual-assistant|content-creator|consultant|tutor|personal-trainer|"
               "home-daycare|delivery-courier|physician|insurance-agent|writer-author|graphic-designer|"
               "massage-therapist|esthetician-nail-tech|tattoo-artist")
PROVINCES = ("ontario|quebec|british-columbia|alberta|manitoba|saskatchewan|nova-scotia|new-brunswick|"
             "newfoundland-and-labrador|prince-edward-island|yukon|northwest-territories|nunavut|toronto")
LANG = re.compile(r"quebec|presupuesto|pago-de|control-de|fondos-de|patrimonio|envio-de|remboursement|"
                  r"suivi-|budget-mensuel|budget-par-paie|budget-famille|budget-mariage|valeur-nette|"
                  r"droits-celi|paie-nette|reee-|fonds-prevoyance|travailleur-autonome")


def _s(rx):
    r = re.compile(rx)
    return lambda it: bool(r.search(it["slug"]))


def _arch(a, rx=None):
    r = re.compile(rx) if rx else None
    return lambda it: it["archetype"] == a and (r is None or bool(r.search(it["slug"])))


RULES = [
    # --- budgets
    {"slug": "budget-by-salary", "name": "Budget by Salary",
     "match": _s(r"^budget-for-\d+k-salary-")},
    {"slug": "household-budget-by-province", "name": "Household Budget by Province",
     "match": _s(rf"^({PROVINCES})-household-budget$|^canadian-household-budget$")},
    {"slug": "budget-by-occupation", "name": "Budget by Occupation",
     "match": lambda it: it["archetype"] == "budget" and bool(re.match(rf"^({OCCUPATIONS})-budget-(canada|us)$", it["slug"]))},
    {"slug": "zero-based-budgets", "name": "Zero-Based Budget",
     "match": _s(r"^((weekly|biweekly|semi-monthly)-)?zero-based-budget$")},
    {"slug": "50-30-20-budgets", "name": "50/30/20 Budget",
     "match": _s(r"^((weekly|biweekly|semi-monthly)-)?50-30-20-budget$")},
    {"slug": "percentage-rule-budgets", "name": "Percentage-Rule Budget (60/30/10, 70/20/10, 80/20)",
     "match": _s(r"^(weekly|biweekly|semi-monthly|monthly)-(60-30-10|70-20-10|80-20)-budget$")},
    {"slug": "cash-envelope-budgets", "name": "Cash Envelope Budget",
     "match": _s(r"^((weekly|biweekly|semi-monthly|monthly)-)?cash-envelope-budget$")},
    {"slug": "pay-yourself-first-budgets", "name": "Pay-Yourself-First Budget",
     "match": _s(r"^(weekly|biweekly|semi-monthly|monthly)-pay-yourself-first-budget$")},
    {"slug": "paycheck-budgets", "name": "Paycheck Budget",
     "match": _s(r"^(weekly|biweekly|semi-monthly|monthly)-paycheck-budget$")},
    {"slug": "budget-by-life-stage", "name": "Budget by Life Stage",
     "match": lambda it: it["archetype"] == "budget" and it["collection"] in ("households", "retirement")
     and not LANG.search(it["slug"])},
    # --- savings
    {"slug": "savings-challenges", "name": "Savings Challenge",
     "match": lambda it: it["archetype"] == "savings_goal" and bool(re.search(
         r"challenge|envelope|penny|52-week|26-paycheck|no-spend|round-up|save-one-percent|1000-in-30|savings-grid", it["slug"]))},
    {"slug": "sinking-funds-by-occupation", "name": "Sinking Funds by Occupation",
     "match": _s(rf"^({OCCUPATIONS})-sinking-funds$")},
    {"slug": "savings-goals-by-life-stage", "name": "Savings Goals by Life Stage",
     "match": _s(r"-savings-goals$")},
    {"slug": "savings-funds-by-goal", "name": "Savings Fund by Goal",
     "match": lambda it: it["archetype"] == "savings_goal" and bool(re.search(r"-fund$|^new-car$|fund-", it["slug"]))
     and not LANG.search(it["slug"])},
    # --- debt
    {"slug": "debt-payoff-by-debt-type", "name": "Debt Payoff Planner by Debt Type",
     "match": lambda it: it["archetype"] == "debt" and not LANG.search(it["slug"])},
    # --- side income
    {"slug": "income-and-tax-tracker-by-occupation", "name": "Income and Tax Tracker by Occupation",
     "match": _s(r"-income-and-tax-tracker-(canada|us)$")},
    {"slug": "small-business-trackers", "name": "Small Business Profit Tracker",
     "match": lambda it: it["archetype"] == "business_side" and not LANG.search(it["slug"])},
    {"slug": "pay-logs-by-occupation", "name": "Pay Log by Occupation",
     "match": _s(r"-pay-log$")},
    # --- pay and tax
    {"slug": "paycheck-calculator-by-state", "name": "Paycheck Calculator by State",
     "match": _s(r"^paycheck-calculator-(?!us$|canada$)")},
    {"slug": "paycheque-calculator-by-province", "name": "Paycheque Calculator by Province",
     "match": _s(r"^paycheque-calculator-")},
    {"slug": "self-employed-tax-calculator-by-region", "name": "Self-Employed Tax Calculator by Province or State",
     "match": _s(r"^self-employed-tax-calculator-")},
    # --- life events
    {"slug": "closing-cost-budgets", "name": "Home Closing Costs Budget",
     "match": _s(rf"^closing-costs-({PROVINCES})$|^home-closing-costs-budget$")},
    {"slug": "wedding-budgets", "name": "Wedding Budget",
     "match": lambda it: it["archetype"] == "event_budget" and bool(re.search(
         r"wedding|elopement|vow-renewal|engagement|bridal|rehearsal|bachelor|honeymoon", it["slug"])) and not LANG.search(it["slug"])},
    {"slug": "holiday-budgets", "name": "Holiday and Celebration Budget",
     "match": lambda it: it["archetype"] == "event_budget" and bool(re.search(
         r"christmas|hanukkah|diwali|eid|kwanzaa|easter|halloween|valentines|thanksgiving|lunar|passover|"
         r"black-friday|holiday-hosting|stocking|mothers-fathers|canada-day|teacher-gifts|cookie", it["slug"]))},
    {"slug": "trip-budgets", "name": "Trip and Vacation Budget",
     "match": lambda it: it["archetype"] == "event_budget" and bool(re.search(
         r"trip|vacation|cruise|all-inclusive|backpacking|spring-break|snowbird|hajj|family-reunion|camping|"
         r"festival|disney|theme-park", it["slug"]))},
    {"slug": "home-project-budgets", "name": "Home Renovation and Project Budget",
     "match": lambda it: it["archetype"] == "event_budget" and bool(re.search(
         r"renovation|reno|basement|deck|roof|flooring|landscaping|secondary-suite|home-office|heat-pump", it["slug"]))},
    {"slug": "baby-budgets", "name": "Baby and New Parent Budget",
     "match": lambda it: it["archetype"] == "event_budget" and bool(re.search(
         r"baby|nursery|newborn|twins|fertility|adoption|gender-reveal", it["slug"]))},
    {"slug": "moving-budgets", "name": "Moving Budget",
     "match": lambda it: it["archetype"] == "event_budget" and bool(re.search(
         r"mov|pcs|downsizing|first-apartment|dorm", it["slug"]))},
    {"slug": "party-budgets", "name": "Party and Milestone Budget",
     "match": lambda it: it["archetype"] == "event_budget" and not LANG.search(it["slug"])},
    # --- trackers, planners, wealth
    {"slug": "spending-trackers", "name": "Spending Tracker by Category",
     "match": lambda it: it["archetype"] == "tracker" and not LANG.search(it["slug"])},
    {"slug": "money-roadmaps", "name": "Money Roadmap by Life Stage",
     "match": _s(r"-money-roadmap$|-roadmap$")},
    {"slug": "fire-calculators", "name": "FIRE Calculator",
     "match": _s(r"fire-calculator|fire-couples|savings-rate-to-fi")},
    {"slug": "net-worth-trackers", "name": "Net Worth Tracker",
     "match": lambda it: it["archetype"] == "net_worth" and not LANG.search(it["slug"])},
    {"slug": "bundles-by-occupation", "name": "Template Bundle by Occupation",
     "match": _s(rf"^({OCCUPATIONS}|gig-driver|etsy-seller|side-hustle|landlord)-bundle(-canada|-us)?$|^freelancer-bundle-")},
    {"slug": "bundles-by-life-stage", "name": "Template Bundle by Life Stage",
     "match": lambda it: it["collection"] == "bundles" and it["rank"] > 30},
    {"slug": "french-and-spanish", "name": "French and Spanish Titled Templates",
     "match": lambda it: bool(LANG.search(it["slug"]))},
]

FLAGSHIP_RANK = 100


def assign(items):
    """Returns ({family_slug: {"rule": rule, "members": [items]}}, {item_slug: family_slug})."""
    fams, of = {}, {}
    for it in items:
        if it.get("hero"):  # hero products are their own pages, never a family member
            continue
        for rule in RULES:
            if rule["match"](it):
                fams.setdefault(rule["slug"], {"rule": rule, "members": []})["members"].append(it)
                of[it["slug"]] = rule["slug"]
                break
    # a "family" of one is just a product
    for fs in [k for k, v in fams.items() if len(v["members"]) < 2]:
        for m in fams[fs]["members"]:
            of.pop(m["slug"], None)
        fams.pop(fs)
    return fams, of


def indexable(it, of):
    """Product pages that stay in the index: not in a family, or a family member ranked in the top 100."""
    return it["slug"] not in of or it["rank"] <= FLAGSHIP_RANK
