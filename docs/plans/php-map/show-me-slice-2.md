## Delivered

The generator now writes every PHP form from fixture maps, and validate checks PHP entries. File text cannot hide a point (P78), and the class guard stays fast on hostile files (P79).

```diff
 build/
~  lang/php.py            every form of 03 items 1-5; check_entries (C55 refusals), FORMS, bind_entries, check_guard, synth, name_hits
~  surface_php.py         merged method rows carry also=property (C124)
~ coverage/php-api-surface.txt   regenerated (generated): 3 rows gain also=property
~ schema/map.schema.json  php branch: api pattern, as_of, the ten PHP kinds; differs and skip_literal allowed for php
~ Makefile                PHP_TEST_MODULES += test_lang_php; PHP_SHARED_TESTS += test_validate (C117)
 tests/
+  php/forms/             43 files (P78 is 14 of them, guard-evasion-a…n.php)
+  tools/fixtures/php-map/   25 new files (fixture maps and surfaces)
+  tools/test_lang_php.py    18 tests
~  tools/test_validate.py (P6-P9)  test_generate_php.py (P5)  test_surface_php.py (C124, slice 1 Limits 8 (a), (b))
```

What each form makes a point:

```text
function     $F(...), bare or \ spelling, any case; never a dynamic or string callee (C24 (1), C46)
superglobal  a read; not a write, compound-write or unset target; a read inside a target's index or dynamic property name is (C41)
typed member T and \T, any method case, over the bases= closure, stopping at a redeclaring subclass (C84);
             statics, parent::, typed and promoted properties (C64), catch (T $e) with or without finally
via [ctor]   (new T(...))->m(), producer locals, $S = new T(...); ... $S->m(); a typed parameter stays via [typed]
class        new T(...), new class(...) extends T, class $K extends T; the p1 guard on unqualified branches only (C71, C80)
echo/print   a site unless every operand is a plain string literal; propagation off (C41)
include      skip_literal: [0], a point only on a dynamic operand; eval, backtick, exit/die
stream       a URL constant at a path= argument or include/require operand, positional or named; longest row (C18, C45, C90)
merged row   a method row with also=property also gets $X->$N (C124)
none         interface, enum and trait rows; matching raises ValueError
```

Every qualified `\T` spelling is a case-insensitive regex (`_qualified`). `check_guard` refuses an unanchored guard and non-possessive `\s*`/`\s+`. slice-2.md records no change to an existing signature. Three files are outside the slice row's list: `build/surface_php.py`, `coverage/php-api-surface.txt` and `tests/tools/test_surface_php.py` (Deviations 1).

## Proof

The witness of record ran on the final code, 2026-11-12 16:08-18:38 CET (`evidence/witness-2.log`):

```text
(1) make php-test         -> exit=0; Ran 42 + Ran 65 tests; OK grep 2, no-skip grep 0; C124 and C24 tests ok
(2) P79 timings           -> greps 4 and 0; blank-2mb 1.79 s, use-comment 0.17 s, string-1mb 0.17 s, blank-300kb 0.38 s
(3) make check            -> exit=0; Ran 735 tests, OK (skipped=113); passed=336 failed=0 no-fixture=0
                             real 8740.82 s; load 14.79 17.10 14.52 at start, 6.93 6.67 6.53 at end
    immutability          -> diff=0 status=0, before and after make check
(4) invariant lines       -> 1 1 1: file-text-hides-no-point, guards-bounded, surface-text-escaped
```

Before this slice `test_lang_php` did not exist. First reds include `StopIteration` (the schema had no `lang == "php"` branch), `ValueError: language.echo: kind construct has no PHP form` and `ValueError: stream.php://input: kind stream has no PHP form`. Many reds were seen only by mutation, because the forms were written under earlier rows (Deviations 3). All 39 tdd lines are in `evidence/tdd-slice-2.md`.

Three fix rounds, each test-first:

| Round | From | Fixed |
|---|---|---|
| 1 | code-review FIX (3 Major, 2 Minor); security FAIL (1 Medium, 5 Low) | the guard's `use` clause (`guard-evasion-j.php: missed lines: [5]`); include/require streams; a superglobal inside a write target's index; `$db = new PDO($d); $db->query($s);`; stale docstring |
| 2 | adversarial BROKEN (B1-B4) | typed property with an initialiser; catch with finally; a named `path=` argument; a qualified class name in another letter case |
| 3 | code-review FIX (1 Major, 2 Minor); adversarial BROKEN (4 Low) | the `catch (DbError $e)` alias round 2 had lost (`catch-alias.php: missed lines: [6, 8]`); a union catch over two lines; `null\|PDO`; `\Pdo &$d` |

Reviews:
- code-review: SHIP on the final re-check (reported as PASS); FIX, SHIP, FIX, SHIP across the rounds.
- security: FAIL in round 1, PASS in round 2.
- adversarial: BROKEN in rounds 1 and 2, PASS in round 3.
- QA (sf-verification): VERIFIED, all seven checks.

## Limits

1. For slice 3's oracle (G1): a class-constant chain (`const URL = self::BASE . '/v1'; file_get_contents(self::URL)`) gives no stream point. PHPStan will type `self::URL` as a constant string, so slice 3 must count it as `stream-wider`.
2. For slice 6's cost measurement:
   - The guard's cost is bounded per evaluation, but a full map multiplies it by about 3 × the class rules on a file that names every mapped class (Limits 2).
   - The `Exception.getMessage` rule is the largest (67,867 bytes, 112 `catch (` branches): 17.6 s on a 3,022-line stress file; the cost is quadratic in properties × methods in one class (Limits 7).
3. Recall gaps (Limits 5): an unqualified nullable or union parameter (`?PDO $d`, `PDO|null $d`) gets no point, while `?\PDO $d` does; a static factory gives no receiver; also a spread argument, an alias in another letter case, a superglobal in a call argument within a write target, no static-property form.
4. Over-reports, never a hidden point (Limits 4): `_stream` matches a `path=` method by name on any receiver; a reassigned `$S` keeps its ctor-local point; the `use` clause counts a closure's `use (...)`; a named `path=` argument counts whatever its name; a `use` of a different class named like a built-in.
5. Security Lows accepted (Limits 1): a `?>` in a comment or `<?phpnamespace` passes the guard's prefix; an import over 4,096 characters from `use`, or `use /* ; */ PDO;`, drops the point.
6. Interface or enum entries, and other `skip_literal` values, fail in `generate.py`, not in validate (Limits 3). P79's 30 s bound rests on a mutant measured under load (Limits 10). No second `make surface-php` is recorded for the regenerated surface (Limits 11).

## Next

Slice 3: the PHPStan oracle lists every built-in, superglobal, construct and stream use of a fixture corpus from inside its jail, runs on FreshRSS and on Cacti without dependencies, and pins both corpora. It also completes Least confident 3 (C61's form against `#literal`) and lands C125 (1) and (3).

Before slice 3 starts, you decide on these 13 judgement calls. Reply to confirm them all, or name any you want changed:

1. C124's marker: merged method rows carry `also=property`, and only they get the property form.
2. Interface, enum and trait rows get no form; `matching` refuses them.
3. Stream callees: a `path=` method by name on any receiver; a constructor as `new $K` over the `__construct` path rows and subclasses; include/require at their operand; the bare `php://` row excludes the longer ones (C90).
4. The `p1` guard's `use` clause looks for the first `\` segment of a qualified name anywhere a `use` word appears, not only at a line start.
5. The property form `$X->$N` matches reads, writes and a call's callee.
6. A superglobal inside a write target's index or dynamic property name is a read point: `$_GET[$_POST['k']] = 1` gives `$_POST` a point and `$_GET` none.
7. `via: [ctor]` reaches a constructed local by a `$S = new T(...); ...` pattern, so a typed parameter stays `via: [typed]` only.
8. P79 bounds each scan at 30 s, stricter than the slice row's 120 s.
9. P30 allows one exception, `soap.SoapHeader.namespace`; P31 checks escaping through a fixed set of 24 metavariables and `$this`.
10. P79 runs the forms-guard map's two rules (`standard.exec`, `PDO.PDO`), since no `maps/php.yaml` exists yet.
11. A named argument at a `path=` callee counts whatever its name: it over-reports and cannot miss.
12. Every qualified `\T` spelling matches in any letter case through a regex; unqualified spellings keep the literal, which keeps `use … as` aliases.
13. A typed property with an initialiser is matched only when a modifier is written (`private`, `protected`, `public`, `var`).

## Recommendation

Continue to slice 3. Every witness step is green on the final code, and the reviews ended SHIP, PASS, PASS and VERIFIED. The limits that bear on later slices are already routed: G1 to slice 3's oracle, the rule and guard cost to slice 6's cost measurement. Re-steer if you want any judgement call changed.

Status: slice 2 of 17 is done, committed in c999e16 with its proof line in 8c899a7. Gates 1-4 were approved 2026-11-11; slice 1's 10 judgement calls were confirmed (C126).

Sources: `docs/plans/php-map/04-slices.md` (slice 2 and 3 rows, C124, C125, C126); `docs/plans/php-map/evidence/slice-2.md`; `docs/plans/php-map/evidence/witness-2.log`; `docs/plans/php-map/evidence/tdd-slice-2.md`; `docs/plans/php-map/00-status.md` (Slice 2 proof line).

Continue to slice 3, or re-steer?
