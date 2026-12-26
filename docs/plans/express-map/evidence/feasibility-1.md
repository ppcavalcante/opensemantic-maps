# Feasibility 1: the Express bars before any classification (express-map slice 6; C27 (5), C38, C66, C71)

`make feasibility-express` on 2026-10-30, 19:56:27Z to 20:03:15Z (408.46 s; load averages 7.39 / 6.82 / 5.90 at the start, 14.56 / 15.37 / 10.58 at the end), exit 0. It reused slice 5's regress outputs (`scan-results/js-map/regress/verdaccio/` and `growthbook/`, the oracle TSVs, file lists, anchors and Node records of slice 5's code, which HEAD 774c6cb still runs) and scanned the probe map (`evidence/probe-map.yaml`: 32 entries, 34 rules, 4,541,770 bytes of rule text) alone. Output: `scan-results/express-map/feas-6.txt`. The per-corpus directories `scan-results/express-map/feasibility/<c>/` now hold the witness-6 rerun's outputs (`scan-results/express-map/witness-6.log`, 2026-10-30 22:06–22:23 +0100; probe scans 86.1 s on verdaccio and 913.0 s on growthbook), whose `feasibility` lines are identical to these.

This is a recommendation. You decide GO or STOP (C71).

## The lines, as printed

```
feasibility verdaccio claimed-shape share 279/389 (71.7%)
feasibility verdaccio probe claimed map-alone 242/244 (99.2%)
feasibility verdaccio +overlay 315/321 (98.1%)
feasibility growthbook claimed-shape share 3371/5609 (60.1%)
feasibility growthbook probe claimed map-alone 3302/3304 (99.9%)
feasibility growthbook +overlay 5473/5529 (99.0%)
feasibility c9 overlay 61/65
feasibility c9 claimed-map 19/21
feasibility c9 remaining http.IncomingMessage.url packages/middleware/src/middlewares/log.ts:66 shape=alias
feasibility c9 remaining http.IncomingMessage.url packages/middleware/src/middlewares/make-url-relative.ts:38 shape=alias
feasibility c9 remaining http.IncomingMessage.url packages/middleware/src/middlewares/web/render-web.ts:38 shape=inline-route
feasibility c9 remaining http.IncomingMessage.url packages/server/express/src/server.ts:95 shape=inline-route
```

The context lines beside them: the probe scan took 36.8 s on verdaccio (549 findings, 0 errors) and 365.0 s on growthbook (7,592 findings, 2 errors: the engine's `Mixpanel.ts` and `AnalyticsExplorationModel.ts`, as in slice 5). The probe's total map-alone recall is 242/321 (75.4%) on verdaccio and 3,302/5,529 (59.7%) on growthbook (`map      TOTAL`). The whole run's max RSS was 3,765,420,032 bytes.

## What each number is

- **claimed-shape share**: of the corpus's Express sites (the Express-id sites and the Node-id sites whose receiver chain holds an Express type, the `shapes` line), those whose oracle tag is claimed (`inline-route`, `typed`, `chain`, `module`, `maker`; C30, C43). It does not depend on the map. probe-1's syntax census gave ceilings of 54.2% (verdaccio) and 37.0% (growthbook) for `req`/`res` uses only. The oracle, counting every Express site, gives 71.7% and 60.1%: route registrations (`maker`) and `res.status(…).json(…)` (`typed` and `chain`) are claimed. The rest is `alias` (verdaccio 108, growthbook 976), `wrapper` (growthbook 1,162), `other`, `destructured` (growthbook 8), and no `untyped-receiver`.
- **probe claimed map-alone**: of the probe's mapped sites in a claimed shape, those its own rules find (recall's `claimed map-alone`). This is C29 (2)'s bar measured on the probe's 32 ids.
- **+overlay**: of all the probe's mapped sites, those its rules and its per-project overlay find (recall's +overlay `TOTAL`). This is C29 (1)'s bar on the probe's ids. The overlay is built from the oracle's facts, so it is not independent of the oracle (D21; C29).
- **c9**: the 65 rows, scored with every point the regress made for the Node map and its overlay plus the probe's points and overlay (C9, C19). By tag, the rows are 44 `alias`, 12 `inline-route`, 5 `typed` and 4 `chain`, so 21 are claimed.

The probe's 20 seed entries score exactly what the regress scored with the seed map (slice 5) on every row, map alone and +overlay. Their generated rule bodies are byte-identical. The 12 added ids carry placeholder labels (`probe-map.yaml`'s header): they measure the forms, not a classification.

## The bars, per corpus

### verdaccio

- **C29 (1), +overlay ≥ 90%: looks reachable.** 315/321 (98.1%). The 6 misses are the 4 `req.url = …` writes below and 2 `Response.send` sites that neither the probe's rules nor its overlay reach (`auth.ts:788`, `error.ts:63`). The seed scored the same 206/212 on its own ids. The 12 added ids gave 109 sites, all found with the overlay.
- **C29 (2), claimed map-alone ≥ 90%: looks reachable.** 242/244 (99.2%). The 2 misses are claimed `inline-route` sites of `express.Request.url` that are writes (`render-web.ts:38`, `server.ts:95`; read with the scratch copy of recall that lists `cl - covered`). Every claimed read and call of the 32 ids was found. That includes `Response.status` (32 of 37 claimed), `Response.json` (7 inline-route), `IRouter.param` (12, the 5-parameter callback row) and `express.Router` (13, module).
- Total map-alone is 75.4%. It is reported beside the bars, not deciding. Most of the gap is `alias` uses: `Request.headers` 1/12, `Request.url` 2/20.

### growthbook

- **C29 (1), +overlay ≥ 90%: looks reachable.** 5,473/5,529 (99.0%). The 56 misses are spread:
  - 27 `Response.json` and 8 `Request.get`;
  - `Request.body`, `.params` and `.query` 5, 7 and 3, several on `AnalyticsExplorationModel.ts`, where the engine reports a syntax error at line 1, so no point lands;
  - `Response.send` 3, `Request.headers` 1 per label, and `Request.method` 1.
- **C29 (2), claimed map-alone ≥ 90%: looks reachable.** 3,302/3,304 (99.9%).
  - The 2 misses are `Response.send` at the end of a two-link chain: `res.status(status).type("text/plain").send(reason)` (`vercel-native-integration.controller.ts:294`) and `res.type("json").status(200).send(…)` (`util/slicedJson.ts:40`). The generator's chain forms take one call between the head and the member (`($X: Response).$CM(...).send(...)`).
  - The chain form found all 1,158 `Response.json` chain sites, and the typed form all 1,175 typed `Response.status` sites.
  - Without those two placeholder ids, which slice 8 may exclude (the seed excludes `Response.json`), the claimed count would be 909/911 (99.8%), worked from the rows: `status` has 1,186 claimed sites, all found, and `json` 1,207, all found.
- Total map-alone is 59.7%, the probe's. The unclaimed uses carry the rest: `Request.body` 19/986, `.params` 17/842 and `.query` 6/354 map alone, mostly `wrapper` and `alias` (C29's stated limit). With the overlay they are 981, 835 and 351.

### The 65 C9 rows

- **C9 overlay ≥ 59/65: looks reachable, with a margin of 2.** 61/65. The probe adds nothing over the seed here: the seed's overlay already closed the 4 `http.ServerResponse.end` rows that the Node overlay alone missed (C32: 57/65).
- **C9 claimed map-alone ≥ 90%: reachable, with no margin.** 19/21 is 90.5%, and one more claimed miss would make it 18/21 (85.7%).
  - The 21 claimed rows are fixed (C57), and the 2 misses are writes, which no classification decision closes.
  - So the bar holds only if slices 7 and 8 keep the six inherited rows mapped with their Node parents' labels: `Request.url`, `.headers`, `.method`, `.event:data`, `Response.end` and `.setHeader`. validate's C19 check ties their labels to the parents only while they stay mapped and carry no `differs:` reason. An exclusion, or a `differs:` label, passes validate, so nothing but slices 7 and 8 keeps them mapped.

## Each remaining C9 line, with its cause (C38)

All four are the same cause: the site is a **write** to `req.url` (an assignment target), which the oracle counts because a property's forms are read and write (`recall.JS_KIND_FORMS`), while every source rule, map or overlay, matches reads only. No point can land on them, from the Node map or the Express map.

| Line | Code at the line | Cause |
|---|---|---|
| `log.ts:66`, `shape=alias` | `req.url = req.originalUrl;` | a write; `req` is `$RequestExtend`, a project alias |
| `make-url-relative.ts:38`, `shape=alias` | `req.url = url.pathname + url.search + url.hash;` | a write; project alias |
| `web/render-web.ts:38`, `shape=inline-route` | `req.url = file;` in `router.get(…, function (req: express.Request<…>, res, next) {…})` | a write, on a claimed receiver |
| `server/express/src/server.ts:95`, `shape=inline-route` | `req.url = '/-/static/favicon.ico';` in `app.get('/favicon.ico', function (req: $RequestExtend, …) {…})` | a write, on a claimed receiver |

Writing to `req.url` rewrites the request target for the next handler, so it is not a read of untrusted data. A form for it would be a sink or config question, not a source one. Closing these rows would need a generator form that matches the write, or a recall that drops writes for a source-only entry. Both are tool changes outside classification, and neither is needed for either C9 bar.

## Risks the numbers do not settle

- **No margin on C9 claimed-map** (above).
- **Two-link chains** are claimed (`chain`) but unreached: 2 sites on growthbook. A full Response classification adds members (`type`, `vary`, `cookie`, …) that can sit in the middle of a chain. That does not create new two-link sites, but any member reached only that way stays a miss.
- **Writes to source properties** count as sites. The oracle lists 5 `Request.url` write lines on verdaccio (3 alias, 2 inline-route); 4 of them are misses, while `encode-pkg.ts:33` (`req.url = req.url.replace(…)`) is credited through the read on the same line (credit is per line). On growthbook there are 2 `Request.body` writes (`other`). The write-only lines will stay misses.
- **Scan cost.** The measurements:
  - the seed's 21 rules are 3,243,091 bytes of rule text (`wc -c rules/javascript-ext-express/*.yaml`), and the probe's 34 are 4,541,770 bytes;
  - growthbook's probe scan, the probe's rules and overlay alone, took 365.0 s at load averages of 7 to 15, and 913.0 s in the witness rerun (`scan-results/express-map/witness-6.log`, load averages near 10 at its end);
  - slice 5's regress scan of growthbook (both maps, both overlays) took 1,487.6 s of its 3,600 s limit (C91).

  A fully classified Express map has many more rules than 34, and its scan cost on growthbook is not measured here. It is the C76 time watch's to follow from slice 7 (watch at 1,800 s).
- **The labels are placeholders.** If slices 7–10 exclude ids the probe maps (`Response.status`, `Response.json`), those sites leave the denominators. The bars are computed over mapped ids, so dropping well-found ids moves each ratio only a little (growthbook claimed: 909/911 without them).

## Recommendation

verdict: GO
Why: every bar measured on the probe's ids is above 90% on both corpora: +overlay 98.1% and 99.0%, claimed map-alone 99.2% and 99.9%. The C9 bars hold at 61/65 (≥ 59) and 19/21 (90.5%). Every miss under a claimed bar has a named cause that classification does not change: four `req.url` writes and two two-link `send` chains. The one tight bar, C9 claimed-map, depends only on slices 7 and 8 keeping the six inherited C9 ids mapped with their Node labels. C19 checks those labels only while the ids stay mapped and carry no `differs:` reason, so slices 7 and 8 must keep them mapped.
