# Slice 2: the Node 22/24/26 surface exists and loads

## Delivered

`coverage/javascript-api-surface.txt` now enumerates the Node 22, 24 and 26 API: 17,120 items in 63 modules, every id split by its module, built by `make surface-javascript` from the pinned typings. A rebuild is byte-identical. No existing signature changed; the oracle's shared `idRule` gained the two encodings of deviations 4 and 5 below.

```diff
  tools/oracle/javascript/jsmap.js       # + surface --tool DIR --node {22|24|26}; + runtime --tool DIR (C59)
+ build/surface_javascript.py            # --tool DIR --node FILE --out FILE [--keep FILE]; merge per C11 C32 C66 C72 C73 C75 C77
+ build/lang/javascript.py               # reader parts only (C90 (3)): KINDS, IMPLIED, parse_detail/format_detail, Index
  Makefile                               # JS_SURFACE, surface-javascript, JS_TEST_MODULES; C91: JAVA_MAPS, java-test, regress-go
+ coverage/javascript-api-surface.txt    # GENERATED; class 111, event 515, function 811, interface 1075,
                                         #   method 5671, property 7872, variable 1065
+ tests/tools/test_surface_javascript.py, test_regress_javascript.py, tests/javascript/oracle/surface/
  tests/tools/test_jsmap.py              # +12 methods, 43 in all
```

Merge facts: 9 kind-transition shapes 22 -> 24 -> 26 (e.g. class -> class -> variable 17, method -> method -> function 12); 8 events fold onto a 26 ancestor (`http2.Http2ServerResponse`, `http2.ClientHttp2Session`); C75 drops only `path.posix` and `path.win32`. 190 runtime exports have no typings id (C11): `constants` 44, `sys` 34, `process` 22, `_http_*`/`_tls_*` 41, `module` 11, then 1-6 per module. That list is input for the classification slices, not a decision.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| (1) surface builds, six names | `make surface-javascript`; six-name `grep -cxE` | exit=0, 9 transitions on stderr, `6`; second run byte-identical |
| (2) loads, split by module | `uniq -d` count; `load_surface` | `0`; `17120`, `fs/promises`, `globalThis` |
| (3) JS tests (C85) | `make js-test` | exit=0, `Ran 58 tests ... OK`, `Ran 84 tests ... OK (skipped=1)`; T1-T6 T15b T19 T20 T47 T66 T69a T70a T71 ok |
| (4) Go/Python/Java unchanged (C84, C91) | `regress-snapshot.sh`; `diff regress-before.txt` | 3 `exit=0`, 18 `sha256`, diff empty |

Red before: `make: *** No rule to make target `surface-javascript'.  Stop.`; one line per cycle in `tdd-slice-2.md` (8 mutants, 2 survivors killed by added T1 rows). Limit: QA reran (1), (2) and the JS test modules at 8cee73b; the regress clause rests on the main agent's run on cb5eecf.

## Limits

Four deviations change an approved Gate 3 (03) contract and are recorded only in slice-2.md, not in a C-row:

- **1** `surface_javascript.py --node FILE`: 03 had no node path; C55 needs node by absolute path.
- **2** `surface` prints a `#typings` first line, the source of the `# typings:` header (C54).
- **4** member names percent-encoded like event keys (C40 extended): `http2.IncomingHttpHeaders.:authority` and 102 more ids on 26. Code review found all 18 slice 1 oracle outputs byte-identical.
- **5** module objects (C60 extended): an `export =`/`export default` var's members are module-level, `cluster.fork` not `cluster.cluster.fork`; changes 26 oracle ids for `cluster` and `console`.

Open judgement call, deviation 13: `deprecated` keeps the first line marking an id, so `crypto.Hmac` and `events.listenerCount` read `node22` though 26 no longer marks them. Advisory, not applied: C75 drops are not counted on stderr. Render: not applicable (Markdown).

## Next

Slice 3: corpora pinned (pm2, verdaccio), dependency locks reviewed, deps-backed oracle on both.

## Recommendation

Continue to slice 3, accepting deviations 1, 2, 4 and 5 and the deviation 13 call as recorded: all four witness blocks pass, code-review=SHIP (two MINOR items fixed in 8cee73b), qa=VERIFIED at 8cee73b. If any should become a C-row or change, say so before slice 3 builds on these ids.

Status: Gates 1-4 APPROVED 2026-10-08; slice 2 [x], completion commit ceb5425, proof 809c6c6 (commits cb5eecf, 8cee73b, ceb5425, 809c6c6 pushed); loop boundary slice 3.

Sources: 00-status.md Slice 2; 04-slices.md slice 2 row, Slice 2 interfaces, Witness commands Slice 2; evidence/slice-2.md; evidence/tdd-slice-2.md; coverage/javascript-api-surface.txt header.

Continue to slice 3, or what should change?
