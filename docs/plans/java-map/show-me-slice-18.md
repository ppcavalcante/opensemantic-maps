## Delivered

**The whole Java surface is now decided: 50,240 symbols, 1,726 mapped, 48,514 excluded, 0 unreviewed; packages 277/277; 1,984 rules.** Slice 18, the last classification slice, classifies incubator and the rest: 1,305 ids in four packages, 31 mapped and 1,274 excluded. Diff from 7cfdd5b to 47962b2:

```text
maps/java.yaml                     +76 lines: 31 entries (33 labels), 38 exclusions (14 exact, 24 globs); 8 via: [typed]
build/lang/java.py                 C96: nested_twins / nested_parents join the existing twin guard (38 added, 3 removed)
tests/tools/test_lang_java.py      C96: class NestedTwins, the two T51 tests (57 added)
rules/java/poi-{sink,source}.yaml  regenerated; the other six role files byte-identical; 1984 rules in 8 role files (1,951 + 33)
tests/java/generated/poi-*         poi-sink/01-10.java, poi-source/01-03.java regenerated; 22 fixture files
coverage/java-coverage.json        50240 symbols, mapped 1726, excluded 48514, unreviewed 0; packages 277/277
docs/plans/java-map/04-slices.md   rows C95 (your confirmation of slice 17's calls) and C96 (your "agree" to the blocker)
```

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| jdk.incubator.vector | 755 | 0 | 755 |
| jdk.incubator.foreign | 515 | 31 | 484 |
| jdk.incubator.concurrent | 33 | 0 | 33 |
| jdk (`jdk.Exported`, a release-8 documentation annotation, and its `value`) | 2 | 0 | 2 |

By label: sink/reflection 24, sink/code-eval 5, sink/file-write 2, source/file-read 2. All 31 are methods.

**The check that failed first (C96).** The engine reads a nested type's import as it reads a subpackage's, so `import jdk.incubator.foreign.VaList;` also matched `import jdk.incubator.foreign.CLinker.VaList;`. `VaList::ofAddress` then fired both the nested (17) and the top-level (18) id:

```diff
- poi-sink/08.java: Found rule id mismatch - file=tests/java/generated/poi-sink/08.java 'ruleid' annotation with no YAML rule=   (exit 2)
+ poi-sink/08.java: 119/119 passed, 117.89 s; T51 red first (4 wrong cases; no nested_twins), then OK
```

The fix only adds guards: `rules/java/poi-sink.yaml` gained 5 `pattern-not-inside` lines in three rules, with no new pattern or rule id. Every fixture file and the other seven generated files are byte-identical.

## Proof

```text
promise              -> witness (N=18)                       -> observed
coverage             -> (1) coverage.py per package          -> unreviewed 0; mapped + excluded 1305; whole map unreviewed 0, 277/277
CI contract          -> (2) make generate && make check      -> exit=0; passed=92 failed=0; timed out 0; Ran 329 tests OK (skipped=113)
recall/precision C75 -> (3) make regress-java                -> remoting 729/741 (0.9838), Stapler 234/240 (0.9750); precision 100.0% both
regress time C75     -> (3) /usr/bin/time                    -> 808.84 s main agent (67% of 1,200 s); 908.07 s implementer
Go/Python (C59)      -> (4) regress diff                     -> both exit=0; 36 TOTAL; empty diff
source-sink          -> (5) - read: lines                    -> 11 functions (remoting 10, Stapler 1), 11 read lines
rule-test cost C92   -> all 22 files, alone                  -> all pass; slowest poi-sink/09.java 138.60 s (69% of 200 s)
```

The implementer's witness ran on map `15027f38…`. Label review then reworded two exclusion reasons, giving the final map `217fce41…`. The generated files are byte-identical, so the run carries over.

**Recall is unchanged, and it says nothing about this slice.** Neither corpus uses a slice-18 package. Stapler's `@Exported` is `org.kohsuke.stapler.export.Exported`. The 11 source-sink functions are slice 17's, with the same rows, and each was read again.

**Reviews.** Label review: **FIX, then SHIP**. Round 1 said the `CLinker.systemLookup` reason was wrong to say "loading nothing": in jdk-17, `SystemLookup`'s initializer loads the JDK's own `syslookup` library once per JVM. The exclusion stands; only the reason was reworded, along with a `SegmentAllocator*` reason. The reviewer confirmed that the labels match slice 10's `java.lang.foreign` entries, that "no departures" holds, that the C96 code is correct and minimal, and that all 31 fetched-source hashes match. **qa=VERIFIED** on the second run, after two text fixes: a truncated hash and a tdd heading's map label.

## Limits

- **Limits 1, open: chains match by producer name only.** Chains through JDK producer names on a non-JDK receiver give points (`P1.java`). These are sink labels: they can create a source-sink co-location, not hide one. With a single-type import mixed with an on-demand import of the other package, both `MemoryAddress.get` ids fire (`M.java:7`); no compilable file can have that mix. Same-package classes get the JDK ids (`shadow/U.java`).
- **Limits 5: no JDK 14-20 is installed.** The release-specific claims rest on sources fetched from GitHub, and none of that code was run.
- **The 755 vector ids were reviewed by member name**, under one package-wide glob.
- **Limits 2-4, 6:** the typed-only misses (call 2); the collapsed overloads (calls 5, 7, 8); the VaList readers carry no labels (call 9); recall does not measure this slice.
- Judgement calls 1-13 are unconfirmed (C72).

## Judgement calls (C72: confirm or correct each before slice 19)

There are no departures. Decided by rule or precedent, listed for completeness (**bold** = flagged):

- **1** `LibraryLookup.ofPath`/`ofLibrary` are sink/code-eval (they dlopen a library).
- **2 (flagged cost)** `LibraryLookup.lookup`, `SymbolLookup.lookup` and `CLinker.lookup` are sink/code-eval, and the last two are typed-only. So `CLinker.systemCLinker().lookup(n)` gets no point, and `SymbolLookup.loaderLookup().lookup(n)` gets slice 10's `java.lang.foreign` id. -> keep the chain forms, and accept that `l.getInstance().lookup(n)` on any singleton becomes code-eval.
- **5 (part)** `MemoryAddress.ofLong`, the raw-address segments and release 18's `MemoryAddress` dereferences are sink/reflection.
- **7 (flagged)** `toJavaStringRestricted` is sink/reflection. Every `toJavaString` gets that raw-read label under the collapsed-overload rule, the bounded segment overloads included. -> exclude `toJavaString`.
- **9** Layouts, bounds-checked access, var handles, scopes, allocators and the VaList builders and readers are excluded. -> map the VaList readers as reflection.
- **10** `StructuredTaskScope` and `ScopedValue` are excluded. -> entrypoint on `fork`.
- **11 (flagged)** The Vector API and `Float16` are excluded, including the vector math library's once-per-JVM, unsteered load (slice-16 Limits 11).
- **12** `jdk.Exported` and `jdk.Exported.value` are excluded.

Open (each follows an earlier slice's call for other ids; choice -> alternative):

- **3 (flagged)** The linker and lookup gates are excluded: `getInstance`, `systemCLinker`, `systemLookup` (despite its once-per-JVM `syslookup` load), `loaderLookup` and `ofDefault`. -> sink/reflection on every restricted method.
- **4 (flagged)** `CLinker.downcallHandle`/`upcallStub` are sink/reflection, as slice 10 decided. -> sink/code-eval, here and in slice 10.
- **5 (part)** `NativeSymbol.ofAddress` and the three `VaList` `ofAddress` forms are sink/reflection. -> map only the restricted methods; exclude `NativeSymbol.ofAddress` as `CFUNCTYPE` is excluded.
- **6 (flagged)** C `malloc`/`free` (`allocateMemory(Restricted)`, `freeMemory(Restricted)`) are sink/reflection, with no Go or Python precedent. -> exclude `allocateMemory` and map only `freeMemory`.
- **8** `MemorySegment.mapFile`/`mapFromPath` are sink/file-write and source/file-read, so a `READ_ONLY` mapping also gets file-write. -> source/file-read only, as `mmap.mmap`.
- **13** The typed-only line: 8 typed-only, 23 not. -> typed-only for every instance entry.

## Next

Slice 19 cross-checks the map against the bundled Opengrep Java rules (`../opengrep/tests/semgrep-rules/java`). Each ambiguous or absent name gets a disposition. Each unique-JDK name the map excludes is read again against its rule's intent (C28, C80). Slice 19 starts after you confirm or correct calls 1-13. Slice 20 then completes and documents the map.

## Recommendation

Continue to slice 19 once you have answered the flagged calls (2, 3, 4, 6, 7 and 11). Two of them carry a stated cost. Under call 2, two chain forms get no point. Under call 7, bounded reads are labelled.

Slice 18 complete: completion commit 47962b2, proof-line commit 727100a (both pushed). The commit also carries C95 (your confirmation of slice 17's calls) and C96 (your "agree" to the blocker, with the C75 fix it describes).
Sources: evidence/slice-18.md (The C96 fix, Files, Counts, Sources read, per-file times, Witness results, Recall, the effectful-primitive and one-level searches, typed-only line and probe, Judgement calls 1-13, source-sink hits read, Label review rounds 1-2, Deviations, tdd, Limits 1-7, Direct witness, Reviews); 04-slices.md slice 18-20 rows, C95, C96; 00-status.md proof line.
Confirm slice 18's judgement calls as listed, or say which to change?
