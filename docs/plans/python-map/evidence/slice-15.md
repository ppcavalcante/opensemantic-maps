# Slice 15: classified synchronous networking and mail

Branch `python-map`, base `d2e52bd`.

**Size check (C50).** On the committed surface, the slice's 22 modules hold 3,397 items; 3,328 of them were unreviewed. The rest were already decided in `entry-set-1.yaml` (C67). The Slice 15 interfaces section says 2,682 items, which is an older count. Both are under C50's 3,500 limit, so the slice was not split.

**Method (as slice 13).**
- Six classifier subagents ran in parallel, one per module group.
- Each read `schema/roles.yaml` (with `response-is-network` and effect-not-constructor quoted in its packet), D18/D22, `maps/go.yaml` (the precedent, cited per decision as `go.yaml L<n>`), C64/C67, the map's existing decisions for its modules, and the typeshed stubs.
- They wrote fragments with no `via` and no `import`.
- The main agent checked the six fragments mechanically with `scan-results/slice15/check.py`, which printed `ALL OK`: every id exactly once, no duplicates across groups, every label a valid roles.yaml role/facet with a note, no `via`, no globs, and no id already in the map.
- An Engineering subagent merged them unchanged.

| group | modules | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | socket | 608 | 24 | 24 | 584 |
| B | ssl, socketserver, ipaddress, netrc, webbrowser | 599 | 141 | 145 | 458 |
| C | http, wsgiref, cgi, cgitb | 563 | 109 | 111 | 454 |
| D | urllib, xmlrpc, mimetypes | 450 | 69 | 76 | 381 |
| E | email, mailbox | 621 | 78 | 80 | 543 |
| F | smtplib, imaplib, poplib, ftplib, nntplib, telnetlib, smtpd | 487 | 125 | 133 | 362 |
| total | | 3,328 | 546 | 569 | 2,782 |

## Diff summary

- **`maps/python.yaml`:** entries went from 435 to 981 (1,041 labels), and exclusions from 2,641 to 5,423. The fragments were merged unchanged. `git diff` on the map shows 3,402 inserted lines and 0 deleted, so no existing decision changed (C67).
- **Generated:**
  - `rules/python/`: 1,041 rules (sink 448, source 312, config 90, sanitizer 81, entrypoint 47, propagator 44, crypto 18, guard 1), growing from 1,911,273 to 2,963,512 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 981 are mapped, 5,423 excluded and 15,992 unreviewed.
- Engineering made no generator, test or hand-fixture change.

## Witness (main agent)

```
unreviewed ids in slice 15's modules       -> 0
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (Engineering's run)        -> Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress                                -> exit 0
  pip   1337 findings, 0 errors; TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1355, over-match 90 -> precision 93.4%
  borg  1460 findings, 0 errors; TOTAL oracle sites 1358, found 1273 -> recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed (git status: no rules/go*, tests/go*, maps/go*)
points before/after (file, line, api, role; slice 14's poi.jsonl saved at scan-results/slice15/before/)
  pip 1337 -> 1337, borg 1460 -> 1460, diff empty on both
source-sink                                 -> pip 18 functions (=), borg 34 (=)
scan wall time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   68.13 s   3.8% of SCAN_SECONDS 1800
  borg  93.80 s   5.2% of SCAN_SECONDS 1800
```

**Why nothing moved on the corpora.** pip's oracle uses 687 distinct ids and borg's 729. None of them is among the 3,328 ids decided here (`comm` of the oracle ids with the slice's id lists: 0 and 0). pip does have 149 oracle rows and borg 107 in these modules, but every one of those ids was already decided in `entry-set-1.yaml`. The new entries therefore could only add over-match through a shape, and they added none: the point lists are identical line for line.

**Scan time.** Rules went from 472 to 1,041, and times from slice 13's 50 s / 71 s to 68 s / 94 s. The machine was **not quiet**: load average was 35 before and 60–87 during the runs, from other work on the machine (cmux, du, other Python jobs). So these times are upper bounds, and the quiet-machine re-time carried from slice 14 is still open. Even so, cost is well below linear in the rule count.

## C54

Recall is at least 90% on both corpora. The per-entry figures are unchanged from slice 14, because the points are identical. The two `via: import` entries below the floor stay **carried by name to slice 22**: `io.BufferedIOBase.read` and `logging.Logger.info`.

## New source-sink hits read by hand

There are none. The point lists are identical, so the source-sink function lists are too (pip 18, borg 34, the same functions as in slice 14).

## Judgement calls to confirm

The classifiers flagged these decisions. They were kept as classified, and each has its reason in the map note.
1. **`urllib.request.urlopen` and `OpenerDirector.open` carry two labels: sink/net-outbound and source/network.** Typeshed types the response as `Any` (`_UrlopenRet: TypeAlias = Any`), so no read on it resolves to a response class, and the call is the only point. The cost is that every caller is a source∩sink function on its own, which is the same shape as the `xmlrpc.client.Transport.parse_response` precedent.
2. **The SSL client classes also carry config/tls:** `smtplib.SMTP_SSL`, `imaplib.IMAP4_SSL`, `poplib.POP3_SSL`, `ftplib.FTP_TLS` and `nntplib.NNTP_SSL`. Without a context, CPython uses `ssl._create_stdlib_context()`, which checks neither the certificate nor the hostname. The classifier read this in the CPython source.
3. **`ssl.CERT_NONE` and `ssl.VerifyMode.CERT_NONE` are config/tls.** Every other ssl enum value is excluded, like the existing `PROTOCOL_TLS_CLIENT` exclusion.
4. **Writes to a connected peer are not labelled the same way across modules.** `socket` `send`/`sendall` and `ssl` `send`/`write` are excluded, following Go's net remainder. `smtplib.SMTP.send`, `imaplib.IMAP4.send` and `telnetlib.Telnet.write` are sink/net-outbound as protocol-line writers (`textproto.PrintfLine`).
5. **The Go precedent is applied unevenly in email.** `email.base64mime.decode` is propagator/copy, but the `email.quoprimime` decoders are excluded (Go excludes `mime/quotedprintable`). `email.utils.parseaddr` and `getaddresses` are sanitizer/allowlist (Go's `mail.ParseAddress`), and their note records that they never raise.
6. **Constructors and attributes labelled as sinks.** The `mailbox` class constructors (`mbox`, `Maildir`, …) are sink/file-write, because `create=True` is the default. The `webbrowser` `BaseBrowser.name`/`args` attributes are sink/process-exec field writes, which also match plain reads.
7. **Inbound handler data is source/http-request under D22:** `socketserver.BaseRequestHandler.request` and the `smtpd.SMTPChannel` fields.
8. **`mimetypes.init` is sink/file-read.** With no argument it reads fixed system files, so its points may be noise.

## Limits

- **The corpora cannot witness this slice's labels.** pip and borg use no newly decided id. The 546 new entries are checked by the generated fixtures (every rule has a positive line) and by the classifiers' precedent citations, not by a corpus measurement. Recall cannot see a wrong label, and here it cannot see a label at all. A networking-heavy pinned Python corpus would be a Gate 2/4 change.
- The scan times were taken under heavy load (above).
- C76's rebind limit and the C54 carry are unchanged from slice 14.
