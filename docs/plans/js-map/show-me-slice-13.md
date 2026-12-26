## Delivered

`make regress-javascript` now runs on pm2 and verdaccio. It measures recall two ways, map alone and with the overlay, and also runs the floor and `source-sink`. The Go, Python and Java recipes are unchanged. No signature changed; the tools gained flags and branches.

```diff
  make regress            # now ends with regress-javascript
+ regress-javascript      # per corpus: verify -> oracle -> anchors -> overlay_javascript.py
+                         #   -> scan.sh -> feed.py -> recall x2 -> floor x2 -> compose x2
  tools/recall.py   + javascript branch; --overlay FILE (tsv-sha256 must match, else exit 2)
  tools/feed.py     + drops/counts an overlay record outside its overlay_file
  tools/compose.py  + key (file, function, function_line, function_column); --map-only; origin in --json
  tools/floor.py    + --ext repeatable
```

## Proof

Witness (1), rerun for rework 1, took 17 s (the first run took 25 s). **These numbers come from the 9-entry seed map (C88). They are not C6's measurement.**

| corpus | map TOTAL | +overlay TOTAL | framework | floor | source-sink map / +overlay |
|---|---|---|---|---|---|
| pm2 | 135/617, 21.9%; precision 71.3% | 135/617, 21.9%; precision 71.3% | 0/0 (0.0%) | 0/0 and 0/0 | 0 / 0 |
| verdaccio | 89/118, 75.4%; precision 56.0% | 113/118, 95.8%; precision 65.4% | 22/26 (84.6%) | 0/0 and 0/0 | 0 / 0 |

The 0 `source-sink` counts were checked against `poi.jsonl`. pm2 has 4 functions with a source and verdaccio has 9, and none of them holds a sink. QA recounted these numbers.

Three findings from reading the tables:
1. **pm2's map TOTAL is mostly literal `require('…')` sites.** 482 of the 493 `globalThis.require` sites are literal-specifier calls. C94's `skip_literal: [0]` deliberately gives them no point, but recall still counts them. Without them pm2 is 124/124 (100.0%).
2. **`fs.WriteStream.write` over-matches: 46 on pm2, 62 on verdaccio.** These are sink/file-write labels on stdio and project-object writes, e.g. `process.stdout.write('\x1b[2J')` and `this.context.stderr.write(…)`. Each could create a false `source ∩ sink`. The rule shape comes from the generator (slices 5 and 8).
3. **`http.IncomingMessage.headers` over-matches: 6 on each corpus.** On pm2 (`CliAuth.js`) they are the headers of an outbound `fetch` response. On verdaccio (`core/url/src/index.ts`) they are verdaccio's own `RequestOptions`. Both are name-only matches that get the wrong id.

Witnesses (2) and (3) ran at c8a5aa3:
- `make js-test`: exit 0. `Ran 175 tests` OK and `Ran 127 tests` OK (skipped=1), and every Acceptance row passed.
- Regress diff: empty, with 3 exits 0 and the same 18 `sha256` lines. Go, Python and Java output did not move.

Review path:
- code review: FIX FIRST, then SHIP. T48 now asserts literal values on a two-file fixture.
- security: CLEAR. Its MINOR is settled: the `+overlay` list is now JSON with `origin`.
- QA: VERIFIED. It corrected two errata: verdaccio has 9 functions, not 10, and pm2's propagator is `url.URL`.

## Limits

- The invariants rest on fixture tests. `source-sink-calls`, `sink-sanitizer` and `entrypoint-guard` have no JS test.
- docs/TOOLING.md does not yet describe `--overlay`, `--map-only` or the repeatable `--ext`.
- `js_anchor_mismatch` is 43 and 75, and `overlay_duplicate` is 5 on verdaccio. These are informational and not gated.

## Next

No approved slice remains. C83 requires a full Gate 4 update next. It adds the classification slices, each ending with `make regress-javascript` and a hand reading of every new `source-sink` hit. It also adds a cross-check slice (T51, 0 in-scope names unclassified) and a docs slice. C6 is not met yet.

## Recommendation

Re-steer; do not complete the feature. Go into C83's Gate 4 update and carry three items into it: the `skip_literal` denominator question for C6 (2)/C114 (your decision) and the two generator over-matches (`fs.WriteStream.write`, `http.IncomingMessage.headers`).

Status (supplied context): slice 13 is completed, with its proof line in 00-status.md (commit 01f3f61). 17,110 of 17,120 surface names are unreviewed. The classification slices are to be sized from the surface: globalThis 3,273, crypto 2,125, http2 1,456, zlib 1,181, fs 782, 60 modules. SMTC is unhealthy, so only native reads were used.
Sources: evidence/slice-13.md (Witness (1)-(3), Hand reading, Read while listing, Limits, Reviews); evidence/tdd-slice-13.md; 04-slices.md (row 13, Slice 13 interfaces, C83); 01-product.md (C6, C114); 00-status.md (Slice 13 proof).
Complete the feature, or re-steer?
