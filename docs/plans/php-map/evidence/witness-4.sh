#!/usr/bin/env bash
# php-map slice 4 witness of record (04-slices.md Witness commands, slice 4).
# Usage: bash docs/plans/php-map/evidence/witness-4.sh LOGDIR   (writes its logs under LOGDIR)
# Steps (1), (4) and the immutability check run first into LOGDIR/w4-short.txt;
# then make check (step 2) into LOGDIR/w4-check.log, the regress diff (step 3) into
# LOGDIR/w4-regress.txt, and the immutability check again.
SP=${1:?usage: witness-4.sh LOGDIR}; mkdir -p "$SP"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
steps() {
  echo "== (1) start $(date)"; uptime
  R="P49 P55 P56 P57 P58 P59 P60 P61 P62 P63 P64 P65 P66 P70 P71"
  make php-test 2>&1 | tee /tmp/php-test.txt > /dev/null; echo "exit=$?"
  date; uptime
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/php-test.txt
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-test.txt || echo "missing $r"; done
  cp /tmp/php-test.txt $SP/php-test.txt
  echo "== immutability"
  immutability
  echo "== (4)"
  N=4; I="php-only-output no-namespace-pattern"
  for i in $I; do grep -cE "^- invariant: $i — (existing check: tests/tools/[a-z_]+\.py: test_PHP_P[0-9]+[a-z]?_|KEEP: )" $X/slice-$N.md; done
  for i in $I; do grep -q "^- invariant: $i — KEEP: " $X/slice-$N.md || continue; test -f .smtc/analyzers/php-$i.yaml && test -d docs/plans/php-map/controls/unsafe/$i && grep -c "^verify-cert: $i PASS$" $X/slice-$N.md; done
}
steps > $SP/w4-short.txt 2>&1; echo "short done $(date)"
echo "== (2) start $(date)"; uptime
/usr/bin/time -p make check > $SP/w4-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w4-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== (3) regress diff start $(date)"; uptime
bash $X/regress-snapshot.sh /tmp/php-regress-now.txt > $SP/w4-regress.txt 2>&1; echo "regress exit=$?"; date; uptime
cp /tmp/php-regress-now.txt $SP/php-regress-now.txt
diff $X/regress-before.txt /tmp/php-regress-now.txt; echo "regress diff=$?"
echo "== immutability after check"
immutability
