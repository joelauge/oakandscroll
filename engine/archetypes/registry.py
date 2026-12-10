"""Registers purpose-built builders (selected with params.builder)."""
from archetypes import register

register("paycheck", "paytax", "build")
for _name in ("rrsp_vs_tfsa", "lease_vs_buy", "debt_consolidation", "afford_ca", "afford_us", "retirement_projection",
              "realtor_commission", "resp_cesg", "fhsa", "coast_fire", "rebalance", "mortgage_payoff_us",
              "rrsp_deduction", "student_loan_compare", "commission_plans", "benefit_budget", "qpip",
              "closing_costs"):
    register(_name, "xcalc", _name)
register("roadmap", "checklist", "roadmap")
register("budget_paycheck", "budget_extras", "budget_paycheck")
for _name in ("ladder", "fee_impact", "rental_deal"):
    register(_name, "invest_extra", _name)
register("pay_log", "logs", "pay_log")
register("expense_split", "logs", "expense_split")
for _name in ("arrears", "overdraft_exit", "title_loan_exit", "timeshare_exit"):
    register(_name, "arrears", _name)
register("debt_tracker_v2", "debt_tracker_v2", "build")
