#!/usr/bin/env bash
# php-map slice 9: text counts behind judgement calls 2, 3, 11 and 12 (a proxy: the oracle's site
# lines, each read as one line of corpus text; a call split over lines is read by its first).
# Usage, from the repository root after a `make regress-php`:
#   bash docs/plans/php-map/evidence/output-9/counts.sh > docs/plans/php-map/evidence/output-9/counts.out
set -o pipefail; export LC_ALL=C
for c in freshrss cacti; do
  o=scan-results/php-map/regress/$c/oracle.tsv
  test -s "$o" || { echo "missing $o"; exit 1; }
  lines() { awk -F'\t' -v id="$1" '$1==id {print $3 "\t" $4}' "$o" | sort -u; }
  text() { while IFS=$'\t' read -r f l; do printf '%s\t%s\t' "$f" "$l"; sed -n "${l}p" "corpus/$c/$f"; done; }
  # (2) header lines that name Location (case-insensitive), of all header lines
  h=$(lines standard.header | text); ht=$(printf '%s\n' "$h" | grep -c .); hl=$(printf '%s\n' "$h" | grep -ci 'location')
  echo "$c header lines $ht, naming location $hl"
  # (3) print_r/var_export lines whose call passes true as the second argument
  for f in print_r var_export; do
    p=$(lines standard.$f | text); pt=$(printf '%s\n' "$p" | grep -c .); pr=$(printf '%s\n' "$p" | grep -ciE "$f *\(.*, *true *\)")
    echo "$c $f lines $pt, with return=true $pr"
  done
  # (12) exit/die lines whose operand is neither empty nor an integer literal
  e=$(lines language.exit | text); et=$(printf '%s\n' "$e" | grep -c .)
  es=$(printf '%s\n' "$e" | grep -ciE '(exit|die) *\( *[^)0-9 ]')
  echo "$c exit/die lines $et, with an operand that is not an integer $es"
  # (11) htmlspecialchars/htmlentities lines passing ENT_NOQUOTES (no quote escaped) or ENT_COMPAT
  # (single quotes left)
  s=$( { lines standard.htmlspecialchars; lines standard.htmlentities; } | sort -u | text); st=$(printf '%s\n' "$s" | grep -c .)
  echo "$c htmlspecialchars/htmlentities lines $st, ENT_NOQUOTES $(printf '%s\n' "$s" | grep -c ENT_NOQUOTES), ENT_COMPAT $(printf '%s\n' "$s" | grep -c ENT_COMPAT)"
done
