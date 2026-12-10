"""Internal link + asset crawl of docs/: every href/src that points inside the site must resolve to a file."""
import os, re, sys, html
from urllib.parse import urlparse, unquote
D = "/home/claude/oakandscroll/docs"
bad, n_files, n_links = [], 0, 0
for root, _, files in os.walk(D):
    for f in files:
        if not f.endswith(".html"): continue
        n_files += 1
        p = os.path.join(root, f); s = open(p, encoding="utf-8").read()
        rel = "/" + os.path.relpath(p, D)
        for u in re.findall(r'(?:href|src|data-src)="([^"]+)"', s):
            u = html.unescape(u)
            if u.startswith(("http", "mailto:", "#", "data:", "tel:")) or u.startswith("/api/"): continue
            path = urlparse(u).path
            if not path: continue
            n_links += 1
            full = os.path.normpath(os.path.join(D, path.lstrip("/")) if path.startswith("/") else os.path.join(os.path.dirname(p), path))
            full = unquote(full)
            if path.endswith("/"): full = os.path.join(full, "index.html")
            if not os.path.exists(full): bad.append((rel, u))
print(f"{n_files} HTML files, {n_links} internal links/assets, {len(bad)} broken")
for b in bad[:30]: print("  ", b)
