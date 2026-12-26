# Slice 8 done: Verdict GO, re-measured on the mapped set (C60, T38)

## Delivered

**GO: the Gate 1 bar holds on the mapped set.** Mapped-entry recall after C48 pruning is at least 90% on pip and on borg. No product code changed. The evidence is in three new files:

```diff
+docs/plans/python-map/evidence/remeasure.py         one hand rule per mapped entry (C33/C62 shapes), scored against the fixed oracle
+docs/plans/python-map/evidence/remeasure-probes/    445 rules in rules-1..7.yaml, plus fixture/ (31 EXPECT lines)
+docs/plans/python-map/evidence/feasibility-2.md     headline, C48 table, per-entry recall, lines read by hand, Verdict: GO
```

| | pip | borg |
|---|---:|---:|
| approved scoring (headline, C60) | 92.7% (1228/1325) | 93.6% (1244/1329) |
| red-team faithful re-score | **92.8% (1242/1339)** | **93.7% (1272/1358)** |
| os.path twins counted once per line | 92.1% | 93.5% |
| member-only recall (reported, not a criterion) | 83.0% (474/571) | 77.4% (271/350) |

C48 pruned the `import` branch of 25 entries, among them `logging.Logger.info/debug/warning/error`, `os._Environ.get` and `pathlib.Path.*`. That cost 24 matched rows on pip and 68 on borg. 4 entries passed, and 73 had fewer than 10 import points.

Why slice 5 said STOP (pip `+import=69.7%`, borg `69.2%`) and this slice says GO: slice 5 measured the worst-case entry set, not the product bar. Slice 8 measures what the map actually labels, which is the 242 mapped entries of `entry-set-1.yaml`. It uses the oracle without f-string phantom rows (slice 6) and the shapes as amended by C62.

## Proof

| Promise | Witness (main agent) | Observed |
|---|---|---|
| Each shape matches what it claims | `remeasure.py` fixture | `fixture: 31/31 EXPECT lines hold` |
| The verdict is computed mechanically | `.venv-oracle/bin/python docs/plans/python-map/evidence/remeasure.py` | `pip mapped=92.7% members=83.0%`, `borg mapped=93.6% members=77.4%`, `self-check failures: 0`, `Verdict: GO` |
| The entry set is unchanged since slice 7 | `check-entry-set.py --since cbe54f3`, before and after; `git diff --quiet cbe54f3 -- entry-set-1.yaml check-entry-set.py` | `T37 ok` both times, with ordering ok after the feasibility-2.md commit; unchanged |

The engine reported 0 errors and scanned every target (163 and 108 files). An engine timeout on `builtins.str.format` meant rules with more than 60 alternatives had to be split into chunks.

Red-team round 1 said **NEEDS REVISION on the report and design, not the verdict**. It showed that the earlier "all rows" figure (85.9% / 84.6%) is not a valid bound. That figure counted `value` rows and scored call and read rows against rules written only as `S = $V`. The report was fixed. There was no second round, because every finding was either a text fix or a design item carried forward.

## Limits

- **Design gap to fix before slice 10 (a small Gate 3 amendment, brought to you first).** As approved, a WRITE-role variable such as `shutil.rmtree` or `tarfile.open` is matched only as an assignment, so the map would never report `shutil.rmtree(p)`. The same gap affects WRITE-role attributes whose effect is a read (`wfile`, `Popen.stdin`). The amendment:
  - `variable`/`alias` get the forms `{ref, call}` (+`{write}` in a WRITE role), and `matching` emits `M.N` (+`M.N = $V`);
  - a WRITE-role attribute/property gets `{write, ref}`, with both shapes.

  It changes no decision in `entry-set-1.yaml`.
- Slice 10 needs a C-row saying builtins-owned members get no `import` branch. The literal `import builtins` guard leaves those branches inert.
- Slice 10 must also handle two things. First, the engine binds a two-way import to its last import, which cost 6 borg rows of `compression.zstd.ZstdFile`. Second, rule chunking.
- The evidence covers two corpora only, and C48 was judged on only 29 of the 102 `via: import` entries. Main-branch over-matches were not read one by one. Untyped (`any`) sites are in no figure: 740 on pip and 2,743 on borg.

## Next

Slice 9 makes the shared layer language-aware and keeps Go output byte-identical. It may start only because slice 8 said GO (C52), and it does not depend on the Gate 3 amendment.

```text
build/common.py            split_api, vkey, excluded_by, glob_covers, pkg_of_pattern, surface_header, NAME_KINDS, Sym.owner
schema/map.schema.json     if/then/else
build/validate.py          the via check and glob_covers
build/fmt_map.py           uses the surface's packages
build/coverage.py          uses the surface's packages
build/generate.py          lg.EXT, lg.BASE_SURFACE, two-pass fixtures, role_apis as a dict
build/lang/go.py           EXT, BASE_SURFACE, VIA_ENUM, by_name, name_hits, synth(..., file_imports=None)
tests/tools/test_common.py, test_fmt_map.py, test_validate.py
```

Witness: `make check` passes and prints `OK` for T2–T5 (T1 is also in the acceptance list). The saved `scan-results/regress-before/` diffed against a fresh run must be empty (T1-regress). That run is the regress output plus each Go corpus's `source-sink` and `source-sink-calls` lists. Review: code-review.

## Recommendation

Continue to Slice 9. GO holds under every defensible reading, from 92.1% to 93.7% across the two corpora. Slice 9 does not depend on the carried design gap, and the Gate 3 amendment comes to you before slice 10.

Slice 8 is complete with Verdict GO, recorded by router complete-slice. It is committed on `python-map` (pushed) as `1adbaa3` (evidence) and `027bf10` (proof line and note). Gates 1–4 are approved; slices 1–8 are done and 9–21 are open.

Sources: evidence/slice-8.md (verdict table, witness, red-team carry-forward, limits); evidence/feasibility-2.md (headline, C48 table, § Limitations, § Red-team review); 00-status.md (slice 5 and slice 8 proof lines, slice 8 note); 04-slices.md (Slice 8 and 9 rows, C52, `### Slice 9 interfaces`).

Continue to Slice 9 (language-aware shared layer, Go byte-identical), or what should change?
