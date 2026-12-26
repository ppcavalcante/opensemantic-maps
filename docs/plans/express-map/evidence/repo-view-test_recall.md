# repo-view: tests/tools/test_recall.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_recall.py` (752 lines),
branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. T58, T43 and
T82 (485-534), the JavaScript `setUp` (416-421) and the JS fixture constants (363-400) were
read. impact-2:20-47 and impact-1:36-38, :158 are the impact sources. Tier: manual. No test
was run.

## Fixtures and helpers

- `ROOT` 9, `RECALL` 10 (tools/recall.py), `PY` 13. `SURFACE` 15 (inline Python surface),
  `ENTRIES` 31, `CATEGORIES` 35.
- Java: `FP` 164, `JAVA_SURFACE` 165, `JAVA_ENTRIES` 190, `COUNTED_JAVA` 197.
- JS: `JS_SURFACE` 363 (an inline **single** Node-shaped surface), `JS_ENTRIES` 394,
  and `JS_HEAD` 400 (`#node\tv26.7.0`, `#typings\t6.0.3/26.6.4`, `#file`).
- `load_recall` 403-409 imports recall.py as a module (the `forms_for` seam of T40/T68).
- Per-class helpers: `setUp`, `site`, `point`, `run_recall`, `total`, `row`, `every_form`,
  `entries`, `syms`. In `JavaScript`: `overlay` 614-623 and `skip_require` 706-709.
  `JavaScript.setUp` (416-421) writes `JS_SURFACE` to one `surface.txt`.

## class `Recall` (39-160): Python branch

| Line | Test | T | Asserts |
|---|---|---|---|
| 80 | `test_alias_scores_its_ref_and_call_sites` | - | an alias scores its ref and call sites |
| 85 | `test_write_role_variable_scores_ref_call_and_write` | - | a write-role variable scores ref, call and write |
| 89 | `test_non_write_variable_does_not_score_its_write_row` | - | a non-write variable does not score its write row |
| 93 | `test_write_role_attribute_scores_ref_and_write` | - | a write-role attribute scores ref and write |
| 99 | `test_non_write_attribute_scores_only_ref` | - | a non-write attribute scores only ref |
| 105 | `test_function_value_is_counted_apart` | - | a function value is counted apart |
| 112 | `test_malformed_line_exits_2_without_total` | - | a malformed line exits 2 without TOTAL |
| 128 | `test_oracle_id_outside_the_surface_exits_3_without_total` | - | an oracle id outside the surface exits 3 without TOTAL |
| 138 | `test_go_shaped_tsv_has_no_suffix` | - | a Go-shaped TSV has no suffix |
| 153 | `test_count_lines_append_every_category_to_total` | - | count lines append every category to TOTAL |

## class `Java` (201-358)

| Line | Test | T | Asserts |
|---|---|---|---|
| 241 | `test_T27_java_forms_per_kind` | T27 | Java forms per kind |
| 254 | `test_T27_counted_java_suffix` | T27 | the counted Java suffix |
| 266 | `test_T27_an_oracle_id_outside_the_surface_exits_3` | T27 | an oracle id outside the surface exits 3 |
| 274 | `test_T27_hierarchy_members_with_one_label_cover_each_other` | T27 | hierarchy members with one label cover each other |
| 286 | `test_T27_a_group_is_one_role_and_one_facet` | T27 | a group is one role and one facet |
| 300 | `test_T28_the_jdk_line_must_be_the_surfaces_fingerprint` | T28 | the `#jdk` line must be the surface's fingerprint |
| 318 | `test_T28_a_carriage_return_is_refused_never_translated` | T28 | a carriage return is refused, never translated |
| 338 | `test_T29_unknown_tags_and_foreign_categories_exit_2` | T29 | unknown tags and foreign categories exit 2 |
| 349 | `test_T29_a_jdk_line_is_no_python_tag` | T29 | a `#jdk` line is no Python tag |

## class `JavaScript` (412-748)

| Line | Test | T | Asserts |
|---|---|---|---|
| 463 | `test_JS_T40_forms_per_javascript_kind_and_flag` | T40 | forms per JavaScript kind and flag (via `forms_for`) |
| 479 | `test_JS_T68_c67_flags_in_forms` | T68 | C67 flags in forms |
| **485** | `test_JS_T58_node_and_typings_bind_the_oracle_to_the_surface` | T58 | ⚑ CHANGES (must stay green). Each bad head exits **4** with no TOTAL: typings differs, node differs, no `#node`, no `#typings`, none, **`#node` twice**, a space. With `JS_HEAD`, `child_process.exec` is `(1, 1, 0)`. Structurally, recall.py imports no `subprocess` and calls no `os.system/popen/exec*/spawn*`. If C15's Express typing-set header is a second `#typings` line, the Node map exits 4. This is the R2 witness (impact-2:36, :47; impact-1:36) |
| **505** | `test_JS_T43_an_oracle_id_outside_the_javascript_surface_exits_3` | T43 | ⚑ CHANGES. A TSV site `child_process.nope` (in no surface) exits 3 with no TOTAL and `1 uses resolve to ids not in` on stderr. It stays valid if recall loads both surfaces and the id is still in neither (impact-2:45). It is the test that pins the surface filter (impact-1:158) |
| 513 | `test_JS_T43_the_oracles_own_not_in_surface_count_is_a_count` | T43 | `#count\tnot-in-surface` lines add ` not-in-surface=2` to TOTAL; they are no site |
| **520** | `test_JS_T82_recall_accepts_the_c99_counts_as_no_site` | T82 | ⚑ CHANGES (must stay green). `#count qualifier-read` and `lib-reference` add ` lib-reference=1 qualifier-read=1` without changing the TOTAL before `; counted`. A Go/Python category (`any`, `dunder`, `erroneous-supertype`) exits **2** with `malformed oracle line`. A new oracle category (C16's `express-augment`, C28's closure-only count) exits 2 unless it joins `COUNTED_JS`. This is the R3 witness (impact-2:31, :47) |
| 536 | `test_JS_T82b_fact_name_skipped_and_fact_lines_are_no_site` | T82b | `#count fact-name-skipped` and `#fact` lines are no site (impact-1:38 lists it as at risk) |
| 546 | `test_JS_T41_framework_sites_missed_over_total_beside_the_total` | T41 | the `framework` line prints missed/total framework sites beside TOTAL (impact-1:37 lists it as at risk: `#framework` source moves) |
| 562 | `test_JS_T41_a_framework_line_is_no_python_tag` | T41 | `#framework` is no Python tag |
| 571 | `test_JS_T73b_unresolved_specifiers_counted_beside_the_total` | T73b | unresolved specifiers are counted beside TOTAL |
| 585 | `test_JS_T42_hierarchy_members_with_one_label_cover_each_other` | T42 | hierarchy members with one label cover each other |
| 599 | `test_JS_T63b_signature_ids_are_counted_each_in_its_form` | T63b | signature ids are counted, each in its form |
| 625 | `test_JS_T95c_recall_refuses_an_overlay_built_from_another_tsv` | T95c | recall refuses an overlay whose `# tsv-sha256:` is another TSV's |
| 639 | `test_JS_T95e_overlay_records_need_the_overlay` | T95e | overlay records need `--overlay` |
| 652 | `test_JS_T97_recall_two_ways_map_alone_and_with_the_overlay` | T97 | recall two ways: map alone (`--map-only`) and with the overlay |
| 666 | `test_JS_T98b_recall_leaves_skip_literal_sites_out` | T98b | `skip_literal` sites leave the denominator (impact-2:27-28: shared-TSV `#literal` lines from another map exit 2) |
| 687 | `test_JS_T98b_a_literal_mark_off_the_skip_positions_keeps_the_site` | T98b | a literal mark off the skip positions keeps the site |
| 711 | `test_JS_T98b_a_point_on_a_skipped_literal_site_is_an_over_match` | T98b | a point on a skipped literal site is an over-match |
| 722 | `test_JS_T98b_a_duplicate_or_unknown_literal_line_is_refused` | T98b | a duplicate or unknown `#literal` line is refused. An Express-id `#literal` is "unknown" to the Node map (impact-2:27-28) |
| 735 | `test_JS_T61b_recall_miss_listings_escape_javascript_paths` | T61b | miss listings escape JavaScript paths |

Counts: 39 test methods (Recall 10, Java 9, JavaScript 20). ⚑ CHANGES: T58 (485), T43 (505),
T82 (520); T58 and T82 must keep passing unchanged. All JS tests use one inline surface and
one `#node`/`#typings` head (`JS_HEAD`). No jail test in this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n` of 1-38, 362-421, 485-534.
  Fidelity: manual.
