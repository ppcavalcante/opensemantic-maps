#!/usr/bin/env bash
# probe-6 addendum: Fix 1 + the narrow Fix 2 ("s"), without and with (b), then HEAD's rules again
cd "$(dirname "$0")/.."
probe6/variant.sh v1s 1s
probe6/variant.sh v1sb 1sb
for pair in v1s:1s v1sb:1sb; do
  n=${pair%%:*}; v=${pair#*:}
  PROBE6=$v make -o .venv/bin/python generate > /dev/null 2>&1
  echo "== $n rules bytes: $(cat rules/python/*.yaml | wc -c | tr -d ' ')" | tee probe6/out/$n/sizes.txt
  .venv/bin/python probe6/fixture_diff.py > probe6/out/$n/fixture_diff.txt 2>&1
  .venv/bin/python probe6/compare.py $n > probe6/out/$n/compare.txt
done
PROBE6= make -o .venv/bin/python generate > /dev/null 2>&1
echo NARROW-DONE
