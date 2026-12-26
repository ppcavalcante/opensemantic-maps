# repo-view: tests/tools/test_feed.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. **Verdict: FAILED (no SMTC run).** The file is 710 lines and has not changed since `9fb65b7`. It runs under `make check` through `Makefile:133` (`JAVA_REQUIRED` list) and `:178` (`JS_SHARED_TESTS`). Tests that run the pinned engine (`engine_feed`, `js_engine_scan`) are marked **[engine]**.

## Module-level declarations

| Declaration | Lines | Purpose | Callers |
|---|---|---|---|
| `ROOT`, `FEED` | 8, 9 | Paths | `FEED`: `:32`, `:184`, `:263`, `:310`, `:460`, `:462`, `:499`, `:507` |
| `result(path, line, enclosing)` | 12-18 | A synthetic Python-shaped engine result | about 40 sites, e.g. `:47`, `:58`, `:95`, `:159`, `:421`, `:448`, `:540`, `:555` |
| `feed(results, root, anchors)` | 21-40 | Runs feed as a subprocess and returns (records, stats). Writes `"errors": []` (`:25`) | `:47`, `:58`, `:63`, `:68`, `:121`, `:128`, `:146`, `:218`, `:224`, `:275`, `:373`, `:421`, `:426`, `:431`, `:448`, `:484`, `:518`, `:525`, `:540`, `:558`, `:567` |
| `GO_SRC` | 73-91 | Go fixture source | `:110` |
| `go_result(...)` | 94-101 | A Go-shaped result | `:121`, `:129-134`, `:146`, `:374`, `:457`, `:481`, `:525` |
| `COMPOSE`, `BIDI`, `CONTROLS` | 153-155 | Path to compose; character sets | `:209`, `:597`; `:288` |
| `java_result(...)` | 158-165 | A Java-shaped result | `:218`, `:226-231`, `:276-279`, `:458`, `:478` |
| `ctx(kind, name, line)` | 168-169 | An `enclosing_context` entry | `:213`, `:223`, `:230`, `:276-280`, `:373-374` |
| `engine_feed(root, rels)` | 172-190 | Pinned engine with `rules/java`, then feed | `:252`, `:304`, `:367` |
| `AFIX`, `ANCHORS` | 379, 381-389 | JS anchor fixture directory and lister TSV | `:400`, `:403`, `:431`; `:431`, `:518` |
| `js_engine_scan(rels)` | 392-406 | Pinned engine with `execsync.yaml` | `:430` |
| `where(rec, *keys)` | 409-410 | Projects `where` fields | `:432`, `:450`, `:485`, `:519`, `:544` |
| `poi(...)` | 584-590 | A synthetic feed record for compose | `:604-605`, `:613-617`, `:632-633`, `:644-647`, `:663` |
| `compose(recs, *args)` | 593-601 | Runs compose `source-sink` as a subprocess | `:618`, `:623`, `:635`, `:640`, `:648`, `:653`, `:657`, `:681`, `:685`, `:692`, `:701`, `:704` |
| `GO_PAIR` | 604-605 | A Go source and sink pair | `:618`, `:623`, `:634`, `:656-657` |
| `if __name__` | 709-710 | `unittest.main()` | — |

## Test classes and methods

"Languages/extensions" marks the tests that enumerate languages or extensions.

| Class.method | Lines | Checks | Languages/extensions |
|---|---|---|---|
| **Python** (T24) | 43-69 | | |
| `test_module_level_match_is_anchored_to_the_module` | 46-50 | `.py` with no context → `<module>`, 1, `module`. This is the model for a PHP `<file>` test | `.py` |
| `test_python_test_files_are_flagged` | 52-59 | Python `is_test` path table | `.py` (11 paths) |
| `test_paths_with_tab_cr_or_lf_are_refused_and_counted` | 61-65 | `refused_path` | `.py`, `.go` |
| `test_go_scan_has_no_refused_path_stat` | 67-69 | Counter absent at zero | `.go` |
| **GoPinned** (T44) | 104-149 | `setUp` 107-110, `where` 112-114 (called at `:136`) | |
| `test_T44_go_test_files_and_testdata_are_flagged_and_nothing_else` | 116-122 | Go `is_test`, including `tests/` and `src/test/` → False | `.go` (9 paths) |
| `test_T44_go_anchors_enclosing_dollar_f_package_var_and_package` | 124-142 | Go anchor branches, including `None` / `package` | `.go` |
| `test_T44_go_stats_hold_no_java_counters` | 144-149 | **Exact stats dict** `{"total":2,"unlabelled":2,"emitted":2}` at `:147` | `.go` |
| **Java** (T31) | 193-376 | `setUp` 197-199, `src` 201-204, `compose` 206-210 (called at `:237`, `:285`) | |
| `test_T31_java_test_files_are_flagged_by_a_src_test_segment` | 212-219 | Java `is_test` table | `.java` (8 paths) |
| `test_T31_code_outside_a_method_is_anchored_to_its_type_and_composes` | 221-239 | `<type>` anchor and compose | `.java` |
| `test_T31_every_jls_unicode_escape_counts_its_file_once_point_or_not` [engine] | 241-256 | `unicode_escape_files` | `.java` |
| `test_T31_an_unreadable_scanned_java_file_is_counted_never_clean` | 258-270 | `unreadable_java`; `paths.scanned` includes `.go` | `.java`, `.go` |
| `test_T31_invisible_characters_in_names_are_escaped_and_counted` | 272-289 | `visible()`, counters, compose output free of BIDI/CONTROLS | `.java` |
| `test_T31_a_format_character_the_engine_cut_from_a_name_is_counted` [engine] | 291-306 | `invisible_names` | `.java` |
| `test_T31_any_hidden_character_from_the_methods_first_line_to_the_hit_counts` | 308-350 | `declaration_hides` called directly | `.java` |
| `test_T31_feed_numbers_lines_as_the_engine_does` [engine] | 352-369 | LF-only line numbering | `.java` |
| `test_T31_go_and_python_names_are_not_escaped` | 371-376 | Names unescaped, no counter | `.py`, `.go` |
| **JavaScript** (js-map slice 4) | 413-580 | Helpers `scan` 570-574 (called at `:460`, `:462`, `:499`, `:507`) and `tsv` 576-580 (called at `:463`, `:500`) | |
| `test_JS_T36_javascript_test_files_are_flagged` | 416-427 | JS `is_test` table, plus an "others do not move" table at `:424-427` | `.js`, `.ts`, `.mjs`, `.tsx`; others `.go`, `.py`, `.java` |
| `test_JS_T37_the_anchor_lister_decides_every_javascript_anchor` [engine] | 429-443 | Lister anchors, `js_anchor_mismatch` | `.js` |
| `test_JS_T37_a_file_the_lister_failed_on_or_never_listed_is_anchored_to_the_module` | 445-452 | `<module>` fallback, failure count | `.js`, `.ts` |
| `test_JS_T37_go_python_and_java_records_are_byte_identical` | 454-470 | Other languages' stdout unchanged by JS; **exact stats** at `:470` | `.py`, `.go`, `.java`, `.js` |
| `test_JS_T38_only_a_go_declaration_is_named_by_its_dollar_f` | 472-486 | `$F` is Go only | `.py`, `.java`, `.go` |
| `test_JS_T37_a_malformed_anchors_line_exits_2` | 488-504 | `load_anchors` exits 2 | `.js` |
| `test_JS_T37_javascript_points_without_anchors_exit_2` | 506-511 | `--anchors` required | `.js` |
| `test_JS_T38_a_javascript_declaration_binding_dollar_f_is_anchored_by_the_lister` | 513-520 | — | `.js` |
| `test_JS_T39_javascript_names_are_escaped_and_go_names_are_not` | 522-529 | `js_name` by extension | `.js`, `.go` |
| `test_JS_T61a_feed_escapes_by_extension_and_caps_names` | 531-549 | Escape and `NAME_CAP`/`CUT_MARK`, surrogate pair | `.ts`, `.js` |
| `test_JS_T97b_an_overlay_record_outside_its_overlay_file_is_dropped_and_counted` | 551-568 | `overlay_out_of_scope`, absent at zero (`:568`) | `.ts` |
| **Compose** (js-map slice 13) | 608-706 | | |
| `test_JS_T44_go_and_javascript_records_compose_together` | 612-625 | Join key with column; Go lines byte for byte | `.go`, `.js` |
| `test_JS_T61b_compose_escapes_javascript_names_and_paths_by_extension` | 627-641 | `shown()` by extension; Go name not escaped | `.ts`, `.js`, `.go` |
| `test_JS_T97c_source_sink_map_only_drops_overlay_records_first` | 643-657 | `--map-only` | `.ts`, `.go` |
| `test_EX_E49_source_sink_by_origin` | 659-706 | By-origin stems (`javascript`, `javascript-ext-express`), mixed, other, total (`:681-692`); plain listing unchanged (`:693-706`) | `.ts`, by stem |

## PHP change targets in this file

These are tests the PHP change must keep green, and natural homes for new rows:
- **C27 `is_test`:** a PHP table modelled on `:52-59`, `:116-122` and `:212-219`. Add `.php` rows to the "others do not move" table at `:424-427` and the Java and Go tables as needed. Existing tables must not flip: `src/test/x.go`, `pkg/tests/x.go` and `tests/X.java` stay False.
- **C27 anchors:** a `<file>` test modelled on `:46-50` and `:124-142`, including the `[class K]` constant-initialiser case if the program design decides one (see the feed doc).
- **C37 `errors`:**
  - The helpers `feed()` (`:25`), `scan()` (`:573`) and the inline JSON at `:261` all write `"errors": []`. A PHP test needs a non-empty `errors`.
  - The exact-stats asserts at `:147` and `:470`, and the absence asserts at `:69`, `:149`, `:270` and `:568`, fail if the new counter is printed at zero.
- **C38 escaping:**
  - Extend T39 (`:522-529`) and T61a (`:531-549`) with `.php`/`.phtml`.
  - Extend Compose T61b (`:627-641`).
  - The Go, Python and Java non-escape pins (`:371-376`, `:522-529`, `:634-639`) must stay as they are.
  - Add a `<`-prefix case.
- **Stem:** E49 (`:659-706`) is unaffected by adding `php` (`compose.py:189`). A PHP by-origin case would be new.
- **Byte-identity:** T37 byte_identical (`:454-470`) is the model for "PHP added, other languages unchanged".

## Gate 2 line check

- §9 item 28 "`tests/tools/test_feed.py:659-692`: the by-origin stems": the method is **`:659-706`**. `:659-692` is the by-origin part; `:693-706` checks that the plain listing is unchanged.
- Nothing else in §6 cites this file.

## Limitations

Manual tier. Tests were not run, so pass or fail state is not known. [engine] tests depend on the pinned binary, which was not checked.

## SMTC receipt

- All SMTC legs: **refused** (the caller declared SMTC unhealthy and said not to call it). Fallback: native `Read`, `grep -n`, `python3 -I` ast. Manual evidence, verdict FAILED.
