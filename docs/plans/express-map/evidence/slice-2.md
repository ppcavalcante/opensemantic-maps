# Slice 2: the Express surface (4.x + 5.x, callback rows, supplement), the oracle's shape tags, validate's cross-surface checks

## Engineering

### What was built

- `tools/oracle/javascript/jsmap.js`:
  - `surface --tool DIR --express {4|5} --base FILE` (`--express` and `--node` exclusive, exit 2 otherwise). It reads the major's pinned `@types/express` and `@types/express-serve-static-core` through the module table, after the oracle's set check (now the shared `checkExpressSet`, moved out of `oracle` unchanged; exit 4).
    - Ids come from the oracle's `expressIdRule`: `express.<Name>`, `express.<Owner>.<member>`. `e.X extends core.X {}` and the global `Express.X` fold into core's row with no `bases=` to themselves, and `e.Router` (function) and the `Router` interfaces are one row, kind `function` (C28, C64).
    - A member core redeclares over a Node member (one signature, the name on a Node base: `Request.url`, `method`, `Response.req`, `headersSent`, `Application.on`) is no own row (C24).
    - Each owner whose heritage names a Node type (`express.Request` → `http.IncomingMessage`, `express.Response` → `http.ServerResponse`, `express.Application` → `events.EventEmitter`) gets an `inherited` row per instance member TypeScript gives it from Node, copied from the base row (kind, `returns=`, `type=`, `callable`/`constructible`), and per event row of that base (`express.Request.event:data`) (C10, C67).
    - An Express subscription signature gives an own event (`express.Application.event:mount`).
    - `callback=` per callable in C62's grammar (C13, C25, C62), from `expressHandlers`, which the oracle's `inline-route` tag shares.
    - Every `bases=`, `returns=`, `type=` and callback type must be an id of the run or of `--base`, else exit 3 with nothing printed (C17).
    - Prints `#typings\texpress<N> <digest>` (the oracle's `setDigest`), `#package\texpress`, then one sorted row per id.
  - `oracle`: with `--express`, a fifth column `shape=<tag>` on every Express site, and on every Node-id site whose receiver's (or destructured value's) type chain holds an Express type (C30, C33, C35, C37, C56). See "Shape tags" below. Without `--express` no line changes.
- `build/surface_express.py` (new, C46): runs `surface --express 4` and `--express 5` through the C27 launcher (C61 (d)) and merges them by id with `since=express4|express5` and `removed=express5`. It adds the supplement's rows (`source=supplement`, with `removed=express5` for a 4.x-only name) and writes the headers 03 names (C67). It refuses with exit 3, leaving `--out` untouched (C53, C87, C88), on:
  - a failing or malformed run;
  - a kind, `bases=`, `callback=` or `inherited` that differs between majors;
  - any other detail that differs between majors, except for the two ids of the constant `MERGED` in `build/surface_express.py`, each with its exact 4.x and 5.x detail (C87): `express.Application.router` (`-` / `type=express.Router;callable`) and `express.Request.host` (`deprecated` / `-`). A listed id whose runs no longer print those details, or which is in one major only, is refused too;
  - a supplement source line whose sha256 differs from the constant `SOURCES` for that file, a source of `SOURCES` with no line, or a row naming a source with no line (C53, C88);
  - a supplement id off `^express(\.[A-Za-z_$][A-Za-z0-9_$]*)+$`, twice, of no known kind, or also produced by a typings run;
  - a polluted environment.
- `coverage/express-4x-supplement.txt` (new; C28, C53, C88): 19 rows, each `<id>\t<kind>\t<sources>`, below one `# source <express@version/path> sha256 <hex> <tarball url>` line per file read:
  - the 17 `removedMiddlewares` names of express@4.22.3 `lib/express.js` (lines 89–116; sha256 `2f25585c…d15d`), 4.x only;
  - `express.Application.del` (method), from express@4.22.3 `lib/application.js:529` (sha256 `5901b32f…2e88`), 4.x only;
  - `express.Route` (class), `exports.Route` in express@4.22.3 `lib/express.js:71` and express@5.3.0 `lib/express.js:70` (sha256 `4f35e827…4572`), in both majors.

  5.3.0 is the latest 5.x release, whose `lib/express.js` research-1 Q4 read; no `@types` package names an express version (research-1 Q2). Both tarballs' sha512 were checked against the registry's `dist.integrity` on 2026-10-23. The file keeps its 03 name, although `express.Route` is not 4.x-only.
- `coverage/javascript-ext-express-api-surface.txt` (new, written by `make surface-express`): 394 items, 19 from the supplement, 59 with `callback=`, 165 `inherited`. `express.Application.del method express4 - removed=express5;source=supplement`; `express.Route class express4 - source=supplement`.
- `build/common.py`: `vkey("express4")` → `("express", (4,))`; `parse_callback(text) -> [Run(first, rest, arities)]`, the one full-match parser of C62 (C61 (c)), and `format_callback`, its inverse.
- `schema/map.schema.json`: the JavaScript `as_of` is `^(node|express)[0-9]+$`.
- `build/lang/javascript.py` (reader parts only):
  - `VALUES` gains `callback` and `source`;
  - `BASE_SURFACE = "coverage/javascript-api-surface.txt"`;
  - `Index(surface, base=None)`, an index over both.
- `build/validate.py`: `cross_surface` for a JavaScript map whose surface is not `BASE_SURFACE`:
  - the surfaces share no id (C18);
  - every `bases=` target exists and no chain is a cycle (C19);
  - every `callback=` parses and names ids of the two surfaces only (C17, C25);
  - an entry on an `inherited` row carries the labels of its parent in `maps/javascript.yaml`, or a `differs:` reason (C19, C67).
- `Makefile`: `surface-express` (it clears the profile's `NODE_OPTIONS`, C27), and `test_surface_express` in `JS_TEST_MODULES`.
- Fixtures:
  - `tests/javascript/oracle/express/shapes/` (six source files, `expected.tsv`, README);
  - `tests/javascript/oracle/express/surface-runs/` (canned 4.x and 5.x runs, base and supplement, README);
  - `tests/tools/fixtures/express-map/` (a fixture Express surface and map for validate).

### Shape tags (C30, C33, C35, C37, C56)

The tag comes from the checker's binding of the site's receiver. The closed set in precedence order is `inline-route`, `typed`, `chain`, `module`, `maker` (claimed), then `alias`, `wrapper`, `destructured`, `untyped-receiver`, `other`.
- `inline-route`: a parameter of a function literal passed where a signature declared in the Express typings takes a handler (`expressHandlers`), on a route call whose receiver is claimed. On an unclaimed receiver it is `untyped-receiver`.
- `typed`: a parameter annotated with an Express type, written through an import of `express` or `express-serve-static-core` (an intersection member included).
- `alias`: a project type whose chain holds an Express type.
- `wrapper`: an unannotated parameter of a literal that some other call takes.
- `chain`: a member of a call's result whose receiver is claimed.
- `module`: an import, import-equals or require binding of the module, or a member of one.
- `maker`: a value bound to `express()`, `express.Router()` or a named `Router()`.
- `destructured`: a binding-pattern or destructuring-assignment key.

A site line used several times keeps the first tag of the list.

## Witness (04-slices.md "Slice 2:", under `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`)

This is the rerun after C87 and C88. Steps (1)–(4) ran from `scan-results/express-map/witness-2b.sh` (the block's commands verbatim). Steps (5)–(8) ran detached and one at a time from `scan-results/express-map/long-2c.sh`, with logs `long-2c.log`, `validate-drift-2c.txt`, `js-test-2c.txt` and `regress-2c.log` under `scan-results/express-map/`. `ls -d .git` printed `.git` before and after each long run. The first run, before C87 and C88, had passed every step too (392 items; logs `js-test-2.txt`, `regress-2.log`; its `witness-2.log` was replaced by the main agent's full run after C87 and C88, see Reviews).

### (1) The Express surface

```
make surface-express; echo "exit=$?"            -> facts merged: express.Application.router: express4 -; express5 type=express.Router;callable
                                                   facts merged: express.Request.host: express4 deprecated; express5 -
                                                   394 items (19 from the supplement) / 394 / exit=0
… | sort | uniq -d | wc -l                      -> 0
… | grep -cxE 'express\.Router|…|express\.Request\.url'   -> 6
awk … express.Request … bases=http.IncomingMessage | wc -l   -> 1
awk … express.Application.get | grep -cF 'callback=1+:2=…'   -> 1
for h in '# base: …' '# typings: express4 ' '# typings: express5 ' '# package express express'   -> 1 / 1 / 1 / 1
```

Today, at `$B`, there is no such target. The headers carry the slice-1 digests: `# typings: express4 22e67eb2a87d…a3e7`, `# typings: express5 eb1166b4031d…fae9`, which equal the oracle's `#typings express<N>` lines (`setDigest`, reused). The C88 rows are `express.Application.del method express4 - removed=express5;source=supplement` and `express.Route class express4 - source=supplement`.

### (2) Rebuilt byte-identical (E14)

```
cp $S /tmp/ex-surface.txt; make surface-express > /dev/null; cmp $S /tmp/ex-surface.txt; echo "exit=$?"   -> exit=0
```

### (3) The surfaces are disjoint (C18)

```
comm -12 <(… javascript-api-surface.txt …) <(… $S …) | wc -l   -> 0
```

### (4) The shape tags on the shape fixture

```
… jsmap.js oracle … --surface coverage/javascript-api-surface.txt --surface $S --express 5 … > scan-results/express-map/shapes.tsv; echo "exit=$?"   -> exit=0
diff $F/expected.tsv scan-results/express-map/shapes.tsv   -> (nothing)
```

Each tagged line of `expected.tsv` was read by hand against the fixture source. The 19 tags E7 names independently are all there, and the remaining tag is `express.Router call src/untyped.ts 3 shape=module` (the default parameter's `express.Router()`).

### (5) Validate and drift

```
make validate drift; echo "exit=$?"   -> exit=0 (903 s, 09:30:51 to 09:45:54)
```

### (6) The test run (C73), R="E7 E10 E11 E12 E13 E14 E15 E15b E15c E16 E26 E26b E27 E28"

`make js-test`, detached, exit=0, 3,111 s (09:45:54 to 10:37:45): `Ran 250 tests in 2704.962s OK` and `Ran 144 tests in 405.636s OK (skipped=1)`.

```
grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                                    -> 2
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'     -> 0
for r in $R; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" … || echo "missing $r"; done   -> (nothing)
```

The one skip is `test_name_that_is_not_utf8_is_refused` (APFS), as in slice 1. The loop runs under bash; zsh does not split `$R`.

### (7) The regress diff (C72)

```
bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt; echo "exit=$?"   -> exit=0 (1,574 s, from 10:37:45)
grep -c 'exit=0' /tmp/ex-regress-now.txt                              -> 4
diff $X/regress-before.txt /tmp/ex-regress-now.txt                    -> (nothing; diff exit 0)
```

The regress oracle on verdaccio runs with `--express 5` and the Node surface only. In the first run its TSV held 100 tagged Node-id sites: alias 59, inline-route 29, typed 8, chain 4. It holds no Express id (C78 (1)), and the Node map's counts line is unchanged: `sites 2308, inherited 0, other-map 0, outside 0`. Recall reads the tag on a Node-map site and drops it, so no Node line moved.

### (8) The invariant line

```
grep -cE "^- invariant: disjoint-surfaces — (existing check: |KEEP: )" $X/slice-2.md   -> 1
(the KEEP loop prints nothing: the line is the fallback)
```

SMTC is unhealthy in this repository and its daemon was not started, so the invariant takes the C74 fallback (last line of this file).

## tdd lines

tdd: test_EX_E16_express_majors_order_and_validate_as_of — red: ValueError: bad version 'express4' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_common.ExpressVersions.test_EX_E16_express_majors_order_and_validate_as_of passed
tdd: test_EX_E10_ids_one_row_per_name_folded_and_no_self_base — red: AssertionError: 2 != 0 : jsmap: usage: bad or repeated argument "--express" — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressSurface.test_EX_E10_ids_one_row_per_name_folded_and_no_self_base passed
tdd: test_EX_E10_a_member_of_the_global_express_request_is_a_member_of_express_request — red: AssertionError: 2 != 0 : jsmap: usage: bad or repeated argument "--express" — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressSurface.test_EX_E10_a_member_of_the_global_express_request_is_a_member_of_express_request passed
tdd: test_EX_E11_inherited_node_members_and_events_with_bases_into_the_node_surface — red: KeyError: 'express.Request.url' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressSurface.test_EX_E11_inherited_node_members_and_events_with_bases_into_the_node_surface passed
tdd: test_EX_E12_callback_rows_in_the_c62_grammar — red: AssertionError: Lists differ: [] != ['1+:2=express.Request,express.Response/3=[108 chars]ion'] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressSurface.test_EX_E12_callback_rows_in_the_c62_grammar passed
tdd: test_EX_E13_a_base_without_http_incomingmessage_exits_3_with_nothing_written — red: AssertionError: Tuples differ: (0, '#typings\texpress5 eb1166b4031de77de8[33607 chars]e\n') != (3, '') (observed with the bases= refusal, written in the E10 cycle, disabled; then restored, cp) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressSurface.test_EX_E13_a_base_without_http_incomingmessage_exits_3_with_nothing_written passed
tdd: test_EX_E14_majors_merged_with_since_and_removed_and_rebuilt_byte_identical — red: ModuleNotFoundError: No module named 'surface_express' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Merge.test_EX_E14_majors_merged_with_since_and_removed_and_rebuilt_byte_identical passed (property: rebuild equality, and equality from runs listing their rows reversed)
tdd: test_EX_E14_a_kind_bases_or_callback_that_differs_between_majors_refuses — red: AssertionError: Tuples differ: (0, '# Express API surface: 4.x and 5.x (@[1579 chars]r\n') != (3, 'unchanged\n') (observed with the merge refusal, written in the same cycle as the merge, disabled; then restored, cp) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Merge.test_EX_E14_a_kind_bases_or_callback_that_differs_between_majors_refuses passed
tdd: test_EX_E15c_headers_and_supplement_rows — red: ModuleNotFoundError: No module named 'surface_express' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Supplement.test_EX_E15c_headers_and_supplement_rows passed
tdd: test_EX_E15_a_supplement_hash_other_than_the_pinned_constant_refuses — red: AssertionError: Tuples differ: (0, '# Express API surface: 4.x and 5.x (@[1580 chars]r\n') != (3, 'unchanged\n') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Supplement.test_EX_E15_a_supplement_hash_other_than_the_pinned_constant_refuses passed
tdd: test_EX_E15b_a_supplement_id_off_the_grammar_or_a_typings_id_refuses — red: AssertionError: Tuples differ: (0, '# Express API surface: 4.x and 5.x (@[1648 chars]r\n') != (3, 'unchanged\n') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Supplement.test_EX_E15b_a_supplement_id_off_the_grammar_or_a_typings_id_refuses passed
tdd: test_EX_E15c_the_launcher_refuses_node_options_before_running_node — red: AssertionError: 'NODE_OPTIONS' not found in 'surface_express: node express4: no #typings first line\n' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Supplement.test_EX_E15c_the_launcher_refuses_node_options_before_running_node passed
tdd: test_EX_E27_callback_parser_round_trips_every_committed_row_and_refuses_bad_text — red: AttributeError: module 'common' has no attribute 'parse_callback' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_common.ExpressCallback passed (property: round trip over every committed callback= row of coverage/javascript-ext-express-api-surface.txt)
tdd: test_EX_E26_cross_surface_bases_absent_cyclic_or_relabelled_are_refused — red: AssertionError: 0 != 1 : [] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_validate.ExpressCrossSurface.test_EX_E26_cross_surface_bases_absent_cyclic_or_relabelled_are_refused passed
tdd: test_EX_E26b_parent_labels_come_from_the_node_map — red: AssertionError: 0 != 1 : [] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_validate.ExpressCrossSurface.test_EX_E26b_parent_labels_come_from_the_node_map passed
tdd: test_EX_E27_callback_rows_off_the_grammar_or_outside_both_surfaces_are_refused — red: AssertionError: 0 != 1 : ('callback=1+:2=$X,express.Response', []) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_validate.ExpressCrossSurface.test_EX_E27_callback_rows_off_the_grammar_or_outside_both_surfaces_are_refused passed
tdd: test_EX_E28_an_express_surface_sharing_an_id_with_the_node_surface_is_refused — red: AssertionError: False is not true : [] (first run: ValueError: …/surface.txt:17: no declared module for http.IncomingMessage, the test's surface lacked `# package http`; with it corrected, observed with the disjointness check, written in the same cycle as E26-E27, disabled; then restored, cp) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_validate.ExpressCrossSurface.test_EX_E28_an_express_surface_sharing_an_id_with_the_node_surface_is_refused passed
tdd: test_EX_E7_every_express_site_carries_its_shape_and_claimed_ranks_first — red: AssertionError: 4 != 5 : ['express.Application.get', 'call', 'src/inline.ts', '5'] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressShapes.test_EX_E7_every_express_site_carries_its_shape_and_claimed_ranks_first passed
tdd: test_EX_E14_only_the_listed_ids_may_differ_and_only_as_listed (C87) — red: AttributeError: module 'surface_express' has no attribute 'MERGED' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Merge.test_EX_E14_only_the_listed_ids_may_differ_and_only_as_listed passed
tdd: test_EX_E14_majors_merged_with_since_and_removed_and_rebuilt_byte_identical (C88: express.Application.del, express.Route) — red: AssertionError: 3 != 0 : surface_express: …/supplement.txt:6: not `<id>\t<kind>` with an id matching express(\.[A-Za-z_$][A-Za-z0-9_$]*)+: 'express.Application.del\tmethod\texpress@4.22.3/lib/applicati… — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Merge.test_EX_E14_majors_merged_with_since_and_removed_and_rebuilt_byte_identical passed
tdd: test_EX_E15_a_supplement_hash_other_than_the_pinned_constant_refuses (C88: per-file hashes, lib/application.js mismatch) — red: AttributeError: module 'surface_express' has no attribute 'SOURCES' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Supplement.test_EX_E15_a_supplement_hash_other_than_the_pinned_constant_refuses passed
tdd: test_EX_E15c_headers_and_supplement_rows (C88) — red: AssertionError: 3 != 0 : surface_express: …/supplement.txt:6: not `<id>\t<kind>` with an id matching express(\.[A-Za-z_$][A-Za-z0-9_$]*)+: 'express.Application.del\tmethod\texpress@4.22.3/lib/applicati… — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_surface_express.Supplement.test_EX_E15c_headers_and_supplement_rows passed

## Deviations

1. **The merge across majors (C87, the user's decision on this deviation).** 03's Rejects says an id whose facts differ between majors exits 3. On the pinned typings two ids differ:
   - `express.Application.router` is `router: string` in core 4.19.9 (no `type=`) and `router: Router` in 5.1.3 (`type=express.Router;callable`);
   - `express.Request.host` is `@deprecated` in 4.19.9 only.

   Per C87 the merge applies to exactly these two ids. They are listed with their expected per-major details in the constant `MERGED` in `build/surface_express.py`; there is no separate file. For them the builder takes the union of `returns=`, `type=`, `callable` and `constructible`, the `deprecated` column is the first major marking the id, and each is named on stderr (`facts merged: …`). Any other difference exits 3 with the surface unchanged, and so does a listed id whose runs no longer print its listed details. A different kind, `bases=`, `callback=` or `inherited` is refused as before. E14 tests the merge, the listed-only rule and the refusals.
2. `parse_detail`'s `VALUES` also gains `source`. 03 names `callback` only, but specifies `source=supplement` rows, which `Index` and validate must parse.
3. One existing test helper changed: `sites()` in `tests/tools/test_jsmap.py` now returns a site line's first four columns. Slice 1's E3 and E4 compared 4-tuples and failed on the 5-column Express site lines (`('http.IncomingMessage.url', 'read', 'src/handler.ts', '5') not found in {…, 'shape=typed'), …}`). No assertion changed.
4. E11's row reads "`express.Request class bases=http.IncomingMessage`". The row's kind is `interface`, which is what the typings declare. A `class` kind would also make the generator write `new Request()` forms (`Index.is_value`). The test asserts `interface` and `bases=http.IncomingMessage`; the witness checks only the `bases=`.
5. The callback arity rule, which 03 leaves to its three examples. A handler is a parameter type, or a union or rest-array element of one, that meets three conditions:
   - it is declared in a surface-owning package;
   - it is only callable (no property), so `Application`, which IRouterMatcher's `subApplication` takes, is none; before this rule it gave `get` a spurious `1:` run;
   - it has a parameter of an Express type.

   A handler signature of N parameters gives arity N. It also gives N − 1 when its last parameter is `express.NextFunction` (`(req, res) =>`), unless another handler gives N − 1 itself; this is how ErrorRequestHandler's 3-arity drop yields to RequestHandler's 3. Arities run from 2 to 5. Two handlers giving one arity different types refuse the run (exit 1); none does on the pinned typings. The rule reproduces 03's `get`, `use` and `param` rows exactly.
6. E27's "an index past the callable's parameters" is read as a callback type list longer than its arity (the grammar's parameter index). The surface carries no parameter count for the route callable itself. `parse_callback` refuses `1:2=express.Request,express.Response,express.NextFunction`.
7. `make surface-express` runs the builder under `env -u NODE_OPTIONS`, as js-map C27 has the Makefile clear the profile's `NODE_OPTIONS`. The launcher still refuses `NODE_OPTIONS`, `NODE_PATH`, `npm_config_*`, `NODE_TLS_REJECT_UNAUTHORIZED` and `NODE_EXTRA_CA_CERTS` set any other way (E15c), and exits 3 before node runs.
8. The oracle's Express set check moved into `checkExpressSet(files, realOf, ex)`, so that `surface --express` runs it too. The code is unchanged; E1 and E2 still pass.
9. With `BASE_SURFACE` set, `generate.py`'s existing line (`base = load_surface(lg.BASE_SURFACE) if … doc["surface"] != lg.BASE_SURFACE`) now loads the Node surface for any JavaScript map whose surface is another. No such map is committed (`make validate drift` exit 0), and slice 3 owns the generator.

## Limits

- C88's result: `app.del` and `express.Route` are surface items, from the supplement (`express.Application.del`, 4.x only; `express.Route`, both majors), each source file's hash pinned in `SOURCES`. No other name of `lib/application.js`, `lib/request.js` or `lib/response.js` was compared with the typings; the supplement reads only the files `SOURCES` lists.
- The 17 supplement names are getters that throw ("Most middleware … is no longer bundled with Express") in 4.x. They are names of `lib/express.js`, so they are items; classification decides them.
- Inherited rows exist only on owners whose own heritage names a Node type (`Request`, `Response`, `Application`). `express.Express` reaches Node through `Application`, and `Router` has no Node base. The oracle's nearest-row rule (C36) lands on `express.Application.*` for an `Express` receiver.
- A member core redeclares with two or more signatures stays an own row (the oracle's `redeclared` takes one declaration only). None exists on the pinned typings.
- `returns=` and `type=` name @types/node and Express classes and interfaces, not lib types (`Array`, `Date`), as in the Node surface.
- Shape tags:
  - `typed` is decided on parameters only; a variable annotated with an Express type is `other`;
  - an annotation that names the global `Express.Request` without an import is `other`, since the generator's typed forms need the import (C31);
  - a member reached through a property of a receiver (`req.app.get(…)`) is `other`;
  - a site line with several uses keeps the first tag of the precedence list.
- E10's member-of-the-global-`Express.Request` check runs on a copy of the tool package with one member added to core's global `Express.Request`. The pinned typings declare none there.
- The canned runs (E14–E15c) are hand-written; the real runs are exercised by `make surface-express` (witness steps 1 and 2) and the jsmap E10–E13 tests.

## Least confident 2

Least confident 2 (the `inline-route` test and the C62 grammar on `use`'s two runs and `param`'s 5-parameter handlers) held on the pinned typings and the shape fixture:
- `express.Application.use` and `express.IRouter.use` carry `0+:…|1+:…`, each with arities 2, 3 and 4.
- `express.Application.param` and `express.IRouter.param` carry `1:5=express.Request,express.Response,express.NextFunction,-,-`.
- `get` carries the single `1+` run 03 spells (E12).
- The shape fixture tags `inline-route` on `express.Router().get(…)` and on a maker-bound `app` (the second also annotated, the claimed tie broken by precedence), and `untyped-receiver` on an inferred parameter's route call (E7).

One correction was needed along the way, before any test went green: `Application`'s own call signature, reached through IRouterMatcher's `(path, subApplication: Application)` overload, first gave `get` a spurious `1:2=…/3=…` run. Handlers are now only-callable types (deviation 5).

- invariant: disjoint-surfaces — existing check: tests/tools/test_validate.py: test_EX_E28_an_express_surface_sharing_an_id_with_the_node_surface_is_refused (with witness step (3), the `comm` of the committed surfaces); limit: validate runs the check for a map whose surface is the Express surface, and no such map is committed until slice 4, so until then the committed surfaces are checked by the witness's `comm` only

## Reviews

- Direct witness (main agent): the slice 2 block, (1)–(8), was run in full after C87 and C88 (`scan-results/express-map/witness-2.log`, exit 0, 5,518 s).
  - The surface has 394 items, 19 from the supplement, and a rebuild is byte-identical. It shares 0 ids with the Node surface.
  - The shape fixture's output equals `expected.tsv`, and `make validate drift` exits 0.
  - `make js-test` passed both runs with no missing row. The regress diff is empty, and the invariant line is present once.
- code-review: VERDICT SHIP. The C87 behavioural subtests were seen to fail under mutation: an unlisted id that differs, and a listed id with changed facts. Five MINOR findings, none changing the committed surface, are carried:
  1. C87's "listed id in one major only" refusal (`surface_express.py:166`) is untested. Mutating it to `elif False:` left all tests green.
  2. `cross_surface` checks labels on entries only. An Express map that *excludes* an `inherited` row whose Node parent is mapped (js-map C34 (2)'s second half) is not refused. Design 03 names only entries. This matters from slice 4, when the Express map exists.
  3. `_CB_TYPE` admits a `/` inside a type (`fs/promises.X`), but `parse_callback` splits arities on `/`. Such a row is refused, with a misleading message. No committed row has one.
  4. E27's "index past the callable's parameters" is read as a parameter past the arity. `callback=9+:2=-,-` on a 2-parameter method parses and validates.
  5. `jsmap.js` `detail()` merges callback runs across the declarations of one id first-wins, with no conflict refusal. This is not reached on the pinned typings.
- security round 1: VERDICT PASS.
  - TEX9 covered: `SOURCES` pins the three source hashes, and the reader checks the id grammar, three columns per row and the typings collision. Probes were refused for a changed hash, odd ids, a 4th column, a missing source line and a duplicate row.
  - TEX12 covered: tags come from the closed `CLAIMED`/`SHAPES` sets through the checker's binding, and the earliest in precedence wins. A path holding a tab or control character is refused, and `src/x shape=typed.ts` kept its column and tag.
  - Two MINOR findings are carried:
    - The pinned hashes name the sources but do not tie each row to their contents. A forged `express.Request.evil` row passes unless typings also produce that id, so the committed supplement is reviewed by hand (C53).
    - A corpus-local `require` returning the express type gets the claimed `module` tag, but its binding already has the Express type.
- QA (sf-verification): VERDICT VERIFIED. Every acceptance row (E7, E10–E16, E26, E26b, E27, E28) and C87 and C88 are verified, and no gap blocks. QA's rulings:
  - Finding 4: non-blocking. C25 and C62 leave the position in a type list as the only index, and the route callable's parameter count is not in the surface. This reading (deviation 6) is put to the user in the presentation.
  - Finding 2: non-blocking for slice 2. It must be closed before slice 7 adds exclusions, because `check_entries` builds `Index(surface)` without the base, so js-map C34 (2)'s "parent mapped, subclass excluded" is not enforced across surfaces.
  - The stale line on the first run's log was fixed above.
