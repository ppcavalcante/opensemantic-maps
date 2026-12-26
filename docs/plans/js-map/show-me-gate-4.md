## What problem do we have?
Two things block slice 21's witness.

| Problem | Measured (2026-10-20) |
|---|---|
| `make check` repeats the full feasibility run: 11 tests, each running `feasibility-js.py` in full, per-role `test-rules.sh` timing included | `JS_REQUIRED=1 unittest discover` 12,232 s, of which `test_feasibility_javascript` 9,597 s (15 tests, 11 at about 800–980 s); `tools/test-rules.sh` 41 min 36 s |
| Slice 21 maps `globalThis.String` as propagator/format, so T48's fixture `HANDLER_TS` line `exec(String(req.headers['x-cmd']))` gains a site; the file is outside rows 21–23's allowed files | implementation run at 2d259f1: T48 failed with `oracle sites 4, found 2` (expects `3, found 1`) |

## How will we solve it?
C144 (Q45) and C145 (Q46) are routed to slice rows; build order, scope and design are unchanged.

| Slice | Outcome | APIs/files used or changed | Witness | Temporary limit |
|---|---|---|---|---|
| 21 | C144: a test-only switch in `feasibility-js.py` skips the per-role rule-test timing; every feasibility test sets it except T50 (C131); tests with identical script inputs share one cached run, as `stop_run()` does. Every assertion stays | `docs/plans/js-map/evidence/feasibility-js.py`, `tests/tools/test_feasibility_javascript.py`, `docs/plans/js-map/evidence/tdd-slice-21.md` (C144 only); switch red first | new (6) | the "after" time has no bound (N2) |
| 21–23 | C145: a fixture source string may be rewritten when an id the slice maps adds a site; it removes the newly mapped call, keeps every other site, changes no assertion, count or expected value; listed in slice-N.md's Deviations | fixture source strings of `tests/tools/test_regress_javascript.py` (C145 fix only) | a run of the changed test shows every asserted value unchanged | not run yet |

```diff
  # T48 fixture, HANDLER_TS (test_regress_javascript.py:128)
- exec(String(req.headers['x-cmd']))
+ exec(`${req.headers['x-cmd']}`)
  # row 21 Files cell, appended
+ ; for a C145 fix only: the fixture source strings of `tests/tools/test_regress_javascript.py`
+ ; for C144 only: `docs/plans/js-map/evidence/feasibility-js.py`, `tests/tools/test_feasibility_javascript.py`, `docs/plans/js-map/evidence/tdd-slice-21.md`
  # rows 22 and 23 Files cells, appended
+ ; for a C145 fix only: the fixture source strings of `tests/tools/test_regress_javascript.py`
```

The "Slice 21 interfaces" Changes paragraph names the switch and the T48 rewrite.

## How will we confirm it is solved?
- Feasibility tests with the switch -> `time JS_REQUIRED=1 $PY -m unittest tests.tools.test_feasibility_javascript` exits 0 with `OK`; slice-21.md has `- c144: feasibility tests before 9597 s (2026-10-20 profile), after <seconds> s`; T50 still checks the per-role timing of every committed role -> planned: row 21 witness (6).
- T48 after the rewrite -> expected values stay `oracle sites 3, found 1`, 3/3, `source-sink map 0`, `source-sink +overlay 1` -> planned: run of the changed test (QA reasoned it, not run).

Recommendation: approve. C144 cuts the repeated feasibility runs and keeps every assertion; C145 lets slice 21 pass T48 without changing what T48 asserts. Both follow the C139 precedent: one Gate QA pass (READY), then your approval; `sf-red-team: not triggered` (reasons in C144, C145).
Limits:
- N1: T92 uses the same `stop_run()` as T50, so both keep the timing; C144's "share one cached run" clause allows it.
- N2: witness (6) records the "after" time but sets no bound; a run that saved nothing would still pass.
- N3: the profile (9,597 s of 12,232 s) and the T48 failure (`oracle sites 4, found 2`) are only in the plan text, not a committed artifact.
- N4: whether the switch is a flag or an environment variable is left to Engineering.
- The C144 saving and the T48 rewrite are reasoned, not measured. SMTC is UNHEALTHY, so QA used native reads. render: not inspected (Markdown).

Status: Gate 4 (04-slices.md) is reopened for C144 and C145; you answered "agree" to Q45 and Q46. On approval, slice 21's implementation resumes with C144's switch, red first, and C145's T48 fixture rewrite, then its witness.
Sources: 04-slices.md C144 (line 64), C145 (line 65), rows 21–23 (lines 89–91), "Slice 21 interfaces" Changes (line 750); `git diff 85548ab..4b7f12e -- docs/plans/js-map/04-slices.md`; gate-4-qa.md (READY, N1–N4).
Approve Gate 4, or what should change?
