# Gate 4 QA
## Verdict
READY

## Questions and findings
Light routing review of the C144 and C145 update (`git diff 85548ab..4b7f12e -- docs/plans/js-map/04-slices.md`) at HEAD 4b7f12e. There is no blocking finding and no user question. The four notes below are non-blocking: none of them changes behaviour or weakens a test.

- N1 (non-blocking, wording): T92 shares T50's cached run. C144 (`04-slices.md:64`) and row 21's interfaces say the switch is "set by every feasibility test except T50". But `test_JS_T92_the_oracles_fact_lines_leave_the_measurement_unchanged` (`tests/tools/test_feasibility_javascript.py:371`) uses the same `stop_run()` as T50 (`:340`, `:282-287`). Read literally, T92 would need its own switched run. The natural reading costs nothing and keeps T92's assertions: both tests keep the one unswitched `stop_run()`, which C144's "share one cached run" clause allows.
- N2 (non-blocking): witness (6) (`04-slices.md:89`, row 21) records the `after <seconds> s` value but sets no bound on it. A run that saved nothing would still pass. Correctness is still witnessed (`OK`, and T50 still checks every role), so no test loses power.
- N3 (non-blocking, evidence): neither the 2026-10-20 profile (9,597 s of 12,232 s) nor slice 21's T48 failure (`oracle sites 4, found 2`) is in a committed artifact. `evidence/slice-21.md` is untracked and contains neither. The 9,597 s value is only the comparison line's "before"; no verdict depends on it.
- N4 (non-blocking): the plan does not say how the switch is spelled (a flag or an environment variable). This is an Engineering detail at the level of the C139 precedent.

## Checked dimensions
1. Subject completeness and freshness: PASS.
   - The sha256 of 01–04, recomputed now, equals the `.gate-4-review.json` subject. `04-slices.md` is 01440845…bbdc9a.
   - Review phase is `prepared` with rounds 0. 01–04 and the relied-on test, script and tdd files are tracked.
   - `git diff --stat 85548ab..HEAD -- docs/plans/js-map/0[1-3]-*.md` is empty.
   - `00-status.md` reads "Gate 4 — Slice plan: in progress". Its loop signal, in both the working tree and HEAD, is generation 65 with boundary `{gate, 4}` and `reopened: true`.
2. Clarification inventory: PASS.
   - C144 and C145 follow the C139 field shape: user clarification, resolved, owner Gate 4, target none, source "user answer, Gate 4 grilling Q45/Q46".
   - Neither leaves an open choice that a later slice must make (N4 aside).
3. Red Team: PASS.
   - Both rows record "`sf-red-team: not triggered`" with a reason: for C144, a test-runtime change that keeps every assertion; for C145, a fixture scope clarification.
   - Both name the route: one Gate QA pass, then the user's approval.
4. Row 21's Files cell: PASS.
   - For C144 only, it adds `evidence/feasibility-js.py`, `tests/tools/test_feasibility_javascript.py` and `evidence/tdd-slice-21.md`.
   - For a C145 fix, it allows the fixture source strings of `tests/tools/test_regress_javascript.py`.
   - Rows 22 and 23 carry the same C145 clause, and the "Slice 21 interfaces" Changes paragraph names both.
5. Witness (6) is executable: PASS.
   - `PY` is `.venv/bin/python` (`04-slices.md:150`), and `time` is in row 21's tool list.
   - `JS_REQUIRED` turns a missing engine or node into an error, through `needs_all` (`test_feasibility_javascript.py:13`).
   - The `- c144:` line has a fixed form. See N2 for the missing bound.
6. T50 is the per-role timing check: PASS.
   - `test_feasibility_javascript.py:358-360` asserts one `rule-test poi-<role>: … failed 0` line per committed `rules/javascript/poi-*.yaml` (C131).
   - No other test reads a `rule-test` line (grep), so skipping the timing elsewhere weakens no assertion.
7. A switch can skip the timing: PASS. `feasibility-js.py:726-760` (`rule_tests`) is one call at `:818`, after measurement, and the GO/STOP verdict at `:822` does not read its lines.
8. The cache precedent exists: PASS. `stop_run()` is `functools.lru_cache`'d (`test_feasibility_javascript.py:282-287`), and two more cached helpers are at `:254` and `:473`.
9. The T48 rewrite is plausible: PASS (reasoned, not run).
   - `HANDLER_TS` is at `test_regress_javascript.py:124-129`; line 128 is `exec(String(req.headers['x-cmd']))`. T48's literals are at `:193-196`.
   - `globalThis.String` is mapped propagator/format (`maps/javascript.yaml:571`), so with `String(...)` the site count rises from 3 to 4.
   - An untagged template literal has no symbol. Nothing in `jsmap.js`'s oracle refers to template expressions except its `#literal` rule (`jsmap.js:39`). `build/lang/javascript.py:996-1001` says skip_literal's `"..."` matches only a template literal with no substitution. `child_process.exec` (`maps/javascript.yaml:45`) has no skip_literal in any case. `globalThis.String.*` and `TemplateStringsArray*` are excluded (`maps/javascript.yaml:1630,1635`).
   - So `` exec(`${req.headers['x-cmd']}`) `` should keep exec (1 site) and headers (2 sites) on line 4. The expected values stay 3/1 and 3/3, `source-sink map 0` and `source-sink +overlay 1`.
   - The template's type is `string`, so `exec`'s argument still type-checks.
   - This was not run. C145 itself requires a run of the changed test showing every asserted value unchanged.
10. Gate 4 stage dimensions: PASS.
   - The witnesses are falsifiable on correctness (see N2 on the timing bound).
   - No Engineering-targeted deferral is open, and no Gate 3 invariant is newly deferred.
   - Gates 1–3 dimensions: not applicable; they are approved and unchanged.

## Limitations
- SMTC is UNHEALTHY in this repository, as stated by the dispatching agent; no doctor verdict was supplied. Evidence came from native reads, grep and git only (Manual tier). No SMTC leg was run.
- No test, `make` or router command other than `gate-qa track` and `seal` was run. The T48 rewrite and the C144 saving are reasoned, not measured.
- The profile and the T48 failure figures are taken from the plan text (N3).
