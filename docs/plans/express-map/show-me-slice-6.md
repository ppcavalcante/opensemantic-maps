# Slice 6: feasibility before any classification (the probe map, `make feasibility-express`, the class groups)

## Delivered

We measured both bars before classifying anything. The probe map is the seed's 20 entries plus the 12 ids with the most claimed-shape sites. Their labels are placeholders: they measure the forms, not a classification.

```diff
+ docs/plans/express-map/evidence/probe-map.yaml       32 entries, 34 rules; never generated into rules/
  Makefile                                             + feasibility-express and EX_FEAS_C9_PY; nothing else changed
  tests/tools/test_regress_javascript.py               + E48 (FeasibilityExpress)
+ docs/plans/express-map/evidence/feasibility-1.md     the report; verdict: GO
+ docs/plans/express-map/evidence/class-groups.py/.tsv  394 ids once: slice 7 114, 8 96, 9 114, 10 70
```

No signatures changed. Nothing changed under maps/, rules/, coverage/ or tests/*/generated/. `recall.py` is untouched: the remaining C9 rows come from a wrapper that spies on `c9_line`'s one `one_to_one` pass (Deviation 1).

## Proof

E48 failed first with ``make: *** No rule to make target `feasibility-express'.  Stop.``, and it passes now. Witness: `scan-results/express-map/witness-6.log`, `witness-exit=0 seconds=4401`. All five steps printed their expected values: the counts 2, 2, 2, 61 and 4; 1 `verdict:` line; class groups `cmp` exit 0, 0 duplicates and `7 8 9 10`; `make js-test` OK on both runs (274; 149, skipped=1) with E48; the `--js-only` regress diff was empty. The twelve lines:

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

| bar | verdaccio | growthbook | 65 C9 rows |
|---|---|---|---|
| +overlay ≥ 90% (C29 (1)) | 98.1% | 99.0% | 61/65 against ≥ 59: a margin of 2 |
| claimed map-alone ≥ 90% (C29 (2)) | 99.2% | 99.9% | **19/21 = 90.5%: no margin** |
| total map-alone (reported, not a bar) | 75.4% | 59.7% | |

**Why the claimed lines miss.** No miss on a claimed line is something classification can close:
- **All 4 C9 rows and verdaccio's 2 claimed misses are `req.url = …` writes.** The oracle counts writes, but every source rule matches reads only. The plan named 8 remaining rows; the seed's overlay had already closed 4 of them.
- **growthbook's 2 claimed misses are two-link chains** such as `res.status(status).type("text/plain").send(reason)`. The chain forms take only one call between the head and the member.

The +overlay misses are similar. On verdaccio, 6: the 4 writes plus 2 `Response.send` sites. On growthbook, 56, spread over many members, several on `AnalyticsExplorationModel.ts`, which the engine cannot parse. The total map-alone gap is `alias` and `wrapper` uses, the limit C29 states.

**What keeps the zero-margin bar.** One more claimed miss would drop it to 18/21 (85.7%). The bar holds only if slices 7 and 8 keep six inherited ids mapped with their Node parents' labels: `Request.url`, `.headers`, `.method`, `.event:data`, `Response.end` and `.setHeader`. validate's C19 check skips an exclusion or a `differs:` label, so nothing but those two slices protects this bar.

Reviews: code-review SHIP. QA round 1 FAILED on one line, which claimed C19 already protects those six ids; the line was fixed, and round 2 VERIFIED. Security was not assigned (C75).

## Limits

- **The full map's scan cost has not been measured.** The probe's 34 rules (4,541,770 bytes) took 365.0 s on growthbook, and 913.0 s in the witness rerun. Slice 5's regress took 1,487.6 s of its 3,600 s limit (C91). The C76 watch tracks this from slice 7 (watch at 1,800 s).
- The 12 added labels are placeholders, so the final numbers will move with what slices 7–10 map.
- The wrapper depends on how `c9_line` works internally (Limit 1). The reused `poi.jsonl` is checked for presence, not content (MINOR 1). E48 does not test any refusal (MINOR 2).

## Next

Slice 7 classifies every `express.Request` id in `class-groups.tsv` (114), and your answer becomes a C-row first. A STOP replans before any classification.

**Judgement call (Deviation 4).** Two ids are placed in slice 9 beyond C78 (7)'s literal list:
- `express.Route`, the "route" of C70's group;
- `express.NextFunction`, placed with the handler types.

Three flagged names stay in slice 10, by the literal list: `express.errorHandler`, `express.ILayer` (9 ids) and `express.RouterOptions` (4). **A GO also accepts these placements, unless you say otherwise.**

## Recommendation

GO. Every bar measured on the probe's ids is above 90% on both corpora, and both C9 bars hold. Every miss under a claimed bar has a named cause that classification does not change. The one tight bar depends only on slices 7 and 8 keeping the six inherited ids mapped. STOP if you want the scan cost or the zero-margin bar settled before classifying.

Status: slice 6 complete at commit 781a352 on branch express-map.
Sources: evidence/feasibility-1.md, evidence/slice-6.md, 04-slices.md (row 6, C71, C78 (6) (7), Slice 6 and 7 interfaces), 00-status.md, scan-results/express-map/witness-6.log
GO to slice 7 (classify express.Request), or STOP and replan?
