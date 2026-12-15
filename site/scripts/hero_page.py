"""The hero product: Debt Payoff Tracker (General + Canada editions) and the Debt-Free Kit.

Called from sync_catalog.py. Builds:
  /debt-payoff-tracker/index.html        the landing page (indexable; both editions behind one switch)
  previews/hero/{us,ca}/<sheet>.webp     gallery images, cropped from the engine renders
and returns HTML blocks for the home page band, the Debt Freedom hub pin, the hero product pages'
buy block and the old planner's successor note.

Every number on the landing page is read at build time: prices from catalog/prices.json (via the items),
test cases and checks from engine/tests/results.json, the error scan from engine/tests/verify_all.json,
formula and function counts and file size from the shipped .xlsx files.

Purchase: assets/js/checkout.js holds OS_CHECKOUT = { enabled:false, endpoint:... }. This module reads
that line so the no-JS button label and the JSON-LD availability match it.
"""
import datetime, html, json, os, re, zipfile

LANDING = "/debt-payoff-tracker/"
US, CA, KIT = "debt-payoff-tracker", "debt-payoff-tracker-canada", "debt-free-kit"
TRACKERS = (US, CA)
HERO_SLUGS = (US, CA, KIT)
CARD_LINES = {US: "Up to 30 debts. Log every payment and see the debt-free date from what you paid.",
              CA: "Up to 30 debts in CAD, with lines of credit, HELOCs, CRA balances and a semi-annual mortgage."}
SUCCESSORS = {"debt-snowball-avalanche-planner": US}
WAIT_LABEL = "Available this week — get notified"

# Wording matches refunds.html ("Our fix-it promise"); that page is the policy, this is the summary line.
PROMISE = ('Fix-it promise: if the file gives a wrong result for the inputs it is designed for, will not open in Excel 2016 '
           'or later or in Google Sheets, or is missing a sheet listed here, we send a corrected file, or refund you in full '
           'if we cannot fix it. <a href="/refunds.html">The full promise</a>.')

# Gallery: (key, sheet name in the file, file stem, crop height or None, caption)
GALLERY = [
    ("payment-log", "Payment Log", "04-payment-log", 384,
     "Four columns: date, debt, amount, type. Each payment counts toward the due date it covers, and fees, interest "
     "adjustments and refunds change the balance without counting as payments."),
    ("plan-vs-actual", "Plan vs Actual", "06-plan-vs-actual", None,
     "Planned, paid and the running difference for every month. Pick any month to see each debt: “Paid 29 more”, "
     "“Short 343”, “Not paid yet”."),
    ("payoff-plan", "Payoff Plan", "05-payoff-plan", None,
     "360 months by 30 debts. Mark a month Y to count it paid as planned, set a one-month extra, or send this month’s "
     "extra to the debt you choose."),
    ("scenarios", "Scenarios", "07-scenarios", None,
     "Your plan, two scenarios you set, minimums only and your real track in one table: months, interest and interest "
     "saved. It also gives the monthly payment for a debt-free date you pick."),
    ("dashboard", "Dashboard", "02-dashboard", None,
     "The debt-free date worked out from what you paid, next to the planned date, with what you owe now, what you have "
     "paid off, interest so far and still to come, and the debt to focus on."),
]

# Each row: a complaint documented in framework/BUYERS.md (reviews, forums, seller notes), and the feature that answers it.
FIXES = [
    ("You can record the plan, and a real payment means editing the balance by hand.",
     "Payment Log", "Log each payment with its date, debt, amount and type. Balances, statuses and the debt-free date are "
     "worked out from the log."),
    ("Snowball picks the debt with the smallest starting balance, so after a lump sum it targets the wrong one.",
     "Order now", "Snowball ranks on this month’s balance and re-ranks every month. Avalanche ranks on this month’s rate, "
     "so a 0% card moves up the month its promo ends."),
    ("The app applies snowball or avalanche to every bill, with no say over which debt gets the extra.",
     "Your order", "Choose Snowball, Avalanche or your own order. Send any month’s extra to a debt you pick, pause a debt "
     "until a date, or keep a debt out of the rollover."),
    ("A payment made early still shows the debt as past due.",
     "Due status", "Status follows due-date cycles: a payment made before the due date covers it, so “Paid for Mar 5” "
     "shows in place of a false overdue flag."),
    ("Nowhere to put a tax refund or a bonus.",
     "Lump Sums", "Date, amount and where it goes: a named debt or the current focus. A lump bigger than its debt flows "
     "on to the next one."),
    ("0% balance-transfer periods are ignored.",
     "Promo APR", "Enter the promo rate and end date. The regular rate starts the month after, and the sheet gives the "
     "monthly payment that clears the balance before the promo ends."),
    ("No way to see whether you are ahead of the plan or behind it.",
     "Plan vs Actual", "Planned, paid and difference for every month and every debt, with the debt-free date from what you "
     "paid shown next to the planned one."),
    ("Skip a few weeks and the tracker no longer matches the bank.",
     "Statement Checks", "Type a statement balance. The sheet shows the gap (interest or fees it did not have, or a payment "
     "not logged) and uses your number from then on."),
    ("The free tier stops at two debts; the rest is a subscription.",
     "30 debts, one price", "Room for 30 debts, including a loan from family, a debt management plan, BNPL and medical "
     "bills. One payment, no account, no bank login."),
    ("Paid-off debts can only be deleted, and with no starting balance there is no sense of progress.",
     "History kept", "Original balance, balance on the start date, paid so far and % paid off for every debt. Paid-off "
     "debts stay listed, greyed, with their payoff month."),
    ("Comparing strategies means copying the file.",
     "Scenarios", "Five lines in one table: your plan, two scenarios you set, minimums only and your real track."),
    ("The template needs Excel 365, breaks on a Mac, or its checkboxes fail on a phone.",
     "Excel 2016+ and Google Sheets", "{nfunc} functions, all available since Excel 2007 and in Google Sheets. No macros "
     "and no dynamic arrays. A Y dropdown stands in for checkboxes."),
]

COMMON = ["Snowball, Avalanche or your own order, re-ranked every month",
          "Extra per month, or per biweekly paycheck: months with three paydays get three times the extra",
          "Lump sums, 0% promo end dates, pause, exclude from rollover",
          "Statement checks and a rate-change log for variable rates",
          "Debt-free date from what you paid, next to the planned date"]
EDITIONS = {
    "us": {"name": "General edition (US)", "short": "General (US)", "slug": US,
           "lede": "US labels and USD. Works for any currency that uses a $ symbol.",
           "items": ["Debt types: credit card, store card, personal loan, auto, student, medical, debt management plan, "
                     "loan from family or a friend, line of credit, HELOC, buy now pay later, tax, mortgage, other",
                     "“Paycheck” throughout; extra per month or per biweekly paycheck",
                     "The debt-free headline leaves out any mortgage, so the date reflects consumer debt",
                     "Sample household: 9 debts, including a 0% balance transfer, a loan from Mom and a paused student loan"]},
    "ca": {"name": "Canada edition", "short": "Canada", "slug": CA,
           "lede": "CAD labels, Canadian debt types and Canadian spelling. Built near Toronto.",
           "items": ["Lines of credit and HELOCs as first-class debts, with a rate-change log for prime moves",
                     "CRA balance owing, with quarterly prescribed-rate changes logged by date",
                     "Canada student loan at 0% (federal portion) alongside a provincial student loan with interest",
                     "Mortgage with semi-annual compounding, (1 + APR/2)^(1/6) − 1 a month, and a separate “Mortgage-free” line",
                     "Extra “every paycheque (biweekly)”: three-paycheque months get three times the extra",
                     "Sample household: Visa, LOC, HELOC, car loan, federal and Ontario student loans, CRA arrangement, "
                     "a 0% store card, a loan from parents and a mortgage kept out of the rollover"]},
}

# Short titles for the 12 hero worked examples, in the order engine/tests/hero_cases.py runs them.
CASE_TITLES = ["Snowball ranks on the current balance", "Avalanche ranks on this month’s rate (0% promo)",
               "Payment log, Paid? marks, plan vs actual, due status", "Lump sums: direct, overflow, plan order",
               "0% promo expiry and the payment to clear it", "Pause and exclude from rollover",
               "Target date to monthly payment", "Statement reconciliation", "Scenario comparison",
               "“Extra goes to” override and Paid? quick entry", "Canada: semi-annual mortgage and LOC rate change",
               "Canada: biweekly paycheque cadence"]

LIMITS = ["Interest is charged monthly on the month-start balance. Cards and CRA balances that charge daily interest will "
          "differ by cents to a few dollars; a statement check trues them up.",
          "Deferred-interest promos (“no interest if paid in full”) that charge back interest are outside the model.",
          "Capacity: 30 debts, 1,500 payment-log rows, 60 lump sums, 200 statement checks, 100 rate changes. The plan runs 360 "
          "months; actuals are tracked for the first 120.",
          "Scenarios 2 and 3 run from the plan start date; “Your real track” is the line that runs from today.",
          "Worked examples run in LibreOffice. The formulas stay within functions that Excel 2016 and Google Sheets both have."]


def checkout_cfg(site):
    js = open(os.path.join(site, "assets", "js", "checkout.js"), encoding="utf-8").read()
    m = re.search(r"OS_CHECKOUT\s*\|\|\s*\{\s*enabled\s*:\s*(true|false)\s*,\s*endpoint\s*:\s*'([^']+)'", js)
    if not m:
        raise SystemExit("[sync] FAIL: assets/js/checkout.js has no OS_CHECKOUT = { enabled:..., endpoint:'...' } line")
    return {"enabled": m.group(1) == "true", "endpoint": m.group(2)}


def file_stats(tdir, slug):
    path = os.path.join(tdir, f"{slug}.xlsx")
    n, funcs = 0, set()
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith("xl/worksheets/sheet"):
                x = z.read(name).decode("utf-8")
                n += len(re.findall(r"<f[ >/]", x))
                for f in re.findall(r"<f[^>]*>([^<]*)</f>", x):
                    funcs.update(re.findall(r"([A-Z][A-Z0-9.]*)\(", re.sub(r'"[^"]*"', "", html.unescape(f))))
    return {"formulas": n, "functions": sorted(funcs), "bytes": os.path.getsize(path), "mtime": os.path.getmtime(path)}


def mb(b):
    return f"{b / 1_000_000:.1f} MB"


# ---------------------------------------------------------------- images
def sync_hero_images(site, prev_src):
    """Gallery images for both editions, with the empty rows of the Payment Log cropped away."""
    from PIL import Image
    out = {}
    for ed, slug in (("us", US), ("ca", CA)):
        d = os.path.join(site, "previews", "hero", ed)
        os.makedirs(d, exist_ok=True)
        jobs = [("hero", os.path.join(prev_src, "catalog", f"{slug}.png"), None)]
        jobs += [(k, os.path.join(prev_src, "sheets", slug, f"{stem}.png"), crop) for k, _, stem, crop, _ in GALLERY]
        for key, src, crop in jobs:
            if not os.path.exists(src):
                raise SystemExit(f"[sync] FAIL: hero image source missing: {src}")
            dst = os.path.join(d, f"{key}.webp")
            if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
                im = Image.open(src).convert("RGB")
                if crop and im.height > crop:
                    im = im.crop((0, 0, im.width, crop))
                if im.width > 1400:
                    im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
                im.save(dst, "WEBP", quality=84, method=5)
            with Image.open(dst) as im:
                out[(ed, key)] = im.size
    return out


# ---------------------------------------------------------------- shared blocks
def buy_block(S, slug, price, fid, *, etsy=None, edition=False, live=False, note=True, compact=False):
    """Primary buy button wired to OS_CHECKOUT; while checkout is off it opens the notify form."""
    E = S.E
    live_label = f"Buy — {price}"
    attrs = f' data-edition-buy' if edition else ""
    form = S.notify_form(f"{fid}-nf", slug, "Get one email when checkout opens",
                         "We will send one message when the tracker can be bought here.",
                         done="Thank you. We will email you once, when checkout opens.", button="Notify me")
    form = form.replace('<form class="notify"', '<form class="notify"' + (' data-edition-slug' if edition else "")
                        + ' data-closed-note="Email sign-up opens shortly. Checkout opens on this page this week."', 1)
    etsy_html = (f'<a class="link-arrow secondary" href="{E(etsy)}" rel="noopener">Also on Etsy <span aria-hidden="true">↗</span></a>'
                 if etsy else "")
    return (f'<div class="hero-buy{" compact" if compact else ""}" data-checkout>'
            f'<div class="hero-buy-row"><button class="btn btn-buy{"" if live else " is-waiting"}" type="button" data-checkout-buy data-slug="{E(slug)}"{attrs} '
            f'data-label-live="{E(live_label)}"><span data-checkout-label>{E(live_label if live else WAIT_LABEL)}</span>'
            f'<span class="arrow" aria-hidden="true">&rarr;</span></button>{etsy_html}</div>'
            f'<p class="fine checkout-note" data-checkout-note role="status" aria-live="polite"></p>'
            f'<div class="checkout-notify" id="{fid}-panel" data-checkout-notify hidden>{form}</div></div>')


def hero_items(by_slug):
    return by_slug[US], by_slug[CA], by_slug[KIT]


# ---------------------------------------------------------------- landing page
def landing_page(S, ctx, imgs_hero, tdir):
    E, EN, money = S.E, S.EN, S.money
    by_slug = ctx["by_slug"]
    us, ca, kit = hero_items(by_slug)
    cfg = ctx["checkout"]
    price = money(us["price_usd"])
    if us["price_usd"] != ca["price_usd"]:
        raise SystemExit("[sync] FAIL: the two tracker editions have different prices; the landing page shows one price")
    st = {s: file_stats(tdir, s) for s in TRACKERS}
    nfunc = len(set(st[US]["functions"]) | set(st[CA]["functions"]))
    nform = st[US]["formulas"]
    size = mb(max(st[US]["bytes"], st[CA]["bytes"]))
    # tests
    cases = [c for c in (ctx["tests_report"] or {}).get("results", []) if c["slug"] in TRACKERS]
    if not cases:
        raise SystemExit("[sync] FAIL: no worked examples for the Debt Payoff Tracker in engine/tests/results.json")
    nchk = sum(len(c["checks"]) for c in cases)
    nok = sum(1 for c in cases for k in c["checks"] if k["pass"])
    titles = CASE_TITLES if len(CASE_TITLES) == len(cases) else [S.clip(c["scenario"], 70) for c in cases]
    # error scan: valid only if the scan ran after the files were built
    v = ctx["verify_report"] or {}
    scan = ""
    if v and datetime.datetime.fromisoformat(v["run_at"]).timestamp() > max(st[s]["mtime"] for s in TRACKERS) \
            and not any(s in str(v.get("issues", [])) for s in TRACKERS):
        scan = f"Recalculated and scanned on {v['run_day']}: 0 formula errors in either edition."
    tdate = ctx["test_date"]

    etsy_us = us.get("etsy_url")
    hero_buy = buy_block(S, US, price, "hb", etsy=etsy_us, edition=True, live=cfg["enabled"])
    close_buy = buy_block(S, US, price, "cb", etsy=etsy_us, edition=True, live=cfg["enabled"])

    def img(ed, key, alt, lazy=True, cls=""):
        w, h = imgs_hero[(ed, key)]
        return (f'<img{cls} src="/previews/hero/{ed}/{key}.webp" width="{w}" height="{h}" alt="{E(alt)}"'
                + (' loading="lazy"' if lazy else ' fetchpriority="high"') + ' decoding="async">')

    hero_imgs = "".join(
        f'<button type="button" class="zoom" data-zoom data-edition="{ed}"{" hidden" if ed == "ca" else ""} aria-label="Open the Dashboard full size">'
        + img(ed, "hero", f"The Dashboard sheet of the {EDITIONS[ed]['name']}, rendered from the shipped file with its sample household",
              lazy=ed == "ca") + "</button>" for ed in ("us", "ca"))

    switch = ('<fieldset class="segmented edition-switch" data-edition-switch><legend>Edition</legend>'
              + "".join(f'<label><input type="radio" name="edition" value="{ed}"{" checked" if ed == "us" else ""}>'
                        f'<span>{E(EDITIONS[ed]["short"])}</span></label>' for ed in ("us", "ca"))
              + "</fieldset>")

    proof = [
        (f"{nok} of {nchk}", f"checks match in {len(cases)} worked examples, run {tdate}", "#tested"),
        (f"{nform:,}", f"formulas per file; {nfunc} functions, every one in Excel 2016 and Google Sheets", "#compat"),
        ("30 debts", "1,500 payment rows, 360 months of plan", "#inside"),
        (price, "once, for one edition. No subscription, no bank login", "#buy"),
    ]
    proof_html = "".join(f'<li><a href="{h}"><span class="pv num">{E(n)}</span><span class="pl">{E(t)}</span></a></li>' for n, t, h in proof)

    tabs = "".join(f'<li><button type="button" class="g-tab{" is-on" if i == 0 else ""}" data-tab="{k}" aria-pressed="{"true" if i == 0 else "false"}">'
                   f'<span class="g-n num">{i + 1:02d}</span>{E(name)}</button></li>' for i, (k, name, _, _, _) in enumerate(GALLERY))
    panels = ""
    for i, (k, name, _, _, cap) in enumerate(GALLERY):
        shots = "".join(f'<button type="button" class="zoom" data-zoom data-edition="{ed}"{" hidden" if ed == "ca" else ""} '
                        f'aria-label="Open the {E(name)} sheet full size">'
                        + img(ed, k, f"The {name} sheet of the {EDITIONS[ed]['name']}, rendered from the shipped file with its sample household")
                        + "</button>" for ed in ("us", "ca"))
        panels += (f'<figure class="g-panel" data-panel="{k}"{"" if i == 0 else " hidden"}>'
                   f'<div class="g-frame">{shots}</div><figcaption><strong>{E(name)}.</strong> {E(cap)}</figcaption></figure>')

    fixes = "".join(f'<li class="reveal"><p class="fx-was">{E(a)}</p><span class="fx-arrow" aria-hidden="true">&rarr;</span>'
                    f'<div class="fx-now"><p class="fx-k">{E(k)}</p><p>{E(b.format(nfunc=nfunc))}</p></div></li>' for a, k, b in FIXES)

    def ed_card(ed):
        x = EDITIONS[ed]
        return (f'<div class="ed-card" id="{"canada" if ed == "ca" else "general"}"><p class="eyebrow">{E(x["short"])}</p><h3>{E(x["name"])}</h3>'
                f'<p class="ed-lede">{E(x["lede"])}</p><ul class="ed-list">'
                + "".join(f"<li>{S.CHECK}<span>{E(t)}</span></li>" for t in x["items"])
                + f'</ul><p class="ed-foot"><button type="button" class="btn btn-ghost btn-sm" data-pick-edition="{ed}">'
                  f'Choose the {E(x["short"])} edition</button></p></div>')

    steps = [("Clear the sample", "Each input sheet shows a one-line instruction to select the sample block and press Delete. "
                                  "A cleared file shows “—” in place of dates and no errors."),
             ("List your debts and pick a plan", "Balance, APR, minimum ($ or % of balance) and due day for each debt. Then "
                                                 "Snowball, Avalanche or your own order, and the extra you can add."),
             ("Pay, then mark or log", "Paid exactly what the plan said? Mark the month Y. Paid something else? Add a row "
                                       "to the Payment Log with the date and amount."),
             ("Check in once a month", "The Dashboard shows the debt-free date from what you paid. After a gap, type "
                                       "today’s balances into Statement Checks and carry on.")]
    steps_html = "".join(f'<li class="reveal"><span class="st-n num">{i + 1}</span><h3>{E(t)}</h3><p>{E(d)}</p></li>'
                         for i, (t, d) in enumerate(steps))

    rows = "".join(
        f'<tr><th scope="row"><a href="#{E(c["id"])}">{E(titles[i])}</a></th>'
        f'<td>{"Canada" if c["slug"] == CA else "General"}</td><td class="num">{len(c["checks"])}</td>'
        f'<td class="{"ok" if c["pass"] else "bad"}">{"✓ all match" if c["pass"] else "✗ see below"}</td></tr>'
        for i, c in enumerate(cases))
    test_summary = ('<div class="checks test-summary" tabindex="0" role="region" aria-label="Worked examples for the Debt Payoff Tracker">'
                    f'<table><caption>{len(cases)} worked examples, {nchk} checks, run {E(tdate)}</caption><thead><tr>'
                    '<th scope="col">Case</th><th scope="col">Edition</th><th scope="col" class="num">Checks</th><th scope="col">Result</th>'
                    f'</tr></thead><tbody>{rows}</tbody></table></div>')
    test_details = "".join(
        f'<details class="test-case" id="{E(c["id"])}"><summary><span class="h3">{i + 1}. {E(titles[i])}</span>'
        f'<span class="tc-n">{len(c["checks"])} checks · {"all match" if c["pass"] else "some differ"}</span></summary>'
        f'<p class="scenario">{E(c["scenario"])}</p>{S.test_table(c)}</details>' for i, c in enumerate(cases))

    comps = [by_slug[c] for c in kit["components"]]
    total = round(sum(c["price_usd"] or 0 for c in comps), 2)
    kit_price = money(kit["price_usd"])
    kit_rows = "".join(f'<li><a href="{E(S.href(c))}">{EN(c["name"])}{" (General edition)" if c["slug"] == US else ""}</a>'
                       f'<span class="num">{money(c["price_usd"])}</span></li>' for c in comps)
    kit_imgs = "".join(f'<li><img src="/previews/cards/{E(c["slug"])}.webp" alt="{E(c["name"])}" width="720" height="540" loading="lazy" decoding="async"></li>'
                       for c in comps)
    kit_buy = buy_block(S, KIT, kit_price, "kb", etsy=kit.get("etsy_url"), live=cfg["enabled"], compact=True)

    faqs = [
        ("Which edition should I choose?",
         "The Canada edition if your debts are in Canadian dollars or include a line of credit, HELOC, CRA balance or a "
         "Canadian mortgage: it has those debt types, semi-annual mortgage compounding and “paycheque” labels. Everyone "
         "else: the General edition. Both have the same sheets and the same engine, and cost the same."),
        ("Which versions of Excel does it work in?",
         f"Excel 2016 or later on Windows and Mac, including Microsoft 365. The file uses {nfunc} functions, all available since "
         "Excel 2007 and in Google Sheets, with no macros, no dynamic arrays and no external links."),
        ("Does it work in Google Sheets?",
         f"Yes. In Google Sheets choose File, then Import, then Upload the .xlsx. The file is about {size} with {nform:,} "
         "formulas, so the first import can take a minute; after that, a new payment recalculates in a few seconds. "
         "Apple Numbers is not supported."),
        ("Can I log payments on my phone?",
         "The Payment Log has four input columns sized for a phone screen, and “Paid?” uses a Y dropdown because "
         "checkboxes misbehave in the mobile apps. Setting up your debts is easier on a computer."),
        ("Does it connect to my bank?",
         "No. You type each payment or mark a month Y. Nothing leaves your file: no login, no account, no sync."),
        ("What if I stop using it for a few weeks?",
         "Open Statement Checks and type today’s balance for each debt. The sheet shows the difference, uses your number "
         "from then on, and the debt-free date updates. Missed payments are not counted twice."),
        ("How many debts does it handle?",
         "30 debts, 1,500 payment-log rows, 60 lump sums, 200 statement checks and 100 rate changes. The plan runs 360 months."),
        ("Is it a subscription?",
         f"No. {price} once for one edition, or {kit_price} for the Debt-Free Kit. When we fix a formula, every buyer gets the corrected file."),
        ("How do I get the file?",
         "Right after payment, the confirmation page shows your download link, and we email the same link to the address "
         "you give at checkout. Each link works for 30 days and for up to 10 downloads. After that, email us with your "
         "order number and we will send new links."),
        ("Is sales tax included in the price?",
         f"The price is {price} USD (CA$26 for buyers in Canada). Checkout is run by Stripe's Managed Payments, with Link, "
         "a Stripe company, as the seller of record: it calculates and collects any applicable sales tax, such as GST/HST, "
         "US state sales tax or VAT, and issues your receipt."),
        ("What if it does not work for me?",
         "Write to hello@oakandscroll.com. We reply within two business days and send a corrected file; if we cannot fix "
         "it, we refund you in full. The full fix-it promise is on the refunds page."),
    ]
    faq_html = "".join(f'<details><summary>{E(q)}</summary><div class="answer"><p>{E(a)}</p></div></details>' for q, a in faqs)

    # JSON-LD: Product (two offers, one per edition), FAQPage, BreadcrumbList
    avail = "https://schema.org/InStock" if cfg["enabled"] else "https://schema.org/PreOrder"
    product = {"@type": "Product", "name": "Debt Payoff Tracker — Plan + Payment Log",
               "description": ("Excel and Google Sheets tracker for up to 30 debts: plan with Snowball, Avalanche or your own "
                               "order, log every payment, and see the debt-free date worked out from what you paid. "
                               "General (US) and Canada editions."),
               "sku": US, "url": S.ORIGIN + LANDING, "image": f"{S.ORIGIN}/previews/hero/us/hero.webp",
               "brand": {"@type": "Brand", "name": "Oak & Scroll"}, "category": "Debt payoff spreadsheet",
               "offers": [{"@type": "Offer", "name": EDITIONS[ed]["name"], "sku": EDITIONS[ed]["slug"],
                           "price": f'{by_slug[EDITIONS[ed]["slug"]]["price_usd"]:.2f}', "priceCurrency": "USD",
                           "availability": avail, "url": S.ORIGIN + LANDING + ("?edition=canada" if ed == "ca" else ""),
                           "seller": {"@type": "Organization", "name": "Oak & Scroll", "url": S.ORIGIN + "/"}}
                          for ed in ("us", "ca")]}
    ld = {"@context": "https://schema.org", "@graph": [
        product,
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Templates", "item": S.ORIGIN + "/templates.html"},
            {"@type": "ListItem", "position": 2, "name": "Debt Freedom", "item": S.ORIGIN + "/collections/debt-freedom/"},
            {"@type": "ListItem", "position": 3, "name": "Debt Payoff Tracker", "item": S.ORIGIN + LANDING}]}]}
    title = "Debt Payoff Tracker for Excel & Google Sheets | Oak & Scroll"
    desc = (f"Track up to 30 debts: log every payment, compare plan and actual, and see your debt-free date from what you paid. "
            f"Snowball, avalanche or your own order. {price}, one-time.")
    og = f"{S.ORIGIN}/previews/og/{US}.jpg" if US in ctx["imgs"]["og"] else None
    extra = (f'<meta property="product:price:amount" content="{us["price_usd"]:.2f}">\n<meta property="product:price:currency" content="USD">\n'
             '<link rel="preload" as="image" href="/previews/hero/us/hero.webp" fetchpriority="high">\n'
             '<link rel="stylesheet" href="/assets/css/tracker-page.css">')
    h = S.head(title, desc, LANDING, "product", og, ld, extra, scripts=("site", "checkout", "landing"))

    limits = "".join(f"<li>{E(x)}</li>" for x in LIMITS)
    main = f'''<main id="main" class="lp">
  <nav class="crumbs wrap" aria-label="Breadcrumb"><ol><li><a href="/templates.html">Templates</a></li><li><a href="/collections/debt-freedom/">Debt Freedom</a></li><li aria-current="page">Debt Payoff Tracker</li></ol></nav>

  <section class="lp-hero" aria-labelledby="lp-title">
    <div class="wrap lp-hero-grid">
      <div class="lp-hero-copy">
        <p class="eyebrow">Debt Payoff Tracker · Plan + Payment Log</p>
        <h1 id="lp-title" class="display-l">Your projected debt-free date, <em>from what you actually pay.</em></h1>
        <p class="lede">List up to 30 debts and pick Snowball, Avalanche or your own order. Log each payment, or mark a month Y when you paid exactly the plan. The Dashboard projects your debt-free date from the balances your payments leave and shows it next to the planned date, so you can see if you are ahead or behind.</p>
        <div class="lp-pick">
          {switch}
          <p class="lp-price"><span class="amount num" data-local="tracker">{price}</span><span class="cur"><span data-local-cur>USD</span>, one-time · <span data-edition-name>General edition (US)</span> · Excel 2016+ and Google Sheets</span></p>
        </div>
        <div id="buy">{hero_buy}</div>
        <ul class="lp-trust fine">
          <li>Secure checkout by Stripe</li>
          <li><a href="#walkthrough">Watch the 2-minute walkthrough</a></li>
        </ul>
        <dl class="lp-facts" aria-label="Before you buy">
          <div><dt>Works in</dt><dd>Excel 2016 or later (Windows and Mac) and Google Sheets. Apple Numbers is not supported. <a href="#compat">Compatibility</a></dd></div>
          <div><dt>Delivery</dt><dd>One .xlsx file of about {E(size)}. Download links appear on the confirmation page after payment, and the same links are emailed to you. Each link works for 30 days, up to 10 downloads. <a href="/terms.html#delivery">Delivery terms</a></dd></div>
          <div><dt>Price</dt><dd><span class="num">{price}</span> USD, one-time, for one edition. Visitors in Canada are charged CA$26. Elsewhere, checkout may show the price converted to your currency. <a href="/terms.html#payment">Prices and payment</a></dd></div>
          <div><dt>Tax</dt><dd>Applicable sales tax (for example GST/HST, US state sales tax or VAT) is calculated at checkout by Link, a Stripe company and the seller of record.</dd></div>
          <div><dt>Help and refunds</dt><dd>Email <a href="mailto:hello@oakandscroll.com">hello@oakandscroll.com</a>; we reply within two business days. If the file gives a wrong result, will not open, or is missing a sheet, we send a corrected file, or refund you in full if we cannot fix it. <a href="/refunds.html">Refunds and fix-it promise</a></dd></div>
        </dl>
      </div>
      <figure class="lp-hero-visual">
        <div class="lp-window"><div class="lp-window-bar" aria-hidden="true"><span></span><span></span><span></span><em>Dashboard</em></div>{hero_imgs}</div>
        <figcaption class="fine">The Dashboard, rendered from the shipped file with its sample household. Select to enlarge.</figcaption>
      </figure>
    </div>
    <div class="wrap"><ul class="lp-proof">{proof_html}</ul></div>
  </section>

  <section class="lp-demo" id="example" aria-labelledby="lp-demo-title">
    <div class="wrap lp-demo-grid">
      <div class="lp-demo-copy">
        <p class="eyebrow">Example · sample data</p>
        <h2 id="lp-demo-title" class="h3">One lump sum, and the date moves.</h2>
        <p id="lp-demo-cap" class="fine">In the Canada edition with its sample household, a fictitious CA$3,000 lump sum on the Visa is logged on the Payment Log. The projected debt-free date moves from May 2031 to February 2031, three months ahead of plan. Example only: your dates depend on your own debts and payments, and no outcome is guaranteed. 14 seconds, no sound.</p>
      </div>
      <figure class="lp-demo-media">
        <video controls preload="none" playsinline muted width="1920" height="1070" poster="/media/debt-payoff-tracker-lump-sum-example-ca-poster.jpg" aria-describedby="lp-demo-cap">
          <source src="/media/debt-payoff-tracker-lump-sum-example-ca.mp4" type="video/mp4">
          <a href="/media/debt-payoff-tracker-lump-sum-example-ca.mp4">Download the example video (MP4, 0.3 MB)</a>
        </video>
      </figure>
    </div>
  </section>

  <section class="lp-video" id="walkthrough" aria-labelledby="lp-video-title">
    <div class="wrap">
      <h2 id="lp-video-title" class="display-m">See it work. <em>Two minutes, with sound.</em></h2>
      <video controls preload="none" playsinline width="1280" height="720" poster="/media/debt-payoff-tracker-walkthrough-poster.jpg">
        <source src="/media/debt-payoff-tracker-walkthrough-720p.mp4" type="video/mp4">
        <a href="/media/debt-payoff-tracker-walkthrough-720p.mp4">Download the walkthrough video (MP4, 10 MB)</a>
      </video>
      <p class="fine">A narrated walkthrough of the file you download, recorded from the shipped workbook with its sample household.</p>
    </div>
  </section>

  <section class="section lp-gallery" id="inside" aria-labelledby="g-title">
    <div class="wrap">
      <div class="section-head">
        <div><p class="eyebrow">Inside the file</p><h2 id="g-title" class="display-m">Five sheets do the work.</h2></div>
        <p class="lede">Eleven sheets in all, including Start Here, Debts, Lump Sums, Statement Checks, Rate Changes and an editable Lists sheet. Every image is the real file, rendered with its sample data.</p>
      </div>
      <ul class="g-tabs" aria-label="Choose a sheet">{tabs}</ul>
      {panels}
    </div>
  </section>

  <section class="section band-paper2 lp-fixes" aria-labelledby="fx-title">
    <div class="wrap">
      <div class="section-head">
        <div><p class="eyebrow">From buyer reviews and forum threads</p><h2 id="fx-title" class="display-m">What other trackers get wrong, and what this one does.</h2></div>
        <p class="lede">We read app-store reviews, template reviews and debt-payoff threads before building it. Each complaint below comes from those reviews and threads; each answer is a sheet or a column in the file.</p>
      </div>
      <ol class="fx-list">{fixes}</ol>
    </div>
  </section>

  <section class="section lp-editions" id="editions" aria-labelledby="ed-title">
    <div class="wrap">
      <div class="section-head">
        <div><p class="eyebrow">Two editions, one engine</p><h2 id="ed-title" class="display-m">General (US) or Canada.</h2></div>
        <p class="lede">Same eleven sheets, same price, same tests. Pick the one that matches your debts and your currency.</p>
      </div>
      <div class="ed-common"><h3 class="h3">In both</h3><ul>{"".join(f"<li>{S.CHECK}<span>{E(t)}</span></li>" for t in COMMON)}</ul></div>
      <div class="ed-grid">{ed_card("us")}{ed_card("ca")}</div>
    </div>
  </section>

  <section class="section band-ink lp-steps" aria-labelledby="st-title">
    <div class="wrap">
      <div class="section-head"><div><p class="eyebrow">From the Start Here sheet</p><h2 id="st-title" class="display-m">Four steps, then once a month.</h2></div>
      <p class="lede">The file opens with a sample household filled in, so you can see every sheet working before you type a number.</p></div>
      <ol class="st-list">{steps_html}</ol>
    </div>
  </section>

  <section class="section lp-tested" id="tested" aria-labelledby="t-title">
    <div class="wrap lp-tested-grid">
      <div class="lp-tested-copy">
        <p class="eyebrow">Tested, and published</p>
        <h2 id="t-title" class="display-m">{len(cases)} worked examples. {nok} of {nchk} checks match.</h2>
        <p>For each case a script clears the sample, types a small scenario into a copy of the shipped file, recalculates it in LibreOffice and compares named cells with answers worked out separately: by hand arithmetic, a closed form such as PMT, or a month-by-month model written from the rules. Nothing is read back from a workbook to build an expected value.</p>
        <p class="fine">{E(scan)} <a href="/testing.html">How we test every template</a>.</p>
      </div>
      <div class="lp-tested-table">{test_summary}</div>
    </div>
    <div class="wrap lp-cases">{test_details}</div>
  </section>

  <section class="section band-paper2 lp-compat" id="compat" aria-labelledby="c-title">
    <div class="wrap lp-compat-grid">
      <div><p class="eyebrow">Compatibility</p><h2 id="c-title" class="display-m">Opens where you keep your money files.</h2></div>
      <dl class="compat-list">
        <div><dt>Excel</dt><dd>Excel 2016 or later on Windows and Mac, including Microsoft 365. No macros, no dynamic arrays, no external links.</dd></div>
        <div><dt>Google Sheets</dt><dd>File, then Import, then Upload. The first import of a {E(size)} file with {nform:,} formulas can take a minute; after that a new payment recalculates in seconds.</dd></div>
        <div><dt>Phone</dt><dd>The Payment Log has four input columns, and “Paid?” is a Y dropdown that works in the mobile apps. Set up your debts on a computer.</dd></div>
        <div><dt>File</dt><dd>One .xlsx of about {E(size)}, eleven sheets, {nfunc} functions. Apple Numbers is not supported.</dd></div>
        <div><dt>Privacy</dt><dd>No bank login, no account and no subscription. The file stays on your device or in your own cloud storage.</dd></div>
      </dl>
      <div class="compat-limits"><h3 class="h3">What it does not do</h3><ul>{limits}</ul></div>
    </div>
  </section>

  <section class="section lp-kit" aria-labelledby="k-title">
    <div class="wrap lp-kit-grid">
      <div class="lp-kit-copy">
        <p class="eyebrow">Debt-Free Kit</p>
        <h2 id="k-title" class="display-m">The tracker, plus the three sheets that keep it on track.</h2>
        <p class="lede">A credit card payoff calculator for a single card, a sinking funds tracker for the irregular costs that end up on a card, and a biweekly paycheck budget that assigns each bill to the paycheck before its due date.</p>
        <ul class="bundle-list">{kit_rows}</ul>
        <p class="bundle-save">Bought one by one: <span class="num">{money(total)}</span>. As the kit: <span class="num">{kit_price}</span>. Difference: <strong class="num">{money(round(total - kit["price_usd"], 2))}</strong>.</p>
        <p class="fine">The kit includes the General (US) edition of the tracker. <a href="/templates/{KIT}/">Kit details and contents</a>. Debts in Canadian dollars? The <a href="/templates/debt-free-kit-canada/">Canada edition of the kit</a> has the Canada tracker and Canadian companions, also {kit_price}.</p>
        <div class="lp-kit-buy"><p class="lp-price"><span class="amount num" data-local="kit">{kit_price}</span><span class="cur"><span data-local-cur>USD</span>, one-time · 4 templates and a contents workbook in one .zip</span></p>{kit_buy}</div>
      </div>
      <figure class="lp-kit-visual"><ul class="kit-stack">{kit_imgs}</ul><figcaption class="fine">The four templates in the kit, each rendered from its file.</figcaption></figure>
    </div>
  </section>

  <section class="section band-paper2" id="faq" aria-labelledby="faq-title">
    <div class="wrap grid-12">
      <div class="faq-head"><p class="eyebrow">Before you buy</p><h2 id="faq-title" class="display-m">Questions.</h2></div>
      <div class="faq">{faq_html}</div>
    </div>
  </section>

  <section class="section band-ink lp-close" aria-labelledby="cl-title">
    <div class="wrap lp-close-grid">
      <div><h2 id="cl-title" class="display-l">See the date move <em>each time you pay.</em></h2>
      <p class="lede"><span data-local="tracker">{price}</span> once. Excel 2016+ and Google Sheets. General (US) and Canada editions.</p></div>
      <div class="lp-close-buy">{close_buy}<p class="fine">{PROMISE}</p></div>
    </div>
  </section>

  <div class="buybar" data-buybar inert>
    <div class="wrap"><span class="buybar-name">Debt Payoff Tracker <span class="num" data-local="tracker">{price}</span></span><a class="btn btn-sm" href="#buy">{"Buy — <span data-local=\"tracker\">" + price + "</span>" if cfg["enabled"] else "Get notified"}</a></div>
  </div>
  <dialog class="lightbox" data-lightbox aria-label="Worksheet, full size"><form method="dialog"><button class="btn btn-sm lb-close" type="submit">Close</button></form><img alt="" data-lightbox-img></dialog>
</main>'''
    out = S.page(LANDING, h, main)
    # The Etsy shop (oakandscrollstudio) has no active listings, so this page does not link to it.
    # Other pages keep the shared footer as it is; catalog/etsy_urls.json gets a listing URL once one is live.
    out, n_etsy = re.subn(r'\s*<li><a href="https://www\.etsy\.com/shop/[^"]*"[^>]*>Etsy shop</a></li>', "", out)
    if n_etsy != 1:
        raise SystemExit(f"[sync] FAIL: expected one footer Etsy shop link on the tracker page, found {n_etsy}")
    lint_copy(out, "debt-payoff-tracker landing page")
    return out


# ---------------------------------------------------------------- home band, hub pin, successor note
def home_band(S, ctx, imgs_hero):
    E, money = S.E, S.money
    us, ca, kit = hero_items(ctx["by_slug"])
    price = money(us["price_usd"])
    w, h = imgs_hero[("us", "hero")]
    cases = [c for c in (ctx["tests_report"] or {}).get("results", []) if c["slug"] in TRACKERS]
    nchk = sum(len(c["checks"]) for c in cases)
    nok = sum(1 for c in cases for k in c["checks"] if k["pass"])
    out = (f'<section class="home-hero-product" aria-labelledby="hp-title"><div class="wrap hp-grid">'
           f'<div class="hp-copy"><p class="eyebrow">New · Debt Payoff Tracker</p>'
           f'<h2 id="hp-title" class="display-m">Paying off several debts? Log what you paid, and see the real debt-free date.</h2>'
           f'<p>Up to 30 debts, Snowball, Avalanche or your own order, lump sums, 0% promos and a payment log. '
           f'General (US) and Canada editions. {len(cases)} worked examples, {nok} of {nchk} checks match.</p>'
           f'<div class="hp-actions"><a class="btn" href="{LANDING}">See the tracker, {price} <span class="arrow" aria-hidden="true">&rarr;</span></a>'
           f'<a class="link-arrow" href="{LANDING}?edition=canada">Canada edition <span class="arrow" aria-hidden="true">&rarr;</span></a></div></div>'
           f'<a class="hp-visual" href="{LANDING}" tabindex="-1" aria-hidden="true"><img src="/previews/hero/us/hero.webp" alt="" width="{w}" height="{h}" loading="lazy" decoding="async"></a>'
           f'</div></section>')
    lint_copy(out, "home band")
    return out


def hub_pin(S, ctx, imgs_hero):
    E, money = S.E, S.money
    us, ca, kit = hero_items(ctx["by_slug"])
    w, h = imgs_hero[("us", "hero")]
    return (f'<section class="hub-pin" aria-labelledby="pin-title"><a class="pin-card" href="{LANDING}">'
            f'<div class="pin-img"><img src="/previews/hero/us/hero.webp" alt="" width="{w}" height="{h}" loading="lazy" decoding="async"></div>'
            f'<div class="pin-copy"><p class="eyebrow">Start here · New</p><h2 id="pin-title" class="h3">Debt Payoff Tracker — Plan + Payment Log</h2>'
            f'<p>Plan up to 30 debts and log every payment; balances, due status and the debt-free date come from what you paid. '
            f'General (US) and Canada editions, {money(us["price_usd"])}. The Debt-Free Kit adds three companion templates for {money(kit["price_usd"])}.</p>'
            f'<span class="link-arrow">See the tracker <span class="arrow" aria-hidden="true">&rarr;</span></span></div></a></section>')


def successor_note(S, by_slug, slug):
    succ = SUCCESSORS.get(slug)
    if not succ:
        return ""
    s = by_slug[succ]
    return (f'<p class="pnote successor"><strong>Newer version:</strong> the <a href="{LANDING}">{S.EN(s["name"])}</a> '
            f'({S.money(s["price_usd"])}) adds a payment log, plan vs actual, lump sums, 0% promo dates and room for 30 debts, '
            f'and has a Canada edition. This planner stays available as it is.</p>')


# ---------------------------------------------------------------- copy lint (the owner's voice rules)
BANNED = [r"\bit[’']s not\b[^.]*\bit[’']s\b", r"\bthis is not\b[^.]*[—–-]\s*it is\b", r"[—–]\s*not\b",
          r"\b(revolutionary|game[- ]changing|powerful|seamless|effortless|ultimate|amazing|best-in-class|cutting-edge|stunning)\b",
          r"\bmost[- ]requested\b"]


def lint_copy(out, where):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", out, flags=re.S)
    t = html.unescape(t)
    hits = [m.group(0) for rx in BANNED for m in re.finditer(rx, t, flags=re.I)]
    # "X, not Y" diads
    hits += [m.group(0) for m in re.finditer(r"\b\w+, not \w+", t)]
    if hits:
        raise SystemExit(f"[sync] FAIL: copy rules in {where}: {hits[:5]}")
