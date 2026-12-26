# Slice 11 done: measurement tools speak Python

## Delivered

The four measurement tools can now handle Python: scan in file-list mode, feed, recall and floor. Each one is tested on its own. The only additions are new modes and flags. Without `SCAN_FILES`, `scan.sh` behaves exactly as before, and the Go default paths of `floor.py` and `recall.py` print the same text as before.

```diff
 tools/scan.sh        (+21)     new SCAN_FILES=<list> mode (C41, C72): JSON only, --timeout 0; empty/blank list = error
 tools/feed.py        (+16/-1)  is_test: test_*.py, *_test.py, conftest.py, tests/, testing/
                                .py result without context -> <module>, line 1, scope module
                                tab/CR/LF paths refused, counted as refused_path (printed only when non-zero)
 tools/recall.py      (+42/-5)  forms_for: C69/C70 Python kinds (WRITE_ROLES from build/lang/python.py)
                                nine #count categories in the TOTAL suffix (C36, C63(5)); exit 2 malformed, exit 3 not in surface
-tools/gosec_recall.py
+tools/floor.py       (git mv, 95 lines) --marker --files --ext --same-line --allow-empty; --files: grep -nH --null, batches of 500
+tools/gosec_recall.py (2-line runpy shim; slice 12 deletes it)
 docs/TOOLING.md      (+68/-9)  documents all four tools
+tests/tools/test_scan.py (T23, T43: 6)  test_feed.py (T24: 4)  test_recall.py (T25 + C69/C70: 10)  test_floor.py (T27 fixture part: 5)
+tests/tools/fixtures/floor/go/  C58 fixture; expected.txt "gosec-reviewed lines covered: 2/3 (67%)" from the ORIGINAL gosec_recall.py
```

## Proof

| Promise | Witness | Observed |
|---|---|---|
| New tool tests (T23-T25, T27, T43) | `make unit` | `Ran 168 tests / OK (skipped=84)`; test_scan, test_feed, test_recall, test_floor: OK |
| Rules still self-test | `make check` | exit 0; `passed=70 failed=0 no-fixture=0` |
| Go unchanged (T1-regress) | `make regress` (`regress-after11b`) vs `scan-results/regress-before` | `regress.txt` (incl. caddy `gosec-reviewed lines covered: 35/43 (81%)` via the shim), `regress.err`, 5 x source-sink: DIFF EMPTY; 5 x source-sink-calls reproduced byte-for-byte at PYTHONHASHSEED |

Tests that failed before the fix and pass now:
- T27: `unrecognized arguments: --marker`, and an argparse default that made `--same-line` the default (`1/3` instead of `2/3`).
- T24: `('package', None, None) != ('module', '<module>', 1)`.
- T43: `too many values to unpack (expected 1, got 2)`, meaning two engine calls.
- T23: `True is not false`.

The witness ran twice, before and after the review fixes, with the same result. All 110 Go `recall.py` runs were byte-identical.

Code review took 2 rounds. Round 1 said FIX. Its MAJOR was that the main agent had not forwarded the tdd lines, now covered by the `forward-tdd-lines` memory. Round 2 said SHIP. The security review took 1 round and found nothing blocking under C65. It raised 3 LIMITs. Two are fixed: colon file names in `floor.py --files`, and non-ASCII digits in `recall.py`. The third is recorded below.

## Limits

- Neither `floor.py` nor `scan.sh` re-checks list entries for `..` or symlinks. Upstream, `corpus.py` refuses symlinks and the oracle re-checks the list.
- `feed.py`'s `$F` anchor branch could anchor a Python `functools…` line wrongly, but only if a rule binds `$F`. None in `rules/python` does.
- In `floor.py --files`, a form feed or Unicode line separator in a matched line crashes the unpack. It fails loudly, and HEAD already did the same.
- `compose.py source-sink-calls` still depends on the hash seed.
- Eight accepted design differences are listed in the evidence, for example: an unknown `#count` category exits 2, and `--marker` is a grep basic regex.

## Next

Slice 12 runs Python regress end to end. `make regress` measures pip and borg with the seed map, fails closed, and leaves Go unchanged. Its changes are in the `Makefile` (`regress-go`, `regress-python`, `set -euo pipefail`, limit variables, `pip freeze` check). It also deletes the `tools/gosec_recall.py` shim and `scan-results/regress-before/`.

Witness:
- pip and borg `TOTAL` lines with the `; counted` suffix, and an empty Go diff.
- `make oracle-test` passes `tests/tools/test_regress.py`: T21 (merge case, `refused-path=4`), T22 cases (a)-(c) including the `SCAN_SECONDS=1` sleeping-stub case, and T33.
- A hand read of the WRITE-role points in the Python `source-sink` lists.
- pip and borg scan wall time against `SCAN_SECONDS` (1800).

The review is security. Recall stays low by design until slice 21.

## Recommendation

Continue to Slice 12. The tools handle Python, each is tested on its own, and Go output is byte-identical. Slice 12 is the first time the product pipeline produces recall on pip and borg.

Slice 11 is complete and recorded by router complete-slice. It is committed and pushed as `4eefe61` (slice) and `87d4ce3` (proof line). Gates 1-4 are approved. Slices 1-11 are done and 12-21 are open.

Sources: evidence/slice-11.md; 00-status.md (slice 11 proof line); 04-slices.md (Slice 11 and 12 rows, `### Slice 12 interfaces`, C57, C74).

Continue to Slice 12 (end-to-end Python regress on pip and borg), or what should change?
