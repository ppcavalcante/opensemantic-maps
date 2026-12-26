#!/usr/bin/env bash
# probe-6: the four variants in sequence (v0 reuses the baseline regress), then
# regenerate HEAD's rules.
cd "$(dirname "$0")/.."
SKIP_REGRESS=1 probe6/variant.sh v0 ""
probe6/variant.sh v1 1
probe6/variant.sh v2 2
probe6/variant.sh v12 12
PROBE6= make -o .venv/bin/python generate > /dev/null 2>&1
echo ALL-DONE
