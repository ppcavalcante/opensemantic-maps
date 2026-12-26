## Delivered

The measurement tools now read PHP. Recall scores the slice 3 oracle's TSV, the overlay builder turns its facts into per-file rules, feed anchors PHP points, compose names PHP origins, and the floor reads `phpcs` markers. Slice 5 can therefore produce real recall numbers on FreshRSS and Cacti. Every change is gated on `lang == "php"` or `PHP_EXT`, so no other language's output moves. There are two shared exceptions, both recorded as deviations: C131's `rc=` line, and recall's UTF-8 TSV read.

```diff
~ tools/recall.py          PHP branch: forms per kind, COUNTED_PHP's 13 counts in the TOTAL suffix, #phpstan bound to the surface (exit 4),
                           unknown id exits 3, #literal/skip_literal, overlay refusal, test-file sites dropped (C130); TSV read as UTF-8 (all languages)
~ tools/feed.py            is_test (tests/, test/, *Test.php); <file> and K.<type> anchors; engine_errors/partial_parse; names escaped
~ tools/compose.py         `php` is a --by-origin stem; PHP paths escaped
~ tools/floor.py           new --phpcs KEYS --files LIST mode (ignore lines, disable...enable blocks); grep and span modes unchanged
+ tools/oracle/php/floor-keys.txt   65 keys (WPCS, Squiz/Generic, phpcs-security-audit)
+ build/overlay_php.py     receiver fact -> $V->$M(...) / $V->$N; class fact -> new $C(...); scoped by paths:, # tsv-sha256: header
~ tools/test-rules.sh      pass decided in bash with no pipe; a FAIL prints rc=N (C131, shared harness)
~ Makefile                 PHP_TEST_MODULES += test_overlay_php; PHP_SHARED_TESTS += test_recall test_feed test_floor
~ tests/tools/test_recall.py (Php), test_feed.py (Php, Compose), test_floor.py (Phpcs), test_regress_java.py (C131)
+ tests/tools/test_overlay_php.py
```

## Proof

The witness of record is `evidence/witness-4.sh`, run on 2026-11-17 from 20:17:38 to 23:49:24 CET, after fix round 2 and C131:

```text
(1) make php-test        -> exit=0; Ran 92 OK (skipped=1), Ran 208 OK (skipped=2); no-skip grep 0; R loop (P49, P55-P66, P70, P71) printed nothing
(2) make check           -> exit=0; Ran 813 tests, OK (skipped=115); passed=336 failed=0 no-fixture=0; real 9,460.26 s
(3) regress-snapshot.sh  -> exit=0; diff against regress-before.txt printed nothing
    immutability         -> diff=0 status=0, before and after make check
(4) invariant lines      -> 1 1: php-only-output, no-namespace-pattern
```

All 32 tdd lines are in `evidence/tdd-slice-4.md`.

### Smoke run (not the witness of record)

This was a smoke run with a throwaway 10-entry map in `scan-results/php-map/smoke4/`, not the seed map, against FreshRSS's slice 3 TSV. It was run once by hand on 2026-11-17. The figures after C130:

```text
map alone   -> recall 88.5% (185/209), precision 100.0%; all 24 misses Core.Exception.getMessage (the overlay's case)
+overlay    -> recall 100.0% (209/209), precision 72.3% (95 over-matches; Limits 1, 2); 78 rules from 143 facts in 0.10 s
suffix      -> skipped literal 26; test-file sites 453; overrides-builtin=206
before C130 -> map alone 81.1% (185/228), +overlay 91.7% (209/228)
```

### What changed under review

- **C130 (Q50, code-review Major).** Recall's PHP branch drops oracle sites in files `feed.is_test` flags, as feed drops their points. Before, the 453 FreshRSS test-file sites counted as misses that could never be found. A TSV with no site left exits 3.
- **The floor's cost (both security rounds).** Round 1 found `--phpcs` O(N·M) on `enable` lines: N=8,000 took 25.1 s. Fix round 1 indexed blocks by code prefix and replaced the per-line walk with a bisect. Round 2 found that index O(L²) in one code's length: one 50,000-segment code took 6.17 s and 2.86 GB peak RSS. Fix round 2 bounds codes at 8 segments or 256 bytes, and that run now takes 0.03 s and 23 MB. Because both security rounds were used, code review confirmed the second fix closed.
- **Bidi paths and UTF-8.** `check_path` refuses paths that are not printable (U+202E, U+2028) and prints each refusal by `repr`. Recall reads the TSV as UTF-8 whatever the locale, and a bad line exits 2 with `<tsv>:<line>`.
- **`python -I`.** Recall loads `feed.is_test` by its own path, so the PHP branch runs isolated and never loads a planted `feed.py`.
- **C131 (Q51).** In run 2, `make check` marked `java/poi-sink generated/poi-sink/04.java` FAIL although the engine printed `117/117: ✓ All tests passed` (rc 0). Three runs of that pair alone passed. The pass check now runs in bash with no pipe, and a FAIL prints `rc=`. A later full `make check` on the old harness also passed (336 passed, 0 failed). The cause is unproven.
- **Verification round.** QA's first verdict was NOT VERIFIED, on doc claims only: the TOTAL order written backwards, "53 bytes" (53 characters, 55 bytes), the complete second `make check` not named, and "the 47 files" (37 hold the sites). After the corrections it returned VERIFIED.

## Limits

1. **Overlay over-match on overridden members.** FreshRSS's `$this->pdo` is a `Minz_Pdo`, which overrides PDO's `prepare`, `query` and `exec`. The overlay still matches them: 91 of the 95 over-matches. The fix belongs to the oracle's fact or C26 (call 1).
2. **Facts are per file and by name.** `$e` in `app/Models/Entry.php` gets `Core.Exception.getMessage` in an `Error` catch, and a `$this->x` fact spans every class in the file.
3. **Test files are not measured (C130).** On FreshRSS, 453 of 8,410 sites in 37 files are left out; Cacti has 0. A corpus could hide production code under `tests/` or in a `*Test.php` file; the `test-file sites N` count shows it.
4. **Receiver forms the overlay misses:** `$this -> db` written with blanks, a multi-line chain, and a nullsafe `?->` call.
5. **The floor is 0/0.** Neither corpus has a marker, so the key list is unmeasured. Whether PHPCS itself honours `@phpcs:` was not checked.
6. **C131's cause is unproven.** A recurrence now prints its `rc=`.
7. **Reds by mutation only:** P61's lazy import, P70's bad-keys test and nine of P49's forged-fact subtests. P71 was never seen red.

## Next

Slice 5 runs `make regress-php` end to end on FreshRSS and Cacti with the seed map. It fetches Cacti's 62 dependencies from the reviewed lock and verifies them, and runs the oracle jailed with the `.git` digest around it. It then scans once with the overlay and prints map-alone and +overlay TOTAL lines, the floor and `source-sink`, and each new function is read by hand. New files: `tools/phpdeps.py`, `tools/oracle/php/deps/cacti.lock` and `maps/php.yaml` (seed, C104).

Before slice 5 starts, please decide these 9 judgement calls. Confirm them all, or name the ones to change:

1. **Overlay over-match on overridden members (decides slice 5's +overlay precision).** Choose one: the oracle's receiver fact leaves out a class whose used members are all overridden, or it names the overridden members so the overlay can skip them. Or C26 accepts the over-match and reports it. Code review calls this a limit of the approved contract, not a code defect. In the smoke run, +overlay precision was 72.3% against 100.0% for the map alone.
2. A PHP TSV with no site outside test files exits 3 with no TOTAL, rather than printing `TOTAL oracle sites 0`.
3. `not-in-surface` follows the JavaScript model: a `#count` row is a suffix count, and a site row whose id is in no surface exits 3.
4. `$this->…` receiver facts are accepted, scoped to their file.
5. The D21 skip: an entry whose `via` is exactly `[typed]` gets no overlay rule.
6. feed escapes a leading `<` on every PHP name it did not make itself, so an engine-reported `<file>` prints as `\u003cfile>`.
7. A `phpcs:disable` block ends when every covered code has been re-enabled (a bare `enable`, the code, or a `.`-prefix of it), and otherwise runs to EOF. A `phpcs:ignore` covers the next line only when it stands alone after `//`, `#` (not `#[`), `/*` or `*`.
8. The key list has 65 keys. Codes on built-ins that are no security point are left out (C20). The pre-3.0.0 `file_system_read_` is kept beside `file_system_operations_`.
9. Optional: test-rules.sh could also require rc 0 (`&& [ "$rc" -eq 0 ]`). This stays a follow-up, to be measured on a full `make check`.

## Recommendation

Continue to slice 5 once call 1 is decided, because that call sets how slice 5 reports +overlay precision. Every witness step is green on the final code. Code review ended at SHIP. Every Minor from the two security rounds was fixed, the last one confirmed closed by code review. QA ended at VERIFIED.

Status: slice 4 of 17 is done, committed in 6c8cddd with its proof line in 281dd68, on branch `php-map`, pushed. Slice 3's 11 judgement calls were confirmed (C129). During this slice, the user decided Q50 (C130) and Q51 (C131).

Sources: `docs/plans/php-map/evidence/slice-4.md`; `docs/plans/php-map/04-slices.md` (rows 4, 5, C129, C130, C131); `docs/plans/php-map/00-status.md` (Slice 4 proof line); `docs/plans/php-map/evidence/tdd-slice-4.md`.

Continue to slice 5, or re-steer?
