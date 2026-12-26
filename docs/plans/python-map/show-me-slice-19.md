## Delivered

All 1,996 `encodings` ids are now reviewed: 144 entries and 1,852 exclusions. No API, generator, test or hand-fixture changed. The only changes are map data and the regenerated `rules/python/`, `tests/python/generated/` and `coverage/python-coverage.json`.

```diff
 maps/python.yaml                 (git diff --numstat: 2,151 added, 0 deleted)
-entries 1,709   exclusions 12,155
+entries 1,853   exclusions 14,007   labels 2,053
 coverage/python-coverage.json    (generated, 22,396 items)
-unreviewed encodings.* ids 1,996
+unreviewed encodings.* ids 0      (6,536 unreviewed overall; 70.8% reviewed)
```

- **A: 120 CJK stream entries.** For the 24 CJK multibyte codecs, `StreamReader.read`/`readline`/`readlines` are source/file-read (72) and `StreamWriter.write`/`writelines` are sink/file-write (48).
  - Why: C75 inheritance already puts the other 80 charsets in the generated `codecs.StreamReader.read` rule. The CJK classes declare read/write through `_multibytecodec`, so they are left out. The main agent checked the rule: `encodings.base64_codec` and `cp1252` are in it, and `big5` is not.
- **B: 24 decoders are propagator/copy:** base64/hex/uu, zlib/bz2, unicode_escape/raw_unicode_escape, and idna `ToUnicode`/`Codec.decode` plus the punycode decoders.
- **Excluded:** `encodings.search_function`, `idna.ToASCII`, `idna.nameprep`, the quopri codec and rot_13. Every charset `encode`/`decode` is also excluded (C64(1)), with the hazards written in the reasons.

## Proof

```
0 unreviewed ids   -> coverage            -> 0
rules self-test    -> make check          -> exit 0; passed=70 failed=0
oracle             -> make oracle-test    -> Ran 148 / OK; T46 0 mismatches (Engineering)
recall/precision   -> make regress        -> exit 0; pip 92.3% / 93.2%, borg 93.7% / 88.8%
points unchanged   -> diff vs slice 18    -> pip and borg: diff empty
no new hit         -> source-sink         -> pip 18 (=), borg 34 (=)
Go untouched       -> regress Go corpora  -> exit 0, no Go-visible file changed
```

Reviews:
- **qa=VERIFIED:** `sf-verification` found all six promises held and no blocking finding. The router began requiring this review after a software-factory update during this slice. Slices 15–18 were recorded before the rule existed.
- **fragment-check=OK.**
- The first `complete-slice` was refused because the verdict was missing. So 9c35629 holds only loop events, and adc75f5 holds the proof line.

Evidence limit: the corpora use 0 of the 1,996 ids, so they cannot confirm these labels.

**Scan cost: wall time follows machine load; user CPU time tracks the rules.**

| slice | rules | pip real | pip user | borg real | borg user |
|---|---:|---:|---:|---:|---:|
| 15 | 1,041 | 68.13 | 417.12 | 93.80 | 502.13 |
| 18 | 1,909 | 227.21 | 585.95 | 176.93 | 712.97 |
| 19 | 2,053 | 287.81 | 603.35 | 422.81 | 714.56 |

- From slice 15 to 19, rules doubled and CPU grew 1.45× on pip and 1.42× on borg.
- borg wall time went from 177 s to 423 s, but CPU only from 713 s to 715 s, at load average 50–150.
- The highest wall time, 423 s, is 23.5% of `SCAN_SECONDS` 1800.

## Limits

- The corpora cannot confirm this slice's labels (0 ids used), and the wall times were taken at load average 50–150.
- Carried to slice 22:
  - `unicode_escape.IncrementalDecoder` and `raw_unicode_escape.IncrementalDecoder` get no point from `decode`, which they inherit from the excluded `codecs.BufferedIncrementalDecoder`.
  - BASELINES should record user CPU time next to wall time.
  - C54 is unchanged: `io.BufferedIOBase.read` and `logging.Logger.info`.

## Next

Slice 20, classified UI, terminal and media (2,111 items):
- Modules: `tkinter`, `turtle`, `curses`, `termios`, `tty`, `readline`, `rlcompleter`, `wave`, `winsound`, `colorsys`.
- Removed modules: `msilib`, `ossaudiodev`, `audioop`, `aifc`, `sunau`, `sndhdr`, `imghdr`, `chunk`, `tkinter.tix`.

After slice 20, slices 21 and 22 remain.

## Recommendation

Continue. There are 0 unreviewed ids, every check passed, points and source-sink are unchanged, and qa=VERIFIED. Before continuing, confirm or change the five judgement calls:
1. Keep the 120 CJK stream read/write entries for parity with the 80 inherited-only charsets. The alternative is to exclude them, because `codecs.getreader` returns `codecs.StreamReader`.
2. Map the 15 class-member decoders in the bytes-to-bytes codecs. The alternative is to map only the 5 module-level `*_decode` functions.
3. Keep charset `encode`/`decode` excluded (C64(1)). Mapping them would need a new C row.
4. Keep the idna/punycode decoders as propagator/copy, with `ToASCII` and `nameprep` excluded.
5. Keep rot_13 and the quopri codec excluded.

Slices 1–19 are done and 20–22 are open. Gates 1–4 are approved. The judgement calls and options from slices 15–18 are still carried and unanswered.

Sources: evidence/slice-19.md; 04-slices.md (Slice 19 and 20 rows and interfaces); 00-status.md (slice 19 proof line); commits 13172d4, 9c35629, adc75f5.

Continue to Slice 20 (classify UI, terminal and media), or what should change?
