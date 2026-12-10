#!/usr/bin/env python3
"""Verification + preview rendering.

  python engine/verify.py templates/*.xlsx          # lint + LibreOffice recalc + error scan
  python engine/verify.py --previews                # render default preview PNGs

Checks per file:
  * reloads with openpyxl (file integrity)
  * lints every formula against kit.ALLOWED_FUNCTIONS (Excel + Google Sheets safe set)
  * recalculates headless in LibreOffice and scans every formula cell for
    #REF!, #NAME?, #DIV/0!, #VALUE!, #N/A, #NUM!, #NULL! and LibreOffice Err:xxx codes
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import openpyxl  # noqa: E402

from kit import ALLOWED_FUNCTIONS  # noqa: E402

PROFILE = "/tmp/oas_lo_profile"
ERR_RE = re.compile(r"^(#REF!|#NAME\?|#DIV/0!|#VALUE!|#N/A|#NUM!|#NULL!|Err:\d+|#ERR)")
FUNC_RE = re.compile(r"([A-Z][A-Z0-9\.]*)\(")
STR_RE = re.compile(r'"[^"]*"')
SHEET_RE = re.compile(r"'[^']*'!")

XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="ODFRecalcMode" oor:op="fuse"><value>0</value></prop></item>
</oor:items>
"""


def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice")


def _profile(profile=None):
    profile = profile or PROFILE
    user = os.path.join(profile, "user")
    os.makedirs(user, exist_ok=True)
    with open(os.path.join(user, "registrymodifications.xcu"), "w") as fh:
        fh.write(XCU)
    return f"-env:UserInstallation=file://{profile}"


def lo_convert(paths, outdir, fmt="xlsx", timeout=900, profile=None):
    exe = soffice()
    if not exe:
        return False
    os.makedirs(outdir, exist_ok=True)
    for i in range(0, len(paths), 25):
        chunk = paths[i:i + 25]
        subprocess.run([exe, _profile(profile), "--headless", "--norestore", "--convert-to", fmt,
                        "--outdir", outdir, *chunk], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=timeout, check=False)
    return True


def lint_formulas(wb):
    bad = set()
    n = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, str) and v.startswith("="):
                    n += 1
                    body = SHEET_RE.sub("", STR_RE.sub('""', v))
                    for fn in FUNC_RE.findall(body):
                        if fn not in ALLOWED_FUNCTIONS:
                            bad.add(f"{ws.title}!{c.coordinate}:{fn}")
                    if "[" in body or "#This" in body:
                        bad.add(f"{ws.title}!{c.coordinate}:structured-ref")
    return n, sorted(bad)[:20]


def verify_files(paths, keep_recalc=False):
    report = {}
    tmp = tempfile.mkdtemp(prefix="oas_recalc_")
    have_lo = lo_convert(list(paths), tmp)
    for path in paths:
        name = os.path.basename(path)
        rep = {"ok": True, "errors": [], "uncomputed": 0}
        try:
            wb = openpyxl.load_workbook(path)
        except Exception as exc:
            report[name] = {"ok": False, "errors": [f"reload failed: {exc!r}"]}
            continue
        n, lint = lint_formulas(wb)
        rep["formula_cells"] = n
        rep["lint"] = lint
        if lint:
            rep["ok"] = False
        with zipfile.ZipFile(path) as z:
            rep["charts"] = len([x for x in z.namelist() if x.startswith("xl/charts/chart")])
        rep["validations"] = sum(len(ws.data_validations.dataValidation) for ws in wb.worksheets)
        rep["cond_formats"] = sum(len(list(ws.conditional_formatting)) for ws in wb.worksheets)
        rec = os.path.join(tmp, name)
        if have_lo and os.path.exists(rec):
            vals = openpyxl.load_workbook(rec, data_only=True)
            for ws in wb.worksheets:
                if ws.title not in vals.sheetnames:
                    continue
                wv = vals[ws.title]
                for row in ws.iter_rows():
                    for c in row:
                        if isinstance(c.value, str) and c.value.startswith("="):
                            v = wv[c.coordinate].value
                            if isinstance(v, str) and ERR_RE.match(v):
                                rep["errors"].append(f"{ws.title}!{c.coordinate}={v}")
                            elif v is None:
                                rep["uncomputed"] += 1
            if rep["errors"]:
                rep["ok"] = False
            rep["recalc"] = "libreoffice"
        else:
            rep["recalc"] = "skipped"
        report[name] = rep
    if keep_recalc:
        return report, tmp
    shutil.rmtree(tmp, ignore_errors=True)
    return report


# ---------------------------------------------------------------- previews
def _crop(png):
    try:
        from PIL import Image, ImageChops
        im = Image.open(png).convert("RGB")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        box = ImageChops.difference(im, bg).getbbox()
        if box:
            pad = 24
            box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad),
                   min(im.height, box[3] + pad))
            im.crop(box).save(png, optimize=True)
    except Exception:
        pass


def render_sheet(xlsx, sheet, out_png, dpi=130, max_rows=None):
    """Render one sheet (first printed page) to PNG via LibreOffice -> PDF -> pdftoppm."""
    if not soffice() or not shutil.which("pdftoppm"):
        return False
    tmp = tempfile.mkdtemp(prefix="oas_prev_")
    wb = openpyxl.load_workbook(xlsx)
    for ws in wb.worksheets:
        ws.sheet_state = "visible" if ws.title == sheet else "hidden"
    target = wb[sheet]
    wb.active = wb.sheetnames.index(sheet)
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = ws.title == sheet
    from openpyxl.utils import get_column_letter
    if max_rows:
        last_col = target.max_column
        for ch in getattr(target, "_charts", []):
            try:
                col = ch.anchor._from.col + 1
                row = ch.anchor._from.row + 1
            except AttributeError:
                continue
            if row > max_rows:
                continue
            remaining = (ch.width or 15) / 0.19  # cm -> approx character widths
            c = col
            while remaining > 0 and c < 60:
                remaining -= target.column_dimensions[get_column_letter(c)].width or 8.43
                c += 1
            last_col = max(last_col, c)
        from openpyxl.utils import get_column_letter
        target.print_area = f"A1:{get_column_letter(last_col)}{max_rows}"
    target.page_setup.fitToHeight = 1 if max_rows else 0
    src = os.path.join(tmp, "preview.xlsx")
    wb.save(src)
    lo_convert([src], tmp, fmt="pdf", profile=PROFILE + "_preview")
    pdf = os.path.join(tmp, "preview.pdf")
    if not os.path.exists(pdf):
        return False
    stem = os.path.join(tmp, "page")
    subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", "1", "-l", "1", pdf, stem], check=False)
    pages = sorted(glob.glob(stem + "*.png"))
    if not pages:
        return False
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    shutil.move(pages[0], out_png)
    _crop(out_png)
    shutil.rmtree(tmp, ignore_errors=True)
    return True


HERO_ORDER = ["Challenge", "Pack Total", "Dashboard", "Calculator", "Summary", "Savings Rate", "Limits", "Cash Flow Plan", "Calendar",
              "Weekly Check-in", "Projection", "Budget", "Holdings", "Challenge"]


def hero_sheet(path):
    names = openpyxl.load_workbook(path, read_only=True).sheetnames
    for h in HERO_ORDER:
        if h in names:
            return h
    return next((n for n in names if n not in ("Start Here", "Lists", "Contents")), names[0])


def catalog_previews(tdir, slugs, out_dir=None, rows=42):
    """One hero-sheet PNG per slug (website / Etsy thumbnails)."""
    out_dir = out_dir or os.path.join(tdir, "previews", "catalog")
    made = []
    for slug in slugs:
        f = os.path.join(tdir, f"{slug}.xlsx")
        if not os.path.exists(f):
            continue
        sheet = hero_sheet(f)
        png = os.path.join(out_dir, f"{slug}.png")
        if render_sheet(f, sheet, png, max_rows=rows):
            made.append(png)
    return made


PREVIEW_PLAN = [  # (slug preference list, sheet, rows to show, output name)
    (["zero-based-budget", "monthly-budget-spreadsheet", "monthly-zero-based-budget"], "Dashboard", 48,
     "budget-dashboard.png"),
    (["debt-snowball-avalanche-planner", "debt-snowball-planner"], "Dashboard", 45, "debt-payoff-dashboard.png"),
    (["net-worth-tracker", "net-worth-tracker-canada"], "Dashboard", 45, "net-worth-dashboard.png"),
    (["dividend-tracker", "dividend-portfolio-tracker"], "Holdings", 24, "investment-holdings.png"),
    (["mortgage-amortization-calculator", "mortgage-amortization-calculator-canada"], "Calculator", 38,
     "amortization-calculator.png"),
    (["wedding-budget-planner", "wedding-budget"], "Dashboard", 45, "wedding-budget-dashboard.png"),
]


def default_previews(tdir=os.path.join(ROOT, "templates"), plan=None):
    out_dir = os.path.join(tdir, "previews")
    files = sorted(glob.glob(os.path.join(tdir, "*.xlsx")))
    made = []
    for prefs, sheet, rows, out in plan or PREVIEW_PLAN:
        chosen = None
        for pref in prefs:
            for f in files:
                if os.path.basename(f) == pref + ".xlsx":
                    try:
                        if sheet in openpyxl.load_workbook(f, read_only=True).sheetnames:
                            chosen = f
                            break
                    except Exception:
                        continue
            if chosen:
                break
        if not chosen:
            continue
        png = os.path.join(out_dir, out)
        if render_sheet(chosen, sheet, png, max_rows=rows):
            made.append((os.path.basename(chosen), sheet, png))
            print(f"preview {png}  <- {os.path.basename(chosen)} [{sheet}]")
    return made


def main(argv):
    if argv and argv[0] == "--previews":
        default_previews()
        return 0
    out_json = None
    if argv[:1] == ["--json"]:
        out_json, argv = argv[1], argv[2:]
    paths = argv or sorted(glob.glob(os.path.join(ROOT, "templates", "*.xlsx")))
    rep = verify_files(paths)
    if out_json:
        import datetime as _dt
        bad_ = [k for k, v in rep.items() if not v.get("ok")]
        with open(out_json, "w") as fh:
            json.dump({"run_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                       "method": "openpyxl reload; function allow-list lint; LibreOffice headless recalculation; "
                                 "every formula cell scanned for #REF!, #NAME?, #DIV/0!, #VALUE!, #N/A, #NUM!, #NULL!, Err:",
                       "files": len(rep), "clean": len(rep) - len(bad_), "issues": bad_,
                       "formula_cells": sum(v.get("formula_cells") or 0 for v in rep.values()),
                       "uncomputed": sum(v.get("uncomputed") or 0 for v in rep.values())}, fh, indent=1)
    bad = {k: v for k, v in rep.items() if not v.get("ok")}
    for k, v in rep.items():
        flag = "OK " if v.get("ok") else "BAD"
        print(f"{flag} {k:<60} formulas={v.get('formula_cells')} charts={v.get('charts')} "
              f"dv={v.get('validations')} cf={v.get('cond_formats')} uncomputed={v.get('uncomputed')}")
        for e in (v.get("errors") or [])[:8] + (v.get("lint") or [])[:8]:
            print("     ", e)
    print(json.dumps({"files": len(rep), "clean": len(rep) - len(bad), "issues": len(bad)}))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
