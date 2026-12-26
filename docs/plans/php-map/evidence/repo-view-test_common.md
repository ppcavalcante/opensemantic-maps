# repo-view: tests/tools/test_common.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

HEAD `4fb96b6`, **manual tier** (SMTC not run, by your instruction; ast listing plus a full Read). The file has 219 lines. It skips without PyYAML (`:7-12`) and puts `build/` on `sys.path` (`:13`).

## Declarations

| Declaration | Lines | Purpose | Enumerates |
|---|---|---|---|
| `SPLIT` | 16-23 | a module-split Python surface fixture | — |
| `write(text)` | 26-30 | writes a temp surface file, returns its path | — |
| class `ModuleSplit` | 33-58 | `load_surface` on a `# split: module` surface | — |
| · `setUp` | 34-36 | writes `SPLIT` | — |
| · `test_split_surface_assigns_each_id_its_longest_declared_module` | 38-44 | longest declared module wins; `split_api` | — |
| · `test_split_surface_refuses_an_id_with_no_declared_module` | 46-50 | an undeclared module is a `ValueError` with file:line | — |
| · `test_split_surface_refuses_a_module_declared_after_items` | 52-58 | `# package` after items is refused | — |
| class `VersionsAndGlobs` | 61-108 | `vkey`, `excluded_by`, `glob_covers` | — |
| · `setUp` | 64-67 | loads `SPLIT` | — |
| · `test_mypy_versions_order_numerically` | 69-74 | `mypy` and `go` order; a bare `2.3.1` is a bad version | **version formats** (`go`, `mypy`) |
| · `test_T23_jdk_versions_order_numerically_and_only_among_themselves` | 76-86 | `jdk` order; other formats are not `jdk` (`:79`: `go1.27`, `v27.0.0`, `mypy27.0.0`); `jdk27.1` is bad; `NAME_KINDS["java"]` | **version formats**; **`NAME_KINDS`** (`:86`) |
| · `test_a_glob_never_compares_versions_of_different_formats` | 88-93 | `go1.2` against `as_of mypy2.3.1` is refused | **version formats** (cross-format) |
| · `test_a_module_glob_covers_its_own_module_only` | 95-103 | `os.*` does not cover `os.path.join` | — |
| · `test_a_glob_must_start_with_a_declared_module` | 105-108 | `os*` and `*` are refused | — |
| class `PythonNameGroups` | 111-129 | T8 (C43): `via: import` name groups | — |
| · `test_same_named_import_members_of_one_module_form_one_group` | 115-129 | `common.name_groups` on a Python doc | indirectly `NAME_KINDS["python"]` (an `import` entry) |
| class `JavaScriptVersionsAndNames` | 132-162 | the JS `vkey` format and name groups | — |
| · `test_JS_T26_node_versions_order_numerically_and_only_among_themselves` | 134-146 | `node` order; `node22.1` is bad; `node` against `jdk` is refused | **version formats** (`node`, `jdk`) |
| · `test_JS_T27_name_groups_on_a_javascript_map_with_an_import_entry` | 148-162 | JS name groups; `NAME_KINDS["javascript"]` | **`NAME_KINDS`** (`:162`) |
| class `ExpressVersions` | 165-182 | E16 | — |
| · `test_EX_E16_express_majors_order_and_validate_as_of` | 168-182 | `express` order; `express` against `node` is refused; `as_of` checked against the JS schema branch with `jsonschema` | **version formats** (`:170-175`); **schema branch** (`:176-182`) |
| class `ExpressCallback` | 185-215 | E27 | — |
| · `test_EX_E27_callback_parser_round_trips_every_committed_row_and_refuses_bad_text` | 188-215 | `parse_callback`/`format_callback` round-trip on the committed Express surface | — |

## PHP change targets
- **`vkey` format** `php7.4`…`php8.6` (C22). Add a PHP test beside `:69-74`/`:134-146`: order (`php7.4` < `php8.6`), a malformed spelling refused (the accepted grammar is Gate 3's choice), and `php` against another format refused, as in `:88-93`/`:141-144`. `:79`'s list of "other" formats could also gain `php8.6`.
- **`NAME_KINDS["php"]`**. Assert its value as `:86`/`:162` do. This is needed only if a PHP entry can carry `via: import`; `common.py:228` raises `KeyError` otherwise (`build/common.py:30-32`).
- **Schema branch.** A PHP analogue of `:176-182` (a `php8.6` `as_of` valid on the `php` branch, a non-`php` format invalid) if the PHP branch constrains `as_of`.
- `PythonNameGroups` and `JavaScriptVersionsAndNames.T27`: a PHP name-group case only if PHP has an `import`-style name form (C24 does not obviously give one; Gate 3 decides).

## Check of the Gate 2 grounding (§9 item 23)
`:70-82`, `:135` (vkey) and `:86`, `:162` (NAME_KINDS) match HEAD. Missing from the grounding: `:170-175` (the Express `vkey` format) and `:176-182` (a schema-branch check). Both are enumeration sites.

---
