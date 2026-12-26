## What problem do we have?
The Python surface, the list of stdlib names `maps/python.yaml` must classify,
holds 3.14's public names only. Names removed since 3.10 (`ssl.wrap_socket`),
3.15 additions (`profiling.*`), private functions (`ssl._create_unverified_context`)
and private-module spellings (`_pickle.load`) cannot be labelled: 8 in-scope
names at the cross-check. Gate 1 approved covering them (C1-C4) and left how the
surface is built (C5) to this Gate. Names already classified keep their decisions.

## How will we solve it?
One build per version 3.10-3.15 on linux, win32 and darwin, merged into one
surface; this replaces the removed-module pass (C5).

```text
union 3.10-3.15 x 3 platforms (C5)  -> build/surface_python.py, 18 builds merged
private names, _pickle.load (C2,C8) -> tools/oracle/python/resolve.py
committed ids keep id + 3.14 details -> build/surface_python.py (C9, C10)
existing rules only widen (C10,C11) -> evidence/rule-superset.py (new, proposed)
recall measured as before (C6)      -> tools/oracle/python/oracle.py, still 3.14
0 unreviewed (C3)                   -> maps/python.yaml, one decision per new item
in-scope names 8 -> 0 (C3)          -> evidence/crosscheck-static.py, re-run
```

```text
build/
├── surface_python.py   # 18 builds, merge rules, added=/removed=, committed-id check
└── lang/python.py      # code unchanged; its Index feeds the superset check
tools/oracle/python/
├── resolve.py          # admits private names by node type; spellings in aliases=
└── oracle.py           # code unchanged; os._exit becomes a scored site id
tests/tools/            # T9, T13, T15, T46 follow the version union
coverage/python-api-surface.txt   # at most about 752 new items
Makefile                # surface-python comment only (L76-78)
```

- **Surface gains:** at most about 752 new items; about 1,306 private-module
  spellings as `aliases=` (`pickle.load` gains `_pickle.load`); `added=`/`removed=`.
- **Edge cases (C7):** 48 moved ids and 13 moved-class members become aliases;
  an id absent from 3.14 takes the newest version's kind; 189 ids absent at 3.15
  gain `removed=3.15`, except the 10 C9 keeps; `posix._exit` aliases `os._exit`.
- **What is already classified:** every committed id stays an item with its 3.14
  details; a later spelling becomes its alias; the builder fails if a committed
  id would leave the surface (C9, C10). Existing rules may only widen.
- **One accepted narrowing (C11):** `importlib.resources.simple.ResourceContainer.joinpath`
  drops `ResourceContainer` from the `importlib.resources.abc.Traversable.joinpath`
  rule; it is classified back with its base label; 0 oracle sites on pip or borg.
- **Order:** `resolve.py` + `surface_python.py` + regenerated surface + test
  updates land in one commit (the oracle imports `resolve.py`; `recall.py`
  rejects ids missing from the surface), then classification, then regress.

## How will we confirm it is solved?
Planned, except the probe line, which was measured (evidence/probe-1.md).

```text
probe: 6 versions (linux)     -> built, 0 mypy errors; 3.14 = committed linux items
superset check 1 (Index)      -> no committed entry loses a receiver, ctor or
                                 typed holder, except C11's
superset check 2 (fixtures)   -> every committed ruleid: line still matched by
                                 the rule of the same id, except C11's lines
coverage                      -> 0 unreviewed
make regress (oracle at 3.14) -> pip, borg recall >= 90%;
                                 every new source-sink hit read by hand
crosscheck-static.py          -> in-scope names 8 -> 0
```

Recommendation: approve Gate 2. C5 is settled from your answers Q5-Q10, Red Team's six findings are resolved (C7-C10, Fit, Data, Flow), and the superset check covers every receiver, not only the fixtures.
Limits: Manual tier (SMTC's structural core is broken here); receiver types only older versions declare are not followed (C10); pip's 4 older-Python branches stay unscored (C6); 3.15 names come from the pinned typeshed's pre-release description; a surface build takes about 2.5 min, about 250 MB per build; C11's count is a lower bound; N2: Gate 3 keys C11's allowance per (entry, class).
Status: Gate 1 approved 2026-09-27; Gate 2 in progress; Gate QA READY on round 6 (rounds 3-5 fixed defects in the "existing rules lose nothing" check; you allowed reviews past the round limit). Next: Gate 3 (Program Design), the contracts for resolve.py, surface_python.py, the superset check and the test plan.
Sources: `02-architecture.md` (C5-C11, Fit, Data, Flow, Constraints, Red Team line); `01-product.md`; `evidence/probe-1.md`, `red-team-1.md`, `gate2-measurements.md`, `corpus-version-branches.md`, `repository-structure.md`; `gate-2-qa.md`.
Approve Gate 2, or what should change?
