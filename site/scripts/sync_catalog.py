#!/usr/bin/env python3
"""Copy and slim the catalog agent's output into the static site's data files.

Reads (defaults, relative to this repo):
  ../../catalog/portfolio1000.json   full portfolio (list, or {"items"|"templates"|"portfolio": [...]})
  ../../catalog/collections.json     collections (list, or {"collections": [...]}) - optional
Writes:
  ../data/catalog.json      {"generated": ISO time, "count": N, "items": [ slim records ]}
  ../data/collections.json  [ {slug, name, summary} ]
  ../sitemap.xml            static pages + one URL per template
  ../previews/manifest.json slugs that have a /previews/<slug>.png (others get a generated SVG)

Slim record schema (what the site reads):
  {rank, slug, name, collection, archetype, summary, region, price_usd, sheets[]}
  plus optional pass-through: gsheet_copy_url, etsy_url

Field names in the source are matched loosely (e.g. "title" -> name,
"price" -> price_usd, "tabs" -> sheets) so small schema drift does not break
the site. Records without a usable slug and name are skipped and reported.

Usage:
  python3 scripts/sync_catalog.py [--src DIR] [--dry-run]
"""
import argparse, datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, ".."))
DEFAULT_SRC = os.path.normpath(os.path.join(SITE, "..", "catalog"))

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


def slim(rec, i):
    slug = pick(rec, "slug") or (slugify(pick(rec, "name")) if pick(rec, "name") else None)
    name = pick(rec, "name")
    if not slug or not name:
        return None
    sheets = pick(rec, "sheets") or []
    if sheets and isinstance(sheets[0], dict):
        sheets = [s.get("name") or s.get("title") for s in sheets]
    price = pick(rec, "price_usd")
    try:
        price = round(float(str(price).replace("$", "")), 2) if price is not None else None
    except ValueError:
        price = None
    summary = str(pick(rec, "summary") or "").strip()
    if len(summary) > 280:
        summary = summary[:277].rsplit(" ", 1)[0] + "..."
    coll = pick(rec, "collection") or "uncategorised"
    out = {
        "rank": int(pick(rec, "rank") or i + 1),
        "slug": slugify(slug),
        "name": str(name).strip(),
        "collection": slugify(coll),
        "archetype": str(pick(rec, "archetype") or "Template").strip(),
        "summary": summary,
        "region": str(pick(rec, "region") or "Global").strip(),
        "price_usd": price,
        "sheets": [str(s) for s in sheets if s],
    }
    for k in PASS_THROUGH:
        if rec.get(k):
            out[k] = rec[k]
    return out


STATIC_PAGES = ["/", "/templates.html", "/collections.html", "/about.html", "/journal/",
                "/journal/zero-based-budget.html", "/journal/debt-snowball-vs-avalanche.html",
                "/journal/tfsa-vs-rrsp.html"]


def write_sitemap(items, origin="https://oakandscroll.com"):
    from xml.sax.saxutils import escape
    today = datetime.date.today().isoformat()
    urls = [origin + p for p in STATIC_PAGES] + [f"{origin}/template.html?slug={i['slug']}" for i in items]
    body = "\n".join(f"  <url><loc>{escape(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n")


def write_preview_manifest():
    d = os.path.join(SITE, "previews"); os.makedirs(d, exist_ok=True)
    slugs = sorted(f[:-4] for f in os.listdir(d) if f.endswith(".png"))
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"slugs": slugs}, f)
    print(f"[sync] previews/manifest.json lists {len(slugs)} preview images")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not a.dry_run:
        write_preview_manifest()

    port = os.path.join(a.src, "portfolio1000.json")
    if not os.path.exists(port):
        print(f"[sync] {port} not found; leaving sample data in place.")
        sample = json.load(open(os.path.join(SITE, "data", "catalog.json"), encoding="utf-8"))
        if not a.dry_run:
            write_sitemap(sample["items"] if isinstance(sample, dict) else sample)
            print("[sync] rebuilt sitemap.xml from current data/catalog.json")
        return 0
    raw = unwrap(json.load(open(port, encoding="utf-8")), ["items", "templates", "portfolio", "products"])
    items, skipped, seen = [], 0, set()
    for i, rec in enumerate(raw):
        s = slim(rec, i)
        if not s or s["slug"] in seen:
            skipped += 1
            continue
        seen.add(s["slug"]); items.append(s)
    items.sort(key=lambda r: r["rank"])

    cpath = os.path.join(a.src, "collections.json")
    cols = []
    if os.path.exists(cpath):
        for c in unwrap(json.load(open(cpath, encoding="utf-8")), ["collections", "items"]):
            name = c.get("name") or c.get("title") or c.get("slug")
            cols.append({"slug": slugify(c.get("slug") or name), "name": name,
                         "summary": c.get("summary") or c.get("description") or ""})
    known = {c["slug"] for c in cols}
    for it in items:  # derive any collection missing from collections.json
        if it["collection"] not in known:
            known.add(it["collection"])
            cols.append({"slug": it["collection"], "name": it["collection"].replace("-", " ").title(), "summary": ""})

    cat = {"generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "count": len(items), "items": items}
    print(f"[sync] {len(items)} templates, {len(cols)} collections, {skipped} skipped")
    if a.dry_run:
        return 0
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
    with open(os.path.join(SITE, "data", "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(cat, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(SITE, "data", "collections.json"), "w", encoding="utf-8") as f:
        json.dump(cols, f, ensure_ascii=False, indent=1)
    write_sitemap(items)
    print("[sync] wrote data/catalog.json, data/collections.json and sitemap.xml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
