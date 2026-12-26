# Slice 10: classified — the module functions, prototypes, removed names, and option and data types

## Delivered

All 70 slice 10 ids are decided, so the map is fully classified: **394 symbols, 126 mapped, 268 excluded, 0 unreviewed**, with no seed marker left. 3 are mapped, all sinks: sink/deserialize for `express.json` [0] and `express.urlencoded` [0] (the options), and sink/file-read for `express.static` [0] (the root). These are the three seed rows decided again, and none keeps `seed, provisional (C77)`. 67 are excluded: 41 exact rows (`raw`, `text`, `query`, the 3 prototypes, the 17 names Express 4 removed, the 14 types, and 4 members) and 5 globs covering 26 members (`ByteRange`, `CookieOptions`, `ILayer`, `MediaType`, `RouterOptions`).

```diff
  maps/javascript-ext-express.yaml                    3 seed rows re-decided, + 46 exclusion rows (41 exact + 5 globs), header's seed paragraph in the past tense
  rules/javascript-ext-express/poi-sink.yaml          generated: 14 rules before and after, metadata only (1,665,904 -> 1,669,870 bytes)
  coverage/javascript-ext-express-coverage.json       generated: 394 symbols — mapped 126, excluded 268, unreviewed 0
+ docs/plans/express-map/evidence/slice-10.md
```

No generator, test or hand fixture changed, and no entry or exclusion of slices 7, 8 or 9 changed. Every earlier rule is byte-identical apart from `metadata` and `message`: entrypoint 59, config 19, sink 14, source 36, none gone, none new.

## Proof

**Witness of record:** `scan-results/express-map/witness-10.log`, `witness-exit=0 seconds=12427`, on the round 1 map.
- 70 decided, 0 unreviewed, 0 seed markers. "Slice 10 adds": 0 unreviewed over the whole map.
- `make check` reported `--- passed=336 failed=0 no-fixture=0 ---` with 0 timeouts; `Ran 668 tests`, `OK (skipped=113)`.
- The regress exited 0. The reads check needed 45 functions and found 0 missing. The `--js-only` diff was empty.
- Round 2 changed the header, one note and reasons only. The seed-marker grep prints 0, `make generate` changed only one `poi-sink` note, `make validate drift` exited 0, and the 5 sink pairs passed.

| corpus | map | +overlay | claimed |
|---|---|---|---|
| verdaccio | 185/268 69.0% | 261/268 97.4% | 185/187 98.9% |
| growthbook | 874/3059 28.6% | 3025/3059 98.9% | 874/876 99.8% |

`c9: overlay 61/65, claimed-map 19/21`

**What the numbers mean:**
- Every line is slice 9's, value for value. No rule body changed, and every `poi.jsonl` compares equal to slice 9's on all three corpora. The deciding values are all at or above 90.0%, so no recall watch is due.
- Slice 10 ids with oracle sites are the re-decided seeds: verdaccio `express.json` 5/5 and `express.urlencoded` 1/1. `express.static` has 0 sites, and growthbook has 0 sites of any slice 10 id. It calls the body-parser package directly, which is outside the surface (C1).
- The six slice 10 points are all registrations in set-up functions (`registerBodyParser`, `webAPIMiddleware`, `ProxyAudit.register_middlewares`, `initializeServer`), never in a handler.

**Reads (45).** These are slice 9's 45 functions, each with exactly slice 9's points, and every verdict holds. No slice 10 point lands in any of them.

**Reviews:**
- Label review (C75): SHIP, with no MAJOR. The reviewer formed its own view first and agreed with all 9 calls. One MINOR: call 3's cost blamed JS syntax, but the cause is the generator's `RESERVED` skip. There were also three nits. All were fixed in round 2 with no label or args change.
- Code review round 1: FIX FIRST. The MAJOR: the map header still held the exact text `seed, provisional (C77)`, so slice 12's grep would print 1. Round 2 fixed it, and the grep prints 0. The witness of record's values replaced Engineering's own runs in the `- time:` line, the watch and Limits 1. The proof line records `code-review=SHIP`.
- QA: VERIFIED. Three non-blocking slips were fixed after QA. Security review: not run (a map-only slice, C75).

## Limits

- **The time watch is open.** growthbook's scan took 2,872.6 s in the witness of record, 80% of its 3,600 s limit (C91). That is a 44% rise (881.2 s) over slice 9's 1,991.4 s. The map did not cause it: no rule body changed and the points are identical. Nothing measured explains it. About 727 s is left under the limit for slice 12, which should record `uptime` right after the regress. The lever is still a cost fix to `build/lang/javascript.py`'s Express forms, which this slice did not make.
- **Few labels are measured.** `json` and `urlencoded` have 6 oracle sites, all on verdaccio and all found. `static` and the 67 exclusions have none.
- **Option keys get no point** (call 5; Known limits JavaScript (c)). The fix would be a generator form, not a label.
- The Express 4 sources cited are 4.21.2. 4.22.3's `lib/express.js` was not opened (call 7).

## Next

Slice 11, the bundled-rule cross-check (0 names the map cannot classify), then slice 12, completion. Your answer becomes a C-row first, as C97 recorded slice 9's.

**The four calls to look at hardest:**
- **1. [!] `express.json` and `express.urlencoded` stay sink/deserialize [0], against D22 and go.yaml's `ParseForm` exclusion (L1453).** Express keeps the decoder's set-up apart from the value it fills, and body-parser runs `JSON.parse(body, reviver)`. `strict`, `reviver`, `type` and `extended` steer the decode. Cost: the point is the registration, so it never joins a request source in `source ∩ sink`, and `sink − sanitizer` lists every registration. The label does not see `extended`, so a flat parse is labelled too. The alternative is to exclude both. That would also mean editing `tests/javascript-ext-express/poi-sink.ts` L11–L14, which is outside row 10's files.
- **3. [!] `express.static` is sink/file-read [0], as echo's `Static` and `net/http.FileServer` are, with no entrypoint label, unlike gin's `Static`.** It registers no route. Send confines the path (a confined call is still a sink, D18 (4)). The dotfile finding: on express4 (send 0.19.0), a probe got 200 and the file's text for `/s/.git/config`, and 404 for `/s/.env`. express5 got 404 for both. Cost: the label does not tell express4's dot-directory exposure from express5's refusal; the note does. Renamed forms (`import { static as serve }`) get no point because of the generator's `RESERVED` skip, a gap that could be closed. There are 0 corpus sites.
- **5. [!] The option types' members are excluded, against the Go maps:** `CookieOptions.*` (11), `SendFileOptions.headers`, `DownloadOptions.headers` and `RouterOptions.*`. `build/lang/javascript.py` has no options-literal key form. A mapped member would match only `($X: CookieOptions).httpOnly` reads, never `{httpOnly: false}`. They are covered as arguments of `res.cookie` [0, 1, 2], `sendFile`, `download` and `app.set`. Cost: `--facet cookie` cannot ask for `httpOnly: false`. growthbook `signup-attribution.ts:54` gets no point at all, and `express.Router({ caseSensitive: true })` gets none.
- **9. [!] `ILayer.params` and `ILayer.path` are excluded, though they hold request data.** A layer is one object shared by every request and holds the last match. The router hands the same values to the handler as `req.params` and `req.baseUrl`, both mapped sources (slice 7). Cost: reading `layer.params` while walking the stack gets no source point. No corpus does.

**The other five:**
- 2. `raw` and `text` are excluded: they decode no structure, and the bytes are `req.body`. Cost: a raw or text parser's registration, `limit` and `inflate` have no point.
- 4. `express.query` (express4) is excluded: inside an app its parser never runs, unless a custom `query parser` returns a falsy value. Cost: use outside an Express app gets no point. 0 sites.
- 6. The prototypes `application`, `request` and `response` are excluded. Cost: a patched-in response writer gets no point, and neither does its `this.send(…)`.
- 7. The 17 names Express 4 removed are excluded: throwing getters in 4.21.2 and absent from 5.2.1. Cost: none on a working program.
- 8. The data and handler types are excluded: an interface without `callable` gets no generator form (C79). Cost: a value the program annotates with one of these types gets no point.

## Recommendation

Confirm all nine. The independent label reviewer formed its own view first and agreed with all 9, and none of the round 2 fixes changed a label. Recall, C9, the points and `source ∩ sink` are all unchanged from slice 9, and the map now has 0 unreviewed ids. This question does not decide the scan-time watch or the options-literal generator form (Limits 1 and 3). If you want either followed up, name it with your answer.

Status: slice 10 complete and committed at 5288250 on branch express-map.
Sources: evidence/slice-10.md (Files, Counts, Witness results, C76 lines, Against slice 9, Judgement calls, source-sink hits read, Label review, Deviations, Limits, Reviews); scan-results/express-map/witness-10.log; 00-status.md (slice 10 proof line)
Do you confirm slice 10's nine judgement calls as classified (reply "confirm"), or name the calls to change?
