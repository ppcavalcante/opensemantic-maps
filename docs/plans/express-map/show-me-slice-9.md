# Slice 9: classified — the app, router, route and handler types (entrypoints and middleware)

## Delivered

All 114 slice 9 ids are decided. 63 are mapped: entrypoint/http-handler 59 (the 30 `IRouter` verbs, the 24 `IRoute` verbs, `IRouter.use`, and `Application.use`, `get`, `del` and `listen`), config/header 3 (`set`, `enable`, `disable`) and sink/template-render 1 (`Application.render`). 51 are excluded: 36 exact rows (the types and makers, the handler types and `NextFunction` among them, `param`, `route` and the app's plumbing), and the glob `express.Application.*` covers the other 15, all inherited emitter members. The six seed rows were decided again, and none keeps `seed, provisional (C77)`.

```diff
  maps/javascript-ext-express.yaml                    + 63 entries (6 re-decided seeds), 37 exclusion rows (36 exact + express.Application.*)
  rules/javascript-ext-express/poi-entrypoint.yaml    generated: 6 rules -> 59 (2,129,862 bytes)
  rules/javascript-ext-express/poi-config.yaml        generated: 16 rules -> 19 (2,681,272 bytes)
  rules/javascript-ext-express/poi-sink.yaml          generated: 13 rules -> 14 (1,665,904 bytes)
  tests/javascript-ext-express/generated/             generated: poi-entrypoint/01, poi-config/01–02, poi-sink/01–02 .{js,ts} changed; poi-entrypoint/02–06.{js,ts} new
  coverage/javascript-ext-express-coverage.json       generated: 394 symbols — mapped 126, excluded 201, unreviewed 67
+ docs/plans/express-map/evidence/slice-9.md
```

The 67 unreviewed ids are slice 10's. No generator, test or hand fixture changed, and no interface changed. The 71 earlier rules are byte-identical apart from `metadata` and `message`; 57 rules are new.

## Proof

**Witness of record:** `scan-results/express-map/witness-9.log`, `witness-exit=0 seconds=11163`, on the round 1 map.
- 0 of the 114 ids unreviewed, and no seed markers left on them.
- `make check` reported `--- passed=336 failed=0 no-fixture=0 ---` with 0 timeouts; `Ran 668 tests`, `OK (skipped=113)`.
- The regress exited 0. The reads check needed 45 functions and found 0 missing. The `--js-only` diff was empty.
- Round 2 changed notes and reasons only (57 entry notes, 4 exclusion reasons); a script found the two maps' entries and exclusions otherwise equal. `make generate` changed only `poi-entrypoint.yaml`'s `metadata.note`, `make validate drift` exited 0, and the 13 entrypoint pairs passed.

| corpus | map | +overlay | claimed |
|---|---|---|---|
| verdaccio | 185/268 69.0% | 261/268 97.4% | 185/187 98.9% |
| growthbook | 874/3059 28.6% | 3025/3059 98.9% | 874/876 99.8% |

`c9: overlay 61/65, claimed-map 19/21`

**What the numbers mean:**
- The deciding values (+overlay and claimed) are all at or above 90.0%, so no recall watch is due. Map-alone is reported, not deciding.
- The added sites: verdaccio `IRouter.put` 7, `IRouter.delete` 6, `Application.set` 3; growthbook `IRouter.put` 88, `IRouter.delete` 70, `IRouter.patch` 6, `IRouter.options` 5, `Application.set` 3, `Application.listen` 1. The one map-alone miss of a new id is growthbook `server.ts:24`'s `app.listen(…)` on an imported `app`; the overlay finds it.
- **No new sink or source point lands on either corpus** (new points: verdaccio 16, growthbook 172, each at an oracle site), so `source ∩ sink` is unchanged: its 633 +overlay rows compared equal to slice 8's.
- C9 is unchanged, since no C9 row is a slice 9 id. No slice 9 rule over-matches. Two of the six new `app.set` points are `trust proxy`.

**Reads (45).** The needed set is slice 8's 45, each with exactly slice 8's points, and every verdict holds on re-reading. No slice 9 point lands in any of them: the registrations sit outside the handlers. The earlier findings still stand, each withheld pending disclosure.

**Reviews:**
- Label review (C75): SHIP, with no MAJOR. The reviewer formed its own view before reading the calls and agreed with all 11. Its two MINORs were note and reason wording, fixed in round 2 with no label or args change: the `param` reasons now say the callback runs before any matched layer, `use` included, and the `use` notes now name chi's `Use` and D22.
- Code review round 1: FIX FIRST. The MAJOR was that the `- time:` line, the watch and Limits 1 came from Engineering's own runs, not the witness of record. Round 2 fixed it with the witness's values. Three count MINORs and one nit were also fixed.
- QA: VERIFIED. One non-blocking citation slip (the `event:mount` reason's line range) was fixed after QA.
- Security review: not run. C75 runs it only when tool code changes; this slice changes a map only.

## Limits

- **The time watch is open.** growthbook's scan took 1,991.4 s in the witness of record against its 3,600 s limit (C91), over the 1,800 s watch line. That is about 37 s under slice 8's 2,028.5 s, at load averages 8.02/9.60/10.34. Engineering's own run took 2,183.0 s. Slice 10 still adds rules. The fix would be a cost change to `build/lang/javascript.py`'s Express forms, red first (C76). It has not been made.
- **Entrypoints mark registrations, not handlers** (calls 1 and 3). A function-level join of entrypoint with source, sink or guard finds nothing for Express. `source ∩ sink` is unaffected.
- Of the 57 new rules, 6 have oracle sites. The other 51 (`render`, `enable`, `disable`, `del`, the 23 new `IRoute` verbs and 24 router verbs) are checked by the generated fixtures only.
- An imported app, `app.router` (express5), a route kept in a variable and a router a project function returns get no point map-alone; the overlay reaches the imported app.
- The Express 4 sources cited are 4.21.2. 4.22.3's `application.js` was not opened.

## Next

Slice 10 classifies the remaining ids, so the map has 0 unreviewed. Your answer becomes a C-row first, as C96 recorded slice 8's.

**The four calls to look at hardest:**
- **1. [!] Every route verb is entrypoint/http-handler**, as gin's, echo's and chi's are: the 30 `IRouter` verbs, the 24 `IRoute` verbs, `Application.get` and express4's `Application.del`. Cost: the point lands in the function that registers, never the handler, even an inline one. 49 of the 59 entrypoint rules have no site on either corpus and add rule text to every scan. `app.route(p).connect(h)` gets no point, since `IRoute`'s typings lack `connect`.
- **2. [!] `use` stays entrypoint/http-handler. This departs from all three Go framework maps and from D22** ("Middleware registration (`Use`, interceptors) is excluded, as chi's was"). Express mounts routers and sub-apps through `use`, like chi's mapped `Mount`, and one id cannot tell a mount from a middleware; with call 3, `use` is the only point where Express middleware becomes reachable. Cost: every middleware registration is a point (`app.use(cors())`, `app.use(express.json())`): verdaccio has 44, growthbook 82. A guard registered through `use` gets an entrypoint point, not a guard point.
- **3. [!] The handler types and `NextFunction` are excluded**, unlike gin's and echo's `HandlerFunc`. `build/lang/javascript.py` has no signature form: a mapped `RequestHandler` would match only `RequestHandler(...)`, which no program writes, and `Handler`, `ErrorRequestHandler` and `RequestParamHandler` would stop `generate.py`. Cost: with call 1, no entrypoint point ever lands in a handler's function, so `entrypoint ∩ source` by function is empty for Express (growthbook's whole `controllers/` tree). The label reviewer called the decision forced, the largest standing gap of the map, and the strongest case for a generator follow-up.
- **7. [!] `set`, `enable` and `disable` are config/header**, as gin's `SetTrustedProxies` and `UseRawPath` are. `trust proxy` decides whether `req.ip`, `ips`, `hostname` and `protocol` believe X-Forwarded-*. Cost: every setting is a point, `app.set('port', …)`, `app.set('env', …)` and `app.set('json spaces', 2)` included (4 of the 6 corpus sites), while a write straight into `app.settings` gets none. `header` is the nearest facet in the closed set.

**The other seven:**
- 4. `Application.get` takes one label, entrypoint/http-handler, though with one argument it reads a setting. Cost: growthbook's 3 settings reads of 89 sites are entrypoint points.
- 5. `param` is excluded as middleware registration (D22). Cost: verdaccio's 12 `param` registrations, which validate names, get no point, and nothing labels them a guard or sanitizer.
- 6. `route(path)` is excluded, as echo's `Group` and chi's `Route`. Cost: `const r = app.route('/x')` with its verbs on `r` later gets no point.
- 8. `listen` carries `http.Server.listen`'s labels, entrypoint/http-handler [0, 1]. Cost: growthbook's one site is on an imported `app`, a map-alone miss.
- 9. `Application.render` is sink/template-render [0, 1], as `express.Response.render`. Cost: the output often goes to an email body; the label says a template ran, not where its output went. 0 sites.
- 10. The app's plumbing is excluded (`engine`, `locals`, `settings`, `router`, `_router`, the stacks, the 15 emitter members, …). Cost: `app.engine('html', fn)` gets no point while `app.set('view engine', …)` does; express5's `app.router.get(…)` gets none.
- 11. The types and makers (`Application`, `Express`, `IRouter`, `IRoute`, `Router`, `Route`) are excluded. Cost: none on the points; the `Router()` sites (verdaccio 13, growthbook 55) leave the recall denominator.

## Recommendation

Confirm all eleven. The independent label reviewer formed its own view first and agreed with all 11, and its MINORs changed no label. The deciding recall is at or above 97.4% on both corpora, C9 holds at 61/65 and 19/21, and no new `source ∩ sink` function appears. This question does not decide the handler-signature gap (call 3) or the scan-time watch. If you want a generator follow-up for either, name it with your answer.

Status: slice 9 complete and committed at 347ae29 on branch express-map (pushed).
Sources: evidence/slice-9.md (Files, Counts, Witness results, Recall, Against slice 8, Judgement calls, source-sink hits read, Label review, Deviations, Limits, Reviews); 04-slices.md (row 9, C70, C75, C76, C91, C92, C96); scan-results/express-map/witness-9.log; 00-status.md (slice 9 proof line)
Do you confirm slice 9's eleven judgement calls as classified (reply "confirm"), or name the calls to change?
