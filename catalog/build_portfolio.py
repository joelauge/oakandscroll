#!/usr/bin/env python3
"""Build the Oak & Scroll catalog.

Writes:
  collections.json    - 11 collections
  top100.json         - curated top 100 (from top100_data.py)
  portfolio1000.json  - top 100 + 900 programmatic variants built from curated dimension lists

Variant families (each a curated list crossed with a meaningful dimension):
  method x pay frequency budgets, life stage x region, household type, occupation x region x product,
  provincial / state paycheck calculators, provincial land transfer tax, debt types, savings goals and
  challenges, events, investments, calculators, side-business kinds, planners, trackers, net worth
  variants, Canada- and US-specific account tools, and bundles.
Candidates are de-duplicated by slug, name and a functional signature (archetype + params + region +
audience), then interleaved across families by priority and cut to exactly 900.

Run:  python3 build_portfolio.py
"""
import json
import os
import sys
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from catalog_lib import build_entry, slugify, CORE_CATEGORIES as C, CA_SAVINGS, US_SAVINGS  # noqa: E402
import top100_data  # noqa: E402

COLLECTIONS = [
    ("Foundations", "foundations", "Core monthly, weekly and paycheck budgets plus the trackers every household starts with."),
    ("Debt Freedom", "debt-freedom", "Payoff planners and loan calculators that show a debt-free date and the interest each choice costs."),
    ("Savings & Sinking Funds", "savings-goals", "Goal trackers, sinking funds, emergency funds and savings challenges with progress bars."),
    ("Wealth & Investing", "wealth-investing", "Net worth, portfolio, dividend and FIRE tools for measuring and growing assets."),
    ("Canada", "canada", "Templates built around TFSA, RRSP, FHSA, RESP, CPP/OAS, GST/HST and provincial tax, in CAD."),
    ("United States", "usa", "Templates built around 401(k), IRA, HSA, 529, Social Security and state tax, in USD."),
    ("Life Events", "life-events", "Budgets for weddings, babies, moves, renovations, holidays, trips and celebrations."),
    ("Side Income", "side-income", "Profit, tax set-aside and mileage tools for freelancers, sellers, drivers, landlords and commission earners."),
    ("Households & Life Stages", "households", "Budgets shaped to who lives in the home: students, couples, parents, caregivers, retirees and more."),
    ("Retirement", "retirement", "Retirement income, drawdown, benefit-timing and retiree budgeting templates."),
    ("Bundles", "bundles", "Linked sets of templates that share one setup tab, priced below the individual pieces."),
]

REG_LABEL = {"CA": "Canada", "US": "US", "ALL": ""}
REG_COL = {"CA": "canada", "US": "usa"}


def reg_sfx(region):
    return f" ({REG_LABEL[region]})" if region != "ALL" else ""


def reg_slug(region):
    return {"CA": "-canada", "US": "-us", "ALL": ""}[region]


def join_and(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def acct_cats(region):
    return CA_SAVINGS if region == "CA" else US_SAVINGS if region == "US" else ["Retirement", "Education"]


# --------------------------------------------------------------------------
# candidate container
# --------------------------------------------------------------------------
class Fam:
    def __init__(self, key, weight):
        self.key, self.weight, self.items = key, weight, []

    def add(self, slug, name, collection, archetype, params, region, audience, summary, price, head, feats, kw,
            extra=None):
        self.items.append(dict(slug=slug, name=name, collection=collection, archetype=archetype, params=params,
                               region=region, audience=audience, summary=summary, price=price, head=head,
                               feats=feats, kw=kw, extra=extra))


FAMS = OrderedDict()


def fam(key, weight):
    FAMS[key] = Fam(key, weight)
    return FAMS[key]


# ==========================================================================
# A. Method x pay frequency budgets
# ==========================================================================
METHODS = OrderedDict([
    ("zero_based", ("Zero-Based", "assigns every dollar until nothing is left to assign", ["zero based budget", "every dollar"])),
    ("paycheck", ("Paycheck", "assigns each bill to the paycheck that arrives before it is due", ["paycheck budget", "budget by paycheck"])),
    ("50_30_20", ("50/30/20", "splits pay into 50% needs, 30% wants and 20% savings", ["50 30 20 budget", "needs wants savings"])),
    ("envelope", ("Cash Envelope", "plans a cash fill for each envelope and tracks each envelope balance", ["cash envelope", "cash stuffing"])),
    ("pay_yourself_first", ("Pay-Yourself-First", "moves savings out first and budgets what remains", ["pay yourself first", "reverse budget"])),
    ("60_30_10", ("60/30/10", "splits pay into 60% needs, 30% wants and 10% savings for high-cost areas", ["60 30 10 budget", "high cost budget"])),
    ("70_20_10", ("70/20/10", "splits pay into 70% spending, 20% savings and 10% debt or giving", ["70 20 10 budget", "simple budget"])),
    ("80_20", ("80/20", "saves 20% of pay first and leaves 80% for all spending", ["80 20 budget", "simple budget"])),
    ("conscious_spending", ("Conscious Spending Plan", "divides pay into fixed costs, investments, savings and guilt-free spending",
                            ["conscious spending", "guilt free spending"])),
    ("priority", ("Priority-Based", "funds categories in rank order until income runs out", ["priority budget", "bare bones budget"])),
])
PERIODS = OrderedDict([("weekly", "Weekly"), ("biweekly", "Biweekly"), ("semi_monthly", "Semi-Monthly"), ("monthly", "Monthly")])

f = fam("method_period", 10)
for m, (mlabel, mdesc, mkw) in METHODS.items():
    for p, plabel in PERIODS.items():
        name = f"{plabel} {mlabel} Budget"
        f.add(f"{slugify(plabel)}-{slugify(mlabel)}-budget", name, "foundations", "budget",
              dict(period=p, method=m, categories=C), "ALL", f"Households paid {plabel.lower()}",
              f"A {plabel.lower()} budget that {mdesc}.", 15 if p != "monthly" else 14,
              f"{plabel} {mlabel} Budget Spreadsheet", [f"{plabel} Budget Planner", "Expense Tracker", "Dashboard"],
              mkw + [f"{plabel.lower()} budget"])

# ==========================================================================
# B. Life stages x region
# ==========================================================================
STAGES = [
    # key, label, audience, categories, goals, method
    ("young-professional", "Young Professional", "Workers in their first full-time job",
     ["Rent", "Transit", "Groceries", "Student Loans", "Dining Out", "Fitness", "Travel", "Savings"],
     ["Emergency Fund", "Travel", "Car", "Investing Start"], "pay_yourself_first"),
    ("newlywed", "Newlywed", "Couples in their first years of marriage",
     ["Housing", "Utilities", "Groceries", "Date Night", "Joint Savings", "Debt Payments", "Gifts", "Insurance"],
     ["Emergency Fund", "Down Payment", "Anniversary Trip", "Debt Payoff"], "shared"),
    ("new-parent", "New Parent", "Households with a baby under two",
     ["Childcare", "Diapers & Formula", "Baby Gear", "Health", "Housing", "Groceries", "Life Insurance", "Education Savings"],
     ["Emergency Fund", "Education", "Leave Income Gap", "Larger Home"], "priority"),
    ("single-parent", "Single Parent", "Single parents running a household on one income",
     ["Housing", "Childcare", "Groceries", "Kids Activities", "Transportation", "Child Support", "Health", "Savings"],
     ["Emergency Fund", "Kids Activities", "Education", "Car Replacement"], "priority"),
    ("stay-at-home-parent", "Stay-at-Home Parent", "Families where one parent stays home",
     ["Housing", "Groceries", "Kids", "Transportation", "Insurance", "Spousal Retirement", "Personal Allowance", "Savings"],
     ["Emergency Fund", "Spousal Retirement", "Family Vacation", "Re-entry Training"], "zero_based"),
    ("empty-nester", "Empty Nester", "Parents whose children have moved out",
     ["Housing", "Travel", "Health", "Helping Adult Kids", "Retirement Catch-Up", "Hobbies", "Groceries", "Insurance"],
     ["Retirement Catch-Up", "Mortgage Payoff", "Travel", "Downsizing"], "pay_yourself_first"),
    ("pre-retiree", "Pre-Retiree", "Workers within ten years of retiring",
     ["Housing", "Health", "Retirement Catch-Up", "Debt Payoff", "Travel", "Groceries", "Insurance", "Gifts"],
     ["Cash Bucket", "Mortgage Payoff", "Retirement Travel", "Vehicle Replacement"], "pay_yourself_first"),
    ("retiree", "Retiree", "Retired households drawing income",
     ["Housing", "Health", "Travel", "Hobbies", "Gifts", "Groceries", "Taxes", "Home Repairs"],
     ["Cash Bucket", "Travel", "Home Repairs", "Gifts to Family"], "planned_vs_actual"),
    ("first-time-homebuyer", "First-Time Homebuyer", "Renters saving for their first home",
     ["Rent", "Down Payment", "Closing Costs Fund", "Groceries", "Transportation", "Debt Payments", "Utilities", "Fun"],
     ["Down Payment", "Closing Costs", "Moving", "Furnishing"], "pay_yourself_first"),
    ("new-homeowner", "New Homeowner", "Households in their first years of owning",
     ["Mortgage", "Property Tax", "Home Insurance", "Utilities", "Maintenance", "Furnishing", "Groceries", "Savings"],
     ["Home Maintenance", "Furniture", "Emergency Fund", "Renovation"], "zero_based"),
    ("blended-family", "Blended Family", "Remarried and blended households",
     ["Housing", "Groceries", "Kids (each household)", "Child Support", "Activities", "Transportation", "Insurance", "Savings"],
     ["Emergency Fund", "Family Trips", "Education", "Home"], "shared"),
    ("multigenerational", "Multigenerational Household", "Homes shared by grandparents, parents and children",
     ["Housing", "Groceries", "Utilities", "Elder Care", "Childcare", "Transportation", "Health", "Shared Savings"],
     ["Home Accessibility", "Emergency Fund", "Family Travel", "Elder Care"], "shared"),
    ("caregiver", "Family Caregiver", "Adults supporting an aging parent",
     ["Own Household", "Parent Care Costs", "Medical", "Transportation", "Respite Care", "Home Modifications", "Groceries", "Savings"],
     ["Care Reserve", "Home Modifications", "Respite", "Emergency Fund"], "priority"),
    ("separating", "Separation Transition", "Adults moving from a two-income to a one-income household",
     ["Housing", "Legal Fees", "Child Support", "Groceries", "Transportation", "Furnishing", "Insurance", "Savings"],
     ["Legal Costs", "New Home Setup", "Emergency Fund", "Credit Rebuild"], "priority"),
    ("grad-student", "Graduate Student", "Master's and PhD students on stipends",
     ["Rent", "Tuition", "Groceries", "Transit", "Conference Travel", "Books", "Health", "Savings"],
     ["Emergency Fund", "Conference Travel", "Laptop", "Moving After Graduation"], "zero_based"),
    ("dink", "DINK Couple", "Dual-income couples without kids",
     ["Housing", "Travel", "Dining Out", "Investing", "Groceries", "Fitness", "Pets", "Gifts"],
     ["FIRE", "Travel", "Down Payment", "Sabbatical"], "pay_yourself_first"),
    ("solo-living", "Living Alone", "Single adults with one income",
     ["Rent", "Utilities", "Groceries", "Transportation", "Insurance", "Fun", "Savings", "Personal Care"],
     ["Emergency Fund", "Travel", "Retirement", "Home"], "50_30_20"),
]

STAGES += [
    ("newcomer", "Newcomer", "Recent immigrants setting up finances",
     ["Rent", "Groceries", "Transit", "Phone", "Credential Recognition", "Language Classes", "Remittances", "Savings"],
     ["Emergency Fund", "Credit Building", "Car", "Family Sponsorship"], "priority"),
    ("surviving-spouse", "Surviving Spouse", "Widowed adults reorganizing household finances",
     ["Housing", "Groceries", "Health", "Insurance", "Estate Costs", "Transportation", "Support for Family", "Savings"],
     ["Estate Settlement", "Emergency Fund", "Home Repairs", "Travel to Family"], "priority"),
    ("college-parent", "Parent of a College Student", "Parents paying tuition and living costs",
     ["Housing", "Tuition Share", "Student Allowance", "Travel Home", "Groceries", "Insurance", "Retirement", "Savings"],
     ["Tuition", "Student Car", "Move-In Costs", "Retirement Catch-Up"], "zero_based"),
    ("sandwich-generation", "Sandwich Generation", "Adults supporting both children and aging parents",
     ["Housing", "Childcare", "Parent Support", "Medical", "Groceries", "Transportation", "Respite", "Savings"],
     ["Education", "Parent Care Reserve", "Emergency Fund", "Respite Breaks"], "priority"),
    ("living-with-parents", "Living at Home Saver", "Young adults living with parents to save",
     ["Rent to Parents", "Car", "Phone", "Groceries Share", "Student Loans", "Fun", "Moving Out Fund", "Investing"],
     ["Moving Out", "Down Payment", "Car", "Emergency Fund"], "pay_yourself_first"),
    ("new-retiree", "First Year of Retirement", "People in their first year after leaving work",
     ["Housing", "Health Coverage", "Travel", "Hobbies", "Groceries", "Taxes", "Gifts", "Home Projects"],
     ["Cash Bucket", "Travel", "Vehicle", "Home Projects"], "planned_vs_actual"),
]
fb = fam("stage_budget", 9)
fg = fam("stage_goal", 6)
fp = fam("stage_plan", 5)
for key, label, aud, cats, goals, method in STAGES:
    for region in ("CA", "US"):
        rc = cats + [a for a in acct_cats(region) if a not in cats][:3]
        fb.add(f"{key}-budget{reg_slug(region)}", f"{label} Budget{reg_sfx(region)}", "retirement" if "retire" in key else "households", "budget",
               dict(period="monthly", method=method, categories=rc, life_stage=key), region, aud + (" in Canada" if region == "CA" else " in the US"),
               f"Monthly budget for {aud.lower()} with categories for {join_and(cats[:3]).lower()}, plus {join_and(acct_cats(region)[:2])} contributions.",
               16, f"{label} Budget Spreadsheet" + (" Canada" if region == "CA" else ""),
               [f"{label} Finances", "Monthly Budget", "Expense Tracker"],
               [f"{label.lower()} budget", label.lower(), "life stage budget"])
    fg.add(f"{key}-savings-goals", f"{label} Savings Goals", "savings-goals", "savings_goal",
           dict(goals=goals, challenge_type="none", life_stage=key), "ALL", aud,
           f"Tracks the savings goals that matter most to {aud.lower()}: {join_and(goals).lower()}.", 12,
           f"{label} Savings Tracker Spreadsheet", ["Savings Goals", "Progress Bars", "Monthly Deposits"],
           [f"{label.lower()} savings", "savings goals", "savings tracker"])
    fp.add(f"{key}-money-roadmap", f"{label} Money Roadmap", "retirement" if "retire" in key else "households", "planner",
           dict(horizon="multi_year", life_stage=key), "ALL", aud,
           f"A checklist and 3-year plan of money tasks for {aud.lower()}, from accounts and insurance to {goals[0].lower()}.", 14,
           f"{label} Financial Planner Spreadsheet", ["Money Checklist", "3 Year Plan", "Goal Tracker"],
           [f"{label.lower()} planner", "financial checklist", "money roadmap"])

# ==========================================================================
# C. Household types
# ==========================================================================
HOUSEHOLDS = [
    ("large-family", "Large Family (5+)", "Families with three or more children", "priority",
     ["Housing", "Groceries (bulk)", "Kids Activities", "Clothing Hand-Me-Down Gaps", "Transportation", "Childcare", "Health", "Savings"]),
    ("long-distance-couple", "Long-Distance Couple", "Couples living in two cities", "shared",
     ["Travel Between Cities", "Two Rents", "Phone", "Groceries", "Visits Fund", "Gifts", "Savings", "Insurance"]),
    ("unmarried-couple", "Unmarried Couple Shared Costs", "Cohabiting partners keeping separate finances", "shared",
     ["Rent", "Utilities", "Groceries", "Shared Subscriptions", "Household Supplies", "Pets", "Trips", "Furniture"]),
    ("military-family", "Military Family", "US service members and their families", "paycheck",
     ["Housing (BAH)", "Groceries", "PCS Fund", "Childcare", "TSP", "Transportation", "Deployment Costs", "Savings"]),
    ("rural-household", "Rural Household", "Households on acreage or in small towns", "planned_vs_actual",
     ["Propane/Heating Oil", "Well & Septic", "Vehicle Fuel", "Groceries", "Equipment", "Internet", "Insurance", "Savings"]),
    ("condo-owner", "Condo Owner", "Condo and townhouse owners", "zero_based",
     ["Mortgage", "Condo Fees", "Special Assessment Fund", "Property Tax", "Insurance", "Utilities", "Parking", "Savings"]),
    ("renter-household", "Renter Household", "Long-term renters", "50_30_20",
     ["Rent", "Tenant Insurance", "Utilities", "Groceries", "Transportation", "Moving Fund", "Fun", "Investing"]),
    ("remote-worker", "Remote Worker Household", "Households where one or more adults work from home", "planned_vs_actual",
     ["Housing", "Home Office", "Internet", "Utilities", "Co-working", "Groceries", "Equipment Fund", "Savings"]),
    ("shift-work-household", "Shift-Work Household", "Households with rotating or overnight shifts", "paycheck",
     ["Housing", "Childcare (extended hours)", "Meal Prep", "Transportation", "Groceries", "Health", "Overtime Savings", "Fun"]),
    ("pet-household", "Pet Owner Household", "Households with dogs, cats or other pets", "planned_vs_actual",
     ["Housing", "Pet Food", "Vet Care", "Pet Insurance", "Grooming", "Boarding", "Groceries", "Pet Emergency Fund"]),
    ("disability-household-ca", "Disability Planning Household", "Canadian families supporting a member with a disability", "priority",
     ["Housing", "Care & Therapy", "Medical Equipment", "RDSP", "Transportation", "Groceries", "Respite", "Savings"]),
    ("disability-household-us", "Disability Planning Household", "US families supporting a member with a disability", "priority",
     ["Housing", "Care & Therapy", "Medical Equipment", "ABLE Account", "Transportation", "Groceries", "Respite", "Savings"]),
    ("homeschool-family", "Homeschool Family", "Families teaching at home", "zero_based",
     ["Housing", "Curriculum", "Field Trips", "Co-op Fees", "Supplies", "Groceries", "Transportation", "Savings"]),
    ("frugal-household", "Frugal Living", "Households cutting costs aggressively", "zero_based",
     ["Housing", "Groceries", "Utilities", "Transportation", "Insurance", "Debt Payments", "Savings", "Small Fun"]),
    ("high-cost-city", "High Cost of Living City", "Households in expensive metro areas", "60_30_10",
     ["Rent", "Transit", "Groceries", "Childcare", "Utilities", "Dining Out", "Savings", "Insurance"]),
    ("faith-giving-household", "Tithing & Giving Household", "Households that give a set percentage first", "pay_yourself_first",
     ["Tithe/Giving", "Housing", "Groceries", "Transportation", "Insurance", "Savings", "Debt Payments", "Fun"]),
]
fh = fam("household", 8)
for key, label, aud, method, cats in HOUSEHOLDS:
    region = "CA" if key.endswith("-ca") else "US" if key.endswith("-us") or key == "military-family" else "ALL"
    slug = key.replace("-ca", "").replace("-us", "") + "-budget" + reg_slug(region)
    fh.add(slug, f"{label} Budget{reg_sfx(region)}", REG_COL.get(region, "households") if key.startswith("disability") else "households",
           "budget", dict(period="monthly", method=method, categories=cats, household=key), region, aud,
           f"Monthly budget for {aud.lower()} with lines for {join_and(cats[1:4]).lower()}.", 15,
           f"{label} Budget Spreadsheet", ["Household Budget", "Monthly Planner", "Expense Tracker"],
           [f"{label.lower()} budget", "household budget", "family budget"])
    if method == "shared":
        fh.add(key + "-expense-split", f"{label} Expense Split Tracker", "households", "tracker",
               dict(columns=["Date", "Expense", "Paid By", "Amount", "Split %"], categories=cats, household=key), "ALL", aud,
               f"Logs who paid each shared cost and settles balances between partners each month.", 9,
               f"{label} Expense Split Spreadsheet", ["Shared Expenses", "Who Owes Who", "Monthly Settle Up"],
               ["split expenses", "shared expenses", "couples finance"])

# ==========================================================================
# D. Occupations
# ==========================================================================
# key, label, pay pattern method, period, self_employed?, budget cats, income-tracker columns, sinking goals
OCC = [
    ("nurse", "Nurse", "paycheck", "biweekly", False, ["Scrubs & Shoes", "Licensing & CE", "Union Dues", "Parking", "Childcare (shift)"],
     ["Shift Date", "Shift Type", "Hours", "Base Rate", "Differential", "Overtime", "Gross"], ["License Renewal", "Certifications", "Vacation", "Emergency Fund"]),
    ("teacher", "Teacher", "paycheck", "monthly", False, ["Classroom Supplies", "Professional Development", "Union Dues", "Summer Bridge", "Lunches"],
     ["Pay Date", "Gross", "Pension", "Deductions", "Net", "Summer Holdback"], ["Summer Bridge Fund", "Classroom Supplies", "PD Courses", "Travel"]),
    ("trucker", "Truck Driver", "irregular", "weekly", True, ["Fuel", "Truck Payment", "Maintenance", "Per Diem Meals", "Insurance", "Permits & Tolls"],
     ["Load", "Pickup", "Delivery", "Miles/Km", "Rate", "Fuel", "Net"], ["Truck Repairs", "Tires", "Slow Season", "Tax Payments"]),
    ("freelancer", "Freelancer", "irregular", "monthly", True, ["Software", "Equipment", "Health Insurance", "Retirement", "Co-working"],
     ["Invoice", "Client", "Issued", "Due", "Paid", "Amount"], ["Tax Set-Aside", "Slow Month Buffer", "Equipment", "Vacation (unpaid)"]),
    ("realtor", "Real Estate Agent", "irregular", "monthly", True, ["Brokerage Fees", "Marketing", "Vehicle", "Licensing & Board Dues", "Staging"],
     ["Deal", "Close Date", "Price", "Rate", "Split", "Net Commission"], ["Tax Set-Aside", "Slow Season", "Marketing Fund", "Vehicle"]),
    ("hairstylist", "Hairstylist", "irregular", "weekly", True, ["Booth/Chair Rent", "Products", "Tools", "Education", "Insurance"],
     ["Date", "Services", "Retail Sales", "Tips", "Booth Rent", "Net"], ["Tax Set-Aside", "Tools", "Education", "Slow Weeks"]),
    ("server-bartender", "Server & Bartender", "irregular", "weekly", False, ["Uniform", "Transportation (late)", "Meals", "Phone", "Health"],
     ["Shift", "Hours", "Wage", "Cash Tips", "Card Tips", "Tip Out", "Total"], ["Slow Season", "Emergency Fund", "Tax on Tips", "Education"]),
    ("tradesperson", "Tradesperson", "paycheck", "weekly", True, ["Tools", "Work Truck", "Safety Gear", "Licensing & Tickets", "Union Dues"],
     ["Job", "Hours", "Rate", "Materials", "Invoice", "Paid"], ["Tool Replacement", "Off-Season Buffer", "Truck", "Certifications"]),
    ("musician", "Musician", "irregular", "monthly", True, ["Gear", "Rehearsal Space", "Travel", "Recording", "Marketing"],
     ["Date", "Gig/Source", "Type", "Gross", "Fees", "Net"], ["Gear Fund", "Recording Project", "Tour Fund", "Tax Set-Aside"]),
    ("photographer", "Photographer", "irregular", "monthly", True, ["Camera Gear", "Software", "Insurance", "Travel", "Marketing"],
     ["Session", "Client", "Package", "Deposit", "Balance", "Paid"], ["Gear Upgrade", "Tax Set-Aside", "Off-Season", "Insurance"]),
    ("clergy", "Pastor & Ministry Worker", "paycheck", "biweekly", False, ["Housing", "Ministry Expenses", "Books", "Travel", "Giving"],
     ["Pay Date", "Salary", "Housing Allowance", "Honorariums", "Deductions", "Net"], ["Sabbatical", "Housing", "Retirement", "Emergency Fund"]),
    ("medical-resident", "Medical Resident", "paycheck", "biweekly", False, ["Licensing Exams", "Student Loans", "Board Fees", "Scrubs", "Moving"],
     ["Pay Date", "Gross", "Moonlighting", "Deductions", "Net", "Loan Payment"], ["Exam Fees", "Moving for Fellowship", "Emergency Fund", "Debt Payoff"]),
    ("tech-worker", "Tech Worker", "pay_yourself_first", "semi_monthly", False, ["Housing", "Commute", "Equity Taxes", "Investing", "Travel"],
     ["Date", "Type (Salary/Bonus/RSU)", "Gross", "Withheld", "Shares", "Net"], ["RSU Tax Reserve", "Down Payment", "Travel", "Sabbatical"]),
    ("farmer", "Farmer", "irregular", "monthly", True, ["Seed & Feed", "Fuel", "Equipment Payments", "Land Rent", "Crop Insurance"],
     ["Date", "Commodity", "Quantity", "Price", "Buyer", "Net"], ["Equipment Repair", "Input Costs", "Bad Year Reserve", "Land"]),
    ("first-responder", "Firefighter & Police", "paycheck", "biweekly", False, ["Gear", "Fitness", "Union Dues", "Meals on Shift", "Childcare (shift)"],
     ["Shift", "Hours", "Base", "Overtime", "Call-Back", "Gross"], ["Overtime Savings", "Vacation", "Emergency Fund", "Early Retirement"]),
    ("service-member", "Military Service Member", "paycheck", "semi_monthly", False, ["Uniforms", "PCS Costs", "TSP", "Deployment Prep", "Family Travel"],
     ["Pay Date", "Base Pay", "BAH", "BAS", "Special Pay", "Net"], ["PCS Fund", "Deployment Savings", "Emergency Fund", "Vehicle"]),
    ("virtual-assistant", "Virtual Assistant", "irregular", "monthly", True, ["Software", "Internet", "Equipment", "Training", "Health"],
     ["Client", "Hours", "Rate", "Invoice", "Paid", "Platform Fee"], ["Tax Set-Aside", "Slow Month Buffer", "Equipment", "Training"]),
    ("content-creator", "Content Creator", "irregular", "monthly", True, ["Gear", "Software", "Editing Help", "Props", "Travel"],
     ["Date", "Platform", "Type (Ads/Sponsor/Affiliate)", "Gross", "Fees", "Net"], ["Gear Fund", "Tax Set-Aside", "Slow Month Buffer", "Editor Budget"]),
    ("consultant", "Independent Consultant", "irregular", "monthly", True, ["Professional Insurance", "Travel", "Software", "Memberships", "Retirement"],
     ["Engagement", "Client", "Days", "Day Rate", "Expenses Billed", "Invoice Total"], ["Tax Set-Aside", "Bench Time", "Retirement", "Conference"]),
    ("tutor", "Tutor & Music Teacher", "irregular", "weekly", True, ["Materials", "Travel", "Studio Rent", "Software", "Marketing"],
     ["Date", "Student", "Lessons", "Rate", "Paid", "Method"], ["Summer Gap", "Instrument/Materials", "Tax Set-Aside", "Vacation"]),
    ("personal-trainer", "Personal Trainer", "irregular", "weekly", True, ["Gym Fees", "Certifications", "Equipment", "Insurance", "Marketing"],
     ["Date", "Client", "Sessions", "Rate", "Package", "Paid"], ["Certifications", "Equipment", "Tax Set-Aside", "Slow Season"]),
    ("home-daycare", "Home Daycare Provider", "irregular", "monthly", True, ["Food", "Supplies", "Toys", "Insurance", "Home Use Portion"],
     ["Child", "Days", "Rate", "Subsidy", "Paid", "Balance"], ["Equipment", "Tax Set-Aside", "Vacation Weeks", "Emergency Fund"]),
    ("flight-attendant", "Flight Attendant", "paycheck", "biweekly", False, ["Crash Pad", "Commuting Flights", "Uniform", "Meals Away", "Union Dues"],
     ["Trip", "Credit Hours", "Rate", "Per Diem", "Premiums", "Gross"], ["Reserve Month Buffer", "Crash Pad", "Travel", "Emergency Fund"]),
    ("rotational-worker", "Rotational & Camp Worker", "paycheck", "biweekly", False, ["Travel to Site", "Home Costs While Away", "Gear", "Phone", "Family Support"],
     ["Rotation", "Days On", "Rate", "Overtime", "LOA", "Gross"], ["Layoff Buffer", "Truck", "Family Travel", "Emergency Fund"]),
    ("seasonal-worker", "Seasonal Worker", "irregular", "monthly", False, ["Housing", "Off-Season Bridge", "Transportation", "Gear", "Health"],
     ["Season", "Employer", "Weeks", "Gross", "Benefits", "Net"], ["Off-Season Bridge", "Gear", "Travel", "Emergency Fund"]),
    ("retail-hourly", "Hourly Retail Worker", "paycheck", "biweekly", False, ["Transportation", "Work Clothes", "Meals", "Phone", "Childcare"],
     ["Week", "Scheduled Hours", "Worked Hours", "Rate", "Overtime", "Gross"], ["Emergency Fund", "Car", "Education", "Vacation"]),
    ("delivery-courier", "Delivery Courier", "irregular", "weekly", True, ["Vehicle/Bike", "Fuel/Charging", "Phone & Data", "Insurance", "Maintenance"],
     ["Date", "App", "Hours", "Deliveries", "Earnings", "Tips"], ["Vehicle Repair", "Tax Set-Aside", "Slow Weeks", "Phone"]),
]
OCC += [
    ("apprentice", "Trade Apprentice", "priority", "biweekly", False, ["Tools", "Trade School Fees", "Safety Gear", "Transportation", "School-Block Gap"],
     ["Period", "Hours", "Wage", "School Block", "Benefits", "Net"], ["Tool Kit", "School Block Bridge", "Ticket Exam", "Truck"]),
    ("pilot", "Airline Pilot", "paycheck", "semi_monthly", False, ["Crash Pad", "Medical Certificate", "Training Loans", "Commuting", "Union Dues"],
     ["Month", "Credit Hours", "Rate", "Per Diem", "Overrides", "Gross"], ["Furlough Buffer", "Type Rating", "Medical", "Travel"]),
    ("physician", "Attending Physician", "pay_yourself_first", "monthly", True, ["Malpractice Insurance", "Licensing", "Student Debt", "Practice Costs", "Disability Insurance"],
     ["Month", "Billings", "Overhead", "Net", "Tax Instalment", "Retained"], ["Tax Instalments", "Practice Equipment", "Debt Payoff", "Sabbatical"]),
    ("social-worker", "Social Worker", "paycheck", "biweekly", False, ["Licensing", "Mileage (unreimbursed)", "Student Loans", "Supervision Fees", "Self-Care"],
     ["Pay Date", "Hours", "Rate", "Mileage Reimbursed", "Deductions", "Net"], ["License Renewal", "Student Loan Payoff", "Emergency Fund", "Vacation"]),
    ("ece-childcare-worker", "Early Childhood Educator", "paycheck", "biweekly", False, ["Classroom Supplies", "Certification", "Transportation", "Childcare", "Health"],
     ["Pay Date", "Hours", "Wage", "Top-Up/Grant", "Deductions", "Net"], ["Summer Gap", "Certification", "Emergency Fund", "Car"]),
    ("sales-rep", "Commission Sales Rep", "irregular", "semi_monthly", False, ["Car Allowance Gap", "Client Meals", "Phone", "Wardrobe", "Travel"],
     ["Period", "Base", "Commission", "Bonus", "Clawbacks", "Gross"], ["Slow Quarter Buffer", "Car", "Tax on Bonus", "Vacation"]),
    ("insurance-agent", "Insurance Agent", "irregular", "monthly", True, ["Licensing & CE", "E&O Insurance", "Leads", "Marketing", "Vehicle"],
     ["Policy", "Client", "Premium", "Commission Rate", "Renewal", "Paid"], ["Tax Set-Aside", "Chargeback Reserve", "Lead Budget", "Slow Month"]),
    ("writer-author", "Writer & Author", "irregular", "monthly", True, ["Editing", "Cover Design", "Ads", "Software", "Conferences"],
     ["Date", "Title/Client", "Type (Advance/Royalty/Fee)", "Gross", "Agent Fee", "Net"], ["Tax Set-Aside", "Next Book Launch", "Slow Months", "Conferences"]),
    ("graphic-designer", "Freelance Designer", "irregular", "monthly", True, ["Software", "Fonts & Assets", "Hardware", "Portfolio Site", "Health"],
     ["Project", "Client", "Quote", "Deposit", "Balance", "Paid"], ["Tax Set-Aside", "Hardware Upgrade", "Slow Months", "Training"]),
    ("massage-therapist", "Massage Therapist", "irregular", "weekly", True, ["Clinic Rent", "Linens & Oils", "Insurance", "CE Credits", "Table & Equipment"],
     ["Date", "Client", "Treatment", "Fee", "Insurance Billed", "Paid"], ["Tax Set-Aside", "CE Credits", "Equipment", "Vacation (unpaid)"]),
    ("esthetician-nail-tech", "Esthetician & Nail Tech", "irregular", "weekly", True, ["Products", "Station Rent", "Tools", "Licensing", "Education"],
     ["Date", "Service", "Price", "Tips", "Product Sales", "Net"], ["Tax Set-Aside", "Tools", "Education", "Slow Weeks"]),
    ("tattoo-artist", "Tattoo Artist", "irregular", "weekly", True, ["Shop Split", "Ink & Needles", "Sterilization", "Conventions", "Licensing"],
     ["Date", "Client", "Hours", "Rate", "Deposit", "Net After Split"], ["Tax Set-Aside", "Convention Travel", "Equipment", "Slow Months"]),
]
PLURAL = {"Server & Bartender": "servers and bartenders", "Firefighter & Police": "firefighters and police officers",
          "Pastor & Ministry Worker": "pastors and ministry workers", "Tutor & Music Teacher": "tutors and music teachers",
          "Esthetician & Nail Tech": "estheticians and nail techs", "Writer & Author": "writers and authors",
          "Rotational & Camp Worker": "rotational and camp workers"}


def plural(label):
    return PLURAL.get(label, label.lower() + "s")


fo_b = fam("occ_budget", 9)
fo_i = fam("occ_income", 8)
fo_s = fam("occ_sink", 5)
for key, label, method, period, se, extra_cats, cols, sink in OCC:
    regions = ("US",) if key == "service-member" else ("CA", "US")
    for region in regions:
        cats = extra_cats + ["Housing", "Groceries", "Transportation", "Insurance", "Savings"] + acct_cats(region)[:2]
        plabel = PERIODS[period]
        fo_b.add(f"{key}-budget{reg_slug(region)}", f"{label} Budget{reg_sfx(region)}", "side-income" if se else "households",
                 "budget", dict(period=period, method=method, categories=cats, occupation=key), region,
                 f"{plural(label).capitalize()} in {'Canada' if region == 'CA' else 'the US'}",
                 f"A {plabel.lower()} budget for {plural(label)} with lines for {join_and(extra_cats[:3]).lower()}"
                 + (", plus a buffer for uneven income." if method == "irregular" else "."), 16,
                 f"{label} Budget Spreadsheet" + (" Canada" if region == "CA" else ""),
                 [f"{plabel} Budget", f"{label} Finances", "Expense Tracker"],
                 [f"{label.lower()} budget", label.lower(), f"{label.lower()} gift"])
        if se:
            fo_i.add(f"{key}-income-and-tax-tracker{reg_slug(region)}", f"{label} Income & Tax Tracker{reg_sfx(region)}",
                     "side-income", "business_side", dict(kind=key, income_columns=cols), region,
                     f"Self-employed {plural(label)} in {'Canada' if region == 'CA' else 'the US'}",
                     f"Logs {label.lower()} income and expenses, shows monthly profit and sets aside "
                     + ("income tax, CPP and GST/HST." if region == "CA" else "income and self-employment tax by quarter."), 19,
                     f"{label} Income Tracker Spreadsheet", ["Business Expenses", "Tax Set Aside", "Profit"],
                     [f"{label.lower()} tracker", "self employed", "income tracker"])
    if not se:
        fo_i.add(f"{key}-pay-log", f"{label} Pay & Hours Log", "households", "tracker",
                 dict(columns=cols, categories=["Regular", "Overtime", "Premium", "Other"], occupation=key), "ALL",
                 f"{plural(label).capitalize()} checking their pay",
                 f"Logs each {cols[0].lower()} with {join_and([c.lower() for c in cols[1:4]])} and compares expected gross pay with the pay stub.", 9,
                 f"{label} Pay Tracker Spreadsheet", ["Hours Log", "Overtime Tracker", "Pay Stub Check"],
                 [f"{label.lower()} tracker", "overtime tracker", "hours log"])
    fo_s.add(f"{key}-sinking-funds", f"{label} Sinking Funds", "savings-goals", "savings_goal",
             dict(goals=sink, challenge_type="none", occupation=key), "ALL", plural(label).capitalize(),
             f"Monthly sinking funds for {label.lower()} costs: {join_and(sink).lower()}.", 11,
             f"{label} Sinking Funds Spreadsheet", ["Savings Goals", "Monthly Contributions", "Progress"],
             [f"{label.lower()} savings", "sinking funds", label.lower()])

# ==========================================================================
# E. Paycheck calculators by province / state
# ==========================================================================
PROVINCES = ["Ontario", "Quebec", "British Columbia", "Alberta", "Manitoba", "Saskatchewan", "Nova Scotia", "New Brunswick",
             "Newfoundland and Labrador", "Prince Edward Island", "Yukon", "Northwest Territories", "Nunavut"]
STATES = ["California", "Texas", "Florida", "New York", "Pennsylvania", "Illinois", "Ohio", "Georgia", "North Carolina",
          "Michigan", "New Jersey", "Virginia", "Washington", "Arizona", "Tennessee", "Massachusetts", "Indiana", "Missouri",
          "Maryland", "Wisconsin", "Colorado", "Minnesota", "South Carolina", "Alabama", "Louisiana", "Kentucky", "Oregon",
          "Oklahoma", "Connecticut", "Utah", "Iowa", "Nevada", "Arkansas", "Kansas", "Mississippi", "New Mexico", "Nebraska",
          "Idaho", "West Virginia", "Hawaii", "New Hampshire", "Maine", "Montana", "Rhode Island", "Delaware",
          "South Dakota", "North Dakota", "Alaska", "Vermont", "Wyoming", "District of Columbia"]
fpc = fam("paycheck_ca", 6)
for pv in PROVINCES:
    extra = "QPP and QPIP" if pv == "Quebec" else "CPP and EI"
    fpc.add(f"paycheque-calculator-{slugify(pv)}", f"{pv} Paycheque Calculator", "canada", "calculator",
            dict(calc_type="paycheck", jurisdiction=f"CA-{pv}"), "CA", f"Employees in {pv}",
            f"Estimates take-home pay in {pv} from gross pay, federal and {pv} tax brackets, {extra}.", 10,
            f"{pv} Paycheque Calculator", ["Take Home Pay", "Provincial Tax", extra.replace(" and ", " ")],
            [f"{pv.lower()} tax", "paycheque calculator", "take home pay", "salary canada"])
fps = fam("paycheck_us", 5)
NO_TAX = {"Texas", "Florida", "Washington", "Tennessee", "Nevada", "South Dakota", "Alaska", "Wyoming", "New Hampshire"}
for st in STATES:
    note = "no state wage tax" if st in NO_TAX else f"{st} income tax"
    fps.add(f"paycheck-calculator-{slugify(st)}", f"{st} Paycheck Calculator", "usa", "calculator",
            dict(calc_type="paycheck", jurisdiction=f"US-{st}"), "US", f"Employees in {st}",
            f"Estimates take-home pay in {st} from gross pay, federal withholding, FICA and {note}.", 10,
            f"{st} Paycheck Calculator", ["Take Home Pay", "State Tax", "Federal Withholding"],
            [f"{st.lower()} paycheck", "paycheck calculator", "take home pay", "salary calculator"])
fpx = fam("paycheck_misc", 6)
for key, label, desc in [("overtime", "Overtime Pay", "how overtime hours change gross and net pay"),
                         ("bonus", "Bonus Tax", "the tax withheld on a bonus and the net amount received"),
                         ("raise", "Raise Impact", "how a raise changes net pay per cheque and per year"),
                         ("hourly-to-salary", "Hourly to Salary", "hourly, weekly, monthly and annual pay equivalents after tax")]:
    for region in ("CA", "US"):
        fpx.add(f"{key}-calculator{reg_slug(region)}", f"{label} Calculator{reg_sfx(region)}", REG_COL[region], "calculator",
                dict(calc_type="paycheck", variant=key), region, "Employees comparing pay scenarios",
                f"Shows {desc} using editable {'federal and provincial' if region == 'CA' else 'federal and state'} tax tables.", 9,
                f"{label} Calculator Spreadsheet", ["Take Home Pay", "Net Pay", "Tax Estimate"],
                [f"{label.lower()}", "paycheck calculator", "take home pay"])

# ==========================================================================
# F. Canadian land transfer tax / closing costs by province
# ==========================================================================
LTT = [("Ontario", "Ontario land transfer tax and first-time buyer rebate"),
       ("Toronto", "provincial plus Toronto municipal land transfer tax"),
       ("British Columbia", "BC property transfer tax and first-time buyer exemption"),
       ("Quebec", "Quebec welcome tax (droits de mutation)"),
       ("Manitoba", "Manitoba land transfer tax"),
       ("Nova Scotia", "Nova Scotia deed transfer tax"),
       ("New Brunswick", "New Brunswick property transfer tax"),
       ("Prince Edward Island", "PEI real property transfer tax"),
       ("Alberta", "Alberta land title and mortgage registration fees"),
       ("Saskatchewan", "Saskatchewan land title transfer fees"),
       ("Newfoundland and Labrador", "Newfoundland and Labrador registration fees")]
fl = fam("ltt", 5)
for pv, desc in LTT:
    fl.add(f"closing-costs-{slugify(pv)}", f"{pv} Home Closing Costs Calculator", "canada", "event_budget",
           dict(event="home_purchase", province=pv, line_items=["Transfer Tax/Fees", "Legal", "Title Insurance", "Inspection",
                                                                "CMHC PST (where applicable)", "Adjustments", "Moving"]),
           "CA", f"Home buyers in {pv}",
           f"Estimates cash needed to close in {pv}, including {desc}, legal fees and adjustments.", 10,
           f"{pv} Closing Costs Calculator", ["Land Transfer Tax", "First Time Buyer", "Cash to Close"],
           [f"{pv.lower()} home", "land transfer tax", "closing costs", "first home canada"])

# ==========================================================================
# G. Debt types and methods
# ==========================================================================
DEBTS = [
    ("federal-student-loans", "US Federal Student Loan", "US", "avalanche", "federal student loans across servicers, with IDR and standard plan payments side by side"),
    ("private-student-loans", "Private Student Loan", "US", "avalanche", "private student loans by rate with refinancing comparison"),
    ("canada-student-loans", "Canada Student Loan", "CA", "avalanche", "Canada and provincial student loans, grace period interest and RAP payments"),
    ("auto-loan", "Auto Loan", "ALL", "single", "a vehicle loan with extra payments and the point where you owe less than the car is worth"),
    ("heloc", "HELOC", "ALL", "single", "a home equity line of credit with interest-only and principal paydown phases"),
    ("line-of-credit", "Line of Credit", "CA", "single", "an unsecured or student line of credit at a variable rate"),
    ("medical-debt", "Medical Debt", "US", "snowball", "medical bills in payment plans and collections, with negotiation notes"),
    ("bnpl", "Buy Now Pay Later", "ALL", "snowball", "buy-now-pay-later plans with each instalment date and the total owed across apps"),
    ("personal-loan", "Personal Loan", "ALL", "single", "a fixed-rate personal loan with prepayment options"),
    ("family-loan", "Family & Friends Loan", "ALL", "custom", "informal loans between family members with an agreed schedule and payment log"),
    ("cra-tax-debt", "CRA Tax Balance", "CA", "single", "a balance owing to CRA with arrears interest and a payment arrangement"),
    ("irs-tax-debt", "IRS Installment Agreement", "US", "single", "an IRS balance on an installment agreement with penalties and interest"),
    ("payday-loan-exit", "Payday Loan Exit", "ALL", "snowball", "payday and high-cost loans, ordered to stop rollovers first"),
    ("store-cards", "Store Credit Card", "ALL", "snowball", "retail and store cards with deferred-interest promotion end dates"),
    ("promo-financing", "0% Promo Financing", "ALL", "custom", "0% furniture, appliance and electronics financing with payments sized to clear before the promo ends"),
    ("balance-transfer", "Balance Transfer Countdown", "ALL", "single", "a 0% balance transfer with the monthly payment needed to clear it before the rate resets"),
    ("collections", "Collections Accounts", "ALL", "custom", "accounts in collections with settlement offers, letters and dates"),
    ("rv-boat-loan", "RV & Boat Loan", "ALL", "single", "an RV or boat loan with long amortization and extra-payment scenarios"),
    ("credit-cards-multi", "Multiple Credit Card", "ALL", "avalanche", "several credit cards with different APRs and minimum-payment rules"),
    ("business-debt", "Small Business Debt", "ALL", "avalanche", "business loans, equipment financing and business cards"),
]
fd = fam("debt_type", 8)
for key, label, region, method, desc in DEBTS:
    fd.add(f"{key}-payoff-planner", f"{label} Payoff Planner", REG_COL.get(region, "debt-freedom"), "debt",
           dict(method=method, debt_type=key), region, f"Borrowers paying off {label.lower()} debt",
           f"Plans payoff of {desc}.", 14, f"{label} Payoff Spreadsheet", ["Debt Payoff Tracker", "Payoff Date", "Interest Saved"],
           [f"{label.lower()} payoff", "debt payoff", "debt tracker"])
for key, label, method, desc in [
    ("debt-snowflake", "Debt Snowflake Tracker", "snowflake", "logs small extra payments from savings, cash-back and side income and shows the months they cut"),
    ("custom-order-debt", "Custom-Order Debt Payoff Planner", "custom", "lets you rank debts in your own order and compares it with snowball and avalanche"),
    ("couples-debt-payoff", "Couples Debt Payoff Planner", "snowball_vs_avalanche", "combines both partners' debts and shows who pays what toward a shared debt-free date"),
    ("debt-and-savings-balance", "Debt vs Savings Split Planner", "custom", "splits extra money between debt payoff and an emergency fund and shows the effect on both"),
    ("debt-free-countdown", "Debt-Free Countdown", "snowball", "shows days to debt-free, a fill-in thermometer per debt and milestone dates"),
    ("pure-avalanche", "Debt Avalanche Planner", "avalanche", "pays the highest-APR debt first and reports the interest saved versus minimum payments"),
    ("pure-snowball", "Debt Snowball Planner", "snowball", "pays the smallest balance first and lists each payoff milestone"),
]:
    fd.add(key, label, "debt-freedom", "debt", dict(method=method, variant=key), "ALL", "Households paying off debt",
           f"A debt plan that {desc}.", 14, label.replace("Planner", "Spreadsheet"), ["Debt Payoff", "Debt Free Date", "Tracker"],
           ["debt payoff", "debt free", "debt tracker", label.lower()])

# ==========================================================================
# H. Savings goals, challenges, emergency funds
# ==========================================================================
GOALS = [
    ("new-car", "New Car Fund", ["Down Payment or Full Price", "Taxes & Fees", "Insurance Increase"]),
    ("vacation-fund", "Vacation Fund", ["Flights", "Lodging", "Spending Money"]),
    ("wedding-fund", "Wedding Savings Fund", ["Ring", "Ceremony", "Reception", "Honeymoon"]),
    ("baby-fund", "Baby Savings Fund", ["Delivery Costs", "Nursery", "Leave Income Gap"]),
    ("christmas-fund", "Christmas Savings Fund", ["Gifts", "Food", "Travel"]),
    ("pet-emergency-fund", "Pet & Vet Emergency Fund", ["Vet Emergencies", "Annual Care", "Insurance Deductible"]),
    ("home-maintenance-fund", "Home Maintenance Fund", ["Roof", "HVAC", "Appliances", "Exterior"]),
    ("medical-deductible-fund", "Medical Deductible Fund", ["Deductible", "Dental", "Vision", "Prescriptions"]),
    ("tech-upgrade-fund", "Tech Upgrade Fund", ["Phone", "Laptop", "Tablet"]),
    ("furniture-fund", "Furniture Fund", ["Living Room", "Bedroom", "Dining"]),
    ("property-tax-fund", "Property Tax Fund", ["Instalments", "Supplementary Bills"]),
    ("insurance-premium-fund", "Annual Insurance Premium Fund", ["Auto", "Home", "Life"]),
    ("kids-activities-fund", "Kids Activities Fund", ["Sports Fees", "Equipment", "Camps", "Lessons"]),
    ("orthodontics-fund", "Braces & Orthodontics Fund", ["Consultation", "Treatment Plan", "Retainers"]),
    ("college-move-in-fund", "College Move-In Fund", ["Dorm Supplies", "Laptop", "Travel"]),
    ("sabbatical-fund", "Sabbatical Fund", ["Living Costs", "Travel", "Health Coverage"]),
    ("career-change-fund", "Career Change Fund", ["Living Costs", "Courses", "Certification"]),
    ("job-loss-fund", "Job Loss Bridge Fund", ["Essentials", "Health Coverage", "Job Search"]),
    ("new-roof-fund", "Roof Replacement Fund", ["Quotes", "Materials", "Labour"]),
    ("appliance-fund", "Appliance Replacement Fund", ["Fridge", "Washer/Dryer", "Furnace/Water Heater"]),
    ("giving-fund", "Tithing & Giving Tracker", ["Church/Tithe", "Charities", "Missions", "Spontaneous Giving"]),
    ("gift-fund", "Year-Round Gift Fund", ["Birthdays", "Weddings", "Showers", "Holidays"]),
    ("travel-family-visits", "Family Visits Travel Fund", ["Flights Home", "Gifts", "Time Off"]),
    ("hobby-fund", "Hobby & Gear Fund", ["Equipment", "Classes", "Events"]),
]
fsg = fam("goal", 7)
for key, label, sub in GOALS:
    fsg.add(key, label, "savings-goals", "savings_goal", dict(goals=sub, challenge_type="none", goal=key), "ALL",
            "Savers with a specific target",
            f"Tracks {join_and(sub).lower()} toward a target date and shows the monthly deposit needed.",
            10, f"{label} Spreadsheet", ["Savings Tracker", "Sinking Fund", "Progress Bar"],
            [label.lower().replace(" fund", " savings"), "sinking funds", "savings goal"])
CHALLENGES = [
    ("reverse-52-week", "Reverse 52-Week Savings Challenge", "reverse_52_week", "starts with the largest deposit in January and ends with the smallest"),
    ("26-paycheck-challenge", "26-Paycheck Savings Challenge", "26_biweekly", "adds a rising deposit on each of 26 biweekly paydays"),
    ("365-day-penny", "365-Day Penny Challenge", "365_day_penny", "saves one cent more each day for a year"),
    ("12-month-challenge", "12-Month Savings Challenge", "fixed_amount", "splits a yearly target into 12 monthly deposits with check-offs"),
    ("1000-in-30-days", "$1,000 in 30 Days Challenge", "fixed_amount", "lists daily actions and deposits that add up to 1,000 in a month"),
    ("10k-savings-challenge", "10K Savings Challenge", "dice_or_grid", "fills a 100-cell grid of mixed amounts that totals 10,000"),
    ("5k-savings-challenge", "5K Savings Challenge", "dice_or_grid", "fills a grid of mixed amounts that totals 5,000"),
    ("round-up-challenge", "Round-Up Savings Challenge", "round_up", "rounds each purchase up and totals the spare change saved"),
    ("200-envelope", "200 Envelope Challenge", "100_envelope", "marks off 200 numbered envelopes for a larger yearly total"),
    ("50-envelope-kids", "50 Envelope Challenge for Kids", "100_envelope", "marks off 50 small envelopes sized for a child's allowance"),
    ("vacation-savings-grid", "Vacation Savings Grid", "dice_or_grid", "fills a grid sized to a trip cost with a countdown to departure"),
    ("christmas-countdown-challenge", "Christmas Countdown Savings Challenge", "fixed_amount", "spreads holiday costs over the weeks remaining before December"),
    ("weekly-20-challenge", "$20 a Week Challenge", "fixed_amount", "saves a fixed 20 each week and shows the yearly total"),
    ("no-spend-weekends", "No-Spend Weekends Challenge", "no_spend", "marks weekends without discretionary spending and estimates money kept"),
    ("emergency-fund-challenge", "Emergency Fund Challenge", "dice_or_grid", "fills a grid that totals one month of essential expenses"),
]
fch = fam("challenge", 7)
for key, label, ct, desc in CHALLENGES:
    fch.add(key, label, "savings-goals", "savings_goal", dict(goals=[label], challenge_type=ct, variant=key), "ALL", "Savers who like visual challenges",
            f"A savings challenge that {desc}.", 7, f"{label} Spreadsheet", ["Money Saving Challenge", "Savings Tracker", "Printable"],
            ["savings challenge", "money challenge", key.replace("-", " ")[:20]])
for key, label, months, aud in [("self-employed-emergency-fund", "Self-Employed Emergency Fund", [6, 9, 12], "Self-employed workers"),
                                ("single-income-emergency-fund", "Single-Income Emergency Fund", [6, 9], "One-income households"),
                                ("starter-emergency-fund", "Starter Emergency Fund (1,000)", [1], "People with no cash cushion yet"),
                                ("retiree-cash-bucket", "Retiree Cash Bucket", [12, 24], "Retirees holding spending cash")]:
    fch.add(key, label, "savings-goals" if "retiree" not in key else "retirement", "savings_goal",
            dict(goals=["Emergency Fund"], challenge_type="none", months_of_expenses=months, variant=key), "ALL", aud,
            f"Sizes a cash reserve at {join_and(list(map(str, months)))} months of essentials for {aud.lower()} and tracks deposits toward it.", 10,
            f"{label} Spreadsheet", ["Savings Tracker", "Months of Expenses", "Progress"],
            ["emergency fund", "rainy day fund", "savings tracker"])

# ==========================================================================
# I. Events
# ==========================================================================
EVENTS = [
    # weddings
    ("micro-wedding", "Micro Wedding Budget", "wedding", ["Venue", "Catering", "Photography", "Attire", "Flowers", "Cake"]),
    ("elopement", "Elopement Budget", "wedding", ["Travel", "Officiant", "Photographer", "Attire", "Licence", "Celebration Dinner"]),
    ("destination-wedding", "Destination Wedding Budget", "wedding", ["Resort Package", "Travel", "Guest Welcome Bags", "Photography", "Attire", "Legal Fees"]),
    ("courthouse-wedding-reception", "Courthouse Wedding & Reception Budget", "wedding", ["Licence", "Reception Venue", "Catering", "Photography", "Attire"]),
    ("multi-day-cultural-wedding", "Multi-Day Cultural Wedding Budget", "wedding", ["Pre-Wedding Events", "Ceremony", "Reception", "Attire (multiple)", "Decor", "Catering", "Gifts"]),
    ("wedding-guest-budget", "Wedding Guest & Bridesmaid Budget", "wedding", ["Attire", "Travel", "Gift", "Bachelorette/Bachelor", "Shower Gift"]),
    ("vow-renewal", "Vow Renewal Budget", "wedding", ["Venue", "Food", "Photography", "Attire", "Rings"]),
    ("engagement-ring", "Engagement Ring & Proposal Budget", "celebration", ["Ring", "Insurance", "Proposal Setting", "Photographer"]),
    # holidays
    ("thanksgiving-dinner", "Thanksgiving Dinner Budget", "holiday_party", ["Turkey/Main", "Sides", "Desserts", "Drinks", "Decor", "Hosting Supplies"]),
    ("hanukkah", "Hanukkah Budget", "holiday", ["Gifts (8 nights)", "Food", "Candles & Decor", "Gatherings"]),
    ("diwali", "Diwali Budget", "holiday", ["Sweets", "Gifts", "Clothing", "Decor & Diyas", "Puja", "Gatherings"]),
    ("eid", "Eid & Ramadan Budget", "holiday", ["Iftar Groceries", "Zakat", "Eid Clothing", "Gifts/Eidi", "Gatherings"]),
    ("lunar-new-year", "Lunar New Year Budget", "holiday", ["Red Envelopes", "Reunion Dinner", "Decor", "Clothing", "Travel"]),
    ("easter", "Easter Budget", "holiday", ["Baskets", "Dinner", "Clothing", "Decor", "Church Giving"]),
    ("halloween", "Halloween Budget", "holiday", ["Costumes", "Candy", "Decor", "Party"]),
    ("valentines", "Valentine's Day Budget", "holiday", ["Dinner", "Gift", "Flowers", "Cards"]),
    ("black-friday", "Black Friday Shopping Plan", "gifts", ["Gift List", "Price Targets", "Store", "Deal Found", "Bought"]),
    ("holiday-hosting", "Holiday Hosting Budget", "holiday_party", ["Food", "Drinks", "Decor", "Guest Room", "Cleaning"]),
    ("mothers-fathers-day", "Mother's & Father's Day Budget", "gifts", ["Gift", "Meal", "Cards", "Experience"]),
    ("stocking-stuffers", "Stocking Stuffer Tracker", "gifts", ["Recipient", "Items", "Cost", "Bought"]),
    # trips
    ("disney-trip", "Disney Trip Budget", "trip", ["Park Tickets", "Hotel", "Flights", "Dining Plan", "Lightning Lane", "Souvenirs"]),
    ("road-trip", "Road Trip Budget", "trip", ["Fuel", "Lodging", "Food", "Attractions", "Vehicle Prep", "Tolls"]),
    ("cruise", "Cruise Budget", "trip", ["Fare", "Gratuities", "Excursions", "Drinks Package", "Flights to Port", "Wi-Fi"]),
    ("all-inclusive", "All-Inclusive Resort Budget", "trip", ["Package", "Excursions", "Tips", "Travel Insurance", "Airport Transfers"]),
    ("europe-trip", "Europe Trip Budget", "trip", ["Flights", "Rail Pass", "Lodging", "Food", "Museums", "Currency Fees"]),
    ("ski-trip", "Ski Trip Budget", "trip", ["Lift Tickets", "Rentals", "Lodging", "Lessons", "Food", "Travel"]),
    ("camping-rv-trip", "Camping & RV Trip Budget", "trip", ["Site Fees", "Fuel", "Food", "Gear", "Park Passes"]),
    ("honeymoon", "Honeymoon Budget", "trip", ["Flights", "Lodging", "Excursions", "Dining", "Travel Insurance"]),
    ("girls-trip-bachelorette", "Bachelorette & Group Trip Splitter", "trip", ["Lodging", "Activities", "Food", "Decor", "Split per Person"]),
    ("snowbird-winter", "Snowbird Winter Budget", "trip", ["Rental", "Travel Medical Insurance", "Vehicle", "Utilities at Home", "Activities"]),
    ("family-reunion", "Family Reunion Budget", "celebration", ["Venue", "Food", "Activities", "T-Shirts", "Shared Costs"]),
    ("japan-trip", "Japan Trip Budget", "trip", ["Flights", "JR/Transit Passes", "Lodging", "Food", "Activities"]),
    ("backpacking", "Backpacking Trip Budget", "trip", ["Flights", "Hostels", "Transit", "Food", "Gear", "Insurance"]),
    ("theme-park-trip", "Theme Park Trip Budget", "trip", ["Tickets", "Hotel", "Food", "Parking", "Souvenirs"]),
    # baby / family
    ("nursery", "Nursery Setup Budget", "baby", ["Crib", "Mattress", "Dresser", "Decor", "Monitor", "Storage"]),
    ("newborn-first-year", "Baby's First Year Cost Planner", "baby", ["Diapers", "Formula/Feeding", "Clothing", "Medical", "Childcare", "Gear"]),
    ("fertility-ivf", "Fertility & IVF Cost Planner", "baby", ["Consultations", "Medications", "Procedures", "Monitoring", "Travel", "Insurance Claims"]),
    ("adoption", "Adoption Cost Planner", "baby", ["Agency Fees", "Home Study", "Legal", "Travel", "Grants & Credits"]),
    ("twins", "Twins Budget Planner", "baby", ["Double Gear", "Diapers x2", "Feeding", "Childcare", "Vehicle"]),
    ("baby-shower", "Baby Shower Budget", "party", ["Venue", "Food", "Decor", "Games & Prizes", "Invitations"]),
    # moves
    ("cross-country-move", "Cross-Country Move Budget", "move", ["Movers/Container", "Travel", "Vehicle Shipping", "Temporary Housing", "Deposits"]),
    ("move-canada-to-us", "Moving from Canada to the US Budget", "move", ["Visa/Immigration", "Movers", "Vehicle Import", "Deposits", "Currency Transfer"]),
    ("move-us-to-canada", "Moving from the US to Canada Budget", "move", ["Immigration", "Movers", "Vehicle Import (RIV)", "Deposits", "Health Coverage Gap"]),
    ("military-pcs", "Military PCS Move Budget", "move", ["DITY/PPM", "Travel", "Temporary Lodging", "Deposits", "Reimbursements"]),
    ("downsizing", "Downsizing Move Budget", "move", ["Sale Prep", "Movers", "Storage", "Estate Sale", "New Home Setup"]),
    ("first-apartment", "First Apartment Setup Budget", "move", ["First & Last Rent", "Furniture", "Kitchen", "Utilities Setup", "Tenant Insurance"]),
    ("dorm-move-in", "Dorm Move-In Budget", "move", ["Bedding", "Storage", "Tech", "Supplies", "Travel"]),
    # renovation
    ("kitchen-renovation", "Kitchen Renovation Budget", "renovation", ["Cabinets", "Counters", "Appliances", "Plumbing", "Electrical", "Flooring", "Labour"]),
    ("bathroom-renovation", "Bathroom Renovation Budget", "renovation", ["Tile", "Vanity", "Fixtures", "Plumbing", "Ventilation", "Labour"]),
    ("basement-finishing", "Basement Finishing Budget", "renovation", ["Framing", "Insulation", "Drywall", "Electrical", "Flooring", "Egress", "Permits"]),
    ("deck-patio", "Deck & Patio Budget", "renovation", ["Materials", "Footings", "Railings", "Labour", "Permits", "Furniture"]),
    ("roof-replacement", "Roof Replacement Budget", "renovation", ["Shingles", "Underlayment", "Labour", "Disposal", "Flashing", "Permit"]),
    ("flooring", "Flooring Project Budget", "renovation", ["Material per sq ft", "Underlay", "Removal", "Labour", "Trim"]),
    ("landscaping", "Landscaping Budget", "renovation", ["Design", "Plants", "Hardscape", "Irrigation", "Lighting", "Labour"]),
    ("secondary-suite", "Secondary Suite & ADU Budget", "renovation", ["Permits", "Separate Entrance", "Kitchen", "Bathroom", "Fire Separation", "Rental Projection"]),
    ("home-office-build", "Home Office Setup Budget", "renovation", ["Desk", "Chair", "Lighting", "Tech", "Electrical", "Soundproofing"]),
    ("heat-pump-solar", "Heat Pump & Solar Upgrade Budget", "renovation", ["Equipment", "Installation", "Electrical Upgrade", "Rebates", "Tax Credits", "Payback"]),
    ("whole-home-reno", "Whole-Home Renovation Budget", "renovation", ["Design", "Structural", "Mechanical", "Kitchen", "Baths", "Finishes", "Contingency"]),
    # celebrations
    ("graduation-party", "Graduation Party Budget", "party", ["Venue", "Food", "Decor", "Announcements", "Photos"]),
    ("quinceanera", "Quinceañera Budget", "celebration", ["Venue", "Dress", "Court", "Catering", "Music", "Photography"]),
    ("bar-bat-mitzvah", "Bar & Bat Mitzvah Budget", "celebration", ["Venue", "Catering", "Entertainment", "Attire", "Invitations", "Tutoring"]),
    ("sweet-16", "Sweet 16 Party Budget", "party", ["Venue", "Food", "DJ", "Decor", "Outfit"]),
    ("milestone-birthday", "Milestone Birthday Budget", "party", ["Venue", "Food", "Drinks", "Entertainment", "Decor"]),
    ("anniversary", "Anniversary Celebration Budget", "celebration", ["Dinner/Trip", "Gift", "Party", "Photography"]),
    ("retirement-party", "Retirement Party Budget", "party", ["Venue", "Food", "Gift", "Slideshow", "Invitations"]),
    ("bridal-shower", "Bridal Shower Budget", "party", ["Venue", "Food", "Decor", "Games", "Favors"]),
    ("funeral", "Funeral & Memorial Cost Planner", "celebration", ["Funeral Home", "Burial/Cremation", "Service", "Reception", "Obituary", "Headstone"]),
    # other life
    ("new-puppy", "New Puppy Budget", "baby", ["Adoption Fee", "Vet Visits", "Food", "Crate & Gear", "Training", "Insurance"]),
    ("new-car-purchase", "New Car Purchase Budget", "move", ["Price", "Taxes", "Fees", "Insurance", "Accessories", "Trade-in"]),
    ("starting-a-business", "Business Startup Cost Budget", "move", ["Registration", "Equipment", "Website", "Inventory", "Marketing", "Insurance"]),
    ("college-first-year", "First Year of College Cost Planner", "move", ["Tuition", "Housing", "Meal Plan", "Books", "Travel", "Personal"]),
]
fe = fam("event", 7)
for key, label, ev, items in EVENTS:
    region = "ALL"
    if key == "military-pcs":
        region = "US"
    fe.add(key + ("-budget" if not key.endswith(("budget", "planner")) else ""), label, "life-events", "event_budget",
           dict(event=ev, line_items=items, variant=key), region, "Households planning this event",
           f"Tracks estimated and actual costs for {join_and([i.lower() for i in items[:4]])} with due dates and a remaining-budget total.",
           12 if ev in ("wedding", "renovation", "baby") else 9,
           f"{label} Spreadsheet", ["Planner", "Expense Tracker", "Payment Schedule"],
           [label.lower().replace(" budget", "").replace(" planner", "")[:20], "event budget", "budget planner"])

# ==========================================================================
# J. Investments
# ==========================================================================
INV = [
    ("tfsa-portfolio-tracker", "TFSA Portfolio Tracker", "CA", "stocks_etfs", "holdings inside one or more TFSAs with contribution room alongside"),
    ("rrsp-portfolio-tracker", "RRSP Portfolio Tracker", "CA", "stocks_etfs", "RRSP holdings with contribution history and allocation"),
    ("canadian-dividend-tracker", "Canadian Dividend Tracker", "CA", "dividend_stocks_ca", "Canadian dividend stocks with the dividend tax credit noted for non-registered income"),
    ("acb-tracker-canada", "Adjusted Cost Base (ACB) Tracker", "CA", "acb", "adjusted cost base across buys, sells, DRIPs and return of capital for capital-gains reporting"),
    ("couch-potato-portfolio", "Couch Potato Portfolio Tracker", "CA", "rebalance", "a three- or four-ETF Canadian index portfolio with annual rebalancing"),
    ("gic-ladder", "GIC Ladder Tracker", "CA", "ladder", "staggered GIC maturities with reinvestment dates and CDIC coverage per institution"),
    ("us-dividend-tracker", "US Dividend Growth Tracker", "US", "dividend_growth", "US dividend growth stocks with qualified-dividend income and payout history"),
    ("three-fund-portfolio", "Three-Fund Portfolio Tracker", "US", "rebalance", "a US total market, international and bond fund portfolio across 401(k), IRA and taxable accounts"),
    ("cost-basis-tracker-us", "Cost Basis & Wash Sale Tracker", "US", "cost_basis", "lot-level cost basis, holding period and 30-day wash-sale flags"),
    ("cd-treasury-ladder", "CD & Treasury Ladder Tracker", "US", "ladder", "CD, T-bill and Treasury note rungs with maturity dates and yields"),
    ("i-bond-tracker", "I Bond Tracker", "US", "ladder", "I bond purchases, composite rates, the 12-month lockup and 3-month penalty window"),
    ("rsu-espp-tracker", "RSU & ESPP Tracker", "ALL", "equity_comp", "vest dates, shares withheld for tax, ESPP discounts and sell-to-cover lots"),
    ("crypto-portfolio-tracker", "Crypto Portfolio Tracker", "ALL", "crypto", "coin holdings across wallets and exchanges with cost basis and allocation"),
    ("real-estate-portfolio", "Real Estate Portfolio Tracker", "ALL", "real_estate", "property values, mortgages, equity and rental income across properties"),
    ("drip-tracker", "DRIP Reinvestment Tracker", "ALL", "dividend_drip", "dividend reinvestment purchases and the share count they add each quarter"),
    ("dividend-calendar", "Monthly Dividend Calendar", "ALL", "dividend_calendar", "expected dividend payments by month so income can be smoothed across the year"),
    ("asset-location-planner", "Asset Location Planner", "ALL", "asset_location", "which holdings to keep in tax-sheltered versus taxable accounts and the rebalance across them"),
    ("etf-overlap-checker", "ETF Overlap & Allocation Checker", "ALL", "etf_overlap", "combined sector, region and top-holding exposure across several ETFs"),
    ("kids-investment-tracker", "Kids Investment Account Tracker", "ALL", "stocks_etfs_kids", "investments held for each child with contributions and growth"),
    ("robo-advisor-tracker", "Robo-Advisor & Managed Account Tracker", "ALL", "managed", "managed account balances, fees paid and returns net of fees"),
    ("precious-metals-tracker", "Precious Metals Tracker", "ALL", "metals", "gold and silver holdings by weight, purchase premium and current value"),
    ("options-income-log", "Covered Call Income Log", "ALL", "options_income", "covered call premiums, assignments and annualized return per position"),
    ("fhsa-investment-tracker", "FHSA Investment Tracker", "CA", "stocks_etfs", "FHSA holdings with the investment horizon matched to the home purchase date"),
    ("resp-investment-tracker", "RESP Investment Tracker", "CA", "stocks_etfs", "RESP holdings per beneficiary with grants and a glide path toward school"),
    ("hsa-investment-tracker", "HSA Investment Tracker", "US", "stocks_etfs", "invested HSA balance, cash threshold and unreimbursed receipts as a future withdrawal bank"),
    ("roth-ira-tracker", "Roth IRA Tracker", "US", "stocks_etfs", "Roth IRA contributions, five-year clocks and holdings"),
    ("401k-fund-tracker", "401(k) Fund Allocation Tracker", "US", "rebalance", "401(k) fund menu choices, expense ratios and target allocation"),
]
fi = fam("investment", 7)
for key, label, region, ht, desc in INV:
    fi.add(key, label, "wealth-investing" if region == "ALL" else REG_COL[region], "investment",
           dict(holdings_type=ht, variant=key), region, "Self-directed investors", f"Tracks {desc}.", 17,
           f"{label} Spreadsheet", ["Investment Tracker", "Portfolio", "Allocation"],
           [label.lower()[:20], "portfolio tracker", "investing"])

# ==========================================================================
# K. Calculators
# ==========================================================================
CALCS = [
    # slug, name, region, calc_type, params extra, summary, collection
    ("biweekly-mortgage-calculator", "Accelerated Biweekly Mortgage Calculator", "ALL", "amortization", {"loan": "mortgage", "frequency": "accelerated_biweekly"},
     "Compares monthly, biweekly and accelerated biweekly payments and the years each one takes off the mortgage.", "wealth-investing"),
    ("mortgage-renewal-comparison-canada", "Mortgage Renewal Rate Comparison (Canada)", "CA", "loan_compare", {"loan": "mortgage_renewal"},
     "Compares renewal offers by term, rate type and penalty to show payment and interest over the term.", "canada"),
    ("mortgage-penalty-calculator-canada", "Mortgage Break Penalty Calculator (Canada)", "CA", "loan_compare", {"loan": "mortgage_break"},
     "Estimates three-month-interest and IRD penalties to break a fixed mortgage and the savings from a lower rate.", "canada"),
    ("refinance-breakeven-us", "Refinance Break-Even Calculator (US)", "US", "loan_compare", {"loan": "refinance"},
     "Shows the months until closing costs are recovered by a lower refinance payment.", "usa"),
    ("arm-vs-fixed-us", "ARM vs Fixed Mortgage Calculator", "US", "loan_compare", {"loan": "arm_vs_fixed"},
     "Compares an adjustable-rate mortgage against a fixed rate under rising, flat and falling rate paths.", "usa"),
    ("variable-vs-fixed-canada", "Variable vs Fixed Mortgage Calculator (Canada)", "CA", "loan_compare", {"loan": "variable_vs_fixed"},
     "Compares variable and fixed mortgage costs across a 5-year term under three rate paths.", "canada"),
    ("heloc-calculator", "HELOC Payment Calculator", "ALL", "amortization", {"loan": "heloc"},
     "Shows interest-only and repayment-phase payments for a home equity line of credit.", "debt-freedom"),
    ("personal-loan-calculator", "Personal Loan Calculator", "ALL", "amortization", {"loan": "personal"},
     "Builds the payment schedule for a personal loan and the interest saved by paying extra.", "debt-freedom"),
    ("student-loan-repayment-plans-us", "Student Loan Repayment Plan Comparison (US)", "US", "loan_compare", {"loan": "student_idr"},
     "Compares standard, graduated and income-driven repayment totals and monthly payments.", "usa"),
    ("pslf-tracker", "PSLF Qualifying Payment Tracker", "US", "loan_compare", {"loan": "pslf"},
     "Counts qualifying payments toward Public Service Loan Forgiveness and projects the forgiveness date.", "usa"),
    ("balance-transfer-calculator", "Balance Transfer Calculator", "ALL", "loan_compare", {"loan": "balance_transfer"},
     "Compares keeping a card balance against a balance transfer after the transfer fee and promo period.", "debt-freedom"),
    ("minimum-payment-trap", "Minimum Payment Cost Calculator", "ALL", "amortization", {"loan": "credit_card_minimum"},
     "Shows how long a card takes to clear at the minimum payment and the total interest that costs.", "debt-freedom"),
    ("lump-sum-vs-dca", "Lump Sum vs Dollar-Cost Averaging Calculator", "ALL", "compound_growth", {"variant": "lump_vs_dca"},
     "Compares investing a lump sum now against spreading it over 6 to 24 months under several return paths.", "wealth-investing"),
    ("tfsa-growth-calculator", "TFSA Growth Calculator", "CA", "compound_growth", {"account": "TFSA"},
     "Projects TFSA growth from current room, yearly contributions and returns.", "canada"),
    ("resp-growth-calculator", "RESP Growth Calculator", "CA", "compound_growth", {"account": "RESP"},
     "Projects RESP value at age 18 including CESG grants and any provincial grant.", "canada"),
    ("roth-ira-growth-calculator", "Roth IRA Growth Calculator", "US", "compound_growth", {"account": "Roth IRA"},
     "Projects Roth IRA tax-free growth from annual contributions to retirement age.", "usa"),
    ("hsa-retirement-calculator", "HSA as a Retirement Account Calculator", "US", "compound_growth", {"account": "HSA"},
     "Projects an invested HSA and the medical receipts available for tax-free withdrawals in retirement.", "usa"),
    ("inflation-calculator", "Inflation Impact Calculator", "ALL", "compound_growth", {"variant": "inflation"},
     "Shows what today's costs and savings are worth in future years at a chosen inflation rate.", "wealth-investing"),
    ("millionaire-date-calculator", "Millionaire Date Calculator", "ALL", "compound_growth", {"variant": "target_date"},
     "Calculates the date a portfolio reaches a target balance at current savings and return.", "wealth-investing"),
    ("lean-fire-calculator", "Lean FIRE Calculator", "ALL", "fire", {"variant": "lean"},
     "Calculates a FIRE number and date for a minimal-spending early retirement.", "wealth-investing"),
    ("fat-fire-calculator", "Fat FIRE Calculator", "ALL", "fire", {"variant": "fat"},
     "Calculates a FIRE number and date for a higher-spending retirement with travel and gifting.", "wealth-investing"),
    ("barista-fire-calculator", "Barista FIRE Calculator", "ALL", "fire", {"variant": "barista"},
     "Shows the portfolio needed when part-time income covers part of early-retirement spending.", "wealth-investing"),
    ("fire-calculator-canada", "FIRE Calculator (Canada)", "CA", "fire", {"variant": "canada", "benefits": ["CPP", "OAS"]},
     "FIRE projection with TFSA, RRSP and non-registered buckets and reduced CPP and OAS from 65.", "canada"),
    ("fire-calculator-us", "FIRE Calculator (US)", "US", "fire", {"variant": "us", "benefits": ["Social Security"], "bridge": ["Roth ladder", "72(t)", "ACA"]},
     "FIRE projection with 401(k), Roth and taxable buckets, a Roth conversion ladder and ACA health costs.", "usa"),
    ("fire-couples-calculator", "Couples FIRE Calculator", "ALL", "fire", {"variant": "couples"},
     "Projects financial independence for two earners with different incomes, ages and retirement dates.", "wealth-investing"),
    ("bucket-strategy-planner", "Retirement Bucket Strategy Planner", "ALL", "retirement_drawdown", {"strategy": "buckets"},
     "Splits retirement savings into cash, bond and growth buckets and schedules refills each year.", "retirement"),
    ("guardrails-withdrawal", "Guardrails Withdrawal Planner", "ALL", "retirement_drawdown", {"strategy": "guardrails"},
     "Raises or cuts retirement spending when the withdrawal rate crosses upper and lower guardrails.", "retirement"),
    ("rrif-withdrawal-calculator", "RRIF Minimum Withdrawal Calculator", "CA", "retirement_drawdown", {"strategy": "rrif_min"},
     "Calculates RRIF minimum withdrawals by age and the remaining balance to age 95.", "canada"),
    ("cpp-timing-calculator", "CPP Start Age Calculator", "CA", "retirement_drawdown", {"strategy": "cpp_timing"},
     "Compares starting CPP from 60 to 70 and shows the break-even age for each choice.", "canada"),
    ("oas-clawback-calculator", "OAS Clawback Calculator", "CA", "retirement_drawdown", {"strategy": "oas_clawback"},
     "Estimates the OAS recovery tax from projected retirement income and tests ways to reduce it.", "canada"),
    ("pension-income-splitting", "Pension Income Splitting Calculator", "CA", "retirement_drawdown", {"strategy": "pension_split"},
     "Compares household tax with and without splitting eligible pension income between spouses.", "canada"),
    ("social-security-breakeven", "Social Security Claiming Age Calculator", "US", "retirement_drawdown", {"strategy": "ss_timing"},
     "Compares claiming Social Security from 62 to 70 and shows each break-even age.", "usa"),
    ("rmd-calculator", "Required Minimum Distribution Calculator", "US", "retirement_drawdown", {"strategy": "rmd"},
     "Calculates yearly RMDs from IRA and 401(k) balances with the uniform lifetime table.", "usa"),
    ("roth-conversion-planner", "Roth Conversion Planner", "US", "retirement_drawdown", {"strategy": "roth_conversion"},
     "Tests yearly Roth conversion amounts against tax brackets before RMDs and Social Security begin.", "usa"),
    ("medicare-irmaa-budget", "Medicare & IRMAA Cost Planner", "US", "retirement_drawdown", {"strategy": "medicare"},
     "Estimates Medicare premiums, IRMAA surcharges and out-of-pocket costs from projected income.", "usa"),
    ("rent-vs-buy-condo", "Condo Rent vs Buy Calculator", "ALL", "rent_vs_buy", {"variant": "condo", "extra_costs": ["Condo/HOA Fees", "Special Assessments"]},
     "Compares renting against buying a condo including fees and special assessments.", "wealth-investing"),
    ("rent-and-invest-calculator", "Rent and Invest the Difference Calculator", "ALL", "rent_vs_buy", {"variant": "rent_and_invest"},
     "Projects wealth when renting and investing the down payment and monthly savings versus owning.", "wealth-investing"),
    ("buy-vs-lease-home-office", "Buy vs Rent Office Space Calculator", "ALL", "rent_vs_buy", {"variant": "office"},
     "Compares owning a small office or studio against leasing over 5 to 15 years.", "side-income"),
    ("tfsa-vs-fhsa-vs-rrsp-home", "FHSA vs RRSP HBP vs TFSA Home Calculator", "CA", "tax_room", {"account": "FHSA", "compare": ["RRSP HBP", "TFSA"]},
     "Compares saving for a first home in an FHSA, an RRSP under the Home Buyers' Plan and a TFSA.", "canada"),
    ("rrsp-hbp-repayment", "RRSP Home Buyers' Plan Repayment Tracker", "CA", "tax_room", {"account": "RRSP_HBP"},
     "Tracks Home Buyers' Plan withdrawals and the yearly repayments due to avoid income inclusion.", "canada"),
    ("spousal-rrsp-calculator", "Spousal RRSP Calculator", "CA", "tax_room", {"account": "Spousal RRSP"},
     "Shows the tax saved by contributing to a spousal RRSP and tracks the three-year attribution window.", "canada"),
    ("rdsp-grant-planner", "RDSP Grant & Bond Planner", "CA", "tax_room", {"account": "RDSP"},
     "Plans RDSP contributions to capture Canada Disability Savings Grants and Bonds by income level.", "canada"),
    ("ccb-estimator", "Canada Child Benefit Estimator", "CA", "tax_room", {"account": "CCB"},
     "Estimates Canada Child Benefit payments from family net income and children's ages.", "canada"),
    ("hsa-fsa-limit-tracker", "FSA & Dependent Care FSA Tracker", "US", "tax_room", {"account": "FSA"},
     "Tracks FSA and dependent care FSA elections, claims and the use-it-or-lose-it deadline.", "usa"),
    ("backdoor-roth-tracker", "Backdoor Roth IRA Tracker", "US", "tax_room", {"account": "IRA", "variant": "backdoor"},
     "Records non-deductible IRA contributions, conversions and the pro-rata check.", "usa"),
    ("529-to-roth-rollover", "529 to Roth IRA Rollover Tracker", "US", "tax_room", {"account": "529_roth"},
     "Tracks eligible 529-to-Roth rollovers against the annual IRA limit and lifetime cap.", "usa"),
    ("household-savings-rate", "Household Savings Rate Dashboard", "ALL", "savings_rate", {"variant": "household"},
     "Calculates a combined household savings rate for two earners with each partner's share.", "wealth-investing"),
    ("savings-rate-to-fi", "Savings Rate to Retirement Calculator", "ALL", "savings_rate", {"variant": "years_to_fi"},
     "Shows years to financial independence for savings rates from 5% to 75%.", "wealth-investing"),
    ("cost-of-living-comparison", "Cost of Living Relocation Calculator", "ALL", "savings_rate", {"variant": "relocation"},
     "Compares take-home pay and core costs between two cities to show the salary needed to break even.", "households"),
    ("w2-vs-1099", "Employee vs Contractor Pay Calculator", "US", "paycheck", {"variant": "w2_vs_1099"},
     "Compares a salaried offer against a contract rate after self-employment tax and benefits.", "usa"),
    ("employee-vs-contractor-canada", "Employee vs Contractor Pay Calculator (Canada)", "CA", "paycheck", {"variant": "t4_vs_contract"},
     "Compares a T4 salary against a contract rate after both CPP halves, no EI and lost benefits.", "canada"),
    ("ei-benefits-budget", "EI Benefits Estimator & Job Loss Budget", "CA", "paycheck", {"variant": "ei_regular"},
     "Estimates EI regular benefits and plans a bare-bones budget for the benefit period.", "canada"),
    ("unemployment-budget-us", "Unemployment Benefits & Job Loss Budget (US)", "US", "paycheck", {"variant": "ui"},
     "Plans a reduced budget around state unemployment benefits and severance.", "usa"),
    ("quebec-paycheque-qpip", "Quebec Parental Leave (QPIP) Calculator", "CA", "paycheck", {"variant": "qpip"},
     "Estimates QPIP basic and special plan benefits by week for Quebec parents.", "canada"),
    ("car-total-cost-ownership", "Car Total Cost of Ownership Calculator", "ALL", "loan_compare", {"loan": "tco"},
     "Compares two or three vehicles on price, financing, fuel, insurance, maintenance and resale over the ownership period.", "debt-freedom"),
    ("ev-vs-gas", "EV vs Gas Car Cost Calculator", "ALL", "loan_compare", {"loan": "ev_vs_gas"},
     "Compares electric and gas vehicles on purchase, rebates, energy and maintenance costs per year.", "debt-freedom"),
]
fc = fam("calc", 8)
for slug, name, region, ct, extra, summary, col in CALCS:
    params = dict(calc_type=ct)
    params.update(extra)
    fc.add(slug, name, col, "calculator", params, region,
           "Canadian households" if region == "CA" else "US households" if region == "US" else "Households comparing options",
           summary, 13, f"{name.split(' (')[0]} Spreadsheet" + (" Canada" if region == "CA" and "Canada" not in name else ""),
           ["Calculator", "Scenario Comparison", "Charts"], [name.lower().split(" (")[0][:20], "finance calculator"])

# ==========================================================================
# L. Side business kinds
# ==========================================================================
BIZ = [
    ("shopify-store", "Shopify Store Profit Tracker", "shopify", True), ("amazon-fba", "Amazon FBA Profit Tracker", "amazon", True),
    ("airbnb-host", "Short-Term Rental Host Tracker", "airbnb", True), ("reseller-flipper", "Reseller & Flipper Profit Tracker", "reseller", True),
    ("craft-fair-vendor", "Craft Fair & Market Vendor Tracker", "craft_fair", True), ("youtube-channel", "YouTube Channel Income Tracker", "creator", False),
    ("print-on-demand", "Print-on-Demand Profit Tracker", "etsy", False), ("digital-products", "Digital Product Seller Tracker", "etsy", False),
    ("cleaning-business", "Cleaning Business Tracker", "service", True), ("lawn-snow-business", "Lawn Care & Snow Removal Tracker", "service", True),
    ("pet-sitting", "Pet Sitting & Dog Walking Tracker", "service", False), ("baker-home-food", "Home Baker Profit Tracker", "etsy", False),
    ("wedding-vendor", "Wedding Vendor Booking & Income Tracker", "service", False), ("bookkeeper-va", "Freelance Bookkeeper Tracker", "service", False),
    ("mileage-log", "Business Mileage Log", "mileage", False), ("long-term-rental", "Long-Term Rental Landlord Tracker", "rental", True),
    ("vending-machines", "Vending Machine Route Tracker", "reseller", False), ("event-dj", "Event DJ & Entertainer Tracker", "service", False),
    ("handyman", "Handyman Job Tracker", "service", True), ("tiktok-shop-affiliate", "Affiliate Marketing Income Tracker", "creator", False),
    ("1099-expense-tracker", "1099 Contractor Expense Tracker", "freelancer_tax", False), ("invoice-tracker", "Freelance Invoice & Payment Tracker", "invoicing", False),
    ("inventory-tracker", "Small Business Inventory Tracker", "inventory", False), ("pricing-calculator", "Handmade Pricing Calculator", "etsy", False),
    ("food-truck", "Food Truck Profit Tracker", "service", True),
]
BIZ_SUMMARY = {
    "shopify-store": "Records Shopify store sales, product costs, app and payment fees", "amazon-fba": "Records Amazon sales, FBA and referral fees, inbound shipping and product costs",
    "airbnb-host": "Records short-term rental bookings, platform fees, cleaning and supplies per property", "reseller-flipper": "Records each flipped item's buy price, sale price, fees and shipping",
    "craft-fair-vendor": "Records booth fees, sales per market day, materials and travel", "youtube-channel": "Records AdSense, sponsorship and affiliate income against gear and editing costs",
    "print-on-demand": "Records print-on-demand orders, base costs, platform fees and ad spend", "digital-products": "Records digital product sales, platform fees, software and ad spend",
    "cleaning-business": "Records cleaning jobs, supplies, mileage and helper pay", "lawn-snow-business": "Records lawn and snow contracts, fuel, equipment and seasonal income",
    "pet-sitting": "Records pet sitting and walking visits, rates, travel and insurance", "baker-home-food": "Records home bakery orders, ingredient cost per item and packaging",
    "wedding-vendor": "Records wedding bookings, deposits, balances due and event costs", "bookkeeper-va": "Records bookkeeping clients, monthly retainers, hours and software costs",
    "mileage-log": "Records business trips with odometer readings, purpose and the deduction at an editable per-km or per-mile rate", "long-term-rental": "Records rent, repairs, taxes and mortgage interest per rental unit",
    "vending-machines": "Records restock costs, cash collected and commission per machine location", "event-dj": "Records event bookings, deposits, gear and travel costs",
    "handyman": "Records handyman jobs, materials, labour hours and travel", "tiktok-shop-affiliate": "Records affiliate commissions by program and the content costs behind them",
    "1099-expense-tracker": "Records 1099 contractor expenses by Schedule C category with receipts", "invoice-tracker": "Records invoices issued, due dates, payments received and days outstanding",
    "inventory-tracker": "Records stock on hand, reorder points, unit costs and inventory value", "pricing-calculator": "Calculates a handmade product price from materials, labour, fees and target margin",
    "food-truck": "Records food truck sales by location, food cost percentage, fuel and permits",
    "church-treasurer": "Records offerings, designated funds and expenses for a church or small nonprofit", "podcast-income": "Records sponsorship, listener support and ad income against hosting and production costs",
    "coaching-business": "Records coaching packages, sessions delivered and program costs", "farm-stand": "Records market and farm-stand sales by crop against seed, supplies and booth fees",
    "bed-and-breakfast": "Records room nights, occupancy, food costs and booking fees", "saas-side-project": "Records subscription revenue, hosting, tools and app-store fees",
    "photo-booth-rental": "Records rental bookings, equipment utilization and maintenance costs", "musician-merch": "Records merch inventory, tour sales by city and per-show costs",
}


fz = fam("biz", 7)
for key, label, kind, regional in BIZ:
    regions = ("CA", "US") if regional else ("ALL",)
    for region in regions:
        fz.add(f"{key}{reg_slug(region)}", f"{label}{reg_sfx(region)}", "side-income", "business_side",
               dict(kind=kind, variant=key), region, "Side-business owners",
               (BIZ_SUMMARY[key] + "." if key in ("pricing-calculator", "mileage-log", "invoice-tracker", "inventory-tracker", "1099-expense-tracker")
                else BIZ_SUMMARY[key] + " and reports monthly profit"
                + (" with GST/HST and CPP set-asides." if region == "CA" else " with quarterly estimated tax." if region == "US" else " and a tax set-aside.")),
               19, f"{label.replace(' Tracker', '')} Spreadsheet", ["Profit Tracker", "Expenses", "Tax Set Aside"],
               [label.lower().replace(" tracker", "")[:20], "small business", "side hustle"])

# ==========================================================================
# M. Planners
# ==========================================================================
PLANS = [
    ("quarterly-money-review", "Quarterly Money Review", "quarterly", "A quarterly checklist for balances, goals, insurance and investments with notes and next actions."),
    ("monthly-money-reset", "Monthly Money Reset", "monthly", "A month-end routine for reconciling accounts, closing the budget and setting next month's plan."),
    ("five-year-financial-plan", "5-Year Financial Plan", "multi_year", "Maps income, savings, debt and major purchases year by year for five years."),
    ("ten-year-wealth-plan", "10-Year Wealth Plan", "multi_year", "Projects net worth milestones over ten years from savings rate and returns."),
    ("new-year-money-plan", "New Year Money Plan", "annual", "Sets yearly goals, a savings target and a 12-month calendar of money tasks."),
    ("insurance-policy-review", "Insurance Policy Organizer", "reference", "Lists every policy with coverage, premium, renewal date and a yearly review checklist."),
    ("estate-planning-organizer", "Estate Planning Organizer", "reference", "Records will, power of attorney, beneficiaries and asset locations for executors."),
    ("beneficiary-tracker", "Beneficiary Designation Tracker", "reference", "Lists beneficiaries on each account and policy with the date last reviewed."),
    ("password-free-account-directory", "Account Directory (No Passwords)", "reference", "Lists institutions, account types and contacts without storing any passwords."),
    ("paycheck-calendar", "Paycheck & Bill Calendar", "annual", "Plots every payday and bill due date for the year on one calendar."),
    ("kids-money-milestones", "Kids Money Milestones Plan", "multi_year", "Plans money lessons, accounts and savings milestones from age 5 to 18."),
    ("college-funding-roadmap", "College Funding Roadmap", "multi_year", "Combines savings, grants, scholarships and loans into a year-by-year college funding plan."),
    ("retirement-readiness-checklist", "Retirement Readiness Checklist", "multi_year", "A five-year countdown of decisions to make before retiring."),
    ("debt-free-roadmap", "Debt-Free Roadmap", "multi_year", "Lays out debt payoff, emergency fund and investing steps in order with target dates."),
    ("financial-vision-board", "Financial Vision Board Planner", "annual", "Pairs written goals with target numbers and a monthly progress check."),
    ("annual-fee-renewal-calendar", "Annual Fees & Renewals Calendar", "annual", "Lists yearly fees and renewals by month so sinking funds can be sized."),
    ("marriage-money-planner", "Marriage Money Conversation Planner", "reference", "Structured worksheets for couples to align on goals, debts, spending and accounts."),
    ("year-end-tax-checklist-canada", "Year-End Tax Checklist (Canada)", "annual", "A November-to-April checklist for RRSP deadlines, slips, credits and instalments."),
    ("year-end-tax-checklist-us", "Year-End Tax Checklist (US)", "annual", "A November-to-April checklist for 401(k), IRA and HSA deadlines, forms and estimated payments."),
    ("open-enrollment-planner", "Open Enrollment Benefits Planner", "annual", "Compares health plans, FSA/HSA elections and insurance options during open enrollment."),
    ("financial-independence-roadmap", "Financial Independence Roadmap", "multi_year", "Milestones from first 10k invested through Coast FI to full FI with dates."),
    ("aging-parent-financial-plan", "Aging Parent Financial Plan", "reference", "Organizes a parent's income, accounts, care costs and documents in one file."),
]
fpl = fam("planner", 6)
for key, label, hz, summary in PLANS:
    region = "CA" if key.endswith("-canada") else "US" if key.endswith("-us") or key == "open-enrollment-planner" else "ALL"
    fpl.add(key, label, REG_COL.get(region, "foundations" if hz in ("monthly", "annual", "quarterly") else "households"),
            "planner", dict(horizon=hz, variant=key), region, "Households organizing their finances", summary, 13,
            f"{label.split(' (')[0]} Spreadsheet", ["Financial Planner", "Checklist", "Goal Tracker"],
            [label.lower().split(" (")[0][:20], "financial planner", "money checklist"])

# ==========================================================================
# N. Trackers
# ==========================================================================
TRK = [
    ("dining-out-tracker", "Dining Out & Takeout Tracker", ["Date", "Restaurant", "Type", "Amount", "People"], ["Takeout", "Delivery", "Dine-In", "Coffee"]),
    ("gas-fuel-tracker", "Fuel & Gas Tracker", ["Date", "Station", "Litres/Gallons", "Price", "Odometer"], ["Car 1", "Car 2"]),
    ("vehicle-cost-tracker", "Vehicle Cost of Ownership Tracker", ["Date", "Vehicle", "Type", "Amount", "Odometer"], ["Fuel", "Maintenance", "Insurance", "Registration", "Repairs"]),
    ("kids-expenses-tracker", "Kids Expenses Tracker", ["Date", "Child", "Category", "Amount", "Reimbursable"], ["Activities", "School", "Clothing", "Medical", "Childcare"]),
    ("child-support-expense-log", "Shared Parenting Expense Log", ["Date", "Child", "Expense", "Amount", "Paid By", "Share %"], ["Section 7 / Extraordinary", "Medical", "School", "Activities"]),
    ("pet-expense-tracker", "Pet Expense Tracker", ["Date", "Pet", "Category", "Amount", "Vendor"], ["Food", "Vet", "Grooming", "Insurance", "Supplies"]),
    ("charitable-giving-tracker", "Charitable Giving Tracker", ["Date", "Charity", "Amount", "Receipt", "Method"], ["Church", "Local", "International", "Crowdfunding"]),
    ("cash-spending-tracker", "Cash Spending Tracker", ["Date", "Envelope", "Amount", "Note"], ["Groceries", "Gas", "Fun", "Misc"]),
    ("home-maintenance-log", "Home Maintenance Log & Cost Tracker", ["Date", "System", "Task", "Cost", "Contractor", "Next Due"], ["HVAC", "Roof", "Plumbing", "Electrical", "Exterior"]),
    ("reimbursement-tracker", "Work Reimbursement Tracker", ["Date", "Expense", "Amount", "Submitted", "Reimbursed", "Days Outstanding"], ["Travel", "Meals", "Supplies", "Mileage"]),
    ("loan-to-family-tracker", "Money Lent Tracker", ["Date", "Person", "Amount Lent", "Repaid", "Balance"], ["Family", "Friends"]),
    ("gift-tracker", "Gift Giving Tracker", ["Recipient", "Occasion", "Gift", "Budget", "Spent", "Date"], ["Birthdays", "Holidays", "Weddings", "Showers"]),
    ("warranty-tracker", "Warranty & Big Purchase Tracker", ["Item", "Purchase Date", "Price", "Warranty Ends", "Receipt Link"], ["Electronics", "Appliances", "Furniture", "Tools"]),
    ("price-book", "Grocery Price Book", ["Item", "Store", "Unit Price", "Date", "Sale Price"], ["Produce", "Meat", "Pantry", "Household"]),
    ("meal-plan-cost", "Meal Plan & Food Cost Tracker", ["Week", "Meal", "Ingredients Cost", "Servings", "Cost per Serving"], ["Breakfast", "Lunch", "Dinner", "Snacks"]),
    ("credit-score-tracker", "Credit Score & Report Tracker", ["Date", "Bureau", "Score", "Utilization", "Notes"], ["Equifax", "TransUnion", "Experian"]),
    ("credit-utilization-tracker", "Credit Card Utilization Tracker", ["Card", "Limit", "Statement Balance", "Utilization", "Statement Date"], ["Cards"]),
    ("daily-spending-log", "Daily Spending Log", ["Date", "Item", "Amount", "Need/Want"], ["Need", "Want"]),
    ("impulse-purchase-tracker", "Impulse Purchase Wishlist & 30-Day Rule", ["Item", "Price", "Date Added", "Still Want After 30 Days", "Bought"], ["Clothing", "Tech", "Home", "Hobby"]),
    ("bank-account-reconciliation", "Bank Account Reconciliation", ["Date", "Description", "Debit", "Credit", "Cleared", "Running Balance"], ["Chequing/Checking", "Savings"]),
    ("check-register", "Check Register & Account Ledger", ["Date", "Check #", "Payee", "Debit", "Credit", "Balance"], ["Checking"]),
    ("allowance-ledger", "Family Allowance Ledger", ["Date", "Child", "Earned", "Spent", "Saved", "Given"], ["Chores", "Gifts", "Allowance"]),
    ("tip-income-log", "Tip Income Log", ["Shift", "Cash Tips", "Card Tips", "Tip Out", "Net Tips"], ["Cash", "Card"]),
    ("overtime-tracker", "Overtime Hours Tracker", ["Date", "Regular Hours", "OT Hours", "Rate", "OT Pay"], ["Regular", "Overtime", "Double Time"]),
    ("receipt-log", "Digital Receipt Log", ["Date", "Vendor", "Amount", "Category", "Receipt Link"], C[:8]),
    ("property-tax-tracker", "Property Tax & Assessment Tracker", ["Year", "Assessment", "Rate", "Tax", "Instalments Paid"], ["Instalment 1", "Instalment 2"]),
    ("insurance-claims-tracker", "Insurance Claims Tracker", ["Claim #", "Type", "Date", "Amount Claimed", "Paid", "Status"], ["Health", "Dental", "Auto", "Home"]),
    ("travel-rewards-tracker", "Travel Points & Miles Tracker", ["Program", "Balance", "Expiry", "Value per Point", "Redemptions"], ["Airline", "Hotel", "Card"]),
    ("medical-expense-tracker-canada", "Medical Expense Tax Credit Tracker (Canada)", ["Date", "Family Member", "Provider", "Amount", "Insurance Paid", "Eligible"], ["Dental", "Vision", "Prescriptions", "Therapy", "Travel for Care"]),
    ("dependent-care-tracker-us", "Child & Dependent Care Expense Tracker (US)", ["Date", "Provider", "Child", "Amount", "Provider EIN", "FSA Claimed"], ["Daycare", "After School", "Summer Camp"]),
]
ft = fam("tracker", 6)
for key, label, cols, cats in TRK:
    region = "CA" if key.endswith("-canada") else "US" if key.endswith("-us") else "ALL"
    ft.add(key, label, REG_COL.get(region, "foundations"), "tracker", dict(columns=cols, categories=cats, variant=key), region,
           "Households tracking a specific cost",
           f"Records {join_and([c.lower() for c in cols[:4]])} for each entry, with totals by category and month.", 9,
           f"{label.split(' (')[0]} Spreadsheet", ["Tracker", "Monthly Summary", "Charts"],
           [label.lower().split(" (")[0][:20], "tracker", "expense tracker"])

# ==========================================================================
# O. Net worth variants
# ==========================================================================
NW = [
    ("young-adult-net-worth", "Young Adult Net Worth Tracker", ["Cash", "TFSA/Roth", "Workplace Plan", "Car"], ["Student Loans", "Credit Cards", "Car Loan"],
     "Tracks net worth from negative to positive with student loans and first retirement accounts."),
    ("couples-net-worth", "Couples Net Worth Tracker", ["Joint Accounts", "Partner A Accounts", "Partner B Accounts", "Home"], ["Mortgage", "Partner A Debts", "Partner B Debts"],
     "Splits net worth into joint, partner A and partner B ownership with a combined total."),
    ("retiree-net-worth", "Retiree Net Worth & Income Tracker", ["Cash Bucket", "RRIF/IRA", "TFSA/Roth", "Home", "Annuities"], ["Mortgage", "Line of Credit"],
     "Tracks retiree assets by income bucket with remaining-years-of-spending coverage."),
    ("business-owner-net-worth", "Business Owner Net Worth Tracker", ["Personal Investments", "Business Equity", "Retained Earnings", "Home"], ["Personal Debts", "Business Loans Guaranteed"],
     "Separates personal and business assets and shows net worth with and without business equity."),
    ("farm-net-worth", "Farm & Ranch Net Worth Statement", ["Land", "Equipment", "Livestock", "Inventory", "Quota"], ["Farm Mortgage", "Operating Loan", "Equipment Loans"],
     "Prepares a farm balance sheet by asset class for lenders and year-over-year comparison."),
    ("landlord-net-worth", "Landlord Net Worth & Equity Tracker", ["Property Values", "Reserves", "Investments"], ["Mortgages", "HELOCs"],
     "Tracks equity per rental property and total net worth across a portfolio."),
    ("debt-to-wealth-tracker", "Debt-to-Wealth Milestone Tracker", ["Cash", "Investments", "Retirement"], ["All Debts"],
     "Charts the crossover from net debt to positive net worth with milestone dates."),
    ("fi-net-worth-tracker", "FI Net Worth & Progress Tracker", ["Taxable", "Tax-Deferred", "Tax-Free", "Cash"], ["Mortgage", "Other"],
     "Tracks net worth by tax treatment and shows percent progress to a FIRE number."),
]
fn = fam("net_worth", 6)
for key, label, assets, liabs, summary in NW:
    fn.add(key, label, "wealth-investing" if "retiree" not in key else "retirement", "net_worth",
           dict(asset_classes=assets, liability_classes=liabs, variant=key), "ALL", "Households measuring net worth", summary, 14,
           f"{label} Spreadsheet", ["Assets Liabilities", "Monthly Snapshot", "Chart"],
           [label.lower()[:20], "net worth tracker", "net worth"])

# ==========================================================================
# P. Bundles
# ==========================================================================
BUNDLES = [
    ("canadian-household-bundle", "Canadian Household Finance Bundle", "CA",
     ["canadian-household-budget", "net-worth-tracker-canada", "tfsa-contribution-room-tracker", "rrsp-contribution-deduction-tracker",
      "fhsa-home-savings-tracker", "resp-cesg-planner", "canada-tax-receipts-organizer"]),
    ("us-household-bundle", "US Household Finance Bundle", "US",
     ["monthly-budget-spreadsheet", "net-worth-tracker-us", "us-retirement-contribution-limits-tracker", "hsa-receipts-tracker",
      "529-college-savings-planner", "us-tax-deduction-organizer"]),
    ("debt-freedom-bundle", "Debt Freedom Bundle", "ALL",
     ["debt-snowball-avalanche-planner", "credit-card-payoff-calculator", "debt-consolidation-calculator", "zero-based-budget", "debt-free-countdown"]),
    ("savings-bundle", "Sinking Funds & Savings Bundle", "ALL",
     ["sinking-funds-tracker", "savings-goals-tracker", "emergency-fund-tracker", "savings-challenge-bundle"]),
    ("fire-bundle", "FIRE Toolkit Bundle", "ALL",
     ["fire-calculator", "coast-fire-calculator", "savings-rate-calculator", "net-worth-tracker", "safe-withdrawal-rate-calculator"]),
    ("fire-bundle-canada", "FIRE Toolkit Bundle (Canada)", "CA",
     ["fire-calculator-canada", "tfsa-growth-calculator", "rrsp-vs-tfsa-calculator", "net-worth-tracker-canada", "cpp-timing-calculator"]),
    ("fire-bundle-us", "FIRE Toolkit Bundle (US)", "US",
     ["fire-calculator-us", "roth-conversion-planner", "net-worth-tracker-us", "hsa-retirement-calculator", "social-security-breakeven"]),
    ("retirement-bundle-canada", "Retirement Planning Bundle (Canada)", "CA",
     ["retirement-savings-projection-canada", "cpp-oas-retirement-income-planner", "rrif-withdrawal-calculator", "oas-clawback-calculator", "retirement-budget"]),
    ("retirement-bundle-us", "Retirement Planning Bundle (US)", "US",
     ["retirement-savings-projection-us", "social-security-retirement-income-planner", "rmd-calculator", "medicare-irmaa-budget", "retirement-budget"]),
    ("homebuyer-bundle-canada", "First Home Buyer Bundle (Canada)", "CA",
     ["fhsa-home-savings-tracker", "mortgage-affordability-calculator-canada", "rent-vs-buy-calculator-canada", "closing-costs-ontario", "moving-budget-planner"]),
    ("homebuyer-bundle-us", "First Home Buyer Bundle (US)", "US",
     ["house-down-payment-savings-planner", "home-affordability-calculator-us", "rent-vs-buy-calculator-us", "home-closing-costs-budget", "moving-budget-planner"]),
    ("wedding-bundle", "Wedding Planning Bundle", "ALL",
     ["wedding-budget-planner", "wedding-fund", "honeymoon-budget", "couples-budget", "engagement-ring-budget"]),
    ("new-baby-bundle", "New Baby Bundle", "ALL",
     ["baby-budget-planner", "nursery-budget", "newborn-first-year-budget", "family-budget", "kids-savings-allowance-tracker"]),
    ("etsy-seller-bundle", "Etsy Seller Business Bundle", "ALL",
     ["etsy-seller-profit-tracker", "pricing-calculator", "inventory-tracker", "small-business-bookkeeping", "mileage-log"]),
    ("freelancer-bundle-us", "Freelancer Business Bundle (US)", "US",
     ["freelancer-tax-set-aside-us", "irregular-income-budget", "invoice-tracker", "freelancer-income-and-tax-tracker-us", "self-employed-emergency-fund"]),
    ("freelancer-bundle-canada", "Freelancer Business Bundle (Canada)", "CA",
     ["self-employed-tax-set-aside-canada", "irregular-income-budget", "invoice-tracker", "freelancer-income-and-tax-tracker-canada", "self-employed-emergency-fund"]),
    ("landlord-bundle", "Landlord Bundle", "ALL",
     ["rental-property-tracker", "landlord-net-worth", "home-maintenance-log", "real-estate-portfolio"]),
    ("investor-bundle", "Investor Dashboard Bundle", "ALL",
     ["investment-portfolio-tracker", "dividend-tracker", "portfolio-rebalancing-calculator", "net-worth-tracker", "asset-location-planner"]),
    ("dividend-investor-bundle-canada", "Dividend Investor Bundle (Canada)", "CA",
     ["canadian-dividend-tracker", "acb-tracker-canada", "tfsa-portfolio-tracker", "dividend-calendar"]),
    ("college-student-bundle", "College Student Bundle", "ALL",
     ["college-student-budget", "student-loan-payoff-planner", "college-move-in-fund", "dorm-move-in-budget"]),
    ("couples-bundle", "Couples Money Bundle", "ALL",
     ["couples-budget", "couples-net-worth", "couples-debt-payoff", "money-date-weekly-check-in", "marriage-money-planner"]),
    ("holiday-bundle", "Holiday Season Bundle", "ALL",
     ["christmas-holiday-budget", "gift-tracker", "christmas-fund", "holiday-hosting-budget", "black-friday-budget"]),
    ("travel-bundle", "Travel Planning Bundle", "ALL",
     ["vacation-budget-planner", "vacation-fund", "travel-rewards-tracker", "credit-card-rewards-tracker"]),
    ("side-hustle-bundle", "Side Hustle Starter Bundle", "ALL",
     ["side-hustle-income-tracker", "irregular-income-budget", "small-business-bookkeeping", "mileage-log", "starting-a-business-budget"]),
    ("gig-driver-bundle", "Gig Driver Bundle", "ALL",
     ["gig-driver-mileage-expense-tracker", "delivery-courier-budget-us", "vehicle-cost-tracker", "gas-fuel-tracker"]),
    ("teacher-bundle", "Teacher Money Bundle", "ALL",
     ["teacher-budget-us", "teacher-budget-canada", "teacher-sinking-funds", "teacher-pay-log"]),
    ("nurse-bundle", "Nurse Money Bundle", "ALL",
     ["nurse-budget-us", "nurse-budget-canada", "nurse-pay-log", "nurse-sinking-funds"]),
    ("trucker-bundle", "Owner-Operator Trucker Bundle", "ALL",
     ["trucker-budget-us", "trucker-income-and-tax-tracker-us", "trucker-income-and-tax-tracker-canada", "trucker-sinking-funds"]),
    ("realtor-bundle", "Realtor Business Bundle", "ALL",
     ["realtor-commission-income-planner", "realtor-budget-us", "realtor-income-and-tax-tracker-canada", "mileage-log"]),
    ("retiree-bundle", "Retiree Money Bundle", "ALL",
     ["retirement-budget", "retiree-net-worth", "retiree-cash-bucket", "bucket-strategy-planner", "estate-planning-organizer"]),
    ("estate-organizer-bundle", "Family Records & Estate Bundle", "ALL",
     ["family-financial-binder", "estate-planning-organizer", "beneficiary-tracker", "insurance-policy-review", "password-free-account-directory"]),
    ("family-bundle", "Family Finance Bundle", "ALL",
     ["family-budget", "kids-expenses-tracker", "kids-activities-fund", "back-to-school-budget", "kids-savings-allowance-tracker"]),
    ("paycheck-budget-bundle", "Paycheck Budget Bundle", "ALL",
     ["biweekly-paycheck-budget", "semi-monthly-paycheck-budget", "weekly-paycheck-budget", "bill-calendar-tracker"]),
    ("cash-stuffing-bundle", "Cash Stuffing Bundle", "ALL",
     ["cash-envelope-budget", "sinking-funds-tracker", "100-envelope-challenge", "cash-spending-tracker"]),
    ("home-owner-bundle", "Homeowner Bundle", "ALL",
     ["mortgage-amortization-calculator", "home-maintenance-fund", "home-maintenance-log", "home-renovation-budget", "property-tax-tracker"]),
    ("tax-season-bundle-canada", "Tax Season Bundle (Canada)", "CA",
     ["canada-tax-receipts-organizer", "medical-expense-tracker-canada", "year-end-tax-checklist-canada", "rrsp-contribution-deduction-tracker"]),
    ("tax-season-bundle-us", "Tax Season Bundle (US)", "US",
     ["us-tax-deduction-organizer", "dependent-care-tracker-us", "year-end-tax-checklist-us", "hsa-receipts-tracker"]),
    ("military-family-bundle", "Military Family Bundle", "US",
     ["military-family-budget-us", "service-member-budget-us", "military-pcs-budget", "service-member-sinking-funds"]),
]
fbn = fam("bundle", 9)
for key, label, region, members in BUNDLES:
    fbn.add(key, label, "bundles", "planner", dict(horizon="annual", bundle_of=members), region,
            "Buyers wanting a linked set",
            f"{len(members)} linked templates sharing one setup tab: {', '.join(m.replace('-', ' ') for m in members[:3])} and more.",
            min(59, 12 + 7 * len(members)), f"{label.split(' (')[0]} Spreadsheet" + (" Canada" if region == "CA" else ""),
            [f"{len(members)} Templates", "Linked Setup", "Dashboard"], [label.lower().replace(" bundle", " bundle")[:20], "budget bundle", "finance bundle"])

# ==========================================================================
# Q. Self-employed tax calculators by province / largest states
# ==========================================================================
fse = fam("se_tax_region", 5)
for pv in PROVINCES:
    fse.add(f"self-employed-tax-calculator-{slugify(pv)}", f"{pv} Self-Employed Tax Calculator", "canada", "calculator",
            dict(calc_type="paycheck", jurisdiction=f"CA-{pv}", variant="self_employed"), "CA", f"Sole proprietors in {pv}",
            f"Estimates federal and {pv} income tax plus both halves of {'QPP' if pv == 'Quebec' else 'CPP'} on net business income and sizes quarterly instalments.", 12,
            f"{pv} Self Employed Tax Calculator", ["Sole Proprietor", "CPP", "Tax Instalments"],
            ["self employed canada", f"{pv.lower()} tax"[:20], "tax calculator"])
for st in STATES[:25]:
    fse.add(f"self-employed-tax-calculator-{slugify(st)}", f"{st} Self-Employment Tax Calculator", "usa", "calculator",
            dict(calc_type="paycheck", jurisdiction=f"US-{st}", variant="self_employed"), "US", f"1099 earners in {st}",
            f"Estimates federal income tax, self-employment tax and {st} tax on 1099 income and sizes quarterly payments.", 12,
            f"{st} 1099 Tax Calculator", ["Self Employment Tax", "Quarterly Estimates", "Freelancer"],
            ["1099 tax", f"{st.lower()} tax"[:20], "self employed"])

# ==========================================================================
# R. Income-band budgets (common search: "budget on a 50k salary")
# ==========================================================================
fib = fam("income_band", 6)
BANDS = [(35, "Lean"), (50, "Starter"), (65, "Median"), (80, "Comfortable"), (100, "Six-Figure"), (150, "High-Income")]
for k, tag in BANDS:
    for region in ("CA", "US"):
        cur = "CAD" if region == "CA" else "USD"
        fib.add(f"budget-for-{k}k-salary{reg_slug(region)}", f"Budget for {'an' if k == 80 else 'a'} {k}K Salary{reg_sfx(region)}",
                REG_COL[region], "budget",
                dict(period="monthly", method="50_30_20" if k < 100 else "pay_yourself_first", categories=C + acct_cats(region)[:2],
                     income_band=k * 1000, preset_net_pay=True), region, f"Earners near {k},000 {cur} a year",
                f"Starts from estimated take-home pay on {'an' if k == 80 else 'a'} {k},000 {cur} salary and pre-fills a typical allocation you then adjust.", 13,
                f"Budget for {k}K Salary Spreadsheet", ["Monthly Budget", "Take Home Pay", "Savings Plan"],
                [f"{k}k salary budget", "salary budget", "monthly budget"])

# ==========================================================================
# S. Language editions: French (Quebec / francophone Canada), Spanish (US)
# ==========================================================================
FR = [
    ("budget-mensuel-quebec", "Budget mensuel (Québec)", "budget", dict(period="monthly", method="planned_vs_actual", categories=C + ["CELI", "REER"], language="fr"),
     "Budget mensuel en dollars canadiens avec lignes pour CELI, REER, CELIAPP et REEE.", ["budget mensuel", "budget quebec", "finances"]),
    ("budget-par-paie-quebec", "Budget par paie aux deux semaines (Québec)", "budget", dict(period="biweekly", method="paycheck", categories=C, language="fr"),
     "Répartit chaque facture sur la paie qui la précède, pour les 26 paies de l'année.", ["budget par paie", "budget quebec", "paie"]),
    ("suivi-depenses-quebec", "Suivi des dépenses (Québec)", "tracker", dict(columns=["Date", "Marchand", "Catégorie", "Montant"], categories=C, language="fr"),
     "Consigne chaque dépense et totalise par catégorie et par mois.", ["suivi depenses", "depenses", "budget quebec"]),
    ("remboursement-dettes-quebec", "Plan de remboursement des dettes (Québec)", "debt", dict(method="snowball_vs_avalanche", language="fr"),
     "Compare les méthodes boule de neige et avalanche et affiche la date sans dettes.", ["dettes", "boule de neige", "remboursement"]),
    ("valeur-nette-quebec", "Suivi de la valeur nette (Québec)", "net_worth",
     dict(asset_classes=["Comptes", "CELI", "REER", "CELIAPP", "REEE", "Maison"], liability_classes=["Hypothèque", "Marge de crédit", "Cartes"], language="fr"),
     "Suit l'actif, le passif et la valeur nette avec lignes CELI, REER, CELIAPP et REEE.", ["valeur nette", "celi reer", "patrimoine"]),
    ("fonds-prevoyance-quebec", "Fonds d'amortissement et épargne (Québec)", "savings_goal", dict(goals=["Fonds d'urgence", "Vacances", "Auto", "Noël"], challenge_type="none", language="fr"),
     "Suit plusieurs objectifs d'épargne avec dépôt mensuel requis et barre de progression.", ["epargne", "fonds urgence", "objectifs"]),
    ("droits-celi-quebec", "Calculateur de droits CELI", "calculator", dict(calc_type="tax_room", account="TFSA", language="fr"),
     "Calcule les droits de cotisation CELI disponibles et signale les cotisations excédentaires.", ["celi", "droits celi", "cotisation"]),
    ("paie-nette-quebec", "Calculateur de paie nette (Québec)", "calculator", dict(calc_type="paycheck", jurisdiction="CA-Quebec", language="fr"),
     "Estime la paie nette au Québec : impôt fédéral et provincial, RRQ, RQAP et AE.", ["paie nette", "impot quebec", "salaire"]),
    ("budget-mariage-quebec", "Budget de mariage (Québec)", "event_budget", dict(event="wedding", line_items=["Salle", "Traiteur", "Photographe", "Tenues", "Fleurs"], language="fr"),
     "Suit les coûts du mariage par fournisseur avec dépôts, échéances et coût par invité.", ["budget mariage", "mariage", "planificateur"]),
    ("travailleur-autonome-quebec", "Suivi travailleur autonome TPS/TVQ", "business_side", dict(kind="freelancer_tax", language="fr"),
     "Suit revenus, dépenses, TPS et TVQ perçues et une réserve pour l'impôt et le RRQ.", ["travailleur autonome", "tps tvq", "revenus"]),
    ("budget-famille-quebec", "Budget familial (Québec)", "budget", dict(period="monthly", method="zero_based", categories=C + ["Garderie", "REEE"], language="fr"),
     "Budget familial base zéro avec garderie, Allocation famille et cotisations REEE.", ["budget familial", "famille", "budget quebec"]),
    ("reee-quebec", "Planificateur REEE et SCEE/IQEE", "savings_goal", dict(goals=["REEE par enfant"], challenge_type="none", account_rules="RESP", language="fr"),
     "Planifie les cotisations REEE pour obtenir la SCEE et l'IQEE complètes.", ["reee", "scee", "epargne etudes"]),
]
ffr = fam("lang_fr", 6)
for slug, name, arch, params, summary, kw in FR:
    ffr.add(slug, name, "canada", arch, params, "CA", "Francophone households in Quebec and Canada", summary, 15,
            name.split(" (")[0] + " Google Sheets Excel", ["Français", "Québec", "Canada"], kw + ["francais", "quebec"])
ES = [
    ("presupuesto-mensual", "Presupuesto mensual (Español)", "budget", dict(period="monthly", method="planned_vs_actual", categories=C, language="es"),
     "Presupuesto mensual con gasto planeado y real por categoría y un panel de resumen.", ["presupuesto", "presupuesto mensual", "finanzas"]),
    ("presupuesto-quincenal", "Presupuesto por quincena (Español)", "budget", dict(period="semi_monthly", method="paycheck", categories=C, language="es"),
     "Asigna cada factura al pago quincenal que llega antes de su vencimiento.", ["presupuesto quincena", "quincena", "presupuesto"]),
    ("control-de-gastos", "Control de gastos (Español)", "tracker", dict(columns=["Fecha", "Comercio", "Categoría", "Monto"], categories=C, language="es"),
     "Registra cada gasto y lo suma por categoría y por mes.", ["control de gastos", "gastos", "finanzas personales"]),
    ("pago-de-deudas", "Plan de pago de deudas (Español)", "debt", dict(method="snowball_vs_avalanche", language="es"),
     "Compara los métodos bola de nieve y avalancha y muestra la fecha libre de deudas.", ["pago de deudas", "bola de nieve", "deudas"]),
    ("fondos-de-ahorro", "Metas y fondos de ahorro (Español)", "savings_goal", dict(goals=["Fondo de emergencia", "Vacaciones", "Auto", "Navidad"], challenge_type="none", language="es"),
     "Sigue varias metas de ahorro con el depósito mensual necesario y barra de progreso.", ["metas de ahorro", "ahorro", "fondo emergencia"]),
    ("patrimonio-neto", "Patrimonio neto (Español)", "net_worth", dict(asset_classes=["Cuentas", "401(k)", "IRA", "Casa"], liability_classes=["Hipoteca", "Tarjetas", "Préstamos"], language="es"),
     "Registra activos, pasivos y patrimonio neto con una gráfica de evolución.", ["patrimonio neto", "activos", "finanzas"]),
    ("envio-de-remesas", "Presupuesto con remesas familiares (Español)", "budget", dict(period="biweekly", method="pay_yourself_first", categories=C + ["Remesas"], language="es"),
     "Presupuesto quincenal que reserva primero el ahorro y el envío de dinero a la familia.", ["remesas", "presupuesto", "familia"]),
    ("presupuesto-quinceanera", "Presupuesto de quinceañera (Español)", "event_budget", dict(event="celebration", line_items=["Salón", "Vestido", "Banquete", "Música", "Fotografía"], language="es"),
     "Sigue los costos de la quinceañera por proveedor con anticipos y fechas de pago.", ["quinceanera", "presupuesto fiesta", "xv anos"]),
]
fes = fam("lang_es", 5)
for slug, name, arch, params, summary, kw in ES:
    fes.add(slug, name, "usa", arch, params, "US", "Spanish-speaking households in the US", summary, 14,
            name.split(" (")[0] + " Google Sheets Excel", ["Español", "Plantilla", "Finanzas"], kw + ["espanol", "plantilla"])

# ==========================================================================
# T. More events, debts, goals, calculators, trackers, side businesses
# ==========================================================================
EVENTS2 = [
    ("mission-trip", "Mission Trip Budget & Fundraising Tracker", "trip", ["Flights", "Lodging", "Project Materials", "Insurance", "Supporter Gifts Received"]),
    ("summer-camp", "Summer Camp Budget", "back_to_school", ["Camp Fees", "Gear", "Transportation", "Spending Money", "Childcare Gaps"]),
    ("kids-hockey-season", "Hockey Season Budget", "celebration", ["Registration", "Equipment", "Ice Time", "Tournaments", "Travel", "Team Fees"]),
    ("travel-sports-season", "Travel Sports Season Budget", "celebration", ["Club Fees", "Tournaments", "Hotels", "Uniforms", "Training"]),
    ("dance-competition-season", "Dance Competition Season Budget", "celebration", ["Tuition", "Costumes", "Competition Fees", "Travel", "Photos"]),
    ("prom", "Prom Budget", "party", ["Attire", "Tickets", "Transportation", "Hair & Makeup", "Photos"]),
    ("baptism-christening", "Baptism & Christening Budget", "celebration", ["Gown/Outfit", "Reception", "Gifts for Godparents", "Photos", "Church Donation"]),
    ("first-communion", "First Communion Budget", "celebration", ["Attire", "Reception", "Cake", "Invitations", "Photos"]),
    ("spring-break", "Spring Break Trip Budget", "trip", ["Travel", "Lodging", "Food", "Activities", "Insurance"]),
    ("music-festival-trip", "Music Festival Trip Budget", "trip", ["Tickets", "Camping/Lodging", "Travel", "Food", "Gear"]),
    ("hunting-fishing-season", "Hunting & Fishing Season Budget", "trip", ["Licences & Tags", "Gear", "Ammunition/Tackle", "Fuel", "Processing", "Lodging"]),
    ("golf-season", "Golf Season Budget", "celebration", ["Membership/Green Fees", "Equipment", "Lessons", "Tournaments", "Travel"]),
    ("surgery-recovery", "Surgery & Recovery Cost Planner", "baby", ["Procedure Costs", "Lost Income", "Medications", "Home Help", "Equipment", "Travel to Care"]),
    ("cottage-season", "Cottage & Cabin Season Budget", "trip", ["Property Costs", "Fuel & Boat", "Groceries", "Repairs", "Insurance"]),
    ("hajj-umrah", "Hajj & Umrah Trip Budget", "trip", ["Package", "Flights", "Visa", "Qurbani", "Spending Money", "Gifts"]),
    ("bachelor-party", "Bachelor Party Budget Splitter", "trip", ["Lodging", "Activities", "Food & Drinks", "Transport", "Groom's Share"]),
    ("garage-sale", "Garage & Yard Sale Planner", "party", ["Signs & Ads", "Supplies", "Pricing List", "Sales Log", "Donation Run"]),
    ("christmas-cookie-baking", "Holiday Baking Budget", "holiday", ["Ingredients", "Packaging", "Gifts List", "Equipment"]),
]
fe2 = fam("event2", 5)
for key, label, ev, items in EVENTS2:
    fe2.add(key + ("-budget" if not key.endswith(("budget", "planner")) else ""), label, "life-events", "event_budget",
            dict(event=ev, line_items=items, variant=key), "ALL", "Households planning this event",
            f"Tracks estimated and actual costs for {join_and([i.lower() for i in items[:4]])} with due dates and a remaining-budget total.", 9,
            f"{label} Spreadsheet", ["Planner", "Expense Tracker", "Checklist"],
            [label.lower().replace(" budget", "").split(" &")[0][:20], "event budget", "budget planner"])

DEBTS2 = [
    ("rent-arrears", "Rent Arrears Catch-Up", "ALL", "single", "past-due rent with a catch-up schedule agreed with the landlord"),
    ("utility-arrears", "Utility Arrears Catch-Up", "ALL", "snowball", "past-due utility bills with arrangement dates and shut-off notices"),
    ("mortgage-arrears", "Mortgage Arrears Catch-Up", "ALL", "single", "missed mortgage payments with a repayment plan and lender contact log"),
    ("tuition-payment-plan", "Tuition Payment Plan", "ALL", "single", "a school tuition instalment plan with due dates and late-fee avoidance"),
    ("dental-medical-financing", "Dental & Medical Financing", "ALL", "custom", "dental or medical financing plans with promotional interest deadlines"),
    ("car-title-loan-exit", "Title Loan Exit", "US", "single", "a car title loan with a payoff plan that stops renewals"),
    ("timeshare-exit", "Timeshare Exit Cost", "ALL", "single", "timeshare loan balances and maintenance fees with an exit cost comparison"),
    ("overdraft-exit", "Overdraft Exit", "ALL", "single", "an overdraft balance with a plan to clear it and the fees saved"),
]
fd2 = fam("debt2", 5)
for key, label, region, method, desc in DEBTS2:
    fd2.add(f"{key}-planner", f"{label} Planner", REG_COL.get(region, "debt-freedom"), "debt",
            dict(method=method, debt_type=key), region, f"Households catching up on {label.lower().replace(' catch-up', '')}",
            f"Plans payoff of {desc}.", 12, f"{label} Spreadsheet", ["Debt Payoff", "Payment Plan", "Tracker"],
            [label.lower()[:20], "debt payoff", "catch up plan"])

GOALS2 = [
    ("cottage-fund", "Cottage & Cabin Fund", ["Down Payment", "Closing", "Furnishing", "Boat/Dock"]),
    ("rv-fund", "RV Savings Fund", ["Purchase", "Insurance", "Storage", "First Trip"]),
    ("boat-fund", "Boat Savings Fund", ["Purchase", "Trailer", "Insurance", "Slip/Storage"]),
    ("pool-fund", "Pool & Backyard Fund", ["Installation", "Fencing", "Landscaping", "Equipment"]),
    ("ivf-fund", "Fertility Treatment Fund", ["Cycle Costs", "Medications", "Travel", "Time Off"]),
    ("mission-trip-fund", "Mission Trip Fund", ["Personal Contribution", "Supporter Gifts", "Gear", "Flights"]),
    ("retirement-travel-fund", "Retirement Travel Fund", ["Big Trip", "Annual Trips", "Visiting Family"]),
    ("car-replacement-fund", "Car Replacement Sinking Fund", ["Next Vehicle", "Taxes & Fees", "Down Payment"]),
    ("hockey-fund", "Kids Sports Sinking Fund", ["Registration", "Equipment", "Tournaments", "Travel"]),
    ("dream-home-fund", "Dream Home Upgrade Fund", ["Down Payment Top-Up", "Closing", "Moving", "Renovations"]),
]
fg2 = fam("goal2", 5)
for key, label, sub in GOALS2:
    fg2.add(key, label, "savings-goals", "savings_goal", dict(goals=sub, challenge_type="none", goal=key), "ALL",
            "Savers with a specific target",
            f"Tracks {join_and(sub).lower()} toward a target date and shows the monthly deposit needed.", 10,
            f"{label} Spreadsheet", ["Savings Tracker", "Sinking Fund", "Progress Bar"],
            [label.lower().replace(" fund", " savings")[:20], "sinking funds", "savings goal"])

CALCS2 = [
    ("return-to-work-childcare", "Return to Work vs Childcare Cost Calculator", "ALL", "paycheck", {"variant": "childcare_vs_work"},
     "Compares a second income after tax, commuting and childcare against staying home.", "households"),
    ("pay-debt-vs-invest", "Pay Off Debt vs Invest Calculator", "ALL", "loan_compare", {"loan": "debt_vs_invest"},
     "Compares putting extra cash toward a loan against investing it at an expected return after tax.", "debt-freedom"),
    ("mortgage-vs-invest", "Pay Off Mortgage Early vs Invest Calculator", "ALL", "amortization", {"loan": "mortgage", "variant": "prepay_vs_invest"},
     "Compares net worth after prepaying the mortgage against investing the same amount.", "wealth-investing"),
    ("commuted-value-vs-pension", "Pension Commuted Value vs Annuity Calculator", "CA", "retirement_drawdown", {"strategy": "commuted_value"},
     "Compares taking a defined-benefit pension as monthly income against a lump-sum commuted value.", "canada"),
    ("rrsp-meltdown", "RRSP Meltdown Planner", "CA", "retirement_drawdown", {"strategy": "rrsp_meltdown"},
     "Tests drawing RRSP funds early in retirement to smooth taxes and reduce OAS clawback later.", "canada"),
    ("annuity-calculator", "Annuity Income Calculator", "ALL", "retirement_drawdown", {"strategy": "annuity"},
     "Compares buying an annuity with part of savings against withdrawing the same amount from investments.", "retirement"),
    ("life-insurance-needs", "Life Insurance Needs Calculator", "ALL", "retirement_drawdown", {"strategy": "insurance_needs"},
     "Estimates coverage needed from income replacement, debts, education goals and existing assets.", "households"),
    ("college-roi", "College & Program ROI Calculator", "ALL", "loan_compare", {"loan": "education_roi"},
     "Compares two schools or programs on total cost, expected earnings and loan payments.", "households"),
    ("second-car-cost", "Second Car Worth It Calculator", "ALL", "loan_compare", {"loan": "second_car"},
     "Compares owning a second vehicle against transit, rideshare and car-share costs.", "households"),
    ("capital-gains-canada", "Capital Gains Tax Estimator (Canada)", "CA", "paycheck", {"variant": "capital_gains"},
     "Estimates tax on a capital gain at your marginal rate using the current inclusion rate as an editable input.", "canada"),
    ("capital-gains-us", "Capital Gains Tax Estimator (US)", "US", "paycheck", {"variant": "capital_gains"},
     "Estimates short- and long-term capital gains tax and NIIT using editable bracket tables.", "usa"),
    ("tfsa-withdrawal-planner", "TFSA Withdrawal & Re-Contribution Planner", "CA", "tax_room", {"account": "TFSA", "variant": "withdrawal"},
     "Plans TFSA withdrawals and shows when that room returns so re-contributions avoid penalties.", "canada"),
    ("lira-lif-calculator", "LIRA & LIF Withdrawal Calculator", "CA", "retirement_drawdown", {"strategy": "lif"},
     "Calculates LIF minimum and maximum withdrawals by age and province.", "canada"),
    ("ira-vs-roth-calculator", "Traditional vs Roth Contribution Calculator", "US", "tax_room", {"account": "IRA", "variant": "trad_vs_roth"},
     "Compares after-tax retirement value of traditional and Roth contributions at current and expected tax rates.", "usa"),
    ("emergency-fund-size", "Emergency Fund Size Calculator", "ALL", "savings_rate", {"variant": "ef_size"},
     "Sizes an emergency fund from essentials, income stability and household dependants.", "savings-goals"),
]
fc2 = fam("calc2", 5)
for slug, name, region, ct, extra, summary, col in CALCS2:
    params = dict(calc_type=ct)
    params.update(extra)
    fc2.add(slug, name, col, "calculator", params, region,
            "Canadian households" if region == "CA" else "US households" if region == "US" else "Households comparing options",
            summary, 13, f"{name.split(' (')[0]} Spreadsheet", ["Calculator", "Scenario Comparison", "Charts"],
            [name.lower().split(" (")[0][:20], "finance calculator"])

BIZ2 = [
    ("church-treasurer", "Church & Small Nonprofit Treasurer Ledger", "nonprofit"), ("podcast-income", "Podcast Income & Expense Tracker", "creator"),
    ("coaching-business", "Coaching Business Tracker", "service"), ("farm-stand", "Farm Stand & Market Garden Tracker", "craft_fair"),
    ("bed-and-breakfast", "Bed & Breakfast Income Tracker", "airbnb"), ("saas-side-project", "App & Software Side Project Tracker", "creator"),
    ("photo-booth-rental", "Equipment Rental Business Tracker", "service"), ("musician-merch", "Band Merch & Tour Tracker", "reseller"),
]
fz2 = fam("biz2", 4)
for key, label, kind in BIZ2:
    fz2.add(key, label, "side-income", "business_side", dict(kind=kind, variant=key), "ALL", "Side-business owners",
            BIZ_SUMMARY[key] + " and reports monthly profit and a tax set-aside.", 17,
            f"{label.replace(' Tracker', '')} Spreadsheet", ["Profit Tracker", "Expenses", "Monthly Report"],
            [label.lower().split(" &")[0][:20], "small business", "income tracker"])

TRK2 = [
    ("subscription-audit-family", "Family Subscription Audit", ["Service", "Member", "Cost", "Cycle", "Used Last 30 Days", "Decision"], ["Streaming", "Apps", "Games", "Learning"]),
    ("coffee-spending-tracker", "Coffee & Small Purchases Tracker", ["Date", "Place", "Item", "Amount"], ["Coffee", "Snacks", "Convenience"]),
    ("clothing-budget-tracker", "Clothing Budget Tracker", ["Date", "Person", "Item", "Store", "Amount"], ["Adults", "Kids", "Shoes", "Workwear"]),
    ("beauty-personal-care", "Beauty & Personal Care Spend Tracker", ["Date", "Service/Product", "Amount", "Frequency"], ["Hair", "Skin", "Nails", "Cosmetics"]),
    ("energy-usage-tracker", "Home Energy Usage & Savings Tracker", ["Month", "kWh", "Gas Units", "Cost", "Upgrade"], ["Electricity", "Natural Gas", "Oil/Propane"]),
    ("tithe-income-tracker", "Tithe Calculator & Giving Log", ["Pay Date", "Gross", "Tithe %", "Tithe Due", "Given"], ["Tithe", "Offerings", "Missions"]),
    ("grocery-receipt-split", "Shared Grocery Receipt Splitter", ["Date", "Item", "Amount", "Person A", "Person B", "Shared"], ["Shared", "Personal"]),
    ("vehicle-mileage-personal", "Personal Vehicle Mileage & Fuel Economy Log", ["Date", "Odometer", "Fuel", "Cost", "Economy"], ["Commute", "Errands", "Trips"]),
    ("sinking-fund-transaction-log", "Sinking Fund Ledger", ["Date", "Fund", "Deposit", "Withdrawal", "Balance"], ["Funds"]),
    ("kids-college-cost-log", "College Expense Log", ["Date", "Student", "Expense", "Amount", "Paid From"], ["Tuition", "Housing", "Books", "Travel"]),
]
ft2 = fam("tracker2", 4)
for key, label, cols, cats in TRK2:
    ft2.add(key, label, "foundations", "tracker", dict(columns=cols, categories=cats, variant=key), "ALL",
            "Households tracking a specific cost",
            f"Records {join_and([c.lower() for c in cols[:4]])} for each entry, with totals by category and month.", 8,
            f"{label} Spreadsheet", ["Tracker", "Monthly Summary", "Charts"],
            [label.lower().split(" &")[0][:20], "tracker", "expense tracker"])

STAGE_BUNDLES = [
    ("newlywed-bundle", "Newlywed Money Bundle", "ALL", ["newlywed-savings-goals", "couples-budget", "couples-net-worth", "marriage-money-planner", "money-date-weekly-check-in"]),
    ("new-parent-bundle-canada", "New Parent Bundle (Canada)", "CA", ["new-parent-budget-canada", "parental-leave-budget-canada", "resp-cesg-planner", "ccb-estimator", "baby-budget-planner"]),
    ("new-parent-bundle-us", "New Parent Bundle (US)", "US", ["new-parent-budget-us", "parental-leave-budget-us", "529-college-savings-planner", "dependent-care-tracker-us", "baby-budget-planner"]),
    ("single-parent-bundle", "Single Parent Bundle", "ALL", ["single-parent-savings-goals", "child-support-expense-log", "single-income-emergency-fund", "kids-expenses-tracker"]),
    ("empty-nester-bundle", "Empty Nester Bundle", "ALL", ["empty-nester-savings-goals", "empty-nester-money-roadmap", "retirement-readiness-checklist", "downsizing-budget"]),
    ("newcomer-bundle-canada", "Newcomer to Canada Bundle", "CA", ["newcomer-budget-canada", "tfsa-contribution-room-tracker", "credit-score-tracker", "paycheck-calculator-canada"]),
    ("caregiver-bundle", "Family Caregiver Bundle", "ALL", ["caregiver-savings-goals", "aging-parent-financial-plan", "medical-bills-tracker", "estate-planning-organizer"]),
    ("grad-student-bundle", "Graduate Student Bundle", "ALL", ["grad-student-savings-goals", "grad-student-money-roadmap", "student-loan-payoff-planner", "college-student-budget"]),
    ("homeschool-bundle", "Homeschool Family Bundle", "ALL", ["homeschool-family-budget", "kids-activities-fund", "family-budget", "kids-savings-allowance-tracker"]),
    ("french-bundle-quebec", "Ensemble finances personnelles (Québec)", "CA", ["budget-mensuel-quebec", "suivi-depenses-quebec", "remboursement-dettes-quebec", "valeur-nette-quebec", "fonds-prevoyance-quebec"]),
    ("spanish-bundle", "Paquete de finanzas personales (Español)", "US", ["presupuesto-mensual", "control-de-gastos", "pago-de-deudas", "fondos-de-ahorro", "patrimonio-neto"]),
]
fbn2 = fam("bundle2", 5)
for key, label, region, members in STAGE_BUNDLES:
    fbn2.add(key, label, "bundles", "planner", dict(horizon="annual", bundle_of=members), region, "Buyers wanting a linked set",
             f"{len(members)} linked templates sharing one setup tab: {', '.join(m.replace('-', ' ') for m in members[:3])} and more.",
             min(59, 12 + 7 * len(members)), f"{label.split(' (')[0]} Spreadsheet", [f"{len(members)} Templates", "Linked Setup", "Dashboard"],
             [label.lower()[:20], "budget bundle", "finance bundle"])

# ==========================================================================
# U. Provincial household budgets (benefits and public costs differ by province)
# ==========================================================================
PROV_BUDGET = [
    ("Ontario", ["Ontario Trillium Benefit", "Ontario Child Benefit"], ["Hydro", "Licensed Childcare ($10/day target)"]),
    ("Quebec", ["Allocation famille", "Solidarity Tax Credit"], ["CPE Daycare", "QPIP Premiums"]),
    ("British Columbia", ["BC Family Benefit", "Climate Action Tax Credit"], ["ICBC Insurance", "Childcare Fee Reduction"]),
    ("Alberta", ["Alberta Child & Family Benefit"], ["Utilities (deregulated)", "Vehicle Insurance"]),
    ("Manitoba", ["Manitoba Child Benefit"], ["MPI Autopac", "Hydro"]),
    ("Saskatchewan", ["Low-Income Tax Credit"], ["SGI Auto", "SaskPower & Energy"]),
    ("Nova Scotia", ["Nova Scotia Child Benefit", "Affordable Living Tax Credit"], ["Power", "Heating Oil"]),
    ("New Brunswick", ["NB Child Tax Benefit"], ["NB Power", "Heating"]),
    ("Newfoundland and Labrador", ["Income Supplement"], ["Heating", "Ferry/Travel"]),
    ("Prince Edward Island", ["Sales Tax Credit"], ["Maritime Electric", "Heating Oil"]),
]
fpb = fam("prov_budget", 4)
for pv, benefits, costs in PROV_BUDGET:
    fpb.add(f"{slugify(pv)}-household-budget", f"{pv} Household Budget", "canada", "budget",
            dict(period="monthly", method="planned_vs_actual", categories=C + costs + ["TFSA", "RRSP", "RESP"],
                 province=pv, income_lines=["Canada Child Benefit", "GST/HST Credit"] + benefits), "CA", f"Households in {pv}",
            f"Monthly CAD budget with income lines for {join_and(benefits)} and cost lines for {join_and(costs)}.", 15,
            f"{pv} Budget Spreadsheet", ["Household Budget Canada", "Monthly Planner", "Benefits"],
            [f"{pv.lower()} budget"[:20], "canadian budget", "budget canada"])

# ==========================================================================
# V. Final extras: events, calculators, trackers, challenges, investments, planners, bundles
# ==========================================================================
EVENTS3 = [
    ("passover-seder", "Passover Seder Budget", "holiday_party", ["Food", "Wine", "Haggadahs", "Guests", "Kosher Supplies"]),
    ("kwanzaa", "Kwanzaa Budget", "holiday", ["Gifts (Zawadi)", "Karamu Feast", "Decor", "Candles"]),
    ("canada-day-july-4-bbq", "Summer Holiday BBQ Budget", "holiday_party", ["Food", "Drinks", "Fireworks", "Supplies", "Games"]),
    ("game-day-party", "Big Game Party Budget", "party", ["Food", "Drinks", "Decor", "Pool/Prizes"]),
    ("housewarming", "Housewarming Party Budget", "party", ["Food", "Drinks", "Decor", "Invitations"]),
    ("gender-reveal", "Gender Reveal Party Budget", "party", ["Reveal Item", "Food", "Decor", "Photography"]),
    ("engagement-party", "Engagement Party Budget", "party", ["Venue", "Food", "Drinks", "Decor", "Invitations"]),
    ("rehearsal-dinner", "Rehearsal Dinner Budget", "party", ["Venue", "Menu per Guest", "Drinks", "Toasts & AV"]),
    ("kids-birthday-at-home", "Kids Birthday at Home Budget", "party", ["Cake", "Food", "Decor", "Activities", "Loot Bags"]),
    ("teacher-gifts", "Teacher & Coach Gift Budget", "gifts", ["Recipient", "Occasion", "Gift", "Cost"]),
    ("retirement-trip", "Retirement Celebration Trip Budget", "trip", ["Flights", "Lodging", "Tours", "Insurance", "Dining"]),
    ("anniversary-trip", "Anniversary Trip Budget", "trip", ["Travel", "Lodging", "Dining", "Experiences", "Gift"]),
]
fe3 = fam("event3", 3)
for key, label, ev, items in EVENTS3:
    fe3.add(key + "-budget", label, "life-events", "event_budget", dict(event=ev, line_items=items, variant=key), "ALL",
            "Households planning this event",
            f"Tracks estimated and actual costs for {join_and([i.lower() for i in items[:4]])} with a remaining-budget total.", 8,
            f"{label} Spreadsheet", ["Planner", "Expense Tracker", "Checklist"],
            [label.lower().replace(" budget", "")[:20], "party budget", "budget planner"])

CALCS3 = [
    ("reverse-paycheck-canada", "Net to Gross Pay Calculator (Canada)", "CA", "paycheck", {"variant": "net_to_gross"},
     "Works backward from the take-home pay you need to the gross salary required.", "canada"),
    ("reverse-paycheck-us", "Net to Gross Pay Calculator (US)", "US", "paycheck", {"variant": "net_to_gross"},
     "Works backward from the take-home pay you need to the gross salary required.", "usa"),
    ("marginal-tax-rate-canada", "Marginal Tax Rate Calculator (Canada)", "CA", "paycheck", {"variant": "marginal_rate"},
     "Shows combined federal and provincial marginal and average rates and the tax on the next 1,000 earned.", "canada"),
    ("marginal-tax-rate-us", "Marginal Tax Rate Calculator (US)", "US", "paycheck", {"variant": "marginal_rate"},
     "Shows federal and state marginal and average rates and the tax on the next 1,000 earned.", "usa"),
    ("tax-refund-estimator-canada", "Tax Refund Estimator (Canada)", "CA", "paycheck", {"variant": "refund"},
     "Estimates the refund or balance owing from slips, RRSP deductions and credits.", "canada"),
    ("tax-refund-estimator-us", "Tax Refund Estimator (US)", "US", "paycheck", {"variant": "refund"},
     "Estimates the refund or balance due from W-2 withholding, deductions and credits.", "usa"),
    ("job-offer-comparison", "Job Offer Comparison Calculator", "ALL", "paycheck", {"variant": "offer_compare"},
     "Compares two or three offers on salary, bonus, retirement match, benefits and commute cost.", "households"),
    ("commission-calculator", "Commission Pay Calculator", "ALL", "paycheck", {"variant": "commission"},
     "Calculates commission under tiered, flat and draw-against-commission plans.", "side-income"),
    ("dti-calculator-us", "Debt-to-Income Ratio Calculator", "US", "loan_compare", {"loan": "dti"},
     "Calculates front- and back-end debt-to-income ratios and the payment room left under lender limits.", "usa"),
    ("car-affordability", "Car Affordability Calculator", "ALL", "loan_compare", {"loan": "car_affordability"},
     "Applies down payment, term and percent-of-income rules to find a car price that fits the budget.", "debt-freedom"),
    ("childcare-cost-canada", "Childcare Cost & Subsidy Calculator (Canada)", "CA", "tax_room", {"account": "childcare_deduction"},
     "Estimates net childcare cost after provincial fee reductions and the child care expense deduction.", "canada"),
    ("rent-increase-calculator", "Rent Increase Planner", "ALL", "rent_vs_buy", {"variant": "rent_increase"},
     "Projects rent over five years under guideline and market increases and the budget impact.", "households"),
    ("retirement-age-calculator", "When Can I Retire Calculator", "ALL", "retirement_drawdown", {"strategy": "retire_age"},
     "Finds the earliest retirement age at which savings and benefits cover planned spending to age 95.", "retirement"),
    ("aca-early-retirement", "ACA Health Cost Planner for Early Retirees", "US", "retirement_drawdown", {"strategy": "aca"},
     "Estimates marketplace premiums and subsidies from planned retirement income before Medicare.", "usa"),
    ("pension-bridge-canada", "Pension Bridge & Early Retirement Calculator (Canada)", "CA", "retirement_drawdown", {"strategy": "bridge"},
     "Models a defined-benefit pension bridge and RRSP draws from early retirement until CPP and OAS start.", "canada"),
]
fc3 = fam("calc3", 4)
for slug, name, region, ct, extra, summary, col in CALCS3:
    params = dict(calc_type=ct)
    params.update(extra)
    fc3.add(slug, name, col, "calculator", params, region,
            "Canadian households" if region == "CA" else "US households" if region == "US" else "Households comparing options",
            summary, 12, f"{name.split(' (')[0]} Spreadsheet", ["Calculator", "Scenarios", "Charts"],
            [name.lower().split(" (")[0][:20], "finance calculator"])

TRK3 = [
    ("bill-negotiation-tracker", "Bill Negotiation Tracker", ["Provider", "Old Rate", "New Rate", "Date", "Promo Ends", "Annual Savings"], ["Phone", "Internet", "Insurance", "Streaming"]),
    ("returns-refunds-tracker", "Returns & Refunds Tracker", ["Store", "Item", "Amount", "Return By", "Shipped", "Refunded"], ["Online", "In Store"]),
    ("cashback-tracker", "Cashback & Rebate Tracker", ["Source", "Purchase", "Expected", "Received", "Date"], ["Cashback Apps", "Card Rewards", "Rebates"]),
    ("home-inventory-insurance", "Home Inventory for Insurance", ["Room", "Item", "Purchase Price", "Replacement Cost", "Photo Link"], ["Electronics", "Furniture", "Jewellery", "Tools"]),
    ("babysitter-payment-log", "Babysitter Payment Log", ["Date", "Sitter", "Hours", "Rate", "Paid"], ["Evenings", "Weekends", "Holidays"]),
    ("nanny-payroll-canada", "Nanny Payroll Tracker (Canada)", ["Pay Date", "Gross", "CPP", "EI", "Tax", "Net"], ["Regular", "Overtime", "Vacation Pay"]),
    ("nanny-payroll-us", "Household Employee Payroll Tracker (US)", ["Pay Date", "Gross", "Social Security", "Medicare", "Withholding", "Net"], ["Regular", "Overtime"]),
    ("savings-account-rate-tracker", "High-Interest Savings Rate Tracker", ["Bank", "Account", "Rate", "Promo Ends", "Balance", "Monthly Interest"], ["HISA", "GIC/CD", "Money Market"]),
]
ft3 = fam("tracker3", 3)
for key, label, cols, cats in TRK3:
    region = "CA" if key.endswith("-canada") else "US" if key.endswith("-us") else "ALL"
    ft3.add(key, label, REG_COL.get(region, "foundations"), "tracker", dict(columns=cols, categories=cats, variant=key), region,
            "Households tracking a specific cost", f"Records {join_and([c.lower() for c in cols[:4]])} for each entry, with totals by category and month.", 8,
            f"{label.split(' (')[0]} Spreadsheet", ["Tracker", "Summary", "Charts"], [label.lower().split(" (")[0][:20], "tracker"])

CH3 = [
    ("couples-savings-challenge", "Couples Savings Challenge Grid", "dice_or_grid", "splits a shared grid between two partners with each person's running total"),
    ("save-one-percent-more", "Save 1% More Challenge", "fixed_amount", "raises the savings rate by one percentage point each month for a year"),
    ("reverse-penny-challenge", "Reverse 365-Day Penny Challenge", "365_day_penny", "starts at 3.65 and drops one cent a day so the largest deposits come first"),
]
fch3 = fam("challenge3", 3)
for key, label, ct, desc in CH3:
    fch3.add(key, label, "savings-goals", "savings_goal", dict(goals=[label], challenge_type=ct, variant=key), "ALL",
             "Savers who like visual challenges", f"A savings challenge that {desc}.", 7, f"{label} Spreadsheet",
             ["Money Saving Challenge", "Savings Tracker"], ["savings challenge", "money challenge"])

INV3 = [
    ("dividend-snowball-projection", "Dividend Snowball Projection", "ALL", "dividend_projection", "dividend income growth from reinvestment, raises and new contributions over 30 years"),
    ("portfolio-performance-tracker", "Portfolio Performance & Return Tracker", "ALL", "performance", "time-weighted and money-weighted returns by account and year against a benchmark"),
    ("fund-fee-impact", "Investment Fee Impact Calculator", "ALL", "fees", "how management fees and MERs reduce portfolio value over 10 to 40 years"),
    ("stock-watchlist", "Stock Watchlist & Buy Targets", "ALL", "watchlist", "a watchlist with target buy prices, valuation notes and alerts when price crosses target"),
    ("rental-deal-analyzer", "Rental Property Deal Analyzer", "ALL", "real_estate_deal", "a prospective rental's cash flow, cap rate, cash-on-cash return and break-even occupancy"),
    ("brrrr-analyzer", "BRRRR Real Estate Analyzer", "ALL", "real_estate_brrrr", "buy, renovate, rent, refinance and repeat numbers including cash left in the deal"),
]
fi3 = fam("investment3", 3)
for key, label, region, ht, desc in INV3:
    fi3.add(key, label, "wealth-investing", "investment", dict(holdings_type=ht, variant=key), region, "Self-directed investors",
            f"Tracks {desc}.", 17, f"{label} Spreadsheet", ["Investment Tracker", "Analysis", "Charts"], [label.lower()[:20], "investing"])

PL3 = [
    ("credit-building-plan", "Credit Building Plan", "multi_year", "Plans the steps, accounts and on-time payment habits that build a credit history over 24 months."),
    ("small-business-annual-plan", "Small Business Annual Financial Plan", "annual", "Sets revenue targets, expense budgets and tax dates for a one-person business by month."),
    ("snowbird-planner", "Snowbird Season Planner", "annual", "Tracks days outside the country, travel insurance, home-country costs and the winter budget."),
]
fpl3 = fam("planner3", 3)
for key, label, hz, summary in PL3:
    fpl3.add(key, label, "households", "planner", dict(horizon=hz, variant=key), "ALL", "Households organizing their finances", summary, 13,
             f"{label} Spreadsheet", ["Planner", "Checklist", "Goal Tracker"], [label.lower()[:20], "financial planner"])

OCC_BUNDLES = [
    ("hairstylist-bundle", "Hairstylist Business Bundle", "ALL", ["hairstylist-budget-us", "hairstylist-income-and-tax-tracker-us", "hairstylist-sinking-funds", "tip-income-log"]),
    ("photographer-bundle", "Photographer Business Bundle", "ALL", ["photographer-budget-us", "photographer-income-and-tax-tracker-us", "photographer-sinking-funds", "invoice-tracker"]),
    ("musician-bundle", "Musician Money Bundle", "ALL", ["musician-budget-us", "musician-income-and-tax-tracker-us", "musician-sinking-funds", "musician-merch"]),
    ("content-creator-bundle", "Content Creator Bundle", "ALL", ["content-creator-budget-us", "content-creator-income-and-tax-tracker-us", "content-creator-sinking-funds", "youtube-channel"]),
    ("tradesperson-bundle", "Tradesperson Bundle", "ALL", ["tradesperson-budget-canada", "tradesperson-income-and-tax-tracker-canada", "tradesperson-sinking-funds", "mileage-log"]),
    ("snowbird-bundle", "Snowbird Bundle", "ALL", ["cross-border-cad-usd-budget", "snowbird-winter-budget", "snowbird-planner", "retirement-budget"]),
]
fbn3 = fam("bundle3", 3)
for key, label, region, members in OCC_BUNDLES:
    fbn3.add(key, label, "bundles", "planner", dict(horizon="annual", bundle_of=members), region, "Buyers wanting a linked set",
             f"{len(members)} linked templates sharing one setup tab: {', '.join(m.replace('-', ' ') for m in members[:3])} and more.",
             min(59, 12 + 7 * len(members)), f"{label} Spreadsheet", [f"{len(members)} Templates", "Linked Setup", "Dashboard"],
             [label.lower()[:20], "budget bundle", "finance bundle"])

# ==========================================================================
# assemble
# ==========================================================================

def signature(c):
    p = {k: v for k, v in c["params"].items() if k not in ("categories", "line_items", "columns")}
    return (c["archetype"], json.dumps(p, sort_keys=True), c["region"], c["audience"])


def main():
    top = top100_data.build()
    slugs = {e["slug"] for e in top}
    names = {e["name"].lower() for e in top}
    sigs = {signature(dict(archetype=e["archetype"], params=e["params"], region=e["region"], audience=e["audience"])) for e in top}
    # method-period budgets duplicating a top-100 budget (same period+method, generic categories) are skipped
    top_pm = {(e["params"].get("period"), e["params"].get("method")) for e in top
              if e["archetype"] == "budget" and e["region"] == "ALL" and e["params"].get("categories") == C}

    pools = []
    skipped = Counter()
    for k, fm in FAMS.items():
        ok = []
        for c in fm.items:
            if k == "method_period" and (c["params"]["period"], c["params"]["method"]) in top_pm:
                skipped["dup_top_budget"] += 1
                continue
            s = signature(c)
            if c["slug"] in slugs or c["name"].lower() in names or s in sigs:
                skipped["dup"] += 1
                continue
            slugs.add(c["slug"]); names.add(c["name"].lower()); sigs.add(s)
            ok.append(c)
        pools.append((fm.weight, k, ok))

    # interleave: higher weight families contribute more per round
    pools.sort(key=lambda x: -x[0])
    total_candidates = sum(len(i) for _, _, i in pools)
    topslugs = {e["slug"] for e in top}
    dropped = set()

    # Trim plan: which family tails are cut first to land on exactly 900 (lowest marginal value first).
    TRIM = [("paycheck_us", 30), ("se_tax_region", 25), ("occ_sink", 27), ("stage_plan", 15), ("stage_goal", 16),
            ("method_period", 28), ("occ_income", 54), ("paycheck_misc", 6), ("tracker3", 6), ("event3", 8)]

    def pick():
        live = {k: [c for c in items if c["slug"] not in dropped] for _, k, items in pools}
        excess = sum(len(v) for v in live.values()) - 900
        for k, keep in TRIM:
            if excess <= 0:
                break
            cut = min(excess, max(0, len(live[k]) - keep))
            if cut:
                live[k] = live[k][:-cut]
                excess -= cut
        out, idx = [], {k: 0 for k in live}
        while True:
            progressed = False
            for w, k, _ in pools:
                for _ in range(max(1, w // 3)):
                    if idx[k] < len(live[k]):
                        out.append(live[k][idx[k]]); idx[k] += 1; progressed = True
            if not progressed:
                break
        return out[:900], idx

    # bundles whose members were cut are dropped and the slot refilled, until stable
    while True:
        picked, idx = pick()
        if len(picked) < 900:
            raise SystemExit(f"only {len(picked)} unique candidates (need 900)")
        have = topslugs | {c["slug"] for c in picked}
        bad = [c["slug"] for c in picked if any(m not in have for m in c["params"].get("bundle_of", []))]
        if not bad:
            break
        dropped.update(bad)
    allcand = topslugs | {c["slug"] for _, _, i in pools for c in i}
    for _, _, items in pools:
        for c in items:
            for m in c["params"].get("bundle_of", []):
                assert m in allcand, f"bundle {c['slug']} references unknown slug {m}"

    namemap = {e["slug"]: e["name"] for e in top}
    namemap.update({c["slug"]: c["name"] for c in picked})
    for c in picked:
        m = c["params"].get("bundle_of")
        if m:
            nm = [namemap[x] for x in m]
            c["summary"] = f"{len(m)} linked templates sharing one setup tab: {join_and(nm[:3])}" + (f", plus {len(m) - 3} more." if len(m) > 3 else ".")
    variants = []
    for i, c in enumerate(picked, 101):
        variants.append(build_entry(i, c["slug"], c["name"], c["collection"], c["archetype"], c["params"], c["region"],
                                    c["audience"], c["summary"], c["price"], c["head"], c["feats"], c["kw"], c["extra"]))
    portfolio = top + variants

    # ---- sanity checks ----
    colslugs = {s for _, s, _ in COLLECTIONS}
    assert len(portfolio) == 1000
    assert len({e["slug"] for e in portfolio}) == 1000, "slug collision"
    assert len({e["name"].lower() for e in portfolio}) == 1000, "name collision"
    assert [e["rank"] for e in portfolio] == list(range(1, 1001))
    for e in portfolio:
        assert e["collection"] in colslugs, e["slug"]
        assert e["region"] in ("CA", "US", "ALL")
        assert len(e["etsy_title"]) <= 140
        assert len(e["etsy_tags"]) == 13 and all(len(t) <= 20 for t in e["etsy_tags"]) and len(set(e["etsy_tags"])) == 13
        assert e["summary"].count(". ") == 0 and e["summary"].endswith("."), e["slug"]

    with open(os.path.join(HERE, "collections.json"), "w") as fh_:
        json.dump([{"name": n, "slug": s, "description": d} for n, s, d in COLLECTIONS], fh_, indent=2, ensure_ascii=False)
    with open(os.path.join(HERE, "top100.json"), "w") as fh_:
        json.dump(top, fh_, indent=2, ensure_ascii=False)
    with open(os.path.join(HERE, "portfolio1000.json"), "w") as fh_:
        json.dump(portfolio, fh_, indent=2, ensure_ascii=False)

    print(f"candidates after dedupe: {total_candidates} | skipped: {dict(skipped)} | picked: {len(picked)}")
    print("families used:", {k: idx[k] for _, k, _ in pools}, "of", {k: len(i) for _, k, i in pools})
    print("archetypes:", Counter(e["archetype"] for e in portfolio))
    print("regions:", Counter(e["region"] for e in portfolio))
    print("collections:", Counter(e["collection"] for e in portfolio))


if __name__ == "__main__":
    main()
