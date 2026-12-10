#!/usr/bin/env python3
"""Build the catalog-driven parts of the static site.

Reads (defaults, relative to this repo):
  ../../catalog/portfolio1000.json   full portfolio (list, or {"items"|"templates"|"portfolio": [...]})
  ../../catalog/collections.json     collections - optional
  ../../templates/previews/*.png     real sheet renders from the template engine - optional
Writes:
  ../data/catalog.json               {"generated", "count", "items": [slim records]}  (read by the library JS)
  ../data/collections.json           [{slug, name, summary, question}]
  ../previews/<slug>.png             copied from templates/previews/ when present
  ../previews/manifest.json          slugs that have a real PNG (others use generated SVG art)
  ../templates/<slug>/index.html     one static, indexable product page per template
  ../collections/<slug>/index.html   one static landing page per collection, plus region hubs
  ../sitemap.xml                     static pages + collections + every template URL
  and refreshes the no-JS fallbacks in index.html / templates.html / collections.html.

Slim record schema (what the site JS reads):
  {rank, slug, name, collection, archetype, summary, region, price_usd, sheets[]}
  optional: v (calculator type, picks the preview layout), cats[] (labels for the preview art),
            components[] (bundle contents), etsy_url (Etsy listing; else ETSY_SHOP_URL), gsheet_copy_url

Data clean-up applied here (source catalog is left untouched):
  * Region is one axis, topic is the other: items filed under the "canada" / "usa"
    collections are re-filed into a topical collection (see REGION_REMAP); the region
    stays on the item and gets its own hub page (/collections/canada/, /collections/united-states/).
  * Summary casing (Canadian, RDSP, CPP, EI, CE, OT, FIRE, US) and duplicate summaries
    (made distinct with the catalog's own audience line).

Preview art is drawn by assets/js/art.js. This script runs it through Node so the static
pages carry the same SVG the browser would draw. If Node is missing, pages fall back to
client-side art.

Usage:
  python3 scripts/sync_catalog.py [--src DIR] [--dry-run]
"""
import argparse, datetime, html, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SITE, ".."))
DEFAULT_SRC = os.path.join(ROOT, "catalog")
ENGINE_PREVIEWS = os.path.join(ROOT, "templates", "previews")
ORIGIN = "https://oakandscroll.com"
# Sales happen on Etsy. Items with an etsy_url in the catalog link to their listing; the rest link to the shop.
# TODO(etsy): confirm the shop URL and fill etsy_url per template in the catalog.
ETSY_SHOP_URL = "https://www.etsy.com/shop/oakandscrollstudio"
sys.path.insert(0, HERE)
import partials  # noqa: E402

ALIASES = {
    "slug": ["slug", "id", "handle"],
    "name": ["name", "title", "product_name"],
    "collection": ["collection", "collection_slug", "category", "family"],
    "archetype": ["archetype", "type", "kind", "format"],
    "summary": ["summary", "short_description", "description", "tagline"],
    "region": ["region", "locale", "market", "country"],
    "price_usd": ["price_usd", "price", "usd", "list_price"],
    "sheets": ["sheets", "tabs", "worksheets", "sheet_names"],
    "rank": ["rank", "priority", "order"],
}
PASS_THROUGH = ["gsheet_copy_url", "etsy_url"]

ARCH_LABEL = {"budget": "Budget", "calculator": "Calculator", "event_budget": "Event budget", "savings_goal": "Savings goal",
              "planner": "Planner", "business_side": "Side business", "tracker": "Tracker", "debt": "Debt payoff",
              "investment": "Investments", "net_worth": "Net worth"}
REGION_LABEL = {"ALL": "Works anywhere", "CA": "Canada", "US": "United States"}

# Topic collection for items the source catalog files under a country.
REGION_COLLECTIONS = {"canada", "usa"}
ARCH_TO_COLLECTION = {"budget": "households", "event_budget": "life-events", "investment": "wealth-investing",
                      "net_worth": "wealth-investing", "debt": "debt-freedom", "tracker": "foundations",
                      "planner": "foundations", "savings_goal": "savings-goals", "business_side": "side-income"}
CALC_TO_COLLECTION = {"paycheck": "pay-and-tax", "tax_room": "pay-and-tax", "retirement_drawdown": "retirement",
                      "loan_compare": "debt-freedom", "amortization": "debt-freedom", "compound_growth": "wealth-investing",
                      "fire": "wealth-investing", "rent_vs_buy": "wealth-investing", "savings_rate": "savings-goals"}
EXTRA_COLLECTIONS = [{"slug": "pay-and-tax", "name": "Take-Home Pay & Tax",
                      "summary": "Paycheque, tax and contribution-room calculators for each province and state."}]
QUESTIONS = {
    "foundations": "Where does the money go each month?",
    "debt-freedom": "When will the debt be gone?",
    "savings-goals": "Will we have it when we need it?",
    "wealth-investing": "What are we worth, and is it growing?",
    "pay-and-tax": "What will actually land in the account?",
    "life-events": "What will the big day really cost?",
    "side-income": "Is the side work worth it after tax?",
    "households": "What does a budget look like for a home like ours?",
    "retirement": "Will the money last?",
    "bundles": "Can one file hold the whole picture?",
}
REGION_HUBS = [
    {"slug": "canada", "code": "CA", "name": "Built for Canada",
     "summary": "Templates built around TFSA, RRSP, FHSA, RESP, CPP/OAS, GST/HST and provincial tax, in CAD."},
    {"slug": "united-states", "code": "US", "name": "Built for the US",
     "summary": "Templates built around 401(k), IRA, HSA, 529, Social Security and state tax, in USD."},
]
CASING = [(r"\bcanadian\b", "Canadian"), (r"\brdsp\b", "RDSP"), (r"\bcpp\b", "CPP"), (r"\bei\b", "EI"),
          (r"\bce\b", "CE"), (r"\bot hours\b", "OT hours"), (r"\bfire\b", "FIRE"), (r"\bus (service|families)\b", r"US \1"),
          (r"\bpcs\b", "PCS"), (r"\be&o\b", "E&O"), (r"\bable account\b", "ABLE account")]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def pick(rec, key):
    for k in ALIASES[key]:
        if k in rec and rec[k] not in (None, ""):
            return rec[k]
    return None


def unwrap(data, keys):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in keys:
            if isinstance(data.get(k), list):
                return data[k]
    raise SystemExit(f"Unrecognised JSON shape; expected a list or one of {keys}")


def fix_summary(s):
    for pat, rep in CASING:
        s = re.sub(pat, rep, s)
    return s[:1].upper() + s[1:]


def art_labels(rec):
    p = rec.get("params") or {}
    a = rec.get("archetype")
    src = {"budget": p.get("categories"), "tracker": p.get("categories"), "savings_goal": p.get("goals"),
           "event_budget": p.get("line_items"), "net_worth": p.get("asset_classes")}.get(a)
    if isinstance(src, list) and src and all(isinstance(x, str) for x in src):
        return [x if len(x) <= 22 else x[:21] + "…" for x in src[:8]]
    return None


def slim(rec, i):
    slug = pick(rec, "slug") or (slugify(pick(rec, "name")) if pick(rec, "name") else None)
    name = pick(rec, "name")
    if not slug or not name:
        return None, None
    sheets = pick(rec, "sheets") or []
    if sheets and isinstance(sheets[0], dict):
        sheets = [s.get("name") or s.get("title") for s in sheets]
    price = pick(rec, "price_usd")
    try:
        price = round(float(str(price).replace("$", "")), 2) if price is not None else None
    except ValueError:
        price = None
    if price is not None and price == int(price):
        price = int(price)
    summary = fix_summary(str(pick(rec, "summary") or "").strip())
    if len(summary) > 280:
        summary = summary[:277].rsplit(" ", 1)[0] + "..."
    arch = str(pick(rec, "archetype") or "budget").strip()
    params = rec.get("params") or {}
    coll = slugify(pick(rec, "collection") or "uncategorised")
    if coll in REGION_COLLECTIONS:
        coll = CALC_TO_COLLECTION.get(params.get("calc_type")) if arch == "calculator" else ARCH_TO_COLLECTION.get(arch)
        coll = coll or "foundations"
    out = {
        "rank": int(pick(rec, "rank") or i + 1),
        "slug": slugify(slug),
        "name": str(name).strip(),
        "collection": coll,
        "archetype": arch,
        "summary": summary,
        "region": str(pick(rec, "region") or "ALL").strip().upper().replace("GLOBAL", "ALL"),
        "price_usd": price,
        "sheets": [str(s) for s in sheets if s],
    }
    if arch == "calculator" and params.get("calc_type"):
        out["v"] = params["calc_type"]
    cats = art_labels(rec)
    if cats:
        out["cats"] = cats
    if isinstance(params.get("bundle_of"), list):
        out["components"] = [slugify(s) for s in params["bundle_of"]]
    for k in PASS_THROUGH:
        if rec.get(k):
            out[k] = rec[k]
    extra = {k: rec.get(k) for k in ("inputs", "outputs", "audience") if rec.get(k)}
    return out, extra


# ---------------------------------------------------------------- previews

def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def sync_previews(known):
    """Copy real renders whose file name is a catalog slug from templates/previews/ (and its
    catalog/ subfolder) into site/previews/, then list them in the manifest. Returns {slug: (w, h)}."""
    d = os.path.join(SITE, "previews"); os.makedirs(d, exist_ok=True)
    copied = 0
    for src_dir in (ENGINE_PREVIEWS, os.path.join(ENGINE_PREVIEWS, "catalog")):
        if not os.path.isdir(src_dir):
            continue
        for f in os.listdir(src_dir):
            if f.endswith(".png") and f[:-4] in known:
                src, dst = os.path.join(src_dir, f), os.path.join(d, f)
                if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
                    shutil.copy2(src, dst); copied += 1
    pngs = {f[:-4]: png_size(os.path.join(d, f)) for f in os.listdir(d) if f.endswith(".png") and f[:-4] in known}
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"slugs": sorted(pngs)}, f)
    print(f"[sync] previews: copied {copied} new PNGs; manifest lists {len(pngs)}")
    return pngs


def render_art(items):
    node = shutil.which("node")
    if not node:
        print("[sync] node not found; static pages will draw preview art client-side")
        return {}
    keys = ("slug", "name", "archetype", "region", "sheets", "v", "cats")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump([{k: it[k] for k in keys if k in it} for it in items], tf)
    try:
        out = subprocess.run([node, os.path.join(HERE, "render_art.js"), tf.name], capture_output=True, text=True, check=True)
        return json.loads(out.stdout)
    finally:
        os.unlink(tf.name)


# ---------------------------------------------------------------- HTML helpers

E = lambda s: html.escape(str(s), quote=True)
FONT_CSS = "https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&amp;family=Inter+Tight:wght@400;500;600&amp;display=swap"


def money(n):
    if n is None:
        return ""
    return "Free" if n == 0 else ("$%s" % (int(n) if float(n).is_integer() else "%.2f" % n))


def head(title, desc, path, og_type="website", image=None, ld=None, extra="", robots=None):
    url = ORIGIN + path
    img = image or ORIGIN + "/assets/img/og.png"
    parts = [
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{E(title)}</title>",
        f'<meta name="description" content="{E(desc)}">',
        f'<link rel="canonical" href="{E(url)}">',
    ]
    if robots:
        parts.append(f'<meta name="robots" content="{robots}">')
    parts += [
        '<meta name="theme-color" content="#F6F2EA">',
        '<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">',
        '<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">',
        f'<meta property="og:type" content="{og_type}">',
        '<meta property="og:site_name" content="Oak &amp; Scroll">',
        f'<meta property="og:title" content="{E(title)}">',
        f'<meta property="og:description" content="{E(desc)}">',
        f'<meta property="og:url" content="{E(url)}">',
        f'<meta property="og:image" content="{E(img)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        f'<link rel="preload" as="style" href="{FONT_CSS}">',
        f'<link rel="stylesheet" href="{FONT_CSS}">',
        '<link rel="stylesheet" href="/assets/css/site.css">',
    ]
    if ld:
        parts.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")
    parts.append(extra)
    parts.append('<script src="/assets/js/art.js" defer></script>\n<script src="/assets/js/site.js" defer></script>')
    return "\n".join(p for p in parts if p) + "\n</head>\n<body>\n"


def page(rel, head_html, main_html):
    return (head_html + "<!-- @header -->\n" + partials.block("header", rel) + "\n<!-- /@header -->\n\n" +
            main_html + "\n\n<!-- @footer -->\n" + partials.block("footer", rel) + "\n<!-- /@footer -->\n</body>\n</html>\n")


def art_attr(it):
    keys = ("slug", "name", "archetype", "region", "sheets", "v", "cats")
    return E(json.dumps({k: it[k] for k in keys if k in it}, ensure_ascii=False, separators=(",", ":")))


def static_card(it, colname, pngs):
    region = f'<span class="chip">{E(REGION_LABEL[it["region"]])}</span>' if it["region"] in ("CA", "US") else ""
    if it["slug"] in pngs:
        pw, ph = pngs[it["slug"]]
        thumb = f'<img src="/previews/{E(it["slug"])}.png" alt="" width="{pw}" height="{ph}" loading="lazy" decoding="async">'
        attr = ""
    else:
        thumb, attr = "", f' data-art="{art_attr(it)}"'
    return (f'<a class="card" href="/templates/{E(it["slug"])}/">'
            f'<div class="thumb"{attr}>{thumb}{region}</div>'
            f'<div class="meta"><span>{E(colname)}</span><span>{len(it["sheets"])} sheets</span></div>'
            f'<h3>{E(it["name"])} <span class="arrow" aria-hidden="true">&rarr;</span></h3>'
            f'<p>{E(it["summary"])}</p>'
            f'<div class="meta"><span class="price">{money(it["price_usd"])}</span><span>Excel + Google Sheets</span></div></a>')


SHEET_NOTES = [
    (r"^start here$", "Instructions, the shading convention and a worked example"),
    (r"^(setup|settings)$", "Currency, start month, names and categories, set once"),
    (r"dashboard|overview|at a glance", "Charts and totals; calculated, no typing"),
    (r"summary|report|comparison|compare|results", "Calculated from your inputs; no typing"),
    (r"review", "Planned versus actual, with differences highlighted"),
    (r"schedule|amortization|projection|forecast|timeline", "Period-by-period figures generated from your inputs"),
    (r"calendar", "Each due date placed on the month it falls in"),
    (r"transactions|log|activity|entries|deposits|withdrawals|contributions|actuals|mileage|hours|sales|expenses|income", "One row per entry; date and amount in shaded cells"),
    (r"budget|plan|allocation", "Planned amounts by category in shaded cells"),
    (r"debts|loans|cards", "Balance, rate and minimum for each debt"),
    (r"funds|goals|challenge|envelopes", "One line per goal, with target, saved and progress"),
    (r"accounts|assets|liabilities|holdings|portfolio|dividends", "One line per account or holding, updated as values change"),
    (r"bills|subscriptions|vendors|guests|gifts|tasks|checklist", "A list you keep current; totals update as you go"),
    (r"inputs|assumptions|scenario", "The figures you change to test a scenario"),
    (r"year|annual|monthly|month", "Twelve months side by side, calculated"),
]


def sheet_note(name, is_bundle):
    n = name.strip().lower()
    for pat, note in SHEET_NOTES:
        if re.search(pat, n):
            return note
    return "Linked module that shares the Setup sheet" if is_bundle else "Shaded cells for your figures; the rest calculates"


COMPLEMENTS = {"budget": ["savings_goal", "debt", "tracker"], "debt": ["budget", "tracker", "net_worth"],
               "savings_goal": ["budget", "net_worth", "tracker"], "tracker": ["budget", "savings_goal", "planner"],
               "net_worth": ["investment", "debt", "budget"], "investment": ["net_worth", "calculator", "budget"],
               "calculator": ["budget", "savings_goal", "net_worth"], "event_budget": ["savings_goal", "tracker", "budget"],
               "planner": ["budget", "tracker", "savings_goal"], "business_side": ["tracker", "calculator", "budget"]}


def complements(it, by_arch):
    out, seen = [], {it["slug"]}
    for a in COMPLEMENTS.get(it["archetype"], ["budget", "savings_goal", "tracker"]):
        for cand in by_arch.get(a, []):
            if cand["slug"] in seen or cand["collection"] == "bundles":
                continue
            if it["region"] != "ALL" and cand["region"] not in ("ALL", it["region"]):
                continue
            if it["region"] == "ALL" and cand["region"] != "ALL":
                continue
            out.append(cand); seen.add(cand["slug"]); break
        if len(out) == 3:
            break
    return out


CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3 3 7-7" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'


def product_page(it, extra, colmap, by_slug, by_arch, art, pngs):
    slug, name = it["slug"], it["name"]
    path = f"/templates/{slug}/"
    col = colmap.get(it["collection"], {"slug": it["collection"], "name": it["collection"].replace("-", " ").title()})
    price = money(it["price_usd"])
    paid = bool(it["price_usd"])
    buy_href = it.get("etsy_url") or ETSY_SHOP_URL
    is_bundle = it["collection"] == "bundles"
    n = len(it["sheets"])
    region = it["region"]
    has_png = slug in pngs
    desc = it["summary"] if len(it["summary"]) >= 70 else f'{it["summary"]} {ARCH_LABEL.get(it["archetype"], "Template")} for Excel and Google Sheets, {n} worksheets.'

    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Product", "name": name, "description": it["summary"], "sku": slug, "url": ORIGIN + path,
         "category": col["name"], "brand": {"@type": "Brand", "name": "Oak & Scroll"},
         # Sold on Etsy: the offer points at the listing (or the shop until per-item listings exist).
         "offers": {"@type": "Offer", "price": str(it["price_usd"] or 0), "priceCurrency": "USD", "url": buy_href,
                    "availability": "https://schema.org/InStock",
                    "seller": {"@type": "Organization", "name": "Oak & Scroll", "url": ORIGIN + "/"}}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Templates", "item": ORIGIN + "/templates.html"},
            {"@type": "ListItem", "position": 2, "name": col["name"], "item": f'{ORIGIN}/collections/{col["slug"]}/'},
            {"@type": "ListItem", "position": 3, "name": name, "item": ORIGIN + path}]}]}
    if has_png:
        ld["@graph"][0]["image"] = f"{ORIGIN}/previews/{slug}.png"
    og_image = f"{ORIGIN}/previews/{slug}.png" if has_png else None
    extra_head = f'<meta property="product:price:amount" content="{it["price_usd"] or 0}">\n<meta property="product:price:currency" content="USD">'
    h = head(f"{name}: {ARCH_LABEL.get(it['archetype'], 'Template').lower()} template for Excel and Google Sheets · Oak & Scroll",
             desc, path, "product", og_image, ld, extra_head)

    if has_png:
        pw, ph = pngs[slug]
        media = (f'<figure class="preview real"><img src="/previews/{E(slug)}.png" width="{pw}" height="{ph}" '
                 f'alt="The Dashboard sheet of {E(name)}, filled with example figures"></figure>'
                 '<p class="fine media-note">The Dashboard sheet, rendered from the template file itself with its example figures.</p>')
    elif slug in art:
        media = (f'<figure class="preview">{art[slug]}</figure>'
                 '<p class="fine media-note">Illustration of the dashboard with example figures. Your file opens on a Start Here sheet and calculates from the numbers you enter.</p>')
    else:
        media = (f'<figure class="preview" data-art="{art_attr(it)}" data-art-label="Illustrated dashboard of {E(name)}"></figure>'
                 '<p class="fine media-note">Illustration of the dashboard with example figures.</p>')

    chips = f'<a class="tag" href="/collections/{E(col["slug"])}/">{E(col["name"])}</a>'
    if region in ("CA", "US"):
        hub = "canada" if region == "CA" else "united-states"
        chips += f' <a class="tag moss" href="/collections/{hub}/">{E(REGION_LABEL[region])}</a>'

    receive = [
        f"One .xlsx file with {n} worksheets, opening on a Start Here sheet with a worked example",
        "The same file works in Microsoft Excel and in Google Sheets (File, then Import)",
        "Instant digital download from Etsy after purchase; Etsy keeps it in your Purchases for re-download",
        'Licence for personal and household use (<a href="/terms.html#licence">read it</a>)',
    ]
    if it.get("gsheet_copy_url"):
        receive.insert(2, "A Google Sheets “Make a copy” link, included with the Etsy download")
    buy_note = ('Sold through Etsy — instant digital download after purchase, Etsy\'s buyer protection applies. '
                'If a template doesn\'t work as described, <a href="/refunds.html">we fix it</a>.') if paid else "Free download · no account needed"
    buy_label = f"Buy on Etsy — {price}" if paid else "Download free"
    if not paid:
        buy_href = f"/api/download/{slug}"

    sheets = "".join(f'<li><span class="s-name">{E(s)}</span><span class="s-note">{E(sheet_note(s, is_bundle))}</span></li>' for s in it["sheets"])

    io_html = ""
    ins = [x for x in (extra.get("inputs") or []) if not str(x).lower().startswith("includes ")]
    outs = extra.get("outputs") or []
    if ins or outs:
        io_html = ('<section class="io" aria-labelledby="io-title"><p class="eyebrow">How it works</p>'
                   '<h2 id="io-title">What you type, and what it works out</h2><div class="io-grid">'
                   + ('<div><h3>You enter</h3><ul>' + "".join(f"<li>{E(x)}</li>" for x in ins) + "</ul></div>" if ins else "")
                   + ('<div><h3>It calculates</h3><ul>' + "".join(f"<li>{E(x)}</li>" for x in outs) + "</ul></div>" if outs else "")
                   + "</div></section>")

    bundle_html = ""
    if is_bundle and it.get("components"):
        comps = [by_slug[c] for c in it["components"] if c in by_slug]
        if comps:
            total = sum(c["price_usd"] or 0 for c in comps)
            all_found = len(comps) == len(it["components"])
            save = total - (it["price_usd"] or 0)
            rows = "".join(f'<li><a href="/templates/{E(c["slug"])}/">{E(c["name"])}</a><span class="num">{money(c["price_usd"])}</span></li>' for c in comps)
            saving = (f'<p class="bundle-save">Bought separately: <span class="num">{money(total)}</span>. '
                      f'In this bundle: <span class="num">{price}</span>. You save <strong class="num">{money(save)}</strong>.</p>'
                      if all_found and save > 0 else "")
            bundle_html = (f'<section class="bundle" aria-labelledby="bundle-title"><p class="eyebrow">In this bundle</p>'
                           f'<h2 id="bundle-title">{len(comps)} templates, one Setup sheet</h2>'
                           f'<ul class="bundle-list">{rows}</ul>{saving}</section>')

    faq = ('<section class="pfaq" aria-labelledby="pfaq-title"><p class="eyebrow">Before you buy</p><h2 id="pfaq-title">Compatibility and questions</h2><div class="faq">'
           '<details><summary>Which versions of Excel does it work in?</summary><div class="answer"><p>Excel 2016 or later, including Microsoft 365 on Windows and Mac. '
           'The formulas use long-standing functions such as SUMIFS, INDEX, MATCH and PMT, with no macros and no dynamic arrays. It is best edited on a computer; phone apps can view it.</p></div></details>'
           '<details><summary>Does it work in Google Sheets, Numbers or LibreOffice?</summary><div class="answer"><p>Google Sheets: yes. Choose File, then Import, then Upload the .xlsx, and the formulas carry over. '
           'Apple Numbers is not supported. LibreOffice Calc usually opens the file, but Excel and Google Sheets are the two apps we support.</p></div></details>'
           '<details><summary>How does buying on Etsy work?</summary><div class="answer"><p>The button opens our Etsy shop. After you pay on Etsy, the .xlsx file is an instant digital download, and it stays in your Etsy Purchases. '
           'Etsy handles payment, tax and receipts, and Etsy\'s buyer protection applies.</p></div></details>'
           '<details><summary>What if it does not work for me?</summary><div class="answer"><p>Message us on Etsy or write to <a href="mailto:hello@oakandscroll.com">hello@oakandscroll.com</a>. '
           'We fix the file and send you the corrected version. If we cannot fix it, we refund you through Etsy. Details: <a href="/refunds.html">refunds and our fix-it promise</a>.</p></div></details>'
           "</div></section>")

    rel = complements(it, by_arch)
    rel_html = ""
    if rel:
        rel_html = ('<section class="section band-paper2" aria-labelledby="rel-title"><div class="wrap"><div class="section-head">'
                    '<div><p class="eyebrow">Pairs well with</p><h2 id="rel-title" class="display-m">The next ledger to keep</h2></div>'
                    f'<p class="lede">Templates that answer the question after this one, using the same shading and Setup conventions.</p></div>'
                    '<div class="cards">' + "".join(static_card(r, colmap.get(r["collection"], {"name": r["collection"]})["name"], pngs) for r in rel) + "</div></div></section>")

    main = f'''<main id="main" class="product-page">
  <nav class="crumbs wrap" aria-label="Breadcrumb">
    <ol>
      <li><a href="/templates.html">Templates</a></li>
      <li><a href="/collections/{E(col["slug"])}/">{E(col["name"])}</a></li>
      <li aria-current="page">{E(name)}</li>
    </ol>
  </nav>

  <div class="wrap product">
    <div class="product-media">
      {media}
    </div>

    <aside class="product-info" aria-labelledby="p-name">
      <p class="chips">{chips}</p>
      <h1 id="p-name">{E(name)}</h1>
      <p class="summary">{E(it["summary"])}</p>
      <div class="price-line"><span class="amount num">{price}</span><span class="cur">{"USD, one-time payment" if paid else ""}</span></div>
      <div class="buy" id="buy">
        <a class="btn" href="{E(buy_href)}" data-buy{' rel="noopener"' if paid else ''}>{E(buy_label)} <span class="arrow" aria-hidden="true">&rarr;</span></a>
        <a class="link-arrow" href="#inside">See every worksheet <span class="arrow" aria-hidden="true">&darr;</span></a>
      </div>
      <p class="fine buy-note">{buy_note}</p>
      <h2 class="receive-title">What you receive</h2>
      <ul class="facts">{"".join(f"<li>{CHECK}<span>{x}</span></li>" for x in receive)}</ul>
      <p class="fine disclaimer">A record-keeping tool. Not financial, tax or legal advice.</p>
    </aside>

    <div class="product-inside">
      <section class="inside" id="inside" aria-labelledby="inside-title">
        <p class="eyebrow">What's inside</p>
        <h2 id="inside-title">{n} worksheet{"s" if n != 1 else ""}, in order</h2>
        <ol class="sheet-list">{sheets}</ol>
      </section>
      {bundle_html}
      {io_html}
      {faq}
      <!-- REVIEWS SLOT: show real, attributable buyer reviews here once the Etsy listing has them
           (quote with a link to the Etsy review).
           Never add invented quotes, ratings or counts. -->
    </div>
  </div>

  {rel_html}

  <div class="buybar" aria-hidden="true">
    <div class="wrap"><span class="buybar-name">{E(name)}</span><a class="btn btn-sm" href="{E(buy_href)}" tabindex="-1" rel="noopener">{E(buy_label)}</a></div>
  </div>
</main>'''
    return page(path, h, main)


def collection_page(slug, title, summary, question, items, colmap, pngs, kind="collection"):
    path = f"/collections/{slug}/"
    n = len(items)
    desc = f"{summary} {n} spreadsheet templates for Excel and Google Sheets."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": title, "description": summary, "url": ORIGIN + path,
         "mainEntity": {"@type": "ItemList", "numberOfItems": n, "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": f'{ORIGIN}/templates/{it["slug"]}/'} for i, it in enumerate(items[:50])]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Collections", "item": ORIGIN + "/collections.html"},
            {"@type": "ListItem", "position": 2, "name": title, "item": ORIGIN + path}]}]}
    h = head(f"{title}: spreadsheet templates · Oak & Scroll", desc, path, ld=ld)
    lib = f"/templates.html?region={'CA' if slug == 'canada' else 'US'}" if kind == "region" else f"/templates.html?collection={slug}"
    cards = "".join(static_card(it, colmap.get(it["collection"], {"name": it["collection"]})["name"], pngs) for it in items)
    q = f'<p class="col-question">{E(question)}</p>' if question else ""
    main = f'''<main id="main">
  <header class="page-head wrap">
    <nav class="crumbs" aria-label="Breadcrumb" style="padding-top:0;margin-bottom:1.5rem"><ol><li><a href="/collections.html">Collections</a></li><li aria-current="page">{E(title)}</li></ol></nav>
    <p class="eyebrow">{"Region" if kind == "region" else "Collection"} · <span class="num">{n}</span> templates</p>
    <h1>{E(title)}</h1>
    {q}
    <p class="lede">{E(summary)}</p>
    <p><a class="link-arrow" href="{E(lib)}">Search and filter these in the library <span class="arrow" aria-hidden="true">&rarr;</span></a></p>
  </header>
  <div class="wrap" style="padding-bottom:var(--section)">
    <h2 class="sr-only">Templates in this {"region" if kind == "region" else "collection"}</h2>
    <div class="cards">{cards}</div>
  </div>
</main>'''
    return page(path, h, main)


# ---------------------------------------------------------------- sitemap + static fallbacks

STATIC_PAGES = ["/", "/templates.html", "/collections.html", "/about.html", "/journal/",
                "/journal/zero-based-budget.html", "/journal/debt-snowball-vs-avalanche.html",
                "/journal/tfsa-vs-rrsp.html", "/terms.html", "/privacy.html", "/refunds.html"]


def write_sitemap(items, col_slugs):
    from xml.sax.saxutils import escape
    today = datetime.date.today().isoformat()
    urls = ([ORIGIN + p for p in STATIC_PAGES] + [f"{ORIGIN}/collections/{c}/" for c in col_slugs] +
            [f"{ORIGIN}/templates/{i['slug']}/" for i in items])
    body = "\n".join(f"  <url><loc>{escape(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n")
    print(f"[sync] sitemap.xml: {len(urls)} URLs")


def replace_marker(path, name, content):
    p = os.path.join(SITE, path)
    if not os.path.exists(p):
        return
    s = open(p, encoding="utf-8").read()
    s2, n = re.subn(rf"(<!-- @{name} -->).*?(<!-- /@{name} -->)", lambda m: m.group(1) + content + m.group(2), s, flags=re.S)
    if n:
        open(p, "w", encoding="utf-8").write(s2)


def refresh_fallbacks(items, cols):
    sheets = sum(len(i["sheets"]) for i in items)
    replace_marker("index.html", "stat-templates", f"{len(items):,}")
    replace_marker("index.html", "stat-sheets", f"{sheets:,}")
    replace_marker("templates.html", "total", f"{len(items):,}")
    tiles = "".join(f'<a class="collection-card" href="/collections/{E(c["slug"])}/"><span class="idx">{i + 1:02d}</span>'
                    f'<h3>{E(c["name"])}</h3><p>{E(c["summary"])}</p><span class="count"><span>{c["count"]:,} templates</span>'
                    '<span class="arrow" aria-hidden="true">&rarr;</span></span></a>' for i, c in enumerate(cols))
    replace_marker("index.html", "collections-static", tiles)
    rows = "".join(f'<li><div class="col-row"><span class="j-n num">{i + 1:02d}</span><div><h2><a href="/collections/{E(c["slug"])}/">{E(c["name"])}</a></h2>'
                   f'<p>{E(c["summary"])}</p><p class="col-count num">{c["count"]:,} templates</p></div></div></li>' for i, c in enumerate(cols))
    replace_marker("collections.html", "collections-static", rows)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    port = os.path.join(a.src, "portfolio1000.json")
    if not os.path.exists(port):
        raise SystemExit(f"[sync] {port} not found")
    raw = unwrap(json.load(open(port, encoding="utf-8")), ["items", "templates", "portfolio", "products"])
    items, extras, skipped, seen = [], {}, 0, set()
    for i, rec in enumerate(raw):
        s, extra = slim(rec, i)
        if not s or s["slug"] in seen:
            skipped += 1
            continue
        seen.add(s["slug"]); items.append(s); extras[s["slug"]] = extra
    items.sort(key=lambda r: r["rank"])

    # Make duplicate summaries distinct with the catalog's own audience line.
    counts = {}
    for it in items:
        counts[it["summary"]] = counts.get(it["summary"], 0) + 1
    for it in items:
        aud = (extras[it["slug"]] or {}).get("audience")
        if counts[it["summary"]] > 1 and aud:
            aud = aud if (len(aud) > 1 and aud[1].isupper()) else aud[:1].lower() + aud[1:]
            it["summary"] = it["summary"].rstrip(".") + f". Built for {aud}."

    cpath = os.path.join(a.src, "collections.json")
    cols = []
    if os.path.exists(cpath):
        for c in unwrap(json.load(open(cpath, encoding="utf-8")), ["collections", "items"]):
            name = c.get("name") or c.get("title") or c.get("slug")
            slug = slugify(c.get("slug") or name)
            if slug in REGION_COLLECTIONS:
                continue
            cols.append({"slug": slug, "name": name, "summary": c.get("summary") or c.get("description") or ""})
    known = {c["slug"] for c in cols}
    for c in EXTRA_COLLECTIONS:
        if c["slug"] not in known:
            cols.append(dict(c)); known.add(c["slug"])
    for it in items:
        if it["collection"] not in known:
            known.add(it["collection"])
            cols.append({"slug": it["collection"], "name": it["collection"].replace("-", " ").title(), "summary": ""})
    for c in cols:
        c["question"] = QUESTIONS.get(c["slug"], "")
        c["count"] = sum(1 for it in items if it["collection"] == c["slug"])
    cols = [c for c in cols if c["count"]]

    print(f"[sync] {len(items)} templates, {len(cols)} collections, {skipped} skipped")
    if a.dry_run:
        return 0

    pngs = sync_previews({it["slug"] for it in items})
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
    cat = {"generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "count": len(items), "items": items}
    with open(os.path.join(SITE, "data", "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(cat, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(SITE, "data", "collections.json"), "w", encoding="utf-8") as f:
        json.dump([{k: c[k] for k in ("slug", "name", "summary", "question")} for c in cols], f, ensure_ascii=False, indent=1)

    art = render_art([it for it in items if it["slug"] not in pngs])
    colmap = {c["slug"]: c for c in cols}
    by_slug = {it["slug"]: it for it in items}
    by_arch = {}
    for it in items:
        by_arch.setdefault(it["archetype"], []).append(it)

    tdir = os.path.join(SITE, "templates")
    if os.path.isdir(tdir):
        shutil.rmtree(tdir)
    for it in items:
        d = os.path.join(tdir, it["slug"]); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(product_page(it, extras[it["slug"]] or {}, colmap, by_slug, by_arch, art, pngs))

    cdir = os.path.join(SITE, "collections")
    if os.path.isdir(cdir):
        shutil.rmtree(cdir)
    col_slugs = []
    for c in cols:
        d = os.path.join(cdir, c["slug"]); os.makedirs(d, exist_ok=True)
        members = [it for it in items if it["collection"] == c["slug"]]
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
            collection_page(c["slug"], c["name"], c["summary"], c["question"], members, colmap, pngs))
        col_slugs.append(c["slug"])
    for hub in REGION_HUBS:
        d = os.path.join(cdir, hub["slug"]); os.makedirs(d, exist_ok=True)
        members = [it for it in items if it["region"] == hub["code"]]
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
            collection_page(hub["slug"], hub["name"], hub["summary"], "", members, colmap, pngs, kind="region"))
        col_slugs.append(hub["slug"])

    write_sitemap(items, col_slugs)
    refresh_fallbacks(items, cols)
    print(f"[sync] wrote data/, {len(items)} pages in templates/, {len(col_slugs)} pages in collections/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
