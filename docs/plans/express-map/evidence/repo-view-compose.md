# repo-view: tools/compose.py

Express-map Gate 3 grounding. Read-only view of `tools/compose.py` (219 lines) at branch
`express-map` (HEAD b36c53c), 2026-10-22.

**Method and tier.** SMTC was UNHEALTHY (the packet's own verdict), so this is native
evidence only: a full read of the file, `python3 ast` for the line ranges (each checked
with `grep -n`), and `grep -rn compose` over Makefile, tools/, build/ and tests/ for the
callers. Tier: manual. Callers come from a text search, which is no call graph. Nothing
was run.

## Module header (1-34)

- The docstring (2-32) lists the four queries and the usage lines. It says points are
  joined by enclosing function, `(file, function, function_line)` plus
  `function_column` on JS/TS records, and that `--map-only` drops overlay points first.
- Line 33 imports `argparse, collections, json, sys, unicodedata`.
- Line 34 imports `JS_EXT, js_name` from `tools/feed.py`, the one JS name rule (js-map C28, C56).

## Top-level declarations

| Lines | Name | Purpose | Callers (file:line) |
|---|---|---|---|
| 40 | `EXTERNAL` (const) | `{"http-request", "cli-arg", "env", "ipc"}`: the source facets that count by default | compose.py:79 (`q_source_sink`), :129 (`q_source_sink_calls`) |
| 43-53 | `load(path, include_tests, map_only=False)` | Reads JSONL records. Drops records with no `where.function` and, unless `--include-tests`, test records (48). Under `--map-only` it drops `labels.origin == "overlay"` records (50; TJS28) | compose.py:196 (`main`) |
| 56-64 | `by_function(pts)` | **Grouping.** A `defaultdict(list)` keyed by `(where.file, where.function, where.function_line, where.function_column)`. The column is `None` on Go/Python/Java, so one key shape joins every language. Two JS arrows on one line are two functions (js-map C44) | compose.py:196 (`main`) |
| 67-68 | `role(r)` | `r["labels"].get("role")` | compose.py:78, 80, 93, 94, 102, 103, 129, 142, 204, 214 |
| 71-72 | `point(r)` | `(line, end_line, labels.api)`: a call site's identity | compose.py:83 |
| **75-87** | **`q_source_sink(g, a)`** | Per function key: sources are `role == source` with a facet in `EXTERNAL`, or any facet under `--all-sources` (78-79). Sinks are `role == sink`, filtered by `--facet` if given (80). Keeps pairs whose `point()` differs (83): one call wearing two roles never pairs with itself, but a source nested in a sink's arguments does. Emits `(key, [records used in a pair])` | `QUERIES` 178; Makefile:285 (regress-go), :315 (regress-python), :373 (regress-java), :454-455 (regress-javascript, `--map-only` and `--json`); tests/tools/test_feed.py:593 `compose()` helper (T31; JS T44, T61b, T97c) |
| 90-96 | `q_sink_sanitizer(g, a)` | Functions with a sink (`--facet` filter) and no `sanitizer` record; emits the sinks | `QUERIES` 178 |
| 99-105 | `q_entrypoint_guard(g, a)` | Functions with an `entrypoint` and no `guard`; emits the entrypoints | `QUERIES` 179 |
| 108-116 | `calls_from(path)` | Reads the go/types oracle's `#call` lines (callee `file:line`, caller file, caller line) into `(file, line) -> {(file, line)}` | compose.py:125 |
| 119-155 | `q_source_sink_calls(g, a)` | Exits without `--calls` (124). A BFS to `--depth` over static edges from each function with an external source. Joins callees by `(file, function_line)` (`by_pos`, 126; `key[::2]`). Each sink found is copied with a `via` path string | `QUERIES` 179; Makefile:286 (regress-go only) |
| 158-169 | `js_path(path)` | Escapes Cc/Cf/Cs/Zl/Zp characters of a JS/TS path as `\uXXXX` UTF-16 units, never cut (C56) | compose.py:175 |
| 172-175 | `shown(f, fn)` | `(js_path(f), js_name(fn))` when `f.endswith(JS_EXT)`, else unchanged (C44, C56) | compose.py:200, 210 |
| 178-179 | `QUERIES` (dict) | `source-sink`, `sink-sanitizer`, `entrypoint-guard`, `source-sink-calls` | compose.py:185 (argparse choices), 197 |
| **182-215** | **`main()`** | argparse (below). Then `g = by_function(load(...))` (196) and `res = sorted(QUERIES[q](g, a), key=lambda x: x[0][:2])` (197): results are sorted by (file, function) only | `if __name__ == "__main__"` 218-219 |

### CLI flags (`main`, 184-194)

| Flag | Line | Meaning |
|---|---|---|
| `records` (positional) | 184 | feed.py JSONL |
| `query` (positional) | 185 | one of `sorted(QUERIES)` |
| `--facet` | 186 | restricts sinks to one facet (all queries but entrypoint-guard) |
| `--all-sources` | 187-188 | counts non-external source facets too |
| `--include-tests` | 189 | keeps `where.test` records |
| `--calls` | 190 | go/types oracle TSV; required by source-sink-calls |
| `--depth` (int, default 2) | 191 | call depth for source-sink-calls |
| `--json` | 192 | one JSON object per function |
| `--map-only` | 193-194 | drops `labels.origin: overlay` records before joining |

### How output is printed

- **`--json` (198-207):** one `json.dumps` line per function, with `file`, `function`
  and `function_line`. `function_column` is added only when it is not None (202). `points`
  is a list of `{line, role, facet, api, origin}`, where `origin` defaults to `"map"` (206).
  Points keep the query's order; they are not re-sorted.
- **Text (208-214):** a header line, `f"{f}:{ln} {fn}"`, or `f"{f}:{ln}:{col} {fn}"` with a
  column (211). Then each point, sorted by `where.line` (212):
  `"    {line:5}  {role:10} {facet:15} {api}"`, plus `"   (in {via})"` for call-joined sinks (213-214).
- **stderr (215):** `"{N} functions ({query}; {M} functions with points)"`. regress-javascript
  parses this line (Makefile:456-458, `sed 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p'`).
  It refuses an empty match ("compose printed no function count").
- `shown()` is applied to file and function in both modes, chosen by file extension.

## Notes for the Express design

- Neither the grouping key nor the output carries the map that produced a point. A
  source from the Express map and a sink from the Node map in one function pair here only
  if both are in one `poi.jsonl`. `origin` is `map` or `overlay`; nothing names which map.
- The only map-related filter is `--map-only`'s `labels.origin == "overlay"` (50).
- `EXTERNAL` gates which sources count. An Express request source pairs only if its facet
  is `http-request` (or another member of `EXTERNAL`).
- Tests that pin compose live in tests/tools/test_feed.py (593-657). That file is outside
  this view's scope; it is named here only because it is compose's only test caller.

## SMTC receipt

- `smtc map` / `inspect file`: not run. Status: unsupported (the packet's verdict is SMTC
  UNHEALTHY; daemon not started). Fallback: native read of tools/compose.py 1-219,
  `python3 ast` ranges, `grep -rn compose Makefile tools tests build`. Fidelity: manual,
  no truncation.
