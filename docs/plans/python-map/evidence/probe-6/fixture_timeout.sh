#!/usr/bin/env bash
# probe-6: why v2's generated poi-propagator fixture fails — the v2 rule file on
# the v2 fixture with the default per-rule timeout (test-rules.sh) and with --timeout 0
cd "$(dirname "$0")/.."
OG="${OPENGREP_BIN:-$(git rev-parse --show-toplevel)/../opengrep/bin/opengrep}"
R=probe6/out/v2/rules/poi-propagator.yaml
F=probe6/out/v2/fixtures/generated/poi-propagator/01.py
for t in default 0; do
  a=(); [ "$t" = 0 ] && a=(--timeout 0)
  echo "== timeout $t"
  /usr/bin/time -p "$OG" scan --json --quiet "${a[@]}" --config "$R" "$F" 2>probe6/out/v2/fixture-timeout-$t.err \
    | jq -r '"results \(.results|length); errors \(.errors|length)", (.errors[]? | "  \(.type // "") \(.rule_id // "") \(.message[0:160])"), ([.results[].check_id|split(".")|last|select(test("str-format"))]|group_by(.)|map("  \(.[0]) \(length)")|.[])'
  grep '^real' probe6/out/v2/fixture-timeout-$t.err
done
