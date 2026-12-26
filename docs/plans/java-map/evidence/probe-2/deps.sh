#!/bin/bash
# deps.sh <name> [extra mvn goals/args...] : copy compile-scope deps into jars/<name>
n=$1; shift
cd /tmp/java-oracle-probe/corpora/$n
start=$(date +%s)
timeout 600 /usr/bin/time -l mvn -B -q -Dmaven.repo.local=/tmp/java-oracle-probe/m2 "$@" \
  dependency:copy-dependencies -DincludeScope=compile -DoutputDirectory=/tmp/java-oracle-probe/jars/$n \
  > /tmp/java-oracle-probe/out/$n.deps.log 2>&1
rc=$?
echo "$n deps rc=$rc wall=$(( $(date +%s) - start ))s jars=$(ls /tmp/java-oracle-probe/jars/$n 2>/dev/null | wc -l) du=$(du -sh /tmp/java-oracle-probe/jars/$n 2>/dev/null | cut -f1)" >> /tmp/java-oracle-probe/out/deps.log
