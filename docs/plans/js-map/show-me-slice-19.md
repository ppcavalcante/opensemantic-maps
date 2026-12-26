## Delivered

Every one of the 1764 `http2` and `quic` ids in `evidence/class-groups.tsv` is now decided, with 0 unreviewed. In untyped code, an http2 server's request listener and stream listener now get request sources and response sinks.

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| http2 | 1,456 | 63 | 1,393 |
| quic | 308 | 8 | 300 |
| total | 1,764 | 71 | 1,693 |

```diff
  maps/javascript.yaml            +71 entries, +65 exclusions (35 exact, 30 globs)
  build/lang/javascript.py        HANDED_OUT / HANDED_PARAM / HANDED_EVENTS / HANDED_FACETS
                                  gain the http2 server classes; no function changed
  tests/tools/test_lang_javascript.py   + class Http2HandedForms (5 tests, red first)
  rules/javascript/poi-{config,entrypoint,guard,sink,source}.yaml   regenerated
  tests/javascript/generated/, coverage/javascript-coverage.json    regenerated
  11 slice 18 rules (net.Server / tls.Server members) handed their http2 forms
  to the matching http2 entries; the 83 http and https rules are byte-identical
```

What Rework 1 changed (label review FIX FIRST, code review):

```diff
- http2.*.event:stream          entrypoint/http-handler + source/http-request
+ http2.*.event:stream          entrypoint/http-handler only               (call 2)
+ IncomingHttpHeaders.%3Apath, %3Amethod, %3Aauthority, %3Ascheme, %3Aprotocol
+                               source/http-request, read in the listener  (call 2)
- ServerHttp2Stream.read        excluded
+ ServerHttp2Stream.read        source/http-request                        (call 3)
- quic onstream, ondatagram, onkeylog, onheaders, ontrailers   mapped
+ the same five slots          excluded, each reason names its role      (call 14)
```

No signatures changed. Coverage of the whole map: `17120 symbols — mapped 703, excluded 7863, unreviewed 8554`.

## Proof

- Decided ids -> witness block (1) -> `0` unreviewed and `1764` decided.
- Generator and rule tests -> `RULE_TEST_SECONDS=300 make check` -> exit 0, `Ran 576 tests` OK, `passed=252 failed=0`, 0 timed out; slowest JS pair 12.72 s of 150.
- Recall -> `make regress-javascript` -> pm2 map 99.1%, +overlay 99.2%; verdaccio map 76.0%, +overlay 97.0%; precision 100%. These match slice 18 field for field, and the regress diff is empty.
- Scans -> 105.0 s (pm2) and 81.6 s (verdaccio), of 900.
- Reviews -> label review FIX FIRST then SHIP; code review SHIP after its MINORs were fixed; security CLEAR twice; qa VERIFIED. All 65 pm2 `source-sink` functions were read again, and none holds a slice 19 point.
- Evidence limit: neither corpus imports http2 or quic. This slice's labels are therefore checked only by the `Http2HandedForms` tests, the generated fixtures and a probe (Limits 7).

## Limits

The `[!]` judgement calls you confirm, with what each costs:

- **1, compatibility API (`Http2ServerRequest`/`Http2ServerResponse`).** These get nothing:
  - a destructured parameter;
  - a listener passed by name;
  - `req.stream.respond(…)` inside a compatibility listener.

  An `allowHTTP1` server labels its HTTP/1 requests with the http2 ids.
- **2, `stream` is entrypoint only; the pseudo-headers are the source (Rework 1).** These get no point:
  - `headers['cookie']` and other header names;
  - a named or destructured listener;
  - a copied `headers`.

  A TS value typed `IncomingHttpHeaders` that holds a client's response headers gets http-request.
- **3, the server stream's members through the stream listener; `ServerHttp2Stream.read` now mapped (Rework 1).** These get no point:
  - a session handed out by the `session` event, whose `stream` listener is not reached;
  - the headers of `respondWithFD`.
- **4, `Http2Stream.event:data`/`trailers` carry both http-request and network.** A TS value typed `Http2Stream`, or typed `ServerHttp2Stream`, gets both labels.
- **7, `ClientHttp2Session.request` is both sink/net-outbound and source/network.** A request whose response is never read is still a source point. In TS, `on('response')` adds a second source point.
- **14, the five quic handler slots are excluded (Rework 1).** Registering a stream, datagram, key-log or header handler gives no point. `onkeylog`'s key log is the one security setting lost.
- **15, `QuicStream.headers` carries two labels; its sends are excluded.** An HTTP/3 request has no sink beyond `quic.connect`, and an HTTP/3 server's response headers get no config point.

Calls 5, 6, 8–13, 16 and 17 have no `[!]`. Their costs include:

- TLS option literals give no config point (Limits 8).
- Server push and the HTTP/2 settings give no point.
- In untyped code, client stream events and `await quic.connect` members get no point (Limits 3, 5).
- The JS rules grew to 481,237 lines (Limits 9).
- Inherited stream rows wait on slice 22 (Limits 6).

## Next

Slice 20 classifies `crypto` (2125 ids). Its entry condition is your confirmation of slice 19's judgement calls (C124).

## Recommendation

Continue. The decision count, rule tests, recall and every review are clean. Rework 1 fixed the one MAJOR, the source on the `stream` registration. What remains are the costs listed above, and none is measured on a corpus. "Continue" confirms calls 1–17 as a C-row before slice 20. Name any call you want re-decided to re-steer.

Slice 19 is complete; its proof line is in `00-status.md`, at commit f6e9efa.

Sources: `evidence/slice-19.md` (Files, Counts, Judgement calls 1–17, Label review, Direct witness, Reviews, Rework 1, Limits 1–10); `00-status.md` (slice 19 proof line); `04-slices.md` rows 19 and 20.

Continue to slice 20, or re-steer?
