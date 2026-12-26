# Red Team 2 — Express map, Gate 2

Returned by sf-red-team on 2026-10-22. Recorded verbatim. N1–N6 resolved as C33–C38.

Review kind: red-team
Verdict: NEEDS REVISION
Review: independent
Subject: architecture docs/plans/express-map/02-architecture.md=7e58dbd8d248c6fc4766efc514a05c6896a1f5bbdca41e53de6b8efdfa25b25d; 01-product.md=80f24658f7b161e445a0968e39220c541c2a3bab97dadbe1114f76d3f1620649; evidence/probe-1.md=sha256 of the pre-release text, withheld; evidence/threat-model-1.md=356804b5f8ea5a5cb57255b2df8bd95620b11a3b040fe99dc49a6c462013007b; evidence/red-team-1.md=sha256 of the pre-release text, withheld
Bottom line: Round 1's main flaw is fixed. With C29–C30 the bars are reachable in principle, and growthbook's claimed shapes are about 99% within reach of C31's forms. But C31 as written cannot reach 90% of the claimed rows among the 65: it reaches at most 18 of 21, and possibly 14. C24 also fixes only two of the oracle's several `pinned` walks.
**BLOCKER N1 · Hard bar · C31 vs C30, C29 (2), check 5.** Of the 65 rows, 21 are claimed. The bar needs 19, so only 2 may be missed. C31 has no form for any of these:
- **Route calls on a `Router`-typed parameter.** `package.ts:46,49,90,103` and `stage.ts:438` are route calls on `route: Router` or `router: Router` parameters. These parameters carry 79 of verdaccio's 123 inline-route uses (`package.ts:14`, `stage.ts:77`, `login.ts:20`, `user.ts`, `token.ts`, `publish.ts`, `dist-tags.ts`, `profile.ts`). Maker forms don't reach parameters (Known limit JS (b)).
- **Chains with an inline-route or intersection head.** `stage.ts:438` is `router.delete(…, (req,res)=>res.status(…).end())`. `audit.ts:85,89` have `res: Response & {report_error?}`. C31's only chain head is `($R: Response)`.

Without a receiver form, C31 reaches 14/21 = 66.7%. With one but no chain variants, it reaches 18/21 = 85.7%. Either way the bar fails.

## Round-1 findings
- **F1 — partly resolved.** C23, C29 and probe-1 give measured ceilings and a reframed bar. C30 defines the claimed shapes. C31's forms do not cover that set (N1), and C30's tag leaves some sites unclaimed (N3, N5).
- **F2 — partly resolved.** C24 fixes the C117 `redeclared` check and the `viaDeps`/`#framework` flag. But `pinned` drives other receiver-chain walks too (N2).
  - Verdaccio's locked `@types/express` 5.0.6 and core 5.1.3 equal the planned pins (`deps/verdaccio.lock:62-63`), which supports byte-identity.
  - The rest of the typing closure must also match verdaccio's lock: qs 6.15.1, serve-static 2.2.0, send 1.2.1, connect 3.4.38, body-parser 1.19.6, range-parser 1.2.7, http-errors 2.0.5. C22's "as published when each lock is made" could pick newer versions.
- **F3 — resolved by C25:** rest runs, arity sets, and callables typed as properties.
- **F4 — resolved by C26:** each map has its own corpus list.
- **F5 — resolved for build order (C27).** Step 5 measures only the oracle's denominator. Whether the forms reach it is still first seen after classification (see N1's fix).
- **F6 — resolved by C28.** Deferring the merge rule to a Gate 3 test is acceptable.

## Findings
1. **N1 BLOCKER · Hard bar.** Evidence is above, from `c9.out` in probe-1's scratchpad and verdaccio source. Also: `search.ts:5` has an unannotated `route` parameter. Its 2 uses are tagged inline-route, but only a name-based receiver form could reach them.
   - Consequence: check 5 fails after classification has been spent, and verdaccio's claimed recall falls to about 43% without a typed-receiver form.
   - Smallest fix, in C31:
     - Add typed-receiver handler forms: `($A: Router|Express|Application|IRouter).<m>(…, handler)`, plus namespace, renamed, maker and `.route()` receivers.
     - Build chain forms for every claimed head form, not only `($R: Response)`.
     - Add a C27 step that scores a probe map with a few entries map-alone on the 21 claimed rows and both corpora before classification.
2. **N2 MAJOR · Foundations · C24, C6.**
   - C63's `inherited()` (`jsmap.js:750-766`) returns the nearest *pinned* owner whose id is in `surface`. C10 and C28 put inherited rows such as `express.Request.headers` in the Express surface, which the oracle needs for Express facts. So `req.headers`, `res.end`, `res.setHeader` and `req.on('data')` would get Express ids. That is 41 of the 65 rows (headers 24, end 9, setHeader 6, event:data 2).
   - The same predicate drives C111's `ownerChain` (lines 1160-1180, so `#fact receiver` lines feeding the Node overlay) and C99's `constructed()` (920-939).
   - Tracer step 2 would catch this, but no C-row says how to make it pass.
   - Fix: state that Express-pinned declarations decide an id only for a member Express declares and does not redeclare over a Node member. Every receiver-chain walk (C63, C32, C99, C111, `viaDeps`, C117) treats them as dependency declarations. Also pin the closure versions to verdaccio's.
3. **N3 MAJOR · Coverage · C30 vs Gate 1 C29.**
   - C30's `typed` shape covers only `Request`, `Response` and `NextFunction`. Route registrations and module calls are never claimed, and these carry C8's entrypoint labels:
     - growthbook: about 730 route-method calls on `express()` or `express.Router()` makers, plus 51 `express.X()` calls;
     - verdaccio: about 130 such calls (31 on `Router`-typed parameters), plus 12 module calls.
   - Map-alone recall of entrypoints is therefore never decided. Gate 1's "parameters annotated with an Express type" is narrowed to three names.
   - Fix: add claimed shapes `module` and `maker`, and widen `typed` to every Express type. Or put the narrowing to the user as a Gate 1 question.
4. **N4 MAJOR · Verifiability · C19, C10.**
   - Inherited rows get oracle sites only as Node ids, and C19 credits them only on the C9 line.
   - In `recall.py` (lines 320-345), every point an Express inherited row emits therefore counts as an over-match, and these rows have no sites in the Express map's own lines.
   - Scale: 90 of verdaccio's 262 census uses, and 50 of growthbook's, are Node-inherited or redeclared members.
   - Fix: apply C19's credit to the Express map's own lines, for `#framework` Node sites whose receiver chain has an Express type. Or leave those points out of over-match and print their count.
5. **N5 MINOR · Dependencies · C30 vs C25 and C31.**
   - The inline-route tag is defined "as listed by the surface's callback rows", the same data the forms come from. A missing row moves its sites to the unclaimed `wrapper` shape, which inflates claimed recall.
   - `typed` admits `express-serve-static-core` imports, but C31's guard is `express` only (one growthbook file, `validateRequestMiddleware.ts`).
   - "Express-reachable site" is undefined for Node-id sites such as the 65 rows.
   - Destructured parameters are unclaimed, against Gate 1. The measured cost is 0: the 9 verdaccio hits are non-Express storybook files.
   - Fix:
     - Tag inline-route from the checker: a function literal passed to a signature declared in the Express typings, where the parameter is a handler type.
     - Print the count of inline-route sites with no callback row, which must be 0.
     - Guard on both module names.
     - Define "Express-reachable" as an Express type on the receiver's apparent type chain.
6. **N6 MINOR · Risk order · C32.** No mechanism is named for closing 2 of the 8 remaining overlay misses (`url` 4, `end` 4). The Express overlay is built from the same oracle facts as the Node overlay, so the same causes may recur. Fix: name the 8 lines and their cause in tracer step 5's report.

Checked clean: Sizing (no slices yet, scope coherent); Security (C14–C22 still cover TEX1–TEX8, and C24 keeps C14's "real path inside a pinned directory" membership rule).
Threat model: MODELED (supplied: threat-model-1, adopted as C14–C22).

Limitations:
- The counts are syntax censuses I wrote (`rt2/chains.js`, `destr.js`, `recv.js` in the scratchpad), plus probe-1's `gb.lines`, `vd.lines` and `c9.out`. They are Manual tier; no oracle was run.
- Growthbook is the scratch clone at `ddd1141`, not a pinned commit.
- N2 comes from reading `jsmap.js`, not from running it.
- Res-rooted chains are almost all one call deep (growthbook 1,211 two-call chains, 3 three-call; verdaccio 8, all two-call), so C31's `$M(...)` chain form is deep enough.
- No make target was run.

SMTC receipt: no leg was run. `search symbol` and `inspect symbol` were refused because the packet marks SMTC UNHEALTHY and says not to start its daemon. Fallback: native `sha256sum`, `sed`, `grep`, `find`, and read-only `node` parses with the tool package's TypeScript 6.0.3 (`NODE_OPTIONS` unset). proposedNext: sf-smtc-doctor health.

Files:
- <repo>/docs/plans/express-map/02-architecture.md
- <repo>/tools/oracle/javascript/jsmap.js
- <repo>/tools/recall.py
- <repo>/corpus/verdaccio/packages/api/src/stage.ts
- <repo>/corpus/verdaccio/packages/plugins/audit/src/audit.ts
