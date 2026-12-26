#!/usr/bin/env bash
# php-map slice 14: how the two corpora use group 14's names: the oracle's site lines per group-14
# name (the oracle lists every surface name's typed uses, mapped or not, so the counts do not depend
# on the map). Usage, from the repository root after a `make regress-php`:
#   bash docs/plans/php-map/evidence/files-14/counts14.sh > docs/plans/php-map/evidence/files-14/counts14.out
set -o pipefail; export LC_ALL=C
G=docs/plans/php-map/evidence/class-groups.tsv
for c in freshrss cacti; do
  o=scan-results/php-map/regress/$c/oracle.tsv
  test -s "$o" || { echo "missing $o"; exit 1; }
  echo "== $c: oracle site lines per group-14 name"
  awk -F'\t' 'NR==FNR { if ($1 == 14) g[$2] = 1; next } ($1 in g) { print $1 "\t" $3 "\t" $4 }' "$G" "$o" \
    | sort -u | cut -f1 | uniq -c | sort -k1,1nr -k2 | awk -v c="$c" '{print "  " c " " $2 " " $1}'
done
