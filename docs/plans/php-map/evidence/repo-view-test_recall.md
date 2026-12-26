# repo-view: tests/tools/test_recall.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Verdict:** FAILED for SMTC: the core leg was not run (SMTC unhealthy, per the packet). The evidence below is manual tier, at HEAD `4fb96b6`.

File: `<repo>/tests/tools/test_recall.py` (1128 lines). It is run by `make check` (`unittest discover`, Makefile:70), `oracle-test` (Makefile:91), `java-test` (Makefile:133) and `js-test` through `JS_SHARED_TESTS` (Makefile:178, :185). Every test drives `tools/recall.py` as a subprocess through `RECALL` (:10) and `PY` (:13), except those that call `load_recall()`.

## Module-level declarations

| Declaration | Lines | Purpose | Used at |
|---|---|---|---|
| `ROOT`, `RECALL`, `PY` | 9-13 | Repository root, recall path, the `.venv` Python | throughout |
| `SURFACE` | 15-28 | Python test surface | `Recall.setUp` :43 |
| `ENTRIES` | 31-33 | Python (api, role) entries | :46, :52 |
| `CATEGORIES` | 35-36 | A copy of recall's `COUNTED` | :155 |
| `FP`, `JAVA_SURFACE`, `JAVA_ENTRIES`, `COUNTED_JAVA` | 164-198 | Java fixture and a copy of `COUNTED_JAVA` | `Java` |
| `JS_SURFACE`, `JS_ENTRIES`, `JS_HEAD` | 363-400 | JS fixture with the `#node`/`#typings` headers | `JavaScript`, `ExpressRecall` |
| `load_recall()` | 403-409 | Imports recall.py as a module | :464, :480 |
| `EX_DIGEST5`, `EX_SURFACE`, `EX_ENTRIES`, `EX_TYPINGS`, `SITES_LINE` | 754-775 | Express fixture | `ExpressRecall` |
| `ex_point()` | 961-963 | An Express point record | `ExpressRecall` tests |
| `C9_EXTRACT`, `C9_COUNTS` | 966-968 | C9 extraction script and counts | `C9Rows` |
| `C9_ROWS` … `C9_FORMS` | 1003-1041 | C9 fixtures | `C9Line` |
| `__main__` | 1127-1128 | `unittest.main()` | — |

## Classes and methods

In the language column, **multi** marks a test that names more than one language.

**`Recall` (39-160)** covers the Python branch, plus one Go case. Helpers: `setUp` 40-47 (writes a `lang: python` map), `site` 49-54, `run_recall` 56-62, `total` 64-67, `row` 69-73, `every_form` 75-78.

| Test | Lines | Language |
|---|---|---|
| `test_alias_scores_its_ref_and_call_sites` | 80-83 | python |
| `test_write_role_variable_scores_ref_call_and_write` | 85-87 | python |
| `test_non_write_variable_does_not_score_its_write_row` | 89-91 | python |
| `test_write_role_attribute_scores_ref_and_write` | 93-97 | python |
| `test_non_write_attribute_scores_only_ref` | 99-103 | python |
| `test_function_value_is_counted_apart` | 105-110 | python |
| `test_malformed_line_exits_2_without_total` | 112-126 | python |
| `test_oracle_id_outside_the_surface_exits_3_without_total` | 128-136 | python |
| `test_go_shaped_tsv_has_no_suffix` | 138-151 | **multi** (writes a `lang: go` map: Go is not closed, so `net/http.Get` outside the surface is silent) |
| `test_count_lines_append_every_category_to_total` | 153-160 | python (`CATEGORIES`) |

**`Java` (201-358)**. Helpers: `setUp` 202-210, `site` 212-216, `point` 218-221, `run_recall` 223-230, `row` 232-235, `every_form` 237-239, `python` 354-358 (builds a `Recall` fixture).

| Test | Lines | Language |
|---|---|---|
| `test_T27_java_forms_per_kind` | 241-252 | java |
| `test_T27_counted_java_suffix` | 254-264 | java |
| `test_T27_an_oracle_id_outside_the_surface_exits_3` | 266-272 | java |
| `test_T27_hierarchy_members_with_one_label_cover_each_other` | 274-284 | java |
| `test_T27_a_group_is_one_role_and_one_facet` | 286-298 | java |
| `test_T28_the_jdk_line_must_be_the_surfaces_fingerprint` | 300-316 | java (reads `JAVA_HOME` from the Makefile) |
| `test_T28_a_carriage_return_is_refused_never_translated` | 318-336 | java |
| `test_T29_unknown_tags_and_foreign_categories_exit_2` | 338-347 | **multi** (a Python and a Go category are refused on Java) |
| `test_T29_a_jdk_line_is_no_python_tag` | 349-352 | **multi** (java tag on a python map) |

**`JavaScript` (412-748)**. Helpers: `setUp` 416-421, `entries` 423-427, `site` 429-433, `point` 435-438, `run_recall` 440-446, `row` 448-451, `total` 453-456, `syms` 458-461, `overlay` 614-623, `skip_require` 706-709.

| Test | Lines | Language |
|---|---|---|
| `test_JS_T40_forms_per_javascript_kind_and_flag` | 463-477 | **multi** (`forms_for(..., "python")` and `"java"` at :475-477) |
| `test_JS_T68_c67_flags_in_forms` | 479-483 | js |
| `test_JS_T58_node_and_typings_bind_the_oracle_to_the_surface` | 485-503 | js |
| `test_JS_T43_an_oracle_id_outside_the_javascript_surface_exits_3` | 505-511 | js |
| `test_JS_T43_the_oracles_own_not_in_surface_count_is_a_count` | 513-518 | js |
| `test_JS_T82_recall_accepts_the_c99_counts_as_no_site` | 520-534 | **multi** (Go/Python `any`, Python `dunder` and Java `erroneous-supertype` refused, :528-533) |
| `test_JS_T82b_fact_name_skipped_and_fact_lines_are_no_site` | 536-544 | js |
| `test_JS_T41_framework_sites_missed_over_total_beside_the_total` | 546-560 | js |
| `test_JS_T41_a_framework_line_is_no_python_tag` | 562-568 | **multi** |
| `test_JS_T73b_unresolved_specifiers_counted_beside_the_total` | 571-582 | js |
| `test_JS_T42_hierarchy_members_with_one_label_cover_each_other` | 585-596 | js |
| `test_JS_T63b_signature_ids_are_counted_each_in_its_form` | 599-611 | js |
| `test_JS_T95c_recall_refuses_an_overlay_built_from_another_tsv` | 625-636 | js |
| `test_JS_T95e_overlay_records_need_the_overlay` | 639-649 | js |
| `test_JS_T97_recall_two_ways_map_alone_and_with_the_overlay` | 652-663 | js |
| `test_JS_T98b_recall_leaves_skip_literal_sites_out` | 666-685 | js |
| `test_JS_T98b_a_literal_mark_off_the_skip_positions_keeps_the_site` | 687-704 | js |
| `test_JS_T98b_a_point_on_a_skipped_literal_site_is_an_over_match` | 711-720 | js |
| `test_JS_T98b_a_duplicate_or_unknown_literal_line_is_refused` | 722-733 | js |
| `test_JS_T61b_recall_miss_listings_escape_javascript_paths` | 735-748 | js |

**`ExpressRecall` (778-958)** loops over two JS maps, not over languages. Helpers: `setUp` 781-791, `run_recall` 793-798, `express_entries` 800-803, `total` 805-808, `counts` 810-813.

| Test | Lines |
|---|---|
| `test_EX_E30_per_map_filter_and_counts_add_up` | 815-839 |
| `test_EX_E31_a_map_with_no_site_of_its_own_exits_3` | 841-848 |
| `test_EX_E36_typing_headers_are_checked_per_set` | 850-868 |
| `test_EX_E37_the_other_maps_literal_and_count_lines` | 870-889 |
| `test_EX_E33_one_express_point_credits_one_node_site_on_the_express_line_only` | 894-912 |
| `test_EX_E35_claimed_line_tag_counts_and_the_no_callback_row_count` | 914-958 |

**`C9Rows` (971-1001):** `test_EX_E34a_the_c9_rows_are_extracted_and_a_changed_count_fails` 974-1001 (reads `docs/plans/express-map/evidence/c9-rows.tsv`).

**`C9Line` (1044-1124):** helpers `setUp` 1047-1061, `tsv` 1063-1072, `points` 1074-1084, `run_recall` 1086-1094; test `test_EX_E34_the_c9_line_and_its_refusals` 1096-1124.

## Change targets for PHP (C29: "the tests that enumerate languages")

- **New.** A `Php` class with `PHP_SURFACE` (the `# phpstan-stubs:` header and kinds `function`/`method`/`property`/`variable`/`construct`/`stream`), `PHP_ENTRIES` and a `COUNTED_PHP` copy, following the `Java` and `JavaScript` pattern. It should cover:
  - the closed surface (exit 3);
  - the `#phpstan` binding (exit 4: differs, missing, twice, CR);
  - `COUNTED_PHP` in the TOTAL suffix;
  - `forms_for(..., "php")` per kind;
  - `#literal` with `skip_literal` and the `skipped literal` suffix (C42).
- **Extend the multi tests:**
  - JS_T40 :475-477 ("Go, Python and Java keep their own branches"): add a PHP assertion, or leave them;
  - T29 :338-347 and JS_T82 :528-533 (foreign categories): add PHP-only categories, e.g. `stream-wider`, as refused on the other languages, and theirs on PHP;
  - T29 :349-352 and JS_T41 :562-568 (a foreign tag is no Python tag): add `#phpstan` as no python/java/js tag.
- `test_go_shaped_tsv_has_no_suffix` (138-151) stays: Go remains not closed.
- **Make lists.** A `php-test` target (C29) needs a shared-tests list naming `test_recall`, like `JS_SHARED_TESTS` (Makefile:178) and the `java-test` line (Makefile:133).
- **Unchanged under the C29 byte-identical constraint:** the copies `CATEGORIES` (:35-36) and `COUNTED_JAVA` (:197-198) assert the existing tuples. A PHP change must leave them passing.

**Tier:** manual. **Limitations:** the language column was assigned by reading each test's fixture and `lang:` line; I did not read every assertion body. No tests were run.

**SMTC receipt:** `smtc map` / `smtc context from-files` — not run (caller-supplied verdict: SMTC unhealthy); fallback was native `python3 -I` ast/`grep`/`sed`; no SMTC leg ran.
