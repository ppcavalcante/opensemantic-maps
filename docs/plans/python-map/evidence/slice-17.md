# Slice 17: classified data formats, parsers and archives

Branch `python-map`, base `e044625` (the slice 16 presentation commit).

**Size check (C50).** The slice's 30 named modules hold 2,598 items on the committed surface, and 2,457 of them were unreviewed. The rest were already decided in `entry-set-1.yaml` or in earlier slices (C67). The Slice 17 interfaces section gives 2,488 items. Both counts are under C50's 3,500 limit, so the slice was not split.

The private modules `_csv`, `_pickle`, `_dbm` and `_gdbm` (37 unreviewed ids) are not named by any slice. Per the Slice 21 interfaces section ("Any module the slice 2 surface holds but this plan does not name also goes here"), they are left to slice 21.

**Method (as slices 13, 15 and 16).**
- Six classifier subagents ran in parallel, one per group, with no `via` and no `import`.
- The main agent checked the fragments mechanically with `scan-results/slice17/check.py`, which printed `ALL OK`.
- An Engineering subagent merged them unchanged.
- **Packet defect, corrected in flight:** group A's packet was sent with a literal `@BODY@` placeholder instead of the shared rules. The main agent sent the full rules by message before the classifier wrote its fragment, and the fragment passed the same check as the others.

| group | modules | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | xml.dom (minidom, expatbuilder, xmlbuilder, pulldom, …) | 657 | 30 | 51 | 627 |
| B | xml.etree, xml.sax, xml.parsers, pyexpat | 445 | 35 | 59 | 410 |
| C | pickle, pickletools, copyreg, marshal, shelve, dbm, json, plistlib, tomllib, xdrlib | 345 | 56 | 90 | 289 |
| D | sqlite3, csv, configparser, mailcap | 383 | 22 | 23 | 361 |
| E | zipfile, tarfile, zlib, gzip, bz2, lzma, compression | 413 | 85 | 101 | 328 |
| F | base64, binascii, struct, codecs, html, quopri, uu | 214 | 35 | 41 | 179 |
| total | | 2,457 | 263 | 365 | 2,194 |

## Diff summary

- **`maps/python.yaml`:** entries went from 1,111 to 1,374 (1,546 labels), and exclusions from 6,570 to 8,764. `git diff --numstat` shows 2,526 lines added and 0 deleted, so no existing decision changed (C67). 14 entries carry three labels, a first for the map; `validate` accepts them.
- **`tests/python/poi-sink.py`** (a C54-allowed hand fixture, annotations only): the new rule `poi-python-sink-file-write--sqlite3-connect` fires on the six `connect(...)` calls already in the fixture, at lines 36, 42, 65, 75, 84 and 90. Each of those lines now carries the rule id, following slice 13's `io.FileIO.read` precedent. tdd: the red run was test-rules `'ruleid' annotation with no YAML rule=`; the green run was `7/7: ✓ All tests passed`.
- **Generated:**
  - `rules/python/`: 1,546 rules (sink 687, source 469, propagator 104, config 103, sanitizer 88, entrypoint 73, crypto 19, guard 3), growing from 3,325,355 to 4,053,885 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 1,374 are mapped, 8,764 excluded and 12,258 unreviewed.

## Witness (main agent)

```
unreviewed ids in slice 17's modules       -> 0
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test                            -> exit 0; Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress                                -> exit 0
  pip   1339 findings, 0 errors; TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1357, over-match 92 -> precision 93.2%
  borg  1460 findings, 0 errors; TOTAL oracle sites 1358, found 1273 -> recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed
points before/after (slice 16's poi.jsonl saved at scan-results/slice17/before/)
  pip +2 (below), borg diff empty
source-sink                                 -> pip 18 functions (=), borg 34 (=)
scan wall time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   89.90 s   (5.0% of SCAN_SECONDS 1800)
  borg  117.37 s  (6.5% of SCAN_SECONDS 1800)   load average 25–54
```

**The corpora again use none of the newly decided ids** (`comm`: 0 and 0). This holds by construction for every remaining classification slice, because `entry-set-1.yaml` decided every id pip and borg use. From now on, pip and borg can show over-match from new entries, but they cannot confirm a new label.

## New points read by hand (pip +2; both count as over-match)

1. **`src/pip/_internal/utils/unpacking.py:254`, `tar.extractall(location, filter=pip_filter)`, labelled `tarfile.TarFile.extractall` sink/file-write. The label is right.** This is pip's tar extraction site, with pip's own member filter. The oracle has `#count any` on this line because mypy typed `tar` as `Any` there, so the hit is scored as over-match although the id and the meaning are correct.
2. **`src/pip/_internal/metadata/importlib/_dists.py:191`, `self._info_location.joinpath("scripts").iterdir()`, labelled `zipfile.Path.iterdir` source/file-read. The id and the meaning are wrong.** Line 189 narrows the receiver to `pathlib.Path`, and the oracle says `pathlib.Path.iterdir`, which the map already labels on the same line. The point comes from the C44 method-constructor branch `$X = $R.joinpath(...)` / `$R.joinpath(...).iterdir(...)`, which is guarded only by `import zipfile`: `zipfile.Path.joinpath` returns a `zipfile.Path`, and `joinpath` is a generic name that `pathlib` shares. This is the C76 name-only limit already recorded in slice 14 (pip `locations/__init__.py:96`), now through a new entry. It adds no source-sink function, but it puts an "archive entry names" source on a host directory listing. **Carried:** dropping method-constructor branches for names that pathlib or builtins also declare would be a C44 change (Gate 3). It is listed for slice 22 and the next Gate 3 touch.

The source-sink function lists are unchanged (pip 18, borg 34).

## C54

Recall is at least 90% on both corpora. The two new points belong to entries without `via: import`, so the import-entry precision check is unchanged. `io.BufferedIOBase.read` and `logging.Logger.info` stay **carried by name to slice 22**.

## Judgement calls to confirm

1. **Unpickling is labelled deserialize, not code-eval.** `pickle.load`/`loads`, `Unpickler.load` and `marshal.load`/`loads` are sink/deserialize plus source/deserialized, and their note says loading a pickle runs code. A query for `sink/code-eval` therefore does not find them. `pickle.Unpickler.find_class` is sink/code-eval, because it imports by name. roles.yaml defines deserialize as "decodes attacker-shaped bytes into typed values" and code-eval as "loads or evaluates code at runtime".
2. **SAX parsing is also net-outbound.** `xml.sax.parse` and the `parse` of `XMLReader`, `IncrementalParser`, `ExpatParser` and `XMLFilterBase` carry sink/net-outbound, because `saxutils.prepare_input_source` fetches a string that is not an existing file with `urllib.request.urlopen`. The main agent checked this in the installed CPython 3.14 source (`xml/sax/saxutils.py:365`). `xml.dom.xmlbuilder.DOMBuilder.parseURI`/`parse` and `DOMEntityResolver.resolveEntity` are net-outbound for the same reason.
3. **14 entries carry three labels**, for example `xml.dom.minidom.parse` and `xml.etree.ElementTree.parse`: sink/deserialize, sink/file-read for a path argument, and source/deserialized.
4. **`sqlite3.connect` is sink/file-write.** It also fires on `":memory:"`, which the rule cannot tell apart, so every function that opens an sqlite database carries a file-write sink.
5. **`mailcap.findmatch` is sink/process-exec plus propagator/format.** The process-exec label rests on the classifier's recall that `findmatch` runs each `test=` command through `os.system` (CVE-2015-20107). It was **not verified** against source: mailcap was removed in 3.13 and no local copy exists.
6. **Codec calls that fire on routine code.** `codecs.decode` is propagator/copy, so it also fires on routine UTF-8 decodes. `codecs.StreamReader.read*` / `StreamWriter.write*` are file-read / file-write on whatever stream they wrap.
7. **Archives.**
   - In-memory decompression (`zlib`/`bz2`/`lzma`/zstd `decompress` and the decompressor objects) is propagator/copy, following Go's `compress/*.NewReader`.
   - `tarfile.TarFile.chmod`/`chown` are config/permission.
   - The tarfile `FilterError` family is sanitizer/path-normalize, following `LinkOutsideDestinationError`.
   - `zipfile.ZipFile.extract`/`extractall` are file-write and noted as confined (D18.4).
8. **XML hardening switches.** The pyexpat `SetBillionLaughsAttackProtection*` / `SetAllocTracker*` setters are config/header, stretching "server limits". `setFeature(feature_external_ges, …)`, the real SAX XXE switch, is excluded because no config facet fits. The fetch it enables is already labelled on the parse call.
9. **Codec consistency.** The quoted-printable decoders (`quopri.decodestring`, `binascii.a2b_qp`) and the base-85 decoders are excluded. This follows the existing `email.quoprimime` exclusion and Go's `encoding/ascii85` remainder, and departs from the packet, which suggested mapping them. `binascii.a2b_uu` is propagator/copy.

## Carried to slice 22

- The seed entries' "provisional until slice N" notes (`sqlite3.Connection.execute`, `sqlite3.Cursor.execute`, `builtins.eval`, `http.client.HTTPResponse.read`, `io.RawIOBase.read`) were not finalised by their classification slices, and the slice numbers they give are stale after the slice 13 renumbering. Their decisions stand (C67).
- The C76/C44 name-only method-constructor limit for generic names (finding 2 above).

## Limits

- The corpora cannot confirm the new labels. pip's `extractall` hit is correct, but it is visible only because pip happens to call it on an Any-typed receiver.
- The scan times were taken at load average 25–54, with the ~25% run-to-run spread seen in slice 16.
