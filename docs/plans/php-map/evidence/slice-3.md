## Oracle runs (P47: witness step (1), `/usr/bin/time -l`)

From the witness of record (`evidence/witness-3.sh`, 2026-11-16 19:59, after fix round 8). Engineering's first run read 29.41 s / 387,612,672 and 62.44 s / 634,322,944; each fix round's re-run is in its section.

- oracle: freshrss 22.23 s, 387940352 max RSS
- oracle: cacti-nodeps 67.01 s, 634486784 max RSS
- disable_functions: unchanged

## What was built

- `tools/oracle/php/launch.py oracle` runs the pinned PHPStan phar under the pinned PHP with C73's launch line, as amended by C79, C92, C94 and C125 (1) (`sendmail_path=/usr/bin/false`). It reads PHPStan's JSON by structure (C75), writes the TSV through one writer, and refuses, before php starts, the cases below.
  - A polluted environment, a `composer.json`/`vendor`/`autoload.php` near the phar, the turbo extension, or a wrong phar, binary or table (P34, P86). Every sha256 is compared before any php starts.
  - A neon-unsafe, non-normal, case- or NFC-colliding or non-UTF-8 `--files` entry (P35, P43, P85).
  - A scan directory that is linked, outside the corpus root or its own `.php-deps/<corpus>`, or not its own realpath (P85).
  - A `:` in any `open_basedir` path (P85).
- The extension (`bootstrap.php`, `src/Oracle.php`, `SiteRule.php`, `Syntax.php`, `Tsv.php`) runs from a copy under `<run>/ext/` (C73 (1)).
  - Membership is by the declaration's stub file under the phar's exact prefix (C76, P83). A global unqualified call to a stub-map function is the built-in's site whatever the corpus declares (C88, fix round 2).
  - Ids are spelled from the declaration, and a project subclass takes the declaring class's ids (P40).
  - Trait bodies give rows at the trait's own file and line, as the union over their users (fix rounds 1–2).
  - Stream sites follow C128 (direct operands only); everything else wider is counted.
  - Only lines carrying the run's nonce reach stderr (fix round 1).
- `run_dir`: a stale run directory is removed, the run is named by realpath (P85), and `tools/limit.py --parent-watch` (new, opt-in) ends php when an outer limit or Ctrl-C ends the launcher (P45, fix rounds 1–2).
- `tools/corpus.py`: `php` corpora list `.php`/`.phtml` only (P67), and names the neon emitter refuses are counted, from launch.py's shared `NEON_UNSAFE` (P68). `corpus.yaml` adds `freshrss` (6af8ebcb…) and `cacti` (42a8591b…), pinned and verified (P69).
- Makefile: `PHP_SCAN_DIRS_freshrss` (C114), `php-measure` (C113), `PHP_TEST_MODULES`, `PHP_SHARED_TESTS`.
- Tests: `tests/tools/test_oracle_php.py` (new), `tests/tools/test_corpus.py` (`PhpCorpus`, `PhpCorpusPins`), and `tests/tools/test_limit.py` (one test). Fixtures: `tests/tools/fixtures/php-oracle/` (new; 52 files, the canary corpus, the probes and `streams-flow/`'s 242 measured stream shapes).

## Witness of record

`bash docs/plans/php-map/evidence/witness-3.sh scan-results/php-map/w3`, run by the main agent, detached, 2026-11-16 19:59:28 to 23:23:35 CET, after fix round 8. Another user's `make check-bytes-builder` was running on the machine at the start.

- (1) Load average at the start: 9.32 / 14.82 / 14.26.
  - `tools/fetch-corpus.sh freshrss cacti` exit=0 (freshrss verified at 6af8ebcbff9f10ec8fc7573879aa6151bc68ac56, cacti at 42a8591b78c588f9060c7f6a36e1101341665d65). Both `files` steps exit=0, and both oracle runs exit=0. Each TSV's first line matched the `#phpstan` binding line (1 and 1).

    | corpus | real | max RSS | files | TSV lines |
    |---|---|---|---|---|
    | freshrss | 22.23 s | 387,940,352 | 641 | 9,505 |
    | cacti (no deps) | 67.01 s | 634,486,784 | 459 | 22,327 |

  - FreshRSS: 0 `#count error-file` lines and 4 scan directories. slice-3.md's two greps printed 2 and 1.
  - The TSVs are byte-identical to fix rounds 2–8's: 8,410 and 20,833 sites, 5 stream sites each, all direct literals, and 0 `stream-wider`, `error-file` or `internal-error` rows.
- (2) `make php-test` exit=0, 20:00:58–20:05:25. It printed 2 `OK` lines. The no-skip grep printed 0, and the R loop (P34 … P87, 22 rows) printed nothing. `make php-measure ROWS="P46b P69"` exit=0, and its loop printed nothing. It ended at 20:06:51.
- The immutability check printed diff=0 and status=0.
- (4) The five invariant greps with N=3 printed 1 each. No name is KEEP.
- (3) `make check` exit=0, 20:06:51–22:42:55, real 9,364.01 s. `Ran 785 tests in 5483.039s`, `OK (skipped=115)`, `--- passed=336 failed=0 no-fixture=0 ---`. Load average after: 17.21 / 13.15 / 12.34.
- The regress diff: `regress-snapshot.sh` exit=0, 22:42:55–23:23:35. `diff evidence/regress-before.txt` against it printed nothing (diff=0), although `tools/limit.py` changed (`--parent-watch`, opt-in). Load average after: 13.33 / 20.03 / 20.19.
- The immutability check after `make check` printed diff=0 and status=0.

Logs are under `scan-results/php-map/w3/` (`witness-3.log`, `w3-short.txt`, `w3-check.log`, `w3-regress.txt`, `php-test.txt`, `php-measure.txt`, `time-*.txt`), uncommitted.

## Invariants

- invariant: no-corpus-code-runs — existing check: tests/tools/test_oracle_php.py: test_PHP_P48_no_canary_of_the_canary_corpus_runs
- invariant: file-set — existing check: tests/tools/test_oracle_php.py: test_PHP_P46_the_binding_line_leads_and_the_files_without_file_are_the_hand_chosen_pair
- invariant: file-from-analysis — existing check: tests/tools/test_oracle_php.py: test_PHP_P45_a_parse_error_counts_error_file_and_gives_no_file_line
- invariant: stub-by-prefix — existing check: tests/tools/test_oracle_php.py: test_PHP_P83_only_a_stub_file_under_the_pinned_phars_exact_prefix_is_a_stub
- invariant: one-site-rule — existing check: tests/tools/test_oracle_php.py: test_PHP_P87_the_oracle_gives_a_site_exactly_on_the_ruleid_lines_of_P22_and_P23

## Limits

- **Backed-enum `->value` and `jsonSerialize()` count as overrides-builtin.** A project class's
  member that an interface or base of the stub surface declares is counted, not a site. Measured on
  the fix-round-1 witness TSVs by reading the source line of each `#count overrides-builtin` row:
  freshrss 66 of 269 rows sit on a line holding `->value`, none on `jsonSerialize(`; cacti 2 of 4
  on `->value` and 2 on `jsonSerialize(`. The line text is a proxy: a row is not proven to be the
  `->value` on that line. Re-measured on the witness-of-record TSVs, after fix round 2's dedupe:
  freshrss 4 of 206 rows on a `->value` line, 0 on `jsonSerialize(`; cacti 2 and 2 of 4.
- **A file whose analysis threw keeps its `#file`.** An exception in a file's analysis arrives in
  the top-level JSON `errors` (measured in slice 3), so that file keeps the `#file` the extension
  wrote at its FileNode. This departs from C86's formula, where every file without `#file` is a
  parse error or an internal error. It is acceptable only because `#count internal-error` fails
  regress (C75 (2)). P46b checks `len(without) == len(parse) + internal-error`, and
  `without == parse` when there is no internal error. Both corpora have no internal error.
- **A class declared inside a method gives `#count internal-error - 0`** (adversarial round 7;
  reproduced in one isolated run in fix round 8, not followed further). The input, one file:
  `class SB { const IN = 'php://input'; public function declareInner() { if
  (!class_exists('SBInner')) { class SBInner { const IN = 'php://input'; public function f() {
  return file_get_contents(self::IN); } } } return new SBInner(); } }`, over 16 lines. The run
  exits 0 with the `internal-error` row, `#file` and the `class_exists` site, and no row for the
  `file_get_contents` at line 10, where the engine gives a point. Its cause is not isolated
  further, and the input is not shown to be minimal. It fails closed: `#count internal-error`
  fails regress (C75 (2)). Neither corpus declares a class inside a method (both witness TSVs
  have no `internal-error` row).
- **Calls in unreachable code are missed.** PHPStan does not traverse the statements after a
  terminating one, so no rule sees their calls. A temporary SiteRule change sent each
  `UnreachableStatementNode`'s call nodes (function, method, static, `new`) to the nonce-prefixed
  stderr, then was reverted (its TSV was identical to the witness). freshrss: 1 unreachable block
  (`app/Models/Feed.php:1331`) holding 0 calls. cacti: 0 blocks.
- **A trait body is analysed only in a using class's context.** PHPStan analyses it once per
  using class, and only when the trait's file is analysed. It skips a method the class overrides:
  a fixture class overriding the trait's only method gave no row for it. The rows take the trait's
  own file and line, from every user's analysis, and `assemble` keeps each once (fix round 2;
  round 1 kept the first user's only, so the rows depended on file order). A trait that no
  analysed class uses gives no row, nor does a method that every user overrides. A text scan of the
  listed files finds 2 traits on freshrss, both used, and 0 on cacti. Inside a trait, `self::C`
  resolves to the trait's own constant (fix round 3; measured, `members.php` TT), and a top-level
  `const` is counted wider: `Syntax::operands` marks no `const` fetch inside a trait. The engine's
  behaviour on a top-level `const` there is not measured. Neither corpus has a stream operand of
  that shape: `stream-wider` is 0 on both.
- **A trait method every using class overrides gets no rows** (code review, fix round 2).
  PHPStan analyses the body only in a user's context, and skips it in a user that overrides it.
- **Stream sites are direct operands only (C128, amending C62).** A stream site is a literal,
  heredoc or nowdoc, a top-level `const` of the file, a `self::` constant of the enclosing class,
  trait or enum holding a literal, or `.` of these. Every use of a local variable is
  `#count stream-wider`, in every shape, straight-line code included. So is a ternary, even of
  literals (H, DT).
  - **What a top-level `const` may hold (fix round 6).** Its value is a literal, `.` of literals,
    or another such `const` (`const B = A . 'input';`, chains to depth 16). The `const` is a
    statement at the top level or directly in a namespace block, and the file declares its short
    name once. The use is written unqualified, in the declaring namespace or through
    `use const` with no alias, and is on a later line than the declaration's end. Anything else
    is counted: a use before the declaration (LATE2, LATE3: no engine point), a fully qualified
    use (`\N1\X`, `\GF`: no point), an alias (Y, Z: no point), a name declared in two
    namespaces (GE: no point). `define()` and a `const` inside a block are not constants here;
    neither was measured. Also counted, each with an engine point (fix round 7, `doc.php`): a
    `const` naming another in its own statement (`const MA = 'php://input', MB = MA;`: MB; MA
    itself is a site), and a `const` over two lines used on its end line (ML2; ML used on the
    next line is a site).
  - **`self::` inside a closure (fix round 7).** The engine reads no `self::C` inside a `function
    () {}` or `static function () {}` closure in a method, an arrow function nested in a closure
    included; it does inside an arrow function, `static fn` and an arrow in an arrow, and a
    top-level `const` inside a closure (`k.php`). Nor inside a named function declared in a
    method (fix round 8, `k.php` SA: `sainner`, an arrow fn in one, and one in a closure), which PHP
    gives no class scope. So a `self::` fetch with a closure or a named function between it and
    its nearest class-like is counted. An anonymous class is its own class-like: its method's
    `self::C` is a site even inside an outer closure (point), and a closure inside its method
    is counted (no point).
  - **Indented heredoc and nowdoc (fix round 7).** php-parser strips the closing marker's
    indentation from the body; the engine gives both a point (`doc.php` HI, NI), so they stay
    sites.
  - **A file PHPStan cannot parse (fix round 7).** Braced and unbraced namespaces mixed in one file
    (`mixed.php`) are a parse error to PHPStan (`#count error-file`) and parse in the engine, which
    gives both uses a point: 2 gaps, no row.
  - **The engine reads source text (fix round 6).** It decodes no escape: `"php:\x2f/input"` and
    `"php://\151nput"` are not `php://input` to it, while `"php://input\0"` is (prefix). So a
    string holding a backslash contributes its source text between the quotes (a heredoc's body),
    and a site needs `Oracle::stream` of the operand's text to be the url PHPStan decodes; else the
    use is counted. `"php://\151nput"` gets the engine's `php://` point (another rule), counted.
  - **Conservative, with an engine point (counted, not a site).** Measured in `late.php` and
    `ns.php`: `self::W` where `W = 'php://' . 'input'` (selfConstant takes a single literal); a
    `const` used on its declaration's own line (SL; the rule is by line); and the global fallback
    `GF`, used unqualified from namespace D5 where only the global namespace declares it (the
    use resolves to `D5\GF`).
  - **Two files declaring one name.** Each file reads its own declaration: `dup-a.php`'s `DUP`
    (`'php://input'`) is a site with an engine point, and `dup-b.php`'s (`'not'`) gives no point
    and no row.
  - **Measured cost.** `tests/tools/fixtures/php-oracle/streams-flow/` keeps 242 shapes in nine
    files (`flow.php`, `members.php`; fix round 6's `late.php`, `ns.php`, `dup-a.php`,
    `dup-b.php`; fix round 7's `k.php`, `doc.php`, `mixed.php`), each measured on the pinned
    engine first. 151 get an engine point and 91 none.
    - Sites: 37 of the 151.
    - Counted `stream-wider`: 106. Of these, 98 are engine points through a local; 2 are the
      direct ternaries; 6 are the direct operands above (`self::W`, SL, GF, `\151nput`, MB, ML2).
    - Gaps: 8 more points with no row and no count. 6 go through a local, where PHPStan gives the
      operand no single value: AH (`extract()`), BF (`static`), G4 (a jump back over
      unreachable code), and V1–V3 (`$$x = …`, `${'u'} = …`, a reference alias written). 2 are
      `mixed.php`'s, a file PHPStan cannot parse.
    - The 91 shapes with no point never get a site.
  - The older fixtures move with it: `tests/php/forms/streams.php:22` and
    `streams-g1/g1.php:32` and `:38` are engine points through a local, now counted.
  - Neither corpus has a stream through a local or a `stream-wider` row, so the corpus cost is 0.
  - **History.** Fix rounds 1–4 followed the engine's propagation through locals: a reaching-write
    index (round 1), a measured flow model (round 2), a conservative whitelist (round 3), then a
    structural gate in front of it (round 4). Each round's adversarial pass found false sites past
    it. C128 supersedes all four; the index, `Syntax::flow`, `gate` and their helpers are deleted.
  - **Superseded with them.** Adversarial round 4 raised two Minors: the gate's per-body cost, and
    the built-ins that write a by-reference argument (`preg_match($re, $s, $u)`,
    `str_replace(…, $u)`, `mb_parse_str`, `sscanf`) as gaps. Neither applies under C128: no local is
    a site.
- **`self::C` is a site only as a direct operand.** This was measured in fix round 3: the engine
  propagates `self::C` alone or in `.` (`members.php` K1, K4), but not through a local (K2, K3).
  C62's text counted "a local variable assigned one"; C128 now drops locals altogether. Nor is it
  a site inside a closure or a named function in its class-like (fix rounds 7–8; C128 Limits).
- **A run where every file fails to parse gives no TSV.** It exits 1 with "the extension wrote no
  TSV". This was found when a fixture function named `fN` lexed as `fn`.
- **First-class callables and callable strings give neither a site nor a count.** `exec(...)` and
  `array_map('exec', $a)` give no `standard.exec` site and no `dynamic-callee` count. Measured on a
  scratch file in fix round 2: its rows were `standard.array_map` at line 4 and `standard.exec` at
  the direct call only. The fix-round-2 review found that the engine gives no point either (not
  re-run here). It is a gap shared with the map, not a disagreement.
- **Case-variant paths.** `--files` refuses two entries that differ only by case, and any entry that
  is not a normal path (exit 2, before php). On a case-insensitive file system such a pair is one
  file analysed twice. `corpus.py files` does not refuse case twins itself, so a corpus holding one
  fails the oracle closed. The two listings have 0 non-normal paths and 0 case twins (freshrss
  641 paths, cacti 459; checked with `normpath` and `casefold` over `corpus.py files`). Fix round
  3 also refuses two spellings of one name under different Unicode normalisations (NFC `é.php` and
  NFD `é.php`), which APFS opens as one file. Both listings are ASCII only. The refusal fails
  closed: on a case-sensitive file system it would also refuse a corpus that really holds
  both `A.php` and `a.php` (code review, fix round 2).
- **A `#count` row is one per (category, file, line), not one per use** (code review, fix round
  2). `assemble` deduplicates the extension's counts by full key, so slice 4 must read a count as
  a line.
- **Engine observations, not oracle defects** (found while measuring; not followed up):
  - `echo B'x';` (an uppercase binary-string prefix) silently stops every later echo point in that
    file.
  - `<?= $a, 'b' ?>` gives an engine parse error.
  - FreshRSS `app/install.php` is `PartialParsing` in the engine.
- **Doc slip, not edited:** 03-program-design.md:155 gives the site line as
  `<id>\t<file>\t<line>\t<form>`; the oracle writes `id form file line` (as the tests and
  `extension_rows` read it). Noted here only; 03 is not edited by a slice.

## Fix round 1

- **Traits (Blocker).** SiteRule takes a trait body's rows from the trait's own file
  (`$scope->getTraitReflection()->getFileName()`) and emits them once, for the first using class
  (`Oracle::ownsTrait`). On PHPStan's `InTraitNode` it sets the write marks on the trait node about
  to be traversed (`Syntax::marks`). Without that, they are set only at the trait file's FileNode,
  which can come after a using file; there `formatOutput = true` was `ref`, not `write`. PHPStan
  itself skips a trait whose file is not analysed (`TraitUseHandler`'s `isAnalysedFile`). A guard
  added for that survived its mutant and was removed. Witness re-run (step (1), `/usr/bin/time -l`):
  - freshrss 35.95 s and 391,954,432 max RSS; cacti 68.01 s and 656,211,968.
  - freshrss sites 8,464 → 8,383 (−81). 108 rows left Category.php, Feed.php and Tag.php (27 each),
    UserConfiguration.php (19) and Entry.php (8). 27 rows arrived at FilterActionsTrait.php (19)
    and AttributesTrait.php (8). Facts (143), files (641), literals (104) and overrides-builtin
    (269) are unchanged.
  - `standard.array_splice call` is now at `app/Models/FilterActionsTrait.php:75`.
  - cacti is unchanged (20,828 sites; it declares no trait).
- **engineConstant's variables (Major).** A variable is accepted only when its reaching write in
  its function, the last before the use, assigns an engine-constant form. A `.=` of one reaches
  back to the write before it. Any other write is wider: a parameter not reassigned, `&`, an index,
  a list, foreach, static, global, catch, `++`, or a by-reference closure use. The engine was
  measured before the rule was fixed. It gives a point for `$u .= 'input'` and for a parameter
  reassigned a literal (it is flow-sensitive), and none through `$u = self::URL`, `$u = IN` after
  `define()`, or a by-reference closure use. g1.php holds the four new cases, checked by both
  halves of P42. `static $u = 'php://input'` gets an engine point but no oracle row: PHPStan types
  the static as mixed. That predates this round and is outside P42's wider/site pair.
- **P46b (Major).** The launcher refuses (exit 2, no TSV) when PHPStan reports a parse error for a
  file with a `#file`. P46b asserts `without == parse` with no internal error, and
  `len(without) == len(parse) + internal-error`. A mutant dropping `#file` for `index.php` files
  fails both subtests.
- **Nested timeout (Major).** `tools/limit.py --parent-watch` (opt-in; other callers unchanged): the
  child's group is killed when limit.py's parent dies, then it exits 129. The launcher starts its
  inner limit.py with it, in its own session. An outer limit.py's SIGKILL of the launcher's group
  then reaches the launcher only, and the orphaned inner one ends php. It kills before it prints,
  since its stderr's reader is gone. Tested end to end (P45: outer 6 s over a sleeping probe; the
  php PIDs are gone) and in `tests/tools/test_limit.py` (6 existing tests unchanged).
- **Minors.**
  - P87 checks every id of each fixture's forms map: 8 superglobals, 2 echo/print.
  - check() compares every sha256 before php first runs.
  - `<out>.tmp` is removed on a write error (`publish`), and an OSError exits 1, not 4.
  - A `:` in the root, a scan directory, the phar or the run path is refused (exit 2), for stubs
    too.
  - corpus.py reads the launcher's `NEON_UNSAFE` (one set; `\` added to P68).
  - Only stderr lines carrying run.json's per-run nonce are forwarded.
  - A scan directory not under the corpus root or `<repo>/.php-deps/<corpus>` is refused.
  - The mid-file `unittest.main()` is at the end.
  - Mutation reds for P39 (by name), P42 G1, P85 (realpath) and P86 (clean run) are in
    tdd-slice-3.md.

## Fix round 2

- **Polyfilled built-ins (Major, C88).** `Oracle::functionPlace` decides by the function map
  first: a name PHPStan's function map holds is the built-in's site, even when a project file
  declares a polyfill (`if (!function_exists(…))`). A name it does not hold, or one it marks
  removed (`each`), is the project's. PHPStan treats a path holding "polyfill" apart, so the round-1
  fixture (`polyfill.php`) hid the defect. The new fixture `builtin-shadow/` has no such name (the
  test asserts it) and runs the polyfill before and after the use, in both file orders.
- **Stream flow (Major).** `Syntax::flow` replaces round 1's reaching-write index with the engine's
  propagation (superseded by C128; Limits, History). `SiteRule::engineConstant`
  reads the marks it sets. P42 runs both halves over `streams-flow/flow.php`. Eleven mutants of the
  walk are killed (tdd-slice-3.md).
- **Trait order (Minor).** Every using class's analysis gives the trait body's rows (the
  `ownsTrait` gate is gone). `assemble` deduplicates sites, `#literal` and the extension's `#count`
  rows by their full key. PHPStan's own `rule-error` and `internal-error` counts keep their
  multiplicity. The dedupe also removed 63 repeated `#count overrides-builtin` rows on freshrss.
  They came from one use counted once per type of a union receiver.
  `lib/Minz/ExtensionManager.php:34` and `:35` read `->value` on a `Minz_HookType`, an enum with 32
  cases (32 rows each). `app/Models/BooleanSearch.php:574` gave 2. The distinct rows are 206
  before and after; the round-1 Limits' 269 counts the repeats.
- **`--files` (Minor).** A listing that is not UTF-8 is refused cleanly (exit 2, no traceback). So
  are an entry that is not a normal path (`./a.php`, `sub//b.php`) and two entries that differ only
  by case.
- **Ctrl-C (Minor).** `oracle()` and `stubs()` run the inner limit.py through `bounded()`. On any
  exception, KeyboardInterrupt included, it gets SIGTERM, on which it kills php's group, and is
  waited for. Before, `subprocess.run` SIGKILLed it and php outlived the launcher (P45's new test:
  SIGINT during a sleeping probe, then the php PIDs are checked).
- **Scan directories (Security, Low).** Each `--scan-dirs` entry must be its own realpath. The
  link walk and the containment test run on it, and it is what `open_basedir` gets.
  `<realpath root>/../deps` had passed: `normpath` collapsed the `..`, and the raw line matched the
  root's prefix.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line and FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 20.56 s and 389,709,824 max RSS; cacti 62.16 s and 639,221,760.
  - freshrss sites 8,383 → 8,410 (+27): `mbstring.mb_strcut` +18 and `standard.syslog` +9, polyfilled
    at `lib/lib_rss.php:5` and `:14`. Rows 9,541 → 9,505, after the 63 repeated counts.
  - cacti sites 20,828 → 20,833 (+5): `posix.posix_kill` at `lib/poller.php:556`, `:3147`, `:3201`,
    `:3228` and `script_server.php:204`, polyfilled at `lib/functions.php:8553`.
  - Each of the 32 new rows was checked to be on a line calling the function, and none is on a
    polyfill's `function` line. The stream-flow change moved no row on either corpus.

## Fix round 3

- **Stream flow, conservative by construction (Major).** `Syntax::flow` is a whitelist. Each
  statement and expression form it knows was measured on the engine, or cannot write a local or
  move control (`SAFE`, `READ_ONLY`). Anything else is opaque. This round's measured changes:
  - `self::C` counts only as a direct operand (superseded by C128; Limits, History).
  - `exit` and `die` are calls.
  - `match` joins the entry when it has no default arm. As an assignment's value, it propagates
    with a default arm and constant bodies.
  - A `default` covers a switch only when it is the last case.
  - Forward gotos carry their state to the label; a label that a later goto targets starts with
    nothing constant.
  - Property hooks are walked, and `self::` resolves in traits and enums.
  - A chained assignment (`$v = $u = 'php://input'`) propagates.
  - A write through a variable variable makes nothing constant.

  The fixtures hold 145 shapes: 94 engine points (82 sites, 6 counted wider, 6 gaps) and 51 with
  none (never a site). Each adversarial input of the round-2 review is one of them.
- **Unicode normalisation (Minor).** `--files` refuses two entries equal after
  `unicodedata.normalize("NFC", …).casefold()`.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line, FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 32.64 s and 389,660,672 max RSS; cacti 100.25 s and 638,205,952.
  - Both TSVs are identical to fix round 2's (freshrss 9,505 rows and 8,410 sites; cacti 22,327
    rows and 20,833 sites; `diff` of the sorted TSVs: 0 lines).
  - Each corpus has 5 stream sites, every one a direct literal operand, and 0 `stream-wider`.

## Fix round 4

- **A change of approach.** The router flagged a QA-to-engineering loop (failed ×3): fix rounds 2
  and 3 each chased the engine shape by shape, and adversarial round 3 found two more families of
  false stream sites. Both have no engine point; the oracle gave a site.
  - (a) A loop or a backward label inside a `try`, with the use in the `catch` (TA1–TA8). A
    loop-head or label reset was never recorded for the catch.
  - (b) A closure that captures `$u` by value and writes it (CB1–CB4). The engine kills the outer
    variable.

  Instead of a ninth form, a structural gate (`Syntax::gate()`; superseded by C128; Limits,
  History) now stands in front of the measured model. It deliberately trades measured engine points
  for counted misses: 30 of round 3's 94. This follows the user's direction that a false site is worse than a counted miss.
- **Tests.** P42 holds 170 shapes: the round-3 inputs of both families, plus one shape per gate
  condition in which the model alone would give a site. Each gate condition has its mutant
  (tdd-slice-3.md). The engine half of P42 is unchanged.
- **Doc fix.** The round-3 tdd line called the variable-variable kill unobservable. It is observable
  as a counted miss (`${'w'} = $x`, QW), and the line is reworded.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line, FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 21.84 s and 389,611,520 max RSS; cacti 62.33 s and 639,057,920.
  - Both TSVs are byte-identical to fix round 3's (`cmp`): freshrss 9,505 rows and 8,410 sites,
    cacti 22,327 rows and 20,833 sites. Each has 5 stream sites, all direct literal operands, and
    0 `stream-wider`.

## Fix round 5

- **C128 (user-approved, committed in 04-slices.md, amends C62).** Adversarial round 4 found another
  false site past the gate. The pattern is an assignment on the right of `&&`, `||` or `and` in an
  `if`, `elseif` or ternary condition: `if ($c && ($u = 'php://input')) { return
  file_get_contents($u); }` has no engine point (R1–R6 here), while the statement form `$c && ($u =
  …);` does (R7). The router had already flagged the QA-to-engineering loop. The user chose to drop
  locals: a stream site is a direct operand only, and every local is counted.
- **Code.** `Syntax::flow`, `gate` and every helper only they used are deleted. `Syntax::constant`
  is now a syntactic check, and `Syntax::operands` marks the top-level `const` and `self::`
  fetches. The write marks and the trait handling are unchanged.
- **Tests.** P42's engine half is unchanged. Its oracle half asserts the C128 split: 12 sites, all
  direct operands, and no site on any line whose operand reads a variable. The record is 187
  measured shapes (Limits, which since counts fix rounds 6–8's shapes too). Two older stream tests now expect their local lines counted, not sites.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line, FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 35.82 s and 387,399,680 max RSS; cacti 109.14 s and 634,617,856.
  - Both TSVs are byte-identical to fix round 4's (`cmp`): freshrss 9,505 rows and 8,410 sites,
    cacti 22,327 rows and 20,833 sites. Each has 5 stream sites, all direct literal operands, and
    0 `stream-wider`.

## Fix round 6

Still inside C128. Every input below was measured on the pinned engine first and is in
`tests/tools/fixtures/php-oracle/streams-flow/`, under both halves of P42. P42 now reads all six
files there.
- **A top-level `const` used before its declaration (Major).** `echo file_get_contents(LATE2);
  const LATE2 = 'php://input'; echo file_get_contents(LATE2);` gives an engine point on the second
  use only. The same holds in a function declared above the `const` (LATE3; this fixture declared
  LATE3 twice, corrected and re-measured in fix round 7), but not below it
  (LATE4). `Syntax::$constants` now records each declaration's end line, and a fetch reads it only
  when that line is earlier than the fetch's (`late.php`). A use on the declaration's own line
  (SL) has an engine point but is counted: the rule is by line.
- **One name in two namespace blocks (Major).** `namespace { const GE = 'php://input'; } namespace
  C5 { const GE = 'not'; } namespace D5 { … fopen(GE, 'r') … }` gives no engine point.
  `$constants` is now keyed by fully qualified name, with a count per short name. A fetch reads a
  constant only when all of these hold:
  - it is written unqualified;
  - its short name is declared once in the file;
  - it resolves (PHPStan's `namespacedName`, or `FullyQualified` outside a namespace) to a
    declared name whose last part is the written one.

  Measured in `ns.php`. The n1 control, N1's `X` used unqualified in N1, gives a point and a site.
  These give no point and no site: `\N1\X`; `\GF`; GE from D5 (refused) and from the global
  namespace (f14: no point, refused by the count); the alias `use const N1\X as Y`; and the alias
  Z, whose short name N2 declares (f15: no point, refused by the last part). `use const N1\X`
  with no alias (f12) gives a point and a site. GF, declared only globally and used from D5, has
  an engine point and is counted: it resolves to `D5\GF`.
- **Escapes (Minor).** The engine decodes no escape. `"php:\x2f/input"`, `"php://\151nput"`, a
  `const` and a heredoc holding `\x2f`, and `'php:' . "\x2f/input"` get no `php://input` point.
  `"php://\151nput"` gets the `php://` rule's point instead. `"php://input\0"` and a heredoc
  `php://input\0` get the point, since the engine matches by prefix.
  - `Syntax::constant` now returns the text the engine reads, or null. A string holding a
    backslash contributes its source text between the quotes (its `rawValue`; a heredoc's body).
  - `SiteRule::streamOperand` makes a site only when `Oracle::stream` of that text is the url
    PHPStan decodes. Otherwise the use is counted.
  - I chose to keep `\0` agreeing, since it was cheap: it is a site on both sides. Every `\x2f`
    and `\151` shape is counted or has no point.
- **`self::W` with `W = 'php://' . 'input'` (Minor).** The engine gives a point. It stays
  counted, since `selfConstant` takes a single literal. This is recorded in Limits.
- **Chains (code review Minor).** `const CA1 = 'php://'; const CB1 = CA1 . 'input';` then
  `file_get_contents(CB1)` gives a point and a site, as does `CA1 . 'input'` as an operand. The
  adversarial `CH = CB1 . 'input'` (`php://inputinput`) also gives a point and a site: both sides
  match by prefix. The C128 Limits now say what a top-level `const` may hold.
- **Two files declaring one name.** `dup-a.php` declares `DUP = 'php://input'` and `dup-b.php`
  declares `DUP = 'not'`. Each file reads its own: dup-a's use is a point and a site, and dup-b's
  has neither. dup-b also holds a literal site, because the engine's test runner refuses a file
  with no `ruleid:`.
- **Mutants.** Each change below was made alone, and each makes P42 fail:
  - declared-once dropped (f14);
  - the alias's last-part check dropped (f15);
  - the earlier-line test dropped (LATE2);
  - lookup by short name (GF);
  - no source text (s_ES1, s_ES4, …);
  - `substr` on a heredoc (s_ES7);
  - the url comparison dropped (s_ES1, …).
- **Tally.** 215 shapes, of which 133 get an engine point:
  - 23 sites;
  - 104 counted;
  - 6 gaps;
  - 82 shapes with no point, which never get a site.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line, FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 29.51 s and 387,809,280 max RSS; cacti 59.46 s and 635,043,840.
  - Both TSVs are byte-identical to fix round 5's (`cmp`): freshrss 9,505 rows and 8,410 sites,
    cacti 22,327 rows and 20,833 sites. Each has 5 stream sites and 0 `stream-wider`.

## Fix round 7

Still inside C128. Code review said SHIP with 2 Minors; adversarial round 6 found one false site.
Every input below was measured on the pinned engine first and is in
`tests/tools/fixtures/php-oracle/streams-flow/`, under both halves of P42, which now reads nine
files.
- **`self::` inside a closure (Major, adversarial).** In `class Reader { const IN = 'php://input';
  … }` (`k.php`), `file_get_contents(self::IN)` gets an engine point in a method, an arrow fn, a
  `static fn` and an arrow fn in an arrow fn. It gets none in a `function () {}` closure, a
  `static function () {}`, an `array_map` callback, an arrow fn inside a closure, or a closure
  inside an arrow fn. The oracle gave all of them a site. The proposed rule (the nearest
  function-like node is a Closure) would still give the arrow-in-closure a false site, so the rule
  is any closure between the fetch and its nearest class-like. `Syntax::operands` gives such a
  fetch no text, and it is counted. An anonymous class is its own class-like, and its `self::IN`
  inside an outer closure gets a point (in a method and in a function). A closure in its method
  gets none. A top-level `const` inside a closure or an arrow fn gets a point and stays a site.
- **Indented heredoc and nowdoc (Minor, code review).** `fopen(<<<EOT\n    php://input\n    EOT,
  'r')` and the nowdoc form both get an engine point, so they stay sites (`doc.php` HI, NI). No
  code change.
- **LATE3 (Minor, code review).** `late.php` declared `const LATE3` twice, a slip in fix round 6's
  split of the measured file. The duplicate is removed. Re-measured with one declaration, the use
  in a function above it still gets no engine point and is counted. Fix round 6's text and tdd
  line now say so.
- **Counted, conservative (Limits).** These were measured in `doc.php` and `mixed.php`:
  - `const MA = 'php://input', MB = MA;`: MB gets a point and is counted. The declaration ends
    on the use's line, since the rule is by line. MA is a site.
  - A two-line `const ML2 =` used on its end line gets a point and is counted. ML, used on the
    next line, is a site.
  - A file mixing braced and unbraced namespaces is a parse error to PHPStan (`#count
    error-file`, asserted), while the engine gives both uses a point. These are 2 gaps.
- **Mutants.** Each made P42 fail:
  - the closure exclusion dropped (the 6 closures);
  - the exclusion widened to every function-like node (K1, the methods);
  - closures searched file-wide, not per class-like (the two anonymous classes' `g()`).
- **Tally.** 238 shapes, of which 150 get an engine point:
  - 36 sites;
  - 106 counted;
  - 8 gaps;
  - 88 shapes with no point, which never get a site.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line, FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 37.20 s and 387,923,968 max RSS; cacti 102.75 s and 634,454,016.
  - Both TSVs are byte-identical to fix round 6's (`cmp`): freshrss 9,505 rows and 8,410 sites,
    cacti 22,327 rows and 20,833 sites. Each has 5 stream sites and 0 `stream-wider`.

## Fix round 8

The last round, still inside C128. Code review said SHIP; adversarial round 7 found one Minor.
- **`self::` in a named function declared in a method (Minor, adversarial).** In `class SA { const
  IN = 'php://input'; public function nestedNamed() { function sainner() { return
  file_get_contents(self::IN); } return 1; } }`, the engine gives no point and the oracle gave a
  site. PHP gives such a function no class scope. Measured in `k.php` (SA):
  - `sainner`: no point;
  - an arrow fn inside a named function (`sainner2`): no point;
  - a named function in a closure in a method (`sainner3`): no point, and already counted through
    its closure;
  - a plain method after them: a point and a site.

  `Syntax::operands` now treats a `Stmt\Function_` between the fetch and its class-like like a
  closure, so such a fetch is counted. A nested class-like's methods needed no change, since each
  class-like's own pass decides its fetches, outer first. P42 fails if the `Stmt\Function_` test
  is dropped (sainner, sainner2).
- **A class declared inside a method (Limits, adversarial observation).** One isolated run
  reproduced `#count internal-error - 0`, with no row for the use the engine points at. The input
  and its outcome are in Limits. It was not followed further and fails closed.
- **Docs (Minor, code review).** The round 2, 3 and 4 citations of deleted Limits entries now read
  "superseded by C128; Limits, History". History says rounds 1–4, since round 1's reaching-write
  index was replaced too, and the code holds none of the four models (grep). In the top-to-bottom
  read, three passages were updated:
  - the `self::C` Limits entry now names closures and named functions;
  - the C128 Limits' closure bullet and cost numbers are updated;
  - round 5's 187-shape note now points to Limits for later shapes.

  The header `- oracle:` lines are left for the witness of record.
- **Tally.** 242 shapes, of which 151 get an engine point:
  - 37 sites;
  - 106 counted;
  - 8 gaps;
  - 91 shapes with no point, which never get a site.
- **Witness re-run** (step (1), `/usr/bin/time -l`; header line, FreshRSS's 0 `error-file` and 4
  scan directories as before):
  - freshrss 34.70 s and 387,923,968 max RSS; cacti 112.67 s and 634,388,480.
  - Both TSVs are byte-identical to fix round 7's (`cmp`): freshrss 9,505 rows and 8,410 sites,
    cacti 22,327 rows and 20,833 sites. Each has 5 stream sites and 0 `stream-wider`.

## tdd lines

The 69 lines of `tdd-slice-3.md`, in order, are copied here.

tdd: test_PHP_P34_oracle_refuses_a_polluted_environment_a_composer_json_or_turbo_ext_and_a_wrong_phar — red: AssertionError: 2 != 4 : usage: launch.py [-h] {check,stubs} ... launch.py: error: argument cmd: invalid choice: 'oracle' (choose from 'check', 'stubs') (the five exit-2 cases failed on their message: Regex didn't match: 'turbo-ext beside' not found in "usage: launch.py …") — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed
tdd: test_PHP_P35_the_neon_emitter_refuses_names_neon_would_read_and_writes_no_includes_or_bootstrap — red: AssertionError: 1 != 2 : launch.py oracle: the oracle run is not written yet (each of the six names) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed
tdd: test_PHP_P38_each_site_kind_gives_its_exact_line_spelled_from_the_declaration — red: AssertionError: 1 != 0 : launch.py oracle: php exited 1; the TSV is not written yet — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Sites` passed
tdd: test_PHP_P86_a_table_changed_under_its_header_or_another_surface_binding_is_refused_before_php — red: AssertionError: 0 != 4 : (each of the five tables and the surface) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php` passed
tdd: test_PHP_P86_on_a_clean_run_the_extension_reads_only_its_copies_under_the_run_directory — red not observed: the copies under <run>/ext/ were written in the P38 cycle; its first run failed only on the test's own probe (`file_put_contents(): Argument #1 ($filename) must be of type string, null given`: `-a` runs the probe in a function scope), then on the phar and PHPStan's compiled container in the included-files list, both outside the extension — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Inputs` passed
tdd: test_PHP_P85_a_stale_run_directory_is_removed_the_run_is_named_by_realpath_and_a_linked_scan_dir_refused — red: AssertionError: True is not false : (the stale run directory was kept; the realpath half already held, from the P35 cycle's new_run, so it was not seen red) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed
tdd: test_PHP_P39_membership_is_by_the_declarations_stub_file_not_by_name — red not observed: membership was written in the P38 cycle (Oracle.classPlace, functionPlace); a mutation making functionPlace also require `getFileName() !== null` was equivalent (a built-in's is null) and passed — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Membership` passed
tdd: test_PHP_P39_a_scan_dir_class_at_a_path_naming_a_stub_directory_is_no_stub — red (mutation only: stubDirectory matching `/jetbrains/phpstorm-stubs/<dir>/` anywhere in the path): AssertionError: Lists differ: [('PDO.PDO', 'call', 'use.php', '4'), ('PDO.PDO.query', 'call', 'use.php', '5')] != [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Membership` passed
tdd: test_PHP_P40_a_project_subclass_of_a_stub_class_takes_the_declaring_classs_ids — red (mutation only: member ids from the receiver's class, not the declaring class): AssertionError: Lists differ: [('PD[40 chars].PDO.prepare', 'call', 'minz.php', '8')] != [('PD[40 chars].PDO.commit', 'call', 'minz.php', '18'), ('PDO[80 chars]20')] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Membership` passed
tdd: test_PHP_P87_the_oracle_gives_a_site_exactly_on_the_ruleid_lines_of_P22_and_P23 — red (mutation only: Expr\AssignRef left out of the write set; the write set was written in the P38 cycle): AssertionError: Lists differ: [('superglobals.$_SESSION', '5')] != [] (writes.php) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed
tdd: test_PHP_P41_literal_is_given_exactly_on_the_include_operands_P28_marks_ok — red (mutation only: `dirname` no longer exempt; the leaves were written in the P38 cycle): AssertionError: Lists differ: [('la[69 chars]e', '43'), ('language.include', '49'), ('langu[397 chars]21')] != [('la[69 chars]e', '35'), ('language.include', '43'), ('langu[542 chars]21')] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed
tdd: test_PHP_P42_streams_are_sites_in_the_engines_constant_forms_and_wider_otherwise — red: AssertionError: Lists differ: [('st[331 chars]', '16'), ('stream.php://input', 'call', 'stre[706 chars]44')] != [('st[331 chars]', '11'), ('stream.php://input', 'call', 'stre[812 chars]44')] (PHPStan hands `U` over as `\U`; the written form is the `originalName` attribute) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed
tdd: test_PHP_P42_a_class_constant_chain_is_stream_wider_and_the_engine_gives_no_point — red not observed: the oracle half passed on first run (engineConstant was written in the P38 cycle); the engine half first failed on the fixture (`No unit tests found`: a file of only `ok:` lines), fixed with a `ruleid:` control line — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed
tdd: test_PHP_P44_a_fact_name_passes_the_predicate_or_is_counted_fact_name_skipped — red (mutation only: at most 9 segments; the predicate was written in the P38 cycle): AssertionError: Lists differ: ['$DB[28 chars]>p->p->p->p->p->pdo', '$n->p->p->p->p->p->p->pdo', '$this->db'] != ['$DB[28 chars]>p->p->p->p->pdo', '$this->db'] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Facts` passed
tdd: test_PHP_P82_a_non_file_error_naming_a_listed_file_counts_internal_error_and_leaves_file_state — red (mutation only: JSON `errors` entries not counted; the reader was written in the P38 cycle): AssertionError: Lists differ: [] != [('-', '0')] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P82_a_files_key_outside_the_list_is_refused — red (mutation only: the listed-key check removed): AssertionError: 4 != 2 : launch.py oracle: KeyError — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P82_a_parse_message_holding_a_tsv_line_writes_no_line — red not observed: no message text is read anywhere, and no mutation short of writing message text would fail it — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P82_text_before_the_json_is_refused_with_no_tsv — red (mutation only: JSON read from the first `{`): AssertionError: 0 != 1 : — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P45_a_run_over_its_seconds_leaves_no_tsv_and_no_tmp — red (mutation only: limit.py's 124 taken as a PHPStan exit): AssertionError: 'over --seconds' not found in "launch.py oracle: PHPStan's stdout is not exactly one JSON document; no TSV\n" — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P45_a_parse_error_counts_error_file_and_gives_no_file_line — red (mutation only: the launcher's error-file rows removed): AssertionError: Lists differ: [] != [('bad.php', '1')] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P45_an_internal_error_is_counted — red (mutation only: JSON `errors` entries not counted): AssertionError: Lists differ: [] != [('-', '0')] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P46_the_binding_line_leads_and_the_files_without_file_are_the_hand_chosen_pair — red (mutation only: the launcher's error-file rows removed): AssertionError: Lists differ: [] != [('broken1.php', '1'), ('sub/broken2.phtml', '1')] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P43_a_listed_file_whose_name_holds_a_tab_is_refused_before_php — red not observed: read_files refuses it since the P35 cycle, and a mutation removing that check survives, since the neon emitter refuses the same path before php starts — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Writer` passed
tdd: test_PHP_P43_a_fact_name_holding_a_newline_is_counted_fact_name_skipped — red: AssertionError: 2 != 0 : oracle: a field holds a tab, CR, LF or control character (a class fact named "A\n": PCRE's `$` matched before the final newline; fixed with the `D` modifier) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Writer` passed
tdd: test_PHP_P43_a_site_path_outside_the_root_or_a_field_with_a_tab_is_refused_with_no_tsv — red (mutation only: the launcher's path check removed; written in the P38 cycle): AssertionError: 0 != 2 : (case='outside') — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Writer` passed
tdd: test_PHP_P83_only_a_stub_file_under_the_pinned_phars_exact_prefix_is_a_stub — red (mutation only: `..` allowed to pop `vendor`; the normaliser was written in the P38 cycle): AssertionError: {'oth[57 chars]r': 'PDO', 'no-stub-suffix': '-', 'prefix-sibl[72 chars]PDO'} != {'oth[57 chars]r': '-', 'no-stub-suffix': '-', 'prefix-siblin[70 chars]PDO'} — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.StubPrefix` passed
tdd: test_PHP_P48_no_canary_of_the_canary_corpus_runs — red (mutation only: PHPStan started with the corpus root as its working directory; the run directory's cwd/ was written in the P35 cycle): AssertionError: Lists differ: ['include/vendor/autoload.php.ran'] != [] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.NoCorpusCode` passed
tdd: test_PHP_P37_the_oracle_is_one_php_process_with_no_tcp_socket_and_no_ffi_or_dl — red (mutation only: `proc_open` left out of disable_functions; the jail line was written in the P35 cycle): AssertionError: 2 != 1 — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Jail` passed
tdd: test_PHP_P36_a_probe_cannot_read_etc_hosts_or_a_file_beside_the_corpus_root — red (mutation only: open_basedir widened by /etc and the root's parent; the jail was written in the P35 cycle): AssertionError: ['hosts', 'fail', 'fail', 'unseen'] not found in [['ext', '…/ext'], ['hosts', 'read', 'open', 'seen'], ['sibling', 'read', 'open', 'seen']] — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Jail` passed
tdd: test_PHP_P80_a_probe_cannot_write_beside_the_launcher_or_escape_natively — red (mutation only: `sendmail_path=/usr/bin/false` left off the launch line; the probe then does not call error_log): AssertionError: {'wri[159 chars], 'error_log-mail': ['not-called', '/usr/sbin/sendmail -t -i']} != {'wri[159 chars], 'error_log-mail': ['fail']} — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Jail` passed
tdd: test_PHP_P67_php_corpus_lists_php_and_phtml_only — red: AssertionError: 2 != 0 : error: …/corpus.yaml: corpus demo: field langs: ['php'] must be a non-empty list drawn from go, python, java, javascript — green: `.venv/bin/python -m unittest -v tests.tools.test_corpus.PhpCorpus` passed
tdd: test_PHP_P68_names_the_neon_emitter_refuses_are_counted_for_php_only — red: AssertionError: 2 != 0 : error: …/corpus.yaml: corpus demo: field langs: ['php'] must be a non-empty list drawn from go, python, java, javascript (lang='php') — green: `.venv/bin/python -m unittest -v tests.tools.test_corpus.PhpCorpus` passed
tdd: test_PHP_P69_freshrss_and_cacti_pinned_verified_and_their_file_counts_measured — red: KeyError: 'freshrss' (PHP_MEASURE=1) — green: `PHP_MEASURE=1 .venv/bin/python -m unittest -v tests.tools.test_corpus.PhpCorpusPins` passed
tdd: test_PHP_P46b_on_both_corpora_the_files_without_file_are_phpstans_parse_errors_and_counts — red not observed: both corpora give 0 parse-error keys and 0 non-file errors, so the property holds with nothing to compare (the fixture half, P46, carries the mutation); its first `make php-measure` run exited 1 only because the test's own stderr line split `... ok` — green: `make php-measure ROWS="P46b P69"` passed
tdd: test_PHP_P82_an_extension_tsv_that_is_not_utf8_is_refused_with_no_tsv — red: AssertionError: 1 != 2 : Traceback (most recent call last): — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P34_oracle_refuses_a_polluted_environment_a_composer_json_or_turbo_ext_and_a_wrong_phar — red (fix round 1, item 6: "no php started" asserted for the wrong-phar case too): AssertionError: Lists differ: ['-n -r echo PHP_VERSION;', '-n -m'] != [] — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed
tdd: test_PHP_P45_a_tsv_that_cannot_be_written_leaves_no_tmp_and_does_not_exit_4 — red (fix round 1, item 7): AssertionError: 4 != 1 : launch.py oracle: IsADirectoryError — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P85_a_colon_in_an_open_basedir_path_is_refused_before_php — red (fix round 1, item 8): AssertionError: 0 != 2 : (case='root', 'scan-dir', 'phar'; the first 'run' case was not isolated and is green only after the fix) — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed
tdd: test_PHP_P68_names_the_neon_emitter_refuses_are_counted_for_php_only — red (fix round 1, item 9: `a\b.php` added): AssertionError: Lists differ: ['a\\b.php', 'ok-dash.php', 'ok.php'] != ['ok-dash.php', 'ok.php'] — green: `.venv/bin/python -m unittest -v tests.tools.test_corpus.PhpCorpus` passed
tdd: test_PHP_P43_only_the_extensions_own_messages_reach_stderr — red (fix round 1, item 10): AssertionError: 'forged' unexpectedly found in 'oracle: forged text\n' — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Writer tests.tools.test_oracle_php.Jail` passed (P37 now leaves out check()'s `php -n -r`/`-m`, which comparing the sha256s first moved into its sampling window, and exiting `(php)` entries; see Deviations)
tdd: test_PHP_P38_a_trait_body_use_is_one_row_at_the_traits_own_file_and_line — red (fix round 1, item 1): AssertionError: Lists differ: ['#co[20 chars]ion\ta-user.php\t9', ... (every trait-body row at the using class's file, once per using class); after the file fix, a second red: 'dom.DOMDocument.formatOutput\tref\tt.php\t8' != '...\twrite\tt.php\t8' (Syntax's write marks are set at the trait file's FileNode, after a-user.php's analysis), fixed by marking on PHPStan's InTraitNode — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Traits` passed; mutants killed: the ownsTrait gate removed (rows doubled), the InTraitNode marks removed (`ref` for `write`)
tdd: test_PHP_P38_a_trait_in_a_file_that_is_not_listed_gives_no_row_and_does_not_stop_the_run — green on first run (not a red): PHPStan's TraitUseHandler skips a trait whose file is not analysed (`isAnalysedFile`), so the guard I first added in SiteRule survived its mutant and was removed; the test pins PHPStan's behaviour — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Traits` passed
tdd: test_PHP_P42_a_class_constant_chain_is_stream_wider_and_the_engine_gives_no_point — red (fix round 1, item 2: g1.php gains `$u = self::URL` (18) and `$u = IN` after define() (25)): AssertionError: Lists differ: [... ('stream.php://input', 'call', 'g1.php', '18'), (... '25')] != [(... '12')]; measured on the engine before going on: it gives a point for `$u .= 'input'` and for a parameter reassigned a literal (flow-sensitive), none through `$u = IN`, so g1.php also gains those two as `ruleid:` (32, 38) and `$u = IN; $u .= '/x'` as `ok:` (45); each was red before its rule (Lists differ, missing '32', then '38') — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed, the engine half included; mutants killed: `.=` ending the walk (45 a site), the reaching order reversed (38 lost), `.=` not a write (32 lost)
tdd: test_PHP_P42_a_class_constant_chain_is_stream_wider_and_the_engine_gives_no_point — item 13 mutation red (the G1 oracle half): `self::` constant check replaced by `true ||`: AssertionError: Lists differ: [... '18' ... '8')] != [... '32' ... '38')] — restored and green
tdd: test_PHP_P87_the_oracle_gives_a_site_exactly_on_the_ruleid_lines_of_P22_and_P23 — red by mutation (fix round 1, item 5: the ids are each fixture's forms map's, 8 superglobals or 2 echo/print, not the ids the file annotates): with `unset`'s write marks removed, the new test fails on superglobals-b.php (AssertionError: Lists differ: [... ('superglobals.$_FILES', '24') ...] != [...]); the old restriction, run on the same mutant, did not fail on superglobals-b.php (only on superglobals-c.php and superglobals.php) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed
tdd: test_PHP_P46_a_parse_error_on_a_file_with_file_is_refused_with_no_tsv — red (fix round 1, item 3, the launcher half): AssertionError: 0 != 2 — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P46b_on_both_corpora_the_files_without_file_are_phpstans_parse_errors_and_counts — red by mutation (fix round 1, item 3: `without == parse` with no internal error, `len(without) == len(parse) + internal-error`): the extension writing no #file for files named index.php (35 on freshrss, 72 on cacti, none a parse error) fails both subtests, [freshrss] and [cacti]: AssertionError: Items in the first set but not the second; the old pair passes on any such mutant, since error-file is written for exactly the files without #file — restored; green in `make php-measure ROWS="P46b P69"` (below)
tdd: test_PHP_P45_an_outer_limit_over_the_launcher_leaves_no_php_running — red (fix round 1, item 4; the launcher without --parent-watch and its own session): AssertionError: Lists differ: [91593] != [] (php, reparented to 1, still sleeping in the probe; the test then killed it); with --parent-watch the first green attempt still failed ([95218] != []): the orphaned inner limit.py died printing to the pipe its dead parent read, before killing php, so it now kills first and prints best-effort — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Jail` passed, three runs
tdd: test_parent_watch_ends_the_child_when_the_parent_dies (tests/tools/test_limit.py) — red by mutation, after a first version that passed on any mutant (its parent died before the child started): the watch disabled (`if False:`): AssertionError: '19546\n' != ''; the message printed before the kill: AssertionError: '20104\n' != '' — green: `.venv/bin/python -m unittest -v tests.tools.test_limit` passed (7 tests, the 6 existing unchanged), three runs
tdd: test_PHP_P85_a_colon_in_an_open_basedir_path_is_refused_before_php — stubs cases added (stubs-phar, stubs-run; stubs' open_basedir is the phar and its run): green after refuse_colons was applied to stubs, not run red first (the refusal was added before the cases)
tdd: test_PHP_P85_a_scan_dir_outside_the_root_and_the_corpus_deps_is_refused_before_php — red (fix round 1, item 11): AssertionError: 0 != 2 : (case='sibling', 'other-deps') — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed; the P39 scan-dir fixture's deps moved under its corpus root (membership-deps/corpus/deps), and P39 lists use.php alone
tdd: test_PHP_P39_membership_is_by_the_declarations_stub_file_not_by_name, test_PHP_P39_a_scan_dir_class_at_a_path_naming_a_stub_directory_is_no_stub — red by mutation (item 13: classPlace answers `PDO` by name): AssertionError: Lists differ: [('PDO.PDO', 'call', 'pdo.php', '9'), ...] != [] and [('PDO.PDO', 'call', 'use.php', '4'), ...] != [] — restored and green
tdd: test_PHP_P85_a_stale_run_directory_is_removed_the_run_is_named_by_realpath_and_a_linked_scan_dir_refused — red by mutation (item 13, the realpath half: the run directory made under RUNS as linked): AssertionError: False is not true : .../repo/scan-results/php-map/run/tmpckgw4f0i — restored and green
tdd: test_PHP_P86_on_a_clean_run_the_extension_reads_only_its_copies_under_the_run_directory — red by mutation (item 13): the source tree added to open_basedir: AssertionError: '.../tools/oracle/php' unexpectedly found in '...'; the extension reading constructs.tsv too: AssertionError: Lists differ: ['constructs.tsv', 'modules.tsv', 'run.json', 'surface.txt'] != ['modules.tsv', 'run.json', 'surface.txt'] — restored and green
tdd: test_PHP_P39_a_polyfilled_builtin_is_the_builtins_site_alone_or_beside_any_file_in_either_order — red (fix round 2, item 1): AssertionError: Lists differ: [] != [('Core.str_contains', 'call', 'a.php', '7')] (polyfill.php copied alone as a.php), and [] != [('mbstring.mb_strcut', 'call', 'a_use.php', ...)] for both file orders of builtin-shadow/ (guarded polyfills of mb_strcut, syslog, posix_kill in one file, the calls in another). The first version passed on the bug: PHPStan treats a path holding "polyfill" apart, and the fixture directory was named polyfill-order; it is builtin-shadow/ and the test asserts the word is absent — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Membership` passed; mutant killed: a polyfill of a removed function (`each`) taken as the built-in (AssertionError: [('Core.each', 'call', 'a_use.php', '10'), ...])
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 2, item 2; streams-flow/flow.php, 87 shapes each measured on the pinned engine before the rule moved, ruleid: on its 56 points, ok: on the 31 others): AssertionError: Lists differ: ['11', '15', '47', '59', '186', '230', '24…', '293'] != [] (false sites where the engine has no point: a branch-only or loop-only assignment, a read inside a loop, `IN` in one branch) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed, engine half included; the oracle's sites are the engine's points except the 2 named gaps (extract of a literal array, `static`: PHPStan has no single value, no row). Measuring further corrected the model twice: the engine runs the right side of `&&`/`||`/`and`/`??` unconditionally (a join there gave 5 counted-wider lines where the engine has points), and a closure's by-reference write needs `IN` to be observable. Mutants killed: no loop-head reset (4 false sites), no try reset (1), no break states (2), switch default ignored (1), `return` reaching the join (1 lost), by-value capture dropped (3 lost), interpolation as constant (3 false), ternary not constant (4 lost), by-reference closure write ignored (1), short-circuit joined (4 lost), do-while from the entry state (1)
tdd: test_PHP_P38_a_trait_bodys_rows_are_the_union_over_its_users_whatever_their_files_order — red (fix round 2, item 3; three cases, each in both file orders): AssertionError: 2 != 1 : ('#count\tnot-kept-extension\tt.php\t3', [... twice ...]) (a trait reached through two traits), and Lists differ: [...] != [... 'SPL.ArrayObject.count\tcall\tt.php\t2' ...] (TC's rows depend on which user sorts first). Measured first: PHPStan does not analyse a trait method in a class that overrides it (C alone gives no exec row), so a first-user owner can lose it — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.Traits` passed; the owner gate is gone, every user's analysis gives rows, assemble keeps each once; mutant killed: #count rows kept with multiplicity (3 != 1, and the round-1 trait test)
tdd: test_PHP_P82_phpstans_own_counts_keep_their_multiplicity_while_the_extensions_are_deduplicated — added with the item 3 fix (not red first: it pins the split assemble now makes): mutants killed both ways: every #count deduplicated (internal-error [('-', '0')] != two rows), none deduplicated (overrides-builtin three rows != one) — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.FailClosed` passed
tdd: test_PHP_P85_a_files_entry_that_is_not_normal_collides_by_case_or_is_not_utf8_is_refused_before_php — red (fix round 2, items 4 and 5; four subtests): AssertionError: 0 != 2 (`a.php` with `./a.php`, `sub//b.php` with `sub/b.php`, `a.php` with `A.php`: each one file twice on the case-insensitive file system, analysed), and AssertionError: 1 != 2 : Traceback (a listing that is not UTF-8) — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed; mutants killed: no normpath check (dot and slashes), no case-fold check (case), the UnicodeDecodeError re-raised (utf8)
tdd: test_PHP_P45_ctrl_c_to_the_launcher_leaves_no_php_running — red (fix round 2, item 6; SIGINT to the launcher while a probe holds php in sleep(30)): AssertionError: Lists differ: [86854] != [] (subprocess.run SIGKILLed the inner limit.py, so nothing ended php's group) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -k test_PHP_P45 tests.tools.test_oracle_php` passed (6 tests); oracle() and stubs() now share launch.py's bounded(): Popen, and on any exception SIGTERM (limit.py kills php's group), wait, re-raise; mutants killed: kill() for terminate() ([498] != []), no terminate. stubs()'s Ctrl-C has no test of its own: it is the same call
tdd: test_PHP_P85_a_scan_dir_outside_the_root_and_the_corpus_deps_is_refused_before_php — red (fix round 2, item 7; new subtests dot-dot `<realpath root>/../deps` and dot `<realpath root>/./x`): AssertionError: 0 != 2 for both (normpath collapsed the `..`, so `realpath == normpath` held, and the unnormalised line passed the root's prefix test: a directory beside the root was put in open_basedir) — green: `.venv/bin/python -m unittest -k test_PHP_P85 tests.tools.test_oracle_php` passed (4 tests); read_scan_dirs requires each entry to be its own realpath, walks and tests containment on it, returns it; mutant killed: the realpath check dropped (dot accepted 0 != 2; dot-dot refused by containment with the other message)
tdd: test_PHP_P46b_on_both_corpora_the_files_without_file_are_phpstans_parse_errors_and_counts — red (fix round 2, forced by item 6, not a behaviour change): `make php-measure ROWS="P46b P69"` failed AssertionError: 0 != 1 on both subtests (the test captured PHPStan's JSON by patching launch's subprocess.run, which bounded() no longer calls) — green: the test patches launch_mod.bounded instead; `make php-measure ROWS="P46b P69"` exit 0, 2 tests OK in 90.476 s
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 3, items 1-4; the test now reads streams-flow/flow.php and the new members.php, with `oracle: wider`/`oracle: gap` markers on the line before a ruleid: the oracle cannot meet): AssertionError: Lists differ: ["class K2 { const IN = …", "class K3 { …", 's_E1' … 's_E5', 's_M1', 's_S1', 's_S3'] != [] (false sites: `self::` through a local, exit/die taken as ending a path, a match statement with no default arm, a default that is not the last case) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed, engine half on both files. The walk is conservative by construction: statements and expressions outside the measured set are opaque (nothing they read is constant, nothing after them is). 145 shapes, each measured on the engine first: 94 engine points (82 sites, 6 counted wider, 6 gaps with no PHPStan row) and 51 with none (never a site). Mutants killed: `self::` kept through an assignment (K2), `self::` dropped from a direct `.` (K4), exit as a path end (E1-E5), match with no default not joining the entry (M1), default anywhere covering (S1, S3), an expression throw as a no-op (OT3), opaque keeping the state (OT3), the statement fallback walked (OD1), goto as a no-op (G1), backward labels ignored (G5, G6), labels after the dead check (BB, G1), hooks not walked (H1), trait and enum without a class (TT, EE), match through a local off (M3), without its default (M4), as a direct operand (M5), chained assignment off (NA5). Survives in this round's fixture: the variable-variable kill and the try's '*' record. The kill is observable as a counted miss, not a false site: `${'w'} = $x` leaves PHPStan's `$u` constant and the engine gives a point, but no round-3 shape wrote another name (V1/V2 write `$u` itself, which PHPStan gives no row). Reworded in fix round 4, which adds that shape as QW
tdd: test_PHP_P85_a_files_entry_that_is_not_normal_collides_by_case_or_is_not_utf8_is_refused_before_php — red (fix round 3, item 5; new subtest nfd: one file listed as NFC `é.php` and NFD `é.php`): AssertionError: 0 != 2 (both opened the one file on APFS: analysed twice) — green: `.venv/bin/python -m unittest -v tests.tools.test_oracle_php.LauncherRefusals` passed; the collision check compares `unicodedata.normalize("NFC", rel).casefold()` and still refuses (exit 2); mutant killed: casefold alone (0 != 2)
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 4; the round-3 adversarial inputs added, each measured on the engine first: TA1-TA8, a loop or backward label inside a try with the use in the catch, and CB1-CB4, a closure capturing `$u` by value and writing it, all with no engine point; with the gate off, the round-3 walk): AssertionError: Lists differ: ['function s_CB1($c, $a, $x) {', … 's_TA8' …] != [] (11 false sites; TA4 was already counted) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed, engine half unchanged on both files. Syntax::gate() runs before the measured model: no variable is constant in a body holding a loop, try, goto or label, switch or match, a declare with a body, a variable variable or an extract/compact/parse_str call, and none that a closure or arrow function names or a reference, global or static takes; a closure inherits its enclosing body's gate. 170 shapes: 107 engine points (53 sites, 48 counted wider, 6 gaps) and 63 with none (never a site); the gate turned 30 of round 3's 94 engine-point shapes from sites into counted wider, and 12 new gate shapes (CB5, QF, QL, QR, QG, QS, QV, QW, QC, QP, QM, QD; QT, a declare with no body, stays a site) give each condition a line the model alone would make a site. Mutants killed, one per condition: for (QF), foreach (AO), while (AX, N7, W), do (AL), try (T3, T4, X…), label (QL), switch (AZ, BO, S2, Z), match (BE, M2, M3, QM), variable variable (QV), extract (J), compact (QC), parse_str (QP), closure names (CB1-CB4: engine-ok lines become false sites), arrow names (AE, AG, CB5, D), `=&` (F), by-reference array item (QR), by-reference parameter (QD), global (QG), static (QS), a closure not inheriting the enclosing gate (AE, AQ…). Survive, redundant by construction: goto (every goto has a label in its body, and the label condition catches it), a declare with a body (the statement fallback already makes it opaque), mb_parse_str (no shape); the model's own variable-variable kill now sits behind the gate's
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 5, C128; markers regenerated under C128: every engine point whose operand reads a variable is `oracle: wider`, or `oracle: gap` where PHPStan gives no row; adversarial round 4's condition shapes added, each measured on the engine first: R1-R6 (`if ($c && ($u = …))`, `||`, `and`, elseif, a ternary condition, the use after the if) with no point, R7 (the statement form) and the controls R8-R10 with points; and direct shapes DL, DQ, DC, DH, DN, DTC, DT, all points): AssertionError: Lists differ: ['function s_R1($c, $a, $x) {', … 's_R6' …] != [] (the gated flow model's false sites) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_oracle_php.SiteRuleAgreement` passed, engine half unchanged. Syntax::flow, gate and their helpers are deleted; Syntax::constant accepts a literal (heredoc and nowdoc included), a top-level const of the file, a `self::` constant of the enclosing class, trait or enum, and `.` of these, and nothing else. P42 also asserts that no site's operand reads a variable and that every counted or gap line's does. 187 shapes: 118 engine points (12 sites, 100 counted wider, 6 gaps) and 69 with none (never a site); 98 of the counted are uses of a local, the other 2 direct ternaries (H, DT). The older stream tests move with it: tests/php/forms/streams.php:22 and g1.php:32 and :38 are now stream-wider (red: the expected site lists differed, green after). Mutants killed: a variable as constant (K2… false sites), a ternary as constant (DT, H), `.` dropped (K4, DC, DTC), `self::` unmarked (K1, TR, EE), top-level const unmarked (DTC, KTD). Untested: the guard keeping a top-level const inside a trait wider (round 1's limit; no shape)
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 6, items 1-3 and 5; four new fixtures streams-flow/late.php, ns.php, dup-a.php, dup-b.php, every shape measured on the engine first: LATE2 used before and after its top-level declaration, LATE3 in a function above its declaration (declared twice in this round's fixture; fix round 7 removed the duplicate and re-measured: still no engine point), LATE4 below it; the chains CB1 = CA1 . 'input', CA1 . 'input' and CH = CB1 . 'input'; self::W = 'php://' . 'input'; the escapes "php:\x2f/input", "php://\151nput", "php://input\0", a const and a heredoc holding \x2f, 'php:' . "\x2f/input"; GE declared in the global namespace and C5 and used from D5; N1's X used unqualified (the n1 control), fully qualified and through `use const` and an alias; the fallback GF; DUP declared in two files; the test now reads all six files and names the four direct operands it counts): AssertionError: Lists differ: ['// php-map slice 3 fix round 6 …', 'function f8() {', 'function s_ES1() {', 'function s_ES4() {', 'function s_ES5() {', 'function s_ES6() {', 'function s_LF() {'] != [] (7 false sites on ok: lines: LATE2 before its declaration, LATE3, GE, and the four \x2f shapes) — green: the P42 run passed (Ran 1 test, OK) after Syntax keys top-level consts by fully qualified name with their end line and returns the text the engine reads (a string's source text once it holds a backslash), and SiteRule makes a site only when Oracle::stream of that text is the decoded url; the guard shapes f14 (GE in the global namespace after both declarations), f15 (an alias Z colliding with N2\Z), s_ES7 (heredoc php://input\0) and SL (a const used on its declaration's line, counted) were measured and added after; mutants each killed by P42: declared-once (f14), the alias's last part (f15), the earlier-line test (LATE2), lookup by short name (GF), no source text (s_ES1, s_ES4, …), substr on a heredoc (s_ES7), and the dropped url comparison (s_ES1, …)
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 7, items 1-4; late.php's duplicate `const LATE3` removed and LATE3 re-measured: no engine point; three new fixtures, every shape measured on the engine first: k.php, `self::IN` in a method directly, in a closure, a static closure, an array_map callback, an arrow fn, a static arrow fn, an arrow fn in a closure, a closure in an arrow fn, an arrow fn in an arrow fn, an anonymous class's method inside a closure (in a method and in a function), a closure in an anonymous class's method, and a top-level const in a closure and in an arrow fn; doc.php, an indented heredoc and nowdoc, a non-indented heredoc, `const MA = 'php://input', MB = MA;` with MB and MA used, and a const over two lines used on the next line (ML) and on its end line (ML2); mixed.php, braced and unbraced namespaces in one file; the test now reads nine files, asserts mixed.php's `#count error-file`, and names the eight counted or gap direct operands): AssertionError: Lists differ: ['return array_map(function ($x) {', 'return fn() => function () {', 'return function () {', 'return function () {', 'return function () {', 'return static function () {'] != [] (6 false sites: `self::IN` with a closure between it and its class, where the engine gives no point) — green: the P42 run passed (Ran 1 test, OK) after Syntax::operands gives no text to a `self::` fetch inside a closure within its nearest class-like (outer first, so an anonymous class's own pass decides its fetches); mutants each killed by P42: the exclusion dropped (the 6 closures), widened to every function-like node (K1, the methods), and closures searched file-wide, not per class-like (the two anonymous-class `g()`s); the indented heredoc and nowdoc, MB, ML2 and mixed.php needed no code change: measured agreeing (sites) or counted (MB, ML2) or gaps (mixed.php)
tdd: test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it — red (fix round 8, item 1; k.php gains class SA, every shape measured on the engine first: `self::IN` in a named function declared in a method (sainner, the adversarial repro), in an arrow fn inside one (sainner2), in a named function declared in a closure in a method (sainner3), all with no engine point, and in a plain method after them (a point); counts (37, 106, 8, 91)): AssertionError: Lists differ: ['function sainner() {', 'function sainner2() {'] != [] (2 false sites; sainner3 was already counted through its closure) — green: the P42 run passed (Ran 1 test, OK) after Syntax::operands treats a `Stmt\Function_` between a `self::` fetch and its class-like as it treats a closure; mutant killed by P42: the `Stmt\Function_` test dropped (sainner, sainner2); a nested class-like's methods need no change: each class-like's own pass decides its fetches, outer first (fix round 7's anonymous-class shapes)

## Deviations

1. `stubs` now creates its run directory as the oracle does, with an `owner` file, so an oracle start cannot remove a live stubs run's directory. It also copies `src/Tsv.php` beside `stubs.php`, so both writers share one module.
2. Some changed files are outside the slice's listed files: `tools/limit.py`, which gained an opt-in `--parent-watch`, and `tests/tools/test_limit.py`, with one test (fix round 1, code review's nested-timeout Major). No other caller passes the flag. The regress diff is empty.
3. P37 counts the most php processes at any sample, still 1, over every pid. Its distinct-process count leaves out check()'s `php -n -r` and `php -n -m`, plus pids already exiting (fix round 1). Comparing the sha256s first moved those calls into its sampling window. A PHPStan worker (`php -n -d …`) is still counted.
4. P46b captures PHPStan's JSON by wrapping `launch.bounded` (fix round 2), since `bounded()` replaced the `subprocess.run` it had patched. It still reads the real output, and `len(captured) == 1` proves the capture.
5. P87 compares each fixture's forms-map ids (8 superglobals; 2 for echo/print), not the ids the file annotates (fix round 1).
6. The P39 scan-dir fixture's deps moved under its corpus root (`membership-deps/corpus/deps`) when scan dirs were confined (fix round 1). Verification found that `.gitignore`'s `corpus/` rule matched that directory, so its two files would not have been committed; the main agent renamed it to `membership-deps/root/` and re-ran the test (Reviews). The polyfill fixture is `builtin-shadow/`, because PHPStan treats a path holding "polyfill" apart (fix round 2).
7. Some rows were not red first:
   - P39 (membership), P85 (realpath), P86 (clean run) and P42's G1 half were later shown red by mutation (fix round 1).
   - P82's message-text row and P43's tab row have no honest mutation, since a second guard covers each.
   - P85's stubs colon cases and the unlisted-trait test were green on first run.
   - P82's count split pins a new behaviour and kills mutants both ways.
   - The tdd lines say which is which.
8. Engineering's witness reruns: fix round 6's first script never ran cacti, an empty array under bash 3.2. Cacti was re-run alone. The witness of record ran both.

## Judgement calls to confirm

1. **C125 (1).** `error_log($m, 1, $to)` still starts `sendmail_path`'s program with `mail` disabled. In the jail that program is `/usr/bin/false`, so "spawns nothing" holds as "no mail program runs" (P80).
2. **Site forms.** A call, `new`, construct or stream is `call`. A superglobal or property read is `ref`, and a property write is `write`. `#count internal-error` takes `-` and line `0`. Facts give one `#fact` line per (kind, file, name), with ids joined by commas.
3. **`#count` is per line.** A row is one per (category, file, line), not one per use, after the trait dedupe (fix round 2). Slice 4 reads a count as a line.
4. **overrides-builtin.** A backed enum's `->value` and a project `jsonSerialize()` are counted `overrides-builtin`, not sites. In the witness TSVs, 4 of FreshRSS's 206 rows sit on a `->value` line and none on `jsonSerialize(`; Cacti's 4 rows are 2 and 2 (fix round 1's 66 of 269 counted the union-receiver repeats the dedupe removed).
5. **A file whose analysis threw keeps its `#file`.** That departs from C86's formula, and is accepted because `internal-error` fails regress (C75 (2)). A class declared inside a method reproduces one (Limits).
6. **Polyfills (C88).** An unqualified global call to a stub-map function is the built-in's site, whatever the corpus or deps declare, in any file order. A polyfill of a removed function (`each`) stays the project's. This adds FreshRSS `mb_strcut` ×18 and `syslog` ×9, and Cacti `posix_kill` ×5.
7. **Traits.** A trait body's rows are the union over its users' analyses, at the trait's own file and line. A trait no analysed class uses, or a method every user overrides, gets no rows.
8. **C128's edges.** Under C128 (user-decided):
   - A direct ternary of literals is counted (H, DT).
   - `self::W` whose value is a `.` is counted.
   - A `const` used on its declaration's line, or naming another in its own statement, is counted.
   - `self::` inside a closure or a named function in a method is counted; inside an arrow function it is a site, as the engine gives.
   - A backslash-holding string is a site only when its source text names the same URL.
9. **`--files` refusals fail closed.** Non-normal paths, case twins and NFC/NFD twins are refused with exit 2. On a case-sensitive file system a corpus that really holds `A.php` and `a.php` would be refused whole.
10. **`disable_functions` unchanged.** `proc_open` stays disabled: it is what keeps PHPStan single-process.
11. **Known misses.** Calls in unreachable code are missed (FreshRSS 1 block, 0 calls; Cacti 0). So are first-class callables and callable strings (`exec(...)`, `array_map('exec', …)`), where the engine gives no point either.

## Reviews

- **code-review.**
  - Round 1: FIX FIRST, with 1 Blocker (trait rows at the using class's file), 3 Major (any local as an engine constant; P46b tautological; a nested timeout orphaning php) and 8 Minor. All went to fix round 1.
  - Re-check after fix round 1: SHIP, with 3 new Minor (Ctrl-C orphaning php; branch writes; a trait reached twice or overridden), which went to fix round 2.
  - Re-check after fix round 2: SHIP, with 2 Minor (`#count` per line; trait and case-fold notes), recorded in Limits.
  - Re-check after fix round 3: SHIP, with 2 Minor (a tdd wording; a by-reference array item).
  - Re-check after fix round 5: SHIP, with 1 Minor (a top-level `const` chain unmeasured, measured in fix round 6).
  - Re-check after fix round 6: SHIP, with 2 Minor (LATE3 declared twice; the indented heredoc, measured in fix round 7).
  - Re-check after fix round 7: SHIP, with 1 Minor (stale Limits citations, fixed in fix round 8).
  - There was no separate re-check after fix rounds 4 and 8. Round 4's gate was deleted by round 5, and round 8 added one condition beside round 7's, which the final adversarial check covered.
- **security** (TPH1–TPH4, TPH11, TPH14, TPH15; bounded to two rounds).
  - Round 1: PASS, with 2 Low: a backslash file name stopping the run (corpus.py let through what launch.py refuses), and any `oracle: ` stderr line reaching the console. Both were fixed in fix round 1, with the shared `NEON_UNSAFE` and a per-run nonce.
  - Round 2: PASS, with 1 Low: a scan-dir line with `..` passed the confinement check. It was fixed in fix round 2: each entry must equal its own realpath.
- **adversarial.**
  - Round 1: BROKEN. 2 Major: polyfilled built-ins dropped by file order (C88); the stream rule taking the textually last write. 2 Minor: trait rows by file order; `--files` duplicates.
  - Round 2: BROKEN. 2 Major (`self::C` through a local; `exit`/`die` as a path end) and 2 Minor.
  - Round 3: BROKEN. 2 Major: a loop in a `try` with the use in its catch; a by-value capture written.
  - Round 4: BROKEN. 1 Major: an assignment on the right of a short-circuit operator inside a condition. The router flagged a qa→engineering loop (failed ×3). The user decided Q49 (C128, amending C62): a stream site is a direct operand only.
  - Round 5: BROKEN. 2 Major (a `const` used before its declaration; one name in two namespaces) and 1 Minor (escapes).
  - Round 6: BROKEN. 1 Major: `self::` inside a closure.
  - Round 7: BROKEN. 1 Minor: `self::` inside a named function in a method, which PHP refuses at runtime.
  - Final check after fix round 8: PASS. On 10 operands the oracle's sites are exactly the engine's points, and nothing it counts has an engine point.
  - Across the rounds, the jail and fail-closed contract held in every probe that tested them, and both corpora's TSVs were unchanged from fix round 2 on.
- **qa (sf-verification).** Round 1 returned NOT VERIFIED on one Blocker: `.gitignore`'s `corpus/` rule matched the P39 fixture directory `membership-deps/corpus/`, so a commit would have left out its two files. Every done-when item, every sampled P-row (P34–P40, P42, P45, P46/P46b, P67–P69, P80, P83, P85–P87) and every C-row checked held against the code and the witness logs. It also found 3 claims drifting. The main agent changed three of the four and left judgement call 1 for the user:
  - The fixture directory was renamed to `membership-deps/root/`. `git status --ignored` lists no slice file now. The P39 test module (`tests.tools.test_oracle_php.Membership`) and `make php-test` were re-run after the rename, 2026-11-16 23:30–23:36 CET (`scan-results/php-map/w3b/`): Membership `Ran 4 tests`, `OK`, with both P39 deps rows ok. `make php-test` exit=0, `Ran 88` and `Ran 91`, 2 `OK` lines. The no-skip grep printed 0, and the R loop printed nothing. Load average after: 11.61 / 12.70 / 15.02. No other file changed, so `make check`, the regress diff and the oracle runs stand.
  - The fixture count was corrected from 50 to 52.
  - Judgement call 4's overrides-builtin numbers were re-measured on the witness TSVs (4 of 206; Cacti 2 and 2 of 4).
  - Judgement call 1 stays as written, for the user to confirm.
  - Re-check after the fixes: VERIFIED. The fixture is no longer ignored (all 52 files listed by `git ls-files --others --exclude-standard`), and only `test_oracle_php.py`, slice-3.md and 00-status.md changed after the witness. The re-run logs match, and the corrected numbers match its own measurement on the witness TSVs.
