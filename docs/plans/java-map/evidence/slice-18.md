# Slice 18: classified — incubator and the rest

Base commit `7cfdd5b`. sf-implement classified this on 2026-10-07. Nothing here is committed; the main agent commits after review.

**Status:** the implementer's witness passed every block on map `15027f38…` (SHA-256; see Hashes and "Witness results") (label review round 1 then changed two exclusion reasons, giving the final map `217fce41…`; the generated files are byte-identical, so this run carries over; see "Direct witness (main agent)"). All 1,305 ids of the slice's four packages are decided (31 mapped, 1,274 excluded), and the whole map shows `unreviewed 0` (`coverage/java-coverage.json: 50240 symbols — mapped 1726, excluded 48514, unreviewed 0 (100.0% reviewed); packages done 277/277`). `RULE_TEST_SECONDS=300 make check` printed `passed=92 failed=0` with no `timed out`. `make regress-java` gave recall 0.9838 on remoting and 0.9750 on Stapler, with precision 100.0% on both, in 908.07 s. The Go/Python regress diff is empty.

The first `make generate` exposed a generator defect: `poi-sink/08.java` failed its rule test (see "The C96 fix"). The user agreed to fix it as a C75 fix (row C96). The guard is in `build/lang/java.py`, with test T51 in `tests/tools/test_lang_java.py` (Deviations 1). Every figure below is measured on the final bytes unless it is labelled with an earlier map's or generate's hash.

## The C96 fix

- **Observed** on the first generate (map `149eba0c…`, whose generated files equal those of `15027f38…` before the fix, `snap-g1.sha`): `/usr/bin/time -p "$OG" scan --test --timeout 0 --config rules/java/poi-sink.yaml tests/java/generated/poi-sink/08.java` exited 2 after 111.11 s with `Found rule id mismatch - file=tests/java/generated/poi-sink/08.java 'ruleid' annotation with no YAML rule=` (an empty list).
- **What the message means** (read in `../opengrep/src/osemgrep/cli_test/Test_subcommand.ml`, lines 853–895): the file's annotated ids must equal the ids that matched. The printed list is the annotated ids with no match, so an empty list means a rule matched with no annotation.
  - That rule was `poi-java-sink-reflection--jdk-incubator-foreign-VaList-ofAddress`, at line 1124, `Object r = VaList::ofAddress;`.
  - That line is the method-reference case of the `jdk.incubator.foreign.CLinker.VaList.ofAddress` fixture, whose file imports `jdk.incubator.foreign.CLinker.VaList`.
- **Mechanism, by experiment** (`scan-results/probe-18/dbg/`, `dbg2/`, git-ignored). A matrix of five import patterns against five one-import files (`dbg2/g.yaml`, `F0`–`F4.java`):
  - The top-level type's single-type pattern `import jdk.incubator.foreign.VaList;` also matches a file importing `jdk.incubator.foreign.CLinker.VaList`.
  - Its on-demand pattern `import jdk.incubator.foreign.*;` also matches a file importing `jdk.incubator.foreign.CLinker.*`.
  - The nested type's patterns (`import ….CLinker.VaList;`, `import ….CLinker.*;`) match only their own imports.
  - So the engine reads a nested type's import as it reads a subpackage's (ENGINE-NOTES §9), and the method-reference branch then compares raw text (`^VaList::ofAddress$`).
  - The static-call branch resolves through the import and stayed silent (`dbg/A2.java`).
  - The slice-15/16 twin guard covered parent and subpackage twins only.
- **Fix:** `nested_twins(idx, t)` and its converse `nested_parents(idx, t)` in `build/lang/java.py`.
  - `nested_twins` lists the types of t's package whose in-package name ends in t's (`CLinker.VaList` for `VaList`); `[]` for `java.lang`.
  - Both are added to the twin and parent-twin lists that `_not_shadowed` and `_guarded_unshadowed` already use, so a nested twin is guarded as a subpackage twin is (38 lines added and 3 removed).
  - Under t's single-type import, the twin's single-type import is excluded; under t's on-demand import, every twin import is excluded. Under the nested type's on-demand import, the top-level type's single-type import is excluded.
  - The change can only add `pattern-not-inside` guards. Where a type has a twin, its guarded branch is split into one branch per import guard, as T50 already does.
- **Scope:** in the whole map the only same-package pair with one simple name that shares a mapped member is `CLinker.VaList` (release 17) and `VaList` (release 18), member `ofAddress` (script over the surface and the map). No real file can compile against both.

### What the fix changed in the generated files

`make generate` after the fix (exit 0 in 347.08 s; `maps/java.yaml: 1984 rules in 8 role files; 22 fixture files`) changed one generated file against the pre-fix generate (`rules-prefix/`, `snap-g1.sha`): `rules/java/poi-sink.yaml`.

- Every fixture file, `coverage/java-coverage.json` and the other seven role files are byte-identical to the pre-fix generate.
- T26: `git diff --exit-code HEAD -- rules/go rules/go-ext-* rules/python tests/go tests/go-ext-* tests/python coverage/go-* coverage/python-*` exited 0.
- The `poi-sink.yaml` diff (`rule-diff.txt`, 81 lines) touches exactly three rules:
  - `poi-java-sink-reflection--jdk-incubator-foreign-CLinker-VaList-ofAddress`: one `pattern-not-inside: import jdk.incubator.foreign.VaList;` under its `import jdk.incubator.foreign.CLinker.*;` branch;
  - `…-CLinker-VaList-ofAddressRestricted`: the same;
  - `…-jdk-incubator-foreign-VaList-ofAddress`: `pattern-not-inside: import jdk.incubator.foreign.CLinker.VaList;` under its single-type branch, and both `import jdk.incubator.foreign.CLinker.VaList;` and `import jdk.incubator.foreign.CLinker.*;` under its on-demand branch.
  - In each rule, the guarded simple-name branch's `pattern-either` of the two import guards became one branch per guard.
- No new distinct pattern, metavariable regex or rule id was added, and none was removed; 5 `pattern-not-inside` lines were added, and splitting each rule's combined guard into one branch per import guard copies 3 existing `- pattern: $R` lines and their metavariable-regex blocks. The diff has no `<` line that is not a `pattern-inside`/import/`...` line of the old combined guard (grep of `rule-diff.txt`).

## Files

- `maps/java.yaml`: 31 entries and 38 exclusions for slice 18's four packages, seven comment lines (two in the header, five package separators); `git diff --numstat maps/java.yaml` prints `76 0` (only additions). No C57 seed entry is in these packages.
- `build/lang/java.py` (C96): `nested_twins`, `nested_parents` and their use in `_not_shadowed` and `_guarded_unshadowed` (`git diff --numstat`: `38 3`).
- `tests/tools/test_lang_java.py` (C96): class `NestedTwins` with the two T51 tests (`57 0`).
- Generated by `make generate` (T26 diff exit 0 after each):
  - `rules/java/poi-sink.yaml` and `poi-source.yaml` changed against `7cfdd5b`; the other six role files are byte-identical;
  - `tests/java/generated/poi-sink/01.java`–`10.java` and `poi-source/01.java`–`03.java` changed; the other nine fixture files are byte-identical;
  - `coverage/java-coverage.json`.
- `docs/plans/java-map/04-slices.md`: rows C95 and C96 only, both written by the coordinator in the working tree; this slice did not edit the file (`git diff --numstat`: `2 0`).
- `docs/plans/java-map/evidence/slice-18.md` (this file).
- No tool code changed: `git diff --quiet HEAD -- tools Makefile` exits 0, and under `tests/tools` only `test_lang_java.py` changed. `FIXTURE_BUDGET` stays 20,000,000. The probe files are in `scan-results/probe-18/` (git-ignored): `Q.java`, `Q17.java`, `Q18.java`, `J.java`, `M.java`, `M2.java`, `P1.java`, `C.java`, `shadow/U.java` (with same-package `shadow/LibraryLookup.java` and `shadow/MemoryAddress.java`), and `dbg/` and `dbg2/` (the C96 experiments). The runner is `run.sh` (slice 17's).

## Counts

From `coverage/java-coverage.json` (`counts.py`):

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| jdk.incubator.vector | 755 | 0 | 755 |
| jdk.incubator.foreign | 515 | 31 | 484 |
| jdk.incubator.concurrent | 33 | 0 | 33 |
| jdk | 2 | 0 | 2 |
| **total** | **1,305** | **31** | **1,274** |

- The 31 entries carry 33 labels: 29 have one label, 2 have two (`MemorySegment.mapFile`, `mapFromPath`). By label: sink 31 (reflection 24, code-eval 5, file-write 2), source 2 (file-read 2). All 31 are methods. 8 are `via: [typed]`.
- The 38 exclusions are 14 exact ids and 24 globs: one package-wide glob each for `jdk.incubator.vector` (755 ids) and `jdk.incubator.concurrent` (33), and 22 per-type globs in `jdk.incubator.foreign` (`T*`, `T.*` beside an exact type id, `CLinker.C_*`, `CLinker.TypeKind*`, `CLinker.VaList*` and `CLinker.[a-z]*` for CLinker's remaining members). No foreign glob is package-wide, so none shadows another (`MemoryLayout.*` and `MemoryLayouts*` are separate: `.` sorts before `s`, and `MemoryLayout.*` does not match `MemoryLayouts`).
- The decisions were written as a scratch spec (`spec18.py`) and checked by `check18.py` (slice 17's checker for slice 18): `ids 1305 mapped 31 excluded 1274`, `BAD 0`; no exclusion unused or duplicated, no exact exclusion also an entry, no enum entry (the enums `CLinker.TypeKind` and `VectorShape` are excluded with their constants, C69), no `seed` in a note, no mapped override with other labels. `validate.py`: `maps/java.yaml: ok (0 errors)`.
- Each glob's ids were listed by owner type with every member (`globlist.py`, `globs.txt`) and read against its reason. The read changed six reasons before the merge: the layouts' shared reason (it listed element count and member structure for every layout; now one reason per layout glob), `FunctionDescriptor*` (factories, string form), `MemoryAddress.*` (`rebase` described from the jdk-15-ga source rather than as "onto a segment that holds it"), `SegmentAllocator*` (the native and implicit allocators), the concurrency reason (`handleComplete`, jdk-20-ga's default factory) and the vector reason (lane access, identity, `Float16.valueOf` parsing).
- Slice 5 limit 2: one slice-18 member entry has a mapped parent, `CLinker.lookup` (parent `SymbolLookup.lookup`, the same label); it has one candidate parent.
- Citations: `check18.py` resolves every `… go.yaml L<n>`/`python.yaml L<n>` in the slice's map text by script: `citations 19 bad 0`.
- The whole map: `coverage/java-coverage.json: 50240 symbols — mapped 1726, excluded 48514, unreviewed 0 (100.0% reviewed); packages done 277/277` (slice 17's 1,695 plus 31; 47,240 plus 1,274; 273 plus 4 packages).

### Sources read

- `jdk.incubator.vector`: the pinned JDK's `lib/src.zip` (56 files), and `java.base`'s `jdk/internal/vm/vector/VectorSupport.java` and `jdk/internal/loader/BootLoader.java`.
- `jdk.incubator.foreign` and `jdk.incubator.concurrent` are not in the pinned JDK 27 (`java --list-modules` lists only `jdk.incubator.vector@27`; `src.zip` holds no other incubator module). Their releases were found with `javac --release N -Xprint` of the pinned JDK: `jdk.incubator.foreign` in 14–18 (13 and 19: `module not found`), `jdk.incubator.concurrent` in 19–20 (18 and 21: `module not found`; `-Xprint` of `StructuredTaskScope` itself crashes javac with a `ClassCastException` in 19 and 20), `jdk.Exported` in 8 only (9: `Could not find class file`).
- Their sources were fetched from `github.com/openjdk/jdk` at the tags `jdk-14-ga` … `jdk-20-ga` (the public package of each release; 84 files), with `jdk/internal/foreign/LibrariesHelper.java` (16) and `MappedMemorySegmentImpl.java` (16, 17, 18), `java/lang/foreign/Linker.java` and `SymbolLookup.java` (19), `jdk/incubator/vector/ByteVector.java` (18), and jdk8u's `langtools/.../jdk/Exported.java`. SHA-256 of every file a claim cites is under Hashes; all 92 hashes are in `gh-sha256.txt` in the scratchpad.

## Each rule-test file's time (C83, C92)

- **On the final bytes** (the generate after the C96 fix, which the witness's `make generate` reproduced byte for byte: `shasum -a 256 -c` of `snap-g2.sha`, the map line aside). Measured with the command the dispatcher gave (`time-files.sh`, slice 17's): `OG` comes from `tools/_common.sh`'s `resolve_engine` (`<home>/Projects/opengrep/bin/opengrep`). The run was alone, from 17:55 to 18:17 on 2026-10-07; by `uptime`, load averages were 12.76, 6.55, 3.81 at the start (`make generate` had just ended) and 3.23, 4.55, 4.78 at the end (`times-g2.txt`):

  | file | real (s) | tests |
  |---|---:|---:|
  | `poi-config/01.java` | 7.11 | 101/101 passed |
  | `poi-config/02.java` | 1.34 | 3/3 passed |
  | `poi-crypto/01.java` | 27.48 | 182/182 passed |
  | `poi-crypto/02.java` | 3.39 | 2/2 passed |
  | `poi-entrypoint/01.java` | 3.84 | 76/76 passed |
  | `poi-entrypoint/02.java` | 1.45 | 3/3 passed |
  | `poi-guard/01.java` | 5.71 | 58/58 passed |
  | `poi-propagator/01.java` | 1.30 | 36/36 passed |
  | `poi-sanitizer/01.java` | 11.90 | 103/103 passed |
  | `poi-sink/01.java` | 117.66 | 117/117 passed |
  | `poi-sink/02.java` | 137.19 | 118/118 passed |
  | `poi-sink/03.java` | 100.38 | 117/117 passed |
  | `poi-sink/04.java` | 110.97 | 117/117 passed |
  | `poi-sink/05.java` | 96.64 | 117/117 passed |
  | `poi-sink/06.java` | 79.29 | 118/118 passed |
  | `poi-sink/07.java` | 123.54 | 121/121 passed |
  | `poi-sink/08.java` | 117.89 | 119/119 passed |
  | `poi-sink/09.java` | 138.60 | 105/105 passed |
  | `poi-sink/10.java` | 25.13 | 3/3 passed |
  | `poi-source/01.java` | 94.25 | 223/223 passed |
  | `poi-source/02.java` | 68.03 | 151/151 passed |
  | `poi-source/03.java` | 9.73 | 2/2 passed |

  The slowest is `poi-sink/09.java` at 138.60 s: 69% of C92's 200 s and 46% of C83's 300 s. So `FIXTURE_BUDGET` stays 20,000,000.
- **Before the fix**, on the pre-fix generate (map `149eba0c…`): the same command, 15:59–16:19 (load averages 4.36, 3.88, 5.34 at the start and 1.67, 1.93, 2.80 at the end; `times-g1.txt`).
  - Every file passed except `poi-sink/08.java`: 111.85 s, rule-id mismatch (C96), and 111.11 s when rerun alone.
  - The slowest passing file was `poi-sink/09.java`, 133.12 s.
  - The fixture files are byte-identical between the two generates. Only `poi-sink.yaml` changed (C96), and the per-file differences follow the load: the largest is +8.70 s on `poi-crypto/01.java`, whose rule file did not change.
- **Rule files** (`wc -l`): sink 169,701 lines on the pre-fix generate, 169,734 on the final bytes (slice 17: 166,911); source 89,326 (89,248). The other six are unchanged. `maps/java.yaml: 1984 rules in 8 role files; 22 fixture files` (slice 17's 1,951 plus 33, one rule per label).

## Witness results

Run as 04-slices.md "The classification witness used by slices 8–18", with `N=18`, from the repository root under bash, with `PY=.venv/bin/python` and `/usr/local/go/bin` on `PATH` (`witness.sh`: slice 17's, with `N=18` and `uptime` added at the start, around the regress and at the end; the `/tmp/jm-*` files went to the scratchpad). It ran from 18:49 to 20:17 on 2026-10-07, on map `15027f38…` (label review round 1 then changed two exclusion reasons, giving the final map `217fce41…`; the generated files are byte-identical, so this run carries over; see "Direct witness (main agent)"), with `build/lang/java.py` at `05d8a146…`, `tests/tools/test_lang_java.py` at `1abff95a…` and `tests/tools/test_generate_java.py` at `031a30c8…`. Those hashes were recorded before the run (`witness-inputs.sha`), and `shasum -a 256 -c` found them unchanged after it. Its `make generate` reproduced every generated file of the post-fix generate (`snap-g2.sha`). The script exited 0 (`witness-out.txt`).

**(1) Coverage.** The package list is the four packages above. The unreviewed count printed `0`; `coverage.py` exited 0 for each package; mapped plus excluded printed `1305`, which equals the tsv's sum.

**(2) `make generate && RULE_TEST_SECONDS=300 make check`.**
- `exit=0`, in 4,028 s for generate and check together.
- `grep -c 'failed=0'` printed 1 (`--- passed=92 failed=0 no-fixture=0 ---`), and `grep -c 'timed out'` printed 0.
- Unit tests: `Ran 329 tests in 1981.671s`, `OK (skipped=113)` (slice 17's 327 plus T51's two).
- Twenty-two `ok java/` lines.

**(3) `make regress-java`, timed.**
- `exit=0`; `grep -c TOTAL` printed 2; `grep -c 'error-file=[1-9]'` printed 0.
- found/sites: `0.9838` (remoting) and `0.9750` (Stapler).
- `real 908.07`, 75.7% of C75's 1,200 s.
- `uptime` before: `19:58 … load averages: 3.41 3.53 3.73`; after: `20:13 … load averages: 6.11 10.63 9.21`.

**(4) The Go/Python regress diff (C59).** `grep -c 'exit=0'` printed 2. `grep -c TOTAL` printed 36, as the baseline does. `diff regress-before.txt now` printed nothing (`diff-exit=0`). `uptime` at the end: `20:16 … load averages: 9.56 9.50 8.96`.

**(5) Evidence.** Each of the three headings appears once. The source-sink functions on both corpora number 11 (remoting 10, Stapler 1). There are eleven `- read:` lines and two `- recall:` lines (checked with the witness's `grep -c` commands on this file).

## Recall, floor and regress time (C75)

- recall: remoting found/sites 729/741 = 0.9838; precision 741 points, over-match 0 = 100.0%; floor fsb-reviewed lines covered 34/39 (87%), fsb-reviewed types covered 3/7 (43%), fsb spans with no listed key 50
- recall: stapler found/sites 234/240 = 0.9750; precision 234 points, over-match 0 = 100.0%; floor fsb-reviewed lines covered 10/25 (40%), fsb-reviewed types covered 0/2 (0%), fsb spans with no listed key 29

- **Regress wall time:** 908.07 s (`/usr/bin/time -p`, right after `make check`). The load rose during the run (`uptime` 3.41 before, 6.11 / 10.63 / 9.21 after). Slice 17's last run took 1,092.99 s (map `ba92a5d9…`). The C75 bound is 1,200 s.
- **`make check` time:** 4,028 s with `make generate` before it.
- **C75:** recall is above 0.900 on both corpora and the time is under 1,200 s, so there is no C75 entry for recall or time. The C96 fix is a C75 fix of a failing fixture (Deviations 1).
- **Slice-18 sites and points:** none. Neither corpus uses a slice-18 package: `grep -rnE 'jdk\.incubator|jdk\.Exported'` over `corpus/remoting` (`a37faa30`) and `corpus/stapler` (`794e4799`), `*.java`, prints nothing. Stapler's `@Exported` is `org.kohsuke.stapler.export.Exported`.
  - A `diff` of this run's output against the slice-17 implementer's run (`s17/jm-regress-java.txt`, map `3cb05341…`), ignoring the `time` lines, shows 116 added rows and none removed or changed. Every added row has 0 sites and 0 points (`regress-vs-s17.txt`).
  - 66 of the added rows are this slice's 33 labels on each corpus. The other 50 are slice 17's 25 label-review labels on each corpus, which postdate that run.
  - The TOTAL lines, the floor lines, the functions with points (remoting 322, Stapler 142) and the `source-sink` blocks are identical.
  - `scan-results/remoting.poi.jsonl` and `stapler.poi.jsonl` hold no slice-18 record: `grep -c 'jdk-incubator'` prints 0 for each.

### The effectful-primitive search

Before any package was excluded, the slice's sources (the pinned `jdk.incubator.vector`; the fetched `jdk.incubator.foreign` 14–18 and `jdk.incubator.concurrent` 19–20) were grepped for the effectful primitives (`grep-prim.sh`, `prim.txt`) and every hit read:

- **Native library loading** (`System.load`/`loadLibrary`, `LibraryLookup`, `SymbolLookup`, `libraryLookup`, `loaderLookup`, `systemLookup`): `LibraryLookup.ofPath`/`ofLibrary` (16) load a library (mapped, call 1); the lookups (mapped, call 2); the gates (excluded, call 3; on first use, `jdk.internal.foreign.SystemLookup`'s class initializer loads the JDK's own `syslookup` library (`msvcrt.dll` and `WinFallbackLookup` on Windows) once per JVM, its name fixed and steered by no call argument (jdk-17-ga `SystemLookup.java` lines 48, 54–55, 66, 71, 106, fetched by label review round 1, SHA-256 `48c46eef52286cc2…`), excluded as call 11 and slice-16.md Limits 11); `jdk.incubator.vector`'s `VectorMathLibrary` loads the JDK's own SVML or SLEEF library once per JVM (excluded, call 11); the rest are documentation (`package-info.java`, `Addressable`, `ResourceScope`).
- **`downcallHandle`/`upcallStub`**: `CLinker` (mapped, call 4); the other hits are documentation.
- **File mapping** (`mapFile`, `mapFromPath`, `FileChannel`, `.map(`): `MemorySegment.mapFile`/`mapFromPath` (mapped, call 8) and the sync operations (excluded); `MemoryLayout.map` transforms a layout; `StructuredTaskScope` hits are `Future` and stream maps.
- **Raw addresses** (`ofLong`, `ofAddress`, `asSegment`, `Restricted`, `restricted`): the mapped entries of calls 5–7; the gates (call 3); `Vector`/`VectorOperators` hits are lane conversions; `StructuredTaskScope`'s are "restricted" in prose.
- **`ServiceLoader`, `ObjectInputStream`/`readObject`, URL and file IO, `ProcessBuilder`/`exec`**: no hit.
- **`Class.forName`/`newInstance`**: `AbstractSpecies` (`Array.newInstance` for lane arrays), `ScopedValue.newInstance` (a factory name), jdk-19-ga `StructuredTaskScope` (`Class.forName("java.lang.Thread$Builder$OfVirtual")`, the JDK's own class, lines 1171–1185).
- **Properties**: `VectorMathLibrary` (`jdk.incubator.vector.VectorMathLibrary`, `os.arch`), jdk-20-ga `ScopedValue` (its cache size, line 736): JDK tuning read once.
- **Thread starts**: `StructuredTaskScope.fork` starts the program's task on a thread from the scope's factory (excluded, call 10).
- **Reflection** (`getMethod`, `invoke`): jdk-19-ga `StructuredTaskScope`'s factory lookup (the JDK's own names) and a documentation hit.

### The one-level search

For every mapped effect, a grep of the same sources for its callers (`onelevel.sh`, `onelevel.txt`, 144 lines), each hit read. No public method outside the map calls a mapped effect with a caller-steered argument:

- the caller-steered loads are reached only from `ofPath`/`ofLibrary` themselves (`LibrariesHelper.load`/`loadLibrary`); the one other load is `SystemLookup`'s once-per-JVM `syslookup` load, reached from `CLinker.systemLookup` (17) and `CLinker.lookup` (18) on first use (label review round 1; the public-package searches above had not covered `jdk.internal.foreign`); `CLinker.lookup` (18) calls `SystemLookup.getInstance().lookup(name)` (mapped itself); 18's `SymbolLookup.loaderLookup` builds `NativeSymbol.ofAddress` internally for each lookup (the lookup is the mapped point);
- the raw segment views are reached from the mapped factories and `toJavaString*` (mapped); 18's `MemorySegment.getUtf8String` reads within its own segment (`toJavaStringInternal(this, offset)`, line 688);
- `MemoryAddress.ofLong` is called by `MemoryHandles.longToAddress` (15–17, the address var handle's value conversion: an address value read from a segment, not dereferenced) and by `SymbolLookup.loaderLookup` (17–18, the symbol address);
- `malloc`/`free` and `mapFile`/`mapFromPath` have no caller in the public package;
- `MethodHandles.lookup()` hits are the JDK's own handles (`MemoryHandles`, `StructuredTaskScope`); `downcallHandle`/`upcallStub` hits outside `CLinker` are documentation.

### The typed-only line and the probe

The line is slice-8.md calls 32/33 with slice-11.md's narrowing as slices 12–17 applied it, plus slice 9's `jdk.incubator.http` rule (an incubator entry typed-only where its final API shares a producer). `check18.py --names` listed, for each instance entry, its producers and every mapped namesake: no namesake with other labels shares a producer (`lookup`'s `Naming`, `Registry`, `Context`, `InitialContext`; `get`'s `GetField`, `MarshalledObject`, `Preferences`, `SOAPConnection`; `set`'s `VarHandle`, `Field`, field updaters). Same-label namesakes in `java.lang.foreign` share producers with `SymbolLookup.lookup` (`loaderLookup`) and the six `MemoryAddress` dereference methods (`addOffset`, `address`, `get`, `getAtIndex`, `ofLong`).

- **Typed-only (8):** `SymbolLookup.lookup` (shared producer), `CLinker.lookup` (generic name, producer `getInstance`), and `MemoryAddress.get`, `getAtIndex`, `getUtf8String`, `set`, `setAtIndex`, `setUtf8String` (as slice 10's `java.lang.foreign.MemoryAddress` accessors).
- **Not typed-only (23):** 18 static entries, and `CLinker.downcallHandle`, `upcallStub` (producers `getInstance`, `systemCLinker`; specific names), `LibraryLookup.lookup` (producers `ofDefault`, `ofLibrary`, `ofPath`), `MemoryAddress.asSegment`, `asSegmentRestricted` (specific names).

**The probe** (`run.sh`: every generated role file, the flags of `tools/scan.sh`). It ran on the pre-fix generate (`g1-*.txt`) and again on the final rules (`g2-*.txt`). Every file gives the same lines on both (`cmp` of each pair), because no probe line uses a `VaList::` reference under a nested-twin import:

- `Q.java` (16 API, on-demand import): 23 results; every positive gives its point (`ofPath`, `ofLibrary`, the `ofLibrary("c").lookup(…)` chain with both ids, typed `ll.lookup`, `CLinker.getInstance().downcallHandle(…)`, typed `downcallHandle`/`upcallStub`, `toJavaStringRestricted`, `toJavaString`, the malloc pair, `VaList.ofAddressRestricted`, `ofLong`, typed and chained `asSegmentRestricted`, `ofNativeRestricted()`, simple and qualified `mapFile` with both labels); the negatives (`:29`–`:37`: `getInstance()`, `ofDefault()`, `allocateNative`, `toCString`, `asSlice`, `MemoryAccess.getInt`, `addOffset`, `NativeScope.allocate`, `MemoryHandles.varHandle`) give none.
- `Q17.java` (17 API, single-type imports): 10 results; typed `sl.lookup(n)` gives `SymbolLookup.lookup`; `CLinker.systemLookup().lookup(n)` (`:10`) gives none (typed-only cost); `SymbolLookup.loaderLookup().lookup(n)` (`:12`) gives `java.lang.foreign.SymbolLookup.lookup`, not the incubator id (Limits 1); the other positives give theirs; the gates give none.
- `Q18.java` (18 API): 13 results; typed `c.lookup(n)` gives only `CLinker.lookup`; `CLinker.systemCLinker().lookup(n)` (`:6`) none (typed-only cost); `loaderLookup().lookup(n)` (`:9`) the `java.lang.foreign` id; the downcalls, the typed dereferences, `ofLong`, `MemorySegment.ofAddress`, `NativeSymbol.ofAddress`, `VaList.ofAddress` give theirs; `seg.get`, `seg.getUtf8String`, `ns.address()`, `systemCLinker()`, `VaList.make` none.
- `J.java` (`import java.lang.foreign.*;`): 8 results, all `java.lang.foreign` ids; no incubator id.
- `M.java` (`import java.lang.foreign.*;` with single-type imports of the incubator `MemoryAddress` and `CLinker`): typed `ma.get(…)` (`:7`) gets both `MemoryAddress.get` ids (Limits 1); `MemoryAddress.ofLong(5)` only the incubator id; `MemorySegment.ofAddress(5L)` only the `java.lang.foreign` id; the qualified incubator `MemorySegment.ofAddress` only the incubator id. `M2.java` (`import jdk.incubator.foreign.*;` with `import java.lang.foreign.MemorySegment;`): `MemorySegment.ofAddress(5L)` and the qualified `java.lang.foreign` call give only the `java.lang.foreign` id. No real file can import both (the incubator module is absent from 19, `java.lang.foreign` from before 19).
- `P1.java` (typed non-JDK `Lib`): `:5`–`:22` (`lookup`, `get`, `set`, `getUtf8String`, `downcallHandle`, `upcallStub`, `asSegment`, `asSegmentRestricted`, `mapFile`, `ofLong`, `ofAddress`, `fork`, `join`, `open`, `copy`, `load`, `find`, `map`) give none. Chains through JDK producer names (Limits 1): `l.ofPath(o).lookup(n)` and `l.ofLibrary(n).lookup(n)` (`LibraryLookup.lookup`), `l.getInstance().downcallHandle(…)`, `l.systemCLinker().upcallStub(…)`, `l.address().asSegment(…)`, `l.get().asSegment(…)`, `l.ofLong(1).asSegmentRestricted(8)`, and `l.loaderLookup().lookup(n)` (`java.lang.foreign.SymbolLookup.lookup`, slice 10's) give points; `l.getInstance().lookup(n)`, `l.systemCLinker().lookup(n)`, `l.systemLookup().lookup(n)`, `l.address().get(o, 0)` give none.
- `C.java` (a `StructuredTaskScope` with `fork`/`join`/`throwIfFailed`, `ScopedValue.where(…).run(…)`, `IntVector` loads and stores, `fromMemorySegment`/`intoMemorySegment`, `Float16.valueOf`): 0 results.
- `shadow/U.java` (same-package `LibraryLookup` and `MemoryAddress` under `import jdk.incubator.foreign.*;`): both get the JDK ids (Limits 1).

### Judgement calls

These are the labels where the rules allow more than one answer. Each gives the choice and the alternative. The user confirms them before slice 19 starts (C72). A call marked **decided by** follows a precedent that truly decides it. A call that follows an earlier slice's call for other ids says so and claims no user confirmation: C84–C95 confirmed only their own slices' ids, and none of this slice's ids is among them.

**Departures.** No call departs from a precedent or from a confirmed rule. Each rule the slice was asked to check against, and what this slice does with it:

- the collapsed-overload rule (slice-8.md call 5, slice-9.md call 9; C84/C85 for their ids): followed by `CLinker.toJavaString` (call 7) and by `MemorySegment.mapFile`/`mapFromPath`, whose `READ_ONLY` mappings get file-write (call 8); no id is excluded against it;
- slice-12.md call 3 (class names from operator configuration; C89 for its ids): no slice-18 id loads a class by name;
- slice-16.md call 5 and Limits 11 (class-path loading on every call is code-eval, one level out with a caller-steered argument; once-per-JVM unsteered loads excluded; slice-17.md call 29 for caches keyed by an outside value): no slice-18 package calls `ServiceLoader`; the one native load behind the public API, `jdk.incubator.vector`'s math library, runs once per JVM with no call argument and is excluded under that rule (call 11);
- the listener exclusions (slice-15.md calls 10 and 21, slice-16.md call 29): no slice-18 id registers a listener; `CLinker.upcallStub` is labelled as slice 10 labels `Linker.upcallStub`, not as an entry point (call 4);
- slice-10.md's code-loading and reflection calls (C87 for slice 10's ids): the library loads follow call 38 (call 1), the symbol lookups call 38 (call 2), the linker gates the exclusion of `Linker.nativeLinker`/`loaderLookup`/`defaultLookup` (call 3), and downcalls, upcalls, raw addresses and malloc/free calls 39 and 35 (calls 4–6).

**Flagged for the user although they follow a precedent:** call 4 (downcall handles are sink/reflection, as slice 10 decided for `Linker.downcallHandle`, not sink/code-eval), call 2's typed-only cost (`CLinker.systemCLinker().lookup(n)` gets no point, and `SymbolLookup.loaderLookup().lookup(n)` gets `java.lang.foreign.SymbolLookup.lookup`'s id, not this slice's), call 6 (C `malloc`/`free` labelled reflection), call 7 (every `toJavaString` gets the raw-read label). Calls 1–11 follow earlier slices' calls for other ids and say which.

**jdk.incubator.foreign (releases 14–18)**

1. **Decided by precedent (plugin.Open, go.yaml L1007; syscall.LoadDLL, go.yaml L1108; ctypes.CDLL, python.yaml L401): `LibraryLookup.ofPath` and `LibraryLookup.ofLibrary` are sink/code-eval.** Read in the jdk-16-ga `LibraryLookup.java` (lines 119–150) and `LibrariesHelper.java` (lines 59–75): `ofPath` loads the library at the absolute path given, `ofLibrary` loads one by name through `java.library.path`, both with `NativeLibraries.loadLibrary` (a `dlopen`, which runs the library's initializers). This also follows slice-10.md call 38 (`System.load`/`loadLibrary`, `Runtime.load`/`loadLibrary`, `SymbolLookup.libraryLookup`; C87 for slice 10's ids). Release 16 only.
2. **Decided by precedent (plugin.Plugin.Lookup, go.yaml L1008): `LibraryLookup.lookup`, `SymbolLookup.lookup` and `CLinker.lookup` are sink/code-eval**, as slice-10.md call 38 decided for `java.lang.foreign.SymbolLookup.find`/`lookup`. `CLinker.lookup` (18) looks in the standard C libraries (jdk-18-ga `CLinker.java` lines 172–175); `SymbolLookup.lookup` (17–18) in the caller's loader's libraries or the C library. **Typed-only:** `SymbolLookup.lookup` and `CLinker.lookup` (see "The typed-only line and the probe"). `LibraryLookup.lookup` keeps its chain forms (`LibraryLookup.ofLibrary("c").lookup("strlen")` is the idiom). Flagged cost: `CLinker.systemCLinker().lookup(n)` (Q18.java:6) and `CLinker.systemLookup().lookup(n)` (Q17.java:10) get no point, and `SymbolLookup.loaderLookup().lookup(n)` gets `java.lang.foreign.SymbolLookup.lookup` (Q17.java:12, Q18.java:9) through that entry's chain, the right label under the other id. Alternative: keep the chain forms and accept `l.getInstance().lookup(n)` on any singleton as a code-eval point.
3. **The linker and lookup gates are excluded: `CLinker.getInstance` (16–17), `CLinker.systemCLinker` (18), `CLinker.systemLookup` (17), `SymbolLookup.loaderLookup` (17–18), `LibraryLookup.ofDefault` (16).** Each is restricted (except `ofDefault`) and returns the linker or a lookup; none calls native code. `CLinker.systemLookup` (17) is the one that loads a library: on first use, `jdk.internal.foreign.SystemLookup`'s class initializer loads the JDK's own `syslookup` library (`msvcrt.dll` and `WinFallbackLookup` on Windows) once per JVM, its name fixed and steered by no call argument (jdk-17-ga `SystemLookup.java` lines 48, 54–55, 66, 71, 106, fetched by label review round 1, SHA-256 `48c46eef52286cc2…`). That is excluded as call 11 excludes the vector math library and as slice-16.md Limits 11 excludes once-per-JVM, unsteered loads; the others load nothing (in 16 `LibraryLookup.ofDefault`'s `defaultLibrary.open()` throws). This follows slice 10, which excluded `java.lang.foreign.Linker.nativeLinker` (restricted in 19: jdk-19-ga `Linker.java` line 197), `loaderLookup` and `defaultLookup` (C87, for slice 10's ids). Alternative: sink/reflection on every restricted method, since the restriction marks the gate to the unchecked API.
4. **`CLinker.downcallHandle` and `CLinker.upcallStub` are sink/reflection**, following slice-10.md call 39 for `Linker.downcallHandle`/`upcallStub` (C87, for slice 10's ids; unsafe.Pointer, go.yaml L1220; ctypes.cast, python.yaml L412). A downcall handle calls the native function at the address given with arguments checked only against the descriptor; an upcall stub is a function pointer native code may call after its scope closes. The code itself was loaded at `ofPath`/`ofLibrary` or `System.load` (code-eval) and found at `lookup` (code-eval). **Flagged:** the dispatcher named `Linker.nativeLinker().downcallHandle` as a foreign-API analogue of `System.load`; slice 10 labelled it reflection, and this slice keeps that. Alternative: sink/code-eval on `downcallHandle` (it makes native code callable), here and in slice 10.
5. **Raw addresses and raw memory are sink/reflection.** Decided by precedent for three groups: `MemoryAddress.ofLong` (an address from a raw long; ctypes.c_void_p, python.yaml L409); the segments at a raw address `MemoryAddress.asSegmentRestricted` (16), `asSegment` (17), `MemorySegment.ofNativeRestricted` (15–16; in 16 the no-argument overload spans the address space), `globalNativeSegment` (17) and `ofAddress` (18) (ctypes.memoryview_at, python.yaml L415); and release 18's `MemoryAddress.get`, `getAtIndex`, `getUtf8String`, `set`, `setAtIndex`, `setUtf8String`, which dereference the address (ctypes.string_at, python.yaml L421; typed-only). Not decided, following slice-10.md call 39's restricted factories (`java.lang.foreign.VaList.ofAddress`, `MemorySegment.ofAddress`; C87 for slice 10's ids): `NativeSymbol.ofAddress` (18), `CLinker.VaList.ofAddressRestricted` (16), `CLinker.VaList.ofAddress` (17), `VaList.ofAddress` (18). Collapsed across releases: in 15–17 an `ofLong` address is dereferenced only through the mapped restricted views (jdk-15-ga `MemoryAddress.java` lines 125–134). Alternative: map only the restricted methods and exclude `ofLong`; for `NativeSymbol.ofAddress`, exclude it as ctypes excludes `CFUNCTYPE` (python.yaml L5608), whose instances can call a raw address.
6. **`CLinker.allocateMemoryRestricted`/`freeMemoryRestricted` (16) and `allocateMemory`/`freeMemory` (17) are sink/reflection**, following slice-10.md call 35's not-decided part for `sun.misc.Unsafe.allocateMemory`/`freeMemory` (C87, for slice 10's ids): C `malloc` and `free` by raw address (jdk-16-ga `CLinker.java` lines 394, 413; jdk-17-ga lines 400, 425; restricted), where a use after free or a double free is unchecked. **Flagged:** Go and Python have no such API to decide it. Alternative: exclude `allocateMemory` (it returns fresh memory) and map only `freeMemory`.
7. **Decided by precedent (ctypes.string_at, python.yaml L421): `CLinker.toJavaStringRestricted` (16) is sink/reflection**: it reads a NUL-terminated C string at a raw address. `CLinker.toJavaString` follows the collapsed-overload rule (slice-8.md call 5; C84 for its ids): release 17 adds a restricted `MemoryAddress` overload that reads through the segment of every address (jdk-17-ga `CLinker.java` lines 348–352), and the id spans it and the `MemorySegment` overloads, which read within the segment. **Flagged cost:** `toJavaString(segment)` gets the label. `toCString` (a copy into a new segment) is excluded. Alternative: exclude `toJavaString`, since its 16 form and its segment overloads are bounded.
8. **`MemorySegment.mapFile` (16–18) and `mapFromPath` (14–15) are sink/file-write and source/file-read**, following slice-8.md calls 3 and 27 (`FileChannel.open`, `FileChannel.map`; C84 for their ids; os.OpenFile, go.yaml L938; mmap.mmap, python.yaml L1320). Read in the jdk-16/17/18-ga `MappedMemorySegmentImpl.java` (`openOptions`): the file is opened `READ` for a `READ_ONLY` mapping and `READ`+`WRITE` otherwise, without `CREATE`, then mapped; a `READ_WRITE` mapping writes through. Collapsed-overload cost: a `READ_ONLY` mapping gets file-write. The sync operations (`force`, `load`, `unload`, `isLoaded`, `MappedMemorySegment(s)`) are excluded, as `MappedByteBuffer.force` (slice-8.md call 27). Alternative: source/file-read only, as mmap.mmap.
9. **Decided by precedent (unsafe remainder, go.yaml L1593; ctypes.Structure, python.yaml L5629): layouts, bounds-checked segment access, var handles, scopes, allocators and VaList builders and readers are excluded**, as slice 10 excluded their `java.lang.foreign` counterparts (C87, for slice 10's ids). Bounds checks read in the sources: var-handle coordinates `(MemorySegment, long)` (jdk-16-ga `MemoryHandles.java` lines 48–49), `MemoryAccess` taking a segment in every method (16–17), an address with no segment refusing dereference (jdk-15-ga `MemoryAddress.java` lines 38–40), and release 14's `MemoryAddress.copy` checked against both segments (jdk-14-ga lines 98–115). The `CLinker.TypeKind` enum is excluded with its constants (C69). Alternative: map `VaList` readers as reflection, since a list from `ofAddress` is read at a raw address.

**jdk.incubator.concurrent (releases 19–20)**

10. **Decided by precedent (threading.Thread, python.yaml L19554; concurrent.futures.Executor, python.yaml L5279; sync remainder, go.yaml L1555): `StructuredTaskScope` and `ScopedValue` are excluded**, as slice-16.md call 9 excluded `java.util.concurrent`'s structured task scopes and slice 10 `java.lang.ScopedValue` (C94, C87, for their ids). `fork` runs the program's own task on a thread from the scope's factory (virtual by default: jdk-19-ga `StructuredTaskScope.java` lines 301–303, 1171–1185, which find `Thread.ofVirtual` by reflection on the JDK's own names; jdk-20-ga line 343). Alternative: entrypoint on `fork`.

**jdk.incubator.vector (releases 16–27)**

11. **Decided by precedent (math remainder, go.yaml L1421; array.array, python.yaml L2942): the Vector API and `Float16` are excluded.** They compute in memory; every load and store between a vector and an array, buffer or segment is checked against its bounds (`checkFromIndexSize`, `checkIndex` for gathers and scatters; pinned JDK `ByteVector`, `IntVector`; jdk-18-ga `ByteVector` for the byte-array and byte-buffer forms removed in 19). Behind the API, `VectorMathLibrary` loads the JDK's own SVML or SLEEF library once per JVM through `VectorSupport.loadNativeLibrary` → `System.loadLibrary` (lines 57–78, 114–123; `VectorSupport.java` lines 772–773), its name chosen from fixed values by the `jdk.incubator.vector.VectorMathLibrary` property, steered by no call argument: excluded as slice-16.md call 12 excludes `ZoneRulesProvider`'s initializer (slice-16.md Limits 11's once-per-JVM line). `VectorShape` is an enum (C69). Alternative: none considered stronger.

**jdk (release 8)**

12. **`jdk.Exported` and `jdk.Exported.value` are excluded.** The two `jdk` package ids are this annotation and its element. It exists in release 8 only (`javac --release 8`/`9 -Xprint jdk.Exported`): a `@Documented` annotation with runtime retention on types and packages, which says whether a JDK-specific type or package outside `java.*` and `javax.*` is an exported part of the JDK (read in the jdk8u `Exported.java`, SHA-256 `227c9294…`). It describes the JDK's own APIs; reading or applying it has no other effect. Stapler's `@Exported` is `org.kohsuke.stapler.export.Exported`, not this one. No precedent needed. Alternative: none considered.

**The typed-only line**

13. **Typed-only (8): `SymbolLookup.lookup`, `CLinker.lookup` and the six release-18 `MemoryAddress` dereference methods.** The criterion is slice-8.md calls 32/33 with slice-11.md's narrowing as slices 12–17 applied it, plus slice 9's `jdk.incubator.http` rule for an incubator entry that shares a producer with its final API (`loaderLookup` with `java.lang.foreign.SymbolLookup.lookup`; `addOffset`, `address`, `get`, `getAtIndex`, `ofLong` with `java.lang.foreign.MemoryAddress`'s accessors). The other instance entries keep their chain forms: `CLinker.downcallHandle`, `upcallStub`, `LibraryLookup.lookup`, `MemoryAddress.asSegment`, `asSegmentRestricted`. Alternative: typed-only for every instance entry.

### source-sink hits read

On the final bytes, remoting lists ten functions (`10 functions (source-sink; 322 functions with points)`) and Stapler one (`1 functions (source-sink; 142 functions with points)`). These are slice 17's eleven functions, with the same source and sink rows; no slice-18 label falls in any of them. I read each function again at the pinned commits (remoting `a37faa30`, Stapler `794e4799`, checked with `git rev-parse` in `corpus/`).

- read: src/main/java/hudson/remoting/ChannelBuilder.java:41 ChannelBuilder.<type> — real flow, no defect claimed. The `…specificCallablesCanIgnoreRoleChecker` property (55) is split into class names that are logged at INFO (59–62) and added to the callables allowed to bypass the role check (63); line 49's `Boolean.getBoolean` sets the global bypass flag. Operator configuration.
- read: src/main/java/hudson/remoting/ClassFilter.java:202 loadPatternOverride — real co-location, no defect claimed. The override file named by the property (204) is logged at FINE (209) and opened at 218 (`new FileInputStream(prop)`). Each line is compiled with `Pattern.compile` and kept as a blacklist pattern; 241 logs a failed close. The patterns come from an operator-chosen file.
- read: src/main/java/hudson/remoting/Engine.java:1192 getCacertsKeyStore — real flow, no defect claimed. The `javax.net.ssl.trustStore*` properties (1197–1201) choose the trust-store file and type, logged at FINE (1232–1234, 1237). The password property is only turned into a char array for `keystore.load` and then cleared.
- read: src/main/java/hudson/remoting/Launcher.java:1019 main — co-location, no flow. Lines 1036 and 1039 read the ping properties into `Long.parseLong`, and 1033/1067 print constant strings to `System.err`.
- read: src/main/java/hudson/remoting/Launcher.java:933 runWithStdinStdout — co-location, no flow. `System.setOut(System.err)` at 972 and `System.in` at 977; the discarded `new SecureRandom().nextBoolean()` at 966 loads the crypto DLL early on Windows.
- read: src/main/java/hudson/remoting/RemoteClassLoader.java:1001 fetchJar — real co-location, no defect claimed. The `DISABLE_JAR_URL_VALIDATOR` flag (1008, logged at 1009) decides whether `url.openStream()` (1023) runs without a `JarURLValidator`.
- read: src/main/java/hudson/remoting/RemoteInvocationHandler.java:590 secSysPropAsNanos — real flow, no defect claimed. The named property's value (591) is logged in a WARNING when it does not parse as a double (596–599); operator configuration.
- read: src/main/java/hudson/remoting/UserRequest.java:141 perform — real flow, no defect claimed. The `.force` property (150) names the class that `Class.forName(clazz, true, cl)` initializes (161), logged at 170.
- read: src/main/java/org/jenkinsci/remoting/engine/JnlpAgentEndpointResolver.java:487 getResolvedHttpProxyAddress — real flow, no defect claimed. The proxy that `ProxySelector` selects (496) is resolved at 562 when unresolved; without one, the `http_proxy` variable (568) becomes the address. 517 reads `http.nonProxyHosts`, and 535/554/574 are warnings.
- read: src/main/java/org/jenkinsci/remoting/engine/JnlpAgentEndpointResolver.java:587 openURLConnection — real flow, no defect claimed. `http_proxy` (602, read when `http.proxyHost` is unset, 601) becomes the proxy of `url.openConnection(proxy)` (610); 612 is a constant warning, and 613/616 open without a proxy.
- read: core/src/main/java/org/kohsuke/stapler/MetaClassLoader.java:75 createDebugLoader — real flow, no defect claimed. `stapler.resourcePath` (77) becomes the `file:` URLs of `new URLClassLoader(urls)` (84).

#### New slice-18 points read (not `source-sink`)

None: neither corpus has a slice-18 point. Every slice-18 row of both recall tables reads 0 sites and 0 points, and neither `.poi.jsonl` file holds a slice-18 record.

### Label review

Two rounds of `sf-code-review`, the same reviewer resumed for round 2. Recorded by the main agent.

- **Round 1: FIX** (map `15027f38…`). The reviewer:
  - read all 31 entries and all 38 exclusions;
  - read all 24 globs, covering every foreign and concurrent id one by one and the 755 vector ids by member name;
  - checked the release-specific claims against the fetched sources: all 31 hashes match, six are byte-identical to GitHub at their tags, and about 40 cited line numbers are right;
  - confirmed `jdk.Exported` with `javac --release 8 -Xprint`;
  - read the C96 code: `nested_twins`/`nested_parents` are correct and minimal and only add guards, T51 is red without the fix, only `poi-sink.yaml` differs (+5 `pattern-not-inside`), and an extra engine probe on 8 import combinations gave the Java-correct id in every case that compiles.

  The labels match slice 10 (calls 35, 38, 39) and the precedents, and the "no departures" claim holds. Findings:
  - MAJOR: the `CLinker.systemLookup` reason said "loading nothing". In jdk-17-ga, `SystemLookup`'s class initializer loads the JDK's own `syslookup` library (`msvcrt.dll` and `WinFallbackLookup` on Windows) on first use. The searches had covered only the public package. The exclusion stands: the load is once per JVM and unsteered, as in call 11 and slice-16 Limits 11.
  - MINOR: the `SegmentAllocator*` reason said every allocation is new, but `ofSegment` recycles one segment and `prefixAllocator` slices the one it is given.
- **Round 2: SHIP** (map `217fce41…`). The main agent fixed both reasons and the matching slice-18.md lines (calls 3, the primitive search and the one-level search) as text. The reviewer checked each cited `SystemLookup.java` line and the `SegmentAllocator` javadoc. It confirmed `CLinker.lookup` (18) reaches the same load and is mapped, and that "the others load nothing" holds. The map diff against round 1 is the two reason lines only.

## Deviations

1. **C75 fix, row C96 (user answer "agree", 2026-10-07).** The first `make generate` made `poi-sink/08.java` fail its rule test ("The C96 fix"). The fix is a guard in `build/lang/java.py`: `nested_twins` and `nested_parents`, added to the existing twin guard. Its red-first test is T51 in `tests/tools/test_lang_java.py`. Both files are in C75's fix scope; no label was changed to work around the defect.
   - Red (`t51-red.txt`): the engine test failed with four wrong cases in both directions. `VaList::ofAddress` under `import ….CLinker.VaList;`, `import ….CLinker.*;` and `import ….CLinker.VaList; import ….*;` also gave the top-level id; under `import ….VaList; import ….CLinker.*;` it also gave the nested id. The two static-call cases already gave one id each. The unit test errored: `module 'lang.java' has no attribute 'nested_twins'`.
   - Green (`t51-green.txt`): both T51 tests `ok`.
   - Then `make generate`, whose only generated change is the three `poi-sink.yaml` rules ("What the fix changed in the generated files"); T26 exit 0; every Java rule-test file passes alone ("Each rule-test file's time").
   - `make java-test` exited 0 in 1,935.74 s: `Ran 89 tests in 1616.746s`, `OK`, and `Ran 84 tests in 318.628s`, `OK (skipped=1)` (`java-test.txt`). The skip is `test_name_that_is_not_utf8_is_refused` (APFS); both T51 tests `ok`.
   - Then the witness.
2. **The map changed after the first generate, in exclusion reasons only:** the two `jdk.Exported` reasons were rewritten from the jdk8u source (they had described the annotation from `-Xprint` alone). That took map `149eba0c…` to `15027f38…`, the map of the implementer's witness. Exclusion reasons reach no generated file, and the witness's generate on `15027f38…` reproduced the post-fix generate.
3. **Scratch outputs** are in the session scratchpad (`s18/`):
   - the spec and its tools: `spec18.py`, `check18.py`, `merge18.py`, `counts.py`, `globlist.py`/`globs.txt`, `prods.py`, `surf.py` with `foreign-types.txt`/`vector-types.txt`;
   - the searches: `grep-prim.sh`/`prim.txt`, `onelevel.sh`/`onelevel.txt`;
   - timing and generates: `time-files.sh`, `times-g1.txt`/`times-g2.txt`, `gen1.txt`/`gen2.txt`, `snap-g1.sha`/`snap-g2.sha`, `rules-prefix/` (the pre-fix rules), `java.py.before`;
   - the C96 debugging and test runs: `sink08.txt`, `scan08.json`, `rule-diff.txt`, `t51-red.txt`/`t51-green.txt`, `java-test.txt`;
   - the witness: `witness.sh`, `witness-inputs.sha`, `witness-out.txt`, `jm-*.txt`, `regress-vs-s17.txt`;
   - text drafts: `calls18.md`, and `head18-blocked.md`, `body18-blocked.md`, `tail18-blocked.md` (this file as it stood before C96);
   - sources: `src/` (extracted from `src.zip`), `gh/` (the fetched sources) and `gh-sha256.txt`;
   - `map-before.yaml`, the map at `7cfdd5b`.
4. `docs/plans/java-map/00-status.md` and rows C95 and C96 of `04-slices.md` were written by others in the working tree; this slice did not touch either file.

## tdd

The first eight lines were recorded on map `149eba0c…`, the pre-fix generate, except where a line names a later map. The rest are on the final bytes.

- tdd: no id left undecided (classification) — red: on `7cfdd5b`, `coverage/java-coverage.json` counted 1,305 unreviewed ids, all in slice 18's packages — green: `check18.py` `ids 1305 mapped 31 excluded 1274`, `BAD 0`; after `make generate`, `unreviewed 0` for the whole map (50,240 ids, 277/277 packages); witness block (1) printed `0` and `1305` (on map `15027f38…`, the implementer's and the main agent's witness)
- tdd: glob reasons true for every id (map text) — red: the grouped listing (`globs.txt`) showed six reasons that claimed features some ids lack, or missed ids (Counts) — green: rewritten, and each glob's id list reread against its reason on `149eba0c…` (the `SegmentAllocator*` and `CLinker.systemLookup` reasons were reworded again by label review round 1, map `217fce41…`); `check18.py` `BAD 0`
- tdd: citations resolve (map text) — red: none run — green: `citations 19 bad 0`
- tdd: schema (map) — red: none expected — green: `maps/java.yaml: ok (0 errors)`; `fmt_map.py --check` exit 0
- tdd: typed-only line (map `via`) — red: the first spec's `SymbolLookup.lookup` note listed `getInstance` among its producers, which `check18.py --names` showed false (`loaderLookup`, `systemLookup`) — green: the note names the shared `java.lang.foreign` producer; the probe's typed non-JDK calls (`P1.java:5`–`:22`) give none, and the typed JDK calls give their points
- tdd: generated output, pre-fix (generated) — red: none expected — green: `make generate` exit 0, `1984 rules in 8 role files; 22 fixture files`, T26 diff exit 0
- tdd: rule tests, pre-fix (generated) — red: `poi-sink/08.java` failed with `Found rule id mismatch … 'ruleid' annotation with no YAML rule=` (exit 2, 111.11 s alone), reproduced on minimal files (`dbg/A1.java` fires the top-level `VaList.ofAddress` rule under `import jdk.incubator.foreign.CLinker.VaList;`) — green: see the C96 lines
- tdd: rule-test cost, pre-fix (C83, C92) — red: none — green: slowest passing file `poi-sink/09.java` 133.12 s
- tdd: C96 nested-twin guard (`build/lang/java.py`) — red: T51 failed (`t51-red.txt`). Its engine test showed four wrong cases: the top-level id under `import ….CLinker.VaList;`, `import ….CLinker.*;` and `import ….CLinker.VaList; import ….*;`, and the nested id under `import ….VaList; import ….CLinker.*;`. Its unit test errored: no `nested_twins` — green: `nested_twins`/`nested_parents` joined to the twin and parent-twin guards; T51 `OK` (`t51-green.txt`); the static-call cases give one id each, before and after
- tdd: C96 generated change (generated) — red: none expected — green: only `rules/java/poi-sink.yaml` changed, in three rules, adding 5 `pattern-not-inside` lines and no pattern or id (`rule-diff.txt`); every fixture file and the other role files are byte-identical; T26 exit 0
- tdd: C96 rule tests and suites (generated, tests) — red: `poi-sink/08.java` rule-id mismatch (pre-fix) — green: all 22 Java rule-test files pass alone, `poi-sink/08.java` 117.89 s (119/119), slowest `poi-sink/09.java` 138.60 s (`times-g2.txt`); `make java-test` exit 0 (`Ran 89 tests`, `OK`; `Ran 84 tests`, `OK (skipped=1)`)
- tdd: witness (all) — red: none expected — green: blocks (1)–(5) as in "Witness results", exit 0; `passed=92 failed=0`; recall 0.9838 and 0.9750; regress 908.07 s; Go/Python diff empty
- tdd: label review round 1 (two exclusion reasons; map text, main agent) — red: the `CLinker.systemLookup` reason said "loading nothing" while jdk-17-ga `SystemLookup.java` lines 54–55 load `syslookup`, and the `SegmentAllocator*` reason said every allocation is new — green: both rewritten (map `217fce41…`); regenerated rules, fixtures and coverage byte-identical (sha256 list diff empty); the map with its `reason` fields removed equals `15027f38…`; `validate.py` ok, `fmt_map.py --check` exit 0; round 2 SHIP

## Limits

1. **Producer chains match by producer name only (slice-8.md Limits 1), measured again** (`P1.java`): `l.ofPath(o).lookup(n)`, `l.ofLibrary(n).lookup(n)` (sink/code-eval), `l.getInstance().downcallHandle(…)`, `l.systemCLinker().upcallStub(…)`, `l.address().asSegment(…)`, `l.get().asSegment(…)`, `l.ofLong(1).asSegmentRestricted(8)` (sink/reflection) give points on a non-JDK receiver. They are sink labels: they can create a `source-sink` co-location, not hide one.
   Wrong-id cases:
   - `SymbolLookup.loaderLookup().lookup(n)` in incubator code gets slice 10's `java.lang.foreign.SymbolLookup.lookup` (the same label) through that entry's chain, and not the incubator id, which is typed-only (`Q17.java:12`, `Q18.java:9`).
   - A single-type import beside an on-demand import of the other package: `ma.get(…)` with `import jdk.incubator.foreign.MemoryAddress;` and `import java.lang.foreign.*;` gets both `MemoryAddress.get` ids (`M.java:7`); static calls resolve correctly (`M.java:8`–`:10`, `M2.java`). No real file compiles against both packages.
   - Same-package classes `LibraryLookup` and `MemoryAddress` under `import jdk.incubator.foreign.*;` get the JDK ids (`shadow/U.java:6`–`:7`), as in slices 12–17.
   - A nested type and a top-level type with one simple name in one package (`CLinker.VaList`, `VaList`) are told apart by the C96 guard (T51), as subpackage twins are by T50. The guard follows Java's single-type-over-on-demand rule; a file that imports both on demand does not compile.
2. **Typed-only costs:** `CLinker.systemCLinker().lookup(n)` and `CLinker.systemLookup().lookup(n)` give no point (`Q18.java:6`, `Q17.java:10`).
3. **Collapsed overloads and releases decide some labels:** every `CLinker.toJavaString` gets sink/reflection, its segment overloads included (call 7); a `READ_ONLY` `mapFile`/`mapFromPath` gets file-write (call 8); `MemoryAddress.ofLong` in 15–17 gets sink/reflection, although such an address is dereferenced only through a mapped restricted view (call 5).
4. **VaList readers are not labelled** (call 9): a list made by the mapped `ofAddress` is read at a raw address by `vargAs*`/`nextVarg` with no point at the read.
5. **Release-specific behaviour rests on sources fetched from GitHub** (Sources read): no JDK other than the pinned 27 is installed, so no `jdk.incubator.foreign` or `jdk.incubator.concurrent` code was run.
6. **Recall does not measure this slice:** neither corpus uses a slice-18 package; the labels are exercised only by the generated fixtures and the probes.
7. **Judgement calls 1–13 are unconfirmed** until the user answers them (C72).

## Hashes (SHA-256)

SHA-256 from `shasum -a 256` of the final bytes (map `217fce41…`, after the C96 fix and label review round 1's two reason edits; every other file below is unchanged by those edits). The implementer's witness map was `15027f38cc13ab537dadb48ba32e0957695d518aee97076510bdfb4e41841239`. Earlier: map `149eba0ceb83a8c57fac2c0ebfdd1808fc7acbbd03dc0ea3e09deed89e120ea7` (the first generate, the pre-fix timing and the first probe run), whose generated files equal these except `rules/java/poi-sink.yaml` (`a11b1868…` before the fix); `build/lang/java.py` before the fix is `2bdc2b43…` (`7cfdd5b`). This file's own hash is in the report.

- sha256 `217fce4163b98f31f0911540fff4aa7ebd789c0838e15dbb9ff83143d378ac20` maps/java.yaml
- sha256 `05d8a14662571f89c652dc48d0e1c94b32dc58386bcb3d3cfe8b6aa19c23282a` build/lang/java.py
- sha256 `1abff95a72ba7dd54da6c80ab7d0d0adfdf3ad3f662477da6121bc500026c62b` tests/tools/test_lang_java.py
- sha256 `031a30c83c1192566e64574c92b6140424a8257df7568abe4806e1b373367bca` tests/tools/test_generate_java.py
- sha256 `20397123b5919d219edc339314a5617047c7472dd4dd3d045bac08d7aa06e0a0` coverage/java-coverage.json
- sha256 `4e58bb8ce59dcd0699eab805d53db8d795a626fe7e8cfdeab3e090bba17fc5f1` rules/java/poi-config.yaml
- sha256 `4394d41e66d266150d05953c0aab51ae1e1a0af8248871553d629930096b5d3f` rules/java/poi-crypto.yaml
- sha256 `79e7f876e27d497369c7e5842c7c3c0505fd9a3139b4ee1cf03dae0d4aa68928` rules/java/poi-entrypoint.yaml
- sha256 `6686bbbe524f4a2e25742c152e07a6e6be53e82bc01d492d3dbbc4cead37df4a` rules/java/poi-guard.yaml
- sha256 `02908db5bd7271586d233b69d8b974e4317b7c35f2928a319dda434db56ba68c` rules/java/poi-propagator.yaml
- sha256 `672d9f0b4274ae0104f2c7bfeda7ffbe05e4b6a0c62dee2432ee875728faa458` rules/java/poi-sanitizer.yaml
- sha256 `e955257dcd191114fbe5336c76eb18d10847ece96030970269e4876468946756` rules/java/poi-sink.yaml
- sha256 `2588eb6789f3816fb55d08d205540b6161cc82c8fd3dc7001487f2a3b25f69d5` rules/java/poi-source.yaml
- sha256 `45c6e7234e2f7419aa09496b3f4be10807b5579822c15df6bb88a4b0d407a93e` tests/java/generated/poi-config/01.java
- sha256 `661def6fed5ebb1529d150fe930c9118594f29de45c728ec93343971eecf97ad` tests/java/generated/poi-config/02.java
- sha256 `1ee62259f38702d66aeac9b6f7269dce5fa0c0f52a84ce580b032fa168bc8be5` tests/java/generated/poi-crypto/01.java
- sha256 `6caef37b83ef5581e5c69a4ada19611cfaeaa9363a6790184a01189651876f21` tests/java/generated/poi-crypto/02.java
- sha256 `b62cc029e435a6495c2dcc249e44ce1e7e2aad5fceb827fb71841d75c8ffb64c` tests/java/generated/poi-entrypoint/01.java
- sha256 `fda5efde94f656ef2f3ce3181b29e30cf1ac7d87ffca40723e627ad7bbf39f81` tests/java/generated/poi-entrypoint/02.java
- sha256 `7bff5f1943805005f37920ba22232eb2cea16139dee34a6f144e6b7d82fc1ec4` tests/java/generated/poi-guard/01.java
- sha256 `fe8d9672d115c752a3763176e3bf120826f8411a58ca24f9b5900ebe9001bb68` tests/java/generated/poi-propagator/01.java
- sha256 `f4477d934ee6d3465468a73bbb3fc9902c207865924961b24ddbbd4664b8ee65` tests/java/generated/poi-sanitizer/01.java
- sha256 `f935b13c5f999d2f5140890d9afd3b45caacce71abd9e40a186f5e1793250b2a` tests/java/generated/poi-sink/01.java
- sha256 `1f17bcfe44e5ade168b641658ce034052075c9bbfad9bb01b2cd0589449f3ec1` tests/java/generated/poi-sink/02.java
- sha256 `c6c4a52289bea948823754f95ea8fc05ef990108b6b5aa1ab1d0af354b728ca2` tests/java/generated/poi-sink/03.java
- sha256 `6281526b01ca5e083e962a5d6ba594374c0afaa14832ca7d7a29e844f44da247` tests/java/generated/poi-sink/04.java
- sha256 `5e1fe497b159ab2b30c689dd790d271bb45fe70e7a539b9375bb6495cbd7321e` tests/java/generated/poi-sink/05.java
- sha256 `6ac1a24eef745af4033e9566a507bc7e7836e20e0df479d5b351408ce3889b56` tests/java/generated/poi-sink/06.java
- sha256 `197c6b762b2b67c220979d0c5cce5ac9d05185c6d04976777c8af652b9a14933` tests/java/generated/poi-sink/07.java
- sha256 `82365e1713520c446fc6f645b8cd3e752dd5159ce280dd252e0ad074f0bfff22` tests/java/generated/poi-sink/08.java
- sha256 `8041b3e25986687b467122b38d45bdef843d7049c70b90eeece9b1259815fb69` tests/java/generated/poi-sink/09.java
- sha256 `c70cc9baba64f2d3f5e264b5cb13e03c0aef4b43517432cf79f4bf9ddf199fde` tests/java/generated/poi-sink/10.java
- sha256 `76d995ff319e52a1c4a5450e850b50b56857070a06b764d561384cd0ee8ca1cf` tests/java/generated/poi-source/01.java
- sha256 `7d37e204b546da403c5585efc5487837e83a2873b3d9329516b68c8657b9884c` tests/java/generated/poi-source/02.java
- sha256 `56db6bbbfb28a1d4243471f40562476f13b1e1e072d03029857877dcfe977b76` tests/java/generated/poi-source/03.java
- sha256 `175785db658e6ec4c30b3c22975ccd84662a59d5c11ab1e779e42357d27bbc48` docs/plans/java-map/04-slices.md

Fetched sources a claim cites (`github.com/openjdk/jdk` at `jdk-NN-ga`; jdk8u at `master`):

- sha256 `2b34723b43aeb75331560ffa88e73d0a78e926c2e0613728485d8faeffcc14a0` foreign-14/MemoryAddress.java
- sha256 `0d073575bc51a7bdf77241c7e59cf1c249f5cecc179ef0af8e7a0dfd9056e7b9` foreign-14/MemorySegment.java
- sha256 `13313b1f5f20c8e42223bd5fcabbe1637f8e2bdedf0b2d2039ec56759ed5ad7d` foreign-15/MemoryAddress.java
- sha256 `99b45cd0c12c11c60766516208f904af0846a1f14aa394ef99c8d3761240e288` foreign-15/MemorySegment.java
- sha256 `1b7c47b7ca65f9df8af2f595d03e8164b148bca186e55b692c9f3a6024236039` foreign-16/CLinker.java
- sha256 `5cffb7ecb66b64b5eeb67f7ba187b16229b62e2a9a40a93a491b8c14948b7f46` foreign-16/LibraryLookup.java
- sha256 `b3b33eab3de7cbff3d19b7ff46cfec02b8cd9b40270e1ae12ffcb77ec31cc972` foreign-16/MemoryAccess.java
- sha256 `28b155c083fc33f369771db81af7a878d6a762f02975c2f40fd43e91ee19dff4` foreign-16/MemoryAddress.java
- sha256 `183074493168e11d5984cc4b0d9e9a3040096017f055fc6c5896a981a4552bdf` foreign-16/MemoryHandles.java
- sha256 `1f45709571445510e6aba0e671e99d819762b225f598a66b702017583d5ef784` foreign-16/MemorySegment.java
- sha256 `648443fef30b8daff4a3da4b9ef6f03fcf38a21d9a8533a0e224124c74e59f26` internal-16/LibrariesHelper.java
- sha256 `d79d8a2b48ab43e0398dbd21d999c6848d6be6e214a2e350e63207f80ee3ea9f` internal-16-MappedMemorySegmentImpl.java
- sha256 `c12626ed4e62a55e8bdf1818121123e3a52671a9f3d434eee96e067828637359` foreign-17/CLinker.java
- sha256 `b3b33eab3de7cbff3d19b7ff46cfec02b8cd9b40270e1ae12ffcb77ec31cc972` foreign-17/MemoryAccess.java
- sha256 `83e95a837e88e860252a9c4232499fb91e65398dca503242891806134562f746` foreign-17/MemoryAddress.java
- sha256 `477eca41a989593bbde1c17958698780b648c91fbd1ff00685179a705ec4078f` foreign-17/MemorySegment.java
- sha256 `e60b3871fd70c798b26a79095c6da25381e2cb20a0f4885257f90f6fe60536f3` foreign-17/SymbolLookup.java
- sha256 `bf88059e2c3fc1c9abe434da30a910e2dbcb3e76567d0971d53e35b18fa757bb` internal-17-MappedMemorySegmentImpl.java
- sha256 `dbc3252c79756d0c1cfec7fb24d05c3d48b8eaa5298166ab1c4a6c60dfd2e0d0` foreign-18/CLinker.java
- sha256 `e32edfcc87ee72425c817f8300b133aedc948293744baf826a6753f77e601e0e` foreign-18/MemoryAddress.java
- sha256 `0f002bfac9ce39c005269b6fd4d9b1d326d3fa3ef9178357c88833661a24fada` foreign-18/MemorySegment.java
- sha256 `5c4679d1104d34df132508fed9376eb5ca53cce08f0b76cfe0cfa2949dfd878b` foreign-18/NativeSymbol.java
- sha256 `2e694992deeae58c031434e9606587c7b2639c1af0c07189a78412dd3c00c0f0` foreign-18/SymbolLookup.java
- sha256 `557c6c4f64f91766c52cb4c540af9734e0ddf6952053ab3bcb6cd76ffc1db1e3` foreign-18/VaList.java
- sha256 `bf88059e2c3fc1c9abe434da30a910e2dbcb3e76567d0971d53e35b18fa757bb` internal-18-MappedMemorySegmentImpl.java
- sha256 `2cd7c3f5abbbe4d804714624e1954f81fb612808e2d7934ffc29d0655b02b9f4` vector-18/ByteVector.java
- sha256 `aa95eaea8906cc617b842f051cdb3f2a472c125938280461aeb6192d982feb19` lang-19/Linker.java
- sha256 `b66fe8c9a0ab45a80ebb737414d6ad9148d56a09b90826b20745be5b08daf03d` concurrent-19/StructuredTaskScope.java
- sha256 `0eea1983e3a5f88e53008f23c292d14a8a0ce90191e6c2209812dd53dfe8fc82` concurrent-20/StructuredTaskScope.java
- sha256 `1f0c80e2e36355b011d7682dab5b4d8c03de1afd1b72d6018ca8759970d2ed4a` concurrent-20/ScopedValue.java
- sha256 `227c9294aff1c8041a981e8efe52ece87547af5bf8fe61054c5ceff1fe079516` jdk8u/Exported.java

## Direct witness (main agent)

Run as 04-slices.md "The classification witness used by slices 8–18" with `N=18`, under bash, on map `15027f38…` (sha256; the snapshot compared unchanged after the run), with `build/lang/java.py` `05d8a146…` and `tests/tools/test_lang_java.py` `1abff95a…`. Load averages by `uptime`: 2.75 3.77 5.74 before, and 7.34 8.66 8.30 after.

| block | observed |
|---|---|
| (1) coverage | unreviewed 0; mapped + excluded 1305 = the tsv sum; whole map `symbols 50240, mapped 1726, excluded 48514, unreviewed 0`, packages done 277/277 |
| (2) `make generate && RULE_TEST_SECONDS=300 make check` | `exit=0`; `failed=0` once; `timed out` 0; `passed=92 failed=0`; `Ran 329 tests`, `OK (skipped=113)` |
| (3) `make regress-java` | `exit=0`; 2 TOTAL; `error-file=[1-9]` 0; remoting 729/741 (0.9838), 741 points, precision 100.0%; Stapler 234/240 (0.9750), 234 points, precision 100.0%; `real 808.84`; 2 `- recall:` lines |
| (4) regress diff (C59) | both `exit=0`; 36 TOTAL; empty diff |
| (5) evidence | the three headings once each; source-sink functions 10 + 1 = 11; `- read:` lines 11 |

Label review round 1 then changed two exclusion reasons (`CLinker.systemLookup`, `SegmentAllocator*`), giving the final map `217fce41…`. After that edit:
- `build/generate.py` and `build/coverage.py` gave byte-identical `rules/java/`, `tests/java/generated/` and `coverage/java-coverage.json` (sha256 list diff empty);
- the map with its `reason` fields removed is identical to `15027f38…`;
- `validate.py` and `fmt_map.py --check` pass.

So the run carries over. The regress took 808.84 s, 67% of C75's 1,200 s bound.

## Reviews and verdicts (main agent)

- **Code review (the C81 label review, which also reviewed the C96 nested-twin guard as code): SHIP** in round 2, after FIX in round 1 (see `### Label review`). Both findings were reason text only.
- Judgement calls 1–13 await the user's confirmation before slice 19 (C72). No departures are stated. Flagged: calls 2 (typed-only cost), 4 (downcall handles as reflection, following slice 10), 6 (`malloc`/`free`) and 7 (`toJavaString`).
- With this slice every id of the Java surface is decided: 1,726 mapped, 48,514 excluded, 0 unreviewed.
