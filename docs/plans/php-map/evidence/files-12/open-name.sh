#!/usr/bin/env bash
# php-map slice 12: the sink points open-name.php gets from the regenerated rules/php/poi-sink.yaml,
# one line per point (line, rule id). From the repository root:
#   bash docs/plans/php-map/evidence/files-12/open-name.sh > docs/plans/php-map/evidence/files-12/open-name.out
set -o pipefail
. tools/_common.sh; OG=$(resolve_engine) || exit 1
"$OG" scan --timeout 0 --json --config rules/php/poi-sink.yaml docs/plans/php-map/evidence/files-12/open-name.php 2>/dev/null \
  | jq -r '.results[] | "\(.start.line) \(.check_id | sub("^.*\\.poi-"; "poi-"))"' | sort
