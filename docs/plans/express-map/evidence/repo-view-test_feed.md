# repo-view: tests/tools/test_feed.py

Gate 3 grounding for E49 (`compose source-sink --by-origin`). Read-only view of
`tests/tools/test_feed.py` (661 lines, branch express-map), taken 2026-10-22.

**How measured.** SMTC was UNHEALTHY per the packet, so this is the native fallback
(manual tier). Declarations and line ranges come from `python3` `ast` over the file
(`lineno`/`end_lineno`); each assertion summary comes from reading the whole file.
`rule` presence comes from `grep -n '"rule"' tools/feed.py` (line 362:
`"rule": r["check_id"].split(".")[-1]`). No test was run.

## Module-level helpers

| Lines | Name | Role | Builds compose records? |
|---|---|---|---|
| 12-18 | `result(path, line, enclosing=None)` | fake engine result (Python `os.system` sink) | no: scan input to feed |
| 21-40 | `feed(results, root, anchors=None)` | runs `tools/feed.py`, returns (records, stats) | yes, indirectly: feed output **carries `rule`** |
| 94-101 | `go_result(...)` | Go engine result (`os/exec.Command`) | no: scan input |
| 158-165 | `java_result(...)` | Java engine result | no: scan input |
| 168-169 | `ctx(kind, name, line)` | enclosing_context entry | no |
| 172-190 | `engine_feed(root, rels)` | pinned engine + rules/java, then feed | yes, indirectly: **carries `rule`** |
| 392-406 | `js_engine_scan(rels)` | pinned engine + `tests/javascript/anchors/execsync.yaml` | no: scan JSON |
| 409-410 | `where(rec, *keys)` | tuple of `where` fields | no |
| 584-590 | `poi(file, line, fn, fline, role, facet, api, col=None, origin="map")` | **hand-built compose record**: `where` + `labels{role,facet,api,origin}` | **yes, NO `rule` field** |
| 593-601 | `compose(recs, *args)` | writes JSONL, runs `tools/compose.py <f> source-sink *args` | runner (always `source-sink`) |
| 604-605 | `GO_PAIR` (constant) | two `poi` records, main.go `handle` source+sink | yes, no `rule` |

Constants: `GO_SRC` 73-91, `COMPOSE` 153, `BIDI` 154, `CONTROLS` 155, `AFIX` 379, `ANCHORS` 381-389.

## Class Python (43-69), T24

| Lines | Test | Asserts |
|---|---|---|
| 46-50 | `test_module_level_match_is_anchored_to_the_module` | no context gives scope module, `<module>`, line 1 |
| 52-59 | `test_python_test_files_are_flagged` | Python test-path flag per path table |
| 61-65 | `test_paths_with_tab_cr_or_lf_are_refused_and_counted` | tab/CR/LF paths dropped; `refused_path`=4, `emitted`=1 |
| 67-69 | `test_go_scan_has_no_refused_path_stat` | Go-only scan prints no `refused_path` |

## Class GoPinned (104-149), T44 (feed side) [KEEP UNCHANGED]

Helpers: `setUp` 107-110 (tmp dir with `main.go`), `where` 112-114.

| Lines | Test | Asserts |
|---|---|---|
| 116-122 | `test_T44_go_test_files_and_testdata_are_flagged_and_nothing_else` | only `_test.go` and `testdata/` are tests |
| 124-142 | `test_T44_go_anchors_enclosing_dollar_f_package_var_and_package` | engine context, `$F` declaration, package-var and package anchors |
| 144-149 | `test_T44_go_stats_hold_no_java_counters` | Go stats are exactly {total, unlabelled, emitted} |

## Class Java (193-376), T31 [KEEP UNCHANGED]

Helpers: `setUp` 197-199, `src` 201-204, `compose` 206-210 (method; writes the
**feed output** to poi.jsonl and runs `compose.py poi.jsonl source-sink`. Those
records **carry `rule`**).

| Lines | Test | Asserts | Runs compose? |
|---|---|---|---|
| 212-219 | `test_T31_java_test_files_are_flagged_by_a_src_test_segment` | only a `src/test/` segment flags Java tests | no |
| 221-239 | `test_T31_code_outside_a_method_is_anchored_to_its_type_and_composes` | `<type>` anchors; compose heads == `["p/X.java:3 X.<type>"]` | yes (feed records, with `rule`) |
| 241-256 | `test_T31_every_jls_unicode_escape_counts_its_file_once_point_or_not` | engine run: 1 point; `unicode_escape_files`=2 | no |
| 258-270 | `test_T31_an_unreadable_scanned_java_file_is_counted_never_clean` | `unreadable_java`=1, no escape counter | no |
| 272-289 | `test_T31_invisible_characters_in_names_are_escaped_and_counted` | names escaped; `invisible_names`=3, `bidi_lines`=1; compose stdout has no bidi/control chars | yes (feed records, with `rule`) |
| 291-306 | `test_T31_a_format_character_the_engine_cut_from_a_name_is_counted` | engine-cut names; `invisible_names`=4 | no |
| 308-350 | `test_T31_any_hidden_character_from_the_methods_first_line_to_the_hit_counts` | `feed.declaration_hides` truth table (imports feed as a module) | no |
| 352-369 | `test_T31_feed_numbers_lines_as_the_engine_does` | LF-only line numbering vs. the engine | no |
| 371-376 | `test_T31_go_and_python_names_are_not_escaped` | Go/Python names raw, no `invisible_names` | no |

## Class JavaScript (413-580), js-map slice 4: T36-T39, T61a, T97b

Helpers: `scan` 570-574, `tsv` 576-580 (temp scan JSON / anchors TSV); `overlay` 554-557 (nested in T97b, scan input).

| Lines | Test | Asserts |
|---|---|---|
| 416-427 | `test_JS_T36_javascript_test_files_are_flagged` | JS test-path flag; Go/Py/Java rules unmoved |
| 429-443 | `test_JS_T37_the_anchor_lister_decides_every_javascript_anchor` | lister anchors win; `js_anchor_mismatch`=1 |
| 445-452 | `test_JS_T37_a_file_the_lister_failed_on_or_never_listed_is_anchored_to_the_module` | unlisted/failed file gives `<module>` 1:1; failure and mismatch counters |
| 454-470 | `test_JS_T37_go_python_and_java_records_are_byte_identical` | adding JS leaves non-JS feed output byte-identical |
| 472-486 | `test_JS_T38_only_a_go_declaration_is_named_by_its_dollar_f` | `$F` naming is Go-only |
| 488-504 | `test_JS_T37_a_malformed_anchors_line_exits_2` | 9 malformed anchors lines exit 2 |
| 506-511 | `test_JS_T37_javascript_points_without_anchors_exit_2` | JS without `--anchors` exits 2 |
| 513-520 | `test_JS_T38_a_javascript_declaration_binding_dollar_f_is_anchored_by_the_lister` | lister beats `$F` for JS |
| 522-529 | `test_JS_T39_javascript_names_are_escaped_and_go_names_are_not` | JS names escaped, Go raw |
| 531-549 | `test_JS_T61a_feed_escapes_by_extension_and_caps_names` | 200-char cap with marker, surrogate-safe cut |
| 551-568 | `test_JS_T97b_an_overlay_record_outside_its_overlay_file_is_dropped_and_counted` | overlay record outside `overlay_file` dropped; `overlay_out_of_scope`=1 |

## Class Compose (608-657), js-map slice 13: T44, T61b, T97c [ALL KEEP UNCHANGED]

All three build records with `poi()` / `GO_PAIR`, which carry **no `rule` field**,
and run module-level `compose(...)` (always `source-sink`).

| Lines | Test | Asserts | compose args |
|---|---|---|---|
| 612-625 | `test_JS_T44_go_and_javascript_records_compose_together` | heads sorted with JS `file:line:col`; Go text byte-identical as suffix; `--json` `function_column` only on JS | none, `--json` |
| 627-641 | `test_JS_T61b_compose_escapes_javascript_names_and_paths_by_extension` | JS names/paths escaped and capped, Go name raw | none, `--json` |
| 643-657 | `test_JS_T97c_source_sink_map_only_drops_overlay_records_first` | `--map-only` gives only `g`; stderr `1 functions (source-sink; ` vs `2 …`; `--json` points carry `origin`; Go records without `labels.origin` count as map | `--map-only`, none, `--json` |

## Where E49 lands

- No `--by-origin` test exists. `grep` finds no `by-origin` in `tools/compose.py`;
  `--map-only` is at compose.py:193.
- Natural home: a new method in class `Compose` after T97c (after line 657), reusing
  `poi(..., origin=...)` and `compose(recs, "--by-origin")`. That is a pure addition,
  so T31 (Java 193-376), T44 (GoPinned 104-149 and Compose 612-625), T61b (627-641)
  and T97c (643-657) stay unchanged.
- Rule-field caveat for E49: `poi()` records have no `rule`; only feed output (the
  `feed`/`engine_feed` paths, used by T31's `Java.compose`) carries `rule`. If
  `--by-origin` keys on or prints `rule`, E49 must add it to its own records (for
  example `dict(r, rule=...)`) rather than change `poi()`. Changing `poi()` would touch
  the records of T44, T61b and T97c.

## Limitations

- Manual tier: native read under the packet's UNHEALTHY SMTC verdict; no structural evidence.
- No tests were run; the assertion summaries are from reading the source.

## SMTC receipt

- smtc (all legs): unsupported. The packet's UNHEALTHY verdict means no SMTC command was run, so the evidence is native fallback.
- native: `python3` ast listing of test_feed.py, run, ok; Read test_feed.py 1-661, run; `grep` of feed.py/compose.py for `rule`/`map-only`, run.
