# Slice 18: classified code loading, introspection and crypto

Branch `python-map`, base `c7f0639` (the slice 17 presentation commit).

**Size check (C50).** Counted the way C50 counts, the slice's 26 named live modules hold 2,073 items on the committed surface, and 2,008 of them are unreviewed. C50 says the removed modules "are not counted here; they go with their topic", so they are left out of the count. The Slice 18 interfaces section gives 2,191 items. Both counts are under the 3,500 limit, so the slice was not split. The removed modules `distutils`, `lib2to3`, `imp`, `crypt`, `spwd` and `nis` bring the ids to classify to **3,726**.

**Method (as slices 13 and 15–17).**
- Six classifier subagents ran in parallel, with no `via` and no `import`. Each packet carried the full rules inline.
- The main agent checked the fragments mechanically with `scan-results/slice18/check.py`, which printed `ALL OK`.
- An Engineering subagent merged them unchanged.

| group | modules | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | ast, code, codeop, dis, runpy, compileall, py_compile | 583 | 14 | 15 | 569 |
| B | importlib (all), pkgutil, zipimport, site, sysconfig, imp | 346 | 75 | 86 | 271 |
| C | inspect, types, traceback, gc, trace, pdb, bdb | 615 | 41 | 43 | 574 |
| D | ctypes, hashlib, hmac, secrets, random, getpass, uuid, crypt, spwd, nis | 534 | 112 | 113 | 422 |
| E | distutils | 926 | 68 | 77 | 858 |
| F | lib2to3 | 722 | 25 | 29 | 697 |
| total | | 3,726 | 335 | 363 | 3,391 |

## Diff summary

- **`maps/python.yaml`:** entries went from 1,374 to 1,709 (1,909 labels), and exclusions from 8,764 to 12,155. `git diff --numstat` shows 3,908 lines added and 0 deleted, so no existing decision changed (C67).
- **Generated:**
  - `rules/python/`: 1,909 rules (sink 927, source 500, propagator 119, config 103, crypto 95, sanitizer 89, entrypoint 73, guard 3), growing from 4,053,885 to 4,639,217 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 1,709 are mapped, 12,155 excluded and 8,532 unreviewed (61.9% reviewed).
- Engineering made no generator, test or hand-fixture change.

## Witness (main agent)

```
unreviewed ids in slice 18's modules       -> 0
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (Engineering's run)        -> Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress                                -> exit 0
  pip   1340 findings, 0 errors; TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1358, over-match 93 -> precision 93.2%
  borg  1460 findings, 0 errors; TOTAL oracle sites 1358, found 1273 -> recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed
points before/after (slice 17's poi.jsonl saved at scan-results/slice18/before/)
  pip +1 (below), borg diff empty
source-sink                                 -> pip 18 functions (=), borg 34 (=)
scan wall time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   227.21 s  (12.6% of SCAN_SECONDS 1800)
  borg  176.93 s  (9.8% of SCAN_SECONDS 1800)    load average 142–205
```

The corpora use none of the 3,726 ids decided here (`comm`: 0 and 0), as slice 17 said would hold for every remaining slice.

## New point read by hand (pip +1; counted as over-match)

**`src/pip/_internal/locations/_distutils.py:58`, `d.parse_config_files()`, labelled `distutils.dist.Distribution.parse_config_files` sink/file-read. The label is right.** `d = Distribution(dist_args)` comes from `from distutils.dist import Distribution`, and the call reads the system `distutils.cfg`, `~/.pydistutils.cfg` and `./setup.cfg`. The oracle has `#count removed-module` on this line, because distutils does not exist under 3.14, so the point is scored as over-match. The source-sink function lists are unchanged.

## C54

Recall is at least 90% on both corpora. The new point is on an entry without `via: import`. `io.BufferedIOBase.read` and `logging.Logger.info` stay **carried by name to slice 22**.

## Findings (carried to slice 22)

1. **Two code-loading or crypto names are missing from the surface.** Engineering found these while merging, and the main agent checked them against the stubs and the surface:
   - `importlib.__import__` and `builtins.__import__` are absent because the surface leaves out dunder names (the Q17 dunder rule, `#count dunder`). The C62 shapes do handle `__import__(...)` as a builtin alias pattern, but there is no id to map it to.
   - `hashlib.scrypt` is absent. The stub re-exports it explicitly (`from _hashlib import … scrypt as scrypt`), but typeshed's 3.11–3.14 `hashlib.__all__` leaves it out, and the resolver follows `__all__`. `hashlib.pbkdf2_hmac` is in both, so it is in the surface.
   - `secrets.compare_digest` is **not** missing: it is an alias of `hmac.compare_digest` (C43).

   Both gaps are surface-contract questions (C28/C43, Q17), so they belong to Gate 3 or slice 22, not to this slice.
2. **`get_data` is labelled inconsistently.** `zipimport.zipimporter.get_data` carries only source/file-read. Its siblings `importlib.abc.FileLoader.get_data`, `ResourceLoader.get_data`, `ExtensionFileLoader.get_data` and the existing `pkgutil.get_data` carry sink/file-read plus source/file-read.

## Judgement calls to confirm

1. **`ast.literal_eval` is labelled like `json.loads`:** sink/deserialize plus source/deserialized. The packet offered sanitizer/type-coerce or exclusion. The note records that it is the safe replacement for `eval` but not denial-of-service safe. `ast.parse` and lib2to3's `Driver.parse_string`/`parse_stream`/`parse_tokens` are excluded, following Go's `go/parser` remainder.
2. **Code-eval chains are labelled at one call each:** `importlib.abc.Loader.exec_module`, `ExtensionFileLoader.create_module`, `EntryPoint.load`, `site.addsitedir`/`addpackage`/`addsitepackages` (`.pth` import lines), `pkgutil.walk_packages`, and `SourceLoader.source_to_code`. `find_spec`, `spec_from_file_location` and `module_from_spec` are excluded as steps of a chain.
3. **The debugger and console entry points are code-eval:** `pdb.set_trace`, `post_mortem`, `pm`, `run*` and `main`, `bdb.Bdb.run*`, `code.interact`/`InteractiveConsole`, and `runpy.run_path`. This follows the `builtins.breakpoint` decision.
4. **`random.*` and `random.Random.*` are crypto/rng with a "not cryptographically secure" note.** This covers 56 labels and mirrors Go's `math/rand` exactly. `secrets.*` and `random.SystemRandom` are the secure rng. `uuid.uuid1`/`uuid6`/`uuid8` are crypto/rng with a "not random" note, and `uuid3`/`uuid5` are crypto/hash. Go's stdlib has no uuid.
5. **The raw-memory ctypes calls are sink/reflection** (`memmove`, `memset`, `string_at`, `cast`, `addressof`, `POINTER`/`pointer`, `pythonapi`, following Go's `unsafe`). The library loaders (`CDLL` family, `LoadLibrary`, `cdll`/`windll` variables, `find_library`, `dyld_find`) are code-eval, and `find_library` is also process-exec.
6. **Password material.** `spwd.getspnam`/`getspall` are crypto/key-material, because they return shadow password hashes. `crypt.crypt` is crypto/kdf, not the packet's crypto/hash.
7. **`trace.CoverageResults` and `trace.Trace.results` are file-read plus deserialize**, because they unpickle `infile`. The classifier read the source to confirm this.
8. **Mutable locals and namespaces are sink/reflection:** the frame-locals proxies (`inspect.getgeneratorlocals` and the others, `pdb.Pdb.curframe_locals`) and `types.FrameType.f_globals`/`f_builtins`. The classifier tested writability on 3.14.
9. **distutils has 22 log-write entries** (announce, warn and the log helpers). This is the largest block to trim if you want a smaller map. `CCompiler.compile`/`link`/`preprocess`/`set_executables` are process-exec.
10. **lib2to3's `RefactoringTool` constructors are code-eval**, because they `__import__` each fixer by name. The classifier read the 3.12 source to confirm this.

## Limits

- The corpora cannot confirm this slice's labels. The one new pip point is correct, but the oracle cannot score it (removed module).
- The scan times were taken at load average 142–205, the highest so far. They are not comparable across slices.
