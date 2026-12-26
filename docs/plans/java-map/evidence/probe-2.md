# Probe 2: a javac oracle for Java recall, and which projects to pin (Gate 2, C8, C9, C11)

Run on 2026-09-29 by a probe subagent. The probe was read-only on the repository, apart from this file and `probe-2/`. Scratch work was under `/tmp/java-oracle-probe/`, which peaked at about 1.5 GB: 1.0 GB of that was a Gradle home that was deleted after its build failed. Clones, jars and the local Maven repository were deleted at the end. What is left there (14 MB) is the prototype, its class files, the oracle outputs (`out/`) and `MANIFEST.txt`, which is also copied to `probe-2/`.

Tools used:
- JDK: `/opt/homebrew/opt/openjdk` (`openjdk version "27" 2026-09-15`).
- Maven 3.9.16, run on JDK 27.
- JMeter's Gradle 8.5 wrapper, run on `/opt/homebrew/opt/openjdk@17`, because Gradle 8.5 does not run on 27.
- Load average was 100–120 on the machine throughout, so every wall time below is an upper bound.

What `probe-2/` holds:
- `JdkOracle.java`: the prototype.
- `run.sh`: runs the oracle under `/usr/bin/time -l`.
- `deps.sh`, `deps-jmeter.sh` and `probe-deps.init.gradle`: the dependency steps.
- `table.py`, `signal.py`, `floor.py` and `secfloor.py`: they made the tables.
- `fixtures/T.java` with `T.expected.tsv`, and `fixtures/A.java`: the hand-checked cases.
- `MANIFEST.txt`: commits, and each jar's name, size and SHA-256 prefix.

## 1. The prototype

`JdkOracle` uses `com.sun.source.util.JavacTask`: `parse()` and then `analyze()`, with no class output. It is also passed `-proc:none -implicit:none -Xmaxerrs 1000000`. A `TreePathScanner` walks four kinds of tree and resolves each with `Trees.getElement`:
- `MethodInvocationTree`
- `NewClassTree`
- `MemberReferenceTree`
- `MemberSelectTree` and `IdentifierTree`, for fields and enum constants

It keeps an element only when `Elements.getModuleOf` names a module starting with `java.` or `jdk.`. Its output follows the contract of `tools/oracle/go` and `tools/oracle/python`, sorted and de-duplicated:

    <id>   <form>  <file>  <line>
    #file  -       <file>  1

How ids are formed:

| Use | id | form |
|---|---|---|
| method call `r.m(..)` | declaring type's canonical name + `.m` (overloads collapsed), line of the method name | `call` |
| `new T(..)`, and `this(..)`/`super(..)` written in source | `T` (a constructor counts as its class) | `call` |
| anonymous class `new T() {..}` | the named supertype `T`, including interfaces (`java.lang.Runnable`) | `call` |
| method or constructor reference `Files::exists`, `File::new` | as for a call | `ref` (Go's function value) |
| field or enum constant read | `java.lang.System.out`, `java.lang.Thread.State.NEW` | `ref` |
| field on the left of `=`, `op=`, `++`/`--` | as above | `write` |

Design points:

- **The declaring type is javac's own resolution.** javac binds a call to the most specific declaration visible from the static receiver type. So `fileInputStream.read()` gives `java.io.FileInputStream.read`, because the class overrides it. But `bufferedWriter.write(s)` gives `java.io.Writer.write`, and `list.add` gives `java.util.List.add` where `arrayList.add` gives `java.util.ArrayList.add`.
- **Implicit `super()` calls are skipped.** javac synthesizes one in each default constructor; a tree with no end position is taken to be one. There were 239–967 per corpus, and a pattern engine cannot see them.
- **Nested types use the canonical name** (`java.lang.Thread.State.NEW`). Probe 1 keys by binary name (`$`), so C10 has to settle one spelling.
- **`-XDshould-stop.ifError=FLOW` changed nothing.** Without it, the output for stapler run (a), with 3,051 errors, was byte-identical (`cmp`). `JavacTask.analyze()` attributes every class despite errors in both cases.
- **The fixture passes.** `fixtures/T.java` gives the lines in `fixtures/T.expected.tsv`. It covers each row of the table above, a static import (`max`), an inherited call on `this` (`start()` → `java.lang.Thread.start`), and a subclass receiver (`myStream.transferTo` → `java.io.FileInputStream.transferTo`). Calls on a missing type (`org.missing.Lib`) are counted as unresolved and not printed.

## 2. Candidates

Five candidates were measured, all with a Maven or Gradle build. Only `src/main/java` was read. Test sources, jsoup's `src/main/java11` multi-release overlay, and JMeter's 78 Kotlin files (`src/*/src/main/kotlin`) were left out.

| Candidate | Repo | Tag | Commit | License | Build | Kind | main `.java` |
|---|---|---|---|---|---|---|---|
| jsoup | github.com/jhy/jsoup | jsoup-1.23.2 | fbc7775c462f5b023d8db54c9a73d7ec17d53300 | MIT | Maven | library: HTML parser and HTTP client | 95 |
| Jenkins remoting | github.com/jenkinsci/remoting | 3391.va_37fa_a_305d6d | a37faa305d6de11901911082432e6d72746eae20 | MIT | Maven | agent executable plus channel library | 187 |
| Stapler | github.com/jenkinsci/stapler (`corpus/stapler`, not fetched) | the pin in `corpus.yaml` | 794e4799238d458f20cd7e1a391ab16f80bc5ee4 | BSD-style (LICENSE.txt) | Maven, 4 modules | web framework (library) | 276, incl. 6 in `core/maven-example`, which is not a reactor module |
| Commons Compress | github.com/apache/commons-compress | rel/commons-compress-1.28.0 | 852d9c23b94127feafc1649d9c7f13d4df338845 | Apache-2.0 | Maven | library: archives | 408 |
| Apache JMeter | github.com/apache/jmeter | rel/v5.6.3 | 34a2785748e9e0b14702595e8682c387869deda3 | Apache-2.0 | Gradle (Kotlin DSL), Java + Kotlin | application | 1,163 |

The candidates left out:
- Apache Ant: its build is Ant, not Maven or Gradle.
- NanoHTTPD: last release 2016.

## 3. Oracle runs

- Run (a) has the sources only, with an empty classpath.
- Run (b) adds the dependency jars: Maven `dependency:copy-dependencies -DincludeScope=compile`, or the JMeter binary distribution (§3.2).
- "Unresolved" counts invocations whose `Trees.getElement` is null or not an `ExecutableElement`, and `new` expressions whose type is an error type. Whether an unresolved site would have been a JDK use cannot be known.
- "Sites in class w/ erroneous supertype" counts printed sites inside a class whose supertype chain contains an error type. Those are the only places where javac's recovery can bind a name to the wrong class (§3.1).
- Wall time and peak RSS come from `/usr/bin/time -l`, JVM start included, with `-Xmx4g`.

| Candidate | Run | .java files | JDK sites | call | ref | write | distinct ids | javac errors | unresolved call / new / method-ref | sites in class w/ erroneous supertype | wall (s) | peak RSS (MB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| jsoup | (a) | 95 | 1,925 | 1,871 | 53 | 1 | 433 | 60 | 4 / 0 / 0 | 0 | 1.7 | 258 |
| jsoup | (b) | 95 | 1,925 | 1,871 | 53 | 1 | 433 | **0** | 0 / 0 / 0 | 0 | 1.9 | 214 |
| remoting | (a) | 187 | 5,070 | 4,449 | 619 | 2 | 829 | 310 | 35 / 10 / 0 | 34 | 2.3 | 406 |
| remoting | (b) | 187 | 5,078 | 4,457 | 619 | 2 | 829 | **0** | 0 / 0 / 0 | 0 | 2.9 | 231 |
| stapler | (a) | 276 | 3,098 | 2,833 | 265 | 0 | 635 | 3,051 | 1,979 / 176 / 0 | 1,014 | 2.8 | 543 |
| stapler | (b) | 276 | 3,240 | 2,975 | 265 | 0 | 645 | **0** | 0 / 0 / 0 | 0 | 2.2 | 270 |
| commons-compress | (a) | 408 | 6,560 | 6,156 | 394 | 10 | 768 | 353 | 545 / 46 / 0 | 138 | 2.9 | 418 |
| commons-compress | (b) | 408 | 6,575 | 6,171 | 394 | 10 | 770 | **0** | 0 / 0 / 0 | 0 | 3.5 | 392 |
| jmeter | (a) | 1,163 | 27,411 | 24,736 | 2,254 | 421 | 2,526 | 3,236 | 6,414 / 356 / 0 | 3,646 | 6.3 | 916 |
| jmeter | (b) | 1,163 | 27,700 | 25,024 | 2,255 | 421 | 2,531 | 669 | 1,128 / 96 / 0 | 3,423 | 5.8 | 882 |

Error codes:
- The (a) runs: mostly `compiler.err.doesnt.exist` (missing packages) and `method.does.not.override.superclass` (`@Override` on a method whose missing supertype declares it).
- JMeter (b): the 669 errors are `cant.resolve.location` 330, `doesnt.exist` 194, `method.does.not.override.superclass` 73, `ref.ambiguous` 38, and others. Their causes, from a plain `javac` over the same files:
  - `com.google.auto.service`: 126 `doesnt.exist` errors, a compileOnly dependency.
  - `org.apache.jmeter.testelement.schema`: 24 errors, a package written in Kotlin.
  - BouncyCastle, JavaFX, JUnit 5 and WireMock: compileOnly or testkit dependencies.

  None of them ship in `lib/`.

### 3.1 What sources-only mode costs

The (a) and (b) outputs were compared line by line (`LC_ALL=C comm`):

| Candidate | sites only in (b): missed by (a) | sites only in (a): wrong in (a) |
|---|---|---|
| jsoup | 0 | 0 |
| remoting | 8 (0.16%) | 0 |
| stapler | 144 (4.4%) | 2 |
| commons-compress | 16 (0.24%) | 1 |
| jmeter | 298 (1.1% of (b)) | 9 |

What run (a) missed:
- JDK members reached through a third-party type: Tyrus's `getHeaders()` returning a `java.util.Map`, then `Map.get`.
- Stream and collection calls chained off third-party results.
- Calls inherited from a missing third-party superclass.

The sites only in (a) are **wrong ids, not extra sites**. Their cause was reproduced in `fixtures/A.java`: an inner class extends a type that is not on the classpath, and the outer class extends `java.io.FilterInputStream`. There, `super.read(..)` in the inner class is attributed to the outer class's supertype and printed as `java.io.FilterInputStream.read`. In run (b) it resolves to the right third-party superclass, and there is no JDK site. Seen in the corpora:
- commons-compress `ZipArchiveInputStream.java:119`: an inner `BoundCountInputStream extends` commons-io `BoundedInputStream`.
- stapler `GroovierJellyScript.java:117,126`: `super.equals`/`super.hashCode` printed as `java.lang.Object.*`.

All three are inside classes counted in the "erroneous supertype" column.

### 3.2 The dependency step

| Candidate | Command | Result | Wall | Jars | Disk (jars) |
|---|---|---|---|---|---|
| jsoup | `deps.sh jsoup` | ok | 43 s | 2 | 116 KB |
| remoting | `deps.sh remoting` | ok | 103 s | 8 | 884 KB |
| commons-compress | `deps.sh commons-compress` | ok | 21 s | 7 | 9.0 MB |
| stapler | 1st try: `compile dependency:copy-dependencies` | failed on `stapler-jsp`: sibling module "has not been packaged yet" (MDEP-187) | 215 s | 21 (core only) | 9.8 MB |
| stapler | 2nd try: + `-DexcludeGroupIds=org.kohsuke.stapler` | failed on `stapler-jelly`: needs core's `tests` jar | 9 s | 22 | 9.9 MB |
| stapler | 3rd try: `test-compile` instead of `compile` | ok | 8 s | 26 | 11 MB |
| jmeter | `deps-jmeter.sh`: Gradle wrapper 8.5 on JDK 17, init script copying each project's external `compileClasspath` | **failed** in 240 s at configuration (below) | 240 s | 0 | Gradle home reached 1.0 GB, deleted |
| jmeter | fallback: `apache-jmeter-5.6.3.tgz` from archive.apache.org, SHA-512 checked against the published `.sha512`, `lib/*.jar` minus JMeter's own `jorphan.jar` | ok, but misses compileOnly dependencies | 642 s (download, slow mirror) | 141 | 71 MB |

Notes on these runs:
- The local Maven repository (`-Dmaven.repo.local`, shared by the four Maven candidates) reached 195 MB, most of it plugins.
- The stapler build ran on a copy under `/tmp`, so `corpus/stapler` was not written to.
- JMeter's configuration failed in its checksum-dependency-plugin: `Checksum/PGP violations detected on resolving configuration :classpath`. The buildscript dependency `xerces:xercesImpl:2.9.1` has a SHA-512 other than the one in `checksum.xml`, and `xml-apis:xml-apis:1.3.04` has no PGP signature. The plugin's escape hatch `-PchecksumIgnore` was **not** used, because it would run build code from dependencies that fail verification.

### 3.3 Receiver type against declaring class

This compares, for each JDK method invocation, the declaring type javac resolved with the static type of the receiver. Invocations are counted before de-duplication.

| Candidate (run) | JDK method invocations | receiver = declaring type | explicit JDK receiver, other declaring type | explicit project/3rd-party receiver | implicit `this` (inherited) | `this.`/`super.` | total differing | of which on `java.lang.Object` (any receiver) | declaring type not public |
|---|---|---|---|---|---|---|---|---|---|
| jsoup (b) | 1,710 | 1,532 | 78 | 62 | 26 | 10 | **176 (10.3%)** | 25 | 9 |
| remoting (b) | 3,806 | 3,288 | 337 | 77 | 86 | 9 | **509 (13.4%)** | 127 | 3 |
| stapler (b) | 2,631 | 2,409 | 113 | 58 | 45 | 6 | **222 (8.4%)** | 129 | 3 |
| commons-compress (b) | 5,049 | 4,640 | 240 | 92 | 66 | 11 | **409 (8.1%)** | 85 | 4 |
| jmeter (b) | 21,335 | 14,578 | 5,328 | 635 | 612 | 171 | **6,746 (31.6%)** | 324 | 49 |

Most of JMeter's share is Swing: `java.awt.Container.add` on a `javax.swing.JPanel` (1,130), and `JTextComponent.setText` on a `JTextField` (365).

Security-relevant cases, from the `differs` output:
- `java.net.URLConnection.setRequestProperty`, `getHeaderField` and `getOutputStream` on an `HttpURLConnection`.
- `java.util.Random.nextBoolean` on a `java.security.SecureRandom` (remoting).
- `java.io.Writer.write` on a `java.io.FileWriter` (JMeter, 4).
- `java.security.Principal.getName` on a `java.nio.file.attribute.UserPrincipal` (compress).
- `java.lang.reflect.AccessibleObject.isAnnotationPresent`/`getAnnotations` on a `Method`.
- `java.io.ObjectInputStream.readInt` called unqualified inside a subclass (remoting).

Sites whose id falls in the item-4 prefixes and whose receiver's type differs: jsoup 14, remoting 27, stapler 8, compress 9, jmeter 76.

The "not public" column is always `java.lang.AbstractStringBuilder` (`length`, `setLength`, `charAt`, `substring`, `capacity`), called on a `StringBuilder`/`StringBuffer`. That package-private class is not a name in a public/protected surface (probe 1, C5). A declaring-type oracle would report these as not-in-surface ids.

## 4. Security-relevant signal

This counts the sites of run (b) whose id is the prefix or starts with it, so `java.io.File` also covers `FileInputStream`, `FileWriter`, and so on. Two extra columns: the `java.io.File` class alone, and process execution (`java.lang.Runtime.exec`, `java.lang.ProcessBuilder`, `ProcessBuilder.start`).

| Candidate | Runtime | ProcessBuilder | java.io.File* | (File class) | java.nio.file | java.net | javax.xml | ObjectInputStream | javax.crypto | java.security | java.lang.reflect | java.sql | process exec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| jsoup | 0 | 0 | 4 | 4 | 7 | 98 | 25 | 0 | 0 | 0 | 6 | 0 | 0 |
| remoting | 2 | 0 | 100 | 86 | 20 | 234 | 4 | 27 | 6 | 44 | 40 | 0 | 0 |
| stapler | 0 | 0 | 34 | 33 | 17 | 44 | 3 | 0 | 0 | 0 | 210 | 0 | 0 |
| commons-compress | 2 | 0 | 73 | 69 | 179 | 1 | 0 | 0 | 20 | 16 | 4 | 0 | 0 |
| jmeter | 12 | 8 | 633 | 578 | 47 | 435 | 95 | 6 | 0 | 76 | 111 | 103 | 4 |

- remoting and compress: the `Runtime` sites are `getRuntime().availableProcessors()`, not `exec`.
- Only JMeter starts processes: `ProcessBuilder.start` in `jorphan/exec/SystemCommand.java:150` (the OS Process Sampler) and `gui/action/Restart.java:152`.
- These numbers match a text grep: 0 `ProcessBuilder` files in the four others, and 1 `Runtime.getRuntime` line in remoting.

## 5. Floor: lint-suppression markers (C11)

The markers were counted over the main `.java` files of §2 (`floor.py`), one count per line carrying the marker.

| Candidate | `NOSONAR` | `@SuppressFBWarnings` (with a find-sec-bugs / SpotBugs security key) | `nosemgrep` | `@SuppressWarnings(..)` | CodeQL / `lgtm` | NOPMD |
|---|---|---|---|---|---|---|
| jsoup | 0 | 0 (0) | 0 | 18, none security | 0 | 0 |
| remoting | 0 | 96 (**46**) | 0 | 2 (`unchecked`) | 0 | 0 |
| stapler | 0 | 56 (**27**) | 0 | 5 (`unchecked`, `deprecation`, `rawtypes`) | 0 | 0 |
| commons-compress | 79 (no rule key) | 0 | 0 | 54 (`resource` 46, `unchecked` 8) | 0 | 2 |
| jmeter | 275 (no rule key) | 0 | 0 | 257 (Error Prone keys) | 0 | 0 |

Which `@SuppressWarnings` keys were found:
- jsoup: `unchecked`, `UnusedReturnValue`, `CharsetObjectCanBeUsed`, `NonSynchronizedMethodOverridesSynchronizedMethod`, `MethodDoesntCallSuperMethod`, `deprecation`, `unused`, `rawtypes`, `AssignmentToNull`.
- jmeter: `JdkObsolete` 47, `unchecked` 40, `deprecation` 31, `rawtypes` 22, `JavaUtilDate` 20, `RedundantOverride` 15, `NonApiType` 10, `DefaultCharset` 9, and 29 other Error Prone keys.
- None is security-looking.

`NOSONAR` names no rule. Only its free text says why, and in compress and JMeter it is almost never security:
- compress: 0 of 79 lines mention a security word.
- JMeter: 3 lines say "no hardcoded password", e.g. `MailerModel.java:98`.

The security keys on `@SuppressFBWarnings` were counted by `secfloor.py`, which checks each key against a list of find-sec-bugs and SpotBugs security patterns in that script.
- **remoting, 46 annotations:**
  - Keys: `URLCONNECTION_SSRF_FD` 12, `PATH_TRAVERSAL_IN` 9, `UNENCRYPTED_SOCKET` 4, `OBJECT_DESERIALIZATION` 3, `DESERIALIZATION_GADGET` 3, `IMPROPER_UNICODE` 3, `WEAK_TRUST_MANAGER` 3, `UNENCRYPTED_SERVER_SOCKET` 2, `INFORMATION_EXPOSURE_THROUGH_AN_ERROR_MESSAGE` 2, `FORMAT_STRING_MANIPULATION` 2, and one each of `REDOS`, `HARD_CODE_PASSWORD`, `CIPHER_INTEGRITY`, `STATIC_IV`, `WEAK_HOSTNAME_VERIFIER`, `WEAK_MESSAGE_DIGEST_MD5`.
  - Targets, by a heuristic on the next code line: 37 methods or constructors, 7 types, 2 other.
- **stapler, 27 annotations:**
  - Keys: `PATH_TRAVERSAL_IN` 6, `URL_REWRITING` 5, `INFORMATION_EXPOSURE_THROUGH_AN_ERROR_MESSAGE` 4, `URLCONNECTION_SSRF_FD` 4, `XSS_SERVLET` 3, `HTTPONLY_COOKIE` 2, `INSECURE_COOKIE` 2, `UNVALIDATED_REDIRECT` 2, `REQUESTDISPATCHER_FILE_DISCLOSURE` 2, `FILE_UPLOAD_FILENAME` 1, `GROOVY_SHELL` 1.
  - Targets: 24 methods or constructors, 2 types, 1 other.

An `@SuppressFBWarnings` annotates a *declaration* (mostly a method), not a line. Python's `# nosec` marks the line of the call. So in Java a floor site would be "the annotated declaration contains a point", not "the marked line has a point".

Examples, three per marker where there are three:
- **remoting `@SuppressFBWarnings`:**
  - `hudson/remoting/Capability.java:178`: `OBJECT_DESERIALIZATION`, on `public static Capability read(InputStream is)`
  - `hudson/remoting/Channel.java:1014`: `URLCONNECTION_SSRF_FD`, "Callers are privileged controller-side code.", on `preloadJar(ClassLoader local, URL... jars)`
  - `hudson/remoting/Checksum.java:78`: `URLCONNECTION_SSRF_FD`, on `static Checksum forURL(URL url)`
- **stapler `@SuppressFBWarnings`:**
  - `core/.../io/jenkins/servlet/http/CookieWrapper.java:8`: `{"HTTPONLY_COOKIE", "INSECURE_COOKIE"}`, "TODO needs triage"
  - `CookieWrapper.java:30`: same keys, "for compatibility"
  - `core/.../io/jenkins/servlet/http/HttpServletResponseWrapper.java:37`: `{"UNVALIDATED_REDIRECT", "URL_REWRITING", "XSS_SERVLET"}`, on a class
- **commons-compress `NOSONAR`:**
  - `archivers/cpio/CpioArchiveInputStream.java:235`: `// NOPMD NOSONAR`
  - `archivers/dump/DumpArchiveEntry.java:534` and `:535`: `// NOSONAR` on an `equals` comparison
- **jmeter `NOSONAR`:**
  - `bshclient/.../BeanShellClient.java:108`: `e.printStackTrace(); // NOSONAR No way to log here`
  - `components/.../reporters/MailerModel.java:98`: `// NOSONAR no hardcoded password`
  - `core/.../JMeter.java:1413`: `System.out.println("Command: "+command+" received from "+address);//NOSONAR`
- **`@SuppressWarnings`:**
  - jsoup `Connection.java:47`: `("unused")`
  - compress `ArchiveInputStream.java:103`: `("resource")`
  - jmeter `BeanShellClient.java:98`: `("CatchAndPrintStackTrace")`
- **`nosemgrep`, CodeQL and `lgtm`:** none in any candidate.

## What was measured, per decision

**C9 (the oracle):**
- A `JavacTask` oracle resolves every JDK use it can see:
  - 1.7–6.3 s and at most 916 MB RSS per project, up to 1,163 files.
  - **0 javac errors and 0 unresolved sites for the four Maven candidates once their compile-scope jars are on the classpath.**
- Without jars (run (a)), it misses up to 4.4% of sites (stapler) and prints 1–9 wrong ids per project. Every wrong id sits in a class whose supertype is unresolved. So a jar-less or error-carrying file cannot be treated like a clean one. The Python oracle's `unchecked` category is the precedent.
- The id "the declaring type as javac resolves it" differs from the receiver's static type on 8–14% of JDK method invocations in the four Maven candidates, and on 32% in JMeter. Some of those ids are not public types (`AbstractStringBuilder`). This interacts with probe 1's C10 question, whether a name is keyed by declaring type or by member of type.
- Getting the jars needs a working build:
  - It was one Maven command for three candidates.
  - Stapler took three attempts (`test-compile`, plus excluding the reactor's own group).
  - JMeter's Gradle build could not be configured without disabling its dependency verification.

**C8 (the corpora):**
- Only remoting and stapler combine all three: a javac-clean run (b), direct JDK use in the security areas, and security-keyed suppression markers.
  - remoting: network 234, `java.io.File*` 100, `ObjectInputStream` 27, `java.security` 44, `javax.crypto` 6, reflection 40; 46 markers.
  - stapler: reflection 210, network 44, files 34 + 17; 27 markers.
- **Neither starts a process.** Of the five, only JMeter does (4 sites), and JMeter mixes Kotlin into Java, which a javac oracle cannot type. After the distribution jars, 669 errors and 3,423 sites in classes with an erroneous supertype remain.
- commons-compress is javac-clean and heavy on `java.nio.file` (179 sites), but has no security-keyed markers.
- jsoup is clean but small (95 files), and has no markers.

**C11 (the marker):** `@SuppressFBWarnings` with a find-sec-bugs or SpotBugs security key is the only marker found that names a security finding. It is present in the two Jenkins projects only.
- `NOSONAR` carries no rule id.
- `@SuppressWarnings` keys found here are all compiler or Error Prone checks.
- `nosemgrep`, CodeQL and `lgtm` never occur.

## Exact commands

```sh
J=/opt/homebrew/opt/openjdk/bin
mkdir -p /tmp/java-oracle-probe/{src,classes,corpora,jars,out}
$J/javac -nowarn -d /tmp/java-oracle-probe/classes /tmp/java-oracle-probe/src/JdkOracle.java

# corpora (commits in §2)
cd /tmp/java-oracle-probe/corpora
git clone -q --depth 1 --branch 3391.va_37fa_a_305d6d https://github.com/jenkinsci/remoting remoting
git clone -q --depth 1 --branch jsoup-1.23.2 https://github.com/jhy/jsoup jsoup
git clone -q --depth 1 --branch rel/commons-compress-1.28.0 https://github.com/apache/commons-compress commons-compress
git clone -q --depth 1 --branch rel/v5.6.3 https://github.com/apache/jmeter jmeter
ln -sfn <repo>/corpus/stapler stapler

# file lists: main sources only
for d in stapler remoting jsoup commons-compress jmeter; do
  (cd corpora/$d && find -L . -path '*/src/main/java/*.java' -not -path './.git/*' | sed 's#^\./##' | sort) > out/$d.files
done

# (a) sources only; (b) with jars
./run.sh <name> a
./run.sh <name> b "$(ls -d jars/<name>/*.jar | tr '\n' ':')"
#   run.sh = timeout 900 /usr/bin/time -l $J/java -Xmx4g -cp classes JdkOracle \
#            --root corpora/<name> --files out/<name>.files [--cp <jars>] \
#            --stats out/<name>.<m>.stats.json --differs out/<name>.<m>.differs.tsv > out/<name>.<m>.tsv

# dependency jars (Maven): deps.sh <name> =
mvn -B -q -Dmaven.repo.local=/tmp/java-oracle-probe/m2 dependency:copy-dependencies \
    -DincludeScope=compile -DoutputDirectory=/tmp/java-oracle-probe/jars/<name>
# stapler, in a copy (rsync -a --exclude .git corpora/stapler/ stapler-build/):
mvn -B -q -Dmaven.repo.local=/tmp/java-oracle-probe/m2 -DskipTests -Denforcer.skip=true \
    -Dspotless.check.skip=true -Dspotbugs.skip=true -Dcheckstyle.skip=true -Dmaven.javadoc.skip=true \
    -Djacoco.skip=true test-compile dependency:copy-dependencies -DincludeScope=compile \
    -DexcludeGroupIds=org.kohsuke.stapler -DoutputDirectory=/tmp/java-oracle-probe/jars/stapler
# jmeter (failed): JAVA_HOME=/opt/homebrew/opt/openjdk@17 GRADLE_USER_HOME=/tmp/java-oracle-probe/gradle-home \
#   ./gradlew --no-daemon --no-configuration-cache -q --init-script probe-deps.init.gradle probeCopyDeps
# jmeter (fallback):
curl -sSfLO https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz
curl -sSfLO https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512
shasum -a 512 apache-jmeter-5.6.3.tgz     # = 5978a1a3…e689083, as published
tar xzf apache-jmeter-5.6.3.tgz apache-jmeter-5.6.3/lib && cp apache-jmeter-5.6.3/lib/*.jar jars/jmeter/ && rm jars/jmeter/jorphan.jar

# tables
python3 tools/table.py jsoup:a jsoup:b remoting:a remoting:b stapler:a stapler:b \
    commons-compress:a commons-compress:b jmeter:a jmeter:b
(cd out && export LC_ALL=C; comm -23 <n>.a.tsv <n>.b.tsv; comm -13 <n>.a.tsv <n>.b.tsv)
python3 tools/signal.py out/{jsoup,remoting,stapler,commons-compress,jmeter}.b.tsv
python3 tools/floor.py corpora/<n> out/<n>.files
python3 tools/secfloor.py corpora/<n> out/<n>.files
```
