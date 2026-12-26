# repo-view: Makefile (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used, and no make target was run. The file is 462 lines.

## Variables

| Var | Line | Value / purpose | Read by |
|---|---|---|---|
| `PY` | 22 | `.venv/bin/python` | most recipes |
| **`MAPS`** | **23** | `$(wildcard maps/*.yaml)`, i.e. **every map** | 25-28, 57, 60, 64 (drift: coverage `--check` per map), 94 (generate: coverage per map) |
| `GO_MAPS` / `PY_MAPS` / `JAVA_MAPS` | 25-27 | `grep -l '^lang: <x>'` over MAPS | 276, 280; 311; 338, 366 |
| **`JS_MAPS`** | **28** | `grep -l '^lang: javascript$$'` over MAPS. **A `maps/javascript-ext-express.yaml` with `lang: javascript` joins automatically** | 403 (non-empty check), 429 (overlay loop), 442 (recall loop) |
| `SCRATCH` | 29 | `scan-results` | — |
| `JAVA_HOME`, `JAVA_FINGERPRINT`, `JAVA_SURFACE`, `JAVA_DEPS`, `JAVA_LOCKS` | 33, 37, 38, 42, 43 | Java pins | Java targets |
| `ORACLE_PY`, `ORACLE_REQ` | 80-81 | the Python oracle venv | 83-90, 108-109, 304 |
| `PY_SURFACE` | 105 | Python surface file | 109-111 |
| `JAVA_TEST_MODULES` | 128 | Java test modules by name | 131; tests/tools/test_regress_javascript.py:68-81 (T47 parses the `java-test` dry run) |
| `NODE_BIN` | 154 | `/opt/homebrew/Cellar/node/26.7.0/bin` (a literal; `sed`-readable, C90 (8)) | 163-170, 413-414; make-lock.py:395 (`makefile_value`) |
| `NPM_VERSION` | 157 | `11.19.0` | 166; make-lock.py:366 |
| `JS_TOOL` | 158 | `tools/oracle/javascript` | 168, 215, 414, 422, 426 |
| `JS_TEST_MODULES` | 176 | the 9 JS test modules (includes `test_regress_javascript`, `test_overlay_javascript`, `test_crosscheck_javascript`) | 182-183 |
| `JS_SHARED_TESTS` | 177 | `test_recall test_floor test_feed test_corpus test_validate test_common` | 184 |
| `JS_DEPS`, `JS_LOCKS` | 195-196 | `.js-deps`, `tools/oracle/javascript/deps` | 199-203, 408-410, 420-423; overridden by test_regress_javascript.py:172-173 |
| `JS_SURFACE` | 212 | `coverage/javascript-api-surface.txt` (the **Node** surface) | 215-216, **422** (oracle `--surface`), **431** (overlay `--surface`, for every JS map) |
| `GO_CORPORA` | 239 | `caddy filebrowser gotify memos shiori` | 270, 273 |
| **`GO_RULES`** | **242** | `$(filter-out rules/javascript,$(wildcard rules/*))`. **Only `rules/javascript` is excluded, so a new `rules/javascript-ext-express` would be scanned on Go corpora** | 277; tests/tools/test_regress_javascript.py:58-66 (T47 asserts the set equals all `RULE_DIRS` but `javascript`) |
| `ORACLE_EXT` | 244 | Go oracle's extra module prefixes (the go-ext maps) | 275 |
| `CORPUS_YAML`, `CORPUS_DIR` | 253-254 | `corpus.yaml`, `corpus` | 263, 270, 405, 422-430, 435, 439, 452; overridden by test_regress_javascript.py:171-172 |
| `PY_CORPORA` | 255 | `pip borg` | 298 |
| `ORACLE_PIP`, `FREEZE` | 256-257 | Python regress freeze trap | 293-296 |
| **ORACLE limits** | **258-261** | `FILES_SECONDS ?= 120`, **`ORACLE_SECONDS ?= 1800`**, `SCAN_SECONDS ?= 1800`, `LIMIT_MEM_MB ?= 8192` (all `?=`, so they can be overridden) | FILES 301, 350, 408-420, 439-453; ORACLE 304, 355, **413 (jsmap() wrapper: oracle and anchors)**, **430 (overlay builder)**; SCAN 308, 363, 435; overridden by test_regress_javascript.py:225 (`ORACLE_SECONDS=0.05`), test_regress.py:183, test_regress_java.py:190 |
| `LIMIT` | 262 | `$(PY) tools/limit.py --mem-mb $(LIMIT_MEM_MB)` | every regress step |
| `CORPUS` | 263 | `$(PY) tools/corpus.py --config … --corpus-dir …` | 300-301, 349-350, 418-419 |
| `JAVA_CORPORA`, `JAVA_KEYS`, `JAVA_EXPORTS` | 331-333 | Java regress | 339, 346, 356, 372 |
| **`JS_CORPORA`** | **393** | `pm2 verdaccio`: **one list for every JS map** (no per-map list) | 404, 405, 415; overridden by test_regress_javascript.py:172 |
| **`JS_RULES`** | **394** | `rules/javascript` **only** | 435 (scan) |
| `JS_PATHS` | 395 | `tools/oracle/javascript/paths` (per-corpus `--paths` JSON if present) | 421 |
| `JS_SCRATCH` | 396 | `scan-results/js-map/regress` | 406, 417; overridden by test_regress_javascript.py:173 |
| `JS_FLOOR_EXT`, `JS_FLOOR_MARKER` | 397-398 | floor flags | 452-453 |

## Targets

| Target | Lines | Purpose |
|---|---|---|
| `.PHONY` | 45 | — |
| `check` | 47 | validate, then drift, unit and test |
| `venv`, `$(PY)` | 49-53 | `.venv` from requirements.txt |
| `validate` | 55-57 | `build/validate.py`; `fmt_map.py --check $(MAPS)` |
| `fmt` | 59-60 | `fmt_map.py $(MAPS)` |
| `drift` | 62-64 | `generate.py --check`; `coverage.py $$m --check` for each MAPS |
| `unit` | 68-69 | `unittest discover tests/tools` |
| `test` | 71-72 | `tools/test-rules.sh` |
| `oracle-venv`, `oracle-test` | 83-86, 88-90 | Python oracle env and tests |
| `generate` | 92-94 | `generate.py`; `coverage.py` for each MAPS |
| `surface` | 96-98 | Go stdlib surface |
| `surface-python` | 107-111 | Python surface |
| `surface-java`, `java-fingerprint` | 118-119, 122-123 | Java surface |
| `java-test` | 130-132 | Java tests by name |
| `java-deps` | 139-145 | Java jars |
| `js-tool` | 160-170 | `npm ci --ignore-scripts` of the tool package (pinned node/npm, `env -i`) |
| `js-test` | 179-184 | the JS tests (`JS_REQUIRED=1`) |
| `js-deps` | 198-204 | **hard-coded `for c in pm2 verdaccio`** (199), not `$(JS_CORPORA)`: `check-lock`, `fetch`, `verify` |
| `surface-javascript` | 214-216 | `build/surface_javascript.py --tool … --node … --out $(JS_SURFACE) [--keep]`, the Node surface only |
| `surface-ext` | 219-225 | the Go third-party surfaces from `coverage/go-ext.yaml` (the model for a framework surface target) |
| `regress` | 265 | `regress-go regress-python regress-java regress-javascript` |
| `regress-go` | 267-287 | per corpus: oracle, `overlay.py … $(GO_MAPS)`, `scan.sh … $(GO_RULES) overlay`, feed, and recall per GO_MAP two ways. **A map with `sites 0,` is skipped silently (283)** |
| `regress-python` | 289-316 | — |
| `clean` | 318-319 | — |
| `regress-java` | 335-374 | — |
| **`regress-javascript`** | **400-462** | the loop, detailed below |

## `regress-javascript` loop (400-462)

1. Guards (403-405): JS_MAPS is non-empty, JS_CORPORA is non-empty, and each `corpus/$c` exists.
2. The digest trap on `$(JS_DEPS)` runs before the loop (408) and on EXIT (409-412).
3. `jsmap()` (413-414) is a wrapper: `env -i … $(LIMIT) --seconds $(ORACLE_SECONDS) -- node --max-old-space-size=4096 --stack-size=4000 jsmap.js`.
4. `for c in $(JS_CORPORA)` (415), for each corpus:
   - 417: a fresh `$d`.
   - 418: `corpus verify`.
   - 419: `corpus files`.
   - 420: `jsdeps verify`.
   - 421: optional `--paths`.
   - 422-425: **one oracle run** with `--surface $(JS_SURFACE)`, with `refused.tsv` appended.
   - 426-428: anchors.
5. 429-433: **`for m in $(JS_MAPS)`**, the overlay: `overlay_javascript.py --surface $(JS_SURFACE) --entries $$m`, writing `$d/<map>.overlay.yaml`. The Node surface is passed for every map.
6. 434-438: **one scan**, `scan.sh corpus $(JS_RULES) $d/*.overlay.yaml`, then a move to `$d/scan.json`.
7. 439-441: feed with `--anchors`. It prints `overlay out-of-scope` and `anchor failures`.
8. 442-450: **`for m in $(JS_MAPS)`**, recall:
   - `a` = `--overlay $o --map-only` and `b` = `--overlay $o` (443-444), both saved (445).
   - `ta` = `grep ^TOTAL` of a, `tb` = `grep ^TOTAL` of b, `fw` = `grep '^framework '` of a (446).
   - error-file or refused-read != 0 is fatal (447-448).
   - It prints `  <map>`, `    map      <ta>`, `    <fw>` and `    +overlay <tb>` (449).
   - **There is no `sites 0` skip** (unlike Go at 283), and recall exit 3 (an outside id) is fatal (443).
9. 451-453: floor, `same-line` and `next-line`.
10. 454-461: `compose source-sink --map-only` (the list) and `--json` (the count), followed by `source-sink map N` and `source-sink +overlay N`. These cover the whole poi.jsonl and are **not per map**.

## Notes for the design

- Adding a second `lang: javascript` map today makes:
  - recall run on it with the Node oracle TSV, which exits 3 at the first Node id (tools/recall.py:266-270);
  - the overlay call `--entries <express map>` against the Node surface, which raises KeyError (overlay_javascript.py:167).
- GO_RULES (242) and JS_RULES (394) both name `rules/javascript` literally.
