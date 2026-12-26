# Red Team 5: the Gate 4 update (classification, cross-check and docs slices)

Run on 2026-10-03 by `sf-red-team` against 04-slices.md rows 7–19 (as first drafted), C71–C77 and `evidence/class-groups.tsv`. Verdict: **NEEDS REVISION**. The scratch maps it used are under the session scratchpad (`rt/` 86 entries, `rt2/` 1,932, `rt3/` the `inf`/`NaN` case, `rt4/` 483).

1. **MAJOR: `make check`'s rule test is the cost that binds, not the corpus scan.**
   - 86 realistic I/O entries: scans took 30.3 s (remoting) and 32.6 s (Stapler).
   - 1,932 entries (every non-enum slice-7 id): 392k rule lines and an 80k-line fixture. Scans took 114 s per corpus, but `tools/test-rules.sh` timed out after 600 s.
   - 483 entries: the rule test took 81.6 s.
   - Each role is one rule file and one fixture, so test time grows about with the square of the entries.
   - Fix: add per-file rule-test time to C75's watch, and split each role's fixtures before slice 7.
2. **MAJOR: C75's fix scope is too narrow.**
   - Bare `inf`/`NaN` member names are rejected by the engine (`InflaterInputStream.inf`, `Float16.NaN`); the fix is in `generate.py`'s YAML dumper.
   - A `System.in` fixture clash: once `InputStream.read` is mapped, the seed entry fires unannotated on the fixture's `System.in.read()`.
   - Python's C54 escape sentence was dropped, and nothing forbids excluding a correctly mapped entry to raise recall.
   - Slice 5 limit 2 (`ObjectInputStream.read`) bites in slice 7 and is not named there.
3. **MAJOR: the package assignment departs from C71.**
   - The counts differ from C71's.
   - `java.beans` (248 ids, holding `XMLDecoder`) is in the bulk-exclusion slice.
   - `java.lang.management` is in lang, not management.
   - Slice 16 should name the security carve-outs it must map.
4. **MAJOR: the classification witness passes on nothing.** It prints 0 for an unknown N, for an unset N, and when `coverage.py` crashes. Its "today they print" counts were wrong by the 18 seed-decided ids.
5. **MAJOR: slice 18 adds nothing once slice 17 reaches 0 unreviewed.**
   - The disposition lines have no check.
   - A wrong exclusion of a `unique-jdk` name, the gap the cross-check exists for, goes unseen.
6. **MINOR: C72, C73 and slice 19 are not concrete enough.** Missing are:
   - an exclusion sample size;
   - 04-slices.md in Exact files;
   - a check that the `seed:` notes are gone;
   - slice 19's Known-limits list;
   - a check that recall is at least 90% exactly. One decimal hides 89.95%.

Checked clean:
- **Slice 16 is feasible.** Exclusions accept per-package fnmatch globs, and a mapped entry wins over a glob.
- **Recall is measured in every slice.**
- **No new trust boundary.**
