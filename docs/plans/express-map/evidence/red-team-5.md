# Red Team 5 — Gate 4 slice plan (sf-red-team)

**Review kind:** red-team
**Verdict:** NEEDS REVISION
**Review:** independent
**Subject:** slices `docs/plans/express-map/04-slices.md`=0e1af10eb75439e4a7ca3279a41e84dc9259c6c6652b171232a15dcbd62ca82c; `01-product.md`=352960b01bac214595e321774a9ba126711b5dfe803264f86897ccb83bf72b40; `02-architecture.md`=570b5bce08ac08af059ee093040de4125b473fcc1d9299b47b028e5fbc0fda64; `03-program-design.md`=7bd661e269dc88478a3b129ea0801531c8e42c8f7aeb23224ca4f4bfa5535143 (HEAD 91d2394)
**Bottom line:** The plan is sound in its order, its row assignment and its C72 snapshot design. But the "nothing moved" checks in slices 3 and 4 fail even when the work is correct. Slice 1's witness leaves out the dependency refetch that the regress needs after the lock changes. The security reviews never cover the three High threats of threat-model-1. The "read every hit" check counts lines without knowing which functions they name.

**Findings**

1. **BLOCKER: the slice 3 and slice 4 "nothing moved" checks always fail.**
   - **Lens:** Verifiability.
   - **Location:** Slice 3 witness (1), lines 135–136; slice 4 witness (1), line 149 (E23).
   - **Evidence:**
     - Slice 3 runs `git diff --exit-code $B HEAD -- rules tests/go … tests/javascript coverage`.
     - `tests/javascript/oracle/` exists at `$B`, and slices 1 and 2 add `tests/javascript/oracle/express/` (and its `shapes/`). Slice 2 also adds `coverage/javascript-ext-express-api-surface.txt` and `coverage/express-4x-supplement.txt`.
     - Slice 4's line 149 also names `tests/javascript`.
     - Slice 3's line 135 (`git status --porcelain -- rules tests coverage | grep -v '^??'`) also counts the slice's own modified `tests/tools/test_*_javascript.py` files whenever it runs before commit.
   - **Consequence:** E23 cannot pass on correct work, in either state. Engineering will improvise the check.
   - **Fix:** Limit both diffs to the outputs that must not move, or exclude the paths slices 1–2 add:
     - limit to `rules/go rules/go-ext-* rules/python rules/java rules/javascript tests/*/generated` plus the hand fixtures `tests/javascript/poi-*`;
     - or exclude `':!tests/javascript/oracle/express' ':!coverage/*express*'`.
     - Limit line 135 to `rules tests/*/generated coverage`.

2. **MAJOR: slice 1's regress cannot run after the lock changes.**
   - **Lens:** Dependencies.
   - **Location:** Slice 1 witness, between (3) and (5).
   - **Evidence:** Slice 1 changes `verdaccio.lock`, dropping 9 lines. `regress-javascript` runs `jsdeps.py verify $(JS_LOCKS)/$c.lock $(JS_DEPS)/$c` (Makefile:420). `verify` raises when the manifest's `lock` lines differ from the lock's (`tools/jsdeps.py`, the `locked != {…}` check). The witness only runs `make js-tool`.
   - **Consequence:** (5), the regress diff (E5, Least confident 1), stops at "deps failed" on correct work. It can pass only after an unlisted manual step.
   - **Fix:** Add `make js-deps; echo "exit=$?"   # exit=0` after (3). The network dependency is already listed.

3. **MAJOR: the security reviews never cover threat-model-1's High threats.**
   - **Lens:** Security.
   - **Location:** C75; the Reviews column for slices 1, 4 and 11.
   - **Evidence:**
     - C75 scopes slice 1 to TEX15 and TEX11, slice 4 to TEX12–TEX14, and slice 11 to TEX16.
     - Slice 1 implements the mitigations for TEX1 (High: closure drop, refusal, exactly one copy, exit 4), TEX2 (High: the per-corpus major and the set assertion), TEX3 and TEX5 (High: the per-map filter must not hide a failure, exit 3).
     - Slice 4 implements TEX6 (the cross-map credit). Slice 11 implements TEX7.
     - Only TEX8 appears, on slice 5.
     - TEX10's control (`corpus.py express` checked against the lock, E42b/E42c) also lands in slice 1, but is first in scope at slice 5.
   - **Consequence:** A bounded security round on slice 1 is told to look at the two lowest items. The main integrity controls ship unreviewed and slices 2–5 rely on them.
   - **Fix:** In C75, add TEX1, TEX2, TEX3, TEX5 and TEX10 to slice 1, TEX6 to slice 4, and TEX7 to slice 11.

4. **MAJOR: the "every new source-sink function read" check counts lines, using a number from the code under test.**
   - **Lens:** Verifiability / Hard bar (C4 (3)).
   - **Location:** Witness lines 161–162 (slice 4), 196–197 (slice 5), 250–251 (slices 7–10), 291–292 (slice 12).
   - **Evidence:**
     - `n` comes from `compose.py --by-origin`, which is new in slice 4 and is the code under test.
     - The check is only that the count of `- read:` lines equals `n`, so duplicate or wrong-function read lines pass.
     - The pm2 scope is inconsistent: slices 4 and 7–10 sum Express/mixed over every corpus, while slices 5 and 12 count only verdaccio's Express/mixed plus growthbook's total, so pm2 drops out.
   - **Consequence:** C4 (3) can be declared met while some functions were never read, and no witness would fail.
   - **Fix:**
     - Require `- read: <file>:<function_line> <function>`.
     - Derive the new-function set independently: diff the existing `source-sink-overlay.jsonl` function keys against the same keys saved in the baseline snapshot, plus all of growthbook.
     - Check it with `comm` against the read lines, using one corpus scope in every slice.

5. **MINOR: the completion and invariant checks are looser than C73, C74 and C76.**
   - **Lens:** Coverage.
   - **Location:** Slice 12 witness (5), line 296; (6), line 299; the invariant block, line 61.
   - **Evidence:**
     - (5) collects open watches from slices 4–11 only, so an open watch in slice-12.md itself passes.
     - (6) runs `make check` at the default 600 s, while C73 sets slice 12 to `RULE_TEST_SECONDS=300`.
     - The invariant grep counts K lines of any name, not the named invariants from C74.
   - **Fix:** Add `$S` to the open-watch scan, add `RULE_TEST_SECONDS=300` to (6), and grep each invariant name from C74.

6. **MINOR: E44 and E45 are assigned to both slice 4 and slice 5.**
   - **Lens:** Coverage.
   - **Location:** Slice 4 rows (line 151) and slice 5 rows (line 200).
   - **Evidence:** In slice 4, E44's 03 expectation (`verdaccio growthbook`) cannot hold. C78 (5) refines it, but one test method then asserts two different expectations over time.
   - **Fix:** Name slice 4's version in C78 (5) (e.g. E44 asserts the list equals the `corpus.yaml` corpora with `express:`, which needs no change in slice 5), or move E44 and E45 to slice 5 only.

**Checked clean**
- **Dependencies:** C78 (1)'s Express ids from the fixture surface until slice 2 work. The C9 rows are extracted in slice 1 step (0) from the baseline `oracle.tsv`, which the snapshot leaves in place, before any product change. The seed map arrives at slice 4, together with overlay and recall support. growthbook comes in slice 5, before feasibility in slice 6.
- **The C72 hash is sound:**
  - feed's `rule` is `check_id.split(".")[-1]`, so every Express map rule (`poi-javascript-ext-express-…`) and Express overlay rule (`overlay-poi-javascript-ext-express-…`) is filtered out, and no Node id contains that text.
  - feed's de-duplication keys on (file, line, end_line, api, role) and drops only overlay records. An Express record carries an `express.*` api, so it cannot remove a Node record.
  - The floor lines stay 0/0 on pm2 and verdaccio.
- **The hyphenated make variable works:** GNU make (3.81 too) accepts hyphens in command-line variable names. It must stay a make argument, never a bash `VAR=… make` prefix, and the recipe must expand it at make time rather than through the shell's `$$n`.
- **Risk order:** C27's order is kept. Slice 4's regress already prints `c9 overlay` and `claimed map-alone` on verdaccio, two slices before the GO/STOP.
- **Foundations:** The surface, the readers, `parse_callback` and the generator forms all come before the code that uses them.
- **Sizing:** Slices 1 and 4 are large but each is one coherent increment. The lock change, the pinned typings and E5 are truly coupled.
- **Hard bar:** Slice 12 (2) and (3) compute both C29 bars from the regress output on each Express corpus and on the 65 rows (≥59/65, claimed ≥0.9 with C>0, awk failing safe on 0). The recall TOTAL format (`oracle sites N, found M`, recall.py:366) matches the sed.
- **All other rows:** E1–E49 and their lettered sub-rows are each assigned. Every deferred invariant closes in the slice 03 names (slice 1 K=4, slices 2–4 K=1).
- **The probe map:** it can be built outside `rules/` through `generate.build(map, out_root)` (generate.py:84).

**Threat model:** MODELED (supplied in 03, `evidence/threat-model-1.md` and `evidence/threat-model-2.md`; applied in finding 3).

**Limitations:**
- Tier: Manual. The evidence is file and text reading of the Makefile, `tools/feed.py`, `tools/jsdeps.py`, `build/generate.py`, `build/coverage.py`, `tools/recall.py` and `tools/test-rules.sh`. Nothing was run, as the packet required.
- SMTC receipt: `smtc` (all legs) was not run; the packet says SMTC is unhealthy and forbids it. The native read-only fallback was used instead, at reduced evidence.
- Whether the C63/C34 changes keep verdaccio's `declare-global` and `not-in-surface` counts byte-identical is left to E5 at the tracer and not judged here.

Files: <repo>/docs/plans/express-map/04-slices.md, <repo>/Makefile, <repo>/tools/jsdeps.py, <repo>/tools/feed.py, <repo>/docs/plans/express-map/evidence/threat-model-1.md
