"""Roadmap / checklist builder: dated money tasks with status, progress, overdue flags and progress by area.

Target dates are offsets (in months) from a start date the buyer types, so sample dates are always relative.
Task banks are chosen from params.life_stage / params.variant / slug.
"""
from openpyxl.chart import Reference

from kit import CL, CLAY, CLAY_TINT, MOSS, MOSS_TINT, OAK, R

STATUS = ["Not started", "In progress", "Done", "Skip"]

CORE = [  # (task, area, month offset)
    ("List every account, balance and login location in one place", "Accounts", 0),
    ("Set up a monthly budget and automate bill payments", "Budget", 0),
    ("Build a starter emergency fund of one month of essentials", "Emergency fund", 2),
    ("Check your credit report for errors", "Credit", 3),
    ("Review health, disability and life insurance", "Insurance", 4),
    ("Start or raise retirement contributions to get any employer match", "Retiring", 5),
    ("Write a debt payoff order and extra-payment amount", "Debt", 6),
    ("Name beneficiaries on every account and policy", "Estate", 8),
    ("Grow the emergency fund to three months of essentials", "Emergency fund", 12),
    ("Annual money review: net worth, goals and insurance", "Review", 12),
    ("Write or update a will", "Estate", 15),
    ("Raise savings rate by 1-2 points", "Saving", 18),
    ("Grow the emergency fund to six months of essentials", "Emergency fund", 24),
    ("Annual money review: net worth, goals and insurance", "Review", 24),
    ("Rebalance investments to your target mix", "Investing", 30),
    ("Annual money review and next 3-year plan", "Review", 36),
]

STAGE = {
    "young-professional": [("Enrol in workplace benefits and pension / 401(k) match", "Benefits", 0),
                           ("Open a tax-free savings account and automate a monthly transfer", "Saving", 1),
                           ("Set a rent-to-income limit for your next move", "Housing", 9)],
    "newlywed": [("Hold a money date: share debts, credit scores and goals", "Couple", 0),
                 ("Decide on joint vs separate accounts and a split rule", "Couple", 1),
                 ("Update beneficiaries and names on accounts", "Estate", 2),
                 ("Agree on a down-payment or big-goal savings target", "Goals", 6)],
    "new-parent": [("Add the baby to health coverage", "Insurance", 0), ("Open an education savings account", "Kids", 2),
                   ("Buy term life insurance for both parents", "Insurance", 3),
                   ("Name a guardian in your wills", "Estate", 4), ("Plan childcare costs and leave income", "Budget", 1)],
    "single-parent": [("Confirm child support and benefit payments are in the budget", "Income", 0),
                      ("Buy life and disability insurance on your income", "Insurance", 2),
                      ("Name a guardian and a trustee for the children", "Estate", 4),
                      ("Open an education savings account", "Kids", 6)],
    "stay-at-home-parent": [("Make sure the at-home parent has their own credit card and savings", "Couple", 1),
                            ("Fund a spousal retirement account for the at-home parent", "Retiring", 3),
                            ("Insure the value of the at-home parent's work (life insurance)", "Insurance", 4)],
    "empty-nester": [("Redirect former kid costs to retirement catch-up contributions", "Retiring", 1),
                     ("Decide on downsizing or staying put", "Housing", 9),
                     ("Update wills now that children are adults", "Estate", 6)],
    "pre-retiree": [("Get your government pension estimates", "Retiring", 0),
                    ("Build a one-to-two-year cash bucket", "Retiring", 12),
                    ("Decide your target retirement date and income", "Retiring", 3),
                    ("Plan health coverage before government coverage starts", "Insurance", 18)],
    "retiree": [("Set a sustainable withdrawal rate and order of accounts to draw", "Income", 0),
                ("Refill the cash bucket each year", "Income", 12),
                ("Review minimum withdrawal rules and taxes on withdrawals", "Tax", 6),
                ("Set up powers of attorney", "Estate", 3)],
    "first-time-homebuyer": [("Set a down-payment target and timeline", "Home", 0),
                             ("Open a first-home savings account if available", "Home", 1),
                             ("Get pre-approved and know your maximum payment", "Home", 18),
                             ("Budget closing costs and moving costs", "Home", 20)],
    "new-homeowner": [("Start a home-maintenance fund (1% of value a year)", "Home", 1),
                      ("Review home insurance coverage and deductible", "Insurance", 2),
                      ("Plan mortgage prepayments or renewal strategy", "Home", 12)],
    "blended-family": [("List each household's support payments and shared costs", "Couple", 0),
                       ("Agree how to split shared costs", "Couple", 1),
                       ("Update wills and beneficiaries for every child", "Estate", 3)],
    "multigenerational": [("Agree how costs are split across generations", "Household", 0),
                          ("Put any family loans or property shares in writing", "Estate", 3),
                          ("Review insurance for everyone living in the home", "Insurance", 4)],
    "caregiver": [("List the parent's income, accounts and documents", "Care", 0),
                  ("Set up power of attorney for property and personal care", "Estate", 1),
                  ("Build a care reserve fund", "Care", 6), ("Check caregiver tax credits and benefits", "Tax", 3)],
    "separating": [("List joint accounts, debts and assets", "Separation", 0),
                   ("Open accounts in your own name and redirect income", "Accounts", 0),
                   ("Rebuild the budget on one income", "Budget", 1),
                   ("Update beneficiaries and wills after the agreement", "Estate", 9)],
    "grad-student": [("Budget the stipend semester by semester", "Budget", 0),
                     ("Check student-loan grace periods and interest", "Debt", 2),
                     ("Plan taxes on scholarships and teaching income", "Tax", 3)],
}

TOPIC = {
    "credit-building": [("Check all three credit reports for errors", "Reports", 0),
                        ("Open a secured or starter credit card", "Accounts", 0),
                        ("Set up autopay for at least the minimum", "Habits", 0),
                        ("Keep utilization under 30% of the limit", "Habits", 1),
                        ("Add a small recurring bill to the card and pay in full", "Habits", 2),
                        ("Review your credit score", "Reports", 6), ("Ask for a credit-limit increase", "Accounts", 9),
                        ("Consider a credit-builder loan", "Accounts", 10), ("Review your credit score", "Reports", 12),
                        ("Graduate the secured card to unsecured", "Accounts", 14), ("Review your credit score", "Reports", 18),
                        ("Keep the oldest account open; check reports again", "Reports", 24)],
    "kids-money": [("Age 5: start a spend / save / give jar", "Lessons", 0), ("Age 6: weekly allowance", "Lessons", 12),
                   ("Age 8: open a kids' savings account", "Accounts", 36), ("Age 10: first savings goal over 3 months", "Saving", 60),
                   ("Age 12: compare prices on a real purchase", "Lessons", 84), ("Age 13: start a small budget", "Lessons", 96),
                   ("Age 14: first job or side gig", "Earning", 108), ("Age 15: learn compound interest with a real account", "Investing", 120),
                   ("Age 16: debit card and bank app", "Accounts", 132), ("Age 17: plan education costs", "Education", 144),
                   ("Age 18: first credit card and tax return", "Credit", 156)],
    "retirement-readiness": [("Five years out: estimate your retirement spending", "Spending", 0),
                             ("Five years out: get government pension estimates", "Income", 1),
                             ("Four years out: pay down remaining high-interest debt", "Debt", 12),
                             ("Four years out: test-drive the retirement budget", "Spending", 14),
                             ("Three years out: decide on benefit start ages", "Income", 24),
                             ("Three years out: plan health coverage", "Insurance", 26),
                             ("Two years out: build a cash bucket", "Income", 36),
                             ("Two years out: decide pension options", "Income", 38),
                             ("One year out: set the withdrawal order", "Income", 48),
                             ("One year out: update wills and powers of attorney", "Estate", 50),
                             ("Retirement month: start withdrawals and benefits", "Income", 60)],
    "debt-free": [("List every debt with balance, rate and minimum", "Debt", 0), ("Save a starter emergency fund", "Emergency fund", 1),
                  ("Pay off the highest-rate (or smallest) debt", "Debt", 4), ("Roll freed-up payments to the next debt", "Debt", 5),
                  ("Pay off the second debt", "Debt", 10), ("Pay off the remaining consumer debt", "Debt", 20),
                  ("Build three to six months of expenses", "Emergency fund", 26),
                  ("Raise retirement contributions to 15%", "Investing", 28), ("Start investing for other goals", "Investing", 32)],
    "money-reset": [("Download statements and reconcile every account", "Reconcile", 0),
                    ("Categorize last month's spending", "Budget", 0), ("Compare spending with the plan", "Budget", 0),
                    ("Move leftover money to goals or debt", "Saving", 0), ("Check upcoming bills and renewals", "Bills", 0),
                    ("Set next month's plan and sinking-fund amounts", "Budget", 1), ("Update net worth", "Review", 1),
                    ("Cancel anything you didn't use", "Bills", 1)],
    "quarterly": [("Update balances and net worth", "Balances", 0), ("Check progress on each goal", "Goals", 0),
                  ("Review insurance and renewals due this quarter", "Insurance", 0),
                  ("Rebalance investments if outside target", "Investments", 0), ("Write next actions", "Actions", 0),
                  ("Q2 review", "Review", 3), ("Q3 review", "Review", 6), ("Q4 review and year-end plan", "Review", 9)],
    "tax-us": [("Nov: estimate this year's tax and withholding", "Planning", 0),
               ("Nov: open enrollment and HSA / FSA elections", "Benefits", 0),
               ("Dec: max 401(k) deferrals for the year", "Retirement", 1), ("Dec: take any RMDs", "Retirement", 1),
               ("Dec: harvest losses / gains in taxable accounts", "Investing", 1), ("Dec: charitable gifts", "Giving", 1),
               ("Jan: Q4 estimated payment", "Payments", 2), ("Jan-Feb: collect W-2, 1099 and 1098 forms", "Forms", 3),
               ("Apr: IRA and HSA contributions for last year", "Retirement", 5), ("Apr: file and pay, or file an extension", "Filing", 5)],
    "tax-ca": [("Nov: estimate this year's tax and instalments", "Planning", 0),
               ("Dec: charitable donations and tax-loss selling", "Investing", 1),
               ("Dec: RESP and TFSA contributions for the year", "Saving", 1), ("Dec: Q4 instalment", "Payments", 1),
               ("Jan: new TFSA room available", "Saving", 2), ("Feb: collect T4, T5 and T3 slips", "Slips", 3),
               ("Feb-Mar: RRSP and FHSA contribution deadline (first 60 days)", "Retirement", 3),
               ("Mar: Q1 instalment", "Payments", 4), ("Apr 30: file and pay", "Filing", 5)],
    "open-enrollment": [("List each plan's premium, deductible and out-of-pocket maximum", "Compare", 0),
                        ("Estimate next year's medical use", "Compare", 0), ("Check doctors and prescriptions are covered", "Compare", 0),
                        ("Choose HSA or FSA and the election amount", "Accounts", 0),
                        ("Review life and disability coverage", "Insurance", 0), ("Update dependents and beneficiaries", "Insurance", 0),
                        ("Confirm elections on the first paycheck", "Follow-up", 2)],
}


def bank(book):
    p = book.params
    key = " ".join(str(p.get(k) or "") for k in ("life_stage", "variant")) + " " + book.slug
    for t, tasks in (("credit-building", "credit-building"), ("kids-money", "kids-money"),
                     ("retirement-readiness", "retirement-readiness"), ("debt-free", "debt-free"),
                     ("money-reset", "money-reset"), ("quarterly", "quarterly"), ("tax-checklist-us", "tax-us"),
                     ("tax-checklist-canada", "tax-ca"), ("open-enrollment", "open-enrollment")):
        if t in key:
            return TOPIC[tasks], t
    stage = str(p.get("life_stage") or "")
    extra = STAGE.get(stage, [])
    tasks = sorted(CORE + extra, key=lambda t: t[2])
    return tasks, stage or "general"


def roadmap(book):
    tasks, kind = bank(book)
    span = max(t[2] for t in tasks)
    RM = "Roadmap"
    ws = book.sheet(RM, "Money Roadmap" if kind not in ("tax-us", "tax-ca", "open-enrollment", "quarterly",
                                                       "money-reset") else "Checklist",
                    "Each task with a target date, status and what's overdue",
                    desc="Dated money tasks: tick them off as you go; overdue items turn clay.",
                    widths=[5, 56, 16, 14, 14, 14, 13, 30], ncols=9)
    book.label(ws, 6, 2, "Start date")
    ws.merge_cells("B6:C6")
    book.inp(ws, 6, 4, book.anchor, book.date)
    book.label(ws, 7, 2, "Today")
    ws.merge_cells("B7:C7")
    book.calc(ws, 7, 4, "=TODAY()", book.date, border=False)
    h = 11
    book.note(ws, 8, 2, "Change the start date and every target date moves with it.")
    book.header(ws, h, 2, ["#", "Task", "Area", "Months from start", "Target date", "Status", "Due", "Notes"])
    n = len(tasks) + 10
    r0, rN = h + 1, h + n
    for i in range(n):
        r = r0 + i
        t = tasks[i] if i < len(tasks) else None
        book.calc(ws, r, 2, i + 1, align="center")
        book.inp(ws, r, 3, t[0] if t else None)
        book.inp(ws, r, 4, t[1] if t else None, align="center")
        book.inp(ws, r, 5, t[2] if t else None, "0", align="center")
        book.calc(ws, r, 6, f'=IF(OR(C{r}="",E{r}=""),"",EDATE($D$6,E{r}))', book.date)
        book.inp(ws, r, 7, "Not started" if t else None, align="center")
        book.calc(ws, r, 8, f'=IF(OR(C{r}="",F{r}=""),"",IF(OR(G{r}="Done",G{r}="Skip"),"",IF(F{r}<$D$7,"Overdue",'
                            f'IF(F{r}-$D$7<=30,"Due soon",""))))', align="center")
        book.inp(ws, r, 9)
    book.dv_list(ws, f"G{r0}:G{rN}", STATUS, strict=True)
    book.cf_status(ws, f"G{r0}:G{rN}", f"$G{r0}", good=("Done",), bad=(), warn=("In progress",))
    book.cf_status(ws, f"H{r0}:H{rN}", f"$H{r0}", good=(), bad=("Overdue",), warn=("Due soon",))
    ws.freeze_panes = f"A{r0}"
    rng = lambda c: f"${c}${r0}:${c}${rN}"
    book.section(ws, 6, 7, "Progress", 2)
    kp = [("Tasks", f'=COUNTIF({rng("C")},"?*")-COUNTIF({rng("G")},"Skip")'),
          ("Done", f'=COUNTIF({rng("G")},"Done")'),
          ("Overdue", f'=COUNTIF({rng("H")},"Overdue")')]
    for i, (lab, f) in enumerate(kp):
        book.label(ws, 7 + i, 7, lab)
        book.calc(ws, 7 + i, 8, f, "0", bold=True)
    ws.row_dimensions[h].height = 30
    A = "Progress"
    pw = book.sheet(A, "Progress by Area", "Done vs to do in each part of the plan",
                    desc="Completion by area and by year, with the next three tasks.", widths=[24, 10, 10, 12, 3, 14, 10, 10],
                    ncols=9)
    book.kpi(pw, 6, 2, "Complete", f"=IF('{RM}'!H7=0,0,'{RM}'!H8/'{RM}'!H7)", "0%", span=3)
    book.kpi(pw, 6, 6, "Overdue", f"='{RM}'!H9", "0", span=3)
    areas = []
    for t in tasks:
        if t[1] not in areas:
            areas.append(t[1])
    book.header(pw, 10, 2, ["Area", "Tasks", "Done", "% done"])
    Rr = lambda c: f"'{RM}'!{rng(c)}"
    for i in range(12):
        r = 11 + i
        book.inp(pw, r, 2, areas[i] if i < len(areas) else None)
        book.calc(pw, r, 3, f'=IF(B{r}="","",COUNTIFS({Rr("D")},B{r})-COUNTIFS({Rr("D")},B{r},{Rr("G")},"Skip"))', "0")
        book.calc(pw, r, 4, f'=IF(B{r}="","",COUNTIFS({Rr("D")},B{r},{Rr("G")},"Done"))', "0")
        book.calc(pw, r, 5, f'=IF(OR(B{r}="",C{r}=0),"",D{r}/C{r})', "0%")
    book.cf_cell(pw, "E11:E22", "equal", [1], MOSS, MOSS_TINT, True)
    years = max(1, (span // 12) + 1)
    book.header(pw, 10, 7, ["Year", "Tasks", "Done"])
    for y in range(min(years, 15)):
        r = 11 + y
        book.calc(pw, r, 7, y + 1, "0", align="center")
        lo, hi = 12 * y, 12 * y + 11
        book.calc(pw, r, 8, f'=COUNTIFS({Rr("E")},">={lo}",{Rr("E")},"<={hi}",{Rr("C")},"?*")', "0")
        book.calc(pw, r, 9, f'=COUNTIFS({Rr("E")},">={lo}",{Rr("E")},"<={hi}",{Rr("G")},"Done")', "0")
    book.bar_chart(pw, "B25", Reference(pw, min_col=2, min_row=11, max_row=10 + len(areas)),
                   [(pw, 3, 10, 10 + len(areas)), (pw, 4, 10, 10 + len(areas))], "Tasks done by area", w=18, h=8,
                   colors=["C9BBA0", MOSS])
    if "college-funding" in book.slug:
        _college_table(book)
    book.build_start([
        ("Set your start date", "On Roadmap, type the date you begin; every target date follows it."),
        ("Work the list", "Change Status as you go: Not started, In progress, Done or Skip."),
        ("Watch the flags", "Overdue tasks turn clay; tasks due within 30 days show 'Due soon'."),
        ("Make it yours", "Edit, add or delete tasks and areas in the shaded cells."),
    ])


def _college_table(book):
    F = "Funding Plan"
    ws = book.sheet(F, "College Funding Plan", "Cost of each year vs savings, grants, scholarships and loans",
                    desc="Year-by-year cost vs each funding source and the gap left to cover.",
                    widths=[10, 14, 14, 14, 14, 14, 14, 14], ncols=10)
    book.header(ws, 6, 2, ["Year", "Total cost", "Savings used", "Grants", "Scholarships", "Loans", "Gap"])
    rows = [(28000, 9000, 4000, 2000, 6000), (29000, 9000, 4000, 2000, 6000), (30000, 9000, 4000, 1000, 7000),
            (31000, 9000, 4000, 1000, 7000)]
    for i in range(6):
        r = 7 + i
        d = rows[i] if i < len(rows) else (None,) * 5
        book.calc(ws, r, 2, i + 1, "0", align="center")
        for j in range(5):
            book.inp(ws, r, 3 + j, d[j], book.cur0)
        book.calc(ws, r, 8, f"=N(C{r})-N(D{r})-N(E{r})-N(F{r})-N(G{r})", book.cur0, bold=True)
    book.total(ws, 13, 2, "Total")
    for c in range(3, 9):
        book.total(ws, 13, c, f"=SUM({CL(c)}7:{CL(c)}12)", book.cur0)
    book.cf_cell(ws, "H7:H13", "greaterThan", [0], CLAY, CLAY_TINT, True)
    book.note(ws, 14, 2, "Gap > 0 still needs a source (work income, family help or more loans).")
