# Slice 7: classified — `express.Request` (sources)

## Delivered

All 114 `express.Request` ids are decided. 34 are mapped, every one as a source. 80 are excluded: 17 exact ids, and the remainder glob `express.Request.*` covers the other 63, all inherited stream and emitter plumbing. The six seed entries keep their labels and lose their `seed, provisional (C77)` markers.

```diff
  maps/javascript-ext-express.yaml                    + 34 entries, 18 exclusion rows (17 exact + express.Request.*)
  rules/javascript-ext-express/poi-source.yaml        generated: 7 rules -> 36 (9,440,393 bytes); the other three role files unchanged
  tests/javascript-ext-express/generated/poi-source/  generated: 01.{js,ts} changed, 02–04.{js,ts} new
  coverage/javascript-ext-express-coverage.json       generated: 394 symbols — mapped 48, excluded 81, unreviewed 265
  tests/tools/test_generate_javascript.py             E29 only (C93, then C94)
  docs/plans/express-map/04-slices.md                 + C92, C93, C94 (your answers)
+ docs/plans/express-map/evidence/slice-7.md, tdd-slice-7.md
```

There are 36 labels in all: http-request 34, and network 2 (`headers` and `event:data`, which keep their parent's second label under C92). No generator or hand fixture changed, and no interface changed. The seven earlier source rules are byte-identical apart from `metadata` and `message`.

## Proof

**E29.** The test assumed one excluded id per exclusion row, so the glob broke it: `AssertionError: 81 != 19`. C93 made it count the ids coverage lists. The code review found that this repeated a check the test already makes. C94 now counts the ids from the map and the surface by `fnmatch.fnmatchcase`. Red first: with an over-reaching `glob_covers` it fails `AssertionError: 346 != 81`, while the C93 form passes. It passes on the committed map.

**Witness of record:** `scan-results/express-map/witness-7.log`, `witness-exit=0 seconds=11509`.
- 0 of the 114 ids unreviewed, and no seed markers left on them.
- `make check` reported `--- passed=322 failed=0 no-fixture=0 ---` with 0 timeouts.
- The regress exited 0. The reads check needed 45 functions and found 0 missing. The `--js-only` diff was empty.

| corpus | map | +overlay | claimed |
|---|---|---|---|
| verdaccio | 154/234 65.8% | 227/234 97.0% | 154/156 98.7% |
| growthbook | 687/2869 23.9% | 2836/2869 98.8% | 687/689 99.7% |

`c9: overlay 61/65, claimed-map 19/21`

**What the numbers mean:**
- The deciding values (+overlay and claimed) are all at or above 90.0%, so no recall watch is due.
- Map-alone is reported, not deciding. Most Request sites are in the unclaimed `alias` and `wrapper` shapes: growthbook's `body` has 986 sites, and the map alone finds 19.
- The map alone finds every claimed site of a new id.
- C9 is unchanged because the four inherited C9 ids kept their Node parents' labels.
- The other 265 ids belong to slices 8–10 and are still unreviewed. The denominators grow as more ids are mapped.

**Reads (45).** The only new function is verdaccio `dotfiles.ts:17`: no flow, and it acts as a guard. verdaccio `audit.ts:33` gains a `req.baseUrl` point, but the mount is the static `/-/npm/v1/security`, so the client controls only the letter case. growthbook's 40 functions carry exactly slice 5's points. Slice 5's findings still stand:
- the five, in six functions, are each withheld pending disclosure to their projects.

**Reviews:**
- Code-review round 1: FIX FIRST on the E29 MAJOR, fixed under C94.
- Label review: SHIP. Its two MINORs only changed wording, and no label changed: call 2 now names gin's departure, and the `ips` note was corrected.
- QA: round 1 FAILED because call 12 named no cost. Round 2 VERIFIED.
- Security review: not run. C75 runs it only when tool code changes.

## Limits

- **The time watch is open.** growthbook's scan took 1,986.4 s against its 3,600 s limit, over the 1,800 s watch line. That is about 499 s more than slice 5's 1,487.6 s, at load averages 11.52/14.27/15.06. Slices 8–10 add more rules, so the limit is at risk before slice 12. The fix would be a cost change to `build/lang/javascript.py`'s Express forms, red first. It has not been made.
- Declaration merging: with @types/cookie-parser, the oracle names that package's `cookies`, so growthbook's 2 `cookies` points are right in meaning but count as over-matches.
- Writes such as `req.originalUrl = req.url` are still misses. The 7 growthbook `Pick<Request, …>` parameters are unreached.
- 18 mapped ids have 0 sites on both corpora, so only the generated fixtures check their labels.

## Next

Slice 8 classifies `express.Response`. Your answer becomes a C-row first. Under C92, slice 8 keeps `Response.end` and `.setHeader` mapped with their Node parents' labels.

**The four calls to look at hardest:**
- **1. [!] Inherited members carry `http-request` only, except the four C9 ids.** `headers` and `event:data` keep `network` (C92). Cost: `--facet network` lists every handler that reads `req.headers`, with the wrong meaning, and `req.headers` and `req.rawHeaders` get different labels.
- **2. [!] Content negotiation is a source:** `accepts`, `acceptsCharsets`, `acceptsEncodings`, `acceptsLanguages` and `is`. This departs from gin, where `NegotiateFormat` and `Accepted` are excluded, under D18 (1). Cost: every `if (req.accepts('html'))` gets a source point although the result is mostly the program's own string. 0 sites on either corpus.
- **3. [!] `range` is a source.** Go excludes numeric request fields; `range` also returns client text and decides which bytes are served. Cost: a point where only numbers in [0, size) flow on. 0 sites.
- **8. [!] `statusMessage` is excluded although its Node parent is mapped.** It is always null on an Express request, and validate's C19 check skips exclusions. Cost: none on a real request.

**The other eight:**
- 4. `cookies` and `signedCookies` are sources. Cost: they become over-matches in projects that use @types/cookie-parser.
- 5. `baseUrl` is a source and `route` is excluded as a template. Cost: a static mount still gets a source point.
- 6. `ip`, `ips`, `protocol`, `host`, `hostname` and `subdomains` are sources. Cost: they get points even without trust proxy.
- 7. `fresh`, `stale`, `xhr` and `secure` are excluded as booleans. Cost: a branch on `req.xhr` gets no point.
- 9. `accepted` is excluded because neither major sets it. Cost: a middleware that sets it gets no point.
- 10. `app`, `res` and `next` are excluded as program objects. Cost: `req.res.send(x)` is unreached.
- 11. The stream and emitter plumbing is excluded. Cost: `for await (const chunk of req)`, `req.toArray()` and `req.pipe(…)` give no body source.
- 12. `param` (express4 only) is a source. Cost: the point does not say which input the value came from.

## Recommendation

Confirm all twelve. The independent label reviewer formed its own view before reading the calls and agreed with all 12. The two MINORs it raised changed no label. The deciding recall is at or above 97.0% on both corpora, and C9 holds at 61/65 and 19/21. The scan cost is the open risk, but this question does not decide it. If you want the Express-forms cost fix made before slice 8, say so with your answer.

Status: slice 7 complete and committed at b4872f3 on branch express-map.
Sources: evidence/slice-7.md (Counts, Witness results, Recall, Judgement calls, source-sink hits read, Label review, Deviations 4–6, Limits, Reviews); 04-slices.md (row 7, C70, C75, C76, C91, C92, C93, C94, Slice 7 interfaces); scan-results/express-map/witness-7.log
Do you confirm slice 7's twelve judgement calls as classified (reply "confirm"), or name the calls to change?
