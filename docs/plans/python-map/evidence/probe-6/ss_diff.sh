#!/usr/bin/env bash
# probe-6: source-sink functions that differ between v0 and each variant
cd "$(dirname "$0")/.."
for v in v1 v2 v12 v12b v12bc; do
  for c in pip borg; do
    d=$(diff <(grep -o '^[^ ].*' "probe6/out/v0/$c.source-sink.txt") <(grep -o '^[^ ].*' "probe6/out/$v/$c.source-sink.txt") | grep '^[<>]')
    echo "$v $c: ${d:-same functions}"
  done
done
