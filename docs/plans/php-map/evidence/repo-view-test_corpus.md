# repo-view: tests/tools/test_corpus.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Tier:** manual (SMTC unhealthy, as the caller reported; no smtc leg ran; no tests run). File: <repo>/tests/tools/test_corpus.py (495 lines). Runners:
- Makefile:70 (`make test`, discover);
- :91 (oracle-test);
- :133 (java-test, listed by name);
- :178 (`JS_SHARED_TESTS`, js-test).

## Declarations

| Declaration | Lines | Purpose | Enumerates languages? |
|---|---|---|---|
| `ROOT`, `CORPUS`, `PY`, `SHA`, `ENV` | 10-19 | paths, the `.venv` python, a git env with no user config | — |
| `git(repo,*args)` | 22-24 | git helper | — |
| `Tmp` (setUp 28-33, tearDown 35-36, write_config 38-46, corpus 48-51, repo 53-64) | 27-64 | temp corpus.yaml and git repos | — |
| `Validation.test_invalid_fields_exit_2_naming_the_field` | 67-83 (test 72-83) | commit, repo and name errors exit 2 | python only (`GOOD`) |
| `Verify` (`pinned` 89-93; 11 tests 95-234: pin, modified, untracked, skip-worktree/assume-unchanged, clean filter, quoted names, non-regular index, fsmonitor, `GIT_DIR`, symlinked dir, ignored file, zero files) | 86-234 | verify and files hardening | python only (`.py`; the message "no in-scope .py files" at 234) |
| `JavaCorpus.test_T32_java_corpus_files_and_langs` | 237-279 (240-279) | `.java` listing; zero-files message; `["go"]` and `["python","java"]` give exit 2; `["rust"]`, `[]`, `"java"` refused as `field langs`; real pins for caddy, pip, remoting, stapler | **yes**: go, python, java, with `rust` as the unknown |
| `JavaScriptCorpus.test_JS_T45_…declaration_files` | 286-307 | 8 JS extensions, no `.d.*`; message `.js/.mjs/…`; `["python","javascript"]` gives exit 2 | **yes**: javascript, python |
| `JavaScriptCorpus.test_JS_T49_pm2_and_verdaccio_pinned_and_verified` | 309-329 | real pins; verify when fetched, else skip unless `JS_REQUIRED` | javascript |
| `EXPRESS_INTEGRITY` | 332 | fake sha512 | — |
| `ExpressMajor` (setUp 340-343, config_text 345-353, lock 355-357, express 359-361, E42b 363-388, E42c 390-414) | 335-414 | `express` field against lock; E42c runs `make regress-javascript` | javascript |
| `Growthbook.test_EX_E42_…` | 417-435 (421-435) | real growthbook pin, `lock_major` 4 | javascript |
| `HostilePaths.test_only_regular_py_files_…` | 441-473 | tab, newline, `#`, ESC, U+2028, symlinks: 7 refusals counted, never named | python (`.py`) |
| `HostilePaths.test_name_that_is_not_utf8_is_refused` | 475-491 | skipped on darwin | python |

**Language-enumerating tests (C29 "the tests that enumerate languages"):** `JavaCorpus.test_T32` (255-268) and `JavaScriptCorpus.test_JS_T45` (305-307). `rust` at 263 is the "unknown lang" case and must stay unknown, so `php` cannot be used there.

## What the PHP map changes (tests to add, following existing classes)

- **A `PhpCorpus` class** in the shape of T45:
  - a repo with `.php`, `.phtml`, `.inc`, `.tpl`, `.PHP`, `.php5`, `.json` and `.py` files lists exactly the `.php` and `.phtml` files;
  - zero files gives `no in-scope .php/.phtml files`;
  - `["php","javascript"]` and `["php","python"]` exit 2 with empty stdout;
  - `langs: [php]` loads.
- **A pins test in the shape of T49 and Growthbook:** freshrss and cacti `[1:]` tuples (repo, commit, `["php"]`, paths, exclude) copied from C19. Verify when fetched; skip unless `PHP_REQUIRED` (C29's `php-test` sets it).
- **If the C31 refusal goes into `files()` for PHP** (see the corpus.py document), add a HostilePaths-style PHP test:
  - names holding `%`, `@`, `'`, `"`, or a component starting with `-`, are counted as `#count refused-path` and never named;
  - the same names in a python or javascript corpus are still listed, to prove the change is gated by language.
- The existing assertions do not move. The `extension()` message change is not asserted beyond "corpus demo" (260).

---
