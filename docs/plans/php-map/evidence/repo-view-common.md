# repo-view: build/common.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. **Verdict: FAILED on the SMTC leg only** (not run, by your instruction). The read is complete: `cat -n` (231 lines), `ast` ranges and `grep` callers.

**Gate 2 line check.** The file is unchanged since `9fb65b7`. The cited lines `:30-32`, `:58-71`, `:74-113`, `:120-145`, `:126-135`, `:132-133`, `:138-140`, `:148-162`, `:200-216`, `:204` and `:228` are all still exact. One correction: §2 cites `split_api` as `:35-48`, but the function is **`:35-55`**. Its split-module branch is `:43-48` and the Go branch is `:49-55`.

## Declarations

| Declaration | Lines | Purpose | Callers (production, then tests and evidence scripts) |
|---|---|---|---|
| `ROOT` | 5 | The repository root | common.py:117, :125, :153; imported by generate.py:21, validate.py:12, coverage.py:18, overlay.py:30, lang/java.py:35 |
| `class Sym` (`owner` 18-20, `member` 22-24) | 8-24 | One surface row: `id kind since deprecated detail`, plus `pkg` and `name` from `split_api` | built at common.py:140; `.pkg`/`.member` read at generate.py:116, common.py:230; tests/tools/test_common.py:83, :89, :140, :173; test_lang_python.py:209; rule-superset.py:314 |
| `PKG_NAMES` | 27 | Import path → Go package name, from `# package` lines on Go surfaces | written at common.py:131; read at lang/go.py:34-36; test_common.py:42 |
| `NAME_KINDS` | 30-32 | Per language, the member kinds a `via: import` entry matches by name | common.py:228; test_common.py:86, :162 |
| `split_api(api, packages=None)` | 35-55 | Id → `(pkg, name)`: longest declared module (43-48) or the Go uppercase rule (49-55) | common.py:16, :188; surface_javascript.py:102; surface_java.py:165; fmt_map.py:34; test_common.py:43 |
| `vkey(v)` | 58-71 | Version string → `(format, tuple)`; formats `go v mypy jdk node express` (65-67) | common.py:210; test_common.py:70-82, :135-139, :170-172 (surface_go.py:32 defines its own, unrelated `vkey`) |
| `_CB_TYPE`, `_CB_ARITY`, `_CB_RUN` | 78, 79, 80 | The `callback=` grammar (express-map C61, C62) | common.py:79, :80, :91 |
| `Run` (namedtuple) | 81 | One parsed callback run | common.py:103; lang/javascript.py:450 (consumer) |
| `parse_callback(text)` | 84-107 | Parses a `callback=` value | validate.py:125; lang/javascript.py:453; test_common.py:191, :194, :202, :213 |
| `format_callback(runs)` | 110-113 | The inverse of `parse_callback` | test_common.py:213 |
| `load_roles()` | 116-117 | `schema/roles.yaml` | validate.py:34 |
| `load_surface(path)` | 120-145 | `{id: Sym}`; `# split: module` makes the `# package` lines the module set, and they must precede every item (126-135) | generate.py:93, :97; validate.py:36, :100; coverage.py:89; overlay.py:102; overlay_javascript.py:203-204; tools/recall.py:309, :319, :354, :528; many tests |
| `surface_header(path)` | 148-162 | `('module', frozenset)` or `('go', None)`, from the leading comments | validate.py:37; coverage.py:24; fmt_map.py:31; lang/javascript.py:2100; test_lang_java.py:132; crosscheck-javascript.py:407; crosscheck-express.py:445 |
| `load_map(path)` | 165-166 | Loads a map's YAML | generate.py:90; validate.py:21, :132; coverage.py:88; overlay.py:100; overlay_javascript.py:192, :208; recall.py:305, :353 |
| `labels_of(entry)` | 169-173 | Normalises `role`/`facet` and `roles:` to one list | generate.py:113; validate.py:53, :133; coverage.py:46; overlay.py:112; overlay_javascript.py:230; common.py:229; lang/java.py:193; lang/javascript.py:2079; recall.py:601, :605, :616 |
| `pkg_of_pattern(pat, packages=None)` | 176-189 | The module of an exclusion glob; refuses a glob that spans modules (181-185) | common.py:197; fmt_map.py:42; test_common.py:103 |
| `glob_covers(pat, sym, packages)` | 192-197 | fnmatch, restricted to the symbol's own module | validate.py:75; common.py:209; test_common.py:97-108 |
| `excluded_by(sym, exclusions, packages=None)` | 200-216 | The covering exclusion; a glob covers only `since <= as_of`, and mixed version formats are refused (210-213) | coverage.py:30; lang/javascript.py:2116; test_common.py:85-175; test_lang_java.py:134 |
| `name_groups(doc, surface)` | 219-231 | Groups `via: import` members that share a member name and a label | generate.py:108; overlay.py:104; recall.py:586, :590; test_common.py:127, :159 |

## Per-language lists

- **`NAME_KINDS` 30-32:** keys `go python java javascript`. It is indexed `NAME_KINDS[doc["lang"]]` at 228, but only after `"import" in ent.get("via", ())` short-circuits, so a missing key raises `KeyError` only for a `via: import` entry.
- **`vkey` 65-67:** the formats `go`, `v`, `mypy`, `jdk`, `node`, `express`. Anything else raises `bad version`.
- **Language-neutral split-module path:** `load_surface` 126-135, `split_api` 43-48, `surface_header` 148-162, `pkg_of_pattern` 181-185 and `glob_covers` 192-197.

## PHP change targets (02-architecture C22, C23, C29, C36, C42)

1. **`vkey` 58-71 (C22 "a new `vkey` format", C29).** Add a PHP format to the tuple at 65-67, e.g. `("php", r"php(\d+)\.(\d+)$")`, so `php8.6` gives `('php', (8, 6))`, and add it to the docstring at 59-64.
   - No clash with existing formats: `re.match` anchors at the start, and no existing format starts with `p`.
   - `excluded_by` (210-213) then orders a PHP `since` against a PHP `as_of` and refuses a mixed pair.
   - Existing keys are untouched, so outputs stay byte-identical.
   - Tests sit beside test_common.py:70-82 / :135-139 / :170-172.
2. **`NAME_KINDS` 30-32 (C29).** Add a `"php"` key.
   - C22 and C29 do not fix its value. The member kinds of C22's set are `method` and `property`; `construct`, `stream` and `variable` are not members.
   - The key is read only for a `via: import` entry, and C24 has no import form for built-ins. Whether `php.VIA_ENUM` admits `import` decides whether the value is ever used. Add the key anyway, since C29 lists it.
   - Tests sit beside test_common.py:86 / :162.
3. **No edit to the split-module path; C22 relies on it as it is.**
   - C22's ids split on the longest declared module: `standard.exec`, `PDO.PDO.query`, `random.Random\Randomizer.getInt` (owner `Random\Randomizer`), `stream.php://input`, and the `language` constructs.
   - This needs `# split: module` and a `# package` line for every module, the supplement modules `language` and `stream` included, before the first item (132-133).
   - `coverage.py` rolls up by `sym.pkg`, i.e. per extension.
4. **Observed risk, not assigned to any of the five rows.**
   - `Sym.owner`/`Sym.member` (18-24) split `name` on its last `.`. C36's stream pattern allows `.` in a scheme, and 01-product.md:17 names `compress.zlib://`.
   - For `stream.compress.zlib://`, `pkg` is `stream` and `name` is `compress.zlib://`, but `owner` comes out as `compress` and `member` as `zlib://`.
   - `name_groups` reads `.member` only for `NAME_KINDS` kinds, which excludes `stream`. The risk is real only if `php.py`'s `Index` or the overlay reads `owner`/`member` on `stream` rows.
5. **C23, C36, C42: nothing in this file.** The `callback=` grammar (74-113) is Express-only and is not touched.

Limitations: manual tier; nothing was run. Caller lists for widely used helpers (`ROOT`, `load_surface`, `load_map`) give the production call sites and point to the test files rather than every test line.
SMTC receipt: `smtc map … --session-id sf-repo-view-2026-11-11` was refused (not run; caller constraint) with proposedNext `sf-smtc-doctor health`; no other leg was run.
