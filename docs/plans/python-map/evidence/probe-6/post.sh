#!/usr/bin/env bash
# probe-6: per variant, rules/python size per role file and the hand-fixture
# annotation diff; point-set identity of v12 / v12b / v12bc; HEAD's rules again.
cd "$(dirname "$0")/.."
for pair in v0: v1:1 v2:2 v12:12 v12b:12b v12bc:12bc; do
  n=${pair%%:*}; v=${pair#*:}
  PROBE6=$v make -o .venv/bin/python generate > /dev/null 2>&1 || { echo "generate $n failed"; exit 1; }
  echo "== $n rules bytes: $(cat rules/python/*.yaml | wc -c | tr -d ' ') ($(for f in rules/python/*.yaml; do printf '%s=%s ' "$(basename "$f" .yaml)" "$(wc -c < "$f" | tr -d ' ')"; done))" | tee probe6/out/$n/sizes.txt
  .venv/bin/python probe6/fixture_diff.py > probe6/out/$n/fixture_diff.txt 2>&1
done
PROBE6= make -o .venv/bin/python generate > /dev/null 2>&1
for c in pip borg; do
  for n in v12 v12b v12bc; do
    jq -r '[.rule,.where.file,.where.line,.where.end_line]|@tsv' probe6/out/$n/$c.poi.jsonl | sort > probe6/out/$n/$c.points.tsv
  done
  cmp -s probe6/out/v12/$c.points.tsv probe6/out/v12b/$c.points.tsv && echo "$c v12 == v12b points" || echo "$c v12 != v12b points"
  cmp -s probe6/out/v12/$c.points.tsv probe6/out/v12bc/$c.points.tsv && echo "$c v12 == v12bc points" || echo "$c v12 != v12bc points"
done
echo POST-DONE
