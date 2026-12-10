#!/usr/bin/env python3
"""Find numbers that would display as ##### because their column is too narrow.

    python engine/widthscan.py [--verify] [slug ...]

Recalculates with LibreOffice (through verify.py), formats each numeric value the way its number format
would show it, scales by font size, and compares with the column width (merged ranges use the merged width).
With --verify the same LibreOffice pass also produces the verify report (engine/tests/verify_all.json).
"""
import datetime as dt
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import openpyxl  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

import verify  # noqa: E402


def shown(v, fmt):
    """Approximate the text a number shows with an Excel number format."""
    fmt = (fmt or "General").split(";")[0 if (not isinstance(v, (int, float)) or v >= 0) else min(1, len(fmt.split(";")) - 1)]
    if isinstance(v, (dt.datetime, dt.date)):
        f = fmt.lower()
        if "mmmm" in f:
            return "September 30, 2027"
        if "d" in f and "yyyy" in f:
            return "Sep 30, 2027"
        if "yyyy" in f:
            return "Sep 2027"
        return "Sep"
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return ""
    lit = "".join(re.findall(r'"([^"]*)"', fmt))
    core = re.sub(r'"[^"]*"', "", fmt)
    if "%" in core:
        dec = len(core.split(".")[1].split("%")[0]) if "." in core else 0
        return f"{v * 100:.{dec}f}%" + lit
    dec = len(re.split(r"[^0#]", core.split(".")[1])[0]) if "." in core else (0 if core != "General" else 2)
    if core == "General":
        s = f"{v:.10g}"
        return s
    s = f"{abs(v):,.{dec}f}" if "," in core else f"{abs(v):.{dec}f}"
    return ("-" if v < 0 else "") + lit + s


def scan_pair(orig, recalc):
    wb = openpyxl.load_workbook(orig)
    vals = openpyxl.load_workbook(recalc, data_only=True)
    issues = []
    for ws in wb.worksheets:
        if ws.title not in vals.sheetnames:
            continue
        wv = vals[ws.title]
        merged = {}
        for mr in ws.merged_cells.ranges:
            w = sum(ws.column_dimensions[get_column_letter(c)].width or 8.43
                    for c in range(mr.min_col, mr.max_col + 1))
            merged[(mr.min_row, mr.min_col)] = w
        for row in ws.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                v = wv[c.coordinate].value
                if not isinstance(v, (int, float, dt.date, dt.datetime)) or isinstance(v, bool):
                    continue
                if ws.column_dimensions[get_column_letter(c.column)].hidden:
                    continue
                text = shown(v, c.number_format)
                if not text:
                    continue
                size = (c.font.sz or 10) if c.font else 10
                serif = c.font and c.font.name == "Georgia"
                need = len(text) * (size / 10.0) * (1.12 if serif else 1.0) + 1.0
                width = merged.get((c.row, c.column), ws.column_dimensions[get_column_letter(c.column)].width or 8.43)
                if need > width:
                    issues.append(f"{ws.title}!{c.coordinate} '{text}' needs ~{need:.0f}, width {width:.0f}")
    return issues


def main(argv):
    do_verify = "--verify" in argv
    slugs = [a for a in argv if not a.startswith("--")]
    tdir = os.path.join(ROOT, "templates")
    paths = [os.path.join(tdir, f"{s}.xlsx") for s in slugs] if slugs else \
        sorted(os.path.join(tdir, f) for f in os.listdir(tdir) if f.endswith(".xlsx"))
    report, tmp = verify.verify_files(paths, keep_recalc=True)
    out = {}
    for p in paths:
        name = os.path.basename(p)
        rc = os.path.join(tmp, name)
        if os.path.exists(rc):
            iss = scan_pair(p, rc)
            if iss:
                out[name[:-5]] = iss
    shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(HERE, "widthscan.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"width issues in {len(out)} files, {sum(len(v) for v in out.values())} cells")
    if do_verify:
        bad = [k for k, v in report.items() if not v.get("ok")]
        summary = {"run_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "method": "openpyxl reload; function allow-list lint; LibreOffice headless recalculation; every "
                             "formula cell scanned for #REF!, #NAME?, #DIV/0!, #VALUE!, #N/A, #NUM!, #NULL!, Err:",
                   "files": len(report), "clean": len(report) - len(bad), "issues": bad,
                   "formula_cells": sum(v.get("formula_cells") or 0 for v in report.values()),
                   "uncomputed": sum(v.get("uncomputed") or 0 for v in report.values()),
                   "errors": {k: (v.get("errors") or [])[:5] + (v.get("lint") or [])[:5] for k, v in report.items()
                              if not v.get("ok")}}
        with open(os.path.join(HERE, "tests", "verify_all.json"), "w") as fh:
            json.dump(summary, fh, indent=1)
        print(f"verify: {summary['clean']} / {summary['files']} clean; formula cells {summary['formula_cells']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
