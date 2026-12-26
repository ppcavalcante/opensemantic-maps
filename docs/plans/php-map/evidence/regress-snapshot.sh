#!/usr/bin/env bash
# The php-map regress snapshot (php-map C99, C110 (1)).
# Usage: regress-snapshot.sh OUT
#
# First runs express-map's snapshot
# (docs/plans/express-map/evidence/regress-snapshot.sh OUT: js-map's Go, Python and
# Java lines and hashes, then `== node map`, `regress-javascript exit=<code>` for
# pm2 and verdaccio with the Express map on verdaccio only, the Node map's TOTAL
# and floor lines and the node-records hashes). Then appends, from the files that
# run left under scan-results/js-map/regress/ (each must be newer than this run's
# start, so a stale file from an earlier run is refused):
#   - `== express map` and `  javascript-ext-express`, then verdaccio's Express
#     recall lines as the regress prints them: `    map      TOTAL …` and
#     `    claimed map-alone …`/`    c9 claimed-map …` from
#     javascript-ext-express.recall-map.txt, `    +overlay TOTAL …` and
#     `    c9 overlay …` from javascript-ext-express.recall-overlay.txt;
#   - `sha256 <hex> express-records:verdaccio` over the sorted (LC_ALL=C) records of
#     verdaccio's poi.jsonl whose `rule` contains `javascript-ext-express`;
#   - for pm2 then verdaccio, `sha256 <hex> source-sink-map:<c>` and
#     `sha256 <hex> source-sink-overlay:<c>` over source-sink-map.txt and
#     source-sink-overlay.jsonl.
# Timings and other load-dependent lines are not copied; stderr is not captured.
# Exits 0 only when every recipe and every step succeeded. Run from anywhere.
set -o pipefail
export LC_ALL=C

out=${1:?usage: regress-snapshot.sh OUT}
[ $# -eq 1 ] || { echo "usage: regress-snapshot.sh OUT" >&2; exit 2; }
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
root=$(cd "$(dirname "$0")/../../../.." && pwd) || exit 2
cd "$root" || exit 2
unset NODE_OPTIONS

start=$(mktemp) || exit 2
trap 'rm -f "$start"' EXIT
rc=0
bash docs/plans/express-map/evidence/regress-snapshot.sh "$out" || rc=1

d=scan-results/js-map/regress
fresh() { [ -f "$1" ] && [ "$1" -nt "$start" ]; }

echo "== express map" >> "$out"
echo "  javascript-ext-express" >> "$out"
a=$d/verdaccio/javascript-ext-express.recall-map.txt
b=$d/verdaccio/javascript-ext-express.recall-overlay.txt
if fresh "$a" && fresh "$b"; then
  ta=$(grep '^TOTAL' "$a"); tb=$(grep '^TOTAL' "$b")
  if [ -n "$ta" ] && [ -n "$tb" ]; then
    echo "    map      $ta" >> "$out"
    echo "    +overlay $tb" >> "$out"
    { grep -E '^(claimed map-alone|c9 claimed-map) ' "$a" || true; grep '^c9 overlay ' "$b" || true; } | sed 's/^/    /' >> "$out"
  else
    echo "missing TOTAL in express recall" >> "$out"; rc=1
  fi
else
  echo "missing or stale express recall files" >> "$out"; rc=1
fi

p=$d/verdaccio/poi.jsonl
if fresh "$p"; then
  h=$(python3 -c '
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    if "javascript-ext-express" in (json.loads(line).get("rule") or ""):
        sys.stdout.write(line)
' "$p" | sort | shasum -a 256 | cut -d' ' -f1)
  if [ $? -eq 0 ]; then
    echo "sha256 $h express-records:verdaccio" >> "$out"
  else
    echo "express-records:verdaccio failed" >> "$out"; rc=1
  fi
else
  echo "missing or stale $p" >> "$out"; rc=1
fi

for c in pm2 verdaccio; do
  for k in map overlay; do
    case $k in map) f=$d/$c/source-sink-map.txt ;; overlay) f=$d/$c/source-sink-overlay.jsonl ;; esac
    if fresh "$f"; then
      echo "sha256 $(shasum -a 256 < "$f" | cut -d' ' -f1) source-sink-$k:$c" >> "$out"
    else
      echo "missing or stale $f" >> "$out"; rc=1
    fi
  done
done
exit $rc
