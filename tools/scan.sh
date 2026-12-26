#!/usr/bin/env bash
# Opengrep scan wrapper -> writes json, sarif, and a readable markdown report.
# Usage: ./scan.sh <target-path> [ruleset ...]
#   ./scan.sh targets/caddy tests/semgrep-rules/go myrules/custom.yaml
set -euo pipefail

. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"
OG="$(resolve_engine)" || exit 1
OUT="$REPO/scan-results"
mkdir -p "$OUT"

TARGET="${1:?usage: ./scan.sh <target> [ruleset ...]}"; shift

# Flags are the documented contract (see CLAUDE.md): depth uncapped because a
# cap silently under-reports, and enclosing context because it is what anchors a
# point to a function. DEPTH= overrides the depth.
# Default mode resolves only 3 of 14 propagation mechanisms.
# (old note) Default 8; DEPTH=-1 removes the cap. Interfile costs ~2.8x but
# default mode resolves only 3 of 14 propagation mechanisms, so it is on here.
DEPTH="${DEPTH:--1}"
TAINT=(--taint-interfile --taint-interfile-depth="$DEPTH" --taint-intrafile
       --dataflow-traces --output-enclosing-context)
[ $# -eq 0 ] && { echo "error: give at least one ruleset" >&2; exit 1; }

CFG=(); for r in "$@"; do CFG+=(--config "$r"); done
NAME="$(basename "$TARGET")"

# SCAN_FILES=<list>: scan exactly the listed files (one path per line, relative
# to <target>) — the oracle's scope, whatever the engine's ignores say. JSON only.
# --timeout 0: the per-rule timeout silently drops a large rule's points on a
# file (C72); a runaway rule is bounded by limit.py's wall clock instead.
if [ -n "${SCAN_FILES:-}" ]; then
  rm -f "$OUT/$NAME.json"
  set -f                                      # a listed name is never a glob
  FILES=()
  while IFS= read -r f || [ -n "$f" ]; do
    if [ -n "$f" ]; then FILES+=("$TARGET/$f"); fi
  done < "$SCAN_FILES"
  set +f
  [ ${#FILES[@]} -eq 0 ] && { echo "error: $SCAN_FILES lists no files" >&2; exit 1; }
  echo "==> scanning ${#FILES[@]} listed files of $TARGET with $# ruleset(s)  [taint: interfile+intrafile, depth=$DEPTH, no rule timeout]"
  "$OG" scan "${CFG[@]}" "${TAINT[@]}" --timeout 0 --json --quiet --output "$OUT/$NAME.json" "${FILES[@]}" 2>>"$OUT/$NAME.err"
  echo "==> wrote:"
  printf '    %s\n' "$OUT/$NAME.json"
  jq -r '"    \(.results|length) findings, \(.errors|length) errors"' "$OUT/$NAME.json"
  exit 0
fi

echo "==> scanning $TARGET with $# ruleset(s)  [taint: interfile+intrafile, depth=$DEPTH]"
"$OG" scan "${CFG[@]}" "${TAINT[@]}" --json  --quiet --output "$OUT/$NAME.json"  "$TARGET" 2>>"$OUT/$NAME.err"
"$OG" scan "${CFG[@]}" "${TAINT[@]}" --sarif --quiet --output "$OUT/$NAME.sarif" "$TARGET" 2>>"$OUT/$NAME.err"

# readable markdown report
{
  echo "# Opengrep report — $NAME"
  echo
  echo "\`$(date '+%Y-%m-%d %H:%M')\` · target \`$TARGET\`"
  echo
  echo "## Summary"
  echo
  jq -r '"- files scanned: \(.paths.scanned|length)\n- findings: \(.results|length)\n- errors: \(.errors|length)"' "$OUT/$NAME.json"
  echo
  echo "### By severity"
  echo
  jq -r '.results | group_by(.extra.severity) | sort_by(-length)
         | .[] | "- **\(.[0].extra.severity)**: \(length)"' "$OUT/$NAME.json"
  echo
  echo "### By rule"
  echo
  echo "| count | rule | severity |"
  echo "|------:|------|----------|"
  jq -r '.results | group_by(.check_id) | sort_by(-length) | .[]
         | "| \(length) | `\((.[0].check_id|split(".")|last))` | \(.[0].extra.severity) |"' "$OUT/$NAME.json"
  echo
  echo "## Findings"
  echo
  jq -r --arg t "$TARGET/" '.results | sort_by(.extra.severity, .path, .start.line) | .[]
         | "- **\(.extra.severity)** `\(.path | sub("^"+$t;""))`:\(.start.line) — `\(.check_id|split(".")|last)`\n  ```\n  \(.extra.lines | gsub("^\\s+|\\s+$";""))\n  ```"' "$OUT/$NAME.json"
} > "$OUT/$NAME.md"

if grep -q "interfile search stopped at depth" "$OUT/$NAME.err" 2>/dev/null; then
  echo "    !! taint truncated at depth $DEPTH — findings are UNDER-reported. Re-run with DEPTH=-1"
fi
echo "==> wrote:"
printf '    %s\n' "$OUT/$NAME.json" "$OUT/$NAME.sarif" "$OUT/$NAME.md"
jq -r '"    \(.results|length) findings, \(.errors|length) errors"' "$OUT/$NAME.json"
