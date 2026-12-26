## Delivered

Slice 9 classifies network: every one of the 1,358 ids in its ten packages is mapped or excluded with a reason (167 mapped, 1,191 excluded, unreviewed 0). It adds the first guard entries. No tool code and no `build/` file changed, so signatures are unchanged. Diff from b0c3d3c to 616613a:

```text
maps/java.yaml                 changed: 167 entries (170 labels), 303 exclusions (154 exact, 149 globs); 69 via: [typed]
                               seed jdk.net.UnixDomainPrincipal removed (call 35)
rules/java/poi-{config,entrypoint,propagator,sanitizer,sink,source}.yaml   regenerated
rules/java/poi-guard.yaml      new (generated): the first guard entries
tests/java/generated/          poi-*/01.java regenerated; poi-{config,entrypoint,sink,source}/02.java and
                               poi-guard/01.java new (import-clash split: java.net.http vs jdk.incubator.http)
coverage/java-coverage.json    regenerated: 50240 symbols, mapped 417, excluded 2901, unreviewed 46922
tests/tools/test_lang_java.py  test_T23_seed_map_holds_one_entry_per_kind allows no record entry
                               (red: entry kinds lacked 'record')
docs/plans/java-map/04-slices.md   row C84: slice 8's calls 1-33 confirmed as listed ("continue")
```

Labels: sink 47, source 42, sanitizer 34, entrypoint 27, config 13, guard/authn 5, propagator 2. One map fix came from the engine probe: the nine `jdk.incubator.http` instance entries are `via: [typed]`, because their chains gave twin `HttpResponse.body` points (probe 50 -> 45 points).

## Proof

```text
promise               -> witness (N=9)                           -> observed
coverage              -> (1) coverage.py per package              -> unreviewed 0; mapped + excluded 1358
CI contract           -> (2) make generate && make check          -> exit=0; passed=81 failed=0; timed out 0; 1,266 s
recall/precision C75  -> (3) make regress-java                    -> remoting 172/176 (0.9773), Stapler 46/48 (0.9583); precision 100.0% both
floor                 -> (3) floor lines                          -> remoting 28/39 (was 14/39), Stapler 8/25 (was 3/25); real 314.91 s
Go/Python (C59)       -> (4) regress diff                         -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                        -> 4 functions (remoting 3, Stapler 1), 4 reads
```

The misses are non-JDK producers and fields (`cf.local`, `toResourceURL(..)`, `con.connection`) plus slice 8's `File.getAbsoluteFile`. Label review **FIX, then SHIP** in round 2 (C81); **qa=VERIFIED**.

| source-sink function | source -> sink | verdict |
|---|---|---|
| remoting `ClassFilter.java:202 loadPatternOverride` | `System.getProperty` (204) -> `new FileInputStream(prop)` (218) | real co-location, no defect claimed (unchanged from slice 8) |
| remoting `JnlpAgentEndpointResolver.java:487 getResolvedHttpProxyAddress` | `ProxySelector.getDefault().select(uri)` (496) -> `proxyAddress.getHostName()` (562) | real flow, no defect claimed; no reverse lookup on this path, the DNS query is in the excluded constructor (call 16) |
| remoting `JnlpAgentEndpointResolver.java:587 openURLConnection` | `http.proxyHost` check (601) -> `url.openConnection` (610, 613, 616) | real co-location, no defect claimed; `@SuppressFBWarnings("URLCONNECTION_SSRF_FD")` |
| Stapler `MetaClassLoader.java:75 createDebugLoader` | `System.getProperty("stapler.resourcePath")` (77) -> `new URLClassLoader(urls)` (84) | real flow, no defect claimed |

## Judgement calls (C72: confirm or correct each before slice 10)

Decided by rule or precedent, listed for completeness: **5** response header getters, `getContentType`, `getResponseMessage`, `getErrorStream`, `getContent` source/network; numeric ones excluded | **6** `getOutputStream`, request properties, `setRequestMethod`, redirect policy excluded | **9** `Socket` ctor, `SocketFactory.createSocket`, `SctpChannel.open` sink/net-outbound (collapsed overloads) | **13** `Socket.getOutputStream`, `sendUrgentData`, `ServerSocket.accept`, client `Socket.bind`, `SctpChannel.send`/`bind` excluded | **15** `InetAddress.getByName`/`getAllByName`/`getHostName`/`getCanonicalHostName` sink/net-outbound | **19** address-class checks sanitizer/allowlist, typed-only | **22** `URI.resolve` propagator/concat, typed-only | **23** `URLEncoder.encode` sanitizer/encode-url, `URLDecoder.decode` propagator/copy, `URI` parsers excluded | **25** `HttpServer.create`/`bind`/`start`, `createContext`, `setHandler` entrypoint/http-handler | **27** `HttpExchange` accessors source/http-request, `getResponseHeaders` config/header, `getResponseBody` sink/html-render | **31** `HttpClient.send`/`sendAsync` sink, response `body`/`headers`/`uri`/`sslSession` source/network | **36** `java.net.Authenticator`, cookies, `Proxy` excluded.

Open (choice -> alternative). **Bold** = flagged:

| # | API(s) | choice | alternative |
|---|---|---|---|
| 1 | `URL.openConnection` (+ `URLConnection.connect`, typed) | sink/net-outbound | exclude as constructor; map the implicit connectors |
| **2** | `URL.openStream`, `URL.getContent` | sink/net-outbound + source/network, every scheme; **most remoting sites read `jar:`/`file:` resources** | sink only; source as file-read; or exclude `openStream` |
| **3** | `URL.equals`/`hashCode`/`sameFile` | sink/net-outbound (DNS), typed-only; no DNS on `file:`/`jar:` (`RemoteClassLoader.java:1162`) | exclude as comparisons |
| 4 | `URLConnection.getURL` | source/network (redirect target) | exclude |
| 7 | `JarURLConnection.getManifest`/`getMainAttributes` | source/file-read; rest excluded | exclude all; or source/network |
| 8 | `HttpRetryException.getLocation` | source/network | exclude with the exception type |
| 10 | `ServerSocket` ctor, `createServerSocket` | entrypoint/event | map only `ServerSocket.bind` |
| 11 | `DatagramSocket`/`MulticastSocket` ctors | entrypoint/event (send-only client labelled listener) | exclude; map only `bind` |
| 12 | `Socket.getInputStream` | source/network, keeps chain forms | typed-only (loses `ss.accept().getInputStream()`) |
| **14** | `SocketImpl`, `DatagramSocketImpl` | excluded: abstract hooks the subclass implements (**line vs 24**) | `Socket`'s labels, as slice-8 call 25 |
| 16 | `InetSocketAddress.getHostName`; its ctor | sink/net-outbound; ctor excluded | map the ctor (7 remoting sites) |
| 17 | `InetAddress.isReachable` | sink/net-outbound | exclude |
| 18 | `InetAddress.getLocalHost` | excluded | none stated (Python maps `socket.getfqdn`) |
| 20 | `IDN.toASCII`/`toUnicode` | excluded | propagator/copy |
| 21 | `URI.normalize`/`relativize` | sanitizer/path-normalize, "does NOT confine", typed-only | exclude |
| **24** | `URLClassLoader` ctor, `newInstance`, `addURL`, `findClass` | sink/code-eval: concrete JDK code a subclass calls (**slice 10 must agree**) | exclude ctor; map only `loadClass` in slice 10 |
| 26 | `HttpHandler`; `HttpHandler.handle` | entrypoint/http-handler; `handle` excluded | none stated |
| 27 | `getPrincipal`; `HttpsParameters.getClientAddress` | excluded; source/http-request | source/http-request; exclude both with `getRemoteAddress` |
| 28 | `Authenticator`/`BasicAuthenticator`, `authenticate`, `checkCredentials` | guard/authn, methods typed-only | exclude the classes |
| 29 | `SimpleFileServer.createFileServer`/`createFileHandler` | http-handler + file-read / file-read | none stated |
| 30 | `HttpsConfigurator`, `setHttpsConfigurator`, `HttpsParameters` setters | config/tls (no longer marked decided) | see 39 |
| 32 | file body handlers; `BodyHandlers.limiting` | sink/file-read, file-write; `limiting` excluded | `limiting` as config/header |
| 33 | `buildAsync`; `WebSocket.Listener`, `PushPromiseHandler`, incubator `Multi*` | sink/net-outbound; entrypoint/event | exclude the three listener types |
| 34 | `jdk.incubator.http` twins | `java.net.http` labels, instance entries typed-only | none stated |
| **35** | seed `jdk.net.UnixDomainPrincipal`; `SO_PEERCRED` | both excluded; T23 relaxed (**revert if you keep the record**) | keep the record; `SO_PEERCRED` source/ipc; `user`/`group` guard/authn |
| **36** | `ProxySelector.select` | source/env; over-matches `Foo.of(1).select`, `Sql.of("t").select`, `NO_PROXY.select`, `ProxySelector.of(addr).select` | exclude as routing (first draft) |
| 37 | SCTP connect/receive/send/bind | mapped, typed-only; notification handlers excluded | none stated |
| **38** | `URLStreamHandler.hostsEqual`/`getHostAddress` | excluded: only a handler subclass calls them | sink/net-outbound |
| **39** | `HttpsConfigurator.configure` | config/tls | exclude as internal dispatch |

## Limits

- Limits 1, open: producer chains match by producer name only; non-JDK `getResource(..).openStream()`, `accept().getInputStream()`, `send(..).body()`, `foo.build().send(x)`, `c.with("a").getRequestURI()` and the call-36 `select` lines get slice-9 labels. Kept under slice-8 call 33; none on the corpora.
- Limits 5, open: a lambda handler `createContext("/", e -> …)` gets no point, and neither do `e.getRequestURI()`/`getRequestBody()`/`getResponseBody()` inside it. A fix is a generator change, so a routing decision.
- `make check` took 1,245-1,266 s (875-920 s in slice 8); each file stays under the 300 s limit (C83), but the total grows with the map.
- Slice 10 must agree on `URLClassLoader.findClass` (Limits 8); slice 11's `javax.net.ssl` inherits slice-9 typed forms (Limits 7). The map holds no record entry (Limits 9). Slice 5 limit 2 stays open. Judgement calls 1-39 are unconfirmed (C72). render: not inspected.

## Next

Slice 10, classified: lang, reflection, code loading, scripting and compiler (6,785 ids). Under C72 it starts after your answer on calls 1-39; each answer becomes a row in 04-slices.md, and a correction is applied before slice 10.

## Recommendation

Continue: confirm the calls, deciding the flagged ones explicitly: 35 (record kept or not, with T23), 36's over-matches, 2 and 3's scheme-blind cost, the 14/24 line with 38 and 39, and 24 as slice 10's anchor. All five witness blocks passed, the label review shipped in round 2, and QA verified.

Slice 9 is complete. The completion commit is 616613a; the proof-line commit 0c66d4f has been pushed.

Sources: evidence/slice-9.md (Files, Counts, Witness results, Recall/floor/regress, over-matches fixed, Judgement calls 1-39, source-sink hits read, Label review, Deviations, tdd, Limits, Direct witness, Reviews); 04-slices.md (slice 9 and 10 rows, Slice 9 interfaces, C72, C75, C81, C84).

Confirm slice 9's judgement calls as listed, or say which to change?
