## Delivered

Slice 5 adds the Java generator and a seed map: `maps/java.yaml` validates and generates four Java rule files whose fixtures pass `make check`, and Go and Python output stays byte-identical. New interfaces are in `build/lang/java.py`: `Index` with entry-based `receivers`, `lookup`, `hierarchy`, `parent`, `bind_entries`, plus `check_entries`. `build/validate.py` and `build/generate.py` reach them only through optional hooks, which Go's and Python's `Index` lack. Diff from eba8c26 to 6853e84:

```text
build/lang/java.py              changed: Index, receivers/hierarchy/parent, check_entries, the measured shapes
build/common.py                 changed: vkey gains jdk(\d+)$; NAME_KINDS gains java (C31)
schema/map.schema.json          changed: lang java; allOf of python/java/go branches; `differs` (C38)
build/validate.py               changed: optional check_entries hook
build/generate.py               changed: 3-line bind_entries hook (Deviation 1, outside the Exact files)
tools/oracle/java/JavaMap.java  changed: `static` only when every overload is; `static-mixed` (C66)
build/surface_java.py           changed: accepts static-mixed
maps/java.yaml                  new: seed, 8 entries + 2 exclusions
coverage/java-api-surface.txt   rebuilt: 72 rows static -> static-mixed, nothing else
rules/java/, tests/java/generated/, coverage/java-coverage.json   generated
tests/tools/test_lang_java.py (new), test_validate.py, test_common.py, test_java_map.py, test_surface_java.py
```

The seed (C57, amended by C69: seven of eight kinds; every label provisional):

```text
java.lang.Runtime.exec                                     method        sink/process-exec
java.lang.System.getProperty                               method        source/env
java.io.FileInputStream                                    class         sink/file-read
javax.net.ssl.HostnameVerifier                             interface     config/tls
jdk.net.UnixDomainPrincipal                                record        source/ipc
java.lang.System.in                                        field         source/ipc
java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE   enum-constant config/permission
javax.jws.WebMethod                                        annotation    entrypoint/rpc
excluded: java.lang.Object.* [method]; enum type PosixFilePermission (C69)
```

## Proof

```text
promise                     -> witness                              -> observed (fixed bytes)
Java tests (C60, T23-T25)   -> (1) make java-test                    -> exit=0; 2 OK lines; 0 skipped/FAIL/ERROR; 12 T23-T25 rows ok
CI contract                 -> (2) make generate && make check       -> exit=0; 4 `  ok java/` lines = 4 fixture files; failed=0
Go/Python unchanged (T26)   -> (3) git diff --exit-code eba8c26 ...  -> exit=0
regress unchanged (C59)     -> (3) diff vs regress-before.txt        -> empty; both exits 0; 36 TOTAL
```

The regress diff ran before the review fixes; those touched only `build/lang/java.py`, `maps/java.yaml`, generated Java output and tests. The C65 gate withholds no form: no family fails 80% on either corpus. Code review: FIX FIRST, then **SHIP**. Round 1 found an interface-diamond lookup bug (`fc.close()` got `Channel.close`, not `InterruptibleChannel.close`; 87 combinations); the closer entry is now decided by ancestry, not `bases=` order, and both new tests were red on the old code. QA returned FAILED once, on one drifted evidence line, then **VERIFIED**.

## Limits

- Generated fixtures are valid for their kind but not compilable: the surface has no signatures and no `final`/`abstract` flags.
- Rule size grows with subtypes: `Throwable.getMessage` gives 49,834 lines (Known limits says 49,832); scan cost unmeasured, slice 6's `regress-java` meets it first.
- The class-wins half of `Index.closer` is untested (mutant `no_classwins` survives).
- Field reads also match assignment targets (`(T $X).f` on `x.f = v`).
- `_`-leading type names lose some generic forms (853 ids); ENGINE-NOTES §9b does not record this yet.
- `implements HostnameVerifier` and lambdas are not oracle sites, so they are left to classification.
- Kept by your rulings: C67's 16 range gaps, C68's 17 merged field+method rows, C66's 72 `static-mixed` rows. Five judgement calls in slice-5.md remain to confirm.

## Next

Slice 6: `make regress-java` measures map-alone recall, the floor and `source-sink` on both corpora for the seed map, with Go and Python regress unchanged; reviews code-review, adversarial, security. After slice 6, a Gate 4 update with the full cycle adds the classification, cross-check and docs slices (C55).

## Recommendation

Continue to slice 6: every witness passed, both reviews closed, and the open limits are measured or deferred to slice 6 and classification.

Slice 5 is complete. The completion commit is 6853e84 and the proof-line commit is cc99700, both pushed (base eba8c26).

Sources: evidence/slice-5.md (Engineering, Deviations 1-4, Judgement calls, Known limits, Direct witness, Reviews and verdicts, Limits carried forward); evidence/tdd-slice-5.md; 04-slices.md (Slice 5 and 6 rows, C55, C57, C66-C69); 00-status.md Slice 5; git diff eba8c26..6853e84.

Continue to slice 6, or what should change?
