# repo-view: tests/tools/test_common.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_common.py` (166 lines),
branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. T26 was read
(134-146); impact-1:80-88 is the impact source. Tier: manual. No test was run.

## Helpers

`write` 26-30; each class has a `setUp` (34, 64).

## Tests

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 38 | `ModuleSplit` (33-58) | `test_split_surface_assigns_each_id_its_longest_declared_module` | - | `# split: module` assigns each id its longest declared module |
| 46 | `ModuleSplit` | `test_split_surface_refuses_an_id_with_no_declared_module` | - | a split surface refuses an id with no declared module |
| 52 | `ModuleSplit` | `test_split_surface_refuses_a_module_declared_after_items` | - | a split surface refuses a module declared after items |
| 69 | `VersionsAndGlobs` (61-108) | `test_mypy_versions_order_numerically` | - | mypy versions order numerically |
| 76 | `VersionsAndGlobs` | `test_T23_jdk_versions_order_numerically_and_only_among_themselves` | T23 | jdk versions order numerically and only among themselves |
| 88 | `VersionsAndGlobs` | `test_a_glob_never_compares_versions_of_different_formats` | - | a glob never compares versions of different formats |
| 95 | `VersionsAndGlobs` | `test_a_module_glob_covers_its_own_module_only` | - | a module glob covers its own module only |
| 105 | `VersionsAndGlobs` | `test_a_glob_must_start_with_a_declared_module` | - | a glob must start with a declared module |
| 115 | `PythonNameGroups` (111-129) | `test_same_named_import_members_of_one_module_form_one_group` | (T8, class doc) | `via: import` members sharing a module, member name and label form one group |
| 134 | `JavaScriptVersionsAndNames` (132-162) | `test_JS_T26_node_versions_order_numerically_and_only_among_themselves` | T26 | ⚑ CHANGES (sibling needed). `vkey("node22") < vkey("node26")`, `vkey("node9") < vkey("node22")`, `vkey("node24") == ("node", (24,))`, and `vkey("node22.1")` raises `bad version`. `excluded_by` refuses `since node22` with `as_of jdk27` as "different version formats" and accepts `as_of node26`. A new Express version format (e.g. `express4`) is additive. This test stays green; a sibling test is needed for the new format and for its refusal against `node*` (impact-1:80-85) |
| 148 | `JavaScriptVersionsAndNames` | `test_JS_T27_name_groups_on_a_javascript_map_with_an_import_entry` | T27 | name groups on a javascript map with an import entry |

Counts: 11 test methods. ⚑ CHANGES: T26 (134). No jail test in this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n 134,146p`. Fidelity: manual.
