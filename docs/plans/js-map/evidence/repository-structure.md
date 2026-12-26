<!-- sf-repo-view result, 2026-10-08; verdict FAILED on the SMTC map leg (analysis_failed on the intentional C22 fixture), answers at manual tier -->
# Repository structure: JS/TS map (Gate 2 grounding)

sf-repo-view, 2026-10-08, manual tier. `smtc map` failed on the deliberately malformed fixture `tests/java/oracle/shapes/c22-unicode-escape.java`, and `smtc analyze architecture` hit the daemon's 100 s deadline. All paths are relative to `<repo>`. Line numbers come from SMTC `file read` and `file grep`. A few are counted from a range read and may be off by one, but the grep-confirmed ones are exact.

## 1. The per-language seams

### `build/lang/<lang>.py`: the generator contract

**How a language is chosen.** `generate.py`, `validate.py` and `overlay.py` each import `lang.<doc["lang"]>`:
- `build/generate.py:83-84`
- `build/validate.py:34`
- `build/overlay.py:101`

**What a rule gets from the map's `lang`:**
- Rule ids are `poi-<lang>-<role>-<facet>--<api>` (`generate.py:77-78`).
- Every rule gets `languages: [lang]` (`generate.py:121`). So the map's `lang` value is also the engine's language id, and one rule names exactly one language.
- probe-1 measured that a rule listing `languages: [typescript, javascript]` runs on both (`docs/plans/js-map/evidence/probe-1.md:52`). `generate.py` cannot emit such a rule today.

**Output layout.** Rules go to `rules/<map-stem>/poi-<role>.yaml` (`:127-135`). Fixtures go to `tests/<stem>/generated/poi-<role>/NN.<EXT>` (`:140, 184-188`).

**Required names** (what `generate.py`, `validate.py` and `overlay.py` read):

| Name | Read at | Go | Python | Java |
|---|---|---|---|---|
| `EXT` | `generate.py:187,193` | `go.py:28` `"go"` | `python.py:37` `"py"` | `java.py:230` `"java"` |
| `BASE_SURFACE` | `generate.py:89-90` | `go.py:31` (the stdlib, for framework maps) | `python.py:38` `None` | `java.py:231` `None` |
| `Index(surface)` | `generate.py:91` | `go.py:98` | `python.py:81` | `java.py:82` |
| `VIA` | `generate.py:104` | `go.py:193` | `python.py:40` | `java.py:235` |
| `VIA_ENUM` | `validate.py:46-48` | `go.py:194` | `python.py:41` | `java.py:236` |
| `matching(sym, lab, idx, via)` | `generate.py:108` | `go.py:276` | `python.py:332` | `java.py:653` |
| `by_name(items)` | `generate.py:146` | `go.py:424` | `python.py:543` | `java.py:866` |
| `imports_for(sym, idx)` | `generate.py:156` | `go.py:321` | `python.py:410` | `java.py:716` |
| `qualifier(pkg)` | `generate.py:157` | `go.py:33` | `python.py:53` | `java.py:687` |
| `synth(...)` | `generate.py:170` | `go.py:331` | `python.py:472` | `java.py:759` |
| `name_hits(...)` | `generate.py:175` | `go.py:431` | `python.py:559` | `java.py:874` |
| `WRITE_ROLES` | `generate.py:176` | `go.py:198` | `python.py:45` | `java.py:237` (all `("config","sink")`) |
| `render(...)` | `generate.py:188` | `go.py:459` | `python.py:581` | `java.py:880` |
| `not_assigned(...)` | `overlay.py:124` | `go.py:298` | `python.py:349` | **absent**. The overlay runs only in `regress-go` (`Makefile:194`). |

**Optional hooks (`getattr`; no hook means no effect):**
- `Index.bind_entries(entries)` (`generate.py:92-94`): Java only.
- `fixture_items(rule_lines)` (`generate.py:138,154`): Java only (`java.py:248`). Go and Python lack it, and a test asserts that (`tests/tools/test_generate_java.py:80-81`).
- `check_entries(doc, surface)` (`validate.py:62-64`): Java only (`java.py:196`).

**Tricky entries.** A `tricky: true` entry needs a hand-written fixture `tests/<stem>/poi-<role>.<EXT>`, or the build exits (`generate.py:190-198`).

### Surface builders: the shared file contract

A surface is read by `build/common.py` `load_surface` (`:74-99`):
- One TSV line per symbol with five fields: `id kind since deprecated detail` (`:92`). Lines starting with `#` are comments.
- A `# split: module` header turns the `# package <mod> <name>` lines into the module list that ids are split against, longest module first. All of them must come before the first symbol line (`:80-89`; `split_api` `:34-47`).
- Without that header, the Go rule applies: the package ends at the first `.` after the last `/` that is followed by an uppercase letter (`:48-54`).
- `surface_header` returns `("module", pkgs)` or `("go", None)` (`:102-116`).

**`since` and `as_of`:**
- `vkey` knows `go1.N`, `vX.Y.Z`, `mypyX.Y.Z` and `jdkN` (`common.py:57-67`; formats at `:62-63`). Any other `since` raises `bad version`.
- A glob exclusion compares `since <= as_of`, and mixing formats raises (`excluded_by`, `:155-171`).

How the three builders compare:

| | Go `build/surface_go.py` | Python `build/surface_python.py` | Java `build/surface_java.py` |
|---|---|---|---|
| Input | `$GOROOT/api/go1*.txt` (`:110`); `unsafe` added by hand (`UNSAFE` `:93`, `:146-147`) | the typeshed bundled in mypy, through `tools/oracle/python/resolve`; `VERSIONS` 3.10–3.15 (`:101`), details from 3.14 (`:102`), `merge_versions` (`:149`) | `tools/oracle/java/JavaMap.java surface --release N` for 8–27 (`:49,51`), each under `tools/limit.py` (`:50,79-88`, `SURFACE_SECONDS` default 300 `:81`), 4 jobs (`:59`) |
| Split | Go rule, no header | `# split: module` plus `# package m m` (`:333-334`) | `# split: module` plus `# package p <module>`, and `# jdk-fingerprint:` (`:222-225`) |
| `since` | first `go1.N` file listing the symbol (doc `:19`) | `mypy<ver>` (`:50`), carried from `--previous` (`:232-244,337`) | `jdk27` (`:53`), carried from `--previous` (`:185-199,227`) |
| `detail` | raw signature | `;`-joined `platforms= added= removed= aliases= bases= returns= type=` (`detail()` `:253`) | `added= removed= bases= returns= type= static/static-mixed preview= inherited` (doc `:28-31`; `merge` `:148`) |
| Safeguards | none | `--keep` (`:247`) | `--keep`, `--expect-fingerprint`, and a refusal when `split_api` disagrees (`:208-230`, doc `:35-39`) |

### `build/coverage.py` and `build/validate.py`

**`coverage.py` is language-generic:**
- `dispositions` uses `surface_header(...)[1]` for the split (`:21-32`).
- `lang` is copied into the JSON (`:63`).
- The output is `coverage/<map-stem>-coverage.json` (`:97`).

**`validate.py` is generic apart from three points:**
- the schema;
- `lg.VIA_ENUM` (`:46-48`);
- the optional `check_entries` hook (`:62-64`).

Exclusion globs use `glob_covers` with the split packages (`:66-80`).

**`NAME_KINDS`** (`common.py:30-31`) is a dict keyed `go`, `python` and `java`. It is read only for `via: import` entries (`common.py:182`). A new `lang` would raise `KeyError` there only when an entry uses `via: import`. That last point is inferred from the `and` short-circuit.

### `schema/`

**`map.schema.json`:**
- `lang` enum is `["go","python","java"]` (`:14-20`). A fourth value is rejected until it is added.
- `allOf` holds one `if lang==X / then` branch per language:
  - Python `:40-89`: api pattern `:54`, `as_of` `^mypy…` `:68`, `kinds` enum `:72-80`, forbids `differs` `:57-61`.
  - Java `:90-134`: api pattern allows `$` (`:103`), `as_of` `^jdk\d+$` (`:112`), `kinds` `:116-124`.
  - Go `:135-180`: api pattern needs uppercase members, at most two segments (`:148`), `as_of` `:162`, `kinds` `:166-173`, forbids `differs` `:151-155`.
- **Inference:** a language with no branch gets no api, `as_of` or `kinds` constraint at all.
- `via` enum is `typed|var|ctor|import` (`:257-270`). The per-language subset is checked by `VIA_ENUM`.
- `differs` is Java-only (`:286`).

**`roles.yaml`** names no language. Its only cross-language rule is that a facet added after the first language map needs two languages exhibiting it (`:10-12`).

## 2. The oracle and recall chain

### The oracles

All three emit a 4-column TSV: `<id> <form> <file> <line>`.

| | Go `tools/oracle/go/main.go` | Python `tools/oracle/python/oracle.py` | Java `tools/oracle/java/JavaMap.java oracle` |
|---|---|---|---|
| Resolver | go/types over `./...` (`:1-29`) | mypy at 3.14, one platform per run, three runs merged with `sort -u` (`:9-12`) | javac (`:12-21`) |
| Forms | `call ref write key lit decl` (`:14-22`) | `call write ref value` (`:20-25`) | `call ref write` (C32, read from `recall.py:44-52`) |
| Extra lines | `#file`, `#call` (static edges), `#fact` (overlay) (`:24-25`) | `#file`, `#count <category>` (`:17-18, 27-49`) | `#file`, `#count`, exactly one `#jdk` line; spans and shapes side files (`:16-21`) |
| Ids outside stdlib | yes, `ORACLE_EXT` prefixes (`Makefile:162`) | no | no |

**`tools/recall.py`**

What is language-specific:
- `forms_for` branches on the map's `lang` and on kind names (`:43-73`).
  - Java gets an explicit branch (`:44-52`).
  - The Python and Go kind names share one cascade (`:53-73`). **Inference:** a new language that reuses kind names such as `function`, `method` or `variable` would land in those branches.
- It imports `lang.python.WRITE_ROLES` at module level (`:31`).
- `closed = lang in ("python","java")` (`:89`). For a closed language, an oracle id missing from the surface counts as `not-in-surface` and exits 3 (`:117-118, 133-137`).
- `COUNTED` and `COUNTED_JAVA` are the allowed `#count` categories (`:35-39, 90`); `tags` are the allowed `#` rows (`:91`).
- Malformed lines exit 2 (`:103-108`). A `#jdk` mismatch exits 4 (`:121-132`).
- Java widens name groups to `(api, role, facet)` and to the supertype hierarchy (`:155-171`, imports from `lang.java`).

How a site is scored:
- A site is covered when a point for the same api, or for one in its name group or hierarchy, is in the same file and `p.line <= site.line <= p.end_line` (`:194`).
- Over-match counts the api's own points that cover no site of the group (`:198`).
- `--map-only` drops overlay points; `--scan` sets apart files the engine never read (`:76-80, 139-145`).
- The test filter comes from feed's `where.test` (`:149-150`).

**`tools/feed.py`**

- `is_test` (`:91-101`):
  - `.py`: `test_*`, `*_test.py`, `conftest.py`, `/tests/`, `/testing/`;
  - `.java`: `/src/test/`;
  - anything else falls to the Go rule (`_test.go`, `/testdata/`).
- Anchor fallback when the engine gives no enclosing function:
  - Go package-var closures (`:222`);
  - Python `<module>` (`:224`);
  - otherwise `scope="package"` with no function (`:226-227`).
  - Java gets a type anchor plus escape/bidi counters (`:166-175, 228-240`).
- **Inference:** a `.js`/`.ts` top-level point gets no function, and `compose.load` drops records with no `function` (`compose.py:43-44`).

**`tools/compose.py`**

- Joins points on `(file, function, function_line)` (`:50-54`).
- `source-sink`, `sink-sanitizer` and `entrypoint-guard` are generic (`:66-95`).
- `source-sink-calls` reads only the Go oracle's `#call` lines (`:97-105, 109-146`).
- Test exclusion relies on feed's flag (`:39-46`).

**`tools/floor.py`**

- The defaults are the Go floor: marker `nolint:.*gosec` (`:39`), ext `.go` (`:162-163`).
- Python passes `--marker '#\s*nosec' --ext .py --comment '#' --same-line` (`Makefile` regress-python).
- Java uses span mode, `--spans/--keys` from the oracle's `@SuppressFBWarnings` spans (`:26-35`).
- The grep mode is language-agnostic given `--ext` and `--comment` (`:16-21, 178-182`).

## 3. Makefile targets and corpus pinning

**Map selection.** Maps are picked by `grep -l '^lang: <x>'` into `GO_MAPS`, `PY_MAPS` and `JAVA_MAPS` (`Makefile:21-23`).

**Generic targets** (they loop over every `maps/*.yaml`):

| Target | Lines |
|---|---|
| `check` = `validate drift unit test` | `:42` |
| `validate` | `:50-52` |
| `drift` | `:57-59` |
| `unit` | `:63-64` |
| `test` → `tools/test-rules.sh` | `:66-67` |
| `generate` | `:87-89` |
| `fmt` | `:54-55` |

**Per-language targets:**

| Language | Surface | Deps / env | Tests | Regress |
|---|---|---|---|---|
| Go | `surface` `:91-93`, `surface-ext` `:140-145` | — | — | `regress-go` `:185-205` (`GO_CORPORA` `:160`) |
| Python | `surface-python` `:102-106` | `oracle-venv` `:78-81` | `oracle-test` `:83-85` | `regress-python` `:207-234` (`PY_CORPORA` `:173`) |
| Java | `surface-java` `:113-114`, `java-fingerprint` `:117-118` | `java-deps` `:131-137` | `java-test` `:122-124` | `regress-java` `:253-292` (`JAVA_CORPORA` `:249`) |

What each regress recipe does:
- `regress` = `regress-go regress-python regress-java` (`:183`). Each is a separate hand-written bash recipe.
- **Go:** oracle, overlay, scan of the whole tree, feed, recall twice (map-only and with overlay), floor if markers exist, compose.
- **Python:** pip freeze before/after; `corpus.py verify`, then `files`; 3-platform oracle; `SCAN_FILES` scan; feed; recall; floor; compose.
- **Java:** `javadeps` digest before/after; `verify`, `files`, `javadeps verify`; oracle under `env -i` and `limit.py`; `SCAN_FILES` scan; recall; error-file gate; span floor; compose.

**Run limits.** `FILES_SECONDS`, `ORACLE_SECONDS`, `SCAN_SECONDS` and `LIMIT_MEM_MB` are at `:176-179`; `LIMIT` and `CORPUS` are at `:180-181`.

**Test overrides.** Tests override `PY_CORPORA`/`PY_MAPS`/`GO_CORPORA` (`tests/tools/test_regress.py:7,125,174`) and `JAVA_*` (`tests/tools/test_regress_java.py:7-8,117-118`).

**Pinning:**
- `corpus.yaml` lists `name`, `repo` (https), a 40-hex `commit`, `langs`, and optional `paths`/`exclude` (`:4-49`).
  - Go: caddy, filebrowser, gotify, memos, shiori.
  - Python: jinja, pip, borg.
  - Java: stapler, remoting.
- `tools/corpus.py` is its only reader. It validates `langs ⊂ LANGS = ("go","python","java")` (`:23, 53-55`).
- `files` maps a language to an extension through `EXT = {"python": ".py", "java": ".java"}` (`:24`) and requires exactly one of python or java in `langs` (`:122-125`).
- `tools/fetch-corpus.sh` only execs `corpus.py fetch` (`:8`).
- **Gaps for JS:** `javascript`/`typescript` are not in `LANGS`, not in `EXT`, and not in the schema enum.

## 4. The cross-check scripts

**Java: `docs/plans/java-map/evidence/crosscheck-java.py`**
- Takes `--map`, `--surface` and `--rules` (the bundled `../opengrep/tests/semgrep-rules/java`) (`:5-6`).
- Reads only the rules' pattern text and sorts each name into `unique-jdk`, `ambiguous`, `absent`, `constant` or `member-only` (`:8-34, 45`).
- Uses Java-shaped regexes (`:51-56`).
- Imports `common.load_map/load_surface`, `coverage.dispositions` and `lang.java.TYPE_KINDS` (`:37-43`).
- Has a unit test: `tests/tools/test_crosscheck_java.py`.

**Python: `docs/plans/python-surface-gaps/evidence/crosscheck-static.py`**
- An unparameterised script, 49 lines. Its paths are hard-coded:
  - `maps/python.yaml` (`:5`);
  - `coverage/python-api-surface.txt` for the `aliases=` index (`:8-13`);
  - `../opengrep/tests/semgrep-rules/python` (`:15`);
  - output to `/tmp/xc/static.json` (`:44`).
- Imports the same `common` and `coverage` functions (`:2-4`).
- I found no unit test for it. That rests on a file search, so it is an inference.
- No other crosscheck script exists under `docs/plans/python-map` (file search).

**Shared code.** The two share only `build/common.py` and `build/coverage.dispositions`. There is no common cross-check module, and each script holds its own rule walker and name regexes.

## 5. What exists for JavaScript/TypeScript

**Nothing in code or config:**
- No `build/lang/javascript*` or `typescript*`.
- No `*.js`/`*.ts`/`*.mjs`/`*.cjs`/`*.jsx`/`*.tsx` files, and no `package.json`, lockfile, `.nvmrc`, `.node-version` or `tsconfig.json` (gitignore-respecting find).
- No mention of javascript, typescript, Node.js, npm, nvm or tsc in `build/`, `tools/`, `Makefile`, `schema/`, `corpus.yaml`, `engine.yaml`, `.gitignore`, `requirements.txt` or `tests/tools/`: 0 matches over 75 files.

**`docs/ENGINE-NOTES.md`** names them only in §8's bundled-rule counts: `javascript 182`, `typescript 25` (`:313,316`). There is no §9c for JS/TS.

**`docs/plans/js-map/evidence/probe-1.md`** measured the following on the pinned engine:
- import-scoped patterns match in both languages, reported at the import line;
- an event string matches;
- a typed metavariable sees written types only;
- a CommonJS alias is not matched by the inline `require(...)` form;
- one rule can list both languages (`:46-52`).

Not measured (`:54-56`): re-exports, default imports, `import()`, destructured `require`, member chains such as `fs.promises.readFile`, and `focus-metavariable`.

**Host (external state):** `/opt/homebrew/bin/node` v26.7.0, `npm` 11.19.0, `npx` and `tsc` are installed. The repo references none of them.

## 6. Run-time-cost machinery

| Piece | Where | Language-generic? |
|---|---|---|
| Fixture split hook | `generate.py:136-138` (`getattr(lg,"fixture_items")`), cap applied while packing `:154,159` | The hook is generic and receives the role file's line count (`rule_lines`, `:131-135`). |
| `FIXTURE_BUDGET = 20_000_000`, `fixture_items = max(1, BUDGET // rule_lines)` | `java.py:238-251` | Java-only value. Rationale: cost ≈ rule-file lines × fixture lines (ENGINE-NOTES `:838-848`; DECISIONS `:689`). |
| `RULE_TEST_SECONDS` (default 600) | `tools/test-rules.sh:14,29-33`; a timeout (rc 124) is a FAIL | Generic. Each fixture runs with `--timeout 0` (`:30`). |
| Rule/fixture pairing | `test-rules.sh:17-23`: `rules/<dir>/<base>.yaml` with `tests/<dir>/<base>.*` and `tests/<dir>/generated/<base>/*` | Generic (keyed by directory name). It refuses zero work (`:54-56`) and any rule with no `ruleid:` (`:45-51`). |
| `tools/limit.py --seconds N [--mem-mb M]` | `:1-10`; used by `surface_java.py:50,81-85`, `Makefile:180`, `test-rules.sh:29` | Generic. `--mem-mb` is not enforced on macOS (`:9-10`). |
| `SCAN_FILES` and `--timeout 0` | `tools/scan.sh:28-47` | Generic, but only in list mode. Full-tree mode (used by `regress-go`) passes no `--timeout 0` (`:49-51`). |
| `SURFACE_SECONDS`, `JOBS` | `surface_java.py:59,81` | Java builder only. |

## Limitations

- SMTC `map` and `analyze architecture` failed, so there is no ranked file list, module ids, entry points or dependents. Everything above is manual and file-level.
- I did not re-read the bodies of `go.py`, `python.py`, `java.py`, `resolve.py`, `corpus.files` or `overlay.py` beyond the cited lines.
- Python's `resolve.py` pin lines and `oracle.py`'s output code are cited from docstrings only.
- **Protocol deviations:**
  - One Bash call chained two `smtc file read` commands with `;`.
  - Several legs used `--format text` and `--max-tokens` up to 16000 instead of the recipe's 2048.
  - `smtc file grep --help` was run once, after an `invalid_args`.
  - The host `command -v node …` check is external state, not project evidence.

**proposedNext:** `sf-smtc-doctor capability`, with failing argv `smtc map --root <repo> --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-sf-repo-view-2026-10-08`. The whole-workspace parse refuses the intentional C22 unicode-escape fixture. The same failure happened in the Java run.

## SMTC receipt

| Leg | argv (redacted) | State | Outer / inner status | Interpretation |
|---|---|---|---|---|
| map | `smtc map --root <root> --output-format ranked_list --token-budget 256 …` | run | ok:false, `analysis_failed` (parse error in `tests/java/oracle/shapes/c22-unicode-escape.java`) | Required core failed → FAILED |
| analyze architecture | `smtc analyze architecture --root <root> …` | run | ok:false, `timeout` (100 s daemon deadline) | Enrichment unavailable |
| inspect file | `smtc inspect file --path build/generate.py --limit 5` | run | ok:true | 5 declarations; confirmed `importlib` of `lang.{lang}` at `:84` |
| file find ×7 | `build/**/*.py`, `tools/**`, crosscheck, js-map docs, JS/TS/Node manifests | run | ok:true | JS/TS and Node searches returned 0 matches |
| file grep ×14 | `--path-include` scoped to `build`, `tools`, schema, Makefile, corpus, ENGINE-NOTES, tests | run | ok:true; one `invalid_args` (`--path`) recovered via `--help`; one ref (4,215 tokens) left unopened | Hook, branch and target line numbers |
| file read ×25 | `generate`, `common`, `validate`, `coverage`, `java.py`, `surface_java`, `recall`, `feed`, `compose`, `floor`, `limit`, `scan.sh`, `test-rules.sh`, `corpus`, `fetch-corpus`, oracles, Makefile, schema, crosscheck scripts, ENGINE-NOTES, probe-1, Java precedent | run | ok:true; Makefile, Python crosscheck and probe-1 reads were `clamped:true` | Contract text |

Tier: manual (fallback after FAILED).
