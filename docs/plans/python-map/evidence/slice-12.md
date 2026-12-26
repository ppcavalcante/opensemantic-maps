# Slice 12: end-to-end Python regress on pip and borg

Branch `python-map`. One implementation subagent built this slice under sf-tdd. It had 2 security-review rounds: round 1 found 1 BLOCKING item (a gap in T33) and 4 LIMITs; round 2 said SECURE with 2 LIMITs.

## Diff summary

- **`Makefile`** (+80/−19):
  - `regress: regress-go regress-python`. Both targets get target-specific `SHELL := bash` and one-command recipes that begin `set -euo pipefail;`. Every step either exits non-zero or prints `error: <corpus>: <step> failed`.
  - `regress-go` is today's Go loop over `GO_MAPS`, with the lost exit statuses now checked and `tools/floor.py` called directly. It uses `$(CORPUS_DIR)/$$c`, and echoes the `go build` line itself so the output stays byte-identical.
  - Limit variables: `FILES_SECONDS ?= 120`, `ORACLE_SECONDS ?= 1800`, `SCAN_SECONDS ?= 1800`, `LIMIT_MEM_MB ?= 8192`.
  - C57 variables: `CORPUS_YAML`, `CORPUS_DIR`, `PY_CORPORA := pip borg`, `ORACLE_PIP ?= .venv-oracle/bin/pip`. Also `FREEZE := $(SCRATCH)/freeze`.
  - `regress-python`, per corpus:
    1. `corpus.py verify`.
    2. `files --refused` under `limit.py`.
    3. Three platform oracle runs under `limit.py`, merged with `LC_ALL=C sort -u`, with the refused file appended.
    4. The `SCAN_FILES` scan under `limit.py`.
    5. `feed`.
    6. `recall --scan` per `PY_MAPS`.
    7. `floor.py --files … --marker '#\s*nosec' --allow-empty`.
    8. `compose source-sink`.
  - Around the whole Python loop, `freeze --all` is written to `$(FREEZE).before`, and an EXIT trap runs `freeze --all` into `.after` and `cmp` on every exit, keeping the original status.
- **`tests/tools/test_regress.py`** (new, 216 lines, 6 tests, run by `make oracle-test`): T21's merge case, T33 (a venv that changes during the loop, and a venv that changes when a step fails), and T22 cases (a) Go scan failure, (b) `ORACLE_SECONDS=1`, and (c) `SCAN_SECONDS=1` with a sleeping stub engine.
- **`tools/gosec_recall.py`**: the slice-11 shim is deleted.
- **Repair outside the row's exact files** (main agent's decision, recorded here): `tests/tools/test_{recall,fmt_map}.py` now run their tools with the repo `.venv` Python, and `test_{common,validate,lang_python}.py` skip when PyYAML is absent.
  - Slices 9–11 added these tests, and under `.venv-oracle`, which has no PyYAML, they broke `make oracle-test` with 18 failures and 3 errors. It failed the same way at HEAD. Those slices' witnesses ran only `make unit`.
  - PyYAML was not added to the pinned oracle venv, because that would break T33/TM12.
  - Under `make unit`, all 42 tests in the five files still run.
- `scan-results/regress-before/` (the slice-9 baseline) and the main agent's `regress-after*` scratch dirs were removed, as the slice row directs.

## Witness (main agent)

```
make regress (after the security fix)  -> exit 0
  Go stdout (up to "== pip")           -> identical to regress-before/regress.txt
  Go stderr (first 15 lines)           -> identical to regress-before/regress.err
  5 x Go source-sink                   -> identical; 5 x source-sink-calls reproduced byte-for-byte at PYTHONHASHSEED 5,0,0,5,0
  == pip    1343 findings, 0 errors
    map TOTAL oracle sites 1339, found 1242 -> recall 92.8%; points 1361, over-match 90 -> precision 93.4%; function values (invisible to patterns) 16; counted any=740 unchecked=0 not-in-surface=0 shadowed=0 removed-module=17 dunder=64 private-name=12 ambiguous=0 refused-path=0
    nosec-reviewed lines covered: 0/0 (no markers in scope)
  == borg   1480 findings, 0 errors
    map TOTAL oracle sites 1358, found 1277 -> recall 94.0%; points 1486, over-match 178 -> precision 88.0%; function values (invisible to patterns) 6; counted any=2743 unchecked=0 not-in-surface=0 shadowed=0 removed-module=0 dunder=37 private-name=2 ambiguous=0 refused-path=0
    nosec-reviewed lines covered: 15/28 (54%)
make oracle-test                        -> Ran 146 tests / OK (skipped=4)
make check                              -> exit 0; passed=70 failed=0
```

These product-pipeline figures match slice 8's faithful re-score, which was pip 92.8% and borg 93.7% (feasibility-2.md). borg moves by +0.3 points.

**Scan wall time (C72, C74)**, with the command `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python`:

| corpus | files | real | findings | engine errors | against `SCAN_SECONDS` |
|---|---:|---:|---:|---:|---|
| pip | 163 | 40.69 s | 1343 | 0 | 2.3% of 1800 s |
| borg | 108 | 56.72 s | 1480 | 0 | 3.2% of 1800 s |

The first `make regress`, with Go and Python together, took 308.54 s of real time.

## WRITE-role points read by hand (C69's read-out, C74)

The map's WRITE-role variable and attribute entries are:
- `shutil.rmtree`, `sys.meta_path`, `sys.modules`, `sys.path`, `tarfile.open` (variables);
- `socketserver.StreamRequestHandler.wfile`, `subprocess.Popen.stdin`, `tarfile.TarFile.extraction_filter` (attributes);
- `types.FrameType.f_locals` (property).

Every point of these in the pip and borg `source-sink` lists (`python3 tools/compose.py scan-results/<c>.poi.jsonl source-sink`) was read at its line:

| corpus | line | code | label | verdict |
|---|---|---|---|---|
| pip | utils/subprocess.py:151 | `assert proc.stdin` | Popen.stdin | correct: a read of the child's pipe |
| pip | utils/subprocess.py:152 | `proc.stdin.close()` | Popen.stdin | correct |
| borg | __main__.py:10 | `(p for p in sys.path if …)` | sys.path sink/code-eval | expected by C69: a read becomes a point |
| borg | helpers/process.py:418 | `proc.stdin` | Popen.stdin | correct |
| borg | legacy/remote.py:248 | `self.p.stdin.fileno()` | Popen.stdin | correct |
| borg | legacy/remote.py:618 | `self.p.stdin.close()` | Popen.stdin | correct |
| borg | selftest.py:62 | `sys.modules[test_case.__module__]` | sys.modules sink/reflection | expected by C69: a module chosen by name |
| borg | webdav.py:558, 705, 788 | `self.wfile.write(...)` | wfile sink/html-render | correct: the HTTP response body |
| borg | archiver/create_cmd.py:203, 250 | `sys.stdin.buffer` | Popen.stdin | **wrong label** |
| borg | helpers/fs.py:502 | `sys.stdin if … else sys.stdout` | Popen.stdin | **wrong label** |
| borg | legacy/remote.py:800 | `sys.stdin.fileno()` | Popen.stdin | **wrong label** |

**Finding carried to slice 13 (subprocess is in its modules):** the name-only `import` branch of generic member names mislabels `sys.std*`. Across all points, not only the source-sink list:
- `sys.stdin` is labelled `subprocess.Popen.stdin` 4 times on borg;
- `sys.stdout` and `sys.stderr` are labelled `subprocess.CompletedProcess.stdout` / `.stderr` 2 times on pip and 7 times on borg, for example `print(pw_msg, file=sys.stderr)` in borg `helpers/passphrase.py`:145.

In total there are 13 wrong labels. Each entry has fewer than 10 `import` points on a corpus, so the C48 floor never judged it. Recall counts them as over-match, but the source-sink composition treats them as real `ipc`/`process-exec` points, which invents source∩sink functions. The fix is to drop `import` from the `via` of the `.stdin/.stdout/.stderr` members of `subprocess.Popen`, `subprocess.CompletedProcess` and `asyncio.subprocess.Process`. That is a shape choice (`via`), not a label, so C67 allows it. Slice 13 classifies `subprocess`.

## tdd lines

- T21 `test_merge_counts_refused_paths_in_the_total`: red was `make: *** No rule to make target 'regress-python'`. Green: OK.
- T33 `test_oracle_venv_that_changes_during_the_loop_fails_the_run`: red came from disabling the cmp line (`0 == 0`), and later from `'freeze\nfreeze\n' != 'freeze --all\nfreeze --all\n'`. Green: OK.
- T33 `test_oracle_venv_is_compared_when_a_step_fails` (security fix): red was `['error: …: verify failed'] != ['error: …: verify failed', 'error: .venv-oracle changed during regress']`. Green: OK.
- T22(a) `test_go_scan_that_fails_stops_the_corpus`: red on HEAD's Makefile was `[] != ['error: …: scan failed']`. Green: OK.
- T22(b) `test_python_oracle_over_its_limit_stops_the_corpus`: red came from removing `limit.py` from the oracle step. Green: OK.
- T22(c) `test_python_scan_over_its_limit_stops_the_corpus`: red came from removing `limit.py` from the scan step. Green: OK; the scan stopped 0.61 s after the stub started.

The T22(b), T22(c) and first T33 reds were produced by switching off the check in a finished Makefile, not by writing the test first.

## Review (security, 2 rounds, C65)

**Round 1, FINDINGS.**
1. BLOCKING: the `pip freeze` check ran only on the success path, a gap in the T33 guarantee. **Fixed:** an EXIT trap now runs it.
2. LIMIT: `freeze` omitted pip. **Fixed** with `--all`.
3. LIMIT: `corpus.py verify`, `feed.py` and `floor.py` run outside `limit.py`. **Recorded.** Pinned corpora, read only; the Go loop has no limits either, by design.
4. LIMIT: a comment claimed "no recall line" on every failure. **Reworded.**
5. LIMIT: the tests wrote the real `scan-results/freeze.*`. **Fixed:** `FREEZE` now points at each test's temp dir.

**Round 2, SECURE.** The reviewer probed success, a failing step, a `limit.py` timeout, the first and second freeze failing, and SIGINT/SIGHUP. Two LIMITs are recorded:
- Each run takes a new baseline from the live venv, per the approved design (03-program-design.md:430). A reference freeze written by `oracle-venv` would close this.
- SIGTERM from the operator can skip the second freeze or run it early. `trap 'exit 143' TERM` would close this.

## Differs from the design

1. The Go loop uses `$(CORPUS_DIR)/$$c` (default `corpus`). T22(a) runs on a small temporary Go module.
2. `regress-go` echoes its own `go build` line, because the recipe is one silent command.
3. The Go loop has no `corpus.py verify`; the design's "each corpus is verified first" is read as the Python loop.
4. The Python loop:
   - uses the marker `'#\s*nosec'` (C34);
   - always prints the Python TOTAL, with no `+overlay` line;
   - runs `rm -f` on the corpus JSON when a scan fails.
5. `CORPUS_YAML` and `CORPUS_DIR` use `:=`, so they can be overridden on the command line but not from the environment.
6. Every `limit.py` call gets `--mem-mb`, so macOS prints "not enforced" five times per Python corpus (C42).
7. The target-specific `SHELL` also applies to the `$(PY)` venv prerequisite.
8. The repair outside the row's files, described above.

## Limits

- `README.md:164` and `CLAUDE.md:137,197,204` still name `tools/gosec_recall.py`. The docs slice updates them.
- The `sys.std*` mislabel is carried to slice 13 (above).
- The two security LIMITs from round 2, and round 1's item 3.
- `compose.py source-sink-calls` still depends on the hash seed. From now on nothing diffs it against a baseline.
- `logging.Logger.info` keeps only `[import]` (slice 10's C48-against-C67 limit). Its cost sits inside the borg precision of 88.0% and is not broken out here.
