## Delivered

The PHPStan oracle now runs from inside its jail. It lists every built-in, superglobal, construct and stream use of a corpus, and it refuses a polluted environment, a tampered input, or PHPStan output it cannot read by structure. It is the yardstick: later slices measure the generated rules against its TSV. FreshRSS and Cacti are pinned, and the oracle runs on both.

```diff
 tools/oracle/php/
~  launch.py              oracle: C73's launch line (C79, C92, C94, C125 (1)); JSON read by structure (C75); one TSV writer; refusals before php starts (P34, P35, P43, P85, P86)
+  bootstrap.php, src/Oracle.php, SiteRule.php, Syntax.php, Tsv.php   the extension, run from a copy under <run>/ext/ (C73 (1))
~  stubs.php              run directory with an `owner` file; shares src/Tsv.php (Deviations 1)
~ tools/limit.py          --parent-watch (new, opt-in; no other caller passes it; Deviations 2)
~ tools/corpus.py         php corpora list .php/.phtml only (P67); neon-refused names counted from NEON_UNSAFE (P68)
~ corpus.yaml             freshrss (6af8ebcb...), cacti (42a8591b...), pinned and verified (P69)
~ Makefile                PHP_SCAN_DIRS_freshrss (C114), php-measure (C113), PHP_TEST_MODULES, PHP_SHARED_TESTS
 tests/tools/
+  test_oracle_php.py
~  test_corpus.py (PhpCorpus, PhpCorpusPins)   test_limit.py (one test)
+  fixtures/php-oracle/   52 files: the canary corpus, the probes, streams-flow/'s 242 measured stream shapes
```

What the oracle decides:

```text
membership   by the declaration's stub file under the phar's exact prefix (C76, P83); ids from the declaration, a subclass takes the declaring class's (P40)
polyfills    an unqualified global call to a stub-map function is the built-in's site, whatever the corpus declares (C88)
traits       rows at the trait's own file and line, the union over its users (fix rounds 1-2)
streams      direct operands only (C128); everything else wider is counted
stderr       only lines carrying the run's nonce
```

## Proof

Witness of record, `evidence/witness-3.sh`, 2026-11-16 19:59:28 to 23:23:35 CET, after fix round 8 (load 9.32 / 14.82 / 14.26 at the start):

```text
(1) oracle freshrss       -> exit=0; 22.23 s, 387,940,352 max RSS; 641 files, 9,505 TSV lines, 8,410 sites; 0 #count error-file
    oracle cacti (no deps) -> exit=0; 67.01 s, 634,486,784 max RSS; 459 files, 22,327 TSV lines, 20,833 sites
                             #phpstan line 1 and 1; 5 stream sites each, all direct literals; 0 stream-wider, error-file, internal-error
                             disable_functions: unchanged
(2) make php-test         -> exit=0; 2 OK lines; no-skip grep 0; R loop (P34 ... P87, 22 rows) printed nothing
    make php-measure ROWS="P46b P69" -> exit=0
(3) make check            -> exit=0; Ran 785 tests, OK (skipped=115); passed=336 failed=0 no-fixture=0; real 9,364.01 s
    regress diff          -> diff=0 (tools/limit.py changed, opt-in)
    immutability          -> diff=0 status=0, before and after make check
(4) invariant lines       -> 1 1 1 1 1: no-corpus-code-runs, file-set, file-from-analysis, stub-by-prefix, one-site-rule
```

All 69 tdd lines are in `evidence/tdd-slice-3.md`. What changed under review, eight fix rounds:

- **Trait blocker** (code-review round 1). Trait-body rows sat at the using class's file. They now sit at the trait's own file and line, once, as the union over every user. Red: `'dom.DOMDocument.formatOutput\tref\tt.php\t8' != '...\twrite\tt.php\t8'`. FreshRSS: 108 rows left Category.php, Feed.php, Tag.php, UserConfiguration.php and Entry.php, and 27 arrived at FilterActionsTrait.php and AttributesTrait.php.
- **32 polyfilled built-in sites recovered (C88, fix round 2).** FreshRSS `mbstring.mb_strcut` +18 and `standard.syslog` +9; Cacti `posix.posix_kill` +5. Sites went 8,383 -> 8,410 and 20,828 -> 20,833. Red: `Lists differ: [] != [('Core.str_contains', 'call', 'a.php', '7')]`. The fixture is `builtin-shadow/`, because PHPStan treats a path holding "polyfill" apart.
- **The stream rule ended in C128.** In rounds 1-4 the oracle followed the engine through locals: a reaching-write index, then a flow model, a whitelist and a structural gate. Each adversarial round found false sites past the latest model. The router flagged a qa->engineering loop, and the user decided Q49: C128, amending C62. Round 5 deleted all four models, and rounds 6-8 closed C128's edges: a `const` used before its declaration, one name in two namespaces, escapes, and `self::` inside a closure or a named function. Red (round 5): `Lists differ: ['function s_R1($c, $a, $x) {', ... 's_R6' ...] != []`.
  - **Measured cost:** 242 shapes, of which 151 get an engine point. 37 of those are sites, 106 are counted `stream-wider` and 8 are gaps; the 91 shapes with no point never get a site.
  - **Corpus cost:** 0. Neither corpus has a stream through a local, and both TSVs are byte-identical from fix round 2 on.
- **Ignored fixture** (QA round 1, NOT VERIFIED). `.gitignore`'s `corpus/` rule matched `membership-deps/corpus/`, so its two files would not have been committed. The directory was renamed to `membership-deps/root/`. Membership was re-run (`Ran 4 tests`, `OK`), and so was `make php-test` (exit=0, `Ran 88` and `Ran 91`), on 2026-11-16 23:30-23:36 CET. The re-check returned VERIFIED.

Reviews:
- code-review: FIX FIRST, then SHIP on each re-check.
- security: PASS in both rounds; the 3 Lows were fixed.
- adversarial: BROKEN in rounds 1-7, then PASS on the final check, where the oracle's sites on 10 operands are exactly the engine's points.
- qa: NOT VERIFIED, then VERIFIED.

## Limits

1. Stream sites are direct operands only (C128). An engine point through a local is counted, not credited. 8 gaps have no row and no count: 6 through a local where PHPStan gives no single value (AH `extract()`, BF `static`, G4, V1-V3), and 2 in `mixed.php`, which PHPStan cannot parse.
2. A file whose analysis threw keeps its `#file`, against C86's formula. A class declared inside a method gives `#count internal-error - 0` and no row for the engine's point. It fails closed, since `internal-error` fails regress (C75 (2)).
3. A trait no analysed class uses, or a method every user overrides, gets no rows. FreshRSS has 2 traits, both used; Cacti has 0.
4. Calls in unreachable code are missed (FreshRSS: 1 block, 0 calls). So are first-class callables and callable strings, where the engine gives no point either.
5. `#count` is one row per (category, file, line), so slice 4 must read a count as a line.
6. The `--files` refusals fail closed: a corpus that really holds `A.php` and `a.php` would be refused whole. A run where every file fails to parse gives no TSV (exit 1).
7. Engine observations, not followed up: `echo B'x';` stops every later echo point in its file; `<?= $a, 'b' ?>` is an engine parse error; FreshRSS `app/install.php` is `PartialParsing`. Doc slip: 03-program-design.md:155 gives the TSV column order wrong; the oracle writes `id form file line`.

## Next

Slice 4 makes recall, feed, compose and the floor read PHP. Recall scores a PHP TSV against the surface with PHP's counts, `#literal` and the overlay refusal. The overlay builder turns facts into per-file rules. Feed anchors and escapes PHP points, and compose and the `--phpcs` floor handle PHP paths. No other language's output moves.

Before slice 4 starts, you decide on these 11 judgement calls. Reply to confirm them all, or name any you want changed:

1. C125 (1): `error_log($m, 1, $to)` still starts `sendmail_path`'s program, which in the jail is `/usr/bin/false`. So "spawns nothing" holds as "no mail program runs" (P80).
2. Site forms: a call, `new`, construct or stream is `call`; a superglobal or property read is `ref`, a property write `write`. `internal-error` takes `-` and line `0`, and there is one `#fact` per (kind, file, name).
3. `#count` is per line, not per use. Slice 4 reads a count as a line.
4. A backed enum's `->value` and a project `jsonSerialize()` are `overrides-builtin`, not sites. On FreshRSS that is 4 of 206 rows on a `->value` line; on Cacti, 2 and 2 of 4.
5. A file whose analysis threw keeps its `#file`, accepted because `internal-error` fails regress.
6. Polyfills (C88): the built-in's site in any file order. A polyfill of a removed function (`each`) stays the project's.
7. Traits: rows are the union over users, at the trait's own file and line.
8. C128's edges, all counted: a direct ternary of literals; `self::W` holding a `.`; a `const` used on its declaration's line or naming another in its own statement; `self::` inside a closure or named function (inside an arrow function it is a site). A string holding a backslash is a site only when its source text names the same URL.
9. The `--files` refusals (non-normal paths, case twins, NFC/NFD twins) exit 2, even on a case-sensitive file system.
10. `disable_functions` is unchanged: `proc_open` stays disabled to keep PHPStan single-process.
11. Known misses: calls in unreachable code, first-class callables and callable strings.

## Recommendation

Continue to slice 4. Every witness step is green on the final code. The reviews ended at SHIP, PASS, PASS and VERIFIED. C128 removes every false stream site through a local, at 0 corpus cost. Re-steer if you want any judgement call changed.

Status: slice 3 of 17 is done, committed in 7465868 with its proof line in 2a370e1, on branch `php-map`, pushed. Slice 2's 13 judgement calls were confirmed (C127). The user decided Q49 during this slice (C128).

Sources: `docs/plans/php-map/evidence/slice-3.md`; `docs/plans/php-map/04-slices.md` (rows 3, 4, C127, C128); `docs/plans/php-map/00-status.md` (Slice 3 proof line); `docs/plans/php-map/evidence/tdd-slice-3.md`.

Continue to slice 4, or re-steer?
