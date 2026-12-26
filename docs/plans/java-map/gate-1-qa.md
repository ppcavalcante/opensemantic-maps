# Gate 1 QA
## Verdict
READY

## Questions and findings
Blocking: none. No user question is open.
- F14 resolved (01-product.md:8, :9, :28). C2's rule now holds in every release C4 covers, and C2 gives Java 8's surface as the packages `javac --release 8` allows. C3 measures 8-27 and places Java 8's packages, and it names `jdk.scripting.nashorn`. The non-goal covers Java 8.
- F13 resolved (01-product.md:10). The comparison with Python's rule is gone. The support fact is Temurin's and Corretto's, and Oracle's dates are marked unconfirmed.
- F1-F12 remain resolved (details below).
- Observation N1 (non-blocking, 01-product.md:10). No change needed. In "a name that exists in any of those releases", "those releases" could be read as only the six releases listed in C4's parenthesis. The selected value is "Java 8 through 27", and C2, C3 and C10 all use the full range, so the intended reading is every release from 8 to 27.

Round-2 findings:
- F14 resolved.
  - C2 (:8) now reads "in any release C4 covers". It adds: "Java 8 has no modules: there, the surface is the packages `javac --release 8` lets application code use".
  - C3 (:9) covers "any release from 8 to 27" and "where Java 8's module-less packages go". It names `jdk.scripting.nashorn`, `java.smartcardio` and `jdk.unsupported`.
  - The non-goal (:28) adds "or, for Java 8, that `javac --release 8` does not let application code use".
  - Re-measured with javac 27: `new jdk.nashorn.api.scripting.NashornScriptEngineFactory()` compiles with `--release` 8, 9, 10, 11, 12, 13 and 14, and fails with 15, 16 and 17. C3's "8 through 14 and not from 15" is exact.
  - The Java 8 rule agrees with the tool-module non-goal. With `--release 8`, `com.sun.source.tree.Tree`, `com.sun.tools.javac.Main`, `com.sun.javadoc.Doc`, `com.sun.tools.attach.VirtualMachine`, `com.sun.jdi.VirtualMachine`, `com.sun.jarsigner.ContentSigner` and `com.sun.tools.jconsole.JConsolePlugin` all fail. So Java 8's rule admits no tool package.
  - Application packages such as `com.sun.net.httpserver`, `jdk.net`, `com.sun.nio.sctp`, `com.sun.management` and `com.sun.security.auth.module` compile at 8, 11 and 27.
  - `sun.misc.Unsafe` fails at 8 and compiles at 11 through `jdk.unsupported`, so C3 decides its fate, as :28 says.
  - The Announcement's "the JDK's application modules" (:35) follows C3.
- F13 resolved. C4 (:10) reads "every release that Temurin and Corretto still update on 2026-09-29 (the LTS releases 8, 11, 17, 21 and 25; Oracle's dates are unconfirmed) plus the newest GA release, 27". This matches research-1.md Q1 (:8-20), Q2 (:28) and the Oracle UNCONFIRMED note (:22). The selected value, 8 through 27, is unchanged and still traces to grilling Q6.

Round-1 findings, re-checked against current bytes:
- F1 (:10): C4 is 8-27, and research-1.md Q1-Q3 back it.
- F2 (:8): measured again. `java --describe-module java.se` lists 20 `requires java.* transitive`. `java --list-modules` lists 22 `java.*` modules: those 20, `java.se` and `java.smartcardio`.
- F3 (:9, :28): `jdk.unsupported` exports `com.sun.nio.file`, `sun.misc` and `sun.reflect`, re-measured. `java.smartcardio` exports `javax.smartcardio`.
- F4 (:13, :23, :35): recall is over uses of mapped or labelled JDK names, consistent with tools/recall.py:10-13.
- F5 (:15-16): C9 and C10 are deferred to Gate 2.
- F6 (:13, :17, :23): the floor is reported beside recall, and C11 is deferred to Gate 2. The citations python-map C2/C9 (01-product.md:6, :13) and python-surface-gaps C3 (:8) match.
- F7 (:19): the claim is labelled a hypothesis. It cites ENGINE-NOTES.md:291, "typed metavariable | Java yes, Python no, Go partly".
- F8 (:19): docs/BASELINES.md:25 and :34-39 show stapler with 122 Java rules: 81 findings, 80 LOW and 1 with no confidence field.
- F9 (:13, :25): check 4 is a count of 0, measured by a cross-check, and cites CLAUDE.md:228.
- F10 (:35): the Announcement matches C6.
- F11 (:11): C5 sets what is counted, and how rules match overloads is a Gate 2 matter.
- F12 (:33): the non-goal matches CLAUDE.md:208.

## Checked dimensions
- Subject completeness, readable regular paths, freshness: result pass.
  - 01-product.md (40 lines) and evidence/research-1.md (38 lines) were tracked and read in full.
  - The cited sources were tracked and checked at the cited lines: docs/BASELINES.md, docs/ENGINE-NOTES.md, python-map and python-surface-gaps 01-product.md, tools/recall.py and CLAUDE.md.
  - There is no upstream Gate. `router check --plan-root docs/plans/java-map` returns `findings: []`.
- Clarification inventory: result pass.
  - C1-C11 each have a stable ID, class, status, owner, target and decision source.
  - The resolved rows cite grilling answers. C4 records its revision of Q2.
  - The deferred rows C3 and C8-C11 are `current-Gate decision`, Gate 1 → Gate 2, "deferred per sf-grilling".
- Gate 1 technical choices deferred to Gate 2 under their original IDs: result pass.
  - C3: modules and packages in 8-27, and Java 8's placement.
  - C8: the corpora.
  - C9: the oracle.
  - C10: the per-release surface.
  - C11: the floor marker.
- Consistency between rows: C2, C3, C4, C10 and the non-goals now use the same release range, and C1/C2 and C5/C6/C7 agree. Result: pass, with N1 noted.
- Problem, outcome, non-goals, product language: the Problem is a clear user problem with a cited measurement and a labelled hypothesis. The outcome is the four checks. Every non-goal traces to a row or to CLAUDE.md. Result: pass.
- Success metric measurability: each of the four checks names its measure: the coverage report, the recall tool with the floor beside it, a hand read, and a cross-check count. Result: pass.
- Announcement against rows: "Java 8 to Java 27" matches C4, "public and protected … except fixed-value constants" matches C6, "90% of the uses of labelled JDK names" matches C7, and "asserts no defect" matches the project's aim. Result: pass.
- Factual claims: the module counts, `jdk.unsupported` and `java.smartcardio` exports, the Nashorn boundary and the tool packages under `--release 8` were re-measured. The Stapler figures and the typed-metavariable row were re-read. Result: pass.
- Red Team: 01-product.md:39 records "not triggered — Gate 1 has no plan to challenge". Result: pass.
- Screens: "No UI." Result: pass.
- Gate 2/3/4 stage-specific dimensions: not applicable.

## Limitations
- SMTC is broken in this session, so no SMTC leg was run. All evidence is Manual tier, from direct file reads and read-only `java`/`javac` commands (OpenJDK 27, /opt/homebrew/opt/openjdk/bin). No sf-smtc-doctor verdict was supplied. SMTC receipt: no leg run (instructed to skip).
- No grilling transcript exists. The rows are taken as the record of the user's answers (Q0-Q6), so what was put to the user cannot be checked. In particular, C2's Java 8 sentence, added in this revision, is cited to Q1. I judge it a reading of Q1's rule for a module-less release, not a new product choice, because C3 still owns placement.
- Only OpenJDK 27 is installed. The package sets for 8-26 were probed only through `javac --release N` compiles of single names. The full ct.sym contents were not enumerated.
- The Nashorn measurement in C3 is a local measurement recorded inline in the row, not in research-1.md. It was reproduced here.
- research-1.md:37's "3 errors" at `--release 11` is still not reproduced exactly, because its test file is not saved. The direction matches. External support dates were not re-fetched.
- The round-2 report (gate-1-qa.md) was read for the finding list only. It is a generated report and not a decision source. 00-status.md is bookkeeping and was not tracked, and no decision exists only there.
