#!/usr/bin/env bash
# php-map slice 11: Cacti's SNMP oracle sites per enclosing function (judgement call 14). Joins each
# `snmp.*` site of the oracle with the enclosing function poi.jsonl gives any point on that line, else
# the nearest function start above it read from the file. Run from the repository root after
# `make regress-php`: bash docs/plans/php-map/evidence/files-11/snmp-functions.sh > docs/plans/php-map/evidence/files-11/snmp-functions.out
set -o pipefail; export LC_ALL=C
o=scan-results/php-map/regress/cacti/oracle.tsv
awk -F'\t' '$1 ~ /^snmp\./ {print $3 "\t" $4 "\t" $1}' "$o" | sort -u | while IFS=$'\t' read -r f l id; do
  fn=$(head -n "$l" "corpus/cacti/$f" | grep -nE '^[[:space:]]*((public|private|protected|static|final)[[:space:]]+)*function[[:space:]]+[A-Za-z_]' | tail -1 \
       | sed -E 's/^([0-9]+):.*function[[:space:]]+([A-Za-z_0-9]+).*/\2:\1/')
  printf '%s\t%s\t%s\n' "$f" "${fn:-<file>}" "$id"
done | sort | awk -F'\t' '{k=$1 " " $2; n[k]++; ids[k]=ids[k] " " $3} END {for (k in n) print n[k] "\t" k "\t" ids[k]}' | sort -t$'\t' -k2
