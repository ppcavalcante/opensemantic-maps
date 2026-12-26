# Slice 13: `make regress-javascript`, recall two ways (C111 (5), (7)(b), (7)(c), (7)(e), (7)(f); D21, C114)

## Engineering

### What was built

- **`tools/recall.py`**, the `javascript` branch:
  - `forms_for` reads a JS kind first (C68, C79): function and method give `call`; class gives `new`; variable and property give `read` and `write`; event gives `event`; interface gives nothing. On every kind, `callable` adds `call` and `constructible` adds `new`.
  - `closed` includes `javascript`. A site line whose id is not in the surface is counted and exits 3 (T43).
  - `COUNTED_JS` holds the oracle's categories in TOTAL suffix order: `not-in-surface refused-path refused-read error-file semantic-file event-generic unicode-escape declare-module declare-global no-default-lib lib-reference qualifier-read fact-name-skipped`. None is a site (T82, T82b). `#fact` lines were already skipped.
  - JS tags: `#node` and `#typings` must equal the surface's `# node-runtime:` and `# typings:` headers byte for byte, in that order and once each, else exit 4 (C54, T58). recall runs no process. `#framework` sites are counted, and `framework <missed>/<total> (<share>)` is printed on the line after TOTAL (C42, T41). `#unresolved` lines are printed beside TOTAL as `; unresolved N`, before the `; counted …` suffix (C93, T73b). Each of the four tags exits 2 in a Python or Java TSV.
  - Hierarchy groups (C34 (1)) reuse Java's role-and-facet alias code. The members come from `js_hierarchy`, built on `lang.javascript.Index.ancestors`/`subtypes`; an event id splits at `.event:` (T42).
  - `--overlay FILE`: the overlay's `# tsv-sha256:` must equal the oracle TSV's sha256, else exit 2 (TJS29, T95c). For `javascript`, a records file that holds an `origin: overlay` record without `--overlay` exits 2, with or without `--map-only` (T95e). `--map-only` already dropped overlay points (T97).
  - Miss and over-match listings escape JS paths (C56): every Cc, Cf, Cs, Zl and Zp character is written as `\uXXXX` in UTF-16 units.
- **`tools/feed.py`**, only the drop (C111 (7)(c)): a record whose rule carries `overlay_file` and whose path differs is dropped and counted as `overlay_out_of_scope` in feed's stats (T97b). A map rule is never dropped.
- **`tools/compose.py`**:
  - `by_function` keys on `(file, function, function_line, function_column)`, with the column `None` on Go, Python and Java records (C44). Two arrows on one JS line are two functions. `source-sink-calls` builds its position index from the 4-tuple.
  - Text output prints `:col` only when the column is not `None`; JSON output adds `function_column` only then (T44).
  - On a JS/TS file, chosen by extension, the name goes through `feed.js_name` (escaped, cut at 200 with the marker) and the path through `js_path` (escaped, never cut) (C56, T61b). Go, Python and Java bytes are unchanged.
  - New `--map-only` drops `labels.origin: overlay` records before `by_function`. `--json` points carry `origin`, defaulting to `map` on records written before feed had the key (T97c).
- **`tools/floor.py`**: `--ext` is `action="append"` with `default=None`. It stays `None` for the `--spans` guard and becomes `[".go"]` in grep mode only (C46, C69). Several `--ext` values are searched together in both grep and `--files` modes (T46).
- **`Makefile`**:
  - `JS_MAPS` (`grep -l '^lang: javascript$$'`), `JS_CORPORA := pm2 verdaccio`, `JS_RULES`, `JS_PATHS`, `JS_SCRATCH := scan-results/js-map/regress`, `JS_FLOOR_EXT`, `JS_FLOOR_MARKER`. `regress` now ends with `regress-javascript`.
  - `regress-javascript` runs as one bash command under `set -euo pipefail`. Per corpus, in a directory `JS_SCRATCH/<c>/` that is removed and recreated first (TJS29), it runs these steps:
    - `corpus.py verify` and `files`;
    - `jsdeps.py verify` of the corpus's lock and tree;
    - `jsmap.js oracle`, with `--paths` when `tools/oracle/javascript/paths/<c>.json` exists (verdaccio). The corpus's refused-path list is appended, as in regress-java, and the temp file is renamed only on exit 0;
    - `jsmap.js anchors`, temp file renamed on exit 0;
    - `build/overlay_javascript.py --entries <map>` over that oracle TSV, one overlay per JS map, temp file renamed on exit 0;
    - `scan.sh` with `SCAN_FILES` over `rules/javascript` and the overlays;
    - `feed.py --anchors`, printing `overlay out-of-scope: N` and `anchor failures: N` from the last line of its stats;
    - per map, `recall.py --scan --overlay <its overlay> --map-only`, then without `--map-only`. A non-zero `error-file` or `refused-read` in the map TOTAL fails the run before any TOTAL is printed. Then `map TOTAL`, `framework` and `+overlay TOTAL` are printed;
    - `floor.py` twice, `--same-line` and `--next-line`, with the C9 marker, every JS extension, `--files` and `--allow-empty`;
    - `compose.py source-sink --map-only`, whose list is printed with `source-sink map N`, and `compose.py source-sink --json`, written to `source-sink-overlay.jsonl` with `source-sink +overlay N` printed. JSON keeps each point's `origin`, so the `+overlay` list tells overlay points from map points (rework 1, security review MINOR).

    node runs by absolute path under `env -i` with PATH, a scratch HOME and LANG only (C55). Every step runs under `tools/limit.py`:
    - `FILES_SECONDS`: verify, files, deps, feed, recall, floor, compose and the digests;
    - `ORACLE_SECONDS`: oracle, anchors and overlay;
    - `SCAN_SECONDS`: the scan.

    `jsdeps.py digest $(JS_DEPS)` runs before the loop and again in the EXIT trap, and a difference fails the run (C26).
- **Tests**:
  - `tests/tools/test_recall.py` has a new class `JavaScript` with a 16-row JS surface carrying both binding headers: T40, T41 ×2, T42, T43 ×2, T58, T61b (recall), T63b, T68, T73b, T82, T82b, T95c, T95e, T97.
  - `tests/tools/test_feed.py`: T97b in `JavaScript`, and a new class `Compose` with T44, T61b (compose) and T97c.
  - `tests/tools/test_floor.py`: a new class `JavaScript` with T46.
  - `tests/tools/test_regress_javascript.py`: a new class `RegressJavaScript` with T48 ×2, T14b, T15e, T60b and T65b. Each runs `make regress-javascript` on a committed fixture corpus with a one-package lock and a verified deps tree written through `jsdeps._write_manifest`. The oracle, anchors, overlay builder, engine, feed, recall, floor and compose all run for real; each run takes about 2.5 s.

### Deviations and judgement calls

1. **The oracle's own `#count not-in-surface` is a count, not exit 3.** jsmap.js prints it for a pinned declaration its id rule cannot name, which is no site: 37 on pm2 and 80 on verdaccio, where feasibility-3.md has `outside-surface ids: 0`. recall's existing code folded it into the exit-3 counter, so both corpora would have exited 3. For `javascript`, exit 3 now comes only from a site line whose id is outside the surface (T43, both tests). The oracle's count is printed in the suffix. Python and Java are unchanged.
2. **Hierarchy groups are computed in recall.py** (`js_hierarchy`). 03 names `lang.javascript.Index.hierarchy`, which does not exist, and `build/lang/javascript.py` is not in row 13's files. The function reuses `Index.ancestors` and `Index.subtypes`, with the same member rule as Java's `Index.hierarchy`.
3. **Recall's escaping has its own test under T61b** (`test_JS_T61b_recall_miss_listings_escape_javascript_paths`). 03 lists "miss listings escape JS paths (C56)" under recall's changes but gives it no row. T61 is the escaping-by-extension row.
4. **Path escaping is written twice**: recall's `shown` and compose's `js_path` apply one rule. compose imports `js_name` and `JS_EXT` from feed.py, which it does not change. recall loads no tools module.
5. **The recipe appends corpus.py's refused list to the oracle TSV**, as regress-java does, so a refused path reaches recall's `refused-path=` (0 on both corpora). 03's recipe text does not mention it.
6. **`framework 0/0` prints `(0.0%)`** (pm2): the share of 0/0 is undefined, but the witness regex needs a number.
7. **The floor's next-line mode** treats only a `//` directive line as a directive on its own line. A `/* eslint-disable-next-line … */` line is searched on its own line instead. Neither corpus has any C9 marker (`probe-2.md` §4; `0/0` here).
8. `--overlay` is read from argv like `--scan`, not through argparse, so the existing Go, Python and Java invocations parse as before.
9. **compose's `--json` output gains `origin` for every language** (T97c, 03 and row 13). That changes the JSON bytes for Go, Python and Java too, which C44's "output bytes unchanged" does not cover. Text output is byte-identical (T44 pins Go's). Nothing in the repository reads `--json` but the example in docs/TOOLING.md:260; the regress recipes and the C84 snapshot use the text output (rework 1, code review MINOR).
10. **The `+overlay` list is written with `--json`, not a new text column** (rework 1, security review MINOR). Of the two options offered, this is the smaller change: one recipe flag, and compose's text output does not change at all.

### Limits

- The invariant lines below rest on fixture tests, not on every code path (C86).
- docs/TOOLING.md does not yet describe `recall.py --overlay`, `compose.py --map-only` or `floor.py`'s repeatable `--ext`. It is outside row 13's files.
- The regress diff (block (3)) and `make js-test` (block (2)) were not run here, by instruction. They are the dispatcher's, after code review.

### Checks run

- Each touched test file alone: `.venv/bin/python -m unittest tests.tools.test_recall` (OK); `tests.tools.test_floor` (OK); `tests.tools.test_feed` (30 tests, OK, 353.9 s); `JS_REQUIRED=1 … tests.tools.test_regress_javascript` (9 tests, OK). Every slice 13 row is `ok` in its file.
- `py_compile` of the four tools. The repository has no type checker.
- Block (1), below.

## T48's derivation (rework 1)

The first T48 counted lines only (code review MAJOR). Its fixture, `SERVER_JS`, does not make the two ways differ. The map reaches `req.headers` in the `createServer` callback of a file that imports `http`, so the measured run gives map 3/5 = +overlay 3/5 and `source-sink map 1`. The reviewer's hand derivation (map 1/5, +overlay 3/5, `source-sink map 0`, `+overlay 1`) does not hold for it. `SERVER_JS` stays for T14b, T15e, T60b and T65b.

T48 now uses two files, `TYPES_TS` and `HANDLER_TS` in tests/tools/test_regress_javascript.py. Worked from the text:

- `lib/types.ts`: `import * as http from 'http'; export type Req = http.IncomingMessage;`. Both uses are type positions or a namespace import, so there is no site.
- `lib/handler.ts`: `import type { Req } from './types'; import { exec } from 'child_process';`, then `handle(req: Req)` (line 3) holding `exec(String(req.headers['x-cmd']))` on line 4.
  - **`exec(…)`**: `child_process.exec call`, 1 wanted site. The map reaches it through the named import.
  - **`req.headers`**: `http.IncomingMessage.headers read`. The seed entry has two labels, so there are 2 wanted sites.
    - The map's rule for it needs the file to import `http` or to make the receiver. handler.ts does neither, so the map gives no point.
    - The oracle types `req` through `Req`, and prints a receiver fact for `req`. The overlay rule fires once per label: 2 points.
  - `String` and `import type` are not in the seed.
- **Recall.** The map alone finds 1 of 3 sites, 33.3%, with 1 point. With the overlay it finds 3 of 3, 100.0%. Its point count is 5: the exec point, plus the two headers records counted under both label rows, since points are keyed by (api, role).
- **`source-sink`.** The map alone has no source in `handle`, so 0. With the overlay, the `headers` point with facet http-request is an external source and `exec` is a sink on the same line with another api, so 1 (`lib/handler.ts:3:1 handle`).
- **Framework** is `0/0`: no `#framework` site.

T48 asserts these values literally. It also asserts that the `+overlay` JSON list holds `handle` with points `(child_process.exec, map)` and `(http.IncomingMessage.headers, overlay)`. A measured run printed exactly these values before the assertions were written.

Two mutations were each run red and then reverted; the lines are in tdd-slice-13.md:

- `--map-only` added to the second recall: `+overlay TOTAL … found 1`.
- `--map-only` dropped from the first compose: `source-sink map 1` and the function listed.

## Witness (1): `make regress-javascript`

Rerun for rework 1 at base `a3d0418`, with the rework's changes uncommitted in the tree, on 2026-10-14. Every TOTAL, framework and source-sink line equals the first run's, at `6c1e298` with the slice uncommitted, by `diff`. The first run took 25 s; that `uptime` read load averages 12.51 7.62 5.70. Engine `<home>/Projects/opengrep/bin/opengrep`, sha256 `ae7b1020506f264c9f1eb31d1bc07bc843df1596028a9ffac2197676190101a3`.

**Wall time of the recipe: 17 s** (rework 1 run). That is `date +%s` before and after `make regress-javascript`, both corpora, on a shared machine (`uptime` after: load averages 3.69 4.01 4.74).

```text
$ unset NODE_OPTIONS; set -o pipefail
$ make regress-javascript 2>&1 | tee /tmp/js-regress.txt; echo "exit=$?"
limit: --mem-mb is not enforced on macOS
== pm2
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
    190 findings, 0 errors
  overlay out-of-scope: 0
  anchor failures: 0
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
  javascript
    map      TOTAL oracle sites 617, found 135 -> recall 21.9%; points 202, over-match 58 -> precision 71.3%; function values (invisible to patterns) 0; unresolved 1; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
    framework 0/0 (0.0%)
    +overlay TOTAL oracle sites 617, found 135 -> recall 21.9%; points 202, over-match 58 -> precision 71.3%; function values (invisible to patterns) 0; unresolved 1; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
limit: --mem-mb is not enforced on macOS
security-directive same-line lines covered: 0/0 (no markers in scope)
limit: --mem-mb is not enforced on macOS
security-directive next-line lines covered: 0/0 (no markers in scope)
  source-sink map 0
  source-sink +overlay 0
== verdaccio
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
    187 findings, 0 errors
  overlay out-of-scope: 0
  anchor failures: 0
limit: --mem-mb is not enforced on macOS
limit: --mem-mb is not enforced on macOS
  javascript
    map      TOTAL oracle sites 118, found 89 -> recall 75.4%; points 168, over-match 74 -> precision 56.0%; function values (invisible to patterns) 0; unresolved 3; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0
    framework 22/26 (84.6%)
    +overlay TOTAL oracle sites 118, found 113 -> recall 95.8%; points 214, over-match 74 -> precision 65.4%; function values (invisible to patterns) 0; unresolved 3; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0
limit: --mem-mb is not enforced on macOS
security-directive same-line lines covered: 0/0 (no markers in scope)
limit: --mem-mb is not enforced on macOS
security-directive next-line lines covered: 0/0 (no markers in scope)
  source-sink map 0
  source-sink +overlay 0
limit: --mem-mb is not enforced on macOS
exit=0
```

The `limit: --mem-mb is not enforced on macOS` lines are limit.py's stderr: macOS refuses RLIMIT_AS (java-map C42).

```text
$ grep -cE '^    map      TOTAL ' /tmp/js-regress.txt
2
$ grep -cE '^    \+overlay TOTAL ' /tmp/js-regress.txt
2
$ grep -cE '^    framework [0-9]+/[0-9]+ \([0-9.]+%\)$' /tmp/js-regress.txt
2
$ grep -c '0/0 (no markers in scope)' /tmp/js-regress.txt
4
$ grep -cE '^  source-sink map [0-9]+$' /tmp/js-regress.txt
2
$ grep -cE '^  source-sink \+overlay [0-9]+$' /tmp/js-regress.txt
2
```

| corpus | map TOTAL | +overlay TOTAL | framework (map, missed/total) | floor | source-sink map | source-sink +overlay |
|---|---|---|---|---|---|---|
| pm2 | 135/617, 21.9%; precision 71.3% (202 points, 58 over-match) | 135/617, 21.9%; precision 71.3% | 0/0 | 0/0 and 0/0 | 0 | 0 |
| verdaccio | 89/118, 75.4%; precision 56.0% (168 points, 74 over-match) | 113/118, 95.8%; precision 65.4% (214 points, 74 over-match) | 22/26 (84.6%) | 0/0 and 0/0 | 0 | 0 |

`overlay out-of-scope` is 0 on both corpora, and so are `anchor failures`.

The seed map has 9 entries (C88), so these numbers measure the seed, not the map's coverage. The tables behind them were read; see "Read while listing".

## Hand reading: `source-sink`

`source-sink map` is 0 on pm2 and 0 on verdaccio, so this file holds no `### source-sink:` heading (read-all needs 0). `source-sink +overlay` is 0 on both as well.

A 0 is a claim too, so it was checked against the records (`scan-results/js-map/regress/<c>/poi.jsonl`, map and overlay records together). Every function holding a source point was listed with all its points, and none holds a sink:

- pm2 has 4 such functions, each holding only `http.IncomingMessage.headers` sources (map), one of them beside a `url.URL` propagator (`CliAuth.js <anonymous>:255`; corrected by QA, first written as `path.join`):
  - `lib/API/Serve.js` `<anonymous>:228`;
  - `lib/API/pm2-plus/auth-strategies/CliAuth.js` `extractCookies`, `<anonymous>:246` and `<anonymous>:255`.
- verdaccio has 9 (corrected by QA, first written as 10), holding `headers` sources and sometimes a `path.join` or `url.URL` propagator. Each source's origin:
  - overlay: `auth.ts` `<anonymous>:510` and `<anonymous>:778`; `antiLoop.ts`, `log.ts`, `make-url-relative.ts` and `media.ts`;
  - map: `core/url` `getPublicUrl`, `request-options.ts` `getRequestOptions` and `audit.ts` `fetchAudit`.

The seed's sinks are `child_process.exec`, `globalThis.require`, `globalThis.Function`, `globalThis.JSON.parse` and `fs.WriteStream.write`. They fall in other functions.

## Read while listing (a record, not a gate)

The per-entry tables (`scan-results/js-map/regress/<c>/javascript.recall-map.txt`, `-overlay.txt`) were read, and the listed lines were opened in the corpus.

- **`globalThis.require`, pm2: 493 sites, 11 found.** Each of the 482 misses was checked against its source line: all 482 are calls with a string-literal specifier (`require('commander')`, `lib/API.js:8`). C94's `skip_literal: [0]` gives these no point by design. verdaccio has 4 such misses and one bare read (`typeof require !== 'undefined'`, `packages/core/i18n/src/loadTranslationFile.ts:17`).
  - recall.py skips an entry with `match:` because its rule matches a deliberate subset. It has no such rule for `skip_literal`, so these sites stay in the denominator.
  - **Open question for the user:** whether `skip_literal` sites belong in the C6 (2)/C114 denominator once `require` is classified. On pm2 they decide the map's TOTAL: 21.9% (135/617) with `globalThis.require`, 100.0% (124/124) without it (the other rows: `path.join` 83/83, `JSON.parse` 25/25, `child_process.exec` 8/8, `url.URL` 4/4, `headers` 2/2 per label).
- **`fs.WriteStream.write` over-matches: 46 on pm2, 62 on verdaccio, against 0 and 1 sites.** Read: `std.write('', …)` (pm2 `lib/API.js:294`), `process.stdout.write('\x1b[2J')` (`lib/API.js:607`, `608`), and `this.context.stderr.write(…)`/`this.context.stdout.write(…)` (verdaccio `packages/admin-cli/src/commands/storage/backup.ts:26`, `33`, `39`).
  - These are wrong labels: sink/file-write on a stdio stream or a project object, in files that import `fs`. Precision catches them as over-matches.
  - Next to a mapped external source, each could make a false `source ∩ sink`. The rule shape is the generator's (slices 5 and 8), not this slice's.
- **`http.IncomingMessage.headers` over-matches: 6 on each corpus.**
  - pm2 `CliAuth.js:230`, `249`, `256`: `res.headers` and `resp.headers` of a `fetch` Response, an outbound response. The oracle names that member under `globalThis`, not `http.IncomingMessage`.
  - verdaccio `packages/core/url/src/index.ts:125`, `126`, `135`: `requestOptions.headers[…]` on verdaccio's own `RequestOptions` type.
  - Both are name-only matches with a wrong id. The `http-request` label is wrong for the fetch response; `network` fits its meaning. Recall shows these only as over-matches.
- Verdaccio's map-alone misses of `headers` and `event:data` (`auth.ts:532`, `794`, `antiLoop.ts:13`, `log.ts:87`) are each reached by the overlay, as `+overlay` 12/12 and 1/1 show.

## Invariant dispositions (C86)

SMTC is unhealthy in this session, so `sf-spec-authoring` was not run; both invariants fall back to their existing checks.

- invariant: compose's key is the anchor (C86; C44, C56) — existing check: tests/tools/test_feed.py: test_JS_T44_go_and_javascript_records_compose_together, test_JS_T97c_source_sink_map_only_drops_overlay_records_first, test_JS_T61b_compose_escapes_javascript_names_and_paths_by_extension. Limit: the tests pin the behaviour on fixtures. Records join on `(file, function, function_line, function_column)`, so two arrows on one JS line are two functions, and Go output is byte-identical with or without JS records beside it. `--map-only` drops overlay records before the join, and JS names and paths are escaped by extension. The tests do not prove every code path: `source-sink-calls`, `sink-sanitizer` and `entrypoint-guard` share the key but have no JS test.
- invariant: every overlay point lies in its fact's file and name, drop half in feed (C86; C111 (7)(c), TJS26 (3)) — existing check: tests/tools/test_feed.py: test_JS_T97b_an_overlay_record_outside_its_overlay_file_is_dropped_and_counted. Limit: the test pins the drop on one fixture, an overlay rule for `a.ts` reported by the engine in `deep/a.ts`, the `paths:` suffix match of C111 (8)(d). That record is dropped and counted (`overlay_out_of_scope: 1`), while a map record in the same file is kept. It does not prove every code path. On both corpora the count was 0 (witness (1)). The rule half is slice 11's invariant, and feasibility's drop is slice 12's.

## Witness (2) and (3), run by the main agent after code review

Both were run at c8a5aa3, one after the other.
- (2) `make js-test`: exit 0 (real 1,880.07 s). `Ran 175 tests` ended `OK` and `Ran 127 tests` ended `OK (skipped=1)`. The skipped/FAIL/ERROR grep prints 0. Every Acceptance row is among the ok rows: T14b, T15e, T40–T44, T46, T48, T58, T60b, T61b, T63b, T65b, T68, T73b, T82, T82b, T95c, T95e, T97, T97b and T97c.
- (3) The regress diff: `regress-snapshot.sh` exit=0, the `exit=0` grep prints 3, and the `sha256` lines number 18, the baseline's count. `diff docs/plans/js-map/evidence/regress-before.txt /tmp/js-regress-now.txt` prints nothing, so the Go, Python and Java outputs did not move.

## Reviews

- code-review round 1 (38df42e..a3d0418): FIX FIRST. One MAJOR: T48 checked only the shape of the output. Two MINORs: T41 and T73b's Python half had no red, and Deviation 9 was unrecorded. All settled in c8a5aa3. The reviewer's own derivation for `SERVER_JS` was wrong, because the map reaches `req.headers` there; T48 moved to a two-file fixture.
- security (38df42e..a3d0418): CLEAR, with one MINOR: the `+overlay` text list had no origin. Settled in c8a5aa3, where the list is now JSON (Deviation 10).
- code-review round 2 (c8a5aa3): SHIP.
- qa (sf-verification, base 38df42e, HEAD c4e3e48): VERIFIED. Block (1) was rerun once with byte-identical output. Blocks (2)–(4) match. The 0 `source-sink` count was recounted from `poi.jsonl` (pm2 4, verdaccio 9 functions with a source, none with a sink). The measurement facts hold. Two errata were corrected above: verdaccio has 9 such functions, not 10, and pm2's propagator is `url.URL`, not `path.join`. QA also notes `js_anchor_mismatch` 43 and 75 and `overlay_duplicate` 5 (verdaccio) in `feed.json`; these are informational and not gated by row 13.

- user: slice 13 accepted on 2026-10-14 ("continue" at the slice 13 presentation, taken as its recommendation: re-steer into C83's Gate 4 update; the feature is not completed).
