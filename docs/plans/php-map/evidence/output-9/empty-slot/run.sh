#!/usr/bin/env bash
# php-map slice 9 (Findings, Limits): a list with an empty slot, `[$a, , $b] = f();`, anywhere in a
# file makes the engine give no language.echo point in the whole file, with no error record;
# print, printf and exec still give theirs. lead.php has a leading empty slot, `[, $b]`; noslot.php has `[$a, $b]`.
# Run from the repository root, after make generate: bash docs/plans/php-map/evidence/output-9/empty-slot/run.sh
cd "$(dirname "$0")/../../../../../.." || exit 1
E=docs/plans/php-map/evidence/output-9/empty-slot
for f in slot lead noslot; do
  printf '%s ' "$f"
  ../opengrep/bin/opengrep scan --json --timeout 0 --config rules/php/poi-sink.yaml $E/$f.php 2>/dev/null \
    | jq -c '{points: [.results[] | [.start.line, (.check_id | sub(".*--"; ""))]], errors: [.errors[].type]}'
done
