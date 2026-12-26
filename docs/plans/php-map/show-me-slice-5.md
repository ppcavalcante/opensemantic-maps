## Delivered

The whole PHP pipeline now runs end to end on two real corpora for the first time. `make regress-php` takes FreshRSS and Cacti with the seed map. For each corpus it runs the jailed oracle with the `.git` digest around it, builds the overlay, scans once, and prints map-alone and +overlay TOTAL lines, the floor and `source-sink`. Cacti's 62 dependencies come from a reviewed lock and are verified first. No existing tool's interface changed: `phpdeps.py` and the two make targets are new.

```diff
+ tools/phpdeps.py                   check-lock | fetch | verify | digest [--skip NAME]; api.github.com -> one 302 -> codeload,
                                     900 s wall-clock watchdog per package, refusing extraction, staged tree + .manifest
+ tools/oracle/php/deps/cacti.lock   62 packages (reviewed below)
+ maps/php.yaml                      seed (C104): 13 entries, 1 exclusion (standard.abs, Deviation 2)
~ Makefile                           php-deps (under PHP_DEPS_SECONDS, 3,600 s); regress-php per corpus; regress appends it
+ tests/tools/test_phpdeps.py, test_regress_php.py    ~ test_regress_javascript.py (E43, C111)
  rules/php/, tests/php/generated/, coverage/php-coverage.json   generated: 6,016 symbols, 13 mapped, 1 excluded, 6,002 unreviewed
```

## Proof

Witness of record: `witness-5.sh`, stage a 18:42:56-18:46:07, stage b through 23:05:20, 2026-11-18, after fix round 1. Its results:

| | FreshRSS (641 files) | Cacti (459 files) |
|---|---|---|
| map alone | 149/149, recall 100.0%; precision 99.5% (1 over-match) | 172/173, recall 99.4%; precision 100.0% |
| +overlay | 149/149, recall 100.0%; precision 68.6% (92 over-matches) | 173/173, recall 100.0%; precision 99.4% (1) |
| C133: on `overrides-builtin` lines | 91 (`prepare` 57, `exec` 22, `query` 12) | 0 |
| `source-sink` map / +overlay | 0 / 0 | 0 / 0 |
| oracle s / scan s | 23.2 / 3.4 | 73.1 / 8.4 |

- **C133 hand-read:** all 91 are `$this->pdo->exec|prepare|query(<sql>)` calls. `Minz_Pdo` runs `preSql` and then `parent::<m>` with the same SQL text, so the sink/sql label still holds on every one. Without the 91, +overlay would be 202 points with 1 over-match.
- **Cacti's map-alone miss:** `lib/database.php:1450`. There, `$db_conn->prepare(…)` is behind an `instanceof PDO` test, so the map has no type for `$db_conn`.
- **`source-sink` is 0** because the sources and sinks sit in different functions. This was checked in both `poi.jsonl`.
- **Timings:** `make regress-php` real 112.70 s, at load 12.65 / 12.50 / 13.25. Cacti's oracle with its dependencies took 76.94 s and 664,272,896 max RSS (67.01 s without them in slice 3). `make php-deps` took 44.20 s, then 1.16 s with no request. No value is over half its 1,800 s limit, so no time watch opens.

```text
(1) make php-deps      -> exit=0, cacti: 62 packages verified
(5) make php-test      -> Ran 115 OK (skipped=2), Ran 208 OK (skipped=2); php-measure P54 ok
(7) make check         -> exit=0; Ran 836 tests OK (skipped=116); passed=338 failed=0; real 11,319.05 s
(8) regress-snapshot   -> diff=0; immutability diff=0 status=0
```

**Lock review.** The lock has 62 packages, all `type: library` and all from GitHub. None is a C34 name. `make php-deps` fetched every package a second time on its own, and every sha256 matched. Composer vendor and GitHub owner differ for 16 packages: `firebase/php-jwt` (googleapis), `guzzlehttp/*` (guzzle), `league/oauth2-*` (thephpleague), `onelogin/php-saml` (SAML-Toolkits), `psr/*` (php-fig) and `slim/slim` (slimphp). For each one, the dist and source URLs agree and point to the project's own home.

### What changed under review

- **Deadline watchdog (security round 1).** A header line or chunk-size line sent one byte at a time ran past the deadline: a 2 s deadline took 6.1-6.2 s. A watchdog now shuts the socket when the deadline passes. In round 2, the slow-line probes end at about 2.3 s.
- **Symlink check in `verify`.** `.manifest` and `pkgs/` must not be symlinks. Before the fix, both were accepted.
- **P52 reasons.** On this APFS volume, `O_EXCL` refused the write anyway. The test now checks the refusal's reason, such as "two entry paths equal after NFC and case-folding".
- **Reds for P54 and P77.** P54 is red on HEAD's Makefile (`No rule to make target 'php-deps'`). P77 is red by mutation in a scratch repository whose `.gitignore` lacks `.php-deps/`.
- **Judgement call 4's precedent.** Call 4 had cited Java as precedent, but Java's C32 does the opposite. It now says it departs from C32.
- **Encrypted-entry refusal.** An encrypted entry, or one with an unsupported compression method, raised an uncaught `RuntimeError` or `NotImplementedError`. Both are now refused.
- **Verification's doc corrections.** QA round 1 found four wrong claims in slice-5.md:
  - the stage b end time;
  - a cited output file that had been removed;
  - an incomplete list of FreshRSS sinks;
  - a quoted string that made a grep print 2.

  After the corrections, QA returned VERIFIED.

## Limits

- (1) `source-sink` is empty on both corpora with the seed map, so the reads check passes with nothing to read.
- (2, 3) FreshRSS's +overlay precision of 68.6% includes C133's 91 matches, which are right in meaning. Cacti's 1 over-match is a correct point at a call the oracle cannot type.
- (4) A class entry's point covers a subclass declaration: `PDO.PDO` spans `Minz_Pdo` lines 9-79.
- (5) Times follow the load. Engineering's run, at load 23.58-36.43, took 162.0 s for Cacti's oracle. How much the dependencies add is not measured.
- (6) The lock review checks provenance and shape, not the packages' code.
- (9) Name resolution has no per-package bound. Only `PHP_DEPS_SECONDS` limits it, and only under make.
- (11) `_Watchdog._fire` has a theoretical race on a reused descriptor. It is fail-closed, and the extra hardening was not done.

## Next

Slice 6 measures the scan cost before any classification. A synthetic map covers every surface row of every kind, guards included. It is scanned on FreshRSS and Cacti and scored map-alone against this slice's oracle. While Cacti's scan is over half its limit (900 s of 1,800 s), C46's fallbacks apply in this order:
1. drop the guards (C65);
2. switch functions to the literal spellings `f(...)` and `\f(...)`, which loses only `\EXEC(...)`;
3. switch methods to literal names, which loses method names written in another case.

You will be asked to confirm the `FORMS` value taken and the recall cost of each fallback, read from its `synthetic recall:` lines. If the last resort, one alternation rule per role, is needed, that is a STOP and the plan is redone with you.

Please confirm these five judgement calls from this slice, or name the ones to change:
1. The seed labels are single-label. `exec`, backtick and `unserialize` are not also sources.
2. `unserialize` with `allowed_classes => false` keeps sink/deserialize.
3. Literal SQL still gets a point; there is no `skip_literal`.
4. `class … extends PDO` keeps the `PDO.PDO` point, a departure from Java's C32. The alternative is to map `PDO.PDO.__construct` and put the point at `parent::__construct`.
5. C133's 91 matches are read as right in meaning but stay counted as over-matches.

## Recommendation

Continue to slice 6. Every witness step is green. Code review ended at SHIP, security round 2 at PASS, and QA at VERIFIED. The judgement calls apply to the seed map, which slices 8-15 decide again.

Status: slice 5 of 17 is done. It was committed in 632aed1, with its proof line in 1cfb95d, on branch `php-map`, pushed. C133 was decided before this slice.

Sources: `docs/plans/php-map/evidence/slice-5.md`; `docs/plans/php-map/04-slices.md` (rows 5, 6, C133, C112); `docs/plans/php-map/02-architecture.md` (C46); `docs/plans/php-map/03-program-design.md` (C65).

Continue to slice 6, or re-steer?
