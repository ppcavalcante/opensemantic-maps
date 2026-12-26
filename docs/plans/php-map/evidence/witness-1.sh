#!/usr/bin/env bash
# php-map slice 1 witness of record (04-slices.md Witness commands, slice 1).
# Usage: bash docs/plans/php-map/evidence/witness-1.sh LOGDIR   (run from anywhere; writes its logs under LOGDIR)
# Steps (0)-(3) and the immutability check are the steps() function, run first into LOGDIR/w1-short.txt;
# then make check, the regress snapshot and diff, the immutability check again, and step (6).
# The run of record (witness-1.log) ran the same lines, with steps() kept in a scratch file, and step (6) after slice-1.md was written.
SP=${1:?usage: witness-1.sh LOGDIR}; mkdir -p "$SP"
steps() {
  unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C; X=docs/plans/php-map/evidence; PY=.venv/bin/python; PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
  cd "$TOP"
  echo "== (0)"
  if [ ! -e $X/regress-before.txt ]; then echo "baseline missing"; fi
  grep -c 'exit=0' $X/regress-before.txt
  grep -cE '^sha256 [0-9a-f]+ (node-records:(pm2|verdaccio)|express-records:verdaccio)$' $X/regress-before.txt
  grep -cE '^sha256 [0-9a-f]+ source-sink-(map|overlay):(pm2|verdaccio)$' $X/regress-before.txt
  grep -cE '^    (map      |\+overlay )TOTAL oracle sites ' <(awk '/^  javascript-ext-express$/{on=1;next} /^  [^ ]|^== /{on=0} on' $X/regress-before.txt)
  echo "== (1)"
  make php-tool; echo "exit=$?"
  shasum -a 256 .php-tool/phpstan.phar | cut -d' ' -f1
  echo "== (2)"
  make surface-php; echo "exit=$?"
  S=coverage/php-api-surface.txt
  grep -c '^# phpstan-stubs: 4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b f690ff36686b88114a0192df2b08c74768b5eafb$' $S
  T=$(printf '\t')
  for r in "standard.exec${T}function" "PDO.PDO${T}class" "PDO.PDO.query${T}method" "superglobals.\$_GET${T}variable" "language.include${T}construct" "stream.php://input${T}stream" "stream.tcp://${T}stream"; do grep -cF "$r$T" $S; done
  grep -v '^#' $S | cut -f1 | sort | uniq -d | wc -l
  grep -v '^#' tools/oracle/php/modules.tsv | cut -f1 | sort -u | wc -l
  cp $S /tmp/php-surface-1.txt; make surface-php > /dev/null; cmp /tmp/php-surface-1.txt $S; echo "exit=$?"
  echo "== (3)"
  R="P1 P2 P3 P4 P4b P5a P10 P11 P12 P13 P14 P15 P16 P17 P18 P19 P20 P73 P81"
  make php-test 2>&1 | tee /tmp/php-test.txt > /dev/null; echo "exit=$?"
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/php-test.txt
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-test.txt || echo "missing $r"; done
  echo "== immutability"
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
TOP="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"; cd "$TOP"
unset NODE_OPTIONS; export LC_ALL=C; X=docs/plans/php-map/evidence
steps > $SP/w1-short.txt 2>&1; echo "short done"
echo "start $(date)"; /usr/bin/time -p make check > $SP/w1-check.log 2>&1; echo "check exit=$?"; date; uptime
bash $X/regress-snapshot.sh /tmp/php-regress-now.txt > $SP/w1-regress.log 2>&1; echo "snapshot exit=$?"; date; uptime
diff $X/regress-before.txt /tmp/php-regress-now.txt > $SP/w1-diff.txt; echo "regress diff exit=$?"
OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
echo "== (6)"
grep -cE '^- invariant: rule-id-alphabet — (existing check: tests/tools/[a-z_]+\.py: test_PHP_P[0-9]+[a-z]?_|KEEP: )' $X/slice-1.md
