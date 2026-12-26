# Slice 14: the literal tag, recall's `skipped literal`, the two narrowed shapes and the built-in reach table (C121, C122, C127, C128)

## Engineering

### What was built

- **`tools/oracle/javascript/jsmap.js oracle`** prints `#literal\t<id>\t<file>\t<line>\t<i>[,<i>…]` beside a call or `new` site (C128 (2)). `i` is an argument position holding a string literal or a template with no substitution (`ts.isStringLiteralLike`), the arguments C94's `"..."` matches. Every other line is unchanged.
  - Sites are per `(id, form, file, line)`, so the mark is per `(id, file, line)`. Its positions are those literal in **every** call or `new` of the id on that line. `require('a'); require(n);` on one line is one site that a point on `require(n)` covers, so it gets no mark (T98, second test).
  - An event site (`req.on('data', …)`) carries no mark; the `on` call beside it does.
  - `tests/javascript/oracle/basic/expected.tsv` gained 16 `#literal` lines and lost none. The new fixture `tests/javascript/oracle/literal/` holds T98's five calls.
- **`tools/recall.py`**, `javascript` only (C121, C127):
  - A `#literal` line must have 5 columns, a numeric line and numeric positions, else exit 2 (`malformed oracle line`).
  - For an entry with `skip_literal`, a `call` or `new` site whose mark holds every `skip_literal` position is left out of that entry's denominator. A site of another form on the same line (`typeof require` beside `require('x')`) stays.
  - Their number is printed beside each JS TOTAL as `; skipped literal <n>`, after `; unresolved <n>` and before the `; counted …` suffix, and is printed when 0.
  - Go, Python and Java never reach the branch: a `#literal` line in their TSV is a malformed tag as before.
- **`build/lang/javascript.py`** (C122, C128 (1)):
  - `NO_IMPORT_FORM`: a table of the two entries, each with the over-match slice 13 measured. Their import form (C33, `$X.m` in a file importing a producer) is not written; `_via` drops it in `shapes` and `_fixture_exprs`, so the rules and the generated fixtures agree.
  - These two entries alone get two forms that take over what the import form reached:
    - `cast_receivers` (under `typed`): a variable set from a cast to the type, `const d = make() as unknown as WriteStream; d.write(x)`. The engine gives `d` no type from the cast (measured: the typed form `($X: WriteStream)` gave no point), so the cast is bound as `_bound` binds a maker, with its reassignment guard. `typed_types` was split out of `typed_receivers` so both use one list of type spellings.
    - `handed_receivers` (under `ctor`): the parameter of a function or arrow passed to a maker of a `HANDED_OUT` holder, `http.createServer((req, res) => req.headers)`, `https.get(u, (res) => …)`. The new `HANDED_PARAM` gives the parameter position (`IncomingMessage` 0, `ServerResponse` 1).
  - Every other entry's shapes are unchanged (Deviation 1).
- **New hand fixtures** `tests/javascript/poi-sink.{js,ts}` and `poi-source.{js,ts}`, run by `tools/test-rules.sh` against the generated `rules/javascript/` (T99's and T100's cases, with `ruleid:` and `ok:` lines). Against the pre-slice rules each file fails on its `ok:` lines (measured: poi-sink.ts lines 23, 25, 27, 29; poi-source.ts 28, 33, 35, 37).
- **`docs/plans/js-map/evidence/feasibility-js.py`**: a `#literal` line is checked for its 5 columns and set aside, as `#fact` is.
- **`docs/plans/js-map/evidence/overlay-projection.py`**: `--overlay-dir DIR` and `--with-built-ins` (C128 (4)); see the docstring.
- **`Makefile`**: `regress-javascript` prints `  scan s: <seconds>` per corpus, timed around the scan step with `$(PY)`'s clock (C128 (5)).
- **Tests**: `test_jsmap.py` class `Literal` (T98 ×2); `test_recall.py` `JavaScript` (T98b ×2); `test_lang_javascript.py` class `NarrowedShapes` (T99, T100); `test_feasibility_javascript.py` `OracleLines` (T98, the `#literal` line set aside).

### Deviations

1. **The cast and callback forms are confined to `NO_IMPORT_FORM`'s two entries.** The callback form was first written for every member of a handed-out class.
   - That gave `http.ServerResponse.end` a precise point on feasibility's fixture B_JS (`http.createServer((req, res) => { res.end(); })`).
   - Eight `test_feasibility_javascript` tests then failed with higher ceilings than slice 12 measured, e.g. `'feasibility-deciding deciding ceiling: 100.00% (10/10)' != '… 90.00% (9/10)'`.
   - Row 14 lets that test file change only for `#literal`. So the two new forms now replace the import form only where it is dropped, and every other entry's shapes are as before. Six of the eight pass again (tdd-slice-14.md).
   - Generalising the callback form is a recall gain for `IncomingMessage`/`ServerResponse` members. It is left for a C126 (3) fix with its own red test (Judgement call 3).
2. **Resolved in rework 1 by C129. T50 and T92 of `test_feasibility_javascript.py` failed on one expected line of `T50_LINES`, which row 14 did not let this slice edit:**
   - expected `feasibility-mixed shape import: pairs 2, admitted 1, results 6, on a site 2, sites credited 1`;
   - measured `feasibility-mixed shape import: pairs 1, admitted 0, results 5, on a site 1, sites credited 0` and `feasibility-mixed shape ctor: pairs 1, admitted 1, results 1, on a site 1, sites credited 1`.

   The site is fixture D_JS's `fs.createWriteStream('p').write('y')`, an `fs.WriteStream.write` call. The import shape admitted it before C122. Now the ctor shape does, as T99 requires.
   - Every ceiling line is unchanged: deciding 87.50% (7/8), admitted 80.00% (8/10), without built-ins 77.78% (7/9).
   - Only the per-shape attribution moved. C122's narrowing of `fs.WriteStream.write` makes this unavoidable.
   - Row 14 limits `test_feasibility_javascript.py` to `#literal` handling, so witness (1) (`make js-test`) cannot pass as the plan is written.
   - C129 (approved with Gate 4) allowed replacing that entry with the two measured lines, re-derived by hand: d.js line 2 is one ctor pair with one result on its site; the import shape keeps b.js's `res.end()`, with 5 results and 1 on the site. The D_JS comment and the comment above the shape lines now name the ctor shape. Nothing else in the file changed, and T50 and T92 pass.
3. **The T98 fixture uses the committed surface** (`coverage/javascript-api-surface.txt`), because `basic/surface.txt` has no `url.URL`.
4. **`skipped literal` is printed on every JS TOTAL**, 0 included, after `unresolved` and before `counted`. It is never printed for Go, Python or Java.

### Judgement calls

1. **The narrowing is a per-id table in the generator (`NO_IMPORT_FORM`), not a member-name, class-level or map rule.**
   - A rule "drop the import form when another type of the producer modules has a member of that name" would drop it from 7,947 of 11,212 member ids with producers (71%). With globalThis types added, the count is 9,089 (measured with `Index` over the committed surface).
   - That would rewrite slice 12's measured feasibility, and T86 (slice 8 Deviation 1) pins the import form under the default `via`.
   - The map's `via:` gives the same effect per entry, but `maps/` is outside row 14.
   - No variable name is read anywhere: the table is keyed by surface id, and each row carries the over-match slice 13 measured.
   - Cost: a later over-matching id needs its own row and measurement (a C126 (3) fix).
2. **An express handler's `req.headers` is an accepted loss, map alone (C128 (1)).**
   - verdaccio `packages/middleware/src/middlewares/request-options.ts:14` (`headers: req.headers as IncomingHttpHeaders`, `req: $RequestExtend`) and `packages/plugins/audit/src/audit.ts:38` (`req: Request` from express) lose their map point. Both are `#framework` sites.
   - Both were read on the corpus source. Both are inbound requests, so `http-request` is the right label, and the map reached them only through the import form that also matched `requestOptions.headers` in `core/url`.
   - Both keep their +overlay point (+overlay `headers` 12/12).
   - T100 pins the loss as no map point on `app.get('/', (req: Request) => req.headers)`.
3. **The callback form is not generalised** (Deviation 1). `http.ServerResponse.end`, `http.IncomingMessage.event:data` and the other handed-out members keep the import form and get no callback form.
4. **The callback form reaches a function or arrow passed inline to a maker only.** It does not reach:
   - a handler passed by name (`http.createServer(handle)` with `function handle(req, res)` elsewhere);
   - `server.on('request', cb)`;
   - a destructured parameter (`({ headers }) => …`).

   pm2's `Serve.js` passes its handler inline, so pm2 `headers` keeps 2/2 map alone.
5. **The cast form binds `$V = $CE as T` only.** It does not bind an angle-bracket cast (`<T>x`, .ts only; measured to match with its own pattern, not added).
   - Corrected in rework 1: the engine's `$CE as T` also matches `const k = make() satisfies WriteStream` (measured), and `e satisfies T` keeps `e`'s own type, which need only be assignable to `T`.
   - A `pattern-not-inside: $V = $CE satisfies T` cannot remove it: probed on `const a = make() as WriteStream; a.write(x)` beside the `satisfies` case, it removed both points. The engine does not tell the two forms apart.
   - So a `satisfies`-bound variable is a recorded over-match risk (a limit), not a guard. Neither corpus has one: the two ids' map extras are 0 (block (4)).
6. **`#literal` marks a line only when every call of the id on it has the literal.** A site is per line, so `require('a'); require(n)` stays a site that a point covers.
7. **The built-in reach table** counts each built-in id's deciding sites (not on a `#framework` line). `map` is round 2's map-alone status (feasibility-2's `sites.tsv`, the generator's ceiling over every id), not the seed map's points. `overlay` is that or a credited diagnostic-overlay result. It sets no bar.
8. **Constant specifiers (rework 1 probe).** The engine's `"..."` follows constant propagation: `const M = 'x'; require(M)`, `const L = "y"; require(L)` and even an unreassigned `let V = 'z'; require(V)` get no point, while `require(n)` does (probe on rules/javascript/poi-sink.yaml, .js and .ts).
   - The oracle marks only literal arguments, so such a site stays in recall's denominator as a miss: an asymmetry, recorded as a limit with no jsmap.js change.
   - It costs 0 sites on both corpora. pm2's map finds 11 of 11 `require` sites. verdaccio's 3 map misses are a bare `typeof require` read (`loadTranslationFile.ts:17`) and two `requireModule(path)` calls with a parameter specifier (`loaders/src/utils.ts:38`, `plugin-verifier/src/diagnostics.ts:70`).
   - Marking constants in the oracle would need the engine's propagation rule (which here includes an unreassigned `let`), which the checker's literal types do not give.
9. **`scan s:`** is the wall time of the scan step (`limit.py` + `scan.sh`), read with `$(PY)`'s clock, to one decimal.

## Witness

Blocks (1), (2) and (6) are the main agent's, after code review. Single test files run during the cycles are in tdd-slice-14.md.
- `test_jsmap` 73 OK and `test_recall` 37 OK.
- `test_lang_javascript` 35 OK (75 s) and `test_generate_javascript` 5 OK.
- `test_overlay_javascript` 15 OK.
- `test_feasibility_javascript`: 18 of 20 OK at first, with T50 and T92 failing (Deviation 2); after rework 1, see "Rework 1" below.

`git diff --exit-code <slice 13 commit> -- rules/go rules/go-ext-* rules/python rules/java tests/go tests/go-ext-* tests/python tests/java coverage/go-* coverage/go-ext-* coverage/python-* coverage/java-*` exit=0 after `make generate`.

### Rule-test time (C128 (5))

Each JS rule-test pair under `tools/limit.py --seconds 300`, generated and hand-written fixtures. The slowest is `poi-source generated/poi-source/01.ts`, 0.57 s of `RULE_TEST_SECONDS` 300, so there is no C126 (3) entry:

```
rule-test poi-propagator generated/poi-propagator/01.js rc=0 0.19s passed=1
rule-test poi-propagator generated/poi-propagator/01.ts rc=0 0.19s passed=1
rule-test poi-sink poi-sink.js rc=0 0.19s passed=1
rule-test poi-sink poi-sink.ts rc=0 0.19s passed=1
rule-test poi-sink generated/poi-sink/01.js rc=0 0.19s passed=1
rule-test poi-sink generated/poi-sink/01.ts rc=0 0.19s passed=1
rule-test poi-source poi-source.js rc=0 0.19s passed=1
rule-test poi-source poi-source.ts rc=0 0.19s passed=1
rule-test poi-source generated/poi-source/01.js rc=0 0.51s passed=1
rule-test poi-source generated/poi-source/01.ts rc=0 0.57s passed=1
```

### Block (3): the oracle after the literal tag

Slice 3's block (2) as written, then the slice 14 check:

```
  pm2: verified at cd6b1b4c592117212d7349d6932288613f336c15
pm2 exit=0
0
0
2
  verdaccio: verified at 8e9efd1a907706d6e67416f102cd33f54b6d6fb0
verdaccio exit=0
0
0
2
150
0
-- the slice 14 check
0
0
482
pm2 lines     6274 literal 1036 diff-lt 0
verdaccio lines     4038 literal 360 diff-lt 0
```

The two `diff … | grep -c '^>'` lines print 0 and 0: no line of slice 11's post-C117 output is lost on either corpus. The last two lines also count `<` (lines only in the new output, `#literal` aside): 0 on both, so the outputs equal slice 11's apart from 1,036 and 360 `#literal` lines. pm2 has 482 `#literal\tglobalThis.require` lines, the 482 literal specifiers slice 13 counted.

### Block (4): the JS regress

`make regress-javascript`: exit=0, real 26.29 s. The lines that are not `limit:` notices:

```
== pm2
    138 findings, 0 errors
  scan s: 2.9
  overlay out-of-scope: 0
  anchor failures: 0
    map      TOTAL oracle sites 135, found 135 -> recall 100.0%; points 144, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 1; skipped literal 482; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
    framework 0/0 (0.0%)
    +overlay TOTAL oracle sites 135, found 135 -> recall 100.0%; points 144, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 1; skipped literal 482; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
  source-sink map 0
  source-sink +overlay 0
== verdaccio
    115 findings, 0 errors
  scan s: 2.3
  overlay out-of-scope: 0
  anchor failures: 0
    map      TOTAL oracle sites 114, found 85 -> recall 74.6%; points 86, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 3; skipped literal 4; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0
    framework 26/26 (100.0%)
    +overlay TOTAL oracle sites 114, found 113 -> recall 99.1%; points 140, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 3; skipped literal 4; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0
  source-sink map 0
  source-sink +overlay 0
```

- `grep -cE '^    map      TOTAL .*skipped literal [0-9]+'` prints 2. `grep -cE '^  scan s: [0-9.]+$'` prints 2 (2.9 s and 2.3 s of `SCAN_SECONDS` 1800).
- The six slice-13 lines' map points (`lib/API.js:(294|607|608)`, `CliAuth.js:(230|249|256)`, `core/url/src/index.ts:(125|126|135)`): the grep prints 0.
- The remaining extras (`comm -23` of the two ids' map points against the oracle's sites of those ids): 0 lines, so there is no `- extra:` line.
- +overlay found, per `javascript.recall-overlay.txt`, with slice 13's in brackets:
  - pm2 `headers` 2 of 2, each label (2);
  - verdaccio `headers` 12 of 12, each label (12);
  - verdaccio `fs.WriteStream.write` 1 of 1 (1).
- Map alone:
  - pm2 `headers` stays 2 of 2, `lib/API/Serve.js:230` and `:234`, now through the callback form;
  - verdaccio `fs.WriteStream.write` stays 1 of 1, `packages/logger/src/prettify.ts:110`, through the cast form;
  - verdaccio `headers` falls from 2 to 0 of 12.
- `source-sink map` and `+overlay` are 0 on both corpora, so no function is read.


- total: pm2 map TOTAL oracle sites 135, found 135 -> recall 100.0%; points 144, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 1; skipped literal 482; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
- total: pm2 +overlay TOTAL oracle sites 135, found 135 -> recall 100.0%; points 144, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 1; skipped literal 482; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
- total: verdaccio map TOTAL oracle sites 114, found 85 -> recall 74.6%; points 86, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 3; skipped literal 4; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0
- total: verdaccio +overlay TOTAL oracle sites 114, found 113 -> recall 99.1%; points 140, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 3; skipped literal 4; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0
- lost: map verdaccio http.IncomingMessage.headers packages/middleware/src/middlewares/request-options.ts:14 (both labels) — `headers: req.headers as IncomingHttpHeaders`, `req: $RequestExtend` (express); read: an inbound request, reached before only by the import form; kept +overlay (Judgement call 2)
- lost: map verdaccio http.IncomingMessage.headers packages/plugins/audit/src/audit.ts:38 (both labels) — `req: Request` from express; read: an inbound request, reached before only by the import form; kept +overlay (Judgement call 2)

No site is lost +overlay. verdaccio's map TOTAL falls from 89 to 85 found. That is these two sites under each of the entry's two labels; the denominator also lost 4 literal `require` sites (118 to 114). The other entries' rows are unchanged from slice 13, and pm2's map TOTAL is 135 of 135 (slice 13: 135 of 617 with the 482 literal sites).

### Block (5): the built-in reach (C128 (4))

`build/overlay_javascript.py --entries surface` with no `--built-ins`, from block (3)'s TSV, gave exit=0 on both corpora: 5,202 rules for pm2 (the slice 11 overlay had 2,218) and 13,436 for verdaccio (6,244). `overlay-projection.py --corpora pm2 verdaccio --with-built-ins --overlay-dir scan-results/js-map/overlay-bi` gave exit=0 and printed 216 reach rows (`grep -cE` prints 216). Its other lines:

```
built-in ids: 2053
pm2 inputs: overlay sha256 112ccafa931f524a2ab4041b544cfc12372e103dce409b2ea60ab975f14d609c, oracle TSV sha256 26c6dca492f25a0099ccffb2e0b300489e7a9d021aaef11904c8cdec2c2c120d (the overlay header's), round 2 oracle sha256 3ce8903deca91de8318c163b8b06ff27d57d5313353d3b3ce31c43ca1ca1d313, round 2 sites sha256 64fe17fbd6b036673c6f0d2f14c9670a3172fc82abdac825adac6790d8c47e1d
pm2 deciding sites: 3640
pm2 added sites: 0
pm2 added-site ids outside the surface: 0
pm2 overlay rules: 5202
pm2 overlay scan: 416 results, out-of-scope 0, built-in ids 0, kept 416, 2.7 s
pm2 deciding: 3640 sites, 2907 admitted by the map alone (round 2's status), 3203 with the overlay
pm2 deciding sites admitted only by the overlay: 296
pm2 projected: deciding ceiling with overlay 87.99%, overlay precision 96.63%, uncredited no site 3 other id 11
pm2 uncredited detail: credited 402/416; no site 3 (of which a surplus on a line whose own-id sites are taken: 3); other id 11
pm2 projected round 3 scan s: 94.0 of SCAN_SECONDS 1800
pm2 uncredited id: globalThis.RegExp.$_ 8 e.g. lib/API.js:1479 (other id: globalThis.RegExp.test); lib/API/LogManagement.js:211 (other id: globalThis.RegExp.test); lib/API/LogManagement.js:337 (other id: globalThis.RegExp.test)
pm2 uncredited id: globalThis.Array.indexOf 1 e.g. lib/binaries/CLI.js:211
pm2 uncredited id: globalThis.NodeJS.WriteStream.bufferSize 1 e.g. lib/API.js:289 (other id: net.Socket.bufferSize)
pm2 uncredited id: globalThis.NodeJS.WriteStream.write 1 e.g. lib/API.js:294 (other id: net.Socket.write)
pm2 uncredited id: globalThis.String.charCodeAt 1 e.g. lib/Utility.js:153
pm2 uncredited id: globalThis.String.indexOf 1 e.g. lib/Utility.js:227
pm2 uncredited id: http.IncomingHttpHeaders.authorization 1 e.g. lib/API/Serve.js:230 (other id: globalThis.String.indexOf,http.IncomingMessage.headers)
verdaccio inputs: overlay sha256 dccc3ea83de41e14404aac38adaec6c988e3512757e428336059b98c95b1c027, oracle TSV sha256 d9db30e5361f814f1fe6904997d3edb67176996c48eeb68169ad98bf6952e051 (the overlay header's), round 2 oracle sha256 ee09c587a95b6a01e33ae962c2f2c8e52a6158f88ffecdd07037a31c7fbe9948, round 2 sites sha256 d70c73dcbf13edba55d6cfda0e24a8ea808949420127ca3239330ff2df4cc8d3
verdaccio deciding sites: 2157
verdaccio added sites: 30
verdaccio added-site ids outside the surface: 0
verdaccio overlay rules: 13436
verdaccio overlay scan: 1080 results, out-of-scope 0, built-in ids 0, kept 1080, 23.3 s
verdaccio deciding: 2157 sites, 1305 admitted by the map alone (round 2's status), 1887 with the overlay
verdaccio deciding sites admitted only by the overlay: 582
verdaccio projected: deciding ceiling with overlay 87.48%, overlay precision 97.22%, uncredited no site 23 other id 7
verdaccio uncredited detail: credited 1050/1080; no site 23 (of which a surplus on a line whose own-id sites are taken: 23); other id 7
verdaccio projected round 3 scan s: 73.1 of SCAN_SECONDS 1800
verdaccio uncredited id: globalThis.Array.includes 4 e.g. packages/plugins/auth-memory/src/Memory.ts:95; packages/plugins/auth-memory/src/Memory.ts:108; packages/plugins/auth-memory/src/Memory.ts:123
verdaccio uncredited id: globalThis.RegExp.$_ 4 e.g. packages/admin-cli/src/commands/storage/doctor-checks.ts:26 (other id: globalThis.RegExp.test); packages/middleware/src/middlewares/match.ts:10 (other id: globalThis.RegExp.exec); packages/plugins/memory/src/local-memory.ts:97 (other id: globalThis.Array.filter,globalThis.RegExp.test)
verdaccio uncredited id: globalThis.String.toUpperCase 4 e.g. packages/auth/src/auth.ts:647; packages/auth/src/auth.ts:723; packages/auth/src/utils.ts:38
verdaccio uncredited id: globalThis.Array.length 3 e.g. packages/admin-cli/src/commands/storage/doctor.ts:139; packages/admin-cli/src/commands/storage/view.ts:150; packages/admin-cli/src/commands/storage/view.ts:150
verdaccio uncredited id: url.URL.host 2 e.g. packages/store/src/lib/storage-utils.ts:593; packages/store/src/storage.ts:2100
verdaccio uncredited id: globalThis.Buffer.length 1 e.g. packages/auth/src/tfa-store.ts:107
verdaccio uncredited id: globalThis.Error.message 1 e.g. packages/api/src/user.ts:166
verdaccio uncredited id: globalThis.Map.size 1 e.g. packages/plugins/package-filter/src/config/parser.ts:56
verdaccio uncredited id: globalThis.String.length 1 e.g. packages/plugins/htpasswd/src/utils.ts:138
verdaccio uncredited id: globalThis.String.slice 1 e.g. packages/core/core/src/crypto-utils.ts:33
verdaccio uncredited id: globalThis.String.startsWith 1 e.g. packages/middleware/src/middlewares/log.ts:11
verdaccio uncredited id: globalThis.String.toLowerCase 1 e.g. packages/proxy/src/proxy.ts:269
verdaccio uncredited id: http.IncomingMessage.statusCode 1 e.g. packages/plugins/audit/src/audit.ts:81
verdaccio uncredited id: http.ServerResponse.statusCode 1 e.g. packages/middleware/src/middlewares/final.ts:44
verdaccio uncredited id: readline.Interface.close 1 e.g. packages/admin-cli/src/commands/storage/base.ts:57 (other id: readline/promises.Interface.close)
diagnostic: no bar (C128 (4))
```

Summed over the rows:
- pm2: 96 built-in ids, 1,202 sites; map 553 (46.01%), with the overlay 816 (67.89%);
- verdaccio: 120 ids, 1,357 sites; map 653 (48.12%), with the overlay 1,116 (82.24%).

The map shares equal red-team-7's built-in map-alone ceilings (46.01%, 48.12%). With built-ins in the deciding set, the ceiling with the overlay is 87.99% (pm2) and 87.48% (verdaccio). Both are under 90.0%, which is no bar here: slice 21's C126 (3) watch decides.

The largest unreached ids:
- pm2 `globalThis.Function.prototype`: 52 sites, 0 reached;
- `Promise.then` and `Promise.catch` on both corpora: 21 and 14 sites on pm2, 0 reached; 23 and 22 on verdaccio, 2 reached with the overlay;
- `Array.length`: 25 of pm2's 64 sites unreached, and 24 of verdaccio's 153.


- built-in reach: pm2 built-in globalThis.Array sites 4 map 3 overlay 3
- built-in reach: pm2 built-in globalThis.Array.concat sites 19 map 0 overlay 10
- built-in reach: pm2 built-in globalThis.Array.filter sites 10 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Array.forEach sites 45 map 0 overlay 20
- built-in reach: pm2 built-in globalThis.Array.indexOf sites 34 map 0 overlay 17
- built-in reach: pm2 built-in globalThis.Array.isArray sites 15 map 15 overlay 15
- built-in reach: pm2 built-in globalThis.Array.join sites 13 map 0 overlay 7
- built-in reach: pm2 built-in globalThis.Array.length sites 64 map 0 overlay 39
- built-in reach: pm2 built-in globalThis.Array.map sites 14 map 0 overlay 2
- built-in reach: pm2 built-in globalThis.Array.pop sites 5 map 0 overlay 2
- built-in reach: pm2 built-in globalThis.Array.prototype sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Array.push sites 66 map 1 overlay 63
- built-in reach: pm2 built-in globalThis.Array.reduce sites 5 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.Array.shift sites 5 map 0 overlay 5
- built-in reach: pm2 built-in globalThis.Array.slice sites 8 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Array.some sites 6 map 0 overlay 4
- built-in reach: pm2 built-in globalThis.Array.sort sites 3 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Array.splice sites 7 map 0 overlay 5
- built-in reach: pm2 built-in globalThis.Array.toString sites 1 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Buffer.length sites 1 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Date sites 23 map 22 overlay 22
- built-in reach: pm2 built-in globalThis.Date.now sites 15 map 15 overlay 15
- built-in reach: pm2 built-in globalThis.Date.toISOString sites 11 map 11 overlay 11
- built-in reach: pm2 built-in globalThis.Date.valueOf sites 2 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Error sites 116 map 103 overlay 103
- built-in reach: pm2 built-in globalThis.Error.message sites 8 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Error.stack sites 5 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.Function.apply sites 9 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Function.bind sites 11 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Function.call sites 7 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Function.prototype sites 52 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.IArguments.length sites 3 map 0 overlay 3
- built-in reach: pm2 built-in globalThis.Infinity sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.JSON.parse sites 25 map 25 overlay 25
- built-in reach: pm2 built-in globalThis.JSON.stringify sites 29 map 29 overlay 29
- built-in reach: pm2 built-in globalThis.Map sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Math.floor sites 31 map 31 overlay 31
- built-in reach: pm2 built-in globalThis.Math.max sites 12 map 12 overlay 12
- built-in reach: pm2 built-in globalThis.Math.min sites 9 map 9 overlay 9
- built-in reach: pm2 built-in globalThis.Math.random sites 2 map 2 overlay 2
- built-in reach: pm2 built-in globalThis.Math.round sites 6 map 6 overlay 6
- built-in reach: pm2 built-in globalThis.NaN sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.NodeJS.ErrnoException.message sites 2 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.Number sites 9 map 8 overlay 8
- built-in reach: pm2 built-in globalThis.Number.isInteger sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Number.parseInt sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Number.toFixed sites 15 map 0 overlay 4
- built-in reach: pm2 built-in globalThis.Number.toString sites 11 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.Object sites 2 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Object.assign sites 24 map 24 overlay 24
- built-in reach: pm2 built-in globalThis.Object.defineProperty sites 2 map 2 overlay 2
- built-in reach: pm2 built-in globalThis.Object.fromEntries sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Object.getOwnPropertyNames sites 2 map 2 overlay 2
- built-in reach: pm2 built-in globalThis.Object.hasOwnProperty sites 1 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Object.keys sites 61 map 61 overlay 61
- built-in reach: pm2 built-in globalThis.Object.prototype sites 4 map 4 overlay 4
- built-in reach: pm2 built-in globalThis.Object.toString sites 1 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Promise sites 10 map 10 overlay 10
- built-in reach: pm2 built-in globalThis.Promise.all sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.Promise.catch sites 14 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.Promise.resolve sites 5 map 5 overlay 5
- built-in reach: pm2 built-in globalThis.Promise.then sites 21 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.RegExp sites 12 map 12 overlay 12
- built-in reach: pm2 built-in globalThis.RegExp.exec sites 1 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.RegExp.lastIndex sites 1 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.RegExp.test sites 22 map 6 overlay 9
- built-in reach: pm2 built-in globalThis.String sites 5 map 5 overlay 5
- built-in reach: pm2 built-in globalThis.String.charAt sites 1 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.String.charCodeAt sites 3 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.String.endsWith sites 2 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.String.fromCharCode sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.String.includes sites 6 map 0 overlay 5
- built-in reach: pm2 built-in globalThis.String.indexOf sites 15 map 0 overlay 12
- built-in reach: pm2 built-in globalThis.String.lastIndexOf sites 2 map 0 overlay 2
- built-in reach: pm2 built-in globalThis.String.length sites 17 map 2 overlay 11
- built-in reach: pm2 built-in globalThis.String.match sites 9 map 0 overlay 7
- built-in reach: pm2 built-in globalThis.String.padStart sites 1 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.String.repeat sites 6 map 6 overlay 6
- built-in reach: pm2 built-in globalThis.String.replace sites 24 map 0 overlay 10
- built-in reach: pm2 built-in globalThis.String.slice sites 7 map 1 overlay 2
- built-in reach: pm2 built-in globalThis.String.split sites 26 map 1 overlay 13
- built-in reach: pm2 built-in globalThis.String.startsWith sites 1 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.String.substr sites 10 map 5 overlay 10
- built-in reach: pm2 built-in globalThis.String.substring sites 1 map 0 overlay 0
- built-in reach: pm2 built-in globalThis.String.toString sites 19 map 0 overlay 3
- built-in reach: pm2 built-in globalThis.String.toUpperCase sites 4 map 1 overlay 3
- built-in reach: pm2 built-in globalThis.String.trim sites 9 map 1 overlay 3
- built-in reach: pm2 built-in globalThis.String.trimEnd sites 1 map 0 overlay 1
- built-in reach: pm2 built-in globalThis.SyntaxError sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.TypeError sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.decodeURIComponent sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.encodeURIComponent sites 1 map 1 overlay 1
- built-in reach: pm2 built-in globalThis.isFinite sites 3 map 3 overlay 3
- built-in reach: pm2 built-in globalThis.isNaN sites 28 map 28 overlay 28
- built-in reach: pm2 built-in globalThis.parseFloat sites 11 map 11 overlay 11
- built-in reach: pm2 built-in globalThis.parseInt sites 57 map 57 overlay 57
- built-in reach: verdaccio built-in globalThis.Array.concat sites 3 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Array.filter sites 33 map 0 overlay 20
- built-in reach: verdaccio built-in globalThis.Array.find sites 6 map 4 overlay 6
- built-in reach: verdaccio built-in globalThis.Array.findIndex sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.Array.forEach sites 22 map 0 overlay 15
- built-in reach: verdaccio built-in globalThis.Array.from sites 5 map 5 overlay 5
- built-in reach: verdaccio built-in globalThis.Array.includes sites 28 map 0 overlay 23
- built-in reach: verdaccio built-in globalThis.Array.indexOf sites 3 map 0 overlay 3
- built-in reach: verdaccio built-in globalThis.Array.isArray sites 28 map 28 overlay 28
- built-in reach: verdaccio built-in globalThis.Array.join sites 35 map 2 overlay 22
- built-in reach: verdaccio built-in globalThis.Array.length sites 153 map 0 overlay 129
- built-in reach: verdaccio built-in globalThis.Array.map sites 40 map 2 overlay 26
- built-in reach: verdaccio built-in globalThis.Array.pop sites 2 map 0 overlay 1
- built-in reach: verdaccio built-in globalThis.Array.push sites 93 map 2 overlay 89
- built-in reach: verdaccio built-in globalThis.Array.reduce sites 10 map 1 overlay 8
- built-in reach: verdaccio built-in globalThis.Array.shift sites 8 map 8 overlay 8
- built-in reach: verdaccio built-in globalThis.Array.slice sites 15 map 0 overlay 13
- built-in reach: verdaccio built-in globalThis.Array.some sites 7 map 0 overlay 5
- built-in reach: verdaccio built-in globalThis.Array.sort sites 6 map 0 overlay 2
- built-in reach: verdaccio built-in globalThis.Array.splice sites 2 map 1 overlay 2
- built-in reach: verdaccio built-in globalThis.Boolean sites 6 map 5 overlay 5
- built-in reach: verdaccio built-in globalThis.Buffer.length sites 4 map 4 overlay 4
- built-in reach: verdaccio built-in globalThis.Date sites 33 map 33 overlay 33
- built-in reach: verdaccio built-in globalThis.Date.getTime sites 8 map 7 overlay 8
- built-in reach: verdaccio built-in globalThis.Date.now sites 16 map 16 overlay 16
- built-in reach: verdaccio built-in globalThis.Date.toISOString sites 19 map 15 overlay 19
- built-in reach: verdaccio built-in globalThis.Date.toJSON sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Error sites 60 map 59 overlay 59
- built-in reach: verdaccio built-in globalThis.Error.message sites 6 map 0 overlay 3
- built-in reach: verdaccio built-in globalThis.Error.stack sites 2 map 0 overlay 2
- built-in reach: verdaccio built-in globalThis.Function.apply sites 2 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.Function.bind sites 5 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.Function.call sites 10 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Infinity sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.IteratorObject.next sites 1 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.IteratorReturnResult.value sites 1 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.JSON.parse sites 14 map 14 overlay 14
- built-in reach: verdaccio built-in globalThis.JSON.stringify sites 18 map 18 overlay 18
- built-in reach: verdaccio built-in globalThis.Map sites 11 map 10 overlay 10
- built-in reach: verdaccio built-in globalThis.Map.delete sites 5 map 5 overlay 5
- built-in reach: verdaccio built-in globalThis.Map.get sites 14 map 14 overlay 14
- built-in reach: verdaccio built-in globalThis.Map.has sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Map.keys sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.Map.set sites 13 map 13 overlay 13
- built-in reach: verdaccio built-in globalThis.Map.size sites 8 map 1 overlay 8
- built-in reach: verdaccio built-in globalThis.Map.values sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Math.abs sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Math.ceil sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Math.floor sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Math.max sites 6 map 6 overlay 6
- built-in reach: verdaccio built-in globalThis.Math.min sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Math.random sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Number sites 10 map 9 overlay 9
- built-in reach: verdaccio built-in globalThis.Number.isFinite sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.Number.isInteger sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Number.isNaN sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Number.isSafeInteger sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Number.parseInt sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Number.toFixed sites 1 map 0 overlay 1
- built-in reach: verdaccio built-in globalThis.Object.assign sites 12 map 12 overlay 12
- built-in reach: verdaccio built-in globalThis.Object.create sites 5 map 5 overlay 5
- built-in reach: verdaccio built-in globalThis.Object.entries sites 8 map 8 overlay 8
- built-in reach: verdaccio built-in globalThis.Object.fromEntries sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Object.getOwnPropertyNames sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.Object.getPrototypeOf sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Object.hasOwn sites 8 map 8 overlay 8
- built-in reach: verdaccio built-in globalThis.Object.is sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.Object.keys sites 56 map 56 overlay 56
- built-in reach: verdaccio built-in globalThis.Object.prototype sites 10 map 10 overlay 10
- built-in reach: verdaccio built-in globalThis.Object.values sites 8 map 8 overlay 8
- built-in reach: verdaccio built-in globalThis.Promise sites 40 map 40 overlay 40
- built-in reach: verdaccio built-in globalThis.Promise.all sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Promise.allSettled sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.Promise.catch sites 22 map 0 overlay 2
- built-in reach: verdaccio built-in globalThis.Promise.finally sites 1 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.Promise.race sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.Promise.reject sites 3 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.Promise.resolve sites 14 map 14 overlay 14
- built-in reach: verdaccio built-in globalThis.Promise.then sites 23 map 1 overlay 2
- built-in reach: verdaccio built-in globalThis.PromiseFulfilledResult.value sites 1 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.PromiseRejectedResult.status sites 1 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.ReadonlyArray.map sites 1 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.RegExp sites 4 map 3 overlay 3
- built-in reach: verdaccio built-in globalThis.RegExp.exec sites 4 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.RegExp.test sites 10 map 1 overlay 3
- built-in reach: verdaccio built-in globalThis.Set sites 15 map 15 overlay 15
- built-in reach: verdaccio built-in globalThis.Set.add sites 4 map 3 overlay 4
- built-in reach: verdaccio built-in globalThis.Set.has sites 10 map 9 overlay 10
- built-in reach: verdaccio built-in globalThis.String sites 25 map 23 overlay 23
- built-in reach: verdaccio built-in globalThis.String.charAt sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.String.endsWith sites 8 map 2 overlay 4
- built-in reach: verdaccio built-in globalThis.String.includes sites 9 map 4 overlay 7
- built-in reach: verdaccio built-in globalThis.String.indexOf sites 8 map 3 overlay 8
- built-in reach: verdaccio built-in globalThis.String.lastIndexOf sites 1 map 0 overlay 1
- built-in reach: verdaccio built-in globalThis.String.length sites 35 map 10 overlay 24
- built-in reach: verdaccio built-in globalThis.String.match sites 14 map 6 overlay 9
- built-in reach: verdaccio built-in globalThis.String.padEnd sites 7 map 3 overlay 7
- built-in reach: verdaccio built-in globalThis.String.padStart sites 2 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.String.repeat sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.String.replace sites 19 map 8 overlay 14
- built-in reach: verdaccio built-in globalThis.String.slice sites 17 map 8 overlay 15
- built-in reach: verdaccio built-in globalThis.String.split sites 36 map 15 overlay 24
- built-in reach: verdaccio built-in globalThis.String.startsWith sites 25 map 8 overlay 21
- built-in reach: verdaccio built-in globalThis.String.substring sites 2 map 0 overlay 1
- built-in reach: verdaccio built-in globalThis.String.toLocaleLowerCase sites 2 map 0 overlay 0
- built-in reach: verdaccio built-in globalThis.String.toLowerCase sites 11 map 3 overlay 9
- built-in reach: verdaccio built-in globalThis.String.toString sites 4 map 0 overlay 3
- built-in reach: verdaccio built-in globalThis.String.toUpperCase sites 7 map 0 overlay 5
- built-in reach: verdaccio built-in globalThis.String.trim sites 20 map 5 overlay 9
- built-in reach: verdaccio built-in globalThis.Symbol.for sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.TypeError sites 10 map 10 overlay 10
- built-in reach: verdaccio built-in globalThis.WeakMap sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.WeakMap.get sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.WeakMap.set sites 2 map 2 overlay 2
- built-in reach: verdaccio built-in globalThis.WeakSet sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.WeakSet.add sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.WeakSet.has sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.decodeURIComponent sites 1 map 1 overlay 1
- built-in reach: verdaccio built-in globalThis.encodeURIComponent sites 5 map 5 overlay 5
- built-in reach: verdaccio built-in globalThis.isNaN sites 2 map 2 overlay 2

## Invariant dispositions (C86)

Slice 14 closes no 03 invariant (C86 lists none for it).


## Rework 1 (code review FIX FIRST, security CLEAR; C129)

Each item was red first; its tdd lines are in tdd-slice-14.md under "Rework 1".
1. **C129:** the T50_LINES shape line was replaced as described in Deviation 2.
2. **The hand fixtures' reds, by mutation.** The generator was patched in-process and generated into `scan-results/`, so no source changed and there is nothing to revert:
   - poi-sink.ts: `_bound` without its `pattern-not-inside` fails line 23, the cast reassigned to `Out`;
   - poi-sink.js: with the import form back, lines 16, 18 and 20 fail;
   - poi-source.ts: with no callback form, lines 16, 20 and 24 fail (the arrow, the `async function` handler and the `https.get` callback), on both labels;
   - poi-source.js: with no callback form, line 9 fails.

   Unmutated, all four pass.
3. **recall: a point on a skipped literal site is an over-match.** `gwant` leaves out the entry's own skipped literal sites (T98b).
4. **Constant specifiers:** probed, and recorded as a limit (Judgement call 8). jsmap.js did not change, so block (3) was not rerun.
5. **`satisfies`:** probed. `$CE as T` matches `satisfies`, and a `satisfies` `pattern-not-inside` also removes the `as` cast. So it is recorded as a limit, not a guard (Judgement call 5, the `cast_receivers` docstring).
6. **recall refuses a duplicate `#literal` key and a `#literal` id outside the surface** (exit 2, T98b).
7. **`Index.bind_entries` refuses a `NO_IMPORT_FORM` id missing from the surface** (ValueError, so generation fails; T99).

Witness rerun:
- `make generate` moved no rule or fixture; the docstring and the check change no output.
- `make regress-javascript`: exit 0, and every `TOTAL`, `framework` and `source-sink` line is byte-identical to block (4) above. So the `- total:` and `- lost:` lines stand, and the remaining extras are still 0.
- `scan s:` is now 2.4 (pm2) and 2.2 (verdaccio).
- The projection was not rerun: its inputs (the oracle TSV, the generator's overlay forms, round 2's status) did not change.

Touched test files after rework 1: `test_lang_javascript` 36 OK, `test_feasibility_javascript` 20 OK (T50 and T92 included), `test_recall` 39 OK.

## Rework 2 (coordinator witness at 424bb68: `make js-test` and `make check` failed on T95d)

Rework 1's item 7 check sat in `Index.bind_entries`, which every surface passes through, the overlay builder's fixture surfaces included. T95d's surface lacks both ids, so the builder raised.
- The check now lives in T99 (`test_JS_T99_every_no_import_form_id_is_a_committed_surface_id`), which compares `NO_IMPORT_FORM` with `coverage/javascript-api-surface.txt`. It is red on a typo row, by mutation.
- This is the smallest correct change. A row missing from a fixture surface is harmless there, because it narrows nothing. A missing row only matters for the committed surface, which is the one `make generate` builds and the one T99 checks.
- No generated output changes: the removed lines only raised.
- `test_overlay_javascript` 15 OK, `test_generate_javascript` 5 OK, `test_lang_javascript` 36 OK.

## Witness (1), (2) and (6), run by the main agent after code review

- First run, at 424bb68 (Rework 1):
  - `make js-test` exit=2: T95d failed with Rework 1's `NO_IMPORT_FORM` surface check raising on the builder's fixture surface.
  - `make check` exit=2, on the same test.
  - The regress diff: `regress-snapshot.sh` exit=0, 3 `exit=0` lines, 18 `sha256` lines, and the diff against regress-before.txt printed nothing.
  - Fixed in e0b8b1f (Rework 2).
- Rerun at e0b8b1f:
  - `make js-test` exit=0 (real 1,441.87 s): `Ran 181 tests` OK and `Ran 131 tests` OK (skipped=1). The skipped/FAIL/ERROR grep prints 0, and T98, T98b, T99, T100, T95d, T50 and T92 are ok.
  - `make generate && make check` exit=0 (real 4,761.15 s): `Ran 557 tests` OK (skipped=113), rule tests `passed=102 failed=0 no-fixture=0`, no `timed out`, and no generated file moved.
  - The regress diff was not rerun: Rework 2 changes no generated or measured output, only where a check runs.

## Reviews

- code-review round 1 (fc8e03e): FIX FIRST. Two MAJOR findings: the hand fixtures had no red lines, and T50/T92 were red (C129). Three MINORs: points on skipped sites were invisible, constant-propagated specifiers, and the `satisfies` wording. Plus one omitted item: `NO_IMPORT_FORM` was not checked against the surface.
- security (fc8e03e): CLEAR, with two hardening notes (duplicate and non-surface `#literal` refusals), both applied in Rework 1.
- code-review round 2 (b36c9d8): SHIP.
- Rework 2 (e0b8b1f) moves Rework 1's surface check into T99; it was found by the witness run.
- qa (sf-verification, HEAD c59f770): VERIFIED. Blocks (1)–(6) hold; blocks (3)–(5) were rerun (regress-javascript at HEAD, and the overlays and projection rebuilt in the scratchpad with matching hashes and the same 216 reach lines). The skipped-literal counts equal the `#literal … 0` lines (pm2 482, verdaccio 4). Every row has an observed red. Judgement calls 1–8 match the code and the engine probes. The diff stays inside row 14 as widened by C129.

## User confirmation

- 2026-10-15: the user answered the slice 14 presentation with "continue", confirming judgement calls 1–8 as recorded, with no correction (04-slices.md C130, per C124).
