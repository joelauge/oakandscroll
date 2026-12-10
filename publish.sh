#!/bin/bash
# Copies the public site into docs/ (GitHub Pages source), leaving dev files out.
set -e
cd "$(dirname "$0")"
rm -rf docs && cp -r site docs
rm -rf docs/README.md docs/DESIGN_NOTES.md docs/scripts docs/partials docs/assets/brand.md
find docs -name __pycache__ -prune -exec rm -rf {} +
touch docs/.nojekyll
