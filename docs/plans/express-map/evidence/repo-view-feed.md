# repo-view: tools/feed.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 409 lines.

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| `CWE_RE` | 23 | `CWE-(\d+)` | :304 |
| `listify(v)` | 26-29 | a scalar or list, returned as a list | :272, 303, 378, 380 |
| `flatten_trace(node, acc, depth)` | 32-52 | flattens a dataflow trace into hops | :286, 291 |
| `_SRC`, `_TOP`, `_VAR` | 55-57 | Go source cache and regexes | :66-82 |
| `go_package_decl(path, line)` | 60-83 | the Go package-level var/const anchor | :327 |
| `_in_var_block(src, i)` | 86-94 | Go `var (` block test | :81 |
| `JS_EXT` | 97 | the 8 JS/TS extensions, copied from tools/corpus.py | :106, 313; **tools/compose.py:34** (`from feed import JS_EXT, js_name`) |
| `_JS_TEST_NAME` | 98 | `.test.`/`.spec.` file name | :107 |
| `is_test(path)` | 101-115 | test-file flag (Go `_test.go`/testdata, Python, Java, JS) | :358 |
| `_JLS_ESCAPE`, `_BIDI` | 121-122 | Java `\u` escape and bidi regexes | :132, 346 |
| `java_escapes(path)` | 125-132 | whether a Java file holds unicode escapes | :257 |
| `hidden(c)` | 135-136 | an invisible character test | :160 |
| `_JAVA_SRC` | 139 | Java source cache | :149-159 |
| `declaration_hides(path, fname, fline, line)` | 142-160 | Java: the declaration hides the name | :343 |
| `visible(name)` | 163-165 | the escaped display of a name | :341 |
| `_POSITION`, `NAME_CAP`, `CUT_MARK`, `_NAME_UNIT`, `_HIGH`, `_LOW` | 168-173 | the JS anchor-name format, which mirrors jsmap.js | :188-215 |
| `load_anchors(path)` | 176-196 | parses `jsmap.js anchors` output into `(spans by file, failures)` | :245 |
| `js_name(name)` | 199-215 | normalises a JS anchor name (cap, escapes) | :233; **tools/compose.py:34** |
| `_utf16(c)` | 218-223 | UTF-16 escape helper | :205 |
| `js_anchor(spans, line, col)` | 226-233 | the innermost enclosing JS function for a point | :321 |
| `main()` | 236-405 | scan JSON in, POI JSONL out on stdout, stats JSON on stderr | :409; Makefile:279, 310, 365, 439; tests/tools/test_feed.py (subprocess `FEED`, line 9) |

## `main()` sections that matter for a second JS map

- **Args** (237-244): `scan_json --root [--kind] [--min-severity] [--anchors]`.
- **Overlay scope** (309-314): a record whose `metadata.overlay_file` differs from its path is dropped and counted as `overlay_out_of_scope`. Makefile:440 reads that count.
- **JS anchor** (313-323): a JS path without `--anchors` exits 2 (317-319). `js_anchor_mismatch` is counted at 322-323.
- **Record labels** (366-386): `role/facet/api` from rule metadata, and `origin` is `"overlay"` if `metadata.overlay` else `"map"` (385). **No `map` field exists**: a record does not say which map's rules produced it, only `api`. Per-map attribution downstream has to come from the api id's surface (or from a new metadata key).
- **Dedupe** (392-403): an overlay record at the same (file, line, end_line, api, role) as a map record is dropped (`overlay_duplicate`).
- **Stats** (405): one JSON line on stderr. Makefile:440 reads `overlay_out_of_scope` and `js_anchor_failure` from it with `jq`.
