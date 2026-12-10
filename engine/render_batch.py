#!/usr/bin/env python3
"""Render worksheets of the built templates to PNG, in batches (LibreOffice -> PDF -> pdftoppm).

Same method as verify.render_sheet (one sheet visible, print area fitted, first page rendered),
but many files share one LibreOffice start, so 1,000 dashboards take minutes instead of an hour.

    python engine/render_batch.py hero  [--ranks 1-1000] [--force]   # one hero sheet per template
    python engine/render_batch.py sheets [--ranks 1-100]  [--force]   # every sheet, for the product gallery
    python engine/render_batch.py cards  [--force]                    # 4:3 card crops from the hero renders

Outputs (all under templates/previews/):
  catalog/<slug>.png              hero sheet (Dashboard, Calculator, Summary...), full width
  sheets/<slug>/<n>-<sheet>.png   one image per worksheet, in tab order
  cards/<slug>.png                4:3 crop of the hero render for library cards (KPI band + first chart)
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import openpyxl  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

import verify  # noqa: E402

TDIR = os.path.join(ROOT, "templates")
PREV = os.path.join(TDIR, "previews")


def sheet_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "sheet"


def prepare(xlsx, sheet, dst, max_rows):
    wb = openpyxl.load_workbook(xlsx)
    for ws in wb.worksheets:
        ws.sheet_state = "visible" if ws.title == sheet else "hidden"
        ws.sheet_view.tabSelected = ws.title == sheet
    target = wb[sheet]
    wb.active = wb.sheetnames.index(sheet)
    rows = min(max_rows, max(target.max_row, 12))
    last_col = target.max_column
    for ch in getattr(target, "_charts", []):
        try:
            col = ch.anchor._from.col + 1
            row = ch.anchor._from.row + 1
        except AttributeError:
            continue
        if row > rows:
            continue
        remaining = (ch.width or 15) / 0.19
        c = col
        while remaining > 0 and c < 60:
            remaining -= target.column_dimensions[get_column_letter(c)].width or 8.43
            c += 1
        last_col = max(last_col, c)
    last_col = min(last_col, 40)
    target.print_area = f"A1:{get_column_letter(last_col)}{rows}"
    target.page_setup.fitToHeight = 1
    target.page_setup.fitToWidth = 1
    target.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(dst)


def run(jobs, dpi=130, chunk=20):
    """jobs: [(xlsx, sheet, out_png, max_rows)]. Returns number rendered."""
    done = 0
    for i in range(0, len(jobs), chunk):
        part = jobs[i:i + chunk]
        tmp = tempfile.mkdtemp(prefix="oas_batch_")
        srcs = []
        for k, (xlsx, sheet, out, rows) in enumerate(part):
            dst = os.path.join(tmp, f"j{k:03d}.xlsx")
            try:
                prepare(xlsx, sheet, dst, rows)
                srcs.append((dst, out))
            except Exception as exc:  # noqa: BLE001
                print("  prepare failed", xlsx, sheet, exc)
        verify.lo_convert([s for s, _ in srcs], tmp, fmt="pdf", profile=verify.PROFILE + "_batch")
        for dst, out in srcs:
            pdf = dst[:-5] + ".pdf"
            if not os.path.exists(pdf):
                print("  no pdf for", out)
                continue
            stem = dst[:-5] + "_p"
            subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", "1", "-l", "1", pdf, stem], check=False)
            pages = sorted(glob.glob(stem + "*.png"))
            if not pages:
                continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.move(pages[0], out)
            verify._crop(out)
            done += 1
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"  rendered {min(i + chunk, len(jobs))}/{len(jobs)}", flush=True)
    return done


def ranked_slugs(lo, hi):
    cat = json.load(open(os.path.join(ROOT, "site", "data", "catalog.json"), encoding="utf-8"))["items"]
    return [it["slug"] for it in sorted(cat, key=lambda r: r["rank"]) if lo <= it["rank"] <= hi]


def card_crop(src, dst, width=960):
    """4:3 crop from the top-left of a hero render: the KPI band and the first chart, readable at card size."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    W, H = im.size
    top = int(H * 0.085) if H > 500 else 0          # skip the sheet title band
    cw = min(W, max(int(W * 0.58), 640))
    ch = int(cw * 3 / 4)
    if top + ch > H:
        ch = H - top
        cw = min(W, int(ch * 4 / 3))
    box = (0, top, cw, top + ch)
    crop = im.crop(box)
    if crop.width != width:
        crop = crop.resize((width, int(width * crop.height / crop.width)), Image.LANCZOS)
    canvas = Image.new("RGB", (width, int(width * 3 / 4)), (255, 255, 255))
    canvas.paste(crop, (0, 0))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    canvas.save(dst, optimize=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["hero", "sheets", "cards"])
    ap.add_argument("--ranks", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dpi", type=int, default=None)
    a = ap.parse_args(argv)
    if a.mode == "cards":
        n = 0
        for src in sorted(glob.glob(os.path.join(PREV, "catalog", "*.png"))):
            dst = os.path.join(PREV, "cards", os.path.basename(src))
            if a.force or not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
                card_crop(src, dst)
                n += 1
        print(f"cards: {n} written")
        return 0
    lo, hi = (int(x) for x in (a.ranks or ("1-1000" if a.mode == "hero" else "1-100")).split("-"))
    jobs = []
    for slug in ranked_slugs(lo, hi):
        f = os.path.join(TDIR, f"{slug}.xlsx")
        if not os.path.exists(f):
            continue
        if a.mode == "hero":
            out = os.path.join(PREV, "catalog", f"{slug}.png")
            if a.force or not os.path.exists(out):
                jobs.append((f, verify.hero_sheet(f), out, 42))
        else:
            names = openpyxl.load_workbook(f, read_only=True).sheetnames
            for i, s in enumerate(names):
                out = os.path.join(PREV, "sheets", slug, f"{i + 1:02d}-{sheet_slug(s)}.png")
                if a.force or not os.path.exists(out):
                    jobs.append((f, s, out, 40))
    print(f"{a.mode}: {len(jobs)} renders to do")
    n = run(jobs, dpi=a.dpi or (130 if a.mode == "hero" else 110))
    print(f"{a.mode}: rendered {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
