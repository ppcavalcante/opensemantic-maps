# repo-view: tools/recall.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Verdict:** FAILED for SMTC: the core `smtc map`/`context from-files` leg was not run, because the packet's verdict is that SMTC is unhealthy. Everything below is manual-tier evidence read at HEAD `4fb96b6` (branch `php-map`) with `Read`, `grep`, `sed` and `python3 -I` ast. I ran no tests.

File: `<repo>/tools/recall.py` (704 lines).

## Declarations

| Declaration | Lines | Purpose | Callers (file:line) |
|---|---|---|---|
| module docstring | 2-64 | Usage, the forms rule, `skip_literal`, the JS multi-map and Express rules | — |
| imports, `ROOT`, `sys.path` | 65-69 | `labels_of, load_map, load_surface, name_groups` from `build/common.py`; `PY_WRITE_ROLES` from `lang.python` | — |
| `COUNTED` | 73-74 | Go/Python `#count` categories, in TOTAL order | :363 |
| `COUNTED_JAVA` | 76-77 | Java `#count` categories | :363 |
| `JAVA_WRITE_ROLES` | 78 | Java roles whose fields also want `write` | :118 |
| `COUNTED_JS` | 80-82 | JS categories, including the `error-file`/`semantic-file` split and `fact-name-skipped` | :363 |
| `COUNTED_EXPRESS` | 85-86 | Express categories, accepted from every JS TSV | :368, :370 |
| `SHAPES` | 90-91 | The closed set of Express `shape=` tags | :92, :216, :419, :690 |
| `CLAIMED` | 92 | The first 5 shapes (claimed map-alone) | :331, :660; Makefile:573 |
| `C9_ROWS`, `C9_SHA256` | 95-96 | The pinned C9 row count and file hash | :542-546 |
| `JS_KIND_FORMS` | 99-100 | JS kind → oracle forms | :109 |
| `forms_for(sym, role, lang)` | 103-139 | The oracle forms one entry label is scored on: JS branch 104-110, Java 111-119, then the Go/Python cascade 120-139 | :617; tests/tools/test_recall.py:474, :476, :477, :481, :482; docs/plans/python-map/evidence/probe-6/compare.py:12 |
| `js_hierarchy(surface)` | 142-156 | JS `bases=` closure of an id, used for hierarchy credit | :319, :600 |
| `owner_member(api)` | 159-165 | Splits a JS id into (owner, member), aware of `.event:` | :179 |
| `inherited_rows(surface, base)` | 168-187 | Express inherited row → its Node parent id | :529 |
| `one_to_one(sites, points, covers)` | 190-206 | Bipartite matching, so one point credits at most one site | :327, :642; Makefile:536, :543, :547 (spied by `EX_FEAS_C9_PY`) |
| `covers(p, s)` | 209-211 | Line-span cover test | :323, :327, :642 |
| `shape_rank(a, b)` | 214-216 | Picks the claimed-first tag of two | :438, :445 |
| `JS_EXT` | 219 | JS/TS extensions whose paths get escaped | :225 |
| `shown(path)` | 222-235 | Escapes Cc/Cf/Cs/Zl/Zp in JS paths for listings | :571, :698, :700 |
| `overlay_tsv_sha256(path)` | 238-248 | Reads an overlay's `# tsv-sha256:` header | :347 |
| `surface_binding(path)` | 251-263 | A JS surface's `# node-runtime:`/`# typings:` headers as the expected `#node`/`#typings` lines | :492 |
| `express_typings(path)` | 266-276 | `# typings: express<N>` headers | :500 |
| `surface_base(path)` | 279-289 | The surface a `# base:` header names | :296, :306, :492, :528, :692 |
| `other_js_surfaces(map_path, doc)` | 292-310 | Ids of the other JS surfaces | :367 |
| `c9_line(...)` | 313-332 | The `--c9` line | :692; Makefile:536, :555 (wrapped) |
| `main()` | 335-700 | Argument parsing, oracle read, binding checks, scoring, printing | :704; Makefile:300-301 (regress-go), :331 (regress-python), :386 (regress-java), :488-489 (regress-javascript), :601 and :556 (feasibility-express, in-process); tests/tools/test_recall.py via `RECALL` (:10); tests/tools/test_java_map.py:648 |
| `__main__` guard | 703-704 | Runs `main()` | — |

## Regions inside `main()` (the PHP change targets)

Each region is listed with the 02-architecture rows that drive it. "Change" marks something the PHP branch must edit; "reuse" marks something that already works for `lang: php`.

| Lines | Region today | PHP change (rows) |
|---|---|---|
| 359-363 | `lang`, `java`, `js`, `closed = lang in ("python","java","javascript")`, `categories = COUNTED_JAVA if java else COUNTED_JS if js else COUNTED` | **Change.** Add `php = lang == "php"`. Add `"php"` to `closed` (C25: an id in no surface exits 3). Add a `COUNTED_PHP` arm to `categories`. |
| 368 | `accepted = categories + COUNTED_EXPRESS if js else categories` | Reuse: PHP takes `categories`. |
| 381-382 | `tags` per language; the default is `("#file","#count")` | **Change.** Add a PHP tuple with `#phpstan` (C25). `#literal` is handled before this check (399-414), and `#fact`/`#call` are skipped at 397-398. |
| 392-396 | Untranslated newlines and CR refusal, for `java or js` only | **Change.** Add `php`: C36's TSV writer refuses CR, and `#phpstan` must compare byte for byte, as `#jdk` and `#node` do. |
| 397-398 | `#call`/`#fact` skipped | Reuse: PHP `#fact` lines need no recall change (C26). |
| 399-414 | `#literal` parse, `if js` only: 5 columns, a surface id, one mark per (id, file, line) | **Change** (C42). The guard becomes `js or php`. `other` is the empty set for PHP, so line 406 is a no-op. |
| 416-421 | `shape=` fifth column | JS only. No change. |
| 422-426 | 4 columns, ASCII-digit line, a known tag, `#count` category in `accepted` | **Format decision (C25).** C25 writes `#phpstan <phar sha256> <stubs commit>`. This check needs 4 tab columns with a digit 4th, as in `#jdk\t<fp>\t-\t0` and `#node\t<v>\t-\t0`. Gate 3 must fix the line as `#phpstan\t<sha256> <commit>\t-\t0` (or similar), or special-case it. C25 also says "a first line": recall checks the exact count of `#jdk`/`#node` lines but not their position. |
| 428-451 | JS per-map own/other/inherited bookkeeping | JS only. |
| 452-474 | Dispatch: `#file`, `#count`, `#jdk`, `#node`/`#typings`, `#unresolved`, `#framework`; `closed and sym not in surface` → `counted["not-in-surface"]` (468-472) | **Change.** Collect `#phpstan` lines as `#jdk` is collected (457-458). With `php` in `closed`, an id outside the surface is counted at 472 (the non-JS arm) and fails at 507-512 without further change. |
| 475-487 / 488-496 | Java `#jdk` check (exit 4) and JS `#node`/`#typings` check (exit 4) | **Change** (C25, C21). A new PHP block on this model compares the `#phpstan` line with the surface's `# phpstan-stubs:` header, through a new helper modelled on `surface_binding` (251-263). Open: C25 checks the phar sha256 and the stubs commit, so the surface header must record both values; 02-architecture names the header but not its fields. |
| 507-512 | `not-in-surface` > 0 → exit 3 with the counts line | Reuse. |
| 555-561 | `--scan` unread files | Reuse. |
| 569-573 | `origin: overlay` records refused without `--overlay`, for `js` only | **Parity gap.** C26 reuses `--overlay` unchanged. The sha check at 346-352 is generic, but this refusal (TJS29) applies to JS only. A guard of `js or php` is recommended; no row names it. |
| 586 | `alias` from `common.name_groups` | **Dependency.** `name_groups` reads `NAME_KINDS[doc["lang"]]` (build/common.py:228) when an entry has `via: import`. That raises KeyError until C29 adds `php` to `NAME_KINDS` (common.py:30-32). |
| 587-608 | Hierarchy credit, keyed by role and facet, `if java or js`, through `lang.java.Index.hierarchy` / `js_hierarchy` and `MEMBER_KINDS` | **Gate 3 decision** (C44). C44 makes the oracle spell a member reached through a project subclass with the declaring surface class's id, and makes typed forms branch over `bases=` subclasses. Credit across rows is still needed if the PHP surface holds one member on several classes, which happens when the stubs redeclare an override. Joining needs a `lang.php` `MEMBER_KINDS` and a `bases=` hierarchy. |
| 615 | `skip = set(ent.get("skip_literal", ())) if js else set()` | **Change** (C42): `js or php`. |
| 620-626 | Literal-site removal over `forms & {"call","new"}` | **Constraint** (C42). The form the oracle prints for `include`/`require` constructs must be in `{"call","new"}`, or this filter must widen. |
| 630-631 | Function values: `ref`/`value` sites of `func`/`method`/`function` kinds, counted apart | Reuse. A PHP `ref` on a function or method, such as a first-class callable if the oracle prints one, lands in `fnval`. |
| 632 | `akey` includes facet for `java or js` | Decide with 587-608. |
| 673 | TOTAL suffix `; unresolved …; skipped literal N` for `js` only | **Change** (C42). PHP prints `skipped literal N`; `unresolved` is JS's. |
| 507, 674 | `counts` suffix from `categories` | Reuse once `COUNTED_PHP` exists. Makefile greps `error-file=` from TOTAL to fail the regress (Java precedent: Makefile:388-389). |

## `COUNTED*` for PHP (C34, C36, C37, C44, C45, C47)

The 02-architecture Fit row for `tools/recall.py` lists: `shadowed`, `runtime-reflection` (C34), `fact-name-skipped` (C36), `overrides-builtin` (C44), `stream-wider` (C45), `not-kept-extension`, `removed-at-phpversion` (C47 (3)), `error-file`, `internal-error` (C37, C47 (2)).

The row leaves out two categories every existing tuple holds:
- `not-in-surface`: printed in the exit-3 counts line;
- `refused-path`: corpus.py appends `#count\trefused-path\t-\t<n>` (tools/corpus.py:296-297), and the Makefile concatenates it (Makefile:326, :381).

C47 (2) reports PHPStan rule errors "as a count" but names no category. Gate 3 should name it, or state that it stays outside the TSV.

## `forms_for` (C25: the `construct`, `stream` and `variable` kinds)

With no `php` branch, the cascade at 120-139 gives:

| PHP kind (C22) | Forms today |
|---|---|
| `function`, `class` | `{call}` (the 125-126 arm). `new` must be printed as `call`, as C25 says. |
| `method` | `{call}` (120) |
| `property` | `{ref}`, plus `write` in config/sink (`PY_WRITE_ROLES`) |
| `variable` | `{ref, call}`, plus `write` in config/sink. C41 excludes superglobal writes on both sides, so `call` and `write` are inert, and a php branch should say `{ref}`. |
| `interface`, `trait`, `enum`, `construct`, `stream` | `{call}` (the final return; PHP details hold `bases=`/`returns=`/`type=`/`path=` and never start with `struct`/`func(`) |

C25 asks for a `php` branch inserted before line 120. The form names for construct and stream sites are not fixed by C25, C41 or C45, which list only `call`/`ref`/`write`. Gate 3 must name them, and C42 constrains the `include`/`require` form (see 620-626).

## Other notes

- `shown()` (222-235) escapes only `JS_EXT` paths. C38 names `feed.py` and `compose.py` for `.php`/`.phtml` escaping, not recall's miss listings (697-700). Whether `JS_EXT` gains `.php` and `.phtml` is open.
- Stream ids such as `stream.php://input`, and `stream.compress.zlib://`, which holds a dot, pass the tab-split parse and the `covers` logic unchanged.

## Gate 2 grounding (evidence/repository-structure.md §4) against HEAD

Every §4 citation was checked. These moved or were imprecise:

| §4 cites | HEAD | What |
|---|---|---|
| `recall.py:505-511` | `:507-512` | not-in-surface exit 3 |
| `recall.py:556-563` | `:555-561` | `--scan` read set |
| `recall.py:588-608` | `:587-608` | hierarchy credit (`if java or js` at 587) |
| `overlay_tsv_sha256 :238-249` | `:238-248` | helper |
| overlay_javascript `:1-54` | `:2-55` | docstring |

These hold: recall `:359-363`, `:362`, `:73-74`, `:381-382`, `:397-398`, `:416-426`, `:422-426`, `:392-396`, `:424`, `:468-474`, `:120-139`, `:69`, `:630-631`, `:452-453`, `:574`, `:576-577`, `:343-352`, `:586-635`, `:103-139`; C42's `:399-414`; C47's `:80`. Also: feed.py `:293-295`, `:296-300`, `:385`, `:395-399`; Makefile `:295`, `:308-335`, `:326`, `:354-393`, `:381`, `:386`, `:471-476`; corpus.py `:296-297`; overlay.py `:33`, `:36-45`, `:48-61`, `:76-90`, `:109`, `:124`; overlay_javascript `:58-61`, `:75-97`, `:100-110`, `:245`; oracle/go/main.go `:10-30`, `:347`, `:387`, `:425`, `:540`.

**Tier:** manual. **Limitations:** callers were found by text search, which locates candidates but does not prove them; no tests were run.

**SMTC receipt:** `smtc map` / `smtc context from-files` — not run (caller-supplied verdict: SMTC unhealthy; packet forbids smtc); fallback was native `Read`/`grep`/`sed`/`python3 -I` ast; no SMTC leg ran.
