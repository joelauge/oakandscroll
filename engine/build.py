#!/usr/bin/env python3
"""Oak & Scroll template builder.

    python engine/build.py --catalog catalog/top100.json [--limit N] [--slug X]
                           [--out templates] [--verify] [--previews]

Writes templates/<slug>.xlsx per catalog entry plus templates/manifest.json.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
import traceback
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from archetypes import build_workbook  # noqa: E402
from kit import slugify  # noqa: E402

ROOT = os.path.dirname(HERE)


def load_catalog(path):
    with open(path) as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        for key in ("items", "entries", "templates", "catalog", "products"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = list(data.values()) if all(isinstance(v, dict) for v in data.values()) else []
    return [d for d in data if isinstance(d, dict)]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_one(spec, out_dir, anchor, edition=None):
    slug = str(spec.get("slug") or slugify(spec.get("name") or "template"))
    spec = dict(spec, slug=slug)
    book, arch = build_workbook(spec, anchor=anchor, edition=edition)
    path = os.path.join(out_dir, f"{slug}.xlsx")
    book.save(path)
    with zipfile.ZipFile(path) as z:
        charts = len([n for n in z.namelist() if n.startswith("xl/charts/chart")])
    return {
        "slug": slug,
        "filename": os.path.basename(path),
        "name": book.name,
        "archetype": arch,
        "region": book.region["key"],
        "bytes": os.path.getsize(path),
        "sheets": book.wb.sheetnames,
        "requested_sheets": spec.get("sheets") if isinstance(spec.get("sheets"), list) else None,
        "charts": charts,
        "sha": sha256(path),
        "rank": spec.get("rank"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--slug", action="append", help="build only this slug (repeatable)")
    ap.add_argument("--out", default=os.path.join(ROOT, "templates"))
    ap.add_argument("--anchor", default="2027-01-01", help="sample-data anchor date (YYYY-MM-DD)")
    ap.add_argument("--verify", action="store_true", help="LibreOffice recalc + error scan")
    ap.add_argument("--previews", action="store_true", help="render preview PNGs")
    ap.add_argument("--manifest", default=None, help="manifest path (default <out>/manifest.json)")
    ap.add_argument("--edition", default="site", choices=["site", "etsy"],
                    help="etsy: no oakandscroll.com in headers/footers/Start Here; output to <out>/etsy/")
    ap.add_argument("--ranks", default=None, help="only build catalog ranks in this range, e.g. 1-100")
    args = ap.parse_args(argv)
    if args.edition == "etsy" and args.out == os.path.join(ROOT, "templates"):
        args.out = os.path.join(ROOT, "templates", "etsy")

    anchor = dt.date.fromisoformat(args.anchor)
    entries = load_catalog(args.catalog)
    index = {str(e.get("slug")): {"name": e.get("name"), "summary": e.get("summary")} for e in entries}
    for extra in ("portfolio1000.json", "top100.json"):
        pth = os.path.join(os.path.dirname(os.path.abspath(args.catalog)), extra)
        if os.path.exists(pth):
            try:
                for e in load_catalog(pth):
                    index.setdefault(str(e.get("slug")), {"name": e.get("name"), "summary": e.get("summary")})
            except Exception:
                pass
    if args.slug:
        want = set(args.slug)
        entries = [e for e in entries if str(e.get("slug")) in want]
    if args.ranks:
        lo, _, hi = args.ranks.partition("-")
        lo, hi = int(lo), int(hi or lo)
        entries = [e for e in entries if isinstance(e.get("rank"), int) and lo <= e["rank"] <= hi]
    if args.limit:
        entries = entries[: args.limit]
    os.makedirs(args.out, exist_ok=True)

    manifest_path = args.manifest or os.path.join(args.out, "manifest.json")
    existing = {}
    if os.path.exists(manifest_path):
        try:
            for m in json.load(open(manifest_path)).get("templates", []):
                existing[m["slug"]] = m
        except Exception:
            existing = {}

    built, failed = [], []
    t0 = time.time()
    for spec in entries:
        try:
            info = build_one(dict(spec, _catalog_index=index), args.out, anchor, edition=args.edition)
            existing[info["slug"]] = info
            built.append(info)
            print(f"  ok  {info['slug']:<55} {info['archetype']:<13} {info['bytes']:>8,d} B  "
                  f"{len(info['sheets'])} sheets  {info['charts']} charts")
        except Exception as exc:  # keep going; report at end
            failed.append({"slug": spec.get("slug"), "error": repr(exc)})
            print(f"FAIL  {spec.get('slug')}: {exc!r}")
            traceback.print_exc()
    print(f"built {len(built)} / {len(entries)} in {time.time() - t0:.1f}s; failures: {len(failed)}")

    if args.verify and built:
        import verify
        paths = [os.path.join(args.out, b["filename"]) for b in built]
        report = verify.verify_files(paths)
        for b in built:
            r = report.get(b["filename"], {})
            existing[b["slug"]]["verify"] = {k: r.get(k) for k in
                                             ("ok", "recalc", "formula_cells", "errors", "lint",
                                              "validations", "cond_formats")}
            existing[b["slug"]]["verify"]["errors"] = (r.get("errors") or [])[:10]
        bad = [k for k, v in report.items() if not v.get("ok")]
        print(f"verify: {len(report) - len(bad)} clean, {len(bad)} with issues {bad[:10]}")

    manifest = {
        "generator": "oakandscroll-engine 1.0",
        "catalog": os.path.relpath(os.path.abspath(args.catalog), ROOT),
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "count": len(existing),
        "templates": sorted(existing.values(), key=lambda m: (m.get("rank") is None,
                                                              m.get("rank") or 0, m["slug"])),
        "failures": failed,
    }
    vt = [t.get("verify") for t in existing.values() if t.get("verify")]
    if vt:
        manifest["verification"] = {
            "verified": len(vt), "clean": sum(1 for x in vt if x.get("ok")),
            "formula_cells": sum(x.get("formula_cells") or 0 for x in vt),
            "method": "openpyxl reload + function-whitelist lint + LibreOffice headless recalc; every "
                      "formula cell scanned for #REF!/#NAME?/#DIV/0!/#VALUE!/#N/A/#NUM!/Err:"}
    with open(manifest_path, "w") as fh:
        json.dump(manifest, fh, indent=2, default=str)
    print(f"manifest: {manifest_path} ({len(existing)} templates)")

    if args.previews and built and args.edition != "etsy":
        import verify
        verify.default_previews(args.out)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
