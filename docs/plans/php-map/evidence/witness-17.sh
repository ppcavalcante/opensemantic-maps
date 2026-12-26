#!/usr/bin/env bash
# php-map slice 17 witness of record (04-slices.md, "Witness commands", Slice 17: steps (1)-(6),
# with the common steps they name: the regress lines and the reads check with S=$X/slice-17.md
# and the recall watch, the check run, the test run with R="", the regress diff and the
# immutability check).
# Usage: bash docs/plans/php-map/evidence/witness-17.sh LOGDIR STAGE, STAGE one of a, lines, b, diff, c.
# Run one stage at a time, each to its end, never two at once: a's regress-php, b's make check and
# regress snapshot and c's regress-javascript share scan-results/ and the machine.
# Stage a: step (1), the deciding regress (make regress-php, timed, into LOGDIR/php-regress.txt;
#   uptime right after it into LOGDIR/php-load.txt) and its P75 count; step (2), nothing left
#   undecided; step (3), the regress lines, the recall watch and the reads check with
#   S=$X/slice-17.md; and step (6), the doc greps. Its output goes to LOGDIR/w17-a.txt.
#   Step (3) compares slice-17.md's `- time:` line with this run's times, so it prints a
#   mismatch until slice-17.md's measured lines are set from this stage's logs.
# Stage lines: step (3) and step (6) again, on stage a's saved LOGDIR/php-regress.txt and
#   php-load.txt and the regress directory stage a left, with no new regress, after
#   slice-17.md's measured lines were set from stage a; into LOGDIR/w17-lines.txt.
# Stage b: step (4), make check (LOGDIR/w17-check.log) and the test run with R=""
#   (LOGDIR/php-test.txt); step (5), the regress diff (regress-snapshot.sh, which runs the Go,
#   Python, Java and JavaScript regresses, into LOGDIR/php-regress-now.txt) and the immutability
#   check before and after. Its summary goes to LOGDIR/w17-b.txt.
# Stage diff: step (5) again without make check: the immutability check, the regress diff and the
#   immutability check, into LOGDIR/w17-diff.txt (snapshot log LOGDIR/w17-snapshot.txt). Added after
#   stage b's snapshot failed (Stapler's scan timed out at a load near 30, then the JavaScript
#   regress was killed by SIGKILL from outside); stage b's logs are kept under LOGDIR/b-run1/.
# Stage c: step (5, continued), growthbook (C110 (5)): make regress-javascript, about an hour
#   (express-map C91), into LOGDIR/js-full.txt, and growthbook's five lines; into
#   LOGDIR/w17-c.txt.
# The witness's /tmp files are written under LOGDIR instead; the commands are otherwise 04's.
SP=${1:?usage: witness-17.sh LOGDIR a|lines|b|diff|c}; ST=${2:?usage: witness-17.sh LOGDIR a|lines|b|diff|c}; mkdir -p "$SP"
SP=$(cd "$SP" && pwd)
cd "$(dirname "$0")/../../../.." || exit 2
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)   # 04's common setup line (04-slices.md:85); no step of slice 17 uses it
S=$X/slice-17.md
R=""
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"   # diff=0 (1 lists a change, 128 a git failure)
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"   # status=0
}
blk() { awk -v c="$1" '/^== /{on=($0=="== " c)} on' $SP/php-regress.txt; }   # one corpus's block of the regress output
steps_12() {
  echo "== (1) the deciding regress (C5, P75) $(date)"; uptime
  /usr/bin/time -p make regress-php 2>&1 | tee $SP/php-regress.txt; echo "exit=$?"   # exit=0
  uptime > $SP/php-load.txt                                                # the load right after the regress (C103)
  cat $SP/php-load.txt
  sed -nE 's/^    \+overlay TOTAL oracle sites ([0-9]+), found ([0-9]+) .*/\2 \1/p' $SP/php-regress.txt | awk '$2 > 0 && $1/$2 >= 0.9' | wc -l   # prints 2 (C108)
  echo "== (2) nothing left undecided"
  o=$($PY build/coverage.py maps/php.yaml --list unreviewed); echo "exit=$?"   # exit=0
  printf '%s\n' "$o" | grep -c .                                           # prints 0
  grep -c 'seed, provisional (C104)' maps/php.yaml                         # prints 0
}
steps_3() {
  echo "== (3) the regress lines and the reads check with S=$S $(date)"
  grep -cE '^- recall: (freshrss|cacti) (map|\+overlay) [0-9]+/[0-9]+ [0-9.]+%$' "$S"   # prints 4
  grep -cE '^- time: oracle freshrss [0-9.]+ s, oracle cacti [0-9.]+ s, scan freshrss [0-9.]+ s, scan cacti [0-9.]+ s, regress [0-9.]+ s, load [0-9.]+/[0-9.]+/[0-9.]+$' "$S"   # prints 1
  real=$(awk '/^real /{print $2}' $SP/php-regress.txt); ld=$(sed -nE 's/.*load averages?: ([0-9.]+),? ([0-9.]+),? ([0-9.]+).*/\1\/\2\/\3/p' $SP/php-load.txt); echo "$real $ld"   # two values
  [ -n "$real" ] && [ -n "$ld" ] && grep -cF "regress $real s, load $ld" "$S"   # prints 1 (the recorded values are the measured ones)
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
  ); echo "$over"                                                          # a number
  [ "$over" -eq 0 ] || [ "$(grep -cE '^- watch: [A-Za-z0-9-]+ open — time ' "$S")" -ge 1 ]; echo "time-watch=$?"   # time-watch=0
  for c in freshrss cacti; do blk $c | awk -v c="$c" '/^    (map      |\+overlay )TOTAL /{k=($1=="map")?"map":"+overlay"; sub(/.*oracle sites /,""); split($0,a,/, found | -> recall |%/); print "- recall: " c " " k " " a[2] "/" a[1] " " a[3] "%"}'; done > $SP/php-recall.txt
  grep -cxFf $SP/php-recall.txt "$S"                                       # prints 4 (C108)
  for c in freshrss cacti; do for k in oracle scan; do v=$(blk $c | awk -v k="$k" '$1==k && $2=="s:" {print $3}'); grep -qE "(: |, )$k $c $v s" "$S" || echo "mismatch $k $c"; done; done   # prints nothing (C118)
  : > $SP/php-ss.tsv
  for c in freshrss cacti; do f=scan-results/php-map/regress/$c/source-sink-overlay.jsonl
    test -f "$f" || { echo "missing $f"; continue; }
    n=$(blk $c | sed -nE 's/^  source-sink \+overlay ([0-9]+)$/\1/p'); [ "$(wc -l < "$f" | tr -d ' ')" = "$n" ] || echo "count $c"
    jq -r --arg c "$c" '[$c, "\(.file):\(.function_line)", .function] | join("\t")' "$f" >> $SP/php-ss.tsv
  done                                                                     # prints nothing (C116)
  sort -u -o $SP/php-ss.tsv $SP/php-ss.tsv
  $PY - $X <<'PYEOF' | sort -u > $SP/php-read.tsv   # macOS sed writes \t as t, so the key is built in Python
import glob, re, sys
for f in sorted(glob.glob(sys.argv[1] + "/slice-*.md")):
    for l in open(f, encoding="utf-8"):
        m = re.match(r"- read: (freshrss|cacti) (\S+:[0-9]+) (.*?) — ", l)
        if m: print("\t".join(m.groups()))
PYEOF
  comm -23 $SP/php-ss.tsv $SP/php-read.tsv | wc -l                         # prints 0 (none missing)
  echo "== the recall watch"
  low=$(sed -nE 's/^- recall: [a-z]+ \+overlay ([0-9]+)\/([0-9]+) .*/\1 \2/p' "$S" | awk '$2 > 0 && $1/$2 < 0.9' | wc -l); echo "$low"
  [ "$low" -eq 0 ] || [ "$(grep -cE '^- watch: [a-z]+ open — recall ' "$S")" -ge "$low" ]; echo "recall-watch=$?"   # recall-watch=0
}
steps_6() {
  echo "== (6) the docs"
  grep -c 'Phase 9' CLAUDE.md                                              # a number > 0
  grep -c 'docs/plans/php-map/evidence/slice-17.md' CLAUDE.md              # a number > 0
  grep -c '^## D28' docs/DECISIONS.md                                      # prints 1
}
steps_test() {
  echo "== (4) the test run with R=\"$R\" $(date)"; uptime
  make php-test 2>&1 | tee $SP/php-test.txt; echo "exit=$?"               # exit=0
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' $SP/php-test.txt               # prints 2 (PHP_TEST_MODULES, then PHP_SHARED_TESTS)
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' $SP/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"   # prints 0 (C113)
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" $SP/php-test.txt || echo "missing $r"; done   # prints nothing (R is empty)
  date; uptime
}
case "$ST" in
a)
  { steps_12; steps_3; steps_6; } > $SP/w17-a.txt 2>&1; echo "stage a done $(date)"; exit 0 ;;
lines)
  test -s $SP/php-regress.txt && test -s $SP/php-load.txt || { echo "stage lines needs stage a's php-regress.txt and php-load.txt in $SP"; exit 2; }
  { steps_3; steps_6; } > $SP/w17-lines.txt 2>&1; echo "stage lines done $(date)"; exit 0 ;;
b)
  {
    echo "== (5) immutability before"; immutability
    echo "== (4) make check start $(date)"; uptime
    /usr/bin/time -p make check > $SP/w17-check.log 2>&1; echo "check exit=$?"; date; uptime   # check exit=0
    tail -n 30 $SP/w17-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
    steps_test > $SP/w17-test.txt 2>&1; echo "test run done"; tail -n 7 $SP/w17-test.txt   # exit=0, 2, 0, the date and uptime
    echo "== (5) the regress diff $(date)"; uptime
    bash $X/regress-snapshot.sh $SP/php-regress-now.txt > $SP/w17-snapshot.txt 2>&1; echo "exit=$?"   # exit=0
    diff $X/regress-before.txt $SP/php-regress-now.txt; echo "regress diff=$?"   # prints nothing, then regress diff=0
    date; uptime
    echo "== (5) immutability after"; immutability
  } > $SP/w17-b.txt 2>&1
  echo "stage b done $(date)"; exit 0 ;;
diff)
  {
    echo "== (5) immutability before"; immutability
    echo "== (5) the regress diff $(date)"; uptime
    bash $X/regress-snapshot.sh $SP/php-regress-now.txt > $SP/w17-snapshot.txt 2>&1; echo "exit=$?"   # exit=0
    diff $X/regress-before.txt $SP/php-regress-now.txt; echo "regress diff=$?"   # prints nothing, then regress diff=0
    date; uptime
    echo "== (5) immutability after"; immutability
  } > $SP/w17-diff.txt 2>&1
  echo "stage diff done $(date)"; exit 0 ;;
c)
  {
    echo "== (5, continued) growthbook (C110 (5)) $(date)"; uptime
    make regress-javascript > $SP/js-full.txt 2>&1; echo "exit=$?"          # exit=0
    date; uptime
    sed -E 's/; points .*//' $SP/js-full.txt | awk '/^== /{on=($0=="== growthbook")} on' > $SP/js-gb.txt
    for l in '    map      TOTAL oracle sites 2179, found 1319 -> recall 60.5%' '    +overlay TOTAL oracle sites 2179, found 1399 -> recall 64.2%' \
      '    map      TOTAL oracle sites 3059, found 874 -> recall 28.6%' '    +overlay TOTAL oracle sites 3059, found 3025 -> recall 98.9%' '    claimed map-alone 874/876 (99.8%)'; do grep -cxF "$l" $SP/js-gb.txt; done   # prints 1 five times
    echo "== immutability"; immutability
  } > $SP/w17-c.txt 2>&1
  echo "stage c done $(date)"; exit 0 ;;
*) echo "stage must be a, lines, b, diff or c"; exit 2 ;;
esac
