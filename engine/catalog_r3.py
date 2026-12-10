#!/usr/bin/env python3
"""Round-3 catalog corrections: builders for challenges/arrears/exits, honest names and summaries, slug moves.

    python engine/catalog_r3.py          # apply to catalog/portfolio1000.json and catalog/top100.json

Fields touched: params.builder, params.*, name, summary, slug (moves only), etsy_title. Every change is appended to
engine/catalog_changes.json. Prices are never touched here (catalog/prices.json keys are renamed for slug moves).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CAT = os.path.join(ROOT, "catalog")

BUILDER = {"mortgage-arrears-planner": "arrears", "rent-arrears-planner": "arrears",
           "cra-tax-debt-payoff-planner": "arrears", "irs-tax-debt-payoff-planner": "arrears",
           "overdraft-exit-planner": "overdraft_exit", "car-title-loan-exit-planner": "title_loan_exit",
           "timeshare-exit-planner": "timeshare_exit"}

TEXT = {
    "mortgage-arrears-planner": {
        "summary": "Adds missed or short mortgage payments and fees into an arrears balance, then plans a catch-up "
                   "payment on top of the regular payment, with interest on arrears, the caught-up date and a lender "
                   "contact log."},
    "rent-arrears-planner": {
        "summary": "Adds missed or short rent payments and late fees into an arrears balance, then plans a catch-up "
                   "payment on top of monthly rent, with the caught-up date and a landlord contact log."},
    "cra-tax-debt-payoff-planner": {
        "summary": "Adds balances owing by tax year and penalties, applies arrears interest at the rate on your notice, "
                   "and plans a monthly payment arrangement alongside current-year instalments, with the payoff date "
                   "and a CRA contact log."},
    "irs-tax-debt-payoff-planner": {
        "summary": "Adds balances by tax year and penalties, applies interest and the monthly failure-to-pay penalty, "
                   "and plans an installment agreement payment alongside current-year estimated tax, with the payoff "
                   "date and an IRS contact log."},
    "overdraft-exit-planner": {
        "summary": "Shows the month you are out of your overdraft paying a set amount each month, the interest and "
                   "fees paid on the way, the cost of staying overdrawn for a year, and when a cash cushion is rebuilt."},
    "car-title-loan-exit-planner": {
        "summary": "Compares three ways out of a car title loan (keep renewing, pay it down, or refinance at a lower "
                   "rate) on monthly payment, months until the title is back and total fees."},
    "timeshare-exit-planner": {
        "name": "Timeshare Exit Cost Calculator",
        "summary": "Compares the cost of keeping a timeshare (rising maintenance fees, assessments, loan payments) over "
                   "the years you choose with the net cost of a deed-back, a resale or an exit company, and shows the "
                   "breakeven year.",
        "etsy_title": "Timeshare Exit Cost Calculator Spreadsheet | Google Sheets & Excel | Keep vs Exit, Maintenance Fees"},
}

BUILDER.update({"utility-arrears-planner": "arrears"})
TEXT.update({
    "utility-arrears-planner": {
        "params.method": "single",
        "summary": "Adds past-due utility bills and late charges into an arrears balance and plans a catch-up payment "
                   "on top of current bills, with the caught-up date and a contact log for arrangements and shut-off "
                   "notices."},
    "fire-couples-calculator": {
        "name": "Household FIRE Calculator",
        "etsy_title": "Household FIRE Calculator Spreadsheet | Google Sheets & Excel | Financial Independence, Coast FIRE"},
    "dink-savings-goals": {"name": "DINK Savings Goals"},
    "dink-budget-us": {"params.method": "shared",
                       "summary": "Monthly budget for dual-income couples without kids: shared costs split 50/50, by "
                                  "income or your own ratio, with who owes whom, plus travel, dining and 401(k) lines."},
    "dink-budget-canada": {"params.method": "shared",
                           "summary": "Monthly budget for dual-income couples without kids: shared costs split 50/50, by "
                                      "income or your own ratio, with who owes whom, plus travel, dining and RRSP/TFSA lines."},
    "mortgage-vs-invest": {"params.prepayment": ["annual lump sum", "payment increase"],
                           "summary": "Shows how a lump sum each year, a higher regular payment and extra payments "
                                      "shorten a mortgage and the interest they save, with a full amortization schedule."},
    "retirement-readiness-checklist": {
        "summary": "A five-year plan of decisions to make before retiring, each scheduled in months from today, with "
                   "status and progress by area."},
    "sales-rep-budget-us": {"params.income_lines": ["Base salary", "Commission", "Bonus"]},
    "sales-rep-budget-canada": {"params.income_lines": ["Base salary", "Commission", "Bonus"]},
    "weekly-budget-planner": {
        "summary": "Plans and tracks spending week by week across the year, with planned vs actual by category for "
                   "the selected week and a view of every week."},
    "tuition-payment-plan-planner": {
        "summary": "Plans payoff of a tuition instalment plan or school loan: regular payment vs regular plus extra, "
                   "with payoff dates and interest saved."},
    "personal-loan-payoff-planner": {
        "summary": "Plans payoff of a fixed-rate personal loan: regular payment vs regular plus an extra monthly "
                   "payment, with the payoff date and interest saved."},
    "balance-transfer-payoff-planner": {
        "name": "Balance Transfer Payoff Planner",
        "etsy_title": "Balance Transfer Payoff Planner Spreadsheet | Google Sheets & Excel | Debt Payoff, Credit Card"},
})

MOVES = {"emergency-fund-size": "savings-rate-tracker"}  # old slug -> new slug (old URL redirects)


def setp(d, dotted, val):
    k = dotted.split(".")
    for x in k[:-1]:
        d = d.setdefault(x, {})
    old = d.get(k[-1])
    d[k[-1]] = val
    return old


def getp(d, dotted):
    for x in dotted.split("."):
        d = (d or {}).get(x) if isinstance(d, dict) else None
    return d


def apply(entries, log, extra_text=None, extra_builder=None):
    text = dict(TEXT, **(extra_text or {}))
    builders = dict(BUILDER, **(extra_builder or {}))
    for e in entries:
        s = e.get("slug")
        if s in builders and getp(e, "params.builder") != builders[s]:
            log.append({"slug": s, "field": "params.builder", "old": setp(e, "params.builder", builders[s]),
                        "new": builders[s]})
        for f, v in (text.get(s) or {}).items():
            if getp(e, f) != v:
                log.append({"slug": s, "field": f, "old": setp(e, f, v), "new": v})
        if s in MOVES:
            log.append({"slug": s, "field": "slug", "old": s, "new": MOVES[s]})
            e["slug"] = MOVES[s]
            e.setdefault("redirect_from", []).append(s)


def main(extra_text=None, extra_builder=None):
    logp = os.path.join(HERE, "catalog_changes.json")
    log = json.load(open(logp)) if os.path.exists(logp) else []
    n0 = len(log)
    for fn in ("portfolio1000.json", "top100.json"):
        p = os.path.join(CAT, fn)
        data = json.load(open(p, encoding="utf-8"))
        sub = []
        apply(data, sub, extra_text, extra_builder)
        if fn == "portfolio1000.json":
            log += sub
        json.dump(data, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    pp = os.path.join(CAT, "prices.json")
    prices = json.load(open(pp))
    for a, b in MOVES.items():
        if a in prices["prices"]:
            prices["prices"][b] = prices["prices"].pop(a)
    json.dump(prices, open(pp, "w"), indent=1)
    json.dump(log, open(logp, "w"), indent=1, ensure_ascii=False)
    print(f"catalog_r3: {len(log) - n0} changes logged")


if __name__ == "__main__":
    main()
