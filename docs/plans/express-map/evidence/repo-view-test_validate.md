# repo-view: tests/tools/test_validate.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_validate.py` (275 lines),
branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. 83-87, 160-170
and 198-212 were read; impact-1:113-123 is the impact source. Tier: manual. No test was run.

## Helpers

`JS_SURFACE` 160 (`coverage/javascript-api-surface.txt`, the Node surface only);
`js_map(name, entries, exclusions)` 163-170 writes `lang: javascript` /
`surface: {JS_SURFACE}` maps under `scan-results/`, so every JS fixture map uses the Node
surface. Each class has its own `setUp`/`run_map`/`check` (48, 57, 105, 176, 245).

## Tests

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 62 | `SecondLanguage` (47-87) | `test_python_map_validates_and_via_is_checked_per_language` | - | the python map validates, and `via` is checked per language |
| 66 | `SecondLanguage` | `test_python_constraints_reject_a_go_version` | - | python constraints reject a go version |
| 73 | `SecondLanguage` | `test_go_constraints_reject_python_shapes` | - | go constraints reject python shapes |
| 83 | `SecondLanguage` | `test_every_go_map_still_validates` | - | `maps/go.yaml` and every `maps/go-ext-*.yaml` (more than one) validate with no errors |
| 117 | `JavaOverrides` (102-122) | `test_T24_an_override_with_other_labels_needs_differs` | T24 | a Java override with other labels needs `differs` (C27(2)) |
| 129 | `JavaOverrideParent` (125-145) | `test_T24_the_parent_is_the_sub_interface_in_a_diamond` | T24 | the parent is the most specific mapped supertype (the sub-interface in a diamond) |
| 150 | `JavaEnumType` (148-158) | `test_T23_an_enum_type_entry_is_refused_it_has_no_site` | T23 | an enum type entry is refused; it has no site |
| 181 | `JavaScriptSchema` (173-239) | `test_JS_T28_ids_with_slash_dollar_colon_and_percent_are_valid_globs_only_in_exclusions` | T28 | ids with `/ $ : %` are valid; globs only in exclusions |
| 187 | `JavaScriptSchema` | `test_JS_T28_a_glob_or_bracket_in_an_api_and_a_jdk_as_of_are_invalid` | T28 | a glob or bracket in an `api`, and a `jdk` `as_of`, are invalid on javascript (impact-1:138: an `as_of` format change touches this) |
| 198 | `JavaScriptSchema` | `test_JS_T28_every_committed_surface_id_fits_the_api_pattern` | T28 | every id in the **Node** surface file (more than 17,000) matches the javascript branch's `api` pattern in schema/map.schema.json. The Express surface is not covered (impact-1:122) |
| **208** | `JavaScriptSchema` | `test_JS_T28_every_existing_map_still_validates` | T28 | ⚑ **THE javascript\* SKIP.** `maps = sorted(p for p in (ROOT / "maps").glob("*.yaml") if not p.name.startswith("javascript"))` (209). More than 10 maps, each with `validate.validate(m) == []`. Every map whose name starts with `javascript` is excluded, so `maps/javascript.yaml` **and a new `maps/javascript-ext-express*.yaml` are not validated here**. The Express map needs its own test (impact-1:121-122) |
| 214 | `JavaScriptSchema` | `test_JS_T29_differs_is_valid_on_javascript_and_still_invalid_on_go_and_python` | T29 | `differs` is valid on javascript, and still invalid on go and python |
| 227 | `JavaScriptSchema` | `test_JS_T29_skip_literal_is_valid_on_javascript_only` | T29 | `skip_literal` is valid on javascript only |
| 252 | `JavaScriptInherited` (242-271) | `test_JS_T25_an_inherited_row_with_other_labels_needs_differs` | T25 | an inherited subclass row with other labels needs `differs` (C34 (2); impact-1:120 lists it as at risk with cross-surface `bases=`) |
| 263 | `JavaScriptInherited` | `test_JS_T25_an_inherited_row_excluded_under_a_mapped_parent_is_an_error` | T25 | an inherited row excluded under a mapped parent is an error (impact-1:120) |

Counts: 15 test methods. ⚑ CHANGES: the `javascript*` skip at 208-212. Through `js_map`,
every JS fixture uses the single Node surface (160-170). No jail test in this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n` of 83-87, 160-170, 198-212.
  Fidelity: manual.
