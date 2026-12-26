#!/usr/bin/env bash
# php-map slice 12, fix round 1: scans each regress corpus's listed files with binds12.yaml, with
# the flags tools/scan.sh passes, and feeds the result. From the repository root:
#   bash docs/plans/php-map/evidence/files-12/binds12.sh <out-dir>
set -euo pipefail
. tools/_common.sh
OG="$(resolve_engine)"
OUT="${1:?usage: binds12.sh <out-dir>}"; mkdir -p "$OUT"
for c in freshrss cacti; do
  d=scan-results/php-map/regress/$c
  FILES=(); while IFS= read -r f || [ -n "$f" ]; do [ -n "$f" ] && FILES+=("corpus/$c/$f"); done < "$d/files"
  [ ${#FILES[@]} -gt 0 ] || { echo "error: $c lists no files" >&2; exit 1; }
  "$OG" scan --config docs/plans/php-map/evidence/files-12/binds12.yaml --taint-interfile --taint-interfile-depth=-1 \
    --taint-intrafile --dataflow-traces --output-enclosing-context --timeout 0 --json --quiet \
    --output "$OUT/binds-$c.json" "${FILES[@]}"
  python3 tools/feed.py "$OUT/binds-$c.json" --root "corpus/$c" > "$OUT/binds-$c.jsonl" 2> "$OUT/binds-$c.feed.json"
  echo "$c: $(wc -l < "$OUT/binds-$c.jsonl") matches"
done
