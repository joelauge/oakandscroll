#!/bin/bash
# Copies the public site into docs/ (GitHub Pages source), leaving dev files out.
set -e
cd "$(dirname "$0")"
rm -rf docs && cp -r site docs
rm -rf docs/README.md docs/DESIGN_NOTES.md docs/scripts docs/partials docs/assets/brand.md
find docs -name __pycache__ -prune -exec rm -rf {} +
touch docs/.nojekyll

# Cache-busting: browsers keep /assets for 10 minutes (GitHub Pages max-age=600). Stamp each CSS/JS link
# with a short hash of the file's contents, so a changed file is fetched at once and an unchanged one stays cached.
python3 - <<'PY'
import hashlib, os, re
root = "docs"
ver = {}
for d in ("assets/js", "assets/css"):
    for f in os.listdir(os.path.join(root, d)):
        if f.endswith((".js", ".css")):
            ver["/" + d + "/" + f] = hashlib.sha1(open(os.path.join(root, d, f), "rb").read()).hexdigest()[:8]
pat = re.compile(r'((?:src|href)=")(/assets/(?:js|css)/[A-Za-z0-9._-]+\.(?:js|css))(")')
n = 0
for dp, _, files in os.walk(root):
    for f in files:
        if not f.endswith(".html"):
            continue
        p = os.path.join(dp, f)
        s = open(p, encoding="utf-8").read()
        t = pat.sub(lambda m: m.group(1) + m.group(2) + ("?v=" + ver[m.group(2)] if m.group(2) in ver else "") + m.group(3), s)
        if t != s:
            open(p, "w", encoding="utf-8").write(t); n += 1
print(f"[publish] versioned asset links in {n} pages")
PY
