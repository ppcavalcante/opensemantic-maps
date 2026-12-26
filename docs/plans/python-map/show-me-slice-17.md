## Delivered

Every id in slice 17's modules is now decided in `maps/python.yaml`: 2,457 ids, giving 263 entries (365 labels) and 2,194 exclusions. The private `_csv`, `_pickle`, `_dbm` and `_gdbm` (37 ids) are named by no slice and go to slice 21. The only non-generated edit besides the map is annotations in `tests/python/poi-sink.py` (C54-allowed). No signature changed.

```diff
 maps/python.yaml      +2,526 lines, 0 deleted (no existing decision changed, C67)
-  entries 1,111                 exclusions 6,570
+  entries 1,374 (1,546 labels)  exclusions 8,764   (14 entries carry three labels)
 tests/python/poi-sink.py   six connect(...) lines (36, 42, 65, 75, 84, 90) now
                            annotated poi-python-sink-file-write--sqlite3-connect
 coverage/python-coverage.json   22,396 items: 1,374 mapped, 8,764 excluded,
                                 12,258 unreviewed               (generated)
 rules/python/   1,546 rules, 3,325,355 -> 4,053,885 bytes       (generated)
```

| group | modules | ids | entries | exclusions |
|---|---|---:|---:|---:|
| A | xml.dom | 657 | 30 | 627 |
| B | xml.etree, xml.sax, xml.parsers, pyexpat | 445 | 35 | 410 |
| C | pickle, marshal, shelve, dbm, json, plistlib, tomllib, ... | 345 | 56 | 289 |
| D | sqlite3, csv, configparser, mailcap | 383 | 22 | 361 |
| E | zipfile, tarfile, zlib, gzip, bz2, lzma, compression | 413 | 85 | 328 |
| F | base64, binascii, struct, codecs, html, quopri, uu | 214 | 35 | 179 |

**Packet defect, corrected in flight:** group A's packet carried a literal `@BODY@` placeholder instead of the shared rules. The main agent sent the full rules before the classifier wrote, and the fragment passed `scan-results/slice17/check.py` (`ALL OK`) like the others.

**Judgement calls to confirm:**
1. **Unpickling is deserialize, not code-eval.** `pickle.load`/`loads`, `Unpickler.load`, `marshal.load`/`loads` are sink/deserialize plus source/deserialized. A `sink/code-eval` query does not find them. Only `pickle.Unpickler.find_class` is code-eval.
2. SAX `parse` (and `DOMBuilder.parseURI`/`parse`, `DOMEntityResolver.resolveEntity`) also carries sink/net-outbound, checked in CPython 3.14 `xml/sax/saxutils.py:365`.
3. 14 entries carry three labels, e.g. `xml.etree.ElementTree.parse`.
4. `sqlite3.connect` is sink/file-write, including on `":memory:"`.
5. **`mailcap.findmatch` is sink/process-exec plus propagator/format; the process-exec label is NOT verified.** It rests on the classifier's recall (`os.system`, CVE-2015-20107); mailcap was removed in 3.13 and no local copy exists.
6. `codecs.decode` is propagator/copy and fires on routine UTF-8 decodes; `StreamReader`/`StreamWriter` are file-read/file-write on any wrapped stream.
7. Archives: in-memory decompression is propagator/copy; `TarFile.chmod`/`chown` are config/permission; `FilterError` family is sanitizer/path-normalize; `ZipFile.extract`/`extractall` are file-write, noted confined (D18.4).
8. pyexpat hardening setters are config/header; `setFeature(feature_external_ges, ...)` is excluded (no config facet fits).
9. quoted-printable and base-85 decoders are excluded, departing from the packet; `binascii.a2b_uu` is propagator/copy.

## Proof

Before: 2,457 ids in these modules unreviewed. After: none. The fixture tdd red was `'ruleid' annotation with no YAML rule=`; green `7/7: ✓ All tests passed`.

```
unreviewed ids in slice 17's modules -> 0
make check        exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0
make oracle-test  exit 0; Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress      exit 0; Go corpora: no Go-visible file changed
  pip   recall 92.3%  precision 93.4% -> 93.2%  (points 1357, over-match 92; +2 new)
  borg  recall 93.7%  precision 88.8%           (points diff empty)
source-sink       pip 18 functions (=), borg 34 (=); no new function
scan wall time    pip 89.90 s, borg 117.37 s of SCAN_SECONDS 1800, load 25-54
```

Both new pip points count as over-match, read by hand:
- `unpacking.py:254` `tar.extractall(...)` -> `tarfile.TarFile.extractall` sink/file-write. **Correct**; scored over-match only because the oracle typed `tar` as `Any`.
- `_dists.py:191` `...joinpath("scripts").iterdir()` -> `zipfile.Path.iterdir` source/file-read. **Wrong id**: the receiver is `pathlib.Path`. The name-only method-constructor branch on `joinpath` (C76 limit, as slice 14's pip `locations/__init__.py:96`).

Reviews for this row: `none`; `fragment-check=OK` stands in. C54 holds (recall >= 90% on both); `io.BufferedIOBase.read` and `logging.Logger.info` stay carried to slice 22.

## Limits

- **pip and borg can no longer confirm any new label.** `entry-set-1.yaml` decided every id they use, so for slices 18-21 they can only reveal over-match. `extractall` showed up only because pip calls it on an Any-typed receiver.
- **An option for you, not a decision taken:** add a pinned Python corpus that exercises the newly classified modules (a Gate 2/4 change). It would buy a recall/precision measurement of these new labels; no candidate or figure exists yet.
- Carried to slice 22 (and the next Gate 3 touch): the name-only method-constructor limit for generic names (a C44 change); the seed entries' stale "provisional until slice N" notes, whose decisions stand (C67).
- The Slice 21 clause says unnamed modules are listed in `00-status.md`; `_csv`, `_pickle`, `_dbm`, `_gdbm` are not listed there yet.
- Scan times carry the ~25% run-to-run spread seen in slice 16.

## Next

Slice 18, "Classified: code loading, introspection and crypto": `importlib`, `ast`, `inspect`, `types`, `runpy`, `code`, `codeop`, `pdb`, `bdb`, `ctypes`, `pkgutil`, `dis`, `trace`, `traceback`, `gc`, `sysconfig`, `site`, `zipimport`, `compileall`, `py_compile`, `hashlib`, `hmac`, `secrets`, `random`, `getpass`, `uuid`; removed `imp`, `distutils`, `lib2to3`, `crypt`, `spwd`, `nis`. C50 counted 2,191 items, re-measured at start (split above 3,500). Acceptance as slice 13; Reviews `none`.

## Recommendation

Continue to Slice 18: the witness passes, no existing decision changed, C54 shows no shortfall, and no new source-sink function appeared. First confirm the nine judgement calls (above all 1 and 5), and say whether you want the extra-corpus option routed to Gate 2/4, since the remaining slices otherwise get no corpus check of their labels.

Slice 17 complete (router complete-slice recorded); slices 1–17 done, 18–22 open; Gates 1–4 approved.

Sources: evidence/slice-17.md; 04-slices.md (Slice 17 and 18 rows, `### Slice 17/18/21 interfaces`, C50, C54, C67); 00-status.md (slice 17 proof line, C54 note); commits af19d67, 2e8862e.

Continue to Slice 18 (classify code loading, introspection and crypto), or what should change?
