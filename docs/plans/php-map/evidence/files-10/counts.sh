#!/usr/bin/env bash
# php-map slice 10: text counts behind the judgement calls (a proxy: the oracle's site lines, each
# read as one line of corpus text; a call split over lines is read by its first). The oracle lists
# every surface name's uses, mapped or not, so the counts do not depend on the map.
# Usage, from the repository root after a `make regress-php`:
#   bash docs/plans/php-map/evidence/files-10/counts.sh > docs/plans/php-map/evidence/files-10/counts.out
set -o pipefail; export LC_ALL=C
for c in freshrss cacti; do
  o=scan-results/php-map/regress/$c/oracle.tsv
  test -s "$o" || { echo "missing $o"; exit 1; }
  lines() { awk -F'\t' -v id="$1" '$1==id {print $3 "\t" $4}' "$o" | sort -u; }
  text() { while IFS=$'\t' read -r f l; do printf '%s:%s\t' "$f" "$l"; sed -n "${l}p" "corpus/$c/$f" | sed -E 's/^[[:space:]]+//'; done; }
  # (a) the path-taking openers: lines, and the lines whose first argument starts with a URL scheme
  # or is a variable named $url
  for id in standard.file_get_contents standard.fopen standard.file standard.copy; do
    t=$(lines $id | text); n=$(printf '%s\n' "$t" | grep -c .)
    u=$(printf '%s\n' "$t" | grep -E "(file_get_contents|fopen|file|copy) *\\( *(['\"](https?|ftps?)://|\\\$url\b)")
    echo "$c $id lines $n, naming a URL $(printf '%s\n' "$u" | grep -c .)"
    printf '%s\n' "$u" | grep . | sed "s/^/  $c url: /"
  done
  # (a2) fopen's mode argument, read as the second argument's leading quoted letters on the line
  t=$(lines standard.fopen | text)
  m=$(printf '%s\n' "$t" | grep -oE "fopen\([^,]*, *['\"][rwaxc][bt+]*['\"]" | sed -E "s/.*['\"]([rwaxc])[bt+]*['\"]$/\1/")
  echo "$c fopen lines $(printf '%s\n' "$t" | grep -c .), a literal mode on the line $(printf '%s\n' "$m" | grep -c .), by first letter: $(printf '%s\n' "$m" | grep . | sort | uniq -c | awk '{printf "%s%s %s", (NR>1?", ":""), $2, $1}')"
  # (b) the group-10 stream rows the oracle found, with their lines
  for id in $(awk -F'\t' '$1 ~ /^stream\./ {print $1}' "$o" | sort -u); do
    lines "$id" | text | sed "s|^|  $c $id: |"
  done
  # (c) the upload functions, error_log, and the PharData, loadPhar and ZipArchive uses
  for id in standard.move_uploaded_file standard.is_uploaded_file standard.error_log Phar.PharData Phar.Phar.loadPhar zip.ZipArchive.open zip.ZipArchive.extractTo; do
    t=$(lines $id | text); echo "$c $id lines $(printf '%s\n' "$t" | grep -c .)"
    printf '%s\n' "$t" | grep . | sed "s/^/  $c $id: /"
  done
  # (d) the metadata functions excluded (D18.3): lines
  n=0; for id in standard.file_exists standard.is_dir standard.is_file standard.is_link standard.is_readable \
      standard.is_writable standard.is_writeable standard.is_executable standard.filesize standard.filemtime \
      standard.fileatime standard.filectime standard.fileperms standard.fileowner standard.filegroup \
      standard.fileinode standard.filetype standard.stat standard.lstat; do
    n=$((n + $(lines $id | grep -c .)))
  done
  echo "$c metadata lines (file_exists, is_*, file*, stat, lstat) $n"
  # (e) fix round 1: the pipe openers (group 8), fprintf/vfprintf (group 9), glob, and the
  # unsteered temporary files, as lines
  for id in standard.popen standard.proc_open standard.fprintf standard.vfprintf standard.glob \
      standard.tmpfile SPL.SplTempFileObject; do
    t=$(lines $id | text); echo "$c $id lines $(printf '%s\n' "$t" | grep -c .)"
    printf '%s\n' "$t" | { grep . || true; } | sed "s/^/  $c $id: /"
  done
done
