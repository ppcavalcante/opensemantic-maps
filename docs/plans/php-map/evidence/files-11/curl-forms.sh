#!/usr/bin/env bash
# php-map slice 11: judgement call 2's measurement. Runs curl-forms.yaml over curl-forms.php and
# over every curl_setopt/curl_setopt_array file of FreshRSS and Cacti, and prints each point's
# rule and file:line. Usage, from the repository root (the pinned engine, ENGINE-NOTES flags):
#   bash docs/plans/php-map/evidence/files-11/curl-forms.sh > docs/plans/php-map/evidence/files-11/curl-forms.out
set -o pipefail; export LC_ALL=C
D=docs/plans/php-map/evidence/files-11
. tools/_common.sh; OG="$(resolve_engine)" || exit 1
run() {
  "$OG" scan --quiet --json --timeout 0 --config "$D/curl-forms.yaml" "$@" \
    | jq -r '.results[] | "\(.check_id | sub(".*\\."; ""))\t\(.path):\(.start.line)"' | sort -t: -k1,1 -k2,2n
}
echo "== fixture"
run "$D/curl-forms.php"
for c in freshrss cacti; do
  echo "== $c"
  files=$(awk -F'\t' '$1 ~ /^curl\.curl_setopt(_array)?$/ {print "corpus/'$c'/" $3}' scan-results/php-map/regress/$c/oracle.tsv | sort -u)
  run $files | sed "s|corpus/$c/||"
done
