#!/usr/bin/env bash
# probe-6 addendum: append the addendum, then copy report, code and v1s/v1sb results to the main checkout
set -euo pipefail
cd "$(dirname "$0")/.."
top="$(git rev-parse --show-toplevel)"  # its own line, so set -e stops on a failure
grep -q '^## Addendum: v1+2s' probe6/probe-6.md || cat probe6/addendum.md >> probe6/probe-6.md
cp probe6/probe-6.md "$top/docs/plans/python-map/evidence/probe-6.md"
probe6/export.sh > /dev/null
D="$top/docs/plans/python-map/evidence/probe-6"
for v in v1s v1sb; do
  mkdir -p "$D/results/$v"
  for f in summary.txt compare.txt compare-v1.txt sizes.txt fixture_diff.txt pip.recall.txt borg.recall.txt pip.source-sink.txt borg.source-sink.txt; do
    cp "probe6/out/$v/$f" "$D/results/$v/"
  done
done
grep -c '' "$top/docs/plans/python-map/evidence/probe-6.md"
ls "$D" "$D/results"
