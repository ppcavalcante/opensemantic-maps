# repo-view: tests/tools/test_lang_javascript.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_lang_javascript.py`
(1291 lines), branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast` and were checked against `grep -n "    def test"`, which
gives 57. The "asserts" lines restate test names and class docstrings; no test body was
read in full. `grep -n "Index(|load_surface|SURFACE"` gives the direct `Index`/surface uses.
impact-1:51-52 is the impact source. Tier: manual. No test was run.

## Constants and helpers

- `SURFACE` 21 (`coverage/javascript-api-surface.txt`, the Node surface; test_generate_javascript
  imports it). `SCRATCH` 22, `ENGINE` 33 (`engine()` 25-30).
- `tmpdir` 39-41. `scratch_map` 44-52 writes `lang: javascript` / `surface: {SURFACE}`
  (51), so every generated fixture map is against the single Node surface.
- `rule_tests` 55-72 (generate, then the engine's test harness). `scan` 75-95 (the pinned
  engine with scan.sh's flags). `scan_fixture` 98-108. `both` 111-113 (one source as a.js
  and a.ts). `feasibility` 1043-1049 (docs/plans/js-map/evidence/feasibility-js.py as a module).
- **Direct `Index` builds over the Node surface only:** 151 (T24), 194 (T24), 489 (T67),
  1192 and 1217 (EngineNameResolution). Also `SplitIndex(load_surface(SURFACE))` at 1102
  (T89) and `NO_IMPORT_FORM ⊆ load_surface(SURFACE)` at 983 (T99).

Legend: **IDX** = builds `javascript.Index` (or a SplitIndex) from the Node surface directly.
Per impact-1:51-52, **every** test here is at risk of moving if `shapes`/`handed_receivers`/
`typed_names`/`producer_patterns`/`import_guard` change unkeyed to Express ids, because
they exercise those shapes on Node entries. None is in the packet's ⚑ list.

## Tests

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 119 | `Guards` (116-127) | `test_JS_T23_an_import_guard_reports_the_use_line_anchored_to_its_function` | T23 | an import guard reports the use line, anchored to its function (`import_guard`) |
| 133 | `Producers` (130-158) | `test_JS_T24_a_member_is_guarded_by_a_module_producing_its_class` | T24 | a member is guarded by a module producing its class (`producer_patterns`) |
| 148 | `Producers` | `test_JS_T24_the_producers_of_a_class_include_the_module_holding_one` | T24 | IDX (151). The producers of a class include the module holding one |
| 167 | `HandedOut` (161-200) | `test_JS_T24_an_https_only_file_reaches_the_incoming_message_it_is_handed` | T24 | an https-only file reaches the IncomingMessage it is handed (`http.createServer(cb)` callback params; C33) |
| 191 | `HandedOut` | `test_JS_T24_https_produces_the_incoming_message_and_http2_does_not` | T24 | IDX (194). https produces IncomingMessage, and http2 does not |
| 213 | `HandedForms` (203-325) | `test_a_request_listener_parameter_reaches_every_ctor_member` | - | a request-listener parameter reaches every ctor member (C133 (b); `handed_receivers`) |
| 234 | `HandedForms` | `test_a_listener_of_a_made_server_or_request_event_reaches_the_members` | - | a listener of a made server, or a `request` event, reaches the members |
| 259 | `HandedForms` | `test_a_connection_listener_parameter_is_the_socket_of_that_server_only` | - | a connection-listener parameter is that server's socket only |
| 281 | `HandedForms` | `test_a_socket_member_does_not_reach_the_stdio_and_terminal_handles` | - | a socket member does not reach the stdio and terminal handles |
| 312 | `HandedForms` | `test_a_server_listener_parameter_is_an_inbound_request_only` | - | a server-listener parameter is an inbound request only |
| 320 | `HandedForms` | `test_a_client_callback_parameter_is_an_outbound_response_only` | - | a client-callback parameter is an outbound response only |
| 338 | `Http2HandedForms` (328-441) | `test_a_compat_listener_parameter_is_the_http2_request_and_response` | - | a compat-listener parameter is the http2 request and response |
| 379 | `Http2HandedForms` | `test_a_stream_listener_parameter_is_the_server_stream` | - | a stream-listener parameter is the server stream |
| 402 | `Http2HandedForms` | `test_a_stream_listener_headers_argument_is_the_inbound_request` | - | a stream listener's headers argument is the inbound request |
| 425 | `Http2HandedForms` | `test_the_compat_events_of_both_servers_and_no_stream_in_a_request_listener` | - | the compat events of both servers, and no stream in a request listener |
| 438 | `Http2HandedForms` | `test_a_server_stream_parameter_carries_no_network_label` | - | a server-stream parameter carries no network label |
| 451 | `Subtypes` (444-495) | `test_JS_T67_an_entry_reaches_a_subtype_without_its_own_entry_and_not_one_with` | T67 | an entry reaches a subtype without its own entry, and not one with (C34 (3)) |
| 465 | `Subtypes` | `test_JS_T67_a_typed_entry_reaches_a_subtype_without_its_own_entry_and_not_one_with` | T67 | the same for a typed entry |
| 486 | `Subtypes` | `test_JS_T67_receivers_skip_a_subtype_with_its_own_entry` | T67 | IDX (489). Receivers skip a subtype with its own entry. `Index.subtypes` crosses `bases=` once two surfaces merge (impact-1:51) |
| 504 | `TypedForms` (498-523) | `test_JS_T22_a_typed_receiver_is_tied_to_its_module` | T22 | the TS typed form ties a receiver to its module (`typed_names`) |
| 529 | `Spellings` (526-576) | `test_JS_T69b_a_static_mixed_rule_matches_the_static_and_the_instance_call` | T69b | a static-mixed rule matches the static and the instance call |
| 540 | `Spellings` | `test_JS_T70b_a_global_name_and_alias_paths_each_give_a_point` | T70b | a global name and alias paths each give a point |
| 554 | `Spellings` | `test_JS_T70b_destructuring_from_a_module_binding_is_a_spelling` | T70b | destructuring from a module binding is a spelling |
| 583 | `Slice8Shapes` (579-900) | `test_JS_T77_a_module_object_member_rule_parses_and_matches` | T77 | a module-object member rule parses and matches |
| 603 | `Slice8Shapes` | `test_JS_T78_calling_a_default_or_export_equals_import` | T78 | calling a default or `export =` import |
| 623 | `Slice8Shapes` | `test_JS_T79_a_commonjs_member_alias_is_a_spelling` | T79 | a CommonJS member alias is a spelling |
| 654 | `Slice8Shapes` | `test_JS_T79_a_commonjs_member_alias_imports_its_module_for_a_receiver` | T79 | a CommonJS member alias imports its module for a receiver |
| 667 | `Slice8Shapes` | `test_JS_T83_members_through_a_global_value` | T83 | members through a global value |
| 687 | `Slice8Shapes` | `test_JS_T83_a_bare_global_qualifier_is_no_read_point` | T83 | a bare global qualifier is no read point |
| 710 | `Slice8Shapes` | `test_JS_T84_import_meta_members` | T84 | `import.meta` members |
| 728 | `Slice8Shapes` | `test_JS_T85_an_event_on_a_receiver_the_file_makes` | T85 | an event on a receiver the file makes |
| 749 | `Slice8Shapes` | `test_JS_T86_an_imported_producer_receiver_is_precise` | T86 | an imported producer's receiver is precise |
| 780 | `Slice8Shapes` | `test_JS_T86_a_bare_maker_is_tied_to_its_own_import` | T86 | a bare maker is tied to its own import |
| 818 | `Slice8Shapes` | `test_JS_T86_a_maker_destructured_from_a_module_binding` | T86 | a maker destructured from a module binding |
| 856 | `Slice8Shapes` | `test_JS_T86_a_reassigned_receiver_is_no_longer_made` | T86 | a reassigned receiver is no longer made |
| 871 | `Slice8Shapes` | `test_JS_T86_default_via_keeps_the_import_form` | T86 | default `via` keeps the import form |
| 888 | `Slice8Shapes` | `test_JS_T87_a_cross_file_re_export_is_out_of_reach` | T87 | a cross-file re-export is out of reach |
| 926 | `NarrowedShapes` (903-970) | `test_JS_T99_fs_write_stream_write_reaches_only_a_write_stream` | T99 | `fs.WriteStream.write` reaches only a WriteStream (C122) |
| 955 | `NarrowedShapes` | `test_JS_T100_incoming_message_headers_reaches_only_an_incoming_request` | T100 | `http.IncomingMessage.headers` reaches only an incoming request. Relevant to Express `req` extending IncomingMessage |
| 975 | `NoImportFormTable` (973-983) | `test_JS_T99_every_no_import_form_id_is_a_committed_surface_id` | T99 | every `NO_IMPORT_FORM` id is in the Node surface (983) |
| 992 | `SkipLiteral` (986-1040) | `test_JS_T23_a_literal_require_specifier_is_no_code_eval_point` | T23 | a literal `require` specifier is no code-eval point (C94) |
| 1006 | `SkipLiteral` | `test_JS_T23_args_are_metadata_and_keep_a_literal_call` | T23 | args are metadata and keep a literal call |
| 1019 | `SkipLiteral` | `test_JS_T23_skip_literal_the_fixtures_cannot_render_is_refused` | T23 | a `skip_literal` the fixtures cannot render is refused |
| 1032 | `SkipLiteral` | `test_JS_T23_skip_literal_on_a_typed_only_entry_is_refused_by_id` | T23 | `skip_literal` on a typed-only entry is refused by id |
| 1057 | `BracketAccess` (1052-1112) | `test_JS_T89_bracket_access_decodes_utf8_and_refuses_c1_controls` | T89 | bracket access decodes UTF-8 and refuses C1 controls (C105) |
| 1068 | `BracketAccess` | `test_JS_T89_a_name_that_is_no_identifier_gets_bracket_access` | T89 | a name that is no identifier gets bracket access |
| 1088 | `BracketAccess` | `test_JS_T89_parsing_no_rule_is_refused` | T89 | parsing no rule is refused |
| 1097 | `BracketAccess` | `test_JS_T89_the_engine_refuses_no_rule_of_the_committed_surface` | T89 | IDX (1102, `SplitIndex`). The engine refuses no rule of the committed Node surface. The Express surface is not covered |
| 1124 | `FixtureSplit` (1115-1162) | `test_the_cap_is_a_fixed_entry_count_whatever_the_rule_file_size` | - | the fixture cap is a fixed entry count, whatever the rule file size (C126 (3)) |
| 1135 | `FixtureSplit` | `test_a_role_with_more_entries_than_the_cap_splits_and_every_file_passes` | - | a role with more entries than the cap splits, and every file passes |
| 1148 | `FixtureSplit` | `test_a_typed_only_entry_beside_another_passes_in_both_extensions` | - | a typed-only entry beside another passes in both extensions |
| 1173 | `EngineNameResolution` (1165-1287) | `test_a_property_destructured_from_its_module_is_a_read_on_that_line` | - | a property destructured from its module is a read on that line |
| 1184 | `EngineNameResolution` | `test_the_destructuring_line_is_predicted_without_a_named_import` | - | IDX (1192). The destructuring line is predicted without a named import |
| 1208 | `EngineNameResolution` | `test_two_entries_sharing_a_module_spelling_predict_each_others_module_lines` | - | IDX (1217). Two entries sharing a module spelling predict each other's module lines |
| 1236 | `EngineNameResolution` | `test_a_member_of_the_module_object_reaches_every_value_typed_as_it` | - | a member of the module object reaches every value typed as it |
| 1258 | `EngineNameResolution` | `test_a_bare_global_call_under_a_named_import_of_its_name_is_the_module_export` | - | a bare global call under a named import of its name is the module export |
| 1272 | `EngineNameResolution` | `test_a_global_member_rule_matches_its_namesake_module_bindings` | - | a global member rule matches its namesake module bindings |

Counts: 57 test methods in 15 classes; 20 carry no T-number. ⚑ CHANGES (packet list):
none. At risk (impact-1:51-52): the whole file, through the shared shape functions. The
direct single-surface `Index` uses are at 151, 194, 489, 1102, 1192 and 1217. No jail test in
this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump; `grep -n "^class |    def test"`;
  `grep -n "Index(|load_surface|SURFACE"`. Fidelity: manual (names, not bodies).
