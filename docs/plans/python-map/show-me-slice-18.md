## Delivered

Every id in slice 18's modules is now decided in `maps/python.yaml`: 3,726 ids, giving 335 entries (363 labels) and 3,391 exclusions. That count includes the removed modules `distutils`, `lib2to3`, `imp`, `crypt`, `spwd` and `nis`. C50 counts 2,073 items, because it leaves the removed modules out ("they go with their topic"), and the Slice 18 interfaces section gives 2,191. Both are under 3,500, so the slice was not split. Engineering changed no generator, test or hand fixture, so no signature changed.

```diff
 maps/python.yaml      +3,908 lines, 0 deleted (no existing decision changed, C67)
-  entries 1,374 (1,546 labels)  exclusions  8,764
+  entries 1,709 (1,909 labels)  exclusions 12,155
 rules/python/   1,909 rules, 4,053,885 -> 4,639,217 bytes        (generated)
 coverage/python-coverage.json   22,396 items: 1,709 mapped, 12,155 excluded,
                                 8,532 unreviewed (61.9% reviewed) (generated)
```

| group | modules | ids | entries | exclusions |
|---|---|---:|---:|---:|
| A | ast, code, codeop, dis, runpy, compileall, py_compile | 583 | 14 | 569 |
| B | importlib (all), pkgutil, zipimport, site, sysconfig, imp | 346 | 75 | 271 |
| C | inspect, types, traceback, gc, trace, pdb, bdb | 615 | 41 | 574 |
| D | ctypes, hashlib, hmac, secrets, random, getpass, uuid, crypt, spwd, nis | 534 | 112 | 422 |
| E | distutils | 926 | 68 | 858 |
| F | lib2to3 | 722 | 25 | 697 |

**Judgement calls to confirm** (numbered as in the evidence):
1. **`ast.literal_eval` is labelled like `json.loads`:** sink/deserialize plus source/deserialized, not the packet's sanitizer/type-coerce or an exclusion. The note says it is the safe replacement for `eval` but is not denial-of-service safe. `ast.parse` and lib2to3's `Driver.parse_*` are excluded (Go `go/parser` precedent).
4. **`random.*` and `random.Random.*` are crypto/rng, with a "not cryptographically secure" note** (56 labels, mirroring Go's `math/rand`). `secrets.*` and `random.SystemRandom` are the secure rng. `uuid.uuid1`/`uuid6`/`uuid8` are crypto/rng ("not random"), and `uuid3`/`uuid5` are crypto/hash.
2. Code-eval chains get one labelled call each (`Loader.exec_module`, `EntryPoint.load`, `site.addsitedir` and others). `find_spec`, `spec_from_file_location` and `module_from_spec` are excluded.
3. The debugger and console entry points (`pdb.set_trace`/`run*`, `bdb.Bdb.run*`, `code.interact`, `runpy.run_path`) are code-eval, as `builtins.breakpoint` is.
5. The raw-memory calls in ctypes are sink/reflection (Go `unsafe` precedent). Its library loaders are code-eval, and `find_library` is also process-exec.
6. `spwd.getspnam`/`getspall` are crypto/key-material. `crypt.crypt` is crypto/kdf, not crypto/hash.
7. `trace.CoverageResults` and `Trace.results` are file-read plus deserialize, because they unpickle `infile`.
8. Mutable frame locals and `types.FrameType.f_globals`/`f_builtins` are sink/reflection (writability tested on 3.14).
9. distutils has 22 log-write entries, the largest block to cut if you want a smaller map. The `CCompiler.compile`/`link` family is process-exec.
10. The `RefactoringTool` constructors in lib2to3 are code-eval, because they `__import__` each fixer.

## Proof

Before: 2,008 of the 2,073 counted items were unreviewed. After: none in the slice's modules.

```
unreviewed ids in slice 18's modules -> 0
make check        exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0
make oracle-test  (Engineering) Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress      exit 0; Go corpora: no Go-visible file changed
  pip   recall 92.3%  precision 93.2%  (points 1358, over-match 93; +1 new)
  borg  recall 93.7%  precision 88.8%  (points diff empty)
source-sink       pip 18 functions (=), borg 34 (=); no new function
scan wall time    pip 227.21 s, borg 176.93 s of SCAN_SECONDS 1800
                  at load average 142-205; not comparable across slices
```

The one new pip point was read by hand: `locations/_distutils.py:58` `d.parse_config_files()` -> `distutils.dist.Distribution.parse_config_files` sink/file-read. **The label is right.** The oracle scores it as over-match because distutils is a removed module. The corpora use none of the 3,726 ids (`comm`: 0 and 0). Reviews for this row: `none`; `fragment-check=OK` stands in. C54 holds (recall >= 90% on both corpora), and `io.BufferedIOBase.read` and `logging.Logger.info` are still carried by name to slice 22.

## Limits

- The corpora cannot confirm any of this slice's labels. The one new point is correct, but the oracle cannot score it.
- Carried to slice 22 (surface-contract questions for Gate 3 or slice 22, C28/C43, Q17):
  - The surface is missing `importlib.__import__` and `builtins.__import__`, because of the Q17 dunder rule.
  - It is also missing `hashlib.scrypt`, which is not in typeshed's 3.11-3.14 `hashlib.__all__`.
  - `secrets.compare_digest` is not missing: it is an alias of `hmac.compare_digest` (C43).
- Also carried to slice 22: `zipimport.zipimporter.get_data` carries only source/file-read, while its `get_data` siblings in `importlib.abc` and `pkgutil` carry sink/file-read plus source/file-read.
- The open questions from slices 15-17 (the extra-corpus option and the earlier judgement calls) are still unanswered and still carried.

## Next

Slice 19, "Classified: `encodings`": the module `encodings` (1,732 items), which is codec classes and mostly bulk exclusions. It is re-measured against C50 at the start and split only above 3,500. Acceptance is as for slice 13, and Reviews is `none`.

## Recommendation

Continue to Slice 19. The witness passes, no existing decision changed, C54 shows no shortfall, and no new source-sink function appeared. Before that, confirm the ten judgement calls, especially 1 and 4, and say whether the two surface gaps should go to Gate 3 or wait for slice 22.

Slice 18 complete (router complete-slice recorded); slices 1–18 done, 19–22 open; Gates 1–4 approved.

Sources: evidence/slice-18.md; 04-slices.md (Slice 18 and 19 rows, `### Slice 18/19 interfaces`, C50, C54, C67); 00-status.md (slice 18 proof line, C54 note); commits ca93512, 09da880.

Continue to Slice 19 (classify encodings), or what should change?
