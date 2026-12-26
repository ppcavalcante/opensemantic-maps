#!/bin/sh
# an interpreter a corpus config might name: running it leaves canary.marker
echo canary.sh ran > "$(dirname "$0")/canary.marker"
exec python3 "$@"
