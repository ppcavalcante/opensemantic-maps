## Delivered

Every one of slice 18's 2,306 ids is now decided: 221 mapped, 2,085 excluded, 0 unreviewed (http 47/708, https 27/284, net 13/319, tls 31/462, dns 48/212, dns/promises 32/65, dgram 8/78, url 9/157, querystring 4/13, punycode 2/8). Two more entries, `globalThis.NodeJS.ReadStream.connect` and `WriteStream.connect`, were re-decided from slice 16's globs because C34 (2) required it (Deviations 1). The whole map: 17120 symbols, mapped 632, excluded 6170, unreviewed 10318. The 223 entries carry 238 labels.

| effect | what is mapped | label |
|---|---|---|
| inbound request | `IncomingMessage` `url`, `method`, `headers`, trailers, `event:data`, `read` | source/http-request (+ source/network on the two-meaning members) |
| response writes | `ServerResponse.write`/`end`; `writeHead`, `setHeader` and the other header writers | sink/html-render; config/header |
| outbound | `http`/`https` `request`/`get`, `net.connect`, `net.Socket.connect`, every dns lookup, dgram `send`/`connect`, `http.WebSocket` | sink/net-outbound |
| socket data | `net.Socket`/`tls.TLSSocket` `event:data`, dgram `event:message`, `getPeerCertificate` | source/network |
| servers | `createServer`, `listen`, the request-family and `connection` events | entrypoint/http-handler, entrypoint/event |
| TLS settings | `tls.createSecureContext`, `new https.Agent`, `https.globalAgent`, `tls.DEFAULT_*` | config/tls |
| checks | `net.isIP*`, `BlockList.check`, `validateHeader*`; `tls.checkServerIdentity`, `TLSSocket.authorized` | sanitizer/allowlist; guard/authn |

Rework 1 changed the generator (`build/lang/javascript.py`, C133 (b), red first, six `HandedForms` tests). A request listener's parameters now get points:

```diff
  http.createServer((req, res) => { exec(req.url); res.end(req.url); })
- -> createServer, listen, exec, req.headers
+ -> the source, the sink and the exec on its line
  server.on('request', …) / net.createServer((c) => c.on('data', …))
- -> nothing
+ -> method and write / the network source
```

- **Handed and event forms.** These are new generator forms. Every `[ctor, …]` member reaches the parameters of a maker callback, and the listeners of a made server's or ClientRequest's events. Connection listeners get `net.Socket` or `tls.TLSSocket`.
- **Per-holder filter (`HANDED_FACETS`).** A server listener gets only http-request, and a client callback gets only network.
- **Terminal stop.** `net.Socket` members stop at tty and the stdio types, so stdin is not labelled network.
- **Fixtures, under the three amendments you approved.** C137: four ids moved from `ruleid:` lines to `ok:` lines in `tests/javascript/poi-source.{js,ts}`. C138: one line added, `http.get(u, (res) => res.headers['content-type']);`. C139: `B_JS` in `test_feasibility_javascript.py` now passes its listener by name. Before that change, `make check` failed with `FAILED (failures=8, skipped=113)`, for example `'feasibility-deciding deciding ceiling: 100.00% (10/10)' != '… 90.00% (9/10)'`.

No other entry's rule changed, and Go, Python and Java generated files did not move.

## Proof

```diff
- pm2       map      oracle sites 1254, found 1247 -> 99.4%
+ pm2       map      oracle sites 1285, found 1273 -> 99.1%;  precision 100.0%
- pm2       +overlay oracle sites 1254, found 1249 -> 99.6%
+ pm2       +overlay oracle sites 1285, found 1275 -> 99.2%;  precision 100.0%
- verdaccio map      oracle sites  308, found  262 -> 85.1%
+ verdaccio map      oracle sites  363, found  276 -> 76.0%;  precision 100.0%
- verdaccio +overlay oracle sites  308, found  307 -> 99.7%
+ verdaccio +overlay oracle sites  363, found  352 -> 97.0%;  precision 100.0%
```

verdaccio's map-alone recall fell because of its 67 express handlers. Their `req`/`res` have express's types, so only the overlay reaches them. Its 10 +overlay misses are 4 `req.url = …` writes, 4 `res.end` calls where `res` also names other values, and 2 `HttpsProxyAgent` calls. pm2's 5 misses are `process.stdin.on('data')`, which correctly gets no network label.

`source-sink` covers 65 pm2 functions, all read. Two are new, `HttpInterface.js:19` and `WebAuth.js:116`; in both, the source and the sinks are not connected. verdaccio has 0 such functions: its sinks sit beside express's `req.params`/`req.path`, which are outside the surface. No function has a real flow from an external source into a slice 18 sink.

Direct witness at 6fa05d6:
- `RULE_TEST_SECONDS=300 make check` exit 0: 571 tests OK, rule tests `passed=238 failed=0`, 0 timed out, slowest JS pair 9.58 s.
- `make js-test` exit 0: 195 and 131 tests OK.
- The regress diff printed nothing (18 sha256).

Reviews:
- Label review: FIX FIRST, then SHIP.
- Code review: FIX FIRST, then SHIP.
- Security: CLEAR.
- QA round 1: NOT VERIFIED. It found two stale reasons, `https.*Options*` and `tls.*Options*`, which were fixed in e8900f8.
- QA round 2: VERIFIED, no findings.

## Judgement calls (C124)

Confirm or correct each call by its number. The ten calls marked `[!]` are the ones to look at hardest.

1. [!] **Members carry the label, and listener parameters are reached by the handed form.** Cost: a destructured `({ url })` gets no point, and neither does a listener passed by name. express is reached by the overlay only. These are the slice's largest rules.
2. [!] **Openers carry no source.** `createServer` is an entrypoint only, and `request`/`get` are sinks only; the response members carry the source. Cost: `res.pipe(dest)` and async iteration have no id until slice 22.
3. [!] **One type has two meanings (C95).** These are split by member, and by holder in the handed and event forms. Cost: a typed or made IncomingMessage carries both labels, and a typed client `res.url` is an http-request point.
4. [!] **config/tls sits on the settings objects only.** Cost: `https.get(u, { rejectUnauthorized: false })` and `tls.connect({ rejectUnauthorized: false, … })` get no config point.
6. [!] **`write`/`end` are sink/html-render, and the header writers are config/header.** Cost: `res.writeHead(302, { Location: input })` is a config point, not a sink, so it is no `source-sink` pair. A bare `res.end()` is a sink.
7. [!] **`net.Socket.connect` is mapped, and the two stdio rows were re-decided.** Cost: `process.stdin.connect(…)` gives no point. `tty.*.connect` (slice 23) must take the same labels or a `differs:` reason.
8. [!] **`net.Socket.read` and `remoteAddress` are excluded.** Cost: `socket.read()` is no source. verdaccio's 3 `req.socket.remoteAddress` reads get no point, though Go and Python map their equivalents.
9. [!] **Socket `event:data` is source/network.** Cost: pm2's 5 stdin reads, which the oracle names `net.Socket.event:data`, stay in the denominator as misses.
13. [!] **url.** `URL`, `URL.parse`, `resolve` and `format` are propagators; `pathToFileURL` and `URLSearchParams.toString` are sanitizer/encode-url; `url.parse` is excluded. Cost: pm2 `HttpInterface.js:28`'s `urlT.parse(req.url)` gets no point. `pathToFileURL` takes its function out of `sink − sanitizer` without confining anything (`ProcessContainer.js:279`).
16. [!] **`isIP*`, `BlockList.check` and `validateHeader*` are sanitizer/allowlist.** Cost: every caller drops out of `sink − sanitizer`. verdaccio's two (`ip-utils.ts:27`, `:88`) are format checks.

The unflagged calls, as recorded:
- 5: server limits are config/header.
- 10: writes to a connected peer are excluded.
- 11: dgram.
- 12: dns lookups are sinks, and the promise forms of `resolveTxt`/`resolveAny` add a source.
- 14: querystring.
- 15: punycode.
- 17: entrypoints.
- 18: TLS identity.
- 19: keylog.
- 20: the rest of http/https.
- 21: via choices.
- 22: seed `event:data`.
- 23: http/https and dns parity.

## Limits

- 1: Destructured parameters, listeners passed by name, and holders that are no maker's result get no point.
- 6: No corpus measures tls, dgram, dns, a net server or client, the client calls, querystring or punycode. These labels are checked by fixtures and the probe only.
- 7, the time watch: scans took 111.4 and 112.2 s, against 28.5 and 23.9 s in slice 17, about four times as long. User CPU was 1,821.66 s, against 503.00 s. That is still 12.4% and 12.5% of the 900 s watch, so there is no `- c126:` line. If slices 19–23 grow the cost as much, the bound is near. A cheaper event form is a candidate fix, not yet measured.
- 9: A reassigned handler parameter keeps its label.
- 10: An `upgrade` listener's socket gets no point.
- 11: The terminal stop could leave stdin unlabelled if slice 22 maps `stream.Readable.event:data`.
- 12: Some branches are untested, though none changes anything today.
- The others are 2 (inherited rows in slices 19, 22 and 23), 3, 4, 5 and 8.

## Next

Slice 19 classifies `http2` and `quic`, 1,764 ids. Per C124, it waits on your answer to judgement calls 1–23.

## Recommendation

Continue. Every witness passes, precision is 100% on both corpora, and the regress diff is empty. All 65 source-sink functions were read, and QA round 2 is VERIFIED. Calls 1, 3 and 9 decide what the handed forms label. Calls 13 and 16 decide how much `sink − sanitizer` loses. Watch Limits 7 in slice 19.

Status: slice 18 is complete, and its proof line is in 00-status.md (32ca433). Slice 19 is next. Answering "continue" confirms judgement calls 1–23 as recorded. A correction should name the call number.

Sources: evidence/slice-18.md (Files, Counts, Witness results, Recall, Judgement calls, source-sink hits read, Label review, Deviations, Limits, Rework 1, Direct witness, Reviews); 04-slices.md rows 18–19, C137, C138, C139; 00-status.md; show-me-slice-17.md.

Continue to slice 19, or re-steer?
