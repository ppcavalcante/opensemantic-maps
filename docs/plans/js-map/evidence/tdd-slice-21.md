# Slice 21: TDD record

One C133 (b) fix in `build/lang/javascript.py`'s fixture prediction, found by a single-file rule test of the regenerated fixtures (slice-21.md Deviations 1). The seam is the one slice 16 used: `generate.build`'s fixture files and the engine's rule test over them (`tests/tools/test_lang_javascript.py`, `rule_tests`), in the class `EngineNameResolution`.

Reproducer, before the fix: `opengrep scan --test --timeout 0 --config rules/javascript/poi-propagator.yaml tests/javascript/generated/poi-propagator/02.js` printed `✖ poi-javascript-propagator-copy--querystring-unescape`, `missed lines: [], incorrect lines: [122]` (and the same for `02.ts`). Line 122 is `unescape(_x);`, written for `globalThis.unescape`; the file's top holds `import { unescape } from 'querystring';` for `querystring.unescape`'s named-import line, so the engine resolves the bare call to that export. `_matchers` treated a module entry's named-import spelling as unique to its entry in a fixture file and predicted it nowhere else.

tdd: EngineNameResolution.test_a_bare_global_call_under_a_named_import_of_its_name_is_the_module_export — red: `AssertionError: Tuples differ: (0, ['01.js: 1/2: 1 unit tests did not pas[584 chars], []) != (2, [], [])` — green: `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_lang_javascript.EngineNameResolution` passed

## C144: the test-only rule-test timing switch

`feasibility-js.py --no-rule-test-timing` skips `rule_tests` (the per-role C66 timing); the GO/STOP verdict reads only the measurement and the shape defects, never those lines. The tests' `run()` passes the switch unless `timing=True`, which only `stop_run()` (T50 and T92) asks for. `good_run()` caches the one input two tests share (T96c's "no rule" test and the new one). No assertion changed. The seam is the script's command line and stdout, as every test in the module uses.

tdd: Measurement.test_JS_T50_the_timing_switch_drops_every_rule_test_line_and_keeps_the_verdict — red: `AssertionError: 2 != 0 : usage: feasibility-js.py [-h] … feasibility-js.py: error: unrecognized arguments: --no-rule-test-timing` — green: `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_feasibility_javascript.Measurement.test_JS_T50_the_timing_switch_drops_every_rule_test_line_and_keeps_the_verdict` passed (99.977 s)

## Rework 1 (security note 9)

With `--no-rule-test-timing` the report now prints `rule-test timing: skipped (C144)`, so a missing timing step is visible. The new line begins `rule-test `, so the earlier switch test's check for no per-role line now matches `^rule-test poi-` (the per-role lines' form), not `^rule-test ` (slice-21.md Rework 1 item 9).

tdd: Measurement.test_JS_T50_a_skipped_timing_step_is_reported — red: `AssertionError: Lists differ: [] != ['rule-test timing: skipped (C144)']` — green: `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_feasibility_javascript.Measurement.test_JS_T50_a_skipped_timing_step_is_reported tests.tools.test_feasibility_javascript.Measurement.test_JS_T50_the_timing_switch_drops_every_rule_test_line_and_keeps_the_verdict` passed
