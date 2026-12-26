## Delivered

The C44 amendment (C75-C76) is built. A point now names the method's own class, not a base class the receiver overrides. A method constructor such as `console = console.copy()` no longer matches its own assignment. No `found` count changed, so the diff only removes over-match. Nothing Go-visible changed. The internal `Index` API in `build/lang/python.py` grew, and `m` is now required. `build/surface_python.py` is in the slice as a recorded deviation, which you chose ("Record as deviation"): its platform merge re-sorted `bases=`.

```diff
 tools/oracle/python/resolve.py  (+9/-7)    _bases: declaration order, no builtins.object,
                                            private base replaced in place, first occurrence kept (C75)
 build/surface_python.py         (+3/-1)    deviation: merge keeps the first platform's order
 build/lang/python.py            (+107/-44)
+  Index.mro                     C3, depth-first fallback that reports once
+  Index.receivers(t, m)
+  Index.ctors(t, m), Index.typed_holders(t, m)   typed/ctor branches, _ctor_pick, synth, QA8-R1 _reached
+  pattern-not-inside: $X = $R.n(...)            C76, one per method name, `=` and `with` forms
   guards (C59)                  unchanged
+tests: T46 (test_resolve.py); T44, T45 (test_lang_python.py); shapes/override.py, method_ctor_self.py
 tests/python/poi-source.py      annotations removed = probe-6 results/v1s/fixture_diff.txt
 tests/tools/test_regress.py     repair of slice 12's T22(c) load race (timing assert only if `started`)
 mechanical churn: coverage/python-api-surface.txt (only bases= order: 262 of 2,661 classes reordered)
                   rules/python/ (1,982,650 -> 1,911,273 bytes), tests/python/generated/
```

## Proof

```text
surface, bases= masked   -> 0 lines; 2,661 classes, 0 base sets changed, 262 reordered
make check               -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0
                            "T44: 0 of 2661 surface classes use the MRO fallback: []"
make oracle-test         -> Ran 148 tests / OK (skipped=4), after the T22(c) repair
                            "T46: 2661 surface classes checked against mypy, 0 mismatches"
make regress             -> exit 0     found        precision        over-match
                            pip        1236 (=)     91.1% -> 93.4%   123 -> 90
                            borg       1273 (=)     85.3% -> 88.8%   224 -> 164
per-site compare         -> "lost true sites: 0" on pip and on borg
source-sink              -> pip 19 -> 18 (only wheel.py:268 get_console_script_specs gone); borg 34 -> 34
```

- **Red before, green now:** T46 "262 mismatches"; T44 `'Index' object has no attribute 'receivers'`; T45 "method_ctor_self.py:11 copy ... expected NO-MATCH"; T8 "rule id mismatch". All four now pass.
- **Per entry:** every change removes over-match. The largest are `io.IOBase.read` (pip 9->0, borg 16->0), `io.IOBase.write` (borg 18->0) and `io.RawIOBase.read` (borg 14->0). The figures equal probe-6's v1+2s prediction.
- **Review:** code-review, 1 round, SHIP. It accepted the three deviations: the merge, the T22(c) repair, and `m` required.
- **Evidence limit:** T46's `expected()` mirrors `_bases`. Only the `ThreadingHTTPServer` literal checks the private-base rule independently. The scan times (pip 115.8 s / 146.6 s, borg 156.0 s / 174.1 s, of 1800) were taken at load average ~40 and cannot be compared with slice 13's.

## Limits

- C76 also suppresses a rebind from the same receiver: `p = q.resolve(p.read_text())`. No site was measured lost. Add this to C76 at the next Gate 3 touch.
- The C76 name-only limit remains (pip `locations/__init__.py:96`).
- The C75 paragraph sits inside `python.py`'s shape table (cosmetic).
- `io.BufferedIOBase.read` and `logging.Logger.info` are still carried by name to slice 22 (C54).

## Next

Slice 15, "Classified: synchronous networking and mail" (2,682 items): `socket`, `ssl`, `http`, `urllib`, `ftplib`, `smtplib`, `imaplib`, `poplib`, `socketserver`, `wsgiref`, `xmlrpc`, `email`, `mailbox`, `mimetypes`, `ipaddress`, `webbrowser`, `netrc`; removed: `nntplib`, `telnetlib`, `smtpd`, `cgi`, `cgitb`. It re-times both scans on a quiet machine.

## Recommendation

**Continue.** Every check in the row passed: no true site lost, precision up on both corpora, T46 agrees with mypy, and the invented `wheel.py` function is gone. The limits are recorded and none blocks classification.

Current position: Slice 14 complete (router complete-slice recorded); slices 1–14 done, 15–22 open; Gates 1–4 approved. This session's context is ~67% used, so a /clear and then `software-factory resume` before slice 15 is a good break point.

Sources: evidence/slice-14.md; 00-status.md (slice 14 proof line, "Slice 14 deviation", C54 note); 04-slices.md (Slice 15 row, `### Slice 15 interfaces`); commits cc2c4d8, 2eaef4a

Continue to Slice 15 (classify synchronous networking and mail), or what should change?
