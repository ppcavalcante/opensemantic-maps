## What problem do we have?
Gate 2 approved one surface built from 18 builds (3.10-3.15 x linux/win32/darwin,
C5) in which committed ids keep their id and 3.14 details (C9, C10). Red Team
found that the fold ran one way only and that `--keep` picked the direction
(red-team-2 F1), so one object could become two items and the tests would check
a different surface from the one `make surface-python` writes. A committed id
that vanishes breaks `validate.py` for its map decision (C22).

## How will we solve it?
One pure merge whose result depends only on the builds, a keep check run after
it, and private names admitted by node type.

```python
# tools/oracle/python/resolve.py -- the single owner of "which names are items, under which id"
class Item: id, kind, platforms, removed, returns, aliases, bases, deprecated, type,
            added: str | None = None   # new, "3.N", set only by the builder
def build(sources, platform, version)  # accepts any python_version >= 3.10
class Resolver(modules):
    def items(self, public: Iterable[str]) -> list[Item]  # + C14 private names, _pickle.load-style aliases (C8)
    def site_id(self, fullname, receiver=None)            # os._exit -> id, not NotInSurface
    _reexport    # public pass as today, then _-named pass for still-unmapped fullnames (C13)
    _public_id   # _alias_class -> public fullname -> public _reexport -> C14 set -> pass 2
```

```python
# build/surface_python.py -- the union of 18 builds (CURRENT and the removed-module pass are deleted)
VERSIONS = ((3, 10), (3, 11), (3, 12), (3, 13), (3, 14), (3, 15)); DETAIL_VERSION = (3, 14)
KEEP_EXEMPT = frozenset()   # C12, C22: empty; a non-empty value needs your approval
def main(argv: list[str] | None = None) -> int  # --previous (since only), --keep PATH (new);
    # exit 2 PinError; exit 1 CompileError at any (version, platform) (C16), no items,
    # orphan ids, MergeError, missing --keep ids; every failure leaves stdout empty
class MergeError(Exception): reason: str; ids: tuple[str, ...]   # two-survivors | chain | tie
def merge_versions(obs) -> list[resolve.Item]   # pure, takes no --keep input:
    # 1 fold (C18): the id that is an item at 3.14 survives (both: both stay), else the
    #   newest; the other id, its spellings and members join the survivor; unmatched
    #   members re-owned; two survivors, chain or tie -> MergeError
    # 2 V(id) counts every spelling -> added= (> 3.10), removed= (< 3.15) (C20)
    # 3 kind, platforms= (C21), bases=, returns=, type=, deprecated from 3.14, else newest in V
    # 4 aliases= union, plus folded ids, minus any alias equal to an item id (C9)
# detail order (C17): platforms=, added=, removed=, aliases=, bases=, returns=, type=
```

```python
# docs/plans/python-surface-gaps/evidence/rule-superset.py (new) -- rules lose nothing but C11's (C19)
def main(argv=None) -> int   # --map --old-surface --new-surface --old-fixtures --rules | --self-test
def allowances(map_doc, old_idx, new_idx) -> set[tuple[str, str]]   # (entry api, class s), MRO-wide
def formula_check(map_doc, idx) -> list[tuple[str, str]]            # [] = recompute formula sound
def set_losses(map_doc, old_idx, new_idx, allow) -> list[tuple[str, str, str]]  # Part 1: Index sets
def scan(rules_dir, fixtures_dir) -> tuple[dict, dict]              # engine: expected, reported lines
def line_losses(expected, reported, fixtures, generated, excuse) -> list[tuple[str, str, int]]  # Part 2
```

`oracle.py`: docstring only; `os._exit` becomes a site row through `site_id`.
The Makefile passes `--keep $(PY_SURFACE)` next to `--previous $(PY_SURFACE)`.

| Behavior | Test | Guards |
|---|---|---|
| removed members get `removed=`; moved ids are aliases, not items | T47a | core |
| 3.15 additions `added=3.15`; ids gone at 3.15 get `removed=3.15`, except C9's | T47b, T47c | boundary |
| ranges count folded spellings; `socket.CAN_RAW_ERR_FILTER` gets neither | T47d | core, boundary |
| private names by node type; `functools._T` not an item; reachable set = the 154 | T48 | core, boundary |
| spellings; an alias never equals an item id | T49a, T49b | core |
| fold from the builds; `two-survivors`, `chain`, `tie` fail | T49c | core, error |
| every 88fa712 id keeps kind, `deprecated`, `platforms=`, `bases=`, `returns=`, `type=` | T50a | core |
| missing `--keep` id, `CompileError` at (3, 12) win32: exit 1, stdout empty | T50b, T50c | error |
| `--previous` still only carries `since` | T9 | boundary |
| public spellings first: `_sqlite3.connect` -> `sqlite3.connect` | T51 | core |
| one base order per detail version, no Resolver kept | T46 | performance |
| oracle: `os._exit` a site; `optparse.Option._long_opts` stays `#count`; every `site_id` an item | T15, T10 | core |
| superset: self-test, then the real change against 88fa712 | T52a, T52b | core, error |

Security and performance: threat model not triggered (the builder reads only the pinned typeshed); every failure leaves stdout empty, so the committed file is kept; one process runs the 18 builds sequentially, about 150 s and about 250 MB per concurrent build (estimated).
DRY: `resolve.py` alone decides items and ids for both builder and oracle; `merge_versions` never sees `--keep`; `rule-superset.py` reuses `lang.python.Index` and pairs fixtures as `tools/test-rules.sh` does.

## How will we confirm it is solved?
Measured over all 18 builds (gate3-measurements.md, without C8 and C14); the rest is planned.

```text
18 builds, fold          -> 59 links: 3 kept (both items at 3.14), 56 folds; 0 two-survivors, 0 chains, 0 ties
re-owned members         -> 6 get_child_watcher/set_child_watcher members, each removed=3.14
88fa712 surface (22,396) -> none of the folded ids, members or re-owned targets
first surface-slice step -> full 18-build main with --keep; a missing id returns to Gate 3 (C22)
rule-superset.py (T52b)  -> exit 0; allowance (Traversable.joinpath, ResourceContainer) printed
T28, T29, T53            -> 0 unreviewed; pip, borg recall >= 90.0%; in-scope names 8 -> 0
```

Recommendation: approve Gate 3. The fold is decided by the builds alone and fails loudly; Red Team's six findings are resolved (C14, C18-C22); QA is READY.
Limits: Manual tier (SMTC's structural core is broken here); one unlinked win32 duplicate, `asyncio.windows_events.WindowsProactorEventLoopPolicy` and its two `child_watcher` methods (3.10-3.13), stays a separate item with `removed=3.14`, not a loss; N5: both items would carry the spelling `asyncio.WindowsProactorEventLoopPolicy`, so a call through it gets two labels (inferred from the stubs, not measured); C14's 16 imported names may be helpers, excluded at classification; build time and memory estimated, not measured; C19 matches a whole `def _fN` block, so T52b's allowances are read by hand; a gap inside a version range is ignored.
Status: Gate 2 approved 2026-09-28; Gate 3 in progress. Red Team NEEDS REVISION (F1-F6 resolved), then 4 QA rounds: rounds 1, 2 and 3 REVISE; round 4 READY, run after the round limit with your go-ahead. Notes N5, N6 (T52a's synthetic `s` has no subclasses, returners or typed holders) and N7 (round 3 mapping not recorded) do not block.
Sources: `03-program-design.md` (C12-C22, Modules and interfaces, Test plan, Least confident decisions); `gate-3-qa.md`; `evidence/red-team-2.md`, `gate3-measurements.md`; `01-product.md`, `02-architecture.md`.
Approve Gate 3, or what should change?
