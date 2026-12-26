## Delivered

Slice 16 classifies util, time, text and beans. Every one of the 6,189 ids in its 19 packages is mapped or excluded with a reason: 162 mapped, 6,027 excluded, unreviewed 0. It also carries two generator changes. The first is C92: T46 now checks the formula, and `FIXTURE_BUDGET` is lowered. The second is a C75 fix of slice-15.md Limits 12, the twin import guard. No tool code changed (`tools`, `Makefile`). Diff from 9e54f77 to c70959f:

```text
maps/java.yaml                      162 entries (166 labels), 300 exclusions (121 exact, 179 globs); 57 via: [typed]
build/lang/java.py                  + parent_twins(idx, t), + _guarded_unshadowed (now called by _typed, _var_new, _reference)
                                    FIXTURE_BUDGET 40,000,000 -> 20,000,000 (C92)
tests/tools/test_lang_java.py       + two T50 tests in class SubpackageTwins
tests/tools/test_generate_java.py   T46 cap test checks fixture_items(n) == max(1, FIXTURE_BUDGET // n)
rules/java/poi-*.yaml               regenerated except poi-config; 1730 rules in 8 role files (1,564 + 166)
tests/java/generated/poi-*/0N.java  regenerated; new poi-sink/05-07.java and poi-source/03.java (C78 split)
coverage/java-coverage.json         50240 symbols, mapped 1536, excluded 28416, unreviewed 20288; packages 220/277
```

By label: crypto 73 (rng 72, hash 1); sink 70 (reflection 50, code-eval 11, deserialize 9); sanitizer 12 (type-coerce 9, allowlist 3); propagator 10 (format 8, copy 2); source 1 (deserialized). Go and Python generated files did not move (T26).

**The checks that failed first.** T50: with `import java.util.Formatter; import java.util.logging.*;`, the generator also gave the twin's id. With `import javax.management.DefaultLoaderRepository; import javax.management.loading.*;`, it gave only the twin's id. T46 failed when the budget was lowered:

```diff
- test_T50_a_single_type_import_wins_over_an_on_demand_import_of_the_twins_package: fails on 2 of 6 files
+ SubpackageTwins + Shadowing: Ran 6 tests ... OK;  probe P3.java:13 gives only java.util.Formatter.format
- FIXTURE_BUDGET = 25_000_000: AssertionError: 63 != 101
+ T46 on the formula: OK; four mutants of fixture_items killed (mut46.py)
```

## Proof

```text
promise              -> witness (N=16, final map bdd5c4d2)   -> observed
coverage             -> (1) coverage.py per package         -> unreviewed 0; mapped + excluded 6189
CI contract          -> (2) make generate && make check     -> exit=0; passed=89 failed=0; timed out 0; Ran 327 tests OK (skipped=113)
recall/precision C75 -> (3) make regress-java               -> remoting 729/741 (0.9838), Stapler 234/240 (0.9750); precision 100.0% both
regress time C75     -> (3) /usr/bin/time                   -> real 801.31 s (bound 1,200 s)
Go/Python (C59)      -> (4) regress diff                    -> both exit=0; 36 TOTAL; empty diff
source-sink          -> (5) - read: lines                   -> 11 functions (remoting 10, Stapler 1), 11 read lines
C92 200 s bound      -> RULE_TEST_SECONDS=200 test-rules.sh -> exit 0, passed=89 failed=0, timed out 0
```

**Recall.** Remoting went from 716/722 to 729/741, and Stapler from 217/223 to 234/240. Precision stayed at 100%. There are 30 new slice-16 points (remoting 13, Stapler 17), and each was read at its line. Remoting's 6 new misses are all chained `p.matcher(x).matches()` calls: the typed-only cost of call 13. Stapler's floor went from 8/25 to 10/25.

**source-sink: still 11 functions, the same as slice 15, all read.** Their source and sink rows are unchanged. The only slice-16 point inside them is `Launcher.java:966`, `new SecureRandom().nextBoolean()` (crypto/rng). It only loads the crypto DLL early to avoid a stdin deadlock, and the value is discarded.

**Rule-test time (C92).** The slowest file was `poi-sink/02.java` at 202.77 s in slice 15. It is now `poi-sink/06.java` at 135.60 s on the final bytes.

**Reviews.** Label review: **FIX, FIX, SHIP**. The code was clean in every round.
- Round 1: `ToolProvider.findFirst` instantiates class-path providers, so it is mapped sink/code-eval. The same ServiceLoader search also mapped `Chronology.of`, `ofLocale` and `getAvailableChronologies`.
- Round 2: `DateTimeFormatter.localizedBy` calls `ofLocale` on every call (`DateTimeFormatter.java:1585`), so it is mapped. A one-level caller search left the build- and module-dependent paths excluded, with stated reasons.

**qa=VERIFIED** on the third run, after stale earlier-map figures were labelled as text.

## Limits

- **Limits 1, open: wrong ids and chain matches.**
  - Single-type imports still lose to an unrelated package: `java.sql.Statement` beside `import java.beans.*` also gets `java.beans.Statement.execute` (`P3.java:12`).
  - Same-package shadowing is still open (`shadow/U.java:9`-`:10`).
  - Chain-kept entries match non-JDK producers with the same name (`P1.java:33`-`:43`).
- **Limits 2, typed-only misses.** These get no point: `p.matcher(s).matches()`, `NumberFormat.getInstance().parse(s)`, and the `run` in `ToolProvider.findFirst("javac").get().run(...)`.
- **Limits 11.** Wrappers of the code-eval lookups are mapped one level out only. Transitive callers further out are not chased.
- **Limits 9.** The jdk8u `Properties` XML claims (call 4) rest on fetched sources. No JDK 8 run was done.
- **Limits 8, rule-test cost.** The slowest file uses 68% of the 200 s bound. A later slice can lower the budget again within C75's files.
- **Limits 7.** Only 10 of the 162 entries have oracle sites. The other 152 are checked by fixtures and probes only.
- **Limits 3-6.** These cover:
  - class entries that match only constructors, anonymous classes and explicit `super(...)`;
  - labels decided by collapsed overloads or receiver state;
  - `XMLDecoder`'s implicit close;
  - no entry point for timers, executors and listeners.
- Judgement calls 1-29 are unconfirmed (C72).

## Judgement calls (C72: confirm or correct each before slice 17)

Decided by rule or precedent, listed for completeness:

- **1** The non-cryptographic generators are crypto/rng with a "NOT cryptographically secure" note, and their chain forms are kept. This covers `Random`, `ThreadLocalRandom`, `SplittableRandom`, `RandomGenerator`, `RandomGeneratorFactory.create` and `Collections.shuffle`. -> map only the draws.
- **2** `UUID.randomUUID` and `ofEpochMillis` are crypto/rng. `nameUUIDFromBytes` is crypto/hash. `fromString` is excluded.
- **3** `Base64.Decoder.decode` and `HexFormat.parseHex` are propagator/copy. The encoders are excluded.
- **9** Timers, executors, futures, `Flow` and in-process events are excluded. The listeners follow slice-15 call 10. -> entrypoint/scheduled on `Timer.schedule*`/`ScheduledExecutorService.schedule*`.
- **11** The collections framework, `Optional`, iterators, `BitSet`, `StringJoiner` and `StringTokenizer` are excluded.
- **16** `MessageFormat.format` is propagator/format. The constructor, `applyPattern` and `parse` are excluded. -> sanitizer/type-coerce or source on `parse`.
- **17** `NumberFormat.parse` and its overrides are sanitizer/type-coerce, typed-only. Date `parse` and every `format` are excluded.
- **18** `Normalizer`, the collators, break iterators, `Bidi` and `ListFormat` are excluded.
- **22** `XMLEncoder.writeObject` is propagator/format, typed-only.

Open (choice -> alternative). **Bold** = a stated departure or a flag:

- **3 (part)** The `fromHexDigit*` parsers are sanitizer/type-coerce, following slice-10 call 13. -> exclude them as character arithmetic.
- **4 (flagged)** Only `Properties.loadFromXML` is labelled (sink/deserialize). `load` and the writers are excluded. -> exclude `loadFromXML` with `load`, or label both.
- **5 (departure from slice-12 call 3)** `ServiceLoader.load`/`loadInstalled` are sink/code-eval. The same rule maps `ToolProvider.findFirst`, the three `Chronology` lookups and `localizedBy`. -> exclude `load` (and those four) as call 3 does.
- **6** `ResourceBundle.getBundle` and `Control.newBundle` are excluded (slice-12 call 3, slice-15 call 5). -> sink/code-eval on `getBundle`, which would reopen slice-15 call 5.
- **7 (departure, following slice-8 call 4)** `Formatter.format` is propagator/format, typed-only. The `Formatter` constructors are excluded, so `new Formatter(userPath)` is no file-write point. -> map the class sink/file-write.
- **8 (departure, following slice-8 call 4)** The `Scanner` constructors and members are excluded. -> map the class sink/file-read.
- **10** `Objects.toString`, `Arrays.toString` and `deepToString` are propagator/format. -> exclude them.
- **12 (flagged)** `java.time` is excluded, apart from the chronology lookups and `localizedBy` (sink/code-eval by call 5). `DateTimeFormatter.parse` on an `appendChronology*` formatter and `ZoneRulesProvider` stay unmapped.
- **13 (departure from `re.Pattern.search` and Go `MatchString`; flagged)** `Pattern.matches`, `Matcher.matches` and `lookingAt` are sanitizer/allowlist, the `Matcher` entries typed-only. `Matcher.find` is excluded. The typed-only cost: 6 of remoting's 12 `Matcher.matches` sites are chained and get no point, including `ClassFilter.java:301`, the class filter's own check. -> map `find` typed-only. Or keep `Matcher.matches`' chain forms, as an exception to slice-8 call 32.
- **14** `newUpdater` is sink/reflection, and the updaters' writes are sink/reflection, typed-only. -> exclude every updater member, or map only `newUpdater`.
- **15** `ToolProvider.run` (typed-only) and `findFirst` are sink/code-eval.
- **19 (departure from Go's math/big, following Python's decimal)** The `BigDecimal`/`BigInteger` classes are sanitizer/type-coerce, and `probablePrime` is crypto/rng. -> exclude both classes with the Go remainder.
- **20** Typed-only line: 57 entries are typed-only and 105 are not. -> typed-only for every instance entry.
- **21 (flagged)** `XMLDecoder.readObject` is sink/deserialize + source/deserialized only, decided by `pickle.loads` and `ObjectInputStream.readObject`. -> add code-eval to all three, which reopens both.
- **23** `Beans.instantiate` and `instantiateChild` are sink/code-eval + deserialize. -> code-eval only.
- **24** `Statement.execute`, `Expression.execute` and `getValue` are sink/reflection, typed-only. -> sink/code-eval for the `Class.forName` and constructor cases.
- **25 (departure from slice-10 call 27)** `EventHandler.create` and `invoke` (typed-only) are sink/reflection. -> exclude both, as call 27 does.
- **26** The `PropertyDescriptor`, `IndexedPropertyDescriptor` and `EventSetDescriptor` classes are sink/reflection. -> exclude them as metadata.
- **27** `Introspector`, `PropertyEditorManager` and `PropertyEditor` are excluded. -> sink/code-eval on `getBeanInfo` and `findEditor`.
- **28** `BeanContextSupport.readChildren`/`deserialize` are sink/deserialize, and `writeChildren`/`serialize` are propagator/format. -> add source/deserialized to `deserialize`.
- **29** Change notification and the bean-context framework are excluded. -> entrypoint/event on `PropertyChangeListener.propertyChange`.

## Next

Slice 17 classifies desktop and UI (18,983 ids): mostly bulk exclusions, with named carve-outs. It starts after you confirm or correct calls 1-29 (C72). Then come slice 18 (incubator and the rest, 1,305 ids), slice 19 (the cross-check) and slice 20 (complete and documented).

## Recommendation

Continue to slice 17 once you have answered the departures (calls 5, 7/8, 13, 19 and 25) and the flagged calls (4, 12, 13's typed-only cost and 21). Call 13's chain cost is the one with a measured price, because it misses the class filter's own check.

Slice 16 complete: completion commit c70959f, proof-line commit 5c83138 (both pushed). The commit also carries C92 (T46 on the formula, `FIXTURE_BUDGET` 20,000,000) and the C75 twin-guard fix (T50, red first).
Sources: evidence/slice-16.md (Files, Counts, Witness results, C92 per-file times, Recall, typed-only line and probe, Judgement calls 1-29, source-sink hits read, Label review rounds 1-3, Deviations 1-2, 6-7, tdd, Limits 1-11, Direct witness, Reviews); 04-slices.md slice 16-20 rows, C92, C93; 00-status.md proof line.
Confirm slice 16's judgement calls as listed, or say which to change?
