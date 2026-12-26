# Slice 2: the 3.10–3.15 union and C14's private names

Subject: HEAD 3194cb0 plus this slice's uncommitted changes, branch
`python-bundled-crosscheck`, 2026-09-28. Engine: `../opengrep/bin/opengrep`
(1.30.0, 43622ac0b), resolved by `tools/_common.sh`. mypy 2.3.1 in
`.venv-oracle`. Baseline: 88fa712 (its surface equals HEAD's before this slice:
`git show 88fa712:coverage/python-api-surface.txt | cmp - coverage/python-api-surface.txt`
gave no output before the regeneration).

## Diff summary

- `tools/oracle/python/resolve.py` (614 lines, sha256 `452f1e6d…`):
  - `Item.added: str | None = None`, the last field.
  - `Resolver.__init__` builds C14's admitted set and C13's second `_reexport`
    pass after the public passes, which are unchanged. The admitted set holds
    the fullnames of `_x` names defined in place in a public module. The second
    pass maps a private fullname that the public passes left unmapped to its
    first `_`-named spelling, public modules in (dots, name) order and names
    sorted. Both are recognised by node type only (`_admitted_private`:
    `FuncDef`, `OverloadedFuncDef`, `Decorator`, `Var`, one leading
    underscore). There are 0 `__x` non-dunder function or variable names at
    3.14, measured.
  - `_public_id` looks up, in order: `_alias_class`; the fullname when no part
    is private; the public `_reexport`; the admitted set; the second pass.
  - `items()` admits an admitted `_x` name whatever `module_public` says
    (C7(5)). It adds C8's spelling: the definition's fullname when its module
    is private (`_pickle.load` for `pickle.load`).
- `build/surface_python.py` (338 lines, sha256 `03e68539…`):
  - `VERSIONS`, `DETAIL_VERSION = (3, 14)`, `KEEP_EXEMPT = frozenset()`;
    `MergeError(reason, ids)` and `merge_versions(obs)`, whose step `_fold`
    raises `two-survivors`, `chain` or `tie`; `live()`, `read_ids()`; `main`
    with `--previous` and `--keep`.
  - `detail()` writes the fields in C17's order.
  - `CURRENT`, `merge` and the removed-module pass are deleted.
  - Any `CompileError` exits 1 and names the version and platform (C16). Every
    failure path returns before stdout is written.
- `tools/oracle/python/oracle.py`: docstring only (the `private-name`
  examples). `os._exit` is now an item, so the module-level example is
  `_thread.start_new_thread`.
- `Makefile`: `surface-python` passes `--keep $(PY_SURFACE)`, and the comment
  above it describes the version union.
- `tests/tools/test_surface.py`:
  - new: T47a–d, T48, T49a, T49b, T49c (7 cases), T50a, T50b, T50c;
  - T9's setup runs four builders in parallel: `--previous` (the output
    tests), plus `--keep B`, the `gone.away` `--previous` fixture, and a
    `--keep` file with a missing id;
  - `baseline()` reads B with `git show 88fa712:…`.
- `tests/tools/test_resolve.py`: T46 per C15 (each build records only its
  classes' `bases=` orders, and the expected order comes from the detail
  version's builds); new T51.
- `tests/tools/test_oracle.py`: T15. Line 12 stays `#count private-name`; line
  13 is the new test `test_admitted_private_module_name_is_a_site`.
- Regenerated with `maps/` unchanged (`git diff --quiet -- maps/` holds):
  - `coverage/python-api-surface.txt`: 23,134 items (22,396 + 738), sha256
    `52cb51c9…`;
  - `rules/python/` (8 files), `tests/python/generated/` (7 files) and
    `coverage/python-coverage.json`.

## C22's first step (before any test was made green)

`.venv-oracle/bin/python build/surface_python.py --previous coverage/python-api-surface.txt --keep coverage/python-api-surface.txt > /tmp/sg2/surface.txt`:
exit 0, 200.5 s, max RSS 1,650,737,152 bytes. No committed id went missing and
no `MergeError` was raised, so the stop rule did not fire. The builder logged:

```
surface_python: merge: 57 ids folded into another (60 links), 6 members re-owned, 9 aliases dropped as item ids (C9), kind differs across platforms: 3
surface_python: 23134 items (linux 22236, win32 21257, darwin 21590); added= 1693, removed= 3344
surface_python: not items: none
```

Compared with the Gate 3 measurement (59 links, 56 folds, 6 re-owned, all
without C8/C14), the extra link and fold is C8's
`importlib.metadata.SimplePath`, which folds into
`importlib.metadata._meta.SimplePath` (T49a).

## Witness (1): `/usr/bin/time -l make surface-python`

exit 0. It printed `23134`. Wall 230.07 s (user 167.05 s, sys 8.52 s). Maximum
resident set size 1,657,667,584 bytes (1.54 GiB). That is the builder child;
the `peak memory footprint` line (1,589,952) is `make`'s own. The log lines
are the same three as above. The result is byte-identical (`cmp`) to the C22
scratch run.

## Witness (2): id count

`cut -f1 coverage/python-api-surface.txt | grep -cxE 'ssl\.wrap_socket|ssl\._create_unverified_context|urllib\.request\.URLopener'`
→ `3`.

## Witness (3): `/usr/bin/time -p make oracle-test`

exit 0. `Ran 167 tests in 731.894s`, `OK (skipped=4)`; `real 756.74`,
`user 1152.24`, `sys 147.94`.

The 4 skips predate this slice: `test_common`, `test_lang_python` and
`test_validate` need PyYAML and run under `make unit`, and
`test_name_that_is_not_utf8_is_refused` is skipped on APFS.

Printed by the tests:

```
T46: 2723 surface classes checked against mypy, 0 mismatches, 0 not found in any build: []
T50a: 22396 committed ids kept; 179 gain removed=3.15
```

## Witness (4): `make generate && make check`

Both exit 0, 1,442 s wall for the two together.

- `validate.py`: every map `ok (0 errors)`.
- `generate.py --check`: `generated output matches maps/`.
- `maps/python.yaml: 2439 rules in 8 role files; 8 fixture files`.
- `coverage/python-coverage.json: 23134 symbols — mapped 2198, excluded 20198, unreviewed 738 (96.81% reviewed); packages done 525/656`.
- `T44: 0 of 2723 surface classes use the MRO fallback: []`.
- Rule tests: `--- passed=70 failed=0 no-fixture=0 ---`.

## Witness (5): T52b, `rule-superset.py` against 88fa712

The slice 1 command block, run as written. exit 0, 202 s:

```
allowances: 1
  ('importlib.resources.abc.Traversable.joinpath', 'importlib.resources.simple.ResourceContainer')
part 1: 2198 entries compared (1336 member, 862 module-level; 0 not in the old surface); 0 losses
  excuse poi-python-propagator-concat--importlib-resources-abc-Traversable-joinpath: .files, importlib.resources.simple.ResourceContainer, importlib.resources.simple.ResourceHandle.parent, importlib.resources.simple.TraversableReader.files, importlib.simple.ResourceContainer, importlib.simple.ResourceHandle.parent, importlib.simple.TraversableReader.files
part 2: 8 rule files, 13 fixtures scanned (8 generated, 5 hand), 2439 rule ids with 9514 expected lines; 0 losses
```

Every allowance and excuse name it printed:
- Allowance: `(importlib.resources.abc.Traversable.joinpath, importlib.resources.simple.ResourceContainer)`, the C11 case. There is no other allowance.
- Excuse names, all for rule
  `poi-python-propagator-concat--importlib-resources-abc-Traversable-joinpath`:
  - `.files`;
  - `importlib.resources.simple.ResourceContainer`;
  - `importlib.resources.simple.ResourceHandle.parent`;
  - `importlib.resources.simple.TraversableReader.files`;
  - `importlib.simple.ResourceContainer`;
  - `importlib.simple.ResourceHandle.parent`;
  - `importlib.simple.TraversableReader.files`.

## Witness (6): `make regress`

exit 0, 611 s. Python corpora (the map alone, oracle at 3.14):

```
== pip
    1339 findings, 0 errors
    map      TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1357, over-match 92 -> precision 93.2%; function values (invisible to patterns) 16; counted any=740 unchecked=0 not-in-surface=0 shadowed=0 removed-module=17 dunder=64 private-name=12 ambiguous=0 refused-path=0
nosec-reviewed lines covered: 0/0 (no markers in scope)
18 functions (source-sink; 530 functions with points)
== borg
    1414 findings, 0 errors
    map      TOTAL oracle sites 1358, found 1268 -> recall 93.4%; points 1420, over-match 123 -> precision 91.3%; function values (invisible to patterns) 6; counted any=2743 unchecked=0 not-in-surface=0 shadowed=0 removed-module=0 dunder=37 private-name=0 ambiguous=0 refused-path=0
nosec-reviewed lines covered: 15/28 (54%)
34 functions (source-sink; 479 functions with points)
```

Recall is ≥ 90.0% on both (C27). These are the recorded baselines (92.3% /
93.2%, 93.4% / 91.3%; 18 and 34 `source-sink` functions).

The Go corpora are unchanged from `docs/BASELINES.md`, for example caddy at
93.9% with the map alone and 97.6% with the overlay. Their full lines are in
the run log.

**New `source-sink` functions: none.**
- **Method.** pip and borg were rescanned with 88fa712's rules
  (`git archive 88fa712 rules/python`; HEAD's committed `rules/python`,
  `maps/python.yaml` and `tests/python` equal 88fa712's), over the same
  `.files` lists, then `feed.py` and `compose.py source-sink` were run.
- **Result.** The two `source-sink` lists are identical: pip 100 lines /
  18 functions, borg 191 lines / 34 functions (`diff` empty). The point
  records compared as sets are identical once the rule-hash `id` is left out:
  pip 1,330 = 1,330, borg 1,393 = 1,393, 0 only-old and 0 only-new. So there
  is no new hit to read by hand.
- **The oracle's change.** Its rows differ from the Sep 26 run in two borg
  rows only: `os._exit call src/borg/helpers/process.py 54` and `… 60`. These
  were `#count private-name` before (borg `private-name` 2 → 0). They are not
  scored, since `os._exit` has no map decision until slice 4; pip's rows are
  unchanged.

## Recorded, not checked

- **N5:**
  `grep 'asyncio\.WindowsProactorEventLoopPolicy' coverage/python-api-surface.txt`
  finds two lines:
  ```
  asyncio.DefaultEventLoopPolicy	class	mypy2.3.1	-	platforms=linux,win32,darwin;aliases=asyncio.WindowsProactorEventLoopPolicy,asyncio.unix_events.DefaultEventLoopPolicy,asyncio.windows_events.DefaultEventLoopPolicy;bases=asyncio.AbstractEventLoopPolicy
  asyncio.windows_events.WindowsProactorEventLoopPolicy	class	mypy2.3.1	-	platforms=win32;removed=3.14;aliases=asyncio.WindowsProactorEventLoopPolicy;bases=asyncio.events.BaseDefaultEventLoopPolicy
  ```
  - So the spelling `asyncio.WindowsProactorEventLoopPolicy` is an alias of
    two items: the unlinked duplicate Gate 3 predicted.
  - Its members `asyncio.windows_events.WindowsProactorEventLoopPolicy.get_child_watcher`
    and `.set_child_watcher` are items (`platforms=win32;removed=3.14`).
  - Spellings on more than one item: 7 now, 6 at 88fa712. This is the one new
    one; the other 6 are `os.path.*`/`os.altsep` and
    `asyncio.EventLoop`/`SelectorEventLoop`.
- **C25 counts** (`coverage.py --list unreviewed`):
  - last part does not start with `_`: **611** (slice 3);
  - last part starts with `_`: **127** (slice 4).
  - Both are below the ~2,500 bar.
  - The 738 new ids are 337 with `added=3.15`, 274 with `removed=` and 127
    whose last part starts with `_`. At 3.14 linux, C14 admits 111 of them:
    103 defined in place and 8 imported (`asyncio._enter_task` and 5 more
    `_asyncio` functions, `ssl._DEFAULT_CIPHERS`, `ssl._OPENSSL_API_VERSION`).
- **`removed=3.15`:** `grep -c 'removed=3\.15'` → **179**. That is probe-1's
  189 ids absent at 3.15, less C9's 10. T50a checked that none of them is an
  item or an alias in fresh 3.15 builds on all three platforms.
- **Builder counts:** 57 ids folded (60 links); 6 members re-owned; 9 aliases
  dropped because they equal an item id (C9); `kind differs across platforms: 3`
  counts 3 platform comparisons over 2 ids, `ntpath.realpath` and
  `tempfile.TemporaryFile`, not 3 ids (corrected at review round 1; see there).
  Both keep their 88fa712 kind, `function`.
- **Private-module spellings (C8):** 1,314 at 3.14 linux (Gate 2 estimated
  about 1,306). There are 1,490 in the merged surface; 88fa712 had 0.
  1,459 committed ids gain at least one alias.
- **Wall times and memory:**
  - `make surface-python`: 230.07 s, max RSS 1,657,667,584 bytes. The C22
    scratch run took 200.5 s at 1,650,737,152 bytes; Gate 3 estimated about
    150 s and about 250 MB per build.
  - `make oracle-test`: 756.74 s. Gate 3 estimated today's 243.9 s plus 3–5
    min; it is higher because T9 runs four builders in parallel, T46 runs 18
    builds in-process, and T50a runs 3 more at 3.15.

## Findings for review

1. **A new id's `bases=` names a folded id.** Fixed at review round 1 (see
   there); kept here as first reported.
   `asyncio.events.BaseDefaultEventLoopPolicy` (new, 3.10–3.13,
   `removed=3.14`) has `bases=asyncio.events.AbstractEventLoopPolicy`, which
   C18 folds into `asyncio.AbstractEventLoopPolicy`.
   - Its details come from 3.13, where that spelling was the item.
     `merge_versions` step 3 (03-program-design.md) takes details as the builds
     give them and does not rewrite references through the fold, so the code
     follows it.
   - It is the only reference in the surface to a non-item id: 88fa712 had 0,
     measured over every `bases=`/`returns=`/`type=`. No committed id is
     affected, and `make check` passes.
   - Effect: `Index` does not see this class as a subclass of
     `asyncio.AbstractEventLoopPolicy`, so a map entry on that class's members
     would not reach this removed class as a receiver. Rewriting references
     through the fold would be a design change (Gate 3's call).
2. **`merge_versions` writes its counts to stderr.** 03 lists it as
   "Effects: none; pure", but C18(5) says the fold counts are logged, and only
   `merge_versions` knows them. It logs one line and changes nothing else.
3. **C20's detail version.** Where an id's newest present version is one in
   which it is only a spelling, the code takes details from the newest version
   in which it is an item. Measured on the 18 builds: 0 ids are in that case,
   so this has no effect today.
4. **T51 does not discriminate C13's order at this pin.** No stdlib binding
   makes the order observable: on linux, win32 and darwin at 3.14, no
   `_`-named binding spells a private definition that the public pass also
   maps. Its red is a mutation red. The C9 backstop (T50a) holds.

## Review round 1 (code review SHIP, adversarial FIX)

### Fixes

1. **References pass through the fold (code review F1).**
   - **Change.** `merge_versions` step 3 now passes `bases=`, `returns=` and
     `type=` through the fold's `rename()`. Repeats are dropped, and so is a
     reference equal to the id itself. `bases=` keeps its declaration order;
     `returns=`/`type=` stay sorted, which is their order.
   - **Deviation.** This extends 03's step 3 wording. It follows C18(3): a
     folded X is a spelling of its survivor Y.
   - **Effect on the surface.** One line differs from the first round's
     surface (`diff`):
     `asyncio.events.BaseDefaultEventLoopPolicy … bases=asyncio.events.AbstractEventLoopPolicy`
     → `bases=asyncio.AbstractEventLoopPolicy`.
   - **Effect on `Index`.** `lang.python.Index.subclasses("asyncio.AbstractEventLoopPolicy")`
     now includes `asyncio.events.BaseDefaultEventLoopPolicy` and
     `asyncio.windows_events.WindowsProactorEventLoopPolicy`.
   - **Rules.** No rule changes, since `maps/python.yaml` L3390–3393 exclude
     those members, and `make check`'s drift check passes.
   - **Committed ids.** T50a still passes, so no committed id's details
     changed.
   - **Tests.**
     - New whole-output test `test_references_are_items`, next to T49b. Its
       red: the one dangling `bases=` above.
     - T46's `expected()` goes through the same fold. T46 derives the fold
       from the output: an alias that some build produced as an item is a
       folded id.
2. **An empty `--keep` is refused (code review convention finding; adversarial
   A3).** `main` exits 1 with `surface_python: --keep: <path> lists no id`
   before any build, and stdout stays empty. Test:
   `test_keep_listing_no_id_is_refused`, with a header-only file.
3. **A `--keep` line with no tab (adversarial A3).** `read_ids` strips `\r\n`
   before splitting. Test: T50b's keep file has `posixpath.join` alone on its
   line, and the test asserts `are not items: gone.away\n` and no
   `posixpath.join`.

The reviewer's reproducers (`/tmp/adv2/test_adv2.py`), run before the fix,
failed A3's two cases, as quoted above. They also failed A1 and A2, which are
recorded below and not changed.

### Records

4. **Peak memory of `make oracle-test`** (`/usr/bin/time -l make oracle-test`,
   exit 0):
   - `Ran 169 tests in 644.411s`, `OK (skipped=4)`; `667.65 real`.
   - `maximum resident set size 2291318784` (2.13 GiB). On macOS this is the
     largest single process that `make` waited on, not the sum over processes
     running at once.
   - Concurrent peak: sampling every 2 s the summed RSS of the test runner
     and the builder subprocesses (`ps -axo rss=,command=`) gave a peak of
     3,927,840 KB (3.75 GiB) over 5 processes. That is the runner plus
     `Surface.setUpClass`'s 4 builders, each up to about 1.65 GB.
   - The machine has 32 GB, 10 cores.
5. **T51 limitation (code review F2).**
   - At this pin no binding makes C13's order observable. On linux, win32
     and darwin at 3.14, no `_`-named binding in a public module spells a
     private definition that the public pass also maps.
   - So C13 is guarded by inspection (the two passes in `Resolver.__init__`
     and the lookup order in `_public_id`) and by T50a (every committed id
     keeps its id). T51's red is a mutation red.
6. **Known duplicate objects (adversarial F1).** Accepted under Gate 3 Least
   confident 2, like N5; slice 3 classifies each id like its twin.
   - Fourteen new ids across three objects, measured with `grep` on the
     regenerated surface:
     - `zipfile.CompleteDirs`, `.make`, `.resolve_dir` (`removed=3.12`) ↔
       `zipfile._path.CompleteDirs` (`added=3.12`). At 3.12+,
       `zipfile/__init__.pyi` L330 binds
       `from zipfile._path import CompleteDirs as CompleteDirs`, but
       `__all__` (L11–26) does not list it, so it is not a recorded spelling.
     - `_typeshed.wsgi.ErrorStream`, `.InputStream` and their 6 members
       (`removed=3.11`) ↔ `wsgiref.types.*` (`added=3.11`). From 3.11,
       `_typeshed/wsgi.pyi` does `from wsgiref.types import *`, a re-export
       inside a private module, which the walk does not read.
     - `_ctypes._CField`, `.offset`, `.size` (`removed=3.14`) ↔
       `_ctypes.CField` (`added=3.14`). At 3.14, `_ctypes.pyi` L225 binds
       `_CField = CField`, a private type alias, which is not a spelling.
   - Plus N5: `asyncio.windows_events.WindowsProactorEventLoopPolicy` and its
     2 members ↔ `asyncio.DefaultEventLoopPolicy`.
   - In each case C18 sees no link, because no build lists one id among the
     other's spellings.
7. **C8's scope (adversarial F2).**
   - 03's resolve.py section records only a module-level item's defining
     fullname as its private-module alias, and the code follows it.
   - Re-export bindings inside private modules are not recorded as
     spellings: 228 at 3.14 linux, by the reviewer's reproducer (A2,
     `228 != 0 : 228 unrecorded`); e.g. `importlib._bootstrap_external.FileFinder`.
   - This is a known limit, not changed in this slice.
8. **C20 lineage ranges (adversarial F3).** This is by design (C20), and no
   consumer reads `added=`.
   - **Measured.** Recomputed from the 18 builds' observations (the saved
     `/tmp/sg2/obs.pkl`): 84 output ids have an `added=`/`removed=` that
     differs from the range of the versions in which that id itself is an
     item. They break down as 84 = 71 whose range comes from lineage + 7
     explained by the id's own spellings + 6 re-owned `child_watcher`
     members (never an item under their own id). The adversarial rerun
     reconciled these counts (`/tmp/adv3/ranges3.py`).
   - **Committed ids.** All 71 lineage ids are committed (in 88fa712's
     surface).
     - 64 lack the `added=` their own history would give, e.g. `typing.Never`
       (an item only from 3.11) and `typing.TypeVar.has_default` (an item at
       3.13–3.15; its folded lineage `typing_extensions.TypeVar` is older).
     - 7 lack `removed=3.15`: `typing_extensions.TypeVarTuple.evaluate_default`,
       `typing_extensions.TypeVarTuple.has_default` and five
       `importlib.metadata._meta.SimplePath.*` members.
     - `evaluate_default`'s `added=3.14` is its own; only its missing
       `removed=3.15` comes from lineage.
   - **The six committed `added=3.14` members.**
     `asyncio.DefaultEventLoopPolicy.{get,new,set}_event_loop` and
     `asyncio.WindowsSelectorEventLoopPolicy.{get,new,set}_event_loop` gain
     `added=3.14` from their own item versions, not from a lineage. Before
     3.14 these methods were items on the public base
     `asyncio.events.BaseDefaultEventLoopPolicy`, which became private at
     3.14, so from 3.14 the subclass exposes them.
   - 405 committed ids carry `added=3.14`; 1,338 of the 88fa712 ids carry an `added=` of any version (3.14 405, 3.11 383, 3.13 292, 3.12 258; counted by code review round 2).
9. **`typing._Never` becomes a spelling of `typing.Never`**
   (`aliases=typing._Never,typing_extensions.Never`). The binding is
   typeshed-only: `typing.pyi` L24
   `from typing_extensions import Never as _Never`. This is the imported
   private-name case Gate 3 Least confident 1 names.
10. **`kind differs across platforms: 3`, corrected.** It counts 3 platform
    comparisons over 2 ids at their detail version (3.14).
    - `ntpath.realpath`: a variable on linux and darwin, a function on
      win32, so 2 comparisons.
    - `tempfile.TemporaryFile`: 1 comparison.
    - Both keep their 88fa712 kind, `function` (callable wins).

### Witness rerun

1. **`/usr/bin/time -l make surface-python`:** exit 0, `23134`, 168.30 s wall,
   max RSS 1,653,489,664 bytes. The log lines are the same as before
   (`merge: 57 ids folded into another (60 links), 6 members re-owned, 9 aliases dropped as item ids (C9), kind differs across platforms: 3`).
   The output differs from the first round's in exactly the one `bases=` line
   above.
2. **Id count:** `3`.
3. **`/usr/bin/time -l make oracle-test`:** exit 0, 169 tests, `OK (skipped=4)`
   (the same 4 skips as before), 667.65 s. It printed
   `T46: 2723 surface classes checked against mypy, 0 mismatches, 0 not found in any build: []`
   and `T50a: 22396 committed ids kept; 179 gain removed=3.15`. Memory is in
   record 4.
4. **`make generate && make check`:** both exit 0, 1,352 s.
   `generated output matches maps/`, `coverage/python-coverage.json matches maps/`,
   `23134 symbols — mapped 2198, excluded 20198, unreviewed 738`,
   `T44: 0 of 2723 surface classes use the MRO fallback: []`,
   `--- passed=70 failed=0 no-fixture=0 ---`. `maps/` is unchanged.
5. **T52b:** exit 0, 192 s. The output is identical to the first round:
   `allowances: 1`,
   `('importlib.resources.abc.Traversable.joinpath', 'importlib.resources.simple.ResourceContainer')`,
   part 1 `2198 entries compared …; 0 losses`, part 2
   `… 2439 rule ids with 9514 expected lines; 0 losses`, with the same 7
   excuse names.
6. **`make regress`:** exit 0, 499 s.
   - pip: `TOTAL oracle sites 1339, found 1236 -> recall 92.3%; … precision 93.2%`,
     18 source-sink functions.
   - borg: `TOTAL oracle sites 1358, found 1268 -> recall 93.4%; … precision 91.3%`,
     34 functions.
   - **Against 88fa712's `source-sink`** (the round-0 scan with
     `git archive 88fa712 rules/python`, still valid since HEAD's
     `rules/python` equals 88fa712's): the lists are identical (pip 100
     lines, borg 191), and so are the point records without `id` (pip 1,330,
     borg 1,393; 0 only-old, 0 only-new). The same `.files` lists were used.
     No new hit to read by hand.

### File hashes after round 1 (sha256)

- `build/surface_python.py` (348 lines) `40f46fe8cd7adc7f40c6346929d4a4e4bb8ebf5374bdb59d455a7569c461afbe`
- `tools/oracle/python/resolve.py` `452f1e6d49810ae3ae0c1a599c118637f559e234b69793431c8084f6c948e1ed` (unchanged in round 1)
- `coverage/python-api-surface.txt` `2332bc0cb81a9ca063defbe5f6c7b80ffdb8cb06a4bd18af32c9e144c8e89434`
- `tests/tools/test_surface.py` `5ba5f6efd270c7641769418f948461ea8beb99b052863c40481be5c08916cd2c`
- `tests/tools/test_resolve.py` `3b9b051af8a915d069aeb175664d43264c8ea7d241486607d6ded4d480ebe2e8`
- `tests/tools/test_oracle.py` `6a54f62b8a760615a29d561687e8c81a7241972c518f2b265f764e64ed35ab40`
- `tools/oracle/python/oracle.py` `dd70b606f9b5b0958afa874923e533589eed1e9f31c0266db6f6ebfa4132f5dd`
- `Makefile` `f96ca745b346887c6c2ceec1948fa291fe617105146ec7492f340d6793a02034`
- `coverage/python-coverage.json` `0be3330dc52c08f5872317c3208e3f589d20d645ef49150744f4349574c7697b`

## Direct witness, main agent (after review round 1 fixes)

Run by the main agent on the post-fix tree (surface sha256 `2332bc0c…`), with `/tmp/sg2-witness.sh`:
- **(1) `make surface-python`:** exit 0, byte-identical to Engineering's output.
- **(2) Id count:** 3.
- **(3) `make oracle-test`:** 169 tests OK (4 skipped), 696 s.
- **(4) `make generate`:** exit 0.
  - **First `make check`: exit 2, passed=69 failed=1.** `generated/poi-source/01.py` reported "rule id mismatch": `…importlib-metadata-Distribution-metadata` and `…urllib-error-HTTPError-fp` matched nothing, 151 s into the run. The load average was about 28.
  - Rerun of that pair alone (`opengrep scan --test --config rules/python/poi-source.yaml tests/python/generated/poi-source/01.py`): `654/654: ✓ All tests passed`, 51.6 s.
  - Full `make check` rerun: exit 0, `passed=70 failed=0`, with a load average of about 17.
  - Reading: under heavy load, two rules hit the engine's per-rule time limit in `--test` mode. `tools/test-rules.sh` does not pass `--timeout 0`. The rules are unchanged by this fix round, and they passed in Engineering's runs and in the rerun. This is the same load sensitivity as python-map Known limit (g); nothing in this slice caused it.
- **(5) T52b:** exit 0, `allowances: 1` (the C11 case), 0 losses in Part 1 (2,198 entries) and Part 2 (9,514 lines).
- **(6) `make regress`:** exit 0. pip 92.3% / 93.2%; borg 93.4% / 91.3%. `source-sink` pip 18 and borg 34 functions, the same as 88fa712, so there are no new hits to read.

## Reviews and verdicts (main agent)

- **Code review, round 1:** SHIP, with MINOR findings: the folded-id `bases=`, T51's limit, `make oracle-test` memory not measured, and empty `--keep`.
- **Adversarial:** FIX. Findings: 14 duplicate ids (accepted limit), C8 scope (accepted), lineage ranges (accepted), empty `--keep` (fixed), and a no-tab `--keep` line (fixed).
- **Adversarial rerun:** FIX on 0a0a955 (record 8 misstated the lineage count; code held), then PASS after record 8 was corrected (84 = 71 lineage + 7 own spellings + 6 re-owned).
- **Code review, round 2 (targeted):** SHIP. Every fix is RESOLVED and the limits are recorded. The one new MINOR finding, the `added=` count at record 8, has been corrected.
- **QA (`sf-verification`):** VERIFIED on surface `2332bc0c…`, `surface_python.py` `40f46fe8…` and `resolve.py` `452f1e6d…`.
  - 0 of the 88fa712 ids are gone or have changed details.
  - T52b, rerun: 1 allowance, 0 losses.
  - Interfaces, the tests T9–T51 and the file scope match 03 and 04. The accepted limits fall within Gate 3's approval.
- **Deviation from 03** (recorded, not re-approved): `merge_versions` step 3 also passes `bases=`/`returns=`/`type=` through the fold rename (following C18(3)). It changes one non-committed line and 0 committed ids, and is tested by `test_references_are_items`.
- **Known test weaknesses, carried without another round** (bounded to two review rounds):
  - T50c's check that stderr names 3.12 and win32 cannot fail on its own, because earlier log lines already contain both strings. QA's probe confirms the behaviour itself.
  - T51 cannot observe C13's order at this pin.
- **Stale values:** L28 (`03e68539…`) and L55 (`52cb51c9…`) are pre-round-1 hashes. The current values are in the round-1 table and in this section.
- **Flaky `make check` under load:** `tools/test-rules.sh` passes no `--timeout 0` (see "Direct witness, main agent").
