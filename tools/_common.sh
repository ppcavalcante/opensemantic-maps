#!/usr/bin/env bash
# Shared resolution for the tool scripts. Source, do not execute.
# Repo root is the PARENT of tools/ — these scripts live one level down.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Engine binary: $OPENGREP_BIN > engine.yaml > PATH. The engine is a pinned
# dependency living outside this repo (see docs/BUILD.md).
resolve_engine() {
  if [ -n "${OPENGREP_BIN:-}" ]; then printf '%s' "$OPENGREP_BIN"; return; fi
  local from_yaml
  from_yaml=$(sed -n 's/^[[:space:]]*bin:[[:space:]]*\([^#]*\).*/\1/p' "$REPO/engine.yaml" 2>/dev/null | head -1 | xargs)
  if [ -n "$from_yaml" ]; then
    ( cd "$REPO" && [ -x "$from_yaml" ] && cd "$(dirname "$from_yaml")" && printf '%s/%s' "$(pwd)" "$(basename "$from_yaml")" ) && return
  fi
  local from_path
  if from_path=$(command -v opengrep 2>/dev/null); then
    # C55: say which binary was taken; no version check, since the v1.30.0 release and the pin
    # both report 1.30.0. stdout is unchanged (the path and a newline).
    echo "note: \$OPENGREP_BIN is unset and engine.yaml's bin is not built: using $from_path from PATH; set \$OPENGREP_BIN to the pinned build (docs/BUILD.md)" >&2
    printf '%s\n' "$from_path"; return
  fi
  echo "error: no opengrep binary. Set \$OPENGREP_BIN or fix engine.yaml (see docs/BUILD.md)" >&2
  return 1
}
