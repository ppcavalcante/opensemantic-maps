## What problem do we have?

Gates 1–3 approved the Express map, `maps/javascript-ext-express.yaml`, with its contracts and tests. Gate 4 sets the build order. The classification work (slices 7–10) should only start after the oracle, surface, generator, overlay, growthbook and a feasibility report are proven. Through all twelve slices, the Go, Python, Java and Node numbers must not move.

## How will we solve it?

Twelve slices in build order. Each one has a direct witness that fails today and passes once its outcome holds.

| # | Outcome | APIs used or changed | Witness | Temporary limit |
|---|---|---|---|---|
| 1 | Tracer: one tool package resolves Express 4 and 5; Express ids on a fixture; closure out of verdaccio's lock; per-map recall counts | `jsmap.js oracle --express`, `jsdeps.PINNED_CLOSURE`, `corpus.py express`, `recall.py` | Regress diff empty (E5); 5 named ids per major; `--express` refused today | Fixture surface until slice 2; no Express surface in the regress until slice 4 (C78 (1)) |
| 2 | Express surface for 4.x + 5.x: `bases=`, `callback=` rows, supplement; shape tags | `make surface-express`, `build/surface_express.py`, `parse_callback`, `Index(surface, base)`, `validate.py` | Rebuild byte-identical; 0 ids shared with the Node surface; shape fixture equals its TSV | none |
| 3 | Generator writes Express forms; rule ids carry the map stem | `build/lang/javascript.py`, `rule_id(lang, lab, api, stem=None)` | `make generate` moves no generated file (E23) | Fixture map only (C78 (2)) |
| 4 | Seed map end to end on verdaccio: overlay, credit, C9 and claimed lines, by-origin | seed map (C77), `overlay_javascript.build(…, *, base=None)`, `recall.py --c9`, `compose.py source-sink --by-origin` | `JS_REQUIRED=1 make check` `failed=0`; one Express block | Express list is `verdaccio` until slice 5; seed entries provisional |
| 5 | growthbook pinned and its lock reviewed; oracle heap and time measured | `corpus.yaml` (`express: 4`), `growthbook.lock`, `paths/growthbook.json` | Oracle under `limit.py`, seconds and max RSS recorded, 0 `src/enterprise` sites | none |
| 6 | Feasibility report; **you decide GO or STOP** (C71) | `make feasibility-express`, `evidence/probe-map.yaml`, `class-groups.py` | The C78 (6) lines; one `verdict:` line | Probe map never generated into `rules/` |
| 7 | `express.Request` decided (sources); **you confirm judgement calls** | map only | Classification witness N=7: 0 unreviewed, no seed marker | Later slices' ids stay unreviewed |
| 8 | `express.Response` decided (sinks and outputs); **you confirm** | as 7 | N=8 | as 7 |
| 9 | App, router, route and handler types decided (entrypoints, middleware); **you confirm** | as 7 | N=9 | as 7 |
| 10 | Every remaining id decided; **you confirm** | as 7 | N=10, plus 0 unreviewed over the whole map | none |
| 11 | Bundled-rule cross-check; waits for your answer on slice 10 (C80 (4)) | `crosscheck-express.py` | `in-scope names the map cannot classify: 0` | none |
| 12 | Done: both bars on verdaccio, growthbook and the 65 rows; docs | seed markers removed; BASELINES, D27, TOOLING, CLAUDE.md | +overlay and claimed map-alone ≥ 90.0%; C9 ≥ 59/65; 0 seed markers, 0 open watches | none |

The refinements you approve with this Gate (C78):
- (1) Slice 1 runs `--express` with only the Node surface. Express-pinned declarations count as dependencies, and fixtures take their Express ids from `tests/javascript/oracle/express/surface.txt`.
- (2) The committed map, `rules/javascript-ext-express/` and the generated fixtures first appear in slice 4 (C27).
- (3) Recall prints its counts line separately, so the Node `TOTAL` lines stay byte-identical. (4) The 65 C9 rows are extracted in slice 1, before any product change.
- (5)–(8) The corpus lists, the feasibility lines, `class-groups.tsv` and the cross-check flags.
- (9) growthbook's heap and time are measured in slice 5, not at the tracer. This still comes before feasibility and before any classification.

## How will we confirm it is solved?

Everything below is planned. Nothing has run yet.

```text
Go/Python/Java + Node map's pm2, verdaccio lines -> unchanged -> C72 regress diff against
    evidence/regress-before.txt (taken on ba7f661): full in slices 1-5 and 11, --js-only in 6-10 and 12
03 test rows -> each prints "... ok"     -> test_EX_E<N> under make js-test (C73)
deferred invariants -> one line each     -> node-lines, pinned-directory, no-closure-in-locks,
    site-counts (1), disjoint-surfaces (2), no-typings-text (3), one-to-one-credit (4) (C74, C79 (5))
new source-sink functions -> all read    -> comm against source-sink-before.tsv (67 keys) prints 0 missing (C79 (4))
recall and time -> recorded per slice    -> C76 block: a watch opens over 150 s rule-test or 900 s scan/oracle,
    or under 90.0% from slice 7; slice 12 refuses an open watch
seed map -> each entry re-decided        -> 0 `seed, provisional (C77)` among slice N's ids; exact-id exclusions (C82 (4), C84)
```

Reviews (C75 as amended by C79 (3)):
- Slices 1–5 and 11 get code-review and security, bounded to two rounds. Slice 1 covers TEX1, TEX2, TEX3, TEX5, TEX10, TEX11 and TEX15. Slice 4 covers TEX6 and TEX12–TEX14. Slice 11 covers TEX7 and TEX16.
- Slice 6 gets code-review.
- Slices 7–10 get QA plus an independent label review against `schema/roles.yaml`.

Recommendation: approve. The order keeps C27's rule that every tool, growthbook's cost and the GO/STOP come before any classification. All review findings are adopted as C-rows (C79–C82, C84).
Limits: 03's Least confident 1 (C34 walks against E5), 3 (typed metavariables inside route calls) and 5 (growthbook's heap and time at 284k LOC) are still open. Slices 1, 3 and 5 decide them. The full regress snapshot runs the Go, Python, Java and Node regresses in each of slices 1–5 and 11 on a shared machine, and the document gives no time estimate for it. QA ran no witness, and SMTC was unhealthy, so all evidence is Manual tier. QA N1 is open and non-blocking: the seed glob test checks `*` but not `?` or `[`.
Gate 4 QA: READY at round 5. Rounds 1–4 were REVISE (G4Q-1 to G4Q-19, fixed as C80, C81, C82 and C84), and you agreed to rounds 4 and 5 past the round limit (C83, C85). red-team-5 came back NEEDS REVISION with six findings, adopted as C79. Gates 1–3 were approved on 2026-10-22. READY does not mean approved.
Sources: 04-slices.md (C70–C85, slice table, Witness commands, Slice interface details); gate-4-qa.md; evidence/red-team-5.md; 03-program-design.md (Least confident decisions).
Approve Gate 4, or what should change?
