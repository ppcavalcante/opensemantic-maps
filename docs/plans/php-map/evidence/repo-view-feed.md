# repo-view: tools/feed.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6` (branch `php-map`), **manual tier**. **Verdict: FAILED (no SMTC run).** The caller said SMTC is unhealthy and not to call it, so no SMTC leg ran. Every finding comes from native reads: `Read`, `grep -n`, `python3 -I` ast listing of top-level nodes, and `git diff`. `git diff --stat 9fb65b7 4fb96b6` on the three scoped files is empty, so Gate 2's line numbers still apply. The corrections below are precision fixes, not drift. The file is 409 lines.

## Declarations

"Callers" lists every in-file reference line, plus outside callers. Outside callers are the Makefile, `tools/compose.py` and `tests/tools/test_feed.py`. No other Python module imports `feed`, apart from the test's `importlib` load at `test_feed.py:310`.

| Declaration | Lines | Purpose | Callers / readers |
|---|---|---|---|
| module docstring | 2-20 | Usage, and the JS anchor contract (js-map C35, C47, C56) | — |
| `CWE_RE` | 23 | Regex for `CWE-n` | `:304` |
| `listify(v)` | 26-29 | Wraps a scalar in a list; None stays None | `:272`, `:303`, `:378`, `:380` |
| `flatten_trace(node, acc, depth)` | 32-52 | Flattens `dataflow_trace` CliLoc/CliCall into hops | `:286`, `:291`; recursive `:49`, `:52` |
| `_SRC` | 55 | Go source-lines cache | `:66-71` |
| `_TOP`, `_VAR` | 56, 57 | Regexes for Go top-level declarations and `var` lines | `:76`; `:78`, `:81`, `:82` |
| `go_package_decl(path, line)` | 60-83 | The Go package-level `var` that encloses a closure | `:327` |
| `_in_var_block(src, i)` | 86-94 | Is line `i` inside a Go `var ( … )` block? | `:81` |
| `JS_EXT` | 97 | The JS/TS extension tuple | `:106`, `:313`; imported by `compose.py:42`, used at `compose.py:211` |
| `_JS_TEST_NAME` | 98 | The `*.test.*` / `*.spec.*` regex | `:107` |
| `is_test(path)` | 101-115 | Test-path flag by extension: JS, then `.py`, then `.java`, else the Go rule | `:358` |
| `_JLS_ESCAPE`, `_BIDI` | 121, 122 | Java `\u` escape regex; bidi-control regex | `:132`; `:346` |
| `java_escapes(path)` | 125-132 | Does a `.java` file hold a JLS escape? None if unreadable | `:257` |
| `hidden(c)` | 135-136 | Is `c` a Cf/Cc character other than `\t` or `\r`? | `:160` |
| `_JAVA_SRC` | 139 | Java source-lines cache, split on LF only | `:149-159` |
| `declaration_hides(path, fname, fline, line)` | 142-160 | Does a hidden character appear from method start to the hit? (TJ15(b)) | `:343`; `test_feed.py:332`, `:335`, `:350` |
| `visible(name)` | 163-165 | Java name escaping: Cf, Cc → `\uXXXX` via `ord`. No UTF-16 split, no cap | `:341` |
| `_POSITION` | 168 | Positive-integer regex for the anchors TSV | `:188`, `:190` |
| `NAME_CAP` (200), `CUT_MARK` (`\u2026`), `_NAME_UNIT`, `_HIGH`, `_LOW` | 169-173 | Constants for the name cap and cut (js-map C28, C56) | `js_name` only: `:207`, `:208`, `:211`, `:213`, `:215` |
| `load_anchors(path)` | 176-196 | Parses `jsmap.js anchors` TSV into (spans, failed); exits 2 on a malformed line | `:245` |
| `js_name(name)` | 199-215 | The C28/C56 rule: Cc, Cf, Cs, Zl, Zp → `\uXXXX` in UTF-16 units, then cut at `NAME_CAP` with `CUT_MARK`, never splitting a surrogate pair | `:233`; `compose.py:42` (import), `compose.py:211` |
| `_utf16(c)` | 218-223 | A code point as UTF-16 units | `:205` |
| `js_anchor(spans, line, col)` | 226-233 | Innermost lister span holding the point, else `<module>` at 1:1 | `:321` |
| `main()` | 236-405 | Reads the scan JSON, builds records, de-duplicates overlay points, prints JSONL on stdout and the stats JSON on stderr | `:409`. Makefile `regress-go` `:298`, `regress-python` `:329`, `regress-java` `:384`, `regress-javascript` `:483`, `feasibility-express` `:595`. `test_feed.py` subprocess `:32`, `:184`, `:263`, `:460`, `:462`, `:499`, `:507` |
| `if __name__` | 408-409 | Entry point | — |

Blocks inside `main()` that the PHP map touches:

| Block | Lines | What it does |
|---|---|---|
| Java scanned-file loop | 256-261 | Reads `data["paths"]["scanned"]` for `.java` files only |
| refused path | 266-268 | Counts and drops a path containing `\t`, `\r` or `\n` |
| `enc = …[0]` | 281 | Takes the innermost `extra.enclosing_context`; `[]` or null gives `{}` |
| root strip | 293-295 | Makes the path repository-relative |
| overlay scope | 296-301 | Drops a point outside its overlay file and counts it |
| anchor preamble | 311-312 | `fname, fline, scope` read from `enc` |
| JS branch | 313-324 | Lister anchor; `js_anchor_mismatch` counted at `:324` |
| Go `$F` branch | 325-326 | — |
| Go package-var branch | 327-328 | — |
| Python `<module>` branch | 329-330 | — |
| fallback | 331-332 | `scope = "package"`, `fname` None |
| Java block | 333-347 | `<type>` anchor, `visible()`, the `invisible_names` and `bidi_lines` counters |
| `where` | 349-358 | `function_column` is set for JS only (`:356-357`); `test=is_test(path)` at `:358` |
| labels | 369-386 | `origin` at `:385` |
| overlay de-dup and emit | 393-403 | — |
| stats print | 405 | One JSON line on stderr. `collections.Counter` keys appear only when incremented |

## PHP change targets (C27, C37, C38)

1. **`is_test` (`:101-115`), C27.** Add a `.php` branch for a `tests/` or `test/` path segment or a `*Test.php` name. Today `.php` falls through to the Go rule at `:115`, so a `.php` file under `/testdata/` is flagged as a test and nothing else is.
   - C27 names `.php` only. C38 and C47 (4) also cover `.phtml`. Whether `.phtml` joins the test branch is open for the program design.
   - The docstring at `:102-105` changes with it.
2. **Anchors (`:281`, `:311-332`), C27.**
   - `:281` already reads the innermost entry first, which is C27's order (probe-1 §7).
   - A PHP point with `[function f, …]` already gets `fname` and `fline` from `:312` with no change. Closures and arrow functions are not levels in the engine's output, so they already anchor to their enclosing named function.
   - The new branch belongs beside the Python `<module>` branch at `:329-330`: `elif not fname and <php ext>: fname, fline, scope = "<file>", 1, …`. The C27 name is `<file>`, not `<module>`, and the scope string is not yet decided.
   - Without it, top-level, template and top-level-closure points (`[]`) fall to `:331-332` (`scope "package"`, no function), and `compose.load` drops them at `compose.py:56`.
   - **Gap C27 does not address.** probe-1 §7 says a class-constant initialiser gives `[class K]`. That reaches `:312` as `fname "K"`, `scope "class"`, which compose keeps as a function named `K`. Java rewrites this case to `<type>` (`:338-340`); PHP has no rule yet.
3. **Engine `errors` (C37).** `main()` never reads `data["errors"]`. It reads only `results` (`:264`) and `paths.scanned` (`:256`).
   - The new counter goes into `stats`, which is printed at `:405`.
   - `regress-javascript` reads stats with `tail -1 … | jq` (`Makefile:484`). `regress-php` would read the new counter the same way and print it beside recall.
   - To keep other languages byte-identical, the counter should appear only when it is non-zero, as Counter already does. The exact-stats asserts at `test_feed.py:147` and `:470` depend on this.
   - The per-file key inside each engine error object is not read anywhere in this file. Its shape is unverified here.
4. **Escaping and name cap (C38; js-map C28, C56).**
   - Today `js_name` is applied only inside `js_anchor` (`:233`), so only on lister names, behind the `r["path"].endswith(JS_EXT)` test at `:313`.
   - Java uses `visible()` (`:341`, behind `.endswith(".java")` at `:333`): Cf and Cc only, astral characters not split into UTF-16, no cap.
   - Go and Python names are never escaped (`test_feed.py:371-376`, `:522-529`).
   - For `.php` and `.phtml`, the PHP name comes from the engine (`enc["name"]`, `:312`), not a lister. `js_name` (or a renamed shared function) therefore has to be applied in the PHP branch, behind a new extension tuple. Defining that tuple beside `JS_EXT` keeps `compose.py`'s import pattern.
   - C38's "a name starting with `<` that did not come from C27 is prefixed" has no code today. The `<` names in use are `<module>` (`:231`, `:330`), `<type>` (`:339`) and the lister's `<anonymous>:N`. The prefix string is not named in C38.
   - feed does not escape the `file` field for any language. It only refuses `\t`, `\r` and `\n` (`:266`).
5. **Unchanged but adjacent.**
   - `$F` (`:325`) and package-var (`:327`) are gated on `.go`.
   - The Java scanned loop (`:256`) is gated on `.java`.
   - `function_column` is JS only (`:356`).
   - No PHP edit is needed in any of these.

## Gate 2 §6 line check (repository-structure.md §6, §9)

All of these match HEAD except:
- "JS needs `--anchors` (`:313-323`)": the branch runs to **`:313-324`**. The `js_anchor_mismatch` counter is at `:324`.
- "Java gets a type anchor (`:333-345`)" and §9 item 9 "`:313-345`": the Java block runs to **`:347`**. The `bidi_lines` counter is at `:346-347`.
- "So no `.php` file would be flagged as a test": **imprecise**. The Go fallthrough at `:115` flags any path containing `/testdata/`, `.php` included.
- These are confirmed unchanged: `is_test` `:101-115`, `JS_EXT` `:97`, anchors `:312-332`, Go `:325-328`, `.py` `:329-330`, fallback `:331-332`, `origin` `:385`, scanned loop `:256`.

## Limitations

Manual tier: callers come from text grep, not a call graph. Engine error-object fields were not checked; `../opengrep` was not read. No tests were run.

## SMTC receipt

- `smtc map` / `inspect file` / `analyze architecture`: **refused**. The caller declared SMTC unhealthy and said not to call it, so none ran. Fallback: native `Read`, `grep -n`, `python3 -I` ast, `git diff --stat`. Evidence is manual only, which is why the verdict is FAILED.

---
