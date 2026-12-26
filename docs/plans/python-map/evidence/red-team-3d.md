# Red team 3d: the Gate 3 amendment C75–C76 (sf-red-team, one round under C65, 2026-09-25)

**NEEDS REVISION.** C76 behaves as described, which the reviewer confirmed on the engine. C75 does not: its MRO was built from bases listed in alphabetical order, not declaration order. The threat model (threat-model-3c, MODELED) was supplied as input and applied, not redone.

Subject hashes: `03-program-design.md`=4cec408e…5325, `probe-6.md`=62119a6c…b622, `slice-13.md`=825032a8…c376b, `threat-model-3c.md`=d67a9f05…b56d.

## Findings, and what was done with each

1. **BLOCKER: `bases=` is sorted alphabetically** (`tools/oracle/python/resolve.py:446-454`, `_bases` returns `tuple(sorted(out))`).
   - Example: typeshed declares `ThreadingHTTPServer(socketserver.ThreadingMixIn, HTTPServer)`, but the surface stores `bases=http.server.HTTPServer,socketserver.ThreadingMixIn`.
   - With the probe's `Index`, `mro(ThreadingHTTPServer)` puts `ThreadingMixIn` last. So `ThreadingMixIn.process_request` / `.server_close` would drop true sites, and `BaseServer.*` would over-match.
   - Reach: by an estimate from the typeshed AST, about 258 of the 331 multi-base classes are declared in non-alphabetical order, and 30 members' receiver sets would change (socketserver, codecs, xml expatbuilder, unittest.mock, tkinter, turtle). None of them is mapped today.
   - The two "C3 failures" (StreamReaderProtocol, AppleFrameworkLoader) are artefacts of the sort; in declaration order C3 succeeds for both.
   - **Applied:** the reviewer's replacement text for C75. `bases=` is now kept in declaration order, with a private base replaced in place by its own ordered public bases and the first occurrence kept. `resolve.py` `_bases` must stop sorting, and the surface is regenerated. The fallback stays and reports each class it is used for. The C3-failure "known limit" is dropped. T46 (test_resolve.py, oracle-test) checks `bases=` against mypy's `TypeInfo.bases`.
2. **MINOR: T44 could not catch finding 1, and its subset assertion cannot fail.** **Applied:** T44 now checks the `ThreadingMixIn`/`BaseServer` receiver cases and uses a synthetic inconsistent `bases=` for the fallback. The subset assertion stays only as a guard against a future reimplementation.
3. **MINOR: T45 has no positive control on metavariable binding.** **Applied:** three cases that must MATCH were added:
   - a use on the next line after `x = x.copy()`;
   - a use nested inside another copy assignment;
   - a rebind that uses the old value.

## Answers

- **Q1.** Apart from base order, C75's rule agrees with `site_id` (resolve.py:343-355, `_members` 428-444). A private non-item override is copied onto the subclass as `S.m`. A reachable private class is filed under `R.m`, and that is consistent. `by_name`/`name_hits` do not need C75.
- **Q2.** C76 is sound on the engine:
  - it removes only the use inside the binding assignment, including a tuple target;
  - it keeps the next-line use, a use nested in another assignment, a rebind and the `with` form;
  - annotated, walrus, chained-target and augmented forms were not matched before either;
  - the only site it loses is the circular `x = x.copy()` in a loop.
- **Q3.** The probe used the product pipeline (make generate, check, regress-python, recall.py) and compared per row (`compare.py:73`): 0 true sites lost on either corpus. Each timing is from a single run.
- **Q4.** T44 and T45 fail when their behaviour is removed. The gaps were findings 2 and 3.
- **Q5.** Rejecting the anchored alternative holds up. It gives the same source∩sink counts (18/34) and 13 fewer over-match points in total, but loses 26 true sites and brings pip recall to 90.6%. The per-slice hand read of new source∩sink functions watches the CLAUDE.md risk.

**Limitations:** the reviewer read the code directly (no SMTC leg). The 258/30 counts are estimates from the typeshed AST, matching bases by their last name component. Scratch files are in /tmp/rt76/.
