# Gate 3 QA
## Verdict
READY

## Questions and findings
No blocking finding. R3, R4, R6, N1 and N2 from round 2 are resolved, and so are round 2's minor notes (i) and (iii). R1, R2, R5 and R7–R10 stay resolved. Eight non-blocking notes (M1–M8) follow. All are small edits to 03-program-design.md, and none needs a user answer. No user question is open.

- R3 (resolved) Each named check is now in the right Checks line: `javadeps.py` lists T38 (03:94), `surface_java.py` lists T42 (03:105), the feed/corpus/test-rules contract lists T39 (03:143) and the oracle lists T45 (03:79).
- R4 (resolved) The oracle declares `oracle --print-options --classpath CP`, which prints the exact javac option list one option per line and exits 0 without compiling (03:73). T9 asserts that list element by element, `--release 27` included (03:201). The test now has a declared seam.
- R6 (resolved) C50 (03:24):
  - Part (1) quotes 02:20 exactly: "feed/compose list files with escapes outside literals".
  - Part (2) quotes 02:39's Failures line "A JDK whose fingerprint differs from the surface header's stops `make surface-java`". It explains that `make surface-java` compares against a pinned `JAVA_FINGERPRINT` because it writes the surface header itself, so comparing against that header would be circular (T42).
  - Parts (3) and (4) are unchanged and accurate.
- N1 (resolved) T45 (03:237) runs the oracle with four classpath entries: one outside `--jars`, one under `--root`, a jar under `--jars` whose manifest has `Class-Path`, and a relative entry. It expects exit 1 before javac starts, with empty stdout. The oracle's Checks name T45 (03:79). Gate 2 C16's "Nothing under `corpus/` is ever a classpath entry" (02:14) now has a check.
- N2 (resolved)
  - (a) The `surface_java.py` caller example passes `--previous`/`--keep` only when the surface exists: `$$( [ -f $(JAVA_SURFACE) ] && echo --previous … --keep … )` (03:104). This matches 03:98, and the Makefile follows it (03:147).
  - (b) The surface-mode caller example uses the C41 allowlist and an explicit launcher `--class-path "$EMPTY_DIR"` (03:69): `env -i PATH=/usr/bin:/bin HOME TMPDIR LANG=C.UTF-8`.
- Minor (i) (resolved) T14 now expects a spans line "whose `other` column is `1`" (03:206), matching C51's bare-count column.
- Minor (iii) (resolved) The `build/lang/java.py` contract declares `surface_fingerprint(path) -> str` and `canonical_fingerprint(vendor, runtime, ctsym_sha, modules_sha) -> str` (03:110).
- M1 (note) T45 asserts that "a relative entry" exits 1, but the oracle's Rejects (03:76) name only "not a regular file under the jar directory or resolves under the corpus root". A relative entry that resolves under `--jars` from the working directory is refused only if the check is lexical. Add "a relative entry" to 03:76. T45 already fixes the behaviour at the seam.
- M2 (note) C50 writes `\\u` and `\\u0022` inside code spans (03:24), and these render with two backslashes. Under JLS 3.3, two backslashes before `u` are not an escape, which is the opposite of what the row means. Write `\u` there, as C47 (03:21) does.
- M3 (note) The oracle's own C48 promise is to write `OUT.tmp`, rename it on full success and always create the file (03:75). Its only named check is T39 (03:79), and T39 uses a stub oracle (03:232). No row runs the real oracle on a fixture without `@SuppressFBWarnings` and asserts a spans file holding only `#spans\t1`. This is non-blocking because every failure mode is fail-closed: `regress-java` deletes old side files first (03:148), a failed oracle stops the run, and floor refuses a missing spans file (T30). T7 or T14 could carry the assertion.
- M4 (note) C45 (03:19) still says "a per-line `other=N` count", while C51 (03:25) and T14 (03:206) define a bare-count `other` column. Align C45's wording.
- M5 (note) The embedded threat model (03:247-465) calls itself verbatim. It matches evidence/threat-model-2.md apart from two things: heading levels, and the C16–C23 table's first column relabelled from `C16` to `Gate 2 C16` (03:418-425). The relabel disambiguates without changing meaning. Either say so or keep the original labels.
- M6 (note) The `Makefile` line in `## Files` (03:47) omits the `java-fingerprint` target and the `JAVA_FINGERPRINT`, `JAVA_SURFACE`, `JAVA_DEPS` and `JAVA_LOCKS` variables that 03:146-147 define.
- M7 (note) TJ14's verification property says a lowercase `meta-inf/manifest.mf` holding `class-path:` is refused "by `fetch` and by the oracle" (03:391). T16 covers `fetch`. T45's manifest case does not say lowercase. The oracle uses `JarFile.getManifest()`, which is javac's own parser, so the property holds either way.
- M8 (carried, note)
  - Round 2 (ii): C51's `0/0` line leaves the percentage text unstated. Today's precedent is `0/0 (no markers in scope)`, `tools/floor.py:81`.
  - Round 2 (iv) is a Gate 4 obligation. The invariants at 03:240 and 03:243 rest partly on sources that a likely slice plan spreads over several slices: C41's scrub in `surface_java.py` and `regress-java`, and C42's `#jdk` check in `recall.py`. Gate 4 must put those sources in the deferred slice's Exact files, or defer each invariant to the slice where its last source lands.

## Checked dimensions
- **Subject completeness, readability, freshness: met.**
  - 01, 02 and 03 hash to the prepared review state: a6ce023…, 4254a7f… and 335b362….
  - 03 changed since round 2, which reviewed f59e827…. 01 and 02 are unchanged.
  - Tracked before reading: all three Gates and the evidence closure, namely grounding-3, impact-3, impact-3b, red-team-3, threat-model-2, gate2-measurements, probe-1, probe-2, threat-model-1, red-team-1, research-1 and repository-structure.
  - Also tracked: the relied-on sources. These are `Makefile`, `corpus.yaml`, `tools/{feed,corpus,recall,floor,compose,limit}.py`, `tools/{test-rules,scan}.sh`, `build/{validate,common,surface_python}.py`, `build/lang/python.py` and `tests/tools/test_{corpus,feed,recall,floor,validate,regress}.py`.
  - `git status` shows none of these sources modified.
  - Spot checks of the cited source lines agree with the design: `recall.py:39,68,74,82,95,121,134-135`, `floor.py:81`, `validate.py:23-31,61`, `Makefile:23,38`, `test_feed.py:31`, `test_validate.py:43-44`, `python.py:58-61`, `common.py:81,87,113` and `compose.py:44`. The expected text `no in-scope .py files` sits at `test_corpus.py:234`, one line past the cited 229-233, which does not matter.
  - Planned outputs are planned, not missing: JavaMap.java, javadeps.py, surface_java.py, lang/java.py, make-lock.sh, the locks, feasibility.py, crosscheck-java.py and the new tests.
- **Clarification inventory: met.**
  - C31–C52 (22 rows) are all Gate 3, resolved, target none, and each names its decision source.
  - C49 is a user answer (Gate 3 grilling Q15). Per the packet, the row is the record.
  - Gate 1's deferrals C3 and C8–C11 were resolved at Gate 2 under their original IDs. No incoming deferral targets Gate 3.
  - The packet reports that `router check` found nothing.
- **Gate 3 files, interfaces, flow: met.**
  - Every file in `## Files` has a contract or is generated.
  - Each contract states its declaration, inputs, returns, rejects and effects.
  - The call stack (03:176-188) covers every caller → operation edge.
  - Two earlier contradictions are gone: the first-run surface bootstrap (N2a) and the caller-environment example (N2b).
  - No hidden implementation decision was found. Private algorithms, such as how `--print-fingerprint` obtains the fingerprint, are left free, as the protocol allows.
- **Gate 3 test plan: met.**
  - T1–T45 each have a name, a seam (a CLI, function or Makefile target declared in a contract), an input and an observable assertion. Each is marked as an example, and no property library is needed.
  - Every Checks line names the rows that test that module (R3).
  - T9's seam is declared (R4), and the oracle's classpath refusals have T45 (N1).
  - The residual gaps M1, M3 and M7 are non-blocking.
- **Gate 3 repository evidence: met.**
  - grounding-3 is the repository view for the build and tools layers.
  - impact-3 covers `vkey`, `NAME_KINDS`, the surface readers, the schema, `recall.py`, `floor.py`, `corpus.files`, `test-rules.sh` and the Makefile.
  - impact-3b covers `feed.is_test`, `feed.main`, `validate.validate` and `corpus.load`.
  - `.gitignore` and the two test files have a stated reason (03:478).
- **Gate 3 invariants and spec dispositions: met.** 03:240-245 use only the declared forms:
  - four `deferred to slice 2: source absent`;
  - `existing check: Makefile: drift`;
  - `one-off: \`Makefile\``.
- **Gate 3 threat model: met.**
  - It is present and matches threat-model-2 apart from M5.
  - D9–D16 map to C41–C48, and Decision 1 is C49.
  - The TJ9–TJ16 verification properties are carried into rows T6, T10, T14, T16, T17, T28, T30, T31, T36–T39 and T45.
- **Gate 2 consistency: met.**
  - C50 records the four Gate 2 changes with exact quotations (R6).
  - `JAVA_HOME :=` keeps C20's pin (R7).
  - C32 follows 02's recall row (R1).
  - The categories added to 02:53's `#count` list are `unresolved`, `constant`, `array-member` and `refused-path`. They extend it without contradicting it.
- **Round-2 carry-overs.**
  - R1 is still resolved. The recall contract has no function-value clause (03:127-133), and C32 says nothing is a function value (03:6).
  - R2 is still resolved: 03:124, 03:140-141, 03:478 and T44 (03:236), named in 03:143.
  - R5 is still resolved: see the invariants dimension above.
  - R7 is still resolved at 03:146.
  - R8 is still resolved: C52 (03:26) and T32 (03:225).
  - R9 is still resolved: C51 (03:25).
  - R10 is still resolved: C36 counts 24 keys (16 + 11 − 3).
- **Go/Python byte-identical: met by design.** T26 guards it, and T44 pins feed's Go branches before the change.
- **Red Team: met.** red-team-3 came before this review, and its six findings remain resolved in the current text:
  - 1: `#count constant` and `array-member`, and T7;
  - 2: the entry-based `receivers` and T25;
  - 3: the podman argv order and T38;
  - 4: the seams, meaning the `fetch` hooks, `JAVA_LOCKS`, `--jars` and `*.tmp`;
  - 5: positive controls in T10 and T36, and T40;
  - 6: C50, the module column, the crosscheck contract with T41, T9's categories, T16's `.sha1` check, T42 with `JAVA_FINGERPRINT`, and C40.
- **Gate 1-, 2- and 4-specific dimensions: not applicable.**

## Limitations
- **SMTC:** the packet reported SMTC broken in this session, so no SMTC leg ran and no `sf-smtc-doctor` verdict was supplied. All evidence comes from native reads (`cat`, `sed`, `grep`, `diff`, `shasum`) of tracked files, as the packet directed. The tier is Manual: there is no graph evidence, and callers come from impact-3 and impact-3b and from direct reads.
- **No execution:** no tests, programs, engine, JDK or podman runs were made. Claims about JDK, podman and engine behaviour rest on the cited evidence.
- **Router check:** `router check` was not re-run successfully. The absolute plan root was refused with `PATH_REJECTED`, and the packet's report that it found nothing is relied on.
- **Round-2 report:** the previous `gate-3-qa.md` was read only for its list of findings, never as evidence.
