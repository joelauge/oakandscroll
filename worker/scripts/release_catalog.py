#!/usr/bin/env python3
"""Release catalog templates for direct checkout, in batches, only once their worked-example tests pass.

A template is releasable when:
  - every worked-example case for it in engine/tests/results.json passes,
  - engine/tests/verify_all.json reports no formula errors for the run,
  - its file exists (templates/<slug>.xlsx, or templates/bundles/<slug>.zip for bundles),
  - it is not one of the hand-built hero products (those live in src/products.js).

For each released slug this script
  1. creates a Stripe product with its price (idempotent: one Idempotency-Key per mode and slug),
  2. records ids in worker/catalog_release.json (the manifest; committed),
  3. regenerates worker/src/catalog_products.js (what the Worker sells) and site/data/released.json
     (which product pages get a Buy button),
  4. with --upload, puts the files into the FILES KV namespace.

    python3 worker/scripts/release_catalog.py --mode test --dry-run          # what batch would go out
    python3 worker/scripts/release_catalog.py --mode test --batch b1         # create sandbox products
    python3 worker/scripts/release_catalog.py --mode live --batch b1 --upload
    python3 worker/scripts/release_catalog.py --generate-only                # rewrite JS/JSON from the manifest

Keys come from /root/.secrets/oakandscroll.env (STRIPE_SECRET_KEY_TEST / STRIPE_SECRET_KEY_LIVE) and are never printed.
A restricted key needs Products: write and Prices: write.
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.dirname(HERE)
ROOT = os.path.dirname(WORKER)
TDIR = os.path.join(ROOT, "templates")
CATALOG = os.path.join(ROOT, "site", "data", "catalog.json")
RESULTS = os.path.join(ROOT, "engine", "tests", "results.json")
VERIFY = os.path.join(ROOT, "engine", "tests", "verify_all.json")
MANIFEST = os.path.join(WORKER, "catalog_release.json")
OUT_JS = os.path.join(WORKER, "src", "catalog_products.js")
OUT_SITE = os.path.join(ROOT, "site", "data", "released.json")
SECRETS = "/root/.secrets/oakandscroll.env"
ORIGIN = "https://oakandscroll.com"
TAX_CODE = "txcd_10503000"  # digital goods, downloaded, non-subscription (same as the hero products)
HERO = {"debt-payoff-tracker", "debt-payoff-tracker-canada", "debt-free-kit", "debt-free-kit-canada"}
EDITION = {"US": "US edition", "CA": "Canada edition", "ALL": ""}
KV_LIMIT = 25 * 1024 * 1024

START_XLSX = ("Open the file in Excel 2016 or later, or in Google Sheets (File, then Import, then Upload). "
              "Start on the Start Here sheet: it lists what to fill in and in which order, and the sample figures "
              "show how each sheet works until you replace them with your own.")
START_ZIP = ("Unzip the download first. Open the contents workbook to see what each file does, then open each "
             "template in Excel 2016 or later or in Google Sheets and start on its Start Here sheet.")


def load_env():
    env = {}
    if os.path.exists(SECRETS):
        for line in open(SECRETS, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def file_for(it):
    if it.get("collection") == "bundles" and it.get("components"):
        return os.path.join(TDIR, "bundles", f"{it['slug']}.zip"), "application/zip"
    return os.path.join(TDIR, f"{it['slug']}.xlsx"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def releasable(items):
    """(ok, held) lists: ok = slugs that pass every gate; held = {slug: reason}."""
    res = json.load(open(RESULTS))
    ver = json.load(open(VERIFY))
    verify_clean = ver.get("files") and ver.get("clean") == ver.get("files") and not ver.get("issues")
    cases = {}
    for c in res["results"]:
        cases.setdefault(c["slug"], []).append(bool(c["pass"]))
    ok, held = [], {}
    for it in items:
        s = it["slug"]
        if s in HERO:
            continue
        path, _ = file_for(it)
        if s not in cases:
            held[s] = "no worked-example test yet"
        elif not all(cases[s]):
            held[s] = "a worked-example check fails"
        elif any(c not in cases or not all(cases[c]) for c in it.get("components") or []):
            held[s] = "a template inside the bundle has no passing test yet"
        elif not verify_clean:
            held[s] = "formula verification is not clean"
        elif not os.path.exists(path):
            held[s] = "file missing"
        elif os.path.getsize(path) > KV_LIMIT:
            held[s] = "file over 25 MiB"
        else:
            ok.append(s)
    return ok, held


def product_name(it):
    ed = EDITION.get(it.get("region"), "")
    return f"{it['name']} ({ed})" if ed else it["name"]


def stripe_post(key, path, data, idem):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(f"https://api.stripe.com/v1/{path}", data=body, method="POST")
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{key}:".encode()).decode())
    req.add_header("Idempotency-Key", idem)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            err = json.load(e).get("error", {})
            if e.code == 429 or e.code >= 500:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise SystemExit(f"[release] Stripe refused {path}: {err.get('code')} {err.get('message', '')[:300]}")
    raise SystemExit("[release] Stripe kept rate-limiting; re-run to continue (calls are idempotent)")


def create_product(key, mode, it, amount):
    s = it["slug"]
    data = {
        "name": product_name(it),
        "tax_code": TAX_CODE,
        "url": f"{ORIGIN}/templates/{s}/",
        "description": (f"Excel and Google Sheets workbook (.xlsx), {len(it['sheets'])} sheets. Instant download."
                        if not it.get("components") else
                        f"A .zip of {len(it['components'])} Excel and Google Sheets workbooks. Instant download."),
        "metadata[slug]": s,
        "metadata[edition]": {"US": "us", "CA": "canada"}.get(it.get("region"), "general"),
        "metadata[collection]": it.get("collection", ""),
        "default_price_data[currency]": "usd",
        "default_price_data[unit_amount]": str(amount),
        "default_price_data[tax_behavior]": "exclusive",
    }
    if os.path.exists(os.path.join(ROOT, "docs", "previews", f"{s}.webp")):
        data["images[0]"] = f"{ORIGIN}/previews/{s}.webp"
    p = stripe_post(key, "products", data, f"os-catalog-{mode}-{s}-v1")
    return p["id"], p["default_price"] if isinstance(p["default_price"], str) else p["default_price"]["id"]


def generate(manifest, by_slug):
    rel = {s: r for s, r in sorted(manifest["products"].items()) if r.get("price", {}).get("live") or r.get("price", {}).get("test")}
    lines = ["/* GENERATED by worker/scripts/release_catalog.py from worker/catalog_release.json. Do not edit by hand. */",
             "const XLSX = \"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\";",
             "const ZIP = \"application/zip\";",
             f"const START_XLSX = {json.dumps(START_XLSX)};",
             f"const START_ZIP = {json.dumps(START_ZIP)};",
             "export const CATALOG_PRODUCTS = {"]
    for s, r in rel.items():
        zip_ = r["file"].endswith(".zip")
        lines.append(f"  {json.dumps(s)}: {{ name: {json.dumps(r['name'])}, page: {json.dumps('/templates/' + s + '/')}, "
                     f"amount: {r['amount']}, currency: \"usd\", "
                     f"price: {{ test: {json.dumps(r['price'].get('test'))}, live: {json.dumps(r['price'].get('live'))} }}, "
                     f"files: [{{ key: {json.dumps(r['file'])}, type: {'ZIP' if zip_ else 'XLSX'} }}], "
                     f"startHere: {'START_ZIP' if zip_ else 'START_XLSX'} }},")
    lines.append("};")
    open(OUT_JS, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    # The site shows a live Buy button only where the live price exists.
    live = {s: {"amount": r["amount"], "batch": r.get("batch")} for s, r in rel.items() if r["price"].get("live")}
    json.dump({"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "count": len(live), "slugs": live},
              open(OUT_SITE, "w"), indent=1, sort_keys=True)
    print(f"[release] wrote {os.path.relpath(OUT_JS, ROOT)} ({len(rel)} products) and {os.path.relpath(OUT_SITE, ROOT)} ({len(live)} live)")


def upload(manifest, slugs):
    """Bulk-put files into KV (base64), skipping files whose bytes are already there."""
    todo = []
    for s in slugs:
        r = manifest["products"][s]
        path = os.path.join(ROOT, r["path"])
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if r.get("uploaded_sha256") == digest:
            continue
        todo.append((s, r["file"], path, digest))
    if not todo:
        print("[release] KV: nothing new to upload")
        return
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        payload = [{"key": k, "value": base64.b64encode(open(p, "rb").read()).decode(), "base64": True} for _, k, p, _ in chunk]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(payload, f)
            tmp = f.name
        try:
            subprocess.run(["npx", "wrangler", "kv", "bulk", "put", "--binding", "FILES", "--remote", tmp],
                           cwd=WORKER, check=True, stdout=subprocess.DEVNULL)
        finally:
            os.unlink(tmp)
        for s, _, _, d in chunk:
            manifest["products"][s]["uploaded_sha256"] = d
        save(manifest)
        print(f"[release] KV: uploaded {i + len(chunk)}/{len(todo)}")


def save(manifest):
    tmp = MANIFEST + ".tmp"
    json.dump(manifest, open(tmp, "w"), indent=1, sort_keys=True)
    os.replace(tmp, MANIFEST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("test", "live"))
    ap.add_argument("--batch", help="batch label recorded in the manifest, e.g. b1")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--slugs", help="comma list to restrict the batch (each must still pass the gates)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--generate-only", action="store_true")
    a = ap.parse_args()

    items = json.load(open(CATALOG))["items"]
    by_slug = {it["slug"]: it for it in items}
    manifest = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {"tax_code": TAX_CODE, "products": {}}
    if a.generate_only:
        generate(manifest, by_slug)
        return
    if not a.mode:
        raise SystemExit("--mode is required")

    ok, held = releasable(items)
    if a.slugs:
        want = set(a.slugs.split(","))
        ok = [s for s in ok if s in want]
    todo = [s for s in ok if not manifest["products"].get(s, {}).get("price", {}).get(a.mode)]
    if a.limit:
        todo = todo[:a.limit]
    reasons = {}
    for r in held.values():
        reasons[r] = reasons.get(r, 0) + 1
    print(f"[release] releasable {len(ok)}; already in {a.mode}: {len(ok) - len([s for s in ok if s in todo]) if not a.limit else '-'}; "
          f"to create now: {len(todo)}; held back: {len(held)} {reasons}")
    if a.dry_run:
        for s in todo[:15]:
            it = by_slug[s]
            print(f"   {s:44s} ${it['price_usd']:>6}  {product_name(it)}")
        if len(todo) > 15:
            print(f"   … and {len(todo) - 15} more")
        return

    key = load_env().get(f"STRIPE_SECRET_KEY_{a.mode.upper()}")
    if not key:
        raise SystemExit(f"[release] STRIPE_SECRET_KEY_{a.mode.upper()} not set in {SECRETS}")
    for n, s in enumerate(todo, 1):
        it = by_slug[s]
        path, _ = file_for(it)
        amount = int(round(float(it["price_usd"]) * 100))
        rec = manifest["products"].setdefault(s, {"price": {}, "product": {}})
        if rec.get("amount") not in (None, amount):
            raise SystemExit(f"[release] {s}: catalog price {amount} differs from released {rec['amount']}; handle price changes by hand")
        prod, price = create_product(key, a.mode, it, amount)
        rec.update({"name": product_name(it), "amount": amount, "file": os.path.basename(path), "path": os.path.relpath(path, ROOT),
                    "batch": rec.get("batch") or a.batch or "", "released_at": rec.get("released_at") or dt.date.today().isoformat()})
        rec["product"][a.mode] = prod
        rec["price"][a.mode] = price
        save(manifest)
        if n % 10 == 0 or n == len(todo):
            print(f"[release] {a.mode}: {n}/{len(todo)} products created")
    generate(manifest, by_slug)
    if a.upload:
        upload(manifest, [s for s in ok if s in manifest["products"]])


if __name__ == "__main__":
    main()
