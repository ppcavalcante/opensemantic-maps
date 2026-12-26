# Gate 3 impact (2026-10-08)

sf-impact on the shared symbols the JavaScript/TypeScript map changes. Manual tier. Saved verbatim by the main agent.

**WIDE** (Manual tier). Most of the nine changes are safe if each new branch is gated on `javascript`. But two places in the Makefile would move Go and Java outputs as soon as `maps/javascript.yaml` and `rules/javascript/` exist, even if the shared Python code is perfect. And Go/Python composition output has no byte-level guard at all.

The SMTC graph legs failed on the known Java fixture, so every caller below comes from reading the files, not from a call graph.

## 1. `build/generate.py` — the `languages` value (`:122`)
- **Callers and readers:**
  - `build()` at `generate.py:81-133` writes the value and `check()` at `:205-227` byte-compares the output; `make drift` runs it at `Makefile:57-58`.
  - The output is dumped by `_Dumper` at `:25-30`, whose `ignore_aliases` returns True, so a shared list object cannot turn into YAML anchors.
  - Parallel site that is not shared: `build/overlay.py:136` writes `"languages": [doc["lang"]]` for Go overlays.
  - `tests/tools/test_generate_java.py:109` builds its own rules and does not read this value.
- **Break paths:**
  - Reading a required `lg.LANGUAGES` without a `getattr(lg, "LANGUAGES", [lang])` default raises AttributeError in `lang.go`, `lang.python` and `lang.java`.
  - A tuple value fails too: PyYAML's SafeDumper cannot represent tuples.
  - Any default other than exactly `[lang]` changes every rule file.
  - The class-to-subtype expansion (C34 (3)) goes into the same loop at `:99-125`, and anything ungated there changes Go/Python/Java rules.
- **Guard:** `make check` drift catches all of these loudly, because it byte-compares `rules/*` and `tests/*/generated`.

## 2. `build/common.py` — `vkey` (`:57-67`) and `NAME_KINDS` (`:30-31`)
- **`vkey` callers:**
  - Its only code caller is `excluded_by` at `common.py:164`.
  - `excluded_by` is called by `build/coverage.py:30` (`coverage.py --check` in `Makefile:59`) and by `tests/tools/test_lang_java.py:134`.
  - Tests: `tests/tools/test_common.py:70-82`.
  - `build/surface_go.py:32` defines a separate `vkey`; it is not a caller.
- **`vkey` break path:** only an edit to an existing pattern breaks anything. The `v` pattern has no `$` anchor, so a new tag must not start with `v`; `node\d+` is safe. Comparing a node version with another format raises "different version formats", so that failure is loud.
- **`vkey` guard:** `test_common` and coverage drift.
- **`NAME_KINDS` readers:**
  - Its only reader is `name_groups` at `common.py:182`.
  - `name_groups` is called by `generate.py:97`, `overlay.py:104` and `recall.py:159,163`.
  - Tests: `test_common.py:86` (pins only the Java tuple) and `:127`.
- **`NAME_KINDS` break path:** none if you only add a key. Editing the go, python or java tuples changes name groups and therefore rules.
- **`NAME_KINDS` guard:** drift. `test_common:86` covers Java only.

## 3. `schema/map.schema.json` — the `lang` enum (`:14-20`) and the `allOf` if-branches
- **Readers:** `build/validate.py:14,23`, and `tests/tools/test_validate.py:62-83` (Python and Go constraints, and "every Go map still validates").
- **Break path:**
  - No branch has an `else`, so a new `javascript` if-branch cannot apply to existing maps.
  - The risk is loosening shared `$defs` instead: the `via` enum, `kinds`, `differs`, or the Go/Python `not required differs`. Existing maps would keep validating, so nothing fails.
- **Guard:** `make validate` and `test_validate` catch tightening. Loosening is unguarded: only the negative tests at `:66` and `:73` would notice, and only for what they assert.

## 4. `build/validate.py` — a JS-only subclass-label check
- **Callers:** `Makefile:51` (`validate`, which `generate` depends on), and `test_validate.py` (including the Java T24 tests at `:117-148`).
- **Break path:** putting the check in the shared entry loop at `:37-60` runs it on Go, Python and Java maps, and for Java it overlaps C27(2) `differs`. The safe place is the per-language hook at `:61-63` (`check_entries`, the Java precedent), as `lang/javascript.check_entries`.
- **Guard:** if the check fires on old maps, `make validate` fails loudly. If it is mis-scoped and never fires, nothing catches it.

## 5. `tools/feed.py` — `is_test` (`:91-101`), the anchor fallback (`:218-227`), and records (`:248-260`)
- **Readers:**
  - `recall.py:150-152` (`test`, `file`) and `compose.py:44,54`.
  - Tests: `test_feed.py:44` (Python test flag), `:108-114` (Go test flag), `:116-133` (Go anchors, including `("main.go", None, None, "package")`), `:136` ("go stats hold no java counters"), `:204` (Java test flag), `:363` ("go and python names are not escaped").
- **Break paths:**
  - **Column field:** adding `"column": null` to every record changes the bytes of every Go/Python/Java `poi.jsonl`, and nothing byte-compares that file. The column must be added for `.js/.ts` records only.
  - **Anchor fallback:** changing the generic `elif not fname: scope = "package"` instead of adding a `.js/.ts` branch would give Go package-level points a function name. They would then enter `compose` (which today drops them at `:44`).
  - **Stats:** anchor-mismatch counters added to stats unconditionally break `:136`.
  - **Escaping:** applying C28 escaping to all languages breaks `:363`.
  - **`.js` test flag:** `.js` files currently fall through to the Go rule. Adding a JS branch does not affect `.go/.py/.java`, but it does matter for item 9's Go scan.
- **Guard:** `test_feed` (`make check` unit). The column/bytes change is unguarded.

## 6. `tools/recall.py` — `forms_for` (`:43-72`), `closed` (`:89`), `COUNTED`/`COUNTED_JAVA` (`:35-40`), hierarchy groups (`:159-170`)
- **Callers:**
  - `forms_for` is called in `main` at about `:184`.
  - Makefile: `:199-200` (Go), `:230` (Python), `:285` (Java).
  - `test_recall.py`: T25, T27-T29, and lines `:197` and `:256`.
- **Break paths:**
  - **`forms_for`:** after the Java branch, the Go/Python cascade is not gated on `lang`. A JS branch keyed on kinds ("function", "class", "method", "property") instead of `lang == "javascript"` would capture Python and Go symbols.
  - **Categories:** `categories = COUNTED_JAVA if java else COUNTED` must not quietly send JS into `COUNTED`. That is a JS correctness issue, not a break for the old maps.
  - **Hierarchy groups:** extending the non-Java `alias` built at `:159` for all languages changes Go and Python recall.
- **Guard:** the `make regress` TOTAL lines (recall and precision against `docs/BASELINES.md`) and `test_recall`.

## 7. `tools/compose.py` — the join key and output escaping
- **Readers:**
  - `by_function` at `:50-55`.
  - `by_pos` at `:117` unpacks a 3-tuple key; `key[::2]` is used at `:123`.
  - `main` sorts at `:166` and unpacks `for (f, fn, ln), rs` at `:168` and `:174`.
  - Tests: `test_feed.py:198-229,277`.
  - Callers: `Makefile:203-204` (Go) and `:233` (Python), both sending stdout to `/dev/null`; `:291` (Java, printed).
- **Break paths:**
  - A 4-tuple key for JS records makes a file holding both 3-tuple and 4-tuple keys raise ValueError at `:117/:168/:174`. Item 9 shows Go corpora will hold JS records, so this crash would show up in regress-go.
  - Escaping applied to all output changes Go/Python paths or names that contain controls.
- **Guard:** only the exit status ("compose failed") and the stderr "N functions" count. **Go and Python compose stdout is discarded in regress, so its byte-identity is unguarded.** The `docs/BASELINES.md` source-sink counts are checked by hand.

## 8. `tools/corpus.py` — `LANGS` (`:23`), `EXT` (`:24`), `extension`/`files` (`:121-167`), the error message (`:234`)
- **Callers:**
  - `Makefile:181` (`CORPUS` verify/files for Python and Java), `tools/fetch-corpus.sh:8`, `tools/oracle/java/deps/make-lock.sh:43`.
  - `test_corpus.py`: T20, `:234` ("no in-scope .py files"), and T32 at `:238-256`, which asserts "no in-scope .java files" and the "exactly one of python or java" refusal for `["go"]` and `["python","java"]`.
- **Break paths:**
  - A tuple of extensions gets formatted into the `:234` message and the `extension()` error.
  - Generalising `extension()` so a Go corpus gets an extension breaks `:254-256`.
  - The `files` output stays sorted, so its order cannot change.
- **Guard:** `test_corpus`, and the Python/Java regress file lists (oracle and scan scope).

## 9. `Makefile`
These are the reasons for WIDE:
- **The Java map selector also selects the JS map.**
  - `JAVA_MAPS := $(shell grep -l '^lang: java' $(MAPS))` at `:23` matches `lang: javascript`; I confirmed it with `grep -c` on that line.
  - `regress-java` (`:284-285`) would then run `recall.py` with the JS map against the Java oracle, which fails as "recall failed".
  - `test_regress_java.py:118,257` overrides `JAVA_MAPS`, so no unit test sees this.
  - **Fix:** `'^lang: java$'`.
- **`java-test` would pick up JS tests.** Its pattern `'test_*java*.py'` (`:123`) matches any `test_*javascript*.py`, so JS tests would run under `JAVA_REQUIRED=1`.
- **regress-go would run JS rules on Go corpora.**
  - regress-go scans the whole `rules` tree (`:193`: `tools/scan.sh … rules <overlay>`), so `rules/javascript` would run on the Go corpora.
  - Those corpora hold JS/TS files (find, excluding `node_modules`): caddy 1, filebrowser 49, gotify 73, memos 653, shiori 50.
  - JS points would enter the Go `poi.jsonl` files. Recall would not change, because `recall.py:150` keeps only files the Go oracle checked.
  - The compose function counts, scan time, and item 7's mixed-key crash would all move.
  - **Fix:** list the Go rule directories (`rules/go`, `rules/go-ext-*`).
- **`regress` (`:183`):** appending `regress-javascript` is safe if the pm2/verdaccio scratch names don't collide in `scan-results/`.
- **`check` (`:42`):** `tools/test-rules.sh` loops over all `rules/*/*.yaml`, so the JS rule tests join automatically. That adds to the `make check` runtime, which slice 20 measured at 3,808 s (Known limits Java (l)).

**Highest-risk dependents:**
1. regress-java, through the `JAVA_MAPS` selector.
2. The regress-go Go corpora scan, through the whole-`rules` scan.
3. regress-go, through the compose key unpacking.
4. `java-test`, through the `test_*java*.py` pattern.
5. Every Go/Python/Java `poi.jsonl`, through a column field added to all records.

Nothing else was omitted.

## Limitations
- **Tier:** everything above is Manual. The graph legs failed: `callers` returned `analysis_failed` on `tests/java/oracle/shapes/c22-unicode-escape.java`, and `review blast-radius` hit the 100 s daemon timeout. So there are no transitive or module counts, and caller lists come from greps over `build/`, `tools/`, `tests/tools/` and `Makefile`; a dynamic caller can be missed. Only `vkey`, `forms_for` and `is_test` were resolved through SMTC symbol search.
- **`review impact` was not run:** it needs the same whole-workspace analysis.
- **Out of scope:** the generate.py class-to-subtype expansion (Fit row, C34 (3)) is not one of the nine; I only flagged it in item 1.
- **Not inspected:** `docs/plans/java-map/evidence/impact-3.md` was read only for its `test-rules`/regress lines.
- **Next step for graph tiering:** `proposedNext: sf-smtc-doctor capability`, with failing argv `smtc callers --root <repo> --name vkey --limit 5 --format json --max-tokens 2048 --session-id sf-change-impact-2026-10-08`.

## SMTC receipt
| # | Operation | Argv (redacted) | Status | Outer / inner | Fidelity / truncation | Interpretation |
|---|---|---|---|---|---|---|
| 1 | search symbol | `--name-pattern 'vkey'` | run | ok / – | enumeration incomplete (parse_loss, 7 error nodes) | `build/common.py` 0-based 56-66; a separate `surface_go.py` `vkey` |
| 2 | search symbol | `--name-pattern 'forms_for'` | run | ok / – | same | `tools/recall.py` 0-based 42-71 |
| 3 | search symbol | `--name-pattern 'is_test'` | run | ok / – | same | `tools/feed.py` 0-based 90-100 |
| 4 | callers | `--name build.common.vkey` | refused | false / invalid_args | – | qualified name not resolvable |
| 5 | callers | `--name vkey` | refused | false / analysis_failed | c22-unicode-escape.java parse | graph unavailable |
| 6 | review blast-radius | `--symbol build.common.vkey --reverse --include-resolution` | refused | false / timeout | – | graph unavailable |
| 7 | file grep | `--pattern '\bvkey\('` | run | ok / – | max_results_hit, truncated | test callers found; mostly docs noise |
| 8 | file grep | `--pattern 'NAME_KINDS'` | run | ok / – | oversized ref, not opened | superseded by the manual reads |

Fallback, as the packet allows: native `grep`, `sed` and `find` over `build/`, `tools/`, `tests/tools/`, `Makefile`, `schema/` and `corpus/`.
