# Slices: Express framework map
## Clarifications and decisions
| ID | Class | Status | Owning Gate | Target Gate | Question or disposition | Selected value or policy | Decision source |
|---|---|---|---|---|---|---|---|
| C70 | user clarification | resolved | Gate 4 | none | How classification is split into slices | Four classification slices by object: `Request` (sources), `Response` (sinks and outputs), `Application`/`Router`/`route` (entrypoints and middleware), and the module functions plus every remaining id; each ends with the user confirming its judgement calls, as js-map C124 | user answer, Gate 4 grilling Q20 |
| C71 | user clarification | resolved | Gate 4 | none | What the feasibility report (tracer step 5, C27/C66) decides | A GO/STOP decision for the user before any classification: if either bar (C29, C43) looks out of reach on either corpus or on the 65 C9 rows, the report brings GO or STOP with the numbers, and a STOP replans before classifying, as js-map's feasibility rounds | user answer, Gate 4 grilling Q21 |
| C72 | current-Gate decision | resolved | Gate 4 | none | How "Go, Python, Java and the Node map's pm2 and verdaccio lines do not move" (E5, 03's first slice-1 invariant) is checked | Before slice 1's first product change, Engineering writes `docs/plans/express-map/evidence/regress-snapshot.sh OUT [--js-only]` and commits its output as `evidence/regress-before.txt`, taken on ba7f661's code (js-map slice 25). Without `--js-only` it first runs js-map's `docs/plans/js-map/evidence/regress-snapshot.sh` into OUT (Go, Python, Java: recipe stdout, exit lines, record and compose hashes, js-map C84). Then it writes the line `== node map` and runs `make regress-javascript` with `JS_CORPORA="pm2 verdaccio"`, `JS_CORPORA_javascript="pm2 verdaccio"` and `JS_CORPORA_javascript-ext-express=verdaccio` on the command line; it writes `regress-javascript exit=<code>` and, for pm2 then verdaccio, the `== <c>` line, the Node map's four recipe lines (`  javascript`, `    map      TOTAL …`, `    framework …`, `    +overlay TOTAL …`), the two floor lines, and `sha256 <hex> node-records:<c>` over the sorted records of `scan-results/js-map/regress/<c>/poi.jsonl` whose `rule` does not contain `javascript-ext-express`. The regress diff (empty `diff` against the baseline) runs in full in slices 1–5 and 11, and with `--js-only` against the baseline's part from `== node map` in slices 6–10 and 12. It exits 0 only when every recipe and hash step succeeded | current-Gate decision; js-map C84 precedent; 03 E5 |
| C73 | current-Gate decision | resolved | Gate 4 | none | How a witness proves its test rows ran | Every 03 test-plan row is a test method named `test_EX_E<N>[a-z]?_…` (a prefix no existing test uses), with no docstring, so `unittest -v` prints it on one line. `tests/tools/test_surface_express.py` (slice 2) and `tests/tools/test_crosscheck_express.py` (slice 11) join `JS_TEST_MODULES` in the slice that creates them. Slices 1–6 and 11 run `make js-test` (verbose, `JS_REQUIRED=1`), and every row the slice names prints `… ok`. Slice 4, which first adds rules, also runs `JS_REQUIRED=1 make check`; slices 7–10 and 12 name no rows and run `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` only (js-map C142). E5, E9 and E23 are witness blocks, not methods | current-Gate decision; js-map C85, C142 precedent |
| C74 | current-Gate decision | resolved | Gate 4 | none | Where 03's deferred invariants close | In the slice 03 names (slice 1: Node lines, pinned directory, no lock holds the closure, N − K + M; slice 2: disjoint surfaces; slice 3: no typings text in rule text; slice 4: one-to-one credit), as js-map C86: once the implementation returns, the main agent dispatches `sf-spec-authoring`; on `KEEP` it writes the spec and control roots and dispatches `sf-verify-cert verdict`; otherwise, and while SMTC stays unhealthy in this repository (its daemon is not started), slice-N.md holds `- invariant: <name> — existing check: <path>: <test name>` naming the E-row test (or the regress snapshot for the Node lines) and its limit (fixtures, not every code path) | current-Gate decision; js-map C86 precedent |
| C75 | current-Gate decision | resolved | Gate 4 | none | Which reviews each slice gets | Tool slices 1–5 and 11 get code-review and security (threat-model-1 and -2: TEX1, TEX2, TEX3, TEX5, TEX10, TEX11 and TEX15 slice 1; TEX9 and TEX12 slice 2; TEX4 slice 3; TEX6 and TEX12–TEX14 slice 4; TEX8 and TEX10 slice 5; TEX7 and TEX16 slice 11; amended by C79 (3)), security bounded to two rounds; slice 6 gets code-review. Classification slices 7–10 get QA plus an independent label review, a fresh `sf-code-review` that checks every new mapped entry's labels against `schema/roles.yaml` and samples exclusion reasons for truth, as js-map C125; security only when such a slice changes tool code. Every code-review packet carries the slice's tdd lines | current-Gate decision; js-map C125 precedent |
| C76 | current-Gate decision | resolved | Gate 4 | none | The recall and time watch through classification | Each slice whose witness runs `make regress-javascript` (4, 5, 7–10, 12; C80 (5)) records in slice-N.md: `- recall: <corpus> (map, +overlay, claimed) F/T P%` per Express-list corpus, `- c9: overlay F/65, claimed-map F/C`, and `- time: rule-test slowest <s> s, scan <corpus> <s> s …, regress <s> s`. A value over half its limit (rule-test pair 150 s of `RULE_TEST_SECONDS` 300; a scan or the growthbook oracle 900 s of 1,800) gets `- watch: <name> open — time …`; a deciding value under 90.0% from slice 7 on gets `- watch: <name> open — recall …`, expected while ids stay unreviewed. Slice 12's witness refuses an open watch with no `- watch: <name> closed — …` line, as js-map C128 (5), (6) | current-Gate decision; js-map C128 precedent |
| C77 | current-Gate decision | resolved | Gate 4 | none | The map committed in slice 4 (C27: only once the overlay and recall accept a second map) | A seed `maps/javascript-ext-express.yaml` with a few entries per claimed shape (C43), labelled per `schema/roles.yaml` and js-map precedent; every seed entry's reason or note holds `seed, provisional (C77)`, each is re-decided in its classification slice, and slice 12 counts 0 markers. The step-5 probe map (`evidence/probe-map.yaml`, C66) is separate and never generated into `rules/` | current-Gate decision; js-map C88 precedent |
| C78 | current-Gate decision | resolved | Gate 4 | none | Approved 03 statements this plan refines, recorded so the user approves them with Gate 4 | (1) Slice 1's oracle accepts `--express N` with only the Node surface: Express-pinned declarations are dependency declarations (C34) and no Express id is emitted; fixtures get Express ids from a committed fixture surface `tests/javascript/oracle/express/surface.txt` until slice 2. The Makefile passes `--express` from `corpus.py express` from slice 1 and the Express surface from slice 4. (2) Slice 3 tests the generator forms on a fixture map under `tests/tools/fixtures/express-map/`; the committed map, `rules/javascript-ext-express/` and `tests/javascript-ext-express/generated/` first land in slice 4. (3) `recall.py` prints `sites N, inherited K, other-map M, outside 0` on its own line, so the Node `TOTAL` lines stay byte-identical (E5). Under the Express map's `  javascript-ext-express` heading the regress also echoes `    claimed map-alone F/C (P%)` and, on verdaccio, `    c9 overlay F/65` and `    c9 claimed-map F/C`; it prints compose's by-origin lines as `  by-origin map <bucket> <n>` and `  by-origin +overlay <bucket> <n>`. (4) The C9 rows are extracted in slice 1, from the baseline run's verdaccio oracle TSV (js-map slice 25's code), before any product change; `evidence/c9-extract.py` is written first, and E34a moves to slice 1. (5) Slice 4's default Express list is `verdaccio`; slice 5 adds growthbook to both lists, so the list prints `verdaccio growthbook` from slice 5 (E44 and E45 per C79 (6)). E42b and E42c run in slice 1 on fixtures; E42 and E9b need growthbook and run in slice 5. (6) `make feasibility-express` prints, per Express corpus, `feasibility <c> claimed-shape share S/T (P%)`, `feasibility <c> probe claimed map-alone F/C (P%)` and `feasibility <c> +overlay F/T (P%)`, then `feasibility c9 overlay F/65`, `feasibility c9 claimed-map F/C`, and one `feasibility c9 remaining <id> <file>:<line> shape=<tag>` per row the overlay misses. (7) `evidence/class-groups.tsv` (slice 6) lists every Express surface id once as `<slice>` tab `<id>`, made by `evidence/class-groups.py` from C70's four groups: 7 `express.Request` and its members; 8 `express.Response` and its members; 9 `express.Application`, `express.Express`, `express.Router`, `express.IRouter*`, `express.IRoute*` and the handler types; 10 every other id. (8) `crosscheck-express.py` takes `--map`, `--surface`, `--rules-repo` and `--sha`, and prints `counts bound B unread U ambiguous A absent N` and `in-scope names the map cannot classify: N`. (9) C27 (4), growthbook's oracle heap and time, moves after the surface, generator and overlay work, to slice 5: the oracle's last change is slice 2's, so slice 5 measures the oracle that classification uses, and the measurement still precedes feasibility and every classification, the expensive part C27 protects; slices 1–4 change nothing growthbook's size affects except the oracle walks, which slice 1's verdaccio run exercises | current-Gate decision; refines 03 Makefile, recall, jsmap, test-plan sections |
| C79 | current-Gate decision | resolved | Gate 4 | none | Red Team on this plan (`evidence/red-team-5.md`, NEEDS REVISION, findings 1–6) | Adopted: (1) the slice 3 and 4 "nothing moved" diffs name only generated outputs and the hand rule fixtures (`rules`, `tests/*/generated`, `tests/javascript/poi-*`, `coverage` without its Express files), never the oracle fixtures slices 1–2 add. (2) Slice 1's witness runs `make js-deps` after the lock change, before the regress. (3) C75's security scope adds threat-model-1's TEX1, TEX2, TEX3, TEX5 and threat-model-2's TEX10 to slice 1, TEX6 to slice 4 and TEX7 to slice 11. (4) The reads check no longer takes its count from `compose --by-origin`: slice 1 step (0) saves the baseline's +overlay source-sink function keys as `evidence/source-sink-before.tsv` (corpus, `file:function_line`, function; 67 keys); from slice 4 a function needs a read when it is on pm2, verdaccio or growthbook and either is not in that file or has a point whose api starts `express.`; every read line is `- read: <corpus> <file>:<function_line> <function> — <verdict>`, and `comm` against the needed set prints 0 missing, in one scope for every slice. (5) Slice 12 scans its own file for open watches and runs `RULE_TEST_SECONDS=300`; the invariant check greps each C74 name: `node-lines`, `pinned-directory`, `no-closure-in-locks`, `site-counts` (slice 1), `disjoint-surfaces` (2), `no-typings-text` (3), `one-to-one-credit` (4). (6) E44 asserts the Express list equals the `corpus.yaml` corpora with an `express:` field and the Node list equals `pm2` followed by the Express list (C82 (2)) and E45 asserts the two surfaces and `--express` for every corpus of that list, so both run unchanged from slice 4; slice 5 no longer names them, and C78 (5)'s literal `verdaccio growthbook` becomes the slice 5 witness's printed list | red-team-5 findings 1–6; adopted; amends C72, C74, C75, C78 (5) |
| C80 | current-Gate decision | resolved | Gate 4 | none | Gate 4 QA round 1 (`gate-4-qa.md`, REVISE, G4Q-1 to G4Q-10) | Adopted: (1) lock checks split on tabs (`cut -f1`). (2) Slice 4's stem check greps `^- id: ` and requires a count above 0. (3) Every `git diff` in a witness compares `$B` with the working tree (`git diff $B -- …`), so uncommitted slice work is seen. (4) Slice 11 waits for the user's answer on slice 10's judgement calls, records it as a C-row and may apply a confirmed correction to the map. (5) C76's lines and watches are required in the slices whose witness runs `make regress-javascript` (4, 5, 7–10, 12), checked there by one shared C76 block; slice 5 also watches the growthbook oracle's seconds; slices 6 and 11 record none. (6) C78 (9) records the move of C27 (4). (7) The prerequisites name every program the witnesses run. (8) The C74 `KEEP` path is named: spec `.smtc/analyzers/ex-<name>.yaml`, controls `docs/plans/express-map/controls/{unsafe,safe}/<name>/`, checked by `sf-verify-cert verdict <absolute spec path> docs/plans/express-map/controls/` with a `verify-cert: <name> PASS` line; the fallback is the named E-row test, because SMTC is unhealthy in this repository. (9) Every `coverage.py --list` in a witness checks its exit status. (10) Slice 12's row names `RULE_TEST_SECONDS=300`, and its witness checks that total map-alone recall is printed on each Express corpus | gate-4-qa round 1; adopted; amends C74, C76, C78 |
| C81 | current-Gate decision | resolved | Gate 4 | none | Gate 4 QA round 2 (`gate-4-qa.md`, REVISE, G4Q-11 to G4Q-14) | Adopted: (1) slice 1 (0) counts the Node `TOTAL` lines only from `== node map` on. (2) Slice 4's "nothing moved" diff adds `coverage` without its Express files, and a `git status --porcelain` line over the same paths sees new untracked files. (3) Slice 7's prerequisites (reused by 8–10 and 12) add `shasum`; slice 5's name `tools/fetch-corpus.sh` in prose. (4) Success metric 2's lint-suppression floor is checked in slice 12: the regress prints the two floor lines per corpus, and slice-12.md records them as `- floor:` lines for verdaccio and growthbook | gate-4-qa round 2; adopted |
| C82 | current-Gate decision | resolved | Gate 4 | none | Gate 4 QA round 3 (`gate-4-qa.md`, REVISE, G4Q-15 to G4Q-18) | Adopted: (1) slice 11 checks the rules commit exists with `git rev-parse --verify '<sha>^{commit}'`. (2) E44 also asserts the Node list equals `pm2` followed by the Express list, and slice 5's witness counts three `  javascript` blocks in the regress. (3) Slice 2's witness runs `make validate drift`, since it is the first slice to change generator code. (4) The classification witness requires 0 entries marked `seed, provisional (C77)` among slice N's ids, so each seed entry is re-decided in its own slice; slice 12 then finds none to remove | gate-4-qa round 3; adopted; amends C77, C79 (6) |
| C83 | user clarification | resolved | Gate 4 | none | One more Gate 4 QA round after three REVISE verdicts (round limit) | Yes: QA round 4 on the C82 fixes | user answer, Gate 4 grilling Q22 |
| C84 | current-Gate decision | resolved | Gate 4 | none | Gate 4 QA round 4 (`gate-4-qa.md`, REVISE, G4Q-19: the C82 (4) seed check can miss a marker through YAML line wrapping, exclusions and locale sort order) | Adopted: (1) every witness block runs under `export LC_ALL=C`, so `sort` and `comm` agree with Python's ordering. (2) The seed check reads each entry and each exclusion as JSON (no line wrapping) and collects the `api` of marked entries and the `match` of marked exclusions. (3) Amends C77: a seed exclusion names one exact id, never a glob, and the check exits 1 on a marked glob | gate-4-qa round 4 G4Q-19; adopted; amends C77, C82 (4) |
| C85 | user clarification | resolved | Gate 4 | none | One more Gate 4 QA round after round 4's REVISE (round limit) | Yes: QA round 5 on the C84 fix | user answer, Gate 4 grilling Q23 |
| C86 | current-Gate decision | resolved | Gate 4 | none | Slice 1: core's own `declare global` block (in the pinned `express-serve-static-core`) — Node `declare-global` count or an `express-*` category? C63's first clause reads as `express-*`; its last clause and E5 require today's count | It stays a Node `declare-global` count: before the slice the same file was counted `declare-global` from verdaccio's deps copy, so moving it would change the Node TOTAL line that E5 holds byte-identical, and C63's "the Node categories count only what they count today" decides. Only the printed path changes (`<express5>/@types/express-serve-static-core/index.d.ts`), at the same line | code-review slice 1 (deviation (e)); reads C63 with E5 |
| C87 | user clarification | resolved | Gate 4 | none | Slice 2: Express ids whose facts differ between 4.x and 5.x on the pinned typings (`express.Application.router` `string` vs `Router`; `express.Request.host` deprecated in 4.x only), against 03's "facts differ between majors → exit 3" | Keep the merge (union of `returns=`/`type=`/`callable`/`constructible`; deprecated from the first major that marks it; each merged id named on stderr) only for a committed list of these 2 ids with their expected per-major facts; any other difference, or a listed id whose facts no longer match the list, still exits 3. A different kind, `bases=`, `callback=` or `inherited` is refused as before. Amends 03 `build/surface_express.py` Rejects | user answer, Gate 4 grilling Q24 |
| C88 | user clarification | resolved | Gate 4 | none | Slice 2: `app.del` (v4.22.3 `lib/application.js:529`) and `express.Route` (exported by both majors' `lib/express.js`) are declared in neither typing, so neither is a surface id under C3/C53 | Add both to the supplement: `express.Application.del` (since express4, removed express5) and `express.Route` (in both majors). The supplement records the sha256 of every source file it reads (v4.22.3 `lib/express.js` and `lib/application.js`, and the Express 5 `lib/express.js` for `express.Route`), each pinned as a constant in `surface_express.py` and refused on mismatch (C53's check extended per file). Amends C3, C28, C53 | user answer, Gate 4 grilling Q25 |
| C89 | user clarification | resolved | Gate 4 | none | Slice 5: growthbook's back-end imports its own files as `back-end/*` (its tsconfig `paths`) and the shared package by subpath (`shared/validators`). A paths file takes bare package names only (C23, C93), so the oracle left 7,486 `#unresolved` lines in 1,088 of 1,145 files (4,981 `back-end`, 2,496 `shared`) and found 24 `express.Request.body` sites; `req.body` appears in 243 files. The 7.77 s / 1.99 GB measurement was of that partial program | Extend slice 5: (1) a paths-file key may also be `<package name>/*`, mapped to a directory under `--root` written with a trailing `/*`; a specifier `<name>/<rest>` resolves to `<dir>/<rest>` by the oracle's source extensions and `index` files, never to a declaration file, and the resolved real path stays under `--root`. C61 (a) holds for the prefix: `*`, `@types/*` and an Express closure module (`express/*`) exit 2. (2) growthbook's paths file adds `back-end/*` → `packages/back-end/*` and `shared/*` → `packages/shared/src/*`. (3) Slice 5's files add `tools/oracle/javascript/jsmap.js` (prefix keys) and `tests/tools/test_jsdeps.py` (make-lock's tests); new row E9d: a fixture prefix key resolves a subpath import to its source file, and a prefix key outside `--root`, to a declaration file, or naming `express/*` or `@types/*` is refused. (4) The oracle, its time and max RSS, the regress, the C76 lines and the reads are taken again on the resolved program; growthbook's oracle TSV has 0 `#unresolved` lines for `back-end/` or `shared/`. Amends C23, C61 (a) | user answer, slice 5 grilling Q26 |
| C90 | user clarification | resolved | Gate 4 | none | Slice 5, C89 as written: 1,483 `back-end/` and `shared/` `#unresolved` lines remain, each naming a declaration file in the corpus (370 `back-end/types/*`, among them `api.d.ts`'s `ApiRequestLocals` behind every REST handler's `req`; 1,113 `packages/shared/types/*`, outside `shared/src`). `shared/validators.js` is `require("./dist/validators")` (no `dist/` in the clone) while `validators.d.ts` re-exports `./src/validators` | Amend C89 (1)–(3): a prefix key may resolve to a `.d.ts` file under `--root`, in TypeScript's order: `.ts`, `.tsx`, `.d.ts`, then the JS extensions, then `index` files. `shared/*` maps to `packages/shared/*`. E9d's declaration-file case becomes "resolves in that order", with a case where `.d.ts` wins over `.js`. Refusing `*`, `@types/*`, an Express closure module's prefix and a directory outside `--root` stays. Bare keys are unchanged. C89 (4)'s 0 `#unresolved` check stands | user answer, slice 5 grilling Q27 |
| C91 | user clarification | resolved | Gate 4 | none | Slice 5, C90: growthbook's scan exceeded `SCAN_SECONDS` (1,800 s). Measured (`evidence/slice-5.md`, `scan-results/express-map/c90-cost/`): both maps + both overlays 1,924.91 s and 19,080,380,416 bytes max RSS; the maps' rules alone 1,895.37 s; the overlays alone 102.15 s; points (a) = (b) + (c) exactly; load averages about 20–30 (the same maps' rules took 975.5 s in the whole pre-C89 scan at loads up to 16). Merging overlays or narrowing C44's scope cannot recover it | growthbook gets its own limit: `SCAN_SECONDS_growthbook ?= 3600` in the `Makefile`, used for growthbook's scan in `regress-javascript`; every other corpus keeps `SCAN_SECONDS` (1,800 s), so the Node pm2 and verdaccio lines stay byte-identical. C76's time watch for a scan is 50% of that corpus's limit (growthbook 1,800 s, the rest 900 s). From slice 5 the `- time:` line ends `, load <1>/<5>/<15>` (`uptime`'s load averages right after the regress). New row E44b: the regress passes growthbook's own limit to its scan and `SCAN_SECONDS` to the others. slice-5.md's Limits record the 19 GB peak. Amends C76 | user answer, slice 5 grilling Q28 |
| C92 | user clarification | resolved | Gate 4 | none | Slice 6 (C71): GO or STOP on the feasibility report (`evidence/feasibility-1.md`: claimed map-alone 99.2% / 99.9%, +overlay 98.1% / 99.0%, c9 overlay 61/65, c9 claimed-map 19/21 with no margin), and the class-group placements beyond C78 (7)'s literal list (slice-6.md Deviation 4) | GO: classification starts with slice 7. The class groups are accepted as committed in `evidence/class-groups.tsv`: `express.Route` and `express.NextFunction` in slice 9; `express.errorHandler`, `express.ILayer*` and `express.RouterOptions*` in slice 10. Slices 7 and 8 keep the six inherited C9 ids (`Request.url`, `.headers`, `.method`, `.event:data`, `Response.end`, `.setHeader`) mapped with their Node parents' labels, since C19's check does not cover an exclusion or a `differs:` label and the C9 claimed-map bar has no margin | user answer, slice 6 presentation ("Proceed") |
| C93 | user clarification | resolved | Gate 4 | none | Slice 7: `make check` fails E29 (`tests/tools/test_generate_javascript.py:282`, `81 != 19`). The test assumes one id per exclusion row, but slice 7's remainder glob `express.Request.*` (D18 (5), as the Node map's L1874) covers 63 inherited ids, and slices 8–10 will add globs too. The test file is outside row 7's files | E29 compares the coverage's `excluded` count with the count `build/coverage.py --list excluded` prints (as its loop already does for each state), not with the number of exclusion rows. Red: today's failure (`81 != 19`) on the committed map; green: the amended E29 passes on it. Row 7 adds `tests/tools/test_generate_javascript.py` (E29 only); slices 8–10 use it as amended | user answer, Q29 ("agree") |
| C94 | user clarification | resolved | Gate 4 | none | Slice 7 code-review MAJOR: C93's E29 form compares coverage's `excluded` count with `coverage.py --list excluded`, which the test's own loop already checks, so a glob that over-reaches or a first-match bug in `excluded_by` passes | Amends C93: E29 counts the excluded ids from the map and the surface without coverage.py (surface ids no entry maps and some exclusion's `match` covers, by `fnmatch.fnmatchcase`) and compares that with `s["excluded"]`. Red first with a mutated, over-reaching glob; green on the committed map. Still E29 only, in row 7's `tests/tools/test_generate_javascript.py` | user answer, Q30 ("agree") |
| C95 | user clarification | resolved | Gate 4 | none | Slice 7 (C70): confirm or change the twelve judgement calls in `evidence/slice-7.md` (`[!]` on 1 inherited members http-request only except the C92 ids, 2 content negotiation as a source, 3 `range` as a source, 8 `statusMessage` excluded), each with its stated cost; the open growthbook scan-time watch (1,986.4 s) left undecided | Confirmed: all twelve calls stand as classified, with no label change. No Express-forms cost fix is ordered before slice 8; the time watch stays open under C76 | user answer, slice 7 presentation ("confirm") |
| C96 | user clarification | resolved | Gate 4 | none | Slice 8 (C70): confirm or change the eleven judgement calls in `evidence/slice-8.md` (`[!]` on 1 `send` as html-render unlike gin/echo `String`, 2 `location` as sink/redirect, 5 `clearCookie` excluded with `cookie` as config/cookie), each with its stated cost; the open growthbook scan-time watch (2,028.5 s in the witness of record) left undecided | Confirmed: all eleven calls stand as classified, with no label change. No Express-forms cost fix is ordered before slice 9; the time watch stays open under C76 | user answer, slice 8 presentation ("confirm") |
| C97 | user clarification | resolved | Gate 4 | none | Slice 9 (C70): confirm or change the eleven judgement calls in `evidence/slice-9.md` (`[!]` on 1 every route verb entrypoint/http-handler, 2 `use` kept as an entrypoint against all three Go maps and D22, 3 handler types and `NextFunction` excluded since the generator has no signature form, 7 `set`/`enable`/`disable` as config/header), each with its stated cost; the handler-signature gap and the open growthbook scan-time watch (1,991.4 s in the witness of record) left undecided | Confirmed: all eleven calls stand as classified, with no label change. Call 2's departure from D22 is accepted for Express. No generator follow-up (handler signature form or Express-forms cost fix) is ordered before slice 10; the time watch stays open under C76 | user answer, slice 9 presentation ("confirm") |
| C98 | user clarification | resolved | Gate 4 | none | Slice 10 (C70): confirm or change the nine judgement calls in `evidence/slice-10.md` (`[!]` on 1 `json`/`urlencoded` as sink/deserialize against D22 and go.yaml's `ParseForm` exclusion, 3 `static` as sink/file-read with no entrypoint label unlike gin `Static`, 5 the option types' members excluded against the Go maps for lack of an options-literal form, 9 `ILayer.params`/`path` excluded), each with its stated cost; the options-literal generator form and the open growthbook scan-time watch (2,872.6 s in the witness of record, 80% of its limit, a 44% rise over slice 9 that nothing measured explains) left undecided | Confirmed: all nine calls stand as classified, with no label change. Call 1's departure from D22 and `ParseForm` is accepted for Express. No generator follow-up (options-literal key form, `RESERVED` spellings or Express-forms cost fix) is ordered before slice 11; the time watch stays open under C76, and slice 12 records `uptime` right after its regress | user answer, slice 10 presentation ("confirm") |
| C99 | user clarification | resolved | Gate 4 | none | Slice 11 security round 2 (C75: two rounds) returned FIX on four LOWs, each needing a tampered local `../opengrep` object store: `ls-tree` and `cat-file blob` output read in full before the entry and byte caps, so a tree bomb or a lying loose-object header passes `MAX_TOTAL`; wrong docstring and tdd-note wording on the lazy-fetch keys and the caps; raw repo bytes on stderr. The two-round cap makes such leftovers recorded limits, but the router refuses a FIX verdict | Fix all four test first (bounded git reads that stop at the cap and require `len(data) == size`, the corrected text, escaped stderr), then one third security round that only confirms those four fixes and opens no new search; the cap is exceeded once, for this slice only | user answer, slice 11 grilling Q31 |
| C100 | user clarification | resolved | Gate 4 | none | The user wants other languages covered too: start the next language now, beside slices 11–12, or after | Finish express-map first (slice 11, then slice 12); then open a new Software Factory plan for the next language, chosen in a separate question. No express-map scope changes | user answer, grilling Q32 |
| C101 | user clarification | resolved | Gate 4 | none | Which language the next plan maps (C100) | PHP: the superglobal sources and global-function sinks match by name, the function surface is enumerable from stubs, and PHPStan can serve as the oracle; C# after it. Opened as a new Software Factory plan once express-map completes | user answer, grilling Q33 |
| C102 | user clarification | resolved | Gate 4 | none | Slice 11: accept the cross-check result (`evidence/slice-11.md`: `in-scope names the map cannot classify: 0`; counts bound 22 unread 24 ambiguous 22 absent 6; the 28 hand dispositions in `crosscheck-names.md`, the 6 absent names being express-fileupload's `req.files` and five `$METHOD` regex artefacts; no map change) and its carried limits (the raw rule id on stderr, unverified trees, js-map's quadratic `NAMED_REQUIRE` bounded at about 20 min, `GIT_CONFIG_NOSYSTEM` untested) | Confirmed as written: no map change, no `!r` fix ordered before slice 12; the limits stay carried in slice-11.md | user answer, slice 11 presentation ("confirm") |
| C103 | user clarification | resolved | Gate 4 | none | Slice 12 (the plan's last): confirm judgement call 1, closing the `scan-growthbook` watch at 2,040.0 s in the witness of record (2,886.2 s in the own run; trend 1,986.4 / 2,028.5 / 1,991.4 / 2,872.6 s; cause not measured) of its 3,600 s limit (C91) with no cost fix, and accept the Express map as complete (`evidence/slice-12.md`) | Confirmed: the watch is closed with no cost fix ordered (the lever stays CLAUDE.md Next item 6 (a)); the Express map is complete (Phase 8). CLAUDE.md's "pending the user's confirmation" wording updated to cite this row. Next: PHP as a new plan (C100, C101); merging `express-map` to `main` is a separate decision | user answer, slice 12 presentation ("confirm") |
| C104 | user clarification | resolved | Gate 4 | none | Bring `express-map` into `main` before the PHP plan starts (C100, C101): `main` stood at js-map's end (ba7f661), 88 commits behind | Fast-forward `main` to `express-map` (no merge commit, as js-map landed) and push it to origin; then branch `php-map` from `main` for the new plan. `express-map` is kept as it is | user answer, grilling Q34 |

| Slice | Outcome | Dependencies | Exact files | Direct witness | Test prerequisites | Temporary artifacts | Reviews | Visible review triggers |
|---|---|---|---|---|---|---|---|---|
| 1 | Tracer bullet: one tool package resolves Express 4 and Express 5, each with its exact typing files. The oracle emits Express ids on a fixture and keeps Node ids for inherited members. verdaccio's lock no longer carries the closure, and its oracle runs with `--express 5`. Recall counts sites per map. The Node map's pm2 and verdaccio lines are byte-identical to js-map slice 25. Details: [Slice 1](#slice-1-interfaces) | js-map's oracle, tool package, locks, recall (main at ba7f661); network to registry.npmjs.org for `make js-tool` | `tools/oracle/javascript/package.json`, `tools/oracle/javascript/package-lock.json`, `tools/oracle/javascript/jsmap.js` (Express-pinned set, walks, `--express`, Express ids, counts, augmentation, fact owners, paths-file keys), `tests/javascript/oracle/express/` (new: fixture root, fixture Express surface, deps dir, canaries for E2, E6, E9c), `tests/tools/test_jsmap.py`, `tools/jsdeps.py`, `tools/oracle/javascript/deps/make-lock.py`, `tools/oracle/javascript/deps/verdaccio.lock`, `tests/tools/test_jsdeps.py`, `tools/corpus.py`, `corpus.yaml` (verdaccio `express: 5`), `tests/tools/test_corpus.py`, `tools/recall.py` (per-map filter and counts, typing headers, `#literal`/`#count` per map), `tests/tools/test_recall.py`, `Makefile` (oracle `--express`), `docs/plans/express-map/evidence/regress-snapshot.sh` (new), `docs/plans/express-map/evidence/regress-before.txt` (new), `docs/plans/express-map/evidence/c9-extract.py` (new), `docs/plans/express-map/evidence/c9-rows.tsv` (new), `docs/plans/express-map/evidence/source-sink-before.tsv` (new, C79 (4)), `docs/plans/express-map/evidence/slice-1.md` (new), `.smtc/analyzers/ex-*.yaml` and `docs/plans/express-map/controls/{unsafe,safe}/*/` (only for an invariant whose `sf-spec-authoring` result is `KEEP`, C74) | Run [Witness commands, slice 1](#witness-commands). (0) Before any product change, the baseline is saved with 4 exit lines and 2 `node-records` hashes, the C9 rows file holds 65 rows, and the baseline source-sink keys number 67. (1) `make js-tool` exits 0. (2) The oracle on `tests/javascript/oracle/express` exits 0 with `--express 4` and with `--express 5`; each TSV has one `#typings` line of its major and the 5 named ids. Today `--express` is refused. (3) `jsdeps.PINNED_CLOSURE` lists 10 names, no lock holds one, verdaccio's lock lost exactly 9 lines, and `make js-deps` refetches against it. (4) `corpus.py express verdaccio` prints 5 and pm2 exits 1. (5) The regress diff is empty (E5); verdaccio's regress TSV has a `#typings` express5 line, and each Node recall file has one counts line. (6) `make js-test` passes under C73 with the slice's rows. (7) slice-1.md holds the 4 named invariant lines (C74, C80 (8)): a `KEEP` is checked by `sf-verify-cert verdict` on `.smtc/analyzers/ex-<name>.yaml` against `docs/plans/express-map/controls/`; the fallback, while SMTC is unhealthy, is the named E-row test | `make`, `node`, `npm`, `jq`, `git`, `grep`, `sed`, `awk`, `sort`, `uniq`, `cut`, `wc`, `find`, `env`, `mktemp`, `mkdir`, `diff`, `cmp`, `cp`, `comm`, `head`, `tail`, `tr`, `ls`, `basename`, `time`, `tee`, `shasum`, `bash`, `go`, `python3`, `smtc` (only for an invariant kept as an analyzer spec, run by sf-verify-cert, C80 (8)); the repo's .venv Python; the .venv-oracle environment for regress-python; the pinned JDK for regress-java; the pinned engine at ../opengrep/bin/opengrep; corpus/ with the Go, Python, Java, pm2 and verdaccio corpora and their locked dependencies. No typechecker covers the Python or the plain JavaScript code | `scan-results/express-map/`, `scan-results/js-map/regress/` | code-review, security | Least confident 1 (the C34 walk list against E5); threat-model-1 TEX1, TEX2, TEX3, TEX5; threat-model-2 TEX10, TEX11, TEX15 |
| 2 | The Express surface exists for 4.x and 5.x merged: ids, inherited rows with `bases=` into the Node surface, `callback=` rows, the 4.x supplement, rebuilt byte-identical and sharing no id with the Node surface. The oracle tags every Express site with its shape; validate checks the cross-surface rules. Details: [Slice 2](#slice-2-interfaces) | slice 1 (tool package, Express-pinned set); `common.load_surface` (existing) | `tools/oracle/javascript/jsmap.js` (`surface --express`, callback rows, `shape=` column), `build/surface_express.py` (new), `coverage/express-4x-supplement.txt` (new), `coverage/javascript-ext-express-api-surface.txt` (new), `build/common.py` (`vkey`, `parse_callback`, `format_callback`), `schema/map.schema.json`, `build/lang/javascript.py` (`VALUES` `callback`, `BASE_SURFACE`, `Index(surface, base)` reader), `build/validate.py`, `Makefile` (`surface-express`, `JS_TEST_MODULES`), `tests/javascript/oracle/express/` (shape fixture with expected TSV, canned surface runs), `tests/tools/fixtures/express-map/` (new: fixture maps for validate), `tests/tools/test_jsmap.py`, `tests/tools/test_surface_express.py` (new), `tests/tools/test_common.py`, `tests/tools/test_validate.py`, `docs/plans/express-map/evidence/slice-2.md` (new), `.smtc/analyzers/ex-*.yaml` and `docs/plans/express-map/controls/{unsafe,safe}/*/` (only on `KEEP`, C74) | Run [Witness commands, slice 2](#witness-commands). (1) `make surface-express` exits 0; today there is no such target. The surface has no id twice, the 6 named ids, `express.Request`'s `bases=http.IncomingMessage`, `express.Application.get`'s callback row, and the 4 headers. (2) A second run is byte-identical. (3) The two surfaces share 0 ids. (4) The oracle on the shape fixture equals its expected TSV. (5) `make validate drift` exits 0. (6) `make js-test` passes under C73 with the slice's rows. (7) The regress diff is empty. (8) slice-2.md holds the `disjoint-surfaces` invariant line, `KEEP` or fallback as slice 1 (7) | as slice 1 | `scan-results/express-map/` | code-review, security | Least confident 2 (`inline-route` test and the C62 grammar on `use` and `param`); threat-model-2 TEX9, TEX12 |
| 3 | The generator writes Express rules from a fixture map: handler parameters on claimed receivers, typed, chain, module and maker forms, with ids carrying the map stem. The Node, Go, Python and Java generated files do not move. Details: [Slice 3](#slice-3-interfaces) | slice 2 (surface, `Index` reader, `parse_callback`); the pinned engine | `build/lang/javascript.py` (Express forms), `build/generate.py` (base surface, `rule_id` keyword `stem`), `tests/tools/fixtures/express-map/` (fixture map and hand fixtures), `tests/tools/test_lang_javascript.py`, `tests/tools/test_generate_javascript.py`, `docs/plans/express-map/evidence/slice-3.md` (new), `.smtc/analyzers/ex-*.yaml` and `docs/plans/express-map/controls/{unsafe,safe}/*/` (only on `KEEP`, C74) | Run [Witness commands, slice 3](#witness-commands). (1) `make generate` then `make validate drift` exit 0, and no generated file moved since ba7f661 (E23). (2) `make js-test` passes under C73 with the slice's rows; today no Express form exists. (3) The regress diff is empty. (4) slice-3.md holds the `no-typings-text` invariant line, `KEEP` or fallback as slice 1 (7) | as slice 1 | none | code-review, security | Least confident 3 (typed metavariables on generic and intersection parameters inside a route call); threat-model-2 TEX4 |
| 4 | A second JS map runs end to end on verdaccio: the seed Express map generates rules and fixtures that pass, the overlay and recall accept it, and the regress prints its TOTAL, claimed-shape and C9 lines, cross-map credit and by-origin counts. The Node lines stay byte-identical. Details: [Slice 4](#slice-4-interfaces) | slices 1–3; the pinned engine | `maps/javascript-ext-express.yaml` (new, seed, C77), `rules/javascript-ext-express/` (new, generated), `tests/javascript-ext-express/` (new: hand fixtures; `generated/` generated), `coverage/javascript-ext-express-coverage.json` (new, generated), `build/coverage.py`, `build/overlay_javascript.py`, `build/overlay.py` (only if the `rule_id` keyword needs it, C45), `tools/recall.py` (credit, `--c9`, claimed line, tag counts), `tools/compose.py` (`--by-origin`), `Makefile` (per-map lists, `JS_RULES`, `GO_RULES`, both surfaces, recall per map, `--c9`, skip line, by-origin, echoed lines), `tests/tools/test_recall.py`, `tests/tools/test_overlay_javascript.py`, `tests/tools/test_regress_javascript.py`, `tests/tools/test_feed.py`, `tests/tools/test_generate_javascript.py`, `docs/plans/express-map/evidence/slice-4.md` (new), `.smtc/analyzers/ex-*.yaml` and `docs/plans/express-map/controls/{unsafe,safe}/*/` (only on `KEEP`, C74) | Run [Witness commands, slice 4](#witness-commands). (1) `make generate` and `JS_REQUIRED=1 make check` exit 0 with `failed=0`. `rules/javascript-ext-express/` exists with every id under the stem, none of the other generated files moved, and the map holds seed markers; today there is no Express map. (2) `make js-test` passes under C73 with the slice's rows. (3) `make regress-javascript` exits 0 and prints one Express block, one claimed line, two C9 lines, 4 by-origin totals and no skip line; the C76 block passes. (4) Every function the C79 (4) reads check needs has a `- read:` line, and the C76 lines are present. (5) The regress diff is empty. (6) slice-4.md holds the `one-to-one-credit` invariant line, `KEEP` or fallback as slice 1 (7) | as slice 1 | `scan-results/js-map/regress/` | code-review, security | threat-model-1 TEX6; threat-model-2 TEX12–TEX14; C19 credit one to one |
| 5 | growthbook is pinned and its lock reviewed; its oracle runs under the limits with heap and time recorded, and with no site from `src/enterprise`. Both maps report on it, and the Node map's growthbook line is new and reported. Details: [Slice 5](#slice-5-interfaces) | slice 4; network to github.com and registry.npmjs.org | `corpus.yaml` (growthbook: C44 pin and scope, `express: 4`), `tools/oracle/javascript/deps/growthbook.lock` (new), `tools/oracle/javascript/paths/growthbook.json` (new), `tools/oracle/javascript/deps/make-lock.py` and `tools/jsdeps.py` (only if growthbook's pnpm v9 lock needs it, red first), `tools/oracle/javascript/jsmap.js` (paths-file prefix keys, C89), `Makefile` (growthbook in both lists), `tests/tools/test_corpus.py`, `tests/tools/test_jsmap.py`, `tests/tools/test_jsdeps.py` (C89), `tests/tools/test_regress_javascript.py`, `docs/plans/express-map/evidence/slice-5.md` (new) | Run [Witness commands, slice 5](#witness-commands). (1) growthbook verifies at its pin, `corpus.py express growthbook` prints 4, `make js-deps` exits 0, and its lock holds no closure name. Today there is no growthbook entry. (2) The oracle on growthbook exits 0 under `limit.py`; its seconds and max RSS are in slice-5.md, and it has 0 `src/enterprise` sites. (3) `make regress-javascript` exits 0 with a growthbook block, two Express blocks and 6 by-origin totals; the C76 block passes, and an oracle over 900 s has a watch. (4) Every function the C79 (4) reads check needs has a `- read:` line. (5) `make js-test` passes under C73 with the slice's rows. (6) The regress diff is empty, and slice-5.md has its lock review | as slice 1, plus `pnpm` only if make-lock's pnpm mode calls it; the repository's tools/fetch-corpus.sh and network to github.com for the growthbook clone | `scan-results/express-map/`, `scan-results/js-map/regress/` | code-review, security | Least confident 5 (oracle heap and time at 284k LOC); threat-model-2 TEX10; threat-model-1 TEX8 |
| 6 | Feasibility is known before any classification: per corpus, the claimed-shape share, the probe map's claimed map-alone score and the +overlay score; on the 65 rows, the overlay count and each remaining line with its shape. You decide GO or STOP (C71), and a STOP replans before classifying. Details: [Slice 6](#slice-6-interfaces) | slices 2, 4, 5 | `docs/plans/express-map/evidence/probe-map.yaml` (new), `Makefile` (`feasibility-express`), `tests/tools/test_regress_javascript.py` (E48), `docs/plans/express-map/evidence/feasibility-1.md` (new), `docs/plans/express-map/evidence/class-groups.py` (new), `docs/plans/express-map/evidence/class-groups.tsv` (new), `docs/plans/express-map/evidence/slice-6.md` (new) | Run [Witness commands, slice 6](#witness-commands). (1) `make feasibility-express` exits 0 and prints the C78 (6) lines: 2 of each per-corpus kind, the C9 overlay line, and one remaining line per missed row. Today there is no such target. (2) feasibility-1.md has one `verdict:` line. (3) `class-groups.tsv` is reproducible and lists every Express id once, in slices 7–10. (4) `make js-test` passes under C73 with E48. (5) The `--js-only` regress diff is empty | as slice 1 | `scan-results/express-map/feasibility/` | code-review | C71 GO/STOP; C38 the 8 remaining C9 lines |
| 7 | Every `express.Request` id is decided (sources); recall, time and C9 are recorded; you confirm the judgement calls. Details: [Slice 7](#slice-7-interfaces) | slice 6 GO; the user's answer on slice 6 | `maps/javascript-ext-express.yaml`, `rules/javascript-ext-express/`, `tests/javascript-ext-express/generated/`, `coverage/javascript-ext-express-coverage.json`, `docs/plans/express-map/04-slices.md` (only the C-row recording the previous slice's answer), `docs/plans/express-map/evidence/slice-7.md` (new), `tests/tools/test_generate_javascript.py` (E29 only, C93, red first); for a C76 recall or cost fix only, red first: `build/lang/javascript.py`, `tests/tools/test_lang_javascript.py`, `tests/javascript-ext-express/*` hand fixtures | Run [the classification witness](#witness-commands) with N=7. (1) 0 unreviewed among slice 7's ids, the decided count equals its row count in `class-groups.tsv`, and no slice 7 id keeps a seed marker; today all are unreviewed. (2) `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` exits 0 with no timeout. (3) The regress exits 0, and the C76 recall, C9 and time lines are present, with watches where due. (4) The headings `Judgement calls`, `source-sink hits read` and `Label review` are present, and the C79 (4) reads check prints 0 missing. (5) The `--js-only` regress diff is empty | `make`, `node`, `jq`, `git`, `grep`, `sed`, `awk`, `sort`, `uniq`, `comm`, `cut`, `wc`, `head`, `tail`, `tr`, `ls`, `basename`, `diff`, `cmp`, `cp`, `tee`, `time`, `env`, `mktemp`, `mkdir`, `shasum`, `bash`, `python3`; the repo's .venv Python; the pinned engine; corpus/pm2, corpus/verdaccio and corpus/growthbook with their locked dependencies | `scan-results/js-map/regress/` | qa, code-review | C70 sources; C75 label review; C76 watch |
| 8 | Every `express.Response` id is decided (sinks and outputs); recorded and confirmed as slice 7. Details: [Slice 8](#slice-8-interfaces) | slice 7 and the user's answer on it | as slice 7, with slice-8.md | The classification witness with N=8, as row 7 | as slice 7 | `scan-results/js-map/regress/` | qa, code-review | C70 sinks and outputs; C75; C76 |
| 9 | Every `Application`/`Express`/`Router`/route and handler-type id is decided (entrypoints and middleware); recorded and confirmed as slice 7. Details: [Slice 9](#slice-9-interfaces) | slice 8 and the user's answer on it | as slice 7, with slice-9.md | The classification witness with N=9, as row 7 | as slice 7 | `scan-results/js-map/regress/` | qa, code-review | C70 entrypoints and middleware; C75; C76 |
| 10 | Every remaining Express id is decided (module functions and the rest), so the map has 0 unreviewed; recorded and confirmed as slice 7. Details: [Slice 10](#slice-10-interfaces) | slice 9 and the user's answer on it | as slice 7, with slice-10.md | The classification witness with N=10, as row 7; also `coverage.py --list unreviewed` over the whole map prints 0 lines | as slice 7 | `scan-results/js-map/regress/` | qa, code-review | C70 the rest; C75; C76 |
| 11 | The bundled-rule cross-check reads the pinned Express rules and binds handler parameters by arity, and finds 0 in-scope names the map cannot classify, each leftover hand-disposed (C4 (4)). Details: [Slice 11](#slice-11-interfaces) | slice 10 and the user's answer on it; the bundled rules under ../opengrep/tests/semgrep-rules at f0a382de (read only) | `docs/plans/express-map/04-slices.md` (only the C-row recording the answer on slice 10), `docs/plans/express-map/evidence/crosscheck-express.py` (new), `tests/tools/test_crosscheck_express.py` (new), `Makefile` (`JS_TEST_MODULES`), `docs/plans/express-map/evidence/crosscheck-names.md` (new), `docs/plans/express-map/evidence/slice-11.md` (new); for a name the map cannot classify or a confirmed slice 10 correction: `maps/javascript-ext-express.yaml`, `rules/javascript-ext-express/`, `tests/javascript-ext-express/generated/`, `coverage/javascript-ext-express-coverage.json` | Run [Witness commands, slice 11](#witness-commands). (1) The rules repository is at the pinned SHA. (2) `crosscheck-express.py` exits 0 and prints one counts line and `in-scope names the map cannot classify: 0`; today there is no script. (3) Every ambiguous or absent name has a disposition. (4) `make js-test` passes under C73 with E46 and E47. (5) `make generate` and `make validate drift` exit 0, and the regress diff is empty | as slice 1 | `scan-results/express-map/` | code-review, security | threat-model-1 TEX7; threat-model-2 TEX16; C20 binding by arity |
| 12 | Done: every Express name decided, both bars met on verdaccio, growthbook and the 65 rows, every new source-sink function read, the cross-check 0, and the docs updated. Details: [Slice 12](#slice-12-interfaces) | slices 1–11 | `maps/javascript-ext-express.yaml` (only removing seed markers), `rules/javascript-ext-express/`, `tests/javascript-ext-express/generated/` and `coverage/javascript-ext-express-coverage.json` (regenerated), `docs/BASELINES.md`, `CLAUDE.md`, `docs/DECISIONS.md`, `docs/TOOLING.md`, `docs/plans/express-map/evidence/slice-12.md` (new) | Run [Witness commands, slice 12](#witness-commands). (1) 0 unreviewed (C4 (1)). (2) On each Express corpus, +overlay and claimed map-alone are each at least 90.0%, total map alone and the lint-suppression floor are printed (C29, C43, Success metric 2), and the C76 lines are present. (3) The C9 overlay is at least 59/65 and C9 claimed map-alone at least 90.0% (C9). (4) The C79 (4) reads check prints 0 missing (C4 (3)), and the cross-check's 0 is re-cited (C4 (4)). (5) There are 0 seed markers, 0 open watches and no skip line. (6) `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` exits 0 and the `--js-only` regress diff is empty. (7) The docs hold the Express section, D27, the tools and Phase 8 | as slice 7 | `scan-results/js-map/regress/` | qa, code-review | C4; C29; C43; C9 |

## Witness commands
Each block runs from the repository root under bash, starting with:
```bash
unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C   # C84 (1): one byte order for sort, comm and Python
X=docs/plans/express-map/evidence; PY=.venv/bin/python; NODE_BIN=$(sed -n 's/^NODE_BIN := //p' Makefile)
B=ba7f6617ac8c6aa61695daa65ce7730d01473717   # main at js-map slice 25, where express-map branched
```
`grep -c` exits 1 when it prints 0; the printed count is the check.

The regress diff (C72), in full for slices 1–5 and 11:
```bash
bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt; echo "exit=$?"   # exit=0
grep -c 'exit=0' /tmp/ex-regress-now.txt                              # prints 4
diff $X/regress-before.txt /tmp/ex-regress-now.txt                    # prints nothing
```
With `--js-only`, for slices 6–10 and 12:
```bash
bash $X/regress-snapshot.sh /tmp/ex-node-now.txt --js-only; echo "exit=$?"   # exit=0
diff <(sed -n '/^== node map$/,$p' $X/regress-before.txt) /tmp/ex-node-now.txt   # prints nothing
```

The test run (C73). Set `R` to the rows the slice names:
```bash
make js-test 2>&1 | tee /tmp/ex-test.txt; echo "exit=$?"                   # exit=0
grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/ex-test.txt                   # prints 2 (both runs)
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/ex-test.txt   # prints 0
for r in $R; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" /tmp/ex-test.txt || echo "missing $r"; done   # prints nothing
```

The invariant lines (C74, C79 (5)). Set `N` and `I` (the names the row gives):
```bash
for i in $I; do grep -cE "^- invariant: $i — (existing check: |KEEP: )" $X/slice-$N.md; done   # prints 1 per name
for i in $I; do grep -q "^- invariant: $i — KEEP: " $X/slice-$N.md || continue; test -f .smtc/analyzers/ex-$i.yaml && test -d docs/plans/express-map/controls/unsafe/$i && grep -c "^verify-cert: $i PASS$" $X/slice-$N.md; done   # prints 1 per KEEP name (sf-verify-cert verdict <absolute spec path> docs/plans/express-map/controls/)
```

The reads check (C79 (4)), for slices 4, 5, 7–10 and 12, after the slice's regress; set `S` to the slice's evidence file:
```bash
for c in pm2 verdaccio growthbook; do f=scan-results/js-map/regress/$c/source-sink-overlay.jsonl; [ -f "$f" ] || continue
  jq -r --arg c "$c" '[$c, "\(.file):\(.function_line)", .function, (if any(.points[]; .api | startswith("express.")) then "x" else "-" end)] | @tsv' "$f"; done | sort -u > /tmp/ex-ss.tsv
awk -F'\t' 'NR==FNR {old[$1"\t"$2"\t"$3]=1; next} $4=="x" || !(($1"\t"$2"\t"$3) in old) {print $1" "$2" "$3}' $X/source-sink-before.tsv /tmp/ex-ss.tsv | sort -u > /tmp/ex-need.txt
grep -c . /tmp/ex-need.txt                                                 # the functions to read (copied into the slice file)
sed -nE 's/^- read: ([a-z0-9-]+ [^ ]+:[0-9]+ .*) — .*/\1/p' "$S" | sort -u > /tmp/ex-read.txt
comm -23 /tmp/ex-need.txt /tmp/ex-read.txt | wc -l                          # prints 0 (none missing)
```

The C76 block (C80 (5)), for slices 4, 5, 7–10 and 12, after the slice's regress; set `S` to the slice's evidence file and `W` to the number of Express-list corpora (1 in slice 4, else 2):
```bash
grep -cE '^- recall: [a-z0-9-]+ (map|\+overlay|claimed) [0-9]+/[0-9]+ [0-9.]+%$' "$S"   # prints 3 times W
grep -cE '^- c9: overlay [0-9]+/65, claimed-map [0-9]+/[0-9]+$' "$S"       # prints 1
grep -cE '^- time: rule-test slowest [0-9.]+ s(, scan [a-z0-9-]+ [0-9.]+ s)+, regress [0-9.]+ s, load [0-9.]+/[0-9.]+/[0-9.]+$' "$S"   # prints 1 (C91: the load suffix)
slow=$(sed -nE 's/^- time: rule-test slowest ([0-9.]+) s, (.*), regress .*/\1 \2/p' "$S" | awk '{n=($1 > 150); for (i=2; i<=NF; i++) if ($i ~ /^[0-9.]+$/ && $i+0 > ($(i-1) == "growthbook" ? 1800 : 900)) n++; print n}')   # C91: 50% of each corpus's limit
[ "$slow" -eq 0 ] || [ "$(grep -cE '^- watch: [A-Za-z0-9-]+ open — time ' "$S")" -ge 1 ]; echo "time-watch=$?"   # time-watch=0
```
From slice 7, also the recall watch:
```bash
low=$(sed -nE 's/^- recall: [a-z0-9-]+ (\+overlay|claimed) ([0-9]+)\/([0-9]+) .*/\2 \3/p' "$S" | awk '$2 > 0 && $1/$2 < 0.9' | wc -l); echo "$low"
[ "$low" -eq 0 ] || [ "$(grep -cE '^- watch: [A-Za-z0-9-]+ open — recall ' "$S")" -ge "$low" ]; echo "recall-watch=$?"   # recall-watch=0
```
The rule-test slowest pair, for the `- time:` line (slices 4, 7–10, 12; in slice 5, which changes no rule, slice 4's value is carried):
```bash
OG=$(bash -c 'source tools/_common.sh; resolve_engine')
for r in rules/javascript-ext-express/*.yaml; do b=$(basename "$r" .yaml); for f in tests/javascript-ext-express/"$b".* tests/javascript-ext-express/generated/"$b"/*; do [ -f "$f" ] || continue; /usr/bin/time -p $PY tools/limit.py --seconds 300 -- "$OG" scan --test --timeout 0 --config "$r" "$f" > /dev/null 2> /tmp/ex-rt.txt || echo "pair failed: $f"; awk '/^real/ {print $2}' /tmp/ex-rt.txt; done; done | sort -n | tail -1   # the slowest pair's seconds
```

Slice 1:
```bash
# (0) before any product change (C72, C78 (4)): the baseline and the C9 rows, each written once and never overwritten; c9-extract.py, an evidence script, is written first
if [ ! -e $X/regress-before.txt ]; then
  bash $X/regress-snapshot.sh $X/regress-before.txt; echo "exit=$?"                                 # exit=0
  $PY $X/c9-extract.py scan-results/js-map/regress/verdaccio/oracle.tsv > $X/c9-rows.tsv; echo "exit=$?"   # exit=0
  for c in pm2 verdaccio; do jq -r --arg c "$c" '[$c, "\(.file):\(.function_line)", .function] | @tsv' scan-results/js-map/regress/$c/source-sink-overlay.jsonl; done | sort -u > $X/source-sink-before.tsv
fi
grep -c . $X/source-sink-before.tsv                                        # prints 67 (js-map slice 25's +overlay source-sink functions)
grep -c 'exit=0' $X/regress-before.txt                                     # prints 4
sed -n '/^== node map$/,$p' $X/regress-before.txt | grep -cE '^    (map      |\+overlay )TOTAL '   # prints 4 (the Node map on pm2 and verdaccio)
grep -cE '^sha256 [0-9a-f]+ node-records:(pm2|verdaccio)$' $X/regress-before.txt   # prints 2
grep -vc '^#' $X/c9-rows.tsv                                               # prints 65
grep -v '^#' $X/c9-rows.tsv | cut -f1 | sort | uniq -c                     # copied into slice-1.md; E34a pins the per-id counts
# (1) the tool package
make js-tool; echo "exit=$?"                                               # exit=0
# (2) the oracle on the Express fixture, both majors
F=tests/javascript/oracle/express; mkdir -p scan-results/express-map
find $F/src -type f | sed "s#^$F/##" | sort > scan-results/express-map/express.files
for m in 4 5; do
  env -i PATH="$NODE_BIN:/usr/bin:/bin" HOME="$(mktemp -d)" LANG=C.UTF-8 "$NODE_BIN/node" tools/oracle/javascript/jsmap.js oracle \
    --tool tools/oracle/javascript --surface coverage/javascript-api-surface.txt --surface $F/surface.txt --express $m \
    --root $F --files scan-results/express-map/express.files --deps $F/deps > scan-results/express-map/express$m.tsv; echo "exit=$?"   # exit=0
  grep -cE "^#typings.express$m " scan-results/express-map/express$m.tsv  # prints 1
  grep -v '^#' scan-results/express-map/express$m.tsv | cut -f1 | sort -u | grep -cxE 'express\.Request\.body|express\.Response\.json|express\.Application\.get|http\.IncomingMessage\.url|http\.ServerResponse\.end'   # prints 5
done
# (3) the closure is out of every lock
$PY -c 'import sys; sys.path.insert(0, "tools"); import jsdeps; print("\n".join(sorted(jsdeps.PINNED_CLOSURE)))' > /tmp/ex-closure.txt; grep -c . /tmp/ex-closure.txt   # prints 10
for l in tools/oracle/javascript/deps/*.lock; do cut -f1 "$l" | grep -cxFf /tmp/ex-closure.txt; done   # prints 0 per lock
git diff --numstat $B -- tools/oracle/javascript/deps/verdaccio.lock | cut -f1,2   # prints 0 and 9 (9 lines dropped, none added)
make js-deps; echo "exit=$?"                                               # exit=0 (refetched against the changed lock, C79 (2))
# (4) the corpus major
$PY tools/corpus.py express verdaccio                                      # prints 5
$PY tools/corpus.py express pm2; echo "exit=$?"                            # exit=1
# (5) the regress diff (see above), then
grep -cE '^#typings.express5 ' scan-results/js-map/regress/verdaccio/oracle.tsv   # prints 1
for c in pm2 verdaccio; do grep -cE '^sites [0-9]+, inherited 0, other-map 0, outside 0$' scan-results/js-map/regress/$c/javascript.recall-map.txt; done   # prints 1 twice
# (6) the test run with R="E1 E2 E3 E4 E5b E6 E8 E9c E30 E31 E34a E36 E37 E40 E41 E42b E42c"
# (7) the invariant lines with N=1, I="node-lines pinned-directory no-closure-in-locks site-counts"
```

Slice 2:
```bash
# (1) the Express surface
make surface-express; echo "exit=$?"                                       # exit=0
S=coverage/javascript-ext-express-api-surface.txt
grep -v '^#' $S | cut -f1 | sort | uniq -d | wc -l                         # prints 0
grep -v '^#' $S | cut -f1 | grep -cxE 'express\.Router|express\.Request\.body|express\.Application\.get|express\.query|express\.Request\.param|express\.Request\.url'   # prints 6
awk -F'\t' '$1=="express.Request" && /bases=http\.IncomingMessage/' $S | wc -l   # prints 1
awk -F'\t' '$1=="express.Application.get"' $S | grep -cF 'callback=1+:2=express.Request,express.Response/3=express.Request,express.Response,express.NextFunction/4=-,express.Request,express.Response,express.NextFunction'   # prints 1
for h in '# base: javascript-api-surface.txt ' '# typings: express4 ' '# typings: express5 ' '# package express express'; do grep -c "^$h" $S; done   # prints 1 four times
# (2) rebuilt byte-identical (E14)
cp $S /tmp/ex-surface.txt; make surface-express > /dev/null; cmp $S /tmp/ex-surface.txt; echo "exit=$?"   # exit=0
# (3) the surfaces are disjoint (C18)
comm -12 <(grep -v '^#' coverage/javascript-api-surface.txt | cut -f1 | sort -u) <(grep -v '^#' $S | cut -f1 | sort -u) | wc -l   # prints 0
# (4) the shape tags on the shape fixture, byte for byte
F=tests/javascript/oracle/express/shapes; mkdir -p scan-results/express-map
find $F/src -type f | sed "s#^$F/##" | sort > scan-results/express-map/shapes.files
env -i PATH="$NODE_BIN:/usr/bin:/bin" HOME="$(mktemp -d)" LANG=C.UTF-8 "$NODE_BIN/node" tools/oracle/javascript/jsmap.js oracle \
  --tool tools/oracle/javascript --surface coverage/javascript-api-surface.txt --surface $S --express 5 \
  --root $F --files scan-results/express-map/shapes.files --deps $F/deps > scan-results/express-map/shapes.tsv; echo "exit=$?"   # exit=0
diff $F/expected.tsv scan-results/express-map/shapes.tsv                   # prints nothing
# (5) validate and drift (the first generator-code change, C82 (3))
make validate drift; echo "exit=$?"                                        # exit=0
# (6) the test run with R="E7 E10 E11 E12 E13 E14 E15 E15b E15c E16 E26 E26b E27 E28"
# (7) the regress diff
# (8) the invariant lines with N=2, I="disjoint-surfaces"
```

Slice 3:
```bash
# (1) generate; nothing generated moved (E23)
make generate && make validate drift; echo "exit=$?"                       # exit=0
git status --porcelain -- rules tests/*/generated coverage | wc -l          # prints 0
git diff --exit-code $B -- rules tests/*/generated 'tests/javascript/poi-*' coverage ':!coverage/*express*'; echo "exit=$?"   # exit=0
# (2) the test run with R="E17 E18 E19 E20 E21 E22 E24"
# (3) the regress diff
# (4) the invariant lines with N=3, I="no-typings-text"
```

Slice 4:
```bash
# (1) the second map generates and checks
make generate && JS_REQUIRED=1 make check 2>&1 | tee /tmp/ex-check.txt; echo "exit=$?"   # exit=0
grep -c 'failed=0' /tmp/ex-check.txt                                       # prints 1
ls rules/javascript-ext-express/poi-*.yaml | wc -l                         # a number > 0
grep -h '^- id: ' rules/javascript-ext-express/*.yaml | grep -c .         # a number > 0
grep -h '^- id: ' rules/javascript-ext-express/*.yaml | grep -vc '^- id: poi-javascript-ext-express-'   # prints 0
git diff --exit-code $B -- rules/go rules/go-ext-* rules/python rules/java rules/javascript tests/go*/generated tests/python/generated tests/java/generated tests/javascript/generated 'tests/javascript/poi-*' coverage ':!coverage/*express*'; echo "exit=$?"   # exit=0
git status --porcelain -- rules/go rules/go-ext-* rules/python rules/java rules/javascript tests/go*/generated tests/python/generated tests/java/generated tests/javascript/generated 'tests/javascript/poi-*' coverage ':!coverage/*express*' | wc -l   # prints 0
grep -c 'seed, provisional (C77)' maps/javascript-ext-express.yaml        # a number > 0
# (2) the test run with R="E25 E29 E32 E33 E34 E35 E38 E38b E39 E43 E44 E45 E49"
# (3) the regress
make regress-javascript 2>&1 | tee /tmp/ex-regress.txt; echo "exit=$?"     # exit=0
grep -c '^  javascript-ext-express$' /tmp/ex-regress.txt                   # prints 1 (verdaccio)
grep -cE '^    claimed map-alone [0-9]+/[0-9]+ \([0-9.]+%\)$' /tmp/ex-regress.txt   # prints 1
grep -cE '^    c9 overlay [0-9]+/65$' /tmp/ex-regress.txt                  # prints 1
grep -cE '^    c9 claimed-map [0-9]+/[0-9]+$' /tmp/ex-regress.txt          # prints 1
grep -cE '^  by-origin (map|\+overlay) total [0-9]+$' /tmp/ex-regress.txt  # prints 4
grep -c 'skipped (empty corpus list)' /tmp/ex-regress.txt                  # prints 0
# (4) the evidence: the reads check and the C76 block, with S=$X/slice-4.md and W=1
# (5) the regress diff
# (6) the invariant lines with N=4, I="one-to-one-credit"
```

Slice 5:
```bash
# (1) growthbook pinned, its deps locked
tools/fetch-corpus.sh growthbook; $PY tools/corpus.py verify growthbook; echo "exit=$?"   # exit=0
$PY tools/corpus.py express growthbook                                     # prints 4
make js-deps; echo "exit=$?"                                               # exit=0
$PY -c 'import sys; sys.path.insert(0, "tools"); import jsdeps; print("\n".join(sorted(jsdeps.PINNED_CLOSURE)))' > /tmp/ex-closure.txt
cut -f1 tools/oracle/javascript/deps/growthbook.lock | grep -cxFf /tmp/ex-closure.txt   # prints 0
# (2) the oracle on growthbook, measured (E9, C27 (4)) and scoped (E9b)
d=scan-results/express-map/growthbook; mkdir -p $d
$PY tools/corpus.py files growthbook --refused $d/refused.tsv > $d/files; echo "exit=$?"   # exit=0
env -i PATH="$NODE_BIN:/usr/bin:/bin" HOME="$(mktemp -d)" LANG=C.UTF-8 /usr/bin/time -l "$PWD/$PY" tools/limit.py --mem-mb 8192 --seconds 1800 -- \
  "$NODE_BIN/node" --max-old-space-size=4096 --stack-size=4000 tools/oracle/javascript/jsmap.js oracle --tool tools/oracle/javascript \
  --surface coverage/javascript-api-surface.txt --surface coverage/javascript-ext-express-api-surface.txt --express 4 \
  --root corpus/growthbook --files $d/files --deps .js-deps/growthbook --paths tools/oracle/javascript/paths/growthbook.json \
  > $d/oracle.tsv 2> $d/time.txt; echo "exit=$?"                           # exit=0
grep -E 'real|maximum resident set size' $d/time.txt                       # copied into slice-5.md
grep -cE '^- oracle: growthbook [0-9.]+ s, [0-9]+ max RSS$' $X/slice-5.md  # prints 1
grep -c 'packages/back-end/src/enterprise/' $d/oracle.tsv                  # prints 0
grep -cE '^#unresolved	(back-end|shared)/' $d/oracle.tsv                  # prints 0 (C89)
# (3) the regress
make regress-javascript 2>&1 | tee /tmp/ex-regress.txt; echo "exit=$?"     # exit=0
grep -c '^== growthbook$' /tmp/ex-regress.txt                              # prints 1
grep -c '^  javascript-ext-express$' /tmp/ex-regress.txt                   # prints 2
grep -c '^  javascript$' /tmp/ex-regress.txt                               # prints 3 (the Node map on pm2, verdaccio and growthbook)
grep -cE '^    claimed map-alone [0-9]+/[0-9]+ \([0-9.]+%\)$' /tmp/ex-regress.txt   # prints 2
grep -cE '^  by-origin (map|\+overlay) total [0-9]+$' /tmp/ex-regress.txt  # prints 6
grep -c 'skipped (empty corpus list)' /tmp/ex-regress.txt                  # prints 0
make -pn regress-javascript 2>/dev/null | grep -cE '^SCAN_SECONDS_growthbook :?= 3600$'   # prints 1 (C91)
# (4) the reads check and the C76 block, with S=$X/slice-5.md and W=2 (every growthbook function is new); the oracle watch
o=$(sed -nE 's/^- oracle: growthbook ([0-9.]+) s, .*/\1/p' $X/slice-5.md); [ "$(awk -v o="$o" 'BEGIN {print (o > 900)}')" -eq 0 ] || grep -cE '^- watch: [A-Za-z0-9-]+ open — time ' $X/slice-5.md   # nothing, or a number > 0
make -pn regress-javascript 2>/dev/null | grep -E '^JS_CORPORA_javascript-ext-express :?= ' | head -1   # prints the list as `verdaccio growthbook` (C78 (5), C79 (6))
grep -cE '^- node: growthbook (map|\+overlay) [0-9]+/[0-9]+ [0-9.]+%$' $X/slice-5.md   # prints 2 (C26: reported, not compared)
grep -c '^### Lock review$' $X/slice-5.md                                  # prints 1
# (5) the test run with R="E9b E9d E42 E44b"
# (6) the regress diff
```

Slice 6:
```bash
# (1) the feasibility report (C66, C78 (6))
make feasibility-express 2>&1 | tee /tmp/ex-feas.txt; echo "exit=$?"       # exit=0
for k in 'claimed-shape share' 'probe claimed map-alone' '\+overlay'; do grep -cE "^feasibility (verdaccio|growthbook) $k [0-9]+/[0-9]+ \([0-9.]+%\)$" /tmp/ex-feas.txt; done   # prints 2 three times
f=$(sed -nE 's#^feasibility c9 overlay ([0-9]+)/65$#\1#p' /tmp/ex-feas.txt); echo "$f"   # a number (C32 measured 57)
grep -cE '^feasibility c9 remaining [^ ]+ [^ ]+:[0-9]+ shape=[a-z-]+$' /tmp/ex-feas.txt   # equals 65 minus the line above
# (2) the verdict for the user (C71)
grep -cE '^verdict: (GO|STOP)$' $X/feasibility-1.md                        # prints 1
# (3) the class groups (C70, C78 (7))
G=$X/class-groups.tsv
$PY $X/class-groups.py > /tmp/ex-groups.tsv; cmp /tmp/ex-groups.tsv $G; echo "exit=$?"   # exit=0
cut -f2 $G | sort | uniq -d | wc -l                                        # prints 0
diff <(cut -f2 $G | sort) <(grep -v '^#' coverage/javascript-ext-express-api-surface.txt | cut -f1 | sort -u)   # prints nothing
cut -f1 $G | sort -un | tr '\n' ' '                                        # prints 7 8 9 10
# (4) the test run with R="E48"
# (5) the --js-only regress diff
```

The classification witness for slices 7–10 (set `N`):
```bash
S=$X/slice-$N.md; G=$X/class-groups.tsv
mine() { awk -F'\t' -v n="$N" '$1==n {print $2}' $G | sort; }
ids() { local o; o=$($PY build/coverage.py maps/javascript-ext-express.yaml --list "$1") || { echo "coverage failed: $1" >&2; return 1; }; printf '%s\n' "$o" | cut -f1 | { grep . || true; } | sort; }
for k in unreviewed mapped excluded; do ids "$k" > /tmp/ex-ids-$k.txt; echo "$k exit=$?"; done   # exit=0 three times
want=$(mine | wc -l); echo "$want"                                         # a number > 0
# (1) the slice's ids decided
comm -12 /tmp/ex-ids-unreviewed.txt <(mine) | wc -l                       # prints 0
comm -12 <(sort /tmp/ex-ids-mapped.txt /tmp/ex-ids-excluded.txt) <(mine) | wc -l   # equals $want
$PY -c '
import json, sys, yaml
m = yaml.safe_load(open("maps/javascript-ext-express.yaml"))
mark = "seed, provisional (C77)"
ids = [e["api"] for e in m.get("entries") or [] if mark in json.dumps(e)]
for x in m.get("exclusions") or []:
    if mark in json.dumps(x):
        if "*" in x["match"]: sys.exit("seed exclusion is a glob: " + x["match"])
        ids.append(x["match"])
print("\n".join(ids))' | sort -u > /tmp/ex-seeds.txt; echo "exit=$?"   # exit=0 (C84 (2), (3))
comm -12 /tmp/ex-seeds.txt <(mine) | wc -l                                 # prints 0 (every seed entry of this slice re-decided, C82 (4))
# (2) the CI contract, and the slowest Express rule-test pair (C76)
make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check 2>&1 | tee /tmp/ex-check.txt; echo "exit=$?"   # exit=0
grep -c 'failed=0' /tmp/ex-check.txt                                       # prints 1
grep -c 'timed out' /tmp/ex-check.txt                                      # prints 0
# the rule-test slowest pair (see "The C76 block")
# (3) the regress and the C76 block with W=2, recall watch included
make regress-javascript 2>&1 | tee /tmp/ex-regress.txt; echo "exit=$?"     # exit=0
grep -c '^  javascript-ext-express$' /tmp/ex-regress.txt                   # prints 2
# (4) the evidence: headings, and the reads check
for h in 'Judgement calls' 'source-sink hits read' 'Label review'; do grep -c "^### $h\$" "$S"; done   # prints 1 three times
# (5) the --js-only regress diff
```
Slice 10 adds:
```bash
$PY build/coverage.py maps/javascript-ext-express.yaml --list unreviewed > /tmp/ex-unrev.txt; echo "exit=$?"   # exit=0
grep -c . /tmp/ex-unrev.txt                                                # prints 0
```

Slice 11:
```bash
# (1) the pinned rules
git -C ../opengrep/tests/semgrep-rules rev-parse --verify 'f0a382de1184139c5a356eb64ccd9bdfcc8ce526^{commit}'; echo "exit=$?"   # prints f0a382de1184139c5a356eb64ccd9bdfcc8ce526, then exit=0
# (2) the cross-check (C4 (4), C7, C20, C78 (8))
$PY $X/crosscheck-express.py --map maps/javascript-ext-express.yaml --surface coverage/javascript-ext-express-api-surface.txt \
  --rules-repo ../opengrep/tests/semgrep-rules --sha f0a382de1184139c5a356eb64ccd9bdfcc8ce526 | tee /tmp/ex-cc.txt; echo "exit=$?"   # exit=0
grep -cE '^counts bound [0-9]+ unread [0-9]+ ambiguous [0-9]+ absent [0-9]+$' /tmp/ex-cc.txt   # prints 1
grep -c '^in-scope names the map cannot classify: 0$' /tmp/ex-cc.txt       # prints 1
grep -c '^in-scope names the map cannot classify: 0$' $X/slice-11.md       # prints 1
# (3) every leftover disposed
sed -nE 's/^counts .* ambiguous ([0-9]+) absent ([0-9]+)$/\1 \2/p' /tmp/ex-cc.txt | awk '{print $1 + $2}'
grep -c '^- disposition: ' $X/crosscheck-names.md                          # equals the line above
# (4) the test run with R="E46 E47"
# (5) generate, validate, drift; the regress diff
make generate && make validate drift; echo "exit=$?"                       # exit=0
```

Slice 12:
```bash
S=$X/slice-12.md
# (1) C4 (1)
$PY build/coverage.py maps/javascript-ext-express.yaml --list unreviewed > /tmp/ex-unrev.txt; echo "exit=$?"   # exit=0
grep -c . /tmp/ex-unrev.txt                                                # prints 0
# (2) C29, C43: both bars on each Express corpus; 90.0% from found/sites
make regress-javascript 2>&1 | tee /tmp/ex-regress.txt; echo "exit=$?"     # exit=0
awk '/^  javascript-ext-express$/ {e=1; next} /^  [a-z]/ {e=0} e && /^    \+overlay TOTAL / {print}' /tmp/ex-regress.txt | sed -E 's/.*oracle sites ([0-9]+), found ([0-9]+).*/\2 \1/' | awk '$1/$2 >= 0.9' | wc -l   # prints 2
sed -nE 's#^    claimed map-alone ([0-9]+)/([0-9]+) .*#\1 \2#p' /tmp/ex-regress.txt | awk '$1/$2 >= 0.9' | wc -l   # prints 2
awk '/^  javascript-ext-express$/ {e=1; next} /^  [a-z]/ {e=0} e && /^    map      TOTAL / {print}' /tmp/ex-regress.txt | wc -l   # prints 2 (total map alone, reported beside the bars)
# the C76 block with S set above and W=2
grep -c 'skipped (empty corpus list)' /tmp/ex-regress.txt                  # prints 0
grep -c 'lines covered' /tmp/ex-regress.txt                                # prints 6 (the floor, two lines per corpus, reported beside the bars)
grep -cE '^- floor: (verdaccio|growthbook) security-directive (same|next)-line lines covered: ' "$S"   # prints 4
# (3) C9 on the 65 rows
sed -nE 's#^    c9 overlay ([0-9]+)/65$#\1#p' /tmp/ex-regress.txt | awk '$1 >= 59' | wc -l   # prints 1
sed -nE 's#^    c9 claimed-map ([0-9]+)/([0-9]+)$#\1 \2#p' /tmp/ex-regress.txt | awk '$2 > 0 && $1/$2 >= 0.9' | wc -l   # prints 1
# (4) C4 (3) and (4)
# the reads check, with this S
grep -c '^in-scope names the map cannot classify: 0$' "$S"                 # prints 1 (re-cited from slice 11)
# (5) seeds and watches
grep -c 'seed, provisional (C77)' maps/javascript-ext-express.yaml        # prints 0
E=$(ls $X/slice-[4-9].md $X/slice-1[01].md 2>/dev/null)
comm -23 <(grep -ohE '^- watch: [A-Za-z0-9-]+ open' $E $S | awk '{print $3}' | sort -u) <(grep -ohE '^- watch: [A-Za-z0-9-]+ closed' $E $S | awk '{print $3}' | sort -u) | wc -l   # prints 0
# (6) the CI contract; the --js-only regress diff
make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check 2>&1 | tee /tmp/ex-check.txt; echo "exit=$?"; grep -c 'failed=0' /tmp/ex-check.txt   # exit=0; prints 1
# (7) the docs
grep -c '^## Express' docs/BASELINES.md                                    # prints at least 1
grep -c '^## D27' docs/DECISIONS.md                                        # prints 1
for f in 'surface_express.py' 'recall.py --c9' 'compose.py source-sink --by-origin' 'feasibility-express'; do grep -c -- "$f" docs/TOOLING.md; done   # each prints at least 1
awk '/^## Current state/,/^### Known limits/' CLAUDE.md | grep -c 'Phase 8'  # prints at least 1
grep -cE '^- carried limit: express-map C[0-9]+' "$S"                      # a number > 0 (at least C29's alias and wrapper limit)
for r in $(grep -ohE '^- carried limit: express-map C[0-9]+' "$S" | awk '{print $NF}' | sort -u); do awk '/^### Known limits/,/^### Loose ends/' CLAUDE.md | grep -c "express-map $r"; done   # each prints at least 1
```

## Slice interface details
### Slice 1 interfaces
Uses: js-map's `jsmap.js oracle`, tool package, `jsdeps.py`, `make-lock.py`, `corpus.py`, `recall.py`; Node v26.7.0 and npm (installed).
Changes: the tool package gains both typing closures as npm aliases (C34, C40). `jsmap.js oracle` gets the Express-pinned set by real path (C14), set refusal (exit 4), `--express`, the walks treating Express-pinned declarations as dependencies (C34), Express ids where Express declares a member (C24), `#typings express<N>`, the `express-*` counts (C16, C55, C63), fact owners (C39), and the paths-file key refusal (C61 (a)). `jsdeps.PINNED_CLOSURE` and the alias names are refused in locks; `make-lock.py` drops them (C14, C48, C59). `corpus.express_major` and `corpus.py express` (C54, C68). `recall.py` gets the per-map filter and counts, the `#typings` per set, and `#literal`/`#count` per map (C18, C41, C49). The Makefile passes `--express` (C78 (1)). C72's snapshot, C78 (4)'s C9 rows.
Design: 03 "`tools/oracle/javascript/jsmap.js`", "`oracle`", "`tools/jsdeps.py`…", "`tools/corpus.py`…", "`tools/recall.py`"; C14–C16, C24, C34, C39–C41, C48, C49, C54, C55, C59, C61, C63, C65, C68.
Acceptance: E1, E2, E3, E4, E5 (the regress diff), E5b, E6, E8, E9c, E30, E31, E34a, E36, E37, E40, E41, E42b, E42c; 4 invariant lines (C74).
Temporary behavior: the fixture Express surface stands in for the real one until slice 2. The regress oracle gets no Express surface until slice 4, so no Express id reaches a corpus TSV yet (C78 (1)).

### Slice 2 interfaces
Uses: slice 1's tool package and Express-pinned set; `common.load_surface`.
Changes: `jsmap.js surface --express {4|5}` with callback rows (C25, C28, C62, C64, C67) and the `shape=` column (C30, C33, C35, C37, C56). `build/surface_express.py`, its supplement and its refusals (C46, C53, C61 (d)). `common.vkey` `expressN`, `parse_callback`, `format_callback` (C61 (c), C62). The schema's `as_of`. The reader parts of `build/lang/javascript.py` (`VALUES`, `BASE_SURFACE`, `Index(surface, base)`). `validate.py`'s cross-surface `bases=`, callback rows, disjoint surfaces and parent labels (C17–C19, C25, C67). `make surface-express`.
Design: 03 "`surface --express`", "`build/surface_express.py`", "`build/common.py`", "`schema/map.schema.json`", "`build/lang/javascript.py`", "`build/generate.py`, `build/validate.py`, `build/coverage.py`".
Acceptance: E7, E10, E11, E12, E13, E14, E15, E15b, E15c, E16, E26, E26b, E27, E28; the regress diff; 1 invariant line.
Temporary behavior: none.

### Slice 3 interfaces
Uses: slice 2's surface, `Index` reader and `parse_callback`; the generator's existing hooks.
Changes: Express forms in `build/lang/javascript.py`: handler parameters on claimed receivers from callback rows, typed forms with their import guards and intersections, chain, optional-chain, module and maker forms (C13, C25, C31, C33, C35, C37, C42). `generate.rule_id(lang, lab, api, stem=None)`, and the base surface loaded for a map whose surface is not `BASE_SURFACE` (C45).
Design: 03 "`build/lang/javascript.py`", "`build/generate.py`…"; C45.
Acceptance: E17, E18, E19, E20, E21, E22, E23 (witness block), E24 on the fixture map; the regress diff; 1 invariant line.
Temporary behavior: the forms are exercised on a fixture map only; the committed map arrives in slice 4 (C78 (2)).

### Slice 4 interfaces
Uses: slices 1–3; `feed.py`, `floor.py` (existing).
Changes: the seed map (C77) and its generated rules, fixtures and coverage. `overlay_javascript.build(…, *, base=None)` with stem ids (C39, C67, C69). `recall.py`: cross-map credit, `--c9`, the claimed line and tag counts (C19, C30, C36, C37, C56, C57, C65). `compose.py source-sink --by-origin` (C51, C66). The Makefile's per-map lists, `JS_RULES`, `GO_RULES`, both surfaces for the oracle, `--c9`, the skip line and the echoed lines (C26, C50, C58, C78 (3)).
Design: 03 "`build/overlay_javascript.py`", "`tools/recall.py`", "`tools/compose.py`", "`Makefile`", the call stack.
Acceptance: E25, E29, E32, E33, E34, E35, E38, E38b, E39, E43, E44, E45, E49; the regress diff; reads; 1 invariant line.
Temporary behavior: the Express list is `verdaccio` until slice 5 (C78 (5)); the seed entries are provisional until their classification slice (C77).

### Slice 5 interfaces
Uses: slice 4's lists and recipes; `make-lock.py`, `jsdeps.py`, `corpus.py`, `tools/fetch-corpus.sh`.
Changes: the growthbook entry (C44: pin, scope without `src/enterprise`, `express: 4`), its reviewed lock and paths file (C5, C21), growthbook added to both corpus lists (C26, C50), with its own scan limit `SCAN_SECONDS_growthbook` (C91); make-lock or jsdeps only if growthbook's lock needs it, red first; the oracle's paths-file prefix keys (C89).
Design: 03 "`tools/corpus.py`, `corpus.yaml`", "`Makefile`"; C5, C21, C26, C27 (4), C44.
Acceptance: E9 (witness block), E9b, E9d (C89), E42, E44b (C91); the lock review; reads; the regress diff.
Temporary behavior: none.

### Slice 6 interfaces
Uses: slices 2, 4, 5; `recall.py`, `overlay_javascript.py`, the generator.
Changes: `evidence/probe-map.yaml` and `make feasibility-express` with the C78 (6) lines (C27 (5), C38, C66); `evidence/class-groups.py` and `.tsv` (C70, C78 (7)).
Design: 03 "`Makefile`"; 02 C27; C38, C66, C70, C71.
Acceptance: E48; feasibility-1.md's `verdict:` line; the `--js-only` regress diff. The presentation asks you GO or STOP (C71), and your answer is a C-row before slice 7.
Temporary behavior: the probe map is evidence only and never generated into `rules/`.

### Slice 7 interfaces
Uses: slices 1–6; your GO on slice 6.
Changes: `maps/javascript-ext-express.yaml` decides every slice 7 id in `class-groups.tsv`; the generated rules, fixtures and coverage follow. No interface changes; C93 amends E29 in `tests/tools/test_generate_javascript.py` to count excluded ids, not exclusion rows; a C76 fix may change `build/lang/javascript.py`'s Express forms with a red-first test.
Design: 01 C4, C29, C43; `schema/roles.yaml`; D18, D22 and js-map's labelling precedent; C70, C75, C76.
Acceptance: the classification witness with N=7; the judgement calls you confirm; the label review; every new source-sink function read.
Temporary behavior: ids of later slices stay unreviewed until their slice.

### Slice 8 interfaces
As slice 7, for slice 8's ids (`express.Response`); uses your answer on slice 7.

### Slice 9 interfaces
As slice 7, for slice 9's ids (the app, router, route and handler types); uses your answer on slice 8.

### Slice 10 interfaces
As slice 7, for slice 10's ids (the rest); uses your answer on slice 9. Acceptance adds 0 unreviewed over the whole map.

### Slice 11 interfaces
Uses: slices 1–10 and your answer on slice 10's judgement calls; js-map's `crosscheck-javascript.py` and its `NoAliasLoader` (read, not changed); the bundled rules under ../opengrep/tests/semgrep-rules at f0a382de (read only, git blobs).
Changes: `evidence/crosscheck-express.py` (C7, C20, C47, C60, C78 (8)); a map change only for a name the map cannot classify or a correction you confirmed on slice 10.
Design: 03 "`docs/plans/express-map/evidence/crosscheck-express.py`"; C7, C20.
Acceptance: E46, E47; `in-scope names the map cannot classify: 0`; every leftover disposed; the regress diff.
Temporary behavior: none.

### Slice 12 interfaces
Uses: slices 1–11.
Changes: documentation (BASELINES, CLAUDE.md, DECISIONS D27, TOOLING) and the removal of seed markers.
Design: 01 C4, C9, C29, C43.
Acceptance: C4 (1)–(4) and C9 measured in slice-12.md under both bars.
Temporary behavior: none.
