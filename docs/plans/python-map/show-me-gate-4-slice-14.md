## What problem do we have?

Slice 13 found two C44 precision problems. First, base-class over-reach: the `ctor`/`typed` receivers of `T.m` include subclasses that override `m`, so `io.IOBase.read` fires on every `open(p).read()` (pip +35, borg +59 over-match). Second, method-constructor branches are name-only: `console = console.copy()` on a dict matched `pathlib.Path.copy` and invented a source-sink function in pip. Gate 3 approved the fix, C75–C76, on 2026-09-25. C75 changes `tools/oracle/python/resolve.py` and regenerates `coverage/python-api-surface.txt`. Both files are outside C54's file list for classification slices, so the fix needs a slice of its own (C77).

## How will we solve it?

Insert slice 14 before the next classification slice, and renumber the old slices 14–21 as 15–22. Slices 1–13 stay done.

| Slice | Outcome | APIs used or changed | Witness | Temporary limit |
|---|---|---|---|---|
| 14 (new) | C44 amendment built; pip and borg re-measured | `resolve.py` `_bases` keeps declaration order (C75); `Index.mro(S)`, `Index.receivers(T, m)`, `Index.ctors(T, m)`, `Index.typed_holders(T, m)`; `pattern-not-inside: $X = $R.n(...)` on each method-constructor assignment branch (C76) | T46; T44, T45, updated T8; re-measure against a saved HEAD baseline | `scan-results/slice14-before/` and `probe6/`, removed at the end, never committed |
| 15–21 | Classification: networking and mail; async; data formats; code loading and crypto; `encodings`; UI and media; the remaining 76 modules | as slice 13 | as slice 13, plus scan wall time | none |
| 22 | Complete: 0 unreviewed, recall at least 90% on pip and borg | unchanged; `Uses: slices 1–21.` | T28, T29, T32 | none |

Slice 14's files, compared with slice 13's:

```diff
-maps/python.yaml
-docs/plans/python-map/00-status.md   # C54 notes
+tools/oracle/python/resolve.py       # _bases: declaration order, builtins.object omitted
+tests/tools/test_resolve.py          # T46
+coverage/python-api-surface.txt      # regenerated; only the order inside bases= changes
 build/lang/python.py                 # Index.mro, receivers, ctors(T, m), typed_holders(T, m); C76 clause
 tests/tools/test_lang_python.py      # T44, T45
+tests/python/shapes/*.py             # new: override.py, method_ctor_self.py
 tests/python/poi-*.py                # annotation removals only (below)
 rules/python/  tests/python/generated/  coverage/python-coverage.json   # regenerated
```

The annotations removed from the hand fixtures are exactly those in `evidence/probe-6/results/v1s/fixture_diff.txt`: `io-IOBase-read` and `io-RawIOBase-read` on L19, 25, 31, 36 and 52, and `io-IOBase-read` and `typing-IO-read` on L44. The `fixtures_12.diff` list is not used, because it belongs to the rejected v12 variant. Slice 14 is reviewed by code-review.

When renumbering, every forward reference is updated (C50, C54, C67, C68, C74, and slice 22's `Uses`). The historical reopening sections keep their numbers. C54 fixes are now carried to slice 22.

## How will we confirm it is solved?

All of these checks are planned. None has run yet.

- surface order -> `diff` of the HEAD and regenerated surfaces, with `bases=` masked by `sed`, prints nothing; `bases=` equals mypy's `TypeInfo.bases` for every surface class; `http.server.ThreadingHTTPServer` has `bases=socketserver.ThreadingMixIn,http.server.HTTPServer`; 0 mismatches -> `make surface-python`, T46 in `make oracle-test`
- override-aware receivers -> `io.IOBase.read` no longer matches `open(p).read()`, while `io.TextIOBase.read` still does; the number of MRO-fallback classes is printed and each one listed (expected 0) -> T44 in `make unit`
- self-assignment -> `console = console.copy()` and `url = url.replace(a, b)` do not match; `c = db.cursor()` followed by `c.execute(q)` still matches -> T45
- `open(p).read()` -> `io.TextIOBase.read`, `io.BufferedIOBase.read` and `io.FileIO.read`, not `io.RawIOBase.read` -> updated T8 in `make check`
- no recall lost -> `make regress`: found not lower than 1236 / 1273 and precision not lower than 91.1% / 85.3%; `BASE=before .venv/bin/python probe6/compare.py after` reports `lost true sites: 0` for pip and borg; a per-entry recall comparison is recorded
- invented sink gone -> the pip `wheel.py:274` `pathlib.Path.copy` point is gone; new source-sink hits are read by hand
- cost -> the pip and borg scan wall time is recorded against `SCAN_SECONDS` (1800)

What probe-6 measured under the old sorted `bases=` (v1+2s): over-match fell from 123 to 90 on pip and from 224 to 164 on borg, and found stayed at 1236 and 1273.

Recommendation: Approve. C54 allows the resolver and the surface to change only in a slice of their own, and slice 14 is that slice. It carries exactly the approved design's files and tests. Gate QA round 2 is READY, and all five round-1 findings are resolved. `sf-red-team` was not triggered, because red-team-3d already challenged C75–C76 and threat-model-3c modelled them.

Limits:
- Gate QA note: the per-class `bases=` set comparison is a scratch check with no command. T46, which has a command, is the stronger check.
- Gate QA note: the changed T8 case is checked by `test-rules.sh` under `make check`, not by `make unit` as the witness wording says. The witness runs both.
- Gate QA note: T44's fallback count is "expected 0". C75 allows a reported fallback, so a non-zero count would be recorded, not treated as a failure.
- Gate QA did not execute any witness command. The claims that they fail today and that they can be run rest on reading the source.
- probe-6 ran on the sorted `bases=`. red-team-3d estimates that about 30 unmapped members, and no mapped member, change their receiver set under declaration order. Slice 14 re-measures this.
- The C76 remaining limit: a name-only constructor still binds an unrelated receiver when the use comes after the assignment (pip `locations/__init__.py:96`).

Gates 1–3 are approved (Gate 3 re-approved 2026-09-25). Gate 4 was reopened after slice 13, and Gate QA is READY (round 2). This revision adds a slice and changes exact files, so it went through the full Gate 4 cycle; the "light Gate 4 routing" agreement does not apply. Slices 1–13 are done and 14–22 are pending. After approval, the next slice is 14.

Sources: `04-slices.md` (C77, rows 14–22, § Slice 14 interfaces, § Reopening after slice 13); `03-program-design.md` (C75, C76, T8, T44–T46); `evidence/probe-6.md` (§ Addendum: v1+2s); `gate-4-qa.md`; `00-status.md` (slice checklist, notes)

Approve Gate 4, or what should change?
