## What problem do we have?

Gate 3 was re-approved on 2026-09-24 with the amendment C69–C73, which slice 8's red-team carried forward. Under the old shapes, `shutil.rmtree(p)` was never reported, because a WRITE-role variable matched only as an assignment. A WRITE-role attribute whose effect is a read (`wfile`, `Popen.stdin`) scored 0 rows. The engine's per-rule timeout also dropped 5 borg rows of `builtins.str.format`. The slice plan does not yet say which slice builds and tests each part (C74).

## How will we solve it?

The plan routes the amendment into the existing slices. No slice is added, removed or reordered, and no exact file changes. Slices 1–9 stay done.

| Slice | Outcome | APIs used or changed | Witness gains | Temporary limit |
|---|---|---|---|---|
| 10 | Python rules generate and self-test from a seed map | `build/lang/python.py`: `matching`, `synth`, `name_hits` get the C69–C71 shapes; one rule body per (entry, label) (C72) | T40, T41, T42 in `tests/tools/test_lang_python.py`; fixtures `tests/python/shapes/variable.py`, `attribute.py` | seed labels outside `entry-set-1.yaml` are provisional |
| 11 | Measurement tools speak Python | `scan.sh` `SCAN_FILES` mode passes `--timeout 0`; `recall.py` gets the C69/C70 forms | T43 in `tests/tools/test_scan.py`; T25 extended | `tools/gosec_recall.py` shim until slice 12 |
| 12 | End-to-end Python regress | Makefile `regress-python`, limit variables | T22(c); hand-read of WRITE-role `source-sink` points; scan wall time | recall low by design with the seed map until slice 21 |
| 13–21 | Classification, then completion | unchanged | scan wall time | unchanged |

The shapes are bare `M.N` for `variable`/`alias` in every role, and bare `$X.m` for a WRITE-role `attribute`/`property`. A `builtins`-owned member gets no `import` branch, no `member` tuple and no `builtins` method constructor. Rule chunking is not built (C72). C73 (two-way import) is recorded as an engine limit and needs no slice.

Witnesses 12–21 each gain one line:

```diff
 ... `make regress` prints pip and borg TOTAL, and any C54 shortfall is recorded. ...
+Each Python scan's wall time on pip and borg is recorded in the slice evidence
+against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files
+/usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74).
```

## How will we confirm it is solved?

All of these checks are planned. None has run yet.

- WRITE-role `shutil.rmtree` -> `shutil.rmtree(p)`, `rt(p)` after `from shutil import rmtree as rt`, `g = shutil.rmtree` and `shutil.rmtree = v` match, and `shutil.rmtree_x` does not -> T40 (slice 10)
- WRITE-role `subprocess.Popen.stdin` -> reads and writes match on the stdin line, and no `= $V` or `not_assigned` appears in the WRITE role -> T41 (slice 10)
- `builtins.str.format` -> no `import builtins`, no `member` tuple, one rule body, and `"{}".format(x)` still matches -> T42 (slice 10)
- a Python scan -> with `SCAN_FILES`, one call whose argv contains `--timeout 0`; without it, today's two calls and no `--timeout` -> T43 (slice 11)
- recall forms -> a WRITE-role `variable` scores `ref`, `call` and `write`; a WRITE-role `attribute` scores `ref` and `write`; a non-WRITE `variable` does not score its `write` row -> T25 extended (slice 11)
- a runaway scan -> the stub sleeps 30 s, then writes `{"results":[],"errors":[],"paths":{"scanned":[]}}`. With `SCAN_SECONDS=1`, the run prints `error: <corpus>: scan failed` and no TOTAL, and leaves no `scan-results/<corpus>.json`. If the limit is not enforced, the case fails -> T22(c) (slice 12)
- WRITE-role points, such as `sys.path`, `sys.modules`, `sys.meta_path`, `wfile` and `Popen.stdin` -> each is read by hand in `python3 tools/compose.py scan-results/<c>.poi.jsonl source-sink` for pip and borg (slice 12)
- the cost of `--timeout 0` -> pip and borg scan wall time is recorded against `SCAN_SECONDS` (1800) (slices 12–21)

Recommendation: Approve. Every part of C69–C73 goes to a slice whose exact files already hold it, and the slice order and file sets stay the same. Gate QA round 4 is READY with no open finding. `sf-red-team` was not triggered, because red-team-3c already challenged the amendment and threat-model-3b modelled it.

Limits:
- Nobody has measured the cost of `--timeout 0` for per-(entry, label) rules. C72 measured only borg with slice 8's set split into 344 rules: 51.27 s unchunked. C72 set the first timing for the slice 10/11 regress evidence, but this plan records it from slice 12 onward.
- C69 names slice 11 for the source-sink read-out, but Python `source-sink` lists first exist in slice 12, so the read-out moves there (C74).
- The T22(c) stub was not run. Gate QA judged it from the current `tools/scan.sh`, which slice 11 changes. The one-file mypy timing (about 2.4 s) was not re-measured.
- C73: the 6 borg rows of `compression.zstd.ZstdFile` stay missed.

Gates 1–3 are approved. Gate 4 was reopened after slice 9, and Gate QA is READY (round 4). Slices 1–9 are done and stay valid. After approval, the next slice is 10.

Sources: `04-slices.md` (C74, rows 10–21, § Slice 10/11/12 interfaces, § Reopening after slice 9); `03-program-design.md` (C69–C73, T22, T25, T40–T43); `gate-4-qa.md`; `00-status.md` (notes)

Approve Gate 4, or what should change?
