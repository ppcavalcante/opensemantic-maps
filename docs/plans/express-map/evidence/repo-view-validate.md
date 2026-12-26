# Repo view: build/validate.py

Gate 3 grounding for the Express framework map. Read-only orientation.

- Subject: `build/validate.py`, 99 lines, at `a61db84` (branch express-map).
- Method: SMTC UNHEALTHY per the dispatch packet; native tools only. Python `ast`
  for declarations; callers are AST references (`validate.X` in tests). Tier: manual.

## Module role

Validates each map against `schema/map.schema.json`, `schema/roles.yaml` and its
surface. `python3 build/validate.py [maps…]`, default every `maps/*.yaml`
(Makefile:56, in `make check`). Imports `ROOT, glob_covers, load_map, load_roles,
load_surface, labels_of, surface_header` from common (12).

## validate(path) (17-81), in order

1. YAML parse (`load_map`); schema errors via `jsonschema.Draft202012Validator(SCHEMA)`,
   each tagged with the entry's api; any schema error stops here (30-31).
2. `roles = load_roles()["roles"]`; `lg = importlib.import_module(f"lang.{doc['lang']}")` (34);
   `surface = load_surface(doc["surface"])` (35): the map's own surface only, no
   BASE_SURFACE; `packages = surface_header(doc["surface"])[1]` (36).
3. Per entry: duplicate api (41-43); `api not in surface` (44-45); each `via` in
   `lg.VIA_ENUM` (46-48); `match:` requires `tricky: true` (49-50); role in roles,
   facet in the role's facets, no repeated pair (52-61).
4. `getattr(lg, "check_entries")(doc, surface)` when defined (62-64): Java C27(2),
   JavaScript C34(2) (lang/javascript.py:1604-1632).
5. Per exclusion: glob or exact, `kinds` filter; must match >= 1 surface symbol (77-78);
   an exact exclusion may not also be an entry (79-80); a glob spanning modules on
   a split surface is an error (74-76).

## Every top-level declaration

| Declaration | Kind | Lines | Purpose | Production callers (file:line (enclosing)) | Test refs |
|---|---|---|---|---|---|
| `SCHEMA` | const | 14-14 | schema/map.schema.json, loaded once | build/validate.py:23 (validate) | 0 |
| `validate` | def | 17-81 | (no docstring) helper | build/validate.py:90 (main) | 13 |
| `main` | def | 84-95 | (no docstring) helper | build/validate.py:99 (module) | 0 |

## Limitations

Syntactic references only. Not run. SMTC receipt: no leg run (UNHEALTHY per
packet; native fallback).
