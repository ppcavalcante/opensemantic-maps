#!/usr/bin/env bash
# php-map slice 9 witness of record (04-slices.md, "The classification witness for slices 8-15"
# with N=9, the regress lines, the recall watch and the reads check, and the slice 9 print-only
# block). Staged as the slice 8 witness; its group-9 check, for slice 8 only, is dropped.
# Usage: bash docs/plans/php-map/evidence/witness-9.sh LOGDIR a   then   ... LOGDIR b
# Stage a runs step (2)'s regress: the timed make regress-php (/tmp/php-regress.txt) and uptime
# right after (/tmp/php-load.txt), both copied into LOGDIR, into LOGDIR/w9-a.txt.
# Between the stages slice-9.md's measured lines (`- recall:`, `- time:`, any `- watch:`, and
# the `- read:` lines for the source-sink functions no earlier slice read) are set from stage
# a's logs, since stage b compares them with this run.
# Stage b runs step (1)'s checks with N=9, step (3)'s regress lines, recall watch and reads
# check with S=$X/slice-9.md, the print-only block (each corpus's count, then 1), step (4)'s
# heading check and the immutability check into LOGDIR/w9-short.txt; then make check (step 2)
# into LOGDIR/w9-check.log and the immutability check again.
SP=${1:?usage: witness-9.sh LOGDIR a|b}; ST=${2:?usage: witness-9.sh LOGDIR a|b}; mkdir -p "$SP"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C
X=docs/plans/php-map/evidence; PY=.venv/bin/python
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
N=9; S=$X/slice-$N.md; G=$X/class-groups.tsv
immutability() {
  OTHER=(rules ':(glob)tests/*/generated/**' coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*')
  git diff --exit-code --name-only e4e31fb -- "${OTHER[@]}"; echo "diff=$?"
  s=$(git status --porcelain -- "${OTHER[@]}") && [ -z "$s" ]; echo "status=$?"
}
blk() { awk -v c="$1" '/^== /{on=($0=="== " c)} on' /tmp/php-regress.txt; }
mine() { awk -F'\t' -v n="$N" '$1==n {print $2}' $G | sort; }
ids() { local o; o=$($PY build/coverage.py maps/php.yaml --list "$1") || { echo "coverage failed: $1" >&2; return 1; }; printf '%s\n' "$o" | cut -f1 | { grep . || true; } | sort; }
steps_a() {
  echo "== (2) the regress $(date)"; uptime
  /usr/bin/time -p make regress-php 2>&1 | tee /tmp/php-regress.txt; echo "exit=$?"
  uptime > /tmp/php-load.txt; cat /tmp/php-load.txt
  cp /tmp/php-regress.txt /tmp/php-load.txt $SP/
  for c in freshrss cacti; do grep -c "^== $c$" /tmp/php-regress.txt; done
  grep -cE '^    (map      |\+overlay )TOTAL ' /tmp/php-regress.txt
  grep -cE '^  (oracle|scan) s: [0-9.]+$' /tmp/php-regress.txt
  grep -E '^  source-sink (map|\+overlay) [0-9]+$' /tmp/php-regress.txt
}
steps_b() {
  cp $SP/php-regress.txt /tmp/php-regress.txt; cp $SP/php-load.txt /tmp/php-load.txt
  for k in unreviewed mapped excluded; do ids "$k" > /tmp/php-ids-$k.txt; echo "$k exit=$?"; done   # exit=0 three times
  want=$(mine | wc -l); echo "$want"                                      # a number > 0 (51)
  echo "== (1) the slice's ids decided"
  comm -12 /tmp/php-ids-unreviewed.txt <(mine) | wc -l                    # prints 0
  comm -12 <(sort /tmp/php-ids-mapped.txt /tmp/php-ids-excluded.txt) <(mine) | wc -l   # equals $want
  $PY - <<'PYEOF' | sort > /tmp/php-seed.txt; echo "exit=$?"              # exit=0
import json, sys, yaml
m = yaml.safe_load(open("maps/php.yaml"))
mark = "seed, provisional (C104)"
ids = [e["api"] for e in m.get("entries") or [] if mark in json.dumps(e)]
for x in m.get("exclusions") or []:
    if mark in json.dumps(x):
        if "*" in x["match"]: sys.exit("seed exclusion is a glob: " + x["match"])
        ids.append(x["match"])
print("\n".join(ids))
PYEOF
  comm -12 /tmp/php-seed.txt <(mine) | grep -c .                          # prints 0
  echo "== (3) the regress lines, the recall watch and the reads check $(date)"
  grep -cE '^- recall: (freshrss|cacti) (map|\+overlay) [0-9]+/[0-9]+ [0-9.]+%$' "$S"   # prints 4
  grep -cE '^- time: oracle freshrss [0-9.]+ s, oracle cacti [0-9.]+ s, scan freshrss [0-9.]+ s, scan cacti [0-9.]+ s, regress [0-9.]+ s, load [0-9.]+/[0-9.]+/[0-9.]+$' "$S"   # prints 1
  real=$(awk '/^real /{print $2}' /tmp/php-regress.txt); ld=$(sed -nE 's/.*load averages?: ([0-9.]+),? ([0-9.]+),? ([0-9.]+).*/\1\/\2\/\3/p' /tmp/php-load.txt); echo "$real $ld"
  [ -n "$real" ] && [ -n "$ld" ] && grep -cF "regress $real s, load $ld" "$S"   # prints 1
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
  for c in freshrss cacti; do blk $c | awk -v c="$c" '/^    (map      |\+overlay )TOTAL /{k=($1=="map")?"map":"+overlay"; sub(/.*oracle sites /,""); split($0,a,/, found | -> recall |%/); print "- recall: " c " " k " " a[2] "/" a[1] " " a[3] "%"}'; done > /tmp/php-recall.txt
  grep -cxFf /tmp/php-recall.txt "$S"                                     # prints 4 (C108)
  for c in freshrss cacti; do for k in oracle scan; do v=$(blk $c | awk -v k="$k" '$1==k && $2=="s:" {print $3}'); grep -qE "(: |, )$k $c $v s" "$S" || echo "mismatch $k $c"; done; done   # prints nothing (C118)
  : > /tmp/php-ss.tsv
  for c in freshrss cacti; do f=scan-results/php-map/regress/$c/source-sink-overlay.jsonl
    test -f "$f" || { echo "missing $f"; continue; }
    n=$(blk $c | sed -nE 's/^  source-sink \+overlay ([0-9]+)$/\1/p'); [ "$(wc -l < "$f" | tr -d ' ')" = "$n" ] || echo "count $c"
    jq -r --arg c "$c" '[$c, "\(.file):\(.function_line)", .function] | join("\t")' "$f" >> /tmp/php-ss.tsv
  done                                                                     # prints nothing (C116)
  sort -u -o /tmp/php-ss.tsv /tmp/php-ss.tsv
  $PY - $X <<'PYEOF' | sort -u > /tmp/php-read.tsv
import glob, re, sys
for f in sorted(glob.glob(sys.argv[1] + "/slice-*.md")):
    for l in open(f, encoding="utf-8"):
        m = re.match(r"- read: (freshrss|cacti) (\S+:[0-9]+) (.*?) — ", l)
        if m: print("\t".join(m.groups()))
PYEOF
  comm -23 /tmp/php-ss.tsv /tmp/php-read.tsv | wc -l                       # prints 0 (none missing)
  echo "== the recall watch"
  low=$(sed -nE 's/^- recall: [a-z]+ \+overlay ([0-9]+)\/([0-9]+) .*/\1 \2/p' "$S" | awk '$2 > 0 && $1/$2 < 0.9' | wc -l); echo "$low"
  [ "$low" -eq 0 ] || [ "$(grep -cE '^- watch: [a-z]+ open — recall ' "$S")" -ge "$low" ]; echo "recall-watch=$?"   # recall-watch=0
  echo "== the print-only count (C121; 04-slices.md, slice 9)"
  for c in freshrss cacti; do n=$($PY - "$c" "$G" <<'PYEOF'
import json, sys
c, g = sys.argv[1:3]
ids = (l.rstrip("\n").split("\t") for l in open(g))
out = {i for grp, i in ids if grp == "9" and i.split(".")[-1] in ("echo", "print")}   # echo (with <?=) and print only, as census-3 and C121
n = 0
for l in open(f"scan-results/php-map/regress/{c}/source-sink-overlay.jsonl"):
    sinks = {p["api"] for p in json.loads(l)["points"] if p["role"] == "sink"}
    n += bool(sinks) and sinks <= out
print(n)
PYEOF
  ); echo "$c $n"; grep -cxe "- print-only: $c $n functions" $X/slice-9.md; done   # prints the count, then 1, per corpus
  echo "== (4) the judgement calls for the user"
  grep -c '^### Judgement calls$' "$S"                                    # prints 1
  echo "== immutability"
  immutability
}
if [ "$ST" = a ]; then steps_a > $SP/w9-a.txt 2>&1; echo "stage a done $(date)"; exit 0; fi
[ "$ST" = b ] || { echo "stage must be a or b"; exit 2; }
steps_b > $SP/w9-short.txt 2>&1; echo "short done $(date)"
echo "== (2) make check start $(date)"; uptime
/usr/bin/time -p make check > $SP/w9-check.log 2>&1; echo "check exit=$?"; date; uptime
tail -n 30 $SP/w9-check.log | grep -E '^(Ran |OK|FAILED|--- passed|real )'
echo "== immutability after check"
immutability
