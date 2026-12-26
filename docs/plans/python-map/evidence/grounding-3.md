# Gate 3 grounding: declarations of every existing file in `## Files`
One `sf-repo-view` dispatch per file (Scope = that file), subject git a8eba31. Each section is the agent's returned result, unedited.

---

## build/common.py

**Verdict: PARTIAL.** `build/common.py` has 3 top-level constants/classes and 8 functions. The Go-only assumptions sit in `split_api`, `vkey`, `PKG_NAMES` and the `# package` surface lines, and one kind tuple in `name_groups`.

It is PARTIAL for two reasons. First, the SMTC declaration inspection stopped at its `--limit 5`, so it covered only the first five declarations; I took the other six from an SMTC read of the whole file. Second, the callers come from text search, not a call graph.

The subject matches: HEAD is `a8eba31` and the sha256 is `ea6a3fc6…779baa132`. All line numbers are one-based (SMTC's inspection spans are zero-based and were converted). Caller paths are relative to the repository root.

**Declaration table** (file: `<repo>/build/common.py`)

| Lines | Declaration | Returns | Direct in-repo callers / users |
|---|---|---|---|
| 5 | `ROOT = pathlib.Path(__file__).resolve().parent.parent` | repository root `Path` | inside this file: `load_roles` L53, `load_surface` L58. Imported by `build/generate.py` L19, `build/overlay.py` L30, `build/coverage.py` L18, `build/validate.py` L12 (lines where they use it not listed) |
| 8–23 | `class Sym` — `__slots__` (id, kind, since, deprecated, detail, pkg, name). `__init__(self, sid, kind, since, deprecated, detail)` L12–15. `owner` property L17–19 returns the first dotted part of `name`, or None. `member` property L21–23 returns the last dotted part | instance | built only in this file by `load_surface` L65. Other files never construct it; they read it through the `load_surface` dict |
| 26 | `PKG_NAMES = {}` (maps import path to package name) | — | filled by `load_surface` L61. Read by `build/lang/go.py` L29–31 (imported inside a function) |
| 29–41 | `split_api(api)` | `(pkg, name)` tuple | `Sym.__init__` L15; `build/fmt_map.py` L26, L41 (imported at L14) |
| 44–49 | `vkey(v)` | 3-int tuple; raises `ValueError` if no pattern matches | `excluded_by` L90 only. `build/surface_go.py` L32 defines its own separate `vkey`; it is not a caller |
| 52–53 | `load_roles()` | parsed `schema/roles.yaml` | `build/validate.py` L33 |
| 56–66 | `load_surface(path)` | `{sid: Sym}`; also fills `PKG_NAMES` as a side effect | `tools/recall.py` L54; `build/overlay.py` L102; `build/generate.py` L48, L52; `build/coverage.py` L88; `build/validate.py` L34 |
| 69–70 | `load_map(path)` | parsed map YAML | `tools/recall.py` L53; `build/overlay.py` L100; `build/generate.py` L45; `build/coverage.py` L87; `build/validate.py` L20 |
| 73–77 | `labels_of(entry)` | list of label dicts (role, facet, args, returns, note) | `name_groups` L105; `tools/recall.py` L94; `build/overlay.py` L112; `build/generate.py` L61; `build/coverage.py` L45; `build/validate.py` L47 |
| 80–92 | `excluded_by(sym, exclusions)` | the exclusion dict that covers `sym`, or None | `build/coverage.py` L29 |
| 95–107 | `name_groups(doc, surface)` | `{(pkg, member, role, facet): sorted [api]}` | `tools/recall.py` L87; `build/overlay.py` L104; `build/generate.py` L56 |

Seven files import from this module, all found by searching for import statements: `build/{generate,overlay,coverage,validate,fmt_map}.py`, `build/lang/go.py` and `tools/recall.py`. Nothing uses `import common`.

**Go-specific assumptions, by line**

- **L9, L29–34** (Sym docstring, `split_api` docstring): an id is `<import path>.<Name | Type.Member>`.
- **L35**: `api.rfind("/")` assumes the package path is slash-separated, like a Go import path.
- **L38–39** (the core of C10): the package ends at the first `.` followed by an uppercase letter, which is Go's rule for exported names. With `os.path.join` or `subprocess.run`, `api.index(".", i)` finds no such segment and raises `ValueError`, so any Python id crashes `load_surface` through `Sym.__init__` L15 rather than returning a wrong split.
- **L14**: the `"-"` placeholder for "not deprecated" comes from the Go api surface format.
- **L17–23**: `owner`/`member` assume a name is at most `Type.Member`. For a deeper name, `owner` returns only the first part and `member` only the last.
- **L26, L59–61**: the `# package <path> <name>` line and `PKG_NAMES` exist because a Go import path can differ from its package name. `build/lang/go.py` L29–31 is the only reader.
- **L44–49** (C10/C21 `vkey`): only accepts `go1.25` / `go1` (Go toolchain) or `vX.Y.Z` (Go module semver). A Python-style `3.12` raises `ValueError` at L48.
- **L90**: glob exclusions compare `vkey(sym.since)` with `vkey(ex["as_of"])`, so `since` and `as_of` must be in the Go version formats.
- **L104** (C18): `s.kind in ("method", "imethod", "field")` uses Go api kinds (`imethod` is an interface method), and `"import" in ent.get("via", ())` depends on the `via` enum.
- **Outside the file but relevant:** `build/generate.py` L52 hard-codes `coverage/go-api-surface.txt` as the base surface it passes to `load_surface`.

No Go assumption: `ROOT` L5, `load_roles` L52–53, `load_map` L69–70, `labels_of` L73–77. `load_surface` L64 expects five tab-separated fields; that format is not Go-specific in itself.

**Tier:** structural for the declaration spans (SMTC inspection of the first five, plus the whole-file read); manual for the caller lists (text search).

**Limitations**
- The inspection's `--limit 5` left out `load_roles`, `load_map`, `labels_of`, `excluded_by` and `name_groups`. Their spans come from reading the file, not from a symbol parse.
- The callers are text matches, which cannot prove callers. A call made through an alias or a stored function reference would be missed. I did not name the function each caller sits in.
- I did not list where the importers use `ROOT` (that search came back truncated as a ref, so I narrowed it). I also did not trace which `Sym` attributes other files read.
- I skipped the architecture, imports, entry-points and reverse-dependency steps because they would not change a table for one file. I did not open `02-architecture.md` itself; the C10 text above comes from a line the search matched.

**SMTC receipt** (session `sf-orient-2026-09-23`)
1. **context from-files** (`--file build/common.py --token-budget 256`): run, ok. Ranked 72 files, truncated (`truncated: true`), no ref. Top-ranked are generated test files, then `tools/compose.py`, `tools/feed.py`, `tools/recall.py`. The core leg succeeded.
2. **inspect file** (`build/common.py --limit 5`): run, ok, "5 top-level declaration(s)", language python. The limit cut off 6 declarations; spans are zero-based and were converted.
3. **file read** (`build/common.py`, whole file): run, ok, 107 lines, not clamped. Source for the rest of the declarations and the assumption lines.
4. **file grep** (`common` references, max 20): run, ok, hit the result cap and was truncated, mostly docs matches. Replaced by leg 5.
5. **file grep** (import statements, max 20): run, ok, 7 matches, not truncated. The complete set of importers.
6. **file grep** (calls to `load_surface`, `load_map`, `load_roles`, `split_api`, `vkey`, `excluded_by`; max 40): run, ok, 28 matches, not truncated.
7. **file grep** (`labels_of`, `name_groups`, `PKG_NAMES`, `Sym`, `ROOT`; max 40): run, ok, but truncated to ref `ref-4` (about 2,060 tokens). Not opened; narrowed instead.
8. **file grep** (`labels_of`, `name_groups`, `PKG_NAMES`, `Sym`; max 30): run, ok, 19 matches, not truncated.
9. **analyze architecture / inspect imports / entry-points / deps reverse**: not run. They would not change a declaration table for one file.

---

## build/generate.py

**Verdict: ORIENTED.** `build/generate.py` has 9 top-level declarations and uses 6 `lg.*` names (5 in `build`, one of them also in `_typed_as_other`) plus 2 methods on the `lg.Index` object. `build/overlay.py` is the only other Python code that imports from it, and only `_Dumper` and `rule_id`. The Go-only code sits at lines 22, 52, 102–103, 129–140 and 162–174. That matches the line numbers in the C10/C21 plan.

I checked the subject before starting: HEAD is `a8eba31` and the sha256 is `f6f1a733…db77`. All line numbers below count from 1. The SMTC tools report positions counting from 0, so I added 1 and cross-checked against grep.

### Declaration table (`<repo>/build/generate.py`)

| Lines | Declaration | Signature | Returns | `lg.*` used | Direct callers |
|---|---|---|---|---|---|
| 17–19 | imports | `importlib, pathlib, shutil, sys, yaml`; `from common import ROOT, labels_of, load_map, load_surface, name_groups` | — | — | — |
| 21 | `HEADER` | str constant, format key `{map}` | — | — | `build` L94 |
| 22 | `EXT` | `{"go": "go"}` | — | — | `build` L145, L151 |
| 25–29 | `class _Dumper(yaml.SafeDumper)` | `ignore_aliases(self, data)` L28–29 | `True` (turns YAML aliases off) | — | `build` L92; `build/overlay.py` L31 import, L152 |
| 32–34 | `_str` | `_str(dumper, s)` | YAML scalar node, block style `\|` when the string has a newline | — | registered at L37 |
| 37 | module statement | `_Dumper.add_representer(str, _str)` | — | — | runs at import |
| 40–41 | `rule_id` | `rule_id(lang, lab, api)` | `poi-{lang}-{role}-{facet}--{api with / → _ and . → -}` | — | `build` L62; `build/overlay.py` L118 |
| 44–159 | `build` | `build(map_path, out_root=ROOT)` | `stem` (str); writes the rules and fixture trees; `sys.exit` on a tricky entry with no fixture | `lg.Index` L53, `lg.VIA` L63, `lg.matching` L67, `lg.imports_for` L111, `lg.qualifier` L112, `lg.synth` L121, `lg.render` L146; `idx.module_quals` L133 | `check` L185, `main` L211 |
| 162–174 | `_typed_as_other` | `_typed_as_other(body, line, pkg, mem, owner, idx, lg)` | bool | `lg.qualifier` L169; `idx.owners_of` L172 | `build` L134 only |
| 177–199 | `check` | `check(maps)` | `None`; `sys.exit` if output is stale | — (indirect, through `build`) | `main` L209 |
| 202–211 | `main` | `main()` | the result of `check`, or `None` | — | L214–215 `__main__`; `Makefile` L33 (`--check`) and L40 |

### Every `lg.*` name used
- **Module attributes (6):** `lg.Index` (constructor, L53), `lg.VIA` (constant default, L63), `lg.matching(sym, lab, idx, via)` (returns a rule-body dict, L67), `lg.imports_for(sym, idx)` (returns a set of packages, L111), `lg.qualifier(pkg)` (L112, L169), `lg.synth(sym, lab, idx, role_apis, n, via)` (returns `(bodies, decls)`, L121), `lg.render(imports, items, rid_by_api)` (returns a str, L146).
- **Methods on the `lg.Index` instance (2):** `idx.module_quals(pkg)` (L133) and `idx.owners_of(pkg, mem)` (L172).
- **Implied data shapes:**
  - Each line in a `synth` body is a tuple `(line, hits, dec)`.
  - Symbols come from `common.load_surface` and carry `.id .pkg .member .kind .owner .since .deprecated`.

### Go-specific lines
- **L22** `EXT = {"go": "go"}`: this is the only key, so `EXT[lang]` at **L145** and **L151** raises `KeyError` for any other language.
- **L52** hard-codes `"coverage/go-api-surface.txt"` twice as the base surface. The comment at L50–51 ("stdlib") has the same assumption.
- **L102–103** `by_name` filters on the Go API kinds `("method", "imethod", "field")`. `imethod` is a `$GOROOT/api` kind.
- **L129–134** the extra-hits test, which assumes Go syntax in three places:
  - `p.startswith(pkg + "/")` is Go import-path prefix semantics.
  - `f".{mem}"` plus the next-character check `("(", "", " ", ")")` is Go selector and call syntax.
  - `f"{pq}.{mem}"` is a package-qualified selector.
- **L135–140** turns a decoy line into a positive when a name-scoped (by-name) import entry matches it. This is how the engine matches imports, as seen through Go fixtures.
- **L166** regex `(\w+)\.{mem}\b` matches a Go selector.
- **L171** regex `var {x} \*?{q}\.(\w+)` matches a Go `var x *pkg.T` declaration.
- **Borderline, not strictly Go:**
  - L63–66: the `"import"` via value and the `groups` rule that keeps it only on the first peer symbol.
  - L107–112 and L113–118: packing fixture files by package qualifier.
  - L70: the `since` metadata field, which comes from Go api files.
  - L41: `rule_id`'s `/` and `.` replacements. They are neutral, but their collision behaviour for Python dotted names hasn't been checked.

### Limitations
- **The callers above are text-search results, not a call graph.** I did not run a structural caller analysis, so the caller column only lists candidates.
- **Four legs were not run.** `analyze architecture`, `inspect imports`, `entry-points` and `deps reverse` could not change a single-file inventory.
- **SMTC marks `generate.py` as generated output.** Its search result has `"generated": true` and `source_rank: build_output`. That is wrong, so any SMTC ranking that treats it as generated will rank it too low.
- **The context ranking was not useful here.** `context from-files` ranked generated fixtures highest and was cut off at 12 of 72 files.
- **Line numbers are hand-counted.** I counted from the whole-file read and cross-checked them against the grep line numbers at L25, 37, 40, 62, 92 and the symbol span 162–174. All of them agree.

### SMTC receipt
- `context from-files --file …/build/generate.py --token-budget 256`: ran; ok; returned 12 of 72 files, truncated; not useful for a single-file inventory.
- `inspect file --path …/build/generate.py --limit 5`: ran; ok; 5 of 9 declarations, capped by the limit; positions count from 0.
- `file read --path build/generate.py`: ran; ok; went to `ref-1` (about 2,604 tokens); `ref show ref-1` opened the full 215 lines, not clamped.
- `file grep` for declarations and `lg` calls: ran; ok; hit the 20-result cap and gave nothing useful, because matches came from other files.
- `file grep` for generate.py callers and imports: ran; ok; hit the cap with generated fixture headers, but found the Makefile callers at L33 and L40.
- `file grep` for `^(import|from) generate` and `generate.<name>`: ran; ok, complete (243 files); found only the `build/overlay.py` L31 import.
- `file grep` for `_Dumper` and `rule_id(`: ran; ok, complete; found `overlay.py` L118 and L152.
- `search symbol _typed_as_other`: ran; ok; `enumeration_complete: true`; span 162–174 (from 1); wrongly flagged `generated: true`.
- `analyze architecture`, `inspect imports`, `analyze entry-points`, `deps reverse`: not run; could not change the verdict for a single-file scope.

---

## build/validate.py

**Verdict: ORIENTED.** `build/validate.py` has one constant and two functions and runs 11 checks. The file contains no Go literals except an example path in the docstring. The Go assumptions sit one layer down, in `build/common.py`, which it calls at line 34: they decide what surface-ID format, `kind` names and exported-name rule a map must use. The subject hash `554f40c0…f317` matched and HEAD is `a8eba31`.

**Key files**
- `<repo>/build/validate.py` (87 lines, the subject)
- `<repo>/build/common.py`, which supplies `ROOT`, `load_map`, `load_roles`, `load_surface` and `labels_of`
- `<repo>/Makefile:26`, the only caller of the script (`$(PY) build/validate.py`)
- `<repo>/schema/map.schema.json`, loaded at line 14
- `<repo>/schema/roles.yaml`, loaded through `load_roles()` at line 33

**Declaration table** (line numbers start at 1)

| Declaration | Lines | Signature | Callers |
|---|---|---|---|
| `SCHEMA` (constant) | 14 | `SCHEMA = json.loads((ROOT / "schema" / "map.schema.json").read_text())` | `validate`, line 23 |
| `validate` | 17–69 | `def validate(path) -> list[str]`: takes a map path and returns error strings; an empty list means valid | `main`, line 78. Nothing else in the repo imports it. |
| `main` | 72–83 | `def main()`: reads `sys.argv[1:]` and exits 0 or 1 | `if __name__ == "__main__"` at lines 86–87, run by `Makefile:26` (`make check`) |

Imports: `fnmatch`, `json` and `sys` (line 9), `jsonschema` (line 10), `yaml` (line 11), and from `common` the names `ROOT`, `load_map`, `load_roles`, `load_surface` and `labels_of` (line 12).

**Checks performed**
1. **Line 20–22, YAML parse:** `load_map` raises `yaml.YAMLError`, and the function returns `not valid YAML` straight away.
2. **Lines 23–29, JSON Schema:** runs a Draft 2020-12 validator against `SCHEMA`. Errors are sorted by path, and when the path is under `entries[i]` the message names that entry's `api`.
3. **Lines 30–31, short-circuit:** any schema error stops the run before the meaning-level checks.
4. **Lines 39–41, duplicate entries:** the same `api` may appear only once.
5. **Lines 42–43, surface membership:** each `api` must be in `load_surface(doc["surface"])`.
6. **Lines 44–45, `match:` override:** requires `tricky: true`.
7. **Lines 49–50, closed roles:** each label's role must be in `roles.yaml`.
8. **Lines 51–53, facet membership:** the facet must belong to its role.
9. **Lines 54–56, duplicate role/facet:** a pair may appear only once per entry.
10. **Lines 58–66, stale exclusions:** each exclusion `match` must hit at least one surface symbol. It is treated as a glob if it contains `*`, `?` or `[` (line 61), and is filtered by `kinds` against `sym.kind` (line 64).
11. **Lines 67–68, mapped and excluded:** an exclusion that is not a glob must not also be a mapped entry.
- **Refuses empty input (`main`, lines 73–75):** with no arguments it validates every `maps/*.yaml`, and it exits with an error if that finds none.

**Go-specific assumptions**
- **`validate.py:5`:** the docstring's usage example is `maps/go.yaml`. This is cosmetic.
- **`validate.py:34`:** `load_surface(doc["surface"])` builds a `Sym` for every surface line, and that calls `common.split_api` (`common.py:29–40`). `split_api` finds where the package ends by looking for the first `.` after the last `/` that is followed by an **UPPERCASE** letter, which is Go's exported-name rule. For a Python ID such as `subprocess.run`, `api.index(".", i)` finds no qualifying dot and raises `ValueError`. That exception is not caught, so a Python surface would crash the validator rather than produce an error message. This is the most important one for Gate 3.
- **`validate.py:34` → `common.py:56–66`:** the surface file format is fixed: `# package <path> <name>` header lines, then five tab-separated fields (`sid, kind, since, dep, detail`). This comes from `build/surface_go.py`.
- **`validate.py:64`:** the exclusion `kinds` filter compares against the surface's `kind` names. In practice these are Go's (`func`, `method`, `imethod`, `type`, `var`, `const`, `field`, as seen in `maps/go.yaml` and `tools/recall.py:34–38`). `validate.py` does not check `kinds` values itself; whether `map.schema.json` does was not checked.
- **`validate.py:61–63`:** `fnmatchcase` over surface IDs. Nothing here is language-specific, but because `*` also matches `/` and `.`, what a glob selects depends on how the surface IDs are formatted.
- **`validate.py:73`:** with no arguments, every `maps/*.yaml` is validated together. That is not Go-specific, but once Python maps are added, each map gets validated against its own `surface` field and nothing else.

**Public surface:** `validate(path)` and the CLI `validate.py [maps…]`. **Entry points:** 1 (the `__main__` block, through `make check`). **Imports** and **Dependents** were not requested beyond the callers above. **Architecture:** not run, because this is a single-file structural question.

**Tier:** structural. The declaration spans come from SMTC `inspect file`; the checks and line numbers come from a full read of the file.

**Limitations**
- Callers were found by text search, which can locate callers but cannot prove there are no others. The one caller, `main`, is certain.
- I did not read `docs/plans/python-map/02-architecture.md` (C10, C21), so the list above is not matched against those items.
- I did not inspect `map.schema.json` for Go-specific constraints, such as an `as_of: go1.x` pattern (`vkey` in `common.py:43–48` accepts only `goN.M` or `vX.Y.Z`) or a fixed set of `kinds` values. That is a follow-up for Gate 3.
- The `context from-files` ranked list was cut off at 256 tokens. It did not affect the result.

**SMTC receipt**
- **`context from-files`** (`--file …/build/validate.py --output-format ranked_list --token-budget 256`): run; ok true; `truncated: true` (11 of 72 files shown), no ref. The ranking was not decisive here.
- **`inspect file`** (`--path …/build/validate.py --limit 5`): run; ok true; python; 3 declarations. Its line numbers start at 0, and I converted them to start at 1.
- **`file read`** (`--path build/validate.py`): run; ok true; 87 lines, not clamped. This is the source of the checks.
- **`file grep`** (`validate\.py|from validate|import validate|validate\(`): run; ok true; 16 matches, not truncated. It found the callers: `Makefile:26` and `validate.py:78`.
- **`file grep`** (`^def (…)|^ROOT|kind`): run; ok true; hit its result cap and was cut off. The query was too broad, so I narrowed it in the next grep.
- **`inspect file`** (`--path …/build/common.py --limit 5`): run; ok true; limited to 5 declarations.
- **`file grep`** (`^def (load_map|load_roles|load_surface|labels_of)\(`): run; ok true; 4 matches at `common.py` lines 52, 56, 69 and 73.
- **`file read`** (`--path build/common.py --start-line 1 --end-line 78`): run; ok true. This read shows the Go-specific behaviour of `split_api` and `load_surface`.
- **`analyze architecture`**, **`entry-points`** and **`deps reverse`**: not run, because they were not relevant to a structural question about one file.

---

## build/coverage.py

I've listed every declaration in `build/coverage.py`, but the callers rest on text search only, so this is PARTIAL rather than ORIENTED. The declarations and the JSON shape are fully verified.

**Verdict: PARTIAL.** `coverage.py` is a command-line script with three functions and no constants of its own. Nothing imports it; only the Makefile runs it. Its logic doesn't depend on the language, but everything it uses from `build/common.py` assumes Go.

Subject checked before the first project operation: HEAD is `a8eba31` and the sha256 matches `d9edafe8…2806`. The file is 111 lines. All line numbers below are one-based; SMTC `inspect` reports them zero-based and I converted.

### Declarations: `<repo>/build/coverage.py`

| Declaration | Lines | Signature | Output | Callers |
|---|---|---|---|---|
| imports | 17–18 | `argparse, collections, json, pathlib, sys`; `from common import ROOT, excluded_by, labels_of, load_map, load_surface` | — | — |
| `dispositions` | 21–31 | `dispositions(doc, surface) -> dict[sid, (state, obj)]` | `state` is `"mapped"` (obj = the map entry), `"excluded"` (obj = the exclusion dict) or `"unreviewed"` (obj = `None`) | `main` at line 89 |
| `report` | 34–77 | `report(doc, surface, disp) -> dict` | the coverage JSON described below | `main` at line 95 |
| `main` | 80–107 | `main()`. Command line: `coverage.py <map> [--list mapped\|excluded\|unreviewed] [--pkg P] [--check]` | `--list` prints one `sid\tkind` line per symbol, sorted, and writes nothing. `--check` exits with a "stale" error if the file differs, else prints "matches". With no flag it writes `coverage/<map-stem>-coverage.json` and prints a one-line summary | `if __name__ == "__main__": sys.exit(main())` at 110–111 |
| module constants | none | `ROOT` is imported from `common.py` line 5 | — | — |

**Callers outside the file (text search only):** `Makefile:34` runs `build/coverage.py $$m --check` for each map, and `Makefile:41` runs `build/coverage.py $$m` for each map. `MAPS := $(wildcard maps/*.yaml)` (`Makefile:12`), so a new `maps/python.yaml` is picked up without changes. No Python file imports the module.

### Coverage JSON shape (`report`, lines 60–76; written with `json.dumps(indent=1)` plus a trailing newline)

```text
{
 "_generated": "by build/coverage.py from <doc.surface> — do not edit",
 "lang": <doc.lang>,
 "surface": <doc.surface path>,
 "summary": {symbols, mapped, excluded, unreviewed, reviewed_pct (2 dp; 0.0 if empty),
             packages, packages_done, packages_partial, packages_untouched},
 "by_kind": { <sym.kind>: { <state>: count } }            // sorted; only states that occur
 "packages": { <sym.pkg>: {symbols, mapped, excluded, unreviewed,
               status: done|partial|untouched,            // done = 0 unreviewed; untouched = all unreviewed
               entries_by_role: { <role>: n } } }         // sorted; counts labels, not symbols
}
```

`excluded` and `unreviewed` stay separate counts, which matches D8/D12. Criterion C2 ("0 unreviewed") reads straight from `summary.unreviewed`.

### Go-specific assumptions

In `coverage.py`:
- **Lines 5–6, 14:** the docstring examples use `maps/go.yaml` and `net/http`. This is documentation only.
- **Lines 42, 92 (`sym.pkg`) and the package rollup at 37, 49–58, 70–73:** the package comes from `common.split_api` (`common.py` 29–41). That function ends the package at the first `.` after the last `/` that is followed by an **uppercase** letter, which is Go's rule for exported names. Most Python names are lowercase, so no split point is found and `api.index` raises `ValueError` (line 38).
- **Lines 41, 93 (`sym.kind`):** these are Go surface kinds taken from the surface TSV. `by_kind` has no fixed list of kinds, so Python kinds would pass through unchanged.
- **Line 88 (`load_surface`):** expects the Go surface format, a 5-column TSV `sid, kind, since, deprecated, detail` with `# package <path> <name>` headers (`common.py` 56–66).
- **Line 22 (`{e["api"]: e ...}`):** keys each entry by its `api` string, so there is one entry per symbol. There is no platform dimension anywhere in lines 21–77. **Criterion C24 (items carry platforms) has nowhere to live in either the dispositions or the JSON.**
- **Line 27 (`excluded_by`):** a glob exclusion only applies when `vkey(sym.since) <= vkey(ex["as_of"])`. `vkey` (`common.py` 44–49) accepts only `goN[.M]` or `vX.Y.Z`. A Python-style `3.12` raises `ValueError("bad version")`.
- **Line 96:** the output path uses the map's file stem, so `python.yaml` becomes `python-coverage.json`. This part is language-neutral.

### Limitations
- The callers are text-grade. My first grep hit its 20-result cap, though the narrower second grep found no other code callers. I didn't run a call graph.
- I skipped `analyze architecture`, imports, entry-points and reverse deps because none could change a declaration list for one file.
- The `make coverage` target named in line 100's error message wasn't checked: I didn't read the Makefile target names.
- `common.py` was read only at the lines listed above.

### SMTC receipt
- `context from-files --file build/coverage.py --token-budget 256`: run; ok/ok. Truncated (72 ranked files, 11 shown). Two neighbours are production sources: `tools/compose.py` and `tools/feed.py`.
- `inspect file build/coverage.py --limit 5`: run; ok/ok; Python, 3 declarations, zero-based spans. Gave the declaration list.
- `file read build/coverage.py`: run; ok/ok; 111 lines, not clamped. Gave signatures, the JSON shape and the Go-specific lines.
- `file grep 'coverage\.py|from coverage|…'`: run; ok/ok; hit the 20-result cap and was truncated. Gave the Makefile callers at 34 and 41.
- `inspect file build/common.py --limit 5`: run; ok/ok; stopped at 5 declarations. Located `Sym`, `split_api` and `vkey`.
- `file read build/common.py 1–40, 40–50, 56–100`: run; ok/ok. Gave the Go assumptions inherited through `split_api`, `vkey`, `load_surface` and `excluded_by`.
- `file grep '^def (load_surface|…)|platform'`: run; ok; returned `ref-5` (~2,838 tokens). Not opened; I narrowed the pattern instead.
- `file grep '^def (load_surface|excluded_by|labels_of|load_map)|^MAPS'`: run; ok/ok; 5 matches, not truncated.
- `analyze architecture`, `entry-points`, `deps reverse`: marked irrelevant for a one-file declaration question and not run.

---

## build/fmt_map.py

**Verdict: ORIENTED.** `build/fmt_map.py` has 5 functions, no module-level constants and no Python importers. Its only callers are two Makefile targets. It needs a Python change: it groups ids by package using `common.split_api`, which follows Go's naming rules, and `pkg_of_pattern` assumes Go's `/`-separated package paths.

The subject is bound: HEAD is `a8eba31` and the file's sha256 matches `647d7938…bea45`. The file is 85 lines. SMTC gives line numbers counting from zero, so I added one to each; all lines below count from one.

### Declaration table

| Line range | Declaration | Signature | Callers |
|---|---|---|---|
| L12–14 | imports | `sys`, `yaml`, `from common import split_api` | n/a |
| L17–19 | function | `one_line(d)` → `str`, using `yaml.safe_dump(..., default_flow_style=True, sort_keys=False, width=10**6, allow_unicode=True).strip()` | `render` L45, L54 |
| L22–27 | function | `pkg_of_pattern(pat)` → package string | `render` L49 |
| L30–55 | function | `render(text)` → canonical YAML text | `main` L72 |
| L58–63 | function | `canon(doc)` → tuple `(lang, surface, sorted entries JSON, sorted exclusions JSON)` | `main` L73 (twice) |
| L66–81 | function | `main()`, reading the CLI args `[--check] paths…` | `__main__` guard L84–85 |
| — | module constants | none | — |

Outside callers: the Makefile's `validate` target (L27) runs `build/fmt_map.py --check $(MAPS)` and its `fmt` target (L30) runs `build/fmt_map.py $(MAPS)`. Nothing imports the module: a search for `import fmt_map`, `from fmt_map` and `fmt_map.<fn>` found 0 matches in 243 files.

### Go-specific lines

- **L14**: imports `split_api`. That function ends the package at the first `.` followed by an **uppercase** letter, which is Go's rule for exported names. It is defined at `build/common.py` L29–41; that location and the rule come from `evidence/repository-structure.md` §71, not from a run in this session. Python ids like `subprocess.run` never split.
- **L23**: the docstring examples are all Go paths (`net/http.*`, `container/*`, `os.Getpid`).
- **L25**: `head[head.rfind("/") + 1:]` assumes `/`-separated package paths and treats a `.` after the last `/` as the start of the member.
- **L26**: adds an uppercase `"X"` to a head ending in `.` so that `split_api`'s uppercase rule fires. This is a workaround for Go's naming rule.
- **L27**: `head.rstrip("/.")` falls back to Go path separators.
- **L41**: entries are grouped by `split_api(e["api"])[0]`. This is the main dependency on C10: ids that don't split end up in the wrong package groups.
- **L49**: exclusions are grouped through `pkg_of_pattern`, so they inherit L25–27.

These parts don't depend on the language: L44 sorts by the raw `api` string, L53 sorts exact matches before globs using `*?[`, and L43/L51 draw the package header rule.

### Structural note for Gate 3 (not Go-specific)

`render` writes only the `lang` and `surface` top-level keys (L38) before `entries` and `exclusions`. `canon` compares only those four fields (L62–63). A new top-level key, such as one a Python map might add, would be dropped silently and the data-preservation check at L73 would not notice. All the map files I sampled (5 `go-ext-*`; the search was truncated at 20 matches) have only these four keys today.

### Limitations

- The caller evidence is a text search, not a call graph. It rules out import-based callers across 243 files, but can't prove there is no dynamic invocation.
- The first caller search was truncated at 20 matches, mostly docs. A narrower search then found the complete set of invocations (7 matches, not truncated).
- I did not rerun `split_api`'s own behaviour; that is `common.py`'s concern (`proposedNext: sf-codebase-intel understand common.split_api`).
- I skipped the architecture, entry-point and dependency steps because the scope is a single file and the question is about declarations.
- The `context from-files` ranking was truncated (12 of 72 shown) and ranked generated fixtures highest, so I didn't use it as evidence.

### SMTC receipt

- `context from-files --file build/fmt_map.py --token-budget 256`: run; ok/ok; truncated (12 of 72 ranked). Not deciding.
- `inspect file build/fmt_map.py --limit 5`: run; ok/ok; 5 top-level functions, 3 imports, python; not truncated. Source of the declaration spans.
- `file read build/fmt_map.py`: run; ok/ok; 85 lines, not clamped. Source of the signatures and the Go-specific lines.
- `file grep 'fmt_map|one_line|pkg_of_pattern|canon\(|split_api'`: run; ok/ok; truncated, ref-2 (2116 tokens) opened. Found the Makefile L27/L30 callers and doc cross-references.
- `ref show ref-2`: run; ok. 20 matches, max_results_hit.
- `file grep` for imports of `fmt_map`: run; ok/ok; 0 matches in 243 files, not truncated. No Python importers.
- `file grep` for script invocations: run; ok/ok; 7 matches, not truncated. The complete set of invocation sites.
- `file read Makefile L20–31`: run; ok/ok. Confirms the `validate` and `fmt` targets.
- `file grep '^[a-z_]+:'`: run; ok/ok; truncated at 20. Current maps have only the lang, surface, entries and exclusions keys.
- Hash and HEAD check (native `shasum`/`git`, the protocol's binding step): matched.

Files:
- <repo>/build/fmt_map.py
- <repo>/Makefile
- <repo>/build/common.py

---

## tools/recall.py

Verdict: ORIENTED

`tools/recall.py` (133 lines, sha256 matches the packet at a8eba31) has two top-level functions, `forms_for` and `main`, plus a closure `was_read` inside `main`. Its only outside caller is the `make regress` target, which keeps just the TOTAL line (`grep ^TOTAL`) and looks inside it for the text `sites 0,`.

**Declarations** (line numbers start at 1; SMTC gave zero-based 32–43 and 46–128)

| Declaration | Lines | Signature | Callers |
|---|---|---|---|
| `forms_for` | 33–44 | `def forms_for(sym, role)` returns a set drawn from `call`, `ref`, `write`, `key`, `lit`, `decl`. It reads `sym.kind` and `sym.detail`. | `main` at line 95 only |
| `main` | 47–129 | `def main()` reads its arguments from `sys.argv`: `<map.yaml> <oracle.tsv> <poi.jsonl> [--map-only] [--scan <scan.json>]` | line 133 `if __name__ == "__main__"`; Makefile lines 74–75 (once with `--map-only`, once without, both with `--scan`) |
| `was_read` (inside `main`) | 70–71 | `def was_read(f)`: true if any path the scan read equals `f` or ends with `"/" + f` | `main` at line 72 |

It imports `labels_of`, `load_map`, `load_surface` and `name_groups` from `build/common.py` (lines 29–30). From the surface objects it uses only `.id`, `.kind` and `.detail`.

**Input formats**
- **Oracle TSV (lines 58–65):** every line is split into exactly four tab fields: `sym form file line`. Lines starting with `#` are skipped, except `#file\t…`, whose third field is recorded as a type-checked file. Each other row adds `(file, int(line))` under `(sym, form)`. Two current behaviours matter for Gate 3:
  - A malformed line fails only through an uncaught `ValueError` traceback, not a clean fatal message (T5).
  - An oracle symbol that no map entry names is dropped silently. Nothing today detects the "resolved, not in surface" case from C19.
- **poi JSONL (lines 76–84):** one JSON record per line. It uses `where.file`, `where.line`, `where.end_line` (optional, defaults to `line`), `where.test` (skipped when true), `labels.api`, `labels.role`, and `labels.origin` (`"overlay"` is skipped under `--map-only`). Records for files the oracle did not check are dropped.
- **`--scan` JSON (lines 68–73):** reads only `json["paths"]["scanned"]`, which is Opengrep's scan output. Checked files the scan never read move to `skipped`. Their sites are counted as `unread` rather than as misses.

**TOTAL line** (lines 118–121, printed after a blank line):
```
TOTAL oracle sites {want}, found {covered} -> recall {r:.1f}%; points {points}, over-match {extra} -> precision {p:.1f}%; function values (invisible to patterns) {values}[; {unread} sites in {len(skipped)} files the scan did not read]
```
The bracketed tail appears only when `skipped` is non-empty. Around it are a per-entry table (header at line 112) and a "misses / over-matches (first 3 per entry)" list.

**Go-specific lines**
- 3–8: docstring naming go/types, `go build -C tools/oracle/go`, `corpus/caddy`, `maps/go.yaml`.
- 18–19, 22: `exec.Command`, ENGINE-NOTES §9, `fmt.Fprintf`/ResponseWriter.
- 34: kinds `("func", "method", "imethod")` map to `{"call"}`.
- 36: kind `"var"` maps to `{"ref", "call"}`.
- 38–39: kind `"field"` maps to `{"write", "key"}` for config/sink roles, otherwise `{"ref"}`.
- 40: `detail.startswith("struct")` maps to `{"lit"}` (Go type detail).
- 42: `detail.startswith("func(")` maps to `{"decl"}` (Go func type).
- 99: function values are counted only for kinds `("func", "method")`.
- The code has no `.go` path literal. Test exclusion depends on `where.test`, which `feed.py` sets (`_test.go`/`testdata/`), not this file. The `.go` literals are in Makefile lines 64–77 (`GO_CORPORA`, the Go oracle, `--include='*.go'`).

**Things Gate 3 must account for (from the Makefile call site)**
1. Makefile lines 74–75 wrap the command as `$(... recall.py ... | grep ^TOTAL)` with no pipefail, so recall.py's exit status is lost. A fail-closed exit from C19, or T6's "failed run prints no TOTAL", would just give an empty value and the loop would carry on. Making C19 fail closed needs a Makefile change too.
2. Line 76 matches `*"sites 0,"*` in the TOTAL text to hide maps with no sites. The counted categories should go after the existing text, leaving `TOTAL oracle sites N,` unchanged.
3. Line 93, `surface[ent["api"]]`, raises a bare `KeyError` if a map entry is missing from the surface. That is a separate failure from C19's oracle-side check.

**Tier:** structural (declarations from the parser; formats and TOTAL read from the file).

**Limitations**
- Callers come from text search, not a call graph. The first `recall.py|forms_for` grep stopped at its 20-result cap. A narrower `^TOTAL|TOTAL oracle|import recall|from recall` search was complete: no Python module imports recall.py, and only Makefile lines 74–75 read TOTAL. `docs/TOOLING.md` (lines 201–247) documents the tool but does not call it.
- SMTC listed only top-level declarations; I found `was_read` by reading the file.
- I didn't run the architecture, imports, entry-points or reverse-dependency legs; they wouldn't change the answer for a single file. `build/common.py` wasn't opened.

**SMTC receipt**
- hash check: `git rev-parse` + `shasum` (packet binding, not SMTC): run; a8eba31 and sha256 match.
- context from-files `--file …/tools/recall.py --token-budget 256`: run; ok:true; 72 ranked, list truncated to 11; recall.py ranked first.
- inspect file `tools/recall.py --limit 5`: run; ok:true; python; 2 top-level functions, imports listed; not truncated.
- file read `tools/recall.py` (whole file, `--max-tokens 4096`): run; ok:true; 133 lines, not clamped.
- file grep `recall\.py|forms_for`: run; ok:true; hit the 20-result cap; gave the line-95 call and Makefile 74–75.
- file grep `\^TOTAL|TOTAL oracle|import recall|from recall`: run; ok:true; 3 matches, complete.
- file read `Makefile` 64–82: run; ok:true; the `regress` target.
- analyze architecture / imports / entry-points / deps reverse: irrelevant for this single-file question.

Files: <repo>/tools/recall.py, <repo>/Makefile, <repo>/build/common.py

---

## tools/gosec_recall.py

Verdict: ORIENTED. `tools/gosec_recall.py` is a single-function CLI script (55 lines). Its only executable caller is one line in `make regress`, and the Go-specific parts are concentrated on four code lines: 34, 40, 45 and 47.

The subject matches the packet: HEAD is `a8eba31` and the file's sha256 is `14864510…fba4`. Line numbers below are one-based. SMTC reported zero-based spans, which I converted.

**Declaration table**

| Declaration | Lines | Signature | Callers |
|---|---|---|---|
| module docstring | 2–17 | — | — |
| `import argparse, collections, json, subprocess` | 18 | — | — |
| `main` | 21–51 | `def main():` (no parameters, returns None; parses argv itself) | line 55 (`__main__` guard); nothing imports the module |
| `if __name__ == "__main__": main()` | 54–55 | — | `<repo>/Makefile:77` (`regress`) |

The CLI takes positional `root` and `records` (a feed.py `poi.jsonl`), plus `--misses` (store_true). The Makefile call is:
```
if grep -rqs --include='*.go' 'nolint:.*gosec' corpus/$$c; then python3 tools/gosec_recall.py corpus/$$c $(SCRATCH)/$$c.poi.jsonl; fi
```
It never passes `--misses`, and its gate on the call is Go-specific too.

What `main` does, step by step:
- **L29–32:** indexes the records by `(r["where"]["file"], r["where"]["line"])`. The key's file part must be relative to the root. It collects `labels.api` values, but the only thing ever checked is whether that list is empty. The API names are never used.
- **L34–43:** runs `grep` as a subprocess and splits each output line with `split(":", 2)`. If the matched text is a comment on a line of its own, the directive is moved to the next line, and that line is re-read from the file.
- **L44–45:** refuses to run on zero directives. The error exits with status 1 and prints to stderr.
- **L46:** a directive counts as covered when some point starts on its line.

**Output format** (stdout)
- L47, always printed:
  `print(f"gosec-reviewed lines covered: {len(hit)}/{len(rows)} ({100 * len(hit) / len(rows):.0f}%)")`
  Example: `gosec-reviewed lines covered: 34/43 (79%)`. The 34/43 comes from `docs/BASELINES.md:130`. The 79% is computed from the format string, not taken from a run.
- L51, only with `--misses`, one line per uncovered line:
  `print(f"  miss {f}:{ln}  {code[:100]}")`
- L45, on zero directives (stderr, exit 1):
  `f"error: no //nolint:gosec lines under {root} — nothing measured"`

**Go-specific lines** (the Gate 3 change points)
- **L34:** `["grep", "-rn", "--include=*.go", "nolint:.*gosec", root]`. This holds both the file extension (`*.go`) and the marker regex (`nolint:.*gosec`).
- **L40:** `if code.strip().startswith("//"):`. This hardcodes Go's comment prefix to spot a directive on a line of its own. Python would need `#`.
- **L41–42:** the next-line rule itself. It is golangci-lint semantics. Whether `# nosec` should follow the same rule is a Gate 3 decision; I have not verified how Bandit handles it.
- **L45:** the error text names `//nolint:gosec`.
- **L47:** the output label says `gosec-reviewed`. C12 requires Go output to stay unchanged, so this label has to stay exactly as it is for Go.
- **Docstring L3, L5, L7–11:** Go, gosec and go/types wording.
- **Outside scope:** `Makefile:77` runs its own `--include='*.go' 'nolint:.*gosec'` check before calling the tool.

**Architecture:** one hotspot, the single function `main`. There are no violations, and dependencies are standard library only.

**Tier:** structural. The declarations and imports come from SMTC `inspect file`; the callers, output format and Go-specific lines come from reading the file and text search.

**Limitations**
- Callers come from text search, not a call graph. The narrowed grep searched 243 files with no truncation and found one executable invocation (`Makefile:77`); the other matches are in documentation (`docs/`) plus the script's own usage text (L5). Shell or dynamic invocations that don't spell out the name would not be seen.
- I skipped architecture, imports, entry-points, reverse-deps and cycles: none could change the verdict for a one-function file.
- `docs/plans/python-map/02-architecture.md` (C12, C19) was not re-read. I saw only its two matching lines, C12 (row 10) and Fit (row 49).
- SMTC flagged `dirty_build: true` (only `.smtc-cache/` is untracked). The subject hash was verified.
- Robustness issue, not language-specific: `split(":", 2)` at L38 will mis-parse a path that contains `:`.

**SMTC receipt**
- `context from-files --file <root>/tools/gosec_recall.py --output-format ranked_list --token-budget 256`: run, ok/ok. Subject ranked first (0.1605); 11 of 72 files shown, `truncated: true` from the budget; nothing else needed.
- `inspect file --path <root>/tools/gosec_recall.py --limit 5`: run, ok/ok, python. One declaration, `main` (zero-based 20–50), and four imports.
- `file read --path tools/gosec_recall.py`: run, ok/ok. 55 lines, not clamped; source of the quoted lines.
- `file grep --pattern 'gosec_recall'`: run, ok/ok. 20 of an unknown number of matches (`max_results_hit`, truncated), so I narrowed the pattern.
- `file grep --pattern 'gosec_recall(\.py)? |import gosec_recall|from gosec_recall'`: run, ok/ok. 10 matches, not truncated; one executable caller (`Makefile:77`) and no imports.
- `file read --path Makefile --start-line 68 --end-line 82`: run, ok/ok. The caller's context (`regress` loop).
- `analyze architecture`, `inspect imports`, `analyze entry-points`, `deps reverse`, `analyze cycles`: irrelevant; none could change the verdict for a one-function file.

---

## tools/feed.py

**Verdict: ORIENTED.** `<repo>/tools/feed.py` has 5 functions and 5 module-level names. No Python module imports it: it is only ever run as a command. It prints one JSON record per line with 9 top-level fields, and prints a stats line to stderr. The Go-specific code sits in the helper `go_package_decl` and its sub-helper, the `.go` check at line 146, and the test flag at line 163. The file has no check for tab, CR or LF anywhere.

I checked the file against the packet: its sha256 matches `27258d0e…f8c1` and HEAD is `a8eba31`. All line numbers below are one-based.

**Declaration table**

| Name | Lines | Signature | Callers |
|---|---|---|---|
| `CWE_RE` (constant) | 17 | `re.compile(r"CWE-(\d+)")` | `main` L136 |
| `listify` | 20–23 | `listify(v)` | `main` L110, L135, L178, L180 |
| `flatten_trace` | 26–46 | `flatten_trace(node, acc, depth=0)` | calls itself at L43 and L46; `main` L124, L129 |
| `_SRC` (cache dict) | 49 | `{}` | `go_package_decl` |
| `_TOP` (regex) | 50 | `^(func\|var\|const\|type)\b` | `go_package_decl` L70 |
| `_VAR` (regex) | 51 | Go `var name … =` pattern, with an optional tab before the name | `go_package_decl` L72, L75–76 |
| `go_package_decl` | 54–77 | `go_package_decl(path, line)`, returns `(name, start_line)` or `None` | `main` L146 only |
| `_in_var_block` | 80–88 | `_in_var_block(src, i)` | `go_package_decl` L75 only |
| `main` | 91–205 | `main()`; command line: `scan_json --root R [--kind audit\|vuln\|all] [--min-severity INFO\|WARNING\|ERROR]` | L208–209 `__main__`; `Makefile` L72 |

Other places that run it or read its output: `tools/compose.py` reads `where.function`, `where.test` and `where.function_line` (L44, L54). `tools/recall.py` L7 and `docs/TOOLING.md` L101–102 only show how to run it.

**Emitted record fields (L151–188)**
- `id`, `kind` (`vuln`, `audit` or `unlabelled`), `rule`, `says`
- `where`: `file`, `line`, `end_line`, `function`, `function_line`, `scope`, `test`
  - `scope` can be the engine's own `enclosing_context.kind`, `"function"` (L145), `"package-var"` (L147) or `"package"` (L149).
- `code`, `bindings`, `flow` (a list of `{file, line, expr}`, or null), `fix`
- `labels`: `role`, `facet`, `api`, `severity`, `category`, `technology`, `cwe`, `owasp`, `confidence`, `likelihood`, `impact`, `origin` (`map` or `overlay`)
- Stderr stats keys (L101, L205): `total`, `vuln`, `audit`, `unlabelled`, `with_trace`, `overlay_duplicate`, `emitted`. A count of refused paths would go here.
- Duplicate removal (L193–201) uses the key `(file, line, end_line, api, role)`.

**Go-specific lines**
- L5–9: the docstring example uses `rules/go` and caddy. This is documentation only.
- L50 `_TOP`: Go top-level keywords.
- L51 `_VAR`: Go `var` syntax that assumes gofmt tab indentation.
- L54–77 `go_package_decl`: finds the enclosing declaration for package-level closures. It looks for `var (` and `const (` blocks and tab-indented lines.
- L80–88 `_in_var_block`: walks back to find a `var (` block.
- L144: the `$F` fallback requires the matched line to start with `func`. This is a Go assumption about where a function starts; Python code starts with `def` or `async def`.
- L146: `r["path"].endswith(".go")` gates the `go_package_decl` call. This is where a Python counterpart would branch.
- L147 and L149: the scope values `"package-var"` and `"package"` use Go terms. The module-level scope for Python belongs here.
- L163: `"test": path.endswith("_test.go") or "/testdata/" in f"/{path}"`. The Python test-file flag goes here.
- For the tab/CR/LF refusal, the natural place is L131–133, where `path` comes from `r["path"]`, before any record is built. Nothing is refused today. L132 also strips `--root` with a plain `startswith` string check, not a check on whole path segments.

**Tier:** structural (SMTC declaration parse plus reading the file text).

**Limitations**
- `inspect file --limit 5` stopped after 5 declarations. I took the rest from the full-file read and from grep.
- The callers come from grep, not from a call graph. That is reliable for this small single-file script, but it proves no reachability.
- I skipped the repository-wide steps (architecture, imports, entry-points, reverse dependencies) because the scope is one file.
- I listed where things are and did not judge whether any change is safe. For that, use `proposedNext: sf-impact change main`.

**SMTC receipt**
1. `context from-files --file …/tools/feed.py --output-format ranked_list --token-budget 256`: run; `ok: true`; 72 files ranked, truncated. `feed.py` ranked first; the next production file was `tools/compose.py`.
2. `inspect file --path …/tools/feed.py --limit 5`: run; `ok: true`; language python; 5 of the declarations, cut off by the limit; 6 imports.
3. `file read --path …/tools/feed.py`: run; `ok: true`; 209 lines returned as `ref-6` (about 2,433 tokens).
4. `ref show ref-6`: run; `ok: true`, not clamped; the full file text.
5. `file grep` over the declaration names and `feed.py`: run 3 times; `ok: true`. The first run hit its 20-result cap and mostly matched other files. The second run found all 18 matches, 17 of them in `feed.py`. The third run found who runs `feed.py` (Makefile L72) and hit its result cap.
6. `analyze architecture`, `inspect imports`, `analyze entry-points`, `deps reverse`: not run, because they do not apply to a single-file scope.

---

## tools/scan.sh

**Verdict: FAILED.** The required SMTC core leg (`context from-files`) failed because `tools/scan.sh` is not in SMTC's code graph; shell looks unsupported. Everything below comes from reading the files directly, so it is the **manual** tier. I did check the subject: HEAD is `a8eba31`, and both the working-tree `tools/scan.sh` and the committed version at HEAD hash to `241488b4…e251a`, matching the packet. That check ran after the SMTC legs, not before them as the protocol asks.

**In short:** the only code caller is the `make regress` recipe (`Makefile:71`), which pipes the script's output into `| tail -1`. That pipe loses the exit status, and the scan target is a whole directory, so the engine's default `test/` skipping applies to Go numbers today.

### Arguments
- `$1` TARGET (required): `TARGET="${1:?usage: ./scan.sh <target> [ruleset ...]}"; shift`. The engine gets it as a single path (a directory in every caller).
- `$2..` rulesets (at least one required). Each becomes `--config <r>`: `CFG=(); for r in "$@"; do CFG+=(--config "$r"); done`
- Environment variables:
  - `DEPTH` (default `-1`): `DEPTH="${DEPTH:--1}"`
  - `OPENGREP_BIN`: read by `resolve_engine` in `tools/_common.sh`. It is checked before `engine.yaml` `bin:`, which is checked before `opengrep` on PATH.
- NAME is `basename "$TARGET"`, and all outputs are keyed by it.

### Invocation (exact)
```
TAINT=(--taint-interfile --taint-interfile-depth="$DEPTH" --taint-intrafile
       --dataflow-traces --output-enclosing-context)
"$OG" scan "${CFG[@]}" "${TAINT[@]}" --json  --quiet --output "$OUT/$NAME.json"  "$TARGET" 2>>"$OUT/$NAME.err"
"$OG" scan "${CFG[@]}" "${TAINT[@]}" --sarif --quiet --output "$OUT/$NAME.sarif" "$TARGET" 2>>"$OUT/$NAME.err"
```
- The engine runs **twice**, a full scan each time. A timeout or memory limit has to cover both runs, or apply to each one.
- There are no include, exclude or file-list flags. File selection is entirely the engine's default for a directory target, including its default `test/` skipping.

### Outputs
All outputs go to `OUT="$REPO/scan-results"`, which is hardcoded. It happens to equal `SCRATCH := scan-results` in `Makefile:13`, but only by convention.
- `$NAME.json`: the only output `regress` uses (`feed.py`, `recall.py --scan`).
- `$NAME.sarif`: nothing in `regress` reads it.
- `$NAME.md`: a report built with jq from the JSON; nothing in `regress` reads it.
- `$NAME.err`: stderr from both runs, **appended** (`2>>`) and never truncated.
- On stdout, a banner, then a warning if the `.err` file contains "interfile search stopped at depth", then the list of files written. The last line is `"    N findings, M errors"`, which is what `| tail -1` in the Makefile shows.

### Exit behaviour
- The script runs under `set -euo pipefail`. It exits non-zero when:
  - `resolve_engine` fails (`|| exit 1`);
  - TARGET is missing (`${1:?}`);
  - no ruleset is given (`exit 1`);
  - either engine run exits non-zero;
  - any `jq` call fails.
- The `.err` file accumulates across runs, so the depth-truncation warning can fire from an earlier run's stderr.
- If a run fails or is killed, the `.json` from the previous run may still be on disk. I have not verified whether the engine writes `--output` only on success.

### Callers
1. `Makefile:71` (`regress`), once per Go corpus in `caddy filebrowser gotify memos shiori`:
   `tools/scan.sh corpus/$$c rules $(SCRATCH)/$$c.overlay.yaml | tail -1; \`
   - The target is a directory, and the rulesets are `rules/` plus the per-corpus overlay.
   - The pipe drops the scan's exit status, and the next line runs `feed.py $(SCRATCH)/$$c.json` either way (its stderr goes to `/dev/null`). This is the fail-open path that the C16/T5 notes in `gate-2-qa.md:9` describe.
2. I found no invocation from any file under `tools/`. Searching for `scan.sh`, `scan-results/`, and `scan.sh` followed by a quote, space or paren turned up only the script itself and the Makefile. The only other mentions are in docs (`docs/TOOLING.md:23,24,237`; plan and evidence files).
3. `tools/recall.py:5-8` (docstring) uses the same `scan-results/` paths but does not call the script.

### Implications for Gate 3 (N3, "Go must not move")
- Today the Go numbers depend on the engine walking a directory with its default ignores. Switching to an explicit regular-file list changes that for Go unless the new mode is opt-in. For example, an env var or flag that only the scoped Python regress uses, with the directory form left unchanged otherwise. The alternative is to show Go parity with a `make regress` diff.
- The timeout has to cover both engine runs. The cheaper option is to drop or skip the SARIF run under `regress`, since nothing there reads it.
- Failing closed also needs a Makefile change: `set -o pipefail` or no `| tail -1`, and deleting the old `$c.json` before the scan. Changing the script alone is not enough.
- Unverified platform point: macOS has no `timeout` command by default (GNU coreutils provides `gtimeout`), and `ulimit -v` is generally not enforced on Darwin.

### Limitations
- Required core failed (shell not in the graph), so this is manual evidence only. Proposed next: `sf-smtc-doctor capability` with the failing argv below.
- All grep legs were truncated at 20 results. Code matches came before docs in the output, but the caller list is a text search, not a proof that no other callers exist.
- There is a stray temp file, `docs/plans/python-map/.gate-2-qa.md.r4n8x2.tmp`; I noted it and did not touch it.

### SMTC receipt
- `context from-files --root <root> --file <root>/tools/scan.sh --output-format ranked_list --token-budget 256 …`: refused, ok:false, `analysis_failed` / `PersonalizationSeedsNotInGraph` (scan.sh is not in the graph). Required core failed.
- `file read --path tools/scan.sh`: run, ok:true, 65 lines, not clamped.
- `file grep --pattern 'scan\.sh'`: run, ok:true, truncated (max_results_hit). Caller candidates: Makefile:71 plus docs.
- `file read --path Makefile --start-line 55 --end-line 90`: run, ok:true, clamped (29 lines). Contains the `regress` recipe.
- `file read --path tools/_common.sh`: run, ok:true, 18 lines. Contains `resolve_engine`.
- `file grep` (invocation / `scan-results/` pattern): run, ok:true, truncated. Only hits are recall.py docstring usage and docs.
- `file grep` (Makefile vars / quoted `scan.sh`): run, ok:true, truncated. Found `SCRATCH := scan-results` (Makefile:13), and no caller under tools/.
- Hash check (git/shasum, run after the SMTC legs): HEAD is `a8eba31`, and the sha256 of both HEAD and the working tree matches the packet.

Files: `<repo>/tools/scan.sh`, `<repo>/tools/_common.sh`, `<repo>/Makefile`

---

## tools/fetch-corpus.sh

**Verdict: FAILED.** The required SMTC core leg can't process shell scripts. I got the structure from a full SMTC read of both files, so it is manual-tier evidence.

`tools/fetch-corpus.sh` is a bash wrapper around a Python heredoc. It reads `corpus.yaml` with regexes, then runs `git clone` and `git checkout` for each corpus that isn't already on disk. No code runs it; the Makefile only mentions it in an error message.

The core leg `smtc context from-files` returned `ok:false` with `analysis_failed: PersonalizationSeedsNotInGraph` for the file. That is a capability refusal (the `.sh` file is not in the SMTC graph). `proposedNext: sf-smtc-doctor capability` with argv `smtc context from-files --root <repo> --file <repo>/tools/fetch-corpus.sh --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-sf-orient-2026-09-23`.

**Key files**
- `tools/fetch-corpus.sh` (31 lines; sha256 matches the packet; HEAD is a8eba31)
- `corpus.yaml` (32 lines)
- `Makefile` (`regress` target, lines 61–80)
- `docs/TOOLING.md` (lines 85–96)

**Script structure** (`<repo>/tools/fetch-corpus.sh`)
- L4 `set -euo pipefail`. L5 `R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"`. L6 `mkdir -p "$R/corpus"`. L7 `python3 - "$R" <<'PY'`. The heredoc is quoted, so the shell doesn't expand anything inside it.
- Parsing lines, quoted exactly (L10–21):
  ```python
  text = (root / "corpus.yaml").read_text()
  # deliberately dependency-free: corpus.yaml is a flat, known shape
  entries, cur = [], {}
  for line in text.splitlines():
      m = re.match(r"\s*-\s*name:\s*(\S+)", line)
      if m:
          if cur: entries.append(cur)
          cur = {"name": m.group(1)}; continue
      for k in ("repo", "commit"):
          m = re.match(rf"\s*{k}:\s*\"?([^\"\s]+)\"?", line)
          if m and cur: cur[k] = m.group(1)
  if cur: entries.append(cur)
  ```
  - Only `name`, `repo` and `commit` are captured. `corpora:` and `langs:` are ignored, and so is any other key, which will include the new `paths:`/`exclude:` from C19.
  - Any later indented `repo:` or `commit:` line overwrites the current entry's value, even if it sits in a nested block.
  - `name` is taken as `\S+` and never checked.
  - There is no check for hex, length or URL scheme.
- Git command lines, quoted exactly (L28–29):
  ```python
  subprocess.run(["git", "clone", "--quiet", e["repo"], str(dest)], check=True)
  subprocess.run(["git", "-C", str(dest), "checkout", "--quiet", e["commit"]], check=True)
  ```
  - Neither command has `--` before its arguments, and nothing restricts the URL to https.
  - The clone is a full clone (no `--depth`), and the checkout leaves a detached HEAD.
  - After checkout, nothing checks the resulting HEAD against the pin (`rev-parse`) or confirms the tree is clean.
- Skip and exit behaviour:
  - L24 `dest = root / "corpus" / e["name"]`: the name goes into the path unchecked, so a name like `../x` would escape `corpus/`.
  - L25–26 `if dest.exists(): print(f"  {e['name']}: present"); continue`: the only test is whether the directory exists. There is no HEAD, clean-tree or pin check.
  - `check=True` means the first git failure raises `CalledProcessError`. That gives a nonzero exit with a traceback and stops the remaining entries.
  - If the clone succeeds but the checkout fails, `corpus/<name>` is left behind at the default branch. The next run prints "present" and skips it, so it silently stays on the wrong commit.
  - An entry missing `repo` raises `KeyError` at L27, but only when the directory is absent.
  - Output is one "present", "cloning" or "at" line per entry.

**`corpus.yaml` shape in use**
```yaml
corpora:
  - name: <id>
    repo: https://github.com/<org>/<repo>
    commit: <abbrev hex>          # quoted except caddy
    langs: [go|python|java]       # optional trailing comment
```
- There are seven entries: caddy `c18099a0`, filebrowser `"833d90888"`, gotify `"74b75e931e61"`, memos `"61ea0711f884"`, shiori `"9a9a426acaca"`, jinja `"5ef70112"` and stapler `"794e47992"`.
- Every pin is abbreviated (8–12 hex characters). Every repo is currently https on GitHub.

**Callers**
- No code invokes the script. The only executable reference is Makefile L65, a guard in `regress`:
  `@for c in $(GO_CORPORA); do test -d corpus/$$c || { echo "error: corpus/$$c missing — run tools/fetch-corpus.sh" >&2; exit 1; }; done`
- `regress` gets its corpus list from `GO_CORPORA := caddy filebrowser gotify memos shiori`, hardcoded at L59, not from `corpus.yaml`. It then reads `corpus/$c` directly (L69–77).
- The only reader of `corpus.yaml` I found is this script. When C19 adds `paths:`/`exclude:`, something new will have to read them.
- The other mentions are documentation: Makefile L7, `corpus.yaml` L1, `docs/TOOLING.md` L85–96 (which says "Idempotent — skips anything already present") and the planning docs under `docs/plans/python-map/`.
- There are no `.github/` workflows.

**Public surface / entry points:** none; this is a standalone script with no arguments.

**Tier:** manual, after the FAILED core leg.

**Limitations**
- The core leg couldn't handle the shell file. I skipped the inspect-file, architecture and imports legs because the file isn't in the graph.
- Both greps were capped at 20 results, and documentation matches filled most of that cap. Makefile, `tools/fetch-corpus.sh` and `corpus.yaml` were read in full, but other code referencing `corpus.yaml` could exist beyond the cap.
- Text search finds candidates; it doesn't prove there are no other callers.

**SMTC receipt**
1. context from-files `--file …/tools/fetch-corpus.sh`: run; outer ok:false; inner `analysis_failed` (seed not in graph); no fidelity reported; capability refusal, so the core leg failed.
2. file read `tools/fetch-corpus.sh`: run; ok; 31 lines, not clamped; gave the full script.
3. file read `corpus.yaml`: run; ok; 32 lines, not clamped; gave the schema and pins.
4. file grep `fetch-corpus`: run; ok; truncated at 20 results; mostly documentation matches.
5. file grep `^[^#|`]*(fetch-corpus|corpus\.yaml)`: run; ok; returned `ref-8` (about 2,119 tokens), which I opened; still truncated; no new code callers.
6. file find `.github/**`: run; ok; 0 matches, so there is no CI caller.
7. file grep for code-level `corpus.yaml` and `corpus/$` references: run; ok; truncated; code matches only in `tools/fetch-corpus.sh` and Makefile.
8. file read Makefile L1–80: run; ok; `regress` has only a directory-existence guard and hardcodes `GO_CORPORA`.
9. file read `docs/TOOLING.md` L83–96: run; ok; the documented contract is "idempotent, skips present".

---

## build/lang/go.py

**Verdict: ORIENTED.** `build/lang/go.py` has 2 constants, 1 class (`Index`: a constructor and 5 methods) and 15 top-level functions. Nine of these names make up the contract that `generate.py` and `overlay.py` load via `importlib.import_module(f"lang.{lang}")`: `Index`, `VIA`, `WRITE_ROLES`, `qualifier`, `matching`, `not_assigned`, `imports_for`, `synth` and `render`. Two `Index` methods are also called from outside the module: `module_quals` and `owners_of`.

The subject matches: HEAD is `a8eba31`, the file's sha256 is `ea68ec69…3bda`, and `build/` has no uncommitted changes. All line numbers below are one-based.

**Declaration table (`<repo>/build/lang/go.py`)**

| Lines | Declaration | Returns | Callers |
|---|---|---|---|
| 1–24, 26 | module docstring (a table of Go pattern shapes); `import re` | — | — |
| 28–35 | `qualifier(pkg)` | `str`: the package qualifier. Takes `common.PKG_NAMES[pkg]` if present; otherwise the last path element, or the one before it when the last is `vN` | generate.py L112, L169; go.py internal (many) |
| 40–54 | `_split_top(s)` | `list[str]`, split on commas outside brackets | go.py `split_sig` only |
| 57–67 | `_group(s, i=0)` | `(inner: str, end: int)` for the balanced group opening at `s[i]`; raises `ValueError` if unbalanced | go.py `split_sig` only |
| 70–82 | `split_sig(detail, method=False)` | `(recv: str\|None, params: list[str], results: list[str])`; skips type parameters | go.py `Index.ctors`, `shapes`, `synth` |
| 85–88 | `qualify(typ, pkg)` | `str`: uppercase local names get the qualifier (`'*Request'` → `'*http.Request'`) | go.py `ctors`, `vars_of`, `shapes`, `imports_for`, `synth` |
| 93–154 | `class Index` | — | generate.py L53 `lg.Index({**base, **surface})` |
| 96–101 | `Index.__init__(self, surface)` | sets `self.surface` (the `{sid: Sym}` dict), `self.by_q: dict[str, set[pkg]]` and `self._ctors` (a cache) | — |
| 103–104 | `Index.siblings(self, pkg)` | `list[str]`, sorted: other packages that share this qualifier | go.py `matching` L277 |
| 106–135 | `Index.ctors(self, pkg, typ)` | `list[(callee_pattern: str, n_results: int, fixture_call: str\|None, callee_pkg: str)]`, same package first, cached. Skips deprecated and generic functions. Method constructors have the form `($Y : *q.Owner).M` with `fixture_call=None` | go.py `shapes` L247, L249; `synth` L364 |
| 137–141 | `Index.owners_of(self, pkg, member)` | `list[str]`, sorted: owner types in `pkg` with that method, imethod or field | **generate.py L172**; go.py `shapes` L244 |
| 143–148 | `Index.module_quals(self, pkg)` | `list[str]`, sorted: qualifiers of every package in the same module (first 3 path elements when the host contains a `.`) | **generate.py L133**; go.py `shapes` L240 |
| 150–154 | `Index.vars_of(self, pkg, typ)` | `list[str]`, sorted: names of package vars of type `T` or `*T` | go.py `shapes` L225, L233, L251; `synth` L362 |
| 159–171 | `_chained(ctors, member_use)` | `list[{"pattern": str}]`: chains of 0–2 hops from single-result constructors | go.py `shapes` |
| 174–185 | `_inside_ctor(ctors, body)` | `[]` or `[{"patterns": [{"pattern-either": [pattern-inside…]}, {"pattern": body}]}]` | go.py `shapes` |
| 188 | `VIA = ("typed", "var", "ctor")` | tuple; `"import"` is opt-in | generate.py L63; overlay.py L121 |
| 192 | `WRITE_ROLES = ("config", "sink")` | tuple | overlay.py L116; go.py `shapes`, `not_assigned`, `synth` |
| 195–202 | `_inside_var(q, names, body)` | same shape as `_inside_ctor` | go.py `shapes` |
| 205–267 | `shapes(sym, labels, idx, via=VIA)` | `list[dict]` of pattern-either branches. Raises `ValueError` for an interface type or an unknown kind | go.py `matching` L272 only |
| 270–289 | `matching(sym, labels, idx, via=VIA)` | `{"patterns": [main, {"pattern-inside": import "<own pkg>"}, *{"pattern-not-inside": import "<sibling>"}]}`, where `main` has been through `not_assigned` | generate.py L67 (used unless the entry has `match`) |
| 292–306 | `not_assigned(sym, labels, main)` | `main` unchanged unless the symbol is a field read in a non-write role. Then: `{"pattern-either": [{"patterns": [main, not-inside "$GX.m = $GV"]}, {"patterns": [pattern "$Y.m = $R", metavariable-pattern $R, focus $R]}]}` | overlay.py L124; go.py `matching` L288 |
| 315–322 | `imports_for(sym, idx)` | `set[str]` of import paths: `sym.pkg`, plus for func-type symbols the packages named in the signature (through `idx.by_q`) | generate.py L111 |
| 325–414 | `synth(sym, labels, idx, role_apis, n, via=VIA)` | `(bodies, decls)`. `bodies: list[list[(line: str, hits: set[api]\|None, decoy: bool)]]`; `decls: list[(text: str, hits: set[api]\|None)]` | generate.py L121 |
| 417–447 | `render(imports, items, rid_by_api)` | `str`: a complete Go fixture file. `items = [(rule_id, bodies, decls)]`, `rid_by_api: {api: [rule_id]}` | generate.py L146 |
| 425–427 | `render.ann(hits)` (nested) | `"// ruleid: a, b"` or `None` | `render` only |

**Contract table (what Gate 3 must provide in `lang.python`)**

| Name | Kind | Exact signature | Return shape | Used by |
|---|---|---|---|---|
| `Index` | class | `Index(surface: dict[sid, Sym])` | object with attribute `by_q` and the methods below | generate.py L53 |
| `Index.module_quals` | method | `(pkg)` | sorted `list[str]` of qualifiers | generate.py L133 |
| `Index.owners_of` | method | `(pkg, member)` | sorted `list[str]` of owner type names | generate.py L172 |
| `Index.siblings` / `ctors` / `vars_of` | methods | see above | see above | used only inside go.py, so they are optional in the contract |
| `VIA` | const | tuple of strings | default receiver shapes | generate.py L63, overlay.py L121 |
| `WRITE_ROLES` | const | tuple of role names | roles where a field access is a write | overlay.py L116 |
| `qualifier` | fn | `(pkg)` | `str` | generate.py L112, L169 |
| `matching` | fn | `(sym, labels, idx, via=VIA)` | Opengrep `{"patterns": [...]}` dict | generate.py L67 |
| `not_assigned` | fn | `(sym, labels, main)` | pattern dict, either `main` or a wrapped `pattern-either` | overlay.py L124 |
| `imports_for` | fn | `(sym, idx)` | `set[str]` of import paths | generate.py L111 |
| `synth` | fn | `(sym, labels, idx, role_apis, n, via=VIA)` | `(bodies, decls)` as above | generate.py L121 |
| `render` | fn | `(imports, items, rid_by_api)` | `str` (source text of a fixture file) | generate.py L146 |

The module reads these `Sym` attributes: `pkg`, `kind` (`func | var | method | imethod | field | type`), `name`, `owner`, `member`, `detail`, `deprecated`, `id`. From `labels` it reads only `labels["role"]`. It imports `common.PKG_NAMES` lazily, inside `qualifier`.

Architecture: module `go` has fan-in 3 and fan-out 1, and is not in a cycle. It is not a hotspot; `generate` (0.380) and `overlay` (0.376) rank above it.

**Dependents:** 3 reported by `deps reverse` (`generate`, `overlay`, `fmt_map`). Only the first two are real: `build/fmt_map.py` imports only `sys`, `yaml` and `common.split_api`, so the `fmt_map` edge looks like a false match on the name `render` or on the module id.

**Tier:** structural. The declarations and spans come from `inspect file` and source reads; callers come from text search, which finds call sites but cannot prove there are no others.

**Limitations**
- Callers come from grep because the modules are loaded dynamically, so there is no import graph edge to follow. Calls that go through a name other than `lg.`, `idx.` or the plain function name would be missed. The helper grep returned exactly 40 matches with `max_results_hit: false`, all in the go.py docstring, go.py itself and the evidence doc; none were in `generate.py`, `overlay.py` or `tools/`.
- `inspect file` returned only 5 declarations (the limit). The rest of the table comes from four range reads of the file. The full-file read produced a ref of about 5,527 tokens, which was over the limit and was not opened.
- `context from-files` gave a ranking of no use: 72 files, all scored 0.0, with generated fixtures ranked first.
- The hash and HEAD check ran after the SMTC legs rather than before them; they matched.
- Module ids are bare (`go`, `generate`), not path-qualified. The mapping from `go` to `build/lang/go.py` is inferred from the dependents it reports.

**SMTC receipt**
- `context from-files --file …/build/lang/go.py --token-budget 256`: run; ok/ok; truncated (72 files, all scored 0.0); gave no useful ranking.
- `inspect file --path …/build/lang/go.py --limit 5`: run; ok/ok; python; 5 of 5 shown (the limit); gave spans for `qualifier`, `_split_top`, `_group`, `split_sig`, `qualify`.
- `file read --path build/lang/go.py` (whole file): run; ok; truncated into ref-3 (5,527 tokens), not opened; replaced by range reads.
- `file read` ranges 1–120, 121–230, 231–340, 341–447: run; ok/ok; not truncated; source for every declaration.
- `file grep '(lang\.go|…|\blang\.)'`: run; ok; 15 matches; found the loaders at generate.py L47 and overlay.py L101.
- `file grep '\b(lg|idx)\.[A-Za-z_]+'`: run; ok; 29 matches, not truncated; gave every external contract call site.
- `file grep '(split_sig|qualify\(|…)'`: run; ok; ref-7 (2,290 tokens) opened; helpers are used only inside go.py.
- `analyze architecture`: run; ok/ok; top 10 of 135 modules; `go` is not a hotspot.
- `deps reverse --module go --top-k 5`: run; ok/ok; 3 dependents, of which `fmt_map` looks like a false edge.
- `file find '**/fmt_map*'` and `inspect file …/build/fmt_map.py`: run; ok/ok; confirmed `fmt_map` does not import `lang.go`.
- `file grep` for importers (fourth grep): run; ok; hit the result cap on YAML noise; no bearing on the result.

---

## schema/map.schema.json

**Verdict: FAILED.** SMTC's context step can't analyse the file: `context from-files` refused `schema/map.schema.json` because JSON files aren't in its graph. The structure below comes from reading the file through SMTC instead, so it is plain file evidence, not graph analysis. The file has 232 lines. I counted the line numbers from that read and checked them against a second read of L186–232.

**Structure of `<repo>/schema/map.schema.json`**

Root, L1–232:
- L2 `$schema` is Draft 2020-12.
- L6 `type: object`.
- L7 `additionalProperties: false`.
- L8–12 `required: [lang, surface, entries]`.
- L13–36 `properties`:
  - `/properties/lang`, L14–19: `type: string`. **L16–18 `enum: ["go"]`**.
  - `/properties/surface`, L20–23: string.
  - `/properties/entries`, L24–29: array, items `$ref #/$defs/entry` (L27).
  - `/properties/exclusions`, L30–35: array, items `$ref #/$defs/exclusion` (L33).
- There is no root-level `if`, `allOf` or `oneOf`.

`$defs` (L37–231) has five entries:
1. `/$defs/api`, L38–42: `type: string`.
   - **L41 `pattern`**: `^[A-Za-z0-9_./~-]+\.[A-Z][A-Za-z0-9_]*(\.[A-Z][A-Za-z0-9_]*)?$`
   - This is Go-specific: every name after the package path must start with a capital letter.
2. `/$defs/indices`, L43–50: array of integers with minimum 0 (L47) and `uniqueItems` (L49).
3. `/$defs/labels`, L51–77:
   - `required: [role, facet]` (L53–56).
   - `args` and `returns` are `$ref #/$defs/indices` (L65, L69); `note` is a string.
   - `additionalProperties: false` (L76).
4. `/$defs/entry`, L78–190:
   - `additionalProperties: false` (L80), `required: [api]` (L81–83).
   - Properties:
     - `api` → **`$ref #/$defs/api` (L86)**.
     - `role` and `facet` are strings (L88, L91).
     - `args` and `returns` → indices (L95, L98).
     - `roles`: array, `minItems: 2`, items `$ref #/$defs/labels` (L100–107, the ref at L105).
     - `tricky`: boolean (L108).
     - **`via`**, L112–125: array, `minItems: 1`, `uniqueItems`, **items `enum: [typed, var, ctor, import]` (L118–123)**.
     - `match`, L126–137: object, `minProperties: 1`, **`propertyNames.enum: [pattern, patterns, pattern-either]` (L131–135)**.
     - `note` is a string (L138); `refs` is an array of strings (L141–146).
   - **`/$defs/entry/oneOf`, L148–189**, has two branches:
     - [0] L149–159: requires `role` and `facet`, and `not required [roles]` (L154).
     - [1] L160–188: requires `roles`, and `not anyOf` any of `role`, `facet`, `args`, `returns` (L164–187).
5. `/$defs/exclusion`, L191–230:
   - `additionalProperties: false` (L193), `required: [match, reason, as_of]` (L194–198).
   - Properties:
     - `match`: plain string (L200–203). It does **not** use `$ref api`.
     - **`kinds`**, L204–219: array, `minItems: 1`, `uniqueItems`, **items `enum: [func, method, field, type, imethod, var]` (L210–217)**.
     - `reason`: string, `minLength: 10` (L220–223).
     - **`as_of`**, L224–228: string, **L227 `pattern`**: `^(go1(\.\d+)?|v\d+\.\d+\.\d+\S*)$`

**Refs**
- There is exactly one `$ref` to `#/$defs/api`: `/$defs/entry/properties/api` at L86.
- `as_of` is defined only at `/$defs/exclusion/properties/as_of` (L224). It is required at L197.
- `kinds` is defined only at `/$defs/exclusion/properties/kinds` (L204). It is optional.
- `via` is defined only at `/$defs/entry/properties/via` (L112).
- `lang` is defined only at `/properties/lang` (L14).
- The other `$ref`s point to `entry` (L27), `exclusion` (L33), `indices` (L65, L69, L95, L98) and `labels` (L105).

**Structural points for the Gate 3 `if/then/else`**
- `entry` and `exclusion` sit under `$defs` and cannot see `lang`. A condition on `lang` has to live at the root, for example `if: {properties: {lang: {const: "go"}}}`. Its branches would then override `/properties/entries/items` and `/properties/exclusions/items`, or point to per-language defs such as `exclusion-go`.
- `additionalProperties: false` (L7, L80, L193) only counts properties declared in the same object's `properties`. It ignores properties that appear only inside `then` or `else`. So any new key must also be declared in the base `properties`, or you would need `unevaluatedProperties` instead.
- `lang`'s enum (L16–18) has to gain the new language before any non-Go branch can match.
- If the Go branch keeps the current `pattern`/`enum` values at L41, L210–217 and L227 byte-for-byte, Go validation should be unchanged. I didn't run it.

**Tier:** manual, because the context step failed. The structure is complete and exact.

**Limitations**
- Nothing here was checked with a graph or with the validator.
- I didn't read `build/validate.py` L23–29 or `03-program-design.md` C45, so how the validator loads the schema and its extra surface checks are not confirmed.
- Architecture, imports, entry points and dependents were not run, because they don't apply to a JSON-only scope.
- Suggested next step: `sf-smtc-doctor capability` for the failing context call below.

**SMTC receipt**
- context from-files: `smtc context from-files --root <root> --file <root>/schema/map.schema.json --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-orient-2026-09-23`. **refused** (`analysis_failed`: the file is not in the graph). No fidelity reported. This is the required-step failure.
- file read (whole file): run, ok. 232 lines, `clamped: false`, no ref. This is the source of the structure.
- file grep (keys regex): run, ok, but truncated to `ref-12` at 4,898 tokens, over the 4,096 limit, so I didn't open it. It matched across the whole repo and was not used.
- file read (L186–232): run, ok. 47 lines, no ref. It confirmed the line numbers for `exclusion`, `kinds` and `as_of`.

---

## Makefile

**Verdict: FAILED.** The required step didn't run: `smtc context from-files` returned `analysis_failed` because the Makefile isn't in SMTC's code graph, so SMTC can't parse Makefiles. Everything below comes from reading the file's text with SMTC. It is manual-tier evidence (text only), but it is complete: the file has 83 lines, the read was not clamped, and I confirmed the line numbers with a second read of lines 64–67. Make runs each recipe line through `/bin/sh -c`. The file sets no `SHELL`, `.SHELLFLAGS` or `pipefail`, so on a line joined by `;` only the last command's exit status counts.

File: `<repo>/Makefile`

## Variables
| L | Definition |
|---|---|
| 11 | `PY      := .venv/bin/python` |
| 12 | `MAPS    := $(wildcard maps/*.yaml)` (a new `maps/python.yaml` would join this automatically) |
| 13 | `SCRATCH := scan-results` |
| 60 | `GO_CORPORA := caddy filebrowser gotify memos shiori` |
| 62 | `ORACLE_EXT := github.com/gorilla/,github.com/golang-jwt/,github.com/go-chi/,github.com/gin-gonic/,github.com/labstack/,google.golang.org/grpc,gorm.io/,github.com/jmoiron/,github.com/julienschmidt/` |

Lines 1–9 are the usage header and lines 56–59 and 61 are comments. The file has no `SHELL` and no `.SHELLFLAGS`.

L15 `.PHONY: check validate drift test generate coverage regress surface surface-ext venv clean fmt`. `coverage` is listed as phony but no rule defines it.

## Targets
**check** L17 `check: validate drift test` (no recipe)

**venv** L19 `venv: $(PY)` (no recipe)

**$(PY)** L20 `$(PY): requirements.txt` (the only rule whose target is a real file)
- L21 `python3 -m venv .venv`
- L22 `$(PY) -m pip install -q -r requirements.txt`
- L23 `@touch $(PY)`

**validate** L25 `validate: $(PY)`
- L26 `$(PY) build/validate.py`
- L27 `$(PY) build/fmt_map.py --check $(MAPS)` ← **MAPS** (passed as arguments)

**fmt** L29 `fmt: $(PY)`
- L30 `$(PY) build/fmt_map.py $(MAPS)` ← **MAPS** (passed as arguments)

**drift** L32 `drift: $(PY)`
- L33 `$(PY) build/generate.py --check`
- L34 `@for m in $(MAPS); do $(PY) build/coverage.py $$m --check || exit 1; done` ← **MAPS loop**; exit status is kept

**test** L36 `test:` (no prerequisites)
- L37 `tools/test-rules.sh`

**generate** L39 `generate: validate`
- L40 `$(PY) build/generate.py`
- L41 `@for m in $(MAPS); do $(PY) build/coverage.py $$m; done` ← **MAPS loop**; ⚠ **LOSS**

**surface** L43 `surface:`
- L44 `python3 build/surface_go.py > coverage/go-api-surface.txt` (status kept, but a failed run still leaves the output file truncated)
- L45 `@head -3 coverage/go-api-surface.txt`

**surface-ext** L48 `surface-ext: $(PY)`. Lines 49–54 run as one shell command.
- L49 `@$(PY) -c 'import yaml; [print(s["name"], s["module"], *s["packages"]) for s in yaml.safe_load(open("coverage/go-ext.yaml"))["surfaces"]]' | \` ⚠ **LOSS (pipe)**
- L50 `while read name mod pkgs; do \`
- L51 `echo "== $$name ($$mod)"; \`
- L52 `(cd build/surface_gomod && go run . $$mod $$pkgs) > coverage/go-ext-$$name-api-surface.txt || exit 1; \` (kept: the `exit 1` leaves the pipeline's subshell with status 1)
- L53 `grep -vc '^#' coverage/go-ext-$$name-api-surface.txt; \` ⚠ **LOSS (`;`)**
- L54 `done`

**regress** L64 `regress: $(PY)`
- L65 `@for c in $(GO_CORPORA); do test -d corpus/$$c || { echo "error: corpus/$$c missing — run tools/fetch-corpus.sh" >&2; exit 1; }; done` (kept)
- L66 `go build -C tools/oracle/go -o $(abspath $(SCRATCH))/oracle .` (kept)
- Lines 67–80 run as one shell command:
  - L67 `@for c in $(GO_CORPORA); do \`
  - L68 `echo "== $$c"; \`
  - L69 `(cd corpus/$$c && go mod download && ORACLE_EXT="$(ORACLE_EXT)" $(abspath $(SCRATCH))/oracle ./... > $(abspath $(SCRATCH))/$$c.oracle.tsv) || exit 1; \` (kept; `$(abspath …)` is a make function, not shell command substitution)
  - L70 `$(PY) build/overlay.py --root corpus/$$c $(SCRATCH)/$$c.oracle.tsv $(MAPS) > $(SCRATCH)/$$c.overlay.yaml || exit 1; \` ← **MAPS** (arguments); kept
  - L71 `tools/scan.sh corpus/$$c rules $(SCRATCH)/$$c.overlay.yaml | tail -1; \` ⚠ **LOSS (pipe + `;`)**
  - L72 `python3 tools/feed.py $(SCRATCH)/$$c.json --root corpus/$$c > $(SCRATCH)/$$c.poi.jsonl 2>/dev/null; \` ⚠ **LOSS (`2>/dev/null` + `;`)**
  - L73 `for m in $(MAPS); do \` ← **MAPS loop, nested inside the corpus loop**
  - L74 `a=$$($(PY) tools/recall.py $$m $(SCRATCH)/$$c.oracle.tsv $(SCRATCH)/$$c.poi.jsonl --scan $(SCRATCH)/$$c.json --map-only | grep ^TOTAL); \` ⚠ **LOSS (`$(…)` + pipe + `;`)**
  - L75 `b=$$($(PY) tools/recall.py $$m $(SCRATCH)/$$c.oracle.tsv $(SCRATCH)/$$c.poi.jsonl --scan $(SCRATCH)/$$c.json | grep ^TOTAL); \` ⚠ **LOSS (same as L74)**
  - L76 `case "$$a" in *"sites 0,"*) ;; *) echo "  $$(basename $$m .yaml)"; echo "    map      $$a"; echo "    +overlay $$b";; esac; done; \`
  - L77 `if grep -rqs --include='*.go' 'nolint:.*gosec' corpus/$$c; then python3 tools/gosec_recall.py corpus/$$c $(SCRATCH)/$$c.poi.jsonl; fi; \` ⚠ **LOSS (`;`, and `-s` + `if`)**
  - L78 `python3 tools/compose.py $(SCRATCH)/$$c.poi.jsonl source-sink > /dev/null; \` ⚠ **LOSS (`;`)**
  - L79 `python3 tools/compose.py $(SCRATCH)/$$c.poi.jsonl source-sink-calls --calls $(SCRATCH)/$$c.oracle.tsv > /dev/null; \` ⚠ **LOSS for every corpus except the last**
  - L80 `done`

**clean** L82 `clean:`
- L83 `rm -rf .venv $(SCRATCH)`

## Exit-status losses
1. **L41**: the loop has no `|| exit 1`, so its status is only the last map's `coverage.py`. Failures on earlier maps are dropped.
2. **L49 pipe**: if the Python step fails, `while` reads nothing and returns 0. The target then succeeds having done nothing, which breaks the rule that a script must not report success on zero work.
3. **L53 `;`**: `grep -vc` exits 1 when the count is 0. That's ignored, except on the last surface, where it becomes the loop's status.
4. **L71**: `| tail -1` throws away `scan.sh`'s status and `;` continues anyway. Matches grounding-3.
5. **L72**: the `feed.py` failure is not checked, and `2>/dev/null` hides its error text too.
6. **L74 and L75**: `recall.py`'s status is lost through `| grep ^TOTAL` inside `$(…)`. The assignment then gets grep's status, which `;` ignores. Matches grounding-3.
7. **L77**: `gosec_recall.py`'s status goes unchecked. `grep -s` hides errors, and a grep error (status 2) is treated as "no nolint" and skipped.
8. **L78**: not checked.
9. **L79**: it is the last command in the corpus loop, so only the last corpus (`shiori`) affects the overall status.

Kept: L34, L52, L65, L69, L70, and each separate recipe line (L21–23, 26–27, 30, 33, 37, 40, 44, 66).

## Where `$(MAPS)` is used
Loops at L34, L41 and L73; as an argument list at L27, L30 and L70. Once `maps/python.yaml` exists, all six will pick it up unless split into `GO_MAPS` and `PY_MAPS`. L70 and L73 in particular would run the Python map through the Go overlay and recall on Go corpora.

## Notes for Gate 3
- **`.SHELLFLAGS := -eu -o pipefail -c` changes Go behaviour** at every point in the list above except L77, where the grep inside the `if` is protected:
  - L41, L71, L72 and L78 would start failing the build.
  - L74 and L75: a `grep ^TOTAL` that matches nothing, or a failing `recall.py`, would abort `regress`.
  - L53: a surface with no non-comment lines would abort.
  - L49: a Python failure would become fatal.
- Some recipes call `python3` instead of `$(PY)` (L21, L44, L72, L77, L78, L79). They run outside the venv.
- `test` (L36) and `surface` (L43) do not depend on `$(PY)`.
- `check` does not depend on `generate`.

## Tier and limitations
- **Tier:** manual. The required core step failed; the file content itself is complete.
- **Limitations:**
  - There's no public-surface, architecture, imports or entry-points evidence, because those steps don't apply to a Makefile.
  - I didn't run make, so the exit-status points are read from the text, not observed.
- **proposedNext:** `sf-smtc-doctor capability`, with the failing command `smtc context from-files --root <repo> --file <repo>/Makefile --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-orient-2026-09-23`

## SMTC receipt
- **context from-files** (required core): run; outer `ok:false`, inner `analysis_failed` (`PersonalizationSeedsNotInGraph`, Makefile not in graph); no truncation or ref. Not supported for this file, so the verdict is FAILED.
- **file read**, whole file: run; `ok:true`, 83 lines, not clamped; no ref. This is the evidence for everything above.
- **file grep**, targets and variables: run; `ok:true` but hit the 20-result limit and matched only `maps/*.yaml` files. Not used.
- **file read**, lines 64–67: run; `ok:true`, 4 lines. The line numbers match.
- **inspect file, analyze architecture, inspect imports, analyze entry-points:** not run; they don't apply to a Makefile.
