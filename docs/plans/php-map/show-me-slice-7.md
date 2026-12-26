## Delivered

Slice 7 reports, before any classification, whether the bars look reachable with the seed map and the committed forms (C98, C115). It also fixes which classification slice decides each surface id (C97, C121). The slice adds evidence only: no file under `maps/`, `build/`, `tools/`, `rules/`, `tests/` or the Makefile changed, and no signature changed.

```diff
+ docs/plans/php-map/evidence/feasibility.py     the 9 feasibility lines; --stamp; exit 1 with nothing on stdout on a missing, empty, stale or malformed input
+ docs/plans/php-map/evidence/feasibility-1.md   the lines verbatim, the bars, the misses per corpus, the risks, verdict: GO
+ docs/plans/php-map/evidence/class-groups.py    66 packages go whole to one group (PACKAGES); 7 mixed ones are split by named rules (MIXED)
+ docs/plans/php-map/evidence/class-groups.tsv   <group>\t<id> for each of the 6,016 surface ids, groups 8-15
+ docs/plans/php-map/evidence/witness-7.sh       stage a: --stamp, the timed make regress-php, feasibility; stage b: the checks
+ docs/plans/php-map/evidence/slice-7.md
```

## Proof

Witness of record: `witness-7.sh`, 2026-11-20. Stage a ran `feasibility.py --stamp` (53 inputs), then `make regress-php` (exit 0, real 136.09 s), then the script below:

```text
feasibility freshrss map 149/149 (100.0%)
feasibility freshrss +overlay 149/149 (100.0%)
feasibility freshrss claimed-shape share 7133/7872 (90.6%)
feasibility freshrss partial-parse 9
feasibility cacti map 172/173 (99.4%)
feasibility cacti +overlay 173/173 (100.0%)
feasibility cacti claimed-shape share 19788/19865 (99.6%)
feasibility cacti partial-parse 0
feasibility forms literal/literal/guards-off
```

| Bar | FreshRSS | Cacti | How it looks |
|---|---|---|---|
| +overlay at least 90.0% (C5 (2); decided in slice 17, watched from slice 8 under C103) | seed 149/149; synthetic map alone 90.6% | seed 173/173; synthetic map alone 99.6% | Reachable on both. FreshRSS's margin is tight. |
| map alone (reported, no bar) | 149/149; group 12 is 1.4% synthetic | 172/173 (miss `lib/database.php:1450`) | FreshRSS's map alone will fall once the DAO calls are mapped. |
| Cacti synthetic scan at most 1,800 s (C137) | 725.4 s against its 900 s half-limit | 1,110.4 s of 1,800 s, at load 10-25 | Held. The time follows other users' load. |
| regress values at most half their limit (C103) | oracle 21.8 s, scan 1.9 s | oracle 98.9 s, scan 7.9 s | No time watch opened. |

**Against GO, as the evidence states it:**
- **FreshRSS's short echoes.** 7 of its 9 partially parsed files use a multi-argument short echo (`<?= $a, $b ?>`). Together they hold 231 `echo` sites that no map or overlay rule can reach, 2.9% of FreshRSS's oracle sites. `echo` alone is 2259/2492 (90.6%), and group 9 is 91.9%. A classified map whose mapped sites were mostly `echo` would sit just over 90.0%. Classification cannot fix this. The fixes are to count `PartialParsing` files apart in recall, or to pin an engine that parses `<?= a, b ?>`.
- **FreshRSS's database calls.** Group 12 is 6/414 (1.4%) map alone. Its receivers are `$this->pdo`, a `Minz_Pdo` property, and the statements it prepares. For 498 of the 507 non-echo misses, the oracle holds the receiver fact the overlay builds from. That reach is estimated, not measured: slice 12 measures it. If the overlay reaches them all, FreshRSS would be about 96.9% +overlay.
- **The time watch** carries over from slice 6 (C137). A busier machine can take a large role over the bar.

The other checks: `make check` exited 0 (`Ran 840 tests`, `OK (skipped=116)`, `passed=338 failed=0`, real 10,166.02 s). The immutability check gave diff=0 status=0 before and after it. `class-groups.py` reproduces the TSV (`cmp` 0), with 0 mapped seed ids in group 9. `source-sink` is 0 functions on both corpora, so there was nothing new to read. Red, then green: on slice 5's outputs, `feasibility.py` exited 1 with `no stamp`, then, once stamped, with `…/regress/freshrss/files: written before the stamp (a stale regress output)`. After the regress it exited 0 with the 9 lines. That red was not observed before the code: the script was written with the check.

Reviews: code review returned SHIP with 4 Minors, all fixed in fix round 1; its re-check was SHIP. qa returned NOT VERIFIED twice, on documentation only. Its second re-check was VERIFIED.

## Limits

1. The stamp hashes the git-tracked inputs only and trusts mtimes. The engine binary, `.php-deps/` and `corpus/` are not hashed.
2. The claimed-shape share reads slice 6's uncommitted outputs under `scan-results/php-map/`.
3. The overlay's reach on the synthetic misses is estimated from the oracle's facts, not measured by rules.
4. partial-parse counts files, not sites.
5. A later surface's new `standard` ids fall into group 15 silently, by the explicit default.
6. The generator refuses `Core.die` (C139), so group 8's slice decides it as an exclusion or beside `language.exit`.

## Next

**1. GO or STOP (C98).** On GO, slice 8 classifies group 8: request input and process, 962 ids. On STOP, the plan is redone before any classification.

**2. Slice 7's judgement calls 1-5: the class groups.**

| Group | Ids | Synthetic map alone, FreshRSS / Cacti |
|---|---|---|
| 8 request input and process | 962 | 97.2% / 99.7% |
| 9 output | 51 | 91.9% / 100.0% |
| 10 files and streams | 590 | 98.0% / 99.5% |
| 11 network and URLs | 544 | 100.0% / 99.1% |
| 12 databases | 802 | 1.4% / 89.0% |
| 13 crypto and randomness | 341 | 100.0% / 100.0% |
| 14 parsing, serialization and XML | 958 | 91.4% / 96.9% |
| 15 everything else | 1,768 | 99.2% / 99.8% |

- **Call 1, `standard` by name** (8:75, 9:48, 10:161, 11:54, 13:15, 14:19, 15:276). These are the placements a reader might dispute:
  - The whole printf family is in 9, including `sprintf`, `vsprintf`, `fprintf` and `vfprintf`.
  - Fix round 1 moved `readfile`, `highlight_file` and `show_source` to 9, beside `fpassthru`.
  - The HTML encoders that guard output (`htmlspecialchars`, `strip_tags`, `nl2br`) are in 9.
  - `system` and `passthru` stay in 8 with the exec family.
  - `getimagesize` is in 10, but `getimagesizefromstring` is in 15.
  - `addslashes`, `quotemeta` and `intval` stay in 15.
- **Call 2, Core:** all of it is in 8 except `debug_print_backtrace`, which is in 9.
- **Call 3, streams:** `php://input` is in 8, the 15 network schemes are in 11, and `php://stdin`, `stdout`, `stderr` and `output` are in 10.
- **Call 4, SPL:** the 7 file and directory classes are in 10, the 6 `spl_autoload*` functions are in 8, and the rest is in 15.
- **Call 5, the cross-group splits:**
  - The 50 unserialize hooks follow their class's group (8: 3, 10: 2, 11: 3, 12: 2, 13: 6, 14: 4, 15: 30). `Openssl\Session` is among those in 13.
  - The 25 `mb_ereg*`/`mbereg*` functions and the 11 `RegexIterator` ids are in 15, but `pcre` is in 14.
  - gd's file readers and writers are in 15, but `exif` and `fileinfo` are in 10.
  - The printing functions and output-buffer handlers outside `standard` stay out of 9 (`gzpassthru`, `com_print_typeinfo`, `ob_tidyhandler` and the others).

**3. The deviations.**
- **Deviation 1:** the witness runs `feasibility.py --stamp`, then the regress, then step (1). Feasibility reads the regress's outputs and refuses any written before its stamp.
- **Deviation 2:** two files are outside row 7's list: `witness-7.sh` and the uncommitted stamp `scan-results/php-map/regress/feasibility-inputs.sha256`.
- **Deviations 3-4:** `feasibility.py` has a `--stamp` mode and four path options, and there is no `tdd-slice-7.md`.

## Recommendation

GO (`feasibility-1.md`, `verdict: GO`). The +overlay bar looks reachable on both corpora, and the time bar held at 1,110.4 s of 1,800 s. The one cause classification cannot change is FreshRSS's 231 `echo` sites. The report treats them as a margin to watch from slice 9, not a reason to stop before slice 8. The decision is yours.

Status: slice 7 is done. It was committed in 4158789, with its proof line in 7409d00, on branch `php-map`, and the proof line records qa=VERIFIED.

Sources: `docs/plans/php-map/evidence/slice-7.md` (What was built, Measurements, Findings, Limits, Deviations, Judgement calls to confirm, tdd lines, Witness of record, Reviews); `docs/plans/php-map/evidence/feasibility-1.md`; `docs/plans/php-map/evidence/class-groups.tsv`; `docs/plans/php-map/04-slices.md` (rows 7 and 8, C97, C98, C104, C115, C121, C135-C140); `docs/plans/php-map/00-status.md` (proof line); `scan-results/php-map/w7/`.

GO to slice 8, or STOP and replan?
