# impact: recall, feed, compose (Gate 3)
<!-- sf-impact result, 2026-11-11, HEAD 9708e34, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Verdict: WIDE.** The change reaches past the three files: `compose.py` imports `feed.JS_EXT` and `feed.js_name`, and the Makefile's regress targets and `feasibility-express` run all three tools. Nothing breaks for Go, Python, Java, JavaScript or Express as long as every change is gated on `lang == "php"` or on a PHP-only extension tuple. Five ways to implement the plan would break existing behaviour, and three of them are new findings beyond the repo-view lists: an ungated `[class K]` rewrite (H1), an ungated `errors` counter (H2), and a module-level `lang.php` import in recall (H3). H4 (an ungated overlay refusal) and H5 (`.php` added to `feed.JS_EXT`) complete the list. Tier: **Manual** (SMTC unhealthy). I ran no tests.

HEAD is `9708e34`. `git diff --stat 4fb96b6 9708e34 -- tools/ tests/ Makefile build/` is empty, so every line number in the repo-view files still holds. The brief's line numbers also match HEAD.

### Ways the plan could break other languages (each named in its section)
- **H1 – `[class K]` not gated on PHP.** A Python record has this anchor today: `scan-results/pip.poi.jsonl` holds pip `src/pip/_internal/models/link.py:102` as `function: "LinkHash"`, `scope: "class"` (`builtins.str.format`, propagator). A rewrite keyed on `scope == "class"` would change that record and compose's output for pip. Gate the rule on `.php`/`.phtml`, as Java's rule is gated on `.java` at feed `:333`.
- **H2 – the `errors` counter not gated, or printed at zero.** growthbook's `scan-results/js-map/regress/growthbook/scan.json` holds 2 engine errors: one `PartialParsing` and one `Syntax error`. Every other scan JSON I checked holds 0 (caddy, filebrowser, borg, pip, remoting, stapler, pm2, verdaccio).
  - An ungated counter adds a key to growthbook's `feed.json`. The Makefile reads only `overlay_out_of_scope` and `js_anchor_failure` there (`:484`, `:597`), so the printed regress output would not change.
  - A key printed at zero breaks `test_feed.py:147` and `:470`. `stats["k"] = 0` creates the key in a Counter, so write `if n: stats[k] = n`.
  - Each error object has the keys `code, level, message, path, spans, type`. For `PartialParsing`, `type` is a list, not a string.
- **H3 – a module-level `from lang.php import …` in recall.py.** The module's top-level code runs on every recall run, on `Makefile:573` (`import recall` to read `CLAIMED`) and on `EX_FEAS_C9_PY` (`:533-556`). Every language would then depend on `build/lang/php.py`. Keep the import lazy, as Java does at `:478`/`:596` and JS at `:107`/`:599`.
- **H4 – the overlay-record refusal not gated.** regress-go's +overlay recall (`Makefile:301`) scores records that contain overlay points, with no `--overlay`. caddy alone has 89 of 2,402 records with `origin: overlay`. A refusal for every language would exit 2 on every Go corpus.
- **H5 – `.php`/`.phtml` added to `feed.JS_EXT` instead of a new tuple.** PHP points would then need `--anchors` (`:316-320` exits 2), take the JS test rule, and get `function_column`. compose would inherit the tuple through its import at `:42`. Use a separate PHP tuple.

## tools/recall.py `forms_for(sym, role, lang)` (:103-139)
| Caller / reader | Language | Changed? |
|---|---|---|
| recall.py:617 (`main` scoring loop) | all | No, if the new arm is gated `lang == "php"` before :120 |
| test_recall.py:474, :481-482 (JS), :476 (`"python"`), :477 (`"java"`) | multi | No |
| Indirectly through `main`: test_recall.py:80-110 (Python forms), :138-151 (Go), :241-252 (Java T27), :463-483, :599-611 (JS) | all | No |
| docs/plans/python-map/evidence/probe-6/compare.py:12 (import), **:43** (call with no `lang`, so the cascade) | python | No. Its `ROOT` resolves to the evidence directory, so it does not run from its committed location. Keep the default `lang=None`. |
| feasibility.py:61, :609; remeasure.py:479 | — | Comments or reimplementations only; no import |

A PHP arm keyed on kind alone, not on `lang`, would capture other languages' ids. The PHP-relevant kinds `function`, `method`, `class`, `property` and `variable` are all in the Python surface (2,751, 7,435, 2,723, 840 and 4,563 ids). JS, Java and Go share some of them too.
**breaks: none** (if gated on `lang`).

## tools/recall.py `main()`: the region changes
Callers of `main` (all languages):
- recall.py:704.
- Makefile: regress-go `:300-301` (`grep ^TOTAL`), regress-python `:331`, regress-java `:386` (greps `error-file=`), regress-javascript `:488-489` (greps `error-file`, `refused-read`, `framework`, `claimed`, `c9`), feasibility-express `:601` and `:556` (`recall.main()` in-process); `:573` imports the module only.
- tests/tools/test_recall.py, every class, through a subprocess.
- test_java_map.py:648 (T40, needs a JDK).
- test_regress.py: regress-python and regress-go through `make`; `:137-138` pins `refused-path=4`.
- test_regress_java.py:129-140 (T33), :164-170 (T34).
- test_regress_javascript.py:274-307 (T48), :309-322 (E32), :335-360 (T14b, T60b), :362-368 (T65b, ` error-file=0 semantic-file=2 `), :484 (E48 feasibility).
- probe-6/variant.sh:21 (a Python run; it also does not run from its committed location).
- express-map `probe-map.yaml` is an input map to feasibility-express, not a caller.

| Change | Effect on other languages | Tests that pin today's behaviour and must keep passing |
|---|---|---|
| `php` added to `closed` (:362) | None; Go stays open | test_recall.py:138-151 (Go: `net/http.Get` outside the surface is silent); :128-136, :266-272, :505-511 (exit 3) |
| `COUNTED_PHP` arm (:363) | None, if `COUNTED`, `COUNTED_JAVA` and `COUNTED_JS` stay as they are | Tuple copies: test_recall.py:35-36, :197-198. Categories: :128-136, :153-160, :254-264, :338-347 (T29: Go and Python categories refused on Java), :513-544 (JS_T43, JS_T82 refusing `any`, `dunder`, `erroneous-supertype`; JS_T82b); test_regress.py:138; test_regress_javascript.py:368 |
| `#phpstan` tag (:381-382) | None. The tag stays refused on every other language at :423. It must pass the 4-column, ASCII-digit check at :422-426 (`#phpstan\t<v>\t-\t0`) or be special-cased | Enumerated tags: test_recall.py:112-126 (`#edge`, `weird`), :338-347 (`#spans`, `#shapes`), :349-352 (`#jdk` on Python), :562-568 (`#framework` on Python) |
| CR refusal extended (:392-396) | None; Go and Python keep `newline=None` | :318-336 (Java T28). No test pins Python's or Go's CR handling. |
| `#literal`, `skip_literal`, :673 become `js or php` | None. A `#literal` row stays refused on Go, Python and Java by the tag check. Making the whole :673 suffix `js or php` would print `unresolved 0` on PHP, which affects PHP only | :666-733 (T98b ×4, `; skipped literal N`), E37 :870-889 |
| `#phpstan` binding check, modelled on :475-487 | None, inside an `if php:` block. See H3 | :300-316 (T28), :485-503 (JS_T58), E36 :850-868, test_java_map.py:634-656 |
| Overlay refusal becomes `js or php` (:569-573) | None while it stays gated. See H4 | :639-649 (JS_T95e); regress-go's +overlay line |

**breaks: none** (if gated; see H3, H4).

## tools/recall.py `shown(path)` (:222-235) and `JS_EXT` (:219)
| Caller / reader | Changed? |
|---|---|
| :571 (overlay refusal message, JS-only today) | Only if the path ends in `.php`/`.phtml` |
| :698, :700 (miss and extra listings, all languages) | Only for `.php`/`.phtml` paths. The Go, Python, Java and JS oracles never report such sites. |
| `JS_EXT` is read only at :225 and imported nowhere (feed and compose keep their own) | — |

Pins: test_recall.py:735-748 (JS_T61b, with `a.ts` unescaped), :663 (`miss  a.ts:11`), :720 (`extra a.ts:10`). No test pins a Go, Python or Java listing. Adding `.php` to `JS_EXT` makes its comment ("tools/corpus.py's javascript") wrong; a separate tuple is cleaner.
**breaks: none**.

## tools/feed.py `is_test` (:101-115)
| Caller / reader | Changed? |
|---|---|
| feed.py:358, which writes `where.test` | Only for `.php` (and `.phtml`, if added). Today `.php` falls through to the Go rule and is a test only under `/testdata/`. |
| compose.py:56 (drops test records), recall.py:574 (skips them) | No change for other languages. floor.py reads only file, line and api (:174). |

Pins: test_feed.py:52-59 (Python), :116-122 (Go, including `src/test/x.go` and `pkg/tests/x.go` as False), :212-219 (Java, including `tests/X.java` as False), :416-427 (JS and the "others do not move" table). No test names a `.php` path today. The docstring at :102-105 changes with it.
**breaks: none** (if the branch tests a PHP suffix; see H5).

## tools/feed.py anchor code (:311-347): `<file>` and `[class K]`
| Caller / reader | Changed? |
|---|---|
| `where.function`, `function_line`, `scope`, read by compose.load :56 (drops a falsy `function`), compose.by_function :71 (join key) and compose :244/:253 (output) | For PHP only, if both rules are gated on extension. See H1 for `[class K]`. |
| recall.py | Does not read the anchor fields |
| js-map regress-snapshot.sh:38-55 (sha256 of Go, Python and Java `poi.jsonl` and their compose output) | The existing witness that nothing else moved, for a later run |

Pins: test_feed.py:46-50 (`<module>`), :124-142 (Go `$F`, package-var, `package`), :221-239 (Java `<type>`), :371-376, :454-470 (records byte-identical), :472-486 (`$F` is Go only, with a Python `<module>` and a Java `<type>`).

The `<file>` arm belongs after `.py` (:329-330) and before the fallback at :331. A `.php` point with no context reaches :331 today and gets `scope: package` with no function.
**breaks: none** (if extension-gated; see H1).

## tools/feed.py engine error count from `data["errors"]`
| Caller / reader | Changed? |
|---|---|
| The stats JSON on stderr (:405), read by Makefile :484 and :597 (jq `// 0`); stderr goes to `/dev/null` in regress-go (:298) and to the terminal in Python and Java | The printed regress output does not change. growthbook's stats gain a key if the counter is not gated. See H2. |
| test_feed.py helpers `feed()` :25, `scan()` :573 and inline :261 all write `"errors": []`. `js_engine_scan` passes only `results` (:431). | — |

Tests that pin stats: exact dicts at test_feed.py:147 and :470. Absence asserts at :69, :149, :256, :270, :376, :443, :529 and :568; these break only if the new key reuses one of their names.
**breaks: none** (if absent at zero; ideally counted only for PHP paths).

## tools/feed.py path and name escaping for `.php`/`.phtml` (`JS_EXT` :97, `js_name` :199-215)
| Caller / reader | Changed? |
|---|---|
| feed :106 (`is_test`), :313 (JS branch), :233 (`js_anchor`) | No, with a new tuple. See H5. |
| compose.py:42 imports `JS_EXT` and `js_name`; used at :211 | No, if `JS_EXT` keeps its value |

Today feed escapes no `where.file` for any language; JS paths are escaped at print time in compose and recall. A PHP-only rewrite of `where.file` would stop recall's `#file` join (`recall.py:574`) and the `overlay_file` test (:296) from matching for that file. That affects PHP only, but the JS precedent is to escape at print time.

Pins: test_feed.py:371-376 (Go and Python names unescaped), :522-529 (JS_T39), :531-549 (JS_T61a: cap and surrogate pair).
**breaks: none**.

## tools/compose.py `map_stems` (:166-175, set at :169)
| Caller / reader | Changed? |
|---|---|
| `by_origin` :180, under `--by-origin` only: Makefile :509-510 (regress-javascript) | No. No rule id starts with `poi-php-`: every generated id is `poi-<lang or JS stem>-` (`build/generate.py:75-84`; checked on every `rules/*` directory). Buckets print only when counted (:189). |
| test_regress_javascript.py:126-127 (recipe text), :320-322 | No |

Pin: test_feed.py:659-706 (E49, exact stdout).
**breaks: none**.

## tools/compose.py `shown()` (:208-211)
| Caller / reader | Changed? |
|---|---|
| compose :243 (`--json`) and :253 (text listing). Makefile :304-305, :334, :392, :501-502; regress-snapshot.sh:49 (compose hash); probe-6/variant.sh:22 | Only records whose file ends in `.php`/`.phtml` |

Pins: test_feed.py:612-625 (Go lines byte for byte), :627-641 (JS_T61b, with the Go name unescaped), :643-657, :206-210 with :237 and :285 (Java compose output), test_regress_java.py:140, test_regress_javascript.py:300-301.
**breaks: none**.

### Repo-view claims checked at HEAD
All hold. Corrections and additions:
- `forms_for`'s call in compare.py is at **:43**; :12 is the import.
- test_feed.py has more absence asserts than the listed :69, :149, :270, :568: also **:256, :376, :443, :529**.
- New in this report: H1 (the live pip record), H2 (the growthbook errors and their field shape), H3, H4 (89 caddy overlay records) and H5, plus the regress-snapshot.sh witness.
- Adjacent, outside the scoped symbols and not checked: `GO_RULES = rules/* minus JS` (Makefile:258), so a future `rules/php/` would be scanned by regress-go.

SMTC receipt: every SMTC leg (search symbol, callers, review blast-radius, review impact) was **not run (caller: SMTC unhealthy)**. Fallback: native Read, `grep -rn`, `sed -n` and `python3 -I`, reading the committed `scan-results/` JSONs. No leg ran, so no fidelity or truncation applies.

Limitations: Manual tier only. Callers were found by text search, which proves no call graph or reachability. No tests or make targets were run, so the pass state of the pinned tests is not known. Engine error fields were read from one existing growthbook scan, not from `../opengrep`. The evidence scripts' path resolution was judged by reading them, not by running them.
