# Slice 1: the Java surface for releases 8–27

## Engineering

Implemented by sf-implement on 2026-09-30, base commit ec0d7c4. The per-row red/green lines are in [tdd-slice-1.md](tdd-slice-1.md). `regress-before.txt` (witness (0)) was written by the main agent, not here.

### What was built

- `tools/oracle/java/JavaMap.java`: surface mode only, run by the source launcher. It owns the C3 module rule (`TOOL_MODULES`, and of `jdk.jartool` only `jdk.security.jarsigner`). Release 8 takes the same rule over the ct.sym group names, and its 233 packages are the 217 SE 8 packages plus exactly the 16 of probe-1 §4. It also owns the id rule (canonical names, overloads collapsed, C6 constants left out, C13 `inherited` rows), the `removal`/`preview` flags from javac's symbol flags, the `#fingerprint` line and the C16 exit 3.
- `build/surface_java.py`: runs the 20 releases, merges them and runs the refusal checks. `build/lang/java.py` holds `canonical_fingerprint` and `surface_fingerprint` only (C61 (5)).
- `Makefile`: `JAVA_HOME`, `JAVA_FINGERPRINT`, `JAVA_SURFACE`, `surface-java`, `java-fingerprint`, `java-test` (C60).
- `coverage/java-api-surface.txt`, from `make surface-java`.
- `tests/tools/test_java_map.py` (T1–T6) and `tests/tools/test_surface_java.py` (T19–T22, T36a, T42).

### The fingerprint (witness (1))

`make java-fingerprint` printed one line:

    vendor=Homebrew;runtime=27;ct.sym=29c9497f6e7eb95ae12862779a3a53140de68348a0667788fe8f91bd30544937;modules=55720b0a8c4fca948e4ff4032788e2884b15d64df0202d5a29930dd596f97458

`shasum -a 256 "$JH/lib/ct.sym" "$JH/lib/modules"` printed `29c9497f…30544937` and `55720b0a…96f97458`, the same two hashes. `vendor` and `runtime` equal `IMPLEMENTOR="Homebrew"` and `JAVA_RUNTIME_VERSION="27"` in `$JH/release`. The value was then written into `JAVA_FINGERPRINT`. T42 repeats this check on every run: it builds the fingerprint from `$JH/release` and `hashlib`, without Java.

### The surface (witnesses (2) and (3); C55 sizing)

`make surface-java` exited 0. The first run had no committed surface. The second run passed `--previous`/`--keep` and was byte-identical (`cmp`).

- Rows: **50,240** (`grep -vc '^#'`). The four-name count printed 4.
- Kinds: method 39,138; field 3,938; class 3,620; interface 1,758; enum-constant 1,501; enum 168; annotation 114; record 3.
- 277 packages across 48 modules, plus `-` for the two release-8-only packages (`java.awt.peer`, `java.awt.dnd.peer`) and `jdk` (`jdk.Exported`).
- 43,472 names exist in 27 and 6,768 were removed before it. 9,546 were added after 8.
- 271 rows are `inherited` (C13), 387 carry `preview=`, and 398 are deprecated for removal in some release.
- `load_surface` loads all 50,240. `org.omg.CORBA.ORB` splits at `org.omg.CORBA` and `java.util.Map.Entry.getKey` at `java.util`. `surface_java.py`'s `split_api` assertion held for every id.
- Kind changes across releases: 19. All are real JDK history: 13 `java.lang.foreign` types (`FunctionDescriptor` and the memory layouts) went from class (19) to interface (20); `java.nio.ByteOrder` became an enum in 26, and its two fields became enum constants; `java.security.PEM` went from record (26) to class (27); `StructuredTaskScope` went from class to interface (25); `jdk.incubator.http.HttpHeaders` went from interface to class (10).

Rows per module, for sizing the classification slices: java.desktop 18,969; java.base 15,175; java.corba 3,174; java.xml 1,424; java.management 1,359; jdk.xml.dom 1,012; java.sql 946; java.compiler 827; jdk.incubator.vector 755; jdk.scripting.nashorn 573; java.xml.ws 522; jdk.incubator.foreign 515; java.naming 508; java.xml.bind 435; java.sql.rowset 350; jdk.jfr 287; java.rmi 242; java.xml.crypto 234; `-` 209; java.net.http 197; jdk.incubator.httpclient 194; jdk.dynalink 192; java.security.jgss 188; java.management.rmi 174; jdk.security.auth 163; java.logging 157; jdk.accessibility 152; jdk.unsupported 146; jdk.httpserver 132; jdk.sctp 126; java.scripting 111; java.prefs 106; java.activation 105; jdk.management 91; java.datatransfer 91; jdk.management.jfr 85; java.smartcardio 77; java.security.sasl 43; jdk.net 42; jdk.incubator.concurrent 33; java.instrument 25; jdk.security.jgss 22; java.xml.ws.annotation 21; jdk.jartool 18; java.transaction.xa 17; jdk.jsobject 10; java.transaction 3; jdk.nio.mapmode 3.

### Cost (Least confident 1)

`make surface-java` took 29.2 s wall the first time and 36.6 s the second, at load averages of 21–47 on 10 cores. `surface_java.py` runs 4 releases at a time. `make java-test` took 53.0 s: 42.7 s for the Java modules and 9.9 s for the shared ones. The rerun on the final bytes took 49.8 s and 9.4 s. The source launcher's compile of `JavaMap.java` is inside each release's time. It was not measured apart.

### Deviations from the contracts, and judgement calls

1. **A field and a method with one name (contract gap).** In every release, 17 types declare a protected field and a method of the same name, e.g. `java.io.ByteArrayInputStream.mark` (field `int mark`, method `mark(int)`), `java.util.Calendar.isSet`, `javax.swing.JInternalFrame.isClosed`, `javax.swing.tree.DefaultMutableTreeNode.children`. The id rule gives both the same id, and a surface id must be unique (`load_surface` is keyed by id). JavaMap writes one `method` row carrying both `returns=` and `type=`, e.g. `returns=void;type=int`. The oracle's `call` and `ref` forms then both score against that one id. `surface_java.py` counts such rows on stderr: 17. A duplicate id of any other shape still stops JavaMap with exit 1. This needs a decision if a separate field id is wanted.
2. **Collapsed overloads take a flag when any overload has it.** This covers `removal`, `preview` and `static`, as probe-1 did for `forRemoval`. So `java.lang.Thread.stop` has `deprecated` `jdk9` from `stop(Throwable)`, although `stop()` was marked only in 25. T5 checks the release-25 flag.
3. **Enum constants carry `type=` (their enum) and `static`.** The contract names `type=` for fields only. An enum constant is a field of its enum, and the holder shapes (`StandardOpenOption.APPEND`) need it.
4. **An `inherited` row is listed per member name.** It is listed when the public type declares no public or protected member of that name, following the collapsed-overload rule. When a public type declares some overloads and inherits others from a non-public class, its row's `returns=` covers the declared overloads only.
5. **`--print-fingerprint` runs release 27 only.** All 20 releases must agree, but that is checked by `--expect-fingerprint` runs.
6. **The 20 releases run 4 at a time (`JOBS = 4` in `surface_java.py`), not one after another.** The first failed or mismatching release stops the rest. The agreement check (each release against release 8) runs before the `--expect-fingerprint` check, so each refusal has its own message (T22, T42).
7. **Header version.** `OpenJDK <version>` in the header is `java.runtime.version` (`27`).
8. **The Java tests also run in `make check`.** Its `make unit` step discovers `test_*.py`, and the JDK is installed here, so they add about 45 s. They skip where the pinned JDK is absent. `make java-test` sets `JAVA_REQUIRED=1` on both of its runs.
9. **TDD order.** The checks behind T20, T21, T36a and T42's mocked half were written together with T19's merge (T20, T21, T42) or with `run_release` (T36a). Their red lines come from running each test with that one check disabled, then restored. T20's test was strengthened first: its failing release prints a complete output, so only the exit-code check can refuse it. T2's second assertion was corrected after its first green run: `java.lang.StringBuffer.length` is declared by StringBuffer in 27, so the test checks `StringBuffer.chars` instead.

### Checks run

- `make java-test` on the final bytes: exit 0. Both runs end in `OK`, the second as `OK (skipped=1)` (`test_corpus`'s APFS skip). No `test_T` line reads `skipped`, `FAIL` or `ERROR`. `test_T1_` … `test_T6_`, `test_T19_` … `test_T22_`, `test_T36a_` and `test_T42_` each print `... ok`.
- `make check`: exit 0 in 15 min 21 s wall, at load averages of 20–47. `unit` ran 216 tests, `OK (skipped=113)`, in 69.5 s, including the Java modules. `test-rules.sh` printed `passed=70 failed=0 no-fixture=0`. No Go or Python map, rule, fixture or coverage file was touched.
- Typechecking: javac compiles `JavaMap.java` on every source-launcher run, so each run above is its typecheck. The Python code has no typechecker.

### Code-review fixes (review verdict SHIP, minor findings 1, 4, 5)

The red and green lines for each fix are in tdd-slice-1.md, under "Code-review fixes". Findings 2 and 3 of that review (the `static`/overload rule, the added=/removed= range rule) and the field/method merge were left unchanged, as instructed: they go to the user.

- **Finding 1, zero work.** `surface_java.parse_release` refuses a release that lists no `#package` line or no row: `release N: no packages or no rows`, exit 1, empty stdout. T20's test covers both shapes. `JavaMap.java` throws (exit 1, no stdout) when a walk finds no package or no row, now for releases 9–27 as well as 8. The pinned JDK never reaches that path, so its red was not observed.
- **Finding 4, vendor spelling.** `lang.java.canonical_fingerprint` refuses only `;`, `=`, an empty value and non-printable characters (tab, newline, controls). A space is kept: `vendor=Eclipse Adoptium;…`. The test is `test_T42_canonical_fingerprint_form`.
- **Finding 5, malformed `--previous`.** `read_previous` raises `Refused("--previous: line N is malformed")` for a non-`#` line with fewer than 5 tab fields; before, it crashed with `IndexError`. T21's test covers it.
- **After the fixes.** `make surface-java` exits 0, and the surface is byte-identical to the one before them (`cmp`), at 50,240 rows. `make java-test` exits 0. Both runs end in `OK` (13 Java tests, then 48 tests with `OK (skipped=1)`). No `test_T` line reads skipped, FAIL or ERROR, and every slice-1 row prints `... ok`.

## Direct witness (main agent)

Run from the repository root after the code-review fixes (04-slices.md "Witness commands", Slice 1):
- (0) `docs/plans/java-map/evidence/regress-before.txt`: taken at ec0d7c4 before the implementation began (the implementer never wrote it); `grep -c 'exit=0'` → 2; 36 `TOTAL` lines (28 regress-go, 2 regress-python headline lines plus the Go overlay lines; pip 92.3% / 93.2%, borg 93.4% / 91.3%, caddy 93.9%).
- (1) `make java-fingerprint` → `vendor=Homebrew;runtime=27;ct.sym=29c9497f…30544937;modules=55720b0a…96f97458`; `shasum -a 256` of `$JH/lib/ct.sym` and `$JH/lib/modules` gives the same two hashes.
- (2) `make surface-java` → exit 0; four-name count 4; `grep -vc '^#'` → 50240.
- (3) `load_surface` → 50240, `org.omg.CORBA`, `java.util`.
- (4) `make java-test` → exit 0; two `OK` lines (`OK`, `OK (skipped=1)`: the darwin skip in test_corpus); 0 `test_T` lines skipped/FAIL/ERROR; `ok`: T1–T6, T19–T22, T36a, T42.

## Reviews and verdicts (main agent)

- Code review: SHIP with 5 MINOR findings. Fixed (tdd lines under "Code-review fixes"): 1 zero-work release refused (surface_java.py and JavaMap.java), 4 vendor with a space accepted, 5 malformed `--previous` refused. Left for the user before slice 5: 2 a collapsed name is `static` if any overload is (70 names at 27, e.g. `AccessibleObject.setAccessible`, `Integer.toString`); 3 16 ids have gaps inside their `added=`/`removed=` range (8u backports absent in 9–10, e.g. `MGF1ParameterSpec.SHA512_224`); and Engineering deviation 1, 17 field+method name pairs merged into one `method` row (e.g. `ByteArrayInputStream.mark`).
- QA (sf-verification): VERIFIED on the post-fix bytes. Independent checks: all 20 releases rerun, 0 package-split mismatches over 50,240 ids; first-run branch (no `--previous`/`--keep`) byte-identical; wrong `JAVA_FINGERPRINT` refused with no `.new` left; `SURFACE_SECONDS=1` exits 124; four untested refusal branches driven by stub, each exit 1 with empty stdout; `git diff ec0d7c4` touches no Go/Python path; `make unit` 217 tests OK (skipped=113). Corrections noted: the baseline has 36 `TOTAL` lines, not 30; `unit` is 217 tests after the fixes (216 above was before them).
