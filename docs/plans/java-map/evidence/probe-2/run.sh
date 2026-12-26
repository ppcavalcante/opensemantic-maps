#!/bin/bash
# run.sh <name> <mode a|b> [classpath]
n=$1; m=$2; cp=$3
cd /tmp/java-oracle-probe
start=$(date +%s)
args=(--root corpora/$n --files out/$n.files --stats out/$n.$m.stats.json --differs out/$n.$m.differs.tsv)
[ -n "$cp" ] && args+=(--cp "$cp")
timeout 900 /usr/bin/time -l /opt/homebrew/opt/openjdk/bin/java -Xmx4g -cp classes JdkOracle "${args[@]}" > out/$n.$m.tsv 2> out/$n.$m.time
rc=$?
echo "$n $m rc=$rc wall=$(( $(date +%s) - start ))s" >> out/runs.log
