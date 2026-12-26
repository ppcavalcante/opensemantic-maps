# Slice 11: measurement tools speak Python

Branch `python-map`, base `97a0c39`. One implementation subagent built the slice under sf-tdd. It went through 2 code-review rounds (FIX, then SHIP) and 1 security-review round (no finding blocked under C65; three LIMITs, two of them fixed).

## Diff summary

- **`tools/scan.sh`** (+21): new `SCAN_FILES=<list>` mode (C41, C72).
  - It deletes the old `<name>.json` first.
  - It reads the list with `IFS= read -r` under `set -f` into a quoted array, prefixing each entry with the target.
  - It writes JSON only and passes `--timeout 0`.
  - An empty or blank list is an error, blank lines are skipped, and a last line without a newline is still read.
  - Without `SCAN_FILES` the script behaves exactly as before.
- **`tools/feed.py`** (+16/−1):
  - `is_test` recognises Python test files by name (`test_*.py`, `*_test.py`, `conftest.py`) and by a `tests/` or `testing/` directory.
  - A `.py` result with no enclosing context is anchored to `<module>`, line 1, scope `module`.
  - Paths containing tab, CR or LF are refused and counted as `refused_path`. That stat is printed only when it is non-zero, so Go output is unchanged.
- **`tools/recall.py`** (+42/−5):
  - `forms_for` handles the Python kinds per C69/C70: `variable`/`alias` get `{ref, call}` plus `write` in a WRITE role; `attribute`/`property` get `{ref}`, or `{ref, write}` in a WRITE role; `function`/`class`/`method` get `{call}`. `WRITE_ROLES` is imported from `build/lang/python.py`.
  - The nine `#count` categories go into the TOTAL suffix (C36, C63(5)).
  - A malformed line or an unknown `#` row exits 2. An id missing from the surface exits 3 and prints the categories on stderr. Line numbers must be ASCII digits.
- **`tools/gosec_recall.py` became `tools/floor.py`** (`git mv`, then edited, 95 lines). It gains `--marker`, `--files`, `--ext`, `--same-line` and `--allow-empty`. In `--files` mode it runs `grep -nH --null` in batches of 500 paths. The Go default path runs the same grep call and prints the same text as before. `tools/gosec_recall.py` is now a 2-line `runpy` shim; slice 12 deletes it.
- **`docs/TOOLING.md`** (+68/−9) documents all four tools.
- **New tests:**
  - `tests/tools/test_scan.py`: T23 and T43, 6 tests. T43 copies `scan.sh` and `_common.sh` into a temp `tools/` and records the argv of a stub engine.
  - `test_feed.py`: T24, 4 tests.
  - `test_recall.py`: T25 plus the C69/C70 forms, 10 tests.
  - `test_floor.py`: T27's fixture part, 5 tests.
- **C58 fixture** `tests/tools/fixtures/floor/go/`: `main.go`, `util/util.go`, `poi.jsonl`, and `expected.txt` = `gosec-reviewed lines covered: 2/3 (67%)`. `expected.txt` was produced by the ORIGINAL `python3 tools/gosec_recall.py tests/tools/fixtures/floor/go tests/tools/fixtures/floor/go/poi.jsonl`, before the rename.

## Witness (main agent)

```
make unit                           -> Ran 168 tests / OK (skipped=84); test_scan, test_feed, test_recall, test_floor: OK
make check                          -> exit 0; --- passed=70 failed=0 no-fixture=0 ---
make regress (scan-results/regress-after11b) vs scan-results/regress-before:
  regress.txt (incl. the caddy line "gosec-reviewed lines covered: 35/43 (81%)" via the floor.py shim),
  regress.err, 5 x source-sink       -> DIFF EMPTY
  5 x source-sink-calls reproduced byte-for-byte at PYTHONHASHSEED caddy 5, filebrowser 0, gotify 0, memos 5, shiori 0
```

The witness was run twice, before and after the review fixes (`regress-after11`, `regress-after11b`), with the same result both times. Engineering also compared outputs before and after its edits: all 110 Go `recall.py` runs (5 corpora × 11 maps × 2 modes), `feed.py` on the 5 Go scans, and `floor --misses` on caddy were byte-identical.

## tdd lines

- T27: red was `can't open file '.../tools/floor.py'`, then `unrecognized arguments: --marker`, `--allow-empty` and `--files`. The Go fixture test also caught an argparse default that made `--same-line` the default (`1/3` instead of `2/3`). Green: test_floor OK.
- T24: red was `('package', None, None) != ('module', '<module>', 1)`, a test-path dict diff, and a refused-path list diff. Green: test_feed OK. `test_go_scan_has_no_refused_path_stat` is a Go guard and is green by design.
- T25: red was `False is not true` (no suffix), the alias `(1, 1, 2) != (2, 2, 1)`, `0 != 3` for an id outside the surface, and the function-value count. For the WRITE and non-WRITE forms and the malformed-line parser, red was reproduced afterwards by restoring the old code: `(1,1,2)!=(3,3,0)`, `(0,0,2)!=(2,2,0)`, `(0,0,2)!=(1,1,1)`, and `1 != 2 … ValueError`. Green: test_recall OK.
- T43: red was `ValueError: too many values to unpack (expected 1, got 2)`, meaning two engine calls. Green: test_scan OK. The default-mode argv test is a guard.
- T23: red against HEAD's `scan.sh` was `True is not false`, because a SARIF file was still written when `SCAN_FILES` was ignored. Green: OK.
- Review fixes:
  - colon in a file name: red `0/1 (0%) miss x:7 …` against `1/1 (100%)`;
  - the `want` check: red with a stub engine that scans nothing, `[] != ['*.py', '-r.py', 'a.py']`;
  - non-ASCII digits: red `0 != 2`;
  - a listed file under `tests/`: red with the stub engine `[] != ['a.py', 'tests/x.py']`.

In round 1, the code reviewer also ran every new Python-behaviour test against HEAD's tools and saw each one fail.

## Review

**Code review, 2 rounds.**
- Round 1 said FIX. Its MAJOR was that the main agent did not forward the tdd lines; this is now covered by the memory `forward-tdd-lines`. It also found two MINORs: the colon split in `floor.py --files`, and the unchecked `want` in `test_scan.py`. All nine declared deviations were accepted.
- Round 2 said SHIP with no findings. The reviewer reproduced both new reds on the code before the fixes, and confirmed that the Go default path of `floor.py` and `recall.py` is unchanged.

**Security review, 1 round.** No finding blocks under C65. Probes showed that list names cannot split, expand, inject an option or leave the list. Grep option injection is closed by `--`. Tab, CR and LF paths are refused. Malformed TSV lines exit 2. `--timeout 0` applies only in `SCAN_FILES` mode. Its three LIMITs:
1. A file name containing a colon: fixed in `--files` mode. The Go default path keeps its old colon split; no tracked file in the 9 corpora has a colon.
2. `floor.py` and `scan.sh` do not re-check list entries for `..` or symlinks. `corpus.py` refuses symlinks and odd names upstream, and the oracle re-checks the list. Recorded.
3. `recall.py` accepted non-ASCII digits. Fixed.

## Differs from the design (accepted by review)

1. The function-value count in `recall.py` also reads the Python oracle's `value` form, because that oracle writes function values as `value`. Go never emits it.
2. An unknown `#count` category is a malformed line (exit 2).
3. On exit 3, the categories are printed on stderr in the `error:` line.
4. T25's nine categories are split over two tests: a TOTAL test with `not-in-surface=0`, and an exit-3 test.
5. `floor.py` still uses grep, so `--marker` is a grep basic regex. `--files` mode batches grep and fails on a grep error. `--ext` filters the list.
6. In `scan.sh`, an empty `SCAN_FILES` list is an error, because the engine would otherwise scan the current directory.
7. The shim is a shebang plus one `runpy` line.
8. `docs/TOOLING.md` states that listed files under `tests/` are scanned. `test_listed_file_under_tests_is_scanned` now tests this (review follow-up).

## Limits

- `feed.py`'s `$F` anchor branch (`startswith("func")`) could anchor a Python `functools…` line wrongly if a Python rule ever binds `$F`. No rule in `rules/python` does.
- In `floor.py --files`, a matched line containing a form feed or a Unicode line separator crashes the unpack. It fails loudly, and HEAD's default path already did the same.
- Neither `floor.py` nor `scan.sh` re-checks entries for `..` or symlinks (security LIMIT 2).
- `compose.py source-sink-calls` still depends on the hash seed.
