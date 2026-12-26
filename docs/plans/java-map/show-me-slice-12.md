## Delivered

Slice 12 classifies XML and web services. Every one of the 3,519 ids in its 48 packages is mapped or excluded with a reason: 82 mapped, 3,437 excluded, unreviewed 0. No tool code changed, and no C75 fix was needed. Diff from e36fec5 to cb2d9af:

```text
maps/java.yaml                      82 entries (172 labels), 268 exclusions (56 exact, 212 globs); 14 via: [typed]
                                    C57 entry javax.jws.WebMethod re-decided and kept entrypoint/rpc (call 14)
rules/java/poi-{entrypoint,guard,propagator,sanitizer,sink,source}.yaml   regenerated; config/crypto byte-identical
                                    1126 rules in 8 role files; sink 62,804 -> 84,167 lines
tests/java/generated/poi-*/0N.java  regenerated; no new fixture file
coverage/java-coverage.json         50240 symbols, mapped 1002, excluded 15262, unreviewed 33976
docs/plans/java-map/04-slices.md    only row C88 (your confirmation of slice 11's calls)
```

Labels: sink 122 (net-outbound 49, file-read 32, deserialize 25, file-write 10, code-eval 5, template-render 1), source 24, sanitizer 11 (type-coerce), propagator 8, entrypoint 6 (rpc), guard 1 (authz). Signatures are unchanged: `build/lang/java.py`, `tests/tools/test_lang_java.py` and the hand fixtures did not change. Go and Python generated files did not move (T26).

## Proof

```text
promise               -> witness (N=12)                      -> observed
coverage              -> (1) coverage.py per package         -> unreviewed 0; mapped + excluded 3519
CI contract           -> (2) make generate && make check     -> exit=0; passed=83 failed=0; timed out 0; Ran 323 tests OK
recall/precision C75  -> (3) make regress-java               -> remoting 393/398 (0.9874), Stapler 155/158 (0.9810); precision 100.0% both
floor, time           -> (3) floor lines; /usr/bin/time      -> remoting 33/39, Stapler 8/25 (unchanged); real 375.92-383.75 s (bound 1,200 s)
Go/Python (C59)       -> (4) regress diff                    -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                   -> 8 functions (remoting 7, Stapler 1), unchanged from slice 11
```

Label review: **FIX, then SHIP** in round 2. The round-1 MAJOR: `Document.normalizeDocument` fetches the DTD or schema the document names when DOMConfiguration validation is on (reproduced on the pinned JDK 27: 0 requests by default, 1 with validation on). It is now mapped file-read + net-outbound (call 29). **qa=VERIFIED** on the third run; the first two failed only on stale evidence text.

The only new XML point on either corpus is remoting `Launcher.loadDom` `:864` (`db.parse(is)`, four labels). Line 862 sets `disallow-doctype-decl`, so this is the hardened parse, and it is not a source-sink function. Stapler has no slice-12 point.

## Limits

- **Limits 1, open.** Producer chains over-match on non-JDK receivers, for example `x.newTransformer().transform(..)` and `l.createConnection().call(m, u)`. A same-package class named `Service` also gets `javax.xml.ws.Service` (`shadow/U.java:6`, `:10`); fixing that is a generator change.
- **Limits 4, open.** A `TransformerHandler`'s output write has no point: `setResult` is excluded and `XMLReader.parse` carries no file-write label.
- **Limits 5/6.** There is no XXE hardening point (call 2) and no XPath-injection facet (call 9).
- **Limits 9.** The removed modules (`java.xml.ws`, `java.xml.bind`, `java.activation`, `java.xml.ws.annotation`) are classified from their documentation only. `createW3CEndpointReference` and the write in `generateSchema` are unconfirmed.
- **Limits 10, watch.** The slowest rule-test file, `poi-sink/01.java`, took 132 s (44% of 300 s), up from 72 s. `make check` took 1,548-1,557 s. Lowering `FIXTURE_BUDGET` is within C75's fix scope.
- Judgement calls 1-30 are unconfirmed (C72). render: not inspected.

## Judgement calls (C72: confirm or correct each before slice 13)

Decided by rule or precedent, listed for completeness:

- **1** Every XML parse (`DocumentBuilder`/`SAXParser`/`XMLReader`/`LSParser.parse`, `createXMLStreamReader`, `unmarshal`, `newSchema`, `Validator.validate`, XPath `evaluate`, ...) is labelled sink/deserialize + file-read + net-outbound (+ source/deserialized). The pinned JDK resolves DTDs and external entities by default. Decided by python.yaml L23816 and the C84/C85 rule. The alternative would depart from that rule: deserialize only.
- **4** Descriptors (`InputSource`, `Source`/`Result`, `LSInput`/`LSOutput`) are excluded, and the consumer carries the labels.
- **5** Tree and stream accessors, SAX handlers and resolvers are excluded.
- **11** (decided part) `unmarshal` deserialize; `Marshaller.marshal` format + file-write; `JAXB.marshal` file-write + net-outbound; `Binder`.
- **12** (decided part) `DatatypeConverter` parsers type-coerce; base64/hex propagator/copy.
- **13** JAXB helper overrides carry the interface labels (C85's protected-method line).
- **25** The 14 enum types are excluded (C69).

Open (choice -> alternative). **Bold** = flagged:

| # | API(s) | choice | alternative |
|---|---|---|---|
| **2** | XXE switches (`setFeature`/`setAttribute`/`setProperty`, ...) | **excluded**, so `parse - hardening` is not queryable (SAX switch decided by Python) | config/header; or a new hardening config facet (two languages have it, but it changes the vocabulary, outside the slices) |
| **3** | factory `newInstance`/`newNSInstance`, `createXMLReader`, `makeParser` | **excluded. DEPARTS from C84/C85** (FactoryFinder loads only subtypes, without initialization) | sink/code-eval |
| 6 | `createXMLStreamReader`/`createXMLEventReader` | labelled at creation; cursors excluded | Go's shape: `next`/`getText` source |
| **7** | `newTransformer`, `newTemplates`, `newTransformerHandler`, `newXMLFilter`, `getTemplates` | **sink/code-eval** (+ stylesheet file-read/net-outbound); the identity `newTransformer()` included | only `newTemplates` |
| **8** | `Transformer.transform` | **five roles**: template-render, deserialize, file-read, net-outbound, file-write | propagator/format, not template-render |
| **9** | XPath `evaluate`/`evaluateExpression` | **labelled for the parse; XPath injection has no facet**; `compile` excluded | exclude all four; or code-eval |
| 10 | `newSchema`, `Validator.validate` | sinks, not sanitizer | sanitizer/allowlist on `validate` |
| 11 | `getResult` (2); `JAXBContext.newInstance` | source/deserialized, typed-only; excluded | -; sink/code-eval |
| 12 | `DatatypeConverterInterface` | excluded | map like `DatatypeConverter` |
| **14** | `@WebService`, `@WebMethod`, `@WebServiceProvider`, `Provider`, `Endpoint.publish`, `createAndPublishEndpoint` | **entrypoint/rpc**; seed `WebMethod` kept | exclude `@WebMethod` |
| **15** | `Service` class, `Service.create`, SPI `getPort`s (`Dispatch.invoke*`, `SOAPConnection.call`/`get` decided) | **sink/net-outbound** (WSDL fetch) | label only the sending calls |
| **16** | JAX-WS handlers, `spi.http`, `Invoker` | **excluded** (D22 middleware) | source/http-request on `HttpExchange` |
| **17** | `WebServiceContext.isUserInRole`; `getUserPrincipal` | **guard/authz, typed-only**; excluded | source/http-request on `getUserPrincipal` |
| 18 | `MessageFactory.createMessage`; `SOAPMessage.writeTo` | deserialize + deserialized; format, typed-only | exclude `createMessage` |
| **19** | `javax.activation`: `MailcapCommandMap(String)`, `MimetypesFileTypeMap(String)`; command map | **unlabelled. DEPARTS from C84/C85**; command map excluded | sink/file-read; code-eval on `getCommandObject`/`getBean` |
| **20** | `CatalogManager.catalog`, `catalogResolver` | **sink/file-read + net-outbound** (an http catalog is fetched) | exclude as call 51 did |
| 21 | `javax.annotation` (`@PostConstruct`, `@PreDestroy`) | excluded package-wide | entrypoint/event |
| **22** | DOM HTML/CSS/StyleSheets (990 ids) | **excluded package-wide** (no JDK implementation) | source/network on `getCookie`/`getReferrer`/`getURL` |
| 23 | `LSSerializer.write`, `writeToURI`, `writeToString` | format + file-write + net-outbound | format only on `write` |
| 24 | typed-only line (14 entries) | other entries keep chain forms (Limits 1) | typed-only for every generic producer |
| 26 | `AsyncHandler`, `Response` | excluded | entrypoint/event |
| 27 | `EndpointReference.readFrom`, `W3CEndpointReference(Source)` | excluded | deserialize + deserialized |
| 28 | `createXMLStreamWriter`/`createXMLEventWriter` | sink/file-write | exclude |
| **29** | `Document.normalizeDocument` | **file-read + net-outbound** (round-1 MAJOR) | exclude, with a reason naming the fetch |
| **30** | `JAXBContext.generateSchema` | **excluded. DEPARTS from call 4** | sink/file-write |

## Next

Slice 13, classified: SQL (1,316 ids). Under C72 it starts after your answer on calls 1-30. Each answer becomes a row in 04-slices.md, and a correction is applied before slice 13.

## Recommendation

Continue, and decide the flagged calls explicitly:

- Calls 3, 19 and 30 are departures. Calls 3 and 19 depart from the C84/C85 rule; call 30 departs from call 4.
- Call 2's hardening facet would be a vocabulary change.
- Calls 7-9, 14-17, 20, 22 and 29 have live alternatives.

All five witness blocks passed, the label review shipped in round 2, and QA verified.

Slice 12 is complete. The completion commit is cb2d9af, which also carries row C88; the proof-line commit 4eaf3af has been pushed.

Sources: evidence/slice-12.md (Files, Counts, Witness results, Recall/floor/regress, typed-only line and probe, Judgement calls 1-30, source-sink hits read, Label review rounds 1-2, Deviations, tdd, Limits, Hashes, Direct witness, Reviews); 04-slices.md (slice 12 and 13 rows, C88).

Confirm slice 12's judgement calls as listed, or say which to change?
