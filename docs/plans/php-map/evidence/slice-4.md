## What was built

Slice 4 teaches the measurement tools to read the PHP oracle's TSV (slice 3). Every change is gated
on `lang == "php"` or `PHP_EXT = (".php", ".phtml")`; no other language's output moves (P60, P63,
P66, P71 and the immutability check below). The one shared exception is C131's `rc=` line on
a rule-test FAIL, a deviation.

- `tools/recall.py` (C54, C53; P55–P61). The PHP branch has these parts:
  - `forms_for` gives `{call}` for every kind but `property` (`{ref}`, plus `write` for a
    `WRITE_ROLES` role) and `variable` (`{ref}`). There is no hierarchy credit.
  - `COUNTED_PHP` holds C53's 13 categories in order. A foreign category exits 2. Every count is
    in the TOTAL suffix: `; skipped literal N; test-file sites N` comes first, then `; counted …`
    in `COUNTED_PHP`'s order (`tools/recall.py:752-754`; P57).
  - The `#phpstan` line must equal the surface's `# phpstan-stubs:` header, or the run exits 4
    (P56).
  - A site id in no surface exits 3 (P55).
  - `#literal` and `skip_literal` are read for `js or php`, and so is the refusal of an
    `origin: overlay` record without `--overlay`.
  - Miss paths are escaped through `shown()` with `JS_EXT + PHP_EXT`.
  - `lang.php` is imported inside the PHP branch only (H3).
  - `feed.is_test` is loaded from `tools/feed.py` by recall's own path (as `build/` is), never
    from `sys.path`, so the php branch also runs under `python -I` (fix round 2).
  - Sites in files `feed.is_test` flags are dropped, as feed's `test` points are, so test files
    are excluded on both sides (C130, fix round 1). Their number is printed after `skipped
    literal N` as `test-file sites N`. When no site is left (every site in a test file, or none
    at all), the run exits 3 with `0 sites outside test files (N in test files)` and no TOTAL,
    since a TOTAL over 0 sites would report success on zero work.
  - The TSV is read as UTF-8 whatever the locale, with the newline handling unchanged; a line
    that is not UTF-8 exits 2 with `<tsv>:<line>: not UTF-8` (fix round 1). This line is shared
    by every language.
- `tools/feed.py` (C27, C37, C38, C59; P62–P65). Every change is gated on `PHP_EXT`:
  - `is_test` treats a `tests/` or `test/` segment, or a `*Test.php` name, as a test.
  - Anchors: the engine's `[]` gives a `<file>` pseudo-function at line 1, and a class-level
    context gives `K.<type>`.
  - `engine_errors` and `partial_parse` count the engine's errors on PHP files, and are written
    only when non-zero.
  - Names are escaped, and a leading `<` becomes `\u003c`, so a project name cannot forge
    `<file>`.
- `tools/compose.py` (P66): `php` is a map stem for `--by-origin`, and PHP paths are escaped.
- `tools/floor.py --phpcs KEYS --files LIST` (C58; P70, P71). This is a new mode beside the grep
  and span modes, which are unchanged.
  - It reads `phpcs:ignore` sites (own line, plus the next line when the marker stands alone)
    and `phpcs:disable … phpcs:enable` blocks naming a code a key covers.
  - It counts markers naming no listed code apart, and refuses zero sites unless `--allow-empty`
    is given.
  - It exits 2 on a bad keys file, or when `--phpcs` is mixed with a grep or span flag.
  - `@phpcs:` is read as `phpcs:` (fix round 1).
  - It is linear in the markers and codes (fix round 1). Open blocks are indexed by every
    `.`-prefix of each code they name, so an `enable` costs only the entries filed under the
    codes it names, and each entry is closed once. A block's coverage is one bisect into the
    file's sorted point starts, not a walk over its lines. N=20,000 of either shape security
    round 1 named runs under the test's 5 s bound.
  - A code over 8 segments or 256 bytes (C36's bound on a fact name) is counted with the markers
    naming no listed code, one count per such code, and never indexed (fix round 2). Before,
    every `.`-prefix of a code was stored, so one code of L segments cost O(L²): one marker
    whose code had 50,000 segments took 6.17 s and 2.86 GB peak RSS, and takes 0.03 s and 23 MB
    now (`/usr/bin/time -l`). The test bounds time at 5 s and floor.py's peak RSS at 200 MiB.
- `tools/oracle/php/floor-keys.txt`: 65 keys (WPCS, Squiz/Generic, phpcs-security-audit). Each
  has the surface ids it fires on, all of them in `coverage/php-api-surface.txt`. The test that
  checks this is `test_PHP_P70_the_committed_keys_are_well_formed_surface_ids`.
- `build/overlay_php.py` (C26, C36, C89; P49). New. Its neutral helpers (`Refused`, `GLOB`,
  `check_path`, `check_file`, `scope`) are copied from `build/overlay_javascript.py`, which is
  unchanged.
  - A receiver fact gives `$V->$M(...)` or `$V->$N`, through build/lang/php.py's own tails (both
    for an `also=property` row). `$V` is bound by an escaped `metavariable-regex`, so a name like
    `$DB` never enters pattern text.
  - A class fact gives `new $C(...)` with `(?i)^\\?<FQN>$`, plus the last segment when the name
    is qualified.
  - Rules are scoped by `paths:` to the fact's file. Each carries `overlay: true` and
    `overlay_file`, and has a `# tsv-sha256:` header.
  - The D21 skip leaves out `via: [typed]` entries.
  - Forged, unlisted or glob facts, or non-UTF-8 input, exit 2. No rule exits 1.
  - `check_path` refuses every path that is not `str.isprintable()`, as tools/corpus.py does, so
    U+202E and U+2028 are refused there, and every refusal prints a path by `repr` (fix round 1).
  - After rendering, `checked()` refuses a `namespace` pattern element, and a YAML that does not
    reload to its rule count.
- `tools/test-rules.sh` (C131). A rule test's pass is decided in bash, with no pipe and no
  subprocess (`[[ $out == *"All tests passed"* ]]`), not by `echo "$out" | grep -q` under
  `pipefail`. A FAIL also prints the engine's exit code, `      rc=N`, on its own line after the
  unchanged `  FAIL <name>` line. The timeout branch, the `ok`/`FAIL` lines, the counters, the
  untested-rule check and the exit status are unchanged. Its test is
  `tests/tools/test_regress_java.py: RuleTests.test_C131_…`. It uses a stub engine through
  `OPENGREP_BIN` on a temporary repo, as T39 does, and a `PATH` `grep` that exits 2 on `-q`.
- `Makefile`: `PHP_TEST_MODULES` gains `test_overlay_php`, and `PHP_SHARED_TESTS` gains
  `test_recall test_feed test_floor` (C117).
- Tests: `tests/tools/test_recall.py` (class `Php`), `test_feed.py` (`Php`, plus P66 in
  `Compose`), `test_floor.py` (`Phpcs`) and the new `test_overlay_php.py`.

### End-to-end smoke (not the witness of record)

I ran this once by hand on 2026-11-17, against FreshRSS's slice-3 TSV
(`scan-results/php-map/oracle/freshrss/oracle.tsv`).
- The map was a throwaway 10-entry one in `scan-results/php-map/smoke4/`, built by
  `generate.build`. It was not committed.
- The engine scanned the TSV's 641 files with the always-flags and `--timeout 0`. feed gave
  `engine_errors 9`, `partial_parse 9`: nine files of type `PartialParsing`.

Results:
- **Map alone:** recall 88.5% (185/209), precision 100.0% (224 points, 0 over-match). The
  suffix reads `skipped literal 26; test-file sites 453`, `overrides-builtin=206`, and 0 for
  every other category. All 24 misses are `Core.Exception.getMessage` on receivers whose type
  is not written in view (the overlay's case).
- **Overlay:** the builder wrote 78 rules from 143 facts in 0.10 s. Scanned with the map,
  +overlay recall is 100.0% (209/209), and precision is 72.3% (95 over-matches); see Limits 1
  and 2.
- Before C130 (the first run, same scans): map alone 81.1% (185/228), +overlay 91.7% (209/228),
  `skipped literal 45`; every map-alone `file_get_contents` and `include` miss was in `tests/`.
- Fix round 1 re-ran only recall, on the same records and TSV
  (`scan-results/php-map/smoke4/recall-map-r1.txt`, `recall-ov-r1.txt`).

## Witness of record

`bash docs/plans/php-map/evidence/witness-4.sh scan-results/php-map/w4`, run by the main agent, detached, 2026-11-17 20:17:38 to 23:49:24 CET, after fix round 2 and C131. Another session's `make e2e` (a different project) was running on the machine at the start.

- (1) `make php-test` exit=0, 20:17:38–20:28:45 (load 6.82 / 8.38 / 9.94 at the start). `Ran 92 tests`, `OK (skipped=1)` and `Ran 208 tests`, `OK (skipped=2)`: 2 `OK` lines. The no-skip grep printed 0, and the R loop (P49, P55–P66, P70, P71) printed nothing.
- The immutability check printed diff=0 and status=0.
- (4) Both invariant greps with N=4 printed 1. No name is KEEP.
- (2) `make check` exit=0, 20:28:45–23:06:25, real 9,460.26 s. `Ran 813 tests in 6012.263s`, `OK (skipped=115)`, `--- passed=336 failed=0 no-fixture=0 ---`. Load average after: 6.91 / 9.08 / 8.55.
- (3) `regress-snapshot.sh` exit=0, 23:06:25–23:47:43. `diff evidence/regress-before.txt` against it printed nothing (diff=0). Load average after: 14.01 / 18.83 / 19.15.
- The immutability check after `make check` printed diff=0 and status=0.

Earlier witness runs, not of record:
- Run 1 (2026-11-17 10:43) was stopped by the main agent after code review's FIX FIRST and security round 1; run 2's first start (13:10) was stopped after security round 2. Their logs were removed.
- Run 2 (13:29–17:24, after fix round 2, before C131): every step passed except `make check` (exit 2, `--- passed=335 failed=1 ---`). The one FAIL was `java/poi-sink  generated/poi-sink/04.java`, whose captured output read `117/117: ✓ All tests passed`. The main agent re-ran that pair three times alone with the harness's own command: rc 0, 53 characters (55 bytes), the pass check matched each time (116–180 s). The user decided Q51 (C131). After the three runs, `make check` was re-run alone on the old harness (about 17:33–20:14). The main agent stopped it at about 20:13 to apply C131, but its log shows it had reached its end: `Ran 812 tests`, `OK (skipped=115)`, `--- passed=336 failed=0 no-fixture=0 ---`, real 9,633.48 s. So the old harness passed a full run once the load was lower, as C131's load-flake reading predicts; the cause stays unproven. Logs: `scan-results/php-map/w4-run2/` (`w4-check2-aborted.log` is that complete run).

Logs of record are under `scan-results/php-map/w4/` (`witness-4.log`, `w4-short.txt`, `w4-check.log`, `w4-regress.txt`, `php-test.txt`, `php-regress-now.txt`), uncommitted.

## Invariants

- invariant: php-only-output — existing check: tests/tools/test_recall.py: test_PHP_P60_php_overlay_records_need_the_overlay_and_go_is_unchanged
- invariant: no-namespace-pattern — existing check: tests/tools/test_overlay_php.py: test_PHP_P49_one_rule_per_file_entry_and_label_with_its_scope_and_escaped_names

## Limits

1. **An overlay receiver fact selects all of a class's members, overrides included.** On
   FreshRSS, `$this->pdo` is a `Minz_Pdo`, which extends `PDO` and overrides `prepare`, `query`
   and `exec`.
   - The oracle counts those calls `overrides-builtin`, not as sites. Its receiver fact still
     names `PDO.PDO`, because other members used on `$this->pdo` are declared at `PDO`.
   - The overlay gives every PDO entry a rule on that receiver. In the smoke run, 91 of the 95
     over-matches are `PDO.PDO.prepare` (57), `exec` (22) and `query` (12).
   - The `#count overrides-builtin` row names no id or receiver, so the overlay cannot leave
     these calls out. A fix belongs to the oracle's fact, for example by naming the members
     a project class overrides, or to C26's contract. It is not made here.
2. **Facts are per file and by name**, as for JavaScript (Known limits JavaScript (a)).
   - In `app/Models/Entry.php`, `$e` is `Core.Error` in one `catch` and `Core.Exception` in
     another. The fact lists both, so `Core.Exception.getMessage` matches the `Error` catch:
     smoke over-matches at lines 1010, 1021 and 1050.
   - A `$this->x` fact is also file-wide, across every class in the file.
3. **Test files are not measured (C130).** FreshRSS keeps its tests (C114): 453 of its 8,410
   TSV sites lie in 37 of the 47 files `is_test` flags, and recall now leaves them out on both sides,
   printed as `test-file sites 453`. Cacti excludes `tests/`, and has 0. Labels used only in
   test code are therefore not measured on FreshRSS.
   - A corpus can move production code under a `tests/` or `test/` directory (`src/tests/`)
     or name a file `*Test.php`; its sites then leave the recall base on both sides
     (security round 2). The number is visible as `test-file sites N`, and every language's
     recall works this way (feed's `test` flag).
4. **Receiver forms the overlay does not match.** The pattern is the generator's
   `$V->$M(...)` with `$V` bound by a whole-text regex. A probe at slice start (build/lang/php.py
   tails, engine 1.30.0) found three forms it does not match: a receiver written with blanks
   (`$this -> db`), a multi-line chain, and a nullsafe `?->` call.
5. **floor.py `--phpcs` details.**
   - Code matching is case-sensitive, while the `phpcs:` word is not.
   - A code over 8 segments or 256 bytes is never a site, even beneath a key. Real PHPCS codes
     have at most 4 segments (security round 2).
   - `@phpcs:ignore` and the other `@phpcs:` spellings are read as markers, the choice over
     counting them apart: a marker a reviewer wrote that way names its codes like any other,
     and counting it only in `no listed code` would hide the site it marks. Whether PHPCS
     itself honours the `@` form, and after which comment openers, was not checked against
     PHPCS or its documentation.
   - Only `.php` and `.phtml` files are read, so a `.inc` file in `--files` is skipped (C59's
     `PHP_EXT`).
   - The key list is read from research-2 §3 and is not re-fetched. Neither corpus has a marker
     (C20), so its content is unmeasured: the floor is 0/0.
6. **The grep mode's last-line `IndexError`.** The grep mode raises an IndexError on a
   stand-alone marker on a file's last line. This is pre-existing, and not changed (P71 does not
   exercise it).
7. **The cause of the one false FAIL (C131) is not proven.** The fix removes the pipe in which a
   failed `echo` or `grep` (a signal, or a resource limit under load average 21–28) could turn a
   pass into a FAIL. Nothing shows which of those happened, and three runs alone passed. A
   FAIL now prints its `rc=`, so a recurrence can be read.
8. **Reds seen by mutation only, or not at all.** `tdd-slice-4.md` says which:
   - P61's lazy-import half was seen red by mutation only.
   - P70's bad-keys test was seen red by mutation only, as were nine of P49's forged-fact
     subtests.
   - P71 was never seen red.
   - Fix round 1: [an unknown kind] and [a fact twice] were seen red by mutation; before, the
     first could not fail (its `$this->db` name was refused by the class grammar whatever the
     kind). The U+0085 path case passed before and after (the old control-character check).

## Deviations

- **`floor.py --phpcs` refuses `--label`**, as it refuses the grep flags, because the phpcs mode
  prints its own `phpcs-reviewed` lines. C58 names the mode's flags but not `--label`.
- **The P49 test fixture.**
  - The test was written to expect `$DB → Core.Exception`. During green it became
    `$DB → PDO.PDO` and a separate `$e → Core.Exception`.
  - The reason: the upper-case receiver is the TPH6 case, and it must make a rule that matches.
  - The class-regex alternation's expected order follows the builder's sorted output,
    `(?:Conn|\\?App\\Db\\Conn)`.
- **Fix round test names.** The C130 test is `test_PHP_C130_…`, the TSV-encoding test
  `test_PHP_R1S3_…` (security round 1, Minor 3) and the `python -I` test `test_PHP_R2S2_…`
  (security round 2's note): none is a P row, so none is in R. The fix round 2 code bound is
  `test_PHP_P70_a_code_over_8_segments_or_256_bytes_names_no_listed_code`, a P70 row.
- **recall.py's TSV reading changed for every language (fix round 1).** The open is shared, so
  a Go, Python, Java or JavaScript TSV that is not UTF-8 now exits 2 with `file:line` instead of
  a traceback; nothing else changes, and their tests pass unchanged. The file is read with
  `errors="surrogateescape"` and each non-ASCII line re-encoded, so the refusal names the
  exact line (a decode error from the buffered reader names a byte offset in a chunk, not a
  line).
- **`tools/test-rules.sh` is changed in slice 4 (C131),** although it is not among slice 4's
  listed files. In the coordinator's `make check` witness, `java/poi-sink
  generated/poi-sink/04.java` was marked FAIL while the engine had printed `117/117: ✓ All
  tests passed` (rc 0, 53 characters or 55 bytes, load average 21–28), and three runs alone passed. The old check
  piped the output into `grep -q` under `pipefail`, so a failed `echo` or `grep` could turn a
  pass into a FAIL. The user decided to fix it here (Q51, C131) rather than leave a harness
  that can fail the witness on a pass. The change is in the shared harness, so it applies to
  every language's rule tests. The pass and fail decisions are unchanged; a FAIL gains its
  `rc=` line.
- **No `tests/tools/test_compose.py`.** It does not exist; the compose tests live in
  `test_feed.py` (`Compose`), where P66 is.

## Judgement calls to confirm

1. **Overlay over-match on overridden members (Limits 1): a question for the oracle or C26
   before slice 5 reports +overlay precision.** Should the oracle's receiver fact leave out a
   class whose members used on that receiver are all overridden by the project, or name the
   overridden members so the overlay can skip them; or should C26 accept the over-match and
   report it? Code review agrees it is a limit of the approved contract, not a code defect. On
   FreshRSS the smoke run's +overlay precision is 72.3%, against 100.0% for the map alone.
2. **The C130 refusal.** A PHP TSV with no site outside test files exits 3, with no TOTAL,
   rather than printing `TOTAL oracle sites 0`.
3. **`not-in-surface` follows the JavaScript model.** A `#count not-in-surface` row is a count in
   the suffix, while a site row whose id is in no surface exits 3 (P55, P57).
4. **`$this->…` receiver facts are accepted** as receivers (C36's grammar allows `$this` at the
   head only). They are file-scoped (Limits 2).
5. **The D21 typed-only skip.** An entry whose `via` is exactly `[typed]` gets no overlay rule.
6. **Name escaping.** feed escapes a leading `<` on every PHP name it did not make itself, so an
   engine-reported `<file>` also prints as `\u003cfile>`.
7. **The phpcs block end.**
   - A `phpcs:disable` block ends when every covered code it names has been re-enabled, by a
     bare `enable` or an `enable` naming the code or a `.`-prefix of it. Otherwise it runs to
     EOF.
   - A `phpcs:ignore` marker covers the next line only when it stands alone after `//`, `#`
     (not `#[`), `/*` or `*`.
8. **The key list.**
   - It has 65 keys. Codes on built-ins that are no security point are left out (C20).
   - The pre-3.0.0 WPCS prefix `file_system_read_` is kept beside `file_system_operations_`.
9. **The rc check in test-rules.sh (code review, C131 re-check, optional).** The engine can print
   `All tests passed` and exit non-zero, when a rule file fails to load, a fix test fails or
   `--strict` errors. The old and new pass checks both count that as `ok`. No rule under `rules/`
   has a `fix:`, and the script passes no `--strict`. Adding `&& [ "$rc" -eq 0 ]` is left as a
   follow-up, to be measured on a full `make check`.

## tdd lines

The 32 lines of `tdd-slice-4.md`, in order, are copied here.

tdd: test_PHP_P55_a_php_site_whose_id_is_in_no_surface_exits_3 — red: AssertionError: 2 != 0 : error: …/oracle.tsv:1: malformed oracle line (the `#phpstan` line, before any php branch) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P56_the_phpstan_line_binds_the_oracle_to_the_surface — red: AssertionError: 0 != 4 : (each of none, two, phar differs, stubs differ, a space) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P57_every_php_count_is_in_the_total_suffix_in_order_and_foreign_ones_exit_2 — red: AssertionError: 2 != 0 : error: …/oracle.tsv:6: malformed oracle line (`#count stream-wider` on PHP, before COUNTED_PHP) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P58_forms_per_php_kind_and_role — red: AssertionError: Items in the first set but not the second: 'call' (the Python cascade's {ref, call} for a superglobal, each of source, sink, config, propagator) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P59_an_include_whose_operand_the_oracle_marks_literal_is_left_out — red: AssertionError: 2 != 0 : error: …/oracle.tsv:6: malformed oracle line (`#literal` read on JavaScript only) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P60_php_overlay_records_need_the_overlay_and_go_is_unchanged — red: AssertionError: 0 != 2 : (with and without --map-only; the Go half passed before and after) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P61_php_miss_paths_are_escaped_and_lang_php_is_imported_lazily — red: AssertionError: '      miss  a\\u202e.php:10' not found in [… '      miss  a\u202e.php:10', '      miss  t', '.phtml:11', …] (the import half was already lazy from the P58 cycle, so its red was seen by mutation only: a module-level `from lang.php import WRITE_ROLES` gave AssertionError: Tuples differ: (1, '') != (0, 'ok\n')) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P62_php_test_files_are_flagged_by_a_tests_segment_or_a_Test_name — red: AssertionError: {'tests/x.php': False, 'test/a/x.php': False, 'src/FooTes[188 chars]True} != {'tests/x.php': True, 'test/a/x.php': True, 'src/FooTest.[185 chars]alse} (`.php` fell to the Go rule: testdata/ only) — green: `.venv/bin/python -m unittest -v tests.tools.test_feed.Php` passed
tdd: test_PHP_P63_php_anchors_file_type_and_enclosing_function_and_pip_stays — red: AssertionError: Lists differ: [('index.php', None, None, 'package', False), ('view.pht[143 chars]lse)] != [('index.php', '<file>', 1, 'file', False), ('view.phtml[145 chars]lse)] (and ('K.php', 'K', 3, 'class') for K.<type>; the closure and pip halves passed before and after) — green: `.venv/bin/python -m unittest -v tests.tools.test_feed.Php` passed
tdd: test_PHP_P64_engine_errors_on_php_files_are_counted_and_absent_at_zero — red: AssertionError: Tuples differ: (None, None) != (1, 1) : {'total': 1, 'unlabelled': 1, 'emitted': 1} — green: `.venv/bin/python -m unittest -v tests.tools.test_feed.Php` passed
tdd: test_PHP_P65_php_names_are_escaped_and_an_engine_name_never_forges_an_anchor — red: AssertionError: Lists differ: ['a\u202eb', '<script>', '<file>', '<K\u2028.[317 chars]le>'] != ['a\\u202eb', '\\u003cscript>', '\\u003cfile>[244 chars]le>'] — green: `.venv/bin/python -m unittest -v tests.tools.test_feed.Php` passed
tdd: test_PHP_P66_compose_names_php_origins_and_escapes_php_paths — red: AssertionError: Tuples differ: (0, 'by-origin mixed 0\nby-origin other 2\nby-origin total 2\n') != (0, 'by-origin php 2\nby-origin mixed 0\nby-origin other[20 chars]2\n') — green: `.venv/bin/python -m unittest -v tests.tools.test_feed.Compose` passed
tdd: test_PHP_P70_phpcs_ignore_lines_and_disable_blocks_with_their_counts — red: AssertionError: Tuples differ: (2, '') != (0, 'phpcs-reviewed ignore lines covered: [96 chars]4\n') (argparse refused the unknown --phpcs) — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed
tdd: test_PHP_P70_no_site_is_refused_unless_allow_empty — red: AssertionError: 2 != 1 : (argparse refused the unknown --phpcs) — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed
tdd: test_PHP_P70_a_bad_keys_file_and_mixed_modes_exit_2 — red not observed before the change: argparse already exited 2 with nothing on stdout on every case, so the test passed before and after. Seen red by mutation only: with the keys reader's line check disabled, AssertionError: 1 != 2 : [no tab] and AssertionError: 0 != 2 : phpcs-reviewed ignore lines covered: 2/4 (50%) [no id] — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed
tdd: test_PHP_P70_the_committed_keys_are_well_formed_surface_ids — red: FileNotFoundError: [Errno 2] No such file or directory: '…/tools/oracle/php/floor-keys.txt' — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed
tdd: test_PHP_P71_the_go_python_grep_and_java_floors_print_as_before — red not observed: the row pins existing behaviour (GoDefaults, Python, T30's expected outputs re-run beside the PHP corpus), so it passed before and after the --phpcs change; its first run failed only on a grep-mode leg the test then dropped (the grep mode's IndexError on a stand-alone marker on a file's last line, repo-view-floor item 7, pre-existing and left as it is) — green: `.venv/bin/python -m unittest -v tests.tools.test_floor` passed
tdd: test_PHP_P49_one_rule_per_file_entry_and_label_with_its_scope_and_escaped_names — red: AssertionError: 2 != 0 : …/Python: can't open file '…/build/overlay_php.py': [Errno 2] No such file or directory — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_P49_the_overlay_reloads_in_the_engine_and_marks_exactly_the_ruleid_lines — red: AssertionError: 2 != 0 : …/Python: can't open file '…/build/overlay_php.py' (the builder absent) — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_P49_forged_unlisted_and_glob_facts_are_refused_and_no_fact_is_empty — red: AssertionError: '#file' not found in "…can't open file '…/build/overlay_php.py'…" [a fact whose file has no #file line], and the same for [a glob character in the path], [not UTF-8] and [no fact] (2 != 1); the eleven forged-fact subtests passed before the builder existed, since python exits 2 on a missing script; nine of them were seen red by mutation only (with the name and id checks removed from read_facts: FAIL [a name that is no receiver chain], [a pattern in the name], [a static receiver], [a non-ASCII name], [nine segments], [an id in no surface], [a member id for a receiver], [a class fact naming a method], [a class fact that is no class name]); [an unknown kind] and [a fact twice] were not seen red — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_P49_the_builder_refuses_a_namespace_pattern_and_a_rule_count_that_does_not_reload — red: ModuleNotFoundError: No module named 'overlay_php' — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_C130_sites_in_php_test_files_are_left_out_as_their_points_are — red: AssertionError: 0 != 3 : api                                          role       oracle  found  recall  extra  fnval (the all-test-file TSV gave exit 0 and a TOTAL of `oracle sites 1, found 0`) — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P49_forged_unlisted_and_glob_facts_are_refused_and_no_fact_is_empty [an unknown kind], fix round 1 — red (by mutation: `or cols[1] not in ("receiver", "class")` removed from read_facts): AssertionError: 0 != 2 : (the subtest now names `Minz_Pdo`, valid for the class grammar, and expects `<receiver|class>` in the refusal; its earlier `$this->db` was refused by the class grammar whatever the kind) — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_P49_forged_unlisted_and_glob_facts_are_refused_and_no_fact_is_empty [a fact twice], fix round 1 — red (by mutation: the duplicate check in read_facts made `if False:`): AssertionError: 0 != 2 : (now expects `a second receiver fact`; every other forged-fact subtest also names its refusal text) — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_P49_forged_unlisted_and_glob_facts_are_refused_and_no_fact_is_empty [a format or separator character in the path], fix round 1 — red: AssertionError: 'src/a\\u202e.php' not found in "error: src/a\u202e.php: not a regular file under …/corpus by real path (TJS29: …" (and the same for U+2028, U+2029, U+200B: refused only later by check_file, the path printed raw; the U+0085 case passed before and after, under the old control-character check) — green: `.venv/bin/python -m unittest -v tests.tools.test_overlay_php` passed
tdd: test_PHP_P70_an_enable_costs_only_the_codes_it_names — red: AssertionError: over 5 s [N blocks, N enables of another code] and AssertionError: over 5 s [one block of N codes, N enables of one each] (N=20,000) — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed (after indexing open blocks by code prefix, the first subtest still ran over 5 s: phpcs_floor's per-line walk of each block was a second O(N·M) cost, replaced by a bisect into the file's sorted point starts; that run's second subtest read `1/1 (100%)` because setUp's points on a.php fell inside its block, a test defect fixed by clearing the records in each subtest)
tdd: test_PHP_P70_an_at_sign_before_phpcs_is_the_same_marker — red: AssertionError: Tuples differ: (1, '') != (0, 'phpcs-reviewed ignore lines covered: [98 chars]1\n') : error: no phpcs marker naming a listed code in …/files — nothing measured — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed
tdd: test_PHP_R1S3_a_tsv_that_is_not_utf8_exits_2_at_its_line — red: AssertionError: 1 != 2 : Traceback (most recent call last): … UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 181: invalid start byte [php], and byte 0xe9 in position 40 [go] — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_PHP_P70_an_enable_costs_only_the_codes_it_names [one code of 50,000 segments], fix round 2 — red: AssertionError: over 5 s (the same file outside the test: 6.17 s real, 2,862,104,576 bytes maximum resident set size by `/usr/bin/time -l`) — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed (the same file: 0.03 s, 22,757,376 bytes; the subtest also bounds floor.py's peak RSS at 200 MiB through a wrapper's RUSAGE_CHILDREN, a bound the earlier subtests now carry too)
tdd: test_PHP_P70_a_code_over_8_segments_or_256_bytes_names_no_listed_code — red: AssertionError: Tuples differ: (0, '[32 chars]red: 5/5 (100%)\nphpcs-reviewed disable blocks[71 chars]0\n') != (0, '[32 chars]red: 3/3 (100%)\nphpcs-reviewed disable blocks[71 chars]3\n') — green: `.venv/bin/python -m unittest -v tests.tools.test_floor.Phpcs` passed
tdd: test_PHP_R2S2_the_php_branch_runs_under_python_isolated — red: AssertionError: 1 != 0 : Traceback (most recent call last): … ModuleNotFoundError: No module named 'feed' — green: `.venv/bin/python -m unittest -v tests.tools.test_recall.Php` passed
tdd: test_C131_a_pass_is_decided_in_bash_and_a_fail_prints_the_engines_exit_code — red: AssertionError: 1 != 0 :   FAIL go/poi-sink  poi-sink.go [a pass] (a stub engine printing `1/1: ✓ All tests passed` with rc 0, and a PATH `grep` that exits 2 on `-q`), and AssertionError: Lists differ: ['  F[22 chars]ink.go', '      0/1: 1 unit tests did not pass:'] != ['  F[22 chars]ink.go', '      rc=1', '      0/1: 1 unit tests did not pass:'] [a failure] — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_java.RuleTests` passed

## Reviews

- **code-review.**
  - Round 1: FIX FIRST. 2 Major: PHP test-file sites counted as misses while their points were dropped (decided by the user as C130, Q50); the "unknown kind" overlay subtest unable to fail. 2 Minor: `@phpcs:` markers dropped uncounted; the escape text in this file.
  - Re-check after fix round 1: SHIP. It compared the old and new phpcs block logic on 20,000 random files (0 differences) and checked C130 on both TSVs (FreshRSS `test-file sites 453`, Cacti 0).
  - Re-check after fix round 2: SHIP, and it confirmed security round 2's Minor closed: the deep-code shape at L=50,000 took 0.00 s and 17 MiB; coverage unchanged under the bound; a planted `feed.py` is never loaded.
  - Re-check of C131: SHIP, with one optional, pre-existing Minor (judgement call 9). It ran the new test against the old script: red on both C131 subtests.
- **security** (TPH6–TPH8; bounded to two rounds).
  - Round 1: FAIL on 3 Minor: `floor.py --phpcs` O(N·M) on `enable` lines (N=8,000 took 25.1 s); `check_path` letting U+202E and U+2028 through; recall's TSV opened with the locale's encoding. Overlay rule injection, output escaping and the TSV read were closed. All three were fixed in fix round 1.
  - Round 2: FAIL on 1 Minor: the new prefix index was O(L²) in one code's length (L=16,000: 295 MB). Fixed in fix round 2, and confirmed closed by code review, since both security rounds were used. It also found C130 lets a corpus hide production code under a `tests` segment or a `*Test.php` name, visible as `test-file sites N` (Limits 3), and recall's `python -I` failure, fixed in fix round 2.
- **qa (sf-verification).** Round 1: NOT VERIFIED, only on claims in this file: the TOTAL order written backwards, "53 bytes" (53 characters, 55 bytes), the complete second `make check` not named, and "the 47 files" (37 hold the sites). The code, every done-when item, the sampled P-rows (P49 with its engine reload and C89 case, P56, P57, P60, P61, P63-P66, P70, P71), C130, C131, H1-H5, COUNTED_PHP, the floor keys and all 32 tdd lines held. Re-check after the corrections: VERIFIED.
