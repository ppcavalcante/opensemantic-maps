#!/usr/bin/env bash
# php-map slice 11: judgement call 1's measurement. Scans stream-literal.php with the sink, source,
# config and entrypoint role files at the slice's start commit (755146e, no group-11 rule) and with the
# working tree's regenerated ones, and prints each point's line and api, by role file.
# Usage, from the repository root: bash docs/plans/php-map/evidence/files-11/stream-literal.sh > docs/plans/php-map/evidence/files-11/stream-literal.out
set -o pipefail; export LC_ALL=C
D=docs/plans/php-map/evidence/files-11
. tools/_common.sh; OG="$(resolve_engine)" || exit 1
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
for role in sink source config entrypoint; do
  git show 755146e:rules/php/poi-$role.yaml > "$T/start-$role.yaml" || exit 1
  for side in start now; do
    cfg="$T/start-$role.yaml"; [ $side = now ] && cfg=rules/php/poi-$role.yaml
    echo "== $role $side"
    "$OG" scan --quiet --json --timeout 0 --config "$cfg" "$D/stream-literal.php" \
      | jq -r '.results[] | "\(.start.line)\t\(.extra.metadata.role)/\(.extra.metadata.facet)\t\(.extra.metadata.api)"' | sort -n -k1,1 -k2
  done
done
