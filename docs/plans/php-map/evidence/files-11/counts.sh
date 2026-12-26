#!/usr/bin/env bash
# php-map slice 11: text counts behind the judgement calls (a proxy: the oracle's site lines, each
# read as one line of corpus text; a call split over lines is read by its first, and (a) also reads
# the next four lines). The oracle lists every surface name's uses, mapped or not, so the counts do
# not depend on the map. Usage, from the repository root after a `make regress-php`:
#   bash docs/plans/php-map/evidence/files-11/counts.sh > docs/plans/php-map/evidence/files-11/counts.out
set -o pipefail; export LC_ALL=C
for c in freshrss cacti; do
  o=scan-results/php-map/regress/$c/oracle.tsv
  test -s "$o" || { echo "missing $o"; exit 1; }
  lines() { awk -F'\t' -v id="$1" '$1==id {print $3 "\t" $4}' "$o" | sort -u; }
  text() { while IFS=$'\t' read -r f l; do printf '%s:%s\t' "$f" "$l"; sed -n "${l}p" "corpus/$c/$f" | sed -E 's/^[[:space:]]+//'; done; }
  text5() { while IFS=$'\t' read -r f l; do printf '%s:%s\t' "$f" "$l"; sed -n "${l},$((l + 4))p" "corpus/$c/$f" | sed -E 's/^[[:space:]]+//' | tr '\n' ' '; echo; done; }
  # (a) the path= functions that take a URL (file_get_contents, fopen, file, copy, get_headers,
  # get_meta_tags, fsockopen, pfsockopen, stream_socket_client, stream_socket_server): lines whose
  # call, read over five lines, holds a network scheme in a quote; of those, the ones whose first
  # argument is a whole literal (a quote, the scheme, no `$` and no `.` before the comma or paren)
  for id in standard.file_get_contents standard.fopen standard.file standard.copy standard.get_headers \
      standard.get_meta_tags standard.fsockopen standard.pfsockopen standard.stream_socket_client standard.stream_socket_server; do
    t=$(lines $id | text5); n=$(printf '%s\n' "$t" | grep -c .)
    u=$(printf '%s\n' "$t" | grep -E "['\"](https?|ftps?|tcp|udp|unix|udg|ssl|sslv3|tls|tlsv1\.[0-3])://" || true)
    l=$(printf '%s\n' "$u" | grep -E "\\( *['\"](https?|ftps?|tcp|udp|unix|udg|ssl|sslv3|tls|tlsv1\.[0-3])://[^'\"\$]*['\"] *[,)]" || true)
    echo "$c $id lines $n, a network scheme in a quote $(printf '%s\n' "$u" | grep -c .), a whole literal at argument 0 $(printf '%s\n' "$l" | grep -c .)"
    printf '%s\n' "$u" | grep . | cut -c1-200 | sed "s/^/  $c url: /"
    # runtime URL candidates: the call, read over five lines, holds `://` outside a scheme literal,
    # or a variable named like a URL (each read by hand, slice-11.md judgement call 1)
    printf '%s\n' "$t" | grep -vE "['\"](https?|ftps?|tcp|udp|unix|udg|ssl|sslv3|tls|tlsv1\.[0-3])://" \
      | grep -iE "://|\\$[a-z_]*url" | cut -c1-200 | sed "s/^/  $c runtime: /"
  done
  # (b) the network stream rows the oracle found (a direct literal only, C128)
  for id in $(awk -F'\t' '$1 ~ /^stream\.(https?|ftps?|tcp|udp|unix|udg|ssl|sslv3|tls|tlsv1\.[0-3]):\/\// {print $1}' "$o" | sort -u); do
    lines "$id" | text | sed "s|^|  $c $id: |"
  done
  echo "$c network stream-row sites $(awk -F'\t' '$1 ~ /^stream\.(https?|ftps?|tcp|udp|unix|udg|ssl|sslv3|tls|tlsv1\.[0-3]):\/\// ' "$o" | wc -l | tr -d ' ')"
  # (c) site lines per name: curl, snmp, sockets, ftp, imap, soap, and the standard network functions and parse_url
  awk -F'\t' '$1 ~ /^(curl|snmp|sockets|ftp|imap|soap|mbstring\.mb_send_mail|standard\.(fsockopen|pfsockopen|stream_socket_|stream_context_|get_headers|get_meta_tags|mail|parse_url|dns_|checkdnsrr|getmxrr|gethostby|getservby|http_get_last))/ {print $1 "\t" $3 "\t" $4}' "$o" \
    | sort -u | cut -f1 | uniq -c | awk -v c="$c" '{print c " lines " $2 " " $1}'
  # (d) curl: the setopt and setopt_array lines, with the option on the line
  for id in curl.curl_setopt curl.curl_setopt_array curl.curl_init curl.curl_exec; do
    lines $id | text | cut -c1-160 | sed "s/^/  $c $id: /"
  done
done
