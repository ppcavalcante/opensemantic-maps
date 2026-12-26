# Slice 12 done: end-to-end Python regress on pip and borg

## Delivered

The product pipeline now measures Python end to end. `make regress` runs Go and then pip and borg, stops on any failed step, and leaves Go output byte-identical. No function signature changed: the Makefile gained targets and variables, and the tools stayed as they were apart from the deleted shim.

```diff
 Makefile (+80/-19)
+regress: regress-go regress-python     SHELL := bash; each recipe starts `set -euo pipefail;`
+  regress-go      Go loop over GO_MAPS; exit statuses checked; calls tools/floor.py
+  regress-python  per corpus: corpus.py verify -> files --refused -> 3 platform oracle runs
+                  (LC_ALL=C sort -u) -> SCAN_FILES scan -> feed -> recall --scan
+                  -> floor.py --marker '#\s*nosec' --allow-empty -> compose source-sink
+  limit.py on files / oracle / scan: FILES_SECONDS 120, ORACLE_SECONDS 1800,
+                  SCAN_SECONDS 1800, LIMIT_MEM_MB 8192
+  freeze --all -> $(FREEZE).before; EXIT trap: freeze --all -> .after + cmp, on every exit
+tests/tools/test_regress.py            216 lines, 6 tests: T21, T33 (x2), T22 (a) (b) (c)
-tools/gosec_recall.py                  the slice-11 shim
-scan-results/regress-before/           the slice-9 baseline, removed as the row directs
```

There was also a repair outside the row's files. Tests added in slices 9-11 broke `make oracle-test` (18 failures, 3 errors under `.venv-oracle`, which has no PyYAML). The fix is in the tests: `test_{recall,fmt_map}.py` now run with the repo `.venv`, and `test_{common,validate,lang_python}.py` skip when PyYAML is absent. PyYAML was not added to the pinned oracle venv, because that would break T33/TM12. Under `make unit`, all 42 tests still run.

## Proof

| Promise | Witness | Observed |
|---|---|---|
| Python measured end to end | `make regress` | exit 0; pip recall 92.8%, precision 93.4%; borg recall 94.0%, precision 88.0%. Slice 8's faithful re-score was 92.8% / 93.7% |
| Go unchanged (the last T1-regress) | Go stdout, stderr, 5 x source-sink vs `regress-before` | identical; 5 x source-sink-calls reproduced byte-for-byte at PYTHONHASHSEED |
| Fails closed (T21, T22, T33) | `make oracle-test` | `Ran 146 tests / OK (skipped=4)` |
| Rules self-test | `make check` | exit 0; `passed=70 failed=0` |
| Scan cost (C72, C74) | `/usr/bin/time -p tools/scan.sh` | pip 40.69 s, borg 56.72 s (2.3% / 3.2% of 1800 s) |

Red before the fix: T21 `No rule to make target 'regress-python'`; T22(a) `[] != ['error: …: scan failed']`. The reds for T22(b), T22(c) and the first T33 test came from switching off a check in the finished Makefile, not from writing the test first.

Security took 2 rounds. Round 1 found one BLOCKING gap: the `pip freeze` check ran only when the run succeeded. The EXIT trap fixed it. Round 2 said SECURE.

```
14 WRITE-role source-sink points read by hand (pip 2, borg 12)
  10 correct or expected by C69  Popen.stdin, wfile.write (HTTP response body), sys.path, sys.modules
   4 wrong label                 sys.stdin as Popen.stdin (create_cmd.py:203,250; fs.py:502; remote.py:800)
all points: 13 sys.std* mislabels (pip 2, borg 11) -> carried to slice 13
```

## Limits

- borg precision 88.0% is the number to watch. The mislabels count there as over-match, and so does `logging.Logger.info` keeping only `[import]`. Neither cost is broken out.
- In source-sink composition, the mislabels count as real `ipc`/`process-exec` points and create source∩sink functions that do not exist.
- Security LIMITs: each run takes its freeze baseline from the live venv. An operator SIGTERM can skip the second freeze or run it early. `corpus.py verify`, `feed.py` and `floor.py` run outside `limit.py`.
- `compose.py source-sink-calls` still depends on the hash seed, and nothing diffs it against a baseline anymore.
- `README.md:164` and `CLAUDE.md:137,197,204` still name `tools/gosec_recall.py`. The docs slice will update them.

## Next

Slice 13, Classified: OS, process and files. This is the first classification slice, covering 2,303 items in `builtins`, `os`, `posixpath`, `ntpath`, `genericpath`, `subprocess`, `shutil`, `io`, `pathlib`, `tempfile`, `glob`, `fnmatch`, `sys`, `signal`, `stat`, `fcntl`, `select`, `selectors`, `pty`, `resource`, `pwd`, `grp`, `mmap`, `posix`, `nt`, `filecmp`, `fileinput`, `linecache`, `atexit`, `errno` and `pipes` (removed).

It also carries the fix for the mislabels: drop `import` from the `via` of the `.stdin/.stdout/.stderr` members of `subprocess.Popen`, `subprocess.CompletedProcess` and `asyncio.subprocess.Process` (a shape choice, which C67 allows), then read the source-sink hits again.

Witness:
- `build/coverage.py maps/python.yaml --list unreviewed` prints no id from these modules.
- `make check` passes.
- `make regress` prints the pip and borg TOTAL lines, and any C54 shortfall is written to `00-status.md`.
- The new source-sink hits are read and summarised in the commit message.
- Scan wall time is recorded against `SCAN_SECONDS`.

## Recommendation

Continue to Slice 13. The pipeline now measures pip and borg end to end at slice 8's figures, stops on any failed step, and leaves Go byte-identical. The one wrong label found has a named fix, and slice 13 already covers its module.

Slice 12 is complete and recorded by router complete-slice. It is committed and pushed as `f648abc` (slice), `fb74c91` (proof line) and `26f2d6c` (status note). Gates 1-4 are approved. Slices 1-12 are done and 13-21 are open.

Sources: evidence/slice-12.md; 00-status.md (slice 12 proof line, slice 12 CARRIED TO SLICE 13 note); 04-slices.md (Slice 12 and 13 rows, `### Slice 13 interfaces`, C54, C67).

Continue to Slice 13 (classify OS, process and files), or what should change?
