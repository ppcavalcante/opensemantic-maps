# Slice 4: a second JS map runs end to end on verdaccio (the seed Express map, the overlay and recall over two maps, the C9 and claimed lines, by-origin counts)

## Engineering

### What was built

- `maps/javascript-ext-express.yaml` (new, the seed, C77): 20 entries (21 labels) and 1 exclusion on the committed Express surface, every one marked `seed, provisional (C77)`. `make generate` turned it into `rules/javascript-ext-express/poi-{config,entrypoint,sink,source}.yaml` (21 rules, every id `poi-javascript-ext-express-…`), `tests/javascript-ext-express/generated/poi-*/01.{js,ts}` and `coverage/javascript-ext-express-coverage.json` (394 symbols: mapped 20, excluded 1, unreviewed 373). The entries, by the shape that reaches them (C43):
  - inline-route, typed and chain (the Request and Response members): `express.Request.body`, `.query`, `.params` (source/http-request); the inherited rows `express.Request.headers` (source/http-request and source/network), `.url`, `.method` (source/http-request); `express.Response.send` (sink/html-render, args [0]), `.redirect` (sink/redirect, args [0, 1]), `.sendFile` (sink/file-read, args [0]); the inherited rows `express.Response.end` (sink/html-render, args [0]) and `.setHeader` (config/header, args [0, 1]).
  - maker and `.route(…)` (route and middleware registration, entrypoint/http-handler): `express.Application.get`, `.use` (on `express()`), `express.IRouter.get`, `.post`, `.use` (on `express.Router()`, a named `Router()` or a typed `Router`), `express.IRoute.get` (on `.route(…)`).
  - module: `express.json`, `express.urlencoded` (sink/deserialize), `express.static` (sink/file-read, args [0]).
  - The exclusion: `express.Response.json`, a JSON response writer (encoded, not markup), as go-ext-gin's and go-ext-echo's JSON writers are excluded (D22).
  - Every inherited entry carries its Node parent's labels (validate's C19/C67 check passes with no `differs:`).
- `tests/javascript-ext-express/` hand fixtures (new): `poi-source.ts`, `poi-sink.ts`, `poi-config.ts`, `poi-entrypoint.ts`. Each is a small Express program on the claimed shapes, with an unclaimed route call on an unannotated parameter (`r: any`) and a project wrapper, each annotated `ok:`. Every rule's test pairs pass (`--- passed=… failed=0`, step (1)).
- `build/overlay_javascript.py`: `build(tsv, root, surface_path, entries="surface", built_ins=frozenset(), *, base=None)` and `--base FILE` (C39, C67). With a base, the `Index` spans both surfaces. A map whose `surface:` is not `lang.javascript.BASE_SURFACE` puts its stem (`maps/<stem>.yaml`) in its overlay rule ids, the criterion `generate.py` uses (C45, C69; carried from slice 3's QA). The Node overlay's ids and the unlabelled `--entries surface` ids (`overlay-poi-javascript--…`) are unchanged. `build/overlay.py` needed no change: Go's ids keep the language.
- `tools/recall.py`, on a map whose surface holds Express ids:
  - the `shape=` column is read by position; a tag outside the closed set exits 2 on any JS map, and an Express-id site with no tag exits 2 (C56);
  - an inherited site (a Node-id site so tagged) counts under the Express row X.m whose Node parent it is: the nearest ancestor of X, across both surfaces, holding the member (C41; validate's parent rule, C67). Each of the 165 inherited rows has exactly one parent, and a Node id two rows would claim exits 3. The site is in the denominator only when X.m is mapped;
  - such a site is credited by the entry's group points with the entry's role and facet, one to one (a maximum matching: one point, one site), and the Node map's lines never see the credit (C19, C36);
  - with `--map-only` it prints `claimed map-alone F/C (P%)` over the wanted sites whose tag is claimed (C30, C43); `no-callback-row N` (Deviation 1); `shapes <tag>=<n> …`, ten tags in the closed set's order, summing to N (C56);
  - `--c9 FILE` (C57, C65) refuses a file of other than 65 rows, a sha256 other than the committed rows' (`722f8a1d…01ab`), and a row with no Node site of the TSV, each with exit 3. It prints `c9 overlay F/65` (every point given) or, with `--map-only`, `c9 claimed-map F/C`. A row is found by a Node point of its id's hierarchy with its role and facet (the Node map's rule, js-map C34 (1)), or by an Express point of the inherited row whose parent its id is, one to one. `--c9` on a map with no Express ids exits 2.
- `tools/compose.py`: `--by-origin` (C51, C66). A record's origin is the longest known stem `s` with its `rule`, less `overlay-`, starting `poi-<s>-`: `go`, `python`, `java` and every JS map's stem, read from `maps/`. A record with none is `other`, a function of several origins is `mixed`. It prints `by-origin <bucket> <n>` per origin, then `mixed`, `other` and `total`, and nothing else on stdout; with `--json` it exits 2. Without the flag, the output is unchanged.
- `Makefile`:
  - `JS_CORPORA_javascript := pm2 verdaccio` and `JS_CORPORA_javascript-ext-express := verdaccio` (C26, C50; growthbook joins both in slice 5). `JS_CORPORA` is their union, the Node list's order first. `js-deps` iterates it (C50).
  - `JS_RULES := rules/javascript rules/javascript-ext-express`. `GO_RULES` filters out `$(JS_RULES)` and is now a recursive `=`, so it reads `JS_RULES`, set further down.
  - In `regress-javascript`: one `lst_<map>="…"` per JS map; `<map> skipped (empty corpus list)` for a map whose list is empty (C58); the oracle gets `--surface $(EX_SURFACE) --express N` when `corpus.py express` exits 0 (C6, C15, C54).
  - Per corpus, only the maps whose list holds it: each builds its overlay (`--base $(JS_SURFACE)` for a map whose surface is not the Node one), their rules dirs are scanned (Deviation 3), and each runs recall, with `--c9 $(EX_C9)` for `javascript-ext-express` on `verdaccio`.
  - Under each map's heading it echoes recall's `claimed map-alone`, `no-callback-row`, `shapes` and `c9 claimed-map` lines (map-alone run) and `c9 overlay` (+overlay run), and per corpus `  by-origin map …` and `  by-origin +overlay …` (C78 (3)).
- Tests (`test_EX_E<n>_…`, no docstring, C73): `test_generate_javascript.py` E25, E29; `test_recall.py` E33, E34, E35; `test_overlay_javascript.py` E38, E38b, E39; `test_regress_javascript.py` E32, E43, E44, E45; `test_feed.py` E49. Amended, as 03 plans:
  - T47's `RULE_DIRS` gains `javascript-ext-express`, and its Go-scan test excludes both JS dirs;
  - the fixture regress (T48, T14b, T15e, T60b, T65b) passes `JS_CORPORA_javascript=<fixture>` and an empty Express list;
  - the slice-1 recall fixtures (E30, E31, E36, E37) tag their Express-id sites `shape=typed`, as the oracle prints them, since C56 refuses an untagged one.

## Witness

04-slices.md "Slice 4:", under `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`, `B=ba7f6617ac8c6aa61695daa65ce7730d01473717`.
- Steps (1)-(3) and (5) ran detached, one at a time, from `scan-results/express-map/long-4.sh`, logging to `long-4.log`.
- Copies of each step's output are beside it: `check-4.txt`, `diff-4.txt`, `js-test-4.txt`, `regress-4.txt`, `regress-4/<corpus>/`, `need-4.txt`, `rule-test-pairs-4.txt`, `regress-now-4.txt`.
- `ls -d .git` printed `.git` before and after each step (the `== (n) before/after` lines of `long-4.log`). It also printed `.git` before and after the separate `make generate` run (`gen-4.out`) and the first verdaccio-only regress (`regress-v-4.log`).

Before the witness, `make generate` ran alone (`gen-4.out`, `generate-4.log`): exit 0 in 681.92 s. It wrote `rules/javascript-ext-express/`, `tests/javascript-ext-express/generated/` and `coverage/javascript-ext-express-coverage.json` (`394 symbols — mapped 20, excluded 1, unreviewed 373`).

### (1) the second map generates and checks (20:03:30 to 22:20:04, 8,194 s)

```
make generate && JS_REQUIRED=1 make check 2>&1 | tee /tmp/ex-check.txt; echo "exit=$?"   -> exit=0
grep -c 'failed=0' /tmp/ex-check.txt                                       -> 1   (--- passed=316 failed=0 no-fixture=0 ---)
ls rules/javascript-ext-express/poi-*.yaml | wc -l                         -> 4
grep -h '^- id: ' rules/javascript-ext-express/*.yaml | grep -c .         -> 21
grep -h '^- id: ' rules/javascript-ext-express/*.yaml | grep -vc '^- id: poi-javascript-ext-express-'   -> 0
git diff --exit-code $B -- rules/go rules/go-ext-* … ':!coverage/*express*'; echo "exit=$?"   -> exit=0 (diff-4.txt empty)
git status --porcelain -- rules/go rules/go-ext-* … ':!coverage/*express*' | wc -l          -> 0
grep -c 'seed, provisional (C77)' maps/javascript-ext-express.yaml        -> 22
```

The unit stage ran 663 tests in 4,538.234 s, OK (skipped=113). The 12 Express rule-test pairs (4 rule files, each with 2 generated fixtures and 1 hand fixture) each print `ok`. Load averages were 4.17 / 6.20 / 5.18 at the start and 3.95 / 5.24 / 5.90 at the end.

### (2) the test run, R="E25 E29 E32 E33 E34 E35 E38 E38b E39 E43 E44 E45 E49" (22:20:05 to 23:07:29, 2,844 s)

```
make js-test 2>&1 | tee /tmp/ex-test.txt; echo "exit=$?"                   -> exit=0: Ran 270 tests in 2467.140s OK; Ran 148 tests in 377.187s OK (skipped=1)
grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/ex-test.txt                   -> 2
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/ex-test.txt   -> 0
for r in $R; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" /tmp/ex-test.txt || echo "missing $r"; done   -> (nothing)
```

The one skip is `test_name_that_is_not_utf8_is_refused` (APFS), as in slices 1-3.

### (3) the regress (23:07:29 to 23:11:48, 259 s)

```
make regress-javascript 2>&1 | tee /tmp/ex-regress.txt; echo "exit=$?"     -> exit=0
grep -c '^  javascript-ext-express$' /tmp/ex-regress.txt                   -> 1 (verdaccio)
grep -cE '^    claimed map-alone [0-9]+/[0-9]+ \([0-9.]+%\)$' /tmp/ex-regress.txt   -> 1
grep -cE '^    c9 overlay [0-9]+/65$' /tmp/ex-regress.txt                  -> 1
grep -cE '^    c9 claimed-map [0-9]+/[0-9]+$' /tmp/ex-regress.txt          -> 1
grep -cE '^  by-origin (map|\+overlay) total [0-9]+$' /tmp/ex-regress.txt  -> 4
grep -c 'skipped (empty corpus list)' /tmp/ex-regress.txt                  -> 0
```

The Express block on verdaccio (scan 112.6 s; pm2's scan, Node rules only, 123.0 s):

```
  javascript-ext-express
    map      TOTAL oracle sites 212, found 147 -> recall 69.3%; points 156, over-match 3 -> precision 98.1%; … express-not-in-surface=30 express-event-generic=0 express-fact-name-skipped=0 express-augment=5 express-closure=25
    framework 44/63 (69.8%)
    +overlay TOTAL oracle sites 212, found 206 -> recall 97.2%; points 239, over-match 3 -> precision 98.7%; …
    claimed map-alone 147/149 (98.7%)
    no-callback-row 0
    shapes inline-route=123 typed=55 chain=5 module=19 maker=77 alias=108 wrapper=0 destructured=0 untyped-receiver=0 other=2
    c9 claimed-map 19/21
    c9 overlay 61/65
```

recall's counts line for it (in `javascript-ext-express.recall-map.txt`) is `sites 389, inherited 100, other-map 2308, outside 0`. The shapes sum to 389.

- The Node blocks print the lines of `regress-before.txt`: pm2 1499/1470 and 1499/1475; verdaccio 497/398 and 497/476, framework 67/67.
- `source-sink` is pm2 65 / 66, as before. On verdaccio it is 5 / 5, against 1 / 1 before: the four Express functions under Reads, plus `LocalDatabase.getTokenDb`, which was there before.
- By origin:
  - pm2, map-alone: javascript 65, total 65.
  - pm2, +overlay: javascript 66, total 66.
  - verdaccio, map-alone: javascript 1, javascript-ext-express 4, total 5.
  - verdaccio, +overlay: javascript 1, javascript-ext-express 1, mixed 3, total 5. The three functions in `mixed` gain a Node-overlay point beside their Express points.

A check of the C9 line: `recall.py --c9` on the same verdaccio TSV with every Express record removed from `poi.jsonl` gives `c9 overlay 57/65` and `c9 claimed-map 0/21`. That is js-map slice 25's 57 (C32), and the Node map alone misses all 65, as C9 defines them. With the Express points it is 61/65: the overlay bar (C29 (1), at least 59) is met on the seed map. The run was on a copy of the verdaccio-only regress's outputs (`regress-v-4.log`), which gave the same Express and Node lines as step (3).

### (4) the evidence: the reads check and the C76 block, S=$X/slice-4.md, W=1

```
grep -c . /tmp/ex-need.txt                                                 -> 4
comm -23 /tmp/ex-need.txt /tmp/ex-read.txt | wc -l                         -> 0
grep -cE '^- recall: [a-z0-9-]+ (map|\+overlay|claimed) [0-9]+/[0-9]+ [0-9.]+%$' "$S"   -> 3
grep -cE '^- c9: overlay [0-9]+/65, claimed-map [0-9]+/[0-9]+$' "$S"       -> 1
grep -cE '^- time: rule-test slowest [0-9.]+ s(, scan [a-z0-9-]+ [0-9.]+ s)+, regress [0-9.]+ s$' "$S"   -> 1
[ "$slow" -eq 0 ] || …; echo "time-watch=$?"                              -> time-watch=0 (slow=0)
```

The rule-test slowest pair (04's loop, `tools/limit.py --seconds 300`, `--timeout 0`) took 4.38 s, `generated/poi-source/01.ts`. No pair failed (`rule-test-pairs-4.txt`). No value is over half its limit, so there is no watch.

### (5) the regress diff (23:12:01 to 23:34:54, 1,373 s)

```
bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt; echo "exit=$?"   -> exit=0
grep -c 'exit=0' /tmp/ex-regress-now.txt                              -> 4
diff $X/regress-before.txt /tmp/ex-regress-now.txt                    -> (nothing; diff exit 0)
```

A copy of the output is `scan-results/express-map/regress-now-4.txt`. The Node map's pm2 and verdaccio lines, both floor lines and the `node-records` hashes match js-map slice 25. Load averages were 8.80 / 8.55 / 6.51 at the start and 8.38 / 10.87 / 10.71 at the end.

### (6) the invariant line

```
grep -cE "^- invariant: one-to-one-credit — (existing check: |KEEP: )" $X/slice-4.md   -> 1
(the KEEP loop prints nothing: the line is the fallback)
```

SMTC is unhealthy in this repository and its daemon was not started, so the invariant takes the C74 fallback.

## C76 lines

- recall: verdaccio map 147/212 69.3%
- recall: verdaccio +overlay 206/212 97.2%
- recall: verdaccio claimed 147/149 98.7%
- c9: overlay 61/65, claimed-map 19/21
- time: rule-test slowest 4.38 s, scan pm2 123.0 s, scan verdaccio 112.6 s, regress 259 s

No value is over half its limit (rule-test pair 150 s, scan 900 s), so there is no `- watch:` line. The recall watch starts at slice 7. The verdaccio scan with both maps' rules (112.6 s) is below js-map slice 25's Node-only 197.8 s, which ran at a higher load; this run's load average went from 4.75 to 10.12 over the regress. The ~108-branch Request and Response rules (slice 3) are 6 of the 21 rules here, and their cost is within the watch. The carried rule-size decision needs no cut at this seed size.

## Invariant

- invariant: one-to-one-credit — existing check: tests/tools/test_recall.py: test_EX_E33_one_express_point_credits_one_node_site_on_the_express_line_only

Limit of that check: it is the fixture TSV of E33 (two points on one inherited site, one point spanning two sites, and the Node map's line with and without the Express points), with E34 for the C9 rows. It is not every code path.

## tdd lines

tdd: test_EX_E25_make_generate_writes_the_express_rules_and_fixtures_under_the_stem — red: AssertionError: {} != {'poi-config.yaml': '# GENERATED from maps[3349870 chars]$\n'} (the seed map written, rules/javascript-ext-express/ not yet generated) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_generate_javascript.ExpressMap.test_EX_E25_make_generate_writes_the_express_rules_and_fixtures_under_the_stem passed (after make generate)
tdd: test_EX_E29_coverage_counts_only_express_surface_ids — red: AssertionError: 1 != 0 : error: coverage/javascript-ext-express-coverage.json is stale — run make coverage — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_generate_javascript.ExpressMap.test_EX_E29_coverage_counts_only_express_surface_ids passed (after make generate)
tdd: test_EX_E33_one_express_point_credits_one_node_site_on_the_express_line_only — red: AssertionError: False is not true (HEAD's recall.py: the Express TOTAL did not start "TOTAL oracle sites 3, found 1"; inherited sites were counted in N and K but in no denominator, so the two express.Request.headers points were over-matches) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_recall.ExpressRecall.test_EX_E33_one_express_point_credits_one_node_site_on_the_express_line_only passed
tdd: test_EX_E35_claimed_line_tag_counts_and_the_no_callback_row_count — red: AssertionError: 'claimed map-alone 3/4 (75.0%)' not found in [… 'TOTAL oracle sites 4, found 3 -> recall 75.0%; points 4, over-match 1 -> precision 75.0%; …', 'sites 6, inherited 1, other-map 2, outside 0', …] (HEAD's recall.py) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_recall.ExpressRecall.test_EX_E35_claimed_line_tag_counts_and_the_no_callback_row_count passed (property: the varying site takes each of the 10 tags; the counts sum to N each time)
tdd: test_EX_E34_the_c9_line_and_its_refusals — red: AssertionError: 'c9 overlay 53/65' not found in [… 'TOTAL oracle sites 0, found 0 -> recall 0.0%; points 29, over-match 29 -> precision 0.0%; …'] (HEAD's recall.py takes --c9 as an unknown trailing argument) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_recall.C9Line.test_EX_E34_the_c9_line_and_its_refusals passed
tdd: test_EX_E49_source_sink_by_origin — red: AssertionError: 2 != 0 : usage: compose.py [-h] [--facet FACET] [--all-sources] [--include-tests] … (HEAD's compose.py has no --by-origin) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_feed.Compose.test_EX_E49_source_sink_by_origin passed (the whole file: Ran 31 tests in 336.741s, OK)
tdd: test_EX_E38_the_express_overlay_takes_express_entries_over_both_surfaces — red: AssertionError: 2 != 0 : usage: overlay_javascript.py [-h] --root ROOT --surface SURFACE … (HEAD's builder has no --base) — green: unset NODE_OPTIONS; JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript.ExpressOverlay.test_EX_E38_the_express_overlay_takes_express_entries_over_both_surfaces passed (the file: Ran 18 tests, OK)
tdd: test_EX_E38b_overlay_ids_carry_the_map_stem — red: AssertionError: 2 != 0 : usage: overlay_javascript.py [-h] --root ROOT --surface SURFACE … (HEAD's builder) — green: unset NODE_OPTIONS; JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript.ExpressOverlay.test_EX_E38b_overlay_ids_carry_the_map_stem passed
tdd: test_EX_E39_the_positional_call_is_kept_and_base_selects_express_entries — red: TypeError: build() got an unexpected keyword argument 'base' (HEAD's builder; its positional call already gave the literal Node ids the test pins) — green: unset NODE_OPTIONS; JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript.ExpressOverlay.test_EX_E39_the_positional_call_is_kept_and_base_selects_express_entries passed
tdd: test_EX_E43_no_go_scan_takes_the_express_rules — red: AssertionError: Lists differ: ['rules/javascript-ext-express'] != [] (HEAD's Makefile: GO_RULES filtered out rules/javascript only; T47's go-scan test, with the Express dir in RULE_DIRS, failed the same way) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_regress_javascript.MakefileSelectors.test_EX_E43_no_go_scan_takes_the_express_rules passed
tdd: test_EX_E44_per_map_lists_the_union_and_by_origin — red: AssertionError: Lists differ: [] != ['javascript', 'javascript_ext_express'] (HEAD's Makefile has one list) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_regress_javascript.ExpressLists.test_EX_E44_per_map_lists_the_union_and_by_origin passed
tdd: test_EX_E45_the_oracle_gets_both_surfaces_and_the_major_from_corpus_py — red: AssertionError: Lists differ: ['cov[22 chars]urface.txt'] != ['cov[22 chars]urface.txt', 'coverage/javascript-ext-express-api-surface.txt'] (HEAD's Makefile, verdaccio: the Node surface only) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_regress_javascript.ExpressLists.test_EX_E45_the_oracle_gets_both_surfaces_and_the_major_from_corpus_py passed
tdd: test_EX_E32_an_empty_express_list_skips_the_express_map_loudly — red: AssertionError: 2 != 0 : == tjs-e32-an-empty-62622 … KeyError: 'express.Application.get' … error: tjs-e32-an-empty-62622: overlay failed (HEAD's Makefile runs every JS map on every corpus, so the Express map's overlay ran on the fixture over the Node surface) — green: unset NODE_OPTIONS; JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_regress_javascript.RegressJavaScript.test_EX_E32_an_empty_express_list_skips_the_express_map_loudly passed (T48, T14b, T15e, T60b, T65b pass in the same file with the Express list empty: Ran 13 tests in 64.316s, one failure that was E32's own filter matching `skipped literal`; fixed in the test, E32 rerun OK)

## Deviations

1. **`no-callback-row` is read from the TSV without the callable (C37, E35).** The oracle (slice 2) tags an inline-route site but does not name the callable whose handler holds it, and `jsmap.js` is not among slice 4's files. Recall therefore counts an inline-route site (Express-id or inherited) in a file with no Express `call` site of a `callback=` row at or above its line. E35's last case gives 1: an inline-route site whose only preceding Express call is `express.Application.listen`, which has no row. The count misses a callable with no row when another call with a row precedes the site in the same file. Naming the callable needs an oracle column, a `jsmap.js` change for a later slice. On verdaccio it reads 0.
2. **Recall does not load `maps/javascript.yaml` for the credit (03 "`tools/recall.py`", C67).** An Express point must have the entry's role and facet on the Express line, and the row's role and facet on the C9 line. Validate already refuses an inherited entry whose labels differ from its Node parent's without `differs:` (C19, C67), so loading the Node map would add no check.
3. **A corpus is scanned with the rules of the maps whose list holds it (03 call stack: `scan.sh` with `rules/javascript` + `rules/javascript-ext-express`).** pm2, on the Node list only, is scanned with `rules/javascript` alone, as before; verdaccio with both. `JS_RULES` lists both directories, and `GO_RULES` filters them out (C50). This keeps pm2's scan and records as before, and Express points never land in a corpus whose Express recall does not run.
4. **E29 is tested through `build/coverage.py`, not `make coverage`.** The Makefile has no `coverage` target. It is in `.PHONY` and named by `drift`'s error message, but has no recipe; `make generate` runs `coverage.py` per map. The test runs `coverage.py maps/javascript-ext-express.yaml --check` (exit 0) and `--list mapped|excluded|unreviewed`, and reads the committed JSON.
5. **The regress echoes two lines beyond C78 (3)**, `    no-callback-row N` and `    shapes …`, beside `claimed map-alone`, `c9 overlay` and `c9 claimed-map`. That puts C37's and C56's counts in the regress output; the snapshot reads none of them.
6. **The seed has one exclusion**, `express.Response.json`. `build/fmt_map.py` writes `exclusions:` with no item for an empty list, which the schema refuses (null is not an array), and `make validate` checks the canonical layout. C84 (3) admits a seed exclusion naming one exact id, so it carries the marker in its reason.
7. **Recall's claimed line prints on the `--map-only` run only** ("claimed map-alone"); the +overlay run prints none. Likewise `c9 overlay` prints on the run without `--map-only` and `c9 claimed-map` on the `--map-only` one. The Makefile echoes each from the run it belongs to.
8. **JS maps run in `maps/` order**, so within a corpus the `  javascript-ext-express` block prints before `  javascript`. The snapshot's awk reads the `  javascript` block wherever it is.
9. **The hand fixtures are TypeScript only.** The generated fixtures render each rule in `.js` and `.ts`.

## Limits

1. **Three `express.Request.query` over-matches on verdaccio** (`packages/api/src/stage.ts:220` twice, `:221`). The handler's `req` is `$RequestExtend` from `packages/api/types/custom.d.ts:5`, `Request & { …; query?: { key: string } }`, so `query` has a project declaration beside Express's. The oracle counts these reads `#count express-closure`, not as `express.Request.query` sites. The points mean what the label says: they are the query of a request a route handler is handed. This is the oracle's split, not a wrong label. Recall cannot tell them apart.
2. **The seed labels are not measured.** They are provisional (C77), and each is re-decided in slices 7–10. Recall shows the forms reach the claimed shapes on verdaccio (step (3)); it cannot show the labels are right. The labels I was least sure of are under "Labels chosen".
3. **The one-to-one credit is checked on fixtures** (E33, E34): two points on one site, one point spanning two sites, a point of another facet. On verdaccio it runs over 100 inherited sites. A matching was not hand-checked there beyond the totals.
4. **The C9 line's Node-point half follows the Node map's hierarchy rule, not its exact alias groups.** A Node point of the row id's hierarchy with the row's role and facet finds the row; the Node map also groups members by name (`common.name_groups`). With the Express points removed, the verdaccio count is 57/65, js-map slice 25's figure (Witness (3)), so the rule reproduces the Node map's own count there.
5. **`no-callback-row` misses a row-less callable preceded by a rowed call in the same file** (Deviation 1).
6. **pm2's by-origin buckets are all `javascript`**: no Express rule is scanned on pm2 (Deviation 3).
7. **In +overlay mode one Express request or response use can carry two points**, the Express map's (`express.Request.headers`) and the Node overlay's (`http.IncomingMessage.headers`). The Node overlay selects the Node entry on the same owner chain the oracle prints. verdaccio's audit.ts, readme.ts and sidebar.ts show it, and by-origin counts them `mixed`. Recall scores each map apart, so no recall line counts the pair twice; a reader of the +overlay `source-sink` list sees both.
8. **`render-web.ts:33` gives three `express.Request.params` points on one line**, one per read (`req.params.all` three times). feed keeps one record per engine result, as it does for the Node map.

## Labels chosen (seed, provisional until slices 7–10)

| Shape (C43) | Entries | Labels | Precedent |
|---|---|---|---|
| inline-route, typed, chain: Request (6) | `express.Request.body`, `.query`, `.params` | source/http-request | Go framework maps: gin `Context.Query`/`Param`, echo `Context.Param` (D22) |
| | inherited `express.Request.headers` | source/http-request + source/network | its Node parent `http.IncomingMessage.headers` (C19, C67) |
| | inherited `express.Request.url`, `.method` | source/http-request | their Node parents |
| inline-route, typed, chain: Response (5) | `express.Response.send` | sink/html-render, args [0] | `http.ServerResponse.write`/`end` (js-map), echo `Context.HTML` |
| | `express.Response.redirect` | sink/redirect, args [0, 1] | `net/http.Redirect`, gin/echo `Context.Redirect` |
| | `express.Response.sendFile` | sink/file-read, args [0] | gin/echo `Context.File` ("serves a host path") |
| | inherited `express.Response.end` | sink/html-render, args [0] | its Node parent `http.ServerResponse.end` |
| | inherited `express.Response.setHeader` | config/header, args [0, 1] | its Node parent `http.ServerResponse.setHeader` |
| maker, `.route(…)`, typed router (6) | `express.Application.get`, `.use`; `express.IRouter.get`, `.post`, `.use`; `express.IRoute.get` | entrypoint/http-handler | `http.Server`, `http.Server.event:request` (js-map); `net/http.Handle` |
| module (3) | `express.json`, `express.urlencoded` | sink/deserialize | classification `parsers`: general decoders of attacker bytes |
| | `express.static` | sink/file-read, args [0] | gin/echo `Context.File` |
| (exclusion) | `express.Response.json` | excluded | go-ext-gin and go-ext-echo exclude their JSON response writers |

Labels I was unsure of:
- **`express.Request.headers` keeps `source/network`.** An Express `Request` is always an inbound request, so the network label (a client's response) never applies. The parent rule (C19, C67) requires it or a `differs:` reason. Dropping it would also leave the 12 network-labelled C9 rows uncreditable: at most 53/65 against C29's 59. This is slice 7's call.
- **`express.json` and `express.urlencoded` as sink/deserialize.** They build the body-parser middleware and take only options; the decode happens per request. effect-not-constructor allows the constructor as sink here because the built value has one fate (it is mounted as middleware). They could instead be excluded in favour of `req.body`, the source.
- **`res.send` html-render, `res.json` excluded.** The dispatcher's note suggested labelling `res.send`/`res.json` "network output, per roles.yaml 'a response body is network'". `schema/roles.yaml` has no sink facet `network`: `response-is-network` labels data read from an outbound request's response as source/network. A body written to an inbound request's response is sink/html-render in the js-map precedent (`http.ServerResponse.write`/`end`). So `send` is html-render; with a string it writes text/html. JSON writers are excluded as in the Go framework maps (D22). This is slice 8's call.
- **`app.get` doubles as the settings getter** (`app.get('title')`), and the entrypoint rule also takes that one-argument call. `IRouter.get` has no such overload.

## Reads

The C79 (4) reads check, run after step (3)'s regress, listed the functions below: those on verdaccio with a point whose api starts `express.`. No pm2 function was new. I opened each function's code and read every point the +overlay `source-sink` list gives for it before writing the verdict.

- read: verdaccio packages/middleware/src/middlewares/web/render-web.ts:32 <anonymous>:32 — no flow from request to sink. The static-file route handler reads `req.params.all` three times on line 33 to build `filename`. The `res.sendFile` at 43 sends `config.web.favicon`, the operator's configured path, and only when the file name is `favicon.ico`. The request path goes to the project helper `sendFileSafe(staticPath, filename, …)` at 47, which is no point. That helper runs `sanitizeFilename` and then `resolveSafePath(baseDir, …)`, refusing a path outside `staticPath` (`utils/file-utils.ts:26-56`). The co-location is the map doing its job: the one `sendFile` here is not request-steered, and the request-steered read goes through a confinement check worth knowing.
- read: verdaccio packages/plugins/audit/src/audit.ts:33 fetchAudit — read; finding withheld pending disclosure.
  - The 82 `send` writes an object, which Express serialises as JSON, not markup.
- read: verdaccio packages/web/src/api/readme.ts:62 <anonymous>:62 — no flow. `req.query` (80) gives `v`, used only to look up a version that must exist in the manifest (`resolveVersion`). The sink at 88 is a bare `res.end()` after a 404 status, with no data. The readme goes out through `next(getReadme(readme))` with Content-Type text/plain set (92), which is no point.
- read: verdaccio packages/web/src/api/sidebar.ts:32 <anonymous>:32 — no flow. As readme.ts: `req.query` (46) gives `v`, used only for `resolveVersion`. The three sinks (54, 80, 93) are bare `res.end()` calls after a 404 status. The data leaves through `next(authorAvatar)`.

## Reviews

- Direct witness (main agent): `scan-results/express-map/witness-4.log`, exit 0, 12,801 s. Every check printed its expected value:
  - `failed=0` once (passed=316); 4 rule files, 21 ids, 0 outside the stem; the `git diff $B` exit 0 and 0 porcelain lines; 22 seed markers.
  - `make js-test`: 2 OK lines, 0 skipped/FAIL/ERROR rows, none of R missing.
  - The regress: one Express heading, one claimed line, one of each c9 line, 4 by-origin totals, 0 skip lines.
  - The reads check: 4 needed, 0 missing. The C76 block printed 3, 1 and 1, with `time-watch=0`. The slowest rule-test pair took 4.51 s.
  - The regress diff: 4 `exit=0` lines and an empty diff. The invariant line is present once.
- code-review round 1: VERDICT SHIP. No blocking finding; mutations M1 (many-to-one credit) and M5 (no inherited credit) are killed by E33. Three MINOR findings, carried and not fixed:
  - (1) `no-callback-row` is a lower bound (Deviation 1): a callable with no row that follows a rowed call in the same file reads 0, and mutation M4 (`cl <= ln` → `True`) survives E35. It moves no recall number; verdaccio's `no-callback-row 0` is a weak negative, not proof of C37.
  - (2) A trailing `--c9` with no file is ignored and exits 0 (`--overlay` already behaves this way). The Makefile always passes a value.
  - (3) The credit's equal-facet rule is untested on the Express TOTAL line: mutation M2 (`fpoints[(a, role, facet)]` → `points[(a, role)]`) survives E33–E35. E34 tests it on the C9 line only.
  - Convention breaches in the seed labels, all disclosed in "Labels chosen" and re-decided in slice 7 or 10: `express.Request.headers` keeps source/network, which `schema/roles.yaml` `response-is-network` reserves for an outbound response's data; `express.json()`/`urlencoded()` as sink/deserialize, against `effect-not-constructor`; `express.Application.get` also matches the one-argument settings getter.
  - Not measured: `one_to_one`'s matching cost on growthbook (slice 5).
- security round 1: VERDICT PASS. TEX6, TEX12, TEX13 and TEX14 are closed, and no new path runs corpus or package code or reads outside the repository from corpus data. One MINOR, carried and not fixed:
  - (4) Inherited sites store their shape tag last-wins (`tools/recall.py:450`), while Express-id sites use `shape_rank`. A Node-id site listed twice on one line, `inline-route` then `alias`, therefore drops out of `no-callback-row`. Recall and the claimed denominator read `node_site`, which uses `shape_rank`, and verdaccio has 0 sites with conflicting tags. Smallest fix: `shape_rank(tag, inherited[(sym, form)].get((f, int(ln))))`.
  - The C56 tag-sum check cannot fail by construction; the exit 2 on a missing or unknown tag is the real guard.
- QA (sf-verification): VERDICT VERIFIED. The witness log matches every expected value, all 13 E-rows assert their 03 results, the four reads match verdaccio's code, Deviations 1–9 break no approved promise, the generated outputs equal a fresh generation, and the five reviewed hashes are unchanged since the witness. The `no-callback-row` lower bound (C37) still needs an owner.
  - "## C76 lines" holds Engineering's run (`scan-results/express-map/long-4.log`). The witness run gave the same recall and c9 values, with rule-test slowest 4.51 s, scan pm2 119.9 s and scan verdaccio 118.4 s, all far below their watch thresholds.
