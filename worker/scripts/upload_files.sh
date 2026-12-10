#!/usr/bin/env bash
# Upload the paid files to the FILES KV namespace (key = file name, as in src/products.js).
# Run from anywhere after setting the FILES id in wrangler.toml:  bash worker/scripts/upload_files.sh
# Re-run whenever a file is corrected; buyers' existing links serve the new bytes.
set -euo pipefail
WORKER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$(cd "$WORKER_DIR/../templates" && pwd)"

FILES=(
  "$T/debt-payoff-tracker.xlsx"
  "$T/debt-payoff-tracker-canada.xlsx"
  "$T/bundles/debt-free-kit.zip"
  "$T/bundles/debt-free-kit-canada.zip"
)

cd "$WORKER_DIR"
for f in "${FILES[@]}"; do
  [ -f "$f" ] || { echo "missing: $f" >&2; exit 1; }
  key="$(basename "$f")"
  size=$(wc -c < "$f")
  if [ "$size" -gt 26214400 ]; then echo "too large for KV (25 MiB): $f" >&2; exit 1; fi
  echo "uploading $key ($size bytes)"
  npx wrangler kv key put --binding FILES --path "$f" "$key" --remote
done
echo "done. Check with: npx wrangler kv key list --binding FILES --remote"
