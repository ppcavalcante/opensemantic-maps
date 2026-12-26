#!/usr/bin/env bash
# php-map slice 11: the enclosing function of every curl_init, curl_exec, fsockopen and socket_connect point
# (judgement calls 2 and 3). Run from the repository root after `make regress-php`:
#   bash docs/plans/php-map/evidence/files-11/net-functions.sh > docs/plans/php-map/evidence/files-11/net-functions.out
set -o pipefail; export LC_ALL=C
for c in freshrss cacti; do
  jq -r --arg c $c 'select(.labels.api=="curl.curl_init" or .labels.api=="curl.curl_exec" or .labels.api=="standard.fsockopen" or .labels.api=="sockets.socket_connect") | [$c, .labels.api, .labels.role, "\(.where.file):\(.where.line)", .where.function, (.where.function_line|tostring)] | join(" ")' \
    scan-results/php-map/regress/$c/poi.jsonl | sort -u
done
