#!/usr/bin/env bash
# probe-6: the Fix 2 shape checks on probe6/mini/t.py for PROBE6 = "", 2, 12
cd "$(dirname "$0")/../.."
OG="${OPENGREP_BIN:-$(git rev-parse --show-toplevel)/../opengrep/bin/opengrep}"
for v in ${MINI_VARIANTS:-"" 2 12}; do
  echo "== PROBE6=$v"
  PROBE6=$v .venv/bin/python probe6/mini/gen.py "${VIA:-ctor}" > probe6/mini/rules-$v.json
  "$OG" scan --json --quiet --config probe6/mini/rules-$v.json probe6/mini/t.py \
    | jq -r '(.errors[]? | "ERROR \(.message)"), (.results[] | "\(.start.line) \(.check_id|split(".")|last)")' | sort -n
done
