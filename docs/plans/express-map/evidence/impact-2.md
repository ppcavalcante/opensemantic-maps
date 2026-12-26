# Impact analysis 2: the existing symbols the Express map changes (Gate 3)

sf-change-impact, 2026-10-22, branch express-map at a61db84. The design is `02-architecture.md` (Gate 2 approved).

**Tier: Manual.** The packet gave SMTC as UNHEALTHY, so no SMTC leg was run. The `callers`, `review blast-radius` and `review impact` legs are all `refused`, because the packet supplied the health verdict. The evidence comes from native read-only tools: `grep`, `sed` and Read on the files at a61db84, plus the `repo-view-*.md` grounding files in this directory. No make target, test or node/python process was run.

A text match can find a caller but cannot prove that nothing else calls a symbol, so every "no other caller" below is Manual.

## Verdict: WIDE

- The change reaches every language's regress path through the Makefile (`GO_RULES`) and every JS consumer of the oracle TSV (`recall.py`, the overlay builder and compose).
- It also reaches a reviewed artifact (`verdaccio.lock`) and five committed tests.
- The Node map's slice 25 TOTAL lines can move through **three** channels besides the oracle itself (§1 R1–R3), and `source-sink` on verdaccio can move as well (§3).

## 1. tools/recall.py: risk HIGH

The change replaces the closed-language exit with a per-map filter. It also adds the `sites N, inherited K, other-map M, outside 0` line with its check, the 0-site refusal per corpus list, cross-map credit through `js_hierarchy`, the claimed-shape line and the typing-set check.

**Callers**
- Makefile:443-444 (regress-javascript) and Makefile:281-282, 312 and 367 (Go, Python and Java recall). These share `main()`, so the Go, Python and Java paths depend on any change to the `closed` logic at :184.
- tests/tools/test_recall.py, which runs `RECALL` as a subprocess and imports `load_recall()` for `forms_for` (T40/T68).
- tests/tools/test_java_map.py:648.

**Where the code changes, and the traps in it**
- :184, :237-241 and :266-270 are the exit. For a JS map, an id must be classified three ways: in this surface, in the other map's surface (other-map), or in neither (still exit 3). `closed` is shared with Python and Java (`counted["not-in-surface"]`), so the JS branch must change and those must not.
- **R1, the `#literal` check at :204-217.** Line 211 refuses, with exit 2, any `#literal` whose id is not in **this** surface.
  - Once an Express entry has `skip_literal`, the shared TSV carries Express `#literal` lines, and the Node map's recall exits 2.
  - The Express map's recall exits 2 on the Node map's `#literal` lines; pm2 alone has 482 skipped literals.
  - The `#literal` lines need the same per-map filter as the sites.
- **R2, the `#count` categories at :47-49 and :218-222.**
  - A new oracle category (C16's `express-augment`, and C28's count for a site on a closure-only package) is refused as a malformed line (exit 2, pinned by T82 at :520-534) unless it joins `COUNTED_JS`.
  - If it joins `COUNTED_JS`, :265 prints **every** category, so `…=0` lands on the Node map's TOTAL lines. The slice 25 lines in BASELINES.md:737-738 are then no longer byte-identical, against C19, C24 and C27 (2).
  - Either the new categories print only on the Express lines, or C19's "byte-identical" must be read as "byte-identical up to the counted suffix". Gate 3 must fix which one before the tracer's check (2).
- **R3, the `#node`/`#typings` binding at :257-264.**
  - `binding` collects every `#typings` line and compares it with `surface_binding(doc["surface"])` exactly.
  - If C15's typing-set header is a second `#typings` line, the Node map exits 4. T58 at :485-503 pins "#node twice" as exit 4.
  - The typing-set echo needs its own tag, which must be in `tags` at :186-187. Otherwise unknown `#` tags are malformed, with exit 2.
- **`js_hierarchy` at :95-109.** It is used at :311 and :313-319 to widen alias groups, and line 108 keeps only ids `in surface`.
  - Cross-map credit (C19, C36) must **not** go through this alias widening. That widening is many-to-many and pools a whole group's sites into over-match (:349-351), while C19 asks for one point to one site.
  - It must therefore be a separate pass that runs only on the Express lines and the C9 line. That keeps the Node map's alias groups, and with them its rows, identical.
- **Points at :280-294** are keyed by `api`. Because the surfaces are disjoint (C18), an Express point never enters a Node group, so the Node rows do not move from points alone (see §3).
- **Recall prints nothing per corpus today.** The 0-site refusal (C18, C26) needs the corpus name or a flag from the Makefile, since recall cannot see `JS_CORPORA`.

**Tests that need updating or adding**
- test_recall.py T43 (:505-511) expects `child_process.nope`, an id in no surface, to exit 3. It stays valid if recall loads both surfaces and the id is still in neither.
- New tests: other-map counted, not fatal; the N − K + M check; a `#literal` or `#count` line of the other map; the typing-set tag; the 0-site refusal; one-to-one credit.
- T58 and T82 must keep passing unchanged. They are the R2 and R3 witnesses.
- The Python and Java branches (T27 at :266, :128 not-in-surface exit 3) must not move.

**Regress numbers:** they can move through R1–R3, and are byte-identical only if all three are handled.

## 2. build/overlay_javascript.py: risk MEDIUM

The change makes `--surface` take a base surface plus the map's own, and updates `load_entries` and `read_facts`.

**Callers**
- Makefile:429-433. It runs once per `JS_MAPS` entry with `--surface $(JS_SURFACE)`, the Node surface. Today the Express map gives `KeyError` at :167 (`surface[sid].member`), which is not a `Refused`, so the error is uncaught.
- docs/plans/js-map/evidence/feasibility-js.py:459 calls `ov.build(tsv, root, a.surface, "surface", built_ins)`, with the surface as the **third positional**. It is pinned by tests/tools/test_feasibility_javascript.py (expected lines :167-179). Keep the positional signature, and add the base surface as a keyword.
- tests/tools/test_overlay_javascript.py:76-80 passes a single `--surface SURFACE` (the Node surface, :24), and T93, T94, T95b and T95d depend on it. T95d (:360-392) passes a fixture `backstop/surface.txt`.

**Where the code changes**
- `build` at :193-194 loads **one** surface into `js.Index`. An Express inherited row's `bases=` into the Node surface needs the combined Index, or `receiver_forms` sees no ancestors.
- `Entries.__init__` at :160-167 keys by owner. `load_entries("surface")` at :182 must iterate the **own** surface only, or the Node overlay's rule set changes.
- `read_facts` at :66-88 checks no id against a surface, so Express owners in the `#fact` chains (C39) parse unchanged.
  - For the Node overlay, `select` (:169-175) skips owners it has no entry for, so an Express owner earlier in the chain changes nothing **if** the Node owners still follow it in the same order.
  - That is a jsmap.js `ownerChain` property (C39), not this file's, and is witnessed only by the Node +overlay line being byte-identical.
- `main` at :265-267 exits 1 on "no overlay rules". The Express map on pm2, or on any corpus without Express, fails the run unless the Makefile runs the Express overlay only on its own corpus list (C26).
- The rule id at :234 is `overlay-poi-javascript-…`. The ids cannot collide because the surfaces are disjoint, but `rule_id("javascript", …)` gives no map prefix. That is cosmetic, unless feed or compose are later asked to say which map produced a point.

**Tests:** the existing tests pass if the single-surface call keeps its meaning. New tests are needed for a base surface (an inherited Express row's forms), for an Express fact selecting through the base, and for `--entries <express map>` succeeding.

**Regress numbers:** the Node +overlay lines (pm2 98.4%, verdaccio 95.8%) can move only through the oracle's `#fact` text (C39). The TSV hash in the overlay header changes by construction, which is expected.

## 3. tools/feed.py: risk LOW (for feed); MEDIUM for `source-sink` downstream

Feed does not need the producing map.
- Records carry `labels.api` (:366-386), and recall can attribute a record to a map by its id's surface, because the surfaces are disjoint (C18, enforced by validate).
- The dedupe at :392-403 keys on `(file, line, end_line, api, role)`. An Express point and a Node point on the same line have different ids, so neither drops the other.
- Callers: Makefile:279, 310, 365 and 439; tools/compose.py:34 imports `JS_EXT` and `js_name`; tests/tools/test_feed.py, where T37 at :454 pins the Go, Python and Java records as byte-identical.

**What moves:**
- compose `source-sink` (Makefile:454-461) runs over the whole `poi.jsonl`, not per map.
- Express source points on verdaccio's handlers can join existing Node sinks. BASELINES.md:731 has `source-sink` at 1 / 1 on verdaccio, and that number **can move**.
- pm2 (65 / 66) should not, since pm2 has no Express and the rules are guarded by an `express` import.
- Report it per map or as a new number; it is not a Node regression. If per-map attribution is wanted, a `map` key in rule metadata is the place, not feed.

## 4. tools/corpus.py `Corpus` / `load`: risk LOW

The change adds a per-corpus Express major field.
- `Corpus` at :21 is a fixed namedtuple, and `load` at :36-72 silently ignores unknown keys, so a `major:` key in corpus.yaml has no effect until both are extended.
- Callers:
  - corpus.py `main` (Makefile:263 `CORPUS`, used at :300-301, 349-350 and 418-419);
  - tools/oracle/java/deps/make-lock.sh:43-44 (`corpus.load()`, by name);
  - tools/fetch-corpus.sh:8;
  - tests/tools/test_corpus.py:272 and :312, where T49 indexes `by_name[...][1:4]` positionally;
  - test_jsmap.py:912;
  - feasibility-js.py:191.
- Append the field **last**, with a default for corpora that lack it (every Go, Python and Java entry), and validate it only for `javascript` corpora that the Express map lists. Positional slices `[1:4]` then stay valid.
- Nothing exposes the field to the Makefile or jsmap.js today. Only the `verify` and `files` subcommands exist, so a new subcommand or flag is needed (C15: the major is never read from corpus files).

**Regress numbers:** no movement.

## 5. tools/jsdeps.py `TOOL_NAMES` and make-lock.py's converter: risk HIGH (the committed lock)

**Today's code**
- `TOOL_NAMES` (jsdeps.py:44) is read at :83 (`parse_lock`, a refusal) and at make-lock.py:97 (`Closure.lines`).
- make-lock.py's `DROP` (:39) is read at :71, where a dropped package's dependencies are not followed.
- `parse_lock` is reached by `check-lock`, `fetch` (:255), `verify` (:346) and digest; by Makefile:200-202 (`js-deps`) and Makefile:420 (`jsdeps verify` inside regress-javascript); and by test_regress_javascript.py:149.

**The committed verdaccio.lock holds 9 of the C14/C40 closure packages:**

| line | package |
|---:|---|
| 55 | `@types/body-parser` 1.19.6 |
| 56 | `@types/connect` 3.4.38 |
| 62 | `@types/express` 5.0.6 |
| 63 | `@types/express-serve-static-core` 5.1.3 |
| 67 | `@types/http-errors` 2.0.5 |
| 77 | `@types/qs` 6.15.1 |
| 78 | `@types/range-parser` 1.2.7 |
| 86 | `@types/send` 1.2.1 |
| 87 | `@types/serve-static` 2.2.0 |

`@types/mime` is not in it, and `express` 5.2.1 (line 182) is runtime JS and not in the closure. pm2.lock holds none.

**Consequences**
- When the refusal list gains the closure, `parse_lock` refuses verdaccio.lock at line 55.
  - `make js-deps` and every `make regress-javascript` then stop at Makefile:420 ("deps failed") before the oracle.
  - The lock must be regenerated (make-lock.py with the new `DROP`) or hand-edited down to 452 lines.
- **Review status:** the lock was reviewed in js-map slice 3, which has one table row per lock line (C89). The witness `grep -c '^| verdaccio |' slice-3.md` must equal the lock's line count (js-map 04-slices.md:238).
  - Removing 9 lines breaks that equality and makes the committed lock a different artifact.
  - It needs a recorded re-review in an Express slice: a 9-line removal diff, each removal printed by the converter as a `dropped:` note. Slice 3's table stays a record of the old lock.
  - If regenerated rather than hand-edited, the whole closure must be diffed. Dropping a package also stops following its dependencies (:71-73), so a package reached **only** through the closure would disappear too. That has to be checked; it should be none beyond the closure, because the closure is all `@types`.
- `.js-deps/verdaccio` must be refetched. Its tree, and so the regress digest, changes. That is expected, not drift.
- **Node regress numbers:** verdaccio's 67 framework sites and `#framework` marks come from those typings. Moving them from `.js-deps` into the tool package at the **same versions** (C34) is what keeps the Node lines byte-identical. Any version mismatch moves them. This is tracer check (2).
- **Two lists, two owners.** Today `DROP` (make-lock.py:39) and `TOOL_NAMES` (jsdeps.py:44) are separate.
  - C14 needs the closure in **both**: dropped by the converter, refused by the checker.
  - The closure list should have one owner (`jsdeps.py`), imported by make-lock.py, or the two lists can drift apart.
  - `TOOL_NAMES` also holds `jsmap-tool` and `types-node-*`, which make-lock.py **refuses** rather than drops (:97). The Express closure has to be dropped, not refused, so it cannot simply join `TOOL_NAMES`.
- **Tests:**
  - test_jsdeps.py T30 (:56-68, "a tool package alias" subtest) gains subtests for the closure names.
  - T34 (:450-506) pins `dropped: @types/node` and `typescript`, and the note text "(the oracle's pinned copy, C39)" at make-lock.py:87. It stays green if the format is kept; add an Express-closure drop case.
  - The pnpm converter path (growthbook is pnpm v9) needs the same drop test (:483-490 is the `@types/node` pnpm case).

## 6. docs/plans/js-map/evidence/crosscheck-javascript.py: risk LOW-MEDIUM

The change adds handler-parameter binding, rule reads through `git show`, and a module set from two surfaces.
- It is an evidence script, not run by the Makefile. Its callers are tests/tools/test_crosscheck_javascript.py (subprocess `SCRIPT`, :19, :68-69, :298 and :310) and js-map slices 24-25, whose "0 in-scope names" result is quoted in CLAUDE.md and BASELINES.
- Points of change:
  - root binding, `BIND_REQUIRE`/`BIND_IMPORT` :86-87 and `rule_names` :336-392;
  - rule reading, `js_rules` :129-169 (`yaml.load(..., NoAliasLoader)` :145, working-tree `rglob`);
  - the module set, `Resolver(surface, surface_header(a.surface)[1])` :407.
- **Pinned behaviour:** T51 at :146-169 asserts `absent\texpress\t…\tno surface module` against the Node surface.
  - If the two-surface module set becomes the default, that line changes. Add the second surface as an opt-in (`--base-surface`), or write an Express copy of the script (02-architecture leaves this open).
  - Run with the Node surface only, the slice 24/25 result must stay 0.
- C20's `git show f0a382de:<path>` means the script reads the `../opengrep` checkout's git object store. The existing T51 tests use temp rule directories (:278-298, :416-427). A git-backed mode needs its own fixture repo, and the working-tree mode must stay for T51.

**Regress numbers:** none.

## 7. Makefile: risk HIGH (Go leak, regress wiring)

**`GO_RULES` (:242)** is `$(filter-out rules/javascript,$(wildcard rules/*))`.
- `rules/javascript-ext-express` would be scanned on every Go corpus (Makefile:277). Express points would then land in Go `poi.jsonl` files and in Go `compose source-sink` (:285-286).
- The change must exclude the new directory, for example `filter-out rules/javascript rules/javascript-ext-%`.
- T47 (test_regress_javascript.py:58-66) does **not** catch the leak today, because `RULE_DIRS` (:16) lacks the directory.

**`JS_MAPS` (:28)** greps `^lang: javascript$`, so a `lang: javascript` Express map joins automatically.
- The overlay loop at :429-433 then sends it the Node `--surface`, which raises `KeyError` (§2).
- The recall loop at :442-450 then hits exit 3 on the first Node id (§1).
- Both loops need the per-map corpus lists of C26. A Make-side list per map (e.g. `JS_CORPORA_<map>`), overridable by tests, keeps the fixture tests on the Node map only.

**The remaining variables and loops**
- `JS_RULES` (:394) gains `rules/javascript-ext-express`. The scan at :435 also globs `"$$d"/*.overlay.yaml`, which picks up each map's overlay. That is right, as long as an Express overlay is written only for its own corpora.
- `JS_CORPORA` (:393) gains `growthbook`. Test overrides (test_regress_javascript.py:172) keep working.
- `js-deps` (:199) hard-codes `for c in pm2 verdaccio`. It must become `$(JS_CORPORA)`, or growthbook's lock is never fetched and regress stops at :420.
- **Oracle (:422-425).** `--surface $(JS_SURFACE)` stays the Node surface. The Express surface, the per-corpus major (§4) and the pinned Express set must reach jsmap.js, which needs a new argument. The oracle's `#typings` binding interacts with §1 R3.
- **Recall loop (:442-450).** The per-map print block (`  <map>`, `map`, `framework`, `+overlay`) is repeated per map. C9's line, the claimed-shape line and the `sites N, inherited K, …` line are new lines; the tests count lines by prefix, so give them distinct prefixes.
  - The `error-file`/`refused-read` sed at :447 reads the TOTAL line. If new categories change the suffix order, it still matches by name.
- `MAPS` (:23) is a wildcard, so validate, drift, generate and coverage pick up the new map. `make check` drift then covers `coverage/javascript-ext-express-*`, which is intended.
- **Go regress `sites 0,` skip (:283)** does not apply to JS. C18 forbids that skip for JS; keep it Go-only.

**Regress numbers:** Go numbers move unless `GO_RULES` is fixed (points only; Go recall ignores ids outside its groups, but `source-sink` can change). The JS Node lines move as in §1-2.

## 8. corpus.yaml (growthbook): risk LOW-MEDIUM

- The new entry has `repo: https://github.com/growthbook/growthbook`, `commit: ddd1141a419f56441ea754c5aa42795e81080291`, `langs: [javascript]`, `paths: [packages/back-end/src/]` and `exclude: [packages/back-end/src/enterprise/]`. A trailing `/` makes each glob a prefix (corpus.py `in_scope` :110-113).
- **Readers:**
  - corpus.py `load` and its callers (§4);
  - `tools/fetch-corpus.sh`, which with no arguments fetches **every** corpus, so a 284k-LOC clone joins anyone's fetch;
  - make-lock.sh:44 (Java; reads by name, so it is unaffected).
- `load` validates name uniqueness (:68), the SHA and https, and the commit above is 40 lowercase hex.
- **Companions the entry needs:**
  - `tools/oracle/javascript/deps/growthbook.lock`, through make-lock.py's **pnpm** path, with the §5 drop applied (growthbook locks Express 4.21.2 and so `@types/express` 4.x);
  - `paths/growthbook.json` (C21);
  - the major field (§4);
  - `JS_CORPORA` and `js-deps` (§7).
- **Tests:** test_corpus.py T49 (:309-329) checks only pm2 and verdaccio by name and is unaffected. A growthbook pin test (same shape) and a fetched-corpus `verify` under `JS_REQUIRED` are new.
- **Regress numbers:** none for the existing lines. growthbook's Node-map line is new and reported, not compared (C26).

## 9. tests/tools/test_regress_javascript.py: risk MEDIUM

**`make()` (:170-175)** overrides `JS_CORPORA`, `CORPUS_YAML`, `JS_DEPS`, `JS_LOCKS` and `JS_SCRATCH`, but **not** `JS_MAPS`, `JS_RULES` or `JS_SURFACE`. Every regress test therefore runs every committed `lang: javascript` map and scans the committed rules.

**T48 (:177-210)**
- It asserts exactly one `    map      TOTAL ` and one `    +overlay TOTAL ` line (:183-184) and one `framework` line (:185).
- It asserts exact values: map 3/1, 33.3%, points 1; +overlay 3/3, points 5 (:191-196).
- It asserts `source-sink map 0` and `+overlay 1`, and the exact `$d` file set with **one** `javascript.overlay.yaml` (:208-210).
- With the Express map committed:
  - if the Express map runs on the fixture corpus, it fails (overlay exit 1, "no overlay rules", or C18's 0-site refusal);
  - if it is skipped by a per-map corpus list, all of these hold, provided the fixture's handler (TYPES_TS/HANDLER_TS, no `express` import) gives no Express point.
- The Express rules join `JS_RULES` and are scanned on the fixture, but they are guarded by an `express` import, so `points 1/5` stays. That should be re-checked when the guard forms land.

**The other tests**
- T15e (:232-240) and T65b (:250-256) each unpack exactly one `map TOTAL` line, the same dependency. T65b also asserts the substring ` error-file=0 semantic-file=2 `, so new `#count` categories must be appended after `semantic-file` or later, never between those two (§1 R2).
- T47 (:58-66, `RULE_DIRS` :16): add `"javascript-ext-express"` so the `GO_RULES` exclusion is tested. The setUpClass layout (:31-46) writes only three maps; add `maps/javascript-ext-express.yaml` if a dry-run test should check the per-map JS loops.
- New regress tests: an Express fixture corpus whose per-map list includes the Express map (two map blocks, two overlay files); the 0-site refusal; pm2-like corpora skipped by the Express map.

## Highest-risk dependents (prose)

1. **The Node map's slice 25 TOTAL lines** (BASELINES.md:737-738) are the constraint everything is measured against. They can move through `#literal` filtering, the `COUNTED_JS` suffix and the `#typings` binding in recall.py, and through the closure's versions in the oracle. The Gate 3 tests should each fail if one of these breaks.
2. **verdaccio.lock** is a reviewed artifact that the new refusal invalidates. js-map's line-count witness for its review breaks, and the change needs a recorded re-review.
3. **`GO_RULES`** would leak the Express rules into Go regress, and today's T47 cannot see the leak.
4. **The regress-javascript loops and T48/T15e/T65b**, because a second `lang: javascript` map joins automatically and fails on the fixture corpus without per-map corpus lists.
5. **compose `source-sink` on verdaccio** (1 / 1) can move, because it is not per map.

Omitted: 0 further dependents of these 9 symbols were found beyond those named. Several downstream build files (generate.py, validate.py, coverage.py, lang/javascript.py, jsmap.js, test-rules.sh) were out of scope for this packet.

## Limitations

- Manual tier. No call graph was run, so caller lists come from `grep` over `tools/`, `build/`, `tests/`, `docs/plans/js-map/evidence/*.py` and the Makefile, and dynamic or out-of-repo callers would be missed.
- No test or make target was run. "Would fail" is read from the assertions, not observed.
- Whether pinning the closure at the C34 versions keeps verdaccio's `#framework`, `not-in-surface=80`, `declare-module=1` and `declare-global=4` counts unchanged depends on jsmap.js. That is tracer check (2), not decided here. C16 turns corpus augmentations into `#count` lines, and if those come out of `declare-module`/`declare-global`, the Node TOTAL suffix moves.

## SMTC receipt

| leg | operation | argv (redacted) | state | outer/inner | fidelity | truncation/ref | interpretation |
|---|---|---|---|---|---|---|---|
| 1 | callers | `smtc callers --root <root> --name <each symbol> --limit 5 …` | refused | n/a | n/a | n/a | packet: SMTC UNHEALTHY, native tools only; no daemon started |
| 2 | review blast-radius | `smtc review blast-radius --root <root> --symbol <each> --reverse --include-resolution …` | refused | n/a | n/a | n/a | same |
| 3 | review impact | `smtc review impact --root <root> --file <each> …` | refused | n/a | n/a | n/a | same |
| fallback | native read | `grep -n`/`sed -n`/Read over the files named above | run | ok | Manual | none | evidence above |

`proposedNext: sf-smtc-doctor health` (packet-supplied UNHEALTHY), then re-run legs 1-3 on `main` (recall.py), `build` (overlay_javascript.py) and `parse_lock` (jsdeps.py) to raise the tier to Structural.
