## What problem do we have?
Go and Python have a map; Java does not. Gate 1 set the bar (C7): every JDK 8–27 surface name decided, map-alone recall ≥ 90% on two pinned projects, every `source-sink` function read by hand, and a bundled-rule cross-check count of 0. Nothing in the repository reads Java yet (no `*.java`, no `build/lang/java.py`, no Java oracle), and the engine's Java matching is unmeasured beyond one row.

## How will we solve it?
One Java program (`tools/oracle/java/`) asks javac for both the surface and the oracle, as Python's builder and oracle share one resolver. Requirement -> module:

```text
surface, releases 8-27 (C10)   -> tools/oracle/java surface mode + build/surface_java.py
oracle for recall (C9)         -> tools/oracle/java oracle mode (JavacTask + pinned jars)
pinned jars (C18, C19)         -> tools/oracle/java/deps/<corpus>.lock + fetch step
every name decided (C7 (1))    -> maps/java.yaml -> coverage.py -> java-coverage.json
rules and fixtures             -> build/lang/java.py via generate.py -> rules/java/
recall >= 90% (C7 (2))         -> tools/recall.py (Java forms, C27 groups, C20 check)
floor (C11)                    -> tools/floor.py, declaration-span mode
source-sink reading (C7 (3))   -> compose, unchanged
cross-check (C7 (4), C28)      -> cross-check script
corpora (C8)                   -> corpus.yaml + Makefile regress-java
```

```diff
 build/
+├── surface_java.py         # merges 8..27: releases, bases=, returns=, type=, preview=
+├── lang/java.py            # Java shapes; Index expands to JDK subtypes (C26, C27)
 ├── common.py               # change: NAME_KINDS/vkey gain Java
 schema/map.schema.json      # change: third lang branch `java`
+maps/java.yaml              # the classification
+coverage/java-api-surface.txt  # generated; header carries the JDK fingerprint (C20)
 tools/
+├── oracle/java/            # one program, two modes: surface and oracle
+│   └── deps/<corpus>.lock  # coordinates, host, SHA-256 per jar
 ├── recall.py, floor.py     # change: Java forms, #count categories, declaration spans
 ├── feed.py, corpus.py      # change: .java files, src/test/ flag
 ├── scan.sh, test-rules.sh  # change: --timeout 0 for Java
 Makefile, corpus.yaml       # change: surface-java, regress-java, remoting pinned beside Stapler
+tests/java/                 # hand fixtures; tests/java/oracle/ canaries and C25 fixtures
```

```text
make surface-java -> C25 feasibility (below 90% stops) -> classify maps/java.yaml
  -> make generate -> make check -> make regress
regress-java: verify pin -> jar check -> oracle -> scan -> feed
  -> recall --map-only -> floor -> compose
```

**You answered (Q7–Q14, all "agree"):** C10 surface from `javac --release N` for all 20 releases · C3 modules: the 33 candidates minus six tool modules, only `jdk.security.jarsigner` of `jdk.jartool`, borderline modules in · C12 ids keyed on the declaring type (`fis.mark()` is `java.io.InputStream.mark`) · C9 `JavacTask` oracle with pinned jars · C8 Jenkins remoting + Stapler · C11 security-keyed `@SuppressFBWarnings` (remoting 46, Stapler 27) · C24 transferred risk accepted · C30 preview APIs are surface names, marked `preview=`.

**Decided from evidence or precedent, not answered individually — object here if needed:**
- C13 a member of a non-public class gets the nearest public JDK supertype (`sb.length()` -> `java.lang.StringBuilder.length`); C14 nested types spelled canonically (`java.lang.Thread.State`); C15 oracle at release 27 only, earlier-only names checked by fixtures.
- C16–C23 (threat-model-1 D1–D8): fixed javac options with empty `-processorpath`/`-sourcepath`, refuse `JAVA_TOOL_OPTIONS` and kin; JDK membership by class-file origin; lock made once in a disposable podman container, no `mvn`/`gradle` on the host or in `make`; hosts `repo1.maven.org` and `repo.jenkins-ci.org` only, lock-only classpath, jar-directory digest; JDK fingerprint and absolute `JAVA_HOME`; fail closed (`-Xmx4g`, no TOTAL on a crash, non-zero error-file count fails); `unicode-escape` count, no corpus text in floor/compose output; the same rules for any repository.
- C25 feasibility go/no-go before any classification: below 90% on either corpus stops the plan and reopens Gate 1.
- C26 surface carries `returns=`/`type=` for holder and chain shapes (`Runtime.getRuntime().exec`); C27 hierarchy groups in recall (Java only), overrides carry the parent's labels or a reason; C28 cross-check sorts names into buckets, ambiguous and absent ones by hand; C29 slices sized from the emitted surface file, not 49,198.

## How will we confirm it is solved?
All planned; nothing has run yet.
- C25 feasibility: oracle on remoting and Stapler, share per form, each shape on a fixture, oracle ids ⊆ surface -> ceiling per corpus -> ≥ 90% on both, else stop.
- Canaries: TJ1 canary jar -> no marker, identical output; TJ4 `module jdk.canary` -> no site, `module-info` counted; TJ7 `// \u000a Runtime.getRuntime().exec(x);` -> `unicode-escape` count; TJ8 symlink -> never appears.
- `make regress`: `recall.py --map-only` ≥ 90% per corpus, floor reported beside it, `source-sink` read by hand; coverage 0 unreviewed; cross-check count 0.
- `make check`: Go and Python rules, fixtures and coverage byte-identical; their `make regress` numbers unchanged.

Recommendation: approve. Every Gate 1 deferral (C3, C8–C11) is resolved from measurement, threat-model-1 and red-team-1 are adopted row for row, and C25 measures the one unproven thing, Java matching, before any classification is spent.

Limits:
- Java pattern matching is unmeasured; the 90% bar is unproven until C25.
- Declaring type differs from the receiver at 8–14% of JDK calls (C27 absorbs it).
- Surface: 49,198 names over 6 of 20 releases, about 2.1× Python's 23,134.
- Neither corpus starts a process: process execution is checked by fixtures only.
- Disk: 9.0 GiB free. QA notes O1 (Flow step 5 abbreviates C16 as `-proc:none`) and O2 (the jar digest is checked after the run). Evidence is manual tier (SMTC broken).

sf-gate-qa READY, round 3 (round 1 REVISE R1–R7, N1, R7 -> Q14 -> C30; round 2 REVISE F1–F3). READY is not your approval.

Sources: 02-architecture.md (C3, C8–C30, Fit, Flow, Constraints); 01-product.md (C7); evidence/probe-1.md, probe-2.md, threat-model-1.md, red-team-1.md, gate2-measurements.md, repository-structure.md; gate-2-qa.md.

Approve Gate 2, or what should change?
