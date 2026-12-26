## Delivered

Feasibility round 3 ran its one measured run and printed **GO**. The JS map plan can go on to `make regress-javascript`.

```diff
  feasibility-js.py --corpora pm2 verdaccio --surface coverage/javascript-api-surface.txt --out scan-results/js-map/feasibility
- verdict: map-alone deciding ceiling >= 90.0%       (round 2: verdaccio 81.50% -> STOP)
+ verdict: C109 -- deciding ceiling with overlay >= 90.0, overlay precision >= 95.0,
+          0 outside-surface ids, 0 shape defects; map-alone lines still printed, not deciding
+ overlay: build/overlay_javascript.py build(...) in-process, scanned in its own chunks after the map's
+ new lines: with overlay, precision, uncredited, out-of-scope, overlay-only id, <c>.overlay.tsv
+ Rework 1 (C120): engine error -> exit 1; rules but 0 results -> fails precision; refused overlay rule -> shape defect, STOP
```

The builder file is unchanged, and so is the round 2 command line. The tests are `tests/tools/test_feasibility_javascript.py` (T96, T96b, T96c, T96d, plus T50 and T92 now expecting `GO`). The final run printed `Ran 19 tests in 961.243s`, `OK`.

The run's inputs:
- Base: the hash commit `88895355f22662d39d0da0f51f9e59df7d6067a8`.
- Engine: `1.30.0 ae7b1020506f264c9f1eb31d1bc07bc843df1596028a9ffac2197676190101a3`.
- Run: 2026-10-14 08:08 CEST, `exit=0`.
- Time: the stage times the run logged add up to about 171 s, roughly 3 minutes. That is 61.9 s of empty-target parse, 2.8 s of oracle, 101.3 s of scans, 3.0 s of generation and 1.7 s of rule tests. No end-to-end wall time was recorded.

## Proof

| corpus | map alone | with overlay (bar 90.0%) | overlay precision (bar 95.0%) |
|---|---|---|---|
| pm2 | 96.55% (2354/2438) | 97.91% (2387/2438) | 97.66% (125/128) |
| verdaccio | 81.50% (652/800) | 96.38% (771/800) | 98.17% (429/437) |

Both corpora show 0 outside-surface ids, 0 shape defects and 0 engine errors.

All four stop checks passed (`stop checks failed: none`):
- `map-alone-diff`: `map-alone-same=0`
- `out-of-scope`: `out-of-scope-zero=2`
- `deps`: `deps: pm2=0 verdaccio=0`
- `oracle-differs`: `oracle-same=0`

The run matched slice 11's projection exactly: the ceilings, the precisions, the uncredited splits (pm2 `0`/`3`, verdaccio `5`/`3`) and the overlay-only counts (33 and 119).

**GO rests on D21.** The overlay's facts come from the same checker and typings as the oracle's sites (TJS27, accepted by the user). The measured cost: 22 of verdaccio's 119 overlay-only sites (`stream.Writable.write`) rest on clipanion's `Cli.d.ts`. With the map alone, verdaccio would still be STOP.

Four reading notes on the 66 overlay-only lines:
1. **The SonicBoom cast is credited.** `prettify.ts:110`'s `destination` is `as unknown as WriteStream`. Precision checks that the overlay and the oracle agree on the id. It does not check the label.
2. **`child_process.execFile.__promisify__` is its own id.** Whatever label `execFile` gets does not reach it (`env-info.ts:14`).
3. **`requireModule(path)` reaches `globalThis.require` through `createRequire`** (`loaders/src/utils.ts:38`).
4. **One pm2 point is in a sample app.** `lib/templates/sample-apps/http-server/api.js:5` is real code, but not pm2's own server.

**QA's observation:** pm2's `lib/API/Serve.js:230` is a second use of one id on one line. The script's stated rule labels it `other id`. Precision is unaffected.

**Review path:**
- code-review, phase A: SHIP with two MINORs.
- red-team-6: NEEDS REVISION, findings 1-5, resolved by C120 (Gate 4 re-approved 2026-10-14).
- code-review round 2: SHIP.
- QA: VERIFIED. The GO was rebuilt independently from `sites.tsv` and `overlay.tsv`.

## Limits

- Overlay credit is per line, not per column, so a second same-id use on a line is `no site` (5 on verdaccio).
- The overlay's file drop is the guard against `paths:` suffix matches. It covers only the results the engine reports.
- `overlay scan s` is wall time on a shared machine.
- The precision margin on pm2 is 3 results (red-team-6).

## Next

Slice 13 is `make regress-javascript`. Per corpus it prints:
- recall, map alone and with the overlay (`map TOTAL`, `+overlay TOTAL`, the framework share);
- the floor (`0/0 (no markers in scope)`);
- `source-sink map` and `source-sink +overlay`, with every map-alone function read by hand.

Until the classification slices exist, recall covers only the 9-entry seed map. A Gate 4 update adds those slices after slice 13 (C83).

## Recommendation

Continue. GO cleared both C109 bars on both corpora, every stop check passed, and the run reproduced the projection. The D21 dependence is recorded, and it was accepted when C109 was decided.

Status: slice 12 completed; proof line in 00-status.md (commit 38df42e). Slice 13 remains, then the Gate 4 update (C83).
Sources: evidence/feasibility-3.md; evidence/slice-12.md (Rework 1, Hash commit, Phase B, Overlay-only ids, Read while listing, Reviews and QA); evidence/red-team-6.md; 04-slices.md (C109, C120, row 13, Slice 13 interfaces); 00-status.md (Slice 12 proof).
Continue to slice 13, or re-steer?
