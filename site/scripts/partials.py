#!/usr/bin/env python3
"""Sync the shared header/footer into every hand-written HTML page (optional helper;
no build step is needed to serve the site, the output is plain committed HTML).

Each page carries marker comments:
  <!-- @header -->...<!-- /@header -->   and   <!-- @footer -->...<!-- /@footer -->
Edit partials/header.html or partials/footer.html, then run:
  python3 scripts/partials.py
It also marks the current nav link with aria-current="page".
Generated pages (templates/<slug>/, collections/<slug>/) are written by
scripts/sync_catalog.py, which calls block() from this module.
"""
import glob, os, re
SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

SECTIONS = {"/templates.html": "/templates.html", "/template.html": "/templates.html",
            "/collections.html": "/collections.html", "/about.html": "/about.html"}


def _read(kind):
    return open(os.path.join(SITE, "partials", f"{kind}.html"), encoding="utf-8").read().strip()


def block(kind, rel):
    """Return the header or footer HTML for the page at site-relative path `rel`."""
    b = _read(kind)
    if kind == "header":
        section = SECTIONS.get(rel)
        if rel.startswith("/journal/"):
            section = "/journal/"
        elif rel.startswith("/templates/"):
            section = "/templates.html"
        elif rel.startswith("/collections/"):
            section = "/collections.html"
        if section:
            b = b.replace(f'<a href="{section}">', f'<a href="{section}" aria-current="page">', 1)
        # On the library and product pages the purchase destination is one click away.
        if rel == "/templates.html" or rel.startswith("/templates/"):
            b = re.sub(r'<a class="btn btn-sm header-cta" href="/templates.html">.*?</a>',
                       '<a class="btn btn-sm header-cta" href="https://www.etsy.com/shop/oakandscrollstudio" rel="noopener">Etsy shop <span aria-hidden="true">↗</span></a>', b)
    return b


def main():
    pages = glob.glob(os.path.join(SITE, "*.html")) + glob.glob(os.path.join(SITE, "journal", "*.html"))
    for p in pages:
        html = open(p, encoding="utf-8").read()
        rel = "/" + os.path.relpath(p, SITE).replace(os.sep, "/")
        for k in ("header", "footer"):
            html = re.sub(rf"<!-- @{k} -->.*?<!-- /@{k} -->", lambda m, k=k: f"<!-- @{k} -->\n{block(k, rel)}\n<!-- /@{k} -->", html, flags=re.S)
        open(p, "w", encoding="utf-8").write(html)
        print("synced", rel)


if __name__ == "__main__":
    main()
