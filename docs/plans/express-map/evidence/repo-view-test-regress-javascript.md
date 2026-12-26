# repo-view: tests/tools/test_regress_javascript.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used, and no test was run. The file is 260 lines. It is listed in Makefile `JS_TEST_MODULES` (176) and picked up by `make unit` discovery (69).

## Top-level declarations

| Decl | Lines | Purpose |
|---|---|---|
| `ROOT` | 13 | repo root |
| `MAKE_ENV` | 15 | the environment without MAKEFLAGS, MFLAGS or MAKELEVEL |
| **`RULE_DIRS`** | **16** | `("go", "go-ext-chi", "python", "java", "javascript")`: the fake rules dirs for T47 |
| `dry_run(target, cwd)` | 19-25 | `make -n -C cwd -f ROOT/Makefile target` |
| `class MakefileSelectors` | 28-81 | T47 dry runs |
| imports | 91-96 | `jsdeps`; `HAVE_NODE, HAVE_TOOL` (test_jsmap); `ENGINE` (test_lang_javascript); `errors, git` (test_regress) |
| `needs_all` | 98-99 | skips the tests unless node, the tool package and the engine are present |
| `SCRATCH` | 100 | `ROOT/scan-results` |
| `INTEGRITY`, `LOCK` | 101-102 | a fake one-package lock (`ms 2.1.3`) |
| `SERVER_JS` | 106-113 | fixture: an http handler with exec |
| `TYPES_TS`, `HANDLER_TS` | 123-130 | the T48 fixture: `req` typed only through types.ts |
| `class RegressJavaScript` | 134-256 | real `make regress-javascript` runs on a fixture corpus |
| `__main__` | 259-260 | — |

### `MakefileSelectors` (28-81)

The tests run in a temp dir that holds `maps/go.yaml`, `maps/java.yaml` and `maps/javascript.yaml`, plus `rules/<RULE_DIRS>`.

- `setUpClass` 31-46 builds that layout.
- `test_JS_T47_regress_java_runs_only_the_java_map` 52-56 checks that the regress-java recall loop is exactly `maps/java.yaml`.
- **`test_JS_T47_regress_go_scans_every_rules_directory_but_javascript` 58-66: reads `rules/javascript` / GO_RULES.** It asserts the scan argv equals `rules/<r>` for every RULE_DIRS entry except `javascript` (66). It would still pass with a `rules/javascript-ext-express`, since that directory is not in RULE_DIRS. Add it to RULE_DIRS to make the test catch the GO_RULES leak.
- `test_JS_T47_java_test_runs_every_java_module_and_no_js_module` 68-81 runs in ROOT and reads `JAVA_TEST_MODULES`.

### `RegressJavaScript` (134-256)

- `setUp` 136-149 writes a fake lock and deps tree, using `jsdeps.parse_lock` and `jsdeps._write_manifest`.
- `tearDown` 151-154 cleans up.
- `corpus(files)` 156-168 builds the git fixture corpus and a one-entry corpus.yaml (`langs: ["javascript"]`).
- **`make(*overrides, env)` 170-175: reads JS_CORPORA.** It runs `make regress-javascript CORPUS_YAML=… CORPUS_DIR=… JS_CORPORA=<fixture> JS_DEPS=… JS_LOCKS=… JS_SCRATCH=…`, with `NODE_OPTIONS` stripped. It does **not** override `JS_RULES`, `JS_MAPS` or `JS_SURFACE`, so every test below **scans the committed `rules/javascript`** (Makefile:394) **and runs every committed `lang: javascript` map**. The comment at 89 says "JS_MAPS stays the committed seed map".

Each test below goes through `make()`, so each **reads JS_CORPORA and rules/javascript**:

| Test | Lines | Asserts |
|---|---|---|
| `test_JS_T48_regress_wiring_prints_both_recalls_framework_floor_and_source_sink` | 177-210 | **exactly 1** `    map      TOTAL ` line (183), 1 `+overlay TOTAL` (184), 1 `framework` line (185). Exact values: map 3/1 33.3%, +overlay 3/3 100%, points 5 (193-196); `framework 0/0`; `source-sink map 0` and `+overlay 1`; **the `$d` file set equals exactly `anchors.tsv, javascript.overlay.yaml, oracle.tsv, poi.jsonl, refused.tsv, source-sink-overlay.jsonl`** (208-210) |
| `test_JS_T48_a_deps_file_renamed_during_the_run_trips_the_digest_trap` | 212-220 | the digest-trap error |
| `test_JS_T14b_an_oracle_over_its_limit_renames_nothing_and_prints_no_total` | 223-230 | `ORACLE_SECONDS=0.05` gives `oracle failed`, no TOTAL, and no oracle or overlay files |
| `test_JS_T15e_a_node_options_preload_in_the_parent_never_runs` | 232-240 | `NODE_OPTIONS` preload never runs; **exactly 1** `map TOTAL` line (240) |
| `test_JS_T60b_an_error_file_fails_the_run_with_no_total` | 242-248 | `error-file failed (1 files)` |
| `test_JS_T65b_a_semantic_file_alone_never_fails_the_run` | 250-256 | **one** `map TOTAL` (tuple-unpack 255) containing ` error-file=0 semantic-file=2 ` |

## Notes for the design

A committed `maps/javascript-ext-express.yaml` (`lang: javascript`) changes these tests:

- T48 (183-185, 208-210), T15e (240) and T65b (255) count exactly one `map TOTAL` line and exactly one overlay file, so each would see a second map block.
- T48's exact TOTAL values come from the committed `rules/javascript`, plus a new rules dir only if JS_RULES gains it.
- On the fixture corpus, the Express map's recall would hit the closed-language exit 3 (tools/recall.py:266-270), or under C18 the "0 sites stops the run" rule. Under the current recipe, either one fails T48, T15e and T65b.
