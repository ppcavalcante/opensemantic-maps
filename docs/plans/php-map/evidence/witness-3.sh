#!/usr/bin/env bash
# php-map slice 3 witness of record (04-slices.md Witness commands, slice 3).
# Usage: bash docs/plans/php-map/evidence/witness-3.sh LOGDIR   (writes its logs under LOGDIR)
# Steps (1), (2), (4) and the immutability check run first into LOGDIR/w3-short.txt;
# then make check (step 3) into LOGDIR/w3-check.log, the regress diff into LOGDIR/w3-regress.txt,
# and the immutability check again.
SP=${1:?usage: witness-3.sh LOGDIR}; mkdir -p "$SP"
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
  tools/fetch-corpus.sh freshrss cacti; echo "exit=$?"
  for c in freshrss cacti; do d=scan-results/php-map/oracle/$c; mkdir -p $d
    $PY tools/corpus.py files $c --refused $d/refused.tsv > $d/files; echo "files exit=$?"
    : > $d/scan-dirs; for l in $(sed -n "s/^PHP_SCAN_DIRS_$c := //p" Makefile); do echo "$PWD/corpus/$c/$l" >> $d/scan-dirs; done
    sd=(); [ -s $d/scan-dirs ] && sd=(--scan-dirs "$PWD/$d/scan-dirs")
    echo "-- oracle $c $(date)"; uptime
    /usr/bin/time -l $PY tools/limit.py --seconds 1800 -- $PY -I tools/oracle/php/launch.py oracle --php "$PHP_BIN" \
      --phar "$PWD/.php-tool/phpstan.phar" --root "$PWD/corpus/$c" --files "$PWD/$d/files" "${sd[@]}" \
      --surface "$PWD/coverage/php-api-surface.txt" --out "$PWD/$d/oracle.tsv" 2> $d/time.txt; echo "oracle exit=$?"
    uptime
    head -1 $d/oracle.tsv | grep -cE '^#phpstan	4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b	f690ff36686b88114a0192df2b08c74768b5eafb	0$'
    grep -E '^ *[0-9.]+ real|maximum resident set size' $d/time.txt
    wc -l < $d/files; wc -l < $d/oracle.tsv
    cp $d/time.txt $SP/time-$c.txt
  done
  grep -c '^#count	error-file' scan-results/php-map/oracle/freshrss/oracle.tsv
  wc -l < scan-results/php-map/oracle/freshrss/scan-dirs
  grep -cE '^- oracle: (freshrss|cacti-nodeps) [0-9.]+ s, [0-9]+ max RSS$' $X/slice-3.md
  grep -cE '^- disable_functions: (unchanged|removed [a-z_]+ — .+)$' $X/slice-3.md
  echo "== (2) start $(date)"; uptime
  R="P34 P35 P36 P37 P38 P39 P40 P41 P42 P43 P44 P45 P46 P48 P67 P68 P80 P82 P83 P85 P86 P87"
  make php-test 2>&1 | tee /tmp/php-test.txt > /dev/null; echo "exit=$?"
  date; uptime
  grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/php-test.txt
  grep -E '^test_PHP_P[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/php-test.txt | grep -cvE "^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$"
  for r in $R; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-test.txt || echo "missing $r"; done
  cp /tmp/php-test.txt $SP/php-test.txt
  M="P46b P69"
  make php-measure ROWS="$M" 2>&1 | tee /tmp/php-measure.txt > /dev/null; echo "measure exit=$?"
  for r in $M; do grep -qE "^test_PHP_${r}_.* \.\.\. ok$" /tmp/php-measure.txt || echo "missing $r"; done
  cp /tmp/php-measure.txt $SP/php-measure.txt
  date; uptime
  echo "== immutability"
  immutability
  echo "== (4)"
  N=3; I="no-corpus-code-runs file-set file-from-analysis stub-by-prefix one-site-rule"
  for i in $I; do grep -cE "^- invariant: $i — (existing check: tests/tools/[a-z_]+\.py: test_PHP_P[0-9]+[a-z]?_|KEEP: )" $X/slice-$N.md; done
  for i in $I; do grep -q "^- invariant: $i — KEEP: " $X/slice-$N.md || continue; test -f .smtc/analyzers/php-$i.yaml && test -d docs/plans/php-map/controls/unsafe/$i && grep -c "^verify-cert: $i PASS$" $X/slice-$N.md; done
}
steps > $SP/w3-short.txt 2>&1; echo "short done $(date)"
echo "== (3) start $(date)"; uptime
/usr/bin/time -p make check > $SP/w3-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w3-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== regress diff start $(date)"; uptime
bash $X/regress-snapshot.sh /tmp/php-regress-now.txt > $SP/w3-regress.txt 2>&1; echo "regress exit=$?"; date; uptime
cp /tmp/php-regress-now.txt $SP/php-regress-now.txt
diff $X/regress-before.txt /tmp/php-regress-now.txt; echo "regress diff=$?"
echo "== immutability after check"
immutability
