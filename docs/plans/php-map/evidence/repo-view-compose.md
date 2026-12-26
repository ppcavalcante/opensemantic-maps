# repo-view: tools/compose.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. **Verdict: FAILED (no SMTC run).** The file is 262 lines and has not changed since `9fb65b7`.

## Declarations

No Python module imports `compose`; it is invoked only as a subprocess. Outside invocations:
- Makefile `regress-go` `:304-305`, `regress-python` `:334`, `regress-java` `:392`, `regress-javascript` `:501-502`, `:509-510`.
- `test_feed.py` `:209`, `:597`.
- Asserted as text in `tests/tools/test_regress_javascript.py:126-127`.

| Declaration | Lines | Purpose | Callers / readers |
|---|---|---|---|
| module docstring | 2-40 | Queries, join key, EXTERNAL rationale, `--by-origin` contract | `:219` (argparse description). `:26` says "Test code (_test.go, testdata/)" |
| `from feed import JS_EXT, js_name` | 42 | The shared JS name rule | `:211` |
| `EXTERNAL` | 48 | Source facets that count by default | `:87`, `:137` |
| `load(path, include_tests, map_only)` | 51-61 | Reads JSONL. Drops a record with no `function` or a test record (`:56`), and overlay records when `--map-only` (`:58-59`) | `:236` |
| `by_function(pts)` | 64-72 | Groups by `(file, function, function_line, function_column)` | `:236` |
| `role(r)`, `point(r)` | 75-76, 79-80 | Record accessors | `role`: `:86`, `:88`, `:101`, `:102`, `:110`, `:111`, `:137`, `:150`, `:247`, `:257`; `point`: `:91` |
| `q_source_sink` | 83-95 | Functions with an external source and a sink at a different point | `QUERIES` `:214` |
| `q_sink_sanitizer` | 98-104 | Sinks in functions with no sanitizer | `:214` |
| `q_entrypoint_guard` | 107-113 | Entrypoints in functions with no guard | `:215` |
| `calls_from(path)` | 116-124 | Go oracle `#call` lines → static call graph | `:133` |
| `q_source_sink_calls` | 127-163 | Source in one function, sink in a callee up to `--depth` away | `:215` |
| `map_stems()` | 166-175 | Rule-id origin stems, longest first. Hard-codes `{"go","python","java","javascript"}` (`:169`) and adds each `maps/*.yaml` stem whose first 50 lines hold `lang: javascript\n` (`:170-174`) | `:180` |
| `by_origin(res)` | 178-191 | Per-origin function counts. Strips an `overlay-` prefix (`:183`) and matches `poi-<stem>-` (`:184`). Prints only the buckets counted, then mixed, other and total | `:239` |
| `js_path(path)` | 194-205 | Escapes a JS path: Cc, Cf, Cs, Zl, Zp → UTF-16 `\uXXXX`, never cut | `:211` |
| `shown(f, fn)` | 208-211 | `(js_path(f), js_name(fn))` if `f.endswith(JS_EXT)`, else unchanged | `:243` (`--json`), `:253` (text listing) |
| `QUERIES` | 214-215 | Query name → function | `:221`, `:237` |
| `main()` | 218-258 | Argparse, load, query, then print by-origin, JSON or text. The stderr count is at `:258` | `:262` |
| `if __name__` | 261-262 | Entry point | — |

## PHP change targets

1. **`map_stems` (`:166-175`).** Add `php` to the hard-coded set at `:169` (architecture row "`php` stem"). The JS-only autodiscovery at `:173` does not need to change unless PHP framework maps take their own stems. C27, C37 and C38 do not decide that. Go's precedent (express-map C45) is that framework maps keep the language stem, and the docstring at `:35-38` would follow.
   - Generated ids are `poi-<prefix>-<role>-<facet>--…` (`build/generate.py:85-86`), so a `php` stem matches `poi-php-` as long as PHP's prefix is `php`.
   - `by_origin` prints only the buckets it counted (`:189`), so adding a stem leaves `test_feed.py`'s E49 expected output (`:683-688`) unchanged.
2. **`shown()` (`:208-211`), C38.** Extend the extension test from `JS_EXT` to also cover `.php` and `.phtml`, so PHP paths go through `js_path` and names through `js_name` (escape plus cap). That needs a PHP extension tuple imported from feed (`:42`), or a combined tuple. Go, Python and Java output must stay byte-identical; `test_feed.py:627-641` pins Go.
   - `shown()` is not applied to `--by-origin` output (bucket names only) or to the stderr count line (`:258`). Both are already free of corpus text, which matches C38's "ids, `file:line` and names only".
3. **`load` (`:51-61`): no code change for C27.** It is the reason C27 needs a `<file>` anchor: `:56` drops any record with a falsy `function`. Once feed emits `<file>`, top-level PHP points survive. `is_test` decides `w["test"]`, and `:56` excludes test records unless `--include-tests`.
   - `load` opens with the default encoding (`:53`). feed writes ASCII-escaped JSON (`json.dumps` default), so this does not affect PHP.
4. **Not affected.**
   - `by_function` (`:64-72`): PHP records carry no `function_column`, so the key's fourth element is `None`, as for Go, Python and Java.
   - `calls_from` and `source-sink-calls` read the Go oracle's `#call` only. Docstring `:26` names Go's test convention only and could be updated.

## Gate 2 §6 line check

- `by_function` is **`:64-72`** (Gate 2 had `:64-73`; `:73` is blank).
- These match HEAD: `:12-14`, `EXTERNAL` `:48`, `calls_from` `:116-124`, `map_stems` `:166-175`/`:169`, `shown` `:208-211`, `load` drop `:56`, §9 item 10 (`:42`, `:169`, `:211`).
- Out of scope but adjacent: `tools/recall.py:218-232` keeps its own `JS_EXT` and JS-only path `shown()`. If C38 also applies to recall listings, that is a third place to change.

## Limitations

Manual tier: text grep, no call graph. Nothing was run.

## SMTC receipt

- All SMTC legs: **refused** (the caller declared SMTC unhealthy and said not to call it). Fallback: native `Read`, `grep -n`, `python3 -I` ast. Manual evidence, verdict FAILED.

---
