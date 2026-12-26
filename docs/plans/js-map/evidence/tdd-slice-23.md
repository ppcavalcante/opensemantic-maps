# Slice 23: tdd cycles

C133 (b): a red-first change to `build/lang/javascript.py`'s fixture prediction (`_matchers`).

tdd: tests.tools.test_lang_javascript.EngineNameResolution.test_two_entries_sharing_a_module_spelling_predict_each_others_module_lines — red: `FAILED (failures=3)`, `AssertionError: Items in the second set but not the first: 'console.log' 'globalThis.Console.log'` (subtests `def_console.log(_x);`, `_cj.log(_x);`, `require('console').log(_x);`) — green: `.venv/bin/python -m unittest tests.tools.test_lang_javascript -k test_two_entries_sharing -k test_the_destructuring_line` passed (`Ran 2 tests`, `OK`)
