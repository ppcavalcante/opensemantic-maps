# repo-view: tests/tools/test_corpus.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_corpus.py` (389 lines),
branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. T49 was read in
full (309-329); impact-2:95, :197 discuss it. Tier: manual. No test was run.

## Helpers

`git` 22-24; class `Tmp` 27-64 (`setUp` 28, `tearDown` 35, `write_config` 38, `corpus` 48,
`repo` 53: a committed git repo at `corpus/<name>`).

## Tests

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 72 | `Validation` (67-83, T19) | `test_invalid_fields_exit_2_naming_the_field` | (class T19) | invalid corpus.yaml fields exit 2, naming the field, before git is touched |
| 95 | `Verify` (86-234, T20) | `test_clean_tree_at_the_pin_passes` | (T20) | a clean tree at the pin passes |
| 100 | `Verify` | `test_pin_mismatch_exits_1` | (T20) | a pin mismatch exits 1 |
| 108 | `Verify` | `test_modified_file_exits_1` | (T20) | a modified file exits 1 |
| 115 | `Verify` | `test_untracked_file_exits_1` | (T20) | an untracked file exits 1 |
| 131 | `Verify` | `test_change_hidden_by_skip_worktree_exits_1` | (T20) | a change hidden by skip-worktree exits 1 |
| 134 | `Verify` | `test_change_hidden_by_assume_unchanged_exits_1` | (T20) | a change hidden by assume-unchanged exits 1 |
| 137 | `Verify` | `test_edit_laundered_by_a_clean_filter_is_refused` | (T20) | an edit laundered by a clean filter is refused |
| 149 | `Verify` | `test_quoted_names_are_hashed_literally` | (T20) | quoted names are hashed literally |
| 165 | `Verify` | `test_index_entry_that_is_not_a_regular_file_is_refused` | (T20) | an index entry that is not a regular file is refused |
| 185 | `Verify` | `test_repo_local_fsmonitor_never_runs` | (T20) | a repo-local fsmonitor never runs |
| 196 | `Verify` | `test_inherited_git_dir_is_ignored` | (T20) | an inherited `GIT_DIR` is ignored |
| 210 | `Verify` | `test_symlinked_corpus_dir_is_refused` | (T20) | a symlinked corpus dir is refused |
| 222 | `Verify` | `test_ignored_in_scope_file_never_listed` | (T20) | a git-ignored in-scope file is never listed (C40) |
| 230 | `Verify` | `test_zero_in_scope_files_is_an_error` | (T20) | zero in-scope files is an error |
| 240 | `JavaCorpus` (237-279) | `test_T32_java_corpus_files_and_langs` | T32 (java-map) | a java corpus's `files` and `langs`. **Note:** 275 asserts `by_name["remoting"][1:] == (...)`, an open slice over every field after `name` (`Corpus = collections.namedtuple("Corpus", "name repo commit langs paths exclude")`, tools/corpus.py:21; read). Appending a corpus field, even last with a default, changes this tuple and breaks the test unless the default is excluded from it. impact-2:95 cites :272 here |
| 286 | `JavaScriptCorpus` (282-329) | `test_JS_T45_javascript_corpus_lists_sources_never_declaration_files` | T45 | a javascript corpus lists its eight source extensions, never `.d.ts` files |
| 309 | `JavaScriptCorpus` | `test_JS_T49_pm2_and_verdaccio_pinned_and_verified` | T49 | ⚑ CHANGES (pins the shape). `corpus.load(corpus.yaml)` gives pm2 and verdaccio with `c[1:4] == (url, commit, ["javascript"])`, which is a **positional** slice. It checks pm2's `paths`, and verdaccio's `paths` and `exclude` exactly. For each corpus it runs `corpus.py verify <name>`, or skips when the corpus is not fetched; `JS_REQUIRED` turns the skip into a failure. A new corpus field must be appended last to keep `[1:4]` valid (impact-2:95-98). A growthbook pin test of the same shape is new (impact-2:197) |
| 335 | `HostilePaths` (332-385, T21) | `test_only_regular_py_files_are_listed_and_refusals_are_counted_not_named` | (T21) | only regular files are listed, and refusals are counted, not named |
| 370 | `HostilePaths` | `test_name_that_is_not_utf8_is_refused` | (T21) | a name that is not UTF-8 is refused |

T-numbers in parentheses come from the class docstring, not the method name.
Counts: 20 test methods. ⚑ CHANGES: T49 (309), with the positional `[1:4]` at 314 and 316. Also at risk: T32 (240) through the open `[1:]` at 275.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n 309,329p`. Fidelity: manual.
