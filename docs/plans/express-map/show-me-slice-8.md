# Slice 8: classified — `express.Response` (sinks and outputs)

## Delivered

All 96 `express.Response` ids are decided. 26 are mapped: sink 10 and config 16. 70 are excluded: 14 exact rows (`json` among them, under D22), and the remainder glob `express.Response.*` covers the other 56, all inherited stream, header-read, flag, socket and emitter plumbing. The six seed rows were decided again, and none keeps `seed, provisional (C77)`.

```diff
  maps/javascript-ext-express.yaml                    + 26 entries, 15 exclusion rows (14 exact + express.Response.*)
  rules/javascript-ext-express/poi-sink.yaml          generated: 7 rules -> 13 (1,649,395 bytes)
  rules/javascript-ext-express/poi-config.yaml        generated: 1 rule -> 16 (2,632,323 bytes)
  tests/javascript-ext-express/generated/poi-{sink,config}/  generated: 01.{js,ts} changed, 02.{js,ts} new
  coverage/javascript-ext-express-coverage.json       generated: 394 symbols — mapped 69, excluded 150, unreviewed 175
+ docs/plans/express-map/evidence/slice-8.md
```

The labels: html-render 4 (`send`, `jsonp`, `end`, `write`), file-read 3 (`sendFile`, `sendfile`, `download`), redirect 2 (`redirect`, `location`), template-render 1 (`render`), cookie 1 (`cookie`) and header 15. Nine are inherited rows with their `http.ServerResponse` parents' labels and args (C19); `end` and `setHeader` keep them as C92 requires. No generator, test or hand fixture changed, and no interface changed. The eight earlier rules of the two role files are byte-identical apart from `metadata` and `message`.

## Proof

**Witness of record:** `scan-results/express-map/witness-8.log`, `witness-exit=0 seconds=11535`, on the round 1 map.
- 0 of the 96 ids unreviewed, and no seed markers left on them.
- `make check` reported `--- passed=326 failed=0 no-fixture=0 ---` with 0 timeouts; `Ran 668 tests`, `OK (skipped=113)`.
- The regress exited 0. The reads check needed 45 functions and found 0 missing. The `--js-only` diff was empty.
- Round 2 changed notes and reasons only (7 rows); a script found the two maps' entries and exclusions equal. `make generate` and `make validate drift` exited 0, and the 10 pairs of the two changed rule files passed.

| corpus | map | +overlay | claimed |
|---|---|---|---|
| verdaccio | 169/252 67.1% | 245/252 97.2% | 169/171 98.8% |
| growthbook | 702/2886 24.3% | 2852/2886 98.8% | 702/704 99.7% |

`c9: overlay 61/65, claimed-map 19/21`

**What the numbers mean:**
- The deciding values (+overlay and claimed) are all at or above 90.0%, so no recall watch is due. Map-alone is reported, not deciding.
- The added sites are all config: verdaccio `header` 9 and `set` 9; growthbook `set` 10, `type` 4, `contentType`, `cookie` and `vary` 1 each. The map alone finds every claimed site of a new id.
- **Every new point is a config point** (verdaccio 18, growthbook 16). No new sink lands on either corpus, so `source ∩ sink` is unchanged: its 602 rows compared equal to slice 7's.
- C9 is unchanged because `end` and `setHeader` kept their Node parents' labels (C92). No Response rule over-matches.

**Reads (45).** The needed set is slice 7's 45, each with exactly slice 7's points, and every verdict holds on re-reading. There is no new finding. The slice 5/7 findings still stand, each withheld pending disclosure. The new config points hold constants or server-computed values. growthbook's `util/cookie.ts:32` sets `httpOnly: true` and `secure: req.secure`, with no `sameSite`.

**Reviews:**
- Label review (C75): SHIP, with no MAJOR. The reviewer formed its own view before reading the calls and agreed with all 11. Its three MINORs were note wording, fixed with no label or args change: the `format` reason's gin `Negotiate` citation, the `append` note, and the `sendFile`/`download` notes now name the options' `root`.
- Code review round 1: FIX FIRST. The MAJOR was that the `- time:` line and the growth claim came from Engineering's own runs, not the witness of record. Round 2 fixed it with the witness's values. Its two MINORs were also fixed.
- QA: VERIFIED. Two non-blocking text slips were fixed after QA.
- Security review: not run. C75 runs it only when tool code changes.

## Limits

- **The time watch is open.** growthbook's scan took 2,028.5 s in the witness of record against its 3,600 s limit, over the 1,800 s watch line. That is about 42 s more than slice 7's 1,986.4 s, at load averages 8.20/10.19/11.21. Engineering's own run took 2,198.7 s. Slices 9 and 10 still add rules. The fix would be a cost change to `build/lang/javascript.py`'s Express forms, red first (C76). It has not been made.
- 15 of the 21 new rules have 0 oracle sites on either corpus. The sink labels (`download`, `jsonp`, `location`, `render`, `sendfile`, `write`) are checked by the generated fixtures only.
- `stream.pipe(res)` (growthbook `upload.controller.ts:117`) writes the body with no point, because `res` is the argument, not the receiver.
- A `res` destructured from a parameter object (growthbook `vercel-native-integration.controller.ts:232`) is missed even with the overlay.
- The Express 4 sources cited are 4.21.2. 4.22.3's `response.js` was not opened.

## Next

Slice 9 classifies the app, router, route and handler types (entrypoints and middleware). Your answer becomes a C-row first.

**The three calls to look at hardest:**
- **1. [!] `send` is sink/html-render, unlike gin's and echo's `String`.** Express gives a string body text/html when no Content-Type is set. Cost: an object (sent as JSON) or a Buffer gets the same html-render point. growthbook's `res.send({ billingPlan })` (`vercel-native-integration.controller.ts:454`) and `:800` hold html-render points for JSON bodies.
- **2. [!] `location` is sink/redirect, not config/header.** It sets only Location, and `encodeurl` leaves `//host` and absolute URLs intact. Cost: a 201 Created Location, or one with no 3xx status, gets a redirect point, while `res.setHeader('Location', u)` stays config/header (C92), so one effect has two labels. 0 sites. The reviewer called it the closest to the line.
- **5. [!] `clearCookie` is excluded; `cookie` is config/cookie.** Cost: a logout's cookie deletion is not in a `--facet cookie` list (growthbook has 2 `clearCookie` sites). In express4 a caller's `expires` or `maxAge` overrides the past expiry, so `clearCookie` can set a live, empty cookie with no point. This happens on the corpus (growthbook `util/cookie.ts:30`).

**The other eight:**
- 3. `json` is excluded, as the Go frameworks' JSON writers are (D22). Cost: a handler that echoes request data as JSON has no sink point. growthbook's 1,235 and verdaccio's 7 `json` sites get none.
- 4. `jsonp` is sink/html-render, as gin's and echo's `JSONP` are. Cost: the label says markup, where the risk is cross-origin data exposure. 0 sites.
- 6. Every header setter is config/header, `attachment` included (echo's `Attachment` is file-read). Cost: points on headers that rarely matter (`res.vary('Accept-Encoding')`, `res.type('json')`).
- 7. `render` is sink/template-render (args 0, 1). Cost: the view file choice and the engine `require` get no file-read or code-eval point of their own. 0 sites.
- 8. `sendFile`, `sendfile` and `download` are sink/file-read. Cost: a call confined by `{root}` gets the same point, and `root` is not in args.
- 9. `status`, `sendStatus`, `statusCode`, `format`, `get`, `locals`, `charset`, `app` and `req` are excluded. Cost: `res.status(code)` with a request-chosen code gets no point.
- 10. The inherited writers carry their parents' labels, and the glob excludes the rest. Cost: `stream.pipe(res)` and `res.on('finish', …)` are not points.
- 11. `redirect` keeps args 0 and 1. Cost: the args mark the status position as steering. Args are metadata only.

## Recommendation

Confirm all eleven. The independent label reviewer formed its own view first and agreed with all 11. Its MINORs changed no label. The deciding recall is at or above 97.2% on both corpora, C9 holds at 61/65 and 19/21, and no new `source ∩ sink` function appears. The scan cost is the open risk, but this question does not decide it. If you want the Express-forms cost fix made before slice 9, say so with your answer.

Status: slice 8 complete and committed at 017f96a on branch express-map.
Sources: evidence/slice-8.md (Files, Counts, Witness results, Recall, Judgement calls, source-sink hits read, Label review, Deviation 4, Limits, Reviews); 04-slices.md (row 8, C70, C75, C76, C91, C92, C95); scan-results/express-map/witness-8.log
Do you confirm slice 8's eleven judgement calls as classified (reply "confirm"), or name the calls to change?
