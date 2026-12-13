#!/usr/bin/env python3
"""Build the catalog-driven parts of the static site from the catalog AND the built workbooks.

Reads:
  ../../catalog/portfolio1000.json     the catalog (names, prices, collections, regions, bundle contents)
  ../../catalog/collections.json       collections
  ../../catalog/etsy_urls.json         {"<slug>": "https://www.etsy.com/listing/..."}; empty until listings go live
  ../../catalog/workbook_facts.json    what each .xlsx contains (engine/facts.py; refreshed here when stale)
  ../../templates/<slug>.xlsx          the files buyers receive (sheet names are re-read from each file)
  ../../templates/previews/            renders from engine/render_batch.py (hero, cards, per-sheet)
  ../../engine/tests/results.json      worked-example test results (engine/tests/worked_examples.py)
  ../../engine/tests/verify_all.json   recalculation + error-scan summary for every file (engine/verify.py --json)
Writes:
  ../data/catalog.json, ../data/collections.json
  ../previews/<slug>.webp, cards/<slug>.webp, sheets/<slug>/*.webp, og/<slug>.jpg
  ../templates/<slug>/index.html       one page per template
  ../templates/<family>/index.html     one page per near-duplicate family (see families.py)
  ../collections/<slug>/index.html     collection and region hubs with buyer's guides
  ../testing.html                      the full worked-example test tables
  ../sitemap.xml                       indexable pages only
  ../../templates/bundles/<slug>.zip   bundle downloads (contents workbook + each template)
  and refreshes the marked blocks in index.html, templates.html, collections.html and about.html.

Accuracy rules enforced here (the build stops on a violation):
  * every catalog item has a built .xlsx, and the sheet list on its page is the file's sheet list
  * every bundle component exists as a built .xlsx
  * product copy comes from describe.py (the workbook), never from the catalog's planning text
  * Product/Offer JSON-LD and "Buy on Etsy" appear only for items with a real Etsy listing URL

Usage:
  python3 scripts/sync_catalog.py [--src DIR] [--dry-run] [--skip-images]
"""
import argparse, datetime, html, json, os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(SITE, ".."))
ENGINE = os.path.join(ROOT, "engine")
TDIR = os.path.join(ROOT, "templates")
PREV_SRC = os.path.join(TDIR, "previews")
DEFAULT_SRC = os.path.join(ROOT, "catalog")
ORIGIN = "https://oakandscroll.com"
ETSY_SHOP_URL = "https://www.etsy.com/shop/oakandscrollstudio"
ADDRESS = "Oak &amp; Scroll, 815 Safari Rd., Millgrove, Ontario L8B 1A4, Canada"
sys.path.insert(0, HERE)
sys.path.insert(0, ENGINE)
import partials  # noqa: E402
import describe as D  # noqa: E402
import families as FAM  # noqa: E402
import copy_text as COPY  # noqa: E402
import hero_page as HERO  # noqa: E402

ALIASES = {
    "slug": ["slug", "id", "handle"], "name": ["name", "title", "product_name"],
    "collection": ["collection", "collection_slug", "category", "family"], "archetype": ["archetype", "type", "kind", "format"],
    "region": ["region", "locale", "market", "country"], "price_usd": ["price_usd", "price", "usd", "list_price"],
    "rank": ["rank", "priority", "order"],
}
ARCH_LABEL = {"budget": "Budget", "calculator": "Calculator", "event_budget": "Event budget", "savings_goal": "Savings goal",
              "planner": "Planner", "business_side": "Side business", "tracker": "Tracker", "debt": "Debt payoff",
              "investment": "Investments", "net_worth": "Net worth"}
ARCH_PLURAL = {"budget": "Budgets", "calculator": "Calculators", "event_budget": "Event budgets", "savings_goal": "Savings goals",
               "planner": "Planners", "business_side": "Side-business trackers", "tracker": "Trackers and logs",
               "debt": "Debt payoff planners", "investment": "Investment trackers", "net_worth": "Net worth trackers"}
REGION_LABEL = {"ALL": "Works anywhere", "CA": "Canada", "US": "United States"}
REGION_COLLECTIONS = {"canada", "usa"}
ARCH_TO_COLLECTION = {"budget": "households", "event_budget": "life-events", "investment": "wealth-investing",
                      "net_worth": "wealth-investing", "debt": "debt-freedom", "tracker": "foundations",
                      "planner": "foundations", "savings_goal": "savings-goals", "business_side": "side-income"}
CALC_TO_COLLECTION = {"paycheck": "pay-and-tax", "tax_room": "pay-and-tax", "retirement_drawdown": "retirement",
                      "loan_compare": "debt-freedom", "amortization": "debt-freedom", "compound_growth": "wealth-investing",
                      "fire": "wealth-investing", "rent_vs_buy": "wealth-investing", "savings_rate": "savings-goals"}
EXTRA_COLLECTIONS = [{"slug": "pay-and-tax", "name": "Take-Home Pay & Tax",
                      "summary": "Paycheque, tax and contribution-room calculators, with versions by province and state."}]
SUMMARY_OVERRIDES = {
    "bundles": "Sets of templates in one .zip download, priced below the pieces.",
    "savings-goals": "Goal trackers, sinking funds, emergency funds and savings challenges.",
    "pay-and-tax": "Paycheque, tax and contribution-room calculators, with versions by province and state.",
}
QUESTIONS = {
    "foundations": "Where does the money go each month?", "debt-freedom": "When will the debt be gone?",
    "savings-goals": "Will we have it when we need it?", "wealth-investing": "What are we worth, and is it growing?",
    "pay-and-tax": "What will actually land in the account?", "life-events": "What will the big day really cost?",
    "side-income": "Is the side work worth it after tax?", "households": "What does a budget look like for a home like ours?",
    "retirement": "Will the money last?", "bundles": "Which templates belong together?",
}
REGION_HUBS = [
    {"slug": "canada", "code": "CA", "name": "Built for Canada",
     "summary": "Templates set up with TFSA, RRSP, FHSA, RESP, CPP/OAS and GST/HST terms, in Canadian spelling."},
    {"slug": "united-states", "code": "US", "name": "Built for the US",
     "summary": "Templates set up with 401(k), IRA, HSA, 529, Social Security and sales-tax terms."},
]
FAMILY_LIST_CAP = 12
HUB_GROUP_CAP = 12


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
    for k in keys:
        if isinstance(data.get(k), list):
            return data[k]
    raise SystemExit(f"Unrecognised JSON shape; expected a list or one of {keys}")


def nbh(s):
    """Non-breaking hyphens in display names, so 'Take-Home' and 'All-in-One' never split or gap."""
    return str(s).replace("-", "‑")


E = lambda s: html.escape(str(s), quote=True)
EN = lambda s: html.escape(nbh(s), quote=True)


def href(it):
    """Where a card links: the hero tracker's landing page, else the template page."""
    return it.get("url") or f'/templates/{it["slug"]}/'


def money(n):
    if n is None:
        return ""
    return "Free" if n == 0 else ("$%s" % (int(n) if float(n).is_integer() else "%.2f" % n))


# ---------------------------------------------------------------- catalog + workbook facts
def slim(rec, i):
    slug = pick(rec, "slug") or (slugify(pick(rec, "name")) if pick(rec, "name") else None)
    name = pick(rec, "name")
    if not slug or not name:
        return None
    price = pick(rec, "price_usd")
    try:
        price = round(float(str(price).replace("$", "")), 2) if price is not None else None
    except ValueError:
        price = None
    if price is not None and price == int(price):
        price = int(price)
    arch = str(pick(rec, "archetype") or "budget").strip()
    params = rec.get("params") or {}
    coll = slugify(pick(rec, "collection") or "uncategorised")
    if coll in REGION_COLLECTIONS:
        coll = CALC_TO_COLLECTION.get(params.get("calc_type")) if arch == "calculator" else ARCH_TO_COLLECTION.get(arch)
        coll = coll or "foundations"
    out = {"rank": int(pick(rec, "rank") or i + 1), "slug": slugify(slug), "name": str(name).strip(), "collection": coll,
           "archetype": arch, "region": str(pick(rec, "region") or "ALL").strip().upper().replace("GLOBAL", "ALL"),
           "price_usd": price}
    if isinstance(params.get("bundle_of"), list):
        out["components"] = [slugify(s) for s in params["bundle_of"]]
    if rec.get("hero"):
        out["hero"] = True
        out["catalog_summary"] = str(rec.get("summary") or "").strip()
    return out


def order_key(it):
    """Hero products first (their catalog ranks 1-3 repeat the regular top ranks), then rank."""
    return (not it.get("hero"), it["rank"])


def workbook_sheets(slug):
    path = os.path.join(TDIR, f"{slug}.xlsx")
    if not os.path.exists(path):
        raise SystemExit(f"[sync] FAIL: templates/{slug}.xlsx does not exist; a product page cannot describe a file that is not built")
    with zipfile.ZipFile(path) as z:
        xml = z.read("xl/workbook.xml").decode("utf-8")
    return [html.unescape(n) for n in re.findall(r'<sheet [^>]*name="([^"]+)"', xml)]


def hidden_sheets(slug):
    """Sheets the file opens with hidden (the hero tracker's calculation sheets)."""
    with zipfile.ZipFile(os.path.join(TDIR, f"{slug}.xlsx")) as z:
        xml = z.read("xl/workbook.xml").decode("utf-8")
    return {html.unescape(n) for n, st in re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*state="(hidden|veryHidden)"', xml)}


def load_facts(items):
    import facts as FX
    path = os.path.join(DEFAULT_SRC, "workbook_facts.json")
    fx = FX.collect(None, path)
    missing = [it["slug"] for it in items if it["slug"] not in fx]
    if missing:
        raise SystemExit(f"[sync] FAIL: no workbook facts for {missing[:5]}")
    return fx


# ---------------------------------------------------------------- images
def _newer(src, dst):
    return not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)


def sync_images(items, indexed, skip=False):
    """WebP copies of the engine renders for the site; JPEG social cards for indexable pages."""
    from PIL import Image
    out = {"hero": {}, "cards": set(), "sheets": {}, "og": set()}
    pdir = os.path.join(SITE, "previews")
    for sub in ("", "cards", "og", "sheets"):
        os.makedirs(os.path.join(pdir, sub), exist_ok=True)
    for f in os.listdir(pdir):  # retire the old full-size PNG copies
        if f.endswith(".png"):
            os.remove(os.path.join(pdir, f))
    n = 0
    for it in items:
        slug = it["slug"]
        src = os.path.join(PREV_SRC, "catalog", f"{slug}.png")
        if os.path.exists(src):
            dst = os.path.join(pdir, f"{slug}.webp")
            if not skip and _newer(src, dst):
                im = Image.open(src).convert("RGB")
                if im.width > 1400:
                    im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
                im.save(dst, "WEBP", quality=82, method=5); n += 1
            if os.path.exists(dst):
                with Image.open(dst) as im:
                    out["hero"][slug] = im.size
            if slug in indexed:
                og = os.path.join(pdir, "og", f"{slug}.jpg")
                if not skip and _newer(src, og):
                    im = Image.open(src).convert("RGB")
                    w = 1200
                    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
                    canvas = Image.new("RGB", (1200, 630), (251, 249, 244))
                    canvas.paste(im.crop((0, 0, 1200, min(630, im.height))), (0, 0))
                    canvas.save(og, "JPEG", quality=80, optimize=True)
                if os.path.exists(og):
                    out["og"].add(slug)
        csrc = os.path.join(PREV_SRC, "cards", f"{slug}.png")
        if os.path.exists(csrc):
            cdst = os.path.join(pdir, "cards", f"{slug}.webp")
            if not skip and _newer(csrc, cdst):
                Image.open(csrc).convert("RGB").resize((720, 540), Image.LANCZOS).save(cdst, "WEBP", quality=80, method=5)
            if os.path.exists(cdst):
                out["cards"].add(slug)
        sdir = os.path.join(PREV_SRC, "sheets", slug)
        if os.path.isdir(sdir):
            ddir = os.path.join(pdir, "sheets", slug)
            os.makedirs(ddir, exist_ok=True)
            shots = []
            for f in sorted(os.listdir(sdir)):
                if not f.endswith(".png"):
                    continue
                s, d = os.path.join(sdir, f), os.path.join(ddir, f[:-4] + ".webp")
                if not skip and _newer(s, d):
                    im = Image.open(s).convert("RGB")
                    if im.width > 1400:
                        im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
                    im.save(d, "WEBP", quality=80, method=5)
                with Image.open(d) as im:
                    shots.append((f[:-4], im.size))
            if shots:
                out["sheets"][slug] = shots
    with open(os.path.join(pdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"slugs": sorted(out["hero"]), "cards": sorted(out["cards"]), "sheets": sorted(out["sheets"])}, f)
    print(f"[sync] images: {n} hero webp written; {len(out['hero'])} hero, {len(out['cards'])} cards, "
          f"{len(out['sheets'])} sheet galleries, {len(out['og'])} social images")
    return out


# ---------------------------------------------------------------- bundles
def build_bundles(items, by_slug):
    """templates/bundles/<slug>.zip = the bundle's contents workbook + every component workbook."""
    bdir = os.path.join(TDIR, "bundles")
    os.makedirs(bdir, exist_ok=True)
    info = {}
    for it in items:
        if it["collection"] != "bundles" or not it.get("components"):
            continue
        files = [(f"00-{it['slug']}-contents.xlsx", os.path.join(TDIR, f"{it['slug']}.xlsx"))]
        for i, c in enumerate(it["components"]):
            p = os.path.join(TDIR, f"{c}.xlsx")
            if c not in by_slug or not os.path.exists(p):
                raise SystemExit(f"[sync] FAIL: bundle {it['slug']} lists {c}, which has no built workbook")
            files.append((f"{i + 1:02d}-{c}.xlsx", p))
        zp = os.path.join(bdir, f"{it['slug']}.zip")
        newest = max(os.path.getmtime(p) for _, p in files)
        if not os.path.exists(zp) or os.path.getmtime(zp) < newest:
            with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
                for arc, p in files:
                    z.write(p, arc)
        with zipfile.ZipFile(zp) as z:
            names = z.namelist()
        info[it["slug"]] = {"files": names, "bytes": os.path.getsize(zp)}
    print(f"[sync] bundles: {len(info)} zips in templates/bundles/")
    return info


# ---------------------------------------------------------------- HTML helpers
FONT_PRELOAD = ('<link rel="preload" href="/assets/fonts/instrument-serif-400.woff2" as="font" type="font/woff2" crossorigin>\n'
                '<link rel="preload" href="/assets/fonts/inter-tight-latin.woff2" as="font" type="font/woff2" crossorigin>')


def head(title, desc, path, og_type="website", image=None, ld=None, extra="", robots=None, scripts=("site",), canonical=None):
    url = ORIGIN + (canonical or path)
    img = image or ORIGIN + "/assets/img/og.png"
    parts = ['<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             f"<title>{E(title)}</title>", f'<meta name="description" content="{E(desc)}">',
             f'<link rel="canonical" href="{E(url)}">']
    if robots:
        parts.append(f'<meta name="robots" content="{robots}">')
    parts += ['<meta name="theme-color" content="#F6F2EA">',
              '<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">',
              '<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">',
              f'<meta property="og:type" content="{og_type}">', '<meta property="og:site_name" content="Oak &amp; Scroll">',
              f'<meta property="og:title" content="{E(title)}">', f'<meta property="og:description" content="{E(desc)}">',
              f'<meta property="og:url" content="{E(url)}">', f'<meta property="og:image" content="{E(img)}">',
              '<meta name="twitter:card" content="summary_large_image">', FONT_PRELOAD,
              '<link rel="stylesheet" href="/assets/css/site.css">']
    if ld:
        parts.append('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")
    parts.append(extra)
    parts += [f'<script src="/assets/js/{s}.js" defer></script>' for s in scripts]
    return "\n".join(p for p in parts if p) + "\n</head>\n<body>\n"


def page(rel, head_html, main_html):
    return (head_html + "<!-- @header -->\n" + partials.block("header", rel) + "\n<!-- /@header -->\n\n" +
            main_html + "\n\n<!-- @footer -->\n" + partials.block("footer", rel) + "\n<!-- /@footer -->\n</body>\n</html>\n")


def title_for(name, suffix=" Template"):
    """'{Name} Template | Oak & Scroll' within 60 characters."""
    tail = " | Oak & Scroll"
    base = name if name.lower().endswith(("template", "templates")) else name + suffix
    if len(base) + len(tail) <= 60:
        return base + tail
    if len(name) + len(tail) <= 60:
        return name + tail
    return name[:60 - len(tail) - 1].rsplit(" ", 1)[0].rstrip(",:&-") + "…" + tail


def static_card(it, colname, imgs, lazy=True):
    region = f'<span class="chip">{E(REGION_LABEL[it["region"]])}</span>' if it["region"] in ("CA", "US") else ""
    img = (f'<img src="/previews/cards/{E(it["slug"])}.webp" alt="" width="720" height="540"'
           f'{" loading=" + chr(34) + "lazy" + chr(34) if lazy else ""} decoding="async">') if it["slug"] in imgs["cards"] else ""
    if it.get("hero"):
        region = '<span class="chip chip-new">New</span>'
    return (f'<a class="card{" card-hero" if it.get("hero") else ""}" href="{E(href(it))}">'
            f'<div class="thumb">{img}{region}</div>'
            f'<div class="meta"><span>{E(colname)}</span><span>{it.get("nsheets") or len(it["sheets"])} sheets</span></div>'
            f'<h3>{EN(it["name"])} <span class="arrow" aria-hidden="true">&rarr;</span></h3>'
            f'<p>{E(it["card"])}</p>'
            f'<div class="meta"><span class="price">{money(it["price_usd"])}</span><span class="out">{E(it["out"])}</span></div></a>')


def family_card(fs, fam, lead, imgs):
    """One hub card for a family of versions: the lead version's render, the family name, and 'N versions'."""
    ms = fam["members"]
    ps = [m["price_usd"] for m in ms if m["price_usd"]]
    pr = money(min(ps)) if min(ps) == max(ps) else f"{money(min(ps))}–{money(max(ps))}"
    img = (f'<img src="/previews/cards/{E(lead["slug"])}.webp" alt="" width="720" height="540" loading="lazy" decoding="async">'
           if lead["slug"] in imgs["cards"] else "")
    return (f'<a class="card fam-card" href="/templates/{E(fs)}/"><div class="thumb">{img}<span class="chip">{len(ms)} versions</span></div>'
            f'<div class="meta"><span>Compare the versions</span><span>{len(lead["sheets"])} sheets</span></div>'
            f'<h3>{EN(fam["rule"]["name"])} <span class="arrow" aria-hidden="true">&rarr;</span></h3>'
            f'<p>{len(ms)} versions of one layout, including {EN(lead["name"])}.</p>'
            f'<div class="meta"><span class="price">{pr}</span><span class="out">{E(lead["out"])}</span></div></a>')


CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3 3 7-7" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
CONSENT_NOTIFY = (f'Yes, email me when this is listed, from {ADDRESS} (hello@oakandscroll.com). One email per template, '
                  'and every email has an unsubscribe link. <a href="/privacy.html">Privacy policy</a>.')
CONSENT_NEWS = (f'Yes, send me The Ledger, a monthly email from {ADDRESS} (hello@oakandscroll.com). '
                'I can unsubscribe at any time with the link in every email. <a href="/privacy.html">Privacy policy</a>.')


def notify_form(fid, slug, heading, text, consent_id="etsy-listing-notify-v1", consent_html=CONSENT_NOTIFY,
                done="Thank you. We will email you once, when it is listed on Etsy.", button="Get notified"):
    return (f'<form class="notify" data-newsletter data-consent="{consent_id}" data-slug="{E(slug)}" '
            f'data-done="{E(done)}" action="/api/subscribe" method="post" novalidate aria-labelledby="{fid}-h">'
            f'<p class="notify-h" id="{fid}-h">{heading}</p><p class="notify-p">{text}</p>'
            f'<label class="sr-only" for="{fid}-email">Email address</label>'
            f'<div class="field-row"><input id="{fid}-email" name="email" type="email" autocomplete="email" '
            f'placeholder="you@example.com" required aria-describedby="{fid}-consent {fid}-note">'
            f'<button class="btn btn-sm" type="submit">{button}</button></div>'
            f'<input type="hidden" name="slug" value="{E(slug)}">'
            f'<label class="consent"><input type="checkbox" name="consent" value="yes" required> <span id="{fid}-consent">{consent_html}</span></label>'
            f'<p class="form-note" id="{fid}-note" role="status" aria-live="polite"></p></form>')


def capture_band(fid, slug, title, text):
    return (f'<section class="section band-paper2 capture" aria-labelledby="{fid}-title"><div class="wrap newsletter">'
            f'<div><p class="eyebrow">The Ledger, monthly</p><h2 id="{fid}-title" class="display-m">{title}</h2>'
            f'<p class="lede" style="margin-top:1rem">{text}</p></div>'
            + notify_form(fid, slug, "Get the monthly email", "New templates, the month's worked example, and a note when templates reach Etsy.",
                          consent_id="newsletter-monthly-v1", consent_html=CONSENT_NEWS,
                          done="Thank you. You will get one email a month, and every email has an unsubscribe link.",
                          button="Subscribe")
            + "</div></section>")


# ---------------------------------------------------------------- tests
def fmt_val(v, kind):
    if isinstance(v, str):
        return v.split(" ")[0] if kind == "date" and re.match(r"\d{4}-\d\d-\d\d 00:00:00$", v) else v
    if v is None:
        return "—"
    if kind == "money":
        return ("-$" if v < 0 else "$") + f"{abs(v):,.2f}"
    if kind == "pct":
        return f"{v * 100:.1f}%".replace(".0%", "%")
    if isinstance(v, float) and not v.is_integer():
        return f"{v:,.2f}"
    return f"{int(v):,}"


# Display wording for test labels written in engine/tests (the owner's copy rules ban "X, not Y" diads).
LABEL_REWRITES = [(r"\(paid early, not overdue\)", "(paid early, so no overdue flag)")]


def label_text(t):
    for rx, rep in LABEL_REWRITES:
        t = re.sub(rx, rep, t)
    return t


def test_table(case, caption=None, limit=None):
    rows = case["checks"][:limit] if limit else case["checks"]
    body = "".join(f'<tr><td>{E(label_text(k["label"]))}</td><td>{E(fmt_val(k["expected"], k["kind"]))}</td>'
                   f'<td>{E(fmt_val(k["actual"], k["kind"]))}</td>'
                   f'<td class="{"ok" if k["pass"] else "bad"}">{"✓ match" if k["pass"] else "✗ differs"}</td></tr>' for k in rows)
    cap = f"<caption>{E(caption)}</caption>" if caption else ""
    return (f'<div class="checks" tabindex="0" role="region" aria-label="Test results, case {E(case['id'][1:])}: {E(case.get('name', case['slug']))}"><table>{cap}<thead><tr><th scope="col">Check</th><th scope="col">Worked answer</th>'
            f'<th scope="col">Template result</th><th scope="col"><span class="sr-only">Result</span></th></tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


# ---------------------------------------------------------------- product page
def clip(text, n=158):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n - 3].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def local_attr(slug):
    """Hero products have a fixed CAD price; checkout.js swaps these spans for Canadian visitors."""
    k = "kit" if slug.startswith("debt-free-kit") else "tracker" if slug.startswith("debt-payoff-tracker") else ""
    return f' data-local="{k}"' if k else ""


def load_released():
    """Catalog templates with a live Stripe price (worker/scripts/release_catalog.py writes site/data/released.json)."""
    p = os.path.join(SITE, "data", "released.json")
    return set(json.load(open(p))["slugs"]) if os.path.exists(p) else set()


def product_faq(etsy, hero=None):
    """The visible product FAQ; the same pairs feed the page's FAQPage JSON-LD."""
    if hero is not None:  # hero products: direct checkout on this site (OS_CHECKOUT in assets/js/checkout.js)
        buy_q = ("How do I buy it?",
                 ("Select Buy. You pay once by card at a secure checkout and download the file."
                  if hero["enabled"] else
                  "Checkout opens on this page this week. Until then, the button takes your email for one message when it opens.")
                 + (" It is also listed in our Etsy shop." if etsy else ""))
        help_q = ("What if it does not work for me?",
                  'Reply to your receipt email or write to <a href="mailto:hello@oakandscroll.com">hello@oakandscroll.com</a>. '
                  'We fix the file and send you the corrected version. If we cannot fix it, we refund you in full to the card you paid with. '
                  'Details: <a href="/refunds.html">refunds and our fix-it promise</a>.')
        return [product_faq(etsy)[0], product_faq(etsy)[1], buy_q, help_q]
    return [
        ("Which versions of Excel does it work in?",
         "Excel 2016 or later, including Microsoft 365 on Windows and Mac. Every formula uses functions from a list that exists in "
         "both Excel and Google Sheets, with no macros and no dynamic arrays; each file is checked against that list before release. "
         "It is easiest to edit on a computer; phone apps can view it."),
        ("Does it work in Google Sheets, Numbers or LibreOffice?",
         "Google Sheets: choose File, then Import, then Upload the .xlsx. Apple Numbers is not supported. Our tests recalculate every "
         "file in LibreOffice Calc, but Excel and Google Sheets are the two apps we support."),
        ("How does buying on Etsy work?",
         "Templates are sold only through our Etsy shop. "
         + ("The button opens this template's Etsy listing. " if etsy else "This template is not listed yet; leave your email above and we will tell you when it is. ")
         + "Etsy handles payment, receipts and sales tax where required, and the file is an instant digital download that stays in your "
           "Etsy Purchases. Our fix-it promise covers the file."),
        ("What if it does not work for me?",
         'Message us on Etsy or write to <a href="mailto:hello@oakandscroll.com">hello@oakandscroll.com</a>. We fix the file and send you '
         'the corrected version. If we cannot fix it, we refund you through Etsy. Details: <a href="/refunds.html">refunds and our fix-it promise</a>.'),
    ]


def gallery_html(it, imgs):
    slug, name = it["slug"], it["name"]
    hero = imgs["hero"].get(slug)
    shots = imgs["sheets"].get(slug)
    if not hero and not shots:
        return '<p class="fine">Preview coming soon.</p>', False
    if shots:
        labels = [s_ for s_ in it["sheets"] if s_ not in it.get("hidden", ())]  # renders exist for visible sheets only
        # open on the hero sheet (Dashboard, Calculator, Summary...), else the first working sheet
        order = ["Challenge", "Pack Total", "Dashboard", "Calculator", "Summary", "Savings Rate", "Limits", "Cash Flow Plan", "Calendar",
                 "Weekly Check-in", "Projection", "Holdings", "Challenge"]
        first = next((labels.index(h) for h in order if h in labels and labels.index(h) < len(shots)),
                     next((i for i, (f, _) in enumerate(shots) if not f.endswith("start-here")), 0))
        main_f, (mw, mh) = shots[first]
        thumbs = "".join(
            f'<li><button type="button" class="g-thumb{" is-on" if i == first else ""}" data-src="/previews/sheets/{E(slug)}/{E(f)}.webp" '
            f'data-w="{w}" data-h="{h}" data-label="{E(labels[i] if i < len(labels) else f)}" aria-pressed="{"true" if i == first else "false"}">'
            f'<img src="/previews/sheets/{E(slug)}/{E(f)}.webp" alt="" width="{w}" height="{h}" loading="lazy" decoding="async">'
            f'<span>{E(labels[i] if i < len(labels) else f)}</span></button></li>' for i, (f, (w, h)) in enumerate(shots))
        main = (f'<figure class="preview real" data-gallery-main><button type="button" class="zoom" data-zoom aria-label="Open this sheet full size">'
                f'<img src="/previews/sheets/{E(slug)}/{E(main_f)}.webp" width="{mw}" height="{mh}" '
                f'alt="The {E(labels[first] if first < len(labels) else "")} sheet of {E(name)}, rendered from the file with its example figures"></button>'
                f'<figcaption class="fine" data-gallery-cap>{E(labels[first] if first < len(labels) else "")}: rendered from the template file with its example figures. Select to enlarge.</figcaption></figure>'
                f'<ul class="gallery" aria-label="Every worksheet in this file">{thumbs}</ul>')
        return main, True
    w, h = hero
    return (f'<figure class="preview real"><button type="button" class="zoom" data-zoom aria-label="Open this sheet full size">'
            f'<img src="/previews/{E(slug)}.webp" width="{w}" height="{h}" alt="The main sheet of {E(name)}, rendered from the file with its example figures"></button>'
            f'<figcaption class="fine">Rendered from the template file with its example figures. Select to enlarge.</figcaption></figure>'), False


def product_page(it, f, ctx):
    slug, name = it["slug"], it["name"]
    path = f"/templates/{slug}/"
    colmap, by_slug, imgs = ctx["colmap"], ctx["by_slug"], ctx["imgs"]
    col = colmap[it["collection"]]
    price = money(it["price_usd"])
    is_bundle = it["collection"] == "bundles" and bool(it.get("components"))
    n = len(it["sheets"])
    region = it["region"]
    fam_slug = ctx["of"].get(slug)
    fam = ctx["fams"].get(fam_slug) if fam_slug else None
    indexable = slug in ctx["indexed"]
    etsy = it.get("etsy_url")
    tested = ctx["tests"].get(slug, [])
    hero = ctx["checkout"] if (it.get("hero") or slug in ctx["released"]) else None  # direct checkout: hero products + released catalog
    canonical = HERO.LANDING if slug in HERO.TRACKERS else None

    desc = it.get("meta") or clip(it["summary"])
    crumbs = [("Templates", "/templates.html"), (col["name"], f'/collections/{col["slug"]}/')]
    if fam:
        crumbs.append((fam["rule"]["name"], f"/templates/{fam_slug}/"))
    ld_graph = [{"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": c, "item": ORIGIN + u} for i, (c, u) in enumerate(crumbs)] +
        [{"@type": "ListItem", "position": len(crumbs) + 1, "name": name, "item": ORIGIN + path}]}]
    if (etsy or hero) and not canonical:  # Product + Offer once it can be bought (Etsy listing, or a hero product's checkout)
        prod = {"@type": "Product", "name": name, "description": it["summary"], "sku": slug, "url": ORIGIN + path,
                "category": col["name"], "brand": {"@type": "Brand", "name": "Oak & Scroll"},
                "offers": {"@type": "Offer", "price": f'{it["price_usd"] or 0:.2f}' if hero else str(it["price_usd"] or 0),
                           "priceCurrency": "USD", "url": ORIGIN + path if hero else etsy,
                           "availability": "https://schema.org/PreOrder" if hero and not hero["enabled"] else "https://schema.org/InStock",
                           "seller": {"@type": "Organization", "name": "Oak & Scroll", "url": ORIGIN + "/"}}}
        if slug in imgs["hero"]:
            prod["image"] = f"{ORIGIN}/previews/{slug}.webp"
        ld_graph.insert(0, prod)
    ld_graph.append({"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q_, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a_)}}
        for q_, a_ in product_faq(etsy, hero)]})
    ld = {"@context": "https://schema.org", "@graph": ld_graph}
    og_image = f"{ORIGIN}/previews/og/{slug}.jpg" if slug in imgs["og"] else None
    extra_head = (f'<meta property="product:price:amount" content="{it["price_usd"] or 0}">\n'
                  '<meta property="product:price:currency" content="USD">') if etsy or hero else ""
    h = head(title_for(name), desc, path, "product" if etsy or hero else "website", og_image, ld, extra_head,
             robots=None if indexable else "noindex,follow",
             scripts=("site", "checkout", "product-page") if hero else ("site", "product-page"))  # trackers: noindex,follow (not in `indexed`)

    media, has_gallery = gallery_html(it, imgs)

    chips = f'<a class="tag" href="/collections/{E(col["slug"])}/">{E(col["name"])}</a>'
    if region in ("CA", "US"):
        hub = "canada" if region == "CA" else "united-states"
        chips += f' <a class="tag moss" href="/collections/{hub}/">{E(REGION_LABEL[region])}</a>'

    notes = []
    if not f.get("english", True):
        notes.append("Language: the title and the Start Here headings are in "
                     f"{'Spanish' if 'Cómo' in f.get('howto_heading', '') else 'French'}; most worksheet labels and instructions are in English.")
    if it["archetype"] == "calculator" and "Tax Tables" in it["sheets"]:
        ins = " ".join(x for v in (f.get("inputs") or {}).values() for x in v).lower()
        if "state tax" in ins or "provincial tax" in ins:
            notes.append("Provincial or state tax is one effective rate you type in on the Calculator sheet. It opens with an "
                         "example rate that is the same in every regional version, so set your own rate first.")
    if fam and len(fam["members"]) > 1:
        notes.append(f'One of {len(fam["members"])} versions that share this layout. '
                     f'<a href="/templates/{E(fam_slug)}/">Compare the versions</a>.')
    if canonical:
        notes.insert(0, f'The full page for this tracker, with both editions, the gallery and all {sum(len(c["checks"]) for c in tested) if tested else ""} '
                        f'checks: <a href="{HERO.LANDING}{"?edition=canada" if slug == HERO.CA else ""}">Debt Payoff Tracker</a>.')
    notes_html = "".join(f'<p class="pnote">{x}</p>' for x in notes) + HERO.successor_note(sys.modules[__name__], by_slug, slug)

    buy_note = ('Paid through Etsy checkout. Etsy handles payment, receipts and sales tax where required; '
                'our <a href="/refunds.html">fix-it promise</a> covers the file.')
    if hero:
        buy = (f'<div class="buy" id="buy">' + HERO.buy_block(sys.modules[__name__], slug, price, "pb", etsy=etsy, live=hero["enabled"]) + '</div>'
               f'<p class="fine buy-note">{HERO.PROMISE}</p>')
        bar = f'<a class="btn btn-sm" href="#buy">{"Buy — " + price if hero["enabled"] else "Get notified"}</a>'
    elif etsy:
        buy = (f'<div class="buy" id="buy"><a class="btn" href="{E(etsy)}" data-buy rel="noopener">Buy on Etsy — {price} '
               f'<span class="arrow" aria-hidden="true">&rarr;</span></a>'
               f'<a class="link-arrow" href="#inside">See every worksheet <span class="arrow" aria-hidden="true">&darr;</span></a></div>'
               f'<p class="fine buy-note">{buy_note}</p>')
        bar = f'<a class="btn btn-sm" href="{E(etsy)}" rel="noopener">Buy on Etsy — {price}</a>'
    else:
        buy = (f'<div class="buy" id="buy">'
               + notify_form("nf", slug, "Coming to our Etsy shop", "This template is not listed on Etsy yet. Leave your email and we will send one message when it is.")
               + f'<a class="link-arrow secondary" href="{ETSY_SHOP_URL}" rel="noopener">Visit our Etsy shop <span aria-hidden="true">↗</span></a></div>'
               f'<p class="fine buy-note">When listed: {buy_note}</p>')
        bar = '<a class="btn btn-sm" href="#buy">Get notified</a>'

    if is_bundle:
        comps = [by_slug[c] for c in it["components"]]
        zinfo = ctx["bundles"].get(slug, {})
        receive = [f"A .zip of {len(comps) + 1} separate .xlsx files ({zinfo.get('bytes', 0) / 1024:,.0f} KB): the {len(comps)} templates listed below, each in full, and a contents workbook",
                   f"The contents workbook has {n} sheets: {D.oxford(it['sheets'])}",
                   "Each file opens in Microsoft Excel 2016 or later and in Google Sheets (File, then Import)",
                   "Delivered as an Etsy digital download once listed; Etsy keeps it in your Purchases",
                   'Licence for personal and household use (<a href="/terms.html#licence">read it</a>)']
        if hero:
            receive[3] = "A download link right after checkout"
    else:
        receive = [f"One .xlsx file with {n} worksheet{'s' if n != 1 else ''}: {E(D.oxford(it['sheets']))}",
                   "Opens in Microsoft Excel 2016 or later and in Google Sheets (File, then Import)",
                   "A download link right after checkout" if hero else "Delivered as an Etsy digital download once listed; Etsy keeps it in your Purchases",
                   'Licence for personal and household use (<a href="/terms.html#licence">read it</a>)']
    if tested:
        nchk = sum(len(c["checks"]) for c in tested)
        ok = all(c["pass"] for c in tested)
        receive.insert(1, f'Tested against {"a worked example" if len(tested) == 1 else str(len(tested)) + " worked examples"}: '
                          f'{nchk} checks, {"all matching" if ok else "see results"} (<a href="#tested">results</a>)')

    hid = it.get("hidden", set())
    vis_idx = {s: k for k, s in enumerate([x for x in it["sheets"] if x not in hid])}
    sheets = "".join(
        f'<li data-sheet="{i}"><span class="s-name">{E(s)}</span><span class="s-note">'
        + (E("Hidden calculation sheet: the engine behind the visible sheets. Nothing to type here.") if s in hid else E(D.sheet_note(s, f)))
        + "</span>"
        + (f'<button type="button" class="s-view" data-show="{vis_idx[s]}">View<span class="sr-only"> the {E(s)} sheet</span></button>' if has_gallery and s not in hid else "")
        + "</li>" for i, s in enumerate(it["sheets"]))

    ins, outs = D.io_lists(f)
    io_html = ""
    if ins or outs:
        def block(rows):
            return "<ul>" + "".join(f'<li><strong>{E(s)}:</strong> {E(D.lc(", ".join(v)))}</li>' for s, v in rows) + "</ul>"
        io_html = ('<section class="io" aria-labelledby="io-title"><p class="eyebrow">Read from the file</p>'
                   '<h2 id="io-title">What you type, and what it works out</h2><div class="io-grid">'
                   + (f'<div><h3>You enter (shaded cells)</h3>{block(ins)}</div>' if ins else "")
                   + (f'<div><h3>It calculates (formula cells)</h3>{block(outs)}</div>' if outs else "")
                   + "</div></section>")

    steps = f.get("steps") or []
    steps_html = ""
    if steps:
        steps_html = ('<section class="howto" aria-labelledby="howto-title"><p class="eyebrow">From the Start Here sheet</p>'
                      '<h2 id="howto-title">How to use it</h2><ol class="howto-list">'
                      + "".join(f"<li><strong>{E(D._rw(t))}.</strong> {E(D._rw(x))}</li>" for t, x in steps[:5]) + "</ol></section>")

    bundle_html = ""
    if is_bundle:
        comps = [by_slug[c] for c in it["components"]]
        total = sum(c["price_usd"] or 0 for c in comps)
        total = round(total, 2)
        save = round(total - (it["price_usd"] or 0), 2)
        rows = "".join(f'<li><a href="/templates/{E(c["slug"])}/">{EN(c["name"])}</a><span class="num">{money(c["price_usd"])}</span></li>' for c in comps)
        saving = (f'<p class="bundle-save">Bought one by one: <span class="num">{money(total)}</span>. '
                  f'As this bundle: <span class="num">{price}</span>. Difference: <strong class="num">{money(save)}</strong>.</p>' if save > 0 else "")
        files = "".join(f"<li><code>{E(x)}</code></li>" for x in ctx["bundles"].get(slug, {}).get("files", []))
        bundle_html = (f'<section class="bundle" aria-labelledby="bundle-title"><p class="eyebrow">In this bundle</p>'
                       f'<h2 id="bundle-title">{len(comps)} templates in one download</h2>'
                       f'<p>Each template is its own workbook and works on its own; the files do not share data. '
                       f'The contents workbook lists every file and adds a 12-month Cash Flow Plan, a Goals list and a Money Calendar.</p>'
                       f'<ul class="bundle-list">{rows}</ul>{saving}'
                       f'<details class="zip-files"><summary>Files in the .zip</summary><ul>{files}</ul></details></section>')

    tested_html = ""
    if tested:
        tested_html = ('<section class="tested" id="tested" aria-labelledby="tested-title"><p class="eyebrow">Worked example</p>'
                       f'<h2 id="tested-title">Tested on {E(ctx["test_date"])}</h2>'
                       + "".join(f'<p class="scenario">{E(c["scenario"])}</p>' + test_table(c) for c in tested)
                       + '<p class="fine">Inputs typed into a copy of this file, recalculated in LibreOffice, and compared with answers '
                         'worked out separately. <a href="/testing.html">All test results</a>.</p></section>')

    fam_html = ""
    if fam and len(fam["members"]) > 1:
        sib = [m for m in fam["members"] if m["slug"] != slug][:8]
        fam_html = (f'<section class="siblings" aria-labelledby="sib-title"><p class="eyebrow">Same layout</p>'
                    f'<h2 id="sib-title">Other versions</h2><ul class="sib-list">'
                    + "".join(f'<li><a href="/templates/{E(m["slug"])}/">{EN(m["name"])}</a><span>{E(REGION_LABEL[m["region"]])} · {money(m["price_usd"])}</span></li>' for m in sib)
                    + f'</ul><p><a class="link-arrow" href="/templates/{E(fam_slug)}/">All {len(fam["members"])} versions compared <span class="arrow" aria-hidden="true">&rarr;</span></a></p></section>')

    faq = ('<section class="pfaq" aria-labelledby="pfaq-title"><p class="eyebrow">Before you buy</p><h2 id="pfaq-title">Compatibility and questions</h2><div class="faq">'
           + "".join(f'<details><summary>{E(q_)}</summary><div class="answer"><p>{a_}</p></div></details>' for q_, a_ in product_faq(etsy, hero))
           + "</div></section>")

    rel = ctx["complements"](it)
    rel_html = ""
    if rel:
        rel_html = ('<section class="section band-paper2" aria-labelledby="rel-title"><div class="wrap"><div class="section-head">'
                    '<div><p class="eyebrow">Pairs well with</p><h2 id="rel-title" class="display-m">The next ledger to keep</h2></div>'
                    '<p class="lede">Templates that answer the question after this one, with the same shading convention.</p></div>'
                    '<div class="cards">' + "".join(static_card(r, colmap[r["collection"]]["name"], imgs) for r in rel) + "</div></div></section>")

    crumb_html = "".join(f'<li><a href="{E(u)}">{E(c)}</a></li>' for c, u in crumbs)
    main = f'''<main id="main" class="product-page">
  <nav class="crumbs wrap" aria-label="Breadcrumb">
    <ol>{crumb_html}<li aria-current="page">{EN(name)}</li></ol>
  </nav>

  <div class="wrap product">
    <div class="product-media">
      {media}
    </div>

    <aside class="product-info" aria-labelledby="p-name">
      <p class="chips">{chips}</p>
      <h1 id="p-name">{EN(name)}</h1>
      <p class="summary">{E(it["summary"])}</p>
      {notes_html}
      <div class="price-line"><span class="amount num"{local_attr(slug) if hero else ""}>{price}</span><span class="cur"><span data-local-cur>USD</span>, one-time{"" if hero else ", on Etsy" if etsy else ", when listed on Etsy"}</span></div>
      {buy}
      <h2 class="receive-title">What you receive</h2>
      <ul class="facts">{"".join(f"<li>{CHECK}<span>{x}</span></li>" for x in receive)}</ul>
      <p class="fine disclaimer">A record-keeping tool. Not financial, tax or legal advice.</p>
    </aside>

    <div class="product-inside">
      <section class="inside" id="inside" aria-labelledby="inside-title">
        <p class="eyebrow">What's inside</p>
        <h2 id="inside-title">{"The contents workbook: " if is_bundle else ""}{n} worksheet{"s" if n != 1 else ""}, in order{f" ({n - len(hid)} visible, {len(hid)} hidden)" if hid else ""}</h2>
        <ol class="sheet-list">{sheets}</ol>
      </section>
      {bundle_html}
      {steps_html}
      {io_html}
      {tested_html}
      {fam_html}
      {faq}
      <!-- REVIEWS SLOT: show real, attributable buyer reviews here once the Etsy listing has them
           (quote with a link to the Etsy review). Never add invented quotes, ratings or counts. -->
    </div>
  </div>

  {rel_html}

  <div class="buybar" data-buybar inert>
    <div class="wrap"><span class="buybar-name">{EN(name)} <span class="num">{price}</span></span>{bar}</div>
  </div>
  <dialog class="lightbox" data-lightbox aria-label="Worksheet, full size"><form method="dialog"><button class="btn btn-sm lb-close" type="submit">Close</button></form><img alt="" data-lightbox-img></dialog>
</main>'''
    out = page(path, h, main)
    # Accuracy gate: the sheet list on the page must be the file's sheet list.
    shown = [html.unescape(x) for x in re.findall(r'<span class="s-name">([^<]+)</span>', out)]
    if shown != workbook_sheets(slug):
        raise SystemExit(f"[sync] FAIL: {slug} page lists {shown}, file has {workbook_sheets(slug)}")
    return out


# ---------------------------------------------------------------- family pages
def words(htmltext):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", htmltext, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.findall(r"[A-Za-z0-9$%][A-Za-z0-9$%'.,/&-]*", html.unescape(t))


def family_page(fslug, fam, ctx):
    rule, members = fam["rule"], sorted(fam["members"], key=lambda m: m["rank"])
    path = f"/templates/{fslug}/"
    name = rule["name"]
    first = members[0]
    f0 = ctx["facts"][first["slug"]]
    colmap, imgs = ctx["colmap"], ctx["imgs"]
    col = colmap[first["collection"]]
    intro = COPY.FAMILIES.get(fslug, "")
    prices = [m["price_usd"] for m in members if m["price_usd"]]
    rng = money(min(prices)) if min(prices) == max(prices) else f"{money(min(prices))} to {money(max(prices))}"
    shared = "".join(f'<li><span class="s-name">{E(s)}</span><span class="s-note">{E(D.sheet_note(s, f0))}</span></li>'
                     for s in f0["sheets"])
    layouts = {tuple(ctx["facts"][m["slug"]]["sheets"]) for m in members}

    def setup_with(m):
        fx = ctx["facts"][m["slug"]]
        for sheet, field in (("Setup", "Category"), ("Goals", "Goal"), ("Budget", "Item"), ("Debts", "Debt"),
                             ("Balances", "Account"), ("Holdings", "Ticker"), ("Milestones", "Milestone"), ("Log", None),
                             ("Expenses", "Vendor"), ("Challenge", None)):
            vals = D.samples(fx, sheet, field)
            if vals:
                return ", ".join(vals[:6])
        if m.get("components"):
            return ", ".join(ctx["by_slug"][c]["name"] for c in m["components"][:5])
        main = next((s for s in fx["sheets"] if s not in ("Start Here", "Lists")), "")
        return D.lc(", ".join(D.fields(fx, "inputs", main, 5)))

    from collections import Counter as _C
    _sc = _C(x for m in members for x in set(ctx["facts"][m["slug"]]["sheets"]))
    common = {x for x, k in _sc.items() if k * 2 > len(members)}  # the family's usual layout

    def differs(m):
        """What sets this version apart, read from its file: extra sheets, a distinctive sheet subtitle, else sample rows."""
        fx = ctx["facts"][m["slug"]]
        parts = []
        extra = [x for x in fx["sheets"] if x not in common and x not in ("Lists",)]
        if extra:
            parts.append("Adds " + D.oxford(extra))
        subs = fx.get("subtitles") or {}
        for sh in fx["sheets"]:
            sub = subs.get(sh)
            if not sub or sh == "Start Here" or sub == m["name"]:
                continue
            same = sum(1 for o in members if (ctx["facts"][o["slug"]].get("subtitles") or {}).get(sh) == sub)
            if same < len(members):
                parts.append(f"{sh}: {sub}")
                break
        if not parts:
            parts.append("Opens with " + setup_with(m))
        return "; ".join(parts)

    cand = [("Region", lambda m: REGION_LABEL[m["region"]], ""),
            ("Key output", lambda m: ctx["by_slug"][m["slug"]]["out"], "c-out"),
            ("What's different", differs, "c-diff"),
            ("Price", lambda m: money(m["price_usd"]), "num")]
    vals = {lab: [fn(m) for m in members] for lab, fn, _ in cand}
    keep = [(lab, cls) for lab, _, cls in cand if len(set(vals[lab])) > 1 or lab == "What's different"]
    same_note = [f"{lab.lower()}: {vals[lab][0]}" for lab, _, _ in cand if len(set(vals[lab])) == 1 and lab != "What's different"]
    head_cells = "".join(f'<th scope="col"{" class=num" if cls == "num" else ""}>{E(lab)}</th>' for lab, cls in keep)
    rows = "".join(
        f'<tr><th scope="row"><a href="/templates/{E(m["slug"])}/">{EN(m["name"])}</a></th>'
        + "".join(f'<td data-label="{E(lab)}"{" class=" + chr(34) + cls + chr(34) if cls else ""}>{E(vals[lab][i])}</td>' for lab, cls in keep)
        + "</tr>" for i, m in enumerate(members))
    same_line = ("Same in every version: " + "; ".join(same_note) + ".") if same_note else ""
    flagships = [m for m in members if m["slug"] in ctx["indexed"]][:3] or members[:3]
    cards = "".join(static_card(m, colmap[m["collection"]]["name"], imgs) for m in flagships)
    tested = [m for m in members if m["slug"] in ctx["tests"]]
    tested_line = ""
    if tested:
        tested_line = (f'<p>Tested against worked examples: ' + ", ".join(f'<a href="/templates/{E(m["slug"])}/#tested">{EN(m["name"])}</a>' for m in tested)
                       + '. Every version is recalculated and scanned for formula errors before release; see <a href="/testing.html">how we test</a>.</p>')
    layout_line = ("All versions share one workbook layout." if len(layouts) == 1 else
                   f"The versions use {len(layouts)} layouts; the sheets below are those of {EN(first['name'])}.")
    desc = (intro[:150].rsplit(" ", 1)[0] + "…") if intro else f"{len(members)} versions of the {name} template, compared."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": f"{name} templates", "description": desc, "url": ORIGIN + path,
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(members), "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": f'{ORIGIN}/templates/{m["slug"]}/', "name": m["name"]} for i, m in enumerate(members)]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Templates", "item": ORIGIN + "/templates.html"},
            {"@type": "ListItem", "position": 2, "name": col["name"], "item": f'{ORIGIN}/collections/{col["slug"]}/'},
            {"@type": "ListItem", "position": 3, "name": name, "item": ORIGIN + path}]}]}
    h = head(title_for(name, " Templates"), desc, path, ld=ld)
    main = f'''<main id="main">
  <header class="page-head wrap">
    <nav class="crumbs" aria-label="Breadcrumb" style="padding-top:0;margin-bottom:1.5rem"><ol><li><a href="/templates.html">Templates</a></li><li><a href="/collections/{E(col["slug"])}/">{E(col["name"])}</a></li><li aria-current="page">{EN(name)}</li></ol></nav>
    <p class="eyebrow">{len(members)} versions · {rng}</p>
    <h1>{EN(name)} templates</h1>
    <p class="lede" style="max-width:62ch">{E(intro)}</p>
  </header>
  <div class="wrap family">
    <section aria-labelledby="var-title">
      <h2 id="var-title" class="h3">Compare the versions</h2>
      <p class="fine">What each version adds or changes, read from its file. {E(same_line)}</p>
      <div class="table-scroll"><table class="var-table stack"><thead><tr><th scope="col">Template</th>{head_cells}</tr></thead><tbody>{rows}</tbody></table></div>
    </section>
    <section class="family-shared" aria-labelledby="shared-title">
      <h2 id="shared-title" class="h3">What every version includes</h2>
      <p>{layout_line} {E(D.lead(first, f0) or "")}</p>
      <ol class="sheet-list">{shared}</ol>
      {tested_line}
    </section>
    <section aria-labelledby="fl-title">
      <h2 id="fl-title" class="h3">Good places to start</h2>
      <div class="cards">{cards}</div>
    </section>
  </div>
  {capture_band("fam", "family-" + fslug, "New versions, once a month.", "One email a month with new templates and a worked example. We will also tell you when these versions reach our Etsy shop.")}
</main>'''
    out = page(path, h, main)
    body = out[out.index('<main id="main">'):out.index("</main>")]
    wc = len(words(body))
    if wc < 300:
        raise SystemExit(f"[sync] FAIL: family page {fslug} has {wc} words of copy (needs 300+)")
    return out, wc


# ---------------------------------------------------------------- collection hubs
def collection_page(slug, title, summary, question, items, ctx, kind="collection"):
    path = f"/collections/{slug}/"
    colmap, imgs = ctx["colmap"], ctx["imgs"]
    n = len(items)
    prices = [i["price_usd"] for i in items if i["price_usd"]]
    guide = COPY.COLLECTIONS.get(slug, {})
    fill = {"count": f"{n:,}", "min": money(min(prices)), "max": money(max(prices))}
    sections = "".join(f'<h3>{E(h3)}</h3><p>{E(p.format(**fill))}</p>' for h3, p in guide.get("guide", []))
    starters = sorted([x for x in items if x["slug"] in ctx["indexed"] or x.get("hero")], key=order_key)[:6]
    if starters:
        sections += ("<h3>Which template answers which question</h3><ul>" + "".join(
            f'<li><a href="{E(href(x))}">{EN(x["name"])}</a> ({money(x["price_usd"])}): {E(x["card"])} '
            f'Key output: {E(D.lc(x["out"]))}.</li>' for x in starters) + "</ul>")
    faqs = guide.get("faq", [])
    faq_html = "".join(f'<details><summary>{E(q)}</summary><div class="answer"><p>{E(a)}</p></div></details>' for q, a in faqs)
    lib = f"/templates.html?region={'CA' if slug == 'canada' else 'US'}" if kind == "region" else f"/templates.html?collection={slug}"
    # H2 groups by type; indexable pages first, then by rank; capped
    groups = {}
    for it in items:
        groups.setdefault(it["archetype"], []).append(it)
    group_html = ""
    for arch, its in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        its = sorted(its, key=lambda x: (not x.get("hero"), x["slug"] not in ctx["indexed"], x["rank"]))
        cards_, seen_f = [], set()
        for it in its:  # at most one card per family; it links to the family comparison
            fs = ctx["of"].get(it["slug"])
            if fs and len(ctx["fams"][fs]["members"]) > 1:
                if fs in seen_f:
                    continue
                seen_f.add(fs)
                cards_.append(family_card(fs, ctx["fams"][fs], it, imgs))
            else:
                cards_.append(static_card(it, colmap[it["collection"]]["name"], imgs))
        shown = cards_[:HUB_GROUP_CAP]
        more = (f'<p class="group-more"><a class="link-arrow" href="{E(lib)}&amp;archetype={E(arch)}">Show all {len(its)} '
                f'{E(ARCH_PLURAL[arch].lower())} in the library <span class="arrow" aria-hidden="true">&rarr;</span></a></p>'
                if len(its) > len(shown) else "")
        n_cards = len(cards_)
        group_html += (f'<section class="hub-group" aria-labelledby="g-{E(arch)}"><h2 id="g-{E(arch)}" class="h3">{E(ARCH_PLURAL[arch])} '
                       f'<span class="num">{len(its)}</span></h2><div class="cards">'
                       + "".join(shown) + f"</div>{more}</section>")
    fams_here = sorted({ctx["of"][it["slug"]] for it in items if it["slug"] in ctx["of"]})
    fam_links = ""
    if fams_here:
        fam_links = ('<section class="hub-families" aria-labelledby="hf-title"><h2 id="hf-title" class="h3">Compare versions</h2><ul class="fam-links">'
                     + "".join(f'<li><a href="/templates/{E(fs)}/">{EN(ctx["fams"][fs]["rule"]["name"])}</a><span class="num">{len(ctx["fams"][fs]["members"])}</span></li>' for fs in fams_here)
                     + "</ul></section>")
    desc = f"{summary} {n:,} spreadsheet templates for Excel and Google Sheets, {fill['min']} to {fill['max']}."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": title, "description": summary, "url": ORIGIN + path,
         "mainEntity": {"@type": "ItemList", "numberOfItems": n, "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": f'{ORIGIN}/templates/{it["slug"]}/'}
             for i, it in enumerate([x for x in items if x["slug"] in ctx["indexed"]][:30])]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Collections", "item": ORIGIN + "/collections.html"},
            {"@type": "ListItem", "position": 2, "name": title, "item": ORIGIN + path}]}]}
    if faqs:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})
    h = head(title_for(title, " Templates"), desc, path, ld=ld)
    q = f'<p class="col-question">{E(question)}</p>' if question else ""
    main = f'''<main id="main">
  <header class="page-head wrap">
    <nav class="crumbs" aria-label="Breadcrumb" style="padding-top:0;margin-bottom:1.5rem"><ol><li><a href="/collections.html">Collections</a></li><li aria-current="page">{EN(title)}</li></ol></nav>
    <p class="eyebrow">{"Region" if kind == "region" else "Collection"} · <span class="num">{n:,}</span> templates · {fill["min"]} to {fill["max"]}</p>
    <h1>{EN(title)}</h1>
    {q}
    <p class="lede">{E(summary)}</p>
    <p><a class="link-arrow" href="{E(lib)}">Search and filter these in the library <span class="arrow" aria-hidden="true">&rarr;</span></a></p>
  </header>
  <div class="wrap hub">
    {ctx["hub_pin"] if any(i["slug"] in HERO.TRACKERS for i in items) else ""}
    <section class="guide" aria-labelledby="guide-title">
      <h2 id="guide-title" class="h3">Buyer's guide</h2>
      <div class="prose">{sections}</div>
    </section>
    {fam_links}
    {group_html}
    {"<section class='pfaq hub-faq' aria-labelledby='hfaq-title'><h2 id='hfaq-title' class='h3'>Questions</h2><div class='faq'>" + faq_html + "</div></section>" if faqs else ""}
  </div>
  {capture_band("hub", "hub-" + slug, "New templates, once a month.", "One email a month with new templates and a worked example. We will also tell you when templates from this collection reach our Etsy shop.")}
</main>'''
    out = page(path, h, main)
    gwords = len(words(sections))
    if gwords < 250:
        print(f"[sync] warning: hub {slug} guide has {gwords} words")
    return out, gwords


# ---------------------------------------------------------------- testing page
def testing_page(tests_report, verify_report):
    path = "/testing.html"
    r = tests_report
    by = {}
    for c in r["results"]:
        by.setdefault(c["slug"], []).append(c)
    summ = "".join(
        f'<tr><th scope="row"><a href="#t-{E(sl)}">{EN(cs[0]["name"])}</a></th><td class="num">{len(cs)}</td>'
        f'<td class="num">{sum(len(c["checks"]) for c in cs)}</td>'
        f'<td class="{"ok" if all(c["pass"] for c in cs) else "bad"}">{"✓ all match" if all(c["pass"] for c in cs) else "✗ see details"}</td></tr>'
        for sl, cs in by.items())
    summary_table = ('<div class="checks test-summary" tabindex="0" role="region" aria-label="Summary of every worked example">'
                     f'<table><caption>Every tested template ({len(by)}), with the number of cases and checks</caption>'
                     '<thead><tr><th scope="col">Template</th><th scope="col" class="num">Cases</th><th scope="col" class="num">Checks</th>'
                     f'<th scope="col">Result</th></tr></thead><tbody>{summ}</tbody></table></div>')
    rows = "".join(
        f'<details class="test-case" id="t-{E(sl)}"><summary><span class="h3">{EN(cs[0]["name"])}</span>'
        f'<span class="tc-n">{sum(len(c["checks"]) for c in cs)} checks · {"all match" if all(c["pass"] for c in cs) else "some differ"}</span></summary>'
        f'<p><a href="/templates/{E(sl)}/">Template page</a></p>'
        + "".join(f'<div id="{E(c["id"])}"><p class="scenario">{E(c["scenario"])}</p>{test_table(c)}</div>' for c in cs)
        + "</details>" for sl, cs in by.items())
    v = verify_report or {}
    date = r.get("run_day", r["run_at"][:10])
    summary = (f'{r["templates"]} templates, {r["cases"]} worked examples, {r["checks"]} checks: '
               f'{r["checks"] - r["failed"]} match, {r["failed"]} differ.')
    vline = (f'All {v.get("files", 0):,} template files were recalculated and scanned on {v.get("run_day", v.get("run_at", "")[:10])}: '
             f'{v.get("clean", 0):,} clean, {len(v.get("issues", []))} with formula errors, across {v.get("formula_cells", 0):,} formula cells.'
             if v else "")
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": "How we test our templates", "url": ORIGIN + path}
    h = head("How We Test Our Templates | Oak & Scroll", f"The worked examples behind {r['templates']} of our templates, and the recalculation and error scan every file goes through.", path, ld=ld)
    main = f'''<main id="main">
  <header class="page-head wrap">
    <p class="eyebrow">Testing · run {E(date)}</p>
    <h1>How we test</h1>
    <p class="lede" style="max-width:62ch">Two checks, published as they ran. {r["templates"]} templates are tested against worked examples; every file is recalculated and scanned for formula errors.</p>
  </header>
  <div class="wrap testing">
    <section aria-labelledby="ts-title"><h2 id="ts-title" class="h3">Results at a glance</h2>
      <p class="fine">{E(summary)} Select a template to jump to its cases below.</p>
      {summary_table}
    </section>
    <div class="prose">
      <h2>1. Worked examples for {r["templates"]} templates</h2>
      <p>For each of these {r["templates"]} templates (the highest-ranked in the catalog, plus the purpose-built calculators, challenges and catch-up planners), a script types a small set of known inputs into a copy of the shipped file, recalculates it headless in LibreOffice ({E(r.get("libreoffice", "")).split(" ")[0] or "LibreOffice"} {E(" ".join(r.get("libreoffice", "").split(" ")[1:2]))}), and compares named result cells with answers worked out separately: by plain arithmetic, a closed-form formula such as the number-of-payments formula, or a month-by-month loop written in the test. The shipped files are not changed. Source: <code>engine/tests/worked_examples.py</code>.</p>
      <p><strong>Result:</strong> {E(summary)}</p>
      <h2>2. Recalculation and error scan for all files</h2>
      <p>Every workbook is reopened, each formula is checked against a list of functions that exist in both Excel and Google Sheets, the file is recalculated in LibreOffice, and every formula cell is scanned for error codes (#REF!, #NAME?, #DIV/0!, #VALUE!, #N/A, #NUM!). {E(vline)}</p>
      <h2>What these tests do not cover</h2>
      <p>The tests run in LibreOffice. We have not run the worked examples inside Microsoft Excel or Google Sheets themselves; the function list keeps formulas to functions both apps have. Templates without a worked example are error-scanned but have no worked example yet. Tax rates, limits and benefit amounts in the files are editable example figures and are not tested for currency. If you find a wrong result, our <a href="/refunds.html">fix-it promise</a> applies.</p>
    </div>
    <section aria-labelledby="td-title"><h2 id="td-title" class="h3">Every case, in full</h2>
      <p class="fine">Open a template to see each scenario and every check.</p>
      {rows}
    </section>
  </div>
</main>'''
    return page(path, h, main)


# ---------------------------------------------------------------- sitemap + static blocks
STATIC_PAGES = ["/", "/templates.html", "/collections.html", "/about.html", "/testing.html", "/journal/",
                "/journal/zero-based-budget.html", "/journal/debt-snowball-vs-avalanche.html",
                "/journal/tfsa-vs-rrsp.html", "/terms.html", "/privacy.html", "/refunds.html"]


def write_sitemap(urls):
    from xml.sax.saxutils import escape
    today = datetime.date.today().isoformat()
    body = "\n".join(f"  <url><loc>{escape(ORIGIN + u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n")
    print(f"[sync] sitemap.xml: {len(urls)} URLs")


def replace_marker(path, name, content):
    p = os.path.join(SITE, path)
    if not os.path.exists(p):
        return
    s = open(p, encoding="utf-8").read()
    s2, n = re.subn(rf"(<!-- @{name} -->).*?(<!-- /@{name} -->)", lambda m: m.group(1) + content + m.group(2), s, flags=re.S)
    if n:
        open(p, "w", encoding="utf-8").write(s2)


def refresh_static(items, cols, ctx):
    replace_marker("templates.html", "total", f"{len(items):,}")
    lo = money(min(i["price_usd"] for i in items if i["price_usd"]))
    for m in ("min-price", "min-price-2", "min-price-3"):
        replace_marker("index.html", m, lo)
    tiles = "".join(f'<a class="collection-card" href="/collections/{E(c["slug"])}/"><span class="idx">{i + 1:02d}</span>'
                    f'<h3>{EN(c["name"])}</h3><p>{E(c["summary"])}</p><span class="count"><span>{c["count"]:,} templates</span>'
                    '<span class="arrow" aria-hidden="true">&rarr;</span></span></a>' for i, c in enumerate(cols))
    replace_marker("index.html", "collections-static", tiles)
    rows = ""
    for i, c in enumerate(cols):
        lead = sorted([x for x in items if x["collection"] == c["slug"]], key=order_key)[0]
        thumb = (f'<a class="col-thumb" href="/collections/{E(c["slug"])}/" tabindex="-1" aria-hidden="true">'
                 f'<img src="/previews/cards/{E(lead["slug"])}.webp" alt="" width="720" height="540" loading="lazy" decoding="async"></a>'
                 if lead["slug"] in ctx["imgs"]["cards"] else "")
        rows += (f'<li><div class="col-row">{thumb}<div><span class="j-n num">{i + 1:02d}</span><h2><a href="/collections/{E(c["slug"])}/">{EN(c["name"])}</a></h2>'
                 f'<p class="col-q">{E(c["question"])}</p><p>{E(c["summary"])}</p><p class="col-count num">{c["count"]:,} templates</p></div></div></li>')
    replace_marker("collections.html", "collections-static", rows)
    # worked-example evidence under the hero (replaces the old inventory strip)
    t = ctx["tests_report"]
    if t:
        picks = []
        want = [("debt-snowball-avalanche-planner", 3), ("debt-snowball-avalanche-planner", 2), ("zero-based-budget", 5),
                ("50-30-20-budget", 5), ("fire-calculator", 1), ("credit-card-payoff-calculator", 2)]
        used = set()
        for slug, k in want:
            for c in t["results"]:
                if c["slug"] == slug and (c["id"], k) not in used and k < len(c["checks"]):
                    if slug == "debt-snowball-avalanche-planner" and (c["id"], k) in used:
                        continue
                    chk = c["checks"][k]
                    picks.append((c, chk)); used.add((c["id"], k))
                    break
        # make the two debt rows snowball + avalanche interest
        debt = [c for c in t["results"] if c["slug"] == "debt-snowball-avalanche-planner"]
        if len(debt) == 2:
            picks = [(debt[0], debt[0]["checks"][3]), (debt[1], debt[1]["checks"][3]), (debt[1], debt[1]["checks"][2])] + \
                    [p for p in picks if p[0]["slug"] != "debt-snowball-avalanche-planner"]
        body = "".join(f'<tr><td><a href="/templates/{E(c["slug"])}/#tested">{EN(c["name"])}</a><span>{E(k["label"])}'
                       + (f' ({"snowball" if "Snowball" in c["scenario"] else "avalanche"})' if c["slug"] == "debt-snowball-avalanche-planner" else "")
                       + f'</span></td><td>{E(fmt_val(k["expected"], k["kind"]))}</td><td>{E(fmt_val(k["actual"], k["kind"]))}</td>'
                       f'<td class="{"ok" if k["pass"] else "bad"}">{"✓" if k["pass"] else "✗"}<span class="sr-only">{" match" if k["pass"] else " differs"}</span></td></tr>' for c, k in picks)
        v = ctx["verify_report"] or {}
        html_block = (f'<div class="evidence-table checks" tabindex="0" role="region" aria-label="Worked-example results"><table><caption>Worked examples, recalculated {E(t.get("run_day", t["run_at"][:10]))}</caption>'
                      '<thead><tr><th scope="col">Template and check</th><th scope="col">Worked answer</th><th scope="col">Template</th><th scope="col"><span class="sr-only">Result</span></th></tr></thead>'
                      f'<tbody>{body}</tbody></table></div>')
        replace_marker("index.html", "evidence-table", html_block)
        replace_marker("index.html", "evidence-summary",
                       f'<strong>{t["templates"]}</strong> templates tested against worked examples: <strong>{t["checks"] - t["failed"]} of {t["checks"]}</strong> checks match. '
                       f'All <strong>{v.get("files", 0):,}</strong> files recalculated and scanned for formula errors: <strong>{v.get("clean", 0):,}</strong> clean.')
        replace_marker("about.html", "evidence-summary",
                       f'{t["templates"]} templates tested against worked examples ({t["checks"] - t["failed"]} of {t["checks"]} checks match); '
                       f'all {v.get("files", 0):,} files recalculated and error-scanned ({v.get("clean", 0):,} clean).')
    # every test count on hand-written pages comes from engine/tests/results.json
    if t:
        n = str(t["templates"])
        for pth in ("index.html", "about.html"):
            replace_marker(pth, "tested-n", n)
            replace_marker(pth, "tested-n-2", n)
        ip = os.path.join(SITE, "index.html")
        s_ = open(ip, encoding="utf-8").read()
        md = ("Budget, debt payoff, savings and net-worth templates for Excel and Google Sheets. No macros, and your data stays "
              f"on your device. {n} templates are tested against published worked examples.")
        s2 = re.sub(r'(<meta (?:name="description"|property="og:description"|name="twitter:description") content=")[^"]*'
                    r'tested against published worked examples\.(")', lambda m: m.group(1) + md + m.group(2), s_)
        if s2 != s_:
            open(ip, "w", encoding="utf-8").write(s2)
    # journal: inline product cards from the catalog and catalog/prices.json (never hand-typed)
    by = {i["slug"]: i for i in items}
    jdir = os.path.join(SITE, "journal")
    for fn in sorted(os.listdir(jdir)):
        if not fn.endswith(".html"):
            continue
        jp = os.path.join(jdir, fn)
        s_ = open(jp, encoding="utf-8").read()

        def card(m):
            it = by.get(m.group(1))
            if not it:
                raise SystemExit(f"[sync] FAIL: journal/{fn} links to unknown template {m.group(1)}")
            img = (f'<div class="thumb"><img src="/previews/cards/{E(it["slug"])}.webp" alt="" width="720" height="540" loading="lazy" decoding="async"></div>'
                   if it["slug"] in ctx["imgs"]["cards"] else '<div class="thumb"></div>')
            where = "on Etsy" if it.get("etsy_url") else "when listed on Etsy"
            return (f'<a class="inline-product" href="/templates/{E(it["slug"])}/">{img}<div><p class="ip-k">Run your own numbers</p>'
                    f'<p class="ip-n">{EN(it["name"])}</p><p class="ip-p">{len(it["sheets"])} worksheets · {E(it["out"])} · '
                    f'{money(it["price_usd"])} {where}</p></div></a>')
        s2 = re.sub(r'<a class="inline-product" href="/templates/([a-z0-9-]+)/">.*?</a>', card, s_, flags=re.S)
        if s2 != s_:
            open(jp, "w", encoding="utf-8").write(s2)
    # About: Person + Organization JSON-LD
    ap_ = os.path.join(SITE, "about.html")
    s_ = open(ap_, encoding="utf-8").read()
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "@id": ORIGIN + "/#org", "name": "Oak & Scroll", "url": ORIGIN + "/",
         "logo": ORIGIN + "/assets/img/apple-touch-icon.png", "email": "hello@oakandscroll.com",
         "founder": {"@id": ORIGIN + "/about.html#joel"},
         "address": {"@type": "PostalAddress", "streetAddress": "815 Safari Rd.", "addressLocality": "Millgrove",
                     "addressRegion": "ON", "postalCode": "L8B 1A4", "addressCountry": "CA"},
         "sameAs": [ETSY_SHOP_URL]},
        {"@type": "Person", "@id": ORIGIN + "/about.html#joel", "name": "Joel Augé", "jobTitle": "Founder",
         "worksFor": {"@id": ORIGIN + "/#org"}, "url": ORIGIN + "/about.html",
         "address": {"@type": "PostalAddress", "addressRegion": "ON", "addressCountry": "CA"}},
        {"@type": "AboutPage", "url": ORIGIN + "/about.html", "name": "About Oak & Scroll", "about": {"@id": ORIGIN + "/#org"}}]}
    block = ('<!-- @about-ld --><script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":"))
             + "</script><!-- /@about-ld -->")
    if "<!-- @about-ld -->" in s_:
        s2 = re.sub(r"<!-- @about-ld -->.*?<!-- /@about-ld -->", lambda m: block, s_, flags=re.S)
    else:
        s2 = s_.replace("</head>", block + "\n</head>", 1)
    if s2 != s_:
        open(ap_, "w", encoding="utf-8").write(s2)
    # founder portrait: swaps in automatically when the owner adds assets/img/joel.jpg
    photo = os.path.exists(os.path.join(SITE, "assets", "img", "joel.jpg"))
    mark = ('<img class="portrait" src="/assets/img/joel.jpg" alt="Joel Augé" width="400" height="500">' if photo else
            '<div class="seal" aria-hidden="true"><span>JA</span></div>')
    for p in ("index.html", "about.html"):
        replace_marker(p, "founder-photo", mark)
    replace_marker("index.html", "founder-byline-mark",
                   '<img class="monogram photo" src="/assets/img/joel.jpg" alt="" width="36" height="36">' if photo
                   else '<span class="monogram" aria-hidden="true">JA</span>')


# ---------------------------------------------------------------- complements
COMPLEMENTS = {"budget": ["savings_goal", "debt", "tracker"], "debt": ["budget", "tracker", "net_worth"],
               "savings_goal": ["budget", "net_worth", "tracker"], "tracker": ["budget", "savings_goal", "planner"],
               "net_worth": ["investment", "debt", "budget"], "investment": ["net_worth", "calculator", "budget"],
               "calculator": ["budget", "savings_goal", "net_worth"], "event_budget": ["savings_goal", "tracker", "budget"],
               "planner": ["budget", "tracker", "savings_goal"], "business_side": ["tracker", "calculator", "budget"]}


def make_complements(by_arch, indexed):
    def f(it):
        out, seen = [], {it["slug"]}
        for a in COMPLEMENTS.get(it["archetype"], ["budget", "savings_goal", "tracker"]):
            for cand in by_arch.get(a, []):
                if cand["slug"] in seen or cand["collection"] == "bundles" or cand["slug"] not in indexed:
                    continue
                if it["region"] != "ALL" and cand["region"] not in ("ALL", it["region"]):
                    continue
                if it["region"] == "ALL" and cand["region"] != "ALL":
                    continue
                out.append(cand); seen.add(cand["slug"]); break
            if len(out) == 3:
                break
        return out
    return f


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-images", action="store_true", help="reuse existing site images")
    a = ap.parse_args()

    raw = unwrap(json.load(open(os.path.join(a.src, "portfolio1000.json"), encoding="utf-8")), ["items", "templates", "portfolio", "products"])
    items, seen = [], set()
    plan_sheets = {}
    for i, rec in enumerate(raw):
        s = slim(rec, i)
        if not s or s["slug"] in seen:
            continue
        seen.add(s["slug"]); items.append(s)
        plan_sheets[s["slug"]] = rec.get("sheets") or []
        # search keywords only (never displayed as product claims)
        s["kw"] = " ".join(t for t in (rec.get("etsy_tags") or [])[:10] if isinstance(t, str))
    items.sort(key=order_key)

    # Prices: catalog/prices.json is the source of truth (owner-approved launch prices); the catalog's own
    # price field is ignored. Only launch_usd is shown; regular prices are not displayed anywhere.
    prices = json.load(open(os.path.join(a.src, "prices.json"), encoding="utf-8"))["prices"]
    for it in items:
        if it["slug"] not in prices:
            raise SystemExit(f"[sync] FAIL: no price for {it['slug']} in catalog/prices.json")
        it["price_usd"] = round(float(prices[it["slug"]]["launch_usd"]), 2)
    etsy_path = os.path.join(a.src, "etsy_urls.json")
    etsy = json.load(open(etsy_path, encoding="utf-8")) if os.path.exists(etsy_path) else {}
    etsy = {k: v for k, v in etsy.items() if isinstance(v, str) and v.startswith("https://www.etsy.com/listing/")}

    facts = load_facts(items)
    plan_diff = 0
    for it in items:
        real = workbook_sheets(it["slug"])
        if real != facts[it["slug"]]["sheets"]:
            raise SystemExit(f"[sync] FAIL: facts for {it['slug']} are stale ({facts[it['slug']]['sheets']} vs {real}); run engine/facts.py")
        it["sheets"] = real
        hs = hidden_sheets(it["slug"])
        if hs:
            it["hidden"] = hs
            it["nsheets"] = len(real) - len(hs)
        plan_diff += plan_sheets.get(it["slug"]) != real
        f = facts[it["slug"]]
        if it["slug"] in etsy:
            it["etsy_url"] = etsy[it["slug"]]
        it["out"] = D.card_line(it, f)
    print(f"[sync] {len(items)} templates; sheet lists read from the .xlsx files "
          f"({plan_diff} differ from the catalog plan, which the site no longer uses); {len(etsy)} Etsy listing URLs")

    by_slug = {it["slug"]: it for it in items}
    missing_hero = [s_ for s_ in HERO.HERO_SLUGS if s_ not in by_slug or not by_slug[s_].get("hero")]
    if missing_hero:
        raise SystemExit(f"[sync] FAIL: hero products missing or not marked hero in the catalog: {missing_hero}")
    by_slug[HERO.US]["url"] = HERO.LANDING
    by_slug[HERO.CA]["url"] = HERO.LANDING + "?edition=canada"
    for it in items:
        f = facts[it["slug"]]
        if it["collection"] == "bundles" and it.get("components"):
            comps = [by_slug[c]["name"] for c in it["components"] if c in by_slug]
            it["summary"] = (f"A .zip of {len(comps) + 1} separate .xlsx workbooks: {D.oxford(comps)}, plus a contents workbook "
                             "with a 12-month Cash Flow Plan, Goals and a Money Calendar. Each template works on its own.")
            it["card"] = f"{len(comps)} templates in one .zip, plus a contents workbook."
        elif it.get("hero") and it.get("catalog_summary"):
            # Hero trackers: the describe.py lead is written for the 8-debt planner layout, so the catalog summary
            # (written from framework/HERO_SPEC.md and checked against the file) is used instead.
            it["summary"] = it["catalog_summary"]
            it["card"] = HERO.CARD_LINES.get(it["slug"]) or D.short_summary(it, f)
        else:
            it["summary"] = D.lead(it, f)
            it["card"] = D.short_summary(it, f)

    cols = []
    cpath = os.path.join(a.src, "collections.json")
    for c in unwrap(json.load(open(cpath, encoding="utf-8")), ["collections", "items"]):
        name = c.get("name") or c.get("slug")
        slug = slugify(c.get("slug") or name)
        if slug in REGION_COLLECTIONS:
            continue
        cols.append({"slug": slug, "name": name, "summary": SUMMARY_OVERRIDES.get(slug, c.get("summary") or "")})
    known = {c["slug"] for c in cols}
    for c in EXTRA_COLLECTIONS:
        if c["slug"] not in known:
            cols.append(dict(c)); known.add(c["slug"])
    for c in cols:
        c["question"] = QUESTIONS.get(c["slug"], "")
        c["count"] = sum(1 for it in items if it["collection"] == c["slug"])
    cols = [c for c in cols if c["count"]]
    colmap = {c["slug"]: c for c in cols}

    fams, of = FAM.assign(items)
    for fs in fams:
        if fs in by_slug:
            raise SystemExit(f"[sync] FAIL: family slug {fs} collides with a template slug")
    indexed = {it["slug"] for it in items if FAM.indexable(it, of)}
    # A page whose name repeats a higher-ranked indexed page is the same product under the same title: keep one indexed.
    seen_names, demoted = set(), []
    for it in sorted(items, key=order_key):
        if it["slug"] in indexed:
            if it["name"] in seen_names:
                indexed.discard(it["slug"]); demoted.append(it["slug"])
            seen_names.add(it["name"])
    # The two tracker editions are canonicalised to the landing page, which is the indexed URL.
    indexed -= set(HERO.TRACKERS)
    if demoted:
        print(f"[sync] {len(demoted)} pages repeat a higher-ranked page's name; set to noindex,follow: {demoted}")
    for it in items:
        if it["slug"] in of:
            it["fam"] = of[it["slug"]]
    print(f"[sync] {len(fams)} families hold {len(of)} templates; {len(indexed)} product pages indexable")
    if a.dry_run:
        return 0

    # Name-vs-file gate: every promise in a name or summary must be backed by the file.
    sys.path.insert(0, ENGINE)
    import namecheck
    missed = namecheck.selftest()
    nc = namecheck.run()
    if missed or nc["failed"]:
        raise SystemExit(f"[sync] FAIL: namecheck: {len(nc['failed'])} templates promise what the file lacks "
                         f"({sorted(nc['failed'])[:8]}); selftest misses {missed}")
    print(f"[sync] namecheck: {nc['checked']} templates, {nc['rules']} rules, 0 failing")

    # Meta descriptions: unique across indexed product pages. Shared summaries get the template's own name in front.
    from collections import Counter
    base = {it["slug"]: clip(it["summary"]) for it in items}
    cnt = Counter(base[s_] for s_ in indexed)
    for it in items:
        d_ = base[it["slug"]]
        if cnt[d_] > 1:
            d_ = clip(f'{it["name"]}: {it["summary"]}')
        it["meta"] = d_
    dup = [d_ for d_, k in Counter(it["meta"] for it in items if it["slug"] in indexed).items() if k > 1]
    if dup:
        raise SystemExit(f"[sync] FAIL: {len(dup)} indexed product pages share a meta description, e.g. {dup[0]!r}")
    print(f"[sync] meta descriptions: {sum(1 for x in cnt.values() if x > 1)} shared summaries made unique with the template name")

    imgs = sync_images(items, indexed | set(HERO.TRACKERS), skip=a.skip_images)
    bundles = build_bundles(items, by_slug)

    tpath = os.path.join(ENGINE, "tests", "results.json")
    vpath = os.path.join(ENGINE, "tests", "verify_all.json")
    tests_report = json.load(open(tpath)) if os.path.exists(tpath) else None
    verify_report = json.load(open(vpath)) if os.path.exists(vpath) else None
    tests = {}
    if tests_report:
        for c in tests_report["results"]:
            c["name"] = by_slug[c["slug"]]["name"]
            tests.setdefault(c["slug"], []).append(c)
    from zoneinfo import ZoneInfo
    def local_day(iso):  # dates are shown in Ontario time, where the work is done
        return datetime.datetime.fromisoformat(iso).astimezone(ZoneInfo("America/Toronto")).strftime("%-d %B %Y")
    test_date = local_day(tests_report["run_at"]) if tests_report else ""
    if tests_report:
        tests_report["run_day"] = test_date
    if verify_report:
        verify_report["run_day"] = local_day(verify_report["run_at"])

    slim_out = []
    for it in items:
        rec = {k: it[k] for k in ("rank", "slug", "name", "collection", "archetype", "region", "price_usd", "sheets", "card", "out") if k in it}
        for k in ("components", "etsy_url", "fam", "kw", "hero", "url", "nsheets"):
            if it.get(k):
                rec[k] = it[k]
        if it["slug"] in tests:
            rec["tested"] = 1
        slim_out.append(rec)
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
    with open(os.path.join(SITE, "data", "catalog.json"), "w", encoding="utf-8") as fh:
        json.dump({"generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "count": len(items), "items": slim_out}, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(SITE, "data", "collections.json"), "w", encoding="utf-8") as fh:
        json.dump([{k: c[k] for k in ("slug", "name", "summary", "question")} for c in cols], fh, ensure_ascii=False, indent=1)

    by_arch = {}
    for it in items:
        by_arch.setdefault(it["archetype"], []).append(it)
    ctx = {"colmap": colmap, "by_slug": by_slug, "imgs": imgs, "of": of, "fams": fams, "indexed": indexed,
           "tests": tests, "test_date": test_date, "bundles": bundles, "facts": facts,
           "complements": make_complements(by_arch, indexed), "tests_report": tests_report, "verify_report": verify_report,
           "checkout": HERO.checkout_cfg(SITE),
           "released": load_released()}
    me = sys.modules[__name__]
    imgs_hero = HERO.sync_hero_images(SITE, PREV_SRC)
    ctx["hub_pin"] = HERO.hub_pin(me, ctx, imgs_hero)
    ldir = os.path.join(SITE, HERO.LANDING.strip("/"))
    os.makedirs(ldir, exist_ok=True)
    with open(os.path.join(ldir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(HERO.landing_page(me, ctx, imgs_hero, TDIR))
    replace_marker("index.html", "hero-product", HERO.home_band(me, ctx, imgs_hero))
    print(f"[sync] hero: {HERO.LANDING} written; checkout {'ON' if ctx['checkout']['enabled'] else 'off (notify state)'}")

    tdir = os.path.join(SITE, "templates")
    if os.path.isdir(tdir):
        shutil.rmtree(tdir)
    for it in items:
        d = os.path.join(tdir, it["slug"]); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(product_page(it, facts[it["slug"]], ctx))
    fam_words = {}
    for fs, fam in fams.items():
        d = os.path.join(tdir, fs); os.makedirs(d, exist_ok=True)
        out, wc = family_page(fs, fam, ctx)
        fam_words[fs] = wc
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)
    # Old URLs of moved templates: GitHub Pages has no server redirects, so a meta-refresh page with a canonical link.
    for rec in raw:
        for old in rec.get("redirect_from") or []:
            new = f"/templates/{rec['slug']}/"
            d = os.path.join(tdir, old); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
                '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                f'<title>{E(rec["name"])} | Oak &amp; Scroll</title>\n'
                f'<link rel="canonical" href="{ORIGIN}{new}">\n<meta name="robots" content="noindex,follow">\n'
                f'<meta http-equiv="refresh" content="0; url={new}">\n</head>\n<body>\n'
                f'<p>This template has moved to <a href="{new}">{E(rec["name"])}</a>.</p>\n</body>\n</html>\n')
            print(f"[sync] redirect /templates/{old}/ -> {new}")
    print(f"[sync] family pages: {len(fams)}, words of copy min {min(fam_words.values())}, median {sorted(fam_words.values())[len(fam_words) // 2]}")

    cdir = os.path.join(SITE, "collections")
    if os.path.isdir(cdir):
        shutil.rmtree(cdir)
    hub_urls, guide_words = [], {}
    for c in cols:
        d = os.path.join(cdir, c["slug"]); os.makedirs(d, exist_ok=True)
        members = [it for it in items if it["collection"] == c["slug"]]
        out, gw = collection_page(c["slug"], c["name"], c["summary"], c["question"], members, ctx)
        guide_words[c["slug"]] = gw
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)
        hub_urls.append(f"/collections/{c['slug']}/")
    for hub in REGION_HUBS:
        d = os.path.join(cdir, hub["slug"]); os.makedirs(d, exist_ok=True)
        members = [it for it in items if it["region"] == hub["code"]]
        out, gw = collection_page(hub["slug"], hub["name"], hub["summary"], "", members, ctx, kind="region")
        guide_words[hub["slug"]] = gw
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)
        hub_urls.append(f"/collections/{hub['slug']}/")
    print(f"[sync] hubs: {len(hub_urls)}; buyer's-guide words {min(guide_words.values())}–{max(guide_words.values())}")

    if tests_report:
        open(os.path.join(SITE, "testing.html"), "w", encoding="utf-8").write(testing_page(tests_report, verify_report))

    urls = STATIC_PAGES[:1] + [HERO.LANDING] + STATIC_PAGES[1:] + hub_urls + [f"/templates/{fs}/" for fs in fams] + [f"/templates/{it['slug']}/" for it in items if it["slug"] in indexed]
    write_sitemap(urls)
    refresh_static(items, cols, ctx)
    print(f"[sync] wrote {len(items)} product pages ({len(indexed)} indexable, {len(items) - len(indexed)} noindex,follow), "
          f"{len(fams)} family pages, {len(hub_urls)} hubs")
    with open(os.path.join(SITE, "data", "build_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"indexable_products": len(indexed), "noindex_products": len(items) - len(indexed), "families": len(fams),
                   "family_words": fam_words, "hub_guide_words": guide_words, "etsy_listings": len(etsy),
                   "sitemap_urls": len(urls), "partial_translations": sorted(s for s, f in facts.items() if not f.get("english", True))},
                  fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
