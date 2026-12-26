# repo-view: tests/tools/test_jsmap.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_jsmap.py` (1358 lines),
branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. Each "asserts" line restates the test name, which is a
statement of the behaviour asserted. **Flagged** rows (marked ⚑ CHANGES) and T11a were read
in full, and their notes come from the body. The flags follow impact-1.md (34, 36-39, 175-176).
Tier: manual. No test was run.

Legend: ⚑ CHANGES = pins behaviour the Express design changes (impact-1/impact-2).
JAIL = the jail test family (T11a).

## Helpers (module level)

`pinned_node_bin` 20-23 (the Makefile's `NODE_BIN`); `NODE_BIN` 26, `NODE` 27, `HAVE_NODE` 28,
`HAVE_TOOL` 29, `needs_js` 33 (skip decorator); `scrubbed_env` 36-40 (C55 allowlist env);
`run_jsmap` 43-48; `scratch` 54-58 and `tearDownModule` 61-63; `oracle_args` 66-80 and
`oracle` 83-84 (the oracle argv; they take `tool`, `surface`, `deps`, `files`); `rows` 87-88;
`sites` 91-93 (`{(id, form, file, line)}`); `counts` 96-98 (`#count` lines); `tree` 534-540;
`tagged` 543-545 (`<tag>` lines such as `#framework`, `#unresolved`); `SURFACE` 772;
`WRITESTREAM_CHAIN` 777; `facts` 780-788 (`#fact` lines); `surface_ids` 964-966; `_SURFACE` 969;
`surface_run` 972-976; `surface_rows` 979-992; `parts` 995-996; `AFIX` 1127; `anchors`
1130-1140; `spans` 1143-1146; `BUILTINS_SURFACE` 1294-1297; `builtins` 1300-1303.

Constants with constant names: `ROOT` 14, `JSMAP` 15, `TOOL` 16 (tools/oracle/javascript),
`FIX` 17 (tests/javascript/oracle).

## class `Oracle` (102-531)

| Line | Test | T | Asserts |
|---|---|---|---|
| 107 | `test_JS_T7_basic_fixture_equals_expected_tsv` | T7 | the basic fixture's oracle output equals its expected TSV |
| 112 | `test_JS_T7_named_sites_and_no_module_object_read` | T7 | named sites are listed, with no site for a module-object read |
| 128 | `test_JS_T8_event_key_from_the_signature_never_from_argument_text` | T8 | an event key comes from the signature, never from the argument text |
| 136 | `test_JS_T8_internal_event_emitter_events_take_the_receivers_class` | T8 | internal EventEmitter events take the receiver's class (instantiator path; impact-1:37 lists it as at risk) |
| 151 | `test_JS_T8_a_string_bracket_subscription_is_a_member_call_and_an_event` | T8 | `x['on']('e')` is a member call and an event |
| 160 | `test_JS_T8_a_union_receiver_with_no_single_class_is_counted_not_named` | T8 | a union receiver with no single class is counted, not named |
| 171 | `test_JS_T9_membership_by_real_path_not_by_name` | T9 | pinned membership is by real path, not by name (impact-1:36 lists it as at risk) |
| 180 | `test_JS_T11a_jail_probes_counted_nothing_outside_read` | T11a | **JAIL.** On `jail/root`, only line 2's `fs.readFileSync` is a site. Lines 3-4 (a relative path out, a symlink out) are `#count refused-path`. Every file column is `src/a.js` or `-`. Line 5's package, found only above the root, is `#unresolved evilpkg`. No `outside`/`evil`/`Cannot`/`TS` text appears on stdout |
| 202 | `test_JS_T11a_content_request_outside_the_roots_exits_1` | T11a | **JAIL.** `/// <reference path="/etc/hosts">` exits 1 with empty stdout and `refused-read` on stderr |
| 208 | `test_JS_T11a_stderr_paths_are_escaped` | T11a | **JAIL.** A refused read's path on stderr is escaped (`\u001b[31mRED.d.ts`); stderr is printable ASCII only |
| 223 | `test_JS_T11a_listed_path_resolving_outside_the_root_exits_1` | T11a | **JAIL.** A listed symlink resolving outside the root exits 1 |
| 229 | `test_JS_T11a_a_list_with_no_existing_file_is_refused` | T11a | **JAIL.** `--files` that is empty or lists no existing file exits 1 (`--files lists no existing file`) |
| 238 | `test_JS_T11a_a_listed_file_given_twice_is_refused` | T11a | **JAIL.** The same file listed twice, directly or through an in-root symlink, exits 1 (`more than once`) |
| 250 | `test_JS_T13_unicode_escape_resolved_and_counted` | T13 | unicode escapes in names are resolved and counted |
| 256 | `test_JS_T14a_limit_kills_the_oracle_exit_124_and_no_stdout` | T14a | the run limit kills the oracle with exit 124 and no stdout |
| 270 | `test_JS_T15a_refuses_a_polluted_environment` | T15a | the oracle refuses a polluted environment |
| 287 | `test_JS_T15a_test_helper_never_passes_the_parent_environment` | T15a | the test helper never passes the parent environment |
| 303 | `fake_tool` (helper) | - | builds a tool root whose `typescript/package.json` says `ts_version` and whose `typescript.js` writes a marker if loaded. It holds **only** typescript, no `@types/node` aliases |
| 314 | `test_JS_T52_decoy_typescript_above_the_tool_is_never_loaded` | T52 | ⚑ CHANGES. A decoy typescript above `--tool` gives exit 4, stderr matching `typescript`, and no load. Once loadTool needs the Express aliases (C14), the exit-4 reason can move from typescript to the aliases; the regex `^jsmap: .*typescript` pins the reason (impact-1:34, :175) |
| 325 | `test_JS_T52_wrong_typescript_version_exits_4_without_loading_it` | T52 | ⚑ CHANGES. A fake tool with TS 6.0.2 exits 4, with no stdout, never loaded. Depends on the order of loadTool's checks |
| 332 | `test_JS_T52_requires_only_node_builtins_or_paths_under_the_tool` | T52 | ⚑ CHANGES. jsmap.js has no `import`, only `node:` literal requires, and exactly **one** computed require, `path.join(under('typescript'...`. Loading Express typings by require would break the count of 1 |
| 343 | `test_JS_T57_an_unprintable_path_is_fatal_never_printed` | T57 | an unprintable path is fatal and is never printed |
| 365 | `test_JS_T57_site_and_file_lines_name_only_listed_files` | T57 | site and `#file` lines name only listed files |
| 376 | `test_JS_T52_js_tool_refuses_an_npm_other_than_the_pinned_one` | T52 | ⚑ CHANGES (as part of T52). `make js-tool NPM_VERSION=0.0.0` fails with `is not 0.0.0`, and `node_modules/.package-lock.json`'s mtime is unchanged. Runs `make`; touches the tool package that C14 extends |
| 389 | `test_JS_T59_two_typings_roots_exit_1` | T59 | ⚑ CHANGES (family). The `tworoots` fixture exits 1 with `@types/node root` on stderr: exactly one Node typings root |
| 395 | `test_JS_T59_no_lib_esnext_in_the_program_exits_1` | T59 | ⚑ CHANGES. Builds a fake tool by copying only `@types/node`, `undici-types`, the `types-node-22/24` package.json files and `typescript.js`, with no `lib.*.d.ts`, and expects exit 1 with `lib.esnext.d.ts`. If loadTool requires the Express aliases, it exits 4 before the lib check and this test breaks (impact-1:34, :175) |
| 411 | `test_JS_T59_no_default_lib_and_declare_global_counted` | T59 | `no-default-lib` and `declare-global` are `#count` lines, and the lib still loads |
| 419 | `test_JS_T7_destructured_and_bracketed_properties_are_read_sites` | T7 | destructured and bracketed properties are read sites |
| 433 | `test_JS_T7_assignment_and_for_of_destructuring_are_read_sites` | T7 | assignment and for-of destructuring are read sites |
| 445 | `test_JS_T62_aliases_resolved_and_export_equals_elided` | T62 | aliases are resolved and `export =` is elided |
| 459 | `test_JS_T63a_signature_ids` | T63a | signature ids |
| 476 | `test_JS_T6_runtime_lists_each_builtin_modules_own_exports` | T6 | `runtime` lists each builtin module's own exports |
| 494 | `test_JS_T6_runtime_refuses_node_options` | T6 | `runtime` refuses `NODE_OPTIONS` |
| 503 | `test_JS_T15b_surface_and_runtime_refuse_a_polluted_environment` | T15b | ⚑ CHANGES (family). `runtime` and `surface --node 26` exit 3 on `npm_config_registry`, `NODE_OPTIONS`, `NODE_PATH` or `JSMAP_*`, naming the variable. A new Express surface mode needs the same refusal |
| 513 | `test_JS_T15b_surface_and_runtime_check_the_tool_pin` | T15b | ⚑ CHANGES. With `fake_tool("6.0.2")`, `runtime` and `surface --node 22` exit 4 without loading. The exit-4 reason moves if alias checks precede the TS check (impact-1:34, :39, :175) |
| 523 | `test_JS_T65a_error_file_and_semantic_file` | T65a | `error-file` and `semantic-file` counts |

## class `DepsOracle` (549-691): --deps, --paths, #framework, #unresolved

Fixture: `basic/a.ts`. `deps/node_modules/fakeexp` declares `Request extends
http.IncomingMessage` and `Response extends http.ServerResponse`. The class constant
`FRAMEWORK` (559-560) is the exact four-line `#framework` set: `IncomingMessage.on`,
`event:data` at line 4, `ServerResponse.write` at line 5, and `IncomingMessage.headers` at line 6.

| Line | Test | T | Asserts |
|---|---|---|---|
| 562 | `test_JS_T10_one_typings_root_through_a_dependency_and_its_events_marked` | T10 | ⚑ CHANGES. Exit 0 with exactly the pinned @types/node root (C24). `http.IncomingMessage.event:data` at a.ts:4 is a site **and** a `#framework` line. `#framework` comes from `fromDeps`; once Express typings are tool-pinned, not under `--deps`, the tag's source changes (impact-1:37) |
| 568 | `test_JS_T12_a_node_member_through_a_framework_type_is_marked` | T12 | ⚑ CHANGES. `http.IncomingMessage.headers` at a.ts:6 is a read site. `#framework` **equals** `FRAMEWORK` exactly, and every `#framework` line has its site line (impact-1:37) |
| 577 | `test_JS_T64_inherited_ids_through_a_framework_type_and_a_node_type` | T64 | ⚑ CHANGES. `http.ServerResponse.write` at a.ts:5 is a site and `#framework`. `fs.WriteStream.write` at b.js:4 is a site. No Node receiver (b.js, or a.ts lines 9 and 11) is ever `#framework` (impact-1:37) |
| 587 | `deps_tree` (helper) | - | `<base>/node_modules/sibling` decoy beside a deps dir |
| 606 | `test_JS_T53_bare_specifiers_resolve_in_the_deps_only` | T53 | bare specifiers resolve in `--deps` only (impact-1:36: the resolver must route Express names to the tool) |
| 624 | `test_JS_T56_augmentations_from_dependency_typings_counted_never_sites` | T56 | augmentations from dependency typings are counted, never sites (impact-1:36) |
| 641 | `test_JS_T73a_unresolved_bare_specifiers_counted_and_paths_resolve_workspace_packages` | T73a | unresolved bare specifiers are counted, and `--paths` resolves workspace packages (impact-1:36) |

## class `Slice7Oracle` (695-769)

| Line | Test | T | Asserts |
|---|---|---|---|
| 702 | `test_JS_T74_a_lib_reference_outside_the_tool_adds_no_lib` | T74 | a lib reference outside the tool adds no lib |
| 720 | `test_JS_T74b_the_lib_set_is_decided_by_real_path` | T74b | the lib set is decided by real path |
| 737 | `test_JS_T75_a_new_site_names_the_class_constructed` | T75 | a `new` site names the class constructed (impact-1:37 lists it as at risk) |
| 754 | `test_JS_T76_a_bare_global_that_only_qualifies_a_surface_member_is_no_site` | T76 | a bare global that only qualifies a surface member is no site |

## class `Facts` (792-961): `#fact` lines (C107, C108, C111)

| Line | Test | T | Asserts |
|---|---|---|---|
| 799 | `test_JS_T90_a_receiver_fact_names_the_chain_and_its_owners_never_a_line` | T90 | a receiver fact names the owner chain, never a line (impact-1:38 lists it as at risk: `ownerChain`) |
| 826 | `test_JS_T90d_a_union_gives_its_common_owners_and_a_subclass_its_node_chain` | T90d | a union gives its common owners, and a subclass its Node chain (impact-1:38) |
| 844 | `test_JS_T90b_a_name_the_chain_predicate_refuses_is_counted_never_printed` | T90b | a name the chain predicate refuses is counted, never printed (impact-1:38) |
| 856 | `test_JS_T90c_the_fact_predicate_is_javascript_pys_and_node_heads_get_none` | T90c | the fact predicate is javascript.py's, and Node heads get none (impact-1:38) |
| 893 | `test_JS_T90c_a_path_holding_a_tab_is_refused_and_gets_no_fact` | T90c | a path holding a tab is refused and gets no fact |
| 926 | `test_JS_T90e_a_deps_interface_member_redeclaring_a_node_member_gets_the_node_site` | T90e | ⚑ CHANGES. C117: with `--deps facts/redecl-deps`, expresslike's `interface Req extends http.IncomingMessage` redeclares `url`/`method`/`setTimeout`. The test pins the **exact** site list for `src/redecl/a.ts`: url 6/10/14, method 7/15, setTimeout 13, `http.Server` new 8/9. It also pins the exact `#framework` list, the same eight. The Node attribution of Express-redeclared members is the C117 path the design moves to tool-pinned Express typings (impact-1:37) |
| 955 | `test_JS_T91_a_call_fact_names_a_binding_every_use_of_which_is_one_node_function` | T91 | a call fact names a binding every use of which is one Node function (impact-1:38) |

## class `Surface` (1000-1124): `surface --node N`

impact-1:39 says these must stay byte-identical when an Express surface mode is added.

| Line | Test | T | Asserts |
|---|---|---|---|
| 1005 | `test_JS_T1_surface_ids_kinds_and_exact_details` | T1 | surface ids, kinds and exact details |
| 1049 | `test_JS_T1_a_module_object_gives_one_id_in_22_and_26` | T1 | a module object gives one id in 22 and in 26 |
| 1065 | `test_JS_T2_events_from_event_maps_and_no_unescaped_dot_after_event` | T2 | events come from event maps, with no unescaped dot after `event:` |
| 1084 | `test_JS_T3_events_folded_from_22_literal_and_union_overloads` | T3 | events are folded from Node 22's literal and union overloads |
| 1096 | `test_JS_T4_inherited_subclass_rows` | T4 | inherited subclass rows |
| 1106 | `test_JS_T5_type_facts` | T5 | type facts (`type=`, `returns=`, ...) |
| 1114 | `test_JS_T69a_static_and_instance_name_is_one_static_mixed_row` | T69a | a static and instance name is one `static-mixed` row |
| 1120 | `test_JS_T70a_global_and_alias_spellings` | T70a | global and alias spellings |

## class `Anchors` (1150-1287): `jsmap.js anchors`

| Line | Test | T | Asserts |
|---|---|---|---|
| 1156 | `test_JS_T16_probe3_and_red_team_f5_shapes` | T16 | function spans for the probe-3 and red-team F5 shapes |
| 1176 | `test_JS_T16_positions_are_lf_lines_and_utf8_byte_columns` | T16 | positions are LF lines and UTF-8 byte columns |
| 1199 | `test_JS_T17_reserved_and_unprintable_names_are_escaped` | T17 | reserved and unprintable names are escaped |
| 1220 | `test_JS_T18_a_file_too_deep_to_parse_is_counted_and_the_others_listed` | T18 | a file too deep to parse is counted and the others listed |
| 1227 | `test_JS_T11b_anchors_read_only_the_listed_files` | T11b | anchors read only the listed files (the anchors-side jail) |
| 1245 | `test_JS_T11b_a_non_canonical_list_line_exits_1_in_both_modes` | T11b | a non-canonical list line exits 1 in both modes |
| 1259 | `test_JS_T11b_a_listed_symlink_out_of_the_root_exits_1` | T11b | a listed symlink out of the root exits 1 |
| 1265 | `test_JS_T15c_anchors_refuse_a_polluted_environment` | T15c | anchors refuse a polluted environment |
| 1273 | `test_JS_T15c_test_helper_runs_anchors_without_the_parent_preload` | T15c | the test helper runs anchors without the parent's preload |

## class `Builtins` (1307-1320)

| Line | Test | T | Asserts |
|---|---|---|---|
| 1309 | `test_JS_T88_builtins_lists_the_ids_whose_declarations_all_lie_in_the_lib` | T88 | `builtins` lists the ids whose declarations all lie in the lib |
| 1314 | `test_JS_T15f_builtins_refuses_a_polluted_environment` | T15f | `builtins` refuses a polluted environment |

## class `Literal` (1324-1354): `#literal` (C121, C128 (2))

| Line | Test | T | Asserts |
|---|---|---|---|
| 1329 | `test_JS_T98_the_oracle_marks_literal_arguments` | T98 | the oracle marks literal arguments |
| 1341 | `test_JS_T98_a_literal_mark_needs_every_call_of_its_line_literal` | T98 | a literal mark needs every call on its line to be literal |

## Summary of flags

- ⚑ CHANGES, packet list: T10 (562), T12 (568), T52 (314, 325, 332, 376), T59 (389, 395),
  T64 (577), T90e (926), T15b (503, 513).
- Named as at risk in impact-1 but not in the packet list: T8 (136), T9 (171), T53 (606),
  T56 (624), T73a (641), T75 (737), T90/T90b/T90c/T90d/T91 (799-961), and the Surface
  class T1-T5, T69a, T70a (1000-1124).
- Jail test: **T11a**, six methods in `Oracle` (180, 202, 208, 223, 229, 238). The anchors-side
  counterpart is T11b (1227-1263).
- Counts: 73 test methods in 8 classes (Oracle 35, DepsOracle 6, Slice7Oracle 4, Facts 7,
  Surface 8, Anchors 9, Builtins 2, Literal 2), counted from the ast dump.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY; daemon not started). Fallback: `python3 ast` dump; native `sed -n` reads of
  180-248, 303-417, 503-585 and 926-953. Fidelity: manual, no truncation.
