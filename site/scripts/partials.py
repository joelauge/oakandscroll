#!/usr/bin/env python3
"""Sync the shared header/footer into every HTML page (optional helper; no build
step is needed to serve the site, the output is plain committed HTML).

Each page carries marker comments:
  <!-- @header -->...<!-- /@header -->   and   <!-- @footer -->...<!-- /@footer -->
Edit partials/header.html or partials/footer.html, then run:
  python3 scripts/partials.py
It also marks the current nav link with aria-current="page".
"""
import glob, os, re
SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

def logo():
    s = open(os.path.join(SITE, "assets", "logo-inline.svg"), encoding="utf-8").read()
    s = re.sub(r"<title>.*?</title>\s*", "", s)
    s = s.replace('role="img" aria-label="Oak &amp; Scroll"', 'aria-hidden="true" focusable="false"')
    return " ".join(l.strip() for l in s.strip().splitlines())

def main():
    lg = logo()
    parts = {k: open(os.path.join(SITE, "partials", f"{k}.html"), encoding="utf-8").read().replace("{{LOGO}}", lg).strip()
             for k in ("header", "footer")}
    pages = glob.glob(os.path.join(SITE, "*.html")) + glob.glob(os.path.join(SITE, "journal", "*.html"))
    for p in pages:
        html = open(p, encoding="utf-8").read()
        rel = "/" + os.path.relpath(p, SITE).replace(os.sep, "/")
        for k, block in parts.items():
            b = block
            section = {"/templates.html": "/templates.html", "/template.html": "/templates.html",
                       "/collections.html": "/collections.html", "/about.html": "/about.html"}.get(rel)
            if rel.startswith("/journal/"):
                section = "/journal/"
            if section and k == "header":
                b = b.replace(f'<a href="{section}">', f'<a href="{section}" aria-current="page">', 1)
            html, n = re.subn(rf"<!-- @{k} -->.*?<!-- /@{k} -->", f"<!-- @{k} -->\n{b}\n<!-- /@{k} -->", html, flags=re.S)
        open(p, "w", encoding="utf-8").write(html)
        print("synced", rel)

if __name__ == "__main__":
    main()
