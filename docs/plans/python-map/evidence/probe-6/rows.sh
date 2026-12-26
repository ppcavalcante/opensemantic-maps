#!/usr/bin/env bash
# probe-6: recall.py per-entry rows (one per label) that differ between v0 and a variant
cd "$(dirname "$0")/.."
v=$1
for c in pip borg; do
  echo "== $c v0 -> $v (recall.py rows, < v0, > $v)"
  diff <(awk 'NR>1 && NF==7' "probe6/out/v0/$c.recall.txt" | sort) <(awk 'NR>1 && NF==7' "probe6/out/$v/$c.recall.txt" | sort) | grep '^[<>]'
done
