## Delivered

php-map's completion. C5 holds on every part, and the PHP map is written up in the repository docs. This slice changes no code and no map: it measures, re-checks the reads and writes docs. `maps/`, `schema/`, `rules/`, `tests/`, `coverage/`, every tool and build file and the Makefile are unchanged, so no signature changed. `build/coverage.py` rewrote `coverage/php-coverage.json` with the same bytes.

```diff
~ CLAUDE.md                "Phases 1–9 done"; a "Phase 9 done for PHP" paragraph; the PHP repo-layout lines;
                           Next (C# next, a new item 7, PHP follow-ups); Known limits PHP (a)-(m);
                           Known limits Express (j) gains slice 17's 3,089.4 s
~ docs/TOOLING.md          the PHP targets, surface_php.py and overlay_php.py, "The PHP map's tools (php-map, D28)"
~ docs/BASELINES.md        "PHP — the PHP map, Phase 9 baseline (2026-12-01)"
~ docs/DECISIONS.md        ## D28 — The PHP map
~ docs/ENGINE-NOTES.md     §9c "PHP pattern shapes, measured" (there was none before)
+ docs/plans/php-map/evidence/slice-17.md
+ docs/plans/php-map/evidence/witness-17.sh   stages a, lines, b, c (Deviation 1), and diff (Deviation 4)
```

**C5, part by part:**

| C5 part | Measured |
|---|---|
| (1) every surface name decided | 6,016 symbols: 1,099 mapped, 4,917 excluded, 0 unreviewed; packages done 73/73; 1,305 rules; `seed, provisional (C104)` 0 |
| (2) +overlay recall at least 90%, map alone beside it, the floor | +overlay FreshRSS 94.4% (3982/4216), Cacti 100.0% (9710/9711); map alone 93.8% (3956/4216) and 99.9% (9700/9711); phpcs floor 0/0 on both |
| (3) every new `source-sink` function read | 34 (FreshRSS) and 248 (Cacti), map alone and +overlay alike; 0 new; all 282 read in slices 8-15, each with slice 15's points |
| (4) the cross-check reads 0 | slice 16's 0 (confirmed in C150), re-cited; its inputs are unchanged |

The regress output equals slice 15's witness of record line for line (3,605 lines compared). FreshRSS's 234 +overlay misses are 233 `echo` sites (231 in 7 partially parsed templates) and 1 `$argv`; Cacti's 1 is a `$argv`. The print-only count (C96) is FreshRSS 4 and Cacti 72. It is reported for you and decides nothing.

**C151, decided before the witness.** C14, amended by C43, required `constructs.tsv`, `streams.tsv` and `removals.tsv` to be re-pinned to the `php-8.6.0` GA before classification. No slice did it, so slices 8-15 classified on the 8.5.12 and research-1.md tables. You chose (grilling Q58) to carry it. It is recorded as Known limits PHP (k) and as follow-up 7 (b), which is to fetch php-src at `php-8.6.0`, diff the three sources, re-run `make surface-php` and classify any new id. This is a stated departure from C14, and D28 and slice-17.md say so. The re-pin would touch the `language.*` construct ids, the 31 stream rows and the extension removals (`removed=`). Stub-derived names stay at C21's commit either way.

## Proof

Witness of record: `witness-17.sh`, run on 2026-12-01 one stage at a time, after C151.
- **Stage a.** `make regress-php` `exit=0`, 328.35 s. The P75 count prints 2, and the recall lines are the ones above. `coverage.py --list unreviewed` gives 0 lines, with 0 seed markers. The reads check `comm -23` gives 0, with `time-watch=0` and `recall-watch=0`. The doc greps give 4, 1 and 1. **Stage lines** prints no `mismatch`.
- **Stage b.** `make check` `exit=0` in 12,253.38 s: `Ran 862 tests`, `OK (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---`. `make php-test` with R="" exits 0, with `Ran 141 tests` `OK (skipped=2)` and `Ran 208 tests` `OK (skipped=2)`. **The regress diff failed on this first run.** On a loaded machine (`uptime` 25.45 / 31.15 / 31.22), Stapler's Java scan hit its limit with `limit: tools/scan.sh: timed out after 1800s`. Then an outside SIGKILL killed the JavaScript regress (`make: *** [regress-javascript] Killed: 9`, `exit=137`). Its sender is not known, and a `log show` search found no jetsam kill. The immutability check gave `diff=0`, `status=0` before and after.
- **Stage diff** (Deviation 4) re-ran step (5) alone. It started at 19:17:41, once the load was low (7.47 / 12.08 / 14.84). The snapshot gave `exit=0`, the regress diff printed nothing (`regress diff=0`), and the immutability check gave `diff=0`, `status=0` before and after.
- **Stage c.** `make regress-javascript` `exit=0`, and each of growthbook's five lines is unchanged. Node map 1319 and +overlay 1399 of 2179 (60.5%, 64.2%). Express map 874 and +overlay 3025 of 3059 (28.6%, 98.9%), and `claimed map-alone 874/876 (99.8%)`. **growthbook's scan took 3,089.4 s, 85.8% of its own 3,600 s limit**, the longest measured. Earlier runs took 1,986.4 to 2,886.2 s. Neither rule set changed in this plan.

No code changed, so there is no red and no `tdd:` line.

**Reviews.**
- **code-review: SHIP**, with 3 Minor text findings, all fixed as text:
  - "Every value is under 5%" also covered slices 12-15, whose highest was 11.2%.
  - The file named the wrong largest time share.
  - Some wording was from before the witness and before C151.

  The review read stage a's logs only.
- **qa: NOT VERIFIED on pass 1**, on four text gaps, while every acceptance check of row 17 held:
  - BASELINES.md's "the same rules" comparison with slice 14.
  - The re-pin was called "the first PHP follow-up".
  - A stale UPGRADING grep.
  - Stage b's missed `regress-java exit=2` line.

  These were fixed as text and nothing was re-run. **Pass 2: VERIFIED.**

## Limits

This slice's own:
1. Read verdicts are carried. None of the 282 functions is re-read, because each has slice 15's points.
2. The cross-check was re-cited, not re-run. Its inputs are unchanged since slice 16.
3. sf-implement's own regress ran under load (25.89 right after). Its scans took 84.4 s and 161.5 s, against slice 15's 46.1 s and 75.4 s.
4. The machine was loaded during the witness. Stapler timed out once, and growthbook's margin under its limit is now 14% (Known limits Express (j)).

The most important carried limits (CLAUDE.md Known limits PHP):
- (a) The deciding +overlay recall is not independent of the oracle (D21). 91 of FreshRSS's 92 +overlay over-matches are `Minz_Pdo`'s own `prepare`, `exec` and `query`.
- (b), (c) and (e) are reach limits:
  - Without the overlay, a project subclass's calls get no point (FreshRSS's 23 `PDOStatement` misses).
  - No form reads an argument's value (`CURLOPT_SSL_VERIFYPEER`, `allowed_classes`).
  - A `PartialParsing` file loses its points (231 of FreshRSS's 2,492 `echo` sites).
- (f) Some labels have a cost you confirmed. Bound values are not escape-sql, so all 79 of FreshRSS's sql functions stay on `sink − sanitizer`. `escapeshellarg` stays excluded until C150's facet exists.
- (j) Neither corpus uses IMAP, SOAP, FTP, mysqli, pgsql, sodium, XSLT and others, so those labels are checked by fixtures and probes only.
- (k) The 8.6 GA re-pin (C151).
- (m) The reads found places worth a security look, which nobody has followed up; each is withheld pending disclosure to its project.

## Next

This was php-map's last slice, so your answer closes the plan. These follow-ups are carried in CLAUDE.md Next item 7:
- (a) the `sanitizer/escape-shell` facet (C150), a schema change that revalidates every map;
- (b) the 8.6 GA re-pin (C151);
- (c) PHP framework maps and PECL extensions;
- (d) a third pinned corpus for the labels only fixtures check;
- (e) generator forms (a static-factory producer, a `pattern-not` for the two engine representations, a D18.8 `match:` entry for `CURLOPT_SSL_VERIFYPEER`, and a handler signature form).

After php-map, CLAUDE.md names C# as next (express-map C100, C101), as its own Software Factory plan.

One optional follow-up, not a blocker: with growthbook's margin at 14%, you may want to move Express follow-up 6 (a) forward. That is a cost fix to `build/lang/javascript.py`'s Express forms, red first.

## Recommendation

Accept slice 17 and close php-map, with the re-pin (C151) and the escape-shell facet (C150) carried as follow-ups. Every part of C5 holds. After the load-caused failure, the witness re-run passed with an empty diff and a clean immutability check. code-review ended at SHIP and qa is VERIFIED. No judgement call is open: the slice's only one was decided as C151. The decision is yours.

Status: slice 17 is done. It was committed in 08f41c3, after C151 in 9eeecf4, with its proof line in 08c4689, on branch `php-map`, pushed. The proof line records code-review=PASS and qa=VERIFIED.

Sources: `docs/plans/php-map/evidence/slice-17.md` (Status, What was done, Measurements, The print-only count, Reads, C5 measured, Carried limits, Judgement calls, The docs written, Deviations 1-4, Checks run here, Witness of record, Reviews, Limits 1-4); `docs/plans/php-map/04-slices.md` (row 17, C150, C151); `docs/plans/php-map/01-product.md` (C5); `docs/plans/php-map/02-architecture.md` (C14, C43); `docs/plans/php-map/00-status.md` (slice 17 proof line); commit 08f41c3's CLAUDE.md, docs/TOOLING.md, docs/BASELINES.md, docs/DECISIONS.md (D28), docs/ENGINE-NOTES.md (§9c); commits 9eeecf4, 08f41c3, 08c4689.

Accept slice 17 and close php-map, with the 8.6 re-pin (C151) and the escape-shell facet (C150) carried as follow-ups, or name what to change?
