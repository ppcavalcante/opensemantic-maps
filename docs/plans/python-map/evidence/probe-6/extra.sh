#!/usr/bin/env bash
# probe-6: after all.sh, the two cost-reduced Fix 2 layouts (b: no method
# constructor for a builtins owner; c: compact grouping), then HEAD's rules again.
cd "$(dirname "$0")/.."
until grep -q ALL-DONE probe6/all.log; do sleep 10; done
probe6/variant.sh v12b 12b
probe6/variant.sh v12bc 12bc
PROBE6= make -o .venv/bin/python generate > /dev/null 2>&1
echo EXTRA-DONE
