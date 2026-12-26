# Repo view: build/common.py

Gate 3 grounding for the Express framework map. Read-only orientation.

- Subject: `build/common.py`, 188 lines, at `a61db84` (branch express-map).
- Method: SMTC UNHEALTHY per the dispatch packet; native tools only. Python `ast`
  for declarations; callers are AST references in `build/`, `tools/`, `tests/`
  to names imported `from common import …` or as `common.X`. Tier: manual.

## Module role

Shared loading for the build: roles, surface, maps, exclusion matching. No
generation logic. Imported by generate.py:21, validate.py:12, coverage.py:18,
overlay.py:30, overlay_javascript.py:50, surface_javascript.py:46,
surface_java.py:46, fmt_map.py:14, lang/javascript.py:61, lang/java.py:35,
lang/go.py:34 (inside `qualifier`) and tools/recall.py:35.

## Marked items

- **`vkey(v)` (58-70)**: version string -> `(format, tuple)`. Formats, tried in
  order: `go` (`go1.25`), `v` (`v5.3.1`, Go modules), `mypy` (`mypy2.3.1`),
  `jdk` (`jdk27`), `node` (`node22`). Anything else raises
  `ValueError("bad version …")`. Only production caller: `excluded_by` 167, which
  compares a symbol's `since` with a glob exclusion's `as_of` and raises if their
  formats differ (168-170). 12 test references (tests/tools/test_common.py and others).
  A framework surface whose `since` is not one of these five forms would make
  every glob exclusion over it raise (from the code; not run).
- **`load_surface(path)` (77-102)**: reads `ROOT / path` as TSV
  `id kind since deprecated detail` into `{id: Sym}`. A `# split: module` line makes
  the following `# package <module> <name>` lines the module set every id is
  split against (`split_api(..., packages)`, longest declared module prefix);
  they must precede every item (90). Without that header, `# package` lines go to
  `PKG_NAMES` (Go). `ROOT / path` with an absolute path yields that path
  (overlay_javascript.py:193 passes a resolved one). Callers: generate.py:88 (the
  map's surface), generate.py:92 (the language's BASE_SURFACE), validate.py:35,
  coverage.py:89, overlay.py:102, overlay_javascript.py:193, tools/recall.py:176;
  23 test references.
- **`surface_header(path)` (105-119)**: `("module", frozenset(packages))` for a split
  surface, else `("go", None)`; reads the leading comment block only. Callers:
  validate.py:36, coverage.py:24, fmt_map.py:31, lang/javascript.py:1611.
- **`name_groups(doc, surface)` (176-188)**: entries with `via` containing `import`
  whose kind is in `NAME_KINDS[doc["lang"]]` (javascript: method, property, event),
  grouped by `(pkg, member, role, facet)` -> sorted api list. Only a group's first
  api keeps the name (import) shape: generate.py:100 then 108-110 strip `import`
  from the others. Callers: generate.py:100, overlay.py:104, tools/recall.py:297, :301.
  Note it reads `doc["entries"]` against the map's own `surface` only (184), not
  the base surface.
- **`Sym` (8-24)**: `__slots__` id, kind, since, deprecated, detail, pkg, name;
  `pkg, name = split_api(id, packages)`; properties `owner` (19-20) and `member`
  (23-24). Constructed only by load_surface 97.

## Sym members

| Method | Lines | Purpose | Production callers | Test refs |
|---|---|---|---|---|
| `Sym.__init__` | 13-16 | (no docstring) | — (no in-repo production caller) | 1 |
| `Sym.owner` | 19-20 | (no docstring) | lang/javascript.py:592 (Index.makers); lang/javascript.py:650 (Index.owner_spellings); lang/javascript.py:1086 (shapes); lang/javascript.py:1247 (_fixture_exprs); lang/javascript.py:1289 (_typed_texts); lang/javascript.py:1323 (_typed_reach); lang/javascript.py:1386 (synth); lang/javascript.py:1480 (_matchers); lang/javascript.py:1492 (_matchers); build/overlay.py:111 (build) | 0 |
| `Sym.member` | 23-24 | (no docstring) | build/generate.py:108 (build); lang/javascript.py:594 (Index.makers); lang/javascript.py:596 (Index.makers); lang/javascript.py:965 (uses); lang/javascript.py:1016 (_core); lang/javascript.py:1028 (_member_expr); lang/javascript.py:1086 (shapes); lang/javascript.py:1146 (receiver_forms); lang/javascript.py:1224 (_use_lines); lang/javascript.py:1247 (_fixture_exprs); lang/javascript.py:1294 (_typed_texts); lang/javascript.py:1321 (_typed_reach); … +10 more | 1 |

(`owner`/`member` callers are attribute reads on any Sym-typed receiver; the list
is AST `.owner`/`.member` references in the scope files and is not type-resolved.)

## Every top-level declaration

Bold rows are the ones the packet asked to mark.

| Declaration | Kind | Lines | Purpose | Production callers (file:line (enclosing)) | Test refs |
|---|---|---|---|---|---|
| `ROOT` | const | 5-5 | repository root | build/common.py:74 (load_roles); build/common.py:82 (load_surface); build/common.py:110 (surface_header); build/coverage.py:97 (main); build/coverage.py:101 (main); build/coverage.py:102 (main); build/coverage.py:106 (main); build/generate.py:84 (build); build/generate.py:98 (build); build/generate.py:201 (build); … +8 more | 0 |
| `Sym` | class | 8-24 | One surface symbol. | build/common.py:97 (load_surface) | 4 |
| `PKG_NAMES` | const | 27-27 | import path -> package name from `# package` lines (Go only) | build/common.py:88 (load_surface); build/lang/go.py:35 (qualifier); build/lang/go.py:36 (qualifier) | 1 |
| `NAME_KINDS` | const | 30-32 | per-language member kinds an entry can match by name (via import); javascript: method, property, event | build/common.py:185 (name_groups) | 2 |
| `split_api` | def | 35-55 | 'net/http.Client.Do' -> ('net/http', 'Client.Do'); 'gopkg.in/yaml.v3.Unmarshal' -> ('gopkg.in/yaml.v3', 'Unmarshal'). | build/common.py:16 (Sym.__init__); build/common.py:145 (pkg_of_pattern); build/fmt_map.py:34 (render); build/surface_java.py:165 (merge); build/surface_javascript.py:102 (parse_line) | 1 |
| **`vkey`** | def | 58-70 | 'go1.25' -> ('go', (1, 25, 0)); 'go1' -> ('go', (1, 0, 0)); module 'v5.3.1' -> ('v', (5, 3, 1)); Python surface 'mypy2.3.1' -> ('mypy', (2, 3, 1)); Java surface 'jdk27' -… | build/common.py:167 (excluded_by) | 12 |
| `load_roles` | def | 73-74 | (no docstring) helper | build/validate.py:33 (validate) | 0 |
| **`load_surface`** | def | 77-102 | {id: Sym}. | build/coverage.py:89 (main); build/generate.py:88 (build); build/generate.py:92 (build); build/overlay.py:102 (build); build/overlay_javascript.py:193 (build); build/validate.py:35 (validate); tools/recall.py:176 (main) | 23 |
| `surface_header` | def | 105-119 | ('module', packages) for a `# split: module` surface, else ('go', None). | build/coverage.py:24 (dispositions); build/fmt_map.py:31 (render); lang/javascript.py:1611 (check_entries); build/validate.py:36 (validate) | 1 |
| `load_map` | def | 122-123 | (no docstring) helper | build/coverage.py:88 (main); build/generate.py:85 (build); build/overlay.py:100 (build); build/overlay_javascript.py:183 (load_entries); build/validate.py:20 (validate); tools/recall.py:175 (main) | 2 |
| `labels_of` | def | 126-130 | Normalise the single role/facet form and the roles: list form to a list. | build/common.py:186 (name_groups); build/coverage.py:46 (report); build/generate.py:105 (build); build/lang/java.py:193 (_label_set); lang/javascript.py:1590 (_labels); build/overlay.py:112 (build); build/overlay_javascript.py:217 (build); build/validate.py:52 (validate); tools/recall.py:312 (main); tools/recall.py:316 (main); … +1 more | 0 |
| `pkg_of_pattern` | def | 133-146 | 'net/http.*' -> 'net/http'; 'container/*' -> 'container'; 'os.Getpid' -> 'os'. | build/common.py:154 (glob_covers); build/fmt_map.py:42 (render) | 1 |
| `glob_covers` | def | 149-154 | Does glob `pat` match `sym`? On a split-module surface `os.*` would also match os.path.join (fnmatch's * spans dots), so the glob's module must be the symbol's own. | build/common.py:166 (excluded_by); build/validate.py:72 (validate) | 4 |
| `excluded_by` | def | 157-173 | The exclusion covering `sym`, or None. | build/coverage.py:30 (dispositions); lang/javascript.py:1627 (check_entries) | 7 |
| **`name_groups`** | def | 176-188 | Entries matched by NAME (`via: import`) that share a member and a label — echo's Echo.GET and Group.GET — form a group: {(pkg, member, role, facet): sorted [api]}. | build/generate.py:100 (build); build/overlay.py:104 (build); tools/recall.py:297 (main); tools/recall.py:301 (main) | 2 |

## Limitations

Syntactic references, not resolved calls. No command run besides reading.
SMTC receipt: no leg run (UNHEALTHY per packet; native fallback).
