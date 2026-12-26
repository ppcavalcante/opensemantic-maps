## What problem do we have?
Gate 2 gave each Java requirement a module, and no Java code exists yet. Before sf-tdd builds anything, every module needs a declared contract and a test at a named seam. The shared tools also have to change without moving Go or Python: impact-3 rates the change WIDE and names four break paths (`COUNTED`, `forms_for`, the schema's else-branch, `floor --misses`). Red-team-3 found two blockers in the first draft. Recall could never print a Java TOTAL, because uses of C6 constants became fatal not-in-surface ids. Receiver expansion also contradicted Gate 2 C27(3).

## How will we solve it?
The declarations below are as 03 writes them (C31–C52).

```text
tools/oracle/java/JavaMap.java      # one source file, run by the pinned JDK's source launcher (C34)
  surface --release N               # 8..27: #fingerprint, #package, <id> <kind> <package> <module> <detail>
  oracle --root --files --classpath --jars --surface --spans --shapes
                                    # <id> <form> <file> <line>; forms call/ref/write; #file, #count, #jdk
  oracle --print-options --classpath CP   # the fixed javac option list (C16), no compile
  # kinds: class interface enum record annotation method field enum-constant (C32, C33)
  # method and constructor references are `ref` sites (C32)
  # #count: error-file erroneous-supertype module-info unicode-escape excluded-module
  #         unresolved constant array-member (constants and array members print no site)
  # exit 1 walk/jar/classpath refusal, 3 Java env var set, 4 fingerprint mismatch; no stdout on failure
```

```text
tools/javadeps.py                   # the only place a dependency jar is trusted (C19, C35)
  check-lock LOCK                   # line format, host allowlist, `__`, case collisions; bad line by number
  fetch(lock, dir, hosts=ALLOWED, context=None)  # https, every redirect refused, 64 MiB cap, SHA-256 + .sha1
  verify LOCK DIR                   # classpath of absolute real paths, from the lock only
  digest DIR                        # one SHA-256 over paths, lstat types and contents of .java-deps/
tools/oracle/java/deps/make-lock.sh <corpus>   # manual; podman argv fixed, lock intake checks (C43)
build/surface_java.py --java-home DIR (--expect-fingerprint STR [--previous PATH] [--keep PATH] | --print-fingerprint)
                                    # 20 releases merged; since `jdk27`, added=/removed= in detail (C31)
build/lang/java.py                  # EXT = "java", BASE_SURFACE = None, WRITE_ROLES = ("config", "sink")
  Index.receivers(t, m, entries)    # t + JDK subtypes; skip only past a closer X.m that has a map entry
  Index.hierarchy(api)              # same-name ids along the supertype and subtype chains (C27(1))
  check_entries(doc, surface) -> list[str]   # differing override labels need `differs` (C27(2), C38)
  canonical_fingerprint(vendor, runtime, ctsym_sha, modules_sha) -> str; surface_fingerprint(path) -> str
  imports_for, qualifier            # type-qualified imports; qualifier = the simple type name
  matching, synth                   # shapes fixed by C25's fixture measurements (ENGINE-NOTES §9b)
```

```text
build/common.py        vkey gains ^jdk(\d+)$, appended and anchored; NAME_KINDS gains "java"
schema/map.schema.json allOf of python, java and go branches; new entry property `differs`
build/validate.py      hook = getattr(lg, "check_entries", None), after the entries loop
tools/recall.py        forms_for(sym, role, lang=None); COUNTED_JAVA; exactly one #jdk line = header, else exit 4
tools/floor.py         --spans FILE --keys FILE; third line `fsb spans with no listed key: N` (C45, C51)
tools/feed.py          .java + src/test/ is a test; function="<type>", scope="type" (C44); escape counters (C47)
tools/corpus.py        langs from go, python, java; files takes .py or .java (C52)
tools/test-rules.sh    --timeout 0 for every language (C39) under limit.py RULE_TEST_SECONDS 600 (C48)
Makefile               JAVA_HOME :=, JAVA_FINGERPRINT, surface-java, java-fingerprint, java-deps, java-test, regress-java
regress-java           corpus verify -> files -> javadeps verify -> oracle (env -i) -> scan.sh -> feed
                         -> recall --map-only --scan (error-file > 0 fails) -> floor --spans --keys -> compose
```

**You answered:** Q15 -> C49. `make-lock.sh` uses the default podman machine. A container-plus-VM escape that reaches the home directory is residual risk, owned by you.

**You approve with this Gate (C50), four changes to Gate 2 statements:**
1. feed counts every JLS `\u` escape, with no literal tracking.
2. `make surface-java` compares against a pinned `JAVA_FINGERPRINT`.
3. Java regress tests go in a separate `tests/tools/test_regress_java.py`.
4. Method and constructor references are sites.

**Decided from evidence or precedent, not answered one by one. Object here if needed:**
- C31: `jdk27` in `since`/`as_of`.
- C34: one source file, run by the source launcher.
- C35: jar rules in `javadeps.py`.
- C36: floor keys in `fsb-security-keys.txt` (24 keys).
- C37: Python `unittest` tests that skip without the JDK and fail under `JAVA_REQUIRED=1`; `make check` needs no JDK.
- C39: `--timeout 0` in rule tests, with C48's outer limit.
- C40: the shapes file, used by `feasibility.py`.
- C51: the spans line format.
- C41–C48, the threat mitigations (threat-model-2 D9–D16):
  - an environment allowlist;
  - the oracle's own `#jdk` fingerprint;
  - a fixed podman argv and lock intake;
  - the `<type>` anchor;
  - key filtering;
  - jar parsing and fetch limits;
  - escape counting;
  - temp-then-rename side files and time limits.

| Behavior | Test | Guards |
|---|---|---|
| surface names, inherited members, canonical ids, admitted modules, preview/removal | T1–T5 | core, boundary |
| surface merge, fail closed, `--keep`, fingerprint agreement and pin | T19–T22, T42 | core, error |
| oracle ids and forms; `constant`/`array-member` counted, no site | T7, T8 | core |
| error files, `unresolved`, `excluded-module`, `--print-options` | T9 | error |
| TJ1/TJ4/TJ7/TJ8 canaries; spans with a hostile key | T10–T14 | security |
| callers scrub the environment (positive control first); exit 3 | T36, T6 | security |
| lock format, fetch integrity, verify, digest, podman argv; classpath refusals | T15–T18, T38, T45 | security |
| fingerprint: recall and oracle exit 4; both writers agree | T28, T37, T40 | security, core |
| generated rules pass; override labels; entry-based receivers | T23–T25 | core |
| recall Java branch; unknown `#` tags exit 2 | T27, T29 | core, error |
| floor span mode; feed Java anchor and escapes; Go feed pinned first | T30, T31, T44 | core, security |
| corpus Java files; regress-java wiring, error-file, empty `JAVA_MAPS` | T32–T35 | core, error |
| side files and hangs | T39 | error, performance |
| cross-check buckets; feasibility ceiling | T41, T43 | core, error |
| Go and Python byte-identical | T26 | core |

Security and performance:
- The oracle loads no corpus code. It uses an allowlisted environment and an empty launcher `--class-path`, and passes a fixed javac option list.
- Jars come from the lock only, and the JDK fingerprint is bound to the oracle's ids.
- No corpus text reaches readers.
- Runs are bounded: `-Xmx4g -Xss8m -XX:+ExitOnOutOfMemoryError` under `tools/limit.py`, `SURFACE_SECONDS` 300 and `RULE_TEST_SECONDS` 600.

DRY and separation of concerns:
- `JavaMap.java` owns the id rule and the C3 module rule for both modes.
- One `canonical_fingerprint` form serves both fingerprint writers.
- `javadeps.py` owns jar trust.
- Java branches sit beside the Go and Python paths: `COUNTED_JAVA`, `forms_for(..., lang)`, hierarchy groups inside `recall.py` rather than `name_groups`, and an optional hook.

## How will we confirm it is solved?
Everything below is planned; nothing has run.
- sf-tdd implements T1–T45 one at a time at their named seams. All are execution examples.
- Invariants:
  - `Makefile: drift` keeps Go and Python outputs unchanged.
  - A one-off `Makefile` check finds no `mvn`/`gradle`.
  - Four are deferred to slice 2: the oracle never loads corpus code; JDK elements come from the pinned image; the classpath comes from lock lines only; the surface and the oracle use one JDK.
- C25: `feasibility.py` reports the site share per shape class and the ceiling per corpus, and `oracle ids outside the surface: N`. Below 90% on either corpus stops the plan and reopens Gate 1 before any classification.

Recommendation: approve.
- Red-team-3's two blockers are fixed: `#count constant`/`array-member` and T7, and the entry-based `receivers` and T25.
- Its four MAJOR findings are resolved.
- threat-model-2 is adopted row for row as C41–C49.
- QA found no blocking issue, and C25 measures Java matching before classification.

Limits:
- Java matching is unmeasured until C25. Method-reference share and diamond interface lookup are open until T25 and C25.
- Least confident:
  - the source launcher costs about a second per run;
  - the key list could miss a key, which silently lowers the floor's denominator;
  - the 600 s `RULE_TEST_SECONDS` is a guess.
- Some JDK behaviours in threat-model-2 come from general knowledge and were not run.
- The evidence is Manual tier (SMTC broken), and no test, JDK or podman run was made.
- QA notes M1–M8 carry into Gate 4:
  - M1: a relative classpath entry is missing from the oracle's Rejects.
  - M2: C50 writes `\\u`.
  - M4: C45 still says `other=N`.
  - M6: the Files Makefile line omits some variables.
  - M8: Gate 4 must put each deferred invariant's sources in its slice.

Status:
- sf-gate-qa is READY at round 3. Round 1 was REVISE (R1–R10); round 2 was REVISE (R3, R4, R6, N1, N2). READY is not your approval.
- Planned slice order: 1 surface tracer, 2 oracle and jars, 3 feasibility (C25 go/no-go), 4 regress wiring; then classification.
- Risks:
  - Java matching is unmeasured until slice 3.
  - Disk was 6.2 GB free and falling at the last check.
  - The lock step runs third-party Maven plugins in podman (C49).

Sources: 03-program-design.md (C31–C52, Files, Modules and interfaces, Call stack, Test plan, Invariants, Threat model, Least confident decisions); evidence/grounding-3.md, impact-3.md, impact-3b.md, threat-model-2.md, red-team-3.md, gate2-measurements.md; 02-architecture.md; 01-product.md; gate-3-qa.md.

Approve Gate 3, or what should change?
