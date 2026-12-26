# Slice 1: the tracer - both Express majors pinned, the closure out of the locks, recall per map

## Delivered

One tool package now resolves Express 4 and Express 5, each from its own pinned typing files. The oracle emits Express ids on a fixture. verdaccio's lock no longer carries the closure, and its oracle runs with `--express 5`. Recall counts sites per map. Existing callers: the Node map's pm2 and verdaccio lines did not change by one byte.

```diff
  tools/oracle/javascript/package.json, package-lock.json   + 19 aliases types-express4-*/types-express5-* (39 packages)
  tools/oracle/javascript/jsmap.js   oracle: --surface twice, + --express {4|5}, loadTool(dir, major),
                                     EXPRESS_MODULES, set check (exit 4), expressIdRule, #typings express<N>,
                                     counts express-augment root|deps, express-closure, express-event-generic,
                                     express-fact-name-skipped, express-not-in-surface
  tools/jsdeps.py                    + PINNED_CLOSURE (10 names); TOOL_NAMES; parse_lock refuses them (exit 2)
  tools/oracle/javascript/deps/make-lock.py    drops the closure: "dropped (C14) <name> <version>"
  tools/oracle/javascript/deps/verdaccio.lock  regenerated: 0 added, 9 removed (the closure); mechanical churn
  tools/corpus.py                    + express_major, lock_major, `corpus.py [--locks DIR] express NAME`; Corpus unchanged
  corpus.yaml                        verdaccio express: 5
  tools/recall.py                    + per-map filter; "sites N, inherited K, other-map M, outside 0"
  Makefile regress-javascript        + corpus.py --locks $(JS_LOCKS) express $c before verify
+ tests/javascript/oracle/express/   surface.txt, src/, augment/, deps/node_modules/canary/, two/, deps-two/, paths/
+ evidence/regress-snapshot.sh, evidence/c9-extract.py
```

## Proof

All rows come from witness-1b.log, the main agent's second run after the E6 fix (5,254 s).

| promise | witness | observed |
|---|---|---|
| Node lines byte-identical (E5) | `diff $X/regress-before.txt /tmp/ex-regress-now.txt` | nothing; diff exit 0; 4 `exit=0` |
| both majors resolve | oracle on the fixture, m=4 and m=5 | exit=0, one `#typings express<N>` line, 5 named ids each |
| closure out of every lock | `cut -f1` against the 10 names; `make js-deps` | 0 / 0; `0 9`; exit=0 |
| corpus major | `corpus.py express verdaccio` / `pm2` | `5` / exit=1 |
| per-map counts | `javascript.recall-map.txt` | `sites 3640, inherited 0, other-map 0, outside 0` (pm2), `sites 2308, …` (verdaccio) |
| tests (C73) | `make js-test` | Ran 237 OK; Ran 138 OK (skipped=1); 17 EX rows ok, 0 FAIL/ERROR |

The check that failed before: `jsmap: usage: bad or repeated argument "--surface"` (E1 red). The one skip predates this slice. Least confident 1 (the C34 walk list) is answered: verdaccio's probe TSV differs from the baseline only by the `#typings express5` line, 355 `express-*` count lines and core's one `declare-global` path. The 4 invariant lines (`node-lines`, `pinned-directory`, `no-closure-in-locks`, `site-counts`) take the C74 fallback, so each check is limited to its E-row test or the two corpora. Reviews: code-review SHIP, security round 1 FIX (TEX3, script-form global `Express` augmentation not counted) fixed in jsmap.js and E6 fixtures, then round 2 PASS. QA VERIFIED.

## Limits

- C86: core's own `declare global` stays a Node `declare-global` count. Only its path changes, to `<express5>/@types/express-serve-static-core/index.d.ts`.
- T32, T33 and T72 swap `@types/express` for `@types/cors` 2.8.19. No assertion changed.
- New `corpus.py --locks DIR` option. Without `--express`, any closure package refuses the run (exit 4).
- `express-augment` lines carry origin `root|deps` in the file column, not the file.
- Inherited sites (K) are 0 until slice 2 writes `shape=`.
- The Express id rule is a stand-in. Slice 2's surface must name declarations the same way and reuse `setDigest`.
- Security noted, out of scope: a future Node-only corpus whose dep typings reference `qs`/`send` would be refused (exit 4). pm2 is unaffected.
- All evidence is Manual tier (SMTC unhealthy). Times: baseline 2,392 s, snapshot 1,631 s.

## Next

Slice 2: the Express surface for 4.x and 5.x, with `bases=`, `callback=` rows and the supplement, plus the oracle's shape tags.

## Recommendation

Continue. Every witness step is green, all three reviews pass, and the tracer's riskiest open question (Least confident 1) held on verdaccio.

Status: slice 1 of 12 done; proof line in 00-status.md; commit 213f99b pushed.
Sources: evidence/slice-1.md, evidence/tdd-slice-1.md, 04-slices.md (Slice 1 row, Slice 1 interfaces, C86), 03-program-design.md Least confident 1, 00-status.md
Continue to slice 2, or re-steer?
