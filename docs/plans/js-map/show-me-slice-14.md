## Delivered

Recall now leaves out the literal-`require` sites, and the two over-matching shapes are narrower. On the seed map, the JS TOTAL lines change like this (slice 13 -> slice 14):

```diff
- pm2       map      TOTAL oracle sites 617, found 135 -> 21.9%
+ pm2       map      TOTAL oracle sites 135, found 135 -> recall 100.0%; precision 100.0%; skipped literal 482
+ pm2       +overlay TOTAL oracle sites 135, found 135 -> recall 100.0%; precision 100.0%; skipped literal 482
- verdaccio map      TOTAL oracle sites 118, found  89 -> 75.4%
+ verdaccio map      TOTAL oracle sites 114, found  85 -> recall 74.6%;  precision 100.0%; skipped literal 4
- verdaccio +overlay TOTAL oracle sites 118, found 113 -> 95.8%
+ verdaccio +overlay TOTAL oracle sites 114, found 113 -> recall 99.1%;  precision 100.0%; skipped literal 4
```

- `tools/oracle/javascript/jsmap.js oracle` prints `#literal\t<id>\t<file>\t<line>\t<i>[,<i>…]`. A line gets the mark only when every call of the id on that line has a literal there.
- `tools/recall.py` (JS only) leaves an entry's `skip_literal` sites out and prints `skipped literal <n>` on every JS TOTAL, 0 included.
- `build/lang/javascript.py`: a new `NO_IMPORT_FORM` table drops the import form for `fs.WriteStream.write` and `http.IncomingMessage.headers`. Two forms replace it: `cast_receivers` (`as unknown as WriteStream`) and `handed_receivers` (`http.createServer((req, res) => req.headers)`). The shapes of every other entry are unchanged.
- New hand fixtures `tests/javascript/poi-sink.{js,ts}` and `poi-source.{js,ts}`. `Makefile` prints `scan s:` (pm2 2.9, verdaccio 2.3, of 1800).
- Mechanical: `basic/expected.tsv` gained 16 `#literal` lines. Under C129, one `T50_LINES` shape line was replaced by its two measured lines. Every ceiling stays the same.

## Proof

- The six slice-13 lines (`lib/API.js:294,607,608`, `CliAuth.js:230,249,256`, `core/url/src/index.ts:125,126,135`) -> the grep prints 0 map points. Remaining extras: 0.
- No site is lost +overlay. pm2 `headers` stays 2/2 and verdaccio `headers` 12/12. `fs.WriteStream.write` stays 1/1.
- Two map-alone losses are accepted, both verdaccio express `req.headers`, and both keep their +overlay point:
  - `packages/middleware/src/middlewares/request-options.ts:14`
  - `packages/plugins/audit/src/audit.ts:38`
- The oracle with `#literal` loses no slice-11 line. There are 1,036 `#literal` lines on pm2 and 360 on verdaccio.
- Witnesses at e0b8b1f:
  - `make js-test` exit 0 (181 and 131 tests OK);
  - `make generate && make check` exit 0 (557 OK, rule tests `passed=102 failed=0`, Go/Python/Java unmoved);
  - the regress diff is empty.

Built-in reach. This is a diagnostic table and sets no bar:

| corpus | built-in ids | sites | map | with overlay | ceiling with overlay incl. built-ins |
|---|---|---|---|---|---|
| pm2 | 96 | 1,202 | 46.01% | 67.89% | 87.99% |
| verdaccio | 120 | 1,357 | 48.12% | 82.24% | 87.48% |

Both ceilings are under 90.0%, which points to a likely shortfall at slice 21 (its C126 (3) watch decides). Most of the unreached sites are pm2's `globalThis.Function.prototype` (52 sites, 0 reached) and `Promise.then`/`catch`: 21 and 14 sites on pm2 with 0 reached, 23 and 22 on verdaccio with 2 reached with the overlay.

Reviews:
- code review round 1: FIX FIRST;
- security: CLEAR;
- Rework 1, then code review round 2: SHIP;
- the witness run then failed `make js-test` and `make check` on T95d, and Rework 2 (e0b8b1f) fixed it by moving the surface check into T99;
- QA: VERIFIED.

## Limits

These are the judgement calls from slice-14.md, numbered for C124. Confirm or correct each one by number. `[!]` marks the flagged calls.

1. The narrowing is a per-id table in the generator, `NO_IMPORT_FORM`. A rule by name would drop the import form from 7,947 of 11,212 member ids with producers. Cost: a later over-matching id needs its own row and measurement.
2. [!] Accepted loss: an express handler's `req.headers` gets no map point, so verdaccio loses its 2 sites map alone. Both keep their +overlay point, and T100 pins the loss.
3. The callback form is not generalised. `http.ServerResponse.end`, `IncomingMessage.event:data` and the other handed-out members keep only the import form.
4. The callback form reaches only an inline function or arrow. It misses a handler passed by name, `server.on('request', cb)` and a destructured `({ headers })`. pm2 keeps 2/2.
5. [!] The cast form binds `$V = $CE as T` only. The engine also matches `make() satisfies WriteStream` and cannot tell the two forms apart, so this is a recorded over-match risk. Neither corpus has such a variable today (extras 0).
6. `#literal` marks a line only when every call of the id on that line is literal.
7. The built-in reach table counts deciding sites. Its `map` column is round 2's map-alone status, not the seed map's points. The table sets no bar.
8. [!] Constant specifiers: `const M = 'x'; require(M)` gets no point because the engine propagates constants, but the oracle does not mark it, so the site stays in the denominator as a miss. This costs 0 sites on both corpora.

Call 9 (`scan s:` timing) is a measurement note. No other limit is recorded.

## Next

Slice 15: classification of code execution (2160 ids). Per C124, it waits on your answer to judgement calls 1–8.

## Recommendation

Continue. Every witness passes, no +overlay site is lost, and the two map-alone losses are named and kept by the overlay. Calls 2, 5 and 8 are the ones to check.

Status: slice 14 completed, and its proof line is in 00-status.md (3a3bbf8). Slice 15 is next. Answering "continue" confirms judgement calls 1–8 as recorded. A correction should name the call number.

Sources: evidence/slice-14.md (blocks 3–5, Rework 1–2, Judgement calls, Reviews); evidence/tdd-slice-14.md; 04-slices.md row 14, C121, C122, C124, C127–C129; 00-status.md.

Continue to slice 15, or re-steer?
