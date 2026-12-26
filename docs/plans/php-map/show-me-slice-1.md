## Delivered

PHP now has a surface to classify against. `make php-tool` fetches the pinned PHPStan phar and checks it against `tools/oracle/php/phar.lock`. `make surface-php` turns the phar's phpstorm-stubs into `coverage/php-api-surface.txt`. One rule generated from a fixture map (`standard.exec`) loads in the engine and passes its fixture.

```diff
 build/
~  common.py            vkey reads php<major>.<minor>; NAME_KINDS["php"] = ("method", "property"); rule_id_part moved here (C50)
~  generate.py          rule_id takes a language module's rule_id_part; refuses an id outside [A-Za-z0-9._-]+
~  lang/javascript.py   imports rule_id_part from common
+  lang/php.py          the contract values, Index, and the function form only
+  surface_php.py       stub run + five tables + the phar's directory list -> surface; every refusal exits 3
 tools/oracle/php/
+  launch.py            check (php and phar sha256s, PHP_VERSION, -n -m module list; exit 4); stubs (refusals, then the C73 jail)
+  stubs.php            parses each stub with the phar's own PhpParser, never including it
+  phar.lock  modules.tsv  constructs.tsv  streams.tsv  removals.tsv  paths.tsv
+ coverage/php-api-surface.txt   generated, 6,016 rows
~ Makefile              php-tool, surface-php, php-test, PHP_BIN, PHP_LOCK ?=, PHP_ORACLE ?=, GO_RULES filter (C111)
~ .gitignore            .php-tool/, .php-deps/
 tests/tools/
+  test_surface_php.py  test_generate_php.py  fixtures/php-map/ (surface.txt, tracer.yaml)
~  test_common.py (P1, P2)  test_generate_javascript.py (P3)  test_regress_javascript.py (C111)
```

Signatures: `rule_id_part` moved with its body unchanged. `generate.rule_id` gains one refusal, a ValueError naming the api. All 7,395 committed `- id:` values already fit, so no existing id changes.

Surface by kind: function 2,580 | method 2,562 | property 426 | class 345 | stream 31 | interface 29 | enum 21 | variable 13 | construct 9.

The C123, C124 and C125 rows in `04-slices.md` were committed separately (5955683). No fixture phars are committed: the tests build them at run time (Deviations 6).

## Proof

Every witness step ran on the final code, 2026-11-12 from about 01:09 to 04:45 CET (`evidence/witness-1.log`):

```text
(0) baseline at e4e31fb's code (edfe24c)  -> grep -c 'exit=0' 4; hash lines 3 and 4; Express TOTAL lines 2
(1) make php-tool                         -> exit=0; phar sha256 4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b
(2) make surface-php                      -> exit=0, 6016 rows; header once; the seven P13 rows once each;
                                             duplicate ids 0; 199 directories; second run cmp exit=0
(3) make php-test                         -> exit=0, 2 OK, 0 skipped/FAIL/ERROR, no `missing` row;
                                             P12b, P12c, P16b, P20b, P81b and C124 also pass
(4) make check                            -> exit=0; Ran 711 tests, OK (skipped=113); passed=336 failed=0
                                             real 10,215.45 s; load 9.35 10.09 11.28
(5) regress diff, immutability check      -> diff file 0 bytes; diff=0 status=0
(6) invariant rule-id-alphabet            -> 1 line: test_PHP_P4b_an_id_outside_the_engine_alphabet_is_refused_naming_the_api
```

Before this slice, the targets did not exist. P13 was red with ``make: *** No rule to make target `surface-php'.  Stop.``, and P73 with ``Makefile has no `PHP_BIN := <path>` line``. P4b, P16, P18, P81 and the P81 tab subcase were seen red only by mutation. The PhpStormStubsMap.php read refusal was never seen red. Step (6) is an existing check, not an analyzer: SMTC is unhealthy and `sf-spec-authoring` was not run.

Reviews:
- code-review: SHIP (reported as PASS). Its 4 MINOR findings were fixed in fix round 1.
- security: PASS in round 1. The Lows are recorded as Limits 1 and C125.
- adversarial: BROKEN in round 1, with 2 low-severity breaks and 1 exit-code gap. Fix round 2 fixed them test-first (P20b, P16b, P81b), and round 2 gave PASS.
- QA (sf-verification): VERIFIED, all six checks.

## Limits

1. Security Lows, accepted:
   - `PHP_LOCK ?=` and `PHP_ORACLE ?=` can be set from the environment.
   - The sha256 check and the use of php and the phar are separate steps.
   - The mail bypass does not matter for this slice; C125 (1) closes it in slice 3.
2. Left as is after the adversarial test:
   - `vkey` accepts `php08.6`.
   - `standard/./x.stub` passes the phar-name check.
   - `rules/php%` filters any `rules/php*` directory.
   - A directory at `<out>.new` gives a traceback.
   - An extra `# Source <path> 000…` line is accepted as a comment.
3. The tables cite locally hashed sources, because php-src 8.6 could not be fetched. C14's GA re-pin should move all three.
4. `paths.tsv` is a first list of 77 ids, reviewed in the files-and-streams slice.
5. Slice 3 adds removal of run directories a killed run left (C78, P85) and the table hash check before php starts (C79, P86).
6. Only the function form exists, and a namespaced function under `$F` is untested (slice 2).
7. Slice 3's oracle must spell ids by this slice's case-folding rule.
8. **Two test gaps, carried to slice 2 (found by QA):**
   - C124's "carrying both `returns=` and `type=`" is untested: `m["type"] = p["type"]` (build/surface_php.py:250) has never run on a value. Slice 2 adds a `Bar_q7` subcase expecting `returns=standard.Bar_q7;type=standard.Bar_q7`.
   - P81b asserts exit 3 but not its refusal message. Slice 2 adds `assertIn("whose class-like is not in", p.stderr)`.
   - Neither test changed after the witness, so the witnessed code is the committed code.
9. The P14/C123 tdd comment does not list every row removed in 8.0 (also `oci8.oci_internal_debug`, `ociinternaldebug`). C123 now reads "e.g.".

## Next

Slice 2: the generator writes every PHP form from fixture maps, and validate checks PHP entries. It also gives C124's merged row the property form, checked on `mysqli.mysqli.stat`, and closes Limits 8.

Before slice 2 starts, you decide on these 10 judgement calls. Reply to confirm them all, or name any you want changed:

1. C123: a row's `removed=` is the earlier of its own `@removed` and its extension's release. This gives 49 rows `removed=8.0` and 235 `removed=8.4`.
2. C124: a method and a property with one name are one `method` row, deprecated from the later of the two. There are 3 such rows: `mysqli.mysqli.stat`, `mysqli.mysqli_stmt.num_rows` and `Reflection.ReflectionClassConstant.isFinal`.
3. C125: slice 3 adds `-d sendmail_path=/usr/bin/false` and an `error_log` probe to P80, and P39 expects `Core.str_contains`.
4. Case folding:
   - Function, class and method names group case-insensitively and take the spelling of the latest declaration, so `dom.DOMNode.lookupNamespaceURI` is one row.
   - Properties and variables are not folded.
5. `Zend OPcache` maps to module `opcache`.
6. 71 directories are kept as in-scope modules, against C97's "72".
7. The backtick operator is `language.backtick`.
8. The `php://` wrapper is listed as its 9 targets only, with no bare `php://` row.
9. Stub artifacts are kept as declared:
   - `Core.iterable` is an interface, with `Core.Traversable` `bases=Core.iterable`.
   - `$php_errormsg` has no `removed=`.
10. `exit` and `die` exist as `Core.exit`/`Core.die` (`added=8.4`) as well as `language.exit`. C43 excludes the Core pair in the map.

## Recommendation

Continue to slice 2. Every witness step is green on the committed code, and the four reviews ended SHIP, PASS, PASS and VERIFIED. The open items (Limits 8 and C124's property form) are already part of slice 2. Re-steer if you change call 2 or 4: slice 2's merged-row form and slice 3's id spelling depend on them.

Status: slice 1 of 17 is done, committed in 30287e7 with its proof line in ea1fd73. Gates 1–4 were approved 2026-11-11.

Sources: `docs/plans/php-map/04-slices.md` (slice 1 row, C123–C125, slice 2 row); `docs/plans/php-map/evidence/slice-1.md`; `docs/plans/php-map/evidence/witness-1.log`; `docs/plans/php-map/00-status.md` (Slice 1 proof line).

Continue to slice 2, or re-steer?
