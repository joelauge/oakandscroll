"""Verdicts for audit.py.

The finding (verdict + issue) describes the file as it was before this round of fixes, using
audit_baseline.json (original catalog params + structural twins found by the first audit pass) and
etsy/SKIPPED.csv (the top-100 review). The action says what was done: a builder implemented, the catalog
text corrected, or nothing. Entries that still share an identical workbook with another entry after the fixes
say so in the action.
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BASE = json.load(open(os.path.join(HERE, "audit_baseline.json"), encoding="utf-8"))
CH = {}
_p = os.path.join(HERE, "catalog_changes.json")
if os.path.exists(_p):
    for c in json.load(open(_p, encoding="utf-8")):
        CH.setdefault(c["slug"], {})[c["field"]] = c
SKIP = {}
_s = os.path.join(ROOT, "etsy", "SKIPPED.csv")
if os.path.exists(_s):
    for row in csv.DictReader(open(_s, encoding="utf-8")):
        SKIP[row["slug"]] = row["reason"]
SKIP_ALIAS = {"coast-fire-calculator": "coast-fire-calculator", "rrsp-contribution-deduction-tracker": None}

BUILDER_DESC = {
    "paycheck": "editable federal + province/state bracket tables (Tax Tables), payroll contributions",
    "rrsp_vs_tfsa": "after-tax RRSP vs TFSA comparison with refund recycling and breakeven rate",
    "lease_vs_buy": "lease (return / buy-out) vs finance-and-own net cost over a horizon",
    "debt_consolidation": "current debts vs consolidation loan: payment, payoff date, interest + fees",
    "afford_ca": "GDS/TDS at the stress-test rate, min down payment rules, CMHC premium table, max-price search",
    "afford_us": "front/back-end DTI with taxes, insurance, HOA and PMI; max price",
    "retirement_projection": "multi-account projection with employer match, salary growth, benefits and income gap",
    "realtor_commission": "deal log with splits, annual cap, team and referral fees, net income and tax set-aside",
    "resp_cesg": "CESG by year with carry-forward, annual and lifetime limits, growth to 18",
    "fhsa": "FHSA annual / lifetime room with carry-forward, deductions, tax saved and growth to purchase",
    "coast_fire": "Coast FIRE number and coast age with a year-by-year path",
    "rebalance": "target-weight rebalancing: full or new-cash-only trades, drift band, units",
    "mortgage_payoff_us": "extra-principal payoff with PMI removal and a 15-year comparison",
    "rrsp_deduction": "RRSP deduction and refund estimator with provincial tax tables",
    "student_loan_compare": "standard vs extended vs income-driven repayment with forgiveness",
    "commission_plans": "tiered, flat and draw-against-commission plans",
    "benefit_budget": "benefit estimate with normal vs bare-bones budget and runway",
    "qpip": "QPIP basic vs special plan benefits",
    "closing_costs": "provincial land/property transfer tax brackets, first-time buyer rebates, cash to close",
    "roadmap": "dated task checklist with status, overdue flags and progress by area",
    "budget_paycheck": "every payday and the bills it covers (Bills + Paycheck Plan)",
    "ladder": "deposit / bond ladder with maturity dates, values and coverage (or I bond lockup/penalty)",
    "fee_impact": "two fee levels compared year by year",
    "rental_deal": "NOI, cap rate, cash flow, cash-on-cash, break-even occupancy" ,
    "pay_log": "expected gross pay vs pay stub with flags",
    "expense_split": "shared-cost splitter (equal or weighted) with balances and settle-up",
}
FAMILY = {"calculator:paycheck": "generic paycheck calculator", "calculator:retirement_drawdown": "retirement drawdown planner",
          "calculator:loan_compare": "four-offer loan comparison", "calculator:compound_growth": "compound growth calculator",
          "calculator:tax_room": "contribution-room tracker", "calculator:amortization": "amortization calculator",
          "calculator:fire": "FIRE calculator", "calculator:rent_vs_buy": "rent vs buy calculator",
          "calculator:savings_rate": "savings-rate tracker", "investment": "holdings tracker", "debt": "debt payoff planner",
          "planner": "planner", "savings_goal": "savings-goals tracker", "budget": "standard budget",
          "tracker": "generic log", "event_budget": "event budget", "business_side": "side-business P&L",
          "net_worth": "net worth tracker"}


def _family(b):
    a = b["archetype"]
    if a == "calculator":
        return FAMILY.get(f"calculator:{b['params'].get('calc_type')}", "calculator")
    return FAMILY.get(a, a)


def _twin_note(b):
    t = b.get("twins") or []
    return f"identical to {t[0]} except the name" if t else ""


def decide(entry, ev):
    slug = entry["slug"]
    b = BASE.get(slug, {"params": {}, "archetype": entry["archetype"], "twins": [], "summary": entry["summary"]})
    p = entry.get("params") or {}
    bp = b["params"]
    ch = CH.get(slug, {})
    builder = p.get("builder")
    acts, verdict, issue = [], "ok", ""

    def finding(v, text):
        nonlocal verdict, issue
        if verdict == "ok":
            verdict, issue = v, text

    if slug in SKIP:
        finding("duplicate" if ("same workbook" in SKIP[slug].lower() or "byte-for-byte" in SKIP[slug].lower())
                else "mismatch", SKIP[slug])
    tw = _twin_note(b)
    if builder:
        acts.append("implemented: " + BUILDER_DESC.get(builder, builder))
        if bp.get("calc_type") == "paycheck":
            v = bp.get("variant")
            if v == "self_employed":
                finding("mismatch", "was the generic paycheck calculator: no self-employment contributions (both "
                                    "halves) or quarterly instalments")
            elif v:
                finding("mismatch", f"was the generic paycheck calculator: no {v.replace('_', ' ')} logic")
            else:
                finding("mismatch", "regional tax was one effective-rate input; no province/state brackets as promised")
        else:
            finding("duplicate" if tw else "mismatch", (tw + "; " if tw else "") +
                    f"was the {_family(b)}, which does not do what the name says")
    a = entry["archetype"]
    m = str(bp.get("method") or "")
    if a == "budget":
        if m in ("paycheck", "irregular", "shared", "priority", "pay_yourself_first"):
            finding("mismatch", f"budget method '{m}' was ignored: file was the standard budget")
            acts.append({"paycheck": "implemented: Bills + Paycheck Plan (each bill assigned to the paycheck before it)",
                         "irregular": "implemented: Income Plan (baseline month, buffer target, pay-yourself amount)",
                         "shared": "implemented: split columns + Split sheet (50/50, by income, custom; who owes whom)",
                         "priority": "implemented: Priorities sheet (funding in priority order)",
                         "pay_yourself_first": "implemented: save-first block on Setup"}[m])
            if m == "priority" and any(k in (str(bp.get("life_stage")) + str(bp.get("household")) + slug)
                                       for k in ("single-income", "single-parent", "surviving-spouse", "separating")):
                acts.append("implemented: Safety Net (emergency-fund months, income-protection checklist)")
        if m == "70_20_10":
            finding("mismatch", "70/20/10 buckets were labelled Needs/Wants/Savings & Debt")
            acts.append("implemented: Spending / Savings / Debt & giving buckets")
        if bp.get("preset_net_pay"):
            finding("mismatch", "no take-home estimate from the salary band")
            acts.append("implemented: take-home estimate feeding the income line")
        if bp.get("province"):
            finding("mismatch", "province-specific income lines (benefits) were missing")
            acts.append("implemented: income_lines on Setup")
        if bp.get("leave"):
            acts.append("implemented: Leave Plan (benefit phases month by month, shortfall, savings needed)")
        if slug == "cross-border-cad-usd-budget":
            acts.append("implemented: currency column, dated rate table, home-currency amounts throughout")
    if a == "savings_goal":
        sl = slug
        if p.get("months_of_expenses"):
            if True:
                finding("mismatch", "no essential-expense x months sizing; generic goals list")
                acts.append("implemented: Fund Size sheet feeding the goal target")
        if "down-payment" in sl:
            finding("mismatch", "no target from home price and percentage")
            acts.append("implemented: Home Target sheet (price, down %, closing costs)")
        if bp.get("projection"):
            finding("mismatch", "no per-child college cost projection")
            acts.append("implemented: College Projection sheet")
        if bp.get("per_child"):
            finding("mismatch", "no per-child allowance or spend/save/give jars")
            acts.append("implemented: Allowance + Jar Ledger sheets")
    if a == "business_side" and not builder:
        low = b["summary"].lower()
        if any(k in low for k in ("quarter", "estimated", "self-employment", "cpp", "instal")):
            finding("mismatch", "promised quarterly / self-employment tax; file only had a flat % set-aside")
        acts.append("implemented: Quarterly Tax sheet (contributions + income tax by quarter, payments)")
    if a == "debt" and not builder:
        if tw:
            finding("duplicate", tw)
        acts.append("implemented: themed sample debts, notes column" + (", custom order" if "custom" in m else ""))
    if a == "planner" and bp.get("bundle_of") and ch.get("summary"):
        finding("mismatch", "summary promised linked templates sharing one setup tab; the file is a contents page "
                            "plus an annual planner")
    if slug == "all-in-one-finance-planner" or (a == "planner" and str(bp.get("horizon")) == "annual"):
        acts.append("fixed: Goals status uses each goal's own start date ('Not started' before it begins)")
    if slug == "tfsa-contribution-room-tracker":
        finding("mismatch", "RRSP & FHSA sheet column E too narrow (###)")
        acts.append("fixed: column widths")
    if a in ("calculator",) and bp.get("calc_type") == "fire" and not builder:
        acts.append("implemented: part-time income input; themed spending defaults")
    if ch.get("name") or ch.get("summary"):
        old = (ch.get("summary") or {}).get("old") or b["summary"]
        finding("duplicate" if tw else "mismatch", (tw + "; " if tw else "") + "old text promised: " + old[:150])
        parts = [k for k in ("name", "summary") if ch.get(k)]
        acts.append("catalog " + " + ".join(parts) + " corrected to describe the file")
    still = [t for t in (ev.get("twins") or [])]
    if still:
        acts.append("still shares an identical workbook with " + ", ".join(still[:3]) +
                    ("..." if len(still) > 3 else "") + ": consider merging or unlisting")
        if verdict == "ok":
            verdict, issue = "duplicate", "identical workbook to " + still[0]
    if verdict == "ok" and not [x for x in acts if not x.startswith("fixed: Goals") and not x.startswith("implemented: Quarterly")]:
        pass
    seen, uniq = set(), []
    for x in acts:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return verdict, issue, "; ".join(uniq) if uniq else "none"
