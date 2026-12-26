## What problem do we have?
Gates 1–3 fixed the PHP map's product, modules and functions. No PHP code exists yet: the Makefile has no `php-tool`, `surface-php`, `php-test`, `php-measure`, `php-deps` or `regress-php` target, so every slice's witness fails today. The classification covers about 6,000 ids (C97), and the tools, the oracle and the scan cost have to be proven before that work starts (C98). Go, Python, Java, JavaScript and Express output must not move (C99).

## How will we solve it?
There are 17 slices: seven tool slices, eight classification slices by effect, the cross-check, then completion. **You** marks a slice that stops for your decision.

| Slice | Outcome | APIs used or changed | Witness | Temporary limit |
|---|---|---|---|---|
| 1 | Tracer bullet: pinned phar, stubs -> PHP surface, one rule (`standard.exec`) passes | `surface_php.py`, `launch.py check`/`stubs`, `lang/php.py` function form, `common.rule_id_part`, `generate.rule_id`, `GO_RULES` filter | `make php-tool`, `make surface-php` (second run byte-identical), P1–P4, P4b, P5a, P10–P20, P73, P81 | function form only; **stops for a replan** if the phar's autoloader cannot load the stubs outside `analyse` (C119) |
| 2 | Every PHP generator form from fixture maps; validate checks PHP | all `lang/php.py` forms, `check_entries`, `FORMS`, the schema's php branch | P5–P9, P21–P31, P33, P33b, P78, P79 (each under 120 s) | none |
| 3 | Jailed PHPStan oracle; FreshRSS and Cacti pinned | `launch.py oracle`, `corpus.py`, `corpus.yaml`, `PHP_SCAN_DIRS_freshrss`, `php-measure` | P47 on FreshRSS and on Cacti without dependencies (seconds, peak RSS); P34–P48 and others; `php-measure` P46b, P69 | Cacti without dependencies until slice 5 |
| 4 | recall, feed, compose and the floor read PHP | `overlay_php.py`, `recall.py`, `feed.py`, `compose.py`, `floor.py --phpcs` | P49, P55–P66, P70, P71; regress diff empty | none |
| 5 | `make regress-php` end to end with the seed map | `phpdeps.py`, `cacti.lock`, `regress-php`, seed `maps/php.yaml` (C104) | `cacti: 62 packages verified`; map and +overlay TOTAL lines, two floor lines, `oracle s:`/`scan s:` per corpus | seed map; P75 printed, not decided |
| 6 | Scan cost known before classifying | `synthetic-map.py`; the `FORMS` value only | Cacti's synthetic scan at most half its limit; one `synthetic recall:` line per run (P32) | **You** confirm the `FORMS` value; needing C46's last resort is a STOP (C112) |
| 7 | Feasibility, plus every surface id in one class group | `feasibility.py`, `class-groups.py`, `class-groups.tsv` (evidence) | map, +overlay, claimed-shape share (C115), partial-parse, forms lines; `verdict: GO` or `STOP` | **You** decide GO or STOP (C98) |
| 8–15 | Classified: 8 request input and process; 9 output (`echo`, `print`, `printf` family, C121); 10 files and streams; 11 network and URLs; 12 databases; 13 crypto and randomness; 14 parsing, serialization and XML; 15 everything else | `maps/php.yaml`, generated rules, hand fixtures | classification witness N: 0 group ids unreviewed, 0 seed markers, regress, reads check, `### Judgement calls`; slice 9 adds `- print-only:` counts; slice 15 adds 0 unreviewed overall | later groups stay unreviewed; **you** confirm each slice's judgement calls |
| 16 | Bundled-rule cross-check | `crosscheck-php.py` (express-map's hardened git reader, copied) | `in-scope names the map cannot classify: 0`; every leftover in `crosscheck-names.md`; P76 | `maps/php.yaml` changes only for a correction **you** confirm |
| 17 | Done (C5); docs updated | `CLAUDE.md`, `BASELINES.md`, `DECISIONS.md` (D28), `ENGINE-NOTES.md` (§9c) | +overlay TOTAL at least 90.0% on both corpora; 0 unreviewed; 0 seed markers | as slice 16 |

```diff
 build/
+├── surface_php.py        # slice 1: stubs -> coverage/php-api-surface.txt
+├── overlay_php.py        # slice 4: facts -> per-file rules
 └── lang/
+    └── php.py            # slice 1 function form; slice 2 every form
 tools/
+├── phpdeps.py            # slice 5: Cacti's 62 locked dependencies
 └── oracle/
+    └── php/              # launch.py, stubs.php, tables (1); bootstrap.php, src/ (3); deps/cacti.lock (5)
+maps/php.yaml             # slice 5 seed; re-decided in slices 8-15
```

This approval also fixes these rows. C106/C107: P5a is the slice 1 tracer and P5 moves to slice 2; P47 runs in slices 3 and 5, P32 in slice 6, P75 in slice 5 (printed) and slice 17 (decided). C122: P73 moves to slice 1. Reviews (C102): code-review and security for slices 1–5 and 16. Slices 8–15 get an independent label review, and `qa` runs on every slice. Invariants close in slices 1–5 (C101, C109). Test lists (C100, C111, C117). Scan dirs (C114). Your answers are recorded in `04-slices.md` (C120).

## How will we confirm it is solved?
All checks below are planned; none has run.
- Every slice -> `make check` exits 0, and the immutability check (`git diff`/`git status` against `e4e31fb` over `rules`, `tests/*/generated`, `coverage`, PHP paths excluded) prints nothing -> C110 (3).
- Slices 1, 3, 4, 5, 17 change shared code -> `regress-snapshot.sh` diffed against `regress-before.txt`: Go, Python, Java, pm2 and verdaccio hashes, verdaccio's Express lines -> prints nothing (C99, C110).
- Test rows -> `make php-test` under `PHP_REQUIRED=1` prints `OK`, and each named `test_PHP_P<N>` prints `... ok`. Only P46b, P54 and P69 may skip, as `PHP_MEASURE unset` (C100, C113).
- Regress slices (5, 7, 8–15, 17) -> recall and time lines must equal the regress output. A value over half its limit, or +overlay under 90.0% from slice 8, opens a watch (C103, C108, C118). Every new `source-sink` function has a `- read:` line, and its count equals the regress's (C105, C116).
- Slice 17 -> growthbook gets one full `make regress-javascript`, run detached (about an hour). Its lines must equal express-map slice-12.md's -> C110 (5).

Recommendation: approve. Surface, generator, oracle, regress and scan cost are each proven before any classification, and GO/STOP (C98) comes before slice 8. red-team-4's 15 findings are adopted as C107–C121, and Gate QA is READY at round 3.
Limits:
- Slice 9 reads every print-only function: about 118 on Cacti and 9 on FreshRSS (census-3), beside about 112 non-print (C121).
- Stop rules: slice 1's autoloader check (C119); C46's last resort (C112).
- P32, P47 and P75 are witnessed only by their slice's commands. P46b, P54 and P69 run only under `make php-measure` (C113).
- SMTC is unhealthy, so a deferred invariant closes by its existing P-row test unless it is `KEEP` (C101).
- Two wording notes from QA stay open. N-1: `class-groups.tsv`'s two-column layout is unstated. N-2: slice-N.md must copy `real` and the load values unrounded.
- Gate QA ran no make, test, scan, php or network command.
Gates 1–3 were approved 2026-11-11, and the Express map (Phase 8) is complete. Gate 4 QA was READY at round 3: rounds 1–2 were REVISE, and G4Q-1 to G4Q-16 are fixed. Implementation code begins only after this approval.
Sources: `docs/plans/php-map/04-slices.md` (C97–C122, slice table, Witness commands); `docs/plans/php-map/evidence/red-team-4.md`; `docs/plans/php-map/gate-4-qa.md`
Approve Gate 4, or what should change?
