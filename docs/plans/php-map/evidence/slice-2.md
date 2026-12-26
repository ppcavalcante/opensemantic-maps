# Slice 2: every PHP generator form from fixture maps; validate checks PHP entries

## Engineering

### What was built

- `build/lang/php.py`: every form of 03 items 1–5, the C55 refusals in `check_entries`, `FORMS`, and `bind_entries`, `check_guard`, synth and `name_hits`.
  - Functions (C24 (1), C46): `$F(...)` with a case-insensitive regex that also takes the `\` spelling, with the literal fallback under `FORMS`. A dynamic or string callee is never a point.
  - Superglobals and predefined variables (C24 (2), C41): a read is a point. A write, compound-write or `unset` target is not. A read inside a write target's index or dynamic property name (`$c[$_GET['k']] = 1`, `$this->{$_POST['f']} = 1`, `unset($c[$_GET['k']])`) is (fix round).
  - Typed receivers (C24 (3)), `T` and `\T`, any method case, over the `bases=` closure, stopping at a subclass that redeclares the member (C84). Static calls, `parent::` in a direct or same-file indirect subclass, and typed and promoted properties (C64), with or without an initialiser or a promoted default, typed `?T`, `\T`, `T|null` or `null|T` (fix rounds 2–3).
  - `via: [ctor]`: `(new T(...))->m()`, producer locals, and a local the constructor initialised, `$S = new T(...); ... $S->m()`, for T and \T (fix round). A typed parameter stays `via: [typed]` only.
  - `catch (T $e)` with and without `finally`, as the literal T (which keeps `use … as` aliases) and as a case-insensitive regex that takes T as any member of a union, across lines (fix rounds 2–3).
  - Every qualified `\T` spelling is a case-insensitive regex (`_qualified`), since the engine compares a qualified literal case-sensitively; a parameter typed `\T`, `?\T`, `\T|null` or `null|\T`, by value or by reference, is matched by regex, since `metavariable-type` is case-sensitive too (fix rounds 2–3).
  - Classes: `new T(...)`, `new class(...) extends T` and `class $K extends T`, qualified and unqualified (a `catch` or a static `T::m` is a member form, not the class rule). Only the unqualified branches carry the scoped `p1` guard (C71, C80). The guard is anchored at `\A`, with possessive whitespace, and its `use` clause is `(?!.*?\buse\b[^;]{0,4096}?\b{NAME}\b)` (fix round; it was line-anchored). `check_guard` refuses an unanchored guard and non-possessive `\s*`/`\s+`.
  - echo and print (C41): a site unless every operand is a plain string literal, with propagation off.
  - Include and require with `skip_literal: [0]`: a point only on a dynamic operand. eval, backtick, and exit/die.
  - Stream URLs (C18, C45, C90): a constant at a `path=` argument of a function, method or constructor, or at an include/require operand (fix round 1), positional or as any named argument of that callee (fix round 2). Each takes its longest row; the bare `php://` row excludes the longer rows.
  - Interface, enum and trait rows have no form; `matching` raises ValueError.
  - C124: a merged `method` row (`also=property`) also gets the property form `$X->$N`.
- `build/surface_php.py`: merged method rows carry `also=property` (C124). `coverage/php-api-surface.txt` was regenerated, and 3 rows gained it: `mysqli.mysqli.stat`, `mysqli.mysqli_stmt.num_rows` and `Reflection.ReflectionClassConstant.isFinal`.
- `schema/map.schema.json`: the php branch (api pattern, `as_of`, the ten PHP kinds). `differs` and `skip_literal` are now also allowed for php (`differs` was already allowed for Java and JavaScript, `skip_literal` for JavaScript); they stay refused for go and python, and `skip_literal` for java (P6).
- `Makefile`: `PHP_TEST_MODULES` gains `test_lang_php`; `PHP_SHARED_TESTS` gains `test_validate` (C117).
- Tests:
  - `tests/tools/test_lang_php.py` (new, 18 tests): P21–P31, P33, P33b, P78, P79, the C124 form, `test_PHP_C24_via_ctor_…` and `test_PHP_C24_a_qualified_class_name_matches_in_any_letter_case`.
  - `tests/tools/test_validate.py`: P6–P9.
  - `tests/tools/test_generate_php.py`: P5.
  - `tests/tools/test_surface_php.py`: C124's `also=property`, slice 1 Limits 8 (a) (`Bar_q7`), and (b) (P81b's message).
- Fixtures: 43 files in `tests/php/forms/` (P78 is 14 files, `guard-evasion-a…n.php`), and 25 new files in `tests/tools/fixtures/php-map/` (fixture maps and surfaces).

### Fix rounds

Fix round 1, from code review (FIX: 3 Major, 2 Minor) and security round 1 (FAIL: 1 Medium, 5 Low):
1. The guard's `use` clause missed a `use` not at a line start, after a comment, `use/**/PDO`, and a second `use` on a line. Both reviews found it. P78 cases j–n now cover it.
2. `_stream` had no include/require branch (C18, C45).
3. A superglobal read inside a write target's index or `unset` argument was dropped (C41). The engine confirmed the drop: all seven new fixture lines were missed.
4. `via: [ctor]` dropped `$db = new PDO($d); $db->query($s);` (C24 (3)).
5. The module docstring was stale.

Three reds were also re-recorded by mutation on the behaviour each row names: P21 (`\exec`), the C124 form (`$m->stat`), and P79's "stays fast" half.

Fix round 2, from adversarial round 1 (BROKEN: 2 Medium, 2 Low, all in ordinary code):
1. B1 (C64): a typed property with an initialiser (`private ?PDO $pdo = null;`, a promoted default, a static one) got no point.
2. B2 (C24 (3)): a `catch` in a `try` that also has `finally` got no point.
3. B3 (C18, C45): a named argument at a `path=` parameter (`file_get_contents(filename: 'php://input')`) got no stream point.
4. B4 (C24 (3)): a qualified class name in another letter case (`new \DomDocument`, a `\DomDocument $d` parameter, `\Pdo::m()`) got no point.

Fix round 3, from the code-review re-check (FIX: 1 Major, 2 Minor) and adversarial round 2 (BROKEN: 4 Low):
1. Fix round 2 had replaced the literal `catch (T $e)` with a regex alone, so `use PDOException as DbError; … catch (DbError $e)` lost its point (code review, confirmed by the engine: lines 6 and 8 missed). The literal branches are back beside the regex.
2. A union catch over two lines got no point; the union regex is now `(?is)`.
3. `null|PDO` typed properties got no point; the type regex now takes `null|T` and spaces around `|`.
4. A `\Pdo &$d` by-reference parameter got no point.
5. Decided by a fixture line: a second catch's `$e` (`catch (\PDOException $e) {} catch (\RuntimeException $e) { $e->errorInfo; }`) gets no point.

After the code-review re-check of round 3 (SHIP), the main agent corrected three stale comments, in `build/lang/php.py` (the type regex and the parameter branch) and `tests/tools/test_lang_php.py` (P79's measured time), before the witness of record. No code changed.

## Witness (04-slices.md "Slice 2", run by `bash docs/plans/php-map/evidence/witness-2.sh <logdir>`; log in witness-2.log)

The run of record started 2026-11-12 16:08 CET, on the final code (`build/lang/php.py` sha256 dbeb0557…, `tests/tools/test_lang_php.py` 78555d7c…, unchanged at the end). witness-2.log is the script's output, with two sections appended after the run: the `make check` summary lines from its full log, and the two C24 test lines from step (1)'s `/tmp/php-test.txt`, where the `Ran 42`/`Ran 65` counts below also come from. Two earlier runs were green and are superseded: one before fix round 1 passed steps (1), (2), (4) and the immutability check and was stopped during `make check` once security round 1 required a code change; one after fix round 1 passed every step (`make check` exit 0, 9,844.28 s, 734 tests; its raw log was overwritten when the log directory was reused), before adversarial round 1 led to fix rounds 2 and 3. Engineering's own `make check` before the reviews also exited 0 (scan-results/php-map/slice-2-check.txt, 10,185.45 s, 733 tests).

### (1) `make php-test`

exit=0 (16:08:56–16:13:06, load averages 16.19/15.86/13.10 before, 14.79/17.10/14.52 after; `Ran 42 tests in 30.145s`, `Ran 65 tests in 219.834s`). The OK grep prints 2, the no-skip grep prints 0, and the R loop prints nothing. All three `test_PHP_C124_…` tests and both `test_PHP_C24_…` tests show `... ok`. P79 in this run: blank-2mb 1.79 s, use-comment 0.17 s, string-1mb 0.17 s, blank-300kb 0.38 s.

### (2) The P79 timings

The two greps print 4 and 0.

### (3) `make check`

exit=0, `real 8740.82` s (16:13:06–18:38:47; load averages 14.79/17.10/14.52 at the start, 6.93/6.67/6.53 at the end). `Ran 735 tests in 5309.449s`, `OK (skipped=113)`, `--- passed=336 failed=0 no-fixture=0 ---`.

### The immutability check

`diff=0`, `status=0` before `make check` and again after it.

### (4) The invariant lines

The three greps print 1 each. None is `KEEP`, so the verify-cert line prints nothing.

## P79 timings

`make php-test` in the witness of record (step (1), witness-2.log), 2026-11-12 16:08–16:13 CET, the four scans of test_PHP_P79 under `tools/limit.py --seconds 120` (and the test's 30 s per-scan bound), with the forms-guard map's rules (load averages 16.19 15.86 13.10 before, 14.79 17.10 14.52 after):

- p79: blank-2mb 1.79 s
- p79: use-comment 0.17 s
- p79: string-1mb 0.17 s
- p79: blank-300kb 0.38 s

## Invariants

- invariant: file-text-hides-no-point — existing check: tests/tools/test_lang_php.py: test_PHP_P78_file_text_cannot_hide_a_point
- invariant: guards-bounded — existing check: tests/tools/test_lang_php.py: test_PHP_P79_the_guard_stays_fast_and_its_size_limit_over_reports
- invariant: surface-text-escaped — existing check: tests/tools/test_lang_php.py: test_PHP_P31_surface_text_is_escaped_regex_text_or_a_grammar_checked_name

## tdd lines

tdd: test_PHP_P6_the_php_branch_admits_every_surface_id_and_refuses_globs_other_versions_and_kinds — red: StopIteration (the schema's allOf has no `lang == "php"` branch) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_validate.PhpSchema` passed
tdd: test_PHP_P7_a_bases_target_absent_from_the_surface_or_a_bases_cycle_is_refused_naming_the_id — red: AssertionError: 0 != 1 : …/tests/tools/fixtures/php-map/p7-absent.yaml: ok (0 errors) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_validate.PhpEntries` passed
tdd: test_PHP_P8_a_redeclared_member_labelled_apart_from_its_mapped_parent_needs_differs — red: AssertionError: 0 != 1 : …/tests/tools/fixtures/php-map/p8-differs.yaml: ok (0 errors) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_validate.PhpEntries` passed
tdd: test_PHP_P9_a_stream_name_outside_the_url_pattern_is_refused_and_one_inside_it_accepted — red: AssertionError: 0 != 1 : …/tests/tools/fixtures/php-map/p9-streams.yaml: ok (0 errors) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_validate.PhpEntries` passed
tdd: test_PHP_P21_a_function_matches_bare_qualified_and_any_case_but_no_dynamic_or_string_callee — red: AttributeError: module 'lang.php' has no attribute 'FORMS' (the regex form passed; the literal fallback of C46 did not exist) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P22_a_superglobal_read_is_a_point_and_a_write_target_is_not — red: ValueError: superglobals.$_SESSION: kind variable has no PHP form — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P23_echo_and_print_are_sites_unless_every_operand_is_a_plain_string_literal — red: ValueError: language.echo: kind construct has no PHP form — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P24_a_typed_receiver_matches_both_spellings_any_method_case_and_its_bases_subclasses — red (observed by mutation: the forms were written before the test ran, so the member dispatch was removed for the run, then restored, cmp-checked): ValueError: PDO.PDO.query: kind method has no PHP form; with the dispatch, the FORMS method literal half failed first on its missing fixture (AssertionError: False is not true : typed-literal.php) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P25_static_calls_and_class_forms_match_both_spellings_and_subclass_declarations — red: ValueError: PDO.PDO: kind class has no PHP form — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the generated p1 guard for PDO equals probe-6/p1lin/rule.yaml's regex byte for byte)
tdd: test_PHP_P26_a_typed_or_promoted_property_receiver_is_linked_by_its_name — red (observed by mutation: the typed-property branches were written with P24's receivers, so the loop over them was emptied for the run, then restored, cmp-checked): AssertionError: False is not true : typed-property.php: missed lines: [4, 6, 8, 10, 18, 20, 22, 25, 30, 36, 38, 40, 42, 44], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P27_parent_calls_in_a_direct_or_same_file_indirect_subclass_are_points — red (observed by mutation: the parent:: branch was written with P24's member forms, so it was removed for the run, then restored, cmp-checked): AssertionError: False is not true : parent.php: missed lines: [4, 6, 12, 14, 18], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P28_an_include_with_skip_literal_is_a_point_only_on_a_dynamic_operand_and_each_construct_matches — red: ValueError: language.include: construct 'include' has no PHP form — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P29_a_stream_url_constant_at_a_path_argument_is_a_point_of_its_longest_row — red: ValueError: stream.php://input: kind stream has no PHP form — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P33_a_receiver_typed_as_a_subclass_that_inherits_the_member_is_a_point — red (observed by mutation: `Index.subclasses` was written with P24's receivers, so it was made to return the class alone for the run, then restored, cmp-checked): AssertionError: 'SPL.SplTempFileObject' not found in ['SPL.SplFileObject'] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P33b_a_subclass_that_redeclares_the_member_stops_the_branch — red (observed by mutation: the stop at a subclass with its own row was removed for the run, then restored, cmp-checked): AssertionError: 'SPL.SplTempFileObject' unexpectedly found in ['SPL.SplFileObject', 'SPL.SplTempFileObject']; the rule test alone under the same mutation: subclasses.php: missed lines: [], incorrect lines: [10, 14] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_C124_a_merged_row_is_deprecated_from_the_later_of_the_two_and_only_when_both_are (the merged row's `also=property`) — red: AssertionError: '\nstandard.Foo_q7.bar\tmethod\tphp7.4\tphp8.4\talso=property\n' not found in '…standard.Foo_q7.bar\tmethod\tphp7.4\tphp8.4\t-\n…' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php` passed
tdd: test_PHP_C124_a_merged_method_row_gets_the_property_form_as_well — red: AssertionError: {'mysqli.mysqli.query': False, 'mysqli.mysqli.stat': False} != {'mysqli.mysqli.stat': True, 'mysqli.mysqli.query': False} — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_C124_a_merged_row_carries_the_methods_returns_and_the_propertys_type (slice-1 Limits 8 (a)) — red (observed by mutation: it passed at once, so `m["type"] = p["type"]` was removed from build/surface_php.py for the run, then restored, cmp-checked): AssertionError: 'returns=standard.Bar_q7;type=standard.Bar_q7' not found in 'returns=standard.Bar_q7' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php` passed
tdd: test_PHP_P81b_a_member_whose_class_like_is_not_in_the_stubs_is_refused_with_exit_3 (slice-1 Limits 8 (b), the added message assertion) — red (observed by mutation: it passed at once, so the refusal's wording was changed to `with no class-like in` for the run, then restored, cmp-checked): AssertionError: 'whose class-like is not in' not found in "surface_php: refused: a method NoOwner_q7::m with no class-like in standard's stubs\n" — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php` passed
tdd: test_PHP_P78_file_text_cannot_hide_a_point — red (observed by mutation: the p1 guard was written under P25, so it passed at once; the braced-global lookahead `(?!.*?\bnamespace\s*+\{)` was removed for the run, then restored, cmp-checked): AssertionError: False is not true : guard-evasion-c.php: … Found rule id mismatch - file=…/tests/php/forms/guard-evasion-c.php 'ruleid' annotation with no YAML rule=poi-php-sink-sql--PDO-PDO; a second mutation, the block-comment alternative removed, failed guard-evasion-f.php the same way — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P30_no_namespace_pattern_and_the_guard_sits_only_on_unqualified_class_branches — red (observed by mutation: the class form and check_guard were written under P25, so it passed at once; the guard was put on the qualified branches too for the run, then restored, cmp-checked): AssertionError: 6 != 3 : Core.AllowDynamicProperties; a second mutation, check_guard's non-possessive `\s*`/`\s+` refusal removed: AssertionError: ValueError not raised : (?smi)\A<\?php(?:\s+|… — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P31_surface_text_is_escaped_regex_text_or_a_grammar_checked_name — red (observed by mutation: `_qname` was written under P21/P25, so it passed at once; its grammar check was removed for the run, then restored, cmp-checked): AssertionError: ValueError not raised : standard.Foo$X — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P79_the_guard_stays_fast_and_its_size_limit_over_reports — red (observed by mutation: the guard was written under P25, so it passed at once; the class form's guard was set to [] for the run, then restored, cmp-checked): AssertionError: 1 != 0 : blank-300kb — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (p79: blank-2mb 1.93 s, use-comment 0.16 s, string-1mb 0.17 s, blank-300kb 0.32 s; load averages 15.27 15.31 13.57)
tdd: test_PHP_P5_rules_with_encoded_ids_load_in_the_engine_and_their_fixtures_pass — red (observed by mutation: P29 and P22 had added the stream and variable forms, so it passed at once; PHP's id encoder was made `.`->`-` only and generate's RULE_ID check opened for the run, then both restored, cmp-checked; a first mutation, the superglobal written as a literal pattern, did not fail it): AssertionError: 'All tests passed' not found in '… poi-crypto.yaml:3:2: Expected a valid rule ID at id. Got poi-php-crypto-rng--random-Random\\Randomizer-getInt …' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_generate_php` passed
tdd: test_PHP_P78_file_text_cannot_hide_a_point (fix round 1, item 1: cases j–n, a `use` not at a line start, after a comment, `use/**/PDO`, a second `use` on a line) — red: AssertionError: False is not true : guard-evasion-j.php: missed lines: [5], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the guard's `use` clause is now `(?!.*?\buse\b[^;]{0,4096}?\b{NAME}\b)`; P30's line-start variant became `^\s*+use`, each bad variant asserted to differ from the guard)
tdd: test_PHP_P29_a_stream_url_constant_at_a_path_argument_is_a_point_of_its_longest_row (fix round 1, item 2: include/require operands, streams.php s17–s20) — red: AssertionError: False is not true : streams.php: missed lines: [42, 48], incorrect lines: [] … missed lines: [44], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P22_a_superglobal_read_is_a_point_and_a_write_target_is_not (fix round 1, item 3: superglobals-c.php, a read inside a write target's index, a dynamic property name or an unset index; the engine confirmed the drop) — red: AssertionError: False is not true : superglobals-c.php: missed lines: [10, 12, 14], incorrect lines: [] … missed lines: [8, 16, 18], incorrect lines: [] … missed lines: [6], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (a second branch: `$V` inside `$Z[$I]` or `$Z->{$I}`, focused on `$I`; P22's write-target and unset `ok` lines unchanged)
tdd: test_PHP_C24_via_ctor_reaches_a_local_the_constructor_initialised_and_no_typed_parameter (fix round 1, item 4: `$db = new PDO($d); $db->query($s);` under via [ctor]) — red: AssertionError: False is not true : ctor.php: missed lines: [4, 6], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the branch is a `$S = new T(...); ...` pattern-inside for T and \T, so a typed parameter stays typed-only)
tdd: test_PHP_P21_a_function_matches_bare_qualified_and_any_case_but_no_dynamic_or_string_callee (fix round, evidence: the `\`-spelling) — red (observed by mutation: `_function_regex` without its `\\?` for the run, then restored, cmp-checked): AssertionError: False is not true : functions.php: missed lines: [7], incorrect lines: [] (line 7 is `\exec($c);`) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_C124_a_merged_method_row_gets_the_property_form_as_well (fix round, evidence: the generator's property branch) — red (observed by mutation: with `also=property` in the surface, the merged row's `_property_tail` receivers were removed from `_member` for the run, then restored, cmp-checked): AssertionError: False is not true : merged.php: missed lines: [4], incorrect lines: [] (line 4 is `$m->stat`) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P79_the_guard_stays_fast_and_its_size_limit_over_reports (fix round, evidence: the "stays fast" half) — red (observed by mutation: C72's quadratic `use` clause `(?!.*?^\s*use\s[^;]*\b{NAME}\b)` with check_guard bypassed, for the run, then restored, cmp-checked; under limit.py's 120 s alone it passed, blank-300kb 101.58 s, so the test gained a 30 s per-scan bound): AssertionError: 95.26891458407044 not less than 30 : blank-300kb: 95.27 s — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed
tdd: test_PHP_P26_a_typed_or_promoted_property_receiver_is_linked_by_its_name (fix round 2, B1: typed-property-default.php, an initialiser or a promoted default) — red: AssertionError: False is not true : typed-property-default.php: missed lines: [4, 6, 8, 10, 14, 16, 24], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (regex branches `{mod} [static ]$T $P = $I0;` for private, protected, public and, unless static, var; the engine matched no initialised property with the modifier left out)
tdd: test_PHP_P24_a_typed_receiver_matches_both_spellings_any_method_case_and_its_bases_subclasses (fix round 2, B2: catch-finally.php, a catch followed by finally, two catches and finally, a union catch) — red: AssertionError: False is not true : catch-finally.php: missed lines: [8, 14, 18], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (`try { ... } catch ($K $E) { ... }` with and without ` finally { ... }`, $K by a case-insensitive regex over the closure as any member of a union; a first green attempt with `_alt` missed the union lines [16, 18], since $K binds a union's whole text)
tdd: test_PHP_P29_a_stream_url_constant_at_a_path_argument_is_a_point_of_its_longest_row (fix round 2, B3: streams-named.php, a named argument at a path= callee) — red: AssertionError: False is not true : streams-named.php: missed lines: [4, 6, 8, 10, 18], incorrect lines: [] … missed lines: [12], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (paths.tsv carries no parameter names, so a branch per callee kind matches `..., $N: "$S", ...` whatever the name; `hash_file(algo: 'php://input', …)` is an over-report the fixture marks)
tdd: test_PHP_C24_a_qualified_class_name_matches_in_any_letter_case (fix round 2, B4: qualified-case.php, `new \DomDocument`, a `\DomDocument` parameter, `\Pdo::`, `(new \Pdo(..))->`, a local from `new \pDO`, `extends \Pdo` with parent::, an anonymous `extends \DomDocument`) — red: AssertionError: False is not true : qualified-case.php: … Found rule id mismatch - file=…/tests/php/forms/qualified-case.php 'ruleid' annotation with no YAML rule=poi-php-sink-deserialize--dom-DOMDocument, poi-php-sink-deserialize--dom-DOMDocument-loadXML, poi-php-sink-sql--PDO-PDO-query, poi-php-source-env--PDO-PDO-getAvailableDrivers — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (each `\T` literal became a metavariable with a case-insensitive regex, `_qualified`; a parameter branch covers `\T`, `?\T`, `\T|null` on functions, methods, closures and arrow functions, which metavariable-type misses; the closure, arrow-function and `\T|null` lines 18–20 were added after a probe of the first green form matched only `\DOMDocument`, not those three)
tdd: test_PHP_P24_a_typed_receiver_matches_both_spellings_any_method_case_and_its_bases_subclasses (fix round 3, item 1: catch-alias.php, `use PDOException as DbError; … catch (DbError $e)`, round 2's regression confirmed) — red (round 2's forms, the file alone): AssertionError: False is not true : catch-alias.php: missed lines: [6, 8], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the literal unqualified `try { ... } catch (T $E) { ... }`, with and without ` finally { ... }`, restored beside the $K branch)
tdd: test_PHP_P24_a_typed_receiver_matches_both_spellings_any_method_case_and_its_bases_subclasses (fix round 3, item 2: catch-finally.php n6, n6c, a union catch over lines) — red (round 2's forms): AssertionError: False is not true : catch-finally.php: missed lines: [33], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the union regex is `(?is)`; n6c, T before the newline, already matched; r5, a second catch of `\RuntimeException $e` after `\PDOException $e`, is unannotated and gets no `errorInfo` point)
tdd: test_PHP_P26_a_typed_or_promoted_property_receiver_is_linked_by_its_name (fix round 3, item 3: typed-property-default.php D13–D16, `null|PDO` with and without an initialiser, promoted, and `PDO | null`) — red (round 2's forms): AssertionError: False is not true : typed-property-default.php: missed lines: [28, 30, 32, 34], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the type regex accepts `null|T` and `T|null` with spaces around `|`)
tdd: test_PHP_C24_a_qualified_class_name_matches_in_any_letter_case (fix round 3, item 4: qualified-case.php q10, `\Pdo &$d`) — red (round 2's forms): AssertionError: False is not true : qualified-case.php: missed lines: [41], incorrect lines: [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php` passed (the parameter branch's pattern-insides also take `$T &$X`)

## Deviations

1. C124 needed a marker in the surface. Merged rows carry no `returns=`/`type=` of their own (`mysqli.stat`'s detail was `-`), so `build/surface_php.py` appends `also=property`, and `coverage/php-api-surface.txt` changed in 3 rows. Neither file is in the slice row's list, nor is `tests/tools/test_surface_php.py`, which takes slice 1's Limits 8 subcases (C126) and the `also=property` expectation. The alternative, a property form on every method row, would over-match.
2. P78 is 14 files, `tests/php/forms/guard-evasion-a…n.php`, not one `tests/php/guard-evasion.php`: the guard reads the whole file, so each case needs its own. Each file whose PDO line is `ok` has an `exec($c)` ruleid control line, which works around the harness's rule-id mismatch on ok-only ids. P78 also asserts by JSON scan that the PDO points are exactly the files a, b, c, e, g and i–n.
3. Many reds were observed by mutation, because the forms were written under earlier rows: P24, P26, P27, P33, P33b, P78, P30, P31, P79, P5, both carried slice 1 subcases, and fix round 1's P21, C124 form and P79. Fix rounds 2 and 3 took each red by running the test against the previous round's `php.py`, kept as a copy, then restoring the fixed file (`cmp`-checked). Each mutation was restored and checked with `cmp`. For P5, a first mutation (the superglobal as a literal pattern) did not fail it; P22 covers the variable form.
4. `test_PHP_C24_via_ctor_…` and `test_PHP_C24_a_qualified_class_name_…` are named after their C-row, as the C124 tests are, because they answer review findings, not plan P-rows.
5. P30 and P31 check `php.matching` over all 5,966 pinned surface items that have a form, not `generate.build`, which would also synthesise fixtures for 6,000 entries.
6. The first `make php-test` of the fix round failed on P31, whose fixed metavariable set lacked the `$I` and `$Z` that fix 3 introduced. The set was widened; no tdd line, since it corrected the test's own list. Fix round 2 widened it again with `$B` and `$I0`.

## Limits and judgement calls

### Limits

1. From security review (Low, accepted as limits; each needs a file written to hide itself):
   - The guard's first-statement prefix lets a `?>` inside a `//` or `#` comment, and `<?phpnamespace`, pass, so the guard fires on a global-namespace file and drops the point.
   - An import more than 4,096 characters from its `use` keyword, or a `;` inside a comment between `use` and the name (`use /* ; */ PDO;`), drops the point. C85's Known limit names only the opposite direction (the size limit over-reports).
   - PHP 7.4's `namespace \PHP_EOL;` is an expression statement, but the guard reads it as a namespace declaration.
2. The guard's cost is bounded per evaluation (anchored once; at most 4,096 characters per `use`; about 8 s/MB in Python `re` on the worst shape), but a full map multiplies it by about 3 × the class rules on a file that names every mapped class. PCRE's match limit probably stops it early and keeps the point; slice 6's cost measurement should show it (security round 1, finding 5).
3. Entries on an interface or enum row, and `skip_literal` outside include/require or with a value other than `[0]`, pass the schema and `check_entries` and fail loudly in `generate.py` (ValueError), not in validate.
4. Over-reports, never a hidden point:
   - `_stream` matches a `path=` method by name on any receiver (`$x->open('http://…')`). Its include branches are generated whatever the surface holds.
   - The ctor-local branch, and the two older producer-local branches (`$S = $G(...)`, `$S = $D->$H(...)`), still match after `$S` is reassigned (`$m = new mysqli(…); $m = $m->query(…); $m->close();`). build/lang/javascript.py's `_bound` guard is the precedent fix (code review re-check, Minor).
   - The new `use` clause counts the word `use` in a closure's `use (...)`, a trait `use` or a comment, and so keeps a point.
   - The guard's size limit (C85): the 2 MB, 1 MB and use-comment files keep their PDO point.
   - A named argument of a `path=` callee counts whatever its name (`hash_file(algo: 'php://input', …)`), since `paths.tsv` carries argument indexes, not names.
   - A `use` that imports a different class named like a built-in (`use Vendor\Db\PDOException;`, `use Vendor\Thing as PDOException;`) still gives the catch and typed forms a point, as C24 and C80 accept for the other class forms.
   - Crafted: a same-named variable reassigned inside `finally`, or inside a sibling catch body (`catch (PDOException $e) {} catch (\Foo $f) { $e = new Mailer(); $e->getMessage(); }`), keeps the caught type's point.
5. Recall gaps in forms:
   - A superglobal inside a call argument within a write target (`$o->m($_GET)->x = 1`), or a variable-variable target (`${$_GET['x']} = 1`), is still dropped.
   - The typed-property regex reads `?T`, `T|null` and `null|T`, not other unions.
   - An unqualified nullable or union parameter (`?PDO $d`, `PDO|null $d`) gets no point, while the qualified `?\PDO $d` and `null|\PDO $d` do (C24 leaves these to the overlay; the B4 regex made the qualified ones work).
   - A static factory gives no receiver (`\Dom\HTMLDocument::createFromString($x)->saveHtml()`, or its result in a local), and `A::$inst->query()` through the class's own name has no form (C64 claims `self::` and `static::`).
   - A spread argument (`file_get_contents(...$a)`) gives no stream point.
   - A class-constant chain (`const URL = self::BASE . '/v1'; file_get_contents(self::URL)`) gives no stream point; the engine does not fold it, while a top-level `const` chain folds. PHPStan will type `self::URL` as a constant string, so slice 3's oracle must count it as `stream-wider` (adversarial round 1, G1).
   - An alias written in another letter case (`use PDOException as DbError; catch (dberror $e)`) gets no point; the engine compares alias names case-sensitively, in the parameter form too (crafted; adversarial round 3).
   - There is no static-property form and no static producer.
   - There is no negative fixture for `self::$t` with a differently named static.
6. `metavariable-type` also types a local built with `new T`, so `via: [typed]` cannot leave constructed locals out.
7. Rule cost. The rule for `Exception.getMessage` over the Exception closure is the largest (67,867 bytes, 112 `catch (` branches). Over tests/php/forms/*.php it took 0.22 s, and 17.6 s over a 3,022-line stress file (10 classes × 450 properties and 150 methods), at load 13–20 (adversarial round 3). The scan cost is quadratic in properties × methods in one class, and the initialiser branches about double it: n = 800 took 5.56 s against 2.73 s without initialisers (adversarial round 2). Slice 6's cost measurement should cover it.
8. `make check` runs unittest without `-v`, so its skips cannot be listed by name.
9. Fixed before the witness of record: test_lang_php.py's P79 comment cited "1.93 s at load 15"; it now cites 2.12 s at load about 24.
10. P79's 30 s bound rests on a mutant measured under load (95–102 s on blank-300kb). A quiet machine that ran it more than 3 times faster would stop the "stays fast" red from failing; `limit.py`'s 120 s stays as a second bound.
11. No second `make surface-php` (P13's byte-identical run) is recorded for the regenerated surface in this slice.

### Judgement calls to confirm

1. C124's marker: merged method rows carry `also=property` in the surface, and only they get the property form.
2. Interface, enum and trait rows get no form, and `matching` refuses them, since the design names none.
3. Stream callees: a `path=` method matched by name on any receiver; a constructor as `new $K` over the `__construct` path rows and their subclasses; include and require at their operand; the bare `php://` row excludes the longer ones (C90).
4. The `p1` guard's `use` clause looks for the first `\` segment of a qualified class name, anywhere a `use` word appears (fix round), not only at a line start.
5. The property form `$X->$N` matches reads, writes and a call's callee.
6. A superglobal inside a write target's index or dynamic property name is a read point (fix round), so `$_GET[$_POST['k']] = 1` gives `$_POST` a point and `$_GET` none.
7. `via: [ctor]` reaches a local the constructor initialised by a `$S = new T(...); ...` pattern, not by `metavariable-type`, so a typed parameter stays `via: [typed]` only (fix round).
8. P79 also bounds each scan at 30 s, stricter than the slice row's 120 s, because a quadratic guard took 95–102 s on blank-300kb, inside 120 s. The slowest clean scan measured 2.12 s at load about 24.
9. P30 allows one exception, `soap.SoapHeader.namespace`, a property literally named `namespace`: it reaches rule text only as an escaped metavariable-regex. P31 checks escaping through proxies: a fixed set of 24 metavariables and `$this` (the fix rounds added `$I`, `$Z`, `$B` and `$I0`), no `'` in pattern elements, `"` only as `"..."` or `"$S"`, every `types` entry in the qualified-name grammar, and every regex compiling in Python.
10. P79 runs the forms-guard map's two rules (`standard.exec`, `PDO.PDO`), since no `maps/php.yaml` exists yet.
11. A named argument at a `path=` callee counts whatever its name (fix round 2), because `paths.tsv` carries indexes, not parameter names. It over-reports and cannot miss.
12. Every qualified `\T` spelling matches in any letter case through a regex (fix round 2), as PHP resolves class names; unqualified spellings keep the literal, which the engine already matches in any case and which keeps `use … as` aliases.
13. A typed property with an initialiser is matched only when a modifier is written (`private`, `protected`, `public`, `var`), because the engine matched none without one; a property with an initialiser and no modifier is not valid PHP 7.4+.

## Reviews

- Direct witness (main agent): green on the final code (above); two earlier green runs superseded by the fix rounds.
- code-review: round 1 FIX (3 Major, 2 Minor; 6 lower notes). Re-check after fix round 1: SHIP, all five closed, one new Minor recorded (Limits 4, the reassigned `$S`). Re-check after fix round 2: FIX, 1 Major (the catch alias, confirmed) and 2 Minor (the union newline, fixed; the sibling catch, not a point). Re-check after fix round 3: SHIP, all closed; two Minor stale comments, corrected before the witness, and a stale limit, rewritten above.
- security round 1: FAIL, one Medium (the guard's `use` clause, fixed) and five Lows (Limits 1–3). Round 2: PASS; the Medium is closed, none of the four new branches opens a TPH9, TPH10 or TPH13 path, and one Low is recorded (Limits 1, the `;` in a comment).
- adversarial: round 1 BROKEN (B1–B4, fixed in round 2; G1 recorded). Round 2 BROKEN (`null|T`, the multi-line union, `\Pdo &$d`, fixed in round 3; the `finally` reassignment recorded). Round 3, targeted at round 3's changes: PASS. Aliases in every catch shape hit, with no false point from the literal branch; the null-union and by-reference variants hold; nothing reached 30 s. Its three notes are in Limits 4 and 5.
- QA (sf-verification): VERDICT VERIFIED. All seven checks pass: witness values against the logs; each P-row's test with independent expected values (P5 compares ids through `generate.rule_id`, its independent check being the engine loading the rules); the code claims and counts; the 39 tdd lines byte-identical to tdd-slice-2.md; changed paths and immutability (re-run: diff=0, status=0); the invariant and P79 greps (re-run: 1 1 1; 4 and 0) and a `test_lang_php` run (18 tests OK); limits and judgement calls consistent with the code. Five wording slips (the class form's list, the schema's `differs`/`skip_literal` scope, the tdd labels of fix round 1, the metavariable set's `$this`, `test_surface_php.py` missing from Deviations) and the `- p79:` lines' source are corrected above.
