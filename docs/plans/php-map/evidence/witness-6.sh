#!/usr/bin/env bash
# php-map slice 6 witness of record (04-slices.md Witness commands, slice 6).
# Usage: bash docs/plans/php-map/evidence/witness-6.sh LOGDIR a   then   ... LOGDIR b
# Stage a runs step (1)'s synthetic scan with build/lang/php.py's FORMS value into
# LOGDIR/w6-a.txt (and /tmp/php-synth.txt, kept as LOGDIR/php-synth.txt) as three calls: one
# generates the rules and stops (--generate-only), then FreshRSS and Cacti are each scanned on
# those rules (--reuse-rules, held to the manifest the first call wrote). Each scan starts only
# under C136's load gate (the 5-minute load average at or below 12, polled every 300 s, given up
# after 12 h; LOGDIR/w6-gate.txt), and `date` and `uptime` are logged every 60 s while it runs
# (LOGDIR/w6-load.txt). Between the stages
# slice-6.md's current lines (`- synthetic…`) are set from stage a's output, since step (1)
# compares them with this run. Stage b runs step (1)'s checks and step (2) on stage a's output,
# the immutability check, then make check (step 4) into LOGDIR/w6-check.log and the
# immutability check again.
SP=${1:?usage: witness-6.sh LOGDIR a|b}; ST=${2:?usage: witness-6.sh LOGDIR a|b}; mkdir -p "$SP"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
forms() {
  $PY - <<'PYEOF'
import sys; sys.path.insert(0, "build")
from lang import php
f = php.FORMS
print("%s/%s/guards-%s" % (f["function"], f["method"], "on" if f["guards"] else "off"))
PYEOF
}
load5() { uptime | sed -E 's/.*load averages?: *[0-9.]+,? +([0-9.]+),? +[0-9.]+.*/\1/'; }
gate() {   # C136: return 0 once the 5-minute load average is at or below 12; 1 after 12 h
  local deadline=$(( $(date +%s) + 12 * 3600 )) l
  while :; do
    l=$(load5); echo "$(date) $1 load5=$l | $(uptime)" >> $SP/w6-gate.txt
    if awk -v l="$l" 'BEGIN { exit !(l ~ /^[0-9]+(\.[0-9]+)?$/ && l + 0 <= 12) }'; then echo "$(date) $1 gate: open" >> $SP/w6-gate.txt; return 0; fi
    if [ "$(date +%s)" -ge "$deadline" ]; then echo "$(date) $1 gate: gave up after 12 h" >> $SP/w6-gate.txt; return 1; fi
    sleep 300
  done
}
synth() {  # synth CORPUS: the gated, load-logged scan of one corpus on the generated rules, appended to /tmp/php-synth.txt
  local c=$1 s rc
  gate $c || { echo "$c: the load gate gave up after 12 h"; return 3; }
  echo "$(date) | $(uptime) | $c start" >> $SP/w6-load.txt
  ( while :; do sleep 60; echo "$(date) | $(uptime)" >> $SP/w6-load.txt; done ) & s=$!
  $PY $X/synthetic-map.py --surface coverage/php-api-surface.txt --forms "$v" --out $d --corpus $c --reuse-rules 2>&1 | tee -a /tmp/php-synth.txt; rc=$?
  kill $s; echo "$(date) | $(uptime) | $c end" >> $SP/w6-load.txt
  echo "exit=$rc"; return $rc
}
steps_a() {
  echo "== (1) the synthetic scan with the FORMS value taken $(date)"; uptime
  v=$(forms); echo "$v"
  d=scan-results/php-map/synthetic; mkdir -p $d; : > /tmp/php-synth.txt; : > $SP/w6-gate.txt; : > $SP/w6-load.txt
  $PY $X/synthetic-map.py --surface coverage/php-api-surface.txt --forms "$v" --out $d --generate-only 2>&1 | tee -a /tmp/php-synth.txt; rc=$?
  echo "exit=$rc"; [ $rc -eq 0 ] || return $rc
  synth freshrss && synth cacti
  date; uptime
  cp /tmp/php-synth.txt $SP/php-synth.txt
}
steps_b() {
  cp $SP/php-synth.txt /tmp/php-synth.txt
  echo "== (1) the synthetic scan's lines $(date)"
  v=$(forms); echo "$v"
  # the surface kinds less interface and enum, which have no generator form (C127, C135); the
  # synthetic map names them on its `synthetic no-form:` line. Each of stage a's three calls
  # prints the kinds line. Prints nothing
  diff <(sed -n 's/^synthetic kinds: //p' /tmp/php-synth.txt | tr ' ' '\n' | sort -u) <(grep -v '^#' coverage/php-api-surface.txt | cut -f2 | grep -vxE 'interface|enum' | sort -u)
  grep -cE "^synthetic: (freshrss|cacti) [0-9.]+ s, [0-9]+ rules, forms $v\$" /tmp/php-synth.txt
  grep -cE '^synthetic recall: (freshrss|cacti) map [0-9]+/[0-9]+ [0-9.]+%$' /tmp/php-synth.txt
  grep -cxFf <(grep -E '^synthetic(:| recall:) ' /tmp/php-synth.txt | sed 's/^/- /') $X/slice-6.md
  # each of stage a's three calls exited 0 (generate, FreshRSS, Cacti), and both scans loaded
  # every rule (C139). Prints 3, then 2
  grep -c '^exit=0$' $SP/w6-a.txt
  grep -c 'rule parse errors 0$' /tmp/php-synth.txt
  # the only row the synthetic map refuses is Core.die (C139); one line per call. Prints 3
  grep -cx 'synthetic refused: Core.die' /tmp/php-synth.txt; grep -c '^synthetic refused: ' /tmp/php-synth.txt
  echo "== (2) Cacti's scan at most half its own limit (C137)"
  mk=$(make -pn regress-php)
  lim=$(sed -nE 's/^SCAN_SECONDS_cacti :?= ([0-9.]+)$/\1/p' <<< "$mk"); [ -n "$lim" ] || lim=$(sed -nE 's/^SCAN_SECONDS :?= ([0-9.]+)$/\1/p' <<< "$mk")
  echo "limit $lim"
  grep -c "^synthetic detail: cacti limit $lim s, " /tmp/php-synth.txt
  awk -v s="$(sed -nE 's/^synthetic: cacti ([0-9.]+) s, .*/\1/p' /tmp/php-synth.txt)" -v l="$lim" 'BEGIN { print (s != "" && l > 0 && s <= l / 2) ? "within" : "over" }'
  echo "== (3) P32 is steps (1)-(2) (C113)"
  echo "== immutability"
  immutability
}
if [ "$ST" = a ]; then steps_a > $SP/w6-a.txt 2>&1; echo "stage a done $(date)"; exit 0; fi
[ "$ST" = b ] || { echo "stage must be a or b"; exit 2; }
steps_b > $SP/w6-short.txt 2>&1; echo "short done $(date)"
echo "== (4) make check start $(date)"; uptime
/usr/bin/time -p make check > $SP/w6-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w6-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== immutability after check"
immutability
