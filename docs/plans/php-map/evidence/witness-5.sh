#!/usr/bin/env bash
# php-map slice 5 witness of record (04-slices.md Witness commands, slice 5).
# Usage: bash docs/plans/php-map/evidence/witness-5.sh LOGDIR a   then   ... LOGDIR b
# Stage a runs steps (1)-(3) into LOGDIR/w5-a.txt. Between the stages the measured lines of
# slice-5.md (recall, time, oracle) are set from stage a's logs, since step (4) compares them
# with this run. Stage b runs (4)-(6), immutability and (9) into LOGDIR/w5-short.txt, then
# make check (7), the regress diff (8) and the immutability check again.
# Steps (1)-(6), the regress lines and reads check (4), the immutability check and the invariant
# lines (9) run first into LOGDIR/w5-short.txt; then make check (step 7) into LOGDIR/w5-check.log,
# the regress diff (step 8) into LOGDIR/w5-regress.txt, and the immutability check again.
SP=${1:?usage: witness-5.sh LOGDIR a|b}; ST=${2:?usage: witness-5.sh LOGDIR a|b}; mkdir -p "$SP"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
S=$X/slice-5.md
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
blk() { awk -v c="$1" '/^== /{on=($0=="== " c)} on' /tmp/php-regress.txt; }
steps_a() {
  echo "== (1) the dependencies $(date)"; uptime
  make php-deps 2>&1 | tee /tmp/php-deps.txt; echo "exit=$?"
  grep -cE '^cacti: 62 packages verified$' /tmp/php-deps.txt
  cut -f1 tools/oracle/php/deps/cacti.lock | grep -cxE 'jetbrains/phpstorm-stubs|nikic/php-parser|phpstan/.*'
  grep -c '^### Lock review$' $S
  echo "== (2) the regress $(date)"; uptime
  /usr/bin/time -p make regress-php 2>&1 | tee /tmp/php-regress.txt; echo "exit=$?"
  uptime > /tmp/php-load.txt; cat /tmp/php-load.txt
  cp /tmp/php-regress.txt /tmp/php-load.txt $SP/
  for c in freshrss cacti; do grep -c "^== $c$" /tmp/php-regress.txt; done
  grep -cE '^    (map      |\+overlay )TOTAL ' /tmp/php-regress.txt
  grep -cE ' (lines|blocks) covered: ' /tmp/php-regress.txt
  grep -cE '^  (oracle|scan) s: [0-9.]+$' /tmp/php-regress.txt
  echo "== (3) Cacti's oracle with dependencies $(date)"; uptime
  r=scan-results/php-map/regress/cacti; d=scan-results/php-map/oracle/cacti-deps; mkdir -p $d
  test -s $r/files && test -s $r/scan-dirs; echo "lists exit=$?"
  /usr/bin/time -l $PY tools/limit.py --seconds 1800 -- $PY -I tools/oracle/php/launch.py oracle --php "$PHP_BIN" \
    --phar "$PWD/.php-tool/phpstan.phar" --root "$PWD/corpus/cacti" --files "$PWD/$r/files" --scan-dirs "$PWD/$r/scan-dirs" \
    --surface "$PWD/coverage/php-api-surface.txt" --out "$PWD/$d/oracle.tsv" 2> $d/time.txt; echo "oracle exit=$?"
  grep -E '^ *[0-9.]+ real|maximum resident set size' $d/time.txt
  grep -cE '^- oracle: cacti [0-9.]+ s, [0-9]+ max RSS$' $S
}
steps_b() {
  cp $SP/php-regress.txt /tmp/php-regress.txt; cp $SP/php-load.txt /tmp/php-load.txt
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
  echo "== (5) the test run $(date)"; uptime
  R="P50 P51 P52 P53 P72 P74 P77 P84"
  make php-test 2>&1 | tee /tmp/php-test.txt > /dev/null; echo "exit=$?"
  date; uptime
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/php-test.txt
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-test.txt || echo "missing $r"; done
  cp /tmp/php-test.txt $SP/php-test.txt
  M="P54"
  make php-measure ROWS="$M" 2>&1 | tee /tmp/php-measure.txt > /dev/null; echo "exit=$?"
  for r in $M; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-measure.txt || echo "missing $r"; done
  cp /tmp/php-measure.txt $SP/php-measure.txt
  echo "== (6) no seed entry with an output effect"
  $PY -c 'import yaml; m = yaml.safe_load(open("maps/php.yaml")); print(sum(1 for e in m.get("entries") or [] if e["api"].split(".")[-1] in ("echo", "print")))'
  echo "== immutability"
  immutability
  echo "== (9)"
  N=5; I="deps-digest no-unnoticed-write"
  for i in $I; do grep -cE "^- invariant: $i — (existing check: tests/tools/[a-z_]+\.py: test_PHP_P[0-9]+[a-z]?_|KEEP: )" $X/slice-$N.md; done
  for i in $I; do grep -q "^- invariant: $i — KEEP: " $X/slice-$N.md || continue; test -f .smtc/analyzers/php-$i.yaml && test -d docs/plans/php-map/controls/unsafe/$i && grep -c "^verify-cert: $i PASS$" $X/slice-$N.md; done
}
if [ "$ST" = a ]; then steps_a > $SP/w5-a.txt 2>&1; echo "stage a done $(date)"; exit 0; fi
[ "$ST" = b ] || { echo "stage must be a or b"; exit 2; }
steps_b > $SP/w5-short.txt 2>&1; echo "short done $(date)"
echo "== (7) start $(date)"; uptime
/usr/bin/time -p make check > $SP/w5-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w5-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== (8) regress diff start $(date)"; uptime
bash $X/regress-snapshot.sh /tmp/php-regress-now.txt > $SP/w5-regress.txt 2>&1; echo "regress exit=$?"; date; uptime
cp /tmp/php-regress-now.txt $SP/php-regress-now.txt
diff $X/regress-before.txt /tmp/php-regress-now.txt; echo "regress diff=$?"
echo "== immutability after check"
immutability
