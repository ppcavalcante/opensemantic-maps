#!/usr/bin/env bash
# probe-6: copy the probe code and the small per-variant results to the main checkout
set -euo pipefail
cd "$(dirname "$0")/.."
D="$(git rev-parse --show-toplevel)/docs/plans/python-map/evidence/probe-6"
mkdir -p "$D/mini" "$D/results"
cp probe6/python.py.diff probe6/fixtures_12.diff probe6/fix1_stats.txt "$D/"
cp probe6/*.sh probe6/*.py "$D/"
cp probe6/mini/t.py probe6/mini/gen.py probe6/mini/run.sh "$D/mini/"
for v in v0 v1 v2 v12 v12b v12bc; do
  mkdir -p "$D/results/$v"
  for f in summary.txt compare.txt sizes.txt fixture_diff.txt pip.recall.txt borg.recall.txt pip.source-sink.txt borg.source-sink.txt; do
    [ -f "probe6/out/$v/$f" ] && cp "probe6/out/$v/$f" "$D/results/$v/"
  done
done
find "$D" -type f | sort
