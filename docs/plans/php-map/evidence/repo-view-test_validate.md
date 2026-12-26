# repo-view: tests/tools/test_validate.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

HEAD `4fb96b6`, **manual tier** (SMTC not run). The file has 348 lines. It skips without PyYAML (`:12-17`) and imports `build/validate.py`.

## Declarations

| Declaration | Lines | Purpose | Enumerates |
|---|---|---|---|
| `SURFACE`, `MAP` | 21-30, 32-41 | Python surface and map fixtures | — |
| `STAND_IN` (`.VIA_ENUM` at 44) | 43-44 | a stand-in `lang.python` module | — |
| class `SecondLanguage` | 47-87 | validate with a second language (T5) | — |
| · `setUp` | 48-55 | temp dir; patches `sys.modules["lang.python"]` | — |
| · `run_map(via)` | 57-60 | writes and validates `MAP` with a `via` | — |
| · `test_python_map_validates_and_via_is_checked_per_language` | 62-64 | `var` is refused for Python | `VIA_ENUM` per language |
| · `test_python_constraints_reject_a_go_version` | 66-71 | a `go1.2` `as_of` on the python branch is refused | **schema branch**, **version format** |
| · `test_go_constraints_reject_python_shapes` | 73-81 | a Python-shaped api and kind on the go branch are refused | **schema branch** |
| · `test_every_go_map_still_validates` | 83-87 | `maps/go.yaml` and `go-ext-*` validate | languages (Go only) |
| `JAVA_SURFACE` | 90-99 | Java surface fixture | — |
| class `JavaOverrides` | 102-122 | C27(2) | — |
| · `run_map(extra)` | 105-115 | temp Java map | — |
| · `test_T24_an_override_with_other_labels_needs_differs` | 117-122 | a relabelled override needs `differs` | uses `differs` (allowed on Java) |
| class `JavaOverrideParent` | 125-145 | C27(2) | — |
| · `test_T24_the_parent_is_the_sub_interface_in_a_diamond` | 129-145 | the most specific mapped supertype is the parent | — |
| class `JavaEnumType` | 148-158 | — | — |
| · `test_T23_an_enum_type_entry_is_refused_it_has_no_site` | 150-158 | an enum type entry is refused | — |
| `JS_SURFACE` | 161 | path constant | — |
| `js_map(name, entries, exclusions)` | 164-170 | writes a JS map under `scan-results/` | — |
| class `JavaScriptSchema` | 173-239 | the schema's javascript branch (C40) | — |
| · `check` | 176-179 | `js_map` plus validate, with cleanup | — |
| · `test_JS_T28_ids_with_slash_dollar_colon_and_percent_are_valid_globs_only_in_exclusions` | 181-185 | `/ : %` ids are valid apis | **schema branch** (JS api pattern) |
| · `test_JS_T28_a_glob_or_bracket_in_an_api_and_a_jdk_as_of_are_invalid` | 187-196 | `*`, `[`, `?` in an api; a `jdk27` `as_of`; kind `field` are refused | **schema branch**, **version format** |
| · `test_JS_T28_every_committed_surface_id_fits_the_api_pattern` | 198-206 | every Node surface id fits the JS branch's api pattern | **schema branch** (`:201` selects `const == "javascript"`) |
| · `test_JS_T28_every_existing_map_still_validates` | 208-212 | every non-`javascript*` map validates | languages, by glob: a committed `maps/php.yaml` joins automatically |
| · `test_JS_T29_differs_is_valid_on_javascript_and_still_invalid_on_go_and_python` | 214-225 | `differs` is valid on JS and refused on go and python (loop at `:218-219`) | **`differs` ban**, languages |
| · `test_JS_T29_skip_literal_is_valid_on_javascript_only` | 227-239 | `skip_literal` is valid on JS and refused on go, python and java (loop at `:231-233`) | **`skip_literal` ban**, languages |
| class `JavaScriptInherited` | 242-271 | C34 (2) | — |
| · `check` | 245-248 | as above | — |
| · `PARENT` | 250 | class attribute | — |
| · `test_JS_T25_an_inherited_row_with_other_labels_needs_differs` | 252-261 | an inherited row relabelled needs `differs` | — |
| · `test_JS_T25_an_inherited_row_excluded_under_a_mapped_parent_is_an_error` | 263-271 | excluded under a mapped parent is an error; unreviewed is not | — |
| `EX_FIX` | 274 | fixture dir | — |
| class `ExpressCrossSurface` | 277-344 | the Express map against both surfaces | — |
| · `variant` | 281-293 | edited fixture map and surface, then validate's errors | — |
| · `test_EX_E26_cross_surface_bases_absent_cyclic_or_relabelled_are_refused` | 295-306 | bad, cyclic or relabelled `bases=` are refused | — |
| · `test_EX_E26b_parent_labels_come_from_the_node_map` | 308-320 | parent labels come from `maps/javascript.yaml` | — |
| · `test_EX_E27_callback_rows_off_the_grammar_or_outside_both_surfaces_are_refused` | 322-330 | bad `callback=` rows are refused | — |
| · `test_EX_E28_an_express_surface_sharing_an_id_with_the_node_surface_is_refused` | 332-344 | a shared id is refused; CLI exit 1 | — |

## PHP change targets
- **`skip_literal`** (C42 lifts the ban for `php`). `test_JS_T29_skip_literal_is_valid_on_javascript_only` (227-239) becomes wrong in its name and premise. PHP is a positive case (for example `language.include` with `skip_literal: [0]` on a `php` map), not a fourth row in the refusal loop at `:231-233`. Rename the test or add a sibling.
- **`differs`** (214-225): the loop holds go and python only, because Java allows `differs`. 02-architecture.md does not decide whether the PHP branch allows it (C44 brings `bases=`, and inherited rows invite it). **Open for Gate 3**: a `php` row joins `:218-219` if PHP bans it, or becomes a positive case if not.
- **Schema branch**: a PHP analogue of `:198-206` (every committed `coverage/php-api-surface.txt` id fits the `php` branch's api pattern, which must admit `\`, `$`, `:`, `/`, per C22's ids), and of `:181-196` (globs and brackets refused in an api, a non-`php` `as_of` refused).
- `test_JS_T28_every_existing_map_still_validates` (208-212) picks up `maps/php.yaml` with no edit once it is committed.
- `SecondLanguage` and the Java and Express classes need no PHP case. C36's stream-name refusal in `validate.py` (02-architecture.md row 73) needs a new test; there is none here.

## Check of the Gate 2 grounding (§9 item 24)
`:201` matches. `:214-238` is slightly off at HEAD:
- the method spans 214-239;
- the `differs` loop (`:218-219`) is go and python only;
- only the `skip_literal` loop (`:231-233`) also covers java.

Missing from the grounding: the schema-branch and version checks at `:66-81` and `:187-196`.

---
