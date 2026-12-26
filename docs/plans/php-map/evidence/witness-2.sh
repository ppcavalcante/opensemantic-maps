#!/usr/bin/env bash
# php-map slice 2 witness of record (04-slices.md Witness commands, slice 2).
# Usage: bash docs/plans/php-map/evidence/witness-2.sh LOGDIR   (writes its logs under LOGDIR)
# Steps (1), (2), (4) and the immutability check run first into LOGDIR/w2-short.txt;
# then make check (step 3) into LOGDIR/w2-check.log, and the immutability check again.
SP=${1:?usage: witness-2.sh LOGDIR}; mkdir -p "$SP"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
steps() {
  echo "== (1) start $(date)"; uptime
  R="P5 P6 P7 P8 P9 P21 P22 P23 P24 P25 P26 P27 P28 P29 P30 P31 P33 P33b P78 P79"
  make php-test 2>&1 | tee /tmp/php-test.txt > /dev/null; echo "exit=$?"
  date; uptime
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/php-test.txt
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-test.txt || echo "missing $r"; done
  grep -E '^test_PHP_C124_.* \.\.\. ' /tmp/php-test.txt
  grep -E '^p79: ' /tmp/php-test.txt
  echo "== (2)"
  grep -cE '^- p79: [a-z0-9-]+ [0-9.]+ s$' $X/slice-2.md
  sed -nE 's/^- p79: [a-z0-9-]+ ([0-9.]+) s$/\1/p' $X/slice-2.md | awk '$1 >= 120' | wc -l
  echo "== immutability"
  immutability
  echo "== (4)"
  N=2; I="file-text-hides-no-point guards-bounded surface-text-escaped"
  for i in $I; do grep -cE "^- invariant: $i — (existing check: tests/tools/[a-z_]+\.py: test_PHP_P[0-9]+[a-z]?_|KEEP: )" $X/slice-$N.md; done
  for i in $I; do grep -q "^- invariant: $i — KEEP: " $X/slice-$N.md || continue; test -f .smtc/analyzers/php-$i.yaml && test -d docs/plans/php-map/controls/unsafe/$i && grep -c "^verify-cert: $i PASS$" $X/slice-$N.md; done
}
steps > $SP/w2-short.txt 2>&1; echo "short done $(date)"
echo "== (3) start $(date)"; uptime
/usr/bin/time -p make check > $SP/w2-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w2-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== immutability after check"
immutability
