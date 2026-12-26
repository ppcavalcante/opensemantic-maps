# Repo view: build/coverage.py

Gate 3 grounding for the Express framework map. Read-only orientation.

- Subject: `build/coverage.py`, 112 lines, at `a61db84` (branch express-map).
- Method: SMTC UNHEALTHY per the dispatch packet; native tools only. Python `ast`
  for declarations; callers are AST references. Tier: manual.

## Module role

Per-symbol coverage of one map against its surface: every symbol is exactly one
of mapped / excluded / unreviewed (D8, D12). `python3 build/coverage.py <map>
[--list mapped|excluded|unreviewed] [--pkg P] [--check]`; the Makefile runs it
per map in `make check` (64, `--check`) and `make generate` (94). Imports
`ROOT, excluded_by, labels_of, load_map, load_surface, surface_header` from common (18).

- Surface: `load_surface(doc["surface"])` (89), the map's own surface; no BASE_SURFACE.
- `dispositions` (21-32): mapped if `api` is an entry, else `excluded_by(sym,
  exclusions, packages)` (with `packages` from `surface_header`), else unreviewed.
  A glob exclusion compares `vkey(sym.since)` with `vkey(as_of)` inside `excluded_by`.
- `report` (35-78): totals, `by_kind`, per-`sym.pkg` rows with status
  done/partial/untouched and `entries_by_role`.
- Output path (97): `coverage/<map stem>-coverage.json`
  (`pathlib.Path(a.map).stem`), e.g. `maps/go-ext-gin.yaml` -> `coverage/go-ext-gin-coverage.json`.
  `--check` compares and exits on stale (99-103).

## Every top-level declaration

| Declaration | Kind | Lines | Purpose | Production callers (file:line (enclosing)) | Test refs |
|---|---|---|---|---|---|
| `dispositions` | def | 21-32 | (no docstring) helper | build/coverage.py:90 (main) | 0 |
| `report` | def | 35-78 | (no docstring) helper | build/coverage.py:96 (main) | 0 |
| `main` | def | 81-108 | (no docstring) helper | build/coverage.py:112 (module) | 0 |

## Limitations

Syntactic references only. Not run. SMTC receipt: no leg run (UNHEALTHY per
packet; native fallback).
