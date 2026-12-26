## Delivered

Every one of the 3,328 unreviewed ids in slice 15's 22 modules now has a decision: 546 entries and 2,782 exclusions. Six classifier subagents wrote the fragments, and they were merged unchanged. No existing decision changed (C67). Engineering made no generator, test or hand-fixture change, so no signature changed. Everything below the map is regenerated output.

```diff
 maps/python.yaml                 +3,402 / -0 lines
-  entries 435     exclusions 2,641
+  entries 981     exclusions 5,423     (1,041 labels)
 mechanical churn (generated):
   rules/python/                  1,041 rules, 1,911,273 -> 2,963,512 bytes
                                  sink 448, source 312, config 90, sanitizer 81,
                                  entrypoint 47, propagator 44, crypto 18, guard 1
   tests/python/generated/
   coverage/python-coverage.json  22,396 items: 981 mapped, 5,423 excluded, 15,992 unreviewed
```

| group | modules | ids | entries | exclusions |
|---|---|---:|---:|---:|
| A | socket | 608 | 24 | 584 |
| B | ssl, socketserver, ipaddress, netrc, webbrowser | 599 | 141 | 458 |
| C | http, wsgiref, cgi, cgitb | 563 | 109 | 454 |
| D | urllib, xmlrpc, mimetypes | 450 | 69 | 381 |
| E | email, mailbox | 621 | 78 | 543 |
| F | smtplib, imaplib, poplib, ftplib, nntplib, telnetlib, smtpd | 487 | 125 | 362 |

Size check (C50): the committed surface has 3,397 items in these modules, 3,328 of them unreviewed. The Slice 15 interfaces section says 2,682, which is an older count. Both are under the 3,500 limit, so the slice was not split.

## Proof

```text
unreviewed ids in slice 15's modules -> 0
scan-results/slice15/check.py        -> ALL OK (fragment-check=OK; the row's Reviews cell is none)
make check        -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test  -> Ran 148 tests / OK (skipped=4); T46 0 mismatches (Engineering's run)
make regress      -> exit 0     recall   precision   points (vs slice 14)
                     pip        92.3%    93.4%       1337 -> 1337, diff empty
                     borg       93.7%    88.8%       1460 -> 1460, diff empty
                     Go corpora: exit 0, no Go-visible file changed
source-sink       -> pip 18 (=), borg 34 (=): no new hits to read
scan wall time    -> pip 68.13 s, borg 93.80 s of SCAN_SECONDS 1800 (load average 35-87)
```

**Evidence limit.** pip and borg use none of the 3,328 ids decided here (`comm` gives 0 and 0), so points, recall, precision and source-sink are byte-identical to slice 14. The 546 new entries are checked only by the generated fixtures (every rule has a positive line) and by the classifiers' `go.yaml L<n>` precedent citations. Recall cannot see a wrong label, and here it cannot see a label at all. C54: recall is at least 90% on both corpora. `io.BufferedIOBase.read` and `logging.Logger.info` are still carried by name to slice 22.

## Limits

- **An option for you, not a decision taken:** a networking-heavy pinned Python corpus would witness these labels. Adding one is a Gate 2/4 change.
- The scan times were measured under heavy load, so they are upper bounds. The quiet-machine re-time carried from slice 14 is still open.
- C76's rebind limit and the C54 carry are unchanged from slice 14.
- **Eight judgement calls to confirm.** Each was kept as classified, with its reason in the map note:
  1. `urllib.request.urlopen` and `OpenerDirector.open` carry both sink/net-outbound and source/network. Typeshed types the response as `Any`, so every caller is a source∩sink function on its own. This follows the `xmlrpc.client.Transport.parse_response` precedent.
  2. `smtplib.SMTP_SSL`, `imaplib.IMAP4_SSL`, `poplib.POP3_SSL`, `ftplib.FTP_TLS` and `nntplib.NNTP_SSL` also carry config/tls. Without a context, `ssl._create_stdlib_context()` checks neither the certificate nor the hostname.
  3. `ssl.CERT_NONE` and `ssl.VerifyMode.CERT_NONE` are config/tls. Every other ssl enum value is excluded.
  4. Peer writes are labelled differently across modules. `socket` `send`/`sendall` and `ssl` `send`/`write` are excluded. `smtplib.SMTP.send`, `imaplib.IMAP4.send` and `telnetlib.Telnet.write` are sink/net-outbound.
  5. The email precedent is uneven. `email.base64mime.decode` is propagator/copy, but the `email.quoprimime` decoders are excluded. `email.utils.parseaddr`/`getaddresses` are sanitizer/allowlist, and they never raise.
  6. The `mailbox` constructors are sink/file-write, because `create=True` is the default. The `webbrowser` `BaseBrowser.name`/`args` attributes are sink/process-exec and also match plain reads.
  7. `socketserver.BaseRequestHandler.request` and the `smtpd.SMTPChannel` fields are source/http-request under D22.
  8. `mimetypes.init` is sink/file-read. With no argument it reads fixed system files, so its points may be noise.

## Next

Slice 16, "Classified: async and concurrency" (961 items, re-measured at slice start per C50): `asyncio`, `concurrent`, `multiprocessing`, `threading`, `queue`, `sched`, `contextvars`; removed: `asyncore`, `asynchat`.

## Recommendation

**Continue.** Every check in the row passed, with nothing lost on either corpus and no new source-sink hit. The main limit is that no corpus touches these labels. You can answer that and the eight judgement calls now, or carry them forward. Neither one blocks slice 16.

Current position: Slice 15 complete (router complete-slice recorded); slices 1–15 done, 16–22 open; Gates 1–4 approved. The proof line is in 6425a57. 550e6fb carried only loop events, because its complete-slice call was refused and a pipe hid the exit status. This session has used a lot of context, so a /clear and then `software-factory resume` before slice 16 is a good break point.

Sources: evidence/slice-15.md; 04-slices.md (Slice 15 and 16 rows, `### Slice 15 interfaces`, `### Slice 16 interfaces`); 00-status.md (slice 15 proof line, C54 note); commits db01685, 550e6fb, 6425a57

Continue to Slice 16 (classify async and concurrency), or what should change?
