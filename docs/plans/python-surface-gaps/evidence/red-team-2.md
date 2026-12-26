# Red Team 2: Gate 3 program design (2026-09-28)

Reviewer: `sf-red-team`, run independently on `03-program-design.md` (sha256 dc06ab0c…), with `01-product.md` (345a7519…) and `02-architecture.md` (51a9bd3e…).

**Verdict: NEEDS REVISION.**

The reviewer's measurements are Structural tier: one `.venv-oracle` script called `resolve.build` and `Resolver.items` for linux at 3.10–3.15 with today's resolver (57 s), then analysed the results in memory. Its code reading is Manual tier: SMTC's structural core is broken in this repository, so no SMTC legs were run. The scratch directory `/tmp/rt3` was deleted.

## Findings

1. **BLOCKER: C18 folds in one direction only, and `--keep` decides which way.**
   - Five committed ids are items in some versions and aliases in others: `asyncio.AbstractEventLoopPolicy`, `asyncio.current_task`, `asyncio.DefaultEventLoopPolicy`, `typing_extensions.sentinel` and `typing_extensions.TypeVarTuple`.
   - When the committed id is the alias, the other item is never counted as "moved", so it is never folded. Four ids stay as separate items:
     - `builtins.sentinel` (3.15);
     - `asyncio.events.AbstractEventLoopPolicy` (3.10–3.13, plus 5 members);
     - `asyncio.unix_events.DefaultEventLoopPolicy` (plus 2 members);
     - under C8, `importlib.metadata.SimplePath` (plus 5 members).
   - C18's last step then deletes the alias that links the two ids.
   - C18 takes the direction from `--keep`, but T9 and T47–T49 run with `--previous` only (`test_surface.py` L49), and so does T46. Without `--keep`, the committed 3.14 id `asyncio.current_task` (a map exclusion, `maps/python.yaml` L3422) folds into `asyncio.tasks.current_task`.
   - Consequence: one object gets two items, against C9's pinned `builtins.sentinel` result and T49a. The tests also check a different surface from the one `make surface-python` writes.
   - Fix:
     - Take the fold direction from the builds. The id that is an item at 3.14 survives; if both are, both stay (C9). Otherwise the id of the newest version survives. The other id and its members become aliases of the survivor.
     - `--keep` then only checks.
     - Add T49 cases: `builtins.sentinel` and `asyncio.events.AbstractEventLoopPolicy` are not items.
2. **MAJOR: `added=` and `removed=` count only the versions where an id is an item.**
   - `typing_extensions.sentinel`, `typing_extensions.TypeVarTuple` (plus 2 members) and `importlib.metadata._meta.SimplePath` (plus 5 members) are items only up to 3.14, so they would get `removed=3.15`.
   - `asyncio.current_task` is an item only at 3.12–3.15 (an alias at 3.10–3.11), so it would get `added=3.12`. The two policy classes would get `added=3.14` (measured).
   - Fix:
     - V = the versions where the object exists under any of its spellings, after folding. For a member, V follows its owner's spellings.
     - Test that `asyncio.current_task` has no `added=` and `typing_extensions.TypeVarTuple.has_default` has no `removed=`.
3. **MAJOR: C19 allows fewer dropped receivers than C11 does, and it cannot be checked one line at a time.**
   - `Index.receivers` (`build/lang/python.py` L175–183) drops a subclass `s` when any class on its MRO before `t` gains an id `x.m`. That class can be an intermediate class, or a private one (C7(6)).
   - C19 creates an allowance only when the new id is `c.m` for the dropped class `c` itself, so a subclass dropped this way counts as an unallowed loss.
   - In Part 2, the generator writes the constructor and annotation receivers on the line before the missed call (`tests/python/generated/poi-propagator/01.py` L1426–1434: `y = …Traversable()`, then `y.joinpath()`). Only the typed-holder and class-call forms (L1440, L1445) name the class on the missed line.
   - Fix:
     - Allow (entry, s) for every `s` in the old receivers minus the new ones where some `x` before `t` on `s`'s MRO has a new id `x.m`.
     - Match Part 2 against the whole enclosing `def _fN` block.
     - Never allow a missed hand-fixture line automatically.
4. **MINOR: some tests cannot fail, or miss what they are meant to check.**
   - T48's clause "no new private class except those Q17 reaches" cannot fail. The real risk is that `site_id` (L348, `_class_id`) and `_members` (L429, `_public_id` only) disagree: a newly reachable class at 3.14 would re-route the oracle's ids for inherited members while T50a still passes.
   - T50a does not compare `platforms=`, `added=`, `removed=` or `aliases=`. The design merges `platforms=` across all versions, which changes committed values, whereas C10 says "merged as today".
   - The member folding from red-team-1 F5 has no test.
   - Fix:
     - Pin the 3.14 linux reachable set to today's.
     - Decide how `platforms=` merges across versions, and test that choice.
     - Assert that `typing_extensions.TypeVar.has_default` is not an item.
5. **MINOR: `_public_id` for C14 names is under-specified.**
   - "C14-admitted" has to be a set of fullnames built from node types. A rule based on the name's shape would admit private classes, and those would move ids through `_members`.
   - The design does not say whether this check runs after the public `_reexport` lookup. If it ran first, `from M import _f as f` would turn the id `N.f` into `M._f`. None exists in the public stubs today.
   - The imported-name id rule is computable: `_public_id` with pass 2's (dots, name) order gives `asyncio._enter_task`, not `asyncio.tasks._enter_task`. `builtins.pyi` binds no private function or variable.
6. **MINOR: the `--keep` check on win32/darwin ids is unmeasured.**
   - The linux 3.10–3.15 union contains all 21,512 committed linux ids, including all 2,607 removed-module ids (measured).
   - The 884 committed ids without linux were not measured.
   - Fix: build win32 and darwin at 3.10–3.13 at the start of the surface slice, before `KEEP_EXEMPT` is frozen.

## Checked clean

- **C18's structure.** 56 ids are items in some version and aliases in another. None folds into two targets, into a chain, or in a cycle. No member of a folded class is left without a counterpart on the class it folds into. No surviving id's `bases=`, `returns=` or `type=` names a folded id.
- **C14.** No flaw beyond findings 4 and 5. The private-alias imports in the public stubs are all classes (`_list`, `_socket`, `_datetime`), which C14 excludes.
- **`--keep` on linux.** No committed linux id disappears. `smtpd.MailmanProxy` is a new id, not a committed one.
- **rule-superset.py Part 2.**
  - It can run: it compares expected and reported lines per rule, so new matches on the 2,252 generated `ok:` lines do not fail it.
  - The engine already reads comma-separated `ruleid:` lines: 1,652 generated and 13 hand-written ones pass `make check`.
  - It must pair the hand fixtures the way `tools/test-rules.sh` does, `tests/python/<base>.*`, which includes `poi-sink.prefix.py` and `poi-source.guard.py`.
- **Test plan.**
  - `telnetlib.Telnet removed=3.13` still holds.
  - All committed ids have `since=mypy2.3.1`.
  - One id has a version gap: `socket.CAN_RAW_ERR_FILTER` (3.10, then 3.13–3.15, linux). It gets neither `added=` nor `removed=`, so the gap does no harm.
- **Sizing, Security.** Clean; the threat model is not triggered.

## Limitations

- The fold measurements are linux only and use today's resolver.
- C8's private-module aliases were not measured, so the `importlib.metadata.SimplePath` case is inferred.
- win32 and darwin at 3.10–3.13 were not built.
- C14's 16 imported names were not built.
