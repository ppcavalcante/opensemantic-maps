# Slice 8: feasibility re-measured on the mapped set — Verdict: GO (C60, T38)

Branch `python-map`, base `fc3ba63`. Evidence only. The full report is `evidence/feasibility-2.md`, produced by `evidence/remeasure.py` with the rules in `evidence/remeasure-probes/`.

## Verdict

`Verdict: GO`. Mapped-entry recall, after C48 pruning, is at least 90% on pip and on borg (C60).

| | pip | borg |
|---|---:|---:|
| mapped-entry recall, approved form mapping (headline) | 92.7% (1228/1325) | 93.6% (1244/1329) |
| faithful re-score (red-team: variables score ref+call; read-effect sink attributes score ref; `value` rows out) | **92.8% (1242/1339)** | **93.7% (1272/1358)** |
| os.path twins counted once per line | 92.1% | 93.5% |
| member-only recall (reported, not a criterion) | 83.0% (474/571) | 77.4% (271/350) |
| excluded ids' oracle rows | 3,548 (71.6%) | 3,872 (72.6%) |

C48 pruned the `import` branch of 25 entries, among them `logging.Logger.info/debug/warning/error`, `os._Environ.get` and `pathlib.Path.*`. That costs 24 matched rows on pip and 68 on borg. 4 entries passed, and 73 have fewer than 10 import points.

## Witness (main agent)

```
.venv-oracle/bin/python docs/plans/python-map/evidence/remeasure.py
  fixture: 31/31 EXPECT lines hold
  pip mapped=92.7% members=83.0% excluded-rows=3548 (71.6%)
  borg mapped=93.6% members=77.4% excluded-rows=3872 (72.6%)
  self-check failures: 0
  Verdict: GO
check-entry-set.py --since cbe54f3 --ids scan-results/slice7/entry-ids.txt  ->  T37 ok (before and after)
git diff --quiet cbe54f3 -- entry-set-1.yaml check-entry-set.py  ->  unchanged
```
The full `--fresh` run takes about 2 minutes. The engine reported 0 errors and scanned every target (163 and 108 files). Rules with more than 60 alternatives are split into chunks after an engine timeout on `builtins.str.format`. Slice 10's generator must do the same.

## tdd lines

```
tdd: selftest_score — red: NotImplementedError: score — green: remeasure.py passed
tdd: selftest_c48 — red: NotImplementedError: c48 — green: remeasure.py passed
tdd: fixture_check — red: NotImplementedError: build_rules — green: remeasure.py passed (31/31 EXPECT lines)
```

## Review (red-team, round 1 of 2, C68): NEEDS REVISION on the report and design, not the verdict

GO holds at the faithful re-score. The report fixes were applied, as recorded in feasibility-2.md § Red-team review. Carried forward:
- **Gate 3 amendment before slice 10 (findings 1 and 2).**
  - `variable`/`alias` get the forms `{ref, call}` (+`{write}` in a WRITE role), and `matching` emits `M.N` (+`M.N = $V`).
  - A WRITE-role attribute or property gets `{write, ref}`, with both shapes.
  - Without this, `shutil.rmtree(p)` and `tarfile.open(p)` would never be reported.
- **Slice 10 C-row (finding 5):** builtins-owned members get no `import` branch.
- **Slice 10 must also handle:**
  - the engine's last-import binding for two-way imports (finding 4);
  - rule chunking.

## Limits

Two corpora only. The engine's main-branch over-matches were not read one by one. Untyped (`any`) sites are in no figure: 740 on pip and 2,743 on borg.
