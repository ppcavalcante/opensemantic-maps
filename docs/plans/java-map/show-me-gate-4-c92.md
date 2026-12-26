## What problem do we have?
The rule-test cost watch (C75, C83) has nothing left to act with. The slowest rule-test file grew from 72 s (slice 8) to 132 s (12), 136 s (13), 170.60 s (14) and 202.77 s (15, `poi-sink/02.java`; slice-15.md Limits 11). That is over the 200 s trigger and at 68% of C83's 300 s limit, and slices 16-18 still add rules.
- `FIXTURE_BUDGET` in `build/lang/java.py` cannot be lowered within C75's fix scope.
- T46 in `tests/tools/test_generate_java.py:66` pins `fixture_items(394011) == 101`, which holds only for budgets from 39,795,111 to 40,189,121 (slice-15.md Deviations 2).

## How will we solve it?
C92 is a routing Gate 4 update. You answered "agree": widen slice 16 instead of adding a slice. Slice 16's Exact files gain:

```diff
  for a C75 fix only: `build/lang/java.py`, `tests/tools/test_lang_java.py`,
    `tests/java/poi-*.java`
+ for C92 only: `tests/tools/test_generate_java.py` (T46's cap test on the
+   formula) and `FIXTURE_BUDGET` in `build/lang/java.py`
```

- (1) T46's cap test checks the formula, `fixture_items(n) == max(1, FIXTURE_BUDGET // n)` and never 0, with no literal that pins the budget's value or a floor under it. Red first against a lowered budget.
- (2) `FIXTURE_BUDGET` is lowered until every Java rule-test file passes within 200 s.
- The label review (C81) reviews the T46 change and the budget change as code.
- After this, a later slice lowers the budget within C75's existing files.

Also in this update: C93 records your "continue": slice 15's judgement calls 1-29 are confirmed as listed, the departures in calls 2, 4, 19, 21 and 26 as departures. No map change before slice 16. It rides in the same commit, as C85 did with C86.

**What stays the same:**
- No other scope widens. A later fix outside C75's files is still its own slice.
- Go/Python generated files stay unchanged (T26). C83's 300 s check is unchanged; the 200 s check is for slice 16 only.
- No other slice's row, witness or dependency changes. The 7-20 chain is unchanged.

## How will we confirm it is solved?
All of this is planned. Nothing has run.

```text
T46 on the formula, budget lowered
  -> red first, then test_T46_ lines ok -> make java-test, T46's tdd line
every rule-test file
  -> exit 0, failed=0, 0 timed out      -> RULE_TEST_SECONDS=200 tools/test-rules.sh
each Java rule-test file's time
  -> recorded in slice-16.md            -> per-file /usr/bin/time -p "$OG" scan loop
whole slice
  -> witness blocks (1)-(5) pass        -> classification witness, N=16
Go/Python unaffected
  -> empty diff                         -> regress diff (C59), T26
```

Recommendation: approve. It is the smallest change that gives the cost watch a lever again: one test moves from one budget's value to the formula, and the bound is shown by a command that already exists. Gate QA found no blocking issue.

Limits:
- N3: the formula test repeats the implementation; the time calibration now rests on the 200 s and 300 s checks.
- N5: the timing loop covers only generated Java fixtures (`tests/java/generated/*/*.java`), and `OG` is named in words. The runnable form `OG=$(bash -c 'source tools/_common.sh; resolve_engine')` goes to the slice 16 implementer.
- N6: lower the budget with headroom. 200 s is just under today's 202.77 s, and timing rises under load.
- Gate QA timed Python's largest rule-test files at 57.36 s and 26.61 s, so the 200 s check binds only Java. QA did not run `make check` or the full 200 s command.

Status: Gate 4 is in progress for C92 and C93. sf-gate-qa round 1 was REVISE (R1: the 200 s bound had no command; R2: no reviewer named for the T46 change), both fixed; round 2 is READY (`gate-4-qa.md`), and `router gate-qa verify` returned READY. READY is not your approval.

Sources: 04-slices.md (C92, C93, slice 16 row, Slice 16 interfaces); gate-4-qa.md (R1, R2, N3, N5, N6); evidence/slice-15.md (Limits 11, Deviations 2); tests/tools/test_generate_java.py:66.

Approve the Gate 4 update (C92), or what should change?
