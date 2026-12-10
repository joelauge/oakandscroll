#!/usr/bin/env python3
"""Read what each built workbook actually contains, so the website describes the file and not the plan.

    python engine/facts.py [--out catalog/workbook_facts.json] [slug ...]

For every templates/<slug>.xlsx this records:
  sheets        worksheet names in tab order (from the file)
  inside        {sheet: description} from the Start Here sheet's "What's inside" block (written by the engine)
  steps         the Start Here "How to use this template" steps, as [title, text]
  summary       the one-line description printed on Start Here
  inputs        {sheet: [field, ...]}  fields in shaded (unlocked) input cells, by their header or label
  outputs       {sheet: [field, ...]}  fields filled by formulas, by their header or label
  charts        number of charts in the file
  formulas      number of formula cells
Results are cached by file size + mtime, so a re-run only reads files that changed.
"""
import json
import os
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TDIR = os.path.join(ROOT, "templates")
DEFAULT_OUT = os.path.join(ROOT, "catalog", "workbook_facts.json")

SKIP_LABELS = {"today", "o a k   &   s c r o l l", "oakandscroll.com", "shaded = you type here",
               "unshaded = calculated, leave as is", "#", "total", "totals"}


def _clean(s):
    s = re.sub(r"\s+", " ", str(s)).strip().rstrip(":")
    return s


def _is_header(v):
    return isinstance(v, str) and any(ch.isalpha() for ch in v) and v == v.upper() and len(v) <= 40


def _kind(cell):
    v = cell.value
    if isinstance(v, str) and v.startswith("="):
        return "calc"
    if cell.protection is not None and cell.protection.locked is False:
        return "input"
    fill = getattr(cell.fill, "start_color", None)
    if fill is not None and str(getattr(fill, "rgb", "")).upper().endswith("FBF7EF"):
        return "input"
    return None


def _nice(label):
    label = _clean(label)
    if label.isupper():
        label = label.lower()
        for word in ("apr", "tfsa", "rrsp", "fhsa", "resp", "rdsp", "cpp", "oas", "gst", "hst", "pst", "qst",
                     "rrif", "ira", "hsa", "401(k)", "p&l", "ytd", "fire", "id", "cra", "irs", "ei", "us", "cad", "usd"):
            label = re.sub(rf"\b{re.escape(word)}\b", word.upper(), label)
        label = label[:1].upper() + label[1:]
    return label


def read_facts(path):
    import openpyxl
    wb = openpyxl.load_workbook(path)
    out = {"sheets": wb.sheetnames, "inside": {}, "steps": [], "summary": "", "inputs": {}, "outputs": {},
           "formulas": 0, "subtitles": {}, "samples": {}}
    with zipfile.ZipFile(path) as z:
        out["charts"] = len([n for n in z.namelist() if n.startswith("xl/charts/chart")])
    if "Start Here" in wb.sheetnames:
        ws = wb["Start Here"]
        names = set(wb.sheetnames)
        for r in range(1, min(ws.max_row, 80) + 1):
            b, c, d = (ws.cell(r, k).value for k in (2, 3, 4))
            if r == 6 and isinstance(b, str):
                out["summary"] = _clean(b)
            if r == 8 and isinstance(b, str):
                out["howto_heading"] = _clean(b)
            if isinstance(c, str) and isinstance(d, str) and c.strip() in names:
                out["inside"][c.strip()] = _clean(d)
            elif isinstance(b, int) and isinstance(c, str) and isinstance(d, str):
                out["steps"].append([_clean(c), _clean(d)])
        out["english"] = out.get("howto_heading", "How to use this template") == "How to use this template"
    for ws in wb.worksheets:
        if ws.title in ("Start Here", "Lists"):
            continue
        ins, outs = [], []
        seen = set()
        if isinstance(ws.cell(3, 2).value, str):
            out["subtitles"][ws.title] = _clean(ws.cell(3, 2).value)
        maxr = min(ws.max_row, 120)
        maxc = min(ws.max_column, 40)
        grid = {}
        for row in ws.iter_rows(min_row=1, max_row=maxr, max_col=maxc):
            for cell in row:
                grid[(cell.row, cell.column)] = cell
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    out["formulas"] += 1
        for (r, c), cell in sorted(grid.items()):
            v = cell.value
            if not isinstance(v, str) or v.startswith("=") or r < 5 or _kind(cell) == "input":
                continue
            key = _clean(v).lower()
            if key in SKIP_LABELS or len(key) > 48:
                continue
            kind = None
            if _is_header(v):
                below = [grid.get((r + k, c)) for k in (1, 2, 3)]
                kinds = [_kind(x) for x in below if x is not None]
                if "calc" in kinds:
                    kind = "calc"
                elif "input" in kinds:
                    kind = "input"
            else:
                right = grid.get((r, c + 1))
                if right is not None and right.value is not None or (right is not None and _kind(right) == "input"):
                    kind = _kind(right)
            if not kind:
                continue
            name = _nice(v)
            if name.lower() in seen:
                continue
            seen.add(name.lower())
            (ins if kind == "input" else outs).append(name)
        # sample values: the first column under each input header row on this sheet
        blocks, used_rows = [], set()
        for (r, c), cell in sorted(grid.items()):
            if r in used_rows:
                continue
            if r >= 5 and _is_header(cell.value) and _kind(cell) != "input":
                below = grid.get((r + 1, c))
                if below is not None and _kind(below) == "input":
                    vals = []
                    for k in range(1, 61):
                        x = grid.get((r + k, c))
                        if x is None or _kind(x) != "input":
                            break
                        if isinstance(x.value, str) and x.value.strip() and x.value.strip() not in vals:
                            vals.append(x.value.strip())
                    if vals:
                        blocks.append({"field": _nice(cell.value), "values": vals[:12]})
                        used_rows.add(r)
        if blocks:
            out["samples"][ws.title] = blocks
        if ins:
            out["inputs"][ws.title] = ins
        if outs:
            out["outputs"][ws.title] = outs
    return out


def _job(args):
    slug, path = args
    try:
        return slug, read_facts(path), None
    except Exception as exc:  # noqa: BLE001
        return slug, None, repr(exc)


def collect(slugs=None, out_path=DEFAULT_OUT, workers=2):
    cache = {}
    if os.path.exists(out_path):
        try:
            cache = json.load(open(out_path, encoding="utf-8"))
        except Exception:
            cache = {}
    files = sorted(f for f in os.listdir(TDIR) if f.endswith(".xlsx"))
    want = set(slugs) if slugs else None
    todo, result = [], {}
    for f in files:
        slug = f[:-5]
        if want and slug not in want:
            if slug in cache:
                result[slug] = cache[slug]
            continue
        p = os.path.join(TDIR, f)
        st = os.stat(p)
        stamp = f"{st.st_size}:{int(st.st_mtime)}"
        if slug in cache and cache[slug].get("stamp") == stamp:
            result[slug] = cache[slug]
        else:
            todo.append((slug, p, stamp))
    errors = {}
    if todo:
        stamps = {s: st for s, _, st in todo}
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for slug, facts, err in ex.map(_job, [(s, p) for s, p, _ in todo], chunksize=4):
                if err:
                    errors[slug] = err
                    continue
                facts["stamp"] = stamps[slug]
                result[slug] = facts
    for slug in cache:
        result.setdefault(slug, cache[slug])
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(f"[facts] {len(result)} workbooks ({len(todo)} read now); errors: {len(errors)}")
    for k, v in list(errors.items())[:10]:
        print("   ", k, v)
    return result


if __name__ == "__main__":
    args = sys.argv[1:]
    out = DEFAULT_OUT
    if args[:1] == ["--out"]:
        out, args = args[1], args[2:]
    collect(args or None, out)
