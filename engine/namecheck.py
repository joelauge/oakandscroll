#!/usr/bin/env python3
"""Name-vs-file check: every promise in a template's name or summary must be backed by the file.

    python engine/namecheck.py                 # all catalog entries; exit 1 on any failure
    python engine/namecheck.py --slug X ...    # just these
    python engine/namecheck.py --json out.json

Evidence is read straight from templates/<slug>.xlsx (sheet XML + shared strings): sheet names, labels, headers,
formulas and stored values. The Start Here sheet and the title band (rows 1-4) of every sheet are ignored, because
they repeat the product name and summary and so prove nothing.

Each rule = (id, trigger regex on "name || summary", check(evidence, match) -> bool, what the file must show).
"""
import argparse
import json
import os
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TDIR = os.path.join(ROOT, "templates")

ROW_RX = re.compile(r'<row r="(\d+)"[^>]*>(.*?)</row>', re.S)
CELL_RX = re.compile(r'<c r="[A-Z]+\d+"([^>]*?)(?:/>|>(.*?)</c>)', re.S)


def _unxml(s):
    return (s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
            .replace("&amp;", "&"))


def evidence(path):
    """{sheet name: text} for every sheet except Start Here, rows 5+ only; plus '_sheets'."""
    ev = {}
    with zipfile.ZipFile(path) as z:
        wbx = z.read("xl/workbook.xml").decode("utf-8")
        names = [_unxml(n) for n in re.findall(r'<sheet [^>]*name="([^"]+)"', wbx)]
        rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
        rid = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="([^"]+)"', rels)) or {}
        rid.update({a: b for b, a in re.findall(r'Target="([^"]+)"[^>]*Id="(rId\d+)"', rels)})
        sheet_rids = re.findall(r'<sheet [^>]*name="[^"]+"[^>]*r:id="(rId\d+)"', wbx)
        sst = []
        if "xl/sharedStrings.xml" in z.namelist():
            raw = z.read("xl/sharedStrings.xml").decode("utf-8")
            for si in re.findall(r"<si>(.*?)</si>", raw, re.S):
                sst.append(_unxml("".join(re.findall(r"<t[^>]*>(.*?)</t>", si, re.S))))
        for name, r in zip(names, sheet_rids):
            if name == "Start Here":
                continue
            target = rid.get(r, "")
            target = target.lstrip("/")
            target = target if target.startswith("xl/") else "xl/" + target
            xml = z.read(target).decode("utf-8")
            parts = []
            for rn, body in ROW_RX.findall(xml):
                if int(rn) <= 4:
                    continue
                for attrs, inner in CELL_RX.findall(body):
                    inner = inner or ""
                    f = re.search(r"<f>(.*?)</f>", inner, re.S)
                    v = re.search(r"<v>(.*?)</v>", inner, re.S)
                    if f:
                        parts.append("=" + _unxml(f.group(1)))
                    if v:
                        if 't="s"' in attrs:
                            parts.append(sst[int(v.group(1))])
                        else:
                            parts.append(_unxml(v.group(1)))
                    t = re.search(r"<is>.*?<t[^>]*>(.*?)</t>", inner, re.S)
                    if t:
                        parts.append(_unxml(t.group(1)))
            ev[name] = "\n".join(parts)
        ev["_sheets"] = names
    return ev


def _all(ev):
    return "\n".join(v for k, v in ev.items() if not k.startswith("_")) + "\n" + "\n".join(ev["_sheets"])


def has(ev, *pats, sheet=None):
    text = ev.get(sheet, "") if sheet else _all(ev)
    return all(re.search(p, text, re.I) for p in pats)


def one_sheet_has(ev, *pats):
    return any(all(re.search(p, v, re.I) for p in pats) for k, v in ev.items() if not k.startswith("_"))


def value(ev, n):
    return re.search(rf"(^|\n){int(n)}(\.0+)?(\n|$)", _all(ev)) is not None


PAIRS = [("Regular", "With extra"), ("Snowball", "Avalanche"), ("Offer A", "Offer B"), ("Standard", "Extended"),
         ("buy", "rent"), ("Option A", "Option B"), ("A:", "B:"), ("Before", "After"), ("Current", "New"),
         ("RRSP", "TFSA"), ("Lease", "Buy"), ("Traditional", "Roth"), ("Fixed", "Variable"), ("Keep", "Exit"),
         ("Lump sum", "DCA"), ("Monthly", "Biweekly"), ("Partner 1", "Partner 2"), ("W-2", "1099"), ("T4", "contract")]


def _vs(ev, m):
    left, right = m.group(1).split()[-1], m.group(2).split()[0]
    left, right = re.sub(r"[^\w()]", "", left), re.sub(r"[^\w()]", "", right)
    return one_sheet_has(ev, re.escape(left[:5]), re.escape(right[:5]))


RULES = [
    ("52-week", r"\b52[- ]week\b", lambda e, m: has(e, r'/ 52"'), "a 52-row weekly challenge"),
    ("26-paycheck", r"\b26[- ]pay(check|cheque|day)", lambda e, m: has(e, r'/ 26"'), "26 paydays"),
    ("365-day", r"\b365[- ]day|\bpenny\b", lambda e, m: has(e, r'/ 365"', r"(^|\n)0\.01(\n|$)"),
     "365 day rows at 0.01 x day"),
    ("reverse-penny", r"reverse.*penny", lambda e, m: has(e, r"366-"), "deposits counting down from day 365"),
    ("n-envelope", r"\b(\d+) envelope", lambda e, m: has(e, rf'/ {m.group(1)}"'), "that many numbered envelopes"),
    ("k-target", r"\b(\d+)k savings", lambda e, m: value(e, int(m.group(1)) * 1000) and has(e, r"\bTarget\b"),
     "a target equal to the number in the name"),
    ("n-in-days", r"\$?([\d,]+) in (\d+) days",
     lambda e, m: value(e, int(m.group(1).replace(",", ""))) and has(e, rf'/ {m.group(2)}"'),
     "that target over that many days"),
    ("couples", r"\bcouples?\b|\bpartners?\b|\btwo savers\b",
     lambda e, m: has(e, r"(partner|saver|person|spouse)\s*(1|a)\b", r"(partner|saver|person|spouse)\s*(2|b)\b")
     or has(e, r"Whose", r"Partner") or has(e, r"\bSplit\b|owes") or has(e, r"\bOwner\b", r"\bJoint\b"),
     "inputs for two people"),
    ("arrears", r"\barrears\b|catch-up (plan|payment|schedule)", lambda e, m: has(e, r"Arrears balance|arrears", r"Catch-up|catch up"),
     "an arrears balance and a catch-up payment"),
    ("side-by-side", r"side[- ]by[- ]side",
     lambda e, m: any(one_sheet_has(e, re.escape(a), re.escape(b)) for a, b in PAIRS), "two scenarios in one sheet"),
    ("rrif", r"\brrif\b", lambda e, m: has(e, r"\bRRIF\b"), "RRIF inputs or a RRIF minimum"),
    ("annuity", r"annuit", lambda e, m: has(e, r"annuit"), "an annuity calculation"),
    ("overdraft", r"overdraft (exit|payoff)", lambda e, m: has(e, r"overdraft", r"fee"), "overdraft balance and fees"),
    ("title-loan", r"title loan", lambda e, m: has(e, r"title", r"renew"), "renewal vs payoff for a title loan"),
    ("timeshare", r"timeshare", lambda e, m: has(e, r"maintenance fee", r"exit|deed-back"), "keep vs exit costs"),
    ("emergency-challenge", r"emergency fund challenge", lambda e, m: has(e, r"essential"), "a target from essentials"),
    ("vacation-grid", r"vacation savings grid", lambda e, m: has(e, r"departure"), "a countdown to departure"),
    ("countdown", r"countdown", lambda e, m: has(e, r"weeks to|days to|months to|left|by\b"), "a time remaining"),
    ("vs", r"([\w()&'\-]+(?: [\w()&'\-]+)?) vs\.? ([\w()&'\-]+)", _vs, "both sides of the comparison"),
    ("mileage", r"\bmileage\b", lambda e, m: has(e, r"mileage|distance|odometer"), "a mileage log"),
    ("net-worth", r"\bnet worth\b", lambda e, m: has(e, r"net worth"), "a net worth figure"),
    ("rrsp", r"\brrsp\b", lambda e, m: has(e, r"\bRRSP\b"), "RRSP fields"),
    ("tfsa", r"\btfsa\b", lambda e, m: has(e, r"\bTFSA\b"), "TFSA fields"),
    ("fhsa", r"\bfhsa\b", lambda e, m: has(e, r"\bFHSA\b"), "FHSA fields"),
    ("resp", r"\bresp\b", lambda e, m: has(e, r"\bRESP\b|CESG"), "RESP fields"),
    ("401k", r"\b401\(k\)", lambda e, m: has(e, r"401\(k\)"), "401(k) fields"),
    ("hsa", r"\bhsa\b", lambda e, m: has(e, r"\bHSA\b"), "HSA fields"),
    ("cpp-oas", r"\bcpp\b|\boas\b", lambda e, m: has(e, r"\bCPP\b|\bOAS\b"), "CPP / OAS inputs"),
    ("social-security", r"social security", lambda e, m: has(e, r"Social Security"), "Social Security inputs"),
    ("quarterly-tax", r"quarterly (tax|estimated|instal)", lambda e, m: has(e, r"quarter|Q1"), "quarterly tax"),
    ("overtime", r"\bovertime\b", lambda e, m: has(e, r"overtime"), "overtime inputs"),
    ("bonus", r"\bbonus\b", lambda e, m: has(e, r"bonus"), "bonus inputs"),
    ("commission", r"\bcommission\b", lambda e, m: has(e, r"commission"), "commission inputs"),
    ("lump-sum", r"lump[- ]sum|prepayment", lambda e, m: has(e, r"lump|prepay"), "a lump-sum / prepayment input"),
    ("forgiveness", r"forgiv", lambda e, m: has(e, r"forgiv"), "forgiveness"),
    ("employer-match", r"employer match", lambda e, m: has(e, r"match"), "employer match"),
    ("allowance", r"\ballowance\b", lambda e, m: has(e, r"allowance"), "allowance inputs"),
    ("guest", r"guest list|per guest|rsvp", lambda e, m: has(e, r"guest"), "a guest list"),
    ("dividend", r"\bdividend", lambda e, m: has(e, r"dividend"), "dividend fields"),
    ("recurring-bills", r"recurring bills|bill calendar", lambda e, m: has(e, r"bill|due"), "bills or due dates"),
    ("split", r"\bsplit(ter|ting)?\b|who owes", lambda e, m: has(e, r"owes|settle|split|share"), "a split"),
    ("stress-test", r"stress test", lambda e, m: has(e, r"stress|qualifying"), "a stress-test rate"),
    ("cmhc", r"\bcmhc\b", lambda e, m: has(e, r"CMHC"), "a CMHC premium"),
    ("pmi", r"\bpmi\b", lambda e, m: has(e, r"\bPMI\b"), "PMI"),
    ("land-transfer", r"land transfer|transfer tax", lambda e, m: has(e, r"transfer tax|land transfer"), "transfer tax"),
    ("fee-impact", r"\bfees?\b.*\bimpact|\bmer\b", lambda e, m: has(e, r"fee|MER"), "fees"),
    ("ladder", r"\bladder\b", lambda e, m: has(e, r"rung|matur"), "rungs / maturities"),
    ("rebalanc", r"rebalanc", lambda e, m: has(e, r"target", r"drift|trade|buy|sell"), "target weights and trades"),
    ("no-spend", r"no[- ]spend", lambda e, m: has(e, r"no-spend|no spend"), "no-spend marks"),
    ("round-up", r"round[- ]up", lambda e, m: has(e, r"CEILING|round-up"), "a round-up calculation"),
    ("1-percent", r"\b1% more\b", lambda e, m: has(e, r"savings rate|increase"), "a rising savings rate"),
    ("weekend", r"weekends?\b", lambda e, m: has(e, r"Saturday|Sat\b|weekend"), "weekend rows"),
    ("christmas", r"christmas", lambda e, m: has(e, r"gift|holiday|christmas"), "holiday costs"),
]


NAME_ONLY = {"couples"}  # "partner" / "couples" in a summary often names the reader, not a feature


def check_one(args):
    slug, name, summary, parts = args
    path = os.path.join(TDIR, slug + ".xlsx")
    if not os.path.exists(path):
        return slug, [{"rule": "file", "need": "a built .xlsx", "trigger": slug}]
    try:
        ev = evidence(path)
        for i, comp in enumerate(parts or []):  # a bundle is judged on everything in its .zip
            cp = os.path.join(TDIR, comp + ".xlsx")
            if os.path.exists(cp):
                for k, v in evidence(cp).items():
                    if k == "_sheets":
                        ev["_sheets"] = ev["_sheets"] + v
                    else:
                        ev[f"{comp}/{k}"] = v
    except Exception as exc:  # noqa: BLE001
        return slug, [{"rule": "read", "need": repr(exc), "trigger": slug}]
    fails = []
    for field, text in (("name", name), ("summary", summary)):
        for rid, trig, fn, need in RULES:
            if field == "summary" and rid in NAME_ONLY:
                continue
            for m in re.finditer(trig, text or "", re.I):
                if not fn(ev, m):
                    fails.append({"rule": rid, "field": field, "trigger": m.group(0), "need": need})
                break
    # de-duplicate (same rule from name and summary)
    seen, out = set(), []
    for f in fails:
        if (f["rule"], f["trigger"].lower()) not in seen:
            seen.add((f["rule"], f["trigger"].lower()))
            out.append(f)
    return slug, out


def run(slugs=None):
    cat = json.load(open(os.path.join(ROOT, "catalog", "portfolio1000.json"), encoding="utf-8"))
    jobs = [(e["slug"], e.get("name", ""), e.get("summary", ""),
             e.get("components") or (e.get("params") or {}).get("bundle_of") or [])
            for e in cat if not slugs or e["slug"] in slugs]
    with ProcessPoolExecutor() as ex:
        res = dict(ex.map(check_one, jobs, chunksize=20))
    return {"checked": len(jobs), "rules": len(RULES), "failed": {k: v for k, v in res.items() if v}}


SELFTEST = [  # (file, name it is given, rule that must fail): proves the rules catch a mislabelled file
    ("100-envelope-challenge", "10K Savings Challenge", "k-target"),
    ("100-envelope-challenge", "365-Day Penny Challenge", "365-day"),
    ("100-envelope-challenge", "200 Envelope Challenge", "n-envelope"),
    ("52-week-savings-challenge", "26-Paycheck Savings Challenge", "26-paycheck"),
    ("personal-loan-payoff-planner", "Mortgage Arrears Catch-Up Planner", "arrears"),
    ("monthly-budget-spreadsheet", "Couples Budget", "couples"),
    ("fire-calculator", "RRIF Withdrawal Calculator", "rrif"),
    ("fire-calculator", "Annuity Calculator", "annuity"),
    ("expense-tracker", "Side-by-Side Loan Comparison", "side-by-side"),
    ("expense-tracker", "Overdraft Exit Planner", "overdraft"),
    ("credit-card-payoff-calculator", "Timeshare Exit Cost Calculator", "timeshare"),
]


def selftest():
    bad = []
    for slug, name, rule in SELFTEST:
        _, fails = check_one((slug, name, "", []))
        if rule not in {f["rule"] for f in fails}:
            bad.append((slug, name, rule))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", nargs="*")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    missed = selftest()
    if missed:
        for m in missed:
            print(f"SELFTEST: rule '{m[2]}' did not catch {m[0]}.xlsx named '{m[1]}'")
        return 2
    rep = run(set(a.slug) if a.slug else None)
    for s, fs in sorted(rep["failed"].items()):
        for f in fs:
            print(f"FAIL {s}: {f['field']} says '{f['trigger']}' but the file lacks {f['need']} [{f['rule']}]")
    print(f"namecheck: {rep['checked']} templates, {len(RULES)} rules, {len(rep['failed'])} failing")
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    return 1 if rep["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
