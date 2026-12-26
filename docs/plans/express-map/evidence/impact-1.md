# Impact 1: what the Express design changes, and what moves with it

This is the Gate 3 impact analysis for `02-architecture.md` (approved). It was done
read-only at `a61db84` on branch express-map.
`tools/oracle/javascript/jsmap.js` has sha256 `e14cf1db…968eac`, the same as
repo-view-jsmap.md.

- **Method.** The packet reported SMTC as UNHEALTHY, so no SMTC leg ran and the daemon
  was not started. The native fallback was:
  - the repo-view-*.md grounding;
  - `grep`/`sed` over `tests/tools/*.py`, `Makefile`, `tools/jsdeps.py`,
    `tools/oracle/javascript/{package.json,deps/*}`, `build/*`;
  - a re-read of every cited line against the current bytes.
- **Not run:** node, make and the tests.
- **Tier:** Manual. Callers are textual references, not a resolved call graph.
- **Coordinates:** line numbers are 1-based.

## Verdict: WIDE

- The changes cross five modules: the oracle, the lang module, build/common, validate and
  the surface script.
- They reach the Makefile, recall, the overlay and jsdeps, none of which is on the
  packet's list.
- The dependents number well over ten.
- The highest risk is the Node map's byte-identity (C19, C24, Constraints): two things
  can move it.
  - In the oracle: verdaccio's Express typings move out of `--deps` into a pinned set.
  - In the generator: `shapes()` writes every one of the 1,005 Node rules.

## 1. `tools/oracle/javascript/jsmap.js`

| Symbol (line) | Change | In-file callers | Out-of-file dependents | Tests that pin it |
|---|---|---|---|---|
| `TYPINGS` 79, `loadTool` 121-145 | adds the Express sets (4.x and 5.x, as npm aliases) | `oracle`, `builtins`, `surface`, `runtime`, `anchors`; `TYPINGS` is also read by `surface` 1317 | `tools/oracle/javascript/package.json` 8-11 and its lock. `tools/jsdeps.py:44` `TOOL_NAMES` and `deps/make-lock.py:39` `DROP` must list the C14 closure. `deps/verdaccio.lock` holds 9 closure lines that must be dropped and re-reviewed. pm2.lock holds 0 | test_jsmap: `T52_*` (fake tools exit 4 when a version is wrong) and `T15b_surface_and_runtime_check_the_tool_pin`. `T59_no_lib_esnext…` (400-410) builds a fake tool with only the node aliases, so a loadTool that requires the Express aliases exits 4 before the lib check, and the test breaks. test_jsdeps `T30_check_lock_refuses_a_bad_line_naming_it` (58) uses `@types/express 5.0.6` as a *good* line, which C14 makes bad |
| `idRule` 587-712 (`container` 603-613; `pinned` 589; `ofSymbol` 662-673; `soleVar` 636-651) | Express module name from a fixed table (C16) | `oracle` 411, `surface` 1391 | Every id the oracle and surface print. Express's `index.d.ts` is an `export =` module file, not `declare module "express"`, so `container` would name it `globalThis` without the table. Core's `declare global { namespace Express }` would give `globalThis.Express.*` ids | test_jsmap `T62_aliases_resolved_and_export_equals_elided`, `T63a_signature_ids`, `T1`-`T5`, `T69a`, `T70a` (surface ids); test_recall `T63b` |
| `oracle` 405-416 `pinnedFile`/`fromDeps`; augmentation loop 419-432; resolver 341-368 | not listed, but it is where both sets are decided | — | The resolver sends every bare specifier except `@types/node…` to `deps/node_modules`. It must route the per-major Express names, `send` included, to the tool (C15, C40). The augmentation loop skips pinned files: if Express files become pinned, verdaccio's `#count declare-global`/`declare-module` lines change, even when the recall lines do not | test_jsmap `T9_membership_by_real_path_not_by_name`, `T53_bare_specifiers_resolve_in_the_deps_only`, `T56_augmentations_…counted_never_sites`, `T73a`; test_recall `T58_node_and_typings_bind_the_oracle_to_the_surface` (the C15 header check extends this) |
| `sitesOf`: `viaDeps` 722-742, `inherited` 748-768, `instantiator` 774-794, `redeclared` 834-858, `pinnedValue` 861-865, `constructed` 922-940, call path 952-953, property emitter 986-992 | Express-pinned treated as deps (C24, C34, C39) | `emit` 898-902, `memberId` 804-814, `visit` 941-1034 | **Verdaccio's Node TSV and recall lines (C19).** Today `#framework` and the C117 Node attribution of `req.url`/`req.method` come from `fromDeps` (`inside(deps)`). Once the closure leaves verdaccio's lock, those files are no longer under `--deps`, so every `fromDeps` test must also accept the Express-pinned set, or `#framework` and C117 are lost. The property emitter's `s.declarations.find(ids.pinned)` (989) must not pick an Express declaration over the Node one for an inherited member | test_jsmap `T10`, `T12` (exact `#framework` set), `T64`, `T75_a_new_site_names_the_class_constructed`, `T90e_a_deps_interface_member_redeclaring_a_node_member…`, `T8_internal_event_emitter…` (instantiator); test_recall `T41_framework_sites…`; test_feasibility_javascript (6 refs) |
| `factsOf`: `ownerChain` 1159-1186, `moduleOf` 1145-1158, `nodeHead` 1239-1246, `callId` 1249-1261 | `ownerChain` lists Express owners, nearest first (C39). `moduleOf` and `nodeHead` take the Express module | `oracle` 462 | `owners` (237) comes from the single `--surface`, so the oracle needs both surfaces, or Express owners never pass `owners.has`. `build/overlay_javascript.py` `Entries.select` 169-175 takes the first owner the map has, so the Node overlay skips Express owners and keeps its rules. Its `# tsv-sha256:` changes because the TSV changes (not committed, D21) | test_jsmap `T90`, `T90b`, `T90c_…node_heads_get_none`, `T90d`, `T91`; test_overlay_javascript `T93*`, `T94*`, `T95*` (21 `#fact` refs); test_recall `T82b` |
| `surface` 1310-1642: `where` 1379-1388, `packages` 1511-1520, module check 1635-1637, `LINES` 1305 | an Express mode with callback rows (C13, C25) | `main` | `build/surface_javascript.py` (`parse_line` reads the row format). The Node mode's output must stay byte-identical. If `--node` runs share code with the new mode, `coverage/javascript-api-surface.txt` can drift on its next rebuild. `make check` does not catch this: the surface is not drift-checked there | test_jsmap surface class 973-1160 (`T1`-`T5`, `T69a`, `T70a`), `T15b_surface_and_runtime_*` |

Can Go/Python/Java move? No: no build or test path for them reads jsmap.js.
Can the Node map move? **Yes.** Its committed rules cannot move (jsmap.js does not feed
generate). Its regress numbers on verdaccio (pm2 has no Express closure) and the oracle
TSV can.

## 2. `build/lang/javascript.py`

| Symbol | Callers | Effect | Tests |
|---|---|---|---|
| `BASE_SURFACE` 134 (`None` → `coverage/javascript-api-surface.txt`) | `build/generate.py:92-93` | For `maps/javascript.yaml`, `doc["surface"] == BASE_SURFACE`, so `base = {}` and the Node map is unchanged. The Express map gets `Index({**node, **express})`. Not read by validate.py:35, coverage.py:89, overlay_javascript.py:193-194, recall.py:100/308 or `check_entries` 1609: each builds an Index from one surface only | none reference it (0 test refs). Go's `go.py:31` path is unchanged |
| `Index` 328-660 | generate.py:94; overlay_javascript.py:194; surface_javascript.py:140; tools/recall.py:100, :308; lang/javascript.py:1609 | Two surfaces merged: `ancestors`/`subtypes` cross `bases=` into Node ids. `_packages` 1505-1509 and `module_regex` then see `express`. `SCHEME_ONLY` 142 does not hold `express`, so its guard takes `express` and `node:express` (inferred from the code, not run) | test_lang_javascript: 6 `Index(` and 13 `load_surface` refs; test_surface_javascript `T19_*`/`T71` use `ancestors` |
| `shapes` 1052-1126, `handed_receivers` 809-841, `typed_names` 490-507, `producer_patterns` 721-744, `import_guard` 688-694 | `matching` 1154 → generate.py:111 (every rule of every JS map); `receiver_forms` 1129-1149 → overlay_javascript.py:222/225; `typed_names` also feeds `_typed_texts`, `_typed_reach` and `synth` (fixtures) | **High.** These run for all 1,005 Node rules and their fixtures under `tests/javascript/generated/`. A new branch that is not keyed to Express ids or callback rows changes `rules/javascript/*.yaml`, and `generate.py --check` fails. The Node overlay's rules (`receiver_forms`) move the same way | test_lang_javascript (57 tests; 2 reference these names directly); test_generate_javascript `T22_a_typed_only_entry…`; test_overlay_javascript `T93d_the_overlay_writes_every_member_form…` |

Can Go/Python/Java move? No: `lg = import_module(f"lang.{lang}")` per map.
Can the Node map move? Yes, through `shapes`/`receiver_forms` unless every new form is
keyed to Express data.

## 3. `build/generate.py`

- **Callers:** `make check` (Makefile:63, `--check`) and `make generate` (:93). The
  `rule_id`/`dump_rules`/`_Dumper` reuse is at overlay.py:31 and
  overlay_javascript.py:51/232.
- **Rule ids:** `rule_id` 77-81 gives `poi-javascript-<role>-<facet>--<api>` with no map
  stem.
  - C18 keeps the Node and Express surfaces disjoint, and an entry's api must be in its
    own surface (104). So two maps cannot emit the same id while that disjointness holds.
  - The collision is latent, and becomes real only if validate's disjointness check is
    missing.
  - Rules land in `rules/<stem>/`, so the files never collide.
  - Overlay ids `overlay-<rule_id>--<file>` inherit the same property.
- **Tests:** test_generate_javascript `T21b_no_two_surface_ids_give_one_rule_id` covers the
  Node surface only, so it should take the union. `T21_go_python_and_java_rules_keep…` is
  unaffected. test_generate_java `build(` refs are unaffected.
- **Generated files:** new `rules/javascript-ext-express/` and
  `tests/javascript-ext-express/generated/`. If only generate.py changes, existing stems
  are unchanged.

## 4. `build/common.py`

- **`vkey` 58-70.**
  - Adding a format such as `express4` is additive. The existing regexes use `re.match`,
    and none can match a string that starts with `e`.
  - The only production caller is `excluded_by` 167-170, which refuses mixed formats.
    That makes a Node map exclusion with `as_of: express5` an error, which is correct.
  - Test: test_common `T26_node_versions_order_numerically_and_only_among_themselves`
    (134-145). Add a sibling test for the new format; the existing 12 `vkey` asserts stay
    green.
  - Can Go/Python/Java/Node move? No, as long as the new regex is anchored (`$`).
- **`load_surface` 77-102.**
  - Callers: generate.py:88/:92, validate.py:35, coverage.py:89, overlay.py:102,
    overlay_javascript.py:193, tools/recall.py:176; 23 test references.
  - It needs no change for a second split surface, because `# split: module` with
    `# package express express` already works.
  - Callback rows add detail fields. Those are parsed by javascript.py's
    `parse_detail`/`format_detail` (`VALUES` 80, `FLAGS` 81), not here. Adding a key to
    `VALUES` changes `format_detail`'s output order only for rows that carry it.
  - Risk is low if `load_surface` is untouched, and medium if its line format changes (Go,
    Python and Java use it).

## 5. `build/surface_javascript.py`

- **Hard-wired constants:** `LINES = (22, 24, 26)`, `NODE_VERSION`, `TITLE` and `JSMAP`.
- **Only caller:** Makefile:215 (`surface-javascript`).
- **Tests:** test_surface_javascript `T19_*` (merge, split, duplicate, module), `T20_*`
  (untouched on failure, kept ids), `T66`, `T71`, `T15b_*`.
- **Risk:** medium if extended in place, because the Node surface must rebuild
  byte-identically. Low as a sibling (`surface_express.py` or similar) that imports
  `parse_line`/`merge`.
- **Generated file:** `coverage/javascript-ext-express-api-surface.txt` (new).

## 6. `build/validate.py`, `build/coverage.py`

- **validate.**
  - Today it loads the map's surface only (35). `check_entries` (lang/javascript.py
    1604-1632, called at validate.py:62) builds `Index(surface)` at 1609 from that one
    surface.
  - For cross-surface `bases=` (C19), its `parent_entry` 1597-1601 needs the Node surface
    and the Node map's entries. It also needs the disjoint check (C18) and the
    callback-row checks (C17, C25).
  - Tests: test_validate `T25_an_inherited_row_with_other_labels_needs_differs`, `T25_…excluded_under_a_mapped_parent…`,
    `T28_every_existing_map_still_validates` (208-212: excludes every map whose name
    starts with `javascript`, so the Express map is **not** covered there and needs its
    own test), `T28_every_committed_surface_id_fits_the_api_pattern` (Node surface only).
  - Risk: medium.
- **coverage.**
  - It needs no base surface: dispositions are per symbol of the map's own surface. It
    writes `coverage/javascript-ext-express-coverage.json` (new; Makefile:64/94 loops
    over every map).
  - Glob exclusions depend on `vkey` (§4).
  - Callback rows must not become symbols. If they are separate TSV lines rather than a
    detail field, `load_surface` would count them as items.
  - Risk: low.
  - Can the Node map move? Its coverage file cannot.

## 7. `schema/map.schema.json` JavaScript `as_of` (230, `^node\d+$`)

- **Reader:** validate.py:14/23 only.
- **Test:** test_validate `T28_a_glob_or_bracket_in_an_api_and_a_jdk_as_of_are_invalid`.
- **Change:** widening the pattern to `^(node|express)\d+$` loosens it for the Node map
  too. `excluded_by` still refuses a mixed comparison at run time.
- **api pattern:** it already admits `express.Request.body` and `-`, but not `@scope`.
- **Risk:** low. Go/Python/Java branches cannot move: the change is local to the
  `allOf` branch.

## Dependents outside the packet's list that must change with it

1. **`Makefile:242` `GO_RULES := $(filter-out rules/javascript,$(wildcard rules/*))`.**
   It would sweep `rules/javascript-ext-express` into the Go scan, and test_regress_javascript
   `T47_regress_go_scans_every_rules_directory_but_javascript` pins this.
2. **`Makefile:28` `JS_MAPS`.** It greps `lang: javascript`, so it picks up the Express
   map automatically.
   - The overlay loop (429-431) passes `--surface $(JS_SURFACE)`, the Node surface, for
     every JS map.
   - The Express map would raise `KeyError` in overlay_javascript.py:167, which is not
     a `Refused`.
   - `JS_RULES` (394) and `JS_CORPORA` (393) change per C26.
3. **`tools/recall.py:237-270`.** An outside id exits 3. This changes to the per-map
   filter (C6, C18, C41), and test_recall `T43_an_oracle_id_outside_the_javascript_surface_exits_3`
   must be reworded to "in no surface".
4. **`tools/jsdeps.py:44` `TOOL_NAMES`, `deps/make-lock.py:39` `DROP`,
   `deps/verdaccio.lock` (9 closure lines).** These implement C14. They affect
   `.js-deps/verdaccio`, and therefore the oracle's `--deps` tree.

## Highest-risk dependents

1. Verdaccio's Node-map recall lines through `fromDeps`/`viaDeps`/`redeclared`.
   - C14 removes the closure from verdaccio's deps.
   - C24/C34 then require every deps test in `sitesOf` to also accept the Express-pinned
     set.
   - Without that, `#framework` and C117 attribution change on verdaccio.
2. `rules/javascript/*` and `tests/javascript/generated/*` drift through `shapes`/`synth`
   if a new Express form is not keyed to Express ids or callback rows.
3. The Makefile `GO_RULES`/`JS_MAPS` globs, which pick up the new stem automatically:
   Go would scan Express rules, and the overlay would crash with `KeyError`.
4. `loadTool` making the Express aliases mandatory breaks the fake-tool tests (`T59`,
   `T52`, `T15b`) and the `T30` lock fixture.
5. The oracle's `owners` comes from one `--surface`. Without both surfaces, C39's Express
   `#fact` owners are filtered out and the Express overlay selects nothing.

Omitted: individual test_lang_javascript cases (57 tests, not enumerated) and
test_feasibility_javascript's 18 `#fact`/framework references.

## Limitations

- Manual tier. SMTC was not run, so there are no structural caller or blast-radius
  witnesses.
- Behaviour is as read, not executed.
- Test impact is from names and bodies read; whether each test fails depends on the
  implementation chosen at Gate 3.

## SMTC receipt

| leg | argv (redacted) | status | interpretation |
|---|---|---|---|
| search symbol / callers / review blast-radius / review impact | `smtc … --root <root> …` | unsupported (not run: packet reports SMTC UNHEALTHY; daemon not started per packet) | Native fallback per the packet. Evidence is reduced to Manual |
| native fallback | `grep -nE`, `sed -n`, `shasum -a 256` over the files cited | run | Line numbers and hashes re-checked against the current bytes |
