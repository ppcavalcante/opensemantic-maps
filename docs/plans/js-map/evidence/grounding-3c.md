# Grounding 3c: the three files the overlay changes

sf-repo-view, 2026-10-13, at 190d2c6, for Gate 3 QA finding G3Q-4: declarations and change points of `tools/oracle/javascript/jsmap.js`, `build/lang/javascript.py` and `docs/plans/js-map/evidence/feasibility-js.py`. (The agent's text is saved verbatim by the main agent.)

I read all three files with native reads. You said SMTC is unhealthy and its daemon must not be started, so no SMTC leg ran. All paths are under `<repo>/`.

**1. `<repo>/tools/oracle/javascript/jsmap.js` (1521 lines)**

Declarations:
- 1–58: header comment. Usage for the 5 modes, the 4-column oracle output, the `#count` categories, and exit codes 1, 2, 3 and 4.
- 64–81: pinned versions and constants: `NODE_VERSION`, `TS_VERSION`, `TYPINGS`, `ALLOWED_ENV`, `PLATFORM_ENV`, `SUBSCRIBE`, `UNPRINTABLE`, `NO_DEFAULT_LIB`.
- 88 `guard()`: refuses to start (exit 3) on a wrong environment or the wrong node version.
- 94 `parseArgs`: parses flags against the known and required sets.
- 105 `inside`: tests whether a path lies under a base.
- 108 `loadTool`: loads TypeScript and the three @types/node copies by absolute path (exit 4).
- 135 `readSurface`: reads the surface ids.
- 148 `realDir`: resolves a real directory or fails.
- 162 `readPaths`: reads the `--paths` file (C93).
- 181 `escapeField`: escapes an output field.
- 193 `readList`: reads the `--files` list relative to `--root`.
- 215 `oracle(argv)`: the oracle mode. It builds the jailed host and program, counts augmentations (402–417), walks the root files (419–436), and sorts and prints (437–442).
- 447 `libClosure`: the lib.esnext.d.ts closure (C99 (2)(a)).
- 479 `builtins(argv)`: the builtins mode. Prints the globalThis ids that are language built-ins (C102).
- 560 `idRule(...)`: the id rule. Its helpers are `ofSymbol` 637, `isMemberOwner` 647, `ofOwner` 648 and `ofDecl` (around 660–690).
- 692 `sitesOf(...)`: collects the sites of one file as `[id, form, node, escaped, framework]`. Its inner helpers:
  - `viaDeps` 696: framework test.
  - `typeOf` 719.
  - `inherited` 720: the C63 nearest-pinned-owner walk over base types.
  - `instantiator` 747: C32.
  - `ownerVia` 769.
  - `memberId` 777.
  - `forms` 793: read and write.
  - `emit` 836.
  - `qualifiedBy` 846.
  - `constructed` 858.
  - `visit` 881.
- 966 `ascii`, 971 `encodeKey`: C40 percent-encoding.
- 985–988: `LINES`, `KIND_RANK`, `IMPLIED`, `INTERNAL_EMITTER`.
- 990 `surface(argv)`: the surface mode, one Node line's API.
- 1329 `runtime(argv)`: the runtime mode, each built-in module's enumerable exports.
- 1355–1395: anchor helpers: `NAME_CAP`, `CUT_MARK`, `escapedUnits` 1360, `printName` 1378, `scriptKind` 1388.
- 1395 `spansOf`: function-like spans. `chain` at 1426 names assignment targets.
- 1480 `anchors(argv)`: the anchors mode. Prints `#count anchor-failure` at 1486 and 1492.
- 1500 `USAGE`, 1504 `main`: dispatches the modes at 1507–1511. 1516 is the entry point.

Change points:
- `#file` is printed at 428, inside the root-file loop in `oracle()` (420–436), after the syntactic-error check at 427.
- Site lines come from the loop at 431–435, which calls `sitesOf`:
  - 432 prints `<id> <form> <file> <line>`.
  - 433 prints `#framework`.
  - 434 pushes the `unicode-escape` count.
- `#count` lines:
  - `counts.push` at 263, 293, 408, 411–412, 421, 424, 427, 430 and 434, plus inside `sitesOf` (837, 909, 948, 959).
  - They are formatted at 440, sorted with everything else, and returned at 442.
- Where `#fact` would go: per file, in the same loop next to 428–435. The data must come from `sitesOf`:
  - `emit` (836–840) is the only place a site is pushed. It holds `recv` (the receiver type) but not its owner chain.
  - The owner chain is computed in `inherited` (720–744: walks `recvType` → `getBaseTypes`, `ofSymbol` per pinned type), `instantiator` (747–766) and `ownerVia`/`memberId` (769–788).
  - So `found` (694/839) would have to carry the receiver node and the chain, and a new output line would be added at 431–435.
  - Keep it 4 columns: `read_oracle` in feasibility-js.py rejects any other width (204–205).

**2. `<repo>/build/lang/javascript.py` (1343 lines)**

Values:
- 69 `VIA` (`typed`, `import`, `var`, `ctor`), 70 `VIA_ENUM`, 72 `KINDS`, 77 `IMPLIED`, 80–83 `VALUES`/`FLAGS`/`SPELLINGS`/`TAIL_FLAGS`.
- 114–118: `EXT`, `EXTS`, `LANGUAGES`, `BASE_SURFACE`, `WRITE_ROLES`.
- 120 `GLOBAL`, 121 `MEMBER_KINDS`, 122 `EMITTER`, 125 `SCHEME_ONLY`.
- 126 `RESERVED`: the frozenset of JS reserved words.
- 130 `IDENT`: the identifier regex.
- 142 `HANDED_OUT`, 151 `HELD`, 161 `EXPORT_EQUALS`, 200 `Spelling` (namedtuple), 677 `KEYWORDS`, 1164 `LITERAL_ARG0`.

Functions:
- 86 `parse_detail`, 103 `format_detail`: the surface detail column.
- 167 `rule_id_part`, 175 `_mangle`, 179 `_quoted`, 184 `module_regex`: rule ids and module regexes.
- 207 `class Index`: the surface index.
  - Lookups: `ancestors` 227, `bind_entries` 256, `kind`/`values`/`flags`/`module_of` 274–283.
  - Receivers: `subtypes` 286, `receivers` 298, `has_instances` 314, `producers` 331, `typed_names` 359, `global_chains` 388, `makers` 411, `hops` 462, `owner` 477.
  - Spellings: `module_spellings` 483, `value_spellings` 494, `owner_spellings` 508, `member_aliases` 519.
- 550 `import_guard`; 565–646 producer helpers (`_bound_maker`, `producer_patterns`, `producer_texts`, `producer_regex`, `_bound`); 660 `ctor_receivers`.
- 691 `expression`: a spelling becomes an expression plus its guard.
- 716 `typed_receivers`: the TS-typed `$X` receivers.
- 735 `_decoded`: undoes C40 percent-encoding (strict UTF-8).
- 742 `_event_key`: the decoded event name.
- 747 `_access`: member access text: `.name`, or `[n]`, `['x']` or `["x"]` (C105).
- 767 `uses(sym, idx, write)`: the forms of an id as `[(form, use(expr))]`: call, new, read or write, and event (`$ON("key", ...)`).
- 787 `not_assigned`: the property-read-but-not-assigned clause.
- 802 `literal_call`: the skip_literal (C94) call shape.
- 810 `_core`: one matching clause for a (form, use, expr) triple.
- 826 `_branch`: adds the guard.
- 832 `_member_expr(sym, receiver)`: `receiver + _access(member)`, or the bare receiver for an event.
- 837 `_not_qualifier`: C101.
- 848 `_alias_ok`: C99 (3)(g).
- 858 `shapes(sym, labels, idx, via)`: every branch of one id.
- 920 `matching`, 943 `qualifier`.
- 949–1094: fixture synthesis (`_texts`, `_use_lines`, `_fixture_exprs`, `_typed_texts`, `imports_for`, `_forms`, `_typed_reach`, `synth`).
- 1167 `_regex_of`, 1194 `by_name`, 1200 `_matchers`, 1233 `name_hits`, 1246 `render`, 1300 `_labels`, 1304 `_shown`, 1308 `parent_entry`, 1315 `check_entries`.

Change point (member forms on a receiver):
- No single function takes a receiver and returns the whole member pattern. Inside `shapes` it is the composition `uses` (767) → `_member_expr(sym, recv)` (832) → `_core` (810) → `_branch` (826):
  - 894: `recv_expr = _member_expr(sym, "$X")`, then the `via` blocks: import 895–900, typed 901–905, var 906–909, ctor 910–916.
  - In that composition, `uses` gives call/new/read/write/event and `_access` gives the bracket form.
- `overlay_javascript.py` would make the same calls with `"$R"` or `"$F"` in place of `"$X"`.
- Write is not a separate shape. It is `uses(..., write=True)` for an id in a role from `WRITE_ROLES` (118). A property read also goes through `not_assigned` (787), whose guard must repeat any metavariable the overlay binds.

**3. `<repo>/docs/plans/js-map/evidence/feasibility-js.py` (689 lines)**

Declarations:
- 1–64: docstring describing the procedure for rounds 1–2 (slices 6 and 9).
- 66–83: constants `ROOT`, `LIMIT`, `ADMIT_PERCENT` = 80 (73), `GO_PERCENT` = 90.0 (74), `JSMAP`, `SPELLINGS` (76), `SHAPES` = SPELLINGS + VIA (77), `CLASSES` (78), `ORACLE_FORMS` (80), `C79`, `ES_IMPORT`, `CJS_REQUIRE`.
- 86 `Refused`, 90 `pct`, 96 `node_bin`, 103 `Env` (the D17 allowlisted environments), 133 `log`.
- 139 `built_in_ids`: runs `jsmap.js builtins`.
- 161 `corpus_files`: runs `corpus.py files`.
- 176 `run_oracle`: runs `jsmap.js oracle`.
- 197 `Oracle` (namedtuple), 200 `read_oracle`:
  - Parses `#file`, `#framework`, `#count` and `#unresolved`.
  - Every other `#` tag is ignored silently.
  - Refuses a line that is not 4 columns, and refuses when there are no files or no sites.
- 226 `SplitIndex(js.Index)`: narrows `module_spellings` to `only`.
- 236 `variants`: the read form plus a `+w` write variant.
- 245 `every_id`: every surface id through `shapes`, giving the generator defects, the no-form (C79) ids, and the rules.
- 265 `families`: per id, a table of shape form (`[+w]`) to branches. It refuses when the union of the families is not exactly what `shapes` gives.
- 294 `engine_report`: parses the engine report and lists refused rules.
- 321 `engine_parse`: parses every rule against an empty target (C99 (4)).
- 350 `scan`: chunked `scan.sh` runs.
- 403 `imports_of`, 408 `declaring_module`, 418 `id_modules`.
- 427 `site_class`: the site classes in `CLASSES`.
- 451 `measure`: one corpus.
  - Oracle at 455–456.
  - Pair rules built from `families` at 471–475.
  - Scan at 479.
  - Pair admission (≥80%) at 486–492: the `prec`/`admitted` tables, written to `pairs.tsv`.
  - Per-site rows at 503–508, written to `sites.tsv`.
  - Deciding ceiling at 518–520: excludes framework sites and built-in ids' sites.
  - Per-shape table at 544–551.
  - Corpus pass/fail at 576.
- 582 `rule_tests`: C66 timings.
- 619 `main`: `every_id`, `engine_parse` (shape defects), `measure` per corpus (669), then the report.
  - Shape defects: `defects` is built from the generator defects, `engine_parse` and the per-corpus refusals, and printed at roughly 676–678.
  - The final line is GO only with no failing corpus and no defects.

Change points for a round 3 overlay measurement:
- **Oracle:** `read_oracle` (200–223) needs a `#fact` branch, plus a new `Oracle` field at 197.
- **Rules:** overlay families go into the per-id rule build at 471–475, under a new shape key (`overlay[+w]`) added to `SHAPES` at 77.
  - `families` (265–291) checks that families add up to `shapes` exactly. Overlay branches are outside `shapes`, so they must be added after that check or kept out of it.
- **Scoring:** admission (486–492), site credit (503–508) and the deciding ceiling (518–520) take the new family unchanged. The per-shape report at 544 lists it once it is in `SHAPES`.
- **Verdict and docstring:** a separate "deciding ceiling with overlay" line would sit beside 520. The GO test at 576 would change only if round 3 redefines GO. The docstring (1–64) would need a round 3 paragraph.

Evidence tier: Manual, from text reads only. SMTC was not run because you said it was unhealthy and not to start its daemon. No `sf-smtc-doctor` verdict was supplied.

Limitations: I did not check whether `tools/recall.py` (the 4-column contract) tolerates a new `#fact` tag. The line ranges given for `ofDecl` and for the defect-report lines in `main` are approximate.

SMTC receipt: all legs were skipped because SMTC was declared unavailable. Every fact above comes from native `sed` and `grep` reads.
