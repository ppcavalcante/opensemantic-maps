# Slice 11: the overlay builder, plus the C117 oracle change

## Delivered

A new `build/overlay_javascript.py` turns the oracle's `#fact` lines into per-file rules that match only the receiver (`$R`) or callee (`$F`) a fact names. C117 also changes the oracle: `jsmap.js` now gives a use of a `--deps` interface member that redeclares a Node member a site under the Node id, with its `#framework` line. Go's `build/overlay.py` is unchanged (`git diff --exit-code` exit 0).

```diff
+build/overlay_javascript.py              build(tsv, root, surface_path, entries="surface", built_ins=frozenset()) -> Overlay | Refused
 build/lang/javascript.py                 + receiver_forms(sym, idx, write=False, guard=(), args=(), callee=False)  (adds lines only; generator output does not move)
 tools/oracle/javascript/jsmap.js         + redeclared(s, recvType, name, flags) in sitesOf  (C117, C118 (1))
+tests/tools/test_overlay_javascript.py   15 tests: T93 T93b T93c T93d T94 T95 T95b T95d
 tests/tools/test_jsmap.py                + T90e;  tests/javascript/oracle/facts/: src/redecl/a.ts, redecl-deps/
 Makefile                                 JS_TEST_MODULES += test_overlay_javascript
+docs/plans/js-map/evidence/overlay-projection.py   (diagnostic)
```

The overlay over every non-built-in surface id: pm2 has 2,218 rules and verdaccio 6,244, with 0 refused. The projected round 3 scans take 92.6 s and 70.1 s, against `SCAN_SECONDS` 1,800.

## Proof

| Promise | Witness | Observed |
|---|---|---|
| First projection | (5), first run | BLOCKED: verdaccio overlay precision 93.24%. 21 of 29 uncredited results were Express-redeclared members (`Request.url`/`.method`, `Response.headersSent`) |
| C117 + C118 fix | (2b) oracle rerun | 30 added `#framework` sites on verdaccio, 0 on pm2, 0 outside the surface; no round 2 line lost; deciding sites unchanged (pm2 2438, verdaccio 800) |
| Final projection (C109 bars: ceiling >= 90.0%, precision >= 95.0%) | (5) | pm2 ceiling 97.91%, precision 97.66%; verdaccio ceiling 96.38%, precision 98.17% |
| Overlay parses | (3) engine parse | pm2 2218, verdaccio 6244 rules, 0 refused |
| Tests | (1) `make js-test` | exit 0, both OK, T90e T93 T93b T93c T93d T94 T95 T95b T95d ok |
| CI contract | (2) `make check` | exit 0 after 4,231 s (4230.89 s), 508 tests OK, rule tests passed=98 failed=0, no generated file moved |

Still uncredited, each read on its corpus line: verdaccio has 5 same-line surplus results (`storage-utils.ts:592/593`, `storage.ts:2100`, `audit.ts:81`, `final.ts:44`) and 3 other-id results (`base.ts:55/57`, `search.ts:107`); pm2 has 3 other-id results (`lib/API.js:289/294`, `lib/API/Serve.js:230`).

This is a diagnostic projection, not a verdict. Slice 12's single hash-pinned run is the real verdict, and it can still STOP.

Review path: code review returned SHIP twice. Security returned FIX (MINOR), then CLEAR after the backslash and glob scope fixes (Rework 1). C119 corrected the T90e row (the `l.url` site). QA: VERIFIED.

## Limits

- A `paths:` include matches by suffix (T93b: `deep/packages/x/b.ts`), so the `overlay_file` drop in slices 12 and 13 is the guard.
- The invariant is an existing check, not KEEP, because SMTC is unhealthy.
- `feasibility-js.py`'s `read_oracle` (line 205) skips a `#fact` line before checking its column count; carried to slice 12.
- TJS27: recall with the overlay is not independent of the oracle (D21); an accepted risk owned by the user.

## Next

Slice 12, feasibility round 3: one hash-pinned run of `feasibility-js.py` on pm2 and verdaccio, GO or STOP per C109. A STOP goes to the user (C82). Slice 13 follows on GO.

## Recommendation

Continue. Every witness passed, the reviews ended SHIP/CLEAR/VERIFIED, and the projection clears both C109 bars with room. The open limits belong to slices 12 and 13, which hold their guards.

Status: slice 11 complete, proof line in 00-status.md (commit 1cde911); slices 12 and 13 remain.

Sources: evidence/slice-11.md; evidence/tdd-slice-11.md; 04-slices.md row 11, C109, C118, C119, Slice 11 witness; 03-program-design.md C117; 00-status.md.

Continue to slice 12, or re-steer?
