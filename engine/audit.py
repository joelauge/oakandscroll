#!/usr/bin/env python3
"""Promise audit: does each built workbook do what its catalog name / summary says?

    python engine/audit.py [--out engine/AUDIT.csv]

For every catalog entry this reads templates/<slug>.xlsx and collects
  * the builder actually used (params.builder or archetype + mode),
  * every label and header string outside Start Here (the workbook's vocabulary),
  * a structural signature (formulas with numbers stripped + every label) to find duplicates.
It then checks the content words of the name and summary against the workbook vocabulary and applies the
manual verdicts in audit_rules.py (family-level decisions written after reviewing the evidence).
Writes AUDIT.csv: slug, rank, verdict (ok / mismatch / duplicate), issue, action.
"""
import csv
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

TDIR = os.path.join(ROOT, "templates")

STOP = set("""a an the and or of for to in on with by from at as per each every your you their its it into over
under up down out vs versus plus than then that this these those which who whom what when where how so be is are was
were can will may one two three four five six ten twelve first last next new any all more most less least other same
own up to it's tracks track tracking shows show showing compares compare comparing calculates calculate estimates
estimate estimating plans plan planning lists list sets set records record logs log projects project builds build
splits split marks mark fills fill uses use using assigns assign helps help keeps keep moves move works work maps map
lays out finds find sizes size spreads routes walks packages connects combines pairs applies tests charts chart
templates template linked sharing tab spreadsheet sheet workbook money budget monthly weekly yearly annual month week
year years months weeks day days date dates total totals amount amounts based against before after while through
between within without including include includes across along toward towards around about such like just also only
still even well much many few lines line categories category items item cost costs value values number numbers
households household people adults workers families family""".split())


def words(text):
    toks = re.findall(r"[a-z][a-z0-9'()/-]+", text.lower())
    out = []
    for t in toks:
        t = t.strip("'()/-")
        if len(t) < 4 or t in STOP:
            continue
        out.append(t)
    return out


def _stem(w):
    for suf in ("ings", "ing", "ies", "es", "s", "ed"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def read_book(path):
    import openpyxl
    wb = openpyxl.load_workbook(path)
    labels, sig = [], []
    for ws in wb.worksheets:
        if ws.title == "Start Here":
            continue
        sig.append("#" + ws.title)
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if v is None:
                    continue
                if isinstance(v, str):
                    if v.startswith("="):
                        sig.append(re.sub(r"\d+(\.\d+)?", "0", v))
                        for s in re.findall(r'"([^"]{3,})"', v):
                            labels.append(s)
                    else:
                        if c.row in (2, 3):
                            continue
                        labels.append(v)
                        sig.append("L:" + v)
    return {"sheets": wb.sheetnames, "vocab": " ".join(labels).lower(),
            "sig": hashlib.sha1("\n".join(sig).encode()).hexdigest(),
            "fsig": hashlib.sha1("\n".join(x for x in sig if not x.startswith("L:")).encode()).hexdigest()}


def _job(a):
    slug, path = a
    try:
        return slug, read_book(path), None
    except Exception as exc:  # noqa: BLE001
        return slug, None, repr(exc)


def builder_of(e):
    p = e.get("params") or {}
    if p.get("builder"):
        return f"builder:{p['builder']}" + (f"/{p.get('variant')}" if p.get("variant") else "")
    a = e["archetype"]
    if a == "calculator":
        return f"calculator:{p.get('calc_type')}"
    if a == "budget":
        return f"budget:{p.get('method')}"
    if a == "investment":
        return "investment:holdings"
    if a == "savings_goal":
        return f"savings_goal:{p.get('challenge_type')}"
    if a == "planner":
        return f"planner:{p.get('horizon')}" + (":bundle" if p.get("bundle_of") else "")
    if a == "debt":
        return f"debt:{p.get('method')}"
    return a


def collect(entries, workers=4):
    todo = [(e["slug"], os.path.join(TDIR, e["slug"] + ".xlsx")) for e in entries]
    out = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for slug, info, err in ex.map(_job, todo, chunksize=8):
            out[slug] = info or {"error": err}
    return out


def main(argv):
    out_csv = os.path.join(HERE, "AUDIT.csv")
    if argv[:1] == ["--out"]:
        out_csv = argv[1]
    entries = json.load(open(os.path.join(ROOT, "catalog", "portfolio1000.json"), encoding="utf-8"))
    books = collect(entries)
    import audit_rules
    by_sig = {}
    for e in entries:
        b = books.get(e["slug"], {})
        if b.get("sig"):
            by_sig.setdefault(b["sig"], []).append(e)
    rows, evidence = [], {}
    for e in entries:
        b = books.get(e["slug"], {})
        vocab = b.get("vocab", "")
        vstems = {_stem(w) for w in words(vocab)}
        claim = words(e["name"] + " " + e["summary"])
        missing = sorted({w for w in claim if _stem(w) not in vstems and w not in vocab})
        twins = [x["slug"] for x in by_sig.get(b.get("sig"), []) if x["slug"] != e["slug"]]
        evidence[e["slug"]] = {"builder": builder_of(e), "missing": missing, "twins": twins, "sheets": b.get("sheets")}
        verdict, issue, action = audit_rules.decide(e, evidence[e["slug"]])
        rows.append({"slug": e["slug"], "rank": e["rank"], "verdict": verdict, "issue": issue, "action": action})
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["slug", "rank", "verdict", "issue", "action"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(HERE, "audit_evidence.json"), "w", encoding="utf-8") as fh:
        json.dump(evidence, fh, indent=0)
    from collections import Counter
    print(Counter(r["verdict"] for r in rows))
    print(f"wrote {out_csv}")


if __name__ == "__main__":
    main(sys.argv[1:])
