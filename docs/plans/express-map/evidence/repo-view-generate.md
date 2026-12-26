# Repo view: build/generate.py

Gate 3 grounding for the Express framework map. Read-only orientation.

- Subject: `build/generate.py`, 250 lines, at `a61db84` (branch express-map).
- Method: SMTC UNHEALTHY per the dispatch packet; native tools only. Python `ast`
  for declarations; callers are AST references (`from generate import …`,
  `generate.X`). Tier: manual.

## Module role

`maps/<stem>.yaml -> rules/<stem>/poi-<role>.yaml + tests/<stem>/generated/poi-<role>/NN.<ext>`.
One rule per (entry, label). Run as `python3 build/generate.py [maps…] [--check]`
(Makefile:63 `--check` in `make check`, Makefile:93 in `make generate`). Imports
`ROOT, labels_of, load_map, load_surface, name_groups` from common (21).
`_Dumper`, `dump_rules` and `rule_id` are reused by overlay.py:31 and
overlay_javascript.py:51.

## How a map's surface and the language's BASE_SURFACE are loaded (build, 84-209)

1. `doc = load_map(map_path)` (85); `lang = doc["lang"]`; `lg = importlib.import_module(f"lang.{lang}")` (87).
2. `surface = load_surface(doc["surface"])` (88): the map's own `surface:` path,
   repo-relative (e.g. `coverage/javascript-api-surface.txt`, maps/javascript.yaml:30).
3. `base = load_surface(lg.BASE_SURFACE) if lg.BASE_SURFACE and doc["surface"] != lg.BASE_SURFACE else {}` (92-93).
   Go sets `BASE_SURFACE = "coverage/go-api-surface.txt"` (lang/go.py:31); javascript,
   python and java set `None` (lang/javascript.py:134, python.py:38, java.py:231),
   so a JS map gets `base = {}`.
4. `idx = lg.Index({**base, **surface})` (94): the map surface overrides base ids.
   Then `getattr(idx, "bind_entries")(doc["entries"])` when defined (95-97: Java, JS).
5. `groups = name_groups(doc, surface)` (100): map surface only.
6. Per entry: `sym = surface[ent["api"]]` (104): an entry must be in the map's own
   surface (a KeyError otherwise; validate.py:44 reports it first). Per label:
   `rid = rule_id(lang, lab, sym.id)` (106); `via = ent.get("via", lg.VIA)` (107),
   minus `import` for a non-first name-group member (108-110); body = `ent["match"]`
   or `lg.matching(sym, lab, idx, via)` (111); metadata includes `map: <rel_map>`
   (122) and `languages: getattr(lg, "LANGUAGES", [lang])` (125).

## How output dirs are named

- `stem = map_path.stem` (89): `maps/go-ext-gin.yaml` -> `go-ext-gin`.
- Rules: `out_root / "rules" / stem` (131), wiped and recreated (132-134); one
  `poi-<role>.yaml` per role (138), with `HEADER.format(map=rel_map)`.
- Fixtures: `out_root / "tests" / stem / "generated"` (144), wiped (145-146);
  `poi-<role>/NN.<ext>` (188, 196), `ext` over `lg.EXTS` when defined (JS: js and
  ts, both rendered) else `lg.EXT`.
- Hand-written fixtures for `tricky` entries: `ROOT / "tests" / stem / f"poi-{role}.{e}"` (201).
- Rule id (77-81): `poi-<lang>-<role>-<facet>--<api encoded>`; for
  `lang == "javascript"` the api goes through `lang.javascript.rule_id_part` (C62).
  The id carries the language, not the stem: two JS maps mapping the same api
  under the same label would emit the same rule id (from the code; not run).
- `check(maps)` (212-234) regenerates into a temp dir and diffs
  `rules/<stem>` and `tests/<stem>/generated` against ROOT.
- `main` (237-246): no args = every `maps/*.yaml` sorted; exits on none.
- Existing stems (ls rules/): go, go-ext-{chi,echo,gin,gorilla-mux,gorilla-websocket,gorm,grpc,httprouter,jwt,sqlx}, java, javascript, python.

## Per-language hooks generate.py reads from `lg`

`BASE_SURFACE` (92), `Index` (94), `bind_entries` (95, getattr), `VIA` (107),
`matching` (111), `LANGUAGES` (125, getattr), `fixture_items` (142, getattr),
`by_name` (150), `imports_for` (160), `qualifier` (161), `synth` (174),
`name_hits` (179), `WRITE_ROLES` (180), `EXTS` (191, 201 getattr), `render` (194-195),
`EXT` (193, 201).

## Every top-level declaration

| Declaration | Kind | Lines | Purpose | Production callers (file:line (enclosing)) | Test refs |
|---|---|---|---|---|---|
| `HEADER` | const | 23-23 | the `# GENERATED from {map}` header of every rule file | build/generate.py:137 (build) | 0 |
| `_Dumper` | class | 26-30 | (no docstring) helper | build/generate.py:68 (module); build/generate.py:73 (dump_rules); build/overlay.py:152 (main) | 0 |
| `_ENGINE_WORDS` | const | 39-40 | YAML 1.1 bool/null words the engine misreads; quoted by _str | build/generate.py:44 (_engine_non_string) | 0 |
| `_engine_non_string` | def | 43-60 | (no docstring) helper | build/generate.py:64 (_str) | 0 |
| `_str` | def | 63-65 | (no docstring) helper | build/generate.py:68 (module) | 0 |
| `dump_rules` | def | 71-74 | the YAML text of a rule file's `rules:` list | build/generate.py:137 (build); build/overlay_javascript.py:245 (render) | 2 |
| `rule_id` | def | 77-81 | (no docstring) helper | build/generate.py:106 (build); build/overlay.py:118 (build); build/overlay_javascript.py:232 (build) | 3 |
| `build` | def | 84-209 | (no docstring) helper | build/generate.py:220 (check); build/generate.py:246 (main) | 6 |
| `check` | def | 212-234 | Regenerate into a temp tree and compare with rules/ and tests/*/generated. | build/generate.py:244 (main) | 0 |
| `main` | def | 237-246 | (no docstring) helper | build/generate.py:250 (module) | 0 |

| Method | Lines | Purpose | Production callers | Test refs |
|---|---|---|---|---|
| `_Dumper.ignore_aliases` | 29-30 | (no docstring) | — (no in-repo production caller) | 0 |

## Limitations

Syntactic references, not resolved calls. Line numbers in the narrative were read
from the file at a61db84's worktree. SMTC receipt: no leg run (UNHEALTHY per
packet; native fallback).
