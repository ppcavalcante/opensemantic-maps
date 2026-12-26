# repo-view: tests/tools/test_generate_javascript.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

HEAD `4fb96b6`, **manual tier** (SMTC not run). The file has 299 lines. It imports `generate` and, from `test_lang_javascript`, `SURFACE`, `needs_engine`, `rule_tests`, `scratch_map` and `tmpdir` (`:17-18`). The `@needs_engine` tests skip without the engine.

## Declarations

| Declaration | Lines | Purpose | Enumerates |
|---|---|---|---|
| class `Languages` | 21-40 | rule languages (C3) | — |
| · `test_JS_T21_a_javascript_rule_lists_typescript_and_javascript` (engine) | 23-34 | a JS rule lists both languages; id `…--child__process-exec`; `01.js`/`01.ts` | — |
| · `test_JS_T21_go_python_and_java_rules_keep_their_one_language_and_ids` | 36-40 | legacy `rule_id` for go, python and java (`:37-39`) | **languages / rule-id encodings** |
| class `RuleIds` | 43-81 | C62: engine-legal ids | — |
| · `test_JS_T21b_no_two_surface_ids_give_one_rule_id` | 46-62 | every Node id is encoded into `[A-Za-z0-9_-]`, collision-free (more than 17,000 ids); adversarial pairs (`:60-61`) | **encoder property** |
| · `test_JS_T21b_an_event_whose_key_holds_a_dot_and_a_colon_loads_and_passes` (engine) | 64-81 | encoded `%`/`:` ids load in the engine and pass | encoder vs engine |
| class `FixturesPerExtension` | 84-111 | C41 | — |
| · `test_JS_T22_a_typed_only_entry_is_ruleid_in_ts_and_ok_in_js` (engine) | 88-111 | a typed form is positive in `.ts` only | — |
| `EXPRESS_MAP`, `EXPRESS_SURFACE`, `STEM` | 114, 115, 116 | Express fixture paths and stem | — |
| `FORM_WORDS`, `GUARD_MODULE_WORDS`, `METAVARIABLE`, `FIXED_QUOTES` | 121-122, 123, 127-128, 132 | the TEX4 form-text vocabulary | — |
| `rule_texts(node, key)` | 135-146 | strings in a rule's matching body | — |
| `surface_words(path)` | 149-158 | dotted parts of surface ids | — |
| `off_form_text(rules, surface)` | 161-175 | rule tokens neither form text nor surface words | — |
| `HOSTILE_MAP` | 178 | hostile fixture map | — |
| class `ExpressRules` | 181-233 | C45, C17 | — |
| · `test_EX_E24_ids_carry_the_stem_and_rule_text_is_form_text_or_surface_ids` | 184-200 | stem-prefixed ids, disjoint from Node ids; no off-form text | — |
| · `test_EX_E24_every_rule_has_a_positive_and_every_generated_fixture_passes` (engine) | 202-207 | the Express fixtures pass | — |
| · `test_EX_E24_a_member_spelled_as_a_metavariable_or_holding_a_quote_fails_the_property` | 209-217 | hostile names are caught | — |
| · `test_EX_E24_no_two_express_surface_ids_give_one_rule_id` | 219-233 | 394 Express ids are collision-free; the **encoding is keyed on lang, not stem** (`:229-231`); Go's legacy id (`:232-233`) | **encoder property**; languages |
| `COMMITTED_EXPRESS_MAP` | 236 | path | — |
| `tree(d)` | 239-241 | `{relpath: text}` | — |
| class `ExpressMap` | 244-295 | slice 4 outputs | — |
| · `test_EX_E25_make_generate_writes_the_express_rules_and_fixtures_under_the_stem` | 247-264 | the regenerated rules and fixtures equal the committed ones byte for byte | — |
| · `test_EX_E29_coverage_counts_only_express_surface_ids` | 266-295 | `coverage.py` counts only Express ids; mapped + excluded + unreviewed sums to the surface | — |

## PHP change targets
- **`:36-40`** enumerates the languages that keep the legacy encoding. PHP does **not** join this tuple, because it takes the C62 encoder. These rows must keep passing byte for byte; they, with `:232-233`, are the "Go, Python, Java unchanged" witness for C23.
- **`:46-62` and `:219-228`** are the encoder-property pattern. A PHP analogue (probably in a new `test_generate_php.py`) would run it over `coverage/php-api-surface.txt` (`generate.rule_id("php", …)` matches `^[A-Za-z0-9_-]+$` and is collision-free), with pairs for `\`, `$`, `::` and `://` (for example `random.Random\Randomizer.getInt` → `…random-Random_x5c_Randomizer-getInt`, and `stream.php://input` → `…stream-php_c_s_sinput`).
- **`:64-81`** is the engine-load check (`needs_engine`). A PHP analogue would prove that encoded `$`/`\`/`:` ids load in the pinned engine, closing probe-1.md §8's refusal.
- **`:229-231`** fixes the hook's key: whatever form C23's per-language hook takes, it must select on `lang`, never on `stem`.
- The Express classes need no PHP change.

## Check of the Gate 2 grounding (§9 item 26)
`:36-40` and `:43-44` match HEAD. Missing from the grounding:
- `:46-62` (the injectivity property, the model for a PHP property test);
- `:219-233` (Express collision-freeness, the key-on-language assertion and the Go legacy id).

---

**Tier (all four):** manual. Every claim comes from reading files at HEAD 4fb96b6.

**Limitations:**
- No SMTC leg ran. Nothing was executed except ast listings, greps, and a copied five-line encoder used to print example encodings.
- The engine's id-length limit and the encoded PHP ids' acceptance by the engine are unmeasured.
- Whether the PHP schema branch allows `differs` is not decided in 02-architecture.md.
- I checked the full-id injectivity across labels only by grepping `schema/roles.yaml` for `--` and a trailing `-`.

**SMTC receipt:**
- `smtc map --root <repo> --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-repo-view-2026-11-11`: not run. Caller constraint "SMTC is unhealthy"; refused, no output. `proposedNext: sf-smtc-doctor health`.
- `inspect file`, `analyze architecture`, `inspect imports`, `analyze entry-points`, `deps reverse`: not run; manual reads instead.

Key files:
- <repo>/build/lang/javascript.py
- <repo>/build/generate.py
- <repo>/build/overlay.py
- <repo>/build/overlay_javascript.py
- <repo>/build/common.py
- <repo>/tests/tools/test_common.py
- <repo>/tests/tools/test_validate.py
- <repo>/tests/tools/test_generate_javascript.py
- <repo>/docs/plans/php-map/02-architecture.md
- <repo>/docs/plans/php-map/evidence/repository-structure.md
- <repo>/docs/plans/php-map/evidence/probe-1.md
