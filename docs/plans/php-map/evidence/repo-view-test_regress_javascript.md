# repo-view: tests/tools/test_regress_javascript.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. Verdict: FAILED on the SMTC leg (not run, by instruction). The file has 510 lines and is unchanged since `9fb65b7`.

## Declarations

| Lines | Name | What it is |
|---|---|---|
| :1-9 | docstring | T47: `make -n` from a temp directory, reading the printed recipes and never running them |
| :13, :15 | `ROOT`, `MAKE_ENV` | as in test_regress |
| :16 | `RULE_DIRS` | `("go", "go-ext-chi", "python", "java", "javascript", "javascript-ext-express")` |
| :17 | `JS_RULE_DIRS` | the two JS directories |
| :20-26 | `dry_run(target, cwd)` | `make -n -C <cwd> -f ROOT/Makefile <target>`; returns stdout and raises on a non-zero exit |
| :29-92 | `class MakefileSelectors` | **no toolchain needed**, so it runs under `make check`'s `unit` |
| :31-47 | `setUpClass` | a temp dir with `maps/{go,java,javascript}.yaml` (only `lang:` and `entries: []`), one `rules/<d>/` per `RULE_DIRS` entry, and a `requirements.txt` older than `.venv/bin/python`, so `$(PY)` is up to date |
| :53-57 | T47 | `make -n regress-java` has exactly one `for m in …; do` loop, and it holds only `maps/java.yaml` |
| :59-67 | T47 | `make -n regress-go`: exactly one `tools/scan.sh …)`, whose arguments are `corpus/$c`, then the rule dirs, then `scan-results/$c.overlay.yaml`. The rule dirs must equal `RULE_DIRS` minus `JS_RULE_DIRS`. |
| :69-77 | EX E43 | `make -n regress`: the Go scan includes `rules/go` and nothing starting with `rules/javascript` |
| :79-92 | T47 | `make -n java-test` at ROOT: two unittest lines; the first lists exactly `test_*java*.py` without `javascript` |
| :96-176 | `class ExpressLists` | `dry_run("regress-javascript", ROOT)` once (:99-101) |
| :103-104 | `lists()` | parses `lst_<map>="…"` |
| :106-110 | `express_corpora()` | from `tools/corpus.py`: corpora with an Express major and `javascript` in `langs` |
| :112-129 | E44 | the per-map lists; the corpus loop and the `js-deps` loop (`dry_run("js-deps")`) both visit the union; `--by-origin` compose lines; the `skipped (empty corpus list)` echo |
| :131-154 | E44b | **the per-corpus scan limit.** Takes the printed scan line's `--seconds` argument (it must not be a bare number), the `SCAN_SECONDS_*="…";` definitions and the `scan_limit()` body, and evaluates them in bash per corpus. Asserts the defaults `{pm2: 1800, verdaccio: 1800, growthbook: 3600}`, then that `SCAN_SECONDS=1234` changes only the non-growthbook corpora, then that `SCAN_SECONDS_growthbook=99` changes only growthbook. |
| :156-176 | E45 | evaluates the printed `corpus.py express` and `jsmap oracle` text per corpus with a stub `jsmap` that prints its arguments; checks the surfaces and `--express` |
| :185-190 | imports | `jsdeps`; `HAVE_NODE` and `HAVE_TOOL` from test_jsmap; `ENGINE` from test_lang_javascript; `errors` and `git` from test_regress |
| :192-193 | `needs_all` | skip unless node, the tool package and the engine are all present |
| :194-196 | `SCRATCH`, `INTEGRITY`, `LOCK` | a one-package lock line |
| :198-224 | `SERVER_JS`, `TYPES_TS`, `HANDLER_TS` | fixture sources, with the expected values worked out in the comments |
| :227-368 | `class RegressJavaScript` (`@needs_all`) | **real** `make regress-javascript` runs on a fixture corpus |
| :230-243 | `setUp` | a temp corpus, deps, locks and scratch; the lock file; a deps tree and its manifest via `jsdeps._write_manifest` |
| :245-248 | `tearDown` | unlink `scan-results/<name>.*` |
| :250-262 | `corpus()` | a git repo and `corpus.yaml` with `langs: ["javascript"]` |
| :264-272 | `make()` | overrides `CORPUS_YAML`, `CORPUS_DIR`, `JS_CORPORA`, both per-map lists (Express empty), `JS_DEPS`, `JS_LOCKS` and `JS_SCRATCH`; strips `NODE_OPTIONS`; timeout 900 s |
| :274-307 | T48 | one `map TOTAL`, one `+overlay TOTAL`, one framework line, two floor `0/0` lines, the `source-sink map` and `+overlay` counts; exact values (map 1/3, +overlay 3/3, source-sink 0 and 1); the JSON `source-sink-overlay.jsonl` keeps each point's origin; the exact set of files in the corpus scratch dir |
| :309-322 | E32 | an empty Express list prints exactly `javascript-ext-express skipped (empty corpus list)`; there is no Express overlay; the by-origin lines are right |
| :324-332 | T48 digest trap | an engine stub renames a deps file and then `exec`s the real engine. The run fails with **last** error `error: <deps> changed during regress-javascript`. |
| :335-342 | T14b | `ORACLE_SECONDS=0.05`: last error `<name>: oracle failed`; no TOTAL; **no oracle or overlay file left** in the scratch dir |
| :344-352 | T15e | a `NODE_OPTIONS=--require=<canary>` preload in the parent never runs, and the run passes |
| :354-360 | T60b | a syntax-error file: last error `<name>: error-file failed (1 files)`; no TOTAL; no source-sink |
| :362-368 | T65b | a semantic-only diagnostic is counted (`semantic-file=2`) and is not fatal |
| :371-433 | feasibility constants | the C9 rows, `APP_B_TS`, `EX_LOCK`, `c9_files()` |
| :436-506 | `class FeasibilityExpress` (`@needs_all`) | E48: the regress, then feasibility-express on two fixture corpora; exact `feasibility …` lines |

## What it asserts about the Makefile (the pattern for `regress-php`)

**Dry-run selector tests (`make -n`, no toolchain, run in `make check`).** A PHP module can follow :20-92:
- add `maps/php.yaml` (`lang: php`) and `rules/php/` to a temp tree;
- assert that `regress-php` loops over `maps/php.yaml` only;
- assert that `regress-java` and `regress-go` do not pick it up;
- assert that the Go scan has no `rules/php`;
- assert that `regress` includes the regress-php recipe.

**Red-first note.** test :59-67 compares the Go scan's directories with `RULE_DIRS - JS_RULE_DIRS`. If `"php"` is added to `RULE_DIRS` (here or in a PHP twin), the expected set must also subtract it. The test then fails until `GO_RULES` (:258) excludes `rules/php`, which makes it the red line for C29's `GO_RULES` change.

**Per-corpus limit test.** E44b (:131-154) is the template for C46's `SCAN_SECONDS_cacti`. It evaluates the printed `scan_limit` per corpus under the defaults, a `SCAN_SECONDS=` override and a `SCAN_SECONDS_cacti=` override. It only passes if regress-php uses the `scan_limit` idiom (Makefile :451-452). Adding a `SCAN_SECONDS_cacti ?=` default leaves E44b's own assertions true, because only the JS corpora are evaluated.

**Fixture-run tests (gated on a `needs_php`-style skip, with `PHP_REQUIRED` re-raising):**
- **Digest trap.** An engine stub that changes `.php-deps/<c>` and then `exec`s the real engine; the last error is `error: <PHP_DEPS> changed during regress-php` (C35). Template :324-332.
- **Oracle over its limit.** No TOTAL, and no `.tmp`, oracle or overlay file left (C37). Template :335-342.
- **Error and internal-error.** A non-zero `error-file` or `internal-error` count fails with no TOTAL (C37, C47 (2)); a PHPStan rule error alone is counted and not fatal. Templates :354-368.
- **Environment refusal.** The analogue of T15e (:344-352): `PHPRC`, a non-empty `PHP_INI_SCAN_DIR` or `XDEBUG_*` in the parent environment is refused, or never reaches php (C32). `make()` should strip these variables, as :271 strips `NODE_OPTIONS`.
- **Wiring values.** Exact `map` and `+overlay` TOTAL lines, the floor `0/0` lines (C20: 0/0 on both corpora) and the `source-sink` counts. Template :274-307.
- **Scan timeout.** Exits 1 with no partial count, as in test_regress.py :190-215 (C37).

**Run under `make check`.** `unit` discovers `test_*.py` (Makefile :70), so `MakefileSelectors` runs there with no toolchain, and the `needs_all` classes skip. A PHP module should be listed in `PHP_TEST_MODULES` for `php-test`. `java-test`'s module check (:79-92) is unaffected by a `test_*php*` name.

## PHP change targets

No edit is needed here for C29, C35, C37 or C46. Two optional additions:
- Add `"php"` to `RULE_DIRS` with a matching subtraction in :67, and a `rules/php` assertion in E43 (:69-77), as the red line for the `GO_RULES` change.
- Put the PHP equivalents in a new `tests/tools/test_regress_php.py` that imports `dry_run` and `MAKE_ENV` from here, and `errors` and `git` from test_regress.

**SMTC receipt:** no SMTC leg ran (your instruction). Native `Read`. Manual tier.

Files read (absolute):
- <repo>/Makefile
- <repo>/.gitignore
- <repo>/tests/tools/test_regress.py
- <repo>/tests/tools/test_regress_javascript.py
- <repo>/docs/plans/php-map/02-architecture.md
- <repo>/docs/plans/php-map/evidence/repository-structure.md
