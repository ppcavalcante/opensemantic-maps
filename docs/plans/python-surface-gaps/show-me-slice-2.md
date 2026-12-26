## Delivered

Slice 2 widens the Python surface to the union of 3.10–3.15 on linux, win32 and darwin, and admits private module-level names (C14). It is one commit (C24). `main(argv=None) -> int` and the `Resolver` methods keep their declarations; the new pieces are those 03-program-design.md names, plus the internal helpers `_fold`, `live()` and `read_ids()`.

```diff
 tools/oracle/python/resolve.py
   class Item
+    added: str | None = None            # "3.N", set only by the builder
   Resolver.__init__
+    C14 admitted set (_admitted_private: FuncDef, OverloadedFuncDef, Decorator, Var)
+    C13 second _reexport pass, only for private fullnames the public pass left unmapped
   _public_id: _alias_class -> no private part -> public _reexport -> admitted set -> second pass
   items(): + admitted _x names; + C8 spelling (_pickle.load for pickle.load)

 build/surface_python.py
-  CURRENT = (3, 14); merge(); the removed-module pass
+  VERSIONS = ((3, 10), ..., (3, 15)); DETAIL_VERSION = (3, 14); KEEP_EXEMPT = frozenset()
+  class MergeError(reason, ids)        # two-survivors | chain | tie
+  merge_versions(obs)                  # fold (C18), V(id) (C20), details (C10, C21), aliases (C9)
   main: + --keep PATH; any CompileError exits 1 naming version and platform (C16)
   detail(): C17 order platforms= added= removed= aliases= bases= returns= type=

 Makefile: surface-python passes --keep $(PY_SURFACE)
```

Tests: T47a–d, T48, T49a–c, T50a–c and T51 new; T9, T10, T15 and T46 changed; `test_references_are_items` and `test_keep_listing_no_id_is_refused` added at review. Red before, e.g. T47a `ssl.wrap_socket is not an item`; T50c `lib2to3.fixes.fix_xrange not loaded at 3.12 on darwin` (exit 0, now 1).

Regenerated output, `maps/` unchanged: `coverage/python-api-surface.txt` 22,396 -> 23,134 items (+738, all unreviewed), `rules/python/` (8 files), `tests/python/generated/` (7 files), `coverage/python-coverage.json`.

**Committed ids:** all 22,396 are kept with their details (T50a; QA: 0 gone or changed). 179 gain `removed=3.15`; 1,338 gain an `added=` (3.14 405, 3.11 383, 3.13 292, 3.12 258).

**Deviation from 03-program-design.md (recorded, not re-approved).** `merge_versions` step 3 also passes `bases=`/`returns=`/`type=` through the fold rename (C18(3)). One non-committed line changes, and 0 committed ids; `test_references_are_items` guards it. `merge_versions` also logs its fold counts to stderr (03 says "pure"; C18(5) asks for the counts).

```diff
- asyncio.events.BaseDefaultEventLoopPolicy ... bases=asyncio.events.AbstractEventLoopPolicy
+ asyncio.events.BaseDefaultEventLoopPolicy ... bases=asyncio.AbstractEventLoopPolicy
```

## Proof

```text
(1) make surface-python  -> exit 0, 23134; 18 builds, 57 ids folded (60 links),
                            6 members re-owned; 168.30 s, max RSS 1,653,489,664 B
(2) id count             -> 3
(3) make oracle-test     -> 169 tests, OK (skipped=4); 667.65 s, 696 s (main agent)
                            concurrent peak 3.75 GiB over 5 processes
                            T46: 2723 surface classes checked against mypy, 0 mismatches
                            T50a: 22396 committed ids kept; 179 gain removed=3.15
(4) make generate && make check -> passed=70 failed=0
(5) T52b vs 88fa712      -> allowances: 1 (the C11 pair); part 1 2198 entries, 0 losses;
                            part 2 2439 rule ids, 9514 expected lines, 0 losses
(6) make regress         -> pip 92.3% / 93.2%, borg 93.4% / 91.3%;
                            source-sink 18 / 34, identical to 88fa712's
```

The C11 allowance is `(importlib.resources.abc.Traversable.joinpath, importlib.resources.simple.ResourceContainer)`, as slice 1 predicted. No new `source-sink` hit, so none to read by hand.

**Evidence limit:** the main agent's first `make check` gave `passed=69 failed=1` under load average about 28; the failing pair passed alone and a full rerun gave 70/70. `tools/test-rules.sh` passes no `--timeout 0`. T50c's stderr check cannot fail on its own, and T51 cannot observe C13's order at this pin (mutation red only).

**Reviews:** code review SHIP, then SHIP on the fixes. Adversarial FIX (empty `--keep` and a no-tab `--keep` line, both fixed), then FIX on a record-8 count only, then PASS. QA: VERIFIED on surface `2332bc0c…`.

## Limits

- **Unlinked duplicates:** 14 new ids (`zipfile.CompleteDirs`, `_typeshed.wsgi.*`, `_ctypes._CField`, with members) plus N5 (`asyncio.windows_events.WindowsProactorEventLoopPolicy`). Slice 3 classifies each like its twin.
- **C8's scope:** 228 re-exports inside private modules (3.14 linux) are not recorded as spellings, e.g. `importlib._bootstrap_external.FileFinder`.
- **C20 lineage:** 71 committed ids take their range from lineage, e.g. `typing.Never` has no `added=`. No consumer reads `added=`.
- **`typing._Never`** becomes a spelling of `typing.Never`; the binding is typeshed-only.
- **Cost:** `make oracle-test` is about 11–12 min, over Gate 3's estimate.

## Next

Slice 3 classifies the 611 unreviewed ids whose last part does not start with `_`, including the C11 override `importlib.resources.simple.ResourceContainer.joinpath` and the duplicates above. Slice 4 takes the 127 `_`-named ids. Both counts are below C25's ~2,500 bar.

## Recommendation

Continue. Every committed id stays, existing rules lose nothing but C11's pair, recall and `source-sink` are unchanged, and code review, adversarial and QA all passed. The limits are the ones Gate 3 accepted, and slice 3 handles the duplicates.

Slice 2 complete (completion commit 0a0a955, record-8 correction 7981a56, proof-line commit 7c0ae57; code-review=SHIP, adversarial=PASS, qa=VERIFIED); Gates 1–4 approved; slices 3–5 open.

Sources: evidence/slice-2.md (records 4–10, "Direct witness, main agent", "Reviews and verdicts (main agent)"); evidence/tdd-slice-2.md; git 0a0a955 (diff from 3194cb0); 04-slices.md (Slice 2 row and interfaces, C25); 03-program-design.md (C12–C22); 00-status.md.

Continue to slice 3, or what should change?
