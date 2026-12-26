# Threat model 1 — Java map, Gate 2 design

Source: sf-threat-model, 2026-09-29. Saved verbatim by the main agent.

**Verdict: MODELED.** Every trust boundary in scope is covered, and each retained threat has a concrete mitigation and an observable verification property. The draft 02-architecture.md does not adopt the mitigations yet. The four blocking findings below must become design decisions before Gate 2 is approved.

Blocking findings (the design must adopt these):
1. **TJ2, Critical: how the dependency lock is first made is not specified.** The design says jars come "only from the lock" but never says how the lock is produced. The probe produced it with `mvn dependency:copy-dependencies`, and for Stapler with `test-compile`. Both run corpus-chosen Maven plugins, extensions, `.mvn/jvm.config` and annotation processors as the operator, with access to `~/.m2` credentials. Fix (D3): produce the lock once, by hand, in a throwaway sandbox with no host credentials. Review and commit it. No Maven or Gradle run ever happens on the host or in any `make` target.
2. **TJ1, Critical: `-proc:none` alone does not keep jar code out of javac.** The processor path defaults to the classpath, so the jars are searched for processors and plugins. Fix (D1): use a fixed option set with an empty `-processorpath`, an empty `-sourcepath`, no `-Xplugin`, no module path, and no `module-info.java` compiled. Settle it with a canary jar.
3. **TJ4, Medium: the corpus can fake JDK sites.** The prototype treats any module whose name starts with `java.`/`jdk.` as the JDK. A corpus `module-info.java` declaring `module jdk.x`, with its own `com.sun.net.httpserver.HttpServer`, would produce oracle sites whose ids match the surface. Fix (D2): an element is JDK only if its class file came from the pinned JDK image.
4. **TJ3/TJ5, High/Medium: pins and hosts are underspecified.**
   - The SHA-256 pins are trust-on-first-use.
   - The design names Maven Central as the only host, but Stapler's jars include Jenkins forks (`commons-jelly-1.1-jenkins-20260418`, `json-lib-2.4-jenkins-15`), which are likely only on repo.jenkins-ci.org. That is unverified.
   - Homebrew's `openjdk` path moves silently on `brew upgrade`.

   Fix (D4, D5): an allowlist of repository hosts, recorded in the lock; the classpath built from the lock only; the surface and the oracle both pinned to one JDK fingerprint.

---

## Scope
These are the boundaries this design adds, taken from 02-architecture.md (draft), 01-product.md (approved Gate 1), probe-1, probe-2 (`JdkOracle.java`, `deps.sh`, `MANIFEST.txt`) and repository-structure.md. For context I read `tools/corpus.py`, `tools/fetch-corpus.sh`, `tools/scan.sh`, `tools/limit.py` (header), `Makefile` and `corpus.yaml`. I modelled the design, not code. The prototypes count only as evidence of intent. Built on python-map `threat-model-1.md` (T1–T8).

## Actors
- **Untrusted:** the authors of remoting and Stapler, or anyone who controls or compromises those upstreams, and the author of any repository a user points the oracle at.
- **Pinned, partly trusted:** the publishers of the jars (Maven Central, and possibly repo.jenkins-ci.org), the Maven plugins that run when the lock is produced, and the Homebrew OpenJDK 27 bottle.
- **Trusted:** the operator, running as their own user; `corpus.yaml` and the lock files once committed and reviewed.
- **Trusted but open to injection:** humans and LLM agents who read the oracle TSV, records and `source-sink` lists.

## Entry points
- E1: corpus `.java` files, including `module-info.java`/`package-info.java`, file names, symlinks, size and nesting, Unicode escapes and bidi characters, and `@SuppressFBWarnings` justification text.
- E2: dependency jars: class files, `META-INF/services/*` (Processor, Plugin), the manifest's `Class-Path`, `module-info.class`, and any `.java` sources inside a jar.
- E3: the corpus build files, but only while the lock is produced: `pom.xml`, the parent POM, `<repositories>`, `.mvn/extensions.xml`, `.mvn/jvm.config`, `.mvn/maven.config`, `mvnw`, `.mvn/wrapper/*`.
- E4: HTTPS responses from the repository hosts, fetched by coordinates.
- E5: the installed JDK: `/opt/homebrew/opt/openjdk` (a symlink that moves with Homebrew), `lib/ct.sym` and `lib/modules`.
- E6: the operator's environment: `JAVA_TOOL_OPTIONS`, `JDK_JAVA_OPTIONS`, `_JAVA_OPTIONS`, `CLASSPATH`, `JAVA_HOME`, `PATH`, `~/.m2/settings.xml`.
- E7: git remote responses for the pinned commits. Unchanged from Python.

## Boundaries
| ID | Boundary | What crosses it |
|---|---|---|
| BJ1 | corpus + jars -> javac `JavacTask` in the oracle JVM | Untrusted source and class files enter a compiler that can load processors and plugins through ServiceLoader, read sources from the classpath, and follow the manifest `Class-Path` |
| BJ2 | corpus build files -> Maven, when the lock is produced | Corpus-controlled build logic runs with the operator's rights, network and credentials |
| BJ3 | repository host -> jar directory | Network bytes become classpath entries; the lock's SHA-256 is the only gate |
| BJ4 | installed JDK -> surface program and oracle | A package-manager artifact defines the completeness universe (C7 (1)) and the oracle's ids |
| BJ5 | git remote -> `corpus/`, and corpus -> Opengrep scan | As Python B3/B4; `.java` replaces `.py` |
| BJ6 | outputs (oracle TSV, records, floor, `source-sink`) -> recall.py, compose.py, humans, LLM agents | Corpus-controlled paths and text reach parsers and readers |

## Assets
- A1: code execution and credentials on the operator's host (`~/.m2`, `~/.ssh`, git and cloud tokens).
- A2: the integrity of the recall and floor measurements (C7 (2)).
- A3: the integrity of the surface and of the "0 unreviewed" claim (C7 (1)).
- A4: `make regress` completing.
- A5: the confidentiality of host files outside the corpus.
- A6: the trust readers place in the map's coverage guarantee when it is used on arbitrary code.

## Threats (8 shown)
| ID | Property / STRIDE | Entry point and mechanism | Asset (impact) | Likelihood | Severity | Planned location | Tier | Design evidence |
|---|---|---|---|---|---|---|---|---|
| TJ1 | Elevation of privilege; ambient authority | E2/E6 -> BJ1. `-proc:none` stops annotation processors only. Without `-processorpath`, javac searches the classpath for services, including `com.sun.source.util.Plugin`; whether an `autoStart()` plugin starts without `-Xplugin` in JDK 27 is unverified. A later "fix the errors" change could add `-Xplugin`, `--processor-module-path` or corpus-derived options. `JAVA_TOOL_OPTIONS`/`JDK_JAVA_OPTIONS` can add `-javaagent` to the oracle JVM, and without `-cp`, `CLASSPATH` supplies the classpath. | A1: arbitrary code as the operator | Low for the pinned jars; medium for any repository | Critical | `tools/oracle/java` oracle mode; Makefile `regress-java` | decision + structural | 02 Constraints ("`-proc:none`"); probe-2 §1 options; `JdkOracle.java:91-98` |
| TJ2 | Elevation of privilege; supply chain | E3 -> BJ2. The design leaves lock production open, and the probe's route (`deps.sh`: `mvn … dependency:copy-dependencies`; for Stapler `test-compile`) runs whatever the corpus build declares: core extensions, `<extensions>true</extensions>` plugins, a `pluginManagement` version of `maven-dependency-plugin` from a corpus-declared repository, `.mvn/jvm.config` JVM flags, a `mvnw` distribution URL, compile-time annotation processors. It also resolves from the POM's `<repositories>` using `~/.m2/settings.xml` credentials. | A1: code execution and credential exposure; A2: a poisoned lock | Medium: the step runs once per corpus or pin bump, likely by an agent on the host, as the probe did | Critical | the lock-production step (unspecified); `tools/oracle/java/deps/*.lock` | decision + manual | 02 Fit, deps row ("fetched once"); 02 External; probe-2 §3.2, `deps.sh` |
| TJ3 | Tampering; supply chain; TOCTOU | E4/E2 -> BJ3. (a) The SHA-256 pin is trust-on-first-use: a jar poisoned when the lock was made is pinned for good. (b) The design names Maven Central only, but Stapler's jar set includes Jenkins forks (MANIFEST lines 29-30, 38, 40) that are probably served only by repo.jenkins-ci.org, so either the fetch fails or an unmodelled host is added ad hoc. (c) Lock coordinates become URLs and file names: `..`, `/` or `:` give path traversal or classpath splitting. (d) The probe built the classpath from `ls jars/<name>/*.jar`, so a stray unpinned jar would join it. (e) A jar manifest's `Class-Path` pulls in unpinned paths. (f) Cross-host redirects. | A2: resolution changed through planted class files; A1 only through TJ1 | Low | High | lock format, fetch target, oracle classpath assembly | structural | 02 Fit, deps row; 02 Failures ("checksum differs"); probe-2 `run.sh` classpath |
| TJ4 | Tampering; noninterference | E1/E2 -> BJ1. The prototype decides "JDK" by module-name prefix (`JdkOracle.java:150-155`). A corpus `module-info.java` declaring `module jdk.x` that defines its own `com.sun.net.httpserver.*` or `sun.misc.*` types emits sites whose ids exist in the surface. recall.py's not-in-surface check cannot see them. With no `-sourcepath`, javac also searches the classpath for sources: a jar carrying `.java` files changes resolution. Wrong ids in classes with an erroneous supertype (probe-2 §3.1) are the honest version of the same failure. | A2: fabricated or moved oracle sites, so recall is wrong in either direction | Low for the pinned corpora; medium for any repository | Medium | oracle JDK test and option set; `corpus.py files` for `.java` | structural | probe-2 §1, §3.1; 02 Failures ("oracle id not in the surface is fatal") |
| TJ5 | Tampering; noninterference | E5/E6 -> BJ4. `/opt/homebrew/opt/openjdk` follows `brew upgrade` (27 -> 27.0.x or 28). The surface and the oracle can then run on different JDKs, producing not-in-surface aborts or silent drift. `--release 27` probably reads the current image (`lib/modules`), not `ct.sym` (inferred from probe-1's §4 incubator note, unverified). A `java` found on `PATH`/`JAVA_HOME` other than the pin also changes results. A tampered bottle defines the surface. | A3: the surface universe; A2: oracle ids | Medium (drift); low (tamper) | Medium | `build/surface_java.py`, oracle start-up, surface header, Makefile | decision + structural | 02 External ("its version is to be pinned and checked"); probe-1 §4 note, §5 |
| TJ6 | Denial of service; complexity the attacker controls | E1 -> BJ1/BJ5. Deeply nested expressions or generic-inference blow-ups exhaust javac's stack, heap or time, and the same holds for Opengrep with `--timeout 0`. macOS does not enforce `RLIMIT_AS` (`limit.py`, C42). A crash after partial stdout, or a run that finishes with every file erroring (counted apart, C9), publishes a recall number over a shrunken denominator. | A4; A2 (inflated recall) | Low (pinned); medium (any repository) | Medium | oracle JVM flags, `regress-java` limits, C9 error-file count | structural | 02 Failures (error files "counted apart"); probe-2 §3 (≤916 MB, ≤6.3 s) |
| TJ7 | Spoofing and repudiation towards readers; evasion | E1 -> BJ6. javac decodes `\uXXXX` everywhere before lexing, so `// \u000a Runtime.getRuntime().exec(x);` is live code. A tree-sitter parser sees a comment (inference for Opengrep 1.30.0, unverified). On arbitrary targets the map then silently misses a sink while claiming coverage. On the pinned corpora it only lowers recall, which is visible. Bidi controls (Trojan Source) and instruction-like text in hit lines or `@SuppressFBWarnings(justification=…)` mislead humans and LLM agents following "read every hit". | A6; A2 | Low (pinned); medium (hostile targets) | Medium | oracle counts, feed/compose output, floor output, docs | structural + manual | 02 Capabilities (floor, compose); C11; CLAUDE.md "read every hit" |
| TJ8 | Information disclosure | E1/E2 -> BJ1/BJ5/BJ6. A symlinked `.java` or a sourcepath lookup reads host files; javac diagnostics and `snippet()` examples then copy their contents into stats files under `scan-results/`. A manifest `Class-Path` makes javac open paths outside the jar directory. A future XML parse of POMs during lock tooling could be abused through XXE. | A5 | Low | Medium | `corpus.py files`, oracle options and stats, lock tooling | structural | `corpus.py:115-151` (`.py` only today); `JdkOracle.java:222-229` |

## Mitigations
- **TJ1 (D1).**
  - The oracle's javac options are one fixed list, and no element comes from the corpus or its file names: `--release 27 -proc:none -processorpath <empty scratch dir> -sourcepath <empty scratch dir> -implicit:none -encoding UTF-8 -cp <built from the lock>`.
  - Never `-Xplugin`, `--processor-module-path`, `--module-path`, `--add-modules`, `-J` or `@argfile`. Corpus files reach javac only as `JavaFileObject`s, never as options.
  - The oracle is started by the pinned `$JAVA_HOME/bin/java`, through `env -u JAVA_TOOL_OPTIONS -u JDK_JAVA_OPTIONS -u _JAVA_OPTIONS -u CLASSPATH -u JDK_JAVAC_OPTIONS`. At start-up it refuses to run if any of these are set.
  - Nothing under `corpus/` (committed `lib/*.jar`, `target/classes`) is ever a classpath or processor-path entry.
- **TJ2 (D3).**
  - The lock is produced once per corpus pin, as a manual, reviewed step. It runs in a disposable sandbox (container or VM) holding only a copy of the corpus at the pin. It has no host mounts other than an output directory, no `~/.m2/settings.xml`, no credentials and no SSH agent.
  - Whatever tool runs inside the sandbox (Maven or a resolver), only a coordinates-plus-SHA-256 list leaves it. Jars do not.
  - The committed lock is reviewed against the corpus POMs' declared compile-scope dependencies.
  - No `mvn`, `mvnw`, `gradle` or `gradlew` runs on the host or in any `make` target. This makes the "never install corpus code" rule (Python T2) stronger: never build it.
  - Any POM parsing outside the sandbox uses an XML parser with external entities and DTDs disabled.
- **TJ3 (D4).**
  - (a) When the lock is made, each SHA-256 is cross-checked against the host's published `.sha1`/`.sha512`, fetched separately. The lock records the source repository per line.
  - (b) Repository hosts come from a closed allowlist in the design. The allowlist is `https://repo1.maven.org/maven2/`, plus `https://repo.jenkins-ci.org/…` only if Stapler needs it (this must be measured and named in 02 External).
  - (c) Coordinates must match `[A-Za-z0-9._-]+` per segment with no `..`. File names are derived, never read from the lock.
  - (d) The fetch uses `https` only with no cross-host redirects. It writes to a temporary file, checks the SHA-256, then renames atomically.
  - (e) The oracle builds its classpath from the lock lines only. Any other file in the jar directory stops the run.
  - (f) Lock production refuses a jar whose manifest has `Class-Path`, or records the attribute and requires every entry to resolve to another locked jar.
  - (g) `regress-java` hashes the jar directory before and after the run and fails on any change, as Python's `pip freeze` check does.
- **TJ4 (D2).**
  - An element is a JDK element only if its outermost class was read from the pinned JDK's platform or system-module location (its class file's origin, as reported by the file manager) and its module is one the release-27 surface lists. A name prefix is not enough.
  - `module-info.java` is never compiled: it is left out of the list and counted as `#count module-info`.
  - `-sourcepath` is empty, per D1.
  - Sites inside classes whose supertype chain has an error are counted apart (a `#count` category), as C9 already counts error files.
- **TJ5 (D5).**
  - The surface header records a JDK fingerprint: `java.vendor`, `java.runtime.version`, and SHA-256 of `lib/ct.sym` and `lib/modules`.
  - `make surface-java`, the oracle and `recall.py` refuse to run on any mismatch.
  - Makefile uses an absolute `JAVA_HOME` pinned to the Cellar version, not `PATH` and not the moving `opt/openjdk` symlink.
  - Residual trust in the Homebrew bottle is transferred risk (see Decisions).
- **TJ6.**
  - The oracle runs under `tools/limit.py --seconds`, with fixed JVM flags `-Xmx4g -Xss<fixed> -XX:+ExitOnOutOfMemoryError`. `-Xmx` bounds the heap even where macOS ignores `RLIMIT_AS`.
  - stdout goes to a temporary file that is renamed only on exit 0.
  - Any error or crash exits non-zero with no TOTAL line.
  - On the pinned corpora, which were measured at 0 javac errors, a non-zero error-file count fails `regress-java` instead of only being printed.
  - The scan keeps Python's `SCAN_SECONDS` and `--timeout 0` contract.
- **TJ7.**
  - The oracle reports sites whose source span contains a `\u` escape as a separate `#count unicode-escape` category, and recall prints it.
  - The feed/compose pass lists files with Unicode escapes outside string and char literals, and hit lines containing U+202A–202E or U+2066–2069.
  - `floor.py` and `compose` print ids, `file:line` and function names only, never justification or source text.
  - Agent packets treat corpus text as data.
  - The limit ("the map is blind to code javac un-escapes") goes in `docs/ENGINE-NOTES.md` once measured.
- **TJ8.**
  - `corpus.py files` is extended to `.java` with Python T7's filters unchanged: regular files only, real path inside the root, index blob equal to the raw bytes.
  - The oracle's stats keep diagnostic codes and positions, never message text or source snippets.
  - The manifest `Class-Path` rule is in D4(f); the XXE-safe parsing is in D3.

## Verification properties
- **TJ1:** corpus and jar bytes reach javac only as source `JavaFileObject`s and class-path class files. The option list is byte-identical for every corpus.
  - Canary: a jar with a `META-INF/services/javax.annotation.processing.Processor` and a `com.sun.source.util.Plugin` whose `autoStart()` returns true (both write a marker), plus `JAVA_TOOL_OPTIONS=-javaagent:canary.jar` in the environment.
  - Expected: the oracle refuses to start while the environment variable is set. Without it, the run leaves no marker, and its output is byte-identical to a run without the canary jar.
- **TJ2:** no recipe in `Makefile` calls `mvn`, `mvnw`, `gradle` or `gradlew`, and no host process with `~/.m2` access ever runs one on a path under `corpus/`. Each lock line's source repository is in the allowlist.
- **TJ3:** every classpath entry is a lock line whose SHA-256 matched in the same run. A jar placed in the directory but missing from the lock stops the oracle before javac starts. The jar directory's digest is the same before and after `make regress`. No locked jar has a `Class-Path` entry outside the lock.
- **TJ4:** every emitted site's declaring element was loaded from the pinned JDK image. Canary: a corpus with `module-info.java` (`module jdk.canary`) and its own `com.sun.net.httpserver.HttpServer`, plus a classpath jar carrying `java/util/Canary.java`. Expected: neither yields a site, and `module-info` is counted.
- **TJ5:** the surface, oracle and recall run only when the runtime JDK fingerprint equals the surface header's. After a JDK change, `make regress` prints no numbers.
- **TJ6:** every published recall number comes from an oracle and a scan that exited 0 within their limits. A killed run leaves no TOTAL and no partial TSV. On the pinned corpora, the error-file count is 0 whenever a number is printed.
- **TJ7:** a fixture with `// \u000a Runtime.getRuntime().exec(x);` shows up in the oracle's `unicode-escape` count and in the flagged-files list. No floor or compose output line contains corpus justification or source text.
- **TJ8:** every path in the oracle TSV, the stats and the scan JSON resolves under the corpus root. A fixture symlink pointing outside the root never appears, and neither does its content. The stats contain no diagnostic message text.

## Python mitigations (threat-model-1) that carry over
| Python | What happens for Java |
|---|---|
| T1 (in-process API, no config parsing) | Carries over as TJ1/D1. javac has no project config file. The launcher-only routes (`@argfile`, `JDK_JAVAC_OPTIONS`) are closed by using the API with a fixed option list. The new route is processors and plugins through ServiceLoader, closed by the empty `-processorpath`. |
| T2 (never install corpus code; freeze check) | Carries over and becomes stronger: never build (TJ2). The jar-directory digest replaces `pip freeze` (TJ3 g). |
| T3 (shadowing) | Changes. The module system stops a corpus from defining `java.*` packages in classpath mode, but module-info naming and the classpath-as-sourcepath default replace it (TJ4). |
| T4 (full-SHA pins, HEAD and clean-tree checks, hardened git) | Carries over unchanged through `corpus.py` (remoting's pin is a full 40-character SHA). Changes needed: `files` accepts `.java` (`corpus.py:127`), and `corpus.yaml` gives Stapler and remoting `paths`/`exclude` (`*/src/main/java/`, excluding `core/maven-example/`). |
| T5 (limits, fail closed) | Carries over, with JVM `-Xmx`/`-Xss` added (TJ6). |
| T6 (tab/CR/LF in path names) | Carries over unchanged through `refused_name`, once the `.java` listing uses it. Oracle ids come only from JDK elements (TJ4), so ids cannot carry forged fields. |
| T7 (symlinks) | Carries over. Sourcepath and `Class-Path` are added (TJ8). |
| T8 (hash-pinned mypy, typeshed digest) | Split in two: the JDK fingerprint (TJ5) and the jar SHA-256 pins (TJ3). |

## Decisions for the design to adopt
1. D1: the fixed javac option set and a scrubbed environment (TJ1). Add it to 02 Constraints next to `-proc:none`.
2. D2: JDK membership decided by where the class file came from; `module-info.java` never compiled (TJ4).
3. D3: the lock is produced once, reviewed, in a sandbox; no build tool runs on the host or in `make` (TJ2). This fills the gap in 02 Fit's deps row.
4. D4: a repository-host allowlist in 02 External (measure whether Stapler needs repo.jenkins-ci.org); a validated lock format; the classpath built from the lock only; a jar-directory digest; the `Class-Path` rule (TJ3).
5. D5: a JDK fingerprint in the surface header, checked by the surface builder, the oracle and recall; an absolute `JAVA_HOME` (TJ5).
6. D6: fail closed. A non-zero error-file count on the pinned corpora fails the run (TJ6).
7. D7: a `unicode-escape` count, a bidi flag, and no corpus free text in floor or compose output (TJ7).
8. D8: the same rules hold for any repository the oracle CLI is pointed at (Python decision 6).
- **Transferred risk, needs explicit approval:** trust in the Homebrew OpenJDK 27 bottle and in the jar publishers at the moment the lock is made. Rationale: they are upstream builds that cannot be verified further locally. D4 (a) and D5 bound the damage to one reviewed moment. Named owner: the user (repository owner). Approval: **not yet given**; it must be recorded at Gate 2. Already accepted and unchanged: macOS does not enforce `RLIMIT_AS` (C42), and a same-user local attacker can race the `verify` step against the oracle read.

## Limitations
- These javac behaviours come from general knowledge and were not tested on JDK 27:
  - whether an `autoStart()` plugin starts without `-Xplugin`;
  - the classpath being searched for sources when no `-sourcepath` is given;
  - javac following the manifest `Class-Path`;
  - whether `--release 27` reads `lib/modules` rather than `ct.sym`;
  - `module jdk.*` names being accepted in a source `module-info.java`.

  The TJ1 and TJ4 canaries settle them. The mitigations hold either way.
- Whether Opengrep's Java parser ignores Unicode escapes is unmeasured (TJ7).
- Whether the Jenkins-fork jars are on Maven Central was not checked (no network was used). TJ3 (b) holds either way.
- probe-2 already ran both corpora's Maven builds (Stapler `test-compile`) on the host, under `/tmp`. That exposure has happened once. This model does not re-assess it.
- Mitigations are proposed, not adopted. No proposed code was analysed. No receipt path was named, so no receipt was written.

## Omitted
2 threats, both about how accurate the measurement is, and both low severity:
- files with javac errors being counted apart could hide sites, beyond what D6 covers;
- `@SuppressFBWarnings` on a type (7 in remoting, 2 in Stapler) makes any point inside the class count as covering the floor site, so the floor is overstated. Report type-level markers separately.

Relevant files:
- <repo>/docs/plans/java-map/02-architecture.md
- <repo>/docs/plans/java-map/evidence/probe-2/JdkOracle.java
- <repo>/docs/plans/java-map/evidence/probe-2/deps.sh
- <repo>/docs/plans/java-map/evidence/probe-2/MANIFEST.txt
- <repo>/docs/plans/python-map/evidence/threat-model-1.md
- <repo>/tools/corpus.py
