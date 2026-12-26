#!/usr/bin/env bash
# The express-map regress snapshot (express-map C72, C78 (3), C81 (1)).
# Usage: regress-snapshot.sh OUT [--js-only]
#
# Without --js-only, first runs js-map's snapshot
# (docs/plans/js-map/evidence/regress-snapshot.sh OUT: regress-go, regress-python,
# regress-java, each recipe's stdout and `<target> exit=<code>`, the record and
# compose hashes, js-map C84). Then, and alone with --js-only, appends:
#   - the line `== node map`;
#   - `regress-javascript exit=<code>` for
#     make regress-javascript JS_CORPORA="pm2 verdaccio" JS_CORPORA_javascript="pm2 verdaccio" \
#       JS_CORPORA_javascript-ext-express=verdaccio
#     (variables the Makefile does not use yet are ignored by make);
#   - for pm2 then verdaccio: the `== <c>` line; the Node map's recipe lines, i.e.
#     the `  javascript` heading and, inside its block, the `    map      TOTAL …`,
#     `    framework …` and `    +overlay TOTAL …` lines; the corpus's two floor
#     lines (`… lines covered: …`); and `sha256 <hex> node-records:<c>` over the
#     sorted (LC_ALL=C) records of scan-results/js-map/regress/<c>/poi.jsonl whose
#     `rule` does not contain `javascript-ext-express`.
# Timings and other load-dependent lines are not copied; stderr is not captured.
# Exits 0 only when every recipe and every hash step succeeded. Run from anywhere.
set -o pipefail
export LC_ALL=C

out=${1:?usage: regress-snapshot.sh OUT [--js-only]}
js_only=0
case "${2:-}" in
  "") ;;
  --js-only) js_only=1 ;;
  *) echo "usage: regress-snapshot.sh OUT [--js-only]" >&2; exit 2 ;;
esac
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
root=$(cd "$(dirname "$0")/../../../.." && pwd) || exit 2
cd "$root" || exit 2
unset NODE_OPTIONS

rc=0
if [ "$js_only" -eq 0 ]; then
  bash docs/plans/js-map/evidence/regress-snapshot.sh "$out" || rc=1
else
  : > "$out" || exit 2
fi

corpora="pm2 verdaccio"
log=$(mktemp) || exit 2
trap 'rm -f "$log"' EXIT
echo "== node map" >> "$out"
make regress-javascript JS_CORPORA="$corpora" JS_CORPORA_javascript="$corpora" \
  JS_CORPORA_javascript-ext-express=verdaccio > "$log"
code=$?
echo "regress-javascript exit=$code" >> "$out"
[ "$code" -eq 0 ] || rc=1

for c in $corpora; do
  block=$(awk -v c="$c" '
    /^== / { on = ($0 == "== " c); if (on) print; js = 0; next }
    !on { next }
    /^  [^ ]/ { js = ($0 == "  javascript"); if (js) print; next }
    js && (/^    map      TOTAL / || /^    framework / || /^    \+overlay TOTAL /) { print; next }
    / lines covered: / { print }
  ' "$log")
  if [ -n "$block" ]; then
    printf '%s\n' "$block" >> "$out"
  else
    echo "missing == $c" >> "$out"; rc=1
  fi
  p=scan-results/js-map/regress/$c/poi.jsonl
  if [ -f "$p" ]; then
    h=$(python3 -c '
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    if "javascript-ext-express" not in (json.loads(line).get("rule") or ""):
        sys.stdout.write(line)
' "$p" | sort | shasum -a 256 | cut -d' ' -f1)
    if [ $? -eq 0 ]; then
      echo "sha256 $h node-records:$c" >> "$out"
    else
      echo "node-records:$c failed" >> "$out"; rc=1
    fi
  else
    echo "missing $p" >> "$out"; rc=1
  fi
done
exit $rc
