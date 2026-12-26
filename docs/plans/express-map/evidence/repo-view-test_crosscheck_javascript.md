# repo-view: tests/tools/test_crosscheck_javascript.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_crosscheck_javascript.py`
(458 lines), branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. The module
header (1-37), `run` (56-69) and T51 "absent names" (146-172) were read; impact-2:150-158
is the impact source. Tier: manual. No test was run.

## What it tests and how

- The subject is **not** a tools/ script. `SCRIPT = docs/plans/js-map/evidence/crosscheck-javascript.py` (19).
- `SURFACE = coverage/javascript-api-surface.txt` (21), the Node surface only. `MAP_TEXT`
  (25-) is a fixed scratch map whose `surface:` is the same file. `_MAP` (35) caches its path.
- `run(*dirs_files, extra)` (56-69) writes temporary rules directories and runs
  `SCRIPT --map <scratch map> --surface SURFACE --rules <dirs>` with cwd ROOT. It uses
  the working-tree layout: no git object store (impact-2:156).
- Helpers: `setUpModule` 38-41, `tearDownModule` 44-45, `rule` 48-53, `names` 72-74,
  `CrossCheck.ok` 79-81, `CrossCheck.expansion_rule` 390-394.

## Tests (all in class `CrossCheck`, 77-454; every one is T51)

| Line | Test | Asserts |
|---|---|---|
| 83 | `test_JS_T51_a_member_through_a_require_binding_is_classified` | a member through a `require` binding is classified |
| 93 | `test_JS_T51_each_state_shows_and_an_unreviewed_id_counts` | each state (mapped/excluded/unreviewed) shows, and an unreviewed id counts |
| 122 | `test_JS_T51_global_names_resolve_through_their_spellings` | global names resolve through their spellings |
| **146** | `test_JS_T51_absent_names_say_whether_their_module_is_in_the_surface` | ⚑ CHANGES. The exact stdout list includes `absent\texpress\tjavascript/x.yaml\tno surface module` and `absent\tlodash\t...\tno surface module`, with the counts `absent\t3` and `absent of a surface module\t1`, against the Node surface. With an Express surface given to the script, `express` becomes a surface module and this line and the counts change (impact-2:153) |
| 174 | `test_JS_T51_named_imports_and_deep_chains_reach_their_module` | named imports and deep chains reach their module |
| 199 | `test_JS_T51_a_member_of_an_unbound_receiver_is_ambiguous` | a member of an unbound receiver is ambiguous |
| 222 | `test_JS_T51_metavariable_names_take_their_regex_values` | metavariable names take their regex values |
| 263 | `test_JS_T51_unread_lists_each_unbound_member_no_module_has` | `unread` lists each unbound member no module has |
| 278 | `test_JS_T51_each_rules_directory_and_language_spelling_is_read` | each rules directory and language spelling is read (temp rule dirs; impact-2:156) |
| 286 | `test_JS_T51_odd_rule_files_are_skipped_and_counted` | odd rule files are skipped and counted |
| 304 | `test_JS_T51_nothing_to_check_or_no_map_is_a_refusal` | nothing to check, or no map, is a refusal |
| 315 | `test_JS_T51_nesting_too_deep_is_a_clean_refusal` | nesting too deep is a clean refusal |
| 322 | `test_JS_T51_a_lowercase_dollar_name_is_a_literal_identifier` | a lowercase `$name` is a literal identifier |
| 340 | `test_JS_T51_an_open_member_of_an_unbound_receiver_is_counted` | an open member of an unbound receiver is counted |
| 352 | `test_JS_T51_members_after_a_call_result_are_counted` | members after a call result are counted |
| 362 | `test_JS_T51_a_global_with_an_unknown_member_names_the_member_absent` | a global with an unknown member names the member absent |
| 377 | `test_JS_T51_rules_that_name_nothing_are_a_refusal` | rules that name nothing are a refusal |
| 384 | `test_JS_T51_yaml_documents_that_hold_no_rules_are_skipped_and_counted` | YAML documents holding no rules are skipped and counted |
| 396 | `test_JS_T51_metavariable_expansion_is_deduplicated_and_capped` | metavariable expansion is deduplicated and capped |
| 407 | `test_JS_T51_a_yaml_alias_is_a_refusal` | a YAML alias is a refusal |
| 416 | `test_JS_T51_a_symlinked_rule_file_is_skipped_and_counted` | a symlinked rule file is skipped and counted (temp rule dirs; impact-2:156) |
| 432 | `test_JS_T51_a_null_rules_list_is_skipped_and_counted` | a null `rules:` list is skipped and counted |
| 440 | `test_JS_T51_the_cap_counts_the_receivers_values_and_modules` | the cap counts the receivers, values and modules |

Counts: 23 test methods, all T51. ⚑ CHANGES: 146, which pins `express` as "no surface module".
Structurally, every test passes the single Node `--surface` and runs on the working tree.
A git-backed mode (C20's `git show f0a382de:<path>`) needs its own fixture repo, and the
working-tree mode must stay (impact-2:156). No jail test in this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n` of 1-37, 56-69, 146-172.
  Fidelity: manual.
