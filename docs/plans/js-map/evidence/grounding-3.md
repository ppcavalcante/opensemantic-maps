# Gate 3 grounding (2026-10-08)

Read-only dispatches, saved verbatim by the main agent. SMTC's structural core fails in this repository on the intentional C22 fixture, so most of each section is Manual tier.

---

## sf-repo-view: build layer

**Verdict: PARTIAL.** The required SMTC context leg failed on the known fixture. Two file-scoped SMTC legs ran, and everything else comes from reading the files directly (Manual tier). Every file in scope has a declarations list, and each of the five questions has an answer with file:line.

## build/generate.py (243 lines)
**Declarations:** `HEADER` 23, `_Dumper` 26, `_ENGINE_WORDS` 39, `_engine_non_string` 43, `_str` 63 (registered at 68), `dump_rules` 71, `rule_id` 77, `build` 81, `check` 205, `main` 230, the `__main__` guard 242. SMTC `inspect file` gave the same first five, zero-based (HEADER at 22).

**Q1. Where `languages` is set:** `generate.py:122`, `"languages": [lang], "severity": "INFO", ...`, where `lang = doc["lang"]` (83) and `lg` is imported at 84.
- **Change point:** `"languages": list(getattr(lg, "LANGUAGES", (lang,)))`. Go, Python and Java define no `LANGUAGES`, so their output stays byte-identical and `make generate --check` (205-227) stays green. `javascript.py` would declare `LANGUAGES = ("typescript", "javascript")`, as C3 and C19 require.
- `rule_id` (77-78) still uses `lang`, giving `poi-javascript-…`. It only turns `/` into `_` and `.` into `-`, so `fs/promises.readFile` becomes `…--fs_promises-readFile`. Any other character in an id, such as `:`, passes straight into the rule id.

**Q1. How `EXT` is used:** it is a single string, used in two places.
- `188`: generated fixtures are written as `tests/<stem>/generated/poi-<role>/{i:02d}.{lg.EXT}`.
- `194`: the hand-written fixture for tricky entries is looked up as `tests/<stem>/poi-<role>.{lg.EXT}`.

As written, one map produces fixtures in exactly one extension. The test harness does not care about extensions: `tools/test-rules.sh:22-23` picks up `tests/$lang/$base.*` and `generated/$base/*`, so `.js` and `.ts` files would both run.

To produce both from one map:
- **188:** loop over `getattr(lg, "EXTS", (lg.EXT,))` (for example `01.js` and `01.ts`), and pass the extension to `lg.render`. TS-only typed forms must not be annotated `ruleid:` in the `.js` file, so the two renders differ.
- **194:** the tricky-fixture check would have to accept a hand fixture in any of the extensions.
- **139/155:** the `fixture_items` split hook is per role, not per extension, so it needs no change. The `check` diff (218-223) also works unchanged.

I have not checked how the engine parses a `.ts` target against a rule listing both languages. That belongs to the C20 probe.

**Other hooks the JS module must meet:**
- `BASE_SURFACE` (89-90)
- `Index` (91)
- the optional `bind_entries` (92-94); C34(3)'s subtype expansion would sit behind it, as Java's `receivers` does
- `VIA` (104)
- `matching` (108)
- `fixture_items` (139)
- `by_name` (147)
- `imports_for` (157)
- `qualifier` (158)
- `synth` (171)
- `name_hits` and `WRITE_ROLES` (176-177)
- `render` (189)

## build/common.py (185 lines)
**Declarations:** `ROOT` 5, `Sym` 8 (`owner` 19, `member` 23), `PKG_NAMES` 27, `NAME_KINDS` 30, `split_api` 34, `vkey` 57, `load_roles` 70, `load_surface` 74, `surface_header` 102, `load_map` 119, `labels_of` 123, `pkg_of_pattern` 130, `glob_covers` 146, `excluded_by` 154, `name_groups` 173.

**Q2. `vkey` (57-67):** four formats.
- `go(\d+)(?:\.(\d+))?()$`
- `v(\d+)\.(\d+)\.(\d+)` (not end-anchored)
- `mypy(\d+)\.(\d+)\.(\d+)$`
- `jdk(\d+)$`

**Change point:** add `("node", r"node(\d+)$")` to the tuple at 62-63. Without it, `node22` raises `bad version`. No existing pattern matches a string starting with `n`, so nothing collides. `excluded_by` (164-167) refuses to compare a `since` and an `as_of` in different formats, so surface `since` values must also be spelled `nodeN`, including C36(4)'s built-ins at `node22`.

**Q2. `NAME_KINDS` (30-31):** keyed by `lang`. `name_groups` reads `NAME_KINDS[doc["lang"]]` at 182, but only when an entry has `via: import`, because the `and` short-circuits. A `javascript` key is needed to avoid a KeyError once any JS entry uses `import`. Its value should be the JS member kinds (method/property/event, whatever names the C33 surface uses).

**Q2. Module names containing `/`:** the JS surface must be a `# split: module` surface.
- The Go-style `split_api` path (48-54) requires an uppercase letter after the dot. It would fail on `fs/promises.readFile`, because `str.index` raises `ValueError` once no dots remain.
- With `packages` set (42-47), `split_api` walks dots from right to left and returns the longest declared module, so `fs/promises.readFile` gives `('fs/promises', 'readFile')` even when `fs` is also declared. `/` is safe.
- `surface_header` (112-116) only returns a package set for split-module surfaces; otherwise it returns `('go', None)`.
- `pkg_of_pattern` (135-139) needs `pat.startswith(m + ".")`, so `fs/promises.*` scopes correctly.
- `# package` lines must have exactly four whitespace-separated tokens (`load_surface:83`), and must come before every item (86-87).

**Q2. Characters safe in an id:**
- **Tab:** forbidden. Each row is split into exactly five tab-separated fields (`load_surface:92`).
- **Leading `#`:** forbidden. Such a line is read as a comment (90), so a TS private name `#x` cannot start an id.
- **`.`:** it is the separator. `Sym.member` is `name.split(".")[-1]` and `owner` is `rsplit(".", 1)` (19-24). So `fs.ReadStream.on:data` gives member `on:data` and owner `ReadStream`, but an event key that contains a dot would be split wrongly. `diagnostics_channel`-style names such as `http.server.request.start` are the risk.
- **`*`, `?`, `[`:** unsafe. `validate.py:69` and `excluded_by:163` treat any of them as a glob, and `fnmatch` interprets them (150). That rules out ids like `[Symbol.asyncIterator]`.
- **`:`, `$`, `_`, `/`:** inert for both the TSV split and the module split. A `:` does reach the rule id (see Q1), and I have not checked whether the engine accepts it there.
- The schema `api` pattern is a separate gate (see Q4).

## build/validate.py (99 lines)
**Declarations:** `SCHEMA` 14, `validate` 17, `main` 84, the `__main__` guard 98.

**Q3. The per-language hook:** `validate.py:62-64` runs `hook = getattr(lg, "check_entries", None)` and then `errs += hook(doc, surface)`.
- It runs after the schema has passed (30-31) and after the per-entry checks for duplicates, surface presence, `lg.VIA_ENUM` (47) and role/facet (38-61).
- It runs before the exclusion checks (66-80).
- The language module is chosen at 34 (`lang.{doc['lang']}`).

**Q3. How Java enforces C27(2):** `java.py:196-219`.
- It builds `Index(surface)` and `by_api`.
- It skips ids not in the surface, non-`MEMBER_KINDS` rows, and entries that carry `differs` (211).
- `idx.parent(api, by_api)` (`java.py:176-183`) returns the most specific supertype on `lookup(t)[1:]` (116-134) that has an entry with the same member name, using `closer` (159-163).
- If the parent's role/facet set (`_label_set`, 192-193) differs from the entry's, it reports an error naming both sets.
- The `enum` refusal (207-210) is Java-only.

**Q3. Reuse for C34(2):** the structure carries over directly: the hook, `parent`, `_label_set` and the `differs` escape. The supertype order does not. `lookup` encodes Java's member lookup (class chain, then interfaces breadth-first, keyed on the `interface`/`annotation` kinds) and `closer` encodes "a class beats an interface". `javascript.py` needs its own `Index.lookup` and `closer` over its `bases=` (the C33 surface). Then a copy of `parent` and `check_entries` with Java's enum branch removed would do the job.

Two cautions:
- Java's check only fires when **both** the subclass row and the parent are mapped. A subclass row that is excluded while its parent is mapped passes unflagged. If C34(2) needs that case caught, the JS hook must also walk exclusions.
- The schema must allow `differs` for `javascript` (see Q4).

## build/coverage.py (112 lines)
**Declarations:** `dispositions` 21, `report` 35, `main` 81, the `__main__` guard 111.

**Q5.** Nothing in it is specific to one language. It uses:
- `surface_header(...)[1]` for the module set (24)
- `excluded_by` (30), which relies on the `vkey` `node` format
- a rollup by `sym.pkg` (43), so JS packages would be module names such as `fs/promises`
- `sym.kind` (42)
- an output file named after the map stem, `coverage/javascript-coverage.json` (97)
- `doc["lang"]` echoed into the report (63)

It needs no change.

## schema/map.schema.json (374 lines)
**Structure:**
- `lang` enum at 14-20 (`go`, `python`, `java`)
- `allOf` at 39-182: Python if/then 40-88, Java 89-133, Go 134-181
- `$defs`: `api` 184, `indices` 188, `labels` 196, `entry` 223 (`via` enum 257-270, `differs` 286-290 described as "Java only", `oneOf` 298-339), `exclusion` 341 (`as_of` description 367-369)

**Q4. There is no else-branch.** Every branch is `if: {lang: {const: X}}` / `then`. `javascript` would not fall into Go's branch. Instead it would match no branch and get no constraints on `api`, `as_of` or `kinds`. Until it is added to the enum at 16-20, `lang: javascript` is rejected outright.

**What a `javascript` branch must add:**
- `"javascript"` in the `lang` enum (16-20).
- An `allOf` branch with `const: "javascript"`, containing:
  - an `entries.items.properties.api.pattern` that allows `/` in the module part, plus whatever event separator the surface uses (for example `:`), and excludes `* ? [`;
  - `exclusions.items.properties.as_of.pattern: "^node\\d+$"`;
  - a `kinds.items.enum` holding the JS surface kinds (function/class/method/property/variable/event…, as C33 fixes them).
- No `"not": {"required": ["differs"]}`. Go (151-155) and Python (57-61) forbid `differs`, while Java allows it, and C34(2) needs it. Update the "Java only" text at 287 and the `api`/`as_of` descriptions at 185 and 368.
- `via` (263-268) is a global enum. The JS `VIA_ENUM` must stay within `typed`/`var`/`ctor`/`import`, or this enum must be extended.

## build/lang/java.py (913 lines, used as the model only)
**The contract `generate.py` and `validate.py` consume:**
- `Index` 82, with `__init__` 86, `bind_entries` 105, `kind` 110, `bases` 113, `lookup` 116, `subtypes` 136, `ancestors` 147, `closer` 159, `receivers` 165 (C27(3)), `parent` 176 (C27(2)) and `hierarchy` 185 (C27(1))
- `_label_set` 192 and `check_entries` 196
- `EXT` 230, `BASE_SURFACE` 231, `VIA` 235, `VIA_ENUM` 236, `WRITE_ROLES` 237, `FIXTURE_BUDGET` 245, `fixture_items` 248
- `shapes` 578, `matching` 653, `qualifier` 687, `imports_for` 716, `synth` 759, `by_name` 866, `name_hits` 874, `render` 880
- Supporting: `HEADER` 37, `canonical_fingerprint` 40, `surface_fingerprint` 51, `TYPE_KINDS`/`MEMBER_KINDS` 65-66, `_detail` 69

**The same attributes in the other language modules:**
- `go.py`: `EXT` 28, `BASE_SURFACE` 31, `VIA`/`VIA_ENUM` 193-194, `WRITE_ROLES` 198
- `python.py`: `EXT` 37, `BASE_SURFACE` 38, `VIA`/`VIA_ENUM` 40-41, `WRITE_ROLES` 45

No module defines `LANGUAGES` or `EXTS` today.

## Limitations
- The required core leg (`smtc context from-files … --file …/build/generate.py`) returned `analysis_failed`: a parse error on `tests/java/oracle/shapes/c22-unicode-escape.java`, the known intentional fixture. As the packet allows, I read the files manually. All line numbers come from direct reads (Manual tier). Only `inspect file` on generate.py and one `file grep` are SMTC-backed. If a doctor check is wanted: `proposedNext: sf-smtc-doctor capability`.
- Not run: `analyze architecture`, `inspect imports`, `entry-points` and `deps reverse`. They would fail the same way across the whole repository, and the question did not need them.
- Not measured: whether the engine accepts `:` in rule ids or ids; how a rule listing `[typescript, javascript]` parses a `.ts` against a `.js` test target; and the exact JS surface kinds. These depend on C20 and C33 and the not-yet-written surface.
- I did not re-check `repository-structure.md` §1, as instructed.

**SMTC receipt**
- `context from-files --file /…/build/generate.py --output-format ranked_list --token-budget 256`: run; outer `ok:false`, inner `analysis_failed` (parse error on c22-unicode-escape.java, `source_parse_complete=false`); no ref. Required core failed.
- `inspect file --path /…/build/generate.py --limit 5`: run; `ok:true`, 5 declarations, python, `dirty_build:true`; no truncation. Confirms HEADER, `_Dumper`, `_ENGINE_WORDS`, `_engine_non_string` and `_str` (zero-based 22-62).
- `file grep --pattern 'languages' --max-results 20`: run; `ok:true`, truncated at 20 (`max_results_hit`). The hits were in maps and seed files, so it did not locate `generate.py:122`; the manual read did.
- Manual fallback (native Read/grep, recorded after the failed core): generate.py, common.py, validate.py, coverage.py, map.schema.json, java.py 82-253, test-rules.sh 1-45, and architecture rows C3, C19, C33, C34 and C36 plus the Fit rows at 56-57 and 67.

---

## sf-repo-view: tools layer

The SMTC core leg failed on the known Java fixture, so I fell back to reading every in-scope file by hand. All ten files are covered and every numbered question has a file:line answer below; nothing was edited.

Verdict: FAILED (SMTC required core). Tier: manual. All paths are relative to `<repo>/`.

---

## tools/feed.py (302 lines)
**Declarations:** `CWE_RE` 17, `listify` 20, `flatten_trace` 26, `_SRC` 49, `_TOP` 50, `_VAR` 51, `go_package_decl` 54, `_in_var_block` 80, `is_test` 91, `_JLS_ESCAPE` 107, `_BIDI` 108, `java_escapes` 111, `hidden` 121, `_JAVA_SRC` 125, `declaration_hides` 128, `visible` 149, `main` 154.

**Where the anchor is chosen: lines 214–242.**
- 195: `enc` is the engine's innermost enclosing context.
- 219: the default is `fname, fline, scope` from `enc`.
- 220–221: a `$F` binding plus code starting with `func` makes the declaration name itself. **Hazard:** a JS line starting `function` also satisfies `.startswith("func")`, so this Go branch can fire on JS.
- 222–223: Go package-level var (`go_package_decl`).
- 224–225: Python `<module>`.
- 226–227: anything else becomes `scope="package"`. A `.js`/`.ts` file with no context lands here today.
- 228–242: a Java post-pass. It sets the `<type>` sentinel (234) and escapes the name (`visible`, 236–240).

**Where the JS anchor-lister lookup plugs in:**
- Add a `.js`/`.ts` block parallel to 228–242, after 219–227 and before `records.append` at 244.
- C35 makes the lister authoritative, so that block overrides `fname/fline/scope` for every JS point. The engine's value from 219 becomes a cross-check counted in `stats` (165) and printed at 298.
- The lister file needs a new argparse option (155–161). It can be cached per path like `_JAVA_SRC` (125).
- The lookup must key on `r["path"]` (the engine path), not the root-stripped `path` (207–209). The Java helpers already do this.
- C28 (escaping, name-length cap, prefixing a corpus-supplied `<` name) belongs in the same block. `visible` (149) already escapes Cf/Cc, which includes the bidi range.

**Record fields (244–281):**
- Top level: `id`, `kind`, `rule`, `says`, `code`, `bindings`, `flow`, `labels{role,facet,api,severity,category,technology,cwe,owasp,confidence,likelihood,impact,origin}`, `fix`.
- `where{file,line,end_line,function,function_line,scope,test}` is built as a literal at 249–257.

**Can a column be added for `.js`/`.ts` only? Yes.**
- Add the key (e.g. `function_column`) to `where` conditionally, by extension.
- Output is `json.dumps(rec, separators=…)` at 296. Records without the key keep identical bytes and key order.
- The overlay dedupe key (286–291) doesn't use the function, so it is unaffected.

**`is_test` (91–101):**
- `.py` branch at 95–98, `.java` at 99–100.
- The fall-through at 101 is Go (`_test.go`, `/testdata/`). JS/TS currently falls through to it, so it is effectively never a test. A JS branch is needed.
- It is called with the stripped path at 256.

**Other notes:** paths containing tab/CR/LF are refused at 180–182. The Java scanned-file pass (170–175) is the model for a per-file count.

## tools/recall.py (227 lines)
**Declarations:** `COUNTED` 35, `COUNTED_JAVA` 38, `JAVA_WRITE_ROLES` 40, `forms_for` 43, `main` 75.

**TSV parsing (96–119):**
- Each line is split on tab (97).
- `#call` and `#fact` rows are skipped before validation (101–102).
- Validation (103–105) requires exactly 4 columns and an ASCII-digit 4th column. Any `#tag` must be in `tags`: `("#file","#count")` for Go/Python, plus `#jdk` for Java (91). A `#count` category must be in `categories` (90).
- CR is refused for Java only (96–100).
- `#file` sets `checked` (110). `#count` increments `counted` (112). `#jdk` is collected (115).

**`COUNTED` / `COUNTED_JAVA`:** 35–36 and 38–39, chosen at 90. They are printed in the TOTAL suffix (133, 215), and Makefile:287 parses `error-file` out of that suffix.

**`forms_for` (43–72):** Java branch 44–52, Go func/method 53–54, Python 57–67, Go fallback 68–72. JS needs its own `lang == "javascript"` branch; without one it falls into the Go/Python kind logic.

**`closed` (89):** `lang in ("python","java")`. Add `"javascript"` there to enable the not-in-surface count (116–117) and exit 3 (134–137).

**How Java hierarchy groups are built (158–176):**
- Base groups come from `name_groups` (`build/common.py:173`) at 159.
- For Java they are re-keyed by `(api, role, facet)` (163). Then, for each member entry, the code adds `Index(surface).hierarchy(api)` members that carry the same `(role, facet)` (167–176). The lookup key is `akey` at 191.
- `Index` is in `build/lang/java.py:82`. It parses `bases=` through `_detail` (java.py:69) and builds `children` at 93–95. `hierarchy` (java.py:185–189) uses `lookup()` (Java class-first supertype order, around 122–129) and `subtypes()`.
- `MEMBER_KINDS = ("method","field","enum-constant")` (java.py:66).

**Can it take a `javascript` hierarchy from surface `bases=`?** Yes, structurally:
- Change the gate at 160 from `if java:` to `lang in ("java","javascript")` and import a per-language index.
- `Index` is driven by generic `bases=` detail, so it can be reused if the JS surface uses the same detail grammar and kind names.
- Otherwise, a `build/lang/javascript.py` needs its own `hierarchy` and `MEMBER_KINDS`, since Java's `lookup` ordering (interfaces vs classes) is Java-specific.
- The `akey` at 191 and the facet re-keying at 163 must follow the same gate.

**C38 per-site marker without breaking the 4-column rule:**
- Add a tag such as `#framework\t<api>\t<file>\t<line>` to `tags` (91) for javascript. It passes 103–105 as is.
- Collect those sites into a set in the loop at 108–119. After `covered` (194), count the misses in that set and print the count and share beside TOTAL (211–215).
- Do **not** use a `#count` category: it carries no site position, so it cannot say which misses are framework-typed.
- Do **not** use a new form value: `forms_for` would not include it, and the site would silently leave the denominator, which contradicts C38.
- Do **not** reuse `#fact`: it is skipped at 101.

## tools/compose.py (183 lines)
**Declarations:** `EXTERNAL` 36, `load` 39, `by_function` 50, `role` 58, `point` 62, `q_source_sink` 66, `q_sink_sanitizer` 81, `q_entrypoint_guard` 90, `calls_from` 99, `q_source_sink_calls` 110, `QUERIES` 149, `main` 153.

**Join key:** `by_function` 50–55 uses `(file, function, function_line)`. `load` (39–47) drops records with no `function`.

**Adding a column for javascript only:**
- Build the key as the 3-tuple plus `(w["function_column"],)` only when that field is present. Go/Python/Java records never carry it, so their groups are unchanged.
- These places unpack 3-tuples and must be adapted:
  - 117: `for (f, fn, ln) in g` raises on a 4-tuple.
  - 168 and 174: `(f, fn, ln), rs` in the output loops.
- `key[::2]` at 123 still gives `(file, line)` for a 4-tuple. The sort at 166 (`x[0][:2]`) is fine.
- Output: add `function_column` to the JSON (169) and `:col` to the text header (175) only when the key has 4 elements. The existing bytes stay identical.

**Output escaping today:**
- Text mode (175, 178) prints file, function, facet and api raw. Only Java names arrive pre-escaped, by feed `visible`.
- JSON mode (169) uses `json.dumps`, which escapes controls and non-ASCII because `ensure_ascii` defaults to true.
- C28's C0/C1 and bidi escaping needs a text-mode escape. Applying it to every language would keep Go/Python bytes identical only if their names hold no such characters; that is not measured.
- Records have no `lang` field. Language must come from the file extension or the presence of the new field.
- Existing fragility: `{facet:15}` at 178 raises on a `None` facet.

## tools/corpus.py (242 lines)
**Declarations:** `ROOT` 17, `Corpus` 19, `NAME` 21, `SHA` 22, `LANGS` 23, `EXT` 24, `ConfigError` 27, `load` 31, `GIT` 74, `GIT_ENV` 75, `git` 79, `verify` 83, `in_scope` 105, `refused_name` 111, `extension` 121, `files` 129, `fetch` 169, `main` 189.

**Current state:**
- `LANGS = ("go","python","java")` (23), enforced in `load` at 54–55.
- `EXT = {"python": ".py", "java": ".java"}` (24).
- `extension()` (121–126) requires exactly one EXT language and returns one string. Its error text at 125 says "python or java".
- `files()` filters with `rel.endswith(ext)` (142). `main` uses `ext` in an f-string at 234. The docstring is at 7–9.

**What a multi-extension language needs:**
- Add `"javascript"` to `LANGS`.
- Give it a tuple value in `EXT`. `str.endswith` accepts a tuple, so 142 works unchanged.
- `extension()` returns that tuple. Messages at 125 and 234 must format a tuple.
- Decide whether `.d.ts` is excluded (it matches `.ts`) and which of `.mjs/.cjs/.jsx/.tsx/.mts/.cts` count.
- `refused_name`, the symlink/gitlink refusal and the `hash-object` check (146–165) carry over unchanged.

## tools/floor.py (215 lines)
**Declarations:** `MARKER` 39, `SPANS_HEADER` 40, `KEY` 41, `digits` 44, `read_spans` 49, `span_floor` 86, `main` 137.

**`--ext` is a single suffix:**
- Declared at 143, defaulting to `.go` at 163.
- Recursive mode uses `--include=*{ext}` (178). `--files` mode uses `f.endswith(a.ext)` (182).
- Multi-extension needs a repeatable `--ext`, tuple `endswith` and several `--include` flags.

**Other single-valued options:**
- `--comment` takes one prefix (144, 164, 196).
- `--next-line` and `--same-line` are mutually exclusive (145–149). C9's markers mix both (`eslint-disable-line` vs `eslint-disable-next-line`), so one run cannot count both; that needs two runs or a combined mode.

**`--allow-empty`:**
- Declared at 152–153.
- Grep mode prints `<label> lines covered: 0/0 (no markers in scope)` and exits 0 (200–202); without the flag it exits non-zero (203–205).
- Spans mode accepts it at 120; an empty key list is still refused (87–106).

## tools/javadeps.py (338 lines)
**Declarations:** `ALLOWED` 26, `SEGMENT` 28, `SHA256` 29, `MAX_BODY` 31, `MAX_SHA1` 32, `MAX_MANIFEST` 33, `TIMEOUT` 34, `Entry` 36, `LockError` 39, `FetchError` 43, `_segment` 47, `jar_name` 51, `parse_lock` 57, `url` 89, `_get` 95, `EOCD` 134, `EOCD_TAIL` 135, `_one_eocd` 138, `class_path` 158, `_sha256` 180, `fetch` 188, `verify` 247, `digest` 274, `main` 300.

**Commands:**

| Command | Subparser | Body | Result |
|---|---|---|---|
| `check-lock` | 303 | 329–334 | exit 2 |
| `fetch` | 304–306 | 188–244 | exit 1 on the first failure |
| `verify` | 307–309 | 247–271 | classpath on stdout |
| `digest` | 310 | 274–297 | — |

**Lock format (18–22, 57–86):**
- 6 ASCII tab-separated fields; empty lock refused (61–62); final newline required (64–65); the first bad line is named by number (68).
- Segment rule at 47–48; host allowlist at 26/78; 64-hex SHA-256 (29).
- File names are derived from coordinates, never read from the lock (51–54). Derived names may not collide case-insensitively (81–84).

**What carries over to `jsdeps.py`:**
- The strict `parse_lock` skeleton and the derived file name (needs `@scope/` handling).
- The `_get` discipline (95–131): https only, refuse any non-200 status (so every redirect), Content-Length framing only, size cap.
- Temp file plus atomic `os.replace`, keeping an already-matching file (208–243).
- `verify`'s stray-file check (256–258) and per-entry hash check (260–267).
- `digest` (274–297) unchanged, for the regress before/after trap.

**What changes:**
- The hash is a 64-hex SHA-256 (29, 180–185, 225). npm's is a base64 `sha512-…` integrity.
- The Maven `.sha1` side check (227–235) has no npm equivalent.
- The zip/manifest checks `_one_eocd`/`class_path` (134–177) are replaced by C26's tar extraction refusals (`..`, absolute paths, links, size caps).
- `url()` (89–92) is Maven layout. C26 puts the tarball URL in the lock, so it must be validated against the `https://registry.npmjs.org/` prefix rather than derived.
- `verify` returns a classpath (271). For JS it would return a package root or nothing.
- New: C24's refusal of `@types/node`, `typescript` and the tool package's own names.

## tools/limit.py (94 lines)
**Declarations:** `kill_group` 15, `main` 29.
- Options: `--seconds` is required and must be finite and > 0; `--mem-mb` sets RLIMIT_AS, which macOS does not enforce (warns at 51–52).
- The child runs in a new session (70).
- Exit codes: 124 on timeout (88–89), 127 when the command cannot launch (72–73), 128+signal (86).
- It is language-agnostic and usable as-is for the node oracle and anchor lister (C29). Node's `--max-old-space-size` and `--stack-size` are separate flags.

## tools/scan.sh (86 lines)
**Declarations:** sources `_common.sh` and `resolve_engine` (7–8); `OUT` 9, `TARGET` 12, `DEPTH` 20, `TAINT` 21–22, `CFG` 25, `NAME` 26; SCAN_FILES block 32–47; full-scan path 49–86.
- Nothing is language-specific.
- `SCAN_FILES` mode passes `--timeout 0` (42), writes JSON only to `$OUT/$NAME.json`, and refuses an empty list (40).
- The JS regress can call `SCAN_FILES=… tools/scan.sh corpus/<c> rules/javascript` unchanged.

## Makefile (292 lines)
**Declarations:**
- Variables: `PY` 18, `MAPS` 19, `GO_MAPS` 21, `PY_MAPS` 22, `JAVA_MAPS` 23 (`grep -l '^lang: java'`), `SCRATCH` 24, `JAVA_HOME` 28, `JAVA_FINGERPRINT` 32, `JAVA_SURFACE` 33, `JAVA_DEPS` 37, `JAVA_LOCKS` 38.
- `.PHONY` at 40.
- Targets: `check` 42, `unit` 63, `test` 66, `oracle-venv` 78, `generate` 87, `surface-java` 113, `java-fingerprint` 117, `java-test` 122–124, `java-deps` 131–137, `regress` 183, `regress-go` 185, `regress-python` 207, `clean` 236, `regress-java` 253–292.
- Shared regress variables (171–181): `FILES_SECONDS`, `ORACLE_SECONDS`, `SCAN_SECONDS`, `LIMIT_MEM_MB`, `LIMIT`, `CORPUS`.

**`java-deps` (131–137):** a hard-coded `for c in remoting stapler` loop running `check-lock`, `fetch`, then `verify`, and printing a jar count.

**`regress-java` steps (253–292):**
1. Guard against empty maps or corpora (256–257).
2. `javadeps digest` before the loop, and an EXIT trap that compares it again and fails on change (259–263).
3. Per corpus:
   - `corpus verify` (267).
   - `files` under `$(LIMIT)` (268).
   - Classpath from `javadeps verify` (269).
   - Remove stale outputs (270) and create an empty `--class-path` directory (271).
   - Run the oracle as `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR LANG=C.UTF-8 $(PY) tools/limit.py --seconds $(ORACLE_SECONDS)` (no `--mem-mb`), writing to `$o.tmp` (272–276); clean up on failure (277–278).
   - Append the refused rows and rename into place (280).
   - Scan under `LIMIT` (281).
   - feed (283; uses `python3`, not `$(PY)`).
   - recall `--map-only` per map, with the error-file gate parsed from TOTAL by `sed` (284–289).
   - floor in spans mode with `--allow-empty` (290).
   - `compose source-sink`, printed (291).

**Template deltas for `regress-javascript`:**
- C27 needs a scratch `HOME`, not `$HOME`; `PATH` set to the pinned Cellar node `bin`; and `NODE_OPTIONS` cleared before launch.
- The anchor lister needs its own `env -i` + `limit.py` step before feed.

**Where `regress` lists languages:** line 183 (`regress-go regress-python regress-java`). Also add the new target to `.PHONY` (40), a `JS_MAPS` grep beside 21–23, and `JS_CORPORA`, `JS_DEPS` and `JS_LOCKS` variables.

## corpus.yaml (51 lines)
- One `corpora:` list (4–51) with fields `name`, `repo`, `commit`, `langs`, and optional `paths`/`exclude`, validated by `corpus.py load` (31–67).
- Entries: caddy 5, filebrowser 9, gotify 13, memos 17, shiori 21, jinja 25, stapler 29, remoting 35, pip 40, borg 46.
- pm2 and verdaccio are absent. Their entries need `langs: [javascript]`, which raises `ConfigError` until `corpus.py` `LANGS` includes it, plus `paths`/`exclude` scope.

---

**Limitations**
- The SMTC context leg failed (`analysis_failed`) on `tests/java/oracle/shapes/c22-unicode-escape.java`, as the packet predicted. Every finding above comes from reading files by hand, nothing structural.
- Nothing was executed. The claims about byte-identity and the `key[::2]` behaviour come from reading the code.
- Not checked: whether `registry.npmjs.org` serves tarballs with a 200 status and Content-Length framing, as `_get` requires.
- Not checked: whether a BRE alternation in `--marker` behaves the same with macOS grep.
- `build/common.py` `name_groups`/`load_surface` were located (173, 74) but not read in full.

**SMTC receipt**
- `context from-files` (`--root <root> --file <root>/tools/feed.py --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-repo-map-2026-10-08`): run; outer `ok:false`, inner `analysis_failed` (parse error on the c22 fixture, `outline_complete=false`); no truncation or ref. The required core failed, which gives the FAILED verdict and the manual fallback above.
- `inspect file` (`--path <root>/tools/feed.py --limit 5`): run; `ok:true`, 5 declarations (limit-bounded, Python); no truncation. It agrees with the manual list (spans are zero-based: `CWE_RE` at 16 is line 17).
- `analyze architecture`, `inspect imports`, `analyze entry-points`, `deps reverse`, `analyze cycles`: irrelevant. The scope is per file, the core failed, and the dispatcher's note directed file-scoped reads.
