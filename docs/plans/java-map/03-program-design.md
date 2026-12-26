# Program Design: Java map
## Clarifications and decisions
| ID | Class | Status | Owning Gate | Target Gate | Question or disposition | Selected value or policy | Decision source |
|---|---|---|---|---|---|---|---|
| C31 | current-Gate decision | resolved | Gate 3 | none | What the surface's `since` column and an exclusion's `as_of` hold for Java (grounding-3, build layer: `vkey` knows `go1.N`, `vX.Y.Z`, `mypyX.Y.Z` only) | `since` is the pinned JDK's feature release as `jdk27`, carried forward per id by `--previous` (as Python's `mypy2.3.1`, `surface_python.py:50,232-244`); `as_of` is the same format; `vkey` gains `^jdk(\d+)$`. The release range of a name (C4, C10) is in `detail` as `added=`/`removed=` | grounding-3 build layer §common.py; python-map precedent |
| C32 | current-Gate decision | resolved | Gate 3 | none | Java kind names and which oracle forms count as sites for each (grounding-3 tools layer §1: `forms_for` tests `method` and `field` as Go kinds first) | Kinds: `class`, `interface`, `enum`, `record`, `annotation`, `method`, `field`, `enum-constant`. Forms, chosen by a Java branch taken only when the map's `lang` is `java`: a class, interface, enum or record -> `{call, ref}` (`new T(..)`, anonymous `new T(){..}`, explicit `this(..)`/`super(..)`, probe-2 §1; `ref` is a constructor reference `T::new`); `annotation` -> `{ref}` (the oracle prints a use `@A` as a `ref` of `A`); `method` -> `{call, ref}` (`ref` is a method reference `Files::exists`); `field`/`enum-constant` -> `{ref}`, plus `write` for a write role. Method and constructor references are sites, as 02-architecture's recall row says; nothing is a function value in Java | grounding-3 tools layer §1; probe-2 §1 form table; 02-architecture Fit (recall row); red-team-3 finding 6(a) |
| C33 | current-Gate decision | resolved | Gate 3 | none | Whether enum constants (`java.nio.file.StandardOpenOption.APPEND`) are surface names | Yes, kind `enum-constant`: C6 leaves out fixed values (`static final` numbers and strings); an enum constant is an object, not a compile-time constant, and probe-1 kept them (1,564 in 27) | C6 wording; probe-1 "What the probe counts" |
| C34 | current-Gate decision | resolved | Gate 3 | none | How the Java program is packaged and run | One source file `tools/oracle/java/JavaMap.java`, run by the pinned JDK's source launcher (`$JAVA_HOME/bin/java --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED tools/oracle/java/JavaMap.java <mode> …`), so no build artefact exists to go stale. Two modes, `surface` and `oracle`. It owns the C3 admitted-module rule, so the surface and the oracle cannot disagree on which modules count | C10 (one program for both); probe-1 §"What the probe counts" (the `--add-exports` need) |
| C35 | current-Gate decision | resolved | Gate 3 | none | Where the dependency-jar rules of C18/C19 live | `tools/javadeps.py` (Python): `check-lock`, `fetch`, `verify` (prints the classpath built from the lock only) and `digest`. The lock is made by `tools/oracle/java/deps/make-lock.sh`, a manual step that runs only inside a disposable podman container and prints lock lines | C18, C19; the corpus.py precedent (Python owns fetch and verify) |
| C36 | current-Gate decision | resolved | Gate 3 | none | Where the floor's security keys and declaration spans come from (C11, C22) | The oracle writes a spans file, one line per `@SuppressFBWarnings` declaration, in C51's format. `floor.py --spans FILE --keys tools/oracle/java/fsb-security-keys.txt` counts a span as a floor site when one of its keys is listed; the key list is the 24 distinct keys probe-2 §5 found (16 in remoting, 11 in Stapler, 3 shared) plus find-sec-bugs' pattern names, one per line | C11, C22; grounding-3 tools layer §2 |
| C37 | current-Gate decision | resolved | Gate 3 | none | How the Java program and tools are tested | Python `unittest` files under `tests/tools/` that run the program on fixture corpora under `tests/java/oracle/`. They skip when the pinned JDK is absent, and fail instead when `JAVA_REQUIRED=1` (as `ORACLE_REQUIRED` for mypy, grounding-3 tools layer §9). `make java-test` runs them; `make check` does not need a JDK | grounding-3 tools layer §7, §9 |
| C38 | current-Gate decision | resolved | Gate 3 | none | How the map schema admits Java and where C27(2)'s "stated reason" lives | `schema/map.schema.json` becomes `allOf` of three `if lang == X then …` branches (python, java, go), each carrying today's constraints unchanged for its language; the Java branch: api `^[A-Za-z_$][A-Za-z0-9_$]*(\.[A-Za-z_$][A-Za-z0-9_$]*)+$`, `as_of` `^jdk\d+$`, kinds as C32. A new optional entry property `differs` (string, 10+ chars) holds the reason an overriding entry's labels differ from its parent's | grounding-3 build layer §schema, §validate |
| C39 | current-Gate decision | resolved | Gate 3 | none | Whether `tools/test-rules.sh` passes `--timeout 0` | Yes, for every language: `scan --test --timeout 0` is accepted (gate2-measurements M3), and it removes CLAUDE.md Known limit (g)'s load flake. Go and Python rule tests keep the same pass/fail set, since a timeout only ever dropped matches | gate2-measurements M3 |
| C40 | current-Gate decision | resolved | Gate 3 | none | How the Java oracle reports the per-site shape class C25 needs | `oracle --shapes FILE` writes one line per site: id, shape class (C25's list), file, line. The shape classes are one fixed vocabulary, a constant list in `JavaMap.java` printed as the shapes file's first line (`#shapes\t<class>,<class>,…`). The fixture results are the engine's JSON for `tests/java/oracle/shapes/<class>.java` scanned with its hand-written rule `<class>.yaml`, each fixture line marked `// shape: <class> expect: hit` or `expect: miss`. `docs/plans/java-map/evidence/feasibility.py` reads both, refuses a class present in one and absent in the other, and prints per corpus the share of sites per class, which classes the engine matched, and the ceiling (the share of sites in matched classes) | C25; python-map `evidence/feasibility.py` precedent; red-team-3 finding 6(g) |
| C41 | current-Gate decision | resolved | Gate 3 | none | How callers keep the environment out of the JVM and the source launcher (threat-model-2 TJ9: `JAVA_TOOL_OPTIONS`/`JDK_JAVA_OPTIONS`/`CLASSPATH` act before `main`) | Every caller of `JavaMap.java` builds the child environment from an allowlist: `PATH=/usr/bin:/bin`, `HOME`, `TMPDIR`, `LANG=C.UTF-8`, nothing else (`surface_java.py` via `subprocess(env=…)`, `regress-java` via `env -i …`, the tests likewise), and passes the launcher an explicit `--class-path` naming an empty scratch directory. `tools/oracle/java/` holds exactly one `.java` file. The in-program exit 3 stays as a second, detective check | threat-model-2 D9 (TJ9); adopted |
| C42 | current-Gate decision | resolved | Gate 3 | none | Binding the JDK fingerprint to the JVM that produced the oracle ids (TJ10) | Oracle mode takes `--surface FILE`, computes its own fingerprint as surface mode does, exits 4 with no stdout on a mismatch, and otherwise prints one line `#jdk\t<canonical fingerprint>\t-\t0`. `recall.py` (Java only) requires exactly one `#jdk` line and compares it byte for byte with the surface header's `# jdk-fingerprint:` value (one canonical form, written by `lang.java.canonical_fingerprint`), exit 4 otherwise; recall never reads `JAVA_HOME` and never runs `java` | threat-model-2 D10 (TJ10); adopted; replaces the `JAVA_HOME` reading in the recall contract |
| C43 | current-Gate decision | resolved | Gate 3 | none | The podman invocation and the lock intake (TJ11) | `make-lock.sh` runs exactly `podman run --rm --pull=never --cap-drop=all --security-opt=no-new-privileges -v "$OUT":/out:rw "$IMAGE@sha256:$DIGEST" <script>`, every option before the image reference, with `IMAGE` and `DIGEST` constants at the top of `make-lock.sh` and a one-time manual `podman pull` of that digest, `$OUT` from `mktemp -d` outside the repository; no other volume, no `--env-host`, no host secret, no `SSH_AUTH_SOCK`. The corpus enters by clone and checkout of the pin inside the container, never a bind mount. Intake: the host reads only `$OUT/<corpus>.lock` after `lstat` shows a regular file of at most 1 MiB, runs `javadeps check-lock` on it (which reports bad lines by number only) before anyone reads it, and copies it by content; container logs are shown only through `cat -v`. Then the review of C18 | threat-model-2 D11 (TJ11); adopted |
| C44 | current-Gate decision | resolved | Gate 3 | none | The feed anchor for Java code outside a method (TJ12: `tools/compose.py:44` drops records without a function) | `function="<type>"`, qualified with the engine's enclosing class name when it gives one; `function_line` the type's line when known, else 1; `scope="type"`. feed never parses Java itself. As Python's `<module>` (python-map C35) | threat-model-2 D12 (TJ12); adopted; replaces `function=None` |
| C45 | current-Gate decision | resolved | Gate 3 | none | Corpus text in the spans file and the floor (TJ13) | The oracle writes a key only when it matches `^[A-Z][A-Z0-9_]*$`; any other value adds to a per-line `other=N` count, with no text; `justification` is never read. The spans format has a fixed column count and `floor.py` refuses a malformed line (exit 2, no floor line). `--misses` prints only keys in the keys file. floor prints a third line `fsb spans with no listed key: N` | threat-model-2 D13 (TJ13); adopted |
| C46 | current-Gate decision | resolved | Gate 3 | none | Jar parsing, classpath form and fetch limits (TJ14) | Before javac starts, the oracle opens every classpath entry with `JarFile.getManifest()` and exits 1 on any `Class-Path` (javac's own parser); javadeps also checks case-insensitively after the SHA-256 matches. `verify` prints absolute real paths; the oracle refuses an entry that is not an existing regular file under the jar directory or that resolves under the corpus root. Each corpus has its own `.java-deps/<corpus>/`; `digest` covers the parent recursively with file types. `fetch` refuses every redirect (neither host redirects, gate2-measurements M6) and caps a body at 64 MiB; `check-lock` refuses `__` inside a segment and derived names that collide case-insensitively | threat-model-2 D14 (TJ14); adopted |
| C47 | current-Gate decision | resolved | Gate 3 | none | Escapes and invisible characters reaching readers (TJ15) | feed counts every `\u` that JLS 3.3 treats as an escape (an odd number of backslashes before `u`) anywhere in a `.java` file, with no literal tracking; feed escapes Cf and C0/C1 characters in `function` and type names (as `\u202e`) and counts them; compose prints the escaped form | threat-model-2 D15 (TJ15); adopted; replaces "escapes outside string and char literals" |
| C48 | current-Gate decision | resolved | Gate 3 | none | Side files and hangs (TJ16) | `regress-java` deletes old `.spans`/`.shapes` before the oracle; the oracle writes `OUT.tmp` and renames on full success, always creating the file; floor refuses a missing spans file. Surface runs use `SURFACE_SECONDS` (default 300) and the oracle's JVM flags. `test-rules.sh` runs each `scan --test` under `tools/limit.py --seconds ${RULE_TEST_SECONDS:-600}`; a timeout is a `FAIL … timed out` and counts as a failure | threat-model-2 D16 (TJ16); adopted; answers Least confident 5 |
| C49 | user clarification | resolved | Gate 3 | none | The lock step's isolation (threat-model-2 Decisions §1): the default podman machine shares `/Users`, `/private` and `/var/folders` read-write with its VM (gate2-measurements M5) | Accepted: `make-lock.sh` uses the default machine, and a container-plus-VM escape reaching the home directory is residual risk owned by the user as repository owner. Bounded by C43 (one scratch volume, `--cap-drop=all`, `no-new-privileges`, pinned image) and by running once per corpus pin. A dedicated machine can replace it later without other changes | user answer, Gate 3 grilling Q15 |
| C50 | current-Gate decision | resolved | Gate 3 | none | Gate 2 statements this design changes (gate-3-qa R6), recorded so the user approves them with Gate 3 | (1) 02 C22 "feed/compose list files with escapes outside literals" becomes "counts every JLS escape `\\u` in a `.java` file, with no literal tracking" (C47; threat-model-2 TJ15: literal tracking is fooled by `\\u0022`). (2) 02's Failures line "A JDK whose fingerprint differs from the surface header's stops `make surface-java`" becomes: `make surface-java` compares against a pinned `JAVA_FINGERPRINT`, since it writes the surface header itself and comparing against that header would be circular (T42). (3) 02's Fit row for `tests/tools/test_regress.py` becomes a separate `tests/tools/test_regress_java.py`, because `test_regress.py`'s class skips without mypy (grounding-3 tools layer §9). (4) 02's recall row is followed as written: method and constructor references are sites (C32) | gate-3-qa R6; threat-model-2 TJ15; red-team-3 finding 6(a) |
| C51 | current-Gate decision | resolved | Gate 3 | none | The spans-file line format (gate-3-qa R9) | `<file>\t<start>\t<end>\t<level>\t<keys>\t<other>`: `file` relative to the corpus root, `start`/`end` 1-based lines of the annotated declaration, `level` `type` or `member`, `keys` the C45-valid keys joined by `,` or `-` when none, `other` the count of values C45 rejected. First line `#spans\t1`. In span mode floor always prints both the member and the type line, `0/0` when there are none | gate-3-qa R9; C36, C45 |
| C52 | current-Gate decision | resolved | Gate 3 | none | What `corpus.py` validates in `langs` (gate-3-qa R8) | `langs` is a non-empty list drawn from `go`, `python`, `java`; `load` accepts every entry in today's `corpus.yaml` unchanged, Go corpora included; `files` requires exactly one of `python` or `java` in `langs` and uses its extension (`.py`, `.java`), else exits 2 naming the corpus | gate-3-qa R8 |
## Files
- `tools/oracle/java/JavaMap.java` — new: the one Java program, `surface` and `oracle` modes (C10, C9, C34).
- `tools/oracle/java/fsb-security-keys.txt` — new: the security keys the floor counts (C36).
- `tools/oracle/java/deps/make-lock.sh` — new: the manual lock step, run only inside podman (C18, C35).
- `tools/oracle/java/deps/remoting.lock`, `tools/oracle/java/deps/stapler.lock` — new: the committed jar pins (C19).
- `tools/javadeps.py` — new: lock checks, fetch, verify, digest (C19, C35).
- `build/surface_java.py` — new: runs surface mode for 8…27 and merges (C10, C26, C30, C31).
- `build/lang/java.py` — new: Java shapes and fixtures; shapes fixed by C25's measurements.
- `build/common.py` — changed: `vkey` gains `jdk\d+` (C31); `NAME_KINDS` gains `java`.
- `schema/map.schema.json` — changed: three-branch `allOf`, `differs` (C38).
- `build/validate.py` — changed: calls an optional `lg.check_entries` hook (C27(2)).
- `maps/java.yaml` — new: the classification.
- `coverage/java-api-surface.txt`, `coverage/java-coverage.json`, `rules/java/`, `tests/java/generated/` — generated.
- `tests/java/poi-<role>.java` — new: hand fixtures for `tricky` entries.
- `tests/java/oracle/` — new: oracle fixture corpora, the TJ1/TJ4/TJ7/TJ8 canaries (C16, C17, C22), the C25 shape fixtures.
- `tools/recall.py` — changed: Java branch in `forms_for`, per-language `COUNTED`, not-in-surface for Java, C27 hierarchy groups, fingerprint check.
- `tools/floor.py` — changed: `--spans`/`--keys` mode (C11, C36).
- `tools/feed.py` — changed: `.java` test flag and anchor fallback.
- `tools/corpus.py` — changed: the extension follows the corpus `langs`.
- `tools/test-rules.sh` — changed: `--timeout 0` (C39).
- `Makefile` — changed: `JAVA_HOME`, `JAVA_MAPS`, `JAVA_CORPORA`, `surface-java`, `java-deps`, `java-test`, `regress-java`.
- `corpus.yaml` — changed: remoting added; `paths` for both Java corpora.
- `tests/tools/test_java_map.py`, `tests/tools/test_surface_java.py`, `tests/tools/test_javadeps.py`, `tests/tools/test_regress_java.py` — new; `tests/tools/test_recall.py`, `test_floor.py`, `test_feed.py`, `test_corpus.py` — gain Java cases.
- `docs/plans/java-map/evidence/feasibility.py`, `crosscheck-java.py` — new plan evidence (C25, C28).
- `.gitignore` — the jar directory `.java-deps/`.
## Modules and interfaces
Programming entry point: none; repository tooling through `make surface-java`, `make java-deps`, `make generate`, `make check`, `make java-test`, `make regress`.

### `tools/oracle/java/JavaMap.java` (proposed)
Purpose: the single Java-side resolver: it lists the JDK surface of one release and resolves a corpus's JDK uses, with one id rule (C12–C14) and one admitted-module rule (C3).
Owns: the C3 module rule (the six tool modules and `jdk.jartool`'s `com.sun.jarsigner` are not admitted); the id rule; the site forms (C32); the counted categories.
Callers and visibility: `build/surface_java.py` (surface mode), the Makefile `regress-java` recipe (oracle mode), `tests/tools/test_java_map.py`. Not a library.

#### `surface` mode (proposed)
Declaration: `java … JavaMap.java surface --release N` (8 ≤ N ≤ 27).
Returns: exit 0 and, on stdout only after the whole walk succeeds:
- `#fingerprint\t<vendor>\t<runtime version>\t<sha256 of lib/ct.sym>\t<sha256 of lib/modules>` (first line);
- `#package\t<package>\t<module or ->` for every admitted package visible at N (release 8: `-`);
- one line per name: `<id>\t<kind>\t<package>\t<module or ->\t<detail>`, where `detail` is `;`-joined `bases=` (types: direct supertypes, canonical), `returns=` (methods: erased return types over the collapsed overloads), `type=` (fields: erased), `static` (methods and fields declared static), `removal` (deprecated for removal at N), `preview` (a preview API at N), `inherited` (a C13 member listed under a public type). Ids are canonical (C14); a member of a non-public class is listed under every public type of the release that inherits it (C13).
Rejects: N outside 8…27, an unreadable `ct.sym`, or any walk exception -> exit 1 with one `JavaMap: <reason>` line on stderr and no stdout; a set `JAVA_TOOL_OPTIONS`, `JDK_JAVA_OPTIONS`, `_JAVA_OPTIONS`, `CLASSPATH` or `JDK_JAVAC_OPTIONS` -> exit 3 before any work (C16).
Effects: none (reads the JDK image; javac writes no class files).
Caller obligations: run by `$JAVA_HOME/bin/java` of the pinned JDK (C20) with the `--add-exports` of C34.
Caller example: `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" LANG=C.UTF-8 "$JAVA_HOME/bin/java" --class-path "$EMPTY_DIR" --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED tools/oracle/java/JavaMap.java surface --release 11 > /tmp/s11.tsv || exit 1` (C41)
Checks: T1, T2, T3, T4, T5, T6, T36.

#### `oracle` mode (proposed)
Declaration: `java … JavaMap.java oracle --root DIR --files LIST --classpath CP --jars DIR --surface FILE --spans OUT --shapes OUT` (`--jars` is the directory every classpath entry must lie under, C46). `java … JavaMap.java oracle --print-options --classpath CP` prints the exact javac option list the oracle would pass, one option per line, and exits 0 without compiling; it is the observable form of C16's fixed list.
Accepts: `DIR` a corpus checkout; `LIST` a file of newline-separated paths relative to `DIR` (from `corpus.py files`), each re-checked as a regular file whose real path is inside `DIR` (exit 2 otherwise); `CP` the classpath string `tools/javadeps.py verify` printed (C19).
Returns: exit 0 and, on stdout, the 4-column oracle contract of `tools/recall.py`: `<id>\t<form>\t<file>\t<line>` with forms `call`, `ref`, `write`; `#file\t-\t<file>\t1` for every listed file javac parsed; `#count\t<category>\t<file>\t<line>` with categories `error-file` (a file with javac errors; its sites are not printed), `erroneous-supertype` (a site in a class whose supertype chain has an error), `module-info` (a `module-info.java`, never compiled), `unicode-escape` (a site whose source span holds a `\u` escape; the site is also printed), `excluded-module` (a JDK element of a module C3 leaves out), `unresolved` (an element javac could not resolve), `constant` (a use of a field the surface leaves out as a C6 constant, by the same `getConstantValue() != null` test surface mode applies; no site is printed), `array-member` (`arr.length`, `arr.clone()` on javac's synthetic array class; no site is printed). A `#jdk` line carries its fingerprint (C42). The spans file (C36, keys filtered per C45) and the shapes file (C40) are written as `OUT.tmp` and renamed on full success, always created (C48).
Rejects: exit 3 on a set Java environment variable (C16, detective; C41 is the guard); exit 4 when its fingerprint differs from `--surface`'s header (C42); exit 1 on an unreadable list or root, a classpath entry that is not a regular file under the jar directory or resolves under the corpus root, or a jar manifest with `Class-Path` (C46); nothing on stdout on any failure. Stderr carries the exception class and position only, never javac message text.
Effects: runs javac as a `JavacTask` (parse + analyze, no class output) with exactly `--release 27 -proc:none -processorpath <empty temp dir> -sourcepath <empty temp dir> -implicit:none -encoding UTF-8 -cp CP` (C16); an element is a JDK element only when its outermost class was read from the pinned JDK's system modules and its module is admitted (C17); an implicit `super()` (no end position) is skipped (probe-2 §1).
Caller obligations: run with the C41 environment and launcher `--class-path`, under `tools/limit.py --seconds` with `-Xmx4g -Xss8m -XX:+ExitOnOutOfMemoryError` (C21); the caller writes stdout to a temp file and renames it only on exit 0.
Checks: T7, T8, T9, T10, T11, T12, T13, T14, T36, T37, T39, T40, T45.

### `tools/javadeps.py` (proposed)
Purpose: the only place a dependency jar is trusted (C19).
Owns: the lock format and the host allowlist `https://repo1.maven.org/maven2/`, `https://repo.jenkins-ci.org/public/`.
Public types and values: `check-lock` also refuses `__` inside a segment and derived names that collide case-insensitively (C46), and reports a bad line by its number only (C43). A lock line is `<group>\t<artifact>\t<version>\t<classifier or ->\t<host>\t<sha256>`; each coordinate segment matches `[A-Za-z0-9._-]+` and is not `.` or `..`; the jar file name is derived as `<group>__<artifact>__<version>[__<classifier>].jar`, never read from the lock.
#### `check-lock LOCK`
Returns: exit 0 when every line is well formed and its host is allowed; exit 2 naming the first bad line otherwise.
#### `fetch LOCK DIR`
Declaration: the CLI calls `fetch(lock, dir, hosts=ALLOWED, context=None)`; tests call the function with a local TLS server, its test CA as `context` and its address in `hosts`. The CLI always uses the fixed allowlist.
Effects: for each line, downloads `<host><group path>/<artifact>/<version>/<file>` over https, refusing every redirect and any body over 64 MiB (C46), into a temp file in `DIR`; checks its SHA-256 against the lock and its SHA-1 against the host's published `.sha1`; refuses a jar whose manifest has `Class-Path`, matched case-insensitively (C46); renames it into place. Exit 1 on the first mismatch, leaving no partial file.
#### `verify LOCK DIR`
Returns: exit 0 and the classpath (absolute real paths of the derived file names, in lock order, joined with `:`) on stdout when every lock line's jar is present with the right SHA-256 and `DIR` (the corpus's own `.java-deps/<corpus>/`, C46) holds no other file; exit 1 otherwise, with nothing on stdout.
#### `digest DIR`
Returns: one SHA-256 over the sorted relative paths, file types (lstat) and contents under `DIR` (the `.java-deps/` parent, recursively); the Makefile compares it before and after the run.
Checks: T15, T16, T17, T18, T38.

### `build/surface_java.py` (proposed)
Purpose: build `coverage/java-api-surface.txt` from the 20 releases (C10).
Declaration: `surface_java.py --java-home DIR (--expect-fingerprint STR [--previous PATH] [--keep PATH] | --print-fingerprint)` (modelled on `build/surface_python.py:272-344`). On the first run no surface exists, so the Makefile passes `--previous`/`--keep` only when `$(JAVA_SURFACE)` exists.
Returns: exit 0 and the surface on stdout, written once after every check: header `# Java API surface: releases 8-27, OpenJDK <version>`, `# jdk-fingerprint: vendor=…;runtime=…;ct.sym=…;modules=…`, `# split: module`, one `# package <pkg> <module or ->` per package seen in any release (the module of the newest release that has it; `load_surface` reads only the package token in module mode, `common.py:81,87,113`), `# symbol\tkind\tsince\tdeprecated\tdetail`, then the rows sorted by id. `since` is `jdk27` for a new id and the carried value from `--previous` otherwise (C31); `deprecated` is `jdkN` for the first release that marks it for removal, else `-`; `detail` is `;`-joined `added=N` (first release, when after 8), `removed=N` (last release plus one, when before 27), `bases=`, `returns=`, `type=`, `static`, `preview=N,M,…` (C30) and `inherited`.
Rejects: exit 1 with no stdout when any release run exits non-zero, when two releases report different fingerprints, when a `--keep` id is missing, when the merge finds an id in two packages, when `split_api(id, packages)[0]` differs from the row's package column for any id, when the fingerprint differs from `--expect-fingerprint` (C20's `make surface-java` leg), or when no item is found.
Effects: none beyond stdout.
Uses: `JavaMap.java surface` for N = 8…27, each under `tools/limit.py --seconds $SURFACE_SECONDS` (default 300) with the oracle's JVM flags and the C41 environment (C48).
Merge rules: a name present in some release is an item; its details come from the newest release that has it; a kind that changes across releases takes the newest kind (probe-1: `ByteOrder` class -> enum), and the change is counted on stderr.
Caller example: Makefile `surface-java`: `$(PY) build/surface_java.py --java-home $(JAVA_HOME) --expect-fingerprint '$(JAVA_FINGERPRINT)' $$( [ -f $(JAVA_SURFACE) ] && echo --previous $(JAVA_SURFACE) --keep $(JAVA_SURFACE) ) > $(JAVA_SURFACE).new || { rm -f $(JAVA_SURFACE).new; exit 1; }; mv $(JAVA_SURFACE).new $(JAVA_SURFACE)`.
Checks: T19, T20, T21, T22, T36, T40, T42.

### `build/lang/java.py` (proposed)
Purpose: Java pattern shapes and fixtures behind the per-language contract `generate.py` uses (grounding-3 build layer §generate.py: `BASE_SURFACE`, `Index`, `VIA`, `matching`, `by_name`, `imports_for`, `qualifier`, `synth`, `name_hits`, `WRITE_ROLES`, `render`, `EXT`; `VIA_ENUM` for validate; `WRITE_ROLES`, `VIA`, `not_assigned` for overlay).
Provides: `EXT = "java"`, `BASE_SURFACE = None`, `WRITE_ROLES = ("config", "sink")`; `imports_for` returns type-qualified names and `qualifier` returns the simple type name, so `generate.py`'s pass 1 never puts `java.util.List` and `java.awt.List` in one fixture file; `render` writes `// ruleid:` / `// ok:` comments.
Public types and values: `Index(surface)` reads `bases=`, `returns=`, `type=`, `static` (C26). `Index.receivers(t, m, entries)` is `t` plus every JDK subtype `S` of `t` for which Java's member lookup from `S` (the class chain first, then interfaces) reaches `t` before any closer `X.m` that has a map entry (C27(3): the skip is entry-based, not surface-id based, because with overloads collapsed nearly every concrete subtype declares the name, red-team-3 finding 2); `surface_fingerprint(path) -> str` reads the surface header's `# jdk-fingerprint:` value and `canonical_fingerprint(vendor, runtime, ctsym_sha, modules_sha) -> str` builds the one canonical form both the surface and the oracle's `#jdk` line use (C42); `Index` parses the bare flags `static` and `inherited` itself (Python's `_fields` drops flags without `=`, `python.py:58-61`); `Index.hierarchy(api)` is the set of surface ids with the same member name along `api`'s supertype and subtype chains (C27(1)).
#### `check_entries(doc, surface) -> list[str]` (proposed; called by `validate.py` when present)
Returns: one error per entry whose api overrides a mapped parent (the nearest `Index` ancestor id with an entry) and whose labels differ from the parent's without a `differs` reason (C27(2)).
#### shapes (`matching`, `synth`)
The shapes are fixed by C25's fixture measurements (recorded as ENGINE-NOTES §9b) before any classification slice; until then the contract is: every surface kind of C32 gets a positive and a decoy fixture line, and `make check` passes. The starting set, to be measured: fully qualified static call; imported and static-imported call; `new T(..)` and anonymous subclass; a typed-metavariable receiver of `t` and of each `receivers(t, m)` subtype; a chained call-result receiver through `returns=`; a field holder through `type=` (`System.out`); a method and a constructor reference; an annotation use; canonical nested names (C14); code behind a `\u` escape (C22); the engine's enclosing context for field initialisers, `static {}` blocks and enum constant bodies (C44). The C25 shape fixtures use one hand-written rule per shape class under `tests/java/oracle/shapes/`, not the generator, so feasibility does not wait for `lang.java`.
Checks: T23, T24, T25.

### `build/common.py` (existing, changed)
- `vkey(v)`: gains `^jdk(\d+)$` -> `(N,)`-style key comparable only with other `jdk` versions (C31). Existing formats unchanged.
- `NAME_KINDS`: gains `"java": ("method", "field", "enum-constant")`; nothing else in `name_groups` changes (impact-3 §2).
- `vkey`'s new pattern is appended after the existing ones and anchored, so no `go…`, `v…` or `mypy…` string can reach it (impact-3 §1).
Checks: T26 (Go and Python byte-identical).

### `schema/map.schema.json` and `build/validate.py` (existing, changed)
- Schema per C38. `validate.py` after the entries loop (`build/validate.py:61`): `hook = getattr(lg, "check_entries", None); if hook: errs += hook(doc, surface)`. Optional, because `lang.go`, `lang.python` and the stand-in at `tests/tools/test_validate.py:43-44` have none; it adds to `errs` and leaves `surface` unchanged for the exclusions loop (impact-3b §3).
Checks: T24, T26.

### `tools/recall.py` (existing, changed)
- `forms_for(sym, role, lang=None)`: when `lang == "java"`, the C32 table; otherwise today's branches unchanged (`tools/recall.py:39-59`).
- `COUNTED` stays as it is for Go and Python; a Java map uses `COUNTED_JAVA = ("not-in-surface", "refused-path", "error-file", "erroneous-supertype", "module-info", "unicode-escape", "excluded-module", "unresolved", "constant", "array-member")`, chosen after `load_map` (`:68`) for the check at `:82` and the TOTAL suffix at `:95`.
- The not-in-surface check applies when `lang in ("python", "java")` (`:74`).
- For `lang == "java"` only: before scoring, the oracle TSV must hold exactly one `#jdk` line equal byte for byte to the surface header's `# jdk-fingerprint:` value, else exit 4 with no TOTAL (C20, C42); recall never reads `JAVA_HOME` or runs `java`; the header is read by `lang.java.surface_fingerprint(path)`, so `common.surface_header` is not changed; `#jdk` is accepted as a tag only for Java; the alias groups (`:121`) are extended with `lang.java.Index.hierarchy` groups whose members share the entry's role and facet (C27(1)), inside `recall.py` and never inside `common.name_groups`, which generated rules also read (impact-3 §2);
- Every Go and Python output line is unchanged (pinned by `tests/tools/test_recall.py:133-134,148-149,156-158`).
Checks: T27, T28, T29, T26, T40.

### `tools/floor.py` (existing, changed)
- New mode `--spans FILE --keys FILE` (exclusive with `--marker/--ext/--comment/--next-line/--same-line`): a floor site is a spans line with a listed key; it is covered when a map point's start line lies within `[start, end]` of the same file. Prints `fsb-reviewed lines covered: h/n (p%)`, for type-level sites a second line `fsb-reviewed types covered: h/n (p%)`, and a third `fsb spans with no listed key: N` (C45); `--misses` prints `miss <file>:<start> <keys>` with listed keys only, never source text (C22, C45); a malformed spans line or a missing spans file exits 2 with no floor line (C45, C48). Refuses empty input unless `--allow-empty`, as today. The existing marker modes, including `--misses`' source text, are unchanged (pinned by `tests/tools/test_floor.py:70-78`, impact-3 §6).
Checks: T30, T26, T39.

### `tools/feed.py`, `tools/corpus.py`, `tools/test-rules.sh` (existing, changed)
- `feed.is_test`: a path ending `.java` with a `src/test/` segment (matched on `f"/{path}"`, as the Python branch does) is a test; the branch sits between the `.py` branch and the Go fallback and is keyed on the extension, so no `.go` file moves (impact-3b §1). The anchor fallback for a `.java` point outside a method: `function="<type>"` (qualified with the engine's enclosing class name when given), `function_line` the type's line or 1, `scope="type"` (C44). Every JLS escape `\u` in a `.java` file counts in `unicode_escape_files`, with no literal tracking; Cf and C0/C1 characters in `function` and type names are escaped as `\uXXXX` and counted in `invisible_names`; `bidi_lines` counts hit lines with bidi controls (C47). The escaping applies to `.java` records only, so the Go and Python `function` join key is unchanged; the counters go into the existing stats dict and are only ever incremented, so they print only when non-zero and stderr stays one JSON line (`tests/tools/test_feed.py:31` parses it whole) (impact-3b §2). Before any feed change, a characterisation test pins the Go branches no test covers today: `_test.go`, `testdata/`, the `$F` and `package-var` anchors, `package` scope, and the absent stats keys (T44).
- `corpus.load`/`corpus.files`: `langs` validated and the extension chosen per C52; a bad `langs` is reported through `bad("langs", …)` so the error names the field as `tests/tools/test_corpus.py:82-83` expects for other fields (impact-3b §4); the error text says `no in-scope <ext> files` (the Python text `no in-scope .py files` is unchanged, `tests/tools/test_corpus.py:229-233`).
- `test-rules.sh`: `--timeout 0` (C39), each `scan --test` under `tools/limit.py --seconds ${RULE_TEST_SECONDS:-600}`, a timeout counted as a failure (C48).
Checks: T31, T32, T26, T44, T39.

### `Makefile`, `corpus.yaml` (existing, changed)
- `JAVA_HOME := /opt/homebrew/Cellar/openjdk/27/libexec/openjdk.jdk/Contents/Home` (gate2-measurements M4; `:=`, so an exported `JAVA_HOME` cannot replace the pin, C20), `JAVA_FINGERPRINT :=` the canonical fingerprint of that JDK, printed by `make java-fingerprint` and written in after review (C20, C50), `JAVA_SURFACE`, `JAVA_MAPS := $(shell grep -l '^lang: java' $(MAPS))`, `JAVA_CORPORA := remoting stapler`, `JAVA_DEPS := .java-deps` (one subdirectory per corpus, C46), `JAVA_LOCKS := tools/oracle/java/deps`. Tests override them on the make command line, which takes precedence over `:=` (a stub oracle is placed through `JAVA_HOME`), so no test writes into the repository's lock directory.
- `surface-java` as in the `surface_java.py` caller example. `java-fingerprint`: runs `surface_java.py --java-home $(JAVA_HOME) --print-fingerprint` and prints the canonical fingerprint (C20, T42). `java-deps`: `check-lock` then `fetch` for each corpus. `java-test`: `JAVA_REQUIRED=1 $(PY) -m unittest discover -s tests/tools -p 'test_*java*.py'`.
- `regress: regress-go regress-python regress-java`. The three recipes share `scan-results/`, so `regress` is not run with `make -j` (impact-3 §9). `regress-java` (bash, `set -euo pipefail`), refusing an empty `JAVA_MAPS`; an EXIT trap compares `javadeps digest` before and after (C19). Per corpus: `corpus verify` -> `LIMIT corpus files` -> `javadeps verify` -> delete old `.spans`/`.shapes` and `*.tmp` -> `env -i PATH=/usr/bin:/bin HOME=… TMPDIR=… LANG=C.UTF-8 LIMIT` oracle (C41) to a temp file, renamed on exit 0, `*.tmp` deleted on failure -> `SCAN_FILES=… LIMIT tools/scan.sh … rules/java` -> `feed` -> `recall --map-only --scan` per map -> fail when the TOTAL's `error-file` count is non-zero (C21) -> `floor --spans --keys` -> `compose source-sink`; every step fails with `error: <corpus>: <step> failed`.
- `corpus.yaml`: remoting (`https://github.com/jenkinsci/remoting`, `a37faa305d6de11901911082432e6d72746eae20`, `langs: [java]`, `paths: [src/main/java/]`); Stapler gains `paths: [core/src/main/java/, jelly/src/main/java/, groovy/src/main/java/, jsp/src/main/java/]`.
Checks: T33, T34, T35, T36, T39, T42.

### `tools/oracle/java/deps/make-lock.sh` and the lock intake (proposed)
Purpose: produce one corpus's lock without running its build on the host (C18, C43, C49).
Declaration: `tools/oracle/java/deps/make-lock.sh <corpus>`, run by hand once per corpus pin.
Accepts: a corpus name in `corpus.yaml`; `IMAGE` and `DIGEST` constants at the top of the script; a one-time manual `podman pull` of that digest.
Returns: exit 0 after the intake, with `tools/oracle/java/deps/<corpus>.lock` written by content copy; exit 1 when the container fails, `$OUT/<corpus>.lock` is not a regular file of at most 1 MiB, or `javadeps check-lock` refuses it (bad lines reported by number only).
Effects: runs `podman run --rm --pull=never --cap-drop=all --security-opt=no-new-privileges -v "$OUT":/out:rw "$IMAGE@sha256:$DIGEST" <script>` with `$OUT` from `mktemp -d` outside the repository; inside, the corpus is cloned and checked out at its pin, its compile-scope dependencies are resolved, and each jar's coordinates, source host and SHA-256 are written to `/out/<corpus>.lock`; container logs go to a file shown only through `cat -v`.
Caller obligations: the human then reviews the lock against the corpus POMs' compile-scope dependencies (C18) before committing it; `make java-deps` fetches the jars.
Checks: T38.

### `docs/plans/java-map/evidence/feasibility.py` (proposed plan evidence)
Purpose: state C25's ceiling per corpus.
Declaration: `feasibility.py --shapes <corpus>.shapes … --fixtures tests/java/oracle/shapes --engine-json <scan json> --oracle <corpus>.tsv --surface coverage/java-api-surface.txt`.
Returns: exit 0 and, per corpus, the share of sites per shape class, which classes the engine matched on the fixtures, the ceiling, and `oracle ids outside the surface: N` (C25's subset check; N > 0 is reported, not hidden).
Rejects: exit 1 when a shape class is in the shapes file and not in the fixtures or the reverse, when a shapes file lacks its `#shapes` line, or on empty input.
Checks: T43.

### `docs/plans/java-map/evidence/crosscheck-java.py` (proposed plan evidence)
Purpose: measure C7 (4) as C28 defines it.
Declaration: `crosscheck-java.py --map maps/java.yaml --surface coverage/java-api-surface.txt --rules ../opengrep/tests/semgrep-rules/java`.
Returns: exit 0 and, on stdout, one line per bucket (`unique-jdk`, `ambiguous`, `absent`, `constant`, `member-only`) with its count, then one line per name `<bucket>\t<name>\t<candidates or ->\t<map disposition>`; the last line `in-scope names the map cannot classify: N`, where N counts `unique-jdk` names whose surface id is unreviewed or absent. Ambiguous and absent names are disposed of by hand in `evidence/crosscheck-names.md`, as python-surface-gaps did.
Rejects: exit 1 on a rules directory with no Java rule, or a map or surface that does not load.
Effects: none.
Checks: T41.

## Call stack
| Caller -> operation | Value/state passed | Why accepted | Result/failure handling |
|---|---|---|---|
| `make surface-java` -> `surface_java.py` | `--java-home` pinned path, previous surface | the Makefile pins `JAVA_HOME` (C20) | exit ≠ 0 removes `.new`; the committed surface stays |
| `surface_java.py` -> `JavaMap.java surface --release N` ×20 | N | 8…27 only | any exit ≠ 0 or fingerprint mismatch -> exit 1, no stdout |
| `make generate` -> `validate.py` -> `lang.java.check_entries` | map, surface | schema passed first (`validate.py:23-31`) | errors listed, exit 1 |
| `generate.py` -> `lang.java` contract | entries, `Index` | surface loaded with `# split: module` | rules and fixtures; drift checked by `make check` |
| `regress-java` -> `corpus.py verify`/`files` | corpus name | pin in `corpus.yaml` | failure -> `error: <c>: …`, no TOTAL |
| `regress-java` -> `javadeps.py verify` | lock, jar dir | lock committed after review (C18) | failure -> no oracle run |
| `regress-java` -> `JavaMap.java oracle` | root, file list, classpath | verified classpath; scrubbed env | temp file renamed on exit 0 only |
| `regress-java` -> `scan.sh` (`SCAN_FILES`) -> `feed.py` | the oracle's file list | `--timeout 0` in `SCAN_FILES` mode | scan failure removes the json |
| `regress-java` -> `recall.py --map-only --scan` | map, oracle TSV, records | fingerprint equal (C20) | exit 2/3/4 -> no TOTAL; `error-file` > 0 -> run fails (C21) |
| `regress-java` -> `floor.py --spans --keys` -> `compose source-sink` | spans file, records | — | printed beside TOTAL |

## Test plan
| API promise | Caller and input/state | Expected observable result | Planned check and evidence kind |
|---|---|---|---|
| surface lists public/protected names of release N | `surface --release 8` and `--release 27` | `java.io.FileInputStream` (class, package `java.io`, module `java.base` in 27 and `-` in 8, `bases=java.io.InputStream`); `java.lang.Runtime.exec` (method, `returns=java.lang.Process`) and `java.lang.System.out` (field, `type=java.io.PrintStream`, `static`) in both; `javax.xml.bind.JAXBContext` in 8 only; `java.lang.Integer.MAX_VALUE` in neither (C6) | T1; example; execution |
| C13 inherited members | `surface --release 27` | `java.lang.StringBuilder.length` with `inherited`; no `java.lang.AbstractStringBuilder` id | T2; example; execution |
| C14 canonical ids; C33 enum constants | `surface --release 27` | `java.lang.Thread.State` (enum) and `java.lang.Thread.State.NEW` (enum-constant); no `$` in any id | T3; property over all lines; execution |
| C3 admitted modules | `surface --release 27` | no package of `jdk.compiler`, `jdk.javadoc`, `jdk.jshell`, `jdk.jdi`, `jdk.attach`, `jdk.jconsole`, nor `com.sun.jarsigner`; `jdk.security.jarsigner`, `sun.misc`, `javax.smartcardio` present | T4; example; execution |
| C30 preview; removal flag | `surface --release 14` | `java.lang.String.formatted` with `preview`; `--release 25`: `java.lang.Thread.stop` with `removal` | T5; example; execution |
| C16 environment refusal (detective) | `JAVA_TOOL_OPTIONS=-Dx=1` set, either mode, program run directly | exit 3, no stdout | T6; example; execution |
| oracle ids and forms (C9, C12, C32) | fixture `tests/java/oracle/basic/` (probe-2's `T.java` cases) | the expected TSV byte for byte: `fis.read()` -> `java.io.FileInputStream.read call`, `fis.mark()` -> `java.io.InputStream.mark call`, `new File(..)` -> `java.io.File call`, `File::new` -> `java.io.File ref`, `Files::exists` -> `java.nio.file.Files.exists ref`, `@Deprecated` on a method -> `java.lang.Deprecated ref`, `System.out` -> `ref`, a field write -> `write`, no implicit `super()`; `Integer.MAX_VALUE` gives no site and one `#count constant`; `arr.length` and `arr.clone()` give no site and `#count array-member` | T7; example; execution |
| C13 in the oracle | fixture: `sb.length()` on a `StringBuilder` | `java.lang.StringBuilder.length call` | T8; example; execution |
| error files and erroneous supertypes (C9, C17) | fixture with a missing superclass and one file with an error | `#count error-file` for the erroring file and none of its sites; `#count erroneous-supertype` for sites in the broken class; a call on a type missing from the classpath gives `#count unresolved`; a use of `com.sun.source.tree.Tree` (a `jdk.compiler` element) gives `#count excluded-module` and no site; stderr holds no javac diagnostic text; `oracle --print-options` prints exactly `--release`, `27`, `-proc:none`, `-processorpath`, <empty dir>, `-sourcepath`, <empty dir>, `-implicit:none`, `-encoding`, `UTF-8`, `-cp`, CP (C15, C16) | T9; example; execution |
| TJ1 canary (C16) | a canary jar with an annotation processor and an auto-start plugin, both writing a marker, on the classpath | positive control first: plain `javac -cp canary.jar X.java` writes the processor's marker; then the oracle run leaves no marker and its stdout is byte-identical to the run without the jar | T10; example; execution |
| TJ4 canary (C17) | fixture with `module-info.java` (`module jdk.canary`) and its own `com.sun.net.httpserver.HttpServer`; a jar holding `java/util/Canary.java` | no site for either; one `#count module-info` | T11; example; execution |
| TJ7 (C22) | fixture `// \u000a Runtime.getRuntime().exec(x);` | the `exec` site printed and `#count unicode-escape` for it | T12; example; execution |
| TJ8 (C22) | a fixture symlink to a file outside the root | the path appears in no output; `corpus.py files` refuses it | T13; example; execution |
| spans and shapes files (C36, C40, C45) | fixture with `@SuppressFBWarnings("PATH_TRAVERSAL_IN")` on a method and on a type, and one whose key holds `\n`, `\t`, ESC and U+202E; the shapes fixture | two spans lines with levels `member`/`type`; the hostile key gives one line whose `other` column is `1` and which holds no raw key; each shapes line carries one C25 shape class | T14; example; execution |
| lock format and hosts (C19) | a lock with a `..` segment; a host not allowed | `check-lock` exit 2 naming the line | T15; example; execution |
| fetch integrity (C19, C46) | a local test server serving a jar whose SHA-256 differs; a jar with a lowercase `meta-inf/manifest.mf` holding `class-path:`; a redirect; an oversize body | exit 1, no file left in the dir; a jar whose SHA-256 matches the lock but whose host `.sha1` differs also gives exit 1 | T16; example; execution |
| verify builds the classpath from the lock only (C46) | a stray jar in the dir; both corpora's dirs at once | exit 1, nothing on stdout, for the stray jar; both corpora pass together, each printing absolute paths | T17; example; execution |
| digest detects change | a file changed between two `digest` calls | different digests | T18; example; execution |
| surface merge (C10, C31) | stub `JavaMap` outputs for three releases | `added=`/`removed=` as defined; kind change takes the newest; `since` carried from `--previous` | T19; example; execution |
| surface failure is closed | one release run exits 1 | exit 1, empty stdout | T20; example; execution |
| `--keep` | a kept id absent from the new build | exit 1 naming it | T21; example; execution |
| fingerprint agreement | two releases reporting different fingerprints | exit 1 | T22; example; execution |
| surface fingerprint pin (C20) | `surface_java.py --expect-fingerprint` with a value differing from the JDK's; `make java-fingerprint` | exit 1, empty stdout; `make java-fingerprint` prints the canonical fingerprint of `$(JAVA_HOME)` for review before it is written into `JAVA_FINGERPRINT` | T42; example; execution |
| generated Java rules pass their fixtures | `make generate && make check` on a seed `maps/java.yaml` with one entry per C32 kind | `passed=N failed=0`, no drift | T23; example; execution |
| C27(2) override labels | a map where `java.io.BufferedWriter.write` differs from `java.io.Writer.write` without `differs` | `validate.py` names the entry, exit 1; with `differs` it passes | T24; example; execution |
| C27(3) receivers, entry-based | `Index.receivers("java.io.Writer", "write", entries)` with entries `{Writer.write, BufferedWriter.write}`; again with `OutputStreamWriter.write` added | first call: includes `java.io.FileWriter` and `java.io.OutputStreamWriter`, excludes `java.io.BufferedWriter`; second call: `FileWriter` and `OutputStreamWriter` excluded | T25; example; execution |
| Go and Python unchanged | `make check` and `make regress-go regress-python` after every shared-layer change | rules, fixtures, coverage byte-identical; TOTAL lines identical to the pre-change run | T26; example; execution (drift + diff of TOTAL lines) |
| recall Java branch | a Java map, oracle TSV and records fixture | Java forms per C32; the `COUNTED_JAVA` suffix; hierarchy groups covering `Writer.write`/`BufferedWriter.write` | T27; example; execution |
| recall fingerprint (C20, C42) | an oracle `#jdk` line differing from the surface header; a missing `#jdk`; two `#jdk` lines; with `JAVA_HOME` unset, correct and wrong | exit 4, no TOTAL, in every case regardless of `JAVA_HOME` | T28; example; execution |
| recall refuses unknown `#` tags for Java as for Python | an oracle line `#spans …` | exit 2 | T29; example; execution |
| floor span mode (C45, C48) | spans + records fixture; a malformed spans line; a missing spans file | the exact three stdout lines; `--misses` prints only listed keys and no source text; exit 2 and no floor line for the malformed or missing file | T30; example; execution |
| feed Java (C44, C47) | records for `src/test/…/X.java`; a `System.getenv` source in a field initialiser and a `Runtime.exec` sink in a `static {}` block of one class; the `\u0022` desync line; a method name holding U+202E | `test: true`; no Java record with an empty `function`; exactly one `source-sink` function for the class; `unicode_escape_files: 1`; the name escaped in compose, and compose stdout holds no byte in U+202A–202E, U+2066–2069 or C0/C1 | T31; example; execution |
| corpus files Java | a Java corpus with `.py` and `.java` files | only `.java` listed; `no in-scope .java files` on empty; every entry of the real `corpus.yaml` still loads, Go corpora included; `files` on a Go corpus exits 2 | T32; example; execution |
| `regress-java` wiring | fixture corpus + stub engine (as `test_regress.py`) | one TOTAL per map; a failing step prints `error: <c>: <step> failed` and no TOTAL; a changed jar dir fails the run | T33; example; execution |
| `regress-java` fails on error files (C21) | oracle output with one `#count error-file` | the run fails, no floor line | T34; example; execution |
| empty `JAVA_MAPS` refused | no Java map | `regress-java` exits non-zero with a message | T35; example; execution |
| callers scrub the environment (C41) | `JAVA_TOOL_OPTIONS` and `JDK_JAVA_OPTIONS` set to a `-javaagent` canary and `CLASSPATH` to a `FileSystemProvider` canary, in the caller's environment; `surface_java.py` and `make regress-java` on a stub corpus | positive control first: a trivial class run with the same environment and no scrub writes the agent's and the provider's markers; then no marker file after the scrubbed callers; output byte-identical to a clean run; `find tools/oracle/java -name '*.java'` lists exactly `JavaMap.java` | T36; example; execution |
| oracle fingerprint (C42) | oracle mode with a `--surface` whose fingerprint differs | exit 4, empty stdout | T37; example; execution |
| lock step (C43) | a stub `podman` on `PATH` logging its argv; a symlinked lock, a 2 MiB lock, a line with an ESC byte in `$OUT` | exactly one `-v`, its source a fresh directory outside the repository, the pinned digest, every option before the image reference, none of the forbidden flags; the intake refuses all three and never prints the bad line | T38; example; execution |
| side files and hangs (C48) | a stub oracle writing partial spans then exceeding `ORACLE_SECONDS=1`; a stub engine that never exits under `test-rules.sh` | no `.tsv`, `.spans`, `.shapes` or `*.tmp` left, `error: <c>: oracle failed`, no TOTAL; `test-rules.sh` exits 1 within `RULE_TEST_SECONDS` plus a margin with a FAIL line naming the fixture, and every `scan --test` argv holds `--timeout 0` | T39; example; execution |
| the two fingerprint writers agree (C42) | the real `JavaMap.java oracle` on `tests/java/oracle/basic/` with the real `make surface-java` output | exit 0; one `#jdk` line; `recall.py` on that TSV and the surface accepts it (no exit 4) | T40; example; execution |
| cross-check buckets (C28) | `crosscheck-java.py` on a fixture rules directory holding a qualified name, a unique simple name, an ambiguous one (`List`), a non-JDK one (`HttpServletRequest`), a C6 constant (`XMLConstants.ACCESS_EXTERNAL_DTD`) and a member-only pattern (`$X.readObject(`); and on an empty directory | each name in its bucket with every bucket's count printed; exit 1 on the empty directory | T41; example; execution |
| feasibility (C25, C40) | `feasibility.py` on a two-class shapes file and fixture set; a shapes file with a class absent from the fixtures; an oracle TSV holding an id not in the surface | the shares, matched classes and ceiling printed; exit 1 on the mismatch; `oracle ids outside the surface: 1` | T43; example; execution |
| feed's Go behaviour is pinned before it changes (impact-3b §1–2) | Go scan records for a `_test.go` file, a `testdata/` file, a `$F`-anchored closure, a package-level `var` closure and a top-level point | the current `test`, `function`, `function_line` and `scope` values, and stderr lacking `unicode_escape_files`, `invisible_names` and `bidi_lines`; the test passes on today's `feed.py` and after the Java change | T44; example; execution |
| oracle classpath refusals (C16, C46) | `oracle` with a classpath entry outside `--jars`; an entry under `--root`; a jar under `--jars` whose manifest has `Class-Path`; a relative entry | exit 1 before javac starts, empty stdout, in each case | T45; example; execution |
`sf-tdd` implements these rows one at a time at the named seam. All rows are examples; no property library is needed (T3 checks a property over the program's own output with plain iteration).
## Invariants & spec dispositions
- The oracle never loads code from the corpus or its jars (C16, C41) — deferred to slice 2: source absent
- An emitted JDK element came from the pinned JDK image (C17) — deferred to slice 2: source absent
- The classpath comes only from lock lines (C19, C46) — deferred to slice 2: source absent
- Surface and oracle use one JDK (C20, C42) — deferred to slice 2: source absent
- Go and Python generated outputs do not move (Gate 2 Constraints) — existing check: Makefile: drift
- No `mvn`/`gradle`/`mvnw`/`gradlew` in any Makefile recipe (C18) — one-off: `Makefile`
## Threat model
The sf-threat-model result for this design, verbatim (also in [evidence/threat-model-2.md](evidence/threat-model-2.md)). Its D9–D16 are adopted as C41–C48; Decision 1 is C49.

**Verdict: MODELED.** Every boundary the Gate 3 contracts add is covered. Each retained threat has a concrete mitigation and an observable verification property. Four blocking findings need a design change before Gate 3 is approved:

1. **TJ9, High (C16).** The environment refusal (surface/oracle "exit 3 before any work", 03 L54) runs inside `main`. By then `JAVA_TOOL_OPTIONS`/`JDK_JAVA_OPTIONS` `-javaagent` code has already run and the source launcher has already compiled with `CLASSPATH`. Only the surface caller example scrubs the environment (`env -u …`, L57). `surface_java.py` (L83-92) and `regress-java` (L135) have no scrub obligation. T6 tests only `-Dx=1`, so it passes while TJ1's property fails. Fix: every caller builds the child environment from an allowlist, and a caller-level canary test proves it.
2. **TJ10, Medium (C20).** The oracle leg of C20 has no owner: oracle mode never checks the fingerprint (L61-67). `recall.py` hashes whatever `JAVA_HOME` its own environment holds (L118), not the JDK the oracle ran on. The Makefile does not export `JAVA_HOME`. Fix: the oracle emits its own fingerprint in the TSV and refuses a mismatch with `--surface`. recall compares the TSV line with the surface header and never reads `JAVA_HOME`.
3. **TJ11, High (C18).** `make-lock.sh` is described only as "runs only inside a disposable podman container and prints lock lines" (L9, L18). No podman argv, image pin or host intake is specified: container stdout, the output directory and symlinks all cross to the host unchecked. The podman VM likely mounts `$HOME` by default. Fix: pin the argv, use a fresh scratch output directory outside the repo, and run `check-lock` before any person reads the output. The VM mount needs a decision from you (Decisions §1).
4. **TJ12, Medium (A6, join key).** The feed fallback sets `function=None` for Java code outside a method (L127). `tools/compose.py:44` drops every record without a function. Sources and sinks in field initialisers and `static {}` blocks (for example `static final Process P = Runtime.getRuntime().exec(c)`) therefore never reach `source-sink`. That contradicts Python's C35 precedent and CLAUDE.md strategy 4. Fix: anchor to a type-scope key, never `None`.

---

### Scope
- **Read:** 03-program-design.md (draft C31–C40, T1–T35), 02-architecture.md (C16–C30), threat-model-1.md, grounding-3.md, impact-3.md, gate2-measurements.md (M1–M4), python-map 03 § Threat model (the format precedent). I also read `tools/compose.py`, `tools/test-rules.sh` and `tools/limit.py`, because the design depends on how they behave today.
- **Modelled:** the design, not code. No Java code exists and none was expected.
- **Carried over:** the actors from threat-model-1. New actor: the build logic inside the lock container, which is untrusted, and whatever it emits.

### Entry points (new or refined at Gate 3)
- **E8:** the source launcher's inputs: launcher and JVM environment variables, its default app class path (`.`), and the source root `tools/oracle/java/`, which JEP 458 compiles on demand.
- **E9:** what leaves the lock container: stdout/stderr and anything written to the output directory.
- **E10:** `@SuppressFBWarnings` element values written to the spans file.
- **E11:** HTTP responses, redirects and `.sha1` bodies (refines E4).
- **E12:** `JAVA_HOME` in recall.py's environment.
- **E13:** files handed between steps: the spans and shapes files, `verify`'s classpath string, the lock.
- **E1 (extended):** Java identifiers and `\u` escapes reaching feed and compose.

### Boundaries
- **BJ7:** operator environment → launcher and JVM, before `main`.
- **BJ8:** container → host, when the lock is made.
- **BJ9:** oracle side files → `floor.py` and `feasibility.py`.
- **BJ10:** javadeps' Python zip/manifest parser vs javac's `JarFile`, reading the same jar.
- **BJ11:** recall's environment → the fingerprint check.
- **BJ12:** feed records → compose → human and agent readers.
- **BJ13:** generated rules → engine in `make check` (availability only).

### Assets
A1–A6 as in threat-model-1, plus:
- **A7:** `make check`, the CI contract, finishing with a verdict.

### Threats (8 shown)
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

### Mechanisms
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

### Mitigations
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

### Verification properties (proposed rows)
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

### Does the design close TJ1–TJ8?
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

### Gate 2 mitigations C16–C23: owners and test rows
| C | Owner in 03 | Rows | Missing |
|---|---|---|---|
| Gate 2 C16 | `JavaMap` oracle Effects; in-program refusal | T6, T10 | Environment scrub in `surface_java.py` and `regress-java`; a test that callers scrub; the "nothing under `corpus/` on the classpath" check (TJ9, TJ14b) |
| Gate 2 C17 | `JavaMap` oracle | T9, T11 | Minor: no fixture checks `#count excluded-module` |
| Gate 2 C18 | `make-lock.sh` (manual); Makefile invariant | T33 (grep) | podman argv, image pin, intake and review procedure; no test (TJ11) |
| Gate 2 C19 | `javadeps.py`; `regress-java` EXIT trap | T15–T18, T33 | `.sha1` cross-check and redirect refusal untested; parser differential; entry form; shared directory (TJ14) |
| Gate 2 C20 | `surface_java.py` (across releases); `recall.py` (environment) | T22, T28 | **The oracle leg has no owner and no row**; the check is not bound to the oracle's JVM (TJ10) |
| Gate 2 C21 | `JavaMap` caller obligations; `regress-java` | T33, T34 | No row for the oracle's time limit or OOM exit (the Python T22 analogue); side files (TJ16) |
| Gate 2 C22 | `JavaMap`, feed, floor, `corpus.py` | T12, T13, T14, T30 | Feed counters untested (T31); literal-tracking desync; key text (TJ13); "no message text" has no owner now that there is no stats file (`JavaMap: <reason>` on stderr is unbounded) |
| Gate 2 C23 | Tools-wide property | none | None. Note that the C21 error-file failure applies to the pinned corpora only, as C21 states |

### Decisions (the design should adopt D9–D16 as C rows, one per TJ9–TJ16)
1. **Needs your decision (TJ11 residual).** podman machine likely mounts `$HOME` into the VM by default, so a container escape reaches `~/.ssh`, `~/.m2` and tokens. The options are:
   - (a) a dedicated podman machine whose only volume is the scratch directory (recommended);
   - (b) accept the default machine's `$HOME` mount as residual risk, owned by you. Rationale: it takes a kernel or VM escape, and the step runs once per corpus pin.

   **Approval: not given.**
2. **Needs your decision only if TJ16(c) is not adopted:** accept that `make check` can hang with no verdict, owned by you. Adopting it is recommended, which makes this acceptance unnecessary.
3. C24 (the Homebrew bottle and the jar publishers when a lock is made) and C42 (macOS `RLIMIT_AS`) are unchanged. The `.sha1` file comes from the same host, so it adds a consistency check, not independent evidence; that is already inside C24.

### Limitations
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

### Omitted (4, low)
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
## Least confident decisions
1. **C34, the source launcher.** Compiling `JavaMap.java` on each of 20 surface runs adds about a second each; a stale build cannot happen, but the program must stay one file. If it grows past one file, a Makefile-built class directory is the fallback.
2. **C27(3), Java member lookup in `Index.receivers`.** Decided entry-based (red-team-3 finding 2). Java resolves a member through the superclass chain first, then interfaces, with default-method rules; diamond interface cases are untested until T25 and C25.
3. **C32, method and constructor references as sites.** Following Gate 2 (red-team-3 finding 6(a)), they count in the denominator; C25 measures their share and whether the engine matches them. If it cannot, that share lowers the ceiling and shows in C25's report.
4. **C36, the key list.** find-sec-bugs' pattern names come from its published list, at a version named in the file's header line; a key not on it is not a floor site, and C45's third floor line counts those spans. The list is small and reviewed, but a missed key lowers the floor's denominator silently.
5. **C39 for every language.** `--timeout 0` in rule tests removes the engine's per-rule cap; C48's `RULE_TEST_SECONDS` outer limit per fixture is what keeps `make check` from hanging, and its default (600 s) is a guess.
6. **An early sources-only feasibility pass.** Sources-only resolution on remoting differs from the with-jars run by 0.16% of sites (probe-2 §3.1), so C25's shape shares can be measured on remoting before the podman lock pipeline exists, reaching a STOP sooner if the ceiling is far below 90%. The go/no-go itself uses the with-jars runs on both corpora.
## Repository evidence
- [evidence/grounding-3.md](evidence/grounding-3.md) — sf-repo-view ×2 (build layer, tools layer): declarations and change points, Manual tier.
- [evidence/threat-model-2.md](evidence/threat-model-2.md) — sf-threat-model, MODELED: TJ9–TJ16; D9–D16 adopted as C41–C48.
- [evidence/red-team-3.md](evidence/red-team-3.md) — sf-red-team, NEEDS REVISION: six findings (two BLOCKER) and minor notes, resolved in C32, C40, the oracle, surface, `java.py`, `javadeps`, Makefile and crosscheck contracts, T7, T9, T10, T16, T25, T36, T38–T41 and Least confident 2, 3, 4, 6.
- [evidence/impact-3b.md](evidence/impact-3b.md) — sf-impact on `feed.is_test`, `feed.main`, `validate.validate` and `corpus.load` (gate-3-qa R2): low risk when keyed on `.java` and optional; no test pins feed's Go branches (T44 added).
- `.gitignore`, `tests/tools/test_feed.py`, `tests/tools/test_corpus.py`: `.gitignore` gains one line and nothing reads it (impact-3b, Extra); the two test files are covered by impact-3b §2 and §4 — no separate repository view triggered.
- [evidence/impact-3.md](evidence/impact-3.md) — sf-impact, WIDE: each shared change is safe only beside the current path; the four break paths (`COUNTED`, `forms_for`, the schema's else-branch, `floor --misses`) are avoided by C32, C38, the per-language `COUNTED_JAVA` and the span-only floor rule.
- [evidence/gate2-measurements.md](evidence/gate2-measurements.md) — M3 (`scan --test --timeout 0` accepted), M4 (the pinned `JAVA_HOME`).
- Gate 2: [02-architecture.md](02-architecture.md), [evidence/probe-1.md](evidence/probe-1.md), [evidence/probe-2.md](evidence/probe-2.md), [evidence/threat-model-1.md](evidence/threat-model-1.md), [evidence/red-team-1.md](evidence/red-team-1.md).
