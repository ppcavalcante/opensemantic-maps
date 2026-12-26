## Delivered

Java now has an enumerated API surface: `make surface-java` writes `coverage/java-api-surface.txt` for releases 8-27, and the existing `common.load_surface` reads it with every id split at its package. `common.load_surface` and `split_api` are unchanged; no Go or Python map, rule, fixture or coverage file was touched (QA: `git diff ec0d7c4` touches no Go/Python path).

```diff
 Makefile                          # + JAVA_HOME, JAVA_FINGERPRINT, JAVA_SURFACE; surface-java, java-fingerprint, java-test
+tools/oracle/java/JavaMap.java    # surface mode: C3 module rule, id rule, removal/preview flags, #fingerprint, C16 exit 3
+build/surface_java.py             # runs the 20 releases (JOBS = 4), merges them, runs the refusal checks
+build/lang/java.py                # canonical_fingerprint and surface_fingerprint only (C61 (5))
+coverage/java-api-surface.txt     # 50,240 rows, from make surface-java
+tests/tools/test_java_map.py      # T1-T6
+tests/tools/test_surface_java.py  # T19-T22, T36a, T42
+docs/plans/java-map/evidence/regress-before.txt   # Go/Python baseline, taken at ec0d7c4
```

The surface: 50,240 names (method 39,138; field 3,938; class 3,620; interface 1,758; enum-constant 1,501; enum 168; annotation 114; record 3) in 277 packages. 19 kind changes across releases, all real JDK history (e.g. 13 `java.lang.foreign` types went from class (19) to interface (20)).

Mechanical: `coverage/java-api-surface.txt` is generated (50,521 of the diff's 51,737 inserted lines); `JAVA_FINGERPRINT` is the reviewed pin. Behavior change: the Java tests also run in `make check`'s `unit` step (Engineering deviation 8) and skip where the pinned JDK is absent.

## Proof

```text
(0) regress-before.txt     -> 36 TOTAL lines; regress-go exit=0, regress-python exit=0
(1) make java-fingerprint  -> vendor=Homebrew;runtime=27;ct.sym=29c9497f...30544937;modules=55720b0a...96f97458
    shasum -a 256 "$JH/lib/ct.sym" "$JH/lib/modules" -> the same two hashes
(2) make surface-java      -> exit 0; four-name count 4; grep -vc '^#' -> 50240 (bar: at least 49,198)
(3) load_surface           -> 50240, org.omg.CORBA, java.util
(4) make java-test         -> exit 0; OK, OK (skipped=1); T1-T6, T19-T22, T36a, T42 ... ok
```

Failed before, passes now (tdd-slice-1.md): T42 red ``make: *** No rule to make target `java-fingerprint'.  Stop.``; T19 red `ModuleNotFoundError: No module named 'surface_java'`. `make check` exit 0 in 15 min 21 s at load averages of 20-47; `test-rules.sh` printed `passed=70 failed=0 no-fixture=0`.

Code review SHIP; findings 1, 4, 5 fixed, surface byte-identical after them (`cmp`). QA VERIFIED on the post-fix bytes: all 20 releases rerun, 0 package-split mismatches over 50,240 ids; `make unit` 217 tests OK (skipped=113).

Evidence limit: the `JavaMap.java` empty-package refusal (finding 1) was never observed red, since the pinned JDK never reaches it. The source launcher's compile cost is not measured apart.

## Limits

Three decisions for you before slice 5 (QA confirmed they do not block slice 1):

| Decision | What the surface does now | Example |
|---|---|---|
| (a) | a collapsed overload mixing static and instance is marked `static` (70 names at 27) | `AccessibleObject.setAccessible`, `Integer.toString` |
| (b) | 16 ids have gaps inside their release range (8u backports absent in 9-10), which `added=`/`removed=` cannot express | `MGF1ParameterSpec.SHA512_224` |
| (c) | 17 field+method name pairs are one `method` row carrying both `returns=` and `type=` | `ByteArrayInputStream.mark` |

Engineering deviations 2-8 (slice-1.md) were accepted by code review.

## Next

Slice 2: the oracle lists JDK uses exactly on fixture corpora, loads no corpus or jar code, and gives the shape shares of remoting from sources alone. Reviews: code-review, security. It needs network to github.com for the remoting clone.

## Recommendation

Continue to slice 2: every slice-1 witness passed, code review is SHIP and QA VERIFIED; decisions (a)-(c) are due before slice 5, not now.

Slice 1 complete: completion commit 1803c41; proof line in 00-status.md: code-review=SHIP, qa=VERIFIED.
Sources: 04-slices.md (Slice 1 row, Witness commands, Slice 1 interfaces, slice 2 row); evidence/slice-1.md; evidence/tdd-slice-1.md; evidence/regress-before.txt; git diff ec0d7c4 1803c41
Continue to slice 2, or what should change?
