# repo-view: tests/tools/test_overlay_javascript.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_overlay_javascript.py`
(443 lines), branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. The module
constants (20-32), `build` (76-82), T93 (136-145), T95 (274-290), T95b (327-342) and the
start of T95d (360-368) were read. impact-1:38, :52 and impact-2:59-65 are the impact
sources. Tier: manual. No test was run.

## Module constants and helpers

- `BUILDER` 23 (`build/overlay_javascript.py`). `SURFACE` 24 (`coverage/javascript-api-surface.txt`,
  the Node surface only). `FIX` 25 (`tests/javascript/overlay`). `SCRATCH` 26.
- `WRITESTREAM` 29-30: `globalThis.NodeJS.WriteStream`'s **Node-only** owner chain, as
  the oracle prints it (T90).
- `engine` 33-38; `scratch_root` 50-58; `tearDownModule` 61-62; `write_map` 65-73 (a JS map,
  one entry per row).
- `build(root, tsv, entries="surface", built_ins=None, surface=SURFACE)` 76-82 runs the builder
  with `--root`, a **single** `--surface`, `--entries` and an optional `--built-ins`.
- `built` 85-91; `walk` 94-102; `scan` 105-130 (tools/scan.sh under SCAN_FILES); `fact_tsv`
  259-265 (a TSV of given `#fact` lines plus `#file` lines). `Hostile.assertRefused` 271-272.

## Tests

All 15 are ⚑ CHANGES as the T93-T95 family. They pass one `--surface SURFACE`, the Node
surface (76-80), and `#fact` owner chains of Node ids only. If the oracle's `ownerChain`
lists Express owners first (C39), `Entries.select` (overlay_javascript.py 169-175) must skip
them so that these stay green. impact-1:38 counts 21 `#fact` references in this file;
impact-2:59.

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 136 | `Receiver` (134-225) | `test_JS_T93_a_receiver_fact_gives_one_rule_on_its_file_with_the_nearest_entry` | T93 | ⚑ On `recv/` with a map of `stream.Writable.write` (file-write) and `globalThis.NodeJS.WriteStream.write` (log-write), a receiver fact gives one rule, scoped to its file, carrying the **nearest** entry in the owner chain. c.ts has no fact and gets no rule |
| 169 | `Receiver` | `test_JS_T93d_the_overlay_writes_every_member_form_on_the_fact_names` | T93d | ⚑ the overlay writes every member form (`receiver_forms`) on the fact names (impact-1:52) |
| 200 | `Receiver` | `test_JS_T93_a_module_owner_fact_reaches_the_module_functions` | T93 | ⚑ a module-owner fact reaches the module's functions |
| 210 | `Receiver` | `test_JS_T93c_every_surface_id_gives_one_result_per_site_with_the_oracle_id` | T93c | ⚑ every surface id gives one result per site, with the oracle's id (engine scan) |
| 231 | `Call` (229-256) | `test_JS_T94_a_call_fact_matches_its_callee_in_its_file_only` | T94 | ⚑ a call fact matches its callee in its own file only |
| 245 | `Call` | `test_JS_T94_a_call_fact_keeps_the_entry_skip_literal` | T94 | ⚑ a call fact keeps the entry's `skip_literal` |
| 274 | `Hostile` (269-389) | `test_JS_T95_fact_text_never_becomes_pattern_text` | T95 | ⚑ Fact names such as `$a`, `$X` and `$FN` become escaped `metavariable-regex` values (`^(\$a)(?:\?\.)?$`, `^(\$FN\|\$X)$`), never pattern text. Exactly 2 rules |
| 315 | `Hostile` | `test_JS_T95_a_root_exclude_naming_a_component_of_the_root_path_is_refused` | T95 | ⚑ a root exclude naming a component of the root path is refused |
| 327 | `Hostile` | `test_JS_T95b_a_stale_or_mixed_tsv_is_refused_and_a_good_one_is_hashed` | T95b | ⚑ A fact for a file with no `#file` line is refused. An overlay whose facts select no entry exits non-zero with empty stdout. A good TSV gives `# tsv-sha256: <sha256 of the TSV>` in the header. If the shared TSV gains Express lines, this hash changes for both maps (impact-1:38) |
| 344 | `Hostile` | `test_JS_T95b_a_tsv_that_is_no_utf8_is_refused` | T95b | ⚑ a TSV that is not UTF-8 is refused |
| 353 | `Hostile` | `test_JS_T95b_a_repeated_fact_is_refused` | T95b | ⚑ a repeated fact is refused |
| 360 | `Hostile` | `test_JS_T95d_the_builder_backstops_the_oracle` | T95d | ⚑ pm2's oracle lines (`backstop/pm2.tsv`) under another corpus's root are refused, as are a symlinked fact file and a directory fact file. It also passes a fixture `backstop/surface.txt` as `--surface` (impact-2:59) |
| 395 | `Scope` (393-440) | `test_JS_T93b_a_rule_is_scoped_to_its_fact_file_and_a_glob_name_is_refused` | T93b | ⚑ a rule is scoped to its fact file, and a glob name is refused |
| 417 | `Scope` | `test_JS_T93b_a_backslash_in_a_fact_path_is_refused` | T93b | ⚑ a backslash in a fact path is refused |
| 428 | `Scope` | `test_JS_T93b_a_top_level_directory_name_holding_a_glob_character_is_refused` | T93b | ⚑ a top-level directory name holding a glob character is refused |

Counts: 15 test methods. ⚑ CHANGES: all of T93-T95 (packet list). The most direct
dependencies on the single Node surface are T93, T94, T95b and T95d (impact-2:59). No jail
test in this file, though T95/T95d are hostile-input refusals.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n` of 20-32, 76-82, 136-145, 274-290,
  327-342, 360-368. Fidelity: manual.
