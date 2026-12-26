#!/bin/bash
cd /tmp/java-oracle-probe/corpora/jmeter
start=$(date +%s)
JAVA_HOME=/opt/homebrew/opt/openjdk@17 GRADLE_USER_HOME=/tmp/java-oracle-probe/gradle-home \
  timeout 600 /usr/bin/time -l ./gradlew --no-daemon --no-configuration-cache -q --init-script /tmp/java-oracle-probe/probe-deps.init.gradle probeCopyDeps \
  > /tmp/java-oracle-probe/out/jmeter.deps.log 2>&1
rc=$?
echo "jmeter deps rc=$rc wall=$(( $(date +%s) - start ))s jars=$(find /tmp/java-oracle-probe/jars/jmeter -name '*.jar' 2>/dev/null | wc -l) du=$(du -sh /tmp/java-oracle-probe/jars/jmeter 2>/dev/null | cut -f1) gradle-home=$(du -sh /tmp/java-oracle-probe/gradle-home | cut -f1)" >> /tmp/java-oracle-probe/out/deps.log
