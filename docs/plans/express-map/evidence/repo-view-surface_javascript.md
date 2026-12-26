# Repo view: build/surface_javascript.py

Gate 3 grounding for the Express framework map. Read-only orientation.

- Subject: `build/surface_javascript.py`, 263 lines, at `a61db84` (branch express-map).
- Method: SMTC UNHEALTHY per the dispatch packet; native tools only. Python `ast`
  for declarations; callers are AST references in-file and in `tests/`
  (`surface_javascript.X`). Tier: manual.

## Module role

Builds `coverage/javascript-api-surface.txt` from `jsmap.js surface --node N`
for N in 22, 24, 26 plus `jsmap.js runtime`, merged (C11, C32, C66, C72, C75,
C77). Invoked only by the Makefile's `surface-javascript` target (Makefile:215:
`build/surface_javascript.py --tool $(JS_TOOL) --node $(NODE_BIN)/node --out $(JS_SURFACE) [--keep …]`).
No other build module imports it; tests/tools/test_surface_javascript.py does.

Imports (46-47): `split_api` from common; `IMPLIED, KINDS, Index, format_detail,
parse_detail` from lang.javascript. `Index` is used for `ancestors` only (one per
Node line, merge 140, 150, 160).

## Shape of what it writes (build, 199-236)

Title line, `# node-runtime: v26.7.0`, `# typings: <26 run's #typings>`,
`# split: module`, one `# package <m> <m>` per module, the column header
`# symbol\tkind\tsince\tdeprecated\tdetail`, then one TSV row per item sorted by
id. `since` is `node22|node24|node26`, which `common.vkey` parses as format
`node`. The file is replaced atomically (`<out>.tmp` then `os.replace`, main 252-254).

Hard-wired to Node: `LINES = (22, 24, 26)`, `NODE_VERSION = "v26.7.0"`,
`JSMAP = tools/oracle/javascript/jsmap.js`, `TITLE` naming @types/node. A
non-Node (framework) surface is not something this module can emit as written.

## Every top-level declaration

| Declaration | Kind | Lines | Purpose | Production callers (file:line (enclosing)) | Test refs |
|---|---|---|---|---|---|
| `BUILD` | const | 43-43 | build/ directory (put on sys.path) | build/surface_javascript.py:44 (module); build/surface_javascript.py:45 (module) | 0 |
| `ROOT` | const | 44-44 | repository root | build/surface_javascript.py:49 (module); build/surface_javascript.py:50 (module); build/surface_javascript.py:74 (run_node) | 0 |
| `JSMAP` | const | 49-49 | path of tools/oracle/javascript/jsmap.js | build/surface_javascript.py:209 (build); build/surface_javascript.py:213 (build) | 0 |
| `LIMIT` | const | 50-50 | tools/limit.py path | build/surface_javascript.py:73 (run_node) | 0 |
| `LINES` | const | 51-51 | Node lines merged: 22, 24, 26 | build/surface_javascript.py:52 (module); build/surface_javascript.py:138 (merge); build/surface_javascript.py:139 (merge); build/surface_javascript.py:140 (merge); build/surface_javascript.py:143 (merge); build/surface_javascript.py:144 (merge); build/surface_javascript.py:154 (merge); build/surface_javascript.py:159 (merge); build/surface_javascript.py:165 (merge); build/surface_javascript.py:178 (merge); … +2 more | 0 |
| `NEWEST` | const | 52-52 | newest line (26) | build/surface_javascript.py:142 (merge); build/surface_javascript.py:148 (merge); build/surface_javascript.py:150 (merge); build/surface_javascript.py:154 (merge); build/surface_javascript.py:177 (merge); build/surface_javascript.py:232 (build) | 0 |
| `NODE_VERSION` | const | 53-53 | required node --version (v26.7.0, C21) | build/surface_javascript.py:205 (build); build/surface_javascript.py:206 (build) | 0 |
| `TITLE` | const | 54-55 | the surface file's title line | build/surface_javascript.py:232 (build) | 0 |
| `Refused` | class | 58-59 | a check failed: the surface is not written | build/surface_javascript.py:86 (parse_line); build/surface_javascript.py:89 (parse_line); build/surface_javascript.py:97 (parse_line); build/surface_javascript.py:99 (parse_line); build/surface_javascript.py:104 (parse_line); build/surface_javascript.py:106 (parse_line); build/surface_javascript.py:109 (parse_line); build/surface_javascript.py:119 (parse_runtime); build/surface_javascript.py:122 (parse_runtime); build/surface_javascript.py:203 (build); … +6 more | 0 |
| `log` | def | 62-63 | (no docstring) helper | build/surface_javascript.py:224 (build); build/surface_javascript.py:225 (build); build/surface_javascript.py:228 (build); build/surface_javascript.py:229 (build); build/surface_javascript.py:231 (build); build/surface_javascript.py:249 (main); build/surface_javascript.py:257 (main) | 0 |
| `run_node` | def | 66-75 | `node <args>` with the C55 allowlist, cwd the repository root, under tools/limit.py -> (exit code, stdout); stderr passes through | build/surface_javascript.py:204 (build); build/surface_javascript.py:209 (build); build/surface_javascript.py:213 (build) | 0 |
| `Row` | const | 78-78 | namedtuple(kind, module, detail, values, flags): one row of one Node line | build/surface_javascript.py:107 (parse_line) | 0 |
| `Line` | const | 79-79 | namedtuple(typings, packages, rows): one Node line's parsed run | build/surface_javascript.py:110 (parse_line) | 0 |
| `parse_line` | def | 82-110 | one `jsmap.js surface --node n` output -> Line; Refused on any malformed line | build/surface_javascript.py:212 (build) | 0 |
| `parse_runtime` | def | 113-123 | `jsmap.js runtime` output -> [(module, export)] | build/surface_javascript.py:216 (build) | 0 |
| `heads` | def | 126-132 | every alias path and every dotted head of one: path.posix.join -> path.posix, path.posix.join | build/surface_javascript.py:139 (merge); build/surface_javascript.py:188 (runtime_only); build/surface_javascript.py:189 (runtime_only) | 0 |
| `merge` | def | 135-181 | {n: Line} for 22, 24, 26 -> (items sorted by id, packages, transitions Counter, folded events). | build/surface_javascript.py:217 (build) | 0 |
| `runtime_only` | def | 184-190 | the runtime exports that are no item, no alias path and no head of either (C11): `fs.promises` heads the alias path fs.promises.readFile, `crypto.constants` the ids of it… | build/surface_javascript.py:226 (build) | 0 |
| `read_ids` | def | 193-196 | --keep -> the ids the surface at `path` lists | build/surface_javascript.py:201 (build) | 0 |
| `build` | def | 199-236 | the surface text, or Refused | build/surface_javascript.py:247 (main) | 0 |
| `main` | def | 239-259 | (no docstring) helper | build/surface_javascript.py:263 (module) | 1 |

## Limitations

Syntactic references, not resolved calls. Not run (it needs the pinned node and
tool package). SMTC receipt: no leg run (UNHEALTHY per packet; native fallback).
