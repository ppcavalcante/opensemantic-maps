# Red Team 1: Gate 2 architecture (2026-09-27)

Reviewer: `sf-red-team`, run independently on `02-architecture.md` (sha256 655e6071…) with `01-product.md` (345a7519…).

**Verdict: NEEDS REVISION.**

The reviewer's measurements are Structural-tier: linux builds of 3.10, 3.12 and 3.15 through the unchanged `surface_python.build_items`, plus probe-1's JSON. Its code reading is Manual-tier, because SMTC is degraded (see repository-structure.md). Its scripts were written to `/tmp/rt-probe/` and are not kept.

## Findings

1. **BLOCKER: ids that become aliases or gain a public name at 3.15 break C7.1 or C7.3.**
   - Several committed ids change at 3.15:
     - `typing_extensions.TypeVarTuple` (and its members `.evaluate_default` and `.has_default`) becomes an alias of `typing.TypeVarTuple`;
     - `typing_extensions.sentinel` becomes an alias of the new `builtins.sentinel`;
     - `importlib.metadata._meta.SimplePath` and its 5 members get a new public id, `importlib.metadata.SimplePath.*`.
   - All of these already have decisions: exclusions at `maps/python.yaml` L21084–21086, L21096 and L11326–11328, and entries at L986–988, where `read_bytes`/`read_text` are file-read sinks and `joinpath` is a propagator.
   - If the newest version wins, the ids leave the surface, and `validate.py` fails (`:44-45`, `:63-75`). If `removed=3.15` applies instead, the SimplePath ids are duplicated and have to be classified again.
   - Fix: every committed id stays an item, and a later spelling of the same object becomes an alias of it. The builder fails if a committed id disappears, unless it is on a named list.
2. **MAJOR: how `bases=`/`returns=`/`type=` merge across versions is not specified, and T46 breaks.**
   - The current `merge()` (`surface_python.py:97-118`) unions `returns`/`type` and appends `bases`. Unioned across versions, committed ids would gain values:

     | build | bases | returns | type |
     |---|---:|---:|---:|
     | 3.10 | 12 | 18 | 56 |
     | 3.12 | 2 | 9 | 44 |
     | 3.15 | 1 | 2 | 3 |

     Examples: `importlib.metadata.EntryPoint` gains the bases `builtins.tuple` and `DeprecatedTuple`, `pathlib.Path.glob` gains `returns=typing.Generator`, and `ctypes.wintypes.*` gains `type=_ctypes._CField`.
   - If 3.15 replaced these fields instead, about 5 ids would lose values (linux only), e.g. `Distribution.locate_file` and `array.typecodes`.
   - These fields drive receivers and constructors (`python.py:175-202`, the C75 MRO), so the rules of existing entries change.
   - T46 (`tests/tools/test_resolve.py:438-455`) requires one base order per class across builds, hard-codes `(v == (3, 14)) == removed`, and requires `unchecked == []`.
   - Suggested fix: the newest version decides all four fields. Add a regenerated-rules check (with `maps/` unchanged, rules must be byte-identical except for a listed set), and put T46 in Fit.
3. **MAJOR: admitting private names needs `_public_id`, `_reexport` and `site_id` changes.**
   - `site_id` → `_class_id` → `_public_id` returns None for any `_` part unless the name is re-exported, and `Resolver.__init__` skips `_` names when it builds `_reexport`. So a change at `:389` alone leaves `ssl._create_unverified_context` counted as `private-name`, and C7.5's imported names can't be resolved.
   - If `_public_id` also admitted private classes in public modules, `_members` would move committed ids, e.g. `argparse.ArgumentParser.add_argument` → `argparse._ActionsContainer.add_argument`.
   - Fix: admit private names by node type (functions, overloads, decorated functions, variables; not classes or type aliases), the same way in `items` and `site_id`. List these functions in Fit, and mark the oracle as a behaviour change.
4. **MAJOR: the changes must land in one commit, and tests are missing from Fit.**
   - The oracle imports `resolve.py`, and `recall.py:91-97` exits 3 when an oracle id is not in the committed surface.
   - T15 (`test_oracle.py:54-57`) expects `os._exit` to count as `private-name`, but under C2 it becomes an item.
   - New ids without decisions are safe: recall scores only map entries, and `make check` has no zero-unreviewed gate.
   - Fix: one commit containing `resolve.py`, `surface_python.py`, the regenerated surface, the finding-1 handling and the T9/T15/T46 updates. Classification comes after it, then regress.
5. **MAJOR: members of moved classes become 13 duplicate "removed" items.**
   - `split_b.py` checks only whether the id itself is an alias.
   - Examples: `typing_extensions.TypeVar.has_default` is still `typing.TypeVar.has_default`, `typing_extensions.Reader.read` is still `io.Reader.read`, and `typing_extensions.deprecated.message` is still `warnings.deprecated.message`.
   - Fix: a member of a moved class folds into the current owner's member. Correct 289 to 276.
6. **MINOR: C8 as a general rule adds about 1,306 aliases and changes the rules of about 111 existing entries.**
   - At 3.14 linux, `_reexport` holds 1,306 private-module spellings of existing items: 300 functions, 911 variables and 92 classes with 449 members. The largest sources are `_socket` 349, `_curses` 343 and `_sqlite3` 180.
   - They touch 54 mapped entries directly (e.g. `hashlib.md5`, `csv.reader`, `codecs.decode`) and 57 member entries through their owner.
   - 3.15 also adds `profiling.tracing.*` aliases to `cProfile.run`, `cProfile.runctx` and `cProfile.Profile`.
   - Fix: record the scale, then either limit C8 to the spellings the cross-check needs, or accept all of them and review the rule diff.

## Focus items checked clean

- **Aliases.** The 48 moved ids are already aliases at 3.14; for example `typing.TypeVar` has `aliases=typing_extensions.TypeVar`. Aliases never feed `_import_guard`/`guards()`.
- **Kind changes.** With per-platform merging and "callable wins", 0 committed ids change kind: `ntpath.realpath` is already `function` and `memoryview.count` is already `method`.
- **`removed=`/`added=`.** No non-test code reads them, and the map has 0 glob exclusions.
- **Other checks.** `telnetlib.Telnet removed=3.13` still holds. `entry-ids.py` is not run by any build or test. T9's three builds become 18 each.
- **Threat model.** Not triggered.

## Limitations

- The 3.11 and 3.13 builds and the win32/darwin variants of 3.10 were not built for the detail diff, so the finding 2 counts are a lower bound.
- The effect on pip/borg points was not measured.
- One removed member is still inherited at 3.14 (`importlib.resources.simple.ResourceContainer.joinpath`) and needs a decision.
