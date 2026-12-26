# repo-view: build/overlay_javascript.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 273 lines.

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| imports | 49-52 | `labels_of, load_map, load_surface` (build/common.py); `dump_rules, rule_id` (build/generate.py); `lang.javascript as js` | — |
| `HEADER` | 54 | the `# GENERATED …` first line | :245 |
| `SEP` | 55 | the chain separator regex, `.` or `?.` | :149 |
| `GLOB` | 58 | characters refused in a `paths:` glob | :106, 135 |
| `MAX_SEGMENTS, MAX_BYTES` | 59 | the fact-name bound, 8 segments or 256 bytes (TJS30) | :96-97 |
| `class Refused` | 62-63 | refusal: exit 2, nothing on stdout | raised at 77-111, 120, 137, 141, 201; caught at 262 |
| `read_facts(text)` | 66-88 | **fact parsing**: `#fact\t<receiver\|call>\t<file>\t<name>\t<id>[,<id>…]`, returned as `{(kind,file,name): [ids]}`. It requires 5 columns and a kind of receiver or call (76). A call has exactly 1 id (79). The file must have a `#file` line in the same TSV (71, 83), and a duplicate fact is refused (85) | :202 |
| `check_name(kind, name)` | 91-101 | an identifier chain, with `this` only as the head and `call` one segment | :81 |
| `check_path(file)` | 104-111 | relative and normalised, with no glob or control character | :82 |
| `check_file(file, root)` | 114-121 | a regular file under `--root` by real path | :204 |
| `scope(file, root)` | 124-143 | the `paths:` include for one file. A root-level file also excludes every top-level directory, and a clash is refused | :237 |
| `receiver_regex(names)` | 146-149 | the anchored `$R` regex, with an optional trailing `?.` | :221 |
| `callee_regex(names)` | 152-154 | the anchored `$F` regex | :224 |
| `class Entries` | 157-175 | `__init__` 160-167 builds `by_owner[owner][member] = id` from the chosen ids. `select(chain)` 169-175 takes the first entry on the owner chain per member (C111 (8)(a)) | :182, 184, 207 |
| `load_entries(spec, surface, built_ins)` | 178-184 | `"surface"` gives every surface id not in built_ins; otherwise it loads the map file (`load_map`) and takes its entries | :195 |
| `Overlay` (namedtuple) | 187 | `rules, tsv_sha256` | :191, 239 |
| `build(tsv, root, surface_path, entries, built_ins)` | 190-239 | the core. It loads **one** surface (193), builds `js.Index(surface)` (194) and `bind_entries` (196), decodes the TSV as UTF-8 (198-201), calls `read_facts` (202) and `check_file` for each file (203-204), selects entries per fact (205-210), and emits one rule per (file, id, label) through `js.receiver_forms(...)` (220-225). Entries with `via: [typed]` are skipped (214-215). The rule id is `overlay-<rule_id>--<file part>` (234). The metadata carries `overlay: True, overlay_file` (231) | :261; docs/plans/js-map/evidence/feasibility-js.py:459-460 (`ov.build`) |
| `render(overlay)` | 242-245 | HEADER, then `# tsv-sha256:`, then `dump_rules` | :268; feasibility-js.py:464; read back by tools/recall.py:131-141 |
| `main(argv)` | 248-269 | argparse and exit codes 0/1/2 | :273; Makefile:430-431; tests/tools/test_overlay_javascript.py (subprocess `BUILDER`, line 23; args at 78) |

## `--surface` handling

`--surface` is required (argparse 251) and is passed as `surface_path`. `build` resolves it and loads exactly one surface (193). That one surface feeds three things:

- `js.Index` (194);
- `load_entries` (195), where the `surface` mode iterates every id of it (182);
- the per-rule `surface[sid]` (213).

In `--entries MAP` mode, every entry `api` of the map must be in that `--surface` (184 indexes `surface[sid]` at 167).

Makefile:430-431 passes `--surface $(JS_SURFACE)`, which is the Node surface, with `--entries $$m` **for every map in JS_MAPS**. A map whose entries are ids of another surface would fail with `KeyError` at 167, which is not a `Refused`.

A fact's ids select an entry only through `ents.select(ids)` and `ents.chosen`. An Express fact id that is absent from the chosen map is silently ignored (207, 209). The script never refuses an id that is outside the surface.

## Fact parsing summary

Only `#fact` lines are read, plus the `#file` set used for the file check. `#count`, `#framework`, `#literal` and sites are ignored. The `receiver` ids are an owner chain, nearest first. The `call` id is one function id.
