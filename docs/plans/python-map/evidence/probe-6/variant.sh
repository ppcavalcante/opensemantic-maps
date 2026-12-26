#!/usr/bin/env bash
# probe-6: one variant end to end. Usage: probe6/variant.sh <name> <PROBE6 value>
#   generate -> check -> regress-python -> per-corpus recall/compose/pip-wheel point
#   -> timed scan per corpus. Everything lands in probe6/out/<name>/.
# SKIP_REGRESS=1 reuses the variant's regress log (reruns nothing but the analysis).
set -uo pipefail
cd "$(dirname "$0")/.."
NAME=$1; export PROBE6=$2
export OPENGREP_BIN="${OPENGREP_BIN:-$(git rev-parse --show-toplevel)/../opengrep/bin/opengrep}"
O=probe6/out/$NAME; mkdir -p "$O"
MK="make -o .venv/bin/python"
if [ -z "${SKIP_REGRESS:-}" ]; then
  $MK generate > "$O/generate.log" 2>&1; echo "generate rc=$?" | tee -a "$O/summary.txt"
  $MK -k check > "$O/check.log" 2>&1; echo "check rc=$?" | tee -a "$O/summary.txt"
  grep -E 'FAIL|failed=|^(FAIL|ERROR)|Ran [0-9]+ tests|^OK|FAILED' "$O/check.log" | tee -a "$O/summary.txt"
  $MK regress-python > "$O/regress.log" 2>&1; echo "regress rc=$?" | tee -a "$O/summary.txt"
  grep -E '^==|findings|TOTAL|functions' "$O/regress.log" | tee -a "$O/summary.txt"
  for c in pip borg; do cp scan-results/$c.json scan-results/$c.poi.jsonl scan-results/$c.oracle.tsv scan-results/$c.files "$O/"; done
fi
for c in pip borg; do
  .venv/bin/python tools/recall.py maps/python.yaml "$O/$c.oracle.tsv" "$O/$c.poi.jsonl" --scan "$O/$c.json" > "$O/$c.recall.txt" 2>&1
  python3 tools/compose.py "$O/$c.poi.jsonl" source-sink > "$O/$c.source-sink.txt" 2> "$O/$c.source-sink.err"
  echo "$c compose: $(tail -1 "$O/$c.source-sink.err")" | tee -a "$O/summary.txt"
  echo "$c engine errors: $(jq '.errors|length' "$O/$c.json")" | tee -a "$O/summary.txt"
done
echo "pip wheel.py:274 pathlib.Path.copy points:" | tee -a "$O/summary.txt"
jq -c 'select(.where.file=="src/pip/_internal/operations/install/wheel.py" and .where.line==274) | [.rule,.labels.api,.code]' "$O/pip.poi.jsonl" | tee -a "$O/summary.txt"
if [ -z "${SKIP_TIME:-}" ]; then
  for c in pip borg; do
    { SCAN_FILES=$O/$c.files /usr/bin/time -p tools/scan.sh corpus/$c rules/python; } > "$O/$c.time.txt" 2>&1
    echo "$c timed scan: $(grep -E 'findings|^real' "$O/$c.time.txt" | tr '\n' ' ')" | tee -a "$O/summary.txt"
  done
fi
