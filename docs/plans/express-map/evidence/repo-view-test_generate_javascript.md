# repo-view: tests/tools/test_generate_javascript.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_generate_javascript.py`
(115 lines), branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names and class
docstrings. Tier: manual. No test was run.

## Tests

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 24 | `Languages` (21-40) | `test_JS_T21_a_javascript_rule_lists_typescript_and_javascript` | T21 | a javascript map's rule lists `languages: [typescript, javascript]` |
| 36 | `Languages` | `test_JS_T21_go_python_and_java_rules_keep_their_one_language_and_ids` | T21 | go, python and java rules keep their one language and ids |
| 46 | `RuleIds` (43-81, C62) | `test_JS_T21b_no_two_surface_ids_give_one_rule_id` | T21b | no two surface ids give one rule id (the engine refuses `:`, `%`, `$` in ids) |
| 65 | `RuleIds` | `test_JS_T21b_an_event_whose_key_holds_a_dot_and_a_colon_loads_and_passes` | T21b | an event whose key holds a dot and a colon loads and passes |
| 89 | `FixturesPerExtension` (84-111, C41) | `test_JS_T22_a_typed_only_entry_is_ruleid_in_ts_and_ok_in_js` | T22 | a typed-only entry is `ruleid` in `.ts` and `ok` in `.js` fixtures. impact-1:52 lists it as at risk if `shapes`/`typed_names` change unkeyed to Express |

Counts: 5 test methods. The packet lists none of them as pinning Express-changed behaviour.
T22 (89) is at risk only through lang/javascript.py's shared shape code (impact-1:52).
T21b (46) loads only `SURFACE` (imported at 18 from test_lang_javascript.py:21, i.e.
`coverage/javascript-api-surface.txt`, the Node surface), so rule-id uniqueness over
Express ids, or across both surfaces, is not covered. No jail test in this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump. Fidelity: manual.
