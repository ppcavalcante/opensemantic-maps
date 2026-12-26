# Slice 6: `make regress-java`

Base commit `f40a912`. `make regress-java` measures map-alone recall, the `@SuppressFBWarnings` floor and `source-sink` on remoting and Stapler for the seed map (C57, C69). Go and Python regress do not move. Nothing here is committed; the main agent commits after review.

## Files

- `tools/recall.py`: the Java branch of `forms_for` (C32); `COUNTED_JAVA`; not-in-surface for Java; the `#jdk` check (C42), read through `lang.java.surface_fingerprint` and never from `JAVA_HOME`; C27(1) hierarchy groups built inside recall, so `common.name_groups` is unchanged.
- `tools/floor.py`: the `--spans`/`--keys` mode (C36, C45, C51), exclusive with the marker flags. The marker modes are unchanged.
- `tools/feed.py`: the Java test flag; the `<type>` anchor (C44); the `unicode_escape_files` (over every scanned `.java` file), `unreadable_java`, `invisible_names` and `bidi_lines` counters, and the escaping of names (C47). All of it applies to `.java` files only.
- `tools/test-rules.sh`: `--timeout 0` on every `scan --test`, each under `tools/limit.py --seconds ${RULE_TEST_SECONDS:-600}`; a timeout is `FAIL … timed out` (C39, C48).
- `Makefile`: `JAVA_MAPS`, `JAVA_CORPORA`, `JAVA_KEYS`, `JAVA_EXPORTS`, `regress-java`, and `regress: regress-go regress-python regress-java`.
- `docs/plans/java-map/evidence/crosscheck-java.py` (new, C28, T41).
- Tests: `tests/tools/test_feed.py` (T44, T31), `test_recall.py` (T27–T29), `test_floor.py` (T30), `test_java_map.py` (T40), `test_regress_java.py` (new: T33–T35, T36c, T39), `test_crosscheck_java.py` (new: T41).
- `docs/plans/java-map/evidence/tdd-slice-6.md` (new): one line per red-green cycle.

## Witness results

Every block runs from the repository root under bash, with `/usr/local/go/bin` on `PATH`. The scratch files are in the session scratchpad, not `/tmp`. Apart from that, the commands are those of 04-slices.md "Witness commands, Slice 6".

**(1) `make java-test` (C60).**

```
set -o pipefail; make java-test > jm-java-test.txt 2>&1; echo "exit=$?"   -> exit=0
grep -cE '^(OK|OK \(skipped=[0-9]+\))$' jm-java-test.txt                  -> 2
grep -cE '^test_T[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' jm-java-test.txt   -> 0
```

- The first run printed `Ran 71 tests … OK`, the second `Ran 84 tests … OK (skipped=1)` (on the final bytes, after five rounds of review fixes).
- The `ok` rows are T1–T25, T27–T45, T36a, T36b and T36c. T26 is the regress diff in (4), not a unit test.
- So every row slice 6 names is among them: T27–T31, T33–T35, T36c, T39–T41 and T44.

**(2) `make check`.**

```
set -o pipefail; make check 2>&1 | tee jm-check.txt; echo "exit=$?"   -> exit=0 (7 min 53 s)
grep -c 'failed=0' jm-check.txt                                         -> 1
```

- The rule tests printed `--- passed=74 failed=0 no-fixture=0 ---`. That is the same 74 as slice 5, now with every `scan --test` given `--timeout 0` under the outer limit.
- The unit tests printed `Ran 311 tests … OK (skipped=113)` (final bytes).

**(3) `make regress-java`.**

```
set -o pipefail; make regress-java 2>&1 | tee jm-regress-java.txt; echo "exit=$?"   -> exit=0 (4.4 s wall)
grep -c TOTAL jm-regress-java.txt                                          -> 2
grep -c 'error-file=[1-9]' jm-regress-java.txt                             -> 0
grep -cE '^java\.lang\.System\.getProperty +source +[1-9]' jm-regress-java.txt   -> 2
grep -c 'fsb-reviewed lines covered' jm-regress-java.txt                   -> 2
```

The 4.4 s wall time was checked before any number here was read:

- The oracle TSVs were written in that run: their timestamps are those of the run.
- Each holds one `#jdk` line and 187 (remoting) and 270 (Stapler) `#file` lines, matching the lengths of the `.files` lists.
- Their `call` counts are 4,449 and 2,969. These equal slice 3's with-jars measurements exactly.
- So javac is simply fast on warm caches, and the seed rules are small.

**(4) The regress diff (C59, T26).** Run twice: once before any shared tool changed, and once after every change in this slice.

```
before: exit=0 x2; grep -c TOTAL -> 36 (baseline 36); diff regress-before.txt now -> empty, exit 0
after:  exit=0 x2; grep -c TOTAL -> 36 (baseline 36); diff regress-before.txt now -> empty, exit 0
git diff --exit-code f40a912 -- rules tests/go tests/go-ext-* tests/python tests/java/generated coverage   -> exit 0
```

**(5) The invariant dispositions (C61 (6)).** `grep -c '^- invariant: .* — existing check: ' docs/plans/java-map/evidence/slice-6.md` prints 3. The three lines are in "Invariant dispositions" below.

## `make regress-java` output

Verbatim, apart from two lines of `limit: --mem-mb is not enforced on macOS` per corpus. They come from the `files` and `scan` steps, which use `$(LIMIT)` as regress-python does. The `N functions (source-sink; …)` line is compose's stderr, so `tee` placed it ahead of the list it summarises.

```
== remoting
    27 findings, 0 errors
{"total":27,"audit":27,"emitted":27}
  java
api                                          role       oracle  found  recall  extra  fnval
java.lang.Runtime.exec                       sink            0      0       -      0      0
java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE config          0      0       -      0      0
javax.jws.WebMethod                          entrypoint      0      0       -      0      0
javax.net.ssl.HostnameVerifier               config          0      0       -      0      0
jdk.net.UnixDomainPrincipal                  source          0      0       -      0      0
java.lang.System.getProperty                 source         22     22    100%      0      0
java.io.FileInputStream                      sink            4      4    100%      0      0
java.lang.System.in                          source          1      1    100%      0      0

TOTAL oracle sites 27, found 27 -> recall 100.0%; points 27, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; counted not-in-surface=0 refused-path=0 error-file=0 erroneous-supertype=0 module-info=0 unicode-escape=0 excluded-module=0 unresolved=0 constant=49 array-member=128

misses / over-matches (first 3 per entry):
fsb-reviewed lines covered: 3/39 (8%)
fsb-reviewed types covered: 1/7 (14%)
fsb spans with no listed key: 50
1 functions (source-sink; 20 functions with points)
src/main/java/hudson/remoting/ClassFilter.java:202 loadPatternOverride
      204  source     env             java.lang.System.getProperty
      218  sink       file-read       java.io.FileInputStream
== stapler
    6 findings, 0 errors
{"unicode_escape_files":4,"total":6,"audit":6,"emitted":6}
  java
api                                          role       oracle  found  recall  extra  fnval
java.lang.Runtime.exec                       sink            0      0       -      0      0
java.lang.System.in                          source          0      0       -      0      0
java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE config          0      0       -      0      0
javax.jws.WebMethod                          entrypoint      0      0       -      0      0
javax.net.ssl.HostnameVerifier               config          0      0       -      0      0
jdk.net.UnixDomainPrincipal                  source          0      0       -      0      0
java.lang.System.getProperty                 source          5      5    100%      0      0
java.io.FileInputStream                      sink            1      1    100%      0      0

TOTAL oracle sites 6, found 6 -> recall 100.0%; points 6, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; counted not-in-surface=0 refused-path=0 error-file=0 erroneous-supertype=0 module-info=0 unicode-escape=0 excluded-module=0 unresolved=0 constant=26 array-member=108

misses / over-matches (first 3 per entry):
fsb-reviewed lines covered: 2/25 (8%)
fsb-reviewed types covered: 0/2 (0%)
fsb spans with no listed key: 29
0 functions (source-sink; 6 functions with points)
```

### Per corpus

| Corpus | Map-alone recall / precision | Floor, members | Floor, types | Spans with no listed key | `source-sink` |
|---|---|---|---|---|---|
| remoting | 27/27, 100.0% / 100.0% | 3/39 (8%) | 1/7 (14%) | 50 | 1 function |
| Stapler | 6/6, 100.0% / 100.0% | 2/25 (8%) | 0/2 (0%) | 29 | 0 functions |

- Recall covers the seed map only (eight entries, C57/C69). It says the generated rules find every oracle site of the three seed ids that occur, and nothing else; it says nothing yet about the map's coverage of either corpus.
- The floor is low by construction: 8 mapped entries against find-sec-bugs' security keys.
- The spans with no listed key are suppressions naming keys outside `fsb-security-keys.txt`, such as `PZLA_PREFER_ZERO_LENGTH_ARRAYS` and `NP_NONNULL_FIELD_NOT_INITIALIZED_IN_CONSTRUCTOR`. They are printed, not dropped (C45).
- The floor misses were not read one by one. They are the classification slices' work list.

## `source-sink`, read by hand

One function on remoting, none on Stapler.

**remoting `src/main/java/hudson/remoting/ClassFilter.java:202` `loadPatternOverride`** (line 202 is its `@CheckForNull` annotation, where the engine starts the method).
- **Source.** Line 204 is `String prop = System.getProperty(FILE_OVERRIDE_LOCATION_PROPERTY);`, where the constant is `"hudson.remoting.ClassFilter.DEFAULTS_OVERRIDE_LOCATION"` (line 36).
  - source/env is right: the value is a JVM system property, set by `-D` on the agent's command line or by the code that launches it.
  - It is input from the process's environment, not from the program's own operation.
- **Sink.** Line 218 is `br = new BufferedReader(new InputStreamReader(new FileInputStream(prop), …))`.
  - sink/file-read is right: constructing `FileInputStream` opens the file named by `prop`.
  - That name is the property's value, unchanged, after an `exists`/`canRead` check at 211.
- **What it is.** The method reads a file of regular expressions that replaces remoting's default class blacklist (`ClassFilter.createDefaultInstance`, line 187). That blacklist is the deserialization filter for remote class loading.
- **Verdict.** The co-location is real and worth reading. Whoever sets this property decides which classes the channel refuses to deserialize. That is an operator setting rather than a remote input, and no defect is claimed.

**Stapler.** No function holds both an external source and a sink. Its six points are:
- five `System.getProperty` sources, two of them outside a method as type anchors (a `static {}` block and a field initialiser);
- one `FileInputStream` sink.

## Anchors outside a method (C44), on the real corpora

- No Java record has an empty `function`. remoting has 21 `function` and 6 `type` records; Stapler has 4 and 2.
- All 8 type-anchored points are `System.getProperty`, each read in its source:
  - two are inside `static {}` blocks: `ChannelBuilder.java:55` gives `ChannelBuilder.<type>`, and Stapler's `RequestImpl.java:169` gives `RequestImpl.<type>`;
  - six are field initialisers: `JarCache.java:28`, `JarLoaderImpl.java:142`, `Launcher.java:177` (an instance field, `proxyCredentials`), `RemoteInvocationHandler.java:459` (`RemoteInvocationHandler.Unexporter.<type>`, a nested class), `JnlpAgentEndpointResolver.java:113`, and Stapler's `CustomJellyContext.java:120`.
- No test file is in scope: the corpora's `paths` are `src/main/java/` only.
- feed printed no `invisible_names`, `bidi_lines` or `unreadable_java` on either corpus. It printed `unicode_escape_files: 4` on Stapler and none on remoting.
  - It reads all 270 and 187 scanned `.java` files (review fix 1).
  - The four are string-literal escapes in files with no point: `"\u0000"` in `TraversalMethodContext.java:28`, `WebMethodContext.java:28` and `config/Configuration.java:30`, and `"\u00A0"` in `jelly/NbspTag.java:43`.
  - C47 counts with no literal tracking, so these are expected over-reports. The oracle's `unicode-escape=0` confirms that no JDK use sits behind an escape.

## Invariant dispositions

- invariant: no corpus or jar code loaded — existing check: tests/tools/test_regress_java.py: test_T36c_regress_java_keeps_the_callers_environment_from_the_jvm
- invariant: classpath from lock lines only — existing check: tests/tools/test_regress_java.py: test_T33_a_jar_directory_changed_during_the_run_fails_it
- invariant: one JDK — existing check: tests/tools/test_java_map.py: test_T40_recall_accepts_the_real_oracles_jdk_line_for_the_committed_surface

## Deviations and judgement calls

1. **The engine already anchors code outside a method; C44 renames that anchor.** TJ12 assumed `function=None`. Measured here, and in ENGINE-NOTES §9b, the engine gives `[class X]` as the innermost context, so feed used to write `function="X"`, `scope="class"`. Those records already reached compose. Under C44 a `.java` record whose innermost context is a class, or which has no context at all, now reads as follows:
   - `function` is the engine's class chain, outermost first, then `<type>`: `X.<type>`, or `X.Inner.<type>` for a nested class;
   - `function_line` is the innermost class's start line, or 1 when there is no context;
   - `scope` is `type`.
2. **What the C47 counters count (revised by review fixes 1 and 2).** All of them concern `.java` files only.
   - `unicode_escape_files`: every `.java` file in the scan JSON's `paths.scanned` that holds a JLS escape, whether or not it has a point.
     - A file whose escapes hide its only sink has no point, and was missed before the fix.
     - Paths are as the engine printed them, so feed runs from the directory the scan ran in, as regress-java does.
   - `unreadable_java`: a scanned `.java` file feed cannot read. It is counted and never treated as clean.
   - `invisible_names`: records whose `function` needed escaping (Cf and Cc characters, which include C0 and C1, are written as `\uXXXX`). It also counts records where any line from the method's first line (`function_line`, which can be an annotation line) through the hit holds such a character. A tab does not count.
     - The engine cuts a name at a format character (`void audit\u202eLog()` is named `audit`), so the name alone cannot show it.
     - Two rounds of heuristics tried to find the declaration line between those two lines. Each was bypassed: an annotation string or element naming `audit(`, a comment, `@Foo(audit())`, `@Before(auditSetup())`, an annotation split over two lines, and U+200B.
     - Round 3 deleted that search. Every line in the range counts, body lines included.
     - So a hidden character anywhere in a method above a hit counts, even when the name is clean. That over-count is accepted (C47: the counter means "look here").
     - The hit line itself is in the range: a one-line method counts.
     - feed numbers lines the way the engine does, by LF only (round 5), not the way the JLS does.
       - Round 4 split on CR, LF and CRLF. A lone CR then drifted feed's numbering from the engine's, and two real scans gave 0: a `/* a\rb */` comment above a one-line method, and a CR-only file.
       - `str.splitlines()`, used before round 4, also broke at `\x0b \x0c \x1c-\x1e \x85 \u2028 \u2029`, hiding those characters and shifting every later line.
     - The file is read untranslated and split on `\n`. `hidden()` ignores CR as well as tab, so a clean CRLF file stays uncounted.
     - A CR-only file is one engine line, so a hidden character anywhere in it counts for every hit in it. That is an over-count C47 accepts. A clean CR-only file stays uncounted.
     - Go's `go_package_decl` keeps its own cache and splitting unchanged. The escape counter searches whole files and splits nothing.
     - On the pinned corpora the counter stays 0.
   - `bidi_lines`: records whose hit lines hold U+202A–202E or U+2066–2069.
3. **Who joins a C27(1) hierarchy group.** A group holds only mapped members with the same role and facet. Since review fix 3, a group is keyed by (api, role, facet), so an entry with two facets of one role has one group per facet. Before the fix it was keyed by (api, role), which pooled both facets. Go and Python keep the (api, role) key. An unmapped overload in the hierarchy is not a member.
   - So when only `Writer.write` is mapped, a `Writer.write` point on a site javac names `BufferedWriter.write` counts as an over-match.
   - A test pins this: `StringWriter.write` with another facet stays apart.
   - The wider reading, in which every surface member of the hierarchy joins, would hide unmapped overloads from precision.
4. **What `regress-java` prints.** Unlike Go and Python, it prints the whole recall table and the `source-sink` list:
   - the witness greps a recall row, which needs the table;
   - CLAUDE.md requires every hit to be read, which needs the list.

   Other details of the recipe:
   - floor runs with `--allow-empty`, as Python's does, so a corpus with no listed span prints `0/0 (no spans in scope)` (C56).
   - The oracle's TSV is `scan-results/<c>.oracle.tsv`, as Python's is, with `refused.tsv` appended so `refused-path` is counted.
   - The step names in `error: <c>: <step> failed` are `verify`, `files`, `classpath`, `oracle`, `merge`, `scan`, `feed`, `recall`, `floor` and `compose`.
   - The C21 check prints `error: <c>: error-file failed (N files javac could not compile)`.
   - An empty `JAVA_CORPORA` is refused like an empty `JAVA_MAPS` (review fix 7): `error: no Java corpus (JAVA_CORPORA is empty)`.
5. **The oracle runs under `limit.py --seconds` without `--mem-mb`.** The JVM's heap is bounded by `-Xmx4g`. On Linux, RLIMIT_AS would also count the JVM's virtual reservations, which is a risk I did not measure. slice 3's witness also ran without it.
6. **Small additions to `floor.py`'s span mode.** It also refuses `--files`.
   - Since review fix 8, it also refuses each of these with exit 2 and no floor line:
     - a line number below 1 (C51 lines are 1-based);
     - a file column that is not printable (`str.isprintable`, which rejects C0/C1 and Cf, bidi included);
     - an empty or comment-only keys file, even with `--allow-empty`, which regress-java passes for the corpus case;
     - a missing or unreadable keys file, with a clean `error:` line and no traceback.
   - **Repeated spans lines are one span** (review round 2, fix 1; round 1 refused them, which was wrong).
     - **The oracle does write repeats.** javac gives each variable of `@SuppressFBWarnings("X") static String A = .., B = ..;` its own declaration node with a shared modifiers node. The same holds for two annotated methods on one line. JavaMap therefore writes the same spans line once per node.
     - **Measured** with the real oracle in `test_T30_identical_oracle_spans_lines_are_one_span`: 4 lines, 2 distinct.
     - **Before the fix,** floor exited 2 on such a file, and regress-java stopped.
     - **The rule now:** floor counts lines with the same file, start, end, level and key set (in any order) as one span. The `other` column is not compared, since floor prints no `other` count.
     - **I chose merging over refusal.** A declaration is the unit the floor measures, and a merge cannot inflate it.
     - **On the pinned corpora** there are no repeats: remoting has 96 lines, 96 distinct; Stapler has 56, 56 distinct. So no number moves.
     - **A future change** belongs in JavaMap.java, which is outside slice 6's files: one spans line per modifiers node.
   - **Keys file.** Every line of the keys file must be blank, a comment starting in column 1, or exactly one `[A-Z][A-Z0-9_]*` key. Anything else is refused with exit 2, naming the line number: a BOM, an indented or inline comment, a lowercase key, two keys on one line (review round 2, fix 3).
   - **Number size.** Numbers in a spans line are at most 9 digits. Past 4,300 digits `int()` raised ValueError, an exit 1 with a traceback; now it is a clean exit 2 (review round 2, fix 4). `--label` defaults to `fsb-reviewed` in span mode. The marker flags' defaults are now applied after parsing, so that span mode can detect them; T27's saved Go line and the Python tests pin the marker modes' output unchanged.
7. **`test-rules.sh` runs `limit.py` with `python3`, not `.venv/bin/python`.** limit.py uses the standard library only, and `make test` has no `PY`.
8. **One T44 expectation was wrong and was corrected to the observed value.** A closure inside a `var ( … )` block anchors to its variable (`g`, line 14) as `package-var`, not as `package`. T44 is a characterisation test, so its reds were observed against mutated copies of `feed.py` (tdd-slice-6.md).
9. **How `crosscheck-java.py` decides two buckets, and reads odd rules.**
   - Since review fix 8(e), a `metavariable-type` that is not a mapping is skipped (it holds no type the script can read), and a scalar `languages: java` counts as Java.
   - Since review round 2, fix 6:
     - `type:` and `types:` each take one name or a list of names, so a scalar `types: Runtime` is one name, not seven characters.
     - A rule file that does not read as YAML, such as a directory or a broken link named `*.yaml`, is skipped and counted on stderr (`skipped N rule files that do not read as YAML`).
     - Nesting deep enough to raise RecursionError, whether in the YAML loader or in the walk, is a clean exit 2 (`nesting too deep to read`).
   - Since review round 4, a file whose `rules` is not a list (`rules: 5`, `rules: {..}`) is skipped and counted the same way.
   - Since review round 3, fix 2, a rule whose `languages` is neither a list nor a string (`languages: 5`) is not Java. It is skipped and counted, in the same stderr count as an unreadable rule file: `skipped N rule files or rules that do not read`. A name is a `constant` when it is an upper-case member that the surface lacks on a unique JDK type. A qualified name the surface lacks, whose last segment is not upper case, is `absent`.
   - The script ran on `../opengrep/tests/semgrep-rules/java` with exit 0.
   - Its counts are not reviewed and are not quoted here; the cross-check slice (C55) owns them.
10. **Some reds were not observed.** These rows passed before the change (tdd-slice-6.md):
    - `test_T31_go_and_python_names_are_not_escaped` and `test_T29_a_jdk_line_is_no_python_tag` are pins.
    - `test_T30_malformed_or_missing_spans_exit_2_with_no_floor_line` and `test_T30_spans_mode_excludes_the_marker_flags` exited 2 because argparse rejected `--spans`.
    - T40's red was observed with `recall.py` stashed to its pre-change state.
    - Review fix 5 then observed a red for each of these four rows against a mutant (M1, M2b, M3/M3b/M3c, M4); review fixes 4 and 6 did the same for the new assertions (M-misses-all, M4b, MK2, MK7, M12, M-env). All are in tdd-slice-6.md under "Review fixes".
11. **recall reads a Java oracle untranslated (review fix 8(a)).** Java oracle lines are read with `newline="\n"`, and any CR makes the line malformed (exit 2). Since review round 2, fix 5, that includes a CR inside a field and on `#call`/`#fact` lines, which recall otherwise skips. The check comes before the skip. C42's byte-for-byte `#jdk` comparison can therefore not be met by a CRLF line. Go and Python oracles are read as before.

## Limits

1. **`make regress` now runs `regress-java`.** It therefore needs the pinned JDK and `make java-deps`. `regress-go` and `regress-python` alone are unchanged.
2. **The scan cost of large rules is still unmeasured.** The seed rules are small. Slice-5's limit (a `Throwable.getMessage` rule of about 50,000 lines) is met first by the classification slices.
3. **Only `unicode_escape_files` fires on the real corpora** (Stapler 4, all benign literals, read above). The other C47 counters are exercised only by the fixtures (T31), two of them through real engine scans.
4. **The oracle's file-list check does not refuse unprintable names** (security hardening note). feed refuses tab, CR and LF in paths, and floor now refuses an unprintable spans file column. Other control or format characters in a corpus file name are not refused at the oracle.
5. **feed, recall, floor and compose run without `limit.py`**, as in Python's regress. Only the files step, the oracle and the scan are bounded.
6. **scan.sh's `M errors` count does not fail the run.** It is printed (`0 errors` on both corpora here) but not checked.
7. **The launcher's empty `mktemp -d` directory leaks if the shell is killed** between its creation and the `rmdir`. It is empty, and under `$TMPDIR`.
8. **crosscheck-java.py prints names from rule patterns unfiltered.** A name in a rule's pattern text reaches its output as written. It never reads a rule's message, metadata or fix.
9. **The C27(1) reading in deviation 3 stands:** an unmapped override counts as an over-match of its supertype's entry.
10. **crosscheck-java.py: malformed `types:` shapes show up as junk names** (a mapping or nested list under `types:` is turned into text). The script is plan evidence over the pinned bundled rules, so this is out of scope.
11. **crosscheck-java.py: a YAML alias bomb is not bounded.** The rules directory is trusted input (the pinned engine checkout).
12. **crosscheck-java.py: the RecursionError handler around the pattern walk is unreachable in practice.** The YAML loader raises first on deep nesting; its own handler gives the clean exit 2.
13. **recall.py predates this slice in two ways that also affect Go and Python:**
    - it has no digit cap on line numbers;
    - an oracle file that is not UTF-8 ends in a UnicodeDecodeError traceback.

    Changing either would touch the Go and Python paths, so neither is changed here.

## Direct witness (main agent)

Run as 04-slices.md "Witness commands", Slice 6, after each review round. The last run was on the final bytes: `feed.py` `c6bb609b…`, `test_feed.py` `45e9064d…`, `floor.py` `ca04bccc…`, `recall.py` `7b4ed291…`, `crosscheck-java.py` `c0e6e92b…`, Makefile `e98eec47…`, `test-rules.sh` `f1a49fd1…`.

| block | observed (final bytes) |
|---|---|
| (1) `make java-test` | `exit=0`; 2 `OK` lines; 0 skipped/FAIL/ERROR `test_T` rows; T27–T31, T33–T35, T36c, T39–T41 and T44 ok |
| (2) `make check` | `exit=0`; `failed=0` printed once |
| (3) `make regress-java` | `exit=0`; 2 TOTAL lines; `error-file=[1-9]` 0; `getProperty` rows with sites 2; floor lines 2 |
| (3) remoting | TOTAL 27/27, recall 100.0%, precision 100.0%; floor 3/39 (8%) and 1/7 (14%); 50 spans with no listed key |
| (3) stapler | TOTAL 6/6, 100.0%/100.0%; floor 2/25 (8%) and 0/2 (0%); 29 spans with no listed key |
| (4) regress diff (C59) | both `exit=0`; 36 TOTAL lines; empty diff |
| (5) invariant dispositions | 3 |

The main agent read the one `source-sink` hit, `ClassFilter.java:203` `loadPatternOverride`, at the pinned commit:
- line 204: `System.getProperty(FILE_OVERRIDE_LOCATION_PROPERTY)`, source/env;
- line 218: `new FileInputStream(prop)`, sink/file-read.

Both labels mean what they say. This is an operator-set property that replaces the class-filter blacklist; no defect is claimed.

## Reviews and verdicts (main agent)

- **Code review.**
  - Rounds 1–2: FIX FIRST.
    - Round 1: T30 `--misses` could not fail; four rows had no observed red; contract details were unpinned.
    - Round 2: floor refused the oracle's legal duplicate spans lines; recall's CR guard was untested.
  - Rounds 3–5: FIX FIRST, each on the hidden-name counter, whose declaration heuristics kept being bypassed.
    - The loop detector flagged code-review→engineering rework ×3.
    - The approach was changed in round 3: the declaration regex was dropped, and every line from the method's first line through the hit is checked.
    - Round 4: Java-only line ends.
    - Round 5: LF-only line numbering, as the engine counts lines.
  - Round 6: **SHIP**. Every reproducer from all rounds counts under a real engine scan, every clean control counts 0, and both mutants are killed.
- **Security.**
  - Round 1: FIX. TJ15(a): the escape counter read only files that had a point. TJ15(b): a format character in a method name.
  - Round 2: FIX (MINOR). The TJ15(b) annotation variant.
  - That is the project norm's limit of two rounds. The item was closed in rounds 3–5 and confirmed by code-review rounds 4–6.
- **Adversarial.**
  - Round 1: FIX. The recall hierarchy grouped by role, not role and facet, plus five gaps.
  - Round 2: FIX. The keys-file BOM and indented comment, a huge line number, the key order, and the crosscheck forms.
  - Round 3: FIX. The annotation-argument bypass, and `languages: 5`.
  - All fixed and confirmed by the code-review rechecks.
- **QA.** UNCERTAIN once, because the subject changed mid-run while the round-5 fix landed. Then **VERIFIED** on the frozen bytes, with hashes stable from start to end.
- **Recorded per C70 (Q26):** the proof line carries code-review=SHIP and qa=VERIFIED, and states the security and adversarial outcomes in its result text.

### Limits carried forward (main agent)

1. `tests/tools/test_feed.py:328-329` still says Java's line ends are CR, LF and CRLF. feed now splits on LF only, as the engine does (code review round 6, MINOR). It is a comment only, left unchanged to keep the verified bytes.
2. A file with a NUL in a comment plus a hidden-name method makes the engine report `PartialParsing` and emit 0 points for the whole file (code review round 6). The loss is engine-side, so feed has nothing to count. Whether feed should count `PartialParsing` files is open.
3. The recall and floor numbers cover the eight seed entries only. They say nothing yet about either corpus's coverage (C55).
