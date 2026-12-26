# Slice 17: complete (C5 met) and documented

Base commit `3377105` ("php-map slice 17: start"), after C150 recorded the user's confirmation of
slice 16. sf-implement ran this on 2026-12-01; the coordinator ran the witness of record the same
day (Witness of record, below).

**Status:** every part of C5 holds, on this file's own run and on the witness of record
(`witness-17.sh` stages a, lines, b, diff and c; Witness of record, below). The `- time:` line is
the witness's stage a (Deviation 2). The code review returned SHIP and qa VERIFIED (Reviews).
- `coverage.py --list unreviewed` exits 0 and lists 0 ids: 6,016 symbols, 1,099 mapped, 4,917
  excluded, 73 of 73 packages done. `grep -c 'seed, provisional (C104)' maps/php.yaml` prints 0.
- `make regress-php` exits 0. +overlay: FreshRSS 94.4% (3982/4216), Cacti 100.0% (9710/9711);
  map alone beside it 93.8% (3956/4216) and 99.9% (9700/9711). The phpcs floor is 0/0 on both.
- `source-sink` lists 34 functions on FreshRSS and 248 on Cacti, map alone and +overlay alike.
  None is new since slice 15: all 282 were read in slices 8-15.
- The cross-check's 0 (slice 16) is re-cited; its inputs are unchanged.
- CLAUDE.md, docs/TOOLING.md, docs/BASELINES.md, docs/DECISIONS.md (D28) and docs/ENGINE-NOTES.md
  (§9c) describe the PHP map.
- One judgement call, decided before the witness: the C14 re-pin of the php-src tables at the 8.6
  GA, which 02-architecture.md requires before classification, was done by no slice; the user left
  it a follow-up (C151, Judgement calls).

## What was done

- `docs/plans/php-map/evidence/slice-17.md` (new): this file.
- `docs/plans/php-map/evidence/witness-17.sh` (new; Deviation 1): the `Slice 17:` block's steps
  (1)-(6) with the common steps they name, staged `a`, `lines`, `b` and `c`. `bash -n` exits 0;
  no stage was run here.
- `CLAUDE.md`: the opening line of "Current state" says Phases 1-9; a "Phase 9 done for PHP"
  paragraph; the repo layout's PHP lines; "Next" (PHP done, C# next, and a new item 7, PHP
  follow-ups); a "PHP (Phase 9, D28)" block in Known limits.
- `docs/TOOLING.md`: the PHP Makefile targets in the target table, `surface_php.py` and
  `overlay_php.py` among the self-documenting `build/` scripts, and a new section on the PHP
  tools (`tools/oracle/php/`, `tools/phpdeps.py`, `build/overlay_php.py`, `floor.py --phpcs`,
  the cross-check command).
- `docs/BASELINES.md`: a new section, "PHP — the PHP map, Phase 9 baseline (2026-12-01)".
- `docs/DECISIONS.md`: `## D28 — The PHP map`.
- `docs/ENGINE-NOTES.md`: a new §9c, "PHP pattern shapes, measured". There was none before (`grep
  -n '^## 9' docs/ENGINE-NOTES.md` listed 9, 9a and 9b).
- Not changed: `maps/`, `schema/`, `rules/`, `tests/`, `coverage/`, every tool and build file, the
  Makefile, `04-slices.md` (C120; C150 is committed, and C151 was added by the coordinator in
  9eeecf4 after the user's answer to Q58) and `00-status.md`. `../opengrep` was not
  touched. `build/coverage.py maps/php.yaml` rewrote `coverage/php-coverage.json` with the same
  bytes: `git status --porcelain -- coverage rules tests maps` printed nothing afterwards.

## Measurements

### `make regress-php` (this file's run: exit 0; real 361.64 s; load 7.84 / 7.29 / 5.66 before, `uptime` right after 25.89 / 18.99 / 11.67)

Run detached on 2026-12-01 from 07:48:14 to 07:54:15 CET (the file times of the pid file and the
output), as `/usr/bin/time -p make regress-php > scan-results/php-map/s17/regress.txt 2>&1`, then
`uptime > scan-results/php-map/s17/uptime.txt`. The output has no `error:` line and no `make:
***` line (`grep -cE` prints 0). The rules are slice 15's: `git log -1 -- maps/php.yaml rules/php`
is `49cc8c3` (slice 15), and `git status` shows neither changed.

- **FreshRSS**: oracle 29.5 s, scan 84.4 s, `5140 findings, 9 errors`; engine errors 9, partial
  parse 9.
  - map 3956/4216, +overlay 3982/4216 (5088 and 5206 points); over-match 1 and 92, precision
    100.0% and 98.2%; skipped literal 80; test-file sites 453.
  - Floor `0/0` (ignore lines) and `0/0` (disable blocks); `phpcs markers with no listed code: 1`.
  - `source-sink` map 34, +overlay 34.
- **Cacti**: oracle 69.6 s, scan 161.5 s, `9992 findings, 0 errors`; engine errors 0, partial
  parse 0.
  - map 9700/9711, +overlay 9710/9711 (10896 and 10915 points); over-match 3 and 11, precision
    100.0% and 99.9%; skipped literal 971; test-file sites 0.
  - Floor `0/0` and `0/0`; `phpcs markers with no listed code: 0`.
  - `source-sink` map 248, +overlay 248.

**Equal to slice 15's witness of record.** With the `oracle s:`, `scan s:`, `real`, `user`, `sys`
and `limit: --mem-mb` lines removed, this run's output equals `scan-results/php-map/w15/php-regress.txt`
line for line (`diff` prints nothing; 3,637 lines each, 3,605 compared). That covers every `TOTAL`, floor,
`source-sink` and `by-origin` line, and the map-alone `source-sink` list printed with every point.

The recall lines below are this run's and the witness of record's alike. The `- time:` line is the
witness of record's stage a (Witness of record, below), as step (3) requires: `make regress-php`
took 328.35 s there, from 13:24:26 to 13:29:56 CET, with load averages 7.65/8.22/8.53 before and
20.51/17.03/12.60 right after; its output, with the same lines removed, equals slice 15's too.

- recall: freshrss map 3956/4216 93.8%
- recall: freshrss +overlay 3982/4216 94.4%
- recall: cacti map 9700/9711 99.9%
- recall: cacti +overlay 9710/9711 100.0%
- time: oracle freshrss 23.7 s, oracle cacti 74.5 s, scan freshrss 72.7 s, scan cacti 146.3 s, regress 328.35 s, load 20.51/17.03/12.60

No value is over half its limit: `ORACLE_SECONDS` 1,800, `SCAN_SECONDS` 1,800, and
`SCAN_SECONDS_cacti` 3,600 (`make -pn regress-php`). In this file's run the largest share is FreshRSS's
scan, 4.7% of 1,800 s; Cacti's oracle is 3.9% of 1,800 s and Cacti's scan 4.5% of 3,600 s. In the witness of
record's run the largest share is Cacti's oracle, 4.1% of 1,800 s (74.5 s). So no time watch is
opened. Both +overlay values are at least 90.0%, so no recall watch is opened (C103). The scans
took longer than slice 15's (46.1 s and 75.4 s) on the same rules, with the load at 25.89 right
after this run against 10.92 there; the cause is not measured.

The P75 check of witness step (1), run on this output, prints 2: both +overlay `TOTAL` lines are
at least 0.9.

**What the misses are**, read from the `php.recall-map.txt` and `php.recall-overlay.txt` rows whose
`found` is under `oracle` (`scan-results/php-map/regress/<corpus>/`):
- FreshRSS map alone, 260: `language.echo` 233 (231 in 7 partially parsed templates, 2 in a file
  with an empty list slot; slice-9.md Findings 2), `PDOStatement.fetchAll` 16 and `fetch` 7 (on
  `Minz_Pdo`'s statements, a project subclass; slice-12.md Limits 5), `SplFileInfo.getFilename` 2
  and `getBasename` 1 (a `foreach` value; slice-10.md Limits 6), `$argv` 1 (`global $argv;`;
  slice-8.md Limits 2). +overlay, 234: the 233 `echo` and the 1 `$argv`.
- Cacti map alone, 11: `DOMDocument.saveXML` 3 (a project function's result; slice-14.md Limits 2),
  `SplFileInfo.getFilename` 3 and `getRealPath` 1, `PDO.prepare` 1 and `quote` 1 (a `mixed`
  parameter; slice-12.md), `SNMP` 1 (a project subclass; slice-11.md Findings 2), `$argv` 1
  (`$argv ??= …`). +overlay, 1: the `$argv`.

**What the over-matches are** (the same rows' `extra` column): FreshRSS's +overlay 92 are
`PDO.prepare` 57, `exec` 22 and `query` 12 on `Minz_Pdo`, which overrides them (C133), and the
`PDO.PDO` class point on `class Minz_Pdo extends PDO` (slice-5.md Limits 4); its map-alone 1 is that
class point. Cacti's map-alone 3 are `call_user_func` 1 and `Closure.fromCallable` 1 (the engine
representations of slice-8.md Findings 3) and the `SNMP` class point on its subclass's declaration;
its +overlay 11 add `SQLite3.exec` 4 and `prepare` 3, right-meaning points on receivers the oracle
types `object` or `mixed` (slice-12.md Measurements), and `PDO.prepare` 1.

### The print-only count (C96, C121)

Slice 9's witness block (functions whose only sinks are `language.echo` and `language.print`, over
`source-sink-overlay.jsonl`), run on this regress: FreshRSS 4, Cacti 72. Slice 9 recorded 5 and 80,
and census-3.md's proxy 9 and 118. Later slices gave some of slice 9's print-only functions another
sink; the count is printed for the user, as C96 asks, and decides nothing.

### Reads (C105)

Every +overlay `source-sink` function that no earlier `slice-*.md` read: **0**. Computed as the
witness's reads check keys it, on this regress (`scan-results/php-map/s17/php-ss.tsv` and
`php-read.tsv`):
- `jq` over `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl` gives 34 + 248 = 282
  keys (corpus, `file:function_line`, function);
- the `- read:` lines of slice-1.md to slice-16.md give 282 keys: slices 8 (86), 9 (171), 10 (13),
  11 (5), 12 (1), 14 (5) and 15 (1);
- `comm -23` prints 0 lines and `comm -12` 282.

Each function also has exactly slice 15's points. Every point on both lists is a map point
(`origin` `map`: 584 on FreshRSS, 2,699 on Cacti), the +overlay and map-alone lists hold the same
functions (`comm -3` of their keys prints nothing) and the same number of points, and the map-alone
list with every point is part of the output that equals slice 15's witness (above). So no verdict
of slices 8-15 has new points to account for, and none is re-read here (Limits 1).

## C5, measured

C5 (`01-product.md`, Success metric 1-4), part by part:

1. **Every surface name decided, 0 unreviewed.** `build/coverage.py maps/php.yaml --list
   unreviewed` exits 0 and prints 0 lines; `build/coverage.py maps/php.yaml` prints `6016 symbols —
   mapped 1099, excluded 4917, unreviewed 0 (100.0% reviewed); packages done 73/73`. No seed marker
   is left (`grep -c 'seed, provisional (C104)' maps/php.yaml` prints 0).
2. **+overlay recall at least 90% on both corpora, map alone beside it, the floor reported.**
   FreshRSS +overlay 3982/4216 = 0.944 (map alone 3956/4216 = 0.938); Cacti +overlay 9710/9711 =
   0.9999 (map alone 9700/9711 = 0.9989). The phpcs floor prints `0/0 (no markers in scope)` and
   `0/0 (no blocks in scope)` on both (C20: neither corpus holds a marker from the reviewed key list).
3. **Every new `source-sink` function read by hand.** 0 new; the 282 on the lists were each read in
   slices 8-15 and carry the same points (Reads).
4. **The cross-check reads 0.** Slice 16's witness of record, `scan-results/php-map/w16/w16-a.txt`
   L405-L407: `counts bound 248 unread 20 ambiguous 14 absent 78`, `in-scope names the map cannot
   classify: 0`, `exit=0`; every leftover disposed (`counts=0`, L411). The user confirmed it (C150).
   Its inputs are unchanged since: `git diff --quiet 88b2367 -- maps/php.yaml
   coverage/php-api-surface.txt` and `git diff --quiet 71531b5 --
   docs/plans/php-map/evidence/crosscheck-php.py` exit 0, and `../opengrep/tests/semgrep-rules` is at
   `f0a382de1184139c5a356eb64ccd9bdfcc8ce526`. It was not re-run (Limits 2).

Also counted, from the committed files: 1,305 rules in 8 role files (`grep -c '^- id: '`: sink 637,
source 263, crypto 214, propagator 63, sanitizer 54, config 43, entrypoint 17, guard 14), 87,878
lines and 3,087,604 bytes (`wc -lc rules/php/*.yaml`); 1,099 entries, 166 with more than one label
(128 two, 36 three, 2 four) and 4 with `skip_literal`; 1,398 exclusion rows, 148 of them globs
(PyYAML over `maps/php.yaml`).

## Carried limits

Each limit carried out of php-map, by the slice that measured it and the C-row that owns it.
CLAUDE.md's Known limits PHP groups them.

- carried limit: php-map C5 (2), C26 — the deciding +overlay recall is not independent of the
  oracle, whose facts build the overlay (D21's cost). Facts are per file and by name: `$e` typed
  `Error` in one `catch` and `Exception` in another gets both (slice-4.md Limits 2), and a right
  point on a receiver the oracle cannot type is scored an over-match (Cacti's 7 `SQLite3` points;
  slice-5.md Limits 3, slice-12.md Measurements).
- carried limit: php-map C133 — an overlay fact selects every member of a class, overrides
  included: 91 of FreshRSS's 92 +overlay over-matches are `Minz_Pdo`'s own `prepare`, `exec` and
  `query` (slice-4.md Limits 1, slice-5.md Limits 2; this regress).
- carried limit: php-map C130 — test files leave the recall base on both sides: 453 FreshRSS
  sites; a corpus that keeps production code under `tests/` loses those too (slice-4.md Limits 3).
- carried limit: php-map C42, C61, C83 — a constant-path include gets no point and leaves the
  denominator (`skipped literal` 80 and 971). C78 (9): `define('ROOT', $_GET['r']); include ROOT .
  '/x.php'` gets no point and no oracle site.
- carried limit: php-map C128, C62 — an oracle stream site is a direct operand only: a stream URL
  through a local, a `define()`, another file's constant or `static::` is counted `stream-wider`,
  not scored (0 on both corpora; of the fixture shapes with an engine point, 106 are counted, 98
  of them through a local; slice-3.md Limits).
- carried limit: php-map C44, C69 — a project subclass of a surface class is reached map alone only
  at its `extends` line: its calls are overlay-only (FreshRSS's 23 `PDOStatement` misses) and its
  class point spans the declaration (slice-5.md Limits 4, slice-11.md Limits 4, slice-12.md
  Limits 5).
- carried limit: php-map C24, C64 — receivers no generated form reaches map alone: a `foreach`
  value (slice-10.md Limits 6), a static factory's result (18 entries, slice-14.md Limits 2), a
  project function's result (Cacti's 3 `saveXML`), an unqualified nullable or union parameter, a
  spread argument, a class-constant chain, a static property (slice-2.md Limits 5), a
  `Randomizer` in an untyped variable (slice-13.md Limits 4), `$phar['x']` (slice-10.md Limits 8),
  rows read by `foreach` over a statement (slice-12.md Limits 4), and dynamic dispatch
  (`call_user_func_array([$s, $m], …)`, a WSDL `SoapClient`'s `__call`; slice-11.md Limits 5). The
  overlay's own receiver pattern misses `$this -> db`, a multi-line chain and `?->` (slice-4.md
  Limits 4).
- carried limit: php-map C135, C46 — the committed `FORMS` is `literal/literal/guards-off`. A
  method or qualified function written in another letter case gets no map-alone point (slice-6.md
  Limits 2). With no guard, a project function or class named like a built-in gets the built-in's
  point (C24, C71; slice-6.md Limits 7). So C85's guard size limit does not arise: no rule carries
  the guard.
- carried limit: php-map C78 (4) — a class-level anchor `K.<type>` can equal a method anchor
  `K.Foo`, an over-report Java shares (C59).
- carried limit: php-map C127 — over-reports from the forms: a `path=` method name (`open`,
  `load`, `file`, …) gets a stream point on any receiver (`SQLite3::open('https://…')`; slice-2.md
  Limits 4, slice-12.md Limits 7); the constructor-local branch still matches after the local is
  reassigned (slice-2.md Limits 4).
- carried limit: php-map C41, C63, C142 — `$argv` is matched by name, so a parameter or local of
  that name is a source, while `global $argv;` and `$argv ??= …` are sites no read form matches
  (1 per corpus); `$GLOBALS` writes have no point (slice-8.md Limits 2, 3).
- carried limit: php-map C81, C143 — `echo` and `print` of a variable holding a literal are points,
  as constant propagation is off for them (slice-9.md Limits 4).
- carried limit: php-map C63, C143 — engine-side gaps: a `PartialParsing` file loses its points
  (FreshRSS 9 files, 231 of its 2,492 `echo` sites; 03 Least confident 5; slice-9.md Limits 1); a
  list with an empty slot drops every `echo` point in its file, with no error (2 sites; slice-9.md
  Limits 2); `echo B'x'` stops every later `echo` point and `<?= $a, 'b' ?>` is a parse error
  (slice-3.md Limits); `.inc` files are not scanned (C28; ENGINE-NOTES §9c).
- carried limit: php-map C142 — two engine representations give wrong-meaning points: `(expr)(…)`
  is a `call_user_func` point when the file's text holds `call_user_func`, and a first-class
  callable `f(...)` is a `Closure::fromCallable` point (Cacti, 2 of its 3 map over-matches;
  slice-8.md Limits 1).
- carried limit: php-map C143-C149 — no generated form reads an argument's value: a header's name,
  an open mode, an option or attribute constant (`CURLOPT_SSL_VERIFYPEER`, `verify_peer`,
  `PDO::setAttribute`), a fetch mode, a cipher, IV or algorithm name, a libxml flag,
  `allowed_classes`, a regex's anchoring, a gd writer's path (slice-9.md Limits 3, slice-10.md
  Limits 3, slice-11.md Limits 3, slice-12.md Limits 3, slice-13.md Limits 3, slice-14.md Limits 3,
  slice-15.md Limits 2). A D18.8 `match:` entry could read a literal; none is written, and the
  alternatives measured in slices 11 and 15 were not taken (C145, C149).
- carried limit: php-map C143-C150 — labels with a known cost, each confirmed by the user: `header`
  is sink/redirect on every call (50 functions are on `source-sink` through it alone in slice 9, 7
  with no `Location`; slice-9.md Findings 4); output through `exit`/`die`, output buffers, `fprintf`
  and `fwrite` to the output has no point (slice-9.md Limits 5); `popen`/`proc_open` output is not a
  source (C144); `curl_setopt` is excluded and `mail` is process-exec on every call (C145); bound
  values are not escape-sql, so all 79 of FreshRSS's sql functions stay on `sink − sanitizer`
  (C146); raw signature checks are crypto only and every generator is crypto/rng (C147); the
  decoders are sinks with no source and `preg_match` is an allowlist whether anchored or not (C148);
  the numeric coercions clear a function by presence (in 39 of the 59 Cacti functions they alone
  clear, the coerced value reaches no sink) and casts, `is_*`, `ctype_*` and `in_array` give no point (C149; slice-15.md
  Limits 3, 4); `escapeshellarg` is excluded until a `sanitizer/escape-shell` facet exists (C150).
- carried limit: php-map C146, C148, C150 — questions with no facet: LDAP injection and escaping
  (slice-12.md Limits 6), XPath, XML through `writeRaw` and a regex built from input (slice-14.md
  Limits 5), shell escaping (C150), and a write to `$_SESSION` (slice-16.md, excluded item 3).
- carried limit: php-map C145 — registrations, not handlers: a SOAP server's handler functions get
  no entrypoint point and their parameters no source (slice-11.md Limits 8), as Known limits Express
  (d).
- carried limit: php-map C5 — what the corpora cannot measure. Most labels have 0 oracle sites: 90
  of slice 8's 135 mapped ids, 9 of slice 9's 25, and in slices 10-15 IMAP, SOAP, FTP, `mail`,
  mysqli, pgsql, oci8, odbc, dba, sodium, most of openssl, XSLT, XMLReader, XMLWriter, tidy, the
  `Dom\` classes, `compact`, the mb regex functions, enchant and pspell (slice-8.md Limits 4,
  slice-9.md Limits 6, slices 10-15 Limits 1). Those are checked by fixtures and probes only. Ids
  absent from the pinned 8.5.12 (IMAP, oci8, xmlrpc, 50 crypto functions, enchant, pspell, …) rest
  on the stubs' documentation (slice-11.md Limits 2, slice-12.md Limits 2, slice-13.md Limits 2,
  slice-14.md Limits 6, slice-15.md Limits 6), and PHP 7.4's behaviour was not run (slice-10.md
  Limits 2). The floor is 0/0 on both (C20; slice-4.md Limits 5).
- carried limit: php-map C105 — functions read in an earlier slice were not re-read when a later
  slice added points to them (slice-10.md Limits 7 to slice-15.md Limits 7).
- carried limit: php-map C67, C88, C44 — the oracle's own gaps: backed-enum `->value` and
  `jsonSerialize()` are counted `overrides-builtin` (FreshRSS counts 206 such rows here; slice 3
  found 4 of them on a `->value` line), calls in
  unreachable code and trait methods every user overrides give no row, first-class callables and
  callable strings give neither a site nor a count, and a case-variant path pair fails the oracle
  closed (slice-3.md Limits).
- carried limit: php-map C14, C43 — the tables `constructs.tsv`, `streams.tsv` and `removals.tsv`
  still cite the pinned 8.5.12 and research-1.md, not php-src at the 8.6 tag (slice-1.md Limits 3);
  the GA re-pin 02-architecture.md requires was not done; a follow-up (C151, Judgement call 1).
- carried limit: php-map C30, C150 — the cross-check's 0 is over its readings: Python's `re` reads a
  name-position regex, readings are textual and rule-wide, and a regex naming a receiver variable
  reads an absent name (slice-16.md Limits 1-8).
- carried limit: php-map C40, C70, C77, C94, C78 (1), C35 — trust and hardening accepted as Low: the
  phar's signature was checked once, at pin time, against a key tied to PHPStan only through its
  GitHub bot (03 Least confident 4); `PHP_LOCK`/`PHP_ORACLE` can be set from the environment, and the
  sha256 check and the use of php and the phar are separate steps (slice-1.md Limits 1); name
  resolution in a direct `phpdeps.py fetch` has no bound, `_Watchdog._fire` has a theoretical race,
  and the lock review checks provenance, not code (slice-5.md Limits 6, 9, 11).
- carried limit: php-map C137, C140 — the time watch: Cacti's scan has its own 3,600 s limit
  (`SCAN_SECONDS_cacti`). The classified map's scans took 46.1-200.9 s (FreshRSS) and 75.4-290.2 s
  (Cacti) in slices 12-15's witnesses, 84.4 s and 161.5 s in this file's run and 72.7 s and 146.3 s
  in its witness of record; the synthetic every-row map took
  1,110.4 s on Cacti (slice-6.md). `make check` took 8,575.85 s in slice 16's witness of record
  (`scan-results/php-map/w16/w16-check.log`), and `make generate` on the seed map 733.42 s
  (slice-6.md Limits 4). The time follows the machine's load, and the split is not measured.
- carried limit: php-map C5 (3) — places worth a security look found by the reads, none claimed as
  a defect and none followed up: findings in Cacti and FreshRSS functions (slice-9.md, slice-10.md,
  slice-13.md and slice-14.md Findings), each withheld pending disclosure to its project;
  `docs/BASELINES.md` lists the functions.

## Judgement calls

1. **The C14 re-pin is recorded by no slice.** Decided: a follow-up after php-map, not done here
   (C151, the user's answer to grilling Q58). 02-architecture.md (Risks, L102; C43 amending C14)
   says that at the `php-8.6.0` GA, planned for 2026-11-19, "the php-src supplements and the
   UPGRADING removals are re-pinned and the RC→GA UPGRADING diff recorded, before classification".
   Classification ran in slices 8-15. `grep -n -i 'upgrading\|RC→GA\|release candidate'` over every
   `slice-*.md`, `03-program-design.md`, `04-slices.md` and `00-status.md` printed nothing before
   C151 was recorded (apart from this file), and the
   three tables' headers still read "C14's re-pin moves the source" (`constructs.tsv` from 8.5.12's
   `zend_language_parser.h`, `streams.tsv` from the pinned php's `stream_get_wrappers()`,
   `removals.tsv` from research-1.md §2; slice-1.md Limits 3).
   - What it touches: the construct ids (`language.*`), the 31 stream rows and the extension
     removals (`removed=`). Stub-derived names stay at C21's commit either way.
   - Not done here: it needs a network fetch of php-src at the 8.6 tag and could change the surface,
     which row 17 does not allow.
   - Options: (a) accept it as a Known limit, as written in CLAUDE.md's Known limits PHP (k); (b) a follow-up that
     fetches php-src at `php-8.6.0`, diffs the three sources and re-runs `make surface-php`, with any
     new id classified. The user chose (a), with (b) recorded as PHP follow-up 7 (b) in CLAUDE.md
     (C151, grilling Q58, before the witness).

## The docs written

- **CLAUDE.md**: "Phases 1–9 done" in the opening line of Current state; a "Phase 9 done for PHP"
  paragraph citing this file; the repo layout's PHP lines (`maps/php.yaml`, `build/lang/php.py`,
  `build/surface_php.py`, `build/overlay_php.py`, `tools/oracle/php`, `tools/phpdeps.py`,
  `floor.py --phpcs`, `.php-tool/`, `.php-deps/`, the PHP Makefile targets, the corpora in
  `corpus.yaml`, `docs/plans/php-map/`); "Next": PHP done, C# next (express-map C100, C101), and an
  item 7 with the PHP follow-ups, C150's escape-shell facet among them; a Known limits PHP block
  (a)-(m).
- **docs/TOOLING.md**: the six PHP targets in the target table, `make regress` naming
  `regress-php`, `surface_php.py` and `overlay_php.py` in the `build/` list, and a section "The PHP
  map's tools (php-map, D28)". Each flag was read in the code first: `launch.py`'s subcommands
  (`check`, `stubs`, `oracle`), `phpdeps.py`'s (`check-lock`, `fetch`, `verify`, `digest`),
  `floor.py --phpcs KEYS --files LIST`, `overlay_php.py --root --surface --entries`, and the
  Makefile recipes.
- **docs/BASELINES.md**: "PHP — the PHP map, Phase 9 baseline (2026-12-01)": the counts above, the
  corpora and their pins from `corpus.yaml`, this regress's lines, the misses and over-matches, the
  run, recall after each slice (each slice's `- recall:` lines), what the corpora cannot confirm,
  the reads and the cross-check.
- **docs/DECISIONS.md**: D28, in D27's form: the bar, scope, surface, oracle, forms, overlay,
  floor, corpora, feasibility, classification with every confirmation, the cross-check, the
  measured result and what was rejected, each with its C-rows.
- **docs/ENGINE-NOTES.md**: §9c, the PHP engine measurements of probe-1, probe-2 and probe-6 and of
  slices 3, 6, 8, 9 and 16, each cited to its file.

## Deviations

1. **`witness-17.sh`** is outside row 17's file list, as every earlier `witness-N.sh`. It holds no
   machine path: it changes into the repository root from its own path, as `witness-16.sh` does.
   Its stages are `a` (steps (1)-(3) and (6)), `lines` (steps (3) and (6) again on stage a's saved
   output, with no regress), `b` (steps (4) and (5): `make check`, `make php-test` with R="", the
   regress diff and the immutability check) and `c` (step (5)'s `make regress-javascript` and
   growthbook's five lines). The `lines` stage is added because step (3) compares this file's
   `- time:` line with the run it reads: stage a's own regress will give other times, so after stage
   a sets the measured lines here, `lines` re-checks them without a second regress.
2. **The measured lines were this file's own run, then the witness's.** Step (3)'s checks held
   against this run's output (`scan-results/php-map/s17/regress.txt`, `uptime.txt`). The witness's
   stage a printed the expected four `mismatch` lines and a 0 for the `- time:` line; the
   coordinator then set that line from stage a's logs, and stage `lines` printed 1 and no
   mismatch. The recall lines did not move: the rules are slice 15's.
3. **No witness stage, `make check`, `make php-test` or other regress was run here**, by the brief
   (the machine is shared; the coordinator runs them). Their outcomes are in the Witness of record.
4. **`witness-17.sh` gained a `diff` stage** (step (5) alone: the immutability check, the regress
   diff, the immutability check), added by the coordinator after stage b's snapshot failed on
   Stapler's timeout and an outside SIGKILL (Witness of record). Its commands are stage b's.

## Checks run here

- `make regress-php`, once, detached (Measurements): exit status not captured by the redirect; the
  output holds no `error:` or `make: ***` line and ends with Cacti's `by-origin` lines and `real
  361.64`.
- The P75 count on that output: prints 2.
- The C103 lines and the reads check, run by hand on that output as the witness's step (3) runs
  them (the `blk`/`awk` recall extraction into `scan-results/php-map/s17/php-recall.txt`, which
  `grep -cxFf` finds 4 times in this file; the `- recall:` and `- time:` greps print 4 and 1; the
  `grep -cF "regress $real s, load $ld"` of the measured values prints 1; the four `oracle`/`scan` values match;
  `comm -23` of the reads prints 0; the recall watch's `low` is 0).
- `build/coverage.py maps/php.yaml --list unreviewed` (exit 0, 0 lines), `build/coverage.py
  maps/php.yaml`, `grep -c 'seed, provisional (C104)' maps/php.yaml` (0).
- The print-only count (slice 9's block), the rule, entry and exclusion counts.
- `bash -n docs/plans/php-map/evidence/witness-17.sh` (exit 0).
- The doc greps of step (6): `grep -c 'Phase 9' CLAUDE.md`, `grep -c
  'docs/plans/php-map/evidence/slice-17.md' CLAUDE.md` and `grep -c '^## D28' docs/DECISIONS.md`.

## Witness of record

`bash docs/plans/php-map/evidence/witness-17.sh scan-results/php-map/s17/witness STAGE`, run by the
coordinator on 2026-12-01, one stage at a time, after C151. No stage overlapped another.

- **Stage a**, 13:24:26–13:29:56 (load 7.65 / 8.22 / 8.53 at the start):
  - (1) `make regress-php` `exit=0`, real 328.35 s; `uptime` right after 20.51 / 17.03 / 12.60. The
    P75 count prints 2. FreshRSS map 3956/4216 93.8%, +overlay 3982/4216 94.4%; Cacti map
    9700/9711 99.9%, +overlay 9710/9711 100.0%; floor 0/0 and 0/0 on both; `source-sink` 34/34
    and 248/248. Oracle 23.7 s and 74.5 s, scan 72.7 s and 146.3 s. With the `oracle s:`, `scan
    s:`, `real`, `user`, `sys` and `limit: --mem-mb` lines removed, the output equals slice 15's
    witness of record (`diff` prints nothing, 3,605 lines compared).
  - (2) `coverage.py --list unreviewed` `exit=0`, 0 lines; `seed, provisional (C104)` 0.
  - (3) `- recall:` 4, `- time:` 1, then the expected four `mismatch` lines and a 0 for the time
    values, since this file still held sf-implement's run (Deviation 2); recall lines 4; reads
    `comm -23` 0; `time-watch=0`, `recall-watch=0`.
  - (6) `Phase 9` 4, the slice-17.md cite 1, `^## D28` 1.
- **Stage lines**, 13:31:01, after the `- time:` line was set from stage a's logs: (3) prints 4,
  1, `328.35 20.51/17.03/12.60`, 1, 0, `time-watch=0`, 4, no `mismatch`, 0, then 0 and
  `recall-watch=0`; (6) 4, 1, 1.
- **Stage b**, 13:31:06–18:34:50:
  - Immutability before: `diff=0`, `status=0`.
  - (4) `make check` (13:31:06–16:55:20, load 11.03 / 14.90 / 12.16 at the start, 12.44 / 13.59 /
    14.32 after) `check exit=0`, real 12,253.38 s: `Ran 862 tests in 7988.025s`, `OK
    (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---`, the counts of slice 16's witness.
  - (4) `make php-test` with R="" (16:55:20–17:12:40) `exit=0`: `Ran 141 tests in 162.378s`, `OK
    (skipped=2)`, `Ran 208 tests in 877.551s`, `OK (skipped=2)`; the OK grep 2, the unexpected-skip
    grep 0, nothing missing.
  - (5) The regress diff failed, for reasons outside the map: Stapler's Java scan hit its 1,800 s
    limit (`limit: tools/scan.sh: timed out after 1800s`, `make: *** [regress-java] Error 1`) on a
    loaded machine (another session's scan shared it; `uptime` at the end of stage b read 25.45 /
    31.15 / 31.22), and then the
    JavaScript regress was killed by an outside SIGKILL (`make: *** [regress-javascript] Killed:
    9`, the snapshot `exit=137`). A `log show` search of 18:20-18:36 for jetsam and memorystatus
    messages found no kill of these processes (not saved); the sender is not known. The diff
    (`regress diff=1`) lists the lines that run did not reach, and its `regress-java exit=2` line.
    Its logs are kept in `b-run1/`.
  - Immutability after: `diff=0`, `status=0`.
- **Stage diff**, step (5) again (added to `witness-17.sh` for this; Deviation 4). A launcher
  waited until the 1-minute load was under 12 and the 5-minute under 15, and started it at
  19:17:41 (load 7.47 / 12.08 / 14.84). Immutability before `diff=0`, `status=0`; the snapshot
  `exit=0`; `diff regress-before.txt php-regress-now.txt` prints nothing, `regress diff=0`; done
  20:10:50 (load 14.04 / 29.05 / 27.55); immutability after `diff=0`, `status=0`.
- **Stage c**, growthbook (C110 (5)), started by the same kind of launcher at 20:17:54 (load 8.86
  / 13.29 / 19.91), done 21:20:56 (8.76 / 13.27 / 18.39). `make regress-javascript` `exit=0`;
  growthbook's five lines each grep 1 (Node map: map 1319 and +overlay 1399 of 2179 sites, 60.5%
  and 64.2%; Express map: map 874 and +overlay 3025 of 3059, 28.6% and 98.9%; `claimed map-alone
  874/876 (99.8%)`); immutability
  `diff=0`, `status=0`. Scans: pm2 229.2 s, verdaccio 343.6 s, growthbook 3,089.4 s, 85.8% of
  growthbook's own 3,600 s limit and the longest measured (Known limits Express (j): 1,986.4 to
  2,886.2 s before). Nothing in this plan changed the JavaScript rules; the time follows the
  machine (Limits 4).

Logs of record: `scan-results/php-map/s17/witness/` (`w17-a.txt`, `php-regress.txt`,
`php-load.txt`, `w17-lines.txt`, `w17-b.txt`, `w17-check.log`, `w17-test.txt`, `php-test.txt`,
`b-run1/`, `w17-diff.txt`, `w17-snapshot.txt`, `php-regress-now.txt`, `w17-c.txt`, `js-full.txt`,
`diff-wait.log`, `c-wait.log`), uncommitted.

## Reviews

- **code-review.** SHIP, with 3 Minor text findings, all fixed as text (no script step or number
  the bar depends on changed): CLAUDE.md's "Every value is under 5%" also covered slices 12-15,
  whose highest was 11.2% (FreshRSS's scan, slice 14); this file named Cacti's oracle as the
  largest time share of its own run, where FreshRSS's scan (4.7%) is; and pre-witness, pre-C151
  wording (Status, Deviation 2, Judgement call 1, the `04-slices.md` line, the missing Witness of
  record). The review ran during stage b and read stage a's logs; it saw no stage b, diff or c
  outcome.
- **qa.** Pass 1: NOT VERIFIED on four text gaps, with every acceptance check of row 17 holding
  against the logs (re-derived: coverage, the 282 reads keys, the regress lines, the growthbook
  lines): BASELINES.md compared slice 14's scans as "the same rules" (slice 15 changed `rules/php`);
  Judgement call 1 called the re-pin "the first PHP follow-up", which C151 does not rank; the
  UPGRADING grep's "prints nothing" went stale with C151; and stage b's diff also held a
  `regress-java exit=2` line. Fixed as text, with the unlogged load and system-log claims reworded;
  nothing re-run, so the witness stands. Pass 2: VERIFIED.

## TDD

No code changed: this slice measures, reads and writes docs. There is no red to observe, so no
`tdd:` line exists.

## Limits

1. **Read verdicts are carried where nothing moved.** Each of the 282 functions was read in its
   slice; this slice re-reads none, because each has slice 15's points (Reads).
2. **The cross-check was re-cited, not re-run.** Its inputs are unchanged since slice 16's witness of
   record (C5, measured, 4).
3. **One loaded run.** The load was 25.89 right after the regress, against 10.92 after slice 15's
   witness; the scans took 84.4 s and 161.5 s against 46.1 s and 75.4 s there. The witness of
   record's run read 20.51, with scans of 72.7 s and 146.3 s.
4. **The machine was loaded during the witness.** Stapler's scan timed out once (the 15-minute
   load average was 31.22 at the end of stage b) and passed on a re-run started at 7.47; growthbook's scan took 3,089.4 s of its 3,600 s limit. Neither
   rule set changed in this plan, so the PHP map did not cause either, but the margin under
   growthbook's limit is now 14% (Known limits Express (j)).
