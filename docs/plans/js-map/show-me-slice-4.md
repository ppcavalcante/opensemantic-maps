# Slice 4: the anchor lister anchors every JS/TS point

## Delivered

`jsmap.js anchors` gives each JS/TS point its innermost enclosing function, and `feed.py --anchors` uses it. The lister parses each listed file on its own and prints one line per function-like span. feed takes the innermost span that holds the point, or `<module>` at 1:1. It counts each disagreement with the engine's anchor as `js_anchor_mismatch`. The Go, Python and Java records are built in the same key order as before. Only JS records carry `function_column`.

```diff
  tools/oracle/javascript/jsmap.js   # + anchors --tool DIR --root DIR --files LIST; readList refuses non-canonical lines (C17, C28, C35, C47, C56)
  tools/feed.py                      # + --anchors FILE, js_name, JS is_test, function_column; $F/func branch .go only (C47, C56, C71)
+ tests/javascript/anchors/          # src/a.js (probe-3), src/b.js (red-team-1 F5), execsync.yaml, reserved/, deep/
  tests/tools/test_jsmap.py          # Anchors: T11b T15c T16 T17 T18
  tests/tools/test_feed.py           # JavaScript: T36 T37 T38 T39 T61a
```

| point | function | start | engine before |
|---|---|---|---|
| a.js:2 | `<module>` | 1:1 | no context |
| a.js:3 | `named` | 3:1 | a context, same start |
| a.js:4 | `arrow` | 4:15 | no context |
| a.js:5 | `<anonymous>:5` | 5:22 | no context |
| a.js:6 | `K.m` | 6:11 | `m`, same start |
| a.js:7 | `module.exports` | 7:18 | no context |
| b.js:3 | `<anonymous>:3` | 3:24 | `outer` (2:1), the one mismatch, as C47 intends |

On the corpora the lister found 1,637 spans in pm2 and 2,889 in verdaccio, with 0 `anchor-failure` lines. That is measurement for slice 7, not a witness.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| (1) JS tests (C85) | `make js-test` | exit=0, both runs `OK`; T11b T15c T16 T17 T18 T36 T37 T38 T39 T61a ok |
| (2) 7 distinct anchors | the anchors scan through `feed.py --anchors` | `7 findings, 0 errors`; `{"total":7,"unlabelled":7,"js_anchor_mismatch":1,"emitted":7}`; 7 records, 7 distinct keys |
| (3) Go/Python/Java unchanged (C84) | `regress-snapshot.sh`; `diff regress-before.txt` | 3 `exit=0`, 18 `sha256`, diff empty |

The main agent reran (1) to (3) on the rework commit `608d380`. Red before, T37: `AssertionError: Lists differ: [('src/a.js', 2, None, None, None, 'package'), ...`. Each cycle has one line in `tdd-slice-4.md`.

Code review returned FIX FIRST at `4a8301f`. The MAJOR finding: a `./src/a.js` LIST line silently anchored a whole file's points to `<module>`. There were also 2 MINOR findings: the name cap counted different units in the lister and feed, and the `.go`-only `$F` branch was not pinned by a test. After the rework, code review returned SHIP at `608d380`.

Security had no SMTC for the whole slice: its daemon dies on the first query in this repository. Both rounds used native reads and executed probes instead. Round 1 returned FIX (MINOR): column time was quadratic on minified one-line files. A file of 160,000 functions on one line took 10.71 s before the fix and 0.50 s after. Round 2 found one new MINOR, recorded as Limit 1 under the two-round cap. QA returned VERIFIED at `0032a0b`.

## Limits

- **Four deviations go against approved decision text.** They are recorded only in slice-4.md:
  - **4, against your Gate 2 answer (C17).** C17 names a callback `<anonymous>` with its line. Instead, a named function expression passed as a callback takes its own name: `on('x', function handler(){})` is `handler`. Also beyond C17's list: `export default` gives `default`, a computed key prints as `[<source text>]`, and an assignment target is named by its dotted text (`CLI.prototype.trigger`).
  - **3, against C35's "TypeScript's 0-based positions converted".** Columns use the engine's units: UTF-8 bytes, on lines split at LF only. This was chosen so that lister and engine positions match.
  - **6, against C28's "JSON-escaped and quoted".** Names are escaped but not quoted.
  - **1.** feed exits 2 for a scan that has JS points and no `--anchors`. The alternative was to anchor every point to `<module>`.
- **1:** a file listed twice under a case or Unicode-normalisation variant of its name is not refused. Neither corpus can trigger it: 0 case-variant duplicates and 0 non-ASCII paths. The fix is `fs.realpathSync.native`, which was not applied.
- **2:** feed cannot count JS files that the lister never listed.
- **3:** columns can drift in a file that is not valid UTF-8.
- C47's innermost span splits a source in `outer` from a sink in a callback inside it, so `source-sink` misses that co-location.
- Render: not applicable (Markdown).

## Next

Slice 5: the generator and a seed map with one entry per surface kind (C88). Go, Python and Java stay unchanged.

## Recommendation

Continue to slice 5, accepting deviations 1, 3, 4 and 6 as recorded. All three witness blocks pass, code review is SHIP, security has no blocking finding and QA is VERIFIED. If you want C17 kept literally (`<anonymous>:<line>` for every callback), that change must come before slice 5.

Status: Gates 1-4 APPROVED 2026-10-08. Slice 4 is [x], with completion commit d07971d and proof commit 803f0dc. The slice's commits are 4a8301f, 608d380, 0032a0b, d07971d and 803f0dc, all pushed. The loop boundary is slice 5.

Sources: 00-status.md Slice 4; 04-slices.md slice 4 row, Slice 4 interfaces, Witness commands Slice 4; evidence/slice-4.md (What was built, Witness, Deviations 1-11, Rework, Limits carried forward, Reviews); evidence/tdd-slice-4.md; 02-architecture.md C17, C28, C35; 03-program-design.md C47.

Continue to slice 5, or what should change?
