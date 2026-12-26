# Status: PHP map

- Gate 1 — Product: APPROVED 2026-11-11
- Gate 2 — Architecture: APPROVED 2026-11-11
- Gate 3 — Program Design: APPROVED 2026-11-11
- Gate 4 — Slice plan: APPROVED 2026-11-11

## Factory settings

- presentation: auto

## Loop signal

{"generation":22,"boundary":null,"reopened":false,"history":[]}

## Slices

- [x] Slice 1 — tracer bullet: pinned phar, PHP surface from the stubs, one generated rule passes
  - proof: bash docs/plans/php-map/evidence/witness-1.sh <logdir> -> make check exit 0 (711 tests OK, 336 rule tests passed); surface 6016 rows, byte-identical rebuild; php-test exit 0; regress diff empty; immutability diff=0 status=0; invariant line 1; reviews: code-review=PASS, security=PASS, qa=VERIFIED
- [x] Slice 2 — every PHP generator form from fixture maps; validate checks PHP entries
  - proof: bash docs/plans/php-map/evidence/witness-2.sh <logdir> -> make php-test exit 0 (P5-P9, P21-P31, P33, P33b, P78, P79 ok); p79 4 lines, 0 >= 120 s; make check exit 0 (735 tests OK, 336 rule tests passed); immutability diff=0 status=0; invariant lines 1 1 1; reviews: code-review=PASS, security=PASS, adversarial=PASS, qa=VERIFIED
- [x] Slice 3 — the jailed PHPStan oracle on fixtures, FreshRSS and Cacti; corpora pinned
  - proof: bash docs/plans/php-map/evidence/witness-3.sh <logdir> -> oracle exit 0 on freshrss (22.23 s, 387940352 max RSS, 0 error-file) and cacti-nodeps (67.01 s, 634486784), #phpstan line 1 1; make php-test exit 0 (P34-P46, P48, P67, P68, P80, P82, P83, P85-P87 ok); make php-measure P46b P69 ok; make check exit 0 (785 tests OK, 336 rule tests passed); regress diff empty; immutability diff=0 status=0; invariant lines 1 1 1 1 1; reviews: code-review=PASS, security=PASS, adversarial=PASS, qa=VERIFIED
- [x] Slice 4 — recall, overlay, feed, compose and the phpcs floor read PHP
  - proof: bash docs/plans/php-map/evidence/witness-4.sh <logdir> -> make php-test exit 0 (P49, P55-P66, P70, P71 ok); make check exit 0 (813 tests OK, 336 rule tests passed); regress diff empty; immutability diff=0 status=0; invariant lines 1 1; reviews: code-review=PASS, security=PASS, qa=VERIFIED
- [x] Slice 5 — make regress-php end to end with Cacti's locked deps and the seed map
  - proof: bash docs/plans/php-map/evidence/witness-5.sh <logdir> a, then b -> make php-deps exit 0 (cacti: 62 packages verified); make regress-php exit 0 (freshrss map 149/149, +overlay 149/149; cacti map 172/173, +overlay 173/173; source-sink 0 and 0); cacti oracle with deps 76.94 s, 664272896 max RSS; make php-test exit 0 (P50-P53, P72, P74, P77, P84 ok); php-measure P54 ok; make check exit 0 (836 tests OK, 338 rule tests passed); regress diff empty; immutability diff=0 status=0; invariant lines 1 1; reviews: code-review=PASS, security=PASS, qa=VERIFIED
- [x] Slice 6 — the scan cost on Cacti and the C46 fallback, confirmed by the user
  - proof: bash docs/plans/php-map/evidence/witness-6.sh <logdir> a, then b -> synthetic-map.py, FORMS literal/literal/guards-off, 5965 rules (Core.die refused): freshrss 725.4 s, map 7133/7872; cacti 1110.4 s against 1800 s (half SCAN_SECONDS_cacti 3600), map 19788/19865; language.exit 113/113 and 1079/1079; exit=0 3, rule parse errors 0 2; make check exit 0 (840 tests OK, 338 rule tests passed); immutability diff=0 status=0; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 7 — feasibility report and class groups; the user's GO or STOP
  - proof: bash docs/plans/php-map/evidence/witness-7.sh <logdir> a, then b -> feasibility 9 lines (freshrss map 149/149, +overlay 149/149, share 7133/7872, partial-parse 9; cacti 172/173, 173/173, 19788/19865, 0; forms literal/literal/guards-off); verdict GO recommended; class-groups.tsv 6016 ids in groups 8-15, 0 seed ids in 9; regress 136.09 s; make check exit 0 (840 tests OK, passed=338 failed=0); immutability diff=0 status=0; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 8 — classified: request input and process
  - proof: bash docs/plans/php-map/evidence/witness-8.sh <logdir> a, then b -> group 8: 962 ids decided (135 mapped, 827 excluded), 0 unreviewed, 0 seed-marked, 0 group-9 mapped; make regress-php exit 0 (freshrss map 431/432, +overlay 431/432; cacti map 1453/1455, +overlay 1454/1455; source-sink 5 and 81, 86 read); recall-watch=0, time-watch=0; judgement heading 1; make check exit 0 (840 tests OK, 346 rule tests passed); immutability diff=0 status=0; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 9 — classified: output (echo, print, printf family); every print-only function read
  - proof: bash docs/plans/php-map/evidence/witness-9.sh <logdir> a, then b -> group 9: 51 ids decided (25 mapped, 26 excluded), 0 unreviewed, 0 seed-marked; make regress-php exit 0 (freshrss map 3227/3461, +overlay 3227/3461; cacti map 7520/7522, +overlay 7521/7522; source-sink 27 and 230, 171 new read); print-only freshrss 5, cacti 80; recall-watch=0, time-watch=0; judgement heading 1; make check exit 0 (840 tests OK, 349 rule tests passed); immutability diff=0 status=0; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 10 — classified: files and streams
  - proof: bash docs/plans/php-map/evidence/witness-10.sh <logdir> a, then b -> group 10: 590 ids decided (144 mapped, 446 excluded), 0 unreviewed, 0 seed-marked; make regress-php exit 0 (freshrss map 3542/3779, +overlay 3545/3779; cacti map 8293/8299, +overlay 8298/8299; source-sink 32 and 238, 13 new read); recall-watch=0, time-watch=0; judgement heading 1; make check exit 0 (840 tests OK, 350 rule tests passed); immutability diff=0 status=0; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 11 — classified: network and URLs
  - proof: bash docs/plans/php-map/evidence/witness-11.sh scan-results/php-map/w11 a, then b -> group 11 classified: 544 ids, 173 mapped, 371 excluded, 0 unreviewed; make check exit 0 (840 tests OK, passed=350); regress-php exit 0, recall FreshRSS 93.9% and Cacti 100.0% +overlay; 20 judgement calls for the user; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 12 — classified: databases
  - proof: bash docs/plans/php-map/evidence/witness-12.sh scan-results/php-map/w12 a, then b -> group 12 classified: 802 ids, 218 mapped, 584 excluded, 0 unreviewed, 0 seed-marked; make regress-php exit 0 (freshrss map 3593/3853, +overlay 3619/3853; cacti map 8436/8444, +overlay 8443/8444; source-sink 33 and 243, 1 new read); recall-watch=0, time-watch=0; judgement heading 1; make check exit 0 (840 tests OK, passed=352); immutability diff=0 status=0; 24 judgement calls for the user; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 13 — classified: crypto and randomness
  - proof: bash docs/plans/php-map/evidence/witness-13.sh scan-results/php-map/w13 a, then b (third run of record) -> group 13: 341 ids, 215 mapped, 126 excluded, 0 unreviewed, 0 seed-marked; regress recall FreshRSS map 3672/3932 93.4%, +overlay 3698/3932 94.0%, Cacti map 8587/8595 99.9%, +overlay 8594/8595 100.0%; source-sink 33 and 243, 0 new functions; recall-watch=0, time-watch=0; judgement heading 1; make check exit 0, 840 tests OK, passed=352 failed=0; immutability diff=0 status=0; 17 judgement calls; two earlier stage b runs failed P37 alone, fixed as Deviation 6; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 14 — classified: parsing, serialization and XML
  - proof: bash docs/plans/php-map/evidence/witness-14.sh scan-results/php-map/w14 a, then b: 958 group-14 ids decided, 0 unreviewed, seed 0; make regress-php exit 0 (707.37 s), recall and time lines match, watches 0; make check exit 0 (840 tests OK, 352 rule tests passed); immutability diff=0 status=0 -> group 14 classified: 98 mapped, 860 excluded, 0 unreviewed; 1170 PHP rules; 21 judgement calls for the user; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 15 — classified: everything else (0 unreviewed)
  - proof: bash docs/plans/php-map/evidence/witness-15.sh scan-results/php-map/w15 a, then b (after the qa fix): 1768 group-15 ids decided, 0 unreviewed over the whole surface, seed 0; make regress-php exit 0 (203.54 s), recall and time lines match, watches 0; make check exit 0 (840 tests OK, 352 rule tests passed); immutability diff=0 status=0 -> group 15 classified: 91 mapped, 1677 excluded, 0 unreviewed; map totals 1099 mapped, 4917 excluded, 0 unreviewed; 1305 PHP rules; 25 judgement calls for the user; reviews: code-review=PASS, qa=VERIFIED
- [x] Slice 16 — the bundled-rule cross-check reads 0
  - proof: bash docs/plans/php-map/evidence/witness-16.sh scan-results/php-map/w16 a, then b: crosscheck-php.py exit 0, in-scope names the map cannot classify: 0 (bound 248, unread 20, ambiguous 14, absent 78); every leftover disposed in crosscheck-names.md (counts=0, comm 0); make php-test OK with 22 P76 tests; make check exit 0 (862 tests OK, 352 rule tests passed); immutability diff=0 status=0 -> the bundled-rule cross-check over php/lang at f0a382de reads 0 in-scope names the map cannot classify; 112 leftovers hand-disposed; 6 judgement calls for the user, call 1 a sanitizer/escape-shell facet proposal; reviews: code-review=PASS, security=PASS, qa=VERIFIED
- [x] Slice 17 — completion: C5 met, docs updated
  - proof: witness-17.sh stages a, lines, b, diff, c (2026-12-01): regress-php exit 0, +overlay FreshRSS 3982/4216 94.4% and Cacti 9710/9711 100.0% (map 93.8% and 99.9%), floor 0/0, 0 unreviewed, 0 seed markers, 282/282 source-sink functions read; make check exit 0 (862 tests OK, passed=352 failed=0); make php-test OK; regress diff empty and immutability diff=0 status=0 (diff stage, after stage b's load-caused Stapler timeout); growthbook five lines equal; doc greps 4, 1, 1 -> C5 met: every PHP surface name decided (6,016: 1,099 mapped, 4,917 excluded), recall bar met, cross-check 0 (slice 16), docs updated (CLAUDE.md Phase 9, TOOLING, BASELINES, D28, ENGINE-NOTES §9c); C151 re-pin a follow-up; reviews: code-review=PASS, qa=VERIFIED

## Notes for a fresh session

- Plan: docs/plans/php-map, branch php-map (from main at e4e31fb). Gates 1-3 approved 2026-11-11.
- SMTC is unhealthy in this repository: use native tools only, never start its daemon; tell agents so.
- Shared machine: no concurrent tests; run long jobs detached; kill only own processes by PID.
- Run `unset NODE_OPTIONS` before node, python, make or the router.
- The phar (2.3.5, sha256 4b3ed785...) signature was verified once at pin time (C70, evidence/signature-check.md).
