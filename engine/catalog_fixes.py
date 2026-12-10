#!/usr/bin/env python3
"""Catalog corrections that go with engine builders.

    python engine/catalog_fixes.py            # apply to catalog/portfolio1000.json and catalog/top100.json
    python engine/catalog_fixes.py --sheets   # also write real sheet names from templates/manifest.json

Only these catalog fields are touched: params.builder, name, summary, sheets (never price_usd).
Every change is appended to engine/catalog_changes.json so it can be reviewed.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CAT = os.path.join(ROOT, "catalog")

# slug -> builder
BUILDER = {
    "rrsp-vs-tfsa-calculator": "rrsp_vs_tfsa", "car-lease-vs-buy-calculator": "lease_vs_buy",
    "debt-consolidation-calculator": "debt_consolidation", "mortgage-affordability-calculator-canada": "afford_ca",
    "home-affordability-calculator-us": "afford_us", "retirement-savings-projection-us": "retirement_projection",
    "retirement-savings-projection-canada": "retirement_projection",
    "realtor-commission-income-planner": "realtor_commission", "resp-cesg-planner": "resp_cesg",
    "fhsa-home-savings-tracker": "fhsa", "coast-fire-calculator": "coast_fire",
    "portfolio-rebalancing-calculator": "rebalance", "mortgage-payoff-extra-payments-us": "mortgage_payoff_us",
    "rrsp-contribution-deduction-tracker": "rrsp_deduction", "student-loan-payoff-planner": "student_loan_compare",
    "student-loan-repayment-plans-us": "student_loan_compare",
    "commission-calculator": "commission_plans", "ei-benefits-budget": "benefit_budget",
    "unemployment-budget-us": "benefit_budget", "quebec-paycheque-qpip": "qpip",
    "paycheck-calendar": "budget_paycheck", "gic-ladder": "ladder", "cd-treasury-ladder": "ladder",
    "i-bond-tracker": "ladder", "fund-fee-impact": "fee_impact", "rental-deal-analyzer": "rental_deal",
    "brrrr-analyzer": "rental_deal",
}
for _p in ("ontario", "toronto", "british-columbia", "quebec", "manitoba", "nova-scotia", "new-brunswick",
           "prince-edward-island", "alberta", "saskatchewan", "newfoundland-and-labrador"):
    BUILDER["closing-costs-" + _p] = "closing_costs"
ROADMAP = ("money-roadmap", "credit-building-plan", "kids-money-milestones", "college-funding-roadmap",
           "retirement-readiness-checklist", "debt-free-roadmap", "monthly-money-reset", "quarterly-money-review",
           "year-end-tax-checklist", "open-enrollment-planner")

PAYTAX_VARIANTS = {None, "", "overtime", "bonus", "raise", "hourly-to-salary", "net_to_gross", "marginal_rate",
                   "refund", "self_employed", "capital_gains", "offer_compare", "w2_vs_1099", "t4_vs_contract",
                   "childcare_vs_work"}

# slug -> {field: new value}; only where the old text promised something the file does not do
TEXT = {
    "student-loan-payoff-planner": {
        "name": "Student Loan Repayment Planner",
        "summary": "Compares standard, extended and income-driven repayment for all your student loans: monthly "
                   "payment, months to finish, total interest and any balance forgiven, plus the effect of paying extra."},
    "student-loan-repayment-plans-us": {
        "summary": "Compares standard, extended and income-driven repayment (payment set from income each year, "
                   "forgiveness after a set number of years) on payment, total paid and amount forgiven."},
    "retirement-savings-projection-us": {
        "summary": "Projects 401(k), IRA, HSA and taxable balances to retirement with salary growth and employer "
                   "match, then compares the income they support plus Social Security with your target."},
    "retirement-savings-projection-canada": {
        "summary": "Projects RRSP, TFSA, workplace pension and non-registered balances to retirement with salary "
                   "growth and employer match, then compares the income they support plus CPP and OAS with your target."},
    "resp-cesg-planner": {
        "summary": "Plans RESP contributions year by year to capture the full Canada Education Savings Grant, with "
                   "carry-forward of unused grant room, lifetime limits and growth to age 18."},
    "rrsp-contribution-deduction-tracker": {
        "name": "RRSP Deduction & Refund Estimator",
        "summary": "Works out how much of your RRSP contributions you can deduct this year, the tax refund it "
                   "creates at your province's rates, and what carries forward."},
    "mortgage-payoff-extra-payments-us": {
        "summary": "Shows how extra principal and a lump sum change the payoff date, total interest and the month "
                   "PMI drops off, with a 15-year loan for comparison."},
    "single-income-family-budget": {
        "summary": "Funds categories in priority order so essentials are covered first on one paycheck, and tracks "
                   "emergency-fund months and an income-protection checklist for the earner."},
    "realtor-commission-income-planner": {
        "summary": "Logs every closing and applies your brokerage split, annual cap, team split, referral and "
                   "transaction fees to show net commission income and the tax to set aside."},
    "car-lease-vs-buy-calculator": {
        "summary": "Compares the total cost of leasing (returning the car or buying it out) against financing and "
                   "owning over the same horizon, net of the car's resale value."},
    "debt-consolidation-calculator": {
        "summary": "Compares your current debts against one consolidation loan on monthly payment, debt-free date "
                   "and total interest plus fees."},
}


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def save(p, data):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
        fh.write("\n")


def plan(entry, extra_text=None):
    """Return {field: (old, new)} for one entry."""
    ch = {}
    slug = entry["slug"]
    p = entry.get("params") or {}
    want = BUILDER.get(slug)
    if not want and entry.get("archetype") == "tracker" and slug.endswith("-pay-log") and slug != "babysitter-payment-log":
        want = "pay_log"
    if not want and slug in ("roommate-expense-splitter", "long-distance-couple-expense-split",
                             "unmarried-couple-expense-split", "grocery-receipt-split"):
        want = "expense_split"
    if not want and entry.get("archetype") == "planner" and any(k in slug for k in ROADMAP) \
            and not (entry.get("params") or {}).get("bundle_of"):
        want = "roadmap"
    if not want and entry.get("archetype") == "calculator" and p.get("calc_type") == "paycheck":
        v = p.get("variant")
        if v in PAYTAX_VARIANTS:
            want = "paycheck"
    if want and p.get("builder") != want:
        ch["params.builder"] = (p.get("builder"), want)
    for k, v in {**TEXT.get(slug, {}), **((extra_text or {}).get(slug, {}))}.items():
        if entry.get(k) != v:
            ch[k] = (entry.get(k), v)
    return ch


def apply(entry, ch):
    for k, (_, new) in ch.items():
        if k == "params.builder":
            entry.setdefault("params", {})["builder"] = new
        else:
            entry[k] = new


def main(argv):
    sys.path.insert(0, HERE)
    import audit_text_data
    extra_text = audit_text_data.text_fixes()
    BUILDER.update(audit_text_data.EXTRA_BUILDERS)
    log_p = os.path.join(HERE, "catalog_changes.json")
    log = load(log_p) if os.path.exists(log_p) else []
    sheets = {}
    if "--sheets" in argv:
        for m in load(os.path.join(ROOT, "templates", "manifest.json")).get("templates", []):
            sheets[m["slug"]] = m["sheets"]
    for fn in ("portfolio1000.json", "top100.json"):
        path = os.path.join(CAT, fn)
        data = load(path)
        n = 0
        for e in data:
            ch = plan(e, extra_text)
            if e["slug"] in sheets and e.get("sheets") != sheets[e["slug"]]:
                ch["sheets"] = (e.get("sheets"), sheets[e["slug"]])
            if ch:
                apply(e, ch)
                n += 1
                if fn == "portfolio1000.json":
                    for k, (old, new) in ch.items():
                        log.append({"slug": e["slug"], "field": k, "old": old, "new": new})
        save(path, data)
        print(f"{fn}: {n} entries changed")
    save(log_p, log)


if __name__ == "__main__":
    main(sys.argv[1:])
