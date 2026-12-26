## What problem do we have?
The Python map cannot label calls to members removed from live modules (`ssl.wrap_socket`,
`urllib.request.URLopener`), to private functions programs call on purpose
(`ssl._create_unverified_context`), or to what 3.15 adds. The 2026-09-27 cross-check
found 8 in-scope names the map cannot classify, so "0 unreviewed" says the map is
complete when these calls are invisible. Gates 1-3 approved the widened surface. This
Gate decides the order it is built in.

## How will we solve it?
Five slices. The surface change is one commit (C24). The new ids are split by whether
the id's last dotted part starts with `_` (C25).

| # | Outcome | APIs used or changed | Witness (fails today) | Temporary limit |
|---|---|---|---|---|
| 1 | Tracer: the superset check runs | uses `lang.python.Index`, `common.load_surface`, the pinned engine; new `rule-superset.py`: `main`, `allowances`, `formula_check`, `set_losses`, `scan`, `line_losses`, `--self-test` | `--self-test` exits 0 (T52a); identity run, 88fa712 against itself: exit 0, `allowances: 0` | none; the script stays as plan evidence |
| 2 | Surface = 3.10–3.15 on linux, win32 and darwin, plus private module-level names; every committed id stays; rules lose nothing but C11's | `resolve.py`: `Item.added`, two-pass `_reexport`, C14 admitted set, C8 spellings; `surface_python.py`: `VERSIONS`, `DETAIL_VERSION`, `KEEP_EXEMPT`, `merge_versions`/`MergeError`, `--keep`; `maps/` unchanged | (1) `make surface-python` exits 0; (2) id count prints 3 (0 today); (3) `make oracle-test`; (4) `make generate && make check`; (5) T52b prints `(importlib.resources.abc.Traversable.joinpath, importlib.resources.simple.ResourceContainer)`; (6) `make regress`, recall >= 90.0% | new items stay unreviewed until slices 3-4 |
| 3 | Classified: new ids whose last part does not start with `_` | `maps/python.yaml` | remaining-count 0; `ssl.wrap_socket`, `urllib.request.URLopener` classified: 2 (0 today); `make check`; recall >= 90.0% | none |
| 4 | Classified: new ids whose last part starts with `_`; 0 unreviewed | `maps/python.yaml` | `unreviewed 0` (T28); `ssl._create_unverified_context`, `os._exit` classified: 2 (0 today); `make check`; recall >= 90.0% (T29) | none |
| 5 | Complete: cross-check 8 -> 0; docs describe the widened surface | `evidence/crosscheck-static.py`; the docs | T53 prints 0 (8 today); `make check`; unreviewed 0; `### Python surface: 3.10–3.15` count 1 (0 today) | none |

```text
+ new  ~ changed  (evidence/ = docs/plans/python-surface-gaps/evidence/)
slice 1    + evidence/rule-superset.py, evidence/slice-1.md
slice 2    ~ tools/oracle/python/resolve.py, tools/oracle/python/oracle.py (docstring)
           ~ build/surface_python.py, Makefile
           ~ tests/tools/test_surface.py, test_resolve.py, test_oracle.py
           ~ coverage/python-api-surface.txt   regenerated, maps/ unchanged:
           ~ rules/python/, tests/python/generated/, coverage/python-coverage.json
           + evidence/slice-2.md
slice 3, 4 ~ maps/python.yaml + its generated outputs; + evidence/slice-3.md, slice-4.md
slice 5    ~ docs/DECISIONS.md (D24 amendment), docs/BASELINES.md, CLAUDE.md, README.md
           + evidence/slice-5.md
```

Stop rules: slice 2's first step (C22's 18-build run with `--keep`) stops on a missing
committed id or a `MergeError` and returns to Gate 3. Either C25 count above about
2,500 reopens Gate 4. Recall below 90.0% stops slice 2 and reopens Gate 4; in slices
3-4 it is fixed in `maps/python.yaml`, or, if it needs code, the slice stops and Gate 4
reopens. Nothing is carried to slice 5 (C27). N5 is grepped in slice 2 and classified
in slice 3; N6 shapes slice 1's fixtures; N7 sits in `00-status.md` (C26).

## How will we confirm it is solved?
QA measured the witnesses today: slice 2 step (2) prints 0, slices 3 and 4 step (2)
print 0, slice 5 prints 8, the BASELINES heading count prints 0; slice 1's self-test
fails because the file does not exist. The rest is planned.

```text
tracer, before the surface     -> self-test exit 0; identity run exit 0  -> T52a
surface, maps/ unchanged       -> 3 ids present; C11 allowance printed   -> T52b
slices 2-4                     -> pip, borg recall >= 90.0%;             -> make regress
                                  new source-sink hits read by hand
classification                 -> unreviewed 0                           -> T28
success measure                -> in-scope names 8 -> 0                  -> T53
```

Recommendation: approve Gate 4. The tracer proves the superset check before the surface changes, the surface lands in one commit as Gate 2 requires, and every stop path returns to Gate 3 or reopens Gate 4; QA is READY.
Limits: Manual tier (SMTC's structural core is broken here); `sf-red-team` not triggered (the order follows approved decisions; C18 and C14 were challenged at Gate 3 by red-team-2); build time and memory are still estimates, recorded in slice 2 with `/usr/bin/time -l`; C25's "about 2,500" is a soft threshold (N8; Gate 2 bounds the new items at about 752); N7: POSIX tools inside make recipes are not named; N10: `corpus/` is backticked like a program and resolves only from the repository root; QA did not run the make targets or the post-change witnesses.
Status: Gates 1-3 approved; Gate 4 in progress. QA rounds 1-3 REVISE; round 4 READY, run after the round limit with your go-ahead; N7, N8 and N10 do not block. Reviews: slice 1 code-review; slice 2 code-review and adversarial; every slice qa. After slice 5: merge to main, then discuss Java (your instruction).
Sources: `04-slices.md` (C23-C27, slice table, Witness commands, Slice interface details, `sf-red-team` line); `gate-4-qa.md`; `01-product.md`, `02-architecture.md`, `03-program-design.md`; `00-status.md`.
Approve Gate 4, or what should change?
