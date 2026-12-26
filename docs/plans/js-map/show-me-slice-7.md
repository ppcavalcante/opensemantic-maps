# Slice 7: oracle and scope fixes

## Delivered

The four C99 (2) changes are in, each red first. The oracle's program holds no DOM lib, whatever a dependency references. verdaccio's scope is its Node packages. A `new` site names the class constructed. A bare global that only qualifies a surface member is no site (C101). The generator, the map and its rules did not change. In `jsmap.js oracle`, the new `#count` categories `lib-reference` and `qualifier-read`, and an exit 1 when the lib set differs, are the C99 (2) amendment to 03's oracle Returns.

```diff
  tools/oracle/javascript/jsmap.js   # (a) drop /// <reference lib=…> outside the tool root, #count lib-reference;
                                     #     lib files must equal the lib.esnext.d.ts closure, else exit 1; libReplacement: false
                                     # (c) constructed: new X(…) takes X's id, or for a corpus class its nearest pinned base
                                     # (d) qualifiedBy/qualifiers: bare globalThis.<X> head of a surface member -> #count qualifier-read
  corpus.yaml                        # verdaccio exclude += "packages/ui-components/", "packages/plugins/ui-theme/"
  tests/tools/test_corpus.py         # T49's verdaccio exclude literal only (C103)
  evidence/feasibility-js.py         # `oracle counts` line also prints lib-reference N, qualifier-read N; no denominator reads them
  tests/tools/test_jsmap.py          # + class Slice7Oracle: T74, T74b, T75, T76
+ tests/javascript/oracle/{libref,libpath,libname,newid,qualifiers}/
  tests/javascript/oracle/basic/expected.tsv   # -globalThis.process read src/a.ts 10  +#count qualifier-read src/a.ts 10
  tests/tools/test_feasibility_javascript.py   # T15d and T50 literals, worked out again by hand
```

| | before (slice 6) | after (slice 7) |
|---|---|---|
| verdaccio ids outside the surface, 684-file list | 98 | 0 |
| verdaccio files in scope | 684 | 278 |
| verdaccio `#framework` | 117 | 121 (rework: 4 dependency-class `new` sites) |
| pm2 sites | 4,875 | 3,640 (1,236 bare-global reads -> `#count qualifier-read`) |
| verdaccio semantic-file | 350 (684 files) | 32 (278 files; slice 6's 350 restricted to them is also 32) |
| pm2 semantic-file / lib-reference both corpora | 52 / 0 | 52 / 0 |

Ids that moved: `stream.Transform new` -> `stream.PassThrough new` (`proxy.ts:532`); `globalThis.URL` -> `url.URL`, `globalThis.Blob` -> `buffer.Blob`. Rework d0ffa06: a `new` of a class declared in a dependency (`new HttpsProxyAgent(…)`, `new SonicBoom(opts)`) keeps the Node id and gets `#framework`; a corpus subclass stays untagged.

## Proof

| Promise | Executed witness (main agent) | Observed |
|---|---|---|
| (1) JS tests (C85) | `make js-test` at a13f43f | exit 0, both OK (`Ran 110`, `Ran 106`); T49 T74 T74b T75 T76 T15d T50 and slices 1 and 3's rows ok |
| (2) slices 1 and 3 rerun | slice 1 block (2); slice 3 block (2), at d0ffa06 | exit 0, diff empty, 4; pm2 and verdaccio exit 0, error-file 0, refused-read 0, node+typings 2, unresolved @verdaccio/ 0 |
| (3) scope, lib set, counts | block (3) | 278 files, 0 under the two packages; 684-file oracle exit 0, 0 outside ids, 90 Node sites; 8 count lines; `corpus.yaml` 2 diff lines; `expected.tsv` 0 and 0 |

Red before: T75 `Items in the second set but not the first: ('stream.PassThrough', 'new', 'src/n.ts', '4')`; T76 `('globalThis.Buffer', 'read', 'src/q.ts', '3') unexpectedly found`.

Reviews: code-review FIX FIRST (MAJOR: a constructed dependency class gave an untagged Node `new` site; fixed in d0ffa06), then SHIP; security CLEAR; qa VERIFIED. Commits a4337f8, d0ffa06, a13f43f, 56fda4b and 23fd9b6, all pushed.

## Limits

- The scope cut removes 90 Node sites from what slice 9 measures on verdaccio, 58 of them in build and test tooling inside the two packages (`vite.config.mjs` 12, `url.test.ts` 13, …).
- `super()` in a subclass of a Node class still takes the declaring class's id (`stream.Transform call`); (c) covers `new` only.
- Concurrent runs of `test_feasibility_javascript` clash: `tearDownModule` removes the shared `scan-results/test-feasibility-javascript/` directory (an earlier run failed T50 that way).
- Security's pre-existing speculative limit: global declarations in a dependency or corpus script `.d.ts` could merge into pinned globals and drop a site uncounted (TJS2/C24).
- The lib drop is exercised on the corpora only on the 684-file list (one directive, highlight.js); the 278-file scope and pm2 reach none. T74b's red came from the `libpath` subtest only.
- SMTC was not used (daemon unhealthy). Render: not inspected.

## Next

Slice 8, generator shape fixes for miss classes (e)-(k): module-object members, default-import calls, CommonJS member aliases, members through a global value, `import.meta` members, events, imported-producer receiver precision (T77-T79, T83-T86). Class (l), the cross-file re-export, is pinned out of reach (T87). It reruns `make check` (about 80 minutes on this machine).

## Recommendation

Continue to slice 8. All three witness blocks pass, the outside ids are 0, and every review is clear. If you want the 58 tooling sites kept in verdaccio's scope, that change must come before slice 9 measures it.

Status: Gates 1-4 APPROVED (Gate 4 update C103, 2026-10-11). Slice 7 is [x], completion commit 23fd9b6. The loop boundary is slice 8. Presentation setting: auto (Markdown).

Sources: 00-status.md Slice 7; 04-slices.md row 7, C99 (2), C101, C103, Witness commands Slice 7, Slice 7 interfaces, row 8; evidence/slice-7.md (Result, What was built, Site changes, Deviations 1-6, Limits 1-8, Rework after code review, Reviews and the main agent's witness); evidence/tdd-slice-7.md.

Continue to slice 8, or what should change?
