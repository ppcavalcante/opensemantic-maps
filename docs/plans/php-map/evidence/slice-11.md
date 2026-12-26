# Slice 11: classified — group 11, network and URLs

Status: implemented and witnessed (Witness of record, below); qa VERIFIED. sf-implement classified group
11 on 2026-11-22, on branch `php-map` from start commit `755146e` (C144, the user's confirmation
of slice 10's judgement calls). The measured lines below are the witness of record's stage a
(engineering's run beside them where it differs); stage b compared them with it. Counts in this file are after fix round 1 unless
they say otherwise; `## Checks run here` is the record of the first run, and `## Fix round 1`
has its own.

## What was built

- **`maps/php.yaml`**: every one of group 11's 544 ids (`class-groups.tsv`, C97 (3)) is decided:
  **173 mapped, 371 excluded, 0 unreviewed** (175 and 369 before fix round 1, which excluded
  `imap_subscribe` and `imap_unsubscribe`). Ids outside group 11 are unchanged.
  - `files-11/check11.py`, run against `git show 755146e:maps/php.yaml`, prints each bound:
    544 ids, 0 unreviewed; every one of the map's 85 exclusion globs covers the ids of one group
    only (59 group 8, 19 group 10, 7 group 11); no id outside group 11 changed its disposition,
    labels or reason; no group-11 entry has the seed marker (`check11.out`).
  - Exclusions: 79 lines, 72 exact ids and 7 globs. The globs are whole-package remainders
    where the package is all group 11 (`curl.*`, `ftp.*`, `imap.*`, `snmp.*`, `soap.*`,
    `sockets.*`, `uri.*`; the surface's per-package totals equal group 11's). No package glob
    sits beside a class glob of the same package; a mapped id wins over any glob
    (`build/coverage.py:27`).
  - The header comment now says slice 11 decided group 11 and groups 12-15 stay unreviewed.
- **Generated** by `make generate`: `rules/php/poi-{sink,source,sanitizer,config,propagator,entrypoint}.yaml`,
  `tests/php/generated/` (the same six roles), `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-sink.php`, `poi-source.php`, `poi-sanitizer.php`,
  `poi-propagator.php`, `poi-config.php` and `poi-entrypoint.php` (extended), the shapes a PHP
  program writes group 11's names in (tdd lines below).
- **`docs/plans/php-map/evidence/files-11/`** (new; Deviations 2): the probes, counts and checks
  the map's notes and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, and talks only
  to listeners it starts on 127.0.0.1 and stops by PID.
  - `net-probe.php` (with `net-router.php`) / `.out`: the registered transports, an http
    `file_get_contents` and `http_get_last_response_headers`, `get_headers`, what `curl_init`,
    `curl_exec` and `curl_getinfo` send and return, `fsockopen`, `SoapClient` in WSDL and
    non-WSDL mode, what `new SNMP` and `get` send, and the URI classes against a base.
  - `tls-probe.php` (with `tls-server.php`) / `.out` (fix round 1): whether `ftp_ssl_connect`
    accepts a self-signed certificate, and `fsockopen` with `udp://`, `unix://`, `tls://` and
    `ssl://`, before and after `stream_context_set_default`.
  - `soap-probe.php` (with the local `soap-probe.wsdl`) / `.out` (fix round 1): what
    `SoapServer::handle` and `SoapClient::__soapCall` build from a peer's `xsi:type`, with a
    classmap, in WSDL and non-WSDL mode, and a DOCTYPE. No network: the server takes the request
    as a string and the client's `__doRequest` returns the reply.
  - `curlfile-probe.php` / `.out` (fix round 1): `CURLFile`'s properties are public and writable.
  - `mail-probe.php` (with `mail-recorder.sh`, a `sendmail_path` stand-in) / `.out`: what
    `mail` and `mb_send_mail` pass to the mail program, and where a CR LF lands;
    `mail-shell.sh`/`.out`: that a shell runs `sendmail_path`.
  - `counts.sh`/`.out`: text counts over the oracle's site lines (URL literals and runtime URLs
    at the `path=` functions, the network stream rows, site lines per group-11 name, the curl
    lines).
  - `curl-forms.php`, `.yaml`, `.sh`, `.out`: the generator's function form against a form that
    reads curl's option constant and, since fix round 1, judgement call 2's D18.8 alternative,
    on a fixture and on both corpora's `curl_setopt` files.
  - `stream-literal.php`, `.sh`, `.out`: the points a literal URL gets with the start commit's
    role files and with the regenerated ones.
  - `net-functions.sh`/`.out`, `snmp-functions.sh`/`.out`: the enclosing functions of the curl
    and socket points, and Cacti's SNMP sites per function.
  - `check11.py`, `cites11.py`, `tally11.py`, `args11.py`, `recall11.py`, each with its `.out`:
    the map's bounds, its cited lines, the counts below, each `args` list beside the stub's
    parameter names, and group 11's rows of the recall tables.
  - `stub-params.php` (slice 10's, its comment only changed) and its output `stub-params.tsv`.
  - `new-functions.tsv`: the functions read here.
- **`docs/plans/php-map/evidence/witness-11.sh`** (new; Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| uri | 121 | 7 | 114 | propagator/concat 6, sanitizer/encode-url 1 |
| imap | 81 | 43 | 38 | source/network 20, sink/net-outbound 19, propagator/copy 1, sanitizer/allowlist 1, sink/deserialize 1, sink/file-write 1 |
| soap | 67 | 13 | 54 | source/network 6, entrypoint/rpc 5, sink/net-outbound 5 |
| snmp | 65 | 22 | 43 | sink/net-outbound 21, source/network 16, sink/file-read 1 |
| curl | 59 | 9 | 50 | sink/net-outbound 3, source/network 3, sink/file-read 2, propagator/copy 1, sanitizer/encode-url 1 |
| standard | 54 | 32 | 22 | sink/net-outbound 17, config/tls 7, source/network 5, sanitizer/encode-url 3, propagator/copy 2, entrypoint/event 1, sink/file-read 1, sink/process-exec 1 |
| sockets | 44 | 13 | 31 | sink/net-outbound 5, entrypoint/event 4, source/network 4 |
| ftp | 37 | 22 | 15 | sink/net-outbound 19, sink/file-read 3, source/network 3, sink/file-write 2, config/tls 1 |
| stream | 15 | 11 | 4 | config/tls 7, sink/net-outbound 4, source/network 4 |
| mbstring | 1 | 1 | 0 | sink/net-outbound 1, sink/process-exec 1 |
| **total** | **544** | **173** | **371** | |

The 173 entries carry 209 labels; 35 entries have more than one, `get_meta_tags` three (the
requests that also return the reply: `curl_exec`, `get_headers`, `get_meta_tags`,
`dns_get_record`, the SNMP get, getnext and walk families, `SoapClient`'s `__soapCall`, `__call`
and `__doRequest`, the four network stream rows; the transfers that also touch a local file:
`ftp_get`, `ftp_nb_get`, `ftp_put`, `ftp_nb_put`, `ftp_append`; `ftp_ssl_connect`; `mail` and
`mb_send_mail`):

- sink 107: net-outbound 94, file-read 7, file-write 3, process-exec 2, deserialize 1;
- source/network 61; config/tls 15;
- propagator 10: concat 6, copy 4; entrypoint 10: event 5, rpc 5;
- sanitizer 6: encode-url 5, allowlist 1.

(`files-11/tally11.py` over the entries whose id `class-groups.tsv` puts in group 11; its last
lines list the multi-label entries and the exclusion lines.)

### Labels by family, with the precedent each follows

- **HTTP clients.** `curl_exec` is sink/net-outbound and source/network, `curl_multi_exec`
  sink/net-outbound, `curl_getinfo` and `curl_multi_getcontent` source/network
  (`net/http.Client.Do`, go.yaml L700; `java.net.http.HttpClient.send`, java.yaml L613;
  `net/http.Response.Body`, go.yaml L769). `curl_init` is sink/net-outbound on its URL
  (judgement calls 2 and 3). `CURLFile` and `curl_file_create` are sink/file-read on the path
  (`HttpRequest.BodyPublishers.ofFile`, java.yaml L615). `get_headers` is sink/net-outbound and
  source/network; `get_meta_tags` also sink/file-read (judgement call 12);
  `http_get_last_response_headers` source/network (`net/http.Response.Header`, go.yaml L771).
- **The network stream rows.** `http://`, `https://`, `ftp://` and `ftps://` are
  sink/net-outbound and source/network, the TLS rows config/tls, the plain socket transports
  excluded (judgement call 1).
- **Sockets.** `fsockopen`, `pfsockopen`, `stream_socket_client`, `socket_connect`,
  `socket_addrinfo_lookup` and `_connect` are sink/net-outbound (`net.Dial`, go.yaml L635;
  `java.net.Socket`, java.yaml L583). The sendto forms are sink/net-outbound, writes to a
  connected socket excluded (judgement call 4). The `socket_*` and `stream_socket_recvfrom`
  reads are source/network (`net.Conn.Read`, go.yaml L634; judgement call 6). Listeners and
  binds are entrypoint/event and accepts excluded (judgement calls 5 and 7). Socket options,
  blocking modes, errors, shutdown and close are excluded.
- **TLS settings.** The stream-context functions, `stream_socket_enable_crypto` and
  `ftp_ssl_connect` are config/tls (`https.Agent`, javascript.yaml L765;
  `ssl.SSLContext.wrap_socket`, python.yaml L2001; `ftplib.FTP_TLS`, python.yaml L798;
  judgement call 8); `ftp_ssl_connect` does not verify the server certificate (judgement call
  20). The context readers are excluded.
- **Name resolution.** The DNS and host lookups are sink/net-outbound, `dns_get_record` also
  source/network; `getservbyname` and `getservbyport` are net-outbound though they read a local
  table (judgement call 18); `gethostname`, `getprotoby*`, `inet_*`, `ip2long`, `long2ip` and
  `net_get_interfaces` are excluded (judgement call 10).
- **Mail.** `mail` and `mb_send_mail` are sink/net-outbound and, on every call,
  sink/process-exec (judgement call 9); `imap_mail` is sink/net-outbound only (judgement calls 9
  and 16).
- **URLs.** The encoders are sanitizer/encode-url, the decoders and `imap_base64`
  propagator/copy, `parse_url` excluded, the URI classes propagator/concat (judgement call 11).
- **Protocol clients.** FTP (calls 15, 20), IMAP (call 16), SNMP (calls 14, 19) and SOAP (calls
  13, 17) follow
  `ftplib`, `imaplib` and `xmlrpc`: requests that change remote state are sink/net-outbound,
  replies source/network, a server's registration entrypoint/rpc, session settings excluded.
  `imap_savebody` is sink/file-write and `snmp_read_mib` sink/file-read on their paths;
  `imap_rfc822_parse_headers` is sink/deserialize (`email.parser.HeaderParser.parsestr`, python.yaml L574) and
  `imap_rfc822_parse_adrlist` sanitizer/allowlist (`net/mail.ParseAddressList`, go.yaml L834).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 143.65 s; load 6.17 / 6.27 / 6.19 before, `uptime` right after 12.10 / 8.33 / 7.01. Engineering's run: real 171.74 s; load 8.40 / 8.35 / 8.71 before, 13.92 / 10.85 / 9.68 after)

The witness of record's stage a: `scan-results/php-map/w11/` (`w11-a.txt`, `php-regress.txt`,
`php-load.txt`), 2026-11-22 04:05:06–04:07:30 CET, on the rules fix round 1's `make generate`
wrote. Its recall totals, over-matches, findings counts and `source-sink` counts equal
engineering's run below. Engineering's run: `scan-results/php-map/fix11/` (`php-regress.txt`,
`regress-load-before.txt`, `php-load.txt`), 2026-11-22 03:06:08–03:09:00 CET, on the rules this
slice's second `make generate` wrote (805.63 s, exit 0; Deviations 5).

- **FreshRSS**: oracle 20.4 s, scan 20.1 s (engineering's run: 21.7 s, 30.3 s) (`4715 findings, 9 errors`); engine errors 9 and
  partial parse 9, as in slices 7-10.
  - map 3593/3830, +overlay 3596/3830 (4720 and 4815 points).
  - Group 11 added 51 oracle sites (3779 → 3830) and the map found all 51
    (`files-11/recall11.out`): the URL encoders and decoders, curl's init, exec and getinfo, and
    `dns_get_record`.
  - Over-matches: map 1, +overlay 92, as slice 10.
  - Floor `0/0` and `0/0`. `source-sink` map 33, +overlay 33.
- **Cacti**: oracle 60.3 s, scan 35.5 s (engineering's run: 62.4 s, 49.4 s) (`8627 findings, 0 errors`); engine errors 0, partial
  parse 0.
  - map 8396/8403, +overlay 8402/8403.
  - Group 11 added 104 sites (8299 → 8403). The map found 103: it missed `snmp.SNMP` at
    `lib/snmp.php:251`, a `new` of the project's subclass `CactiSnmpNativeSession`, and put an
    extra point on the subclass's `extends \SNMP` (`lib/snmp.php:113`); the overlay finds 251
    and keeps the extra (Findings 2).
  - Over-matches: map 3, +overlay 4: slice 10's and the `extends` line.
  - Floor `0/0` and `0/0`. `source-sink` map 242, +overlay 242.

(The per-api misses are the `misses / over-matches` blocks of
`scan-results/php-map/regress/<corpus>/php.recall-{map,overlay}.txt`.)

- recall: freshrss map 3593/3830 93.8%
- recall: freshrss +overlay 3596/3830 93.9%
- recall: cacti map 8396/8403 99.9%
- recall: cacti +overlay 8402/8403 100.0%
- time: oracle freshrss 20.4 s, oracle cacti 60.3 s, scan freshrss 20.1 s, scan cacti 35.5 s, regress 143.65 s, load 12.10/8.33/7.01

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600; `make -pn regress-php`), so no time watch is opened. Both
+overlay lines are above 90.0%, so no recall watch is opened (C103).

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **5**,
FreshRSS 1 and Cacti 4. The +overlay lists are 33 and 242; slice 10's were 32 and 238, and every
function on them is still listed.

- The 5 are listed in `files-11/new-functions.tsv`, keyed as the witness's reads check keys
  them: `"\(.file):\(.function_line)"` and `.function` from
  `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`, less the keys of every
  earlier slice's `- read:` lines (a scratch script that also printed each point's line).
- Each was read at every point line and, where a value reaches a sink, back to where it is set.
  For a network sink the read says whether request input reaches the host or URL and what
  bounds it.
- All 5 are new for one reason: a group-11 net-outbound sink now shares a function with an
  `env`, `http-request` or `ipc` source. The four Cacti ones held only `exec`'s process-exec
  and ipc points before, one call with two roles, which `point()` folds (compose.py L79-L80,
  L91).

- read: freshrss app/Utils/httpUtil.php:320 getCurlResolveInfo — FreshRSS's SSRF guard for a feed fetch: the env source is `getenv('INTERNAL_HOST_ALLOWLIST')` (338), the admin's allowlist, which never reaches a host; the sink is `dns_get_record($host, DNS_A + DNS_AAAA)` (368) on the host `parse_url` takes from the feed or proxy URL the caller passes (`httpGet` 563, 591), the result checked against private and reserved ranges, CIDR and host:port allowlists and NAT64 before it is pinned with `CURLOPT_RESOLVE`. A user-chosen feed host reaches the DNS query (a lookup, no connection); an allowlist entry `*` turns the check off (355). No flow from the env value
- read: cacti lib/snmp.php:305 cacti_snmp_get — the native branch calls `snmpget`, `snmp2_get` or `snmp3_get` (333, 335, 344) on `snmp_format_agent($hostname, $port)` with the device's community or v3 credentials and OID, all parameters from the caller's device record; the other branch runs `path_snmpget` with `exec` (390), host and OID through `cacti_escapeshellarg`, the port forced to an integer (`cacti_snmp_options_sanitize`, 1485), and its output is the ipc source. The two branches are exclusive: the ipc value reaches no SNMP request. No request input in the function; the host is the stored device's. No flow
- read: cacti lib/snmp.php:408 cacti_snmp_get_raw — as `cacti_snmp_get`: native `snmpget`/`snmp2_get`/`snmp3_get` (438, 440, 449) or `exec` of `path_snmpget` (494) with escaped host and OID; the ipc output is returned, never sent. No flow
- read: cacti lib/snmp.php:511 cacti_snmp_getnext — as `cacti_snmp_get` with the getnext family (536, 538, 547) and `path_snmpgetnext` through `exec` (594). No flow
- read: cacti remote_agent.php:128 remote_client_authorized — the remote agent's caller check: the sources are `$_SERVER['REMOTE_ADDR']` (135), the TCP peer (the comment cites GHSA-h96j-8xhc-2p3w for not trusting forwarded headers), validated as an IP; the sinks are `dns_get_record` of each stored poller host name (205), `gethostbyaddr($client_addr)` (212) and `dns_get_record` of the PTR name (229), only after that name is in the stored pollers' list. The peer's address reaches a reverse lookup, bounded by `FILTER_VALIDATE_IP`; the PTR answer is a reply from DNS the peer's owner may control, which no label marks (`gethostbyaddr` is net-outbound only, call 10), and it is used only as a list key and confirmed forward (forward-confirmed reverse DNS). No SSRF: every name looked up is stored or confirmed

## Findings

1. **Group 11 adds no new `source ∩ sink` pair on a request value reaching a connection.** The
   5 new functions pair a DNS lookup or an SNMP request with an env, request or ipc source,
   none feeding the other (Reads). The curl functions (`files-11/net-functions.out`) carry
   net-outbound and source/network points but no default source, so they are not on the
   `source-sink` list; source/network is not in compose.py's EXTERNAL set (L48), so a response
   never joins a sink by default (judgement call 2's cost).
2. **Cacti's native SNMP session gets one point, on its class declaration.** `cacti_snmp_session`
   (`lib/snmp.php:208`) makes `new CactiSnmpNativeSession(…)` (251), a project subclass of
   `\SNMP` declared at 113. The class form matches `extends \SNMP`, so the map's point sits on
   113, outside any function, and the `new` at 251, which the oracle records as `snmp.SNMP`, is a
   map-alone miss; the overlay reaches it. Its requests go through
   `call_user_func_array([$session, $method], $args)` (769), so no `SNMP.get` or `walk` has a site or
   a point. `setSecurity` (286) is excluded (judgement call 14).
3. **No literal network URL is at a `path=` function on either corpus** (`counts.out`), so the
   eleven network stream rows have 0 sites; they are checked by fixtures only. The runtime fetches
   (`help.php:66`, `lib/functions.php:8262`, `scripts/ss_apache_stats.php:39`) keep slice-10 call
   6's file-read points and get no net-outbound (judgement call 1).
4. **Cacti's remote data collector fetch is pinned and range-checked.** Found while measuring
   call 1, not on the `source-sink` list: `lib/functions.php:8262` fetches
   `get_url_type() . '://' . $connect_host . $port . $url` after refusing reserved and loopback
   addresses with `FILTER_FLAG_NO_RES_RANGE` (8220) and connecting to the validated IP with the
   name in the `Host` header and TLS peer name (8234-8247), with the response capped at
   `REMOTE_AGENT_MAX_RESPONSE_BYTES`. RFC 1918 ranges stay allowed by design (8216-8219). Not
   followed further.

### Judgement calls

Each is kept as classified until the user confirms it (C120's per-slice confirmation, as
slices 8-10). The cost names what a query loses or gains; `tools/compose.py`'s default sources
are http-request, cli-arg, env and ipc (L48), so a source/network point joins no default
`source-sink` pair, and a source and a sink with the same line and api are one call (`point()`
L79-L80, L91).

1. **The network stream rows: `http://`, `https://`, `ftp://` and `ftps://` are sink/net-outbound
   and source/network; the seven TLS rows are config/tls; `tcp://`, `udp://`, `unix://` and
   `udg://` are excluded.**
   - A stream row's form matches only a constant at a `path=` argument (C90; `build/lang/php.py`
     `_stream`): a literal, a nowdoc or heredoc, a local, `const` or `self::` constant holding
     one, and `.` of these. A URL with any runtime part reaches no row.
   - Measured on a fixture (`files-11/stream-literal.out`, the start commit's role files against
     the regenerated ones): at the start a literal `file_get_contents('https://…')` got
     `standard.file_get_contents` sink/file-read and source/file-read only, and
     `fopen('http://…', 'r')` `standard.fopen` sink/file-write only; now each line also gets the
     row's sink/net-outbound and source/network, and `stream_socket_client('tls://…')` the
     `tls://` row's config/tls. `file_get_contents($url)`, `file_put_contents($p, 'https://…')`
     (the URL off `path=`) and `file_get_contents('https://…/' . $page)` (a runtime part) get no
     row point, before or after. The hand fixtures hold the same shapes (tdd lines).
   - On the corpora: **0 literal network URLs** at a `path=` function on both (`counts.out` (a)
     and (b): no `stream.http://`…`stream.tlsv1.3://` oracle site). Runtime URLs, read by hand
     from `counts.out`'s `url:` and `runtime:` lines: FreshRSS none (its candidates read local
     files or `php://`); Cacti `help.php:66` (`'https://docs.cacti.net/' . $page` to
     `file_get_contents`), `lib/functions.php:8262` (`get_url_type() . '://' . $connect_host …`
     to `file_get_contents`), `scripts/ss_apache_stats.php:39` (`file_get_contents($url)`), and
     three `fsockopen("udp://$…", …)` lines (`lib/api_automation.php:4359`, `:4438`,
     `lib/functions.php:7311`). The three `file_get_contents` lines keep slice-10 call 6's
     file-read points and no net-outbound; the `fsockopen` lines get `fsockopen`'s own
     net-outbound, whatever the address.
   - Precedent: `urllib.request.urlopen` (python.yaml L2322) and `globalThis.fetch`
     (javascript.yaml L643) are sink/net-outbound and source/network on one call;
     `ssl.SSLContext.minimum_version` (python.yaml L1984) and `wrap_socket` (python.yaml L2001) are config/tls.
   - The TLS rows choose TLS and its versions (`sslv3://` and `tlsv1.0://` a broken or
     deprecated one); all eleven transports are registered on 8.5.12
     (`files-11/net-probe.out` (1)).
   - The plain transports are excluded because the functions that take them carry the label
     whatever the address (`fsockopen`, `pfsockopen`, `stream_socket_client` net-outbound,
     `stream_socket_server` entrypoint/event), as slice 10 excluded `file://` (its call 16).
     As a net-outbound row, `stream_socket_server('tcp://0.0.0.0:80')` would have an outbound
     point on a listener.
   - Cost as classified: a literal `ftp://` at `file_put_contents` carries source/network,
     though nothing is read back; the http rows add nothing for a runtime URL, the common case,
     so `sink/net-outbound` still misses a fetch through `file_get_contents($url)` (slice-10
     call 6). Cost of the alternative (the http rows excluded too): a literal fetch would be a
     file point only.

2. **curl: `curl_exec` and `curl_multi_exec` are sink/net-outbound; `curl_exec` is also
   source/network; `curl_init` is sink/net-outbound on its URL; `curl_setopt` and
   `curl_setopt_array` are excluded.**
   - `curl_init($url)` sends nothing (`files-11/net-probe.out` (4)); `curl_exec` sends, and
     returns the body with `CURLOPT_RETURNTRANSFER` or prints it and returns true without it
     (same block).
   - `curl_setopt($h, OPTION, $v)` sets the URL, the body, the headers, the proxy, the TLS
     checks or a file to write by its constant. The generator's function form matches every
     `curl_setopt` call whatever the option. A D18.8 entry reads the constant with no generator
     change: `tricky: true` with a hand-written `match:` (`fmt.Fprintf`, go.yaml L412;
     `build/validate.py` L50 accepts `match:` only with `tricky: true`, and `build/generate.py`
     L129 uses it as the rule's body).
   - `files-11/curl-forms.out` runs three rules on a fixture (lines 5-13) and on both corpora's
     `curl_setopt` files. Over the corpora's 33 `curl_setopt`/`curl_setopt_array` lines:
     - the function form matches all 33;
     - a form for a disabled check (`curl_setopt($H, CURLOPT_SSL_VERIFYPEER, false)`) matches
       none of them, and fixture lines 8, 9 and 11;
     - the D18.8 alternative below matches 7 (fixture lines 8-13; not line 7, the timeout).
   - On the corpora (`counts.out` (c), (d)): FreshRSS 3 `curl_init` (2 with a URL), 8
     `curl_setopt` and 6 `curl_setopt_array` lines, 3 `curl_exec`; Cacti 4 `curl_init` (1 with
     a URL), 17 and 2, 4 `curl_exec`. Each `curl_exec` is in the same function as its
     `curl_init` (`files-11/net-functions.out`: FreshRSS `checkAction`, `httpGet` and
     `cli/health.php`'s file scope; Cacti `fetchCurl`, `secpass_check_pass`, `cacti_http`,
     `plugin_make_github_request`), so call 3's `curl_init` point adds no function.
   - The TLS-option lines, which the D18.8 rule marks (`curl-forms.out`):
     - FreshRSS `updateController.php:234-235` (both checks on);
     - FreshRSS `httpUtil.php:636-637` (both from a feed's `ssl_verify` attribute) and `:639`
       (a cipher list at `SECLEVEL=1`);
     - Cacti `cli/add_site.php:555` (on);
     - Cacti `lib/functions.php:101`, `cacti_http`'s `curl_setopt_array` with
       `CURLOPT_SSL_VERIFYPEER => true` and `CURLOPT_SSL_VERIFYHOST => 2` on lines 106-107.
       The slice's first line count, one line at a time, missed it.
   - Precedent: `net/http.Client.Do` (go.yaml L700) and `java.net.http.HttpClient.send`
     (java.yaml L613) send; `net/http.NewRequest` (go.yaml L1449) is excluded as construction.
     For `curl_init` see call 3.
   - General option setters (with call 8): `stream_context_create`, which takes http and ssl
     options in one array, is config/tls on every call (call 8). `curl_setopt_array`, which
     takes curl's options in one array, is excluded. This map also excludes `ini_set`
     (maps/php.yaml L998), whose directive decides the effect. The stream functions are kept
     because no other function sets a stream's TLS options. curl's TLS options are a few of
     its many, and the D18.8 alternative could mark exactly those.
   - Cost as classified: `CURLOPT_SSL_VERIFYPEER => false` and `CURLOPT_URL` get no point.
     - A function that only builds a handle that another function executes has no
       net-outbound point.
     - A disabled certificate check is in no `config/tls` query: the 7 lines above have no
       point.
   - Alternatives:
     - (a) config/tls on every `curl_setopt` and `curl_setopt_array` (33 corpus lines, 26 of them
       not TLS).
     - (b) net-outbound on every one: a second point beside `curl_exec` in the same function on
       both corpora.
     - (c) A D18.8 config/tls entry on `curl_setopt` and `curl_setopt_array` that matches a call
       setting `CURLOPT_SSL_VERIFYPEER`, `CURLOPT_SSL_VERIFYHOST`, `CURLOPT_SSLVERSION`,
       `CURLOPT_SSL_CIPHER_LIST`, `CURLOPT_PROXY_SSL_VERIFYPEER` or
       `CURLOPT_PROXY_SSL_VERIFYHOST`, whatever the value (`curl-forms.yaml`, rule
       `d18-tls-options`). It needs no generator change.
   - What (c) costs, measured:
     - It marks the 7 lines above whatever the value. Four turn the checks on: FreshRSS 234
       and 235, Cacti 555, and Cacti 101 in an array. FreshRSS 636-637 take a feed's setting,
       and 639 lowers the cipher level.
     - An option held in a variable (`curl_setopt($h, $opt, $v)`) or in an array built before
       the call gets no point.
     - It needs a hand-written fixture: `build/generate.py` L216-L224 refuses a tricky entry
       without one.
     - Recall cannot see it: `tools/recall.py` skips every `match:` entry (L692). The 33
       `curl_setopt` lines would enter no recall denominator, as now with the two excluded. A TLS
       option set in a form the pattern misses would be no miss, and the 26 lines it leaves out
       by design would not count either.
     - Only the fixture and a read of the 7 lines would check it. Recall's lines would not
       change.

3. **Three constructors that send nothing are net-outbound: `curl_init`, `new SNMP`, and
   `SoapClient`'s endpoint options.**
   - `curl_init($url)` and `new SNMP($v, $host, $community)` send nothing
     (`net-probe.out` (4), (7)); each makes a handle whose one fate is requests to the
     destination given, as classification effect-not-constructor allows (`exec.Command`).
     `new SoapClient($wsdl)` does send: it fetches the WSDL at once (`net-probe.out` (6)); with
     a null WSDL it sends nothing until a call.
   - Agreeing: `java.net.URL.openConnection` (java.yaml L592, which does not connect) and
     `xmlrpc.client.ServerProxy` (python.yaml L2552).
   - Disagreeing:
     - `http.client.HTTPConnection` (python.yaml L11130, "stores host/port and does not
       connect") and `net/http.NewRequest` (go.yaml L1449), excluded;
     - closer still, `urllib.request.Request` (python.yaml L22383) and `globalThis.Request`
       (javascript.yaml L1629). Each is excluded as a request object built and not sent, which
       is what `curl_init($url)` makes.
   - Cost as classified:
     - A function with `curl_init($url)` and `curl_exec` has two net-outbound points, and a
       handle made and never run is a point.
     - `curl_init()` with no URL is a point too: the rule matches every call, though the
       destination is set later by `curl_setopt`, which has no point (call 2). That is 4 of the
       7 corpus `curl_init` lines: FreshRSS `app/Utils/httpUtil.php:609`, Cacti
       `cli/add_site.php:543`, `lib/functions.php:85` and `lib/plugins.php:2424`.
   - Cost of the alternative (exclude them): the destination's point moves to `curl_exec` or
     `get`, whose arguments are a handle and an OID, so `args` would name no host.

4. **Writes to a connected socket are excluded; `socket_sendto`, `socket_sendmsg` and
   `stream_socket_sendto` are net-outbound.**
   - `socket_write` and `socket_send` go to the peer `socket_connect` or `socket_accept` chose
     (`socket.SocketType.send`, python.yaml L17424; `net.Socket.write`, javascript.yaml L1985;
     `net.Conn.Write`, under `net.*`'s reason at go.yaml L1444). `fwrite` on an `fsockopen` stream is slice 10's file-write (its call 5).
     The sendto forms name the destination (`socket.SocketType.sendto`, python.yaml L1907;
     `dgram.Socket.send`, javascript.yaml L214).
   - Cost: bytes from input written to a socket give no network point; the connect has one.
     Cacti writes with `socket_write` twice (`lib/ping.php:463`, `lib/rrd.php:264`).

5. **`socket_bind` and `socket_addrinfo_bind` are entrypoint/event.**
   - For a UDP socket bind is the last step before it receives; there is no listen.
     Agreeing: `java.net.DatagramSocket.bind` (java.yaml L528), `java.net.ServerSocket.bind`
     (java.yaml L582), `dgram.Socket.bind` (javascript.yaml L209). Disagreeing:
     `socket.SocketType.bind` (python.yaml L17412), excluded because listen or recvfrom is the
     point.
   - Cost: a client that binds a local address before connecting gets an entry point. Neither
     corpus calls either (`counts.out` (c)).

6. **The socket openers are sink/net-outbound only; their reads are file-read
   (`fsockopen`, `pfsockopen`, `stream_socket_client`), while the sockets extension's reads are
   source/network.**
   - `fread`/`fgets` on an `fsockopen` stream are slice 10's source/file-read (its call 5); no
     form follows the handle. `socket_read`, `socket_recv`, `socket_recvfrom`,
     `socket_recvmsg` and `stream_socket_recvfrom` take a socket only, so they are
     source/network (`socket.SocketType.recv`, python.yaml L1899; `net.Conn.Read`, go.yaml
     L634).
   - Agreeing: `java.net.Socket` (java.yaml L583) and `net.Dial` (go.yaml L635),
     sink/net-outbound only, with the reads labelled apart. Disagreeing: `globalThis.fetch`
     (javascript.yaml L643), both on one call.
   - Cost: bytes read from an `fsockopen` stream are file-read, not network; neither is a default
     source, so `source-sink` does not change either way. On the corpora: Cacti 3 `fsockopen`
     lines, FreshRSS none.

7. **Listeners are entrypoint/event and accepts are excluded.** `socket_listen`,
   `socket_create_listen` and `stream_socket_server` follow `net.Listen` (go.yaml L656) and
   `socket.create_server` (python.yaml L1909); `socket_accept` and `stream_socket_accept` follow
   `socket.socket.accept` (python.yaml L17529). Cost: an accept loop's function has no point
   unless it also listens. Neither corpus listens (`counts.out` (c)).

8. **The stream-context functions are config/tls whatever the options** (`stream_context_create`,
   `stream_context_set_option`, `_set_options`, `_set_default`, `_get_default`, `_set_params`).
   Each rule matches every call: `stream_context_get_default()` with no options is a point as
   well.
   - The ssl options (`verify_peer`, `verify_peer_name`, `allow_self_signed`, `cafile`,
     `crypto_method`) are PHP's TLS settings, and they are set only here. An array literal's keys
     have no generated form (JavaScript (c)); a D18.8 `match:` could read literal keys, as
     call 2's alternative (c) reads curl's constants. Agreeing: `https.Agent` (javascript.yaml
     L765), an options object with TLS and other settings, config/tls on its argument;
     `ssl.create_default_context` (python.yaml L2019).
   - General option setters: against call 2, where `curl_setopt_array`, another general option
     setter, is excluded, as this map's `ini_set` is (maps/php.yaml L998). Call 2 gives the
     difference.
   - `stream_context_set_option`'s `args: [1]` is the wrapper name (`'ssl'`) in its
     four-argument form `(context, wrapper, option, value)`, and the options array in its
     two-argument form. Neither the option nor its value is in `args` (the entry's note).
   - The default context does not reach every stream (`files-11/tls-probe.out` (2)). After
     `stream_context_set_default(['ssl' => ['verify_peer' => false, …]])`:
     - `stream_socket_client('tls://…')` accepted a self-signed certificate;
     - `fsockopen('tls://…')` still refused it.

     So a `_set_default` point does not mean every later TLS socket in the program is
     unverified.
   - Cost: a context with only http options (method, header, timeout) is a config/tls point.
     On the corpora: Cacti 2 `stream_context_create` lines (`help.php:65`,
     `lib/functions.php:8247`), FreshRSS none. The alternative, excluding them, leaves
     `verify_peer => false` with no point at all.

9. **`mail` and `mb_send_mail` are sink/net-outbound on their first four arguments and
   sink/process-exec on every call.**
   - PHP 8.5.12 runs `sendmail_path` through a shell: `x$((1+1))` and `a'b'` in it reached the
     recorder as `x2` and `ab` (`files-11/mail-shell.out`).
   - The mail program starts on every call: in `files-11/mail-probe.out`'s plain case, with no
     fifth argument, the recorder ran.
   - With a fifth argument, each word of `additional_params` reached the mail program's argv
     (`-X/var/x.log`, `-oQ/var/q`), and `;`, `|` and `$( )` started no second command.
   - A CR LF in the extra headers added a `Bcc:` header; in the recipient or the subject it
     became spaces. `mb_send_mail` passed `-f` and `-X` the same way.
   - Agreeing for the send: `smtplib.SMTP.sendmail` (python.yaml L1890), `net/smtp.SendMail`
     (go.yaml L875). The process-exec label has no counterpart in another map: none of their mail
     senders starts a program.
   - Cost: **every `mail()` and `mb_send_mail()` call is a process-exec point**, with or
     without a fifth argument.
     - The rule matches the call whatever its arguments: `args: [4]` is rule metadata
       (`build/generate.py` L133-L135), not a condition.
     - The hand fixture's three-argument `mb_send_mail($to, $subject, $body)`
       (`tests/php/poi-sink.php:338`) carries the process-exec point.
     - A process-exec query lists every function that sends mail, not only those whose
       caller's words reach the command line.
     - Neither corpus calls `mail` or `mb_send_mail` (`counts.out` (c); FreshRSS sends through
       its bundled PHPMailer, `lib/phpmailer/`, which `corpus.yaml` excludes from scope).
   - Alternative: a D18.8 `tricky: true` entry whose `match:` needs a fifth argument
     (`mail($A, $B, $C, $D, $E, ...)`), so process-exec marks only the calls whose
     `additional_params` joins the command line. A plain call, whose program also starts but
     with the administrator's fixed `sendmail_path`, would then be net-outbound only. Recall
     skips `match:` entries (call 2 (c)).
   - **Question for the user: `imap_mail` is net-outbound only.** The review holds that it
     also runs `sendmail_path`. That is unprobed: imap is not in 8.5.12, and the pinned phar's
     stub (`phpstorm-stubs/imap/imap.stub`) does not say which program it starts. If it does,
     a function that sends with `imap_mail` is in no process-exec query while one that sends
     with `mail()` is. The options:
     - process-exec on `imap_mail` as on `mail`, on that unmeasured ground;
     - keep it net-outbound only until measured, as classified (call 16).

10. **DNS lookups are sink/net-outbound; `dns_get_record` is also source/network;
    `getprotobyname`/`getprotobynumber` and `gethostname` are excluded** (`getservbyname` and
    `getservbyport`: judgement call 18).
    - `net.LookupHost`, `LookupAddr`, `LookupMX` (go.yaml L668, L666, L670),
      `socket.gethostbyname` (python.yaml L1913), `java.net.InetAddress.getByName`
      (java.yaml L560), `dns.lookup` (javascript.yaml L231). `net.LookupTXT` (go.yaml L674)
      and `dns/promises.resolveTxt` (javascript.yaml L295) carry source/network: `dns_get_record` returns
      TXT records among others.
    - `getprotobyname` follows `socket.getprotobyname` (python.yaml L17510), excluded.
    - Cost: a lookup is a net-outbound point, so a function that resolves a request's host
      name is in `source ∩ net-outbound` with no connection. On the corpora: Cacti 9
      `gethostbyname`, 4 `gethostbyaddr`, 6 `dns_get_record`; FreshRSS 2 `dns_get_record`.

11. **URL encoders are sanitizer/encode-url, decoders propagator/copy, `parse_url` excluded,
    and the 8.5 URI classes' constructors, `parse` and `resolve` propagator/concat.**
    - `urlencode`, `rawurlencode`, `http_build_query`, `curl_escape` and
      `Uri\WhatWg\url_percent_encode` follow `net/url.QueryEscape` (go.yaml L903),
      `urllib.parse.quote` (python.yaml L2288) and `url.Values.Encode` (go.yaml L908);
      `urldecode`, `rawurldecode` and `curl_unescape` follow `url.QueryUnescape` (go.yaml L904).
      `parse_url` follows `net/url.Parse` (go.yaml L1494) and `urllib.parse.urlparse`
      (python.yaml L22267).
    - `new Uri\WhatWg\Url($u, $base)` and `new Uri\Rfc3986\Uri($u, $base)` resolve against a
      base, and an absolute or scheme-relative input replaces the base host
      (`net-probe.out` (8)). They follow `url.URL` (javascript.yaml L942), the same WHATWG
      algorithm; `resolve` follows `net/url.URL.ResolveReference` (go.yaml L907). Disagreeing:
      `java.net.URI` (java.yaml L2646) and `net/url.Parse` (go.yaml L1494), excluded as
      parsers; neither takes a base.
    - Cost: every `new Url($u)` without a base is a propagator point. The component getters
      and `with*` copies are excluded (`url.URL.*`, javascript.yaml L2246), so a host check is
      no sanitizer. On the corpora: no `uri` use (PHP 8.5); `parse_url` FreshRSS 21, Cacti 13
      sites.

12. **`get_meta_tags` is sink/file-read and sink/net-outbound on its argument, and
    source/network on its result**, against slice-10 call 6, which keeps `file_get_contents` a
    file read. It parses an HTML page's meta tags, so a URL is its common argument; the
    counter-precedent is call 6's own, `javax.imageio.ImageIO.read` (java.yaml L1249), file-read
    and net-outbound. Cost: a local file's tags are labelled network. Neither corpus calls it.

13. **SOAP: client calls are sink/net-outbound and source/network; `SoapServer` and its
    registrations are entrypoint/rpc; `SoapFault`'s fields are excluded.**
    - `SoapClient` (class), `__soapCall`, `__call`, `__doRequest` and `__setLocation` follow
      `xmlrpc.client.ServerProxy`, `Transport.request` and `HTTPConnection.set_tunnel`
      (python.yaml L2552, L2554, L870); `SoapServer`, `handle`, `addFunction`, `setClass` and
      `setObject` follow `xmlrpc.server.SimpleXMLRPCServer`, `handle_request`,
      `register_function` and `register_instance` (python.yaml L2576;
      `CGIXMLRPCRequestHandler.handle_request`, L2564; `SimpleXMLRPCDispatcher`'s, L2569, L2570).
    - `$client->Operation($x)` reaches `__call` implicitly; the method form sees only an explicit
      `->__call(` or `->__soapCall(`, so a WSDL-mode client's calls have no point; the class's
      `new` has one.
    - `SoapFault.faultstring` and `detail` hold a server's text when a call threw, but the class
      is also the program's own error: excluded, as `xmlrpc.client.Fault.faultString`
      (python.yaml L23840). Cost: a fault's server text is no source.
    - What the decode builds (a classmap class the peer names) is judgement call 17; the
      registered handlers get no point (Limits 8).
    - Neither corpus uses SOAP.

14. **SNMP: the get, getnext and walk families are sink/net-outbound on host and OID and
    source/network; the set family net-outbound; `new SNMP` net-outbound (call 3);
    `setSecurity` and the output settings excluded.**
    - On Cacti (`counts.out` (c), 31 site lines): `snmpget` 3, `snmp2_get` 3, `snmp3_get` 3,
      `snmpgetnext`, `snmp2_getnext`, `snmp3_getnext`, `snmprealwalk`, `snmp2_real_walk` 1 each,
      and one `new` of an `SNMP` subclass; 15 are output settings (the `snmp_set_*` functions
      10, `SNMP` property writes 5) and 1 `setSecurity`. Per function
      (`files-11/snmp-functions.out`): `cacti_snmp_get`, `cacti_snmp_get_raw` and
      `cacti_snmp_get_multi` 3 requests each, `cacti_snmp_getnext` 3, `cacti_snmp_walk` 2,
      `cacti_snmp_session` the session's `new`. FreshRSS has none.
    - Cacti's native session requests go through `call_user_func_array([$session, $method], $args)`
      (`lib/snmp.php:769`), which no form reads, so its `SNMP.get`/`walk` have no oracle site and
      no point (Findings 2).
    - No other map has SNMP; the labels follow a session request
      (`imaplib.IMAP4.fetch`, python.yaml L938, source/network) and a set as a write
      (`imaplib.IMAP4.store`, python.yaml L952).
    - `setSecurity` (SNMPv3 auth and privacy protocols and passphrases) is excluded: SNMP's USM
      is not TLS and no facet fits. Cost: a `noAuthNoPriv` session or a DES privacy protocol
      has no point; `snmp3_*` calls carry the same choice in arguments no label names.
    - The requests' `args` count the OID: judgement call 19.

15. **FTP follows `ftplib`**: connect, transfers, deletes, renames and SITE/EXEC commands
    net-outbound (python.yaml L773-L796), listings source/network (`nlst`, `dir`, `mlsd`,
    python.yaml L782, L776, L781), login and navigation excluded (python.yaml L10713, L10705); `ftp_get` is also
    file-write on its local path and `ftp_put` file-read on its local path;
    `ftp_ssl_connect` is also config/tls (`ftplib.FTP_TLS`, python.yaml L798), and does not
    verify the server certificate (judgement call 20). Neither corpus uses ftp.

16. **IMAP follows `imaplib`**: `imap_open` and the mailbox and message changes are
    net-outbound, the fetches and lists source/network, search and mailbox selection
    excluded (python.yaml L931-L955, L11403-L11404); `imap_base64` is propagator/copy
    (`email.base64mime.decode`, python.yaml L563), the quoted-printable and header decoders excluded
    (`quopri.decodestring`, python.yaml L16258; `email.header.decode_header`, python.yaml L8037).
    - `imap_subscribe` and `imap_unsubscribe` are excluded as session plumbing, as
      `imaplib.IMAP4.subscribe` and `unsubscribe` are (python.yaml L11411, L11418). Before fix
      round 1 they were net-outbound and cited `IMAP4.create` and `delete`.
    - The extension was removed in 8.4 and is not in the pinned 8.5.12, so no imap label was
      probed: neither the `/novalidate-cert` flag inside `imap_open`'s mailbox string (no
      generated form reads it), nor what `imap_mail` runs, nor how
      `imap_rfc822_parse_adrlist` returns a malformed entry (its note warns, D18.2).
    - `imap_mail` is net-outbound only, unlike `mail()`: call 9's question.
    - Neither corpus uses imap.

17. **SOAP decoding is not labelled sink/deserialize.** The decode of a peer's XML into typed
    values carries `__soapCall`'s and `__call`'s source/network and `SoapServer.handle`'s
    entrypoint/rpc only.
    - Measured by `files-11/soap-probe.out`, with `$PHP_BIN -n`, each case in its own child and
      no network. The server takes the request as a string, the client's `__doRequest` returns
      the reply, and the classmap is `['Foo' => 'Probe']`.
      - WSDL mode, with a local WSDL whose operation declares its argument and its return
        `xsd:string`. A request whose argument carries `xsi:type="ns:Foo"` reached the function
        as a `Probe` (case 4), and a reply's return came back as one (case 6). `Probe`'s
        constructor did not run, its field held the peer's text, and its `__destruct` ran with
        it.
      - A type the WSDL lacks (`ns:Other`, a class the script declares) was a fault (cases 5
        and 7).
      - Non-WSDL mode: the same XML gave `stdClass` both ways (cases 0-3), the classmap unused.
      - A reply with a DOCTYPE was refused: `DTD are not supported by SOAP` (case 8).
    - So in WSDL mode the peer chooses which of the classmap's classes is built, whatever the
      operation declares, without its constructor. A classmapped class whose destructor acts is
      an object-injection gadget; classes outside the classmap are not reached.
    - Precedent for the label: `xmlrpc.client.Transport.parse_response` (python.yaml L2553) and
      `xmlrpc.client.loads` (python.yaml L2562) are sink/deserialize, an XML-RPC decode;
      `xmlrpc.client.ServerProxy`'s own calls have no call to match (python.yaml L2552).
    - Agreeing with the classified treatment, a call that decodes internally and is not
      deserialize: `xmlrpc.client.Transport.request` (python.yaml L2554, sink/net-outbound and
      source/network) and `xmlrpc.server.CGIXMLRPCRequestHandler.handle_request` (python.yaml
      L2564, entrypoint/rpc); Go's `net/rpc.Client.Call` (go.yaml L848, sink/net-outbound) and
      its `Register`/`ServeConn` family (go.yaml L847-L866, entrypoint/rpc), with the gob decode
      named in the notes only.
    - Cost as classified: no SOAP client's or server's decode is in a sink/deserialize query.
      A classmap that names a class with a destructor is found only by reading.
    - Alternative: sink/deserialize on `__soapCall`, `__call` and `SoapServer.handle`.
      - Every SOAP call would be a deserialize point, as every Python `xmlrpc` decode is.
      - In non-WSDL mode, or with no classmap, the decode builds only `stdClass` and arrays
        (cases 0-3); the label would not tell those apart.
      - The `classmap` option is an options-literal key, which no generated form reads.
      - A WSDL-mode `$client->Op($x)` still has no point (call 13).

18. **`getservbyname` and `getservbyport` are sink/net-outbound, though they read the services
    database, usually the local `/etc/services`** (not probed: no run here watched which
    source the C library read).
    - Agreeing: `socket.getservbyname` and `getservbyport` (python.yaml L1916, L1917) and
      `net.LookupPort` (go.yaml L672, whose note calls it a DNS query), all net-outbound.
    - Disagreeing within this map: `getprotobyname` and `getprotobynumber`, which read the
      protocols database the same way, are excluded, as `socket.getprotobyname` (python.yaml
      L17510) is. The asymmetry is Python's.
    - Cost as classified: a function that maps a service name to a port is a net-outbound point
      with nothing sent, where the database is local. Neither corpus calls either (`grep -rl
      getservby` over both checkouts: no file).
    - Alternative: exclude both, as the protocol lookups are, departing from Python and Go.

19. **The SNMP requests' `args` count the OID.** All 20 SNMP request entries (`SNMP.get`,
    `getnext`, `walk` and `set`, and the 16 `snmp*`, `snmp2_*` and `snmp3_*` request
    functions) list the OID in `args`. The functions also list the host, and the sets the
    value. `new SNMP`, the 21st net-outbound entry, takes no OID and lists the host
    (`files-11/args11.out`).
    - The choice: the OID says what is asked of the agent, not where the request goes. Counted,
      an OID from input makes the request's argument input in an `args`-aware query, though it
      only chooses which value a fixed agent returns, or which one a set writes. `args` is
      rule metadata only (`build/generate.py` L133-L135), and no file under `tools/` reads it,
      so neither choice changes any `tools/compose.py` result; only a consumer of the map's
      metadata outside this repository would see the difference.
    - No other map has SNMP, and the precedent the labels follow, `imaplib.IMAP4.fetch`
      (python.yaml L938), has no `args`.
    - Alternative: the destination only (`args: [0]` for the functions, none for the methods),
      as `net.Dial`'s address. Then an OID or a set's value from input would not show.
    - On Cacti the OIDs come from the caller's device record (Reads, `cacti_snmp_get`).

20. **`ftp_ssl_connect` is config/tls, and it does not verify the server certificate.**
    - Measured by `files-11/tls-probe.out` (1), against a listener on 127.0.0.1 that
      `tls-server.php` runs with a self-signed certificate for `probe.invalid`:
      - `ftp_ssl_connect('127.0.0.1', $port)` returned an `FTP\Connection`;
      - the server saw `AUTH TLS`, completed the handshake, then `PBSZ 0`, `PROT P`, `USER` and
        `PASS`;
      - `ftp_login` returned true.

      The certificate was neither trusted nor for the name connected to, so the password went
      to an unverified peer.
    - The function takes a host, a port and a timeout, and no context (the pinned phar's
      `phpstorm-stubs/ftp/ftp.stub`). No option to turn verification on was found or probed.
    - Agreeing: `ftplib.FTP_TLS` (python.yaml L798) is config/tls, and its note says the server
      certificate and hostname are NOT verified. On the repository's Python 3.14.7 its default
      context is `ssl._create_stdlib_context`, which is `_create_unverified_context`
      (`inspect.getsource` and an identity check, run here).
    - Classified: the labels are unchanged (net-outbound, config/tls). The config/tls note now
      says NOT verified, so a consumer can tell this TLS point from a verifying one by its
      note, in the manner of D18.2's warning notes.
    - Cost: a `config/tls` query lists `ftp_ssl_connect` beside the verifying stream-context
      points with the same label.
    - Alternative: none proposed beyond the note. The roles' vocabulary has no facet for
      unverified TLS, and a new one needs two languages (CLAUDE.md).

## Limits

1. **Most group-11 labels have 0 corpus sites.** Neither corpus uses IMAP, SOAP, FTP, `mail`,
   a socket listener or bind, the URI classes, or a literal network URL at a `path=` function
   (`counts.out`; `recall11.out` lists every group-11 api with a site). Those labels are checked
   by fixtures and probes only.
2. **IMAP was not probed.** The extension was removed in 8.4 and is not in the pinned 8.5.12, so
   its labels rest on the stubs, the manual and `imaplib`'s precedent (judgement call 16).
3. **What the generated forms do not read.** Each item below gets no point from a generated
   rule. A D18.8 entry (`tricky: true` with a hand-written `match:`, as `fmt.Fprintf`, go.yaml
   L412) can read a literal argument with no generator change. None is written; recall skips
   such entries (`tools/recall.py` L692).
   - curl's option constant and value (`CURLOPT_SSL_VERIFYPEER`, `CURLOPT_URL`). Judgement
     call 2 (c) is such an entry, measured.
   - A stream context's literal option keys (`verify_peer => false`; call 8).
   - `imap_open`'s `/novalidate-cert` flag in a literal mailbox string.
   - An SNMPv3 call's literal security level.
   - Whether `mail()` has a fifth argument (call 9's alternative).

   No pattern reads a value known only at run time: a URL with a runtime part (call 1), an
   option constant held in a variable, or what `mail()`'s fifth argument holds.
4. **A project subclass of a surface class** gets the class point on its `extends` line, not at
   its `new`, map alone (Findings 2); the generator's `bases=` walk follows the surface's
   subclasses only.
5. **Dynamic dispatch has no point**: `call_user_func_array([$session, $method], …)` (Cacti's
   SNMP requests) and a WSDL-mode `SoapClient`'s `$client->Operation(…)`, which reaches `__call`
   implicitly (call 13).
6. **Functions read before are not re-read.** Group 11 added network points to functions earlier
   slices read (C105 asks for the new functions only); a new network flow in one of them is
   not in this file's reads.
7. **`curl_exec`'s source/network is on the call whatever `CURLOPT_RETURNTRANSFER` says**;
   without it the body is printed and `true` returned (`net-probe.out` (4)), an html-render the
   map does not label.
8. **A SOAP operation's handlers get no entrypoint and no source** (fix round 1).
   - `SoapServer`, `handle`, `addFunction`, `setClass` and `setObject` are entrypoint/rpc at
     the registration (call 13). The function or class methods registered are called with the
     decoded request's arguments (`soap-probe.out` case 4), but their bodies get no entrypoint
     point and their parameters no source.
   - So `entrypoint − guard` lists the function that registers, not the handler, and
     `source ∩ sink` misses a handler that passes a parameter to a sink.
   - This is Express (d)'s limit for PHP: registrations, not handlers, are marked. A handler
     signature form would be a generator change.

## Deviations

1. **`witness-11.sh`** (new, outside row 11's file list): `witness-10.sh` with N=11, the logs
   named `w11-*` and step (1)'s expected count 544. Nothing else changed (`diff` of the two).
2. **`evidence/files-11/`** (new, outside row 11's file list): the probes, counts and checks the
   map's notes, the reads and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its
   output kept beside it, with no machine path in it.
3. **`04-slices.md` is not edited** (the brief's file list excludes it), as slice 10.
4. **112 tracked files under `tests/javascript/generated/` were deleted in the working tree
   during this slice.** Restated in fix round 1 to what was measured:
   - They are exactly the JS poi-sink (82) and poi-source (30) fixtures. The other 96 tracked
     files there are the roles before `sink` in sorted order: config 22, crypto 26, entrypoint
     20, guard 2, propagator 20 and sanitizer 6 (`git ls-files tests/javascript/generated`,
     counted by role).
   - `build/generate.py` deletes a language's whole fixture directory (L164) and then writes
     its roles in sorted order (L166). A run stopped after `sanitizer` and before `sink` leaves
     this set missing.
   - The likely cause is the first `make generate`, which this slice stopped (Deviations 5).
     Slice 10's commit 112cfce touches no file under `tests/javascript/generated/` (`git show
     --stat`).
   - The later `make generate` runs rewrote them, identical to `HEAD`: the immutability check
     prints `diff=0` and `status=0`.
   - `docs/plans/express-map/.gate-3-review.json` is modified in the working tree and untouched
     by this slice.
5. **A first `make generate` was stopped** (by PID, after about 4 minutes), because
   `stream_context_set_option`'s `args` still overran its two-parameter overload (Checks run
   here). It is the likely cause of Deviations 4. The second run wrote the rules every test and
   the regress here ran on. A third run (Checks run here) followed a note-only change:
   `standard.mail`'s process-exec note had said "through the shell" citing `mail-probe.out`,
   whose "two words" case cannot show it (PHP's ini parser drops the quotes). The note now cites
   `mail-shell.out`, which measures it. Fix round 1's run is the fourth.

## Checks run here

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0 (after the merge and again after the `args` fix).
- `files-11/check11.py` against `git show 755146e:maps/php.yaml` under `pipefail`
  (`check11.out`): (1) 544 ids, mapped 175, excluded 369, unreviewed 0; (2) 85 globs, 59
  covering group 8, 19 group 10 and 7 group 11, none two groups; (3) no id outside group 11
  changed; (4) 0 seed markers in group 11. Exit 0.
- `files-11/args11.py` (`args11.out`; the count line is its stderr): `checked 127 args lists, 0 missing`, exit 0. Its first run
  printed `standard.stream_context_set_option … 2=$option_name|MISSING 3=$value|MISSING`: the
  stub's second signature is `(stream_or_context, options)`. The list is now `[1]`, the options
  array or the wrapper name in both. Every list names the data, the destination or the path,
  never a handle, a context or a flag.
- `files-11/cites11.py` (`cites11.out`): 161 distinct citations, each naming the cited api but
  4 read by hand, each a "departs from" cite of `net/http.NewRequest` (go.yaml L1449),
  `http.client.HTTPConnection` (python.yaml L11130) or `socket.SocketType.bind` (python.yaml
  L17412), all right. The citations in this file were checked the same way (a scratch copy over
  the judgement calls and the label families).
- `make generate` (detached): real 805.63 s, exit 0; load 8.32 / 8.70 / 9.29 before, 7.74 /
  8.74 / 9.06 after (`scan-results/php-map/fix11/generate.log`, `generate-load-before.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 484, excluded 1669, unreviewed 3863
    (slice 10's 309, 1300 and 4407, with group 11's 175 and 369).
  - `git status` after it shows only `rules/php/`, `tests/php/generated/` and
    `coverage/php-coverage.json` among generated paths changed (Deviations 4).
  - After the note-only change (Deviations 5), a third `make generate` (detached): real 703.32 s,
    exit 0; load 4.56 / 6.10 / 7.64 before, 6.29 / 6.38 / 7.09 after
    (`scan-results/php-map/fix11/gen2/`). `rules/php/poi-sink.yaml` holds the new note once; on
    its rules the hand fixtures gave the same counts as below and the PHP rule tests
    `passed=14 failed=0 no-fixture=0` (`fix11/gen2/green-<role>.txt`, `php-rule-tests.txt`);
    `check11.py`, `args11.py`, `cites11.py`, `tally11.py`, step (1) and the immutability check,
    rerun, printed what this section gives. `make php-test` and `make regress-php` ran on the
    second run's rules, which differ from these by that note only.
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file:
  `poi-sink.php` 121/121, `poi-source.php` 47/47, `poi-sanitizer.php` 12/12,
  `poi-propagator.php` 16/16, `poi-config.php` 18/18, `poi-entrypoint.php` 10/10,
  `poi-crypto.php` 2/2 (`fix11/green-<role>.txt`).
- The positives' reds cover every new id a hand fixture annotates (91 of the 211 new rule ids;
  the generated fixtures carry every one): each red's "no YAML rule" list equals the fixture's
  group-11 `ruleid` ids (sink 45, source 19, sanitizer 5, propagator 7, config 7,
  entrypoint 8; a scratch comparison).
- The PHP rule tests (`tools/test-rules.sh`'s loop restricted to `rules/php/`, a scratch copy,
  `--timeout 0`): `passed=14 failed=0 no-fixture=0`, every PHP rule with a positive, real
  7.99 s (`fix11/php-rule-tests.txt`).
- `make php-test` (detached): real 646.16 s, exit 0; `Ran 119 tests … OK (skipped=2)` and
  `Ran 208 tests … OK (skipped=2)`; load 7.86 / 8.50 / 8.93 before, 8.09 / 8.29 / 8.70 after
  (`fix11/php-test.txt`, `php-test-load-before.txt`).
- `make regress-php` (detached, timed): above.
- The probes, rerun after the map was final: `net-probe.php` and `mail-probe.php` exit 0, each
  output byte-identical to the kept `.out`; `mail-shell.sh`, `curl-forms.sh`,
  `stream-literal.sh`, `counts.sh`, `net-functions.sh` and `snmp-functions.sh` exit 0.
- The classification witness's step (1) with N=11 (a scratch copy of its lines,
  `fix11/step1.txt`): `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 544;
  unreviewed ∩ group 11: 0; decided ∩ group 11: 544; seed exit=0 and seed ∩ group 11: 0.
- The immutability check (`fix11/immutability.txt`): `diff=0`, `status=0`.
- The reads' key set: the 5 `- read:` keys above equal `files-11/new-functions.tsv`, and with
  the earlier slices' reads cover both +overlay lists (the witness's reads check, run as a
  scratch copy).
- Backslashes checked with `xxd`: this file holds thirteen `0x5c` bytes, each in a code span and
  meant: two in the witness's jq key (Reads), three in the class name `SNMP` written with its
  leading namespace separator (Measurements, Findings 2), and eight namespace separators in the
  URI class names (judgement call 11 and a tdd line). The map's added lines hold 28, every one a
  namespace separator: two in each of the eleven `uri` ids, two more in each `__construct`
  reason's class name, and two in the `soap.*` reason's internal Sdl and Url class names.
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are runs against scratch rules built by `generate.build(...,
out_root=scan-results/php-map/fix11/out)` from a copy of `maps/php.yaml` without group 11's 175
entries (`scan-results/php-map/fix11/red-<role>.txt`). The negatives' reds are mutant role
files, each the regenerated role file with one rule's guard removed
(`scan-results/php-map/fix11/mut/<name>.yaml`, outputs `mut/red-<name>.txt`). Every green is the
run on the rules `make generate` wrote (`green-<role>.txt`), `opengrep scan --test --timeout 0
--config rules/php/poi-<role>.yaml tests/php/poi-<role>.php`.

Fix round 1 re-ran each of them on its own map and rules, under `scan-results/php-map/fix11/r1/`.
The reds came from a copy without group 11's 173 entries, and the mutants were rebuilt from the
regenerated role files. Every red printed the same rule ids or lines as below, and every green the
same count, so no `tdd:` line changed (Fix round 1, Checks run here).

tdd: hand sink fixture `tests/php/poi-sink.php`, group 11's positives (270-404: `https://`, `http://` and `ftp://` literals at `path=`, the socket openers with literal, interpolated and concatenated addresses, `stream_socket_sendto`, `get_headers`, `get_meta_tags`, curl's init, exec, multi exec, `CURLFile` through `new` and `curl_file_create`, the DNS lookups, `mail` and `mb_send_mail`, `socket_connect`, `socket_sendto`, ftp, imap, SNMP through `new` and the functions, SoapClient through `new` and a typed parameter) — red: against scratch rules from the map without group 11's entries (`scan-results/php-map/fix11/out/`): `[00.44][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-deserialize--imap-imap__rfc822__parse__headers, poi-php-sink-file-read--curl-CURLFile, poi-php-sink-file-read--curl-curl__file__create, poi-php-sink-file-read--ftp-ftp__put, poi-php-sink-file-read--snmp-snmp__read__mib, poi-php-sink-file-read--standard-get__meta__tags, poi-php-sink-file-write--ftp-ftp__get, poi-php-sink-file-write--imap-imap__savebody, poi-php-sink-net-outbound--curl-curl__exec, poi-php-sink-net-outbound--curl-curl__init, poi-php-sink-net-outbound--curl-curl__multi__exec, poi-php-sink-net-outbound--ftp-ftp__connect, poi-php-sink-net-outbound--ftp-ftp__delete, poi-php-sink-net-outbound--ftp-ftp__get, poi-php-sink-net-outbound--ftp-ftp__put, poi-php-sink-net-outbound--imap-imap__mail__move, poi-php-sink-net-outbound--imap-imap__open, poi-php-sink-net-outbound--mbstring-mb__send__mail, poi-php-sink-net-outbound--snmp-SNMP, poi-php-sink-net-outbound--snmp-SNMP-get, poi-php-sink-net-outbound--snmp-SNMP-set, poi-php-sink-net-outbound--snmp-snmp2__get, poi-php-sink-net-outbound--snmp-snmp3__walk, poi-php-sink-net-outbound--soap-SoapClient, poi-php-sink-net-outbound--soap-SoapClient-____doRequest, poi-php-sink-net-outbound--soap-SoapClient-____setLocation, poi-php-sink-net-outbound--soap-SoapClient-____soapCall, poi-php-sink-net-outbound--sockets-socket__addrinfo__lookup, poi-php-sink-net-outbound--sockets-socket__connect, poi-php-sink-net-outbound--sockets-socket__sendto, poi-php-sink-net-outbound--standard-checkdnsrr, poi-php-sink-net-outbound--standard-dns__get__record, poi-php-sink-net-outbound--standard-fsockopen, poi-php-sink-net-outbound--standard-get__headers, poi-php-sink-net-outbound--standard-get__meta__tags, poi-php-sink-net-outbound--standard-gethostbyaddr, poi-php-sink-net-outbound--standard-gethostbyname, poi-php-sink-net-outbound--standard-mail, poi-php-sink-net-outbound--standard-stream__socket__client, poi-php-sink-net-outbound--standard-stream__socket__sendto, poi-php-sink-net-outbound--stream-ftp_c_s_s, poi-php-sink-net-outbound--stream-http_c_s_s, poi-php-sink-net-outbound--stream-https_c_s_s, poi-php-sink-process-exec--mbstring-mb__send__mail, poi-php-sink-process-exec--standard-mail` — green: `121/121: ✓ All tests passed`
tdd: poi-sink.php `file_put_contents($path, 'https://example.invalid/');` (277) gives no `https://` point: the row matches only at a `path=` argument — red: the mutant `mut/https-anyarg-sink.yaml`, the row's rule matching the literal at any argument: `120/121: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--stream-https_c_s_s missed lines: [], incorrect lines: [277]` — green: the poi-sink.php run above, 121/121
tdd: poi-sink.php `$doc = file_get_contents('https://docs.example.invalid/' . $page);` (280), a URL with a runtime part, gives no `https://` point (C90) — red: the mutant `mut/https-anyexpr-sink.yaml`, the row's rule taking any expression whose text starts with the URL: `120/121: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--stream-https_c_s_s missed lines: [], incorrect lines: [280]` — green: the poi-sink.php run above, 121/121
tdd: poi-sink.php `$w = $o->get($oid);` (382) on an untyped receiver gives no `SNMP.get` point — red: the mutant `mut/snmpget-untyped.yaml`, the rule as `$X->get(...)`: `120/121: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--snmp-SNMP-get missed lines: [], incorrect lines: [382]` — green: the poi-sink.php run above, 121/121
tdd: poi-sink.php `$y = $other->__soapCall($op, $args);` (402) on an untyped receiver gives no `SoapClient.__soapCall` point — red: the mutant `mut/soapcall-untyped.yaml`, the rule as `$X->__soapCall(...)`: `120/121: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--soap-SoapClient-____soapCall missed lines: [], incorrect lines: [402]` — green: the poi-sink.php run above, 121/121
tdd: hand source fixture `tests/php/poi-source.php`, group 11's positives (108-174: an `https://` literal at `path=`, curl's exec, getinfo and multi content, `get_headers`, `http_get_last_response_headers`, `dns_get_record`, the socket and stream reads, `ftp_nlist`, IMAP's fetches, SNMP through `new` and the functions, SoapClient's call and last response through `new`) — red: against the scratch rules: `[00.16][ERROR]: Found rule id mismatch - file=tests/php/poi-source.php 'ruleid' annotation with no YAML rule=poi-php-source-network--curl-curl__exec, poi-php-source-network--curl-curl__getinfo, poi-php-source-network--curl-curl__multi__getcontent, poi-php-source-network--ftp-ftp__nlist, poi-php-source-network--imap-imap__fetchbody, poi-php-source-network--imap-imap__headerinfo, poi-php-source-network--snmp-SNMP-walk, poi-php-source-network--snmp-snmp3__get, poi-php-source-network--snmp-snmpget, poi-php-source-network--soap-SoapClient-____getLastResponse, poi-php-source-network--soap-SoapClient-____soapCall, poi-php-source-network--sockets-socket__read, poi-php-source-network--sockets-socket__recv, poi-php-source-network--sockets-socket__recvfrom, poi-php-source-network--standard-dns__get__record, poi-php-source-network--standard-get__headers, poi-php-source-network--standard-http__get__last__response__headers, poi-php-source-network--standard-stream__socket__recvfrom, poi-php-source-network--stream-https_c_s_s` — green: `47/47: ✓ All tests passed`
tdd: poi-source.php `file_put_contents($path, 'https://example.invalid/');` (113) gives no `https://` source point — red: the mutant `mut/https-anyarg-source.yaml`: `46/47: 1 unit tests did not pass: ✖ poi-php-source-network--stream-https_c_s_s missed lines: [], incorrect lines: [113]` — green: the poi-source.php run above, 47/47
tdd: poi-source.php `$other = $o->walk($oid);` (157) on an untyped receiver gives no `SNMP.walk` point — red: the mutant `mut/snmpwalk-untyped.yaml`: `46/47: 1 unit tests did not pass: ✖ poi-php-source-network--snmp-SNMP-walk missed lines: [], incorrect lines: [157]` — green: the poi-source.php run above, 47/47
tdd: poi-source.php `$y = $other->__getLastResponse();` (172) on an untyped receiver gives no `SoapClient.__getLastResponse` point — red: the mutant `mut/lastresponse-untyped.yaml`: `46/47: 1 unit tests did not pass: ✖ poi-php-source-network--soap-SoapClient-____getLastResponse missed lines: [], incorrect lines: [172]` — green: the poi-source.php run above, 47/47
tdd: hand sanitizer fixture `tests/php/poi-sanitizer.php`, the URL encoders, `curl_escape` and `imap_rfc822_parse_adrlist` (38-50) — red: against the scratch rules: `[00.06][ERROR]: Found rule id mismatch - file=tests/php/poi-sanitizer.php 'ruleid' annotation with no YAML rule=poi-php-sanitizer-allowlist--imap-imap__rfc822__parse__adrlist, poi-php-sanitizer-encode-url--curl-curl__escape, poi-php-sanitizer-encode-url--standard-http__build__query, poi-php-sanitizer-encode-url--standard-rawurlencode, poi-php-sanitizer-encode-url--standard-urlencode` — green: `12/12: ✓ All tests passed`
tdd: hand propagator fixture `tests/php/poi-propagator.php`, the URL decoders, `curl_unescape`, `imap_base64`, and the URI classes through `new`, a typed parameter and the static `parse` (34-52) — red: against the scratch rules: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-concat--uri-Uri_x5c_Rfc3986_x5c_Uri-parse, poi-php-propagator-concat--uri-Uri_x5c_WhatWg_x5c_Url, poi-php-propagator-concat--uri-Uri_x5c_WhatWg_x5c_Url-resolve, poi-php-propagator-copy--curl-curl__unescape, poi-php-propagator-copy--imap-imap__base64, poi-php-propagator-copy--standard-rawurldecode, poi-php-propagator-copy--standard-urldecode` — green: `16/16: ✓ All tests passed`
tdd: poi-propagator.php `$o = $other->resolve($input);` (50) on an untyped receiver gives no `Uri\WhatWg\Url.resolve` point — red: the mutant `mut/urlresolve-untyped.yaml`: `15/16: 1 unit tests did not pass: ✖ poi-php-propagator-concat--uri-Uri_x5c_WhatWg_x5c_Url-resolve missed lines: [], incorrect lines: [50]` — green: the poi-propagator.php run above, 16/16
tdd: hand config fixture `tests/php/poi-config.php`, the stream-context functions, `stream_socket_enable_crypto`, `ftp_ssl_connect`, and `tls://`, `tlsv1.0://` and `ssl://` literals at `path=` (47-69) — red: against the scratch rules: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-config.php 'ruleid' annotation with no YAML rule=poi-php-config-tls--ftp-ftp__ssl__connect, poi-php-config-tls--standard-stream__context__create, poi-php-config-tls--standard-stream__context__set__option, poi-php-config-tls--standard-stream__socket__enable__crypto, poi-php-config-tls--stream-ssl_c_s_s, poi-php-config-tls--stream-tls_c_s_s, poi-php-config-tls--stream-tlsv1-0_c_s_s` — green: `18/18: ✓ All tests passed`
tdd: poi-config.php `file_put_contents($addr, 'tls://example.invalid:443');` (64) gives no `tls://` point: the row matches only at a `path=` argument — red: the mutant `mut/tls-anyarg.yaml`: `17/18: 1 unit tests did not pass: ✖ poi-php-config-tls--stream-tls_c_s_s missed lines: [], incorrect lines: [64]` — green: the poi-config.php run above, 18/18
tdd: poi-config.php `$d = stream_socket_client("tls://$host:443");` (67), an interpolated address, gives no `tls://` point (C90) — red: the mutant `mut/tls-anyexpr.yaml`: `17/18: 1 unit tests did not pass: ✖ poi-php-config-tls--stream-tls_c_s_s missed lines: [], incorrect lines: [67]` — green: the poi-config.php run above, 18/18
tdd: hand entrypoint fixture `tests/php/poi-entrypoint.php`, `socket_bind`, `socket_listen`, `socket_create_listen`, `stream_socket_server`, `new SoapServer` and its registrations on it and on a typed parameter (15-37) — red: against the scratch rules: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-entrypoint.php 'ruleid' annotation with no YAML rule=poi-php-entrypoint-event--sockets-socket__bind, poi-php-entrypoint-event--sockets-socket__create__listen, poi-php-entrypoint-event--sockets-socket__listen, poi-php-entrypoint-event--standard-stream__socket__server, poi-php-entrypoint-rpc--soap-SoapServer, poi-php-entrypoint-rpc--soap-SoapServer-addFunction, poi-php-entrypoint-rpc--soap-SoapServer-handle, poi-php-entrypoint-rpc--soap-SoapServer-setClass` — green: `10/10: ✓ All tests passed`
tdd: poi-entrypoint.php `$router->handle($req);` (36) on an untyped receiver gives no `SoapServer.handle` point — red: the mutant `mut/soaphandle-untyped.yaml`: `9/10: 1 unit tests did not pass: ✖ poi-php-entrypoint-rpc--soap-SoapServer-handle missed lines: [], incorrect lines: [36]` — green: the poi-entrypoint.php run above, 10/10

## Fix round 1

The independent label review returned FIX FIRST: 3 Major, 2 Minor, four new judgement calls for
the user, and four limits and record issues. Two labels changed, both removed:
`imap_subscribe` and `imap_unsubscribe` are now excluded. The calls now number 20.

1. **Major: judgement call 9's cost was false.** It said a `mail()` call is a process-exec
   point only with a fifth argument. The rule matches every `mail(...)` call: `args: [4]` is
   rule metadata (`build/generate.py` L133-L135). The hand fixture's three-argument
   `mb_send_mail` (`tests/php/poi-sink.php:338`) carries process-exec. `mail-probe.out`'s plain
   case shows the mail program starts on any call. Fixed:
   - The label stays on every call. Call 9's title and cost now say every `mail()` and
     `mb_send_mail()` call is a process-exec point, and both notes say so.
   - The alternative is stated: a D18.8 `tricky: true` entry whose `match:` needs a fifth
     argument.
   - `imap_mail` is net-outbound only. The review holds that it too runs `sendmail_path`; that
     is unprobed (imap is not in 8.5.12) and its stub does not say. Calls 9 and 16 put this
     inconsistency to the user as a question, and `imap_mail`'s note states it.
2. **Major: call 2 and Limits 3 rested on a false constraint**: "a form that reads an option
   constant would be a generator change". D18.8's escape hatch is a map-only conditional
   entry: `fmt.Fprintf` (go.yaml L412) is `tricky: true` with `match:`. `build/validate.py`
   L50 accepts `match:` with `tricky:`, and `build/generate.py` L129 takes it as the rule's
   body. Fixed:
   - `curl_setopt` and `curl_setopt_array` stay excluded. Their reasons now say no *generated*
     form reads the constant and a D18.8 entry could.
   - Call 2 gives alternative (c), a D18.8 config/tls entry on `CURLOPT_SSL_VERIFYPEER`,
     `VERIFYHOST`, `SSLVERSION`, `SSL_CIPHER_LIST` and `PROXY_SSL_VERIFY*`, measured as rule
     `d18-tls-options` in `files-11/curl-forms.yaml`. Two fixture lines were added for it
     (12-13: `SSLVERSION` and an array `PROXY_SSL_VERIFYPEER`).
     - It marks fixture lines 8-13 and 7 corpus lines: FreshRSS `updateController.php:234-235`
       and `httpUtil.php:636`, `:637` and `:639`; Cacti `cli/add_site.php:555` and
       `lib/functions.php:101`.
     - The last, `cacti_http`'s `curl_setopt_array` with both checks on, is a TLS line the
       slice's first count missed. Call 2 now lists it.
   - Its cost is stated. `tools/recall.py` skips `match:` entries (L692), so the 33
     `curl_setopt` lines enter no recall denominator. The 26 it leaves out, and any TLS line it
     cannot see, count as no miss. Its precision rests on the fixture and the read of the 7
     lines.
   - Limits 3 now says what no *generated* form reads, which of those a D18.8 entry could
     read, and what no pattern can.
3. **Major: `imap_subscribe` and `imap_unsubscribe` departed from precedent**, citing
   `IMAP4.create` and `delete`. `imaplib.IMAP4.subscribe` and `unsubscribe` are excluded as
   session plumbing (python.yaml L11411, L11418). Both are now excluded with those citations.
   - Group 11: 173 mapped, 371 excluded (was 175 and 369).
   - 209 labels (was 211): sink 107, net-outbound 94.
   - imap: 43 mapped, 38 excluded.
   - Exclusions: 79 lines, 72 exact ids.

   Neither corpus uses imap, so no oracle site leaves recall.
4. **Minor: Deviations 4 and 5 stated an unmeasured cause.** Restated as measured:
   - The 112 files are exactly the JS poi-sink (82) and poi-source (30) fixtures, and the other
     96 are the roles before `sink` in sorted order.
   - `generate.py` deletes the fixture directory (L164) and writes the roles in order (L166),
     so the stopped first `make generate` is the likely cause.
   - Slice 10's commit 112cfce touches none of them.

   "Before it wrote anything" and "held … when this slice started" are dropped.
5. **Minor: calls 3 and 8.**
   - Call 3 now cites the closer contrary precedent, `urllib.request.Request` (python.yaml
     L22383) and `globalThis.Request` (javascript.yaml L1629), both excluded. Its cost now
     says that `curl_init()` with no URL is also a point: 4 of the 7 corpus `curl_init` lines.
   - Call 8 drops "with options": `stream_context_get_default(...)` is a point on every call,
     and its note says so.
   - Calls 2 and 8 cite each other on general option setters (`stream_context_create` against
     `curl_setopt_array`), with this map's `ini_set` exclusion (maps/php.yaml L998).
   - `stream_context_set_option`'s note now says that `args: [1]` is the wrapper name in the
     four-argument form, not the option or the value.
6. **The user's calls, added with costs, alternatives and precedent.**
   - **17, SOAP decoding.** `files-11/soap-probe.php` was added and measured, with no network.
     In WSDL mode a peer's `xsi:type` naming a classmapped type built that class in
     `SoapServer::handle` and in `__soapCall`, whatever the operation declared. The constructor
     did not run, and `__destruct` ran on the peer's value. Without a WSDL decoding gave
     `stdClass`, and a DOCTYPE was refused. The alternative, sink/deserialize, cites
     `xmlrpc.client.Transport.parse_response` (python.yaml L2553) and `loads` (L2562). The
     `__call`, `__soapCall` and `handle` notes point to the call.
   - **18, `getservbyname`/`getservbyport`:** net-outbound though they read the services
     database. Their notes now cite call 18, not call 10.
   - **19, the OIDs in the SNMP `args`:** all 20 request entries count the OID, and `new SNMP`
     the host. Stated as a choice.
   - **20, `ftp_ssl_connect`.** `files-11/tls-probe.php` (with `tls-server.php`) was added and
     run on 127.0.0.1. Against a self-signed certificate for another name it completed the
     handshake, sent `PBSZ 0`/`PROT P`, and logged in: no verification. The config/tls note
     now says NOT verified, as `ftplib.FTP_TLS`'s does (python.yaml L798).
7. **Limits and record.**
   - New Limits 8: a SOAP operation's handlers get no entrypoint and no source (Express (d)'s
     analogue).
   - `imap_rfc822_parse_adrlist`'s note carries the D18.2 warning: unprobed, and a returned
     list is no proof each entry is well formed (`email.utils.getaddresses`, python.yaml L578).
   - The `curl.*` glob reason names `CURLFile`'s accessors and properties, `CURLStringFile`'s
     members and `curl_upkeep`. `files-11/curlfile-probe.out` measures that `CURLFile.name` is
     public and writable, and that writing it changes `getFilename()`.
   - The `fsockopen` note cited `net-probe.out` (5) for five schemes, but only `tcp://` was
     measured. `tls-probe.out` (2) now measures the others on 127.0.0.1:
     - `udp://` and `unix://` reached their listeners;
     - `tls://` and `ssl://` refused a self-signed certificate, and kept refusing it after
       `stream_context_set_default` turned `verify_peer` off, which `stream_socket_client` did
       take. That last fact is in call 8 and in `stream_context_set_default`'s note.

Only the two imap rules' removal changes a rule (notes and `args` are rule metadata). No hand
fixture changed, and no hand fixture annotates either imap name. No `tdd:` line changed. The
tdd section's preamble now says the positives' reds were re-run on the round's map.

### Checks run here (fix round 1)

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0.
- `files-11/check11.py` against `git show 755146e:maps/php.yaml` under `pipefail`
  (`check11.out`), exit 0:
  - (1) 544 ids, mapped 173, excluded 371, unreviewed 0;
  - (2) 85 globs: 59 covering group 8, 19 group 10, 7 group 11;
  - (3) no id outside group 11 changed;
  - (4) 0 seed markers.
- `files-11/args11.py` (`args11.out`; the count line is its stderr): `checked 125 args lists, 0 missing`, exit 0 (127 before:
  the two imap lists are gone).
- `files-11/cites11.py` (`cites11.out`), exit 0: 163 distinct citations, the 161 before plus
  python.yaml L11411 and L11418, each naming the cited api. The same 4 are read by hand.
- `files-11/tally11.py` (`tally11.out`): the counts in item 3 and in `### Counts by package`.
- This file's citations: a scratch listing printed every `<map>.yaml L<n>` the round added (in
  calls 2, 3, 8, 9, 16 and 17-20) with the id on the cited line, and each is the api cited.
- The probes, each with `$PHP_BIN -n`, exit 0, on 127.0.0.1 or with no network:
  `tls-probe.php` (in an empty scratch directory), `soap-probe.php` and `curlfile-probe.php`.
  `grep` for the home and temporary prefixes in their outputs and in `curl-forms.out`: 0.
- `curl-forms.sh` re-run with the D18.8 rule and fixture lines 12-13, exit 0:
  - `constant-form-verifypeer-off` gives fixture lines 8, 9 and 11, as before, and no corpus
    line;
  - `function-form-curl-setopt` gives 42 lines: the fixture's 9 (5-13) and the corpora's 33;
  - `d18-tls-options` gives fixture lines 8-13 and the 7 corpus lines of item 2.
- `make generate` (detached): real 12m19.709s, exit 0. Load 4.92 / 5.08 / 5.67 before and
  6.53 / 6.55 / 6.26 after (`scan-results/php-map/fix11/r1/generate.log`,
  `generate-load-before.txt`).
  - `maps/php.yaml: 547 rules in 7 role files; 7 fixture files`: 549 before, less the two imap
    rules.
  - `coverage/php-coverage.json`: 6016 symbols, mapped 482, excluded 1671, unreviewed 3863 (484
    and 1669 before).
- `git status` after it shows only `rules/php/`, `tests/php/generated/` and
  `coverage/php-coverage.json` among generated paths changed. No `imap_subscribe` or
  `imap_unsubscribe` rule or generated fixture item is left (`grep -c`: 0 in every file).
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file
  (`fix11/r1/green-<role>.txt`): `poi-sink.php` 121/121, `poi-source.php` 47/47,
  `poi-sanitizer.php` 12/12, `poi-propagator.php` 16/16, `poi-config.php` 18/18,
  `poi-entrypoint.php` 10/10, `poi-crypto.php` 2/2. These are the first run's counts.
- The positives' reds, from a copy of the map without group 11's 173 entries (`redbuild.log`:
  `dropped 173 group-11 entries`, `338 rules`), exit 2 each. Each "no YAML rule" list equals
  the first run's: sink 45, source 19, sanitizer 5, propagator 7, config 7, entrypoint 8 ids
  (`fix11/r1/red-<role>.txt`, compared with `fix11/red-<role>.txt`).
- The negatives' 11 mutants, rebuilt from the regenerated role files: each gives the first
  run's `missed lines: [], incorrect lines: [...]` line (`fix11/r1/mut/red-<name>.txt`).
- The PHP rule tests (the same scratch copy of `tools/test-rules.sh`'s loop over `rules/php/`,
  `--timeout 0`): `passed=14 failed=0 no-fixture=0`, exit 0, 7.259 s
  (`fix11/r1/php-rule-tests.txt`).
- The classification witness's step (1) with N=11 (the scratch copy, `fix11/r1/step1.txt`):
  - `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`;
  - want 544; unreviewed ∩ group 11: 0; decided ∩ group 11: 544;
  - seed `exit=0` and seed ∩ group 11: 0.

  The script's own exit 1 is its last `grep -c` printing 0.
- The immutability check (`fix11/r1/immutability.txt`): `diff=0`, `status=0`.
- Backslashes checked with `xxd`: this file now holds fifteen `0x5c` bytes. The two added since
  the first run are the namespace separator in the class name `FTP\Connection`, in judgement
  call 20 and in this line. The round added none to the map's lines (28, as before).
- Recall: the two entries removed have no oracle site (`recall11.out` has no imap row; neither
  corpus uses imap). Every other map change is a note or a reason (the D18.8 rule lives only in
  `files-11/curl-forms.yaml`), so the regress's recall lines are not expected to move.
- Not run here, by the brief: the regress, `make check` and the witness.

## Witness of record

`bash docs/plans/php-map/evidence/witness-11.sh scan-results/php-map/w11 a`, then `… b`, run by the main agent on 2026-11-22 after fix round 1. Between the stages the main agent set this file's `- time:` line, the `regress-php` heading and the per-corpus times from stage a's logs; the `- recall:` and `- read:` lines were engineering's and matched unchanged.

- Stage a, 04:05:06–04:07:30 (load 6.17 / 6.27 / 6.19 at the start):
  - (2) `make regress-php` exit=0, real 143.65 s, `uptime` after 12.10 / 8.33 / 7.01. `== freshrss` 1, `== cacti` 1; `source-sink` map 33 and +overlay 33 (FreshRSS), map 242 and +overlay 242 (Cacti).
- Stage b, 04:08:18–06:18:26 (load 8.23 / 7.84 / 6.90 at the start of `make check`):
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 544; unreviewed ∩ group 11: 0; decided ∩ group 11: 544; seed exit=0 and seed ∩ group 11: 0.
  - (3) recall lines 4; time line 1; `143.65 12.10/8.33/7.01` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, 04:08:18–06:18:26, real 7,807.66 s: `Ran 840 tests in 4640.708s`, `OK (skipped=116)`, `--- passed=350 failed=0 no-fixture=0 ---`. Load average after: 5.01 / 5.32 / 5.16.
  - The immutability check after `make check`: diff=0, status=0.

Stage a's first run (03:31:48–03:34:10, real 141.57 s) used the rules from before fix round 1's regeneration, which excluded `imap_subscribe` and `imap_unsubscribe` and changed notes; it is kept in `scan-results/php-map/w11-pre-fix1/`. Logs of record: `scan-results/php-map/w11/` (`w11-a.txt`, `php-regress.txt`, `php-load.txt`, `witness-11a.log`, `w11-short.txt`, `w11-check.log`, `w11-b-stdout.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the exclusions and globs, the judgement calls, the reads, the probes and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 3 Major, 2 Minor, four new judgement calls for the user and four limits and record issues. Every item and its fix is in Fix round 1 above: call 9's `mail()` cost, call 2's D18.8 alternative (c) and Limits 3, `imap_subscribe`/`imap_unsubscribe` excluded on `imaplib`'s precedent, Deviations 4 and 5 restated as measured, calls 3 and 8, and calls 17–20 added.
  - Re-check after fix round 1: SHIP, with 2 Minor, both text. Call 17 lacked the agreeing precedent (python.yaml L2554, L2564; go.yaml L848, L847–L866), and call 19's cost did not say that `args` is rule metadata only, which no file under `tools/` reads. The main agent added both; no map, rule or fixture changed.
  - Final re-check: SHIP. Both fixes hold, and the measured lines (the `- time:` line, the `regress-php` heading, the per-corpus times) match stage a's logs.
- **qa** (sf-verification): NOT VERIFIED on two passages and one stale note.
  - Judgement call 10 cited `dns.resolveTxt` (javascript.yaml L261) for source/network, but that line is sink/net-outbound only. The source/network precedent is `dns/promises.resolveTxt` (L295), and call 10 now cites it.
  - Measurements called the 805.63 s `make generate` the slice's first; Deviations 5 says the first was stopped. It now says second.
  - Minor: the quoted `checked … args lists, 0 missing` is `args11.py`'s stderr line, not in `args11.out`. Both bullets now say so.

  It found sound:
  - every acceptance item, recounted twice (544 ids, 173 mapped, 371 excluded, 0 unreviewed; totals 6016 = 482 + 1671 + 3863; 79 exclusion lines, 72 exact and 7 globs, each glob's package all group 11);
  - no id outside group 11 changed against 755146e;
  - the witness of record against the logs;
  - `check11.py`, `cites11.py`, `args11.py`, `tally11.py`, `counts.sh` and `recall11.py` re-run, identical to their `.out` files;
  - the reads (275 functions, 0 unread, the 5 new ones equal `new-functions.tsv`; four spot-checked against the corpus);
  - every other cited line;
  - the tdd evidence, and the six hand fixtures re-run (121/121, 47/47, 12/12, 16/16, 18/18, 10/10);
  - all 209 new labels in the closed vocabulary, none contradicting its note.

  The main agent corrected the text; no map, rule or fixture changed.
  - Re-check: VERIFIED. The three fixes hold, no other passage repeats either error, `maps/php.yaml`'s sha256 is unchanged, and the witness's checks on this file still match.
