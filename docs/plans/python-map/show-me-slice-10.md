# Slice 10 done: Python rules generate and self-test from a seed map

## Delivered

The Python map exists now. `build/lang/python.py` implements the full `lang/<lang>.py` contract, `maps/python.yaml` seeds it, and `make generate` turns the map into `rules/python/`. No existing signature changed. The only shared files edited are `Makefile` and `tests/tools/test_common.py`, and the Go regress loop now runs over Go maps only.

```diff
+build/lang/python.py   (new, 540 lines) EXT, BASE_SURFACE=None, VIA, VIA_ENUM, WRITE_ROLES, Index, qualifier
+                       matching: C33, C43, C44, C62(1)-(4), C69-C71; one body per (entry, label) (C72)
+                       not_assigned, imports_for, synth, render, by_name, name_hits
+maps/python.yaml       (new, 1,299 lines) 247 entries (267 labels), 850 exclusions
+                       = evidence/entry-set-1.yaml unchanged (242 entries, 850 exclusions; C67) + 5 seed entries
+                       C48 removed `import` from 23 of the 25 FAIL entries (recorded in the header comment)
+tests/python/poi-{sink,source,propagator}.py, poi-source.guard.py, poi-sink.prefix.py  (T7, T8, C59)
+tests/python/shapes/*.py   9 fixtures, `# EXPECT` markers, no `ruleid:` (keeps I5)
+tests/tools/test_lang_python.py (new, 232 lines, 19 tests)    tests/tools/test_common.py (+21)
 Makefile (+5/-2)      GO_MAPS, PY_MAPS picked by `grep -l '^lang: …'`; Go overlay and recall iterate GO_MAPS
 generated             rules/python/ 267 rules: sink 126, source 68, sanitizer 25, propagator 24,
                         crypto 11, config 8, entrypoint 4, guard 1
                       tests/python/generated/ (one file per role)
                       coverage/python-coverage.json 22,396 items: 247 mapped, 850 excluded, 21,299 unreviewed
```

The five seed entries are `builtins.eval` sink/code-eval, `io.RawIOBase.read` source/file-read, `http.client.HTTPResponse.read` source/network, and `sqlite3.Connection.execute` / `sqlite3.Cursor.execute` sink/sql. The 21,299 unreviewed items are expected: they stay unreviewed until their classification slice (13-20).

## Proof

| Promise | Witness | Observed |
|---|---|---|
| Python rules self-test (T6, T7, T8) | `make check` | exit 0; `Ran 143 tests / OK (skipped=84)`; `passed=70 failed=0 no-fixture=0`; every python/poi-* fixture ok (13 runs) |
| Shapes (T35, T36, T39-T42) | red by mutation, then green | e.g. T35 `open_shadow_import.py:6 open: expected NO-MATCH`, T40 `variable.py:9 rmtree: expected MATCH`, T42 `'import builtins' unexpectedly found` -> OK |
| Go rules unchanged | `make generate; git status --short rules/go* tests/go*` | (empty) |
| Go regress (T1-regress) | `make regress` vs `scan-results/regress-before` | `regress.txt`, `regress.err`, 5 x source-sink: DIFF EMPTY; 5 x source-sink-calls reproduced byte-for-byte at PYTHONHASHSEED |

T6's first generated run failed with `missed lines: [1027, 1125]` (`poi-python-source-ipc--asyncio-subprocess-Process-stderr` and 3 more). T7 showed no red, because D1/D2 were red in slice 5. A hand check confirmed that `shutil.rmtree` is the bare `pattern: shutil.rmtree` (C69) and that no rule file contains `import builtins` (C71). Code review took 1 round and said SHIP. Its two MINOR test gaps are now closed: the C44 method-constructor guard (`method_ctor_unguarded.py:5 cursor: expected NO-MATCH`) and the C62(3) literal branch on its own (`builtins_str.py:15 literal: expected MATCH`). Evidence limit: the rework added tests only, and `make check` was re-run after it but `make regress` was not.

## Limits

- **Deviation 1, which needs your attention.** `sqlite3.Connection.execute` and `sqlite3.Cursor.execute` use `via: [ctor, typed, import]`, not the seed list's `[import]`. The reason: `generate.py`:65 strips `import` from the non-first entry of a name group. That would leave `Cursor.execute` with no shape and fail T8. This departs from C67's wording, and a C row should record it at the next Gate 3/4 touch.
- **C48 against C67.** `logging.Logger.info` keeps only `[import]` although it fails C48 (98.2% on pip, 61.5% on borg), so it now has no `ctor` or `typed` shape. `io.BufferedIOBase.read` keeps `[ctor, typed, import]` although its `import` branch fails C48 (25.0% on pip, 14.3% on borg). C67 gives the seed list's `via` precedence. Slice 11/12 recall will show the cost.
- `zipfile.ZipFile.open` stays source/file-read, the label from entry-set-1.yaml (C67), although the seed list puts it under sink. On `asyncio.run(c)` no rule fires, because `asyncio.runners.run` is unreviewed.
- The C62(4) class-object branch is emitted for every member. The generated fixtures therefore hold positives no real code writes; these are harmless. `s: str = "{}"; s.format(x)` also matches the literal branch, and the test expects that.
- The Go regress scan passes `rules/`, which now includes `rules/python/` (about 1.4 MB). The five Go corpora hold 0 `.py` files. `compose.py source-sink-calls` still depends on the hash seed.

## Next

Slice 11: measurement tools speak Python. It covers scanning in file-list mode, feed, recall and floor, each tested on its own.

```text
tools/scan.sh                        SCAN_FILES mode, passes --timeout 0 (C72)            T43
tools/feed.py                        Python branches
tools/recall.py                      C69/C70 forms, #count for all nine categories, exits 2 and 3   T25 extended
tools/gosec_recall.py -> floor.py    rename with flags; one-line shim until slice 12      T27 (fixture part, C58)
docs/TOOLING.md                      documents them
```

Witness: `make unit` prints `OK` for T23, T24, T25, T27 (the fixture part, C58) and T43, and a fresh `make regress` diffed against `scan-results/regress-before/` is empty. Reviews: code-review, security.

## Recommendation

Continue to Slice 11. Python rules generate and self-test, and Go output is byte-identical. The costs of deviation 1 and of the C48-vs-C67 limit can only be measured once recall speaks Python (slices 11/12).

Slice 10 is complete, recorded by router complete-slice. It is committed and pushed on `python-map` as `a398ba5` (slice) and `7bc1155` (proof line). Gates 1-4 are approved; Gates 3 and 4 were re-approved today with the C69-C74 amendment. Slices 1-10 are done and 11-21 are open.

Sources: evidence/slice-10.md (diff summary, witness, tdd lines, review, "Differs from the design", limits); 00-status.md (slice 10 proof line); 04-slices.md (Slice 10 and 11 rows, `### Slice 10 interfaces`, `### Slice 11 interfaces`, C67, C74).

Continue to Slice 11 (measurement tools speak Python), or what should change?
