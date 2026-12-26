# Slice 4: the seed Express map end to end on verdaccio: overlay, credit, C9 and claimed lines, by-origin

## Delivered

A second JS map now runs end to end. The seed `maps/javascript-ext-express.yaml` generates rules and fixtures that pass, and the overlay and recall accept it. The regress prints Express TOTAL, claimed, C9 and by-origin lines, and the Node lines stay byte-identical.

```diff
+ maps/javascript-ext-express.yaml       20 entries (21 labels), 1 exclusion (express.Response.json), each `seed, provisional (C77)`
+ rules/javascript-ext-express/          GENERATED: poi-{config,entrypoint,sink,source}.yaml, 21 ids `poi-javascript-ext-express-…`
+ tests/javascript-ext-express/          4 hand fixtures (.ts only); generated/poi-*/01.{js,ts}
+ coverage/javascript-ext-express-coverage.json   394 symbols: mapped 20, excluded 1, unreviewed 373
  build/overlay_javascript.py   build(tsv, root, surface_path, entries="surface", built_ins=frozenset(), *, base=None); --base FILE
  tools/recall.py               inherited-site credit, one point to one site; --c9; claimed map-alone; no-callback-row; shapes
  tools/compose.py              + --by-origin
  Makefile                      per-map lists (Express: verdaccio), JS_RULES, GO_RULES, both surfaces for the oracle, --c9
```

Existing callers keep their behavior. The Node overlay ids and the `--entries surface` ids are unchanged. `build/overlay.py` needed no change, and compose's output without the flag is unchanged. The only signature change is the `base=` keyword. Before the change, recall counted the inherited sites in N and K but in no denominator, so the two `express.Request.headers` points were over-matches (E33 red). E33 passes now.

## Proof

Witness: `scan-results/express-map/witness-4.log`, `witness-exit=0 seconds=12801`.

| promise | witness | observed |
|---|---|---|
| second map generates and checks | `make generate && JS_REQUIRED=1 make check` | exit=0, `--- passed=316 failed=0 no-fixture=0 ---`; 4 rule files, 21 ids, 0 outside the stem; 22 seed markers |
| nothing else generated moved | `git diff $B …`; `git status --porcelain` | exit=0 / 0 |
| tests (C73) | `make js-test` | 2 OK lines, 0 skipped/FAIL/ERROR rows, none of the 13 E-rows missing |
| Express recall, verdaccio | `make regress-javascript` | map 147/212 69.3%; +overlay 206/212 97.2%; claimed map-alone 147/149 98.7% |
| C9 rows | same | c9 overlay 61/65 (C29 (1) bar: at least 59); c9 claimed-map 19/21; Express points removed: 57/65 |
| Node lines unchanged | regress diff | 4 `exit=0`, diff prints nothing |
| reads (C79 (4)) | `comm` on needed vs read | 4 needed, 0 missing |
| invariant `one-to-one-credit` | `grep -cE` | 1 (C74 fallback: E33's test) |

**The rule-size decision carried from slice 3 now has measurements.** The slowest rule-test pair took 4.51 s, against a watch at 150 s. The scans took 119.9 s on pm2 and 118.4 s on verdaccio, against 900 s. The ~108-branch Request and Response rules are 6 of the 21 rules, and the evidence finds that no cut is needed at this seed size.

**Read finding.** One finding in verdaccio's `packages/plugins/audit/src/audit.ts` `fetchAudit` is withheld pending disclosure. The other three reads (`render-web.ts:32`, `readme.ts:62`, `sidebar.ts:32`) found no flow.

## Limits

- **The seed labels are not measured, and code review flagged them as convention breaches.** They are provisional until slices 7–10:
  - `express.Request.headers` keeps source/network, which `response-is-network` reserves for an outbound response (slice 7).
  - `express.json()`/`urlencoded()` are labelled sink/deserialize, against `effect-not-constructor`.
  - `express.Application.get` also matches the one-argument settings getter `app.get('title')`.
- **C37 has no owner.** `no-callback-row` is a lower bound, so verdaccio's `0` is a weak negative (QA gap 1).
- **4 MINORs, carried and not fixed:**
  - (1) the lower bound above: mutation M4 survives E35;
  - (2) a trailing `--c9` with no file exits 0;
  - (3) the equal-facet credit is untested on the Express TOTAL line: M2 survives E33–E35;
  - (4) inherited shape tags are last-wins (`tools/recall.py:450`).
- There are 3 `express.Request.query` over-matches at `stage.ts:220`/`221`. They come from the oracle's split, not a wrong label.
- In +overlay, one use can carry an Express point and a Node point at once (by-origin `mixed 3`).
- The one-to-one matching cost on growthbook has not been measured yet (slice 5).

## Next

Slice 5: growthbook is pinned and its lock reviewed. Its oracle runs under the limits, with heap and time recorded and no site from `src/enterprise`. Both maps report on growthbook, and the Node map's growthbook line is new. Slice 2's finding 2 (an excluded `inherited` row whose Node parent is mapped) is still due before slice 7.

## Recommendation

Continue. Every witness step passed, and the reviews returned code-review SHIP, security PASS and QA VERIFIED. The C9 overlay bar is met on the seed map, and its cost is far below every watch. Re-steer if you want C37's lower bound or the 4 MINORs owned before growthbook adds a second Express corpus.

Status: slice 4 completed (router complete-slice succeeded); commit 0ddb5d3 pushed.
Sources: evidence/slice-4.md, evidence/tdd-slice-4.md, 00-status.md, 04-slices.md (rows 4–5, Slice 4 and 5 interfaces), scan-results/express-map/witness-4.log, show-me-slice-3.md
Continue to slice 5, or re-steer?
