# Slice 3: pinned, reviewed dependency jars, and the with-jars oracle on both corpora

## Engineering

sf-implement built this on 2026-10-01, on base commit 76de1d1. The machine rebooted after the lock runs, the `make java-deps` runs and the first witness (4) run. The run resumed from the files on disk: all five TDD cycles and both locks were complete. `check-lock`, `verify`, `make java-deps`, witness (4), `make java-test` and `make check` were all rerun after the reboot, and the numbers below come from those reruns. The red and green line for each row is in [tdd-slice-3.md](tdd-slice-3.md).

### What was built

- **`tools/javadeps.py`** (C19, C35, C46, C61 (1)). It has four commands.
  - `check-lock LOCK` exits 2 on the first bad line. The message names only the line number, never the line's content. It also refuses:
    - an empty lock;
    - a missing final newline;
    - non-ASCII bytes;
    - a field count other than 6;
    - a segment outside `[A-Za-z0-9._-]+`, a segment that is `.` or `..`, or one that holds `__`;
    - an empty dot-part in a group;
    - a host not in the allowlist;
    - a SHA-256 that is not 64 lowercase hex characters;
    - a derived file name that collides case-insensitively with an earlier one.
  - `fetch LOCK DIR`, through the seam `fetch(lock, dir, hosts=ALLOWED, context=None)`. It uses `http.client.HTTPSConnection`, so it follows no redirect and reads no proxy variable, and any status other than 200 is an error.
    - Only a response framed by `Content-Length` alone is read: any `Transfer-Encoding` header, or no `Content-Length`, is refused before the body (review fix 3). A `Content-Length` that is not ASCII digits is refused (`bad Content-Length`, fix 5), and one over 64 MiB fails before reading. The count while reading stays as a second guard.
    - The checks run in this order: the SHA-256 against the lock, then the SHA-1 against the host's `.sha1` (capped at 1 KiB), then the archive shape and `Class-Path`. The jar's last 65,557 bytes must hold exactly one end-of-central-directory signature, and that record plus its comment must end exactly at EOF, so Python's zipfile and the JDK's `JarFile` start from the same record (review fix 2). Then every case-insensitive `meta-inf/manifest.mf` entry gets the case-insensitive `Class-Path` check.
    - A regular file already under the jar's name with the lock's SHA-256 and no `Class-Path` is kept. Anything else under that name is deleted before the download (fix 7). The jar is downloaded to a temp file in DIR and renamed into place only after every check passes. The temp file is deleted on every path.
  - `verify LOCK DIR` prints the classpath: absolute real paths in lock order, joined with `:`. DIR is stripped of trailing slashes and lstat-ed as named, so DIR itself may not be a symlink (nor end in `.` or `..`), while a symlinked parent is followed and the real path printed (fix 8). It exits 1 with nothing on stdout when:
    - DIR holds any entry not derived from the lock;
    - a jar is missing, is not a regular file, has a different SHA-256, an ambiguous end-of-central-directory record or a `Class-Path`;
    - a path holds `:`.
  - `digest DIR` returns one SHA-256 over every entry under DIR. Each entry adds its sorted relative path, its lstat type, and either a regular file's bytes or a symlink's target. It never follows a link, and an unreadable directory, DIR included, makes it exit 1 with no digest (fix 4).
- **`tools/oracle/java/deps/make-lock.sh`** (C43, C49). The `IMAGE` and `DIGEST` constants are at the top. The podman argv is exactly C43's. The corpus's repository URL and pin come from `corpus.load`.
  - Inside the container, it clones and checks out the pin, and checks that `HEAD` equals the pin. It writes a `settings.xml` with two mirrors, so Maven can use only the two allowed hosts:
    - `central` → `https://repo1.maven.org/maven2/`;
    - `repo.jenkins-ci.org` for `*,!central` → `https://repo.jenkins-ci.org/public/`.
  - It then runs `mvn -B -C -ntp … -DskipTests <skips> package dependency:copy-dependencies -DincludeScope=compile -Dmdep.useRepositoryLayout=true`.
  - It writes one lock line per copied jar:
    - the coordinates come from the repository-layout path;
    - the host comes from the jar's `_remote.repositories` entry, which must be exactly `central` or `repo.jenkins-ci.org`;
    - the jar's SHA-1 must equal the `.sha1` stored next to it in the local repository;
    - the copy must be byte-equal to the local repository's file.
  - A copied jar that is absent from the local repository is accepted only when its SHA-256 equals a jar the build wrote under some `target/`. That is a reactor module, which the oracle compiles from source, so it is logged and left out of the lock. Any other jar absent from the local repository is an error.
  - Intake on the host:
    - `[ -L ]` and `[ -f ]`, which are lstat, then a 1 MiB cap;
    - `javadeps check-lock`;
    - a copy by content (`cat` into a temp file, then `mv`).
  - Container output goes to a log file and reaches the terminal only through `tail | cat -v`. The scratch directory is deleted on exit, and the log is deleted on success.
- **`Makefile`**: `JAVA_DEPS := .java-deps`, `JAVA_LOCKS := tools/oracle/java/deps`, and `java-deps`, which runs `check-lock`, `fetch` and then `verify` (fix 6) for remoting and Stapler and prints each jar count. `java-deps` is in `.PHONY` and in the header list.
- **`.gitignore`**: `.java-deps/`.
- **`tests/tools/test_javadeps.py`**: T15, T16, T17, T18 and T38. No test touches the network. T16 runs a local TLS server with a CA that `openssl` creates at test time. T38 runs against a stub `podman` with `JAVA_LOCKS` and `TMPDIR` in the test's temp directory.
- **The two locks**, written by `make-lock.sh`.

### The image

- `IMAGE=docker.io/library/maven`, `DIGEST=71a6832f657180ea206901ffc548c0e73a257cb09b4912619177586d0268d59c`.
- That digest is the `linux/arm64` manifest of the tag `maven:3.9-eclipse-temurin-21`. It was read on 2026-10-01 with `podman manifest inspect docker.io/library/maven:3.9-eclipse-temurin-21`, and pulled once with `podman pull docker.io/library/maven@sha256:71a6…d59c` (image ID `c288880963ad…`, 579 MB).
- Measured in the container: Apache Maven 3.9.16, Temurin `jdk-21.0.12.1+1`, git 2.43.0, Ubuntu 24.04.5, `uid=0`.
- Why this image:
  - it is the official Maven image, the publisher of the build tool itself;
  - it is Maven 3.9 on an LTS JDK 21, which is at least the JDK 17 that both Jenkins parent POMs need;
  - it ships git, so the corpus enters by clone (C43);
  - it has an arm64 build, the podman machine's architecture.
- It is the only image pulled for this slice.

### The locks

| corpus | lines | from repo1.maven.org | from repo.jenkins-ci.org | reactor modules left out | Maven build (in container) | `make-lock.sh` wall |
|---|---|---|---|---|---|---|
| `remoting` | 8 | 6 | 2 | none (one module) | BUILD SUCCESS, 01:12 min | 1:20 |
| `stapler` | 26 | 20 | 6 | `org.kohsuke.stapler:stapler:999999-SNAPSHOT`, `org.kohsuke.stapler:stapler-jelly:999999-SNAPSHOT` | BUILD SUCCESS, 03:07 min | 3:22 |

Probe-2 §3.2 also copied 8 jars for remoting and 26 for Stapler. All 6 of Stapler's jars from repo.jenkins-ci.org are Jenkins-published artifacts, as M1 found: `annotation-indexer`, `commons-jelly`, `commons-jexl`, `tiger-types`, `json-lib` and `jellydoc-annotations`. remoting's two are `annotation-indexer` and `access-modifier-annotation`. None of those 8 jars (7 distinct; `annotation-indexer` is in both locks) is on Central: `curl -I` on each jar's `repo1.maven.org` URL gave 404 for all 7. Every jar Central serves came from Central. The lock records the host Maven actually used.

`check-lock` exits 0 on both locks (rerun after the reboot).

### POM evidence per lock line (for the main agent's review tables, C58)

These are the declarations I found. The main agent writes the review tables (C58).

remoting (`corpus/remoting/pom.xml`; parent `org.jenkins-ci:jenkins:1.142`):

| lock line | evidence |
|---|---|
| `args4j:args4j:2.37` | `pom.xml:74-79`, compile, optional |
| `org.glassfish.tyrus.bundles:tyrus-standalone-client-jdk:2.2.2` | `pom.xml:80-85`, compile, optional |
| `org.jenkins-ci:constant-pool-scanner:1.2` | `pom.xml:86-91`, compile, optional |
| `com.github.spotbugs:spotbugs-annotations:4.9.8` | `pom.xml:92-103`, provided, optional; the version is `spotbugs-annotations.version` 4.9.8 in the parent `jenkins-1.142.pom:153` |
| `jakarta.websocket:jakarta.websocket-client-api:2.2.0` | `pom.xml:104-109`, provided |
| `net.jcip:jcip-annotations:1.0` | `pom.xml:110-116`, provided, optional |
| `org.kohsuke:access-modifier-annotation:1.35` | `pom.xml:117-123`, provided, optional |
| `org.jenkins-ci:annotation-indexer:1.18` | transitive: `access-modifier-annotation-1.35.pom:72-77` declares it at compile scope |

Stapler (the reactor `corpus/stapler/pom.xml` with modules core, jsp, jelly and groovy; parent `org.jenkins-ci:jenkins:2.1397.v033314c396ee`):

| lock line | evidence |
|---|---|
| `com.github.spotbugs:spotbugs-annotations:4.10.3` | `pom.xml:85-95`, optional; the version is `spotbugs-annotations.version` 4.10.3 in the parent POM (line 57) |
| `com.sun.xml.txw2:txw2:20110809` | `core/pom.xml:20-25` |
| `javax.xml.stream:stax-api:1.0-2` | transitive: `txw2-20110809.pom:56-60` |
| `relaxngDatatype:relaxngDatatype:20020414` | transitive: `txw2-project-20110809.pom:95-99`, the parent POM of txw2 |
| `javax.annotation:javax.annotation-api:1.3.2` | `core/pom.xml:50-54` |
| `commons-beanutils:commons-beanutils:1.11.0` | `core/pom.xml:26-30` |
| `commons-logging:commons-logging:1.4.0` | transitive: `commons-beanutils-1.11.0.pom:81-85` declares 1.3.5; the version is managed to 1.4.0 by `pom.xml:66-70` (dependencyManagement) |
| `commons-collections:commons-collections:3.2.2` | transitive: `commons-beanutils-1.11.0.pom:86-90`, and `commons-jelly-1.1-jenkins-20260418.pom:80-85` |
| `commons-codec:commons-codec:1.22.1` | `core/pom.xml:31-35` |
| `commons-io:commons-io:2.22.0` | `core/pom.xml:36-40` |
| `jakarta.annotation:jakarta.annotation-api:3.0.0` | `core/pom.xml:41-45` |
| `jakarta.servlet:jakarta.servlet-api:5.0.0` | `core/pom.xml:108-113`, provided; also `jsp/pom.xml:25-30`, `jelly/pom.xml:47-52` and `groovy/pom.xml:30-35` |
| `jakarta.servlet.jsp:jakarta.servlet.jsp-api:3.0.0` | `jsp/pom.xml:31-36`, provided |
| `org.apache.commons:commons-fileupload2-core:2.0.0-M5` | `core/pom.xml:56-60`; the version is `core/pom.xml:15` |
| `org.apache.commons:commons-fileupload2-jakarta-servlet5:2.0.0-M5` | `core/pom.xml:61-65`; the version is `core/pom.xml:15` |
| `org.codehaus.groovy:groovy-all:2.4.21` | `core/pom.xml:66-76`, optional; also `groovy/pom.xml:20-24` |
| `org.eclipse.jetty.toolchain:jetty-servlet-api:4.0.9` | `core/pom.xml:77-81` |
| `org.jenkins-ci:annotation-indexer:1.18` | `core/pom.xml:82-87` |
| `org.jenkins-ci:commons-jelly:1.1-jenkins-20260418` | `jelly/pom.xml:37-41`; the version is `jelly/pom.xml:15` |
| `org.jenkins-ci:commons-jexl:1.1-jenkins-20111212` | transitive: `commons-jelly-1.1-jenkins-20260418.pom:133-138`, compile |
| `org.jvnet:tiger-types:2.2` | `core/pom.xml:88-92` |
| `org.jvnet.localizer:localizer:1.31` | `core/pom.xml:93-97` |
| `org.kohsuke.metainf-services:metainf-services:1.11` | `core/pom.xml:98-102`, and `jsp/pom.xml:20-24`, `jelly/pom.xml:42-46`, `groovy/pom.xml:25-29`; the version is managed by `pom.xml:76-80` |
| `org.kohsuke.stapler:json-lib:2.4-jenkins-15` | `core/pom.xml:103-107` |
| `org.dom4j:dom4j:2.2.0` | `jelly/pom.xml:32-36` |
| `io.jenkins.tools.maven:jellydoc-annotations:260.v559a_7cf363d2` | `jelly/pom.xml:24-31`, compile; the version is `jellydoc-maven-plugin.version` in the parent POM (line 67) |

Corpus POM ranges are each `<dependency>` element's first and last line, computed with `awk` over the POM. Published POM ranges were read from `grep -n` context. The published POMs were read with `curl` from the two hosts.

### `make java-deps`

| run | exit | wall | output |
|---|---|---|---|
| first fetch | 0 | 19.7 s | `remoting: 8 jars in .java-deps/remoting`, `stapler: 26 jars in .java-deps/stapler` |
| second run (jars present: SHA-256 and `Class-Path` rechecked, nothing downloaded) | 0 | 5.2 s | same |
| after the reboot | 0 | 5.5 s | same |

`.java-deps/` holds 11 MB. After the reboot, `javadeps verify` exits 0 on both directories, printing 8 and 26 classpath entries.

### Witness (4): the with-jars oracle on both corpora

Run as 04-slices "Witness commands", Slice 3 block (4), under bash, writing to `scan-results/java-map/`. These are the post-reboot numbers; the run before the reboot gave the same ones.

| corpus | files | exit | `#jdk` | `#count error-file` | `call` | probe-2 (b) `call` | difference | `java.lang.System.getProperty` `call` |
|---|---|---|---|---|---|---|---|---|
| `remoting` | 187 | 0 | 1 | 0 | 4,449 | 4,457 | −0.18% | 22 |
| `stapler` | 270 | 0 | 1 | 0 | 2,969 | 2,975 | −0.20% | 5 |

Other counts from the same TSVs:
- remoting: `ref` 1,326, `write` 2, `array-member` 128, `constant` 49, and 187 `#file` lines;
- Stapler: `ref` 2,341, `array-member` 108, `constant` 26, and 270 `#file` lines;
- both refused files are empty.

Stapler lists 270 files where probe-2 listed 276. The six missing files are `core/maven-example/src/main/java/example/*.java`, which slice 2's `paths` (`core/src/main/java/` and the other three modules) leave out. Both differences are inside 5%. The `ref` counts are higher than probe-2's by design: annotation uses are `ref` sites, and C6 constants print no site.

### Invariant disposition (C61 (6))

None in this slice. C61 (6) places the remaining invariants in slice 6.

### Deviations from the contracts, and judgement calls

1. **Stapler's IDE files were moved out of the corpus, and the reboot deleted them.**
   - The first witness (4) run printed `corpus stapler: has local changes` and exit 2.
   - The cause was four untracked files, `core/.factorypath`, `groovy/.factorypath`, `jelly/.factorypath` and `jsp/.factorypath`, dated 2026-09-29 13:36. They are Eclipse/m2e factory-path files listing `M2_REPO/…` jars, written by an IDE, not by the corpus. The `.project` and `.settings/` files from the same time are ignored by the corpus's `.gitignore`.
   - I moved the four files to `/tmp/jm3/stapler-ide-files/` so that `corpus.py verify stapler` passes. The reboot cleared `/tmp`, so they are gone.
   - An IDE regenerates them when it opens the project. They are outside this slice's scope, and this needs the user's attention.
2. **`package`, not probe-2's `test-compile` plus `-DexcludeGroupIds=org.kohsuke.stapler`.**
   - That group also holds `json-lib`, which is a real dependency and not a reactor module.
   - `package` with `-DskipTests` makes every reactor sibling resolve to its built jar (MDEP-187), and the same command works for a single-module corpus.
   - Reactor modules are then left out by a rule that does not depend on the corpus: the jar is absent from the local repository and byte-equal to a jar under some `target/`.
   - The cost is that more of the corpus's own build runs inside the container. remoting's build ran shade and assembly. This is in TJ11's accepted scope: corpus-chosen plugins run inside the container by design.
3. **The two-mirror `settings.xml`.** Maven 3.9's built-in central is `repo.maven.apache.org`, which is not an allowed host. The `central` mirror makes Maven resolve from `repo1.maven.org` itself. Every other repository a POM names, plugin repositories included, goes to the Jenkins public repository. So "the host Maven resolved it from" is the mirror id recorded in `_remote.repositories`, which is always one of the two allowed hosts.
4. **The image is pinned by the arm64 platform manifest digest, not the multi-arch index digest, and `IMAGE` has no tag.** `IMAGE@sha256:DIGEST` with `--pull=never` resolves the pulled image by that digest (measured). The tag is named in a comment.
5. **The `.sha1` cross-check runs twice.** In the container, `mvn -C` (strict checksums) runs, and the script compares the jar's SHA-1 with the `.sha1` stored next to it. In `fetch`, the SHA-1 is checked again against the host's published `.sha1`.
6. **`make-lock.sh` reads `JAVA_LOCKS` from the environment** to override the destination directory, so T38 writes nothing into the repository. It honours `TMPDIR` for the scratch directory and the log; the test sets it.
7. **`make-lock.sh` keeps the container log on failure.** It prints the log's path, to be read with `cat -v`. The log is deleted on success. The scratch volume is always deleted.
8. **`fetch` keeps a jar already in DIR that is a regular file with the lock's SHA-256 and no `Class-Path`.** That makes reruns cheap (5 s). Anything else under the jar's name is deleted before the download, so wrong bytes or a symlink are replaced on success and gone on failure (review fix 7; T16 pins all four cases). On a failure, jars from earlier lines stay in place: each was fully checked. "No partial file" is read as: no temp file and no unchecked jar.
9. **`verify` also rechecks the archive shape and `Class-Path`**, beyond 03's contract (SHA-256 and no stray file). The oracle checks `Class-Path` again with `JarFile` (C46). `verify` refuses a DIR that is itself a symlink in every spelling (`link`, `link/`, `link/.`), and follows a symlinked parent to the real path (fix 8).
10. **`check-lock` exits 2 on an unreadable lock** as well. Its message names the path and the reason, never the content.
11. **`java-deps` names `remoting stapler` in its recipe.** `JAVA_CORPORA` belongs to slice 6 (03 Makefile section), and this slice's scope names only `JAVA_DEPS`, `JAVA_LOCKS` and `java-deps`.
12. **The lock lines are sorted** with `LC_ALL=C sort` in the container. 03 names no order.
13. **T16 needs `openssl`** at test time to make the CA and server certificate. `openssl` is in the slice's tool list. Python's default context checks X.509 strictly, so the test CA states `keyUsage` and `subjectKeyIdentifier`. LibreSSL, macOS's `/usr/bin/openssl`, adds no SKI by default; see 14.
14. **Two failures that appeared only after the reboot, both fixed (tdd-slice-3.md, "Fixes after the reboot").** The reboot moved `/opt/homebrew/bin` late in PATH, so `bash` became macOS's 3.2 and `openssl` became LibreSSL 3.3.6.
    - `make-lock.sh` did not parse under bash 3.2. It held `case` patterns inside `$(cat <<'INNER' …)`. The container script is now read with `IFS= read -r -d '' INNER <<'INNER' || true`, and T38 runs the script under every bash present. The real lock runs used Homebrew bash 5.3 before the reboot. A stub `podman` saw the same container script under both bashes, so the locks did not need remaking.
    - T16's test CA lacked a Subject Key Identifier under LibreSSL. This was a fixture defect, and javadeps did not change.
15. **Review fixes (tdd-slice-3.md, "Review fixes").** Beyond the wording of deviations 8 and 9 and the entries above:
    - **Framing refusal (fix 3).** `fetch` reads only responses framed by `Content-Length` alone. 03 says "caps a body at 64 MiB", and under `Transfer-Encoding: chunked` with a chunk size of `-1`, `http.client`'s `read(amt)` reads to EOF, so that cap did not bound memory. T16 measured 401 MiB peak RSS while 160 MiB streamed. Refusing that framing breaks neither host. Measured on 2026-10-01 with `curl -sI -H 'Accept-Encoding: identity'`: `args4j-2.37.jar` and its `.sha1` on repo1.maven.org gave `HTTP/2 200` with `content-length: 158359` and `40`, and `annotation-indexer-1.18.jar` and its `.sha1` on repo.jenkins-ci.org gave `HTTP/1.1 200` with `Content-Length: 17746` and `40`. None had `Transfer-Encoding`. Then, through the same `http.client` GET that `fetch` sends, all 68 requests for the locks' 34 jars and 34 `.sha1` files came back as `HTTP/1.1 200` with `Content-Length`, no `Transfer-Encoding` and no `Content-Encoding` (26+26 on repo1.maven.org, 8+8 on repo.jenkins-ci.org).
    - **End-of-central-directory rule (fix 2).** A jar whose last 65,557 bytes hold more than one `PK\x05\x06`, or whose record and comment do not end exactly at EOF, is refused even if no reader would be misled. That rules out, for example, a jar with a stored nested jar near its end. All 34 locked jars pass.
    - **`make java-deps` verifies after fetching (fix 6).** By hand: a copy of `.java-deps/` with a stray `remoting/args4j__args4j__2.36.jar`, run with `make java-deps JAVA_DEPS=<copy>`, exited 0 before the fix. After it, the same run printed `error: …/remoting: 1 file(s) not in the lock` and exited 2. With the stray removed, it exits 0.
    - **Not done, as the review directed:** a total deadline for a slow-drip download, a cap on the container log, a limit on the number of manifest entries, and podman resource limits. The main agent records them as limits.

### Checks run

- Single test file after each green: `.venv/bin/python -m unittest -v tests.tools.test_javadeps` (tdd-slice-3.md).
- `make-lock.sh remoting` and `make-lock.sh stapler`, for real, each exit 0. No `make-lock.*` scratch or log is left in `$TMPDIR`.
- `check-lock` on both locks: exit 0. `javadeps verify` on both jar directories: exit 0.
- `make java-deps`: exit 0, three times.
- Witness (4), as above.
- `make java-test` on the final bytes, under `set -o pipefail` and `timeout 3000`, after the reboot fixes. It printed `exit=0` in 2:25.
  - `Ran 29 tests … OK`, then `Ran 49 tests … OK (skipped=1)`, the darwin APFS skip in test_corpus. `grep -cE '^(OK|OK \(skipped=[0-9]+\))$'` prints 2.
  - 0 `test_T` lines read skipped, FAIL or ERROR.
  - `... ok` lines: T1–T22, T32, T36a, T36b, T37, T38, T42 and T45. This slice's T15, T16, T17, T18 and T38 are among them.
  - The first post-reboot run failed T16 and T38. That was the PATH change in deviation 14, fixed as tdd-slice-3.md records.
- `make check` on the final bytes, under `set -o pipefail` and `timeout 5400`.
  - The first run, at load averages of 45–340 just after the reboot: `unit` ran 234 tests, `OK (skipped=113)`, but `test-rules.sh` printed `passed=69 failed=1`. The failure was `python/poi-propagator generated/poi-propagator/01.py` (`ruleid` annotation with no YAML rule), the load failure of Known limits (g): `test-rules.sh` passes no `--timeout 0`. This slice touches no rule or fixture. Rerun alone, the pair printed `166/166: ✓ All tests passed` in 11 s.
  - The rerun, at load averages of 13–47: `exit=0` in 22:00. `unit` ran 234 tests, `OK (skipped=113)`; `test-rules.sh` printed `passed=70 failed=0 no-fixture=0`.
- Typechecking: the Python code has no typechecker. Every oracle run compiles `JavaMap.java`, which this slice did not change.
- **After the review fixes, on the final bytes** (`javadeps.py` `c51968cc…`, `test_javadeps.py` `a460ca78…`, `Makefile` `e0d02fd1…`, 2026-10-02, load averages 12–19):
  - `.venv/bin/python -m unittest -v tests.tools.test_javadeps`: 5 tests, `OK`; T15, T16, T17, T18 and T38 each `... ok`.
  - `make java-test` under `set -o pipefail` and `timeout 3000`: `exit=0` in 3:20. `Ran 29 tests … OK`, then `Ran 49 tests … OK (skipped=1)`, so 2 `OK` lines. 0 `test_T` lines read skipped, FAIL or ERROR. The `... ok` rows are T1–T22, T32, T36a, T36b, T37, T38, T42 and T45.
  - `make java-deps`: exit 0, `remoting: 8 jars`, `stapler: 26 jars`, with the new `verify` step passing.
  - `javadeps.py verify` on both corpora: exit 0, with 8 and 26 classpath entries.
  - `make check` under `set -o pipefail` and `timeout 5400`: `exit=0` in 20:06. `unit` ran 234 tests, `OK (skipped=113)`, and `test-rules.sh` printed `passed=70 failed=0 no-fixture=0`.
  - The locks are unchanged: `remoting.lock` `6cedc2f7…` and `stapler.lock` `60cf6e23…`, last written 2026-10-01 08:13 and 08:16 by the lock runs.

## Lock review (main agent, C58)

Reviewed by the main agent on 2026-10-01 against the corpus POMs at their pins, and against the published POMs fetched with `curl` from the lock's host. Each corpus POM range below was printed with `sed -n` and shows the declared artifactId, version and scope. Each published-POM range was fetched and printed the same way. Every coordinate in each lock is declared by the corpus or pulled in at compile scope by a declared dependency. No lock line is a test, plugin or build-tool artifact. Stapler's own reactor modules are absent from its lock.

| corpus | coordinate | host | declared or pulled in by | verdict |
|---|---|---|---|---|
| remoting | args4j:args4j:2.37 | repo1 | `corpus/remoting/pom.xml:74-79` (compile, optional) | keep |
| remoting | com.github.spotbugs:spotbugs-annotations:4.9.8 | repo1 | `corpus/remoting/pom.xml:92-103` (provided, optional); version from parent `jenkins-1.142.pom:153` | keep |
| remoting | jakarta.websocket:jakarta.websocket-client-api:2.2.0 | repo1 | `corpus/remoting/pom.xml:104-109` (provided) | keep |
| remoting | net.jcip:jcip-annotations:1.0 | repo1 | `corpus/remoting/pom.xml:110-116` (provided, optional) | keep |
| remoting | org.glassfish.tyrus.bundles:tyrus-standalone-client-jdk:2.2.2 | repo1 | `corpus/remoting/pom.xml:80-85` (compile, optional) | keep |
| remoting | org.jenkins-ci:annotation-indexer:1.18 | jenkins | published `access-modifier-annotation-1.35.pom:72-77` (compile) | keep |
| remoting | org.jenkins-ci:constant-pool-scanner:1.2 | repo1 | `corpus/remoting/pom.xml:86-91` (compile, optional) | keep |
| remoting | org.kohsuke:access-modifier-annotation:1.35 | jenkins | `corpus/remoting/pom.xml:117-123` (provided, optional) | keep |
| stapler | com.github.spotbugs:spotbugs-annotations:4.10.3 | repo1 | `corpus/stapler/pom.xml:85-95` (optional); version from parent `jenkins-2.1397.v033314c396ee.pom:57` | keep |
| stapler | com.sun.xml.txw2:txw2:20110809 | repo1 | `corpus/stapler/core/pom.xml:20-25` (optional) | keep |
| stapler | commons-beanutils:commons-beanutils:1.11.0 | repo1 | `corpus/stapler/core/pom.xml:26-30` | keep |
| stapler | commons-codec:commons-codec:1.22.1 | repo1 | `corpus/stapler/core/pom.xml:31-35` | keep |
| stapler | commons-collections:commons-collections:3.2.2 | repo1 | published `commons-beanutils-1.11.0.pom:86-90` and `commons-jelly-1.1-jenkins-20260418.pom:80-85` (compile) | keep |
| stapler | commons-io:commons-io:2.22.0 | repo1 | `corpus/stapler/core/pom.xml:36-40` | keep |
| stapler | commons-logging:commons-logging:1.4.0 | repo1 | published `commons-beanutils-1.11.0.pom:81-85` (1.3.5), managed to 1.4.0 by `corpus/stapler/pom.xml:66-70` | keep |
| stapler | io.jenkins.tools.maven:jellydoc-annotations:260.v559a_7cf363d2 | jenkins | `corpus/stapler/jelly/pom.xml:24-31` (compile, optional); version from parent `jenkins-2.1397.v033314c396ee.pom:67` | keep |
| stapler | jakarta.annotation:jakarta.annotation-api:3.0.0 | repo1 | `corpus/stapler/core/pom.xml:41-45` | keep |
| stapler | jakarta.servlet:jakarta.servlet-api:5.0.0 | repo1 | `corpus/stapler/core/pom.xml:108-113` (provided) | keep |
| stapler | jakarta.servlet.jsp:jakarta.servlet.jsp-api:3.0.0 | repo1 | `corpus/stapler/jsp/pom.xml:31-36` (provided) | keep |
| stapler | javax.annotation:javax.annotation-api:1.3.2 | repo1 | `corpus/stapler/core/pom.xml:50-54` | keep |
| stapler | javax.xml.stream:stax-api:1.0-2 | repo1 | published `txw2-20110809.pom:56-60` | keep |
| stapler | org.apache.commons:commons-fileupload2-core:2.0.0-M5 | repo1 | `corpus/stapler/core/pom.xml:56-60`; version `core/pom.xml:15` | keep |
| stapler | org.apache.commons:commons-fileupload2-jakarta-servlet5:2.0.0-M5 | repo1 | `corpus/stapler/core/pom.xml:61-65`; version `core/pom.xml:15` | keep |
| stapler | org.codehaus.groovy:groovy-all:2.4.21 | repo1 | `corpus/stapler/core/pom.xml:66-76` (optional) | keep |
| stapler | org.dom4j:dom4j:2.2.0 | repo1 | `corpus/stapler/jelly/pom.xml:32-36` | keep |
| stapler | org.eclipse.jetty.toolchain:jetty-servlet-api:4.0.9 | repo1 | `corpus/stapler/core/pom.xml:77-81` | keep |
| stapler | org.jenkins-ci:annotation-indexer:1.18 | jenkins | `corpus/stapler/core/pom.xml:82-87` (optional) | keep |
| stapler | org.jenkins-ci:commons-jelly:1.1-jenkins-20260418 | jenkins | `corpus/stapler/jelly/pom.xml:37-41`; version `jelly/pom.xml:15` | keep |
| stapler | org.jenkins-ci:commons-jexl:1.1-jenkins-20111212 | jenkins | published `commons-jelly-1.1-jenkins-20260418.pom:133-138` (compile) | keep |
| stapler | org.jvnet:tiger-types:2.2 | jenkins | `corpus/stapler/core/pom.xml:88-92` | keep |
| stapler | org.jvnet.localizer:localizer:1.31 | repo1 | `corpus/stapler/core/pom.xml:93-97` | keep |
| stapler | org.kohsuke.metainf-services:metainf-services:1.11 | repo1 | `corpus/stapler/core/pom.xml:98-102` (optional); version managed by `corpus/stapler/pom.xml:76-80` | keep |
| stapler | org.kohsuke.stapler:json-lib:2.4-jenkins-15 | jenkins | `corpus/stapler/core/pom.xml:103-107` | keep |
| stapler | relaxngDatatype:relaxngDatatype:20020414 | repo1 | published `txw2-project-20110809.pom:95-99` (txw2's parent POM) | keep |

`repo1` is `https://repo1.maven.org/maven2/`; `jenkins` is `https://repo.jenkins-ci.org/public/`.

## Direct witness (main agent)

Run as 04-slices.md "Witness commands", Slice 3, under bash, first on the reviewed bytes (2026-10-01) and again on the fixed bytes (2026-10-02: javadeps.py `c51968cc…`, test_javadeps.py `a460ca78…`, Makefile `e0d02fd1…`). Both runs printed the same:

| block | observed |
|---|---|
| (1) `make java-test` | `exit=0`; 2 `OK` lines; 0 skipped/FAIL/ERROR `test_T` rows; `... ok` includes T15, T16, T17, T18, T38 |
| (2) `check-lock` | remoting exit 0, 8 lines, 8 review rows; stapler exit 0, 26 lines, 26 review rows |
| (3) `make java-deps` | exit 0; 8 and 26 jars (the second run includes the new `verify` step) |
| (4) with-jars oracle | remoting: exit 0, `#jdk` 1, error-file 0, `call` 4,449 (probe-2 4,457, −0.18%), getProperty 22; stapler: exit 0, `#jdk` 1, error-file 0, `call` 2,969 (probe-2 2,975, −0.20%), getProperty 5 |
| `make check` | exit 0, `passed=70 failed=0 no-fixture=0` (first run; the implementer reran it on the fixed bytes: exit 0) |

## Reviews and verdicts (main agent)

- Round 1, on the reviewed bytes:
  - code-review: FIX FIRST. 1 MAJOR: T38 could not tell its intake checks apart; mutants M1 and M2 survived. 4 MINOR: a stale jar passed `make java-deps`; the reuse branch was untested (M3); T17 missed M4, M5 and M9; T18 missed M6.
  - security: FIX. F1 MINOR: an EOCD parser differential in `class_path`; the oracle's `JarFile` check was the backstop.
  - adversarial: FIX. D1 is the same differential. D2: chunked framing with chunk size −1 bypassed the 64 MiB cap in memory (726 MiB RSS). D3: `digest` skipped unreadable directories. D4: `Content-Length: ²` raised.
  - All were fixed test-first (tdd-slice-3.md "Review fixes", fixes 1–10), and every named mutant is now killed.
- Round 2, on the fixed bytes:
  - code-review: **SHIP**. All 5 round-1 findings are fixed, each re-checked by running its mutant. 23 of 27 mutants are killed. Of the 4 survivors, two cover each other's check (the length cap and the streaming cap), and two are new MINOR findings, listed under Limits.
  - security: **UNKNOWN**, twice, the original and one re-dispatch. A safety classifier stopped the reviewer before its crafted-jar witnesses. On reading, it found nothing open, and it ran T16, T17 and T18 (OK).
  - adversarial: **UNKNOWN**, twice, for the same reason. Nothing was run.
  - Recorded per C63 (user answer, Q19).
- The main agent's own witnesses in place of the stopped ones (2026-10-02). The jars are built with the test module's own `fake_eocd_jar` and `zipfile`, and Java's reading is JDK 27 `JarFile.getManifest()`:

| jar | Java reads `Class-Path` | `javadeps.class_path` |
|---|---|---|
| `fake_eocd_jar()` (round 1's jar) | `evil.jar` | refused: `2 end-of-central-directory signatures, not one` |
| `fake_eocd_jar(comment=0)` | null | refused (same reason) |
| legitimate jar with a 5-byte archive comment | `evil.jar` | True (sees it, so fetch/verify refuse) |
| ZIP64 jar (`force_zip64=True`) | `evil.jar` | True (sees it) |
| the 34 locked jars in `.java-deps/` | — | all accepted (0 refused) |

  The other edge cases checked:
  - `digest` on a symlink loop and on a FIFO: exit 0, no hang, nothing followed.
  - `verify` with the jar directory spelled `//`, `/./`, with an embedded `..`, and as an absolute path: the same real paths each time.
  - `verify` on a symlinked directory given with a trailing slash: exit 1.

### Limits carried forward

1. **Code re-review MINOR, fails closed.** A `Content-Length` longer than 4,300 digits raises `ValueError` out of `fetch` (`javadeps.py:119`), Python's integer-digit limit. The CLI exits 1 and nothing is left in DIR. `tempfile.mkstemp` outside the try at `:221` has the same traceback shape.
2. **Code re-review MINOR, backstopped by `verify`.** No test catches `fetch` keeping an already-present jar that matches its SHA-256 but has a `Class-Path` (mutant M-reuse-nocp), or fetching into a symlinked DIR (M-dirlink). `make java-deps` runs `verify` after `fetch`, and `verify` refuses both.
3. **The security reviewer's hardening notes, not implemented:**
   - a total download deadline (slow-drip host);
   - a cap on the container log, with its lines prefixed;
   - a limit on the number of manifest entries;
   - podman `--pids-limit` and `--memory`.
4. **The in-container provenance lines are written by a possibly hostile build** (security hardening note 4). The controls are only the host-side checks and the C58 POM review above.
5. **`_one_eocd` fails closed** on a genuine jar whose last 64 KiB holds a second `PK\x05\x06`, for example a stored nested zip. All 34 locked jars pass.
6. **`digest` of an empty readable directory exits 0** with the empty-input SHA-256. This is arguable against the zero-work rule, because an empty jar directory is a real state.
7. **The security and adversarial round-2 verdicts are UNKNOWN** (C63). The evidence for the fixes is the tests, the code re-review's mutants and the main agent's witnesses above.
8. **The host change on 2026-10-02 left `podman` off PATH.** No remaining step of slice 3 needs it, but reproducing a lock on this host does.
