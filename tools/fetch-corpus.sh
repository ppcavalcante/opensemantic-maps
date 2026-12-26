#!/usr/bin/env bash
# Materialise the regression corpora pinned in corpus.yaml under corpus/, and
# verify each one (present or new) is exactly at its pin with a clean tree.
# Pinned commits make per-rule hit counts reproducible across machines.
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -x "$R/.venv/bin/python" ] || { echo "error: $R/.venv missing (make venv)" >&2; exit 1; }
exec "$R/.venv/bin/python" "$R/tools/corpus.py" fetch "$@"
