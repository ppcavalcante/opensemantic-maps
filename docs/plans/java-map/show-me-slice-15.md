## Delivered

Slice 15 classifies management, logging and prefs. Every one of the 2,085 ids in its 16 packages is mapped or excluded with a reason: 121 mapped, 1,964 excluded, unreviewed 0. There is one generator change, a C75 fix with test T50: the new helper `twins(idx, t)`, and `_not_shadowed` now also returns guards for a subpackage twin's imports. No other tool signature changed. Diff from bacded4 to 52a9327:

```text
maps/java.yaml                      121 entries (149 labels), 224 exclusions (83 exact, 141 globs); 65 via: [typed]
build/lang/java.py                  + twins(idx, t); _not_shadowed adds pattern-not-inside for a subpackage twin's imports
tests/tools/test_lang_java.py       + class SubpackageTwins (two T50 tests)
rules/java/poi-{entrypoint,guard,sink,source}.yaml   regenerated; 1564 rules in 8 role files (1,415 + 149)
                                    config/crypto/propagator/sanitizer byte-identical; guard also gets the twin guard on java.security.Permission
tests/java/generated/poi-*/0N.java  8 regenerated; new poi-sink/04.java (sink past three files, C78)
coverage/java-coverage.json         50240 symbols, mapped 1374, excluded 22389, unreviewed 26477; packages 201/277
docs/plans/java-map/04-slices.md    only row C91 (your confirmation of slice 14's calls)
```

By label: sink 112 (file-write 31, code-eval 21, log-write 19, deserialize 17, net-outbound 12, file-read 7, reflection 5); source 28 (file-read 18, network 5, deserialized 3, cli-arg 1, env 1); entrypoint/rpc 7; guard 2 (authz 1, authn 1). Go and Python generated files did not move (T26).

**Why T50 was needed.** The engine matches an import pattern by path prefix, so the guard `import javax.management.DefaultLoaderRepository;` also held in a file that imports `javax.management.loading.DefaultLoaderRepository`:

```diff
- poi-sink/03.java: Found rule id mismatch ... 'ruleid' annotation with no YAML rule=
+ poi-sink/03.java: 171/171: ✓ All tests passed      (T50: Ran 2 tests ... OK)
```

## Proof

```text
promise              -> witness (N=15, final map d049b886)  -> observed
coverage             -> (1) coverage.py per package        -> unreviewed 0; mapped + excluded 2085
CI contract          -> (2) make generate && make check    -> exit=0; passed=85 failed=0; timed out 0; Ran 325 tests OK (skipped=113)
recall/precision C75 -> (3) make regress-java              -> remoting 716/722 (0.9917), Stapler 217/223 (0.9731); precision 100.0% both
regress time C75     -> (3) /usr/bin/time                  -> real 723.34 s (bound 1,200 s)
Go/Python (C59)      -> (4) regress diff                   -> both exit=0; 36 TOTAL; empty diff
source-sink          -> (5) - read: lines                  -> 11 functions (remoting 10, Stapler 1), 11 read lines
```

**This slice moved recall: both corpora use `java.util.logging`.** Remoting went from 393/398 to 716/722, Stapler from 155/158 to 217/223, and precision stayed at 100%. There are two new kinds of miss:
- remoting `Launcher.java:1043`, a chained `Logger.getLogger(…).log(…)`. This is the typed-only cost (call 28).
- Stapler's `GroovyFacet`, `JellyFacet` and `JSPFacet`, which use a `LOGGER` field inherited from `Facet.java:95` in another file.

The source-sink functions went from 8 to 11, and all were read by hand. The 3 new ones (`ChannelBuilder.<type>`, `Engine.getCacertsKeyStore`, `RemoteInvocationHandler.secSysPropAsNanos`) are real flows, and no defect is claimed: they log properties, trust-store properties and property values. `getCacertsKeyStore` does not log `trustStorePassword`.

**JMX, prefs, management and JFR are not used by either corpus.** Their labels are checked only by fixtures and the probes (`scan-results/probe-15/`). MLet rests on documentation from releases 8–22. DescriptorSupport rests on the jdk-25-ga and jdk8u sources. Neither rests on the pinned JDK (Limits 9, 13).

Label review: **FIX** in round 1, with three blocking findings, all fixed:
- `MBeanServerConnection` `setAttributes`/`createMBean` lacked sink/deserialize.
- `DescriptorSupport`'s XML constructor loads classes in releases 8–25.
- The `StandardEmitterMBean` class was not mapped.

It was **SHIP** in round 2. **qa=VERIFIED** on the second run, after stale rule-test figures were fixed as text.

## Limits

- **Limits 1, open: wrong ids and chain over-matches.**
  - An SLF4J `Logger` in a file that also imports `java.util.logging.*` gets `java.util.logging.Logger.info` (`P4.java:13`).
  - Same-package `Logger`/`Preferences`/`LogManager` classes get the JDK ids (`shadow/U.java:11`-`:14`).
  - Chain-kept entries match non-JDK producers with the same name (`P3.java:55`-`:61`).
- **Limits 12, open: the T50 edge case.** Take a file with `import javax.management.DefaultLoaderRepository; import javax.management.loading.*;`. It loses the correct point and gets only the twin's id. `twins()` finds 11 pairs, including `java.util.Formatter`/`java.util.logging.Formatter`. The reviewer suggests fixing this in slice 16, before `java.util.Formatter` is mapped. The fix is within C75's files.
- **Limits 11, rule-test time is over the trigger.** The slowest file, `poi-sink/02.java`, took 202.77 s. That is 68% of the 300 s limit, up from 171 s, and over the 200 s trigger. `FIXTURE_BUDGET` was not lowered, because `tests/tools/test_generate_java.py:66` pins it.
  - You agreed ("agree", 2026-10-06) to routing update C92. It lets slice 16 retarget that test and lower `FIXTURE_BUDGET` to ≤200 s.
  - C92 is drafted. It goes through one Gate QA pass and your approval before slice 16 starts.
- **Limits 2-10, 13.** These cover:
  - typed-only and inherited-field misses;
  - class entries that match constructors and anonymous classes only;
  - labels that depend on receiver state;
  - no point for logging config read from system properties;
  - no entry point for JMX notifications;
  - prefs labelled at `get`/`put`;
  - MLet classified from documentation;
  - recall that measures `java.util.logging` only;
  - DescriptorSupport's label applying to every constructor.
- Judgement calls 1-29 are unconfirmed (C72). render: not inspected.

## Judgement calls (C72: confirm or correct each before slice 16)

Decided by rule or precedent, listed for completeness:

- **1** The 13 `Logger` log methods are sink/log-write, typed-only (go.yaml L505, python.yaml L1194).
- **3** The `FileHandler` class is sink/file-write. `SocketHandler` is sink/net-outbound. `StreamHandler`/`ConsoleHandler`/`MemoryHandler` are excluded.
- **4 (code-eval part)** `readConfiguration`/`updateConfiguration` are sink/code-eval (dictConfig/fileConfig).
- **7** Formatters, filters, `LogRecord`, `Level`, `ErrorManager` (including `ErrorManager.error`) and the handler settings are excluded.
- **8 (reads/writes)** `Preferences` `get*`/`keys`/`childrenNames` are source/file-read. `put*`/`remove`/`clear`/`removeNode` are sink/file-write. `flush`/`sync` are excluded (winreg).
- **13** `HotSpotDiagnosticMXBean.dumpHeap`/`dumpThreads` are sink/file-write (tracemalloc.Snapshot.dump).
- **17 (registration)** `MBeanServer.registerMBean` is entrypoint/rpc (net/rpc.Register).
- **22 (connect/start)** `JMXConnectorFactory.connect`/`JMXConnector.connect` are sink/net-outbound + deserialize. `JMXConnectorServerMBean.start` is entrypoint/rpc. These are the parents of slice 14's entries (C27(2)).

Open (choice -> alternative). **Bold** = a stated departure or a flag:

- **2 (departure)** `Handler.publish` and its 5 overrides are sink/log-write, typed-only. Python excludes the handler write step (python.yaml L13005, L13010). -> exclude `publish` as Python does.
- **4 (flagged)** `readConfiguration`/`updateConfiguration` also get sink/file-read, by the collapsed-overload rule. Slice-11 call 51 departed from that rule (code-eval only). The cost is `WorkDirManager.java:286`. -> code-eval only.
- **5 (follows slice-12 call 3's departure)** Logger lookup, resource bundles and `getLogManager` are excluded. -> sink/code-eval on `getLogManager`.
- **6** `LogManager.checkAccess` is guard/authz, typed-only. It is empty in the pinned JDK. -> exclude as inert.
- **8 (lookups)** `node`, `userRoot`, `systemRoot` and the node-for-package lookups are excluded. -> sink/file-write on `node`; source/file-read on the lookups.
- **9 (flagged)** `importPreferences` is sink/deserialize + sink/file-write. `exportNode`/`exportSubtree` are excluded. -> source/file-read on the exports, or propagator/format (slice-12 call 18).
- **10** The preference and node change listeners are excluded. -> entrypoint/event.
- **11** `AbstractPreferences` overrides carry `Preferences`' labels. The `*Spi` hooks and `PreferencesFactory` are excluded (slice-14 call 7's line).
- **12** `getSystemProperties` is source/env and `getInputArguments` is source/cli-arg. The fixed-key getters are excluded. -> source/env on those getters too.
- **13 (rest)** `setVMOption`, `DiagnosticCommandMBean`, `HotSpotAOTCacheMXBean.endRecording` and the thread dumps are excluded.
- **14** The JFR writes are sink/file-write: `Recording.dump`/`setDestination`, `RecordingFile.write`, the `dump`s, `copyTo` and `setRecordingOptions`. `Recording.setDumpOnExit`, `Event.commit` and the `FlightRecorder` registry are excluded. -> sink/log-write on `Event.commit`.
- **15** The JFR reads (`RecordingFile`, `readEvent*`, `readAllEvents`, `EventStream.openFile`/`openRepository`) are sink/deserialize (+file-read/source). -> file-read only.
  - **Flagged: `Configuration.create` is sink/file-read only, an exception to slice-12 call 1.** The internal SAX parser fetches no external entity. -> sink/deserialize as call 1.
- **16** The `RemoteRecordingStream` class is sink/net-outbound + deserialize. -> label only `start`.
- **17 (rest)** `createMBean` is entrypoint/rpc + code-eval, and `instantiate` is code-eval. `deserialize` is code-eval by the collapsed-overload rule. -> exclude `deserialize`.
- **18** `MBeanServer.invoke`/`getAttribute(s)`/`setAttribute(s)` are sink/reflection. -> reflection on `invoke` and `setAttribute(s)` only.
- **19 (departure from slice-14 call 1)** `MBeanServerConnection` `invoke`/`getAttribute(s)`/`setAttributes`/`createMBean` are sink/net-outbound + deserialize + source/network. `setAttribute` is net-outbound only. The remaining remote queries stay excluded, because an entry would also label every local `MBeanServer` call. -> map them and accept the local over-labelling.
- **20** `DynamicMBean`, `StandardMBean`, `StandardEmitterMBean` and `RequiredModelMBean` are entrypoint/rpc. -> exclude all four and rely on registration.
- **21 (departure from slice-14 call 17)** `NotificationListener` and every `addNotificationListener` are excluded. -> entrypoint/event.
- **22 (follows slice-12 call 3's departure)** `newJMXConnector`, `newJMXConnectorServer` and `MBeanServerFactory` are excluded.
- **23** `JMXAuthenticator.authenticate` is guard/authn, typed-only. `MBeanServerForwarder` is excluded (D22). -> guard/authz on a forwarder's methods.
- **24** `MLet`/`PrivateMLet`, `addURL`, `loadClass`/`findClass` and the `ClassLoaderRepository`/`DefaultLoaderRepository` `loadClass*` are sink/code-eval. `getMBeansFromURL` is net-outbound + code-eval + deserialize. All of this rests on documentation.
- **25** The monitor, timer, relation and open-MBean packages are excluded package-wide. -> entrypoint/scheduled on `Timer.addNotification`.
- **26 (departure from slice-14 call 2)** The JMX proxies are excluded (`JMX.newMBeanProxy`/`newMXBeanProxy`, `MBeanServerInvocationHandler`, `newPlatformMXBeanProxy`). -> sink/net-outbound on the proxy factories.
- **27** `ObjectName.quote` is excluded (slice-14 call 18).
- **28** 65 entries are typed-only (the `Logger`, `publish` and `Preferences` entries, the guards, `connect`/`start`, `deserialize`, the `dump`s). The JMX and management idioms keep their chain forms. -> typed-only for every instance entry.
- **29 (flagged)** The `DescriptorSupport` class is sink/code-eval for releases 8–25. It fires on every constructor. -> exclude it as removed from release 26.

## Next

Slice 16 classifies util, time, text and beans (6,189 ids). It starts after you confirm or correct calls 1-29 (C72), and after C92 passes Gate QA and gets your approval.

## Recommendation

Continue to slice 16 once you have answered calls 2, 4, 19, 21 and 26, which are departures, and calls 5/22, 9, 15 and 29, which are flagged. Fix Limits 12 in slice 16 before `java.util.Formatter` is mapped.

Slice 15 complete: completion commit 52a9327, proof-line commit 5fa2a90 (pushed). The commit also carries row C91 and the C75 generator fix (T50, red first).
Sources: evidence/slice-15.md (Files, Counts, Witness results, Recall, typed-only line and probe, Judgement calls 1-29, source-sink hits read, Label review, Deviations 1-2, 7, tdd, Limits 1-14, Direct witness, Reviews); 04-slices.md slice 15 row, C91; 00-status.md proof line.
Confirm slice 15's judgement calls as listed, or say which to change?
