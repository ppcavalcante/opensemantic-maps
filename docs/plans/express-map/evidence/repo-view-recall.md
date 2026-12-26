# repo-view: tools/recall.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used (Read, grep, sed, Python `ast` for line ranges). The file is 388 lines. Callers are given as file:line, and docstring or comment mentions are left out.

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| `ROOT` | 33 | repo root; puts `build/` on sys.path | recall.py:34, 148 |
| imports | 35-36 | `labels_of, load_map, load_surface, name_groups` (build/common.py); `PY_WRITE_ROLES` (build/lang/python.py) | — |
| `COUNTED` | 40-41 | Go/Python oracle `#count` categories, in TOTAL suffix order | recall.py:185 |
| `COUNTED_JAVA` | 43-44 | Java oracle `#count` categories | recall.py:185 |
| `JAVA_WRITE_ROLES` | 45 | roles where a Java field is also written | recall.py:71 |
| `COUNTED_JS` | 47-49 | JS oracle `#count` categories (none of them is a site) | recall.py:185 |
| `JS_KIND_FORMS` | 52-53 | JS kind -> oracle forms (call/new/read/write/event) | recall.py:62 |
| `forms_for(sym, role, lang)` | 56-92 | the oracle forms an entry is scored on, per language and kind. The JS branch is 57-63: it reads `lang.javascript.parse_detail`, and `callable` adds call while `constructible` adds new | recall.py:328; tests/tools/test_recall.py:403-409 (`load_recall()` imports the module, and `forms_for` is the T40/T68 seam) |
| `js_hierarchy(surface)` | 95-109 | **returns `hierarchy(api)`**: api plus every surface id with the same member on an ancestor or subtype of its owner (`lang.javascript.Index.ancestors/subtypes`, which is the `bases=` closure). It splits at `.event:`, and it is **within one surface only**: line 108 keeps `x.m` only if it is `in surface` | recall.py:311 |
| `JS_EXT` | 112 | copy of the JS extensions in tools/corpus.py | recall.py:118 |
| `shown(path)` | 115-128 | prints a JS path with control characters escaped as `\uXXXX` (C56) | recall.py:286, 382, 384 |
| `overlay_tsv_sha256(path)` | 131-141 | reads `# tsv-sha256:` from an overlay's header | recall.py:169 |
| `surface_binding(path)` | 144-156 | the expected `#node`/`#typings` lines, built from the JS surface's `# node-runtime:`/`# typings:` headers (C54) | recall.py:260 |
| `main()` | 159-384 | the whole scoring run (marked sections below) | recall.py:388; Makefile:281-282, 312, 367, 443-444; tests/tools/test_recall.py (subprocess `RECALL`, line 10); tests/tools/test_java_map.py:648 |
| `if __name__` | 387-388 | entry point | — |

## Marked sections inside `main()`

- **argv** (160-167): positional `map oracle.tsv poi.jsonl`. `--map-only` is at 161. `--scan` is at 164 and is read from anywhere in argv. `--overlay` is at 167 and is accepted only in `argv[4:-1]`.
- **`--overlay` path** (168-174): the overlay header's `tsv-sha256` must equal the sha256 of the oracle TSV, or the run exits 2. At 284-288, a JS run with no `--overlay` that meets an `origin: overlay` record also exits 2 (TJS29).
- **One map, one surface** (175-176): `doc = load_map(map_path)` and `surface = load_surface(doc["surface"])`. There is no base or second surface.
- **Closed-language exit**:
  - 184: `closed = lang in ("python", "java", "javascript")`.
  - 237-241: an oracle id not in this map's surface increments `outside["not-in-surface"]` (JS) or `counted[...]` (Python/Java).
  - 266-270: a non-zero count prints `error: … uses resolve to ids not in <surface>` and **exits 3**.

  Go is open: an outside id falls to `oracle[...]` at 243 and is never scored. This exit is what a second JS map hits on the first Node id in the TSV.
- **Oracle tags** (186-187): JS accepts `#file #count #node #typings #framework #unresolved`. `#call` and `#fact` are skipped at 202-203. `#literal` is parsed at 204-217, and its id must be in this surface (211).
- **`#framework`** (235-236): `framework.add((id, file, line))`.
- **JS binding check** (257-264): the TSV's `#node`/`#typings` must equal `surface_binding(doc["surface"])` byte for byte, or the run exits 4.
- **`--scan`** (273-278): splits the checked files into read and skipped.
- **Points** (280-294): a test file, or a file not in `checked`, is dropped (289). **`--map-only`** at 291-292 drops `origin == "overlay"` records. Points are keyed `(api, role)`.
- **Alias / hierarchy crediting** (297-319):
  - 297 and 301: name groups, keyed by role (Go) or by role and facet (Java/JS).
  - 306-311: Java uses `lang.java.Index.hierarchy`, and JS uses `js_hierarchy(surface)`.
  - 313-319: a member entry's alias set gains each hierarchy id carrying the same (role, facet).
- **Per-entry scoring** (321-358):
  - 323: entries with `match:` are skipped.
  - 326-337: JS `skip_literal`.
  - 338-339: unread sites.
  - 341-342: function values.
  - 345-346: covered sites.
  - 349-351: over-match against the whole group.
  - **357-358: `framework` / `framework_missed`**, which is the wanted sites carrying a `#framework` mark.
- **TOTAL line** (366-371): `TOTAL oracle sites W, found C -> recall R%; points P, over-match X -> precision Q%; function values V`, then `; N sites in F files the scan did not read` when `--scan` skipped files, then `; unresolved U; skipped literal L` for JS only, then `; counted <cat>=n …` when the TSV had any `#count`. The Makefile greps this line (281-282, 312, 369, 446-448).
- **framework line** (372-376, JS only): `framework M/T (P%)`, which is the missed and total `#framework` sites among the wanted sites. Makefile:446 greps `^framework `.
- **Misses / extras listing** (377-384): the first 3 of each per entry.

## Notes for the design

- There is no per-map corpus list, no surface filter and no cross-map credit. Every structure is built from one `doc["surface"]`.
- `js_hierarchy` cannot reach a second surface: `Index(surface)` is built from the one map's surface.
