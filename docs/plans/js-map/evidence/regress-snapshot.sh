#!/usr/bin/env bash
# The Go/Python/Java regress snapshot (js-map C84). Usage: regress-snapshot.sh OUT
#
# Runs `make regress-go`, `make regress-python` and `make regress-java`, in that
# order, each under `set -o pipefail`, and writes to OUT:
#   - each recipe's full stdout, then one line `<target> exit=<code>`;
#   - one line `sha256 <hex> <path>` per scan-results/<c>.poi.jsonl of the Go,
#     Python and Java corpora (the Makefile's GO_CORPORA, PY_CORPORA,
#     JAVA_CORPORA, in that order);
#   - one line `sha256 <hex> compose:<c>` per
#     `python3 tools/compose.py scan-results/<c>.poi.jsonl source-sink` output,
#     same order (the Go and Python recipes send it to /dev/null; red-team-3 F4).
# A missing record file or a failed compose writes `missing <path>` or
# `compose:<c> exit=<code>` instead of a hash line. stderr is not captured (it
# holds load-dependent timings). Exits 0 only when all three recipes and every
# hash step succeeded. Run from the repository root.
set -o pipefail

out=${1:?usage: regress-snapshot.sh OUT}
root=$(cd "$(dirname "$0")/../../../.." && pwd) || exit 2
cd "$root" || exit 2

corpora() { sed -n "s/^$1 *:= *//p" Makefile; }
GO=$(corpora GO_CORPORA)
PY=$(corpora PY_CORPORA)
JAVA=$(corpora JAVA_CORPORA)
[ -n "$GO" ] && [ -n "$PY" ] && [ -n "$JAVA" ] || { echo "error: corpus lists not found in Makefile" >&2; exit 2; }

rc=0
: > "$out" || exit 2
for t in regress-go regress-python regress-java; do
  make "$t" | tee -a "$out"
  code=$?
  echo "$t exit=$code" >> "$out"
  [ "$code" -eq 0 ] || rc=1
done

for c in $GO $PY $JAVA; do
  p=scan-results/$c.poi.jsonl
  if [ -f "$p" ]; then
    echo "sha256 $(shasum -a 256 < "$p" | cut -d' ' -f1) $p" >> "$out"
  else
    echo "missing $p" >> "$out"; rc=1
  fi
done

for c in $GO $PY $JAVA; do
  p=scan-results/$c.poi.jsonl
  h=$(python3 tools/compose.py "$p" source-sink | shasum -a 256 | cut -d' ' -f1)
  code=$?
  if [ "$code" -eq 0 ]; then
    echo "sha256 $h compose:$c" >> "$out"
  else
    echo "compose:$c exit=$code" >> "$out"; rc=1
  fi
done
exit $rc
