#!/usr/bin/env bash
# php-map slice 7 witness of record (04-slices.md Witness commands, slice 7).
# Usage: bash docs/plans/php-map/evidence/witness-7.sh LOGDIR a   then   ... LOGDIR b
# Stage a runs step (4)'s regress first (Deviations 1: feasibility.py reads its outputs, so it
# must follow the regress, and the step-(1) call refuses outputs older than its stamp), then
# step (1)'s feasibility script, into LOGDIR/w7-a.txt:
#   feasibility.py --stamp; the timed make regress-php (/tmp/php-regress.txt); uptime
#   (/tmp/php-load.txt); both copied into LOGDIR; then feasibility.py (/tmp/php-feas.txt, kept
#   as LOGDIR/php-feas.txt).
# Between the stages slice-7.md's measured lines (`- recall:`, `- time:`) and feasibility-1.md's
# printed lines are set from stage a's logs, since stage b compares them with this run.
# Stage b runs feasibility.py again and compares it with stage a's lines, then steps (1)-(3)'s
# checks, step (4)'s regress lines and reads check with S=$X/slice-7.md and the immutability
# check into LOGDIR/w7-short.txt; then make check (step 4) into LOGDIR/w7-check.log and the
# immutability check again.
SP=${1:?usage: witness-7.sh LOGDIR a|b}; ST=${2:?usage: witness-7.sh LOGDIR a|b}; mkdir -p "$SP"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
S=$X/slice-7.md
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
blk() { awk -v c="$1" '/^== /{on=($0=="== " c)} on' /tmp/php-regress.txt; }
steps_a() {
  echo "== (4) the regress, run first (Deviations 1) $(date)"; uptime
  $PY $X/feasibility.py --stamp; echo "stamp exit=$?"
  /usr/bin/time -p make regress-php 2>&1 | tee /tmp/php-regress.txt; echo "exit=$?"
  uptime > /tmp/php-load.txt; cat /tmp/php-load.txt
  cp /tmp/php-regress.txt /tmp/php-load.txt $SP/
  for c in freshrss cacti; do grep -c "^== $c$" /tmp/php-regress.txt; done
  grep -cE '^    (map      |\+overlay )TOTAL ' /tmp/php-regress.txt
  grep -cE '^  (oracle|scan) s: [0-9.]+$' /tmp/php-regress.txt
  echo "== (1) the feasibility lines (C98) $(date)"
  $PY $X/feasibility.py 2>&1 | tee /tmp/php-feas.txt; echo "exit=$?"
  cp /tmp/php-feas.txt $SP/php-feas.txt
}
steps_b() {
  cp $SP/php-regress.txt /tmp/php-regress.txt; cp $SP/php-load.txt /tmp/php-load.txt; cp $SP/php-feas.txt /tmp/php-feas.txt
  echo "== (1) the feasibility lines (C98) $(date)"
  # the script again, on the same regress outputs: exit=0, then cmp prints nothing
  $PY $X/feasibility.py > /tmp/php-feas-b.txt 2>&1; echo "exit=$?"; cmp /tmp/php-feas.txt /tmp/php-feas-b.txt
  for k in 'map' '\+overlay' 'claimed-shape share'; do grep -cE "^feasibility (freshrss|cacti) $k [0-9]+/[0-9]+ \([0-9.]+%\)$" /tmp/php-feas.txt; done
  grep -cE '^feasibility (freshrss|cacti) partial-parse [0-9]+$' /tmp/php-feas.txt
  grep -cE '^feasibility forms (regex|literal)/(regex|literal)/guards-(on|off)$' /tmp/php-feas.txt
  # feasibility-1.md quotes every printed line verbatim: prints 9
  grep -cxFf /tmp/php-feas.txt $X/feasibility-1.md
  echo "== (2) the verdict for the user"
  grep -cE '^verdict: (GO|STOP)$' $X/feasibility-1.md
  echo "== (3) the class groups (C97)"
  G=$X/class-groups.tsv
  $PY $X/class-groups.py > /tmp/php-groups.tsv; cmp /tmp/php-groups.tsv $G; echo "exit=$?"
  cut -f2 $G | sort | uniq -d | wc -l
  diff <(cut -f2 $G | sort) <(grep -v '^#' coverage/php-api-surface.txt | cut -f1 | sort -u)
  cut -f1 $G | sort -un | tr '\n' ' '; echo
  o=$($PY build/coverage.py maps/php.yaml --list mapped) || echo "coverage failed"; printf '%s\n' "$o" | cut -f1 | sort | comm -12 - <(awk -F'\t' '$1==9 {print $2}' $G | sort) | wc -l
  echo "== (4) the regress lines and the reads check $(date)"
  grep -cE '^- recall: (freshrss|cacti) (map|\+overlay) [0-9]+/[0-9]+ [0-9.]+%$' "$S"
  grep -cE '^- time: oracle freshrss [0-9.]+ s, oracle cacti [0-9.]+ s, scan freshrss [0-9.]+ s, scan cacti [0-9.]+ s, regress [0-9.]+ s, load [0-9.]+/[0-9.]+/[0-9.]+$' "$S"
  real=$(awk '/^real /{print $2}' /tmp/php-regress.txt); ld=$(sed -nE 's/.*load averages?: ([0-9.]+),? ([0-9.]+),? ([0-9.]+).*/\1\/\2\/\3/p' /tmp/php-load.txt); echo "$real $ld"
  [ -n "$real" ] && [ -n "$ld" ] && grep -cF "regress $real s, load $ld" "$S"
  over=$($PY - "$S" <<'PYEOF'
import re, subprocess, sys
mk = subprocess.run(["make", "-pn", "regress-php"], capture_output=True, text=True).stdout
def lim(name, corpus):
    m = re.search(rf"^{name}_{corpus} :?= ([0-9.]+)$", mk, re.M) or re.search(rf"^{name} :?= ([0-9.]+)$", mk, re.M)
    return float(m.group(1))
t = re.search(r"^- time: oracle freshrss ([0-9.]+) s, oracle cacti ([0-9.]+) s, scan freshrss ([0-9.]+) s, scan cacti ([0-9.]+) s", open(sys.argv[1]).read(), re.M)
v = [float(x) for x in t.groups()]
pairs = [(v[0], lim("ORACLE_SECONDS", "freshrss")), (v[1], lim("ORACLE_SECONDS", "cacti")), (v[2], lim("SCAN_SECONDS", "freshrss")), (v[3], lim("SCAN_SECONDS", "cacti"))]
print(sum(1 for s, l in pairs if s > l / 2))
PYEOF
  ); echo "$over"
  [ "$over" -eq 0 ] || [ "$(grep -cE '^- watch: [A-Za-z0-9-]+ open — time ' "$S")" -ge 1 ]; echo "time-watch=$?"
  for c in freshrss cacti; do blk $c | awk -v c="$c" '/^    (map      |\+overlay )TOTAL /{k=($1=="map")?"map":"+overlay"; sub(/.*oracle sites /,""); split($0,a,/, found | -> recall |%/); print "- recall: " c " " k " " a[2] "/" a[1] " " a[3] "%"}'; done > /tmp/php-recall.txt
  grep -cxFf /tmp/php-recall.txt "$S"
  for c in freshrss cacti; do for k in oracle scan; do v=$(blk $c | awk -v k="$k" '$1==k && $2=="s:" {print $3}'); grep -qE "(: |, )$k $c $v s" "$S" || echo "mismatch $k $c"; done; done
  : > /tmp/php-ss.tsv
  for c in freshrss cacti; do f=scan-results/php-map/regress/$c/source-sink-overlay.jsonl
    test -f "$f" || { echo "missing $f"; continue; }
    n=$(blk $c | sed -nE 's/^  source-sink \+overlay ([0-9]+)$/\1/p'); [ "$(wc -l < "$f" | tr -d ' ')" = "$n" ] || echo "count $c"
    jq -r --arg c "$c" '[$c, "\(.file):\(.function_line)", .function] | join("\t")' "$f" >> /tmp/php-ss.tsv
  done
  sort -u -o /tmp/php-ss.tsv /tmp/php-ss.tsv
  $PY - $X <<'PYEOF' | sort -u > /tmp/php-read.tsv
import glob, re, sys
for f in sorted(glob.glob(sys.argv[1] + "/slice-*.md")):
    for l in open(f, encoding="utf-8"):
        m = re.match(r"- read: (freshrss|cacti) (\S+:[0-9]+) (.*?) — ", l)
        if m: print("\t".join(m.groups()))
PYEOF
  comm -23 /tmp/php-ss.tsv /tmp/php-read.tsv | wc -l
  echo "== immutability"
  immutability
}
if [ "$ST" = a ]; then steps_a > $SP/w7-a.txt 2>&1; echo "stage a done $(date)"; exit 0; fi
[ "$ST" = b ] || { echo "stage must be a or b"; exit 2; }
steps_b > $SP/w7-short.txt 2>&1; echo "short done $(date)"
echo "== (4) make check start $(date)"; uptime
/usr/bin/time -p make check > $SP/w7-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w7-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== immutability after check"
immutability
