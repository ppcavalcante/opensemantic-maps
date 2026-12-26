#!/usr/bin/env bash
# php-map slice 12: how the two corpora use group 12's names. (a) the oracle's site lines per
# group-12 name (the oracle lists every surface name's typed uses, mapped or not, so the counts do
# not depend on the map); (b) a text proxy for the calls the oracle cannot type, the ones through
# the corpora's own PDO wrappers (FreshRSS's Minz_Pdo, Cacti's lib/database.php): lines of the
# scanned files holding `->name(` for each PDO and PDOStatement method name, whatever the receiver;
# (c) lines holding a call of a procedural database or directory function, by prefix, and a `new`
# of a group-12 class; (d) lines naming a fetch mode that instantiates a class.
# Usage, from the repository root after a `make regress-php`:
#   bash docs/plans/php-map/evidence/files-12/counts.sh > docs/plans/php-map/evidence/files-12/counts.out
set -o pipefail; export LC_ALL=C
G=docs/plans/php-map/evidence/class-groups.tsv
for c in freshrss cacti; do
  o=scan-results/php-map/regress/$c/oracle.tsv; fl=scan-results/php-map/regress/$c/files
  test -s "$o" && test -s "$fl" || { echo "missing $o or $fl"; exit 1; }
  echo "== $c"
  echo "(a) oracle site lines per group-12 name"
  awk -F'\t' 'NR==FNR { if ($1 == 12) g[$2] = 1; next } ($1 in g) { print $1 "\t" $3 "\t" $4 }' "$G" "$o" \
    | sort -u | cut -f1 | uniq -c | sort -k1,1nr -k2 | awk -v c="$c" '{print "  " c " " $2 " " $1}'
  echo "(b) lines holding ->name( for each PDO and PDOStatement method, any receiver"
  for m in prepare query exec quote beginTransaction commit rollBack lastInsertId setAttribute getAttribute errorInfo errorCode \
      execute fetch fetchAll fetchColumn fetchObject bindValue bindParam bindColumn rowCount closeCursor setFetchMode columnCount; do
    n=$(while read -r f; do grep -E -- "->$m\(" "corpus/$c/$f" /dev/null 2>/dev/null; done < "$fl" | wc -l | tr -d ' ')
    echo "  $c ->$m( $n"
  done
  echo "(c) lines holding a call of a function with each prefix, and a new of a group-12 class"
  for p in mysqli_ pg_ ldap_ odbc_ oci sqlite_ dba_; do
    n=$(while read -r f; do grep -E "(^|[^>:\$A-Za-z0-9_])${p}[a-z0-9_]*\(" "corpus/$c/$f" /dev/null 2>/dev/null; done < "$fl" | wc -l | tr -d ' ')
    echo "  $c ${p}* $n"
  done
  for k in PDO SQLite3 mysqli; do
    n=$(while read -r f; do grep -E "new +\\\\?$k *\(" "corpus/$c/$f" /dev/null 2>/dev/null; done < "$fl" | wc -l | tr -d ' ')
    echo "  $c new $k( $n"
  done
  echo "(d) lines holding a class-instantiating fetch mode or call: FETCH_CLASS, FETCH_SERIALIZE, setFetchMode, fetchObject"
  n=$(while read -r f; do grep -nE "FETCH_CLASS|FETCH_SERIALIZE|setFetchMode|fetchObject" "corpus/$c/$f" /dev/null 2>/dev/null; done < "$fl" | wc -l | tr -d ' ')
  echo "  $c $n"
done
