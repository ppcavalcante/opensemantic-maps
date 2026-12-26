# repo-view: tests/tools/test_jsdeps.py

Express-map Gate 3 grounding. Read-only view of `tests/tools/test_jsdeps.py` (726 lines),
branch `express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's verdict), so this is native evidence
only. Lines come from `python3 ast`. The "asserts" lines restate test names. The ⚑ rows
(T30, T34) were read in full (56-70 and 450-470); impact-1:34/:176 and impact-2:141-142 flag
them. Tier: manual. No test was run.

## Helpers (module level)

`ROOT` 12, `JSDEPS` 13 (tools/jsdeps.py), `MAKE_LOCK` 14 (tools/oracle/javascript/deps/make-lock.py),
`PY` 15, `REGISTRY` 18, `INTEGRITY` 19; `url` 22-23; `line(name, version, link, integrity)` 26-27
(one lock line); `jsdeps(*args)` 30-31; class `Tmp` 34-45 (`setUp`, `tearDown`, `lock`);
`tgz` 91-105; `pkg` 108-113; `sri` 116-117; `openssl` 120-121; class `Server` 124-126 and
`Handler` 129-144 (a TLS test registry); `sha512_of` 427-428; `npm_lock` 431-437; `npm_entry`
440-441; `make_lock` 444-445; `recipes` 636-650 (a Makefile recipe parser); `EXEC_CALLS`
653-655; `PNPM_HEAD` 701, `PNPM_IMPORTER` 702; `pnpm_packages` 705-717; `urllib_path` 720-722.

## Tests

| Line | Class | Test | T | Asserts |
|---|---|---|---|---|
| 56 | `CheckLock` (48-88) | `test_JS_T30_check_lock_refuses_a_bad_line_naming_it` | T30 | ⚑ CHANGES. `check-lock` accepts a **good** lock of `line()` (ms), `@types/express 5.0.6`, `debug 4.4.3-beta.1` and `JSONStream 1.3.5` with exit 0 and empty output (58-60). Then it refuses, naming each, a git or http URL, sha1 or short sha512 integrity, `@types/node`, `typescript`, "a tool package alias" (`types-node-22`), an upper-case scope, a name equal but for case, and more. C14 makes `@types/express` a tool-closure name, so the good line becomes bad. The "a tool package alias" subtest gains the closure names (impact-1:34, impact-2:141) |
| 206 | `Fetch` (147-424) | `test_JS_T31_fetch_checks_the_sha512_and_renames_nothing_on_failure` | T31 | fetch checks the sha512 and renames nothing on failure |
| 248 | `Fetch` | `test_JS_T32_extraction_refuses_escapes_links_and_oversize_and_strips_one_top` | T32 | extraction refuses escapes, links and oversize, and strips one top directory |
| 279 | `Fetch` | `test_JS_T57_a_member_name_with_a_control_bidi_or_tab_is_refused_before_any_write` | T57 | a tar member name with a control, bidi or tab character is refused before any write |
| 289 | `Fetch` | `test_JS_T60a_redirects_and_oversize_bodies_refused_no_exec_bit_no_bin` | T60a | redirects and oversize bodies are refused; no exec bit, no bin |
| 313 | `Fetch` | `test_JS_T55_lock_lines_bound_to_their_tarball` | T55 | lock lines are bound to their tarball |
| 332 | `Fetch` | `test_JS_T33_verify_and_digest_see_any_change_under_the_deps_dir` | T33 | verify and digest see any change under the deps dir |
| 450 | `MakeLock` (448-632) | `test_JS_T34_drops_types_node_and_refuses_git_workspace_links_and_yaml_tags` | T34 | ⚑ CHANGES. make-lock over an npm lock holding ms, `@types/node 24.0.0` (with undici-types), `typescript 5.9.3` and a dev-only entry outputs exactly the ms line. stderr has `dropped: @types/node\t24.0.0` and `dropped: typescript\t5.9.3`, and the output passes `check-lock`. Then git deps, out-of-workspace links and YAML tags are refused. It pins make-lock's `DROP` format; the Express closure needs a drop case (impact-2:142) |
| 508 | `MakeLock` | `test_JS_T72_workspace_packages_left_out_and_their_dependencies_followed` | T72 | workspace packages are left out and their dependencies followed |
| 540 | `MakeLock` | `recorder` (helper) | - | a `--node-bin` dir whose `node` records each call |
| 569 | `MakeLock` | `test_JS_T54_npm_resolve_refuses_before_any_process_and_runs_npm_allowlisted` | T54 | `npm-resolve` refuses before any process, and runs npm with an allowlisted environment |
| 660 | `NoPackageManager` (658-699) | `test_JS_T35_no_package_manager_but_js_tool_and_npm_resolve` | T35 | no Makefile recipe runs a package manager except `js-tool` and npm-resolve |

Counts: 11 test methods. ⚑ CHANGES: T30 (56), T34 (450). No jail test in this file.

## SMTC receipt

- `smtc inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY). Fallback: `python3 ast` dump, `sed -n 56,70p` and `450,470p`. Fidelity:
  manual, no truncation.
