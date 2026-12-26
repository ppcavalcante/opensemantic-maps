#!/usr/bin/env bash
# php-map slice 16 witness of record (04-slices.md, "Witness commands", Slice 16: steps (1)-(4)).
# Usage: bash docs/plans/php-map/evidence/witness-16.sh LOGDIR a   then   ... LOGDIR b
# Stage a runs step (1), the cross-check, and step (2), every leftover disposed by hand, into
# LOGDIR/w16-a.txt (the cross-check's own output in LOGDIR/php-cx.txt), then step (3), the test run
# with R="P76", into LOGDIR/w16-test.txt (make php-test's log in LOGDIR/php-test.txt).
# Stage b runs step (4): make check into LOGDIR/w16-check.log, and the immutability check before
# and after it into LOGDIR/w16-b.txt.
# The witness's /tmp files are written under LOGDIR instead; the commands are otherwise 04's.
SP=${1:?usage: witness-16.sh LOGDIR a|b}; ST=${2:?usage: witness-16.sh LOGDIR a|b}; mkdir -p "$SP"
SP=$(cd "$SP" && pwd)
cd "$(dirname "$0")/../../../.." || exit 2
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)   # 04's common setup line (04-slices.md:85); no step of slice 16 uses it
R="P76"
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"   # diff=0
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"   # status=0
}
steps_a() {
  echo "== (1) the cross-check (C30) $(date)"; uptime
  $PY -I $X/crosscheck-php.py --rules ../opengrep/tests/semgrep-rules --sha f0a382de1184139c5a356eb64ccd9bdfcc8ce526 \
    --surface coverage/php-api-surface.txt --map maps/php.yaml 2>&1 | tee $SP/php-cx.txt; echo "exit=$?"   # exit=0
  grep -cx 'in-scope names the map cannot classify: 0' $SP/php-cx.txt    # prints 1
  echo "== (2) every leftover disposed by hand"
  awk -F'\t' '$1 ~ /^(unread|ambiguous|absent)$/ {print $2}' $SP/php-cx.txt | sort -u > $SP/php-left.txt
  c=$(sed -nE 's/^counts bound [0-9]+ unread ([0-9]+) ambiguous ([0-9]+) absent ([0-9]+)$/\1 \2 \3/p' $SP/php-cx.txt); echo "$c"   # three numbers
  [ -n "$c" ] && [ "$(awk -F'\t' '$1 ~ /^(unread|ambiguous|absent)$/' $SP/php-cx.txt | wc -l)" -eq "$(echo $c | awk '{print $1+$2+$3}')" ]; echo "counts=$?"   # counts=0
  sed -nE 's/^- `([^`]+)` — .+$/\1/p' $X/crosscheck-names.md | sort -u > $SP/php-disp.txt
  comm -23 $SP/php-left.txt $SP/php-disp.txt | wc -l                     # prints 0
}
steps_test() {
  echo "== (3) the test run with R=\"$R\" $(date)"; uptime
  make php-test 2>&1 | tee $SP/php-test.txt; echo "exit=$?"              # exit=0
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' $SP/php-test.txt               # prints 2 (PHP_TEST_MODULES, then PHP_SHARED_TESTS)
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' $SP/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"   # prints 0 (C113)
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" $SP/php-test.txt || echo "missing $r"; done   # prints nothing
  date; uptime
}
if [ "$ST" = a ]; then
  steps_a > $SP/w16-a.txt 2>&1; echo "cross-check done $(date)"
  steps_test > $SP/w16-test.txt 2>&1; echo "stage a done $(date)"; exit 0
fi
[ "$ST" = b ] || { echo "stage must be a or b"; exit 2; }
{
  echo "== (4) immutability before check"; immutability
  echo "== (4) make check start $(date)"; uptime
  /usr/bin/time -p make check > $SP/w16-check.log 2>&1; echo "check exit=$?"; date; uptime   # check exit=0
  tail -n 30 $SP/w16-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
  echo "== (4) immutability after check"; immutability
} > $SP/w16-b.txt 2>&1
echo "stage b done $(date)"
