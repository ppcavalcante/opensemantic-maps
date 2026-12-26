# repo-view: tests/tools/test_regress.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. Verdict: FAILED on the SMTC leg (not run, by instruction). The file has 219 lines and is unchanged since `9fb65b7`.

## Declarations

| Lines | Name | What it is |
|---|---|---|
| :1-13 | docstring | T21, T22 (a)-(c) and T33 per C57. Each test builds a temporary git repo and `corpus.yaml`, then runs the real `make regress-python` or `regress-go` through `CORPUS_YAML`, `CORPUS_DIR`, `PY_CORPORA`/`GO_CORPORA` and a one-entry `PY_MAPS`. Run by `make oracle-test`; skipped under `make unit`. |
| :16-17 | `ROOT`, `SCRATCH` | the repo root and `scan-results/` |
| :19-26 | mypy gate | `HAVE_MYPY`. With `ORACLE_REQUIRED` set, a missing mypy **re-raises** (:24-25). `needs_mypy` is a `skipUnless`. |
| :28-30 | `GIT_ENV` | an isolated git config and identity |
| :31-32 | `MAKE_ENV` | the environment minus `MAKEFLAGS`, `MFLAGS` and `MAKELEVEL`, so the nested make does not join an outer jobserver |
| :34-40 | `ONE_ENTRY_MAP` | a `lang: python` map with one entry |
| :42-58 | `GO_MAIN` | a Go handler with typed receivers, so the overlay is not empty |
| :61-63 | `git()` | run git with `GIT_ENV` (imported by test_regress_javascript) |
| :66-69 | `stub()` | write an executable `#!/bin/sh` stub |
| :72-73 | `errors()` | the stderr lines starting with `error:` (imported by test_regress_javascript) |
| :76-77 | `totals()` | the stdout lines containing `TOTAL` |
| :80-215 | `class Regress` (`@needs_mypy`) | |
| :82-89 | `setUp` | a temp dir; `corpus/`; a unique name `t12-<method>-<pid>`; the one-entry map |
| :91-94 | `tearDown` | unlink `scan-results/<name>.*` only; clean the temp dir |
| :96-114 | `corpus(files, links, lang)` | a committed repo at `corpus/<name>` and a `corpus.yaml` pinning it with `langs: ["<lang>"]` |
| :116-119 | `python_corpus()` | one real file plus four hostile names (a tab, a newline, a symlink to `/etc`, a dir symlink) |
| :121-128 | `make(target, *overrides, env)` | `make -C ROOT <target> CORPUS_YAML=… CORPUS_DIR=…` plus overrides. For regress-python it also passes `PY_CORPORA`, `PY_MAPS` and `FREEZE` (to a temp path). Timeout 600 s. |
| :130-141 | T21 | refused paths reach recall as ` refused-path=4` in the one TOTAL, and the hostile names never appear in the merged oracle TSV |
| :143-146 | `changing_pip()` | an `ORACLE_PIP` stub whose output changes on each call and which logs its argv |
| :148-155 | T33 | a freeze that differs fails the run, with **last** error `error: .venv-oracle changed during regress`; the stub was called exactly twice, with `freeze --all` |
| :157-166 | T33 | a failing step (verify, from an untracked file) still takes the second snapshot: errors are **exactly** `[<name>: verify failed, .venv-oracle changed during regress]`, with no TOTAL |
| :168-177 | T22 (a) | `OPENGREP_BIN` set to a stub that exits 1 makes regress-go fail with exactly `[<name>: scan failed]` and no TOTAL |
| :179-188 | T22 (b) | `ORACLE_SECONDS=1`: `timed out after 1s` appears in stderr; errors are exactly `[oracle failed]`; no TOTAL |
| :190-215 | T22 (c) | `SCAN_SECONDS=1` with an engine stub that sleeps 30 s: the scan stops within 10 s when the stub got to start; stderr has `tools/scan.sh: timed out after 1s`; errors are exactly `[scan failed]`; no TOTAL; no `scan-results/<name>.json` is left |

## What it asserts about the Makefile (the pattern for `regress-php`)

1. **Overridable inputs.** Each regress recipe takes its corpus list, map list, config, corpus dir and scratch paths from command-line variables (:121-128). `regress-php` needs `PHP_CORPORA`, `PHP_MAPS`, `PHP_DEPS`, `PHP_LOCKS` and its scratch directory as plain variables.
2. **Fail-closed error lines.** A failed step prints exactly `error: <corpus>: <step> failed` and stops the corpus before its TOTAL. Assertions use `errors()` equality, not substrings. This maps onto C37's oracle-over-limit, scan-timeout and error-file cases.
3. **Limits are real.** `ORACLE_SECONDS` and `SCAN_SECONDS` are proven to fire (the `timed out after 1s` text and wall time), and the partial scan JSON is removed.
4. **EXIT-trap snapshots.** The before-and-after check runs whether the loop succeeds or fails, and its error comes **last**. This is the shape of C35's `.php-deps` digest test.
5. **A corpus fixture through the real `corpus.py`.** `corpus(…, lang=…)` writes `langs: ["<lang>"]`, so a `lang="php"` fixture needs `php` in `corpus.LANGS` (C29 §9 list).
6. **The skip gate.** The toolchain import is gated, and `*_REQUIRED` turns the skip into an error (:19-26). `PHP_REQUIRED` would follow this.

## PHP change targets

This file needs no edit for PHP: its `make()` only special-cases `regress-python`. A PHP test module should **import** `errors` and `git` from it, as test_regress_javascript does at :190, rather than copy them.

**SMTC receipt:** no SMTC leg ran (your instruction). Native `Read`. Manual tier.

---
