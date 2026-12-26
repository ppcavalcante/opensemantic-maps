# Slice 3: Express generator forms on a fixture map; rule ids carry the map stem

## Delivered

The generator now writes Express rules from a fixture map. Handler parameters on claimed receivers, and the typed, chain, optional-chain, module and maker forms, all get points. A map whose surface is not the Node surface gets ids under its stem, `poi-javascript-ext-express-<role>-<facet>--…`. For existing callers, no Node, Go, Python or Java generated file moved, and the regress diff is empty. The only signature change is `rule_id(lang, lab, api, stem=None)`.

```diff
  build/generate.py          rule_id(lang, lab, api) -> rule_id(lang, lab, api, stem=None)
                             build passes stem when the map's surface is not BASE_SURFACE (Deviation 1)
  build/lang/javascript.py   + express_member_branches: typed | inter | maker | handler, each with one chain call
                             + handler form from callback= rows (handler_groups, callback_pairs, route_receivers)
                             + EXPRESS_MAKERS (express(), Router()), producer kind mcall; makers guard on `express` only
                             + guards: `express` and `express-serve-static-core`, bare only (C37)
+ tests/tools/fixtures/express-map/   generate/javascript-ext-express.yaml (9 entries, 10 labels), hostile/, src/
  tests/tools/test_lang_javascript.py, test_generate_javascript.py   + E17 (2), E18-E22, E24 (4)
```

**Least confident 3 held.** On the pinned engine, typed metavariables inside a route call's function literal match generic annotations (`Request<{ id: string }>`) and two-member intersections in either order. A three-member intersection (`Request & A & B`) does not match, and that is now a stated limit.

## Proof

All rows come from witness-3b.log, the rerun after rework 1 (`witness-exit=0 seconds=5532`).

| promise | witness | observed |
|---|---|---|
| generate; nothing generated moved (E23) | `make generate && make validate drift`; `git status`; `git diff $B` | exit=0 / 0 / exit=0 |
| tests (C73) | `make js-test` | Ran 261 OK; Ran 144 OK (skipped=1); 0 FAIL/ERROR; no missing row |
| Node lines unchanged | regress diff | 4 `exit=0`; diff prints nothing |
| invariant `no-typings-text` | `grep -cE` | 1 (C74 fallback: E24's test) |

**The round-1 MAJOR bug.** The `.route(…)` hop and the member chain both used `$CM`, so a chain in a handler on a `.route(…)` receiver got no point. Red: `app.route('/x').get((req, res) => { res.status(200).json(1); })` (chain.ts lines 13 and 14, chain.js line 13) had no `json` point. The hop now uses `$RC`. `audit.py` expands 6,904,576 conjunctions and finds 0 regex conflicts. With `$CM` put back, it reports 264 conflicts per Response member. Reviews: code-review FIX, then SHIP in round 2; security PASS; QA VERIFIED.

## Limits

- **Rule size (open decision).** There are 108 branches per `express.Request.body` and `express.Response.json` rule. The source role file is 25,334 lines for 3 rules. A verdaccio scan with the 10 fixture rules took 8.69 s, against 197.8 s for js-map slice 25's whole Node scan. Slice 4's C76 time watch measures the committed map's cost. slice-3.md does not record whether code review looked for a cut.
- **C37 (open).** A `Router` named import from `express-serve-static-core` still gets its own `express.Router` point (modules.{js,ts} line 18). C37 allows this, and QA found no broken row. Since rework 4, the value it makes is not claimed.
- Carried: (a) a parameter or local named `express` or `Router` still counts as the import; (b) a reassigned handler parameter keeps its claim.
- Other limits: a chain of two calls gets no point, and neither do `next(err)`, rest or destructured handler parameters, or `res?.json(x)`. The 67 fixture-rule points on verdaccio were not read.
- QA for slice 4: the overlay must use generate's surface criterion (`id_stem`), so that overlay ids match rule ids.

## Next

Slice 4: the seed Express map runs end to end on verdaccio. It generates rules and fixtures that pass, the overlay and recall accept it, and the regress prints the Express lines while the Node lines stay byte-identical. Slice 2's finding 2 (an excluded `inherited` row whose Node parent is mapped) is still due before slice 7.

## Recommendation

Continue. Every witness step is green, the MAJOR finding is fixed and audited, and Least confident 3 held. On rule size, let slice 4's time watch on the real map decide rather than give up precision now. Re-steer if the three-member intersection or C37's `Router` point is not acceptable to you.

Status: slice 3 completed (router complete-slice succeeded); commit 4ffd79c pushed.
Sources: evidence/slice-3.md, 04-slices.md (Slice 3 row, Slice 3 interfaces, C76), scan-results/express-map/witness-3b.log, show-me-slice-2.md
Continue to slice 4, or re-steer?
