## Delivered

Phase 7 is done. C6, as amended by C114, is met: `maps/javascript.yaml` decides every one of the 17,120 surface symbols (950 mapped, 16,170 excluded, 0 unreviewed). Slice 25 measured this again and wrote it into the docs. No tool, build, test or generated file changed, and no signature changed. The map's only change is its header comment: the seed markers were already gone (Deviations 3).

```diff
~ maps/javascript.yaml                    header comment only: "no seed entry is left provisional (slice 25)"
~ docs/BASELINES.md                       + "JavaScript — the Node.js map, Phase 7 baseline (2026-10-21)"
~ docs/DECISIONS.md                       + D26 "The JavaScript/TypeScript map"
~ docs/TOOLING.md                         JS targets, recall.py --overlay, compose.py --map-only, floor.py --ext, jsmap.js, jsdeps.py
~ CLAUDE.md                               Phase 7, repo layout, Next item 5, Known limits JavaScript (a)-(j)
+ docs/plans/js-map/evidence/slice-25.md  witness, C6 measured, 67 read lines, 22 carried limits
  rules/, tests/, coverage/               unchanged (`make generate` moved no file)
```

## Proof

| C6 part | witness | printed |
|---|---|---|
| (1) every name decided | `coverage.py --list unreviewed` | `exit=0`, `0` ids |
| (2) +overlay recall >= 90.0%, map alone beside it | `make regress-javascript` | pm2 1475/1499 98.4% (map 1470/1499 98.1%), precision 100.0%; verdaccio 476/497 95.8% (map 398/497 80.1%), precision 99.8% |
| (3) every `source-sink` function read | sum of `source-sink +overlay` against `- read:` lines | `67` = `67` (pm2 66, verdaccio 1) |
| (4) cross-check, re-run | slice 24's tool | `in-scope names the map cannot classify: 0` |

- CI: `make generate && JS_REQUIRED=1 make check` exited 0: `Ran 603 tests`, `OK (skipped=113)`, `passed=304 failed=0`.
- Regress diff: Go/Python/Java empty (3 `exit=0`, 18 `sha256`).
- Floor: `0/0 (no markers in scope)` on all 4 lines.
- Docs: each of the 22 carried rows appears in CLAUDE.md's Known limits.
- The read verdicts are carried forward, because the point sets are byte-identical (`cmp`) to slice 24's. Five were re-read at the pin.
- Reviews:
  - Code review: SHIP with 4 MINORs, fixed in `7d5ec6c`. The fixes dropped unsourced timings, added the overlay-57 derivation, corrected the time-watch scope and marked `FileHandle.writer` open.
  - QA (`sf-verification`): VERIFIED.
  - Security: not run, because no tool code changed.

## Limits

All 22 carried limits are in CLAUDE.md, Known limits JavaScript (a)-(j). The headline ones:

- [!] (a) The deciding +overlay recall leans on the oracle, whose facts build the overlay (D21's cost, C111, accepted in C114). Map alone, verdaccio is 80.1%; 65 of its 99 misses are express handlers' `req`/`res`.
- [!] (c) A regular-expression literal's `.test(s)` gets no point (pm2 16 of 22, verdaccio 9 of 10 sites). So `sink − sanitizer` over-reports where a literal regex guards a sink (`PM2IO.js:372`).
- [!] (i) Neither corpus uses tls, http2, quic, dgram, dns, sqlite, Web Crypto, the KDFs, signatures and keys, the decompressors, `v8`, `node:test` or `async_hooks`. Those labels are checked by fixtures and probes only, and the floor is 0/0.
- (b) Receivers with no producer in the file get no point. (d) Some labels carry a confirmed cost; `FileHandle.writer` is still open. (j) Times come from one run on a loaded machine (load average over 21).

## Next

The Factory's work is complete. All four Gates are approved and slices 1–25 are checked in `00-status.md`. Two steps are left for you: accepting Phase 7, and merging `js-map` into `main`, which has not been done. The follow-ups are "Next" item 5 in CLAUDE.md:
- (a) Express framework map first, then got, pino and the DOM.
- (b) A third corpus that uses tls, http2, crypto, sqlite or zlib.
- (c) Generator forms for option keys, regex-literal `.test` and slot assignment.
- (d) The `FileHandle.writer` label question.

## Recommendation

Accept and merge. C6 is met on every part. The checks, the regress diff and the 67/67 read match are clean, and QA re-ran the counts. The limits are recorded and their trust risks are flagged above. Slice 25 has no classification judgement calls, so no C-row needs your confirmation.

Slice 25 is complete; its proof line is in `00-status.md` at `d078519`.

Sources: `evidence/slice-25.md` (Status, Witness results, C6 measured, Recall, Floor, source-sink hits read, Carried limits, Files, Deviations, Limits, Bounded witness); `00-status.md` (Gates, slice 25 proof line); `04-slices.md` row 25, C121, C149; `01-product.md` C6, C114; CLAUDE.md Phase 7, Next item 5, Known limits JavaScript (a)-(j); `git log 53a930a..d078519`.

Accept Phase 7 and merge js-map into main, or re-steer?
