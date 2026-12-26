## Delivered

Slice 10 classifies lang, reflection, code loading, scripting and compiler: every one of the 6,785 ids in its 33 packages is mapped or excluded with a reason (294 mapped, 6,491 excluded, unreviewed 0). It was blocked mid-slice and unblocked by C86, which added one generator guard and moved T41 onto a scratch map. Diff from 126ed63 to 554dcdf:

```text
maps/java.yaml                      294 entries (298 labels), 356 exclusions (174 exact, 182 globs); 69 via: [typed]
                                    C57 seeds Runtime.exec, System.getProperty, System.in re-decided and kept
rules/java/poi-*.yaml               regenerated; poi-crypto.yaml new (Math.random, StrictMath.random)
                                    740 rules in 8 role files; sink 20,832 -> 62,001 lines
tests/java/generated/poi-*/0N.java  regenerated; poi-crypto/01.java new
coverage/java-coverage.json         50240 symbols, mapped 708, excluded 9383, unreviewed 40149
build/lang/java.py         (C86)    + shadows(idx, t), _not_shadowed, _unshadowed, _scope:
                                    `pattern-not-inside: import X;` on every java.lang simple-name form;
                                    qualified forms unchanged; 10 of 709 rules changed
                                    (Double, Float, IO, Object, ScopedValue namesakes)
tests/tools/test_lang_java.py (C86) + T49 Shadowing (3 tests) and a scan_ids helper
tests/tools/test_crosscheck_java.py (C86)  T41 runs on a fixed scratch map MAP_TEXT; crosscheck-java.py unchanged
```

No other tool code changed. Go and Python generated files did not move (T26). Labels: sink 219 (reflection 146, code-eval 41), guard/authz 27, sanitizer 23, source 20, propagator 4, crypto/rng 2, entrypoint/event 2, config/permission 1.

The check that failed before C86 and passes now: `import java.io.IO;` + `IO.readln();` gave `[(4, 'poi-java-source-ipc--java-io-IO-readln'), (4, 'poi-java-source-ipc--java-lang-IO-readln')]` (T49 FAIL; `make check` exit=2, `passed=81 failed=1`). With the guard it gives only `java-io-IO-readln`, and T41's 7 failures are `ok` on the scratch map.

## Proof

```text
promise               -> witness (N=10)                           -> observed
coverage              -> (1) coverage.py per package              -> unreviewed 0; mapped + excluded 6785
CI contract           -> (2) make generate && make check          -> exit=0; passed=82 failed=0; timed out 0; Ran 323 tests OK
recall/precision C75  -> (3) make regress-java                    -> remoting 336/341 (0.9853), Stapler 155/158 (0.9810); precision 100.0% both
floor, time           -> (3) floor lines; /usr/bin/time           -> remoting 31/39 (was 28/39), Stapler 8/25; real 256.12 s (bound 1,200 s)
Go/Python (C59)       -> (4) regress diff                         -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                        -> 8 functions (remoting 7, Stapler 1), 8 reads
```

Two new misses: a conditional-expression receiver (`RemoteClassLoader.java:1073`) and a corpus method (`Function.java:469`). Probe fixes: `getTask(..).call()` gave two ids, so both task `call` entries, `String.formatted`/`translateEscapes` and `System.Logger.log` are `via: [typed]`. Label review **FIX, FIX, then SHIP** in round 3 (round 1: `System.out`/`err` had no log-write sink; round 2: `IO.print`/`println`); **qa=VERIFIED** on the third run (the first two failed only on stale numbers).

| source-sink function | source -> sink | verdict |
|---|---|---|
| remoting `ClassFilter.java:202 loadPatternOverride` | `System.getProperty` (204) -> `new FileInputStream(prop)` (218) | real co-location, no defect claimed (unchanged) |
| remoting `Launcher.java:1019 main` | ping `System.getProperty` (1036/1039) ; `System.err.println` constants (1033, 1067) | co-location, no flow (new, from `System.err`) |
| remoting `Launcher.java:933 runWithStdinStdout` | `System.in` (977) ; `System.setOut(System.err)` (972) | co-location, no flow (new); a field read, not a write (Limits 10) |
| remoting `RemoteClassLoader.java:1001 fetchJar` | `Boolean.getBoolean(...DISABLE_JAR_URL_VALIDATOR)` (1008) -> `url.openStream()` (1023) | real co-location, no defect claimed; `@SuppressFBWarnings("URLCONNECTION_SSRF_FD")` |
| remoting `UserRequest.java:141 perform` | `System.getProperty(...".force")` (150) -> `Class.forName(clazz, true, cl)` (161) | real flow, no defect claimed |
| remoting `JnlpAgentEndpointResolver.java:487 getResolvedHttpProxyAddress` | `System.getenv("http_proxy")` (568) -> returned address (572); `getHostName()` (562) | real flow, no defect claimed |
| remoting `JnlpAgentEndpointResolver.java:587 openURLConnection` | `System.getenv("http_proxy")` (602) -> `url.openConnection(proxy)` (610) | real flow, no defect claimed; `@SuppressFBWarnings` |
| Stapler `MetaClassLoader.java:75 createDebugLoader` | `System.getProperty("stapler.resourcePath")` (77) -> `new URLClassLoader(urls)` (84) | real flow, no defect claimed (unchanged) |

## Judgement calls (C72: confirm or correct each before slice 11)

Decided by rule or precedent, listed for completeness: **1** `ProcessBuilder` ctor/`command`/`directory`/`start`/`startPipeline` sink/process-exec | **2** `ProcessBuilder.environment` process-exec only (alt: also source/env) | **4** `Process` streams source/ipc, `getOutputStream`/`outputWriter` process-exec | **6** `Runtime.exec` process-exec | **8** `System.getenv` source/env | **11** `setProperty`/`clearProperty`/`setProperties` excluded | **15** `String.matches` sanitizer/allowlist, typed-only (alt: exclude under D18.6) | **16** `Math.random`/`StrictMath.random` crypto/rng | **18** `Throwable` members excluded | **21** `ClassLoader.findClass` excluded (alt: code-eval) | **22** `ClassLoader` ctor excluded (alt: code-eval) | **23** by-name lookups (`getMethod`, `findVirtual`, `findVarHandle`, ...) sink/reflection | **24** `Method.invoke`, `newInstance`, `MethodHandle.invoke*` sink/reflection | **33** `Thread`, `ThreadLocal`, `ScopedValue`, `Runnable.run`, `setContextClassLoader` excluded | **38** `load`/`loadLibrary`, `SymbolLookup.*` sink/code-eval | **40** `ScriptEngine`/`CompiledScript`/`JSObject.eval`, `compile` sink/code-eval | **42** `getEngineBy*`, `getScriptEngine` excluded (alt: code-eval) | **47** `FileObject` file labels, factories excluded (alt: label factories) | **52** `appendTo*ClassLoaderSearch` sink/code-eval. Decided parts of mixed calls: 13 `parse*`, 14 `format`/`valueOf`/`translateEscapes`, 19 `forName`, 32 `ModuleFinder.of`, 35 reads/writes, 37 `Signal.handle`, 51 the log-write label.

Open (choice -> alternative). **Bold** = flagged:

| # | API(s) | choice | alternative |
|---|---|---|---|
| 3 | redirects; `inheritIO`, `redirectErrorStream` | `redirectInput`/`Redirect.from` file-read; `redirectOutput`/`Error`/`to`/`appendTo` file-write; plumbing excluded | exclude all redirects; or `redirectInput` process-exec |
| 5 | `ProcessHandle.Info.arguments`/`commandLine` | source/cli-arg; `Info.command` excluded | exclude |
| **7** | `System.getProperty`, `getProperties`, `Boolean.getBoolean`, `Integer.getInteger`, `Long.getLong` | source/env (operator configuration); readers add 36 corpus points | source/cli-arg |
| **9** | `System.out`/`System.err` fields; `java.lang.IO.print`/`println` | sink/log-write; **mapping the fields is Java-specific** (Go/Python exclude the handles) | fields excluded, `PrintStream` printing typed on them (not reachable) |
| 10 | `System.inheritedChannel` | source/network | exclude as launcher plumbing |
| 12 | `System.setSecurityManager` | config/permission | exclude the SecurityManager era |
| 13 | `valueOf`, `decode` | sanitizer/type-coerce | exclude `valueOf` as boxing |
| 14 | `formatted`, `translateEscapes` | typed-only | none stated |
| 17 | `StringTemplate` | excluded | propagator/format on `interpolate`/`process` |
| 19 | `loadClass`, `findSystemClass`, `Lookup.findClass` (no init) | sink/code-eval | sink/reflection |
| 20 | `defineClass` (ClassLoader, Lookup, Unsafe), hidden classes, `redefineClasses`, `retransformClasses`, `addTransformer` | sink/code-eval | none stated |
| 25 | every `Field` setter | sink/reflection | follow Go: exclude `setDouble`/`setFloat` |
| **26** | `setAccessible`, `trySetAccessible`, 3 overrides, `privateLookupIn` | sink/reflection; 13 corpus points | config/permission; or exclude |
| **27** | `Proxy`, `InvocationHandler`; **`invokeDefault`** | excluded; `invokeDefault` dispatches through a `Method` | sink/reflection on `newProxyInstance`; `invokeDefault` typed-only |
| **28** | `VarHandle`'s 27 write modes | sink/reflection, **typed-only**; reads excluded | exclude every access mode |
| 29 | `Array.get`/`set`, `Enum.valueOf` | excluded | none stated |
| 30 | `java.lang.constant` incl. `resolveConstantDesc`/`resolveCallSiteDesc` | excluded | resolve methods sink/reflection |
| 31 | `Module.addOpens`/`addExports`/`addReads`, `ModuleLayer.Controller`, `redefineModule` | excluded | config/permission |
| 32 | `ModuleLayer.defineModules*` | sink/code-eval | none stated (`ModuleFinder.of` decided) |
| 34 | `SecurityManager.check*` (24, typed-only), class, `checkAccess` | guard/authz; permissions excluded | exclude all of it |
| 35 | `Unsafe` memory mgmt, `allocateInstance`; offsets/fences/`park` | mapped; excluded | map only reads and writes |
| 36 | `newConstructorForSerialization`/`newInstanceForSerialization` | sink/reflection; hook handles excluded | hook handles sink/deserialize |
| 37 | `SignalHandler` | entrypoint/event (anonymous class only) | none stated |
| 39 | restricted foreign methods, `MemorySegment.ofAddress`, `MemoryAddress` | sink/reflection, accessors typed-only | only the restricted methods |
| 41 | `invokeFunction`/`invokeMethod`, `callMember`, `netscape JSObject.call` | sink/reflection; Nashorn `JSObject.call` excluded | sink/code-eval |
| 43 | Nashorn `ClassFilter`, `exposeToScripts` | sanitizer/allowlist, typed-only | none stated |
| 44 | Nashorn `URLReader` | sink/net-outbound + source/network | none stated |
| 45 | `ClassFile.parse`/`verify`, Nashorn `Parser.parse`; `buildTo`/`buildModuleTo` | file-read, typed-only; file-write | exclude `parse`/`verify` |
| **46** | `JavaCompiler.getTask`, `CompilationTask.call`, `DocumentationTool.getTask`, `DocumentationTask.call`, `Tool.run` | **sink/code-eval** (processors and doclets run); `call` typed-only | **sink/file-write; or exclude** |
| **47** | `FileObject` (listed above as decided) | read/write labels; `getCharContent` gets them via `forSource` too | label the factories |
| 48 | `StandardJavaFileManager.setLocation*` | excluded | sink/code-eval, as `sys.path` |
| 49 | `ProcessingEnvironment.getOptions`; `Processor.process` | source/cli-arg; excluded | entrypoint/event for processors |
| 50 | package-wide exclusions (class-file API, descriptors, language model, Nashorn tree, dynalink, ...) | excluded, one reason each | none stated |
| 51 | `System.Logger.log` | typed-only (`getLogger` chains are JUL/SLF4J) | none stated |
| **53** | `ModuleReader.open`/`read`/`find` | excluded with `java.lang.module.*` | `open`/`read` source/file-read (`JarFile.getInputStream` shape) |
| **54** | `ClassHierarchyResolver.ofClassLoading` | excluded with `java.lang.classfile.*` | sink/code-eval (call 19's line) |
| **55** | slice 8's `java.io.IO.print`/`println`, `Console.printf`/`format`/`writer`, `FileDescriptor.out`/`err` | **stay excluded as slice 8 decided; never among slice 8's calls**, excluded under the reasoning call 9 reversed | correct to sink/log-write before slice 11, matching call 9 |

## Limits

- Limits 1, open: producer chains match by producer name only. Non-JDK `l.getRuntime().exec`, `l.getMethod("m").invoke`, `l.value().getMethod`, `l.getResource("a").delete()` and `forSource(u, s).getCharContent(true)` get slice-10 labels (`Class` has about 90 producers). Kept under slice-8 call 33; none on the corpora.
- Limits 8, open: the guard knows surface types only. A project type named like a `java.lang` type (`import com.example.util.IO;` + `IO.println(s)`) gets the `java.lang` id. It can create but not hide a source-sink function, and it can remove a function from `sink - guard` (Shiro `SecurityManager.checkPermission` gets `java-lang-SecurityManager-checkPermission`).
- Limits 10, open: `System.out`/`err` are field-reference forms, so `System.setOut(System.err)` is a point. A static-import `System.out` in a class that inherits a project field `out` still matches (`Q.java:15`).
- `make check` took 1,185-1,256 s; the slowest file, `poi-sink/01.java`, took 72 s against C83's 300 s.
- Slice 11 must agree on `SecureClassLoader.defineClass` and `AccessController` (Limits 9). Judgement calls 1-55 are unconfirmed (C72). render: not inspected.

## Next

Slice 11, classified: security and crypto (2,656 ids). Under C72 it starts after your answer on calls 1-55. Each answer becomes a row in 04-slices.md, and a correction (call 55 among them) is applied before slice 11.

## Recommendation

Continue: confirm the calls, deciding the flagged ones explicitly. Call 55 is the open consistency question. Calls 9 and 28 are Java-specific choices, and 7, 26, 27, 46-47 and 53/54 have live alternatives. All five witness blocks passed, the label review shipped in round 3, and QA verified.

Slice 10 is complete. The completion commit is 554dcdf; the proof-line commit df5785a has been pushed. C86 (commit af5b25b) unblocked it: T41 now runs on a fixed scratch map, and `build/lang/java.py` gained the `java.lang` shadowing guard (10 rules changed; Double, Float, IO, Object, ScopedValue), tested by T49.

Sources: evidence/slice-10.md (Files, Counts, Witness results, Recall/floor/regress, over-matches fixed, Blockers, Judgement calls 1-55, source-sink hits read, Label review rounds 1-3, Deviations, tdd, Limits, Direct witness, Reviews); 04-slices.md (slice 10 and 11 rows, C85, C86).

Confirm slice 10's judgement calls as listed, or say which to change?
