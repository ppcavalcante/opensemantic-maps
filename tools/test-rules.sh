#!/usr/bin/env bash
# Run Opengrep's rule test harness over every rule file that has fixtures.
#   rules/<lang>/<base>.yaml is tested against
#     tests/<lang>/<base>.<ext>                 hand-written (tricky entries, engine behaviour)
#     tests/<lang>/generated/<base>/*.<ext>     synthesized by build/generate.py
# Each fixture file is one harness run (the harness pairs one config with one target).
# Exits non-zero if any test fails OR if there was nothing to test.
# Every run has --timeout 0: the per-rule timeout silently dropped matches under
# load (CLAUDE.md Known limit (g); java-map C39). Instead each run is bounded by
# tools/limit.py at RULE_TEST_SECONDS (default 600), and a timeout is a FAIL (C48).
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"
OG="$(resolve_engine)" || exit 1
RULE_TEST_SECONDS="${RULE_TEST_SECONDS:-600}"

pass=0; fail=0; nofix=0
while IFS= read -r rule; do
  lang=$(basename "$(dirname "$rule")")
  base=$(basename "$rule" .yaml)
  fixtures=()
  while IFS= read -r f; do fixtures+=("$f"); done < <(
    { ls "$REPO/tests/$lang/$base".* 2>/dev/null | grep -vE '\.fixed\.'
      ls "$REPO/tests/$lang/generated/$base/"* 2>/dev/null; } | sort)
  if [ ${#fixtures[@]} -eq 0 ]; then
    printf "  ?  %-44s no fixture\n" "$lang/$base"; nofix=$((nofix+1)); continue
  fi
  for fixture in "${fixtures[@]}"; do
    name="$lang/$base  ${fixture#"$REPO/tests/$lang/"}"
    out=$("${PYTHON:-python3}" "$REPO/tools/limit.py" --seconds "$RULE_TEST_SECONDS" -- \
          "$OG" scan --test --timeout 0 --config "$rule" "$fixture" 2>&1); rc=$?
    if [ "$rc" -eq 124 ]; then
      printf "  FAIL %s timed out\n" "$name"; echo "$out" | grep 'timed out after' | sed 's/^/      /'
      fail=$((fail+1))
    elif [[ $out == *"All tests passed"* ]]; then
      # in bash, no pipe: a failed echo or grep under pipefail turned a pass into a FAIL (C131)
      printf "  ok %s\n" "$name"; pass=$((pass+1))
    else
      printf "  FAIL %s\n" "$name"; printf "      rc=%s\n" "$rc"; echo "$out" | grep -vE '^\s*$|^-+$|No tests for fixes' | sed 's/^/      /' | head -20
      fail=$((fail+1))
    fi
  done
done < <(find "$REPO/rules" -name '*.yaml' 2>/dev/null | sort)

# Every rule must have at least one positive (`ruleid:`) somewhere in tests/:
# a rule no fixture expects to fire is untested, whatever the pass count says.
untested=$(comm -23 \
  <(grep -ho '^- id: [^ ]*' "$REPO"/rules/*/*.yaml 2>/dev/null | sed 's/^- id: //' | sort -u) \
  <(grep -rhoE '(^|[^a-z])ruleid: [^ ].*' "$REPO/tests" 2>/dev/null | sed -E 's/^[^r]*ruleid: //' | tr ',' '\n' | tr -d ' ' | sort -u))
if [ -n "$untested" ]; then
  echo "rules with no positive fixture line:"; echo "$untested" | sed 's/^/      /'
  fail=$((fail+1))
fi

echo "--- passed=$pass failed=$fail no-fixture=$nofix ---"
if [ $((pass+fail)) -eq 0 ]; then
  echo "error: no rule/fixture pairs found under rules/ + tests/ — nothing was tested" >&2
  exit 2
fi
[ "$fail" -eq 0 ]
