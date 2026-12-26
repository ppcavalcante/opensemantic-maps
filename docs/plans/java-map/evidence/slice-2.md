# Slice 2: the oracle on fixture corpora, and remoting's sources-only shape shares

## Engineering

sf-implement built this between 2026-09-30 and 2026-10-01, on base commit d323ab9. The run stalled once and was resumed after T8's red; nothing was lost. The red and green line for each row is in [tdd-slice-2.md](tdd-slice-2.md).

### What was built

- **`tools/oracle/java/JavaMap.java`, oracle mode** (03 "`oracle` mode"). It runs `javac` as a `JavacTask`, with exactly the C16 option list. It prints the 4-column contract, with `#file`, the eight `#count` categories and one `#jdk` line, and it writes the spans and shapes files as `OUT.tmp`, renamed once both are complete.
  - C17 JDK origin: the outermost class file must have been read from the pinned JDK's `ct.sym` (measured: `--release 27` reads every JDK class as `jar:file://…/lib/ct.sym!/…/<module>/…sig`), and its module must be one C3 admits.
  - C13 public heir.
  - C32 forms: annotation uses are `ref` sites.
  - Checks, in this order: the fingerprint (exit 4), the file list (exit 2, or 1 when it is unreadable), then the classpath (exit 1, C46 and M1).
  - The option list is C16's plus `-Xmaxerrs 2147483647` (C62, the user's decision after the code review).
  - `--print-options`.
- **`tools/oracle/java/fsb-security-keys.txt`**: the 144 BugPattern types of find-sec-bugs 1.14.0 (tag `version-1.14.0`, commit `ba1fa607…`), all in category SECURITY. The 24 keys of probe-2 §5 are all among them, so the union is those 144.
- **`tools/corpus.py`** (C52).
  - `langs` must be a non-empty list drawn from `go`, `python` and `java`. Anything else goes through `bad("langs", …)`.
  - `files` takes `.py` or `.java` from the corpus's one python-or-java lang. Otherwise it exits 2 naming the corpus.
  - The Python error text is unchanged.
- **`corpus.yaml`**: the remoting entry, and Stapler's four `paths`.
- **Fixture corpora under `tests/java/oracle/`**: `basic` (with hand-written `expected.tsv` and `expected.shapes`), `errors` (`expected.tsv`), `tj1` (canary sources: a processor and an auto-start plugin), `tj4` (module-info; a corpus `com.sun.net.httpserver.HttpServer`; a corpus `javax.annotation.Nonnull` and its clean user; the source of a jar's `java/util/Canary.java`; and `jarclasses/javax/annotation/CheckForNull.java`, compiled into that jar at test time), `tj7` (`expected.tsv`), `tj8` (a committed symlink to `../../outside/Secret.java`) and `spans` (`expected.spans`).
- **Tests**:
  - `tests/tools/test_java_map.py`: T7–T14, T36b, T37 and T45.
  - `tests/tools/test_corpus.py`: T32.

### The C40 shape vocabulary

`SHAPES` in `JavaMap.java`, printed as the shapes file's first line, holds 18 classes:
- `static-call`, `static-import-call`, `receiver-call`, `subtype-receiver-call`, `project-receiver-call`, `chain-call`, `holder-call`, `var-receiver-call`, `this-call`;
- `new`, `anonymous-new`, `ctor-chain`;
- `method-ref`, `ctor-ref`;
- `static-field-ref`, `instance-field-ref`, `field-write`;
- `annotation`.

A call is classed by its receiver, with the first matching rule winning:
1. A type name gives `static-call`.
2. No receiver gives `static-import-call` for a static method, and `this-call` otherwise. `this.` and `super.` also give `this-call`.
3. A call result gives `chain-call`.
4. A JDK field gives `holder-call`.
5. A local or parameter with no written type (`var`, or an implicitly typed lambda parameter) gives `var-receiver-call`.
6. Otherwise the receiver's static type decides: the id's own type gives `receiver-call`, a JDK subtype `subtype-receiver-call`, and a project type `project-receiver-call`.

`tests/java/oracle/basic/expected.shapes` pins at least one site of each of the 18 classes (`cut -f2 | sort -u` gives 18). Slice 4 may split a class (04-slices, slice 4 Changes).

### Witness (2): the sources-only oracle on remoting

Run as 04-slices "Witness commands", Slice 2 block (2), under bash, after `tools/fetch-corpus.sh remoting` (it cloned and verified `a37faa30…`):
- `corpus.py files remoting` listed 187 files, the same number probe-2 counted. The refused file is empty.
- The oracle printed `exit=0`.
- `grep -c '^#jdk'` printed `1`.
- `head -1` of the shapes file printed `#shapes	static-call,static-import-call,receiver-call,subtype-receiver-call,project-receiver-call,chain-call,holder-call,var-receiver-call,this-call,new,anonymous-new,ctor-chain,method-ref,ctor-ref,static-field-ref,instance-field-ref,field-write,annotation`.

What the run found, from `scan-results/java-map/remoting.src.{tsv,shapes,spans}`:
- **137 of the 187 files are error files.** Only 50 files have a `#file` line.
  - A plain `javac` over the same files, with the same options plus `-Xmaxerrs 100000 -XDrawDiagnostics`, reports 309 errors in exactly those 137 files. 300 of the errors are `doesnt.exist`, 8 are `method.does.not.override.superclass` and 1 is `cant.resolve.location`.
  - The oracle's error-file set equals javac's uncapped set (compared by base name; the only repeated base name, `package-info.java`, is in neither set). That comparison was made before C62; since C62 the oracle receives every error, so the sets agree by construction. The rerun after the review fixes gave the same counts, shares and spans as below.
- **Sites: 524** (397 `call`, 127 `ref`), with 176 distinct ids. Counted without a site: 11 `array-member` and 1 `constant`.
  - Probe-2's run (a) printed 5,070 sites, because it printed the sites of error files too. The sources-only sample here is 50 of 187 files.
- **Spans: 96**, as probe-2 §5's count of `@SuppressFBWarnings` in remoting. 46 of them carry a key listed in the keys file (39 `member`, 7 `type`), as probe-2 §5 found 46. The 25 other distinct keys found are SpotBugs non-security patterns (`DM_DEFAULT_ENCODING`, `SE_BAD_FIELD`, …). `other` is 0 on every row.

**Per-class shares.** These cover 529 shape lines over the 50 clean files. The shapes file keeps one line per (id, class, file, line), so it has 529 lines where the TSV has 524 sites.

| class | lines | share |
|---|---|---|
| receiver-call | 215 | 40.6% |
| annotation | 92 | 17.4% |
| static-call | 49 | 9.3% |
| new | 39 | 7.4% |
| static-field-ref | 35 | 6.6% |
| subtype-receiver-call | 24 | 4.5% |
| project-receiver-call | 22 | 4.2% |
| this-call | 21 | 4.0% |
| chain-call | 16 | 3.0% |
| ctor-chain | 7 | 1.3% |
| holder-call | 6 | 1.1% |
| anonymous-new | 3 | 0.6% |
| static-import-call, var-receiver-call, method-ref, ctor-ref, instance-field-ref, field-write | 0 | 0.0% |

This is an early signal only (04-slices, slice 2 Temporary behavior), and a weaker one than 03 Least confident 6 expected. That item assumed sources-only resolution differs from the with-jars run by 0.16% of sites (probe-2 §3.1). That holds for the ids of the sites resolved. But the error-file rule (C9) keeps only 27% of the files, the ones with no third-party import, so the shares above describe a biased subset. `annotation` is 17.4% of it, mostly `@Override`/`@Deprecated`/`@SuppressWarnings`-style JDK annotations. It should be reported apart in slice 4, as that slice already plans. The go/no-go needs slice 3's with-jars runs.

### Invariant disposition (C61 (6))

- invariant: JDK element origin — existing check: tests/tools/test_java_map.py: test_T11_a_corpus_or_jar_class_posing_as_the_jdk_is_no_jdk_element

### Deviations from the contracts, and judgement calls

1. **javac's 100-error cap (resolved by C62).** The ToolProvider API passes at most `-Xmaxerrs` errors to the diagnostic listener (default 100; measured: 150 erroneous files gave 100 diagnostics).
   - The first build kept C16's exact list and, past the cap, also took as an error file any file with an erroneous tree. The code review showed that this does not fail closed: a file whose only error leaves no erroneous tree (an `@Override` that overrides nothing) was printed as clean.
   - The user decided C62: the option list gains `-Xmaxerrs 2147483647`, which loads no code. The fallback is gone, and an error file is exactly a file with a javac error.
   - T9 tests the reviewer's reproducer (100 `import org.missing.M<i>;` files plus `q/Ov.java`), and asserts the 14-option `--print-options` output.
2. **Error files** get no `#file` line, as with Python's `unchecked`. They get one `#count error-file` line at the line of their first error, and nothing else: no site and no other count.
3. **`erroneous-supertype` sites are counted and not printed**, since their ids can be wrong (probe-2 §3.1). `unresolved` is counted in clean files only (T9's `Base.of().make().run()`, where `make()` returns a missing type).
4. **File-list refusals (exit 2)** cover more than a symlink out of the root. A line is refused when it is:
   - empty, `#`-leading, or holding a control, a line or paragraph separator, or a format character such as U+202E (`Character.getType`; the security review's hardening note, matching corpus.py's `isprintable()`);
   - not `.java`;
   - absolute, non-normalised or `..`-leading;
   - a duplicate;
   - a link (checked with `NOFOLLOW_LINKS`, even when it points inside the root);
   - not a regular file inside the root's real path.

   An empty list also exits 2; 03 names no code for it. The message names only the line number, and never the path (T13: the path appears in no output).
5. **A site is `unicode-escape` when any of its lines holds an escape**, meaning the whole physical lines from the site tree's first line to its last. Otherwise the TJ7 line (`// \u000a Runtime.getRuntime().exec(x);`) would not count, because the escape sits before the call's span. A multi-line tree can over-report, which TJ15 accepts. The escape rule is JLS 3.3: an odd run of backslashes before `u`.
6. **JDK origin** accepts a class file whose URI starts with `jar:<the pinned ct.sym>!/` (measured), or with `jrt:/` (the running image, never seen under `--release 27`).
7. **Spans are written from the parse for every listed compiled file, error files included.**
   - The annotation is matched by its written simple name `SuppressFBWarnings`, since a sources-only run cannot resolve its type.
   - Only `value` (or the single unnamed argument) is read. A non-literal value counts in `other`.
   - Keys are de-duplicated in source order.
   - Rows are sorted by file, then numerically by start and end. C51 names no order.
8. **The positive controls of T10.** On JDK 27 a plain `javac -cp canary.jar X.java` starts the auto-start plugin but not the processor, because implicit annotation processing is off by default since JDK 23. `javac -proc:full -cp canary.jar` fires both, so T10 runs both controls. T10's red shows that `-processorpath <empty dir>` is what keeps the auto-start plugin out, even with `-proc:none`.
9. **`--print-options`** creates a fresh empty directory, prints it and deletes it. The two printed directory paths are absolute, and they no longer exist after the run.
10. **`corpus.py` `load` now refuses a missing `langs`**, which before defaulted to `[]`. C52 requires a non-empty list, and every entry in `corpus.yaml` has one.
11. **T36b has no production caller in this slice.** It tests the caller form the slice-2 witness uses (`env -i` allowlist and an empty launcher `--class-path`). `regress-java`'s caller is T36c (slice 6).
12. **`SourcePositions.getStartPosition(CompilationUnitTree, Tree)` is deprecated for removal in JDK 27**, so the one-argument form is used. The source launcher's warnings would otherwise fill stderr.
13. **Stapler's new `paths` were not run here.** Stapler is not fetched in this slice.
14. **Side files after stdout (C48).** `main` writes, flushes and checks stdout, and only then renames `OUT.tmp` into place. Every failure deletes the `.tmp` files. T14 observes this with a stdout pipe whose reader is gone: the run exits 1 and leaves no side file. If the second rename fails after the first, a spans file can remain beside an exit 1; the caller deletes old side files before each run (03 `regress-java`).
15. **The fixture trees of tj1, tj4 and tj8 are named `tree/`, not `corpus/`.** `.gitignore`'s unanchored `corpus/` would hide them; `git add --dry-run tests/java` lists every fixture file (29 when fixed, 33 after fixes 3 and 5), the tj8 symlink included.
16. **`#count` rows are one per use, and sites one per (id, form, file, line).** Two `arr.length` on one line are two `array-member` rows (T7), and two escaped sites on one line are two `unicode-escape` rows (T12). Stdout is sorted once at the end.

### Checks run

- Single test classes after each green, with `JAVA_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_java_map.<Class>` and `tests.tools.test_corpus` (tdd-slice-2.md). All oracle classes were then run together: 10 tests, OK, 41.1 s.
- `make java-test`, under `set -o pipefail` and `timeout 1800`, at load averages of 11–46:
  - it printed `exit=0` in 95 s;
  - `Ran 24 tests … OK`, then `Ran 49 tests … OK (skipped=1)` (the darwin APFS skip in test_corpus);
  - 0 `test_T` lines read skipped, FAIL or ERROR;
  - `... ok` lines: T1–T14, T19–T22, T32, T36a, T36b, T37, T42 and T45.
- Witness (2), as above.
- `make check`, under `set -o pipefail` and `timeout 3000`, at load averages of 11–50: `exit=0`. `unit` ran 229 tests, `OK (skipped=113)`, in 108.6 s, Java modules included. `test-rules.sh` printed `passed=70 failed=0 no-fixture=0`.
- After `make check`, only two header comments changed (the `JavaMap.java` usage block and the `test_java_map.py` docstring). `make java-test` was rerun on those final bytes: `exit=0`, two `OK` lines (24 tests, then 49 with `skipped=1`), 0 skipped/FAIL/ERROR `test_T` lines, and the same `... ok` rows.
- Typechecking: javac compiles `JavaMap.java` on every source-launcher run, so each run above is its typecheck. The Python code has no typechecker.
- After the review fixes, on the final bytes: `make java-test` under `set -o pipefail` and `timeout 1800`, at a load average of about 61. It printed `exit=0`; `Ran 24 tests … OK`, then `Ran 49 tests … OK (skipped=1)`; 0 skipped/FAIL/ERROR `test_T` lines; `... ok` for T1–T14, T19–T22, T32, T36a, T36b, T37, T42 and T45. Witness (2) was rerun: `exit=0`, `#jdk` count 1, the same `#shapes` line, and the same counts and shares as above. `make check` was not rerun after the fixes.
- Not run: the regress diff (witness (3)), which the main agent runs.

## Direct witness (main agent)

04-slices.md "Witness commands", Slice 2, run from the repository root:
- (1) `make java-test` (after the review fixes) → exit 0; two `OK` lines (`OK`, `OK (skipped=1)`); 0 `test_T` lines skipped/FAIL/ERROR; 24 rows ok, including T7–T14, T32, T36b, T37, T45.
- (2) sources-only oracle on remoting (C41 environment, C21 limits) → exit 0; `grep -c '^#jdk'` → 1; `#shapes` line present (18 classes); shares as in the Engineering section.
- (3) regress diff against `regress-before.txt` (run before the review fixes; `tools/corpus.py` unchanged by them) → `exit=0` ×2, 36 `TOTAL` lines, `diff` empty.
- (4) `grep -c '^- invariant: .* — existing check: '` → 1.
- Also: `make check` on the final bytes → exit 0, `passed=70 failed=0 no-fixture=0`; `git add --dry-run tests/java` → 33 entries.

## Reviews and verdicts (main agent)

- Code review round 1: FIX FIRST — 1 BLOCKER (tj1/tj4/tj8 fixtures under `corpus/`, ignored by `.gitignore:3`), 2 MAJOR (javac's 100-error cap let error files through; T11 could not fail under a by-name origin), 2 MINOR (side files renamed before stdout; `#count` rows merged per line). Security review: CLEAR, one hardening note (U+2028/U+2029/format characters in list lines).
- The user decided finding 2 as C62 (04-slices.md): `-Xmaxerrs 2147483647` in the fixed option list.
- All six fixed ("Review fixes" in tdd-slice-2.md). Code review round 2: SHIP — each fix's test fails under a mutant restoring the old behaviour.
- QA (sf-verification): VERIFIED — `make java-test` rerun; `--print-options` shows the C62 list; pip and borg `corpus.py files` byte-identical to base; remoting TSV 724 lines all 4-column; shares recomputed equal.
