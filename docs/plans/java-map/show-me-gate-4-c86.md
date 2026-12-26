## What problem do we have?
Slice 10 (lang, reflection, code loading, scripting and compiler) has every one of its 6,785 ids decided, 263 mapped. But `make check` fails on two causes that C75's fix scope cannot reach (slice-10.md, Blockers). Unit reports `FAILED (failures=8, skipped=113)`:
- **T41 pins progress.** `tests/tools/test_crosscheck_java.py` runs the cross-check against the live `maps/java.yaml`. It expects `java.lang.ProcessBuilder`, `Runtime` and `Runtime.getRuntime` to be unreviewed, so classifying them fails 7 tests.
- **No shadowing guard on `java.lang` simple names.** Slice 8 mapped `java.io.IO.readln` and slice 10 mapped `java.lang.IO.readln`. Now `import java.io.IO; IO.readln();` gets both ids, which fails T23's generated-fixture test and `java/poi-source generated/poi-source/01.java`. In Java, the single-type import shadows `java.lang.IO`, so the second id is wrong.

## How will we solve it?
C86 is a routing Gate 4 update. You answered "agree": widen slice 10 instead of adding a slice. Slice 10's Exact files gain:

```diff
  for a C75 fix only: `build/lang/java.py`, `tests/tools/test_lang_java.py`,
    `tests/java/poi-*.java`
+ for C86 only: `tests/tools/test_crosscheck_java.py` (T41 on a fixed
+   scratch map) and, in `build/lang/java.py` and
+   `tests/tools/test_lang_java.py`, the `java.lang` shadowing guard and
+   its test T49
```

- (1) T41 runs the cross-check on a fixed scratch map it writes itself. No tool code changes.
- (2) A guard in `build/lang/java.py` stops a `java.lang` simple-name form from matching in a file whose single-type import names another type with that simple name.
- The label review (C81) reviews both changes as code.

**What stays the same:**
- No other scope widens. A later fix outside C75's files is still its own slice.
- Go/Python generated files stay unchanged (T26). The other Java forms stay unchanged except where the guard applies.
- No other slice's row, witness or dependency changes. The 7 -> 20 chain is unchanged.

## How will we confirm it is solved?
All of this is planned. Nothing has run.

```text
`import java.io.IO; IO.readln();`
  -> only java.io.IO.readln       -> new T49, red first, green after
T41 on its own scratch map
  -> passes                       -> make check
whole slice
  -> failed=0                     -> classification witness, N=10
Go/Python unaffected
  -> empty diff                   -> regress diff (C59), T26
```

Recommendation: approve. It is the smallest change that unblocks slice 10 without editing the map against its meaning. The guard only drops ids that Java's own import rule shadows, so it can only remove wrong ids. Gate QA found no blocking issue.

Limits:
- N8: `make check` is not verbose. QA suggests quoting a `test_T49_... ok` line and the red/green tdd line in slice-10.md.
- N9: for a nested type such as `Thread.State`, the guard should check the top-level name (`Thread`).
- N10: Go/Python are checked through the regress diff (4), not slice 7's generated-file byte diff.
- QA did not run `make check` or regress, and did not test the guard against the engine.
- Rejected map-side alternatives: exclude `java.lang.IO.readln` (untrue: it reads stdin), or re-decide `java.io.IO.readln` (confirmed, C84).

Status: slice 10 is blocked at witness block (2). sf-gate-qa is READY (`gate-4-qa.md`), and `router gate-qa verify` returned READY. READY is not your approval.

Sources: 04-slices.md (C86, slice 10 row, Slice 10 interfaces); gate-4-qa.md (N8-N10); evidence/slice-10.md (Witness results, Blockers).

Approve the Gate 4 update (C86), or what should change?
