#!/bin/bash
# Full site rebuild after the engine rewrites templates/*.xlsx:
# fresh renders, error scan, worked-example tests, then pages, then docs/.
set -e
cd "$(dirname "$0")"
python3 engine/render_batch.py hero --force
python3 engine/render_batch.py sheets --force
python3 engine/render_batch.py cards --force
python3 engine/verify.py --json engine/tests/verify_all.json > /dev/null
python3 engine/namecheck.py --json engine/tests/namecheck.json
python3 engine/tests/worked_examples.py
python3 site/scripts/sync_catalog.py
./publish.sh
