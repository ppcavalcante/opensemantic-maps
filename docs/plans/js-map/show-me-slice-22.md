## Delivered

Every one of the 2,276 ids in slice 22's ten packages is now decided, with 0 unreviewed: 58 mapped, 2,218 excluded. The decompressors (39) and the whole-stream copies (18) are propagator/copy. `stream/consumers.json` is sink/deserialize and source/deserialized. Generic streams, `events`, `buffer`, `string_decoder`, the compressors and the WHATWG streams are excluded, except `DecompressionStream`.

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| zlib / zlib/iter | 1,181 / 40 | 30 / 8 | 1,151 / 32 |
| stream / stream/iter / stream/web | 518 / 177 / 180 | 2 / 10 / 1 | 516 / 167 / 179 |
| stream/consumers / stream/promises | 6 / 11 | 6 / 1 | 0 / 10 |
| buffer / events / string_decoder | 49 / 111 / 3 | 0 / 0 / 0 | 49 / 111 / 3 |

```diff
  maps/javascript.yaml   +58 entries, +175 exclusions (100 exact ids, 75 globs); no other package changed
+ rules/javascript/poi-propagator.yaml   +57 rules (copy)
+ rules/javascript/poi-sink.yaml, poi-source.yaml   +1 each (stream/consumers.json)
  tests/javascript/generated/, coverage/javascript-coverage.json   regenerated
  build/lang/javascript.py, tests/javascript/poi-*   unchanged (no generator change, no tdd cycle)
```

No signatures changed. Every earlier rule is byte-identical. Whole map: 959 rules in 8 role files, 198 fixture files; 908 mapped, 14,110 excluded, 2,102 unreviewed.

## Proof

- Decided ids -> witness block (1) -> `0` unreviewed, `2276` decided.
- Rule tests -> `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` -> exit 0, `Ran 579 tests` OK, `passed=294 failed=0`, 0 timed out; slowest pair 19.58 s.
- Recall -> `make regress-javascript`, with slice 21's figures for comparison:
  - pm2: map alone 1447/1476 (98.0%), +overlay 1452/1476 (98.4%), precision 100%. Unchanged in every field, and `poi.jsonl` is byte-identical.
  - verdaccio: map alone 393/492 (79.9%), +overlay 471/492 (95.7%), precision 99.8% (`notify.ts:47`). It gained 8 oracle sites and all 8 were found: `stream/promises.pipeline` 7/7 and `stream.pipeline` 1/1. Each was read at its line (`prettify.ts:113`, `stage-storage.ts:328`, `storage.ts:470/474/543/559/1457/1513`).
  - The regress diff is empty.
- source-sink -> no new function. There are 67 (pm2 66, verdaccio 1), the same as slice 21's, and none holds a slice 22 point.
- C34 (2) -> no stream, emitter or Blob member is mapped. 2,440 inherited rows were measured (9 entries, 2,113 excluded, 318 unreviewed), and 0 `differs:` reasons were needed, including slice 20's 1,213 crypto rows. Mapping a parent would have forced these changes:

| parent mapped | entries needing `differs:` | excluded rows needing an entry |
|---|---:|---:|
| `stream.Writable.write` | 3 | 23 (16 crypto) |
| `stream.Writable.end` | 3 | 23 (16 crypto) |
| `stream.Readable.read` | 3 | 20 (14 crypto) |
| `stream.Stream.pipe` | 0 | 31 (16 crypto) |

- Why the reviews looped -> a scratch script wrote the map's YAML `''` inside Python literals. That dropped every apostrophe and left 21 placeholders (`{BOMB}`, `{prec}`, …) unfilled. Rework 2 also fixed 31 "writers side" reasons. These were text fixes only. Every round judged the labels sound, round 1 accepted all 13 calls, and no label, pattern or fixture changed. Label review: FIX FIRST twice, then the fix. Code review: FIX FIRST, then SHIP. QA: VERIFIED.

## Limits

Each judgement call you confirm, with its cost (`[!]` = the calls to look at hardest):

1. [!] The members of generic streams are excluded (`Readable`, `Writable`, `Duplex`, `Transform`, `PassThrough`, `Stream`), and the concrete streams keep their entries. Cost: a value typed only as a stream gets no read/data point, and `src.pipe(dst)` gets no point while `pipeline(src, dst)` does.
2. [!] The 39 decompressors are propagator/copy, and every note names the decompression bomb. Cost: no facet names the bomb, and a propagator makes no `source-sink` function.
3. [!] `maxOutputLength` is excluded with the option bags. Cost: a bounded and an unbounded `gunzipSync(buf)` get the same point. zlib/iter and `DecompressionStream` have no bound at all.
4. `pipeline`, `stream/promises.pipeline` and `pipeTo`/`pipeToSync` are propagator/copy, `args: [0]`. Cost: the source and destination decide what is copied, and no `source-sink` function results.
5. [!] `stream/consumers.json` is sink/deserialize + source/deserialized; the other whole-stream readers are copy. Cost: `await json(req)` is not counted by `source-sink`, and `req.toArray()` gets no point.
6. [!] `events` is excluded whole, `on` and `once` included. Cost: `await once(req, 'data')` gets no source point, and `emit(name, …)` with a name from input gets no reflection point.
7. Compressors and `crc32` are excluded. Cost: the CRIME/BREACH length leak has no point.
8. Blob, File and `SlowBuffer` are excluded. Cost: none measured.
9. `transcode`, `string_decoder`, `isUtf8`/`isAscii` are excluded. Cost: a UTF-8 validity check gets no sanitizer point.
10. `buffer.resolveObjectURL` is excluded. Cost: none measured.
11. The WHATWG streams are excluded, except `DecompressionStream`. Cost: `response.body.getReader().read()` gets no point of its own.
12. [!] The `stream/iter` writer interfaces are excluded. Cost: `FileHandle.writer().write(d)` gets no file-write point.
13. Every entry uses the default via, based on the probe. Cost: the import guard is file-wide, so a shadowed `pipeline` gets node's point.

Carried forward:
- The decompression bomb is noted, not labelled (Limits 1).
- Generic streams and event helpers get no point (Limits 2, 3).
- `FileHandle.writer()` writes get no point (Limits 4).
- Only `pipeline` has corpus sites; the rest is checked by fixtures and the probe (Limits 5).
- 318 unreviewed inherited rows go to later slices (Limits 6).
- The import guard is file-wide (Limits 7).
- The time watch: scans took 174.4 s and 174.6 s under load (Limits 8).
- Limits 9: on a `FileHandle`, the read side has file-read points but the `writer()` side has none. The proposed fix is a Gate 4 follow-up (slice 23's C-row, or after slice 25) that maps `fs/promises.FileHandle.writer` as sink/file-write.

## Next

Slice 23 is the last classification slice. It covers the remaining modules (2103 ids): `test`, `test/reporters`, `perf_hooks`, `tty`, `os`, `util`, `util/types`, `v8`, `async_hooks`, `readline`, `readline/promises`, `assert`, `assert/strict`, `diagnostics_channel`, `console`, `domain`, `timers`, `timers/promises`, `trace_events`. It starts once you confirm slice 22's judgement calls (C124).

## Recommendation

Continue. Rule tests, regress, reviews and QA are clean. The review loops were text-only, recall rose on verdaccio with nothing lost, and C34 (2) binds no row. "Continue" confirms calls 1–13 as a C-row before slice 23. To re-steer, name any call to re-decide, or ask to put Limits 9's `FileHandle.writer` fix into slice 23's C-row.

Slice 22 is complete; its proof line is in `00-status.md`, at commit ca63a55.

Sources: `evidence/slice-22.md` (Files, Counts, Witness results, Recall, Judgement calls 1–13, source-sink hits read, Label review, Reviews, Limits 1–9, Rework 1, Rework 2); `00-status.md` (slice 22 proof line); `04-slices.md` rows 22 and 23.

Continue to slice 23, or re-steer?
