# Threat model 2 — Java map, Gate 3 design

Source: sf-threat-model, 2026-09-29. Saved verbatim by the main agent.

**Verdict: MODELED.** Every boundary the Gate 3 contracts add is covered. Each retained threat has a concrete mitigation and an observable verification property. Four blocking findings need a design change before Gate 3 is approved:

1. **TJ9, High (C16).** The environment refusal (surface/oracle "exit 3 before any work", 03 L54) runs inside `main`. By then `JAVA_TOOL_OPTIONS`/`JDK_JAVA_OPTIONS` `-javaagent` code has already run and the source launcher has already compiled with `CLASSPATH`. Only the surface caller example scrubs the environment (`env -u …`, L57). `surface_java.py` (L83-92) and `regress-java` (L135) have no scrub obligation. T6 tests only `-Dx=1`, so it passes while TJ1's property fails. Fix: every caller builds the child environment from an allowlist, and a caller-level canary test proves it.
2. **TJ10, Medium (C20).** The oracle leg of C20 has no owner: oracle mode never checks the fingerprint (L61-67). `recall.py` hashes whatever `JAVA_HOME` its own environment holds (L118), not the JDK the oracle ran on. The Makefile does not export `JAVA_HOME`. Fix: the oracle emits its own fingerprint in the TSV and refuses a mismatch with `--surface`. recall compares the TSV line with the surface header and never reads `JAVA_HOME`.
3. **TJ11, High (C18).** `make-lock.sh` is described only as "runs only inside a disposable podman container and prints lock lines" (L9, L18). No podman argv, image pin or host intake is specified: container stdout, the output directory and symlinks all cross to the host unchecked. The podman VM likely mounts `$HOME` by default. Fix: pin the argv, use a fresh scratch output directory outside the repo, and run `check-lock` before any person reads the output. The VM mount needs a decision from you (Decisions §1).
4. **TJ12, Medium (A6, join key).** The feed fallback sets `function=None` for Java code outside a method (L127). `tools/compose.py:44` drops every record without a function. Sources and sinks in field initialisers and `static {}` blocks (for example `static final Process P = Runtime.getRuntime().exec(c)`) therefore never reach `source-sink`. That contradicts Python's C35 precedent and CLAUDE.md strategy 4. Fix: anchor to a type-scope key, never `None`.

---

## Scope
- **Read:** 03-program-design.md (draft C31–C40, T1–T35), 02-architecture.md (C16–C30), threat-model-1.md, grounding-3.md, impact-3.md, gate2-measurements.md (M1–M4), python-map 03 § Threat model (the format precedent). I also read `tools/compose.py`, `tools/test-rules.sh` and `tools/limit.py`, because the design depends on how they behave today.
- **Modelled:** the design, not code. No Java code exists and none was expected.
- **Carried over:** the actors from threat-model-1. New actor: the build logic inside the lock container, which is untrusted, and whatever it emits.

## Entry points (new or refined at Gate 3)
- **E8:** the source launcher's inputs: launcher and JVM environment variables, its default app class path (`.`), and the source root `tools/oracle/java/`, which JEP 458 compiles on demand.
- **E9:** what leaves the lock container: stdout/stderr and anything written to the output directory.
- **E10:** `@SuppressFBWarnings` element values written to the spans file.
- **E11:** HTTP responses, redirects and `.sha1` bodies (refines E4).
- **E12:** `JAVA_HOME` in recall.py's environment.
- **E13:** files handed between steps: the spans and shapes files, `verify`'s classpath string, the lock.
- **E1 (extended):** Java identifiers and `\u` escapes reaching feed and compose.

## Boundaries
- **BJ7:** operator environment → launcher and JVM, before `main`.
- **BJ8:** container → host, when the lock is made.
- **BJ9:** oracle side files → `floor.py` and `feasibility.py`.
- **BJ10:** javadeps' Python zip/manifest parser vs javac's `JarFile`, reading the same jar.
- **BJ11:** recall's environment → the fingerprint check.
- **BJ12:** feed records → compose → human and agent readers.
- **BJ13:** generated rules → engine in `make check` (availability only).

## Assets
A1–A6 as in threat-model-1, plus:
- **A7:** `make check`, the CI contract, finishing with a verdict.

## Threats (8 shown)
| ID | Property | Asset | Planned location | Severity | Tier | Design evidence |
|---|---|---|---|---|---|---|
| TJ9 | EoP; ambient authority | A1, A3, A2 | `JavaMap.java` start-up; `surface_java.py`; `regress-java`; `tests/tools/test_*java*` | High | decision + structural | 03 L8, L54, L57, L64, L66, L89, L135; T6 L161 |
| TJ10 | Tampering; TOCTOU (check not bound to the use) | A2, A3 | oracle mode; `recall.py`; `lang.java.jdk_fingerprint` | Medium | structural | 03 L61-67, L118; 02 C20; T28 L183 |
| TJ11 | EoP; supply chain; spoofing towards the reviewer | A1, A2, A5 | `tools/oracle/java/deps/make-lock.sh`; lock intake | High | decision + structural + manual | 03 L9, L18; 02 C18; M2 |
| TJ12 | Repudiation or evasion towards readers | A6 | `feed.py` Java anchor; `compose.py:44` | Medium | structural | 03 L127; `tools/compose.py:44`; python C35 |
| TJ13 | Tampering; injection into a line format; disclosure to readers | A2, A6 | oracle `--spans`; `floor.py --spans --keys` | Medium | structural | 03 L10, L63, L123; C22; Least confident 4 (L203) |
| TJ14 | Tampering; parser differential; ambient path | A2, A5 | `javadeps.py fetch/verify/digest`; oracle `-cp`; Makefile `JAVA_DEPS` | Medium | structural | 03 L69-81, L133, L135; 02 C19 |
| TJ15 | Spoofing towards readers; evasion | A6, A2 | `feed.py` counters and names; compose output | Medium (Low on the pinned corpora) | structural | 03 L127; 02 C22; T31 L186 |
| TJ16 | DoS; fail-open side outputs | A2, A4, A7 | oracle side files; `surface_java.py` limits; `test-rules.sh` | Low | structural | 03 L63, L66, L89, L129, L204 (Least confident 5) |

## Mechanisms
- **TJ9.**
  - The JVM applies `JAVA_TOOL_OPTIONS`/`_JAVA_OPTIONS`, and the launcher applies `JDK_JAVA_OPTIONS`, before `main`: `-javaagent`, `-Xbootclasspath/a`, `--class-path`.
  - The source launcher compiles `JavaMap.java` against `CLASSPATH`, or the default `.` (the repository root), before `main`.
  - JEP 458 (JDK 22+) compiles any other referenced `.java` file under the launched file's source root (`tools/oracle/java/`).
  - The in-program exit 3 therefore only detects the problem after the fact. The real guard is the caller's environment, and it is specified in one of three callers.
- **TJ10.**
  - recall computes the fingerprint from `JAVA_HOME` in its own environment. That variable may be unset, point to another JDK, or differ from `$(JAVA_HOME)`, because make variables are not exported.
  - If recall runs `$JAVA_HOME/bin/java` to read `java.vendor`, it also runs an unscrubbed JVM chosen by an environment variable.
  - A `make regress-java JAVA_HOME=/other` run, or a `brew upgrade` between the oracle run and the recall run, is never compared against the JVM that produced the ids.
- **TJ11.**
  - Inside the container, corpus-chosen Maven plugins and extensions run by design, so everything that leaves the container is attacker-influenced. That includes:
    - stdout carrying ANSI/OSC escapes: hidden lines, and OSC 52 clipboard writes on some terminals;
    - extra files, oversized files, and symlinks to host paths (for example `remoting.lock -> ~/.ssh/…`) placed in the output directory; a host-side `cp` into `tools/oracle/java/deps/` follows the symlink and the target could be committed;
    - a lock that pins attacker-published artifacts, which anyone can publish to Central under their own groupId.
  - Neither the argv (mounts, `--env-host`, `SSH_AUTH_SOCK`, `--privileged`, image tag) nor the way the corpus enters the container is fixed. A bind mount of `corpus/` would be a second host mount, which C18 forbids.
  - podman machine usually mounts `$HOME` into the VM (not inspected on this host), so a container escape reaches host credentials.
- **TJ12.**
  - Java points outside a method get `function=None`, and `compose.load` skips them. The records still count in recall, so the loss is invisible in every number while the "read every hit" list shrinks.
  - The design also says "with the enclosing type's name when the engine gives no context" without saying where the name comes from. That implies feed parsing Java itself.
- **TJ13.**
  - SpotBugs key strings are corpus text. Java escapes allow `\t`, `\n`, ESC and bidi characters inside them (`@SuppressFBWarnings("PATH_TRAVERSAL_IN\n<forged span line>")`). Written raw, they forge or break spans lines, and so inflate or deflate the floor.
  - `--misses` prints `<keys>`, which is corpus text reaching readers (C22).
  - A bare `@SuppressFBWarnings` (it suppresses everything), a category key or a prefix key is not in the keys file, so it leaves the denominator silently (Least confident 4).
- **TJ14.**
  - (a) `java.util.jar.JarFile`, which javac uses to follow `Class-Path`, finds `META-INF/MANIFEST.MF` and attribute names case-insensitively and handles duplicate entries and folded lines in its own way. A Python `zipfile` check written as an exact-case lookup or a substring search can pass a jar whose `class-path:` javac then follows to paths outside the jar directory.
  - (b) `verify` prints "the derived file names" (relative?). javac silently ignores a classpath entry that does not exist, so the run proceeds with a partial classpath.
  - (c) `JAVA_DEPS := .java-deps` is shared by both corpora, while `verify` requires the directory to hold no other file. That fails for every corpus, and the tempting "fix" is to weaken the rule.
  - (d) The design says "redirects refused across hosts", but urllib follows a same-host https→http redirect. There is no response size cap. The `group__artifact__version` names collide when a segment contains `__`, or on case-insensitive APFS.
- **TJ15.**
  - (a) The `unicode_escape_files` counter covers escapes "outside string and char literals". Tracking literals on raw text is desynchronised by `\u0022` itself: `String s = "\u0022 + Runtime.getRuntime().exec(c) + \u0022";` is a live `exec` that a raw lexer, and likely tree-sitter, sees as one literal. On an arbitrary target with no oracle run, this flag is the only signal.
  - (b) Java identifiers may contain Unicode format characters (`Character.isIdentifierIgnorable`), bidi controls U+202A–202E and U+2066–2069 among them. They reach compose's function-name lines, which the `bidi_lines` counter (hit lines only) does not cover.
- **TJ16.**
  - (a) Only stdout goes to a temp file and is renamed. The spans and shapes files are written in place, so a killed run leaves partial files, and a run that writes none leaves stale ones for floor or feasibility to read.
  - (b) The 20 surface runs are "under limit.py" with no seconds and no JVM flags stated.
  - (c) `test-rules.sh --timeout 0` for every language, with no outer limit: a pathological rule or an engine loop hangs `make check` with neither a pass nor a fail (L204).

## Mitigations
- **TJ9 (C16 amendment).**
  - Every caller of `JavaMap.java` builds the child environment from an allowlist, not a deny list: `PATH=/usr/bin:/bin`, `HOME`, `TMPDIR`, `LANG=C.UTF-8`, nothing else. The callers are `surface_java.py` (`subprocess` `env=`), `regress-java` (`env -i …`) and the tests.
  - The launcher gets an explicit `--class-path` naming an empty scratch directory.
  - `tools/oracle/java/` holds exactly one `.java` file.
  - The in-program refusal stays as a second, detective check.
- **TJ10 (C20 amendment).**
  - Oracle mode takes `--surface FILE`. It computes its own fingerprint (as surface mode does), exits 4 with no stdout on a mismatch, and otherwise prints one Java-only tag, for example `#jdk\t<canonical fingerprint>\t-\t0`.
  - `recall.py` (Java only) requires exactly one `#jdk` line and compares it byte for byte with the surface header's `# jdk-fingerprint:` value, in one canonical form shared by both writers. It exits 4 otherwise.
  - recall never reads `JAVA_HOME` and never runs `java`. T29's rule that unknown tags exit 2 stays for every other tag.
- **TJ11 (C18 amendment).** `make-lock.sh` fixes these points:
  - The argv is `podman run --rm --pull=never <image>@sha256:<digest> --cap-drop=all --security-opt=no-new-privileges -v "$OUT":/out:rw`, where `$OUT` comes from `mktemp -d` outside the repository. There is no other `-v`/`--mount`, no `--env-host`, no `-e` carrying a host secret, and no `SSH_AUTH_SOCK`.
  - The corpus enters by clone and checkout of the pin inside the container, or by `git archive | podman cp`. It is never a bind mount.
  - Intake: the host reads only `$OUT/<corpus>.lock`, after an `lstat` shows a regular file of at most 1 MiB. It runs `javadeps check-lock` on it before any person reads it, and then copies it by content. Container logs go to a file and are shown only through `cat -v`.
  - `check-lock` reports a bad line by line number only.
  - Review: after `check-lock`, `git diff` of the lock against the POMs' compile-scope dependencies (C18).
  - The container escape is residual (Decisions §1).
- **TJ12.**
  - The Java fallback gives `function="<type>"`, qualified with the engine's enclosing class name when the engine gives one. `function_line` is the type's line if known, otherwise 1, and `scope="type"`.
  - feed never parses Java to find the name.
  - This matches Python's `<module>` (C35).
- **TJ13.**
  - The oracle writes a key only when it matches `^[A-Z][A-Z0-9_]*$`. Any other value becomes a counted `other=N` column, with no text. `justification` is never read.
  - The spans format has a fixed column count. floor refuses a malformed line (exit 2, no floor line), as recall does.
  - `--misses` prints only keys that appear in the keys file.
  - floor prints a third line `fsb spans with no listed key: N`, so the silent denominator loss becomes visible.
- **TJ14.**
  - (a) Before starting javac, the oracle opens every classpath entry with `JarFile.getManifest()` and exits 1 on any `Class-Path`, so the check uses javac's own parser. javadeps also checks case-insensitively, and only after the SHA-256 matches.
  - (b) `verify` prints absolute real paths. The oracle refuses an entry that is not an existing regular file under the jar directory, or that resolves under the corpus root (C16's "nothing under `corpus/`").
  - (c) Each corpus gets its own directory, `.java-deps/<corpus>/`. `digest` covers the parent, recurses, and records file type (lstat).
  - (d) `fetch` refuses every redirect and caps the body size (for example 64 MiB). `check-lock` refuses `__` inside a segment and derived names that collide case-insensitively.
- **TJ15.**
  - (a) Count every `\u` that JLS 3.3 treats as an escape (an odd number of consecutive backslashes before the `u`) anywhere in the file, with no literal tracking. Over-reporting is acceptable.
  - (b) feed escapes Cf and C0/C1 characters in `function` and type names (as `\u202e`) and counts them. compose prints the escaped form.
- **TJ16.**
  - (a) `regress-java` deletes the old `.spans`/`.shapes` files before the oracle runs. The oracle writes `OUT.tmp` and renames it only on full success, always creating the file even when it is empty. floor refuses a missing spans file.
  - (b) The surface runs use `SURFACE_SECONDS` (for example 300) and the same `-Xmx4g -Xss8m -XX:+ExitOnOutOfMemoryError` as the oracle.
  - (c) Each `scan --test` runs under `tools/limit.py --seconds ${RULE_TEST_SECONDS:-600}`. A timeout is reported as `FAIL … timed out` and counted as a failure.

## Verification properties (proposed rows)
- **TJ9 (T6 extended, new T36):**
  - The caller's environment sets `JAVA_TOOL_OPTIONS=-javaagent:<canary>.jar`, `JDK_JAVA_OPTIONS=-javaagent:<canary>.jar` and `CLASSPATH=<dir holding a META-INF/services FileSystemProvider canary>`.
  - `surface_java.py` and `make regress-java` (stub corpus) then leave no marker file, and their output is byte-identical to a clean run.
  - `find tools/oracle/java -name '*.java'` lists exactly `JavaMap.java`.
- **TJ10 (T28 extended, new T37):**
  - An oracle TSV whose `#jdk` line differs from the surface header gives exit 4 and no TOTAL, whatever `JAVA_HOME` is: unset, correct or wrong.
  - A missing or duplicated `#jdk` line also gives exit 4.
  - Oracle mode with a mismatching `--surface` exits 4 with empty stdout.
- **TJ11 (new T38):**
  - With a stub `podman` on `PATH` that logs its argv, `make-lock.sh` passes exactly one `-v`, whose source is a fresh directory outside the repository, the pinned digest, and none of the forbidden flags.
  - The intake refuses a symlinked lock, a 2 MiB lock, and a line holding an ESC byte, and never prints that line's content.
- **TJ12 (T31 extended):** in one class, a `System.getenv` source in a field initialiser and a `Runtime.exec` sink in a `static {}` block make exactly one `source-sink` function. No Java record has an empty `function`.
- **TJ13 (T14 and T30 extended):**
  - A key holding `\n`, `\t`, ESC and U+202E gives exactly one spans line for its declaration, with `other=1` and no raw key.
  - floor's stdout contains no key that is missing from the keys file.
  - A malformed spans line makes floor exit non-zero with no floor line.
- **TJ14 (T16 and T17 extended):**
  - A jar with a lowercase `meta-inf/manifest.mf` holding `class-path:` is refused by `fetch` and by the oracle.
  - A relative or missing classpath entry, or one under `corpus/`, makes the oracle exit 1 before javac starts.
  - A same-host https→http redirect or an oversize body gives exit 1 and leaves no file.
  - Both corpora pass `verify` at once.
- **TJ15 (T31 extended):**
  - The `\u0022` desync line gives `unicode_escape_files: 1`.
  - A method name containing U+202E appears escaped in compose, and compose's stdout holds no byte in U+202A–202E, U+2066–2069 or the C0/C1 controls.
- **TJ16 (T33 extended, new T39):**
  - A stub oracle that writes partial spans and then exceeds `ORACLE_SECONDS=1` leaves no `.tsv`, `.spans` or `.shapes` file for the corpus, and prints `error: <c>: oracle failed` with no TOTAL.
  - A stub engine that never exits makes `test-rules.sh` exit 1 within `RULE_TEST_SECONDS` plus a small margin, with a FAIL line naming the fixture.
  - A stub that logs its argv shows `--timeout 0` in every `scan --test` call.

## Does the design close TJ1–TJ8?
| TJ | Status |
|---|---|
| TJ1 | Partly. The fixed option list and the canary are in place (L65, T10). The environment route stays open until TJ9 is fixed. |
| TJ2 | Closed as a decision (C18, C35, the T33 grep). What leaves the container is TJ11. |
| TJ3 | Mostly (T15–T18). The residual is TJ14; trust-on-first-use is accepted in C24. |
| TJ4 | Closed (L65, T11). |
| TJ5 | Partly. The surface and recall legs exist; the oracle leg and the binding are TJ10. |
| TJ6 | Mostly (L66, T34). No oracle-timeout row exists, and the side files are TJ16. |
| TJ7 | Partly (T12). The feed counters and names are TJ15; the floor keys are TJ13. |
| TJ8 | Closed for `corpus.py` (T13). The oracle's realpath re-check is omitted (low). |

## Gate 2 mitigations C16–C23: owners and test rows
| C | Owner in 03 | Rows | Missing |
|---|---|---|---|
| C16 | `JavaMap` oracle Effects; in-program refusal | T6, T10 | Environment scrub in `surface_java.py` and `regress-java`; a test that callers scrub; the "nothing under `corpus/` on the classpath" check (TJ9, TJ14b) |
| C17 | `JavaMap` oracle | T9, T11 | Minor: no fixture checks `#count excluded-module` |
| C18 | `make-lock.sh` (manual); Makefile invariant | T33 (grep) | podman argv, image pin, intake and review procedure; no test (TJ11) |
| C19 | `javadeps.py`; `regress-java` EXIT trap | T15–T18, T33 | `.sha1` cross-check and redirect refusal untested; parser differential; entry form; shared directory (TJ14) |
| C20 | `surface_java.py` (across releases); `recall.py` (environment) | T22, T28 | **The oracle leg has no owner and no row**; the check is not bound to the oracle's JVM (TJ10) |
| C21 | `JavaMap` caller obligations; `regress-java` | T33, T34 | No row for the oracle's time limit or OOM exit (the Python T22 analogue); side files (TJ16) |
| C22 | `JavaMap`, feed, floor, `corpus.py` | T12, T13, T14, T30 | Feed counters untested (T31); literal-tracking desync; key text (TJ13); "no message text" has no owner now that there is no stats file (`JavaMap: <reason>` on stderr is unbounded) |
| C23 | Tools-wide property | none | None. Note that the C21 error-file failure applies to the pinned corpora only, as C21 states |

## Decisions (the design should adopt D9–D16 as C rows, one per TJ9–TJ16)
1. **Needs your decision (TJ11 residual).** podman machine likely mounts `$HOME` into the VM by default, so a container escape reaches `~/.ssh`, `~/.m2` and tokens. The options are:
   - (a) a dedicated podman machine whose only volume is the scratch directory (recommended);
   - (b) accept the default machine's `$HOME` mount as residual risk, owned by you. Rationale: it takes a kernel or VM escape, and the step runs once per corpus pin.

   **Approval: not given.**
2. **Needs your decision only if TJ16(c) is not adopted:** accept that `make check` can hang with no verdict, owned by you. Adopting it is recommended, which makes this acceptance unnecessary.
3. C24 (the Homebrew bottle and the jar publishers when a lock is made) and C42 (macOS `RLIMIT_AS`) are unchanged. The `.sha1` file comes from the same host, so it adds a consistency check, not independent evidence; that is already inside C24.

## Limitations
- The following JDK 27 behaviours come from general knowledge and were not run:
  - JEP 458 compiling other files under the source root on demand;
  - the source launcher's default class path being `.`;
  - `JarFile` finding the manifest name and attributes case-insensitively;
  - javac silently ignoring a missing classpath entry;
  - identifier-ignorable Cf characters being accepted in identifiers.

  The TJ9 and TJ14 rows settle them, and the mitigations hold either way.
- podman machine's default mounts on this host were not inspected (`podman machine inspect`).
- Whether repo.jenkins-ci.org redirects artifact downloads (for example to a CDN) is unmeasured. If it does, "refuse every redirect" breaks the Stapler fetch, and the host allowlist must name the final host, which is a C19 change for you.
- Whether Opengrep's Java `enclosing_context` covers field initialisers and static blocks is unmeasured (C25). TJ12 holds either way.
- The design was modelled, not code. No test was run. No receipt path was named, so none was written.

## Omitted (4, low)
- Oracle `--files` accepts "NUL- or newline-separated" input, which is ambiguous, and the oracle does not re-check realpath and regular-file status as Python's oracle does. Use newline only and add the re-check (exit 2).
- `corpus.py` `langs` with two languages, or with `go`, is undefined for `files`. This is correctness, not security: require exactly one of python/java for `files`, and keep Go entries loading.
- `feed.is_test` treats a `src/test/` segment anywhere in the path as a test, so a hostile repository can hide main code from compose. That is deliberate evasion, outside the review scope.
- `JavaMap: <reason>` on stderr could carry javac message text. Print the exception class and position only.

Files:
- <repo>/docs/plans/java-map/03-program-design.md
- <repo>/docs/plans/java-map/02-architecture.md
- <repo>/docs/plans/java-map/evidence/threat-model-1.md
- <repo>/docs/plans/java-map/evidence/grounding-3.md
- <repo>/docs/plans/java-map/evidence/impact-3.md
- <repo>/docs/plans/java-map/evidence/gate2-measurements.md
- <repo>/tools/compose.py (line 44 drops records without a function)
- <repo>/tools/test-rules.sh
- <repo>/tools/limit.py
