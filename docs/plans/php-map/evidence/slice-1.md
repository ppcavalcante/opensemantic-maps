# Slice 1: the tracer — the pinned phar, the PHP surface from its stubs, one generated rule passes

## Engineering

### What was built

- `Makefile`:
  - `php-tool` fetches the phar and its `.asc` with a hardened curl, then checks them against `tools/oracle/php/phar.lock`: `env -i`, `-q` first, https only, at most 1 redirect, `url_effective` and `num_redirects` checked, sha256 checked before the rename. It then runs `launch.py check`.
  - `surface-php` runs `build/surface_php.py` with `--keep`.
  - `php-test` runs `PHP_TEST_MODULES := test_surface_php test_generate_php` and `PHP_SHARED_TESTS := test_common test_generate_javascript test_regress_javascript` with `PHP_REQUIRED=1`.
  - `PHP_BIN := /opt/homebrew/Cellar/php/8.5.12_1/bin/php`, `PHP_LOCK ?=`, `PHP_ORACLE ?=` (C94).
  - `GO_RULES = $(filter-out $(JS_RULES) rules/php%,$(wildcard rules/*))` (C111).
- `.gitignore`: `.php-tool/`, `.php-deps/`.
- `build/common.py`:
  - `vkey` reads `php<major>.<minor>`, ordered numerically.
  - `NAME_KINDS["php"] = ("method", "property")`.
  - `rule_id_part` moved here from `build/lang/javascript.py` with its body unchanged (C50); `javascript.py` imports it.
- `build/generate.py`: `rule_id` takes a language module's `rule_id_part` when it has one. It refuses an id outside `[A-Za-z0-9._-]+` with a ValueError naming the api. All 7,395 committed `- id:` values already fit, so no existing id changes (code review checked this).
- `build/lang/php.py` (new): the contract values, `Index`, and the function form only.
- `build/surface_php.py` (new) reads the stub run, the five tables and the phar's directory list, and writes `coverage/php-api-surface.txt` through `<out>.new` and a rename. Every refusal exits 3 and leaves `--out` untouched.
- `tools/oracle/php/` (new):
  - `launch.py`:
    - `check` compares the php sha256, `PHP_VERSION` and its `-n -m` module list, then the phar and `.asc` sha256s (exit 4).
    - `stubs` refuses PHPRC, a non-empty PHP_INI_SCAN_DIR, XDEBUG_*, relative paths, and `vendor/`, `autoload.php`, `composer.json` or `turbo-ext` beside the phar's `realpath` or in its two parents. Only then does it run `stubs.php` in the C73 jail.
  - `stubs.php` parses each stub with the phar's own PhpParser, never including it.
    - It refuses a bad phar entry name: a `..` segment, a leading `/`, a backslash, NUL, or a listing shorter than the manifest.
    - It refuses a stub it cannot read, and a field holding a control character (exit 2).
  - `phar.lock` holds both URLs, the redirect host, both sha256s, and the php sha256, version and module list.
  - `modules.tsv`, `constructs.tsv`, `streams.tsv`, `removals.tsv`, `paths.tsv`: each with a self-hash `# sha256` header and `# source <path> <sha256>` lines, compared as a sorted list against `SOURCES`.
- `coverage/php-api-surface.txt` (new, generated): 6,016 rows, sha256 `d96577c0…a44`. By kind:

  | Kind | Rows |
  |---|---|
  | function | 2,580 |
  | method | 2,562 |
  | property | 426 |
  | class | 345 |
  | stream | 31 |
  | interface | 29 |
  | enum | 21 |
  | variable | 13 |
  | construct | 9 |

  The builder's own counts, also printed:
  - outside 7.4–8.6: 32 functions, 4 methods and 7 variables;
  - in out-of-scope directories: 14,275 stub rows;
  - not in PhpStormStubsMap: 87;
  - merged: 3 method/property pairs (C124), and 1 name declared in two letter cases.
- Tests:
  - `tests/tools/test_surface_php.py` (new);
  - `tests/tools/test_generate_php.py` (new);
  - `tests/tools/fixtures/php-map/` (new): `surface.txt`, `tracer.yaml`;
  - `tests/tools/test_common.py` (P1, P2), `test_generate_javascript.py` (P3), `test_regress_javascript.py` (C111: `RULE_DIRS` gains `php`; T47 and E43 require no `rules/php` in the Go scan).
- `docs/plans/php-map/04-slices.md`: C123, C124 and C125 (C125 (2) amended: the realpath check moved into this slice, P20b).

### Fix rounds

1. Code review, 4 MINOR findings, all fixed:
   - P13 and P17 build into a scratch `PHP_SURFACE`. The `Surface` class checks that the committed surface's mtime and bytes are unchanged in setUp and tearDown.
   - `stubs.php` refuses an unreadable stub (P12b).
   - The merged method/property deprecation is the later of the two, and only when both are deprecated (C124).
   - P81 asserts the builder's own messages. P12c tests the TSV writer's control-character refusal.
2. Adversarial test, 2 breaks and 1 gap, all fixed:
   - the turbo-ext/vendor check reads the phar's `realpath` (P20b);
   - a repeated `# source` path is refused (P16b);
   - a member whose class-like is absent exits 3, not 1 (P81b).

## Witness (04-slices.md "Slice 1", run under bash with `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`)

The script is `evidence/witness-1.sh` and its full output is `evidence/witness-1.log`. It ran 2026-11-12 from about 01:09 to 04:45 CET, after both fix rounds, on the final code. Step (6) was run after slice-1.md was written; its count is appended to the log.

### (0) The baseline, saved at e4e31fb's code before any product change (commit edfe24c)

`grep -c 'exit=0'` printed 4. The node-records/express-records hash lines printed 3, the source-sink hash lines 4, and the verdaccio Express TOTAL lines 2.

### (1) `make php-tool`

`.php-tool/phpstan.phar and .asc match phar.lock; /opt/homebrew/Cellar/php/8.5.12_1/bin/php checked`, `exit=0`. The phar's sha256 is `4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b`.

### (2) `make surface-php`

- `exit=0`, and the surface has 6016 rows.
- The `# phpstan-stubs: 4b3ed785… f690ff36…` header was found once.
- Each of the seven P13 rows was found once: `standard.exec function`, `PDO.PDO class`, `PDO.PDO.query method`, `superglobals.$_GET variable`, `language.include construct`, `stream.php://input stream`, `stream.tcp:// stream`.
- Duplicate ids: 0. Directories in `modules.tsv`: 199.
- A second run, then `cmp`: `exit=0`.

### (3) `make php-test`

- `exit=0`, with 2 `OK` lines and 0 skipped/FAIL/ERROR lines.
- No `missing` line for R="P1 P2 P3 P4 P4b P5a P10 P11 P12 P13 P14 P15 P16 P17 P18 P19 P20 P73 P81".
- P12b, P12c, P16b, P20b, P81b and C124 also pass in the same run.

### (4) `make check`

- `check exit=0`, real 10,215.45 s.
- `Ran 711 tests in 6409.712s`, `OK (skipped=113)`.
- Rule tests: `--- passed=336 failed=0 no-fixture=0 ---`.
- `uptime` after it: load averages 9.35 10.09 11.28.

### (5) The regress diff and the immutability check

- `snapshot exit=0`; `uptime` after it: 12.04 18.27 19.40.
- `regress diff exit=0`, and the diff file is 0 bytes.
- The immutability check printed `diff=0` and `status=0` (nothing changed under rules/, tests/*/generated/ or coverage/ beyond the php paths, against e4e31fb).

A first full run before the adversarial fixes was also green: real 9,473.98 s, 708 tests OK, 336 rule tests passed, regress diff empty. It is superseded by this run.

### (6) The invariant line

SMTC is unhealthy in this repository and its daemon was not started, so `sf-spec-authoring` was not run. The invariant takes its existing test.

- invariant: rule-id-alphabet — existing check: tests/tools/test_generate_php.py: test_PHP_P4b_an_id_outside_the_engine_alphabet_is_refused_naming_the_api

## tdd lines

The C119 stop-rule check and every red → green line are in `evidence/tdd-slice-1.md`, copied here:

C119 stop rule, checked before any product change (2026-11-11): under `cd <run>/cwd; env -i PATH=<Cellar bin> HOME=<run>/home LANG=C TMPDIR=<run>/tmp php -n -d phar.readonly=1 -d open_basedir=<phar>:<ext>:<run> -d ffi.enable=0 -d enable_dl=0 -d disable_functions=proc_open,popen,exec,shell_exec,system,passthru,pcntl_exec,pcntl_fork,dl,mail,mb_send_mail,putenv`, a script that `require`s `phar://<abs phar>/vendor/autoload.php` and parses `vendor/jetbrains/phpstorm-stubs/standard/standard_2.stub` with `PhpParser\ParserFactory::createForNewestSupportedVersion()` printed `functions: 48`, `exec: yes`, `parser class: PhpParser\Parser\Php8`, exit 0. The autoloader loads outside `analyse`; C68's reader is buildable, no fallback.

tdd: test_PHP_P1_php_versions_order_numerically_and_only_among_themselves — red: ValueError: bad version 'php7.4' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_common` passed
tdd: test_PHP_P2_name_kinds_for_php_are_method_and_property — red: KeyError: 'php' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_common` passed
tdd: test_PHP_P3_the_encoder_lives_in_common_and_every_committed_javascript_id_is_unchanged — red: AttributeError: module 'common' has no attribute 'rule_id_part' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_generate_javascript` passed (RuleIds, with T21b)
tdd: test_PHP_P4_php_ids_are_encoded_into_the_engine_alphabet_and_injective — red: AssertionError: Regex didn't match: '^poi-php-[A-Za-z0-9_-]+$' not found in 'poi-php-sink-process-exec--random-Random\Randomizer-getInt' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_generate_php` passed
tdd: test_PHP_P4b_an_id_outside_the_engine_alphabet_is_refused_naming_the_api — red: AssertionError: ValueError not raised (observed with the alphabet check disabled: it was written in the P4 green step, ahead of this test) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_generate_php` passed
tdd: test_PHP_P5a_the_generated_standard_exec_rule_loads_in_the_engine_and_its_fixture_passes — red: AttributeError: module 'lang.php' has no attribute 'BASE_SURFACE' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_generate_php` passed (engine: 1/1 All tests passed)
tdd: test_PHP_P73_php_tool_refuses_a_tampered_phar_a_tampered_asc_and_a_php_with_another_module_list — red: AssertionError: Makefile has no `PHP_BIN := <path>` line (no php-tool, no PHP wiring) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php` passed
tdd: test_PHP_P20_stubs_refuses_phprc_and_a_turbo_ext_beside_the_phar_before_php_starts — red: AssertionError: 'PHPRC set' not found in "usage: launch.py [-h] {check} ...
launch.py: error: argument cmd: invalid choice: 'stubs' (choose from 'check')
" — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php` passed
tdd: test_PHP_P10_a_phar_whose_stubs_are_another_commit_is_refused — red: AssertionError: 2 != 3 : … can't open file '…/build/surface_php.py': [Errno 2] No such file or directory — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php.SurfaceRefusals` passed
tdd: test_PHP_P11_a_table_changed_under_its_old_sha256_header_is_refused — red: AssertionError: 2 != 3 : … can't open file '…/build/surface_php.py' (each of the five subtests) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php.SurfaceRefusals` passed
tdd: test_PHP_P12_a_phar_entry_name_with_dots_a_leading_slash_or_a_backslash_is_refused — red: AssertionError: 1 != 2 : launch.py stubs: the stub run is not written yet (each of the three subtests) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php.SurfaceRefusals` passed (per name: `../x.stub` 1 bad, 2 in the manifest, 2 listed; `/abs.stub` 0 bad, 2 in the manifest, 1 listed; `a\b.stub` the archive could not be listed; a phar without a bad name passes the name check)
tdd: test_PHP_P13_make_surface_php_gives_the_ids_and_kinds_of_each_source_once_and_every_phar_directory_is_in_the_table — red: AssertionError: 2 != 0 : make: *** No rule to make target `surface-php'.  Stop. — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php` passed
tdd: test_PHP_P17_make_surface_php_twice_gives_byte_identical_surfaces — red: AssertionError: 2 != 0 : make: *** No rule to make target `surface-php'.  Stop. — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php` passed
tdd: test_PHP_P14_extension_removals_and_versions — red: FileNotFoundError: [Errno 2] No such file or directory: '…/coverage/php-api-surface.txt'; then, with the surface built, AssertionError: '8.0' != '8.4' (imap.imap_header, removed in 8.0 by its own @removed: the assertion became "every row removed by the extension's release, most rows at it", see limitations) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php` passed
tdd: test_PHP_P15_returns_bases_and_path_details — red: FileNotFoundError: [Errno 2] No such file or directory: '…/coverage/php-api-surface.txt' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php` passed
tdd: test_PHP_P19_the_surface_loads_splits_by_module_and_binds_the_phar_and_stubs_commit — red: FileNotFoundError: [Errno 2] No such file or directory: '…/coverage/php-api-surface.txt' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php` passed
tdd: test_PHP_P16_a_table_whose_source_sha256_differs_from_the_pin_is_refused — red (observed by mutation: the check was written with P10-P12's builder, so the `# source` comparison was disabled for the run, then restored, cmp-checked): AssertionError: 0 != 3 : surface_php: function outside 7.4-8.6: 32 — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals` passed
tdd: test_PHP_P18_keep_refuses_a_build_that_lacks_a_committed_id — red (observed by mutation: the --keep comparison disabled, then restored): AssertionError: 0 != 3 : surface_php: function outside 7.4-8.6: 32 — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals` passed
tdd: test_PHP_P81_a_stub_row_outside_the_name_grammar_or_with_a_returns_that_is_no_surface_id_is_refused — red (observed by mutation: the C74 grammar check, the 11-field check and the returns=/type= refusal disabled, then restored): AssertionError: 0 != 3 for `Foo$X`, `A...B` and `returns=NoSuchClass`; the tab-in-@since row was still refused (exit 3, a 12-field row fails to unpack) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals` passed
tdd: C111 test_JS_T47_regress_go_scans_every_rules_directory_but_javascript, test_EX_E43_no_go_scan_takes_the_express_rules (RULE_DIRS gains `php`; the Go scan must hold no rules/php) — red: AssertionError: Lists differ: ['rules/go', 'rules/go-ext-chi', 'rules/java', 'rules/php', 'rules/python'] != ['rules/go', 'rules/go-ext-chi', 'rules/java', 'rules/python'], and AssertionError: Lists differ: ['rules/php'] != [] — green: Makefile `GO_RULES = $(filter-out $(JS_RULES) rules/php%,$(wildcard rules/*))`; `.venv/bin/python -m unittest tests.tools.test_regress_javascript.MakefileSelectors` passed
tdd: test_PHP_P13_make_surface_php_gives_the_ids_and_kinds_of_each_source_once_and_every_phar_directory_is_in_the_table, test_PHP_P17_make_surface_php_twice_gives_byte_identical_surfaces (code review: plain `make surface-php` rewrote the committed surface; the Surface class now checks the committed file's mtime and bytes in setUp/tearDown, and P13/P17 build into a scratch `PHP_SURFACE` seeded from the committed bytes, P17 also comparing the build with the committed bytes) — red: AssertionError: Tuples differ: (1794428694039818938, 'd96577c07d9a5403d73ff50520a[34 chars]a44') != (1794428688035145281, 'd96577c07d9a5403d73ff50520a[34 chars]a44') : the committed surface was touched (mtime or bytes) (P13 and P17) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php.Surface` passed
tdd: test_PHP_P12b_a_stub_that_cannot_be_read_is_refused (code review: `(string) file_get_contents(...)` read an unreadable stub as `''`, exit 0; the fixture is the pinned phar with `standard/standard_2.stub` flagged gzip over its stored bytes and re-signed, since php 8.5 read a signed phar's entry with a wrong crc32 in full) — red: AssertionError: 0 != 2 : — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals.test_PHP_P12b_a_stub_that_cannot_be_read_is_refused` passed
tdd: stubs.php PhpStormStubsMap.php read (stop(2, 'cannot read PhpStormStubsMap.php')) — red not observed: the phar's composer autoloader (`vendor/composer/autoload_real.php`, its `files` list) requires PhpStormStubsMap.php before stubs.php reads it, so the same corrupt entry stops php there (exit 255, `launch.py stubs: php exited 255`, exit 1) and no crafted phar reaches the read with the entry unreadable; the fix is kept
tdd: test_PHP_C124_a_merged_row_is_deprecated_from_the_later_of_the_two_and_only_when_both_are (code review: the merged method/property row kept the method's deprecation; P81's fixture stub run, now the shared `fixture_stub_run`, with a class `Foo_q7` and its method and property `bar`) — red: AssertionError: '\nstandard.Foo_q7.bar\tmethod\tphp7.4\tphp8.4\t-\n' not found in '# PHP API surface: … standard.Foo_q7.bar\tmethod\tphp7.4\tphp8.1\t-\n …' (method 8.1, property 8.4; the other three subcases passed) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.StubRowMerges` passed
tdd: test_PHP_P81_a_stub_row_outside_the_name_grammar_or_with_a_returns_that_is_no_surface_id_is_refused, tab subcase (code review: the 12-field row was refused by `releases()`'s unpack even without the field-count check; each subcase now asserts the builder's own message) — red (observed by mutation: `len(f) != 11 or` removed from `read_stubs`, then restored, cmp-checked): AssertionError: '12 fields, not a stub row' not found in 'surface_php: refused: too many values to unpack (expected 11, got 12)\n' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals.test_PHP_P81_a_stub_row_outside_the_name_grammar_or_with_a_returns_that_is_no_surface_id_is_refused` passed
tdd: test_PHP_P12c_a_stub_field_holding_a_tab_is_refused_by_the_tsv_writer (code review: stubs.php's TSV writer refusal had no test; the fixture is the pinned phar with `#[\JetBrains\PhpStorm\Deprecated(since: "8.0\t1")]` put on `standard/standard_2.stub`'s `exec`, since a name cannot carry a control character past PHP's lexer) — red (observed by mutation: `row()`'s `preg_match('/[\x00-\x1f\x7f]/', $f)` made `false && …`, then restored, cmp-checked): AssertionError: 0 != 2 : — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals.test_PHP_P12c_a_stub_field_holding_a_tab_is_refused_by_the_tsv_writer` passed
tdd: test_PHP_P20b_a_turbo_ext_beside_the_real_phar_is_refused_through_a_symlink_or_dotdot_path (adversarial test, Break 1: `refuse_environment` walked the given phar path's parents while `stubs()` runs php on its realpath) — red: AssertionError: 4 != 2 : launch.py stubs: php sha256 0c7203a309fea1767c831051bbbc5c20f7692af6278300b0318457c4faf52b56 is not phar.lock's — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.LauncherRefusals` passed
tdd: test_PHP_P16b_a_table_with_a_source_line_other_than_the_pin_is_refused_even_beside_the_pinned_one (adversarial test, Break 2: `read_table` built a `{path: sha}` dict, so a zeroed `# source` line before the pinned one lost to it; the lines are now compared as a sorted list) — red: AssertionError: 0 != 3 : surface_php: function outside 7.4-8.6: 32 — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_surface_php.SurfaceRefusals.test_PHP_P16b_a_table_with_a_source_line_other_than_the_pin_is_refused_even_beside_the_pinned_one` passed
tdd: test_PHP_P81b_a_member_whose_class_like_is_not_in_the_stubs_is_refused_with_exit_3 (adversarial test, gap: a member row whose class-like is absent from its module's stubs raised KeyError, a traceback and exit 1; it is now refused naming the member) — red: AssertionError: 1 != 3 : Traceback (most recent call last): … KeyError: ('standard', 'noowner_q7') — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_surface_php.SurfaceRefusals.test_PHP_P81b_a_member_whose_class_like_is_not_in_the_stubs_is_refused_with_exit_3` passed

## Deviations

1. P14 is amended by C123. A row's `removed=` is the earlier of its own `@removed` and its extension's `removals.tsv` release: of the xmlrpc, imap, oci8 and pspell rows, 49 have `removed=8.0` and 235 have `removed=8.4`.
2. A method and a property with one name become one `method` row (C124, after java-map C68). This overrides 03's "an id twice → exit 3" for that pair only. There are 3 such rows: `mysqli.mysqli.stat`, `mysqli.mysqli_stmt.num_rows` and `Reflection.ReflectionClassConstant.isFinal`.
3. The realpath half of C125 (2) was moved into this slice, because the adversarial test reproduced the bypass (P20b).
4. Some reds were observed by mutation, because the check was written in an earlier cycle: P4b, P16, P18, P81, and the P81 tab subcase. Each check was disabled for one run, then restored and compared with `cmp`; each tdd line says so. The PhpStormStubsMap.php read refusal in `stubs.php` was never seen red: the phar's autoloader reads that file first.
5. The test seam for P81 and P81b is the declared `--oracle` argument. A stand-in `launch.py` writes the fixture rows, as P74 does with `PHP_ORACLE`. There is no test-only flag.
6. The row's file list names "fixture phars for P10 and P12" under `tests/tools/fixtures/php-map/`. None is committed: the tests build them at run time (`craft_phar`, and an edited copy of the pinned phar). `docs/plans/php-map/04-slices.md` is not in the row's files; this slice changes it only by the C125 amendment and an "e.g." in C123 (C123 and C124 were committed in 5955683).

## Limits and judgement calls

### Limits

1. From security review (Low, accepted as limits):
   - `PHP_LOCK ?=` and `PHP_ORACLE ?=` can be set from the environment, not only from the make command line (C94 sanctions this for tests). Using it requires control of the environment.
   - The sha256 check and the use of php and the phar are separate steps, so a local writer could swap the file in between.
   - The `error_log(…, 1, …)` mail bypass, and the jail's network egress (`fsockopen`, `curl_*`), do not matter for this slice: only pinned phar code runs in the stub jail. C125 (1) closes the mail bypass in slice 3.
2. Noted by the adversarial test, left as is:
   - `vkey` accepts `php08.6`, `php8.6\n` and Arabic-Indic digits, the same leniency as the other `vkey` formats.
   - `standard/./x.stub` passes the phar-name check (only `..` segments are refused).
   - `rules/php%` in `GO_RULES` drops any `rules/php*` directory, which is harmless today.
   - A `<out>.new` that is a directory gives a traceback (exit 1); `--out` stays unchanged.
   - An extra `# Source <path> 000…` line (other case or spacing) beside the correct pinned line is read as an ordinary comment and accepted (exit 0). It cannot change the check, but it could mislead a reader.
3. The php-src 8.6 sources could not be fetched under the network rule, so the tables cite locally hashed sources instead:
   - `constructs.tsv`: the Cellar `zend_language_parser.h` (8.5.12);
   - `streams.tsv`: the pinned php's `stream_get_wrappers()` and `stream_get_transports()`;
   - `removals.tsv`: research-1.md.

   C14's GA re-pin should move all three.
4. `paths.tsv` is a first list of 77 ids, to be reviewed in the files-and-streams slice.
5. Left to slice 3: `launch.py` does not yet remove run directories a killed run left (C78, P85), and does not check the tables' hashes before php starts (C79, P86).
6. `build/lang/php.py` has only the function form. A namespaced function under `$F` is untested; that is slice 2.
7. Slice 3's oracle must spell ids by this slice's case-folding rule, or recall will miss on case.
8. Found by QA, carried to slice 2 (which gives C124's merged row the property form): C124's "carrying both `returns=` and `type=`" is untested. `test_PHP_C124_…` checks only the deprecation and the `method` kind, and none of the three real merged rows has a class `type=` or `returns=`, so `m["type"] = p["type"]` (build/surface_php.py:250) has never run on a value. Slice 2 adds a subcase: class `Bar_q7`, property `bar` typed `Bar_q7` listed first, method returning `Bar_q7`, expecting `returns=standard.Bar_q7;type=standard.Bar_q7`. Also: P81b asserts exit 3 and no traceback, but not its refusal message; slice 2 adds `assertIn("whose class-like is not in", p.stderr)`. Neither test was changed after the witness of record, so the witnessed code is the committed code.
9. The tdd comment in test_surface_php.py's P14 and C123 name `imap_header` and oci8's `OCI_*` classes as removed in 8.0; `oci8.oci_internal_debug` and `ociinternaldebug` are too (C123 now reads "e.g.").

### Judgement calls to confirm

1. C123: a row's `removed=` is the earlier of its own `@removed` and its extension's release.
2. C124: a method and a property with one name are one `method` row, deprecated from the later of the two. Slice 2 must give it the property form too, checked on `mysqli.mysqli.stat`.
3. C125: slice 3 adds `-d sendmail_path=/usr/bin/false` and an `error_log` probe to P80, and P39 expects `Core.str_contains`, where the pinned stubs declare it.
4. Case folding: function, class and method names group case-insensitively, as PHP resolves them, and take the spelling of the latest declaration. `dom.DOMNode.lookupNamespaceURI` is one row. Properties and variables are not folded.
5. `Zend OPcache` maps to module `opcache`, because the directory name has a space.
6. 71 directories are kept as in-scope modules, against C97's "72".
7. The backtick operator is `language.backtick`.
8. The `php://` wrapper is listed as its 9 targets only, with no bare `php://` row.
9. Stub artifacts are kept as declared: `Core.iterable` is an interface, with `Core.Traversable` `bases=Core.iterable`. `$php_errormsg` has no `removed=`, because the stubs do not mark it removed.
10. `exit` and `die` exist as `Core.exit`/`Core.die` (`added=8.4`) as well as `language.exit`. C43 excludes the Core pair in the map.

## Reviews

- Direct witness (main agent): run twice in full. The run before the adversarial fixes was green, and the run of record above, after them, is green.
- code-review: VERDICT SHIP (reported as PASS). No BLOCKER or MAJOR finding, and four MINOR findings, all fixed in fix round 1. It accepted the P14 weakening, case folding, the method/property merge (on condition it was recorded as a C-row, now C124, and slice 2 gives the property form), and `Core.str_contains`.
- security round 1: VERDICT PASS. TPH5, TPH12 and TPH13 hold, and the stub jail holds for this slice. The Lows are recorded above: the mail bypass and realpath went to C125, and the `?=` variables and the check-then-use race are limits. No round 2 was needed.
- adversarial round 1: BROKEN. There were two low-severity breaks (the symlink or `..` path past the turbo-ext/vendor check, and a duplicate `# source` path) and one exit-code gap (KeyError, exit 1). All three were fixed test-first in fix round 2.
- adversarial round 2: PASS. Each break was re-attacked with close variants:
  - symlinked phar, parent and grandparent;
  - a `..` path, two-link chains and relative link targets;
  - bad `# source` lines first or last, duplicated, re-spaced or upper-case hex;
  - a property, method or namespaced member with no owner.

  Each was refused, with php never started and `--out` unchanged. One minor gap remains (Limits 2, `# Source`).
- QA (sf-verification): VERDICT VERIFIED. All six checks pass: witness values, P-row tests with independent expected values, C123–C125 against the code, slice-1.md's counts and judgement calls against the surface and tables, changed paths and immutability (re-run: diff=0, status=0), and the invariant line (1 match; the test exists and passes). Non-blocking: gap B and slip F are carried to slice 2 (Limits 8); slips A (witness-1.sh called a scratch script and lacked step (6)), C (run window), D (count qualifier, C123 "e.g.") and E (Deviations 6) are fixed above and in witness-1.sh/.log.
