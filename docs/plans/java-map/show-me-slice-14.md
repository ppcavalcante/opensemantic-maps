## Delivered

Slice 14 classifies CORBA, RMI and naming. Every one of the 4,098 ids in its 44 packages is mapped or excluded with a reason: 152 mapped, 3,946 excluded, unreviewed 0. Signatures are unchanged: no tool code, `build/lang/java.py`, test module or hand fixture changed, and no C75 fix was needed. Diff from 4c0c141 to 2fb1507:

```text
maps/java.yaml                      152 entries (188 labels), 295 exclusions (52 exact, 243 globs); 63 via: [typed]
rules/java/poi-{config,entrypoint,guard,propagator,sink,source}.yaml   regenerated; crypto/sanitizer byte-identical
                                    1415 rules in 8 role files; sink 90,434 -> 121,463, entrypoint 4,078 -> 8,716 lines
tests/java/generated/poi-*/0N.java  10 regenerated; new poi-sink/03.java (sink file past the two-file split, C78)
coverage/java-coverage.json         50240 symbols, mapped 1253, excluded 20425, unreviewed 28562; packages 185/277
docs/plans/java-map/04-slices.md    only row C90 (your confirmation of slice 13's calls)
```

By label: sink 122 (net-outbound 84, deserialize 27, code-eval 11); entrypoint 30 (rpc 25, event 5); source 29 (deserialized 12, network 11, http-request 6); config/tls 3; propagator/format 3; guard/authz 1. Go and Python generated files did not move (T26).

## Proof

```text
promise               -> witness (N=14)                      -> observed
coverage              -> (1) coverage.py per package         -> unreviewed 0; mapped + excluded 4098
CI contract           -> (2) make generate && make check     -> exit=0; passed=84 failed=0; timed out 0; Ran 323 tests OK; 2,200 s
recall/precision C75  -> (3) make regress-java               -> remoting 393/398 (0.9874), Stapler 155/158 (0.9810); precision 100.0% both
floor, time           -> (3) floor lines; /usr/bin/time      -> remoting 33/39, Stapler 8/25 (unchanged); real 521.53-533.74 s (bound 1,200 s)
Go/Python (C59)       -> (4) regress diff                    -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                   -> 8 functions (remoting 7, Stapler 1), unchanged from slice 13
```

**Neither corpus uses these packages.** remoting and Stapler use none of `java.rmi`, `javax.naming`, `javax.rmi`, `javax.management.remote`, `javax.activity` or `org.omg`, and neither has a slice-14 point. Recall is therefore unchanged, and none of the numbers above measures this slice. Only the generated fixtures and the engine probes (`scan-results/probe-14/Q.java`, `R.java`, `P.java`, `shadow/U.java`) check its labels (Limits 10). The CORBA and RMI-activation claims rest on documentation, because JDK 27 no longer ships those modules. `read_Object` also rests on the JDK 8u reference ORB source (Limits 9).

Label review: **SHIP** in round 4, after FIX in rounds 1-3. Every fix was to exclusion-reason text, and no query changed. Regenerating gave byte-identical rules, fixtures and coverage. After round 3 the router flagged a possible loop, and you agreed to one narrow final round. **qa=VERIFIED** on the first run.

## Limits

- **Limits 1, open: chain over-matches.** A chain-kept entry gives its point on a non-JDK producer with the same name (`P.java:91`-`:104`). For example, Apache Camel's `context.getRegistry().bind/lookup/list` gets `java.rmi.registry.Registry` sink/net-outbound (+deserialize on `lookup`). `x.getRegistry().list()` alone makes a `source-sink` function. These labels can create a co-location but cannot hide one.
- **Limits 1, open: shadowing.** Same-package classes `Context` and `Registry` under on-demand imports get the JDK ids (`shadow/U.java:8`, `:9`). Static classes are affected too: `Naming`, `Util` (`Util.loadClass` sink/code-eval), `ORB`, `LocateRegistry`, `RMIClassLoader`. Fixing either is a generator change.
- **Limits 11, watch: rule-test time.** The slowest file, `poi-sink/02.java`, took 170.60 s. That is 57% of the 300 s limit, up from 136.49 s in slice 13. `make check` took 2,200 s. Four classification slices are left (15-18), so lowering `FIXTURE_BUDGET` (within C75's fix scope) is likely needed soon.
- **Limits 6, open for you.** Slice 13's `RowSet.setDataSourceName` (confirmed in C90) is net-outbound only, although its lookup reaches the same deserialization that call 12 labels. Adding sink/deserialize is a map change for you to decide.
- **Limits 2-5, 7.** Typed-only entries miss chains, lambdas and `var` set from a method call. An implicit `super()` gets no point. Receiver state decides some labels. Stub interface calls get no point. LDAP injection has no facet.
- Judgement calls 1-29 are unconfirmed (C72). render: not inspected.

## Judgement calls (C72: confirm or correct each before slice 15)

Decided by rule or precedent (the decided part), listed for completeness:

- **1** The `Registry`/`Naming` client calls are sink/net-outbound (go.yaml L848, L850). **2** `LocateRegistry.getRegistry` is sink/net-outbound (python.yaml L2552). **3** The exports (`UnicastRemoteObject`, `exportObject`, `createRegistry`, `Activatable`, `PortableRemoteObject`) are entrypoint/rpc. **4** `MarshalledObject.get` is sink/deserialize + source/deserialized. **11** The `SslRMIServerSocketFactory` class is config/tls. **19** `StartTlsResponse.setHostnameVerifier`/`setEnabledCipherSuites` are config/tls. **21** `RMIConnectorServer.start` is entrypoint/rpc.

Open (choice -> alternative). **Bold** = flagged:

- **1** Deserialize on `lookup`/`list` only (unfiltered `readObject` reply) -> on all five, or net-outbound only.
- **3** `UnicastRemoteObject.clone` is entrypoint/rpc (it calls `reexport()`).
- **4** The `MarshalledObject` constructor is propagator/format -> exclude.
- **5** `RemoteServer.getClientHost` is source/http-request -> source/network.
- **6** `RMIClassLoader`/`RMIClassLoaderSpi` `loadClass`/`loadProxyClass`/`getClassLoader` and `Util.loadClass` are sink/code-eval -> exclude `RMIClassLoader` as inert from release 24.
- **7 (flagged; refines slice-9 call 14)** A provider carries its API's labels only when a public JDK method hands it out (`RMIClassLoaderSpi`, `Delegate.invoke`, `this_object`, `ValueHandler.readValue`). Other providers are excluded -> map the public hooks (`UtilDelegate.readAny`, `InitialContextFactory.getInitialContext`, `ObjectFactory.getObjectInstance`, ...).
- **8** The 1.1 stub/skeleton plumbing (`RemoteRef.invoke`, ...) is excluded -> `RemoteRef.invoke` sink/net-outbound, typed-only.
- **9** The activation calls to rmid are net-outbound, and `createGroup` is code-eval -> process-exec on `registerGroup`/`setActivationGroupDesc`.
- **10** `RMISecurityManager` is guard/authz -> exclude.
- **11** `SslRMIClientSocketFactory`, `setSocketFactory` and `setLog` are excluded -> `SslRMIClientSocketFactory.createSocket` sink/net-outbound.
- **12 (flagged)** `Context.lookup`/`lookupLink`/`listBindings` and `InitialContext.doLookup` are sink/net-outbound + sink/deserialize -> also sink/code-eval, the classic JNDI-injection label.
- **13** The other naming operations are net-outbound (+source/network on `list`/`getAttributes`/`search`); there is no LDAP facet -> label only the lookup family.
- **14 (flagged)** The `InitialContext`/`InitialDirContext`/`InitialLdapContext` constructors and `init` are sink/net-outbound, so every `new InitialContext()` is a point -> exclude the constructors, or add guard/authn (LDAP login).
- **15 (flagged)** `NamingManager`/`DirectoryManager.getObjectInstance` are sink/code-eval. The continuation helpers are excluded, though `getContinuationContext` runs that path directly -> map both helpers code-eval, or exclude `getObjectInstance`.
- **16** `getReferralContext` is sink/net-outbound -> exclude.
- **17** The naming listeners and `addNamingListener` are entrypoint/event -> exclude.
- **18** `Rdn.escapeValue` is excluded (no facet) -> sanitizer/allowlist, typed-only.
- **20** `SearchControls`, the controls and `ControlFactory` are excluded -> config/header on `setReturningObjFlag`.
- **21 (flagged departure)** `RMIConnector.connect` is net-outbound + deserialize. `RMIServerImpl.newClient` is excluded, though it runs the `JMXAuthenticator` -> guard/authn, typed-only. The guard proper, `JMXAuthenticator.authenticate`, is classified in slice 15.
- **22 (flagged)** `ORB.init` is sink/code-eval under the collapsed-overload rule -> exclude, as slice-12 call 3 did.
- **23** The CORBA server side (POA activations, `Servant`, `DynamicImplementation`, `InvokeHandler`) is entrypoint/rpc; `create_reference*` and policies are excluded.
- **24** The CORBA client side is net-outbound. `object_to_string`, `narrow` and `to_name`/`to_string`/`to_url` are excluded -> net-outbound on `to_*`.
- **25** The DSI `ServerRequest` accessors are source/http-request -> source/network.
- **26** The value decoders are sink/deserialize. The primitive readers, `extract_*` and the CDR writers are excluded -> source/deserialized on `extract_Value`/`extract_Object`; propagator/format on the writers.
- **27** The generated/local CORBA machinery (helpers, holders, stubs, DynAny, interceptors) is excluded wholesale -> source/http-request on the request-info accessors.
- **28 (flagged)** The `Registry` entries keep their chain forms (63 entries are typed-only in all) -> make the five `Registry` entries typed-only (removes the Camel over-match but loses `LocateRegistry.getRegistry(h).lookup(n)`), or typed-only for every instance entry.
- **29 (flagged)** `read_Object` is excluded, though the reference ORB loads and constructs the stub class the IOR names, possibly from its codebase -> sink/code-eval on both ids.

## Next

Slice 15, which classifies management, logging and prefs (2,085 ids), starts after you confirm or correct calls 1-29 (C72).

## Recommendation

Continue to slice 15 once you have answered the flagged calls: 7, 12, 14, 15, 21, 22, 28 and 29. Decide also whether `setDataSourceName` gains sink/deserialize. Plan a `FIXTURE_BUDGET` cut before the slowest file nears 300 s.

Slice 14 complete: completion commit 2fb1507, proof-line commit 1d73162 (pushed); row C90 carried in the same commit.
Sources: evidence/slice-14.md (Counts, Witness results, Recall, Judgement calls 1-29, Label review, Limits 1-12, Direct witness, Reviews); 04-slices.md slice 14 row, C90.
Confirm slice 14's judgement calls as listed, or say which to change?
