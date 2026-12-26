# Slice 3: the generator writes Express rules (handler, typed, chain, optional-chain, module and maker forms; ids under the map stem)

## Engineering

### What was built

- `build/generate.py`:
  - `rule_id(lang, lab, api, stem=None)`: the prefix is `stem` when given, else the language; the api's encoding is chosen by `lang` (js-map C62 for `javascript`), never by the stem (C45).
  - `build` passes `stem` for a JavaScript map whose surface is not the base surface (it loads `BASE_SURFACE` for it, as since slice 2), so the Express map's ids read `poi-javascript-ext-express-<role>-<facet>--…`. The Node map, the scratch maps of the existing tests (all over the Node surface) and every Go, Python and Java map keep the language (Deviation 1).
- `build/lang/javascript.py`, for Express ids only (module `express`; Node rules unchanged, C45):
  - Guards (C37): `module_regex` makes the Express module stand for both `express` and `express-serve-static-core`, spelled bare only. They are npm packages (`PACKAGES`), so no `node:` spelling, and fixtures write `'express'`, never `'node:express'` (`_quoted`). A maker's guard (`express()`, `Router()`) takes `express` alone (`module_regex(…, expand=False)` in `producer_patterns`, rework 4): `express-serve-static-core` exports types only.
  - No import and no var form (`_via`). A member by name in a file importing express is the unclaimed `untyped-receiver` shape (C33, C43).
  - Makers (C35, C42): `EXPRESS_MAKERS`, listed by hand from the typings as `EXPORT_EQUALS` is. They are the module's `export =` function `e(): core.Express`, which has no surface row (@types/express 4.17.25 `index.d.ts:19`, `:128`; 5.0.6 `:18`, `:122`), and `Router(options?): core.Router` (4.17.25 `:63`; 5.0.6 `:57`). `Index.makers` adds them, with a new producer kind `mcall`, the module object called (`$M(...)` under the namespace/default/require guard, `require($S)(...)`). `ctor_receivers` takes no property hop for an Express owner (`app.request.body` is the `other` shape).
  - `express_member_branches`, the whole rule body of an Express member past its module spellings. It has one branch per claimed head (`express_heads`) of a receiver of the member:
    - `typed`: `($X: T)` in each spelling (`$TQ.T` under a namespace, default or require binding; `T` under `import { T }`, which also takes `import type`; `$TY` under `import { T as $TY }`);
    - `inter`: `($X: T & $I)` and `($X: $I & T)`;
    - `maker`: the maker's value, bound (`$V = …`, until reassigned) or chained;
    - `handler`: `$V`, the handler parameter.

    Each branch matches the member on the head, or through one call of a method returning a receiver (`chain_owners`, from `returns=`): `$H.$CM(...).m(...)`, with `$CM` a regex of those method names. A property read on a plain typed head also takes `($X: T)?.m`. The chain and the optional read are alternatives inside a branch, not extra branches, so a chain costs no branch.
  - The handler form (C13, C25, C33), derived from the `callback=` rows through `common.parse_callback` (`Index.callbacks`). `handler_groups` groups the callables that hand a receiver of the member to a function literal by run position and (arity, parameter) pairs (`callback_pairs`).
    - A literal of n parameters with n not in the row takes the leading types of the next larger arity the row lists: `(req) => …` on `get`, and `param`'s `(req, res, next, id) => …` from its `1:5` run.
    - The route call is `R.$RM(<run position>, function (<exactly n parameters, $V at j>) { ... }, ...)`, with `$RM` a regex of the callable names.
    - R is a claimed receiver of the callable's owner (`route_receivers`): typed (`Router`, `Express`, `Application`, `IRouter`, `IRoute`, each spelling), a maker's value, bound or chained, and one call of a method *of another type* returning one on those (`app.route('/x')`). A method returning its own type (`app.set(…).get(…)`) is no route receiver; C33 names `.route(…)` only. The hop's metavariable is `$RC`, apart from the member chain's `$CM` (rework 1).
    - A route receiver takes the names of the callables whose owner it is claimed for, and only those. A Router takes IRouter's `use` at position 0, not IRoute's `get` (test `test_EX_E17_a_router_takes_no_handler_at_a_position_only_another_owner_has`).
  - Fixtures (`express_frames`, `_express_hits`). Each Express member gets one declaration per frame, after the imports:
    - TypeScript: an intersection in both orders and in all four written spellings, and the optional read;
    - both renders: handler lines on the route heads of every owner of each handler group (typed in TS; maker-bound, maker-chained and IRoute's `.route(…)` in both), every arity pair on the group's first head;
    - chain lines on a typed head, a maker head, and a handler head on each route head kind, `.route(…)` included (rework 1).

    Each written line carries the uses it holds (`ExUse`: member, forms, families, head type, chain method, optional, TS only). The entries of the role it is a point of come from the predicates the rules are built from (receivers, `via` families, chain owners), together with `name_hits`' module-spelling regexes. The plain typed declarations (`_t…`, `_u…`), the decoy and the maker bodies are synth's existing ones and apply unchanged.
- Fixtures under `tests/tools/fixtures/express-map/` (C78 (2)):
  - `generate/javascript-ext-express.yaml`, a fixture map on the committed Express surface: 9 entries, 10 labels. It is named for the stem, so its ids carry it, and its labels are fixture labels, not decisions;
  - `src/` hand fixtures: `unclaimed.{js,ts}` (E18), `modules.{js,ts}` (E21), `typed.ts` and `typed-only.ts` (E19), `optional.ts` (E22), `handlers.{js,ts}` (E17), `chain.{js,ts}` (E20).
- Tests (`test_EX_E<n>_…`, no docstring, C73):
  - `tests/tools/test_lang_javascript.py`: E17 (2), E18, E19, E20, E21, E22. Each generates the fixture map and scans the hand fixtures with `tools/scan.sh`'s flags and `--timeout 0` (the `scan()` helper), then compares every point (file, line, api) with a list written in the test. The lists hold every point of the files, the route calls' own included, each read by hand (rework 2).
  - `tests/tools/test_generate_javascript.py`: E24 (4).
    - Ids: stem prefix, none equal to a committed Node rule id, all 394 Express surface ids distinct under the stem.
    - The pattern text: every token is fixed form text, a part of a surface id, or one of the two guard modules. Only the metavariables the generator writes are stripped, a fixed list in the test (`$A<n> $H<n> $LA<n> $CM $F $GR $GV $GX $GY $I $M $ON $PA $PN $RC $RM $RT $RTY $S $TQ $TY $V $VY $X`). Any other `$`-initial token fails, and so does a quote outside the fixed quoting forms (`['"`]?`, `"..."`) or a quoted name holding a quote (rework 3).
    - A hostile fixture surface and map (`generate/hostile/`, members `express.Request.$EVIL` and `express.Request.a"b`) fail that property, each on its own token (rework 3).
    - The rules reload with 10 rules for 10 labels.
    - Every generated rule has a positive, and every generated fixture passes the engine's `--test` harness, as `tools/test-rules.sh` runs it.

### Sizes and cost, measured on the fixture map

Measured at the final code with `generate.build` into `scan-results/express-map/s3/gen`:
- branches per rule: `express.Request.body` 108, `express.Response.json` 108, `express.IRouter.get` 48, `express.IRoute.get` 57, `express.Application.get` 28;
- role files: source 25,334 lines for 3 rules, sink 4,548, entrypoint 3,023.

A property read is long because `not_assigned` repeats each branch's guard in its restore.

Two changes cut the size before the final code. Restricting the route-receiver hop to another type took `express.Request.body` from 189 branches to 111. Folding the chain into each head's branch, instead of adding chain branches, kept `Response` members from doubling.

Scan of verdaccio (its 278 regress files, `tools/scan.sh` flags, `--timeout 0`) with the 10 fixture rules, with js-map slice 25's whole Node scan of verdaccio (197.8 s) for comparison:
- final code: 8.69 s wall, 74.69 s user, 0 errors, 67 points, at load averages 6.21 / 11.32 / 11.76;
- first handler version (189 branches per `Request` member): 13.80 s wall, 94.16 s user, the same 67 points, at load 10.64 / 12.46 / 9.99.

On the fixture map's 10 rules the 67 points are `express.IRouter.get` 22, `express.Router` 13, `express.Request.body` 13, `express.Response.json` 7, `express.Application.get` 5, `express.json` 5, `express.Request.headers` 2. They were not read: no rule of this slice is committed, and slice 4's reads check covers the committed map's.

### Rework 1 (code-review FIX, security PASS with minors)

1. MAJOR: `$CM` was bound twice in one conjunction. `route_receivers` wrote the `.route(…)` hop as `{e}.$CM(...)` restricted to `route`, and `express_member_branches` wrote the member chain as `$V.$CM(...).m(...)` restricted to `status`, `set`, `cookie` and the rest. A chain inside a handler on a `.route(…)` receiver therefore never matched.
   - Fix: the hop's metavariable is `$RC`.
   - Red: `app.route('/x').get((req, res) => { res.status(200).json(1); })` and `(r: Router) => r.route('/z').post((req, res) => res.status(201).json(4))`, chain.ts lines 13 and 14 (chain.js line 13), had no `json` point.
   - The generated frames now write a chain on a handler head on every route head kind, `.route(…)` included (`_b.route(_x).all(function (_p0, _p1) { _p1.append(_x).json(_v); })`). With `$CM` put back, E24's generated-fixture check fails.
2. E17 and E20 assert every point of their files, the entrypoint points included, each read by hand.
3. E24's property strips only the generator's own metavariables, and refuses other `$` tokens and stray quotes.
4. The maker guards take `express` alone.
5. Two limits are recorded below; they are not fixed.

**The metavariable audit.** `scan-results/express-map/s3/audit/audit.py` builds the rule body (`matching`, default via) of each of the 367 Express ids of the committed surface whose kind is method, property, event, function, variable or class (an id with no use form is skipped). It expands every `pattern-either`, giving 6,904,576 conjunctions, and checks two things.
- **A metavariable constrained by two different `metavariable-regex` clauses in one conjunction:** 0 after the fix. With `$CM` put back on the hop it reports 264 conjunctions for each Response member, so the audit sees the defect class.
- **Two different `$S` import clauses in one conjunction:** 5,183,922 conjunctions, all in the 117 property-read ids, and every property read has them; the other 66 properties are callable, with no read. Each pair is two alternatives of one guard, for example `import $M from $S;` with `import * as $M from $S;`. The cause is that `not_assigned` repeats the branch's guard inside its restore while `_branch` also puts it outside, the shape every Node property rule has. Both copies are one guard, binding one `$M`, `$S` or `$PA`, so the conjunction is guard ∧ guard: it never forces two different clauses to share a binding. Not a defect.

Other metavariables bound twice by design are `$RT` (the route receiver in `$RT.$RM(…)` and in `_bound`'s `$RT = maker`) and `$V` (a maker's `_bound` and its use). Both are joins of one value. No branch holds two route receivers or two member heads.

## Witness

### Rerun after rework 1

The witness was run again after rework 1. It ran detached and one step at a time from `scan-results/express-map/long-3b.sh`, with its log `long-3b.log` and the files `generate-3b.log`, `validate-drift-3b.txt`, `diff-3b.txt`, `js-test-3b.txt` and `regress-3b.log`. `ls -d .git` printed `.git` before and after each step.

```
(1) make generate && make validate drift; echo "exit=$?"     -> exit=0 (generate 11:09.42, validate drift 11:10.05; 21:23:00 to 21:45:19)
    git status --porcelain -- rules tests/*/generated coverage | wc -l          -> 0
    git diff --exit-code $B -- rules tests/*/generated 'tests/javascript/poi-*' coverage ':!coverage/*express*'; echo "exit=$?"   -> exit=0
(2) make js-test                                              -> exit=0 (46:06.61; 21:45:19 to 22:31:26): Ran 261 tests in 2410.071s OK; Ran 144 tests in 356.199s OK (skipped=1)
    grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                  -> 2
    grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'   -> 0
    for r in $R; do … || echo "missing $r"; done              -> (nothing); 11 slice-3 tests print `… ok`
(3) bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt      -> exit=0 (22:25.36; 22:31:26 to 22:53:51)
    grep -c 'exit=0' /tmp/ex-regress-now.txt                  -> 4
    diff $X/regress-before.txt /tmp/ex-regress-now.txt        -> (nothing; diff exit 0); copy: scan-results/express-map/regress-now-3b.txt
(4) grep -cE "^- invariant: no-typings-text — (existing check: |KEEP: )" $X/slice-3.md   -> 1
```

The one skip is `test_name_that_is_not_utf8_is_refused` (APFS). Load averages were 3.27 / 3.78 / 5.98 at the start and 10.63 / 11.53 / 10.84 at the end.

### First run, before rework 1

The first run below was before rework 1, on the code the reviews read.

04-slices.md "Slice 3:", under `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`, `B=ba7f6617ac8c6aa61695daa65ce7730d01473717`.
- `make generate` ran in the foreground, logged to `scan-results/express-map/generate-3.log`.
- The rest ran detached and one at a time from `scan-results/express-map/long-3.sh`. Its log is `long-3.log`, with `validate-drift-3.txt`, `diff-3.txt`, `js-test-3.txt` and `regress-3.log` beside it.
- `ls -d .git` printed `.git` before and after each long run (lines `== (n) before/after` of `long-3.log`).

### (1) generate; nothing generated moved (E23)

```
make generate                                   -> exit=0 (15:33.77, 793.48 s user); `ls -d .git` before and after: .git
make validate drift; echo "exit=$?"             -> exit=0 (11:25.95, 18:09:13 to 18:20:39)
git status --porcelain -- rules tests/*/generated coverage | wc -l          -> 0
git diff --exit-code $B -- rules tests/*/generated 'tests/javascript/poi-*' coverage ':!coverage/*express*'; echo "exit=$?"   -> exit=0 (diff-3.txt empty)
```

The two commands of the block ran as two runs, `make generate` then `make validate drift`, with nothing between them.

### (2) The test run (C73), R="E17 E18 E19 E20 E21 E22 E24"

`make js-test`, exit=0, 47:52.53 (18:20:39 to 19:08:31): `Ran 260 tests in 2487.963s OK` and `Ran 144 tests in 384.185s OK (skipped=1)`.

```
grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                                    -> 2
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'     -> 0
for r in $R; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" … || echo "missing $r"; done   -> (nothing)
```

The 10 slice-3 tests each print `… ok`: E17 (2), E18, E19, E20, E21, E22, E24 (3). The one skip is `test_name_that_is_not_utf8_is_refused` (APFS), as in slices 1 and 2. The loop ran under bash.

### (3) The regress diff (C72)

```
bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt; echo "exit=$?"   -> exit=0 (23:53.89, 19:08:31 to 19:32:25)
grep -c 'exit=0' /tmp/ex-regress-now.txt                              -> 4
diff $X/regress-before.txt /tmp/ex-regress-now.txt                    -> (nothing; diff exit 0)
```

A copy of the output is `scan-results/express-map/regress-now-3.txt`. `uptime` read load averages of 6.02 / 5.01 / 4.85 before the run and 9.02 / 11.58 / 11.62 after it.

### (4) The invariant line

```
grep -cE "^- invariant: no-typings-text — (existing check: |KEEP: )" $X/slice-3.md   -> 1
(the KEEP loop prints nothing: the line is the fallback)
```

SMTC is unhealthy in this repository and its daemon was not started, so the invariant takes the C74 fallback (last line of this file).

## tdd lines

tdd: test_EX_E24_ids_carry_the_stem_and_rule_text_is_form_text_or_surface_ids — red: AssertionError: Lists differ: ['poi-javascript-entrypoint-http-handler--[540 chars]ers'] != [] (after the stem: AssertionError: 'node' not found in {…} : ('poi-javascript-ext-express-entrypoint-http-handler--express-IRouter-get', '^[\'"`]?(?:(?:node:)?(?:express))[\'"`]?$'), the guard took `node:express`) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_generate_javascript.ExpressRules.test_EX_E24_ids_carry_the_stem_and_rule_text_is_form_text_or_surface_ids passed (property: every token of every rule's pattern text over the fixture map)
tdd: test_EX_E24_no_two_express_surface_ids_give_one_rule_id — red: TypeError: rule_id() got an unexpected keyword argument 'stem' — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_generate_javascript.ExpressRules.test_EX_E24_no_two_express_surface_ids_give_one_rule_id passed (property: all 394 Express surface ids)
tdd: test_EX_E18_no_point_on_an_unclaimed_receiver — red: AssertionError: Lists differ: [('unclaimed.js', 6, 'express.Application.[959 chars]on')] != [] (22 points, the Node import form) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressUnclaimed.test_EX_E18_no_point_on_an_unclaimed_receiver passed
tdd: test_EX_E21_module_calls_and_members_of_made_apps_and_routers — red: AssertionError: Lists differ: [('mo[78 chars]js', 10, 'express.Router'), ('modules.js', 12,[234 chars]on')] != [('mo[78 chars]js', 9, 'express.Application.get'), ('modules.[592 chars]et')] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressModuleAndMakers.test_EX_E21_module_calls_and_members_of_made_apps_and_routers passed
tdd: test_EX_E19_points_on_each_member_use_of_an_annotated_parameter — red: AssertionError: Lists differ: [('ty[361 chars]s', 17, 'express.Request.body'), ('typed.ts', [24 chars]on')] != [('ty[361 chars]s', 14, 'express.Request.body'), ('typed.ts', [194 chars]on')] (no point on the intersection lines 14, 20, 21) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressTyped.test_EX_E19_points_on_each_member_use_of_an_annotated_parameter passed
tdd: test_EX_E22_an_optional_chain_read_on_a_typed_receiver_is_a_point — red: AssertionError: Lists differ: [('optional.ts', 7, 'express.Request.body')] != [('optional.ts', 5, 'express.Request.headers'), ('optional[213 chars]rs')] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressOptionalChain.test_EX_E22_an_optional_chain_read_on_a_typed_receiver_is_a_point passed
tdd: test_EX_E17_request_and_response_members_in_handlers_on_claimed_receivers — red: AssertionError: Lists differ: [] != [('handlers.js', 5, 'express.Request.body'[1282 chars]on')] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressHandlers.test_EX_E17_request_and_response_members_in_handlers_on_claimed_receivers passed
tdd: test_EX_E20_a_json_point_on_each_chain_with_a_claimed_head — red: AssertionError: Lists differ: [('chain.ts', 9, 'express.Response.json')] != [('chain.js', 4, 'express.Response.json'), ('chain[283 chars]on')] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressChains.test_EX_E20_a_json_point_on_each_chain_with_a_claimed_head passed (the Express member forms moved to one path, express_member_branches, in the same green; E17, E18, E19, E21, E22 rerun green after it)
tdd: test_EX_E17_a_router_takes_no_handler_at_a_position_only_another_owner_has — red: AssertionError: Lists differ: [('ha[65 chars]ess.Request.body'), ('handlers.js', 17, 'expre[135 chars]er')] != [('ha[65 chars]ess.Router'), ('handlers.ts', 17, 'express.IRo[45 chars]er')] (the fix was written first: red observed by restoring the names of every owner of the group on each receiver, then the fix put back with cp) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressHandlers passed
tdd: test_EX_E24_every_rule_has_a_positive_and_every_generated_fixture_passes — red: AssertionError: Tuples differ: (['01.js: No unit tests found. See https://[75 chars], []) != ([], []) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_generate_javascript.ExpressRules.test_EX_E24_every_rule_has_a_positive_and_every_generated_fixture_passes passed (two predictor mutations, `ts_only` ignored and chain uses dropped, each FAILED it, then restored with cp)
tdd: test_EX_E20_a_json_point_on_each_chain_with_a_claimed_head (rework 1, code-review MAJOR: `$CM` bound twice) — red: AssertionError: Lists differ: [('ch[84 chars]hain.ts', 4, 'express.Response.json'), ('chain[198 chars]on')] != [('ch[84 chars]hain.js', 13, 'express.Response.json'), ('chai[327 chars]on')] (no point on chain.js 13, chain.ts 13 and 14: a chain in a handler on a `.route(…)` receiver) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressChains passed (the route hop's metavariable renamed `$RC`; with it set back to `$CM`, scan-results/express-map/s3/audit/audit.py reports 264 colliding conjunctions per Response member and E24's generated-fixture check FAILED, now that the frames write a chain on a `.route(…)` handler head)
tdd: test_EX_E17_request_and_response_members_in_handlers_on_claimed_receivers and test_EX_E20_a_json_point_on_each_chain_with_a_claimed_head (rework 2, full point lists, the route calls' own points read by hand) — red: with Index.receivers ignoring other entries (IRouter.get then reaching `app`): AssertionError: Lists differ: [('ha[465 chars]ress.IRouter.get'), ('handlers.js', 11, 'expre[1772 chars]er')] != [('ha[465 chars]ress.Request.body'), ('handlers.js', 12, 'expr[1508 chars]er')] and AssertionError: Lists differ: [('ch[60 chars]ress.IRouter.get'), ('chain.js', 4, 'express.R[671 chars]on')] != [('ch[60 chars]ress.Response.json'), ('chain.js', 11, 'expres[591 chars]on')], which the api-filtered assertions did not see; mutation restored with cp — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressChains tests.tools.test_lang_javascript.ExpressHandlers passed
tdd: test_EX_E24_a_member_spelled_as_a_metavariable_or_holding_a_quote_fails_the_property (rework 3, security minor) — red: AssertionError: Items in the second set but not the first: 'poi-javascript-ext-express-source-http-request--express-Request-a_x22_b' 'poi-javascript-ext-express-source-http-request--express-Request-_DEVIL' (the property stripped every `$NAME` and split on quotes) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_generate_javascript.ExpressRules passed (only the generator's own metavariables are stripped, a fixed list; any other `$` token and any quote outside the fixed quoting forms or a quote-free quoted name fail; the hostile rules fail 42 times each, on `$EVIL` and on `quote`; the fixture map's rules still pass)
tdd: test_EX_E18_no_point_on_an_unclaimed_receiver and test_EX_E21_module_calls_and_members_of_made_apps_and_routers (rework 4, security minor: makers through express-serve-static-core) — red: AssertionError: Lists differ: [('unclaimed.js', 12, 'express.Application[143 chars]dy')] != [] (`import e from 'express-serve-static-core'; const x = e(); x.get('/s1', (req, res) => { req.body; })` gave Application.get and Request.body) and AssertionError: Lists differ: [('mo[382 chars]ress.IRouter.get'), ('modules.js', 18, 'expres[538 chars]er')] != [('mo[382 chars]ress.Router'), ('modules.ts', 7, 'express.json[364 chars]er')] (`R2()` from core made a Router) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_lang_javascript.ExpressUnclaimed tests.tools.test_lang_javascript.ExpressModuleAndMakers passed (maker guards from `express` alone; typed guards keep both modules; line 18's `express.Router` point is the function's own module spelling, which C37 lets take either module)

## Deviations

1. **Which maps carry their stem (C45).** C45 reads "a JavaScript map whose stem is not `javascript`". `build` keys on the map's surface instead: the stem is passed for a JavaScript map whose surface is not `BASE_SURFACE`. The existing tests generate scratch maps with other stems over the Node surface and assert language ids: T21 expects `poi-javascript-sink-process-exec--child__process-exec` from a map named `jone`. Keyed on the stem, those ids would change. The two readings agree on every committed map: the Node map is over `BASE_SURFACE` and the Express map is not.
2. **E24 found a guard defect before any Express form existed.** The first green of the stem cycle failed the token property on `node`: the Node-shaped guard regex took `node:express`, which no module spells. The fix, which makes Express guards bare-only and both-module (C37), landed in that cycle. So E19's `express-serve-static-core` lines already passed when E19 was written; its observed red was the intersection lines.
3. **"or the module" in 03's list of route receivers** is read as the module's makers chained (`express().get(…)`, `express.Router().get(…)`) and as the module spellings of module-level ids (`express.json()`). The surface has no route callable on the module object itself.
4. **Arity of a literal with fewer parameters.** The callback rows list arities 2–5. A literal of fewer parameters (`(req) => …`, `param`'s `(req, res, next, id) => …`) takes the leading types of the next larger listed arity (`callback_pairs`), since TypeScript accepts a function with fewer parameters for a handler type. 03 does not spell this out; it is derived from the rows, not hard-coded.
5. **Chain and route hop depth.** The member chain is one call deep: `res.status(200).json(x)` gets a point, and `res.status(200).set(a).json(x)` gets none (scanned with the fixture map's rules, scratchpad `limits/twocall.ts`: a point on the one-call line, none on the two-call line). A route receiver's hop is one call of a method of another type (`.route(…)`). A chain head is built by the same `express_heads`, so a handler head of a chain takes every route receiver, `.route(…)` included: `app.route('/x').get((req, res) => { res.status(200).json(1); })` gets a `json` point (E20, chain.{js,ts} line 13; chain.ts line 14 on a typed router's `.route(…)`).
6. **Fixtures are hand-scanned, not `ruleid:`-annotated, for E17–E22.** Each test compares the scan's full point list with a list in the test, as T23 and the js-map form tests do, so an over-match fails as well as a miss. The engine's `--test` harness runs on the generated fixtures (E24).
7. **The intersection variants are written for every Express type**, router types included (`($X: Router & $I).get(…)`), not only `Request`/`Response`. C31 names them for parameters annotated with an Express type, and this keeps one typed rule for every type.
8. **Maker guards take `express` alone (rework 4, a narrowing of C37).** C37 lets the typed and module guards accept `express` and `express-serve-static-core`. The `express()` and `Router()` maker guards (`producer_patterns`, the `mcall` form) now accept `express` only, because `express-serve-static-core` has no runtime export. Typed guards and the functions' own module spellings keep both modules. Code that runs loses no recall.

## Limits

- A three-member intersection (`Request & A & B`) gets no point (measured, Least confident 3 below). A union annotation is unclaimed by design (C43).
- The optional chain is only a read on a plain typed head. It is not taken on intersection, handler or maker heads, nor for calls (`res?.json(x)`).
- A chain of two calls (`res.status(200).set(a).json(x)`) gets no point (Deviation 5).
- `NextFunction` calls (`next(err)`) get no point: `express.NextFunction` is an interface with no member, and no form calls a handler parameter.
- A handler literal is matched by its parameter count. A rest parameter (`(...args) =>`) or a destructured parameter (`({ body }, res) =>`, C43 unclaimed) gets no point.
- The fixture frames write one maker of each kind (producer_texts' choice) and one typed spelling for route heads. The other maker spellings (`Router()` named, `$PA` renamed, `require('express').Router()`) are checked by the hand fixtures (E21) only.
- (a) Shadowing (JavaScript Known limit (e), carried to Express). A parameter or local named `express` or `Router` still counts as the import. Scanned with the fixture map's rules on security's inputs (scratchpad `limits/shadow.{js,ts}`, under `import express, { Router } from 'express'`), each line gave `Application.get` or `IRouter.get` and `Request.body` in both renders:
  - `function p1(express) { const a = express(); a.get('/p1', (req, res) => { req.body; }); }`;
  - a local `const express = () => other();`;
  - a local `function Router() { … }`, which also gave `express.Router`.
- (b) A handler parameter keeps its claim after reassignment. `app.get('/r', (req, res) => { res = other(); res.json(req.headers); })` gave `Response.json` and `Request.headers` (twice) in both renders (scratchpad `limits/reassign.{js,ts}`). A guard would add one `pattern-not-inside` to each branch of rules already 108 branches wide.
- A `Router()` named import from `express-serve-static-core` still gives `express.Router`'s own point (modules.{js,ts} line 18). It is the function's module spelling, whose guard C37 lets take either module. Since rework 4, the value it makes is no longer claimed.
- Rule size (Sizes above). Slice 4's C76 time watch measures the cost of the committed map's rules on the corpora.

## Least confident 3

Probe on the pinned engine (`../opengrep/bin/opengrep`, 1.30.0), before any code, in `scratchpad/lc3/` (rules `rules.yaml`, `rules2.yaml`, `rules3.yaml`; fixtures `a.ts`, `b.ts`, `c.ts`). `--timeout 0 --json`, 0 errors on each run.

Typed metavariables inside function-literal parameters of a route call (`r.get('/', (req: …, res) => { req.body; })`, with `import { Request } from 'express'`, `import * as express from 'express'`):

| annotation | `($Q: Request).body` | `($Q: Request & $I).body` or `($Q: $I & Request).body` | `($Q: $TQ.Request).params` |
|---|---|---|---|
| `Request<{ id: string }>` | match | — | — |
| `Request & { user: string }` | — | match | — |
| `express.Request<{}, any>` | — | — | match |
| `{ u: string } & Request<{ id: string }>` | — | match | — |
| `Request & A & B` | — | no match | — |

Handler-parameter forms (`pattern-inside` + `$V.body`), on 11 route-call lines:
- `function ($V, $H1) { ... }` matches arrows with block and expression bodies, function expressions, async arrows, typed parameters, and a handler after another argument (`r.get('/', h, (req, res) => …)`). It matches exactly two parameters: a three-parameter literal is no match.
- `($V, $H1) => $CB` matches expression-bodied arrows and function expressions, not block-bodied arrows. The first probe's 4-arity `use` and 1-arity rules missed for this reason.
- `($V) => { ... }` matches a one-parameter arrow of either body.

Result: the engine matches generic and two-member intersection annotations inside a route call's function literal, in either order, generic inside the intersection included, so no stop was needed. The handler form uses `function (…) { ... }` with an exact parameter count. A three-member intersection is a stated limit. E17 and E19 confirm both in the generated rules.

- invariant: no-typings-text — existing check: tests/tools/test_generate_javascript.py: test_EX_E24_ids_carry_the_stem_and_rule_text_is_form_text_or_surface_ids (limit: checked on the fixture map's rules, not on every map; the committed Express map's rules first exist in slice 4)

## Reviews

- Direct witness (main agent): run twice in full.
  - `scan-results/express-map/witness-3.log` was green before the rework: exit 0, 5,615 s.
  - `witness-3b.log` was green after rework 1: exit 0, 5,532 s. 0 generated files moved, `make js-test` OK on both runs (261 tests, and 144 with 1 skip) with no missing row, the regress diff empty, and the invariant line present once.
- code-review round 1: VERDICT FIX. One MAJOR finding: `$CM` was bound by both the `.route(…)` hop and the member chain in one conjunction, so a chain in a handler on a `.route(…)` receiver never matched. One MINOR: E17 and E20 filtered by api. It also found that E24's generated-fixture check shares predicates with the generator, so it is not independent. E17–E22's hand-written fixtures are the independent check.
- security round 1: VERDICT PASS.
  - TEX4 is covered: typings text reaches rule text only as integer positions or escaped surface ids.
  - An unrelated project object with `.get(path, handler)` gets no point.
  - Four MINOR findings, handled in rework 1 as follows:
    - E24 stripped every `$NAME`: fixed.
    - Makers accepted `express-serve-static-core`: fixed.
    - Shadowing of `express` or `Router`: recorded as limit (a).
    - A reassigned handler parameter keeps its claim: recorded as limit (b).
- Rework 1: the hop metavariable became `$RC`, E17 and E20 assert full point lists, and E24 strips only a fixed list of generator metavariables, with a hostile fixture. The makers now accept `express` only. `audit.py` finds 0 regex-conflicting conjunctions over 6,904,576.
- code-review round 2: VERDICT SHIP. All four findings are closed, each confirmed by a mutation that fails its test.
  - Renaming a generator metavariable fails E24 loudly.
  - The Node `module_regex` output is identical to HEAD's on all 60 Node modules and on 2,000 random combinations.
  - Residual: a surface member spelled exactly like a listed metavariable (`$V`) would pass E24. The surface has 0 `$` characters.
- QA (sf-verification): VERDICT VERIFIED. E17–E24, the empty regress diff and the invariant line are verified, and all 11 Express tests were rerun green on the current bytes. Rulings:
  - Deviation 1 is inside C45's outcome. Slice 4's overlay must use generate's surface criterion (`id_stem`) so that overlay ids match rule ids.
  - Deviation 4 is inside the promise: it is derived from the `callback=` rows and matches TypeScript's assignability.
  - The core `Router` spelling point is C37 as written, and no row is broken.
  - Non-blocking gaps:
    - (1) `build/lang/javascript.py`'s mtime is later than witness-3b.log's. The only edit after the witness was code-review round 2's mutation, restored with `cp`: that reviewer's sha256 at its start, taken after the witness ended, and QA's current sha256 are both `d6c5c7ca…aed`. Engineering made no edit after returning, before the witness started.
    - (2) The maker narrowing is now deviation 8.
    - (3) E24's generated fixtures share predicates with the generator; E17–E22 are the independent check.
