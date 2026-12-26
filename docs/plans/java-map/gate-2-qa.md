# Gate 2 QA
## Verdict
READY

## Questions and findings
Blocking: none. Round 3 confirms that F1, F2 and F3 are resolved. R1–R7 and N1 stay resolved. No new blocking inconsistency was found.
- F1 resolved. C19 (02:17) now ends "hashes the jar directory before and after the run and fails on any change", which matches threat-model-1 D4(g) (threat-model-1.md:87). Failures (02:41) lists "A jar directory whose digest changed during the run fails `regress-java` (C19)".
- F2 resolved. The Fit oracle/surface row (02:48) lists "whether the name is a preview API at N (C30)". The `surface_java.py` row (02:49) says "`preview=` lists every release in which the name was a preview API, e.g. `String.formatted` preview in 14". Flow step 5 (02:71) runs "floor (C11) over the oracle's declaration-spans file".
- F3 resolved. C25 (02:23) now also measures on fixtures "the engine's handling of canonical nested names (`Map.Entry`, `Thread.State`, C14) and of code behind a `\u` escape (C22)", recorded as ENGINE-NOTES §9b. C14 (02:12) and C22 (02:20) point to C25, and C25 now lists both measurements.
Non-blocking observations (no revision required):
- O1: Flow step 5 (02:71) still says "with `-proc:none`" and not C16's full option list. C16 (02:14) governs, and round 2 marked this optional.
- O2: the digest check runs after the run, so `regress-java` can print numbers before it fails on a changed digest. The target still exits non-zero, as Python's `pip freeze` check does. Flow and the Makefile row (02:58) leave out every guard (fingerprint, environment, digest). C19 and Failures own them, so this is a consistent omission, not a gap.

Details:

**F1** — C19 (02:17) and Failures (02:41).
- threat-model-1 D4(g) (:87) says "`regress-java` hashes the jar directory before and after the run and fails on any change". The TJ3 verification property (:120) says the digest is the same before and after.
- C19 now carries both halves. Failures has its own bullet with the caller outcome: `regress-java` fails.

**F2** — Fit 02:48 and 02:49, and Flow 02:71.
- The surface mode now reports the preview flag per release. probe-1:20 reads it from javac's `PREVIEW_API` symbol flag, and the prototype `SurfaceProbe.java:19-21` emits a `preview(Y/N)` column.
- The merge rule now gathers every preview release instead of using the newest-release detail. `String.formatted` agrees with probe-1 §5 (:203, :213): it is a disabled preview API at 14 and compiles at 15.
- Flow step 5 names the floor's input as the oracle's declaration-spans file. This agrees with the floor row (02:54) and Data (02:65).

**F3** — C25 (02:23).
- Both measurements are named, with their C-row links, beside the per-form shape fixtures.
- Data (02:65) covers them as "the feasibility fixtures of C25". The TJ7 oracle fixture is listed separately.
- ENGINE-NOTES has §9 and §9a but no §9b yet (`grep` of the headings). §9b is a planned output, not missing evidence.

Round 1 items, rechecked against the current bytes:
- R1 resolved. The corpus scope (02:58) uses literal prefixes, and `corpus.py:99-102` reads a trailing `/` as `startswith`. At 794e4799, `git ls-files` gives 205+50+12+3 = 270 under the four Stapler prefixes, out of 345 `.java` files.
- R2 resolved. C8 (02:6) gives `java.security` 44 and `javax.crypto` 6 to remoting and "0 of either" to Stapler, which matches probe-2 §4 (:171-172).
- R3 resolved. Failures 02:37-43 carry C16's environment refusal, C19's jar checks and digest, C20's fingerprint and C21's crash/limit/OOM and error-file failure. External 02:84 names the environment variables. Disk 02:78 is dated and names its command.
- R4 resolved.
  - C18 (02:16) carries the XXE-safe parsing.
  - C19 carries the `.`/`..` segment rule, derived file names, the `Class-Path` refusal and now the digest failure.
  - C22 (02:20) carries corpus-text-as-data and the ENGINE-NOTES limit.
- R5 resolved. C14 cites probe-2 §1 and C25, and C25 now lists the shape (F3).
- R6 resolved. The oracle row has `returns=`/`type=`, preview and the spans file. The merge row names the release for `returns=`/`type=` and the rule for `preview=`. Flow names the spans file.
- R7 resolved. C30 (02:28) is a user clarification, resolved, with source "user answer, Gate 2 grilling Q14". It follows C4 (01:10), and its Fit propagation is now complete (F2).
- N1 resolved. C9 (02:7), "0–9 wrong ids per project without jars (jsoup 0, remoting 0, Stapler 2, Compress 1, JMeter 9)", matches probe-2 §3.1 (:101-107).
## Checked dimensions
- **Subject completeness, readability and freshness:** pass.
  - The subject is 02-architecture.md. 01-product.md is approved: Gate 1 APPROVED 2026-09-29, commit a36a0be.
  - The seven evidence documents are regular and readable: repository-structure, probe-1, probe-2, research-1, threat-model-1, gate2-measurements and red-team-1.
  - Relied-on sources were also read: probe-1/SurfaceProbe.java, probe-2/JdkOracle.java and MANIFEST.txt; the tools, build, schema and Makefile paths that Fit cites; corpus.yaml, ENGINE-NOTES.md and CLAUDE.md; python-surface-gaps crosscheck-static.py; the python-map and python-surface-gaps 02-architecture.md precedents.
  - All 30 files were tracked (`gate-qa track`, TRACKED 30) before they were read.
- **Clarification inventory:** pass.
  - There are 30 rows: C3, C8–C30. Each has an ID, a class, a status, an owner, a target and a decision source.
  - `router check --plan-root docs/plans/java-map` returns `findings: []`.
  - The user answers are Q7–Q14, each used once: C10 Q7, C3 Q8, C12 Q9, C9 Q10, C8 Q11, C11 Q12, C24 Q13, C30 Q14.
- **Gate 1 technical deferrals imported and resolved at Gate 2:** pass. C3, C8, C9, C10 and C11 keep their Gate 1 IDs, are `current-Gate decision`, resolved, with values.
- **Gate 2 grounded fit, interfaces, flow and constraints:** pass.
  - Every responsibility has a Fit owner with reuse/change/new and a line-cited reason. The citations were spot-checked against the current bytes:
    - `recall.py:31,35,39-59,74,76-99,121-158`;
    - `corpus.py:99-102,127,214`;
    - `scan.sh:28-44`;
    - `floor.py:28,37-44`;
    - `feed.py:91-98,159-162`;
    - `test_regress.py:6-7,124-125`;
    - `Makefile:17-18,132`;
    - `common.py:128-141`;
    - `python.py:81-100`;
    - `ENGINE-NOTES.md:291`.
  - Capabilities, Failures, Flow, Data and External agree with the rows.
- **Evidence agreement:** pass.
  - C3's 33 modules match probe-1 §4: 7 tool, 9 application, 7 borderline, 4 incubator and 6 SE 8 modules.
  - C8's counts match probe-2 §4 and §5. C9's wrong ids match probe-2 §3.1.
  - C30's 22 preview types in 27 match probe-1 §2, and `String.formatted` in 14 matches probe-1 §5.
  - The M1 hosts and M2 podman match gate2-measurements, and Stapler's 270 files match `git ls-files`.
- **threat-model-1 D1–D8 as C16–C23, and the transferred risk as C24:** pass.
  - The mapping is one to one. D4(a)–(g) are all present in C19.
  - TJ6's scan contract is in the `scan.sh` row. TJ8's stats and `corpus.py` filters are in C22.
- **red-team-1 findings 1–6:** pass.
  - 1 → C25; 2 → C26; 3 → C27 plus the C13 "nearest public JDK supertype" wording; 4 → C28.
  - 5(a)–(f) → the corpus scope, `scan.sh`/`test-rules.sh`, floor spans, recall additions (including `excluded-module`), `test_regress.py` and Data fixtures, and `forms_for`/constructor reference.
  - 6 → C29. This round's edits reopened none of them.
- **Nothing outcome-affecting unsettled:** pass. No open or deferred row. The unvalued `-Xss` (C21) and the fixture contents are Gate 3 design detail, not outcome-affecting choices.
- **No conflict with Gate 1 C1–C7:** pass.
- **Red Team:** pass. It was required and completed before QA. The loop history reads hand→sf-red-team, sf-red-team→hand (complete), then qa starts.
- **Gate 1, Gate 3 and Gate 4 stage-specific dimensions:** not applicable.
## Limitations
- SMTC is broken in this session, as the packet states. No SMTC leg was run and no `sf-smtc-doctor` verdict was supplied.
  - All evidence is Manual tier: direct reads of the tracked files, plus read-only `git -C corpus/stapler rev-parse` / `ls-files`, a `grep` of ENGINE-NOTES headings and `router check`.
  - The verdict is not SMTC-backed. SMTC receipt:

  | Operation | argv (redacted) | Status | Outer/inner | Fidelity / truncation | Interpretation |
  |---|---|---|---|---|---|
  | search symbol / file read | not issued | unsupported (packet: "SMTC is broken") | n/a | n/a | Direct reads under the packet's instruction. Proposed next: `sf-smtc-doctor health` |

- No written transcript of the Gate 2 grilling exists. The rows are the record of the user's answers Q7–Q14.
- Two files were read as prior-review context only: the round-2 gate-2-qa.md, which the helper refuses as a review source, and 00-status.md, bookkeeping read for approval and loop state.
- These were not tracked:
  - `../opengrep/tests/semgrep-rules/java` lies outside the repository. Its counts (122 files, 24 qualified, 4 with imports) rest on repository-structure §5 and red-team-1 finding 4.
  - python-map C42/C72 are cited as precedents and live in python-map 03-program-design.md.
- remoting is not fetched locally. Its root `src/main/java/` layout rests on probe-2 §2.
- probe-2 measured 0 javac errors without `--release 27` and C16's options. C21 and C25 would expose any difference.
