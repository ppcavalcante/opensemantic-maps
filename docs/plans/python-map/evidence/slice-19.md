# Slice 19: classified `encodings`

Branch `python-map`, base `d943877` (the slice 18 presentation commit).

**Size check (C50).** The `encodings` package has 1,996 items on the committed surface, and all of them were unreviewed. The Slice 19 interfaces section gives 1,732 items. Both counts are under 3,500, so the slice was not split.

**Method (as slices 13 and 15–18).** Two classifier subagents ran in parallel, and the main agent's check (`scan-results/slice19/check.py`) printed `ALL OK`. An Engineering subagent merged the fragments unchanged.

| group | contents | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | the charset codec modules (cp*, latin_1, utf_*, CJK multibyte codecs, mac_*, koi8_*, …) | 1,780 | 120 | 120 | 1,660 |
| B | package-level names; bytes-to-bytes codecs (base64, hex, uu, zlib, bz2, quopri), rot_13, idna, punycode, unicode_escape, raw_unicode_escape, utf_8_sig, charmap, mbcs, oem, undefined | 216 | 24 | 24 | 192 |
| total | | 1,996 | 144 | 144 | 1,852 |

**What was mapped.**
- **A: the read and write methods of the 24 CJK multibyte codecs.** `StreamReader.read`/`readline`/`readlines` are source/file-read (72), and `StreamWriter.write`/`writelines` are sink/file-write (48), following `codecs.StreamReader.read`/`StreamWriter.write` from slice 17.
  - The other 80 charsets need no entries. Their stream classes only inherit these members, and C75's `receivers()` already puts them in the generated `codecs.StreamReader.read` rule. The main agent checked the rule: `encodings.base64_codec` and `cp1252` are in it, and `big5` is not.
  - The CJK classes declare their read and write through `_multibytecodec`, so without these entries a `big5` stream read would get no point while a `cp1252` one does.
- **B: 24 decoders as propagator/copy.**
  - base64/hex/uu `*_decode`, `Codec.decode` and `IncrementalDecoder.decode` follow `base64.b64decode` and `binascii.a2b_*`.
  - zlib/bz2 codec decoders follow `zlib.decompress`/`bz2.decompress` (decompression bomb).
  - unicode_escape/raw_unicode_escape `Codec.decode`/`StreamReader.decode` follow `html.unescape`, `urllib.parse.unquote` and `strconv.Unquote`.
  - idna `ToUnicode`/`Codec.decode` and the punycode decoders (homographs after an ASCII host check) have no Go stdlib precedent. Go has no IDNA, so they cite the nearest decoders.
- **Excluded, among others:**
  - `encodings.search_function`: it imports only `encodings.<name>` and refuses dotted names, so it is not code-eval like `importlib.import_module`.
  - `idna.ToASCII`, which is an encoder and not a sanitizer (D18.6), and `idna.nameprep`.
  - The quopri codec, following the `quopri.decodestring` exclusion.
  - rot_13, which cannot introduce `/ . < %` or CR/LF.
  - Every charset `encode`/`decode`, under C64(1). The classifier checked the charset hazards and recorded them in the reasons, not as labels: UTF-7 decoding `+ADw-script+AD4-` gives `<script>`, ISO-2022/HZ escape sequences swallow quote characters, and ten CJK codecs can produce a 0x5C (backslash) trail byte.

## Diff summary

- **`maps/python.yaml`:** entries went from 1,709 to 1,853 (2,053 labels), and exclusions from 12,155 to 14,007. `git diff --numstat` shows 2,151 lines added and 0 deleted (C67).
- **Generated:**
  - `rules/python/`: 2,053 rules (sink 975, source 572, propagator 143, config 103, crypto 95, sanitizer 89, entrypoint 73, guard 3), growing from 4,639,217 to 4,819,988 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 1,853 are mapped, 14,007 excluded and 6,536 unreviewed (70.8% reviewed).
- Engineering made no generator, test or hand-fixture change.

## Witness (main agent)

```
unreviewed encodings.* ids                  -> 0
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (Engineering's run)        -> Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress                                -> exit 0
  pip   1340 findings, 0 errors; recall 92.3%; points 1358, over-match 93 -> precision 93.2%
  borg  1460 findings, 0 errors; recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed
points before/after (slice 18's poi.jsonl saved at scan-results/slice19/before/)
  pip and borg: diff empty
source-sink                                 -> pip 18 functions (=), borg 34 (=)
scan time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   real 287.81 s (16.0% of SCAN_SECONDS 1800)   user 603.35 s
  borg  real 422.81 s (23.5% of SCAN_SECONDS 1800)   user 714.56 s   load average 50–150
```

The corpora use none of the 1,996 ids decided here (`comm`: 0 and 0).

## Scan cost: use CPU time, not wall time

Wall time on this machine follows load, not the rules. The `user` CPU time from the same `/usr/bin/time -p` runs does not depend on load, and it tells a steady story:

| slice | rules | pip real | pip user | borg real | borg user |
|---|---:|---:|---:|---:|---:|
| 15 | 1,041 | 68.13 | 417.12 | 93.80 | 502.13 |
| 16 | 1,181 | 101.38 | 445.07 | 151.36 | 585.23 |
| 17 | 1,546 | 89.90 | 504.23 | 117.37 | 625.57 |
| 18 | 1,909 | 227.21 | 585.95 | 176.93 | 712.97 |
| 19 | 2,053 | 287.81 | 603.35 | 422.81 | 714.56 |

From slice 15 to slice 19 the rules doubled, while CPU time grew 1.45× on pip and 1.42× on borg. Slice 19's jump in wall time (borg 177 s to 423 s) comes with almost no change in CPU (713 s to 715 s), so it is load. With about 10 cores free, wall time is roughly CPU time divided by the cores available. **Carried to slice 22:** BASELINES should record user CPU time next to wall time, and wall time is only the `SCAN_SECONDS` check. The highest wall time so far is 423 s, which is 23.5% of the limit.

## C54

Unchanged. `io.BufferedIOBase.read` and `logging.Logger.info` stay carried to slice 22.

## New source-sink hits read by hand

There are none: the point lists are identical.

## Judgement calls to confirm

1. **The 120 CJK stream read/write entries** give parity with the 80 inherited-only charsets. The alternative was to exclude them because nobody constructs `encodings.big5.StreamReader` directly (`codecs.getreader` returns `codecs.StreamReader`).
2. **The 15 class-member decoders in the bytes-to-bytes codecs** are mapped next to the module-level `*_decode` functions. The smaller alternative is to map only the 5 module functions.
3. **Charset `encode`/`decode` stay excluded (C64(1)), with the hazards in the notes.** Mapping them would need a new C row.
4. **idna/punycode decoders are propagator/copy.** `ToASCII` and `nameprep` are excluded.
5. **rot_13 and the quopri codec are excluded.**

## Carried to slice 22

- `unicode_escape.IncrementalDecoder` and `raw_unicode_escape.IncrementalDecoder` inherit a public `decode` from `codecs.BufferedIncrementalDecoder`, which is excluded as codec machinery. `IncrementalDecoder().decode(x)` on these two codecs therefore gets no point (Engineering finding).
- Scan cost should be reported as CPU time (above).

## Limits

- The corpora cannot confirm this slice's labels (0 ids used).
- The wall times were taken at load average 50–150.

## Review (sf-verification): VERIFIED

The router now requires `--review qa=VERIFIED` from `sf-verification` on every slice. This rule arrived with a software-factory skill update during slice 19. Slices 15–18 were recorded before it existed.

`sf-verification` marked all six promises held:
- 0 unreviewed `encodings.*` ids;
- a fresh `make check` exit 0;
- the regress figures match the logs;
- the before/after artifacts are byte-identical, and source-sink is 18/18 and 34/34;
- the scan times match the logs;
- only the row's files changed, and a YAML comparison shows 0 of the 1,709 old entries and 12,155 old exclusions changed.

It raised no blocking finding. Its non-blocking notes:
- the 1,732 in the interfaces section predates slice 14's surface;
- the exit status of `make regress` is recorded only in the witness log;
- the regress run's rules predate the commit, but `generate.py --check` shows the committed rules equal a regeneration.

The first `complete-slice` attempt was refused because this verdict was missing. Commit 9c35629 therefore carried only loop events, and the proof line is recorded in the commit after it.
