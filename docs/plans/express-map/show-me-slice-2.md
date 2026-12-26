# Slice 2: the Express surface (4.x and 5.x merged), shape tags, cross-surface validate

## Delivered

`make surface-express` now writes the Express surface: 394 items, 19 of them from the supplement, 59 with `callback=` and 165 `inherited`. It shares 0 ids with the Node surface. The oracle tags every Express site with `shape=<tag>`, and validate checks the cross-surface rules. No map uses the surface yet. For existing callers, the regress diff is empty and no line of the Node map moved. Without `--express`, no oracle line changes.

```diff
  tools/oracle/javascript/jsmap.js   + surface --express {4|5} (exit 2/3/4), callback= rows, inherited rows;
                                     oracle --express: + 5th column shape=<tag>; checkExpressSet (moved, unchanged)
+ build/surface_express.py           merges both majors (since=, removed=express5); MERGED (C87), SOURCES (C88); exit 3
+ coverage/express-4x-supplement.txt 19 rows: 17 removedMiddlewares, express.Application.del, express.Route
+ coverage/javascript-ext-express-api-surface.txt   394 items (generated)
  build/common.py                    + vkey("express4"), parse_callback, format_callback
  schema/map.schema.json             JavaScript as_of ^(node|express)[0-9]+$
  build/lang/javascript.py           VALUES + callback, source; BASE_SURFACE; Index(surface, base=None)
  build/validate.py                  + cross_surface: disjoint ids, bases= chains, callback= ids, parent labels
  Makefile                           + surface-express (env -u NODE_OPTIONS); test_surface_express in JS_TEST_MODULES
+ tests/javascript/oracle/express/shapes/, surface-runs/;  tests/tools/fixtures/express-map/
```

Your two answers from this slice are in:
- **C87:** only the 2 ids in `MERGED` may differ between majors, and each must keep its listed details. These are `express.Application.router` (4.x `-`, 5.x `type=express.Router;callable`) and `express.Request.host` (`deprecated` in 4.x only). Any other difference exits 3, and so does a listed id whose details no longer match the list.
- **C88:** `express.Application.del` (4.x only, `removed=express5`) and `express.Route` (both majors) are supplement rows. The sha256 of each source file is pinned in `SOURCES`, and a mismatch is refused.

## Proof

All rows come from witness-2.log, the main agent's full run after C87 and C88 (exit 0, 5,518 s).

| promise | witness | observed |
|---|---|---|
| surface builds (before: no such target) | `make surface-express` | `394 items (19 from the supplement)`, 2 `facts merged` lines, exit=0 |
| ids, bases, callback, headers | `uniq -d`; 6 names; `bases=http.IncomingMessage`; `get` row; 4 headers | 0 / 6 / 1 / 1 / 1 1 1 1 |
| rebuilt byte-identical (E14) | `cmp` after a second build | exit=0 |
| disjoint surfaces (C18) | `comm -12` of both surfaces | 0 |
| shape tags | `diff expected.tsv shapes.tsv` | nothing |
| validate and drift | `make validate drift` | exit=0 |
| tests (C73) | `make js-test` | Ran 250 OK; Ran 144 OK (skipped=1); 0 FAIL/ERROR; no missing row |
| Node lines unchanged (C72) | regress diff | 4 `exit=0`; diff prints nothing |

The check that failed before is E14: `ModuleNotFoundError: No module named 'surface_express'`. Least confident 2 held: `use` carries `0+:…|1+:…`, `param` carries `1:5=express.Request,express.Response,express.NextFunction,-,-`, and the fixture tags `inline-route` and `untyped-receiver` as expected. The `disjoint-surfaces` invariant uses the C74 fallback (E28, plus the witness's `comm`). Reviews: code-review SHIP with 5 MINOR findings carried, security PASS in round 1, QA VERIFIED.

## Limits

- **Deviation 6 / finding 4 (QA asks you to see this).** E27 says to refuse "an index past the callable's parameters". It was implemented as refusing a type list longer than its arity, because the surface does not record how many parameters the route callable itself has. So `parse_callback` refuses `1:2=express.Request,express.Response,express.NextFunction`, but `callback=9+:2=-,-` on a 2-parameter method parses and validates. QA ruled this non-blocking.
- **Finding 2 (carried; must close before slice 7).** `cross_surface` checks labels on entries only. Validate does not refuse an Express map that *excludes* an `inherited` row whose Node parent is mapped (the second half of js-map C34 (2)), because `check_entries` builds `Index(surface)` without the base.
- The other carried findings: the C87 "listed id in one major only" refusal is untested; a `/` inside a callback type gets a misleading refusal; `detail()` merges callback runs first-wins with no conflict refusal; a forged supplement row passes unless the typings also produce that id, so the supplement is reviewed by hand (C53).
- Shape tags: `typed` applies to parameters only, so an annotated variable is tagged `other`. `req.app.get(…)` is also `other`. Inherited rows exist only on `Request`, `Response` and `Application`.
- Deviation 9: `generate.py` now loads the Node surface for any JavaScript map that uses another surface. No such map is committed yet, and the generator is slice 3's work.

## Next

Slice 3, the generator: it writes Express rules from a fixture map (handler parameters on claimed receivers, and the typed, chain, module and maker forms), with rule ids that carry the map stem. No Node, Go, Python or Java generated file may move.

## Recommendation

Continue. Every witness step is green, all three reviews pass, and C87 and C88 are delivered as you decided them. Finding 2 has a deadline (before slice 7) and does not block slice 3. If you think deviation 6 is the wrong reading of E27, now is the time to re-steer.

Status: slice 2 of 12 done; proof line in 00-status.md; commit fa628ed pushed.
Sources: evidence/slice-2.md, 04-slices.md (Slice 2 row, Slice 2 interfaces, C87, C88), scan-results/express-map/witness-2.log, 00-status.md
Continue to slice 3, or re-steer?
