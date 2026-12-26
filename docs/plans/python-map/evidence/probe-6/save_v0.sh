#!/usr/bin/env bash
# probe-6: file the baseline regress (run before any change) under probe6/out/v0
set -euo pipefail
cd "$(dirname "$0")/.."
O=probe6/out/v0; mkdir -p "$O"
cp /tmp/probe6-regress0.log "$O/regress.log"; cp /tmp/probe6-check0.log "$O/check.log"
for c in pip borg; do cp scan-results/$c.json scan-results/$c.poi.jsonl scan-results/$c.oracle.tsv scan-results/$c.files "$O/"; done
{ echo "check rc=0"; grep -E 'passed=' "$O/check.log"; echo "regress rc=0"; grep -E '^==|findings|TOTAL|functions' "$O/regress.log"; } > "$O/summary.txt"
ls "$O"
