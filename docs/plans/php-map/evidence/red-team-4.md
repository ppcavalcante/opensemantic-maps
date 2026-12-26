# red-team-4: PHP map slice plan
<!-- sf-red-team report on 04-slices.md at fc84c38, saved verbatim by the main agent 2026-11-11 -->
**Verdict: NEEDS REVISION**

Review kind: red-team · Review: independent · Threat model: MODELED (supplied: 03 `## Threat model`, evidence/threat-model-2.md)
Subject: slices docs/plans/php-map/04-slices.md=311553534d92c78c7e3867efc48e9c7d8bee01bfc7022534ce3a168b66c8ae5e; 00-status.md=931cd4de0c31e3c5f1d7b01254364a1b0124494d041365dd45cdd05ffc253f9e (working tree, one line changed since fc84c38); 03-program-design.md=79045227120a577b6393761181047bd6bddb5d4a0ebe6988c1f601a9a502b94d; 02-architecture.md=945c1cc591c29356fac85b1b5dbab0046b51627fba4958da69c69fae43e28da7; 01-product.md=06a7f6e06f6b59c43132d611820f8832a8a10642223e8aa518b3c16468a44d7b

Bottom line: the slice order and row assignment mostly hold, but there are problems in four places:
- Slice 1 cannot pass P5 with only the function form.
- The deciding P75 witness and slice 5's floor count can never match what the shared tools print.
- C101 closes three of 03's deferred invariants too early, or nowhere.
- The C99 snapshot does not guard Express recall, JS compose output, growthbook or slice 3's `corpus.py` change.

Each is a local edit to 04; none reopens 03.

Blocking findings (detail below):
- **R4-1 BLOCKER**: P5 in slice 1 needs the slice-2 forms.
- **R4-2 BLOCKER**: slice 16's 90% check and slice 5's floor count use output formats the tools never print.
- **R4-3 MAJOR**: C101 closes `no-unnoticed-write` and `no-namespace-pattern` before their code exists, and drops C37's `#file`-set invariant.
- **R4-4 MAJOR**: C99 does not cover Express recall lines, JS compose output, growthbook, slice 3 or generated-file immutability.
- **R4-5 MAJOR**: the `GO_RULES` filter's red test (`test_regress_javascript.py`) is in no slice.
- **R4-6 MAJOR**: slice 6's synthetic map has no class rules, so the `p1` guard cost (Least confident 2) goes unmeasured.

## Findings

**R4-1 · BLOCKER · Dependencies · slice 1 row and witness (3), R list `P5`; C106 (1)**
- **Evidence:**
  - 03:264 defines P5 as "a generated rule for `stream.php://input`, `random.Random\Randomizer.getInt`, `superglobals.$_GET` and its fixture → the engine loads the rule file and the fixture passes".
  - 04:18 says slice 1 has "`build/lang/php.py` (… the function form only)", and 04:264 repeats "only the function form until slice 2".
  - The stream, method and superglobal forms land in slice 2 (04:19, 04:268).
  - C106 (1) (04:14) moves P5 onto a fixture map but keeps the row's three ids.
- **Failure:** with only the function form, no rule can be generated for a stream, method or variable id. Either `test_PHP_P5_…` cannot print `ok` (witness 04:56 prints `missing P5`), or Engineering pulls three slice-2 forms into the tracer, untested by their slice-2 rows.
- **Fix:** amend C106 (1):
  - slice 1 proves P5 on `standard.exec` only;
  - P5's three encoded ids move to slice 2's R list, after their forms exist.

**R4-2 · BLOCKER · Hard bar / Verifiability · slice 16 witness (1) 04:246; slice 5 witness (2) 04:162**
- **Evidence:**
  - recall prints `TOTAL oracle sites N, found M -> recall R%; …` (tools/recall.py:669), and the regress echoes it as `    +overlay $tb` (Makefile:494 pattern).
  - Slice 16 parses `s/^    \+overlay TOTAL ([0-9]+)\/([0-9]+) .*/`, which never matches that text. It prints nothing, and `wc -l` gives 0, never 2.
  - The phpcs floor prints `phpcs-reviewed ignore lines covered: …` and `phpcs-reviewed disable blocks covered: …` (C58, 03:13). Only one line per corpus contains ` lines covered: `, so 04:162 prints 2, not 4.
- **Failure:** C5's hard bar (≥90% +overlay on both corpora) cannot be witnessed even when it is met. Slice 5 fails its own floor check after the work is done.
- **Fix:**
  - 04:246: `sed -nE 's/^    \+overlay TOTAL oracle sites ([0-9]+), found ([0-9]+) .*/\2 \1/p' | awk '$2 > 0 && $1/$2 >= 0.9' | wc -l`.
  - 04:162: `grep -cE ' (lines|blocks) covered: '`.
  - State in C103 that `F/T` means `found/sites` taken from that TOTAL line.

**R4-3 · MAJOR · Coverage / Security · C101 (04:9); slice 3 and slice 2 invariant lists (04:20, 04:19, 04:142, 04:124)**
- **Evidence:**
  - (a) 03:363's invariant ("No PHP process … can change a file outside its run directory **unnoticed**") is held for corpus `.git/` only by C73 (3) and C87's digest in `regress-php`, tested by P74. Both are slice 5 work (04:22, 04:289).
    - C101 closes `no-unnoticed-write` in slice 3.
    - C102 scopes TPH11 (whose verification list includes P74, 03:379) to slice 3's security review only. Slice 5's security scope is "TPH5; C60, C78 (1)".
  - (b) 03:354 is "No generated **or overlay** PHP rule contains a `namespace` pattern". `overlay_php.py` and its no-namespace refusal (03:179, P49) are slice 4, but C101 closes it in slice 2.
  - (c) 03:357, "The oracle's `#file` set equals `corpus.py files` minus counted error files (C37)", is in none of C101's 12 names. `file-from-analysis` is 03:364's separate C75 bullet.
- **Failure:**
  - In slice 3, the invariant line names a P80 test that cannot see a `.git/config` or `.git/commondir` write. The digest lands two slices later with no security review of it.
  - The overlay half of the namespace invariant is never closed.
  - The C37 invariant is silently dropped.
- **Fix:**
  - move `no-unnoticed-write` to slice 5 (naming P74 and P80) and add TPH11 (C73 (3), C87) to slice 5's security scope;
  - close `no-namespace-pattern` in slice 4 with P30 and P49;
  - add `file-set` (C37, P46) to slice 3's `I`.

**R4-4 · MAJOR · Verifiability · C99 (04:7), regress diff (04:45-49)**
- **Evidence:**
  - express-map's snapshot keeps only the `  javascript` block (docs/plans/express-map/evidence/regress-snapshot.sh:58), and the floor lines (:60).
  - It drops the `  javascript-ext-express` block's map, +overlay, claimed and C9 lines (Makefile:494-496), and the compose output `source-sink-map.txt` (Makefile:501, 506).
  - C99 adds only a record hash of the Express records.
  - growthbook (Express 4, 3,025/3,059 +overlay) is never run (`JS_CORPORA_javascript-ext-express=verdaccio`, snapshot :48).
  - Slice 3 changes `tools/corpus.py` (`LANGS`, `EXT`, `files()`), which regress-python, -java and -javascript call (Makefile:320, 369, 461), but slice 3 is not a diff slice.
  - C99's "drift step holds every committed generated file" is not true: `drift` (Makefile:63-65) compares committed files with a fresh regeneration, so a moved-and-regenerated Go/Java/JS rule passes. express-map C79 (1) and C81 (2) added an explicit "nothing moved" `git diff` for this reason.
  - Nothing checks that slice 1 (0)'s baseline is taken on e4e31fb's code.
- **Failure:** slice 4's recall change (`#literal`, `skip_literal` and the overlay refusal become `js or php`, C54) or its compose `shown()` change (03:212) could move Express recall, claimed or C9 lines, or JS `source-sink` lists, with an empty diff. A slice-3 `files()` regression surfaces only at slice 4.
- **Fix:** extend `php-map/evidence/regress-snapshot.sh` to:
  - append the `javascript-ext-express` block lines and `sha256` of `source-sink-map.txt` and `source-sink-overlay.jsonl` for pm2 and verdaccio;
  - add slice 3 to the diff slices;
  - in every slice, run `git diff --exit-code e4e31fb -- rules tests/*/generated coverage ':(exclude)rules/php' ':(exclude)tests/php' ':(exclude)coverage/php-*'` plus `git status --porcelain` over the same paths;
  - guard slice 1 (0) with `git diff --quiet e4e31fb -- . ':(exclude)docs/plans/php-map'`;
  - state growthbook as a C99 limit, or rerun full `make regress-javascript` once at slice 16 against express-map slice 12's lines.

**R4-5 · MAJOR · Coverage · slice 1 Exact files (`Makefile` … `GO_RULES` filter), 04:18; P72 "red first" (03:332)**
- **Evidence:**
  - 03:78 lists `tests/tools/test_regress_javascript.py` as changed "plus the `GO_RULES` red line".
  - impact-3.md:145 says "Red line: add `"php"` to `RULE_DIRS` (:16), subtract it at :67, and assert no `rules/php` in E43" (test_regress_javascript.py:16, :67).
  - No slice's Exact files and no `PHP_SHARED_TESTS` list (C100) names that file.
  - impact-3.md:130 says the filter "is a no-op until `rules/php` exists", and a stray `rules/php` in the Go scan gives "no points on `.go` files", so the record hashes of the C99 snapshot cannot detect a broken filter.
- **Failure:** the filter lands in slice 1 untested. Its only red test (P72, slice 5, in `test_regress_php`) comes after it, not first. E43 (`make -n regress`) changes when slice 5 appends `regress-php`, in a file no slice may touch.
- **Fix:**
  - add `tests/tools/test_regress_javascript.py` to slice 1's Exact files and to `PHP_SHARED_TESTS`, with the RULE_DIRS/E43 red line before the Makefile edit;
  - also list it in slice 5 for E43 under `regress-php`.

**R4-6 · MAJOR · Risk order · slice 6 outcome and witness (04:23, 04:172-178); C46, C65**
- **Evidence:**
  - Slice 6 maps "every surface function and method". After C71 and C80, the only guard is `p1` on unqualified class branches (03:115).
  - C65 (03:20) says "C46's synthetic scan runs with them… the guards are dropped first".
  - Least confident 2 (03:390) relies on "P32 measures the guard's cost over the whole corpus".
  - The witness greps a hand-written `- synthetic:` line (04:174). No command runs the scan under `limit.py` with `SCAN_FILES` and `--timeout 0`. No line records C46's "recall cost" of a fallback (02 C46).
  - `FORMS` cannot express C46's last resort ("one alternation rule per role").
- **Failure:** the guard's cost is never exercised, so "drop guards first" is decided on a scan with zero guards. The `FORMS` value shown to the user rests on an unverifiable line.
- **Fix:**
  - include every class, interface, superglobal, construct and stream row in the synthetic map;
  - have `synthetic-map.py` (or a make target) generate it into `scan-results/php-map/synthetic/`, scan Cacti under `limit.py --seconds $(SCAN_SECONDS_cacti or SCAN_SECONDS)`, and print the `synthetic:` line the witness greps from its stdout;
  - add a recall-cost line when a fallback is taken;
  - state that needing the last resort is a STOP and replan.

**R4-7 · MAJOR · Verifiability / Sizing · C100 (04:8) with measured rows P32, P47, P54, P69, P75**
- **Evidence:**
  - C100 makes every 03 row a `test_PHP_P<N>_` method.
  - The witness then requires zero PHP-row `skipped` in every `make php-test` (04:55).
  - P54 is "network, measured" (03:314). P47 runs the oracle on both corpora. P32 is the synthetic Cacti scan. P75 is "`make regress-php` … read by hand" (03:335).
  - `make php-test` runs all modules (C100), so slices 6, 15 and 16 rerun the network fetch, the synthetic scan and the full regress. `make check`'s `unit` (Makefile:69-70) discovers them too, against "no network" (Makefile:1-2).
- **Failure:** this makes for slow, shared-machine-hostile witnesses, and a network dependency in `make check` unless these rows skip there. P75's "read by hand" cannot be a unit assertion.
- **Fix:** add a C-row naming P32, P47, P54, P75 (and P69's corpus half) as measured rows:
  - witnessed by their slice commands and slice-N.md lines;
  - test methods, if any, skip unless `PHP_MEASURE=1`;
  - excluded from the no-skip grep outside their own slice.

**R4-8 · MAJOR · Hard bar / Foundations · slice 3 witness 04:133-135; slice 5 regress wiring**
- **Evidence:**
  - 03:154 says `--scan-dirs` "names that corpus's deps tree and FreshRSS's four libraries".
  - probe-3.md:218 measured FreshRSS with "no `scanDirectories` except FreshRSS's four libraries".
  - No row says where that list lives. It is not in the Makefile contract (03:222-231) or corpus.yaml (03:216). Slice 3's P47 command passes no `--scan-dirs`.
- **Failure:** the regress may analyse FreshRSS without its libraries. Lib-typed receivers then go unresolved, oracle sites drop, and +overlay recall is inflated against C5's bar, with no witness noticing. P47 also measures a configuration the regress does not use.
- **Fix:**
  - add a C-row fixing the source (e.g. a `scan:` list in corpus.yaml or `PHP_SCAN_DIRS_<corpus>`);
  - pass it in slice 3's P47 line;
  - extend P72's dry run to assert each corpus's `--scan-dirs`.

**R4-9 · MAJOR · Risk order · slice 7 feasibility (04:24, 04:185); C98**
- **Evidence:**
  - C98 requires "the share of oracle sites in shapes the map claims".
  - The PHP oracle's site line is `<id>\t<file>\t<line>\t<form>` (03:155), with no shape tag (Express had `shape=`; Makefile:605-607). No 03 contract or slice defines how `feasibility.py` computes it.
  - Its recall uses the seed map, "a few entries per form" (C104).
- **Failure:** GO/STOP rests on an undefined number and on a handful of ids.
- **Fix:**
  - define the claimed share as the oracle sites the slice-6 synthetic map hits map-alone;
  - run the synthetic scan on FreshRSS too;
  - print synthetic map-alone recall beside the seed lines.

**R4-10 · MAJOR · Verifiability · reads check, 04:87-89 (C105)**
- **Evidence:**
  - `jq … "$f"` on a missing or renamed `source-sink-overlay.jsonl` only writes to stderr, so `/tmp/php-ss.tsv` is empty and `comm … | wc -l` prints 0 (a vacuous pass).
  - `@tsv` doubles backslashes, while feed writes escaped names such as `\u003c…` and `\u202e` (C59, 03:14), so a correct `- read:` line never matches.
- **Fix:**
  - `test -f "$f" || echo "missing $f"`;
  - use `jq -r '[...] | join("\t")'`;
  - print `wc -l < /tmp/php-ss.tsv` into slice-N.md.

**R4-11 · MAJOR · Sizing · slice 8 (04:25), C105 vs C96**
- **Evidence:**
  - census-3.md:24, 34-35: Cacti has 93 non-print and 118 print-only scopes; FreshRSS 19 and 9.
  - Superglobals and echo/print are both group (1), so most of them enter `source-sink` in slice 8.
  - C105 says the print-only scopes are "listed apart", yet its witness requires a `- read:` line for every +overlay function. C96 only promises to "show" them.
- **Failure:** slice 8 carries roughly 150+ hand reads beside the largest classification group, or C96 and C105 conflict at presentation.
- **Fix:** add a C-row deciding whether print-only scopes need individual reads.
  - If yes, split echo/print classification (and its reads) into its own slice.
  - If not, exclude a user-confirmed `print-only.tsv` from the comm.

**R4-12 · MINOR · Coverage · Exact files Makefile items**
- Slice 2 changes `test_validate.py` but lists only `PHP_TEST_MODULES`.
- Slice 3 creates `test_oracle_php` and changes `test_corpus.py` but lists only `PHP_ORACLE` (04:20).
- Slice 5 creates two modules without `PHP_TEST_MODULES`.
- **Fix:** list `PHP_TEST_MODULES`/`PHP_SHARED_TESTS` where C100 requires the join.

**R4-13 · MINOR · Verifiability · hand-entered measurement lines (C103 04:72-73; slice 3 04:139; slice 5 04:163)**
- Oracle seconds, RSS, recall F/T and load are greps of slice-N.md text. 03's `regress-php` prints no oracle seconds (03:248), and slice 5 has no command producing "Cacti with dependencies" RSS.
- **Fix:** `regress-php` prints `  oracle s:`/`  scan s:` lines, as JS prints `scan s:` (Makefile:481), and the witnesses parse those from `/tmp/php-regress.txt`. Slice 5 gets a `/usr/bin/time -l` oracle command with `--scan-dirs .php-deps/cacti/pkgs`.

**R4-14 · MINOR · Sizing · slice 1, Least confident 1**
- If the autoloader fallback (a PHPStan rule over the stubs, 03:389) is taken, slice 1 needs slice 3's `bootstrap.php`, `src/` and `phpstan.neon.tmpl`, none of which is in its files.
- Slice 1 also carries the reviewed `paths.tsv` (C45: every stream-opening function, method and constructor) and the 199-row table.
- **Fix:** a stop rule. Probe the autoloader first; a fallback replans slice 1 with the user.

**R4-15 · MINOR · Coverage · slices 9–14 depend on "the user's answer"**
- None lists `04-slices.md` for the C-row recording it (express-map C80 (4)).
- **Fix:** add it, as express slice 7 did.

## Answers to the six questions
1. **Witnesses against the code.**
   - Each direct witness fails at fc84c38, since no target, module, corpus entry or map exists yet.
   - These match the code: `corpus.py fetch <names>` (fetch-corpus.sh → `corpus.py fetch "$@"`, nargs `*`), `files NAME --refused` (corpus.py:245-247), `coverage.py --list` (`sid\tkind`, coverage.py:91-94; `cut -f1` is right), and `make -pn` lines (GNU Make 3.81 prints `NAME = v`, matched by `:?=`).
   - The slice-6 f-string with `\"` is valid on the venv's Python 3.14.7.
   - Two witnesses can never pass (R4-2). Slices 3, 5 and 6 measurements are hand lines (R4-6, R4-13), and the reads check can pass vacuously (R4-10).
2. **Row assignment.**
   - Every row is assigned: P1–P87, P4b and P33b.
   - Repeats: P75 (5, 16) is explained by C106 (4), P47 by C106 (2), and P76 (15, 16) is harmless.
   - Files vs rows: R4-1 (P5) and R4-12.
3. **Ordering.**
   - The surface, tables and stub reader are all in slice 1; P46, P47 and corpus.py are together in slice 3; P63 and feed in slice 4; the seed map comes after the slice-2 forms.
   - Breaks: P5 (R4-1) and the `GO_RULES` red test (R4-5).
   - stubs.php's TSV writer is replaced in slice 3; P81 still holds in slice 1.
4. **Guarding other languages.** Go, Python and Java are fully guarded (stdout plus record and compose hashes, js-map snapshot). The gaps are in R4-4 and R4-5: Express recall and C9 lines, JS compose output, growthbook, slice 3, and generated-file immutability.
5. **Classification witnesses.**
   - The seed markers (exact-id exclusions enforced), the per-group decided count, the `class-groups.tsv` reproducibility, exact cover and the group set, and the recall watch are sound.
   - The reads check needs R4-10, and sizing needs R4-11.
   - Cosmetic: `tr '\n' ' '` prints a trailing space.
6. **Deferred invariants.** `rule-id-alphabet`, `file-text-hides-no-point`, `guards-bounded`, `surface-text-escaped`, `no-corpus-code-runs`, `file-from-analysis`, `stub-by-prefix`, `one-site-rule`, `php-only-output` and `deps-digest` close where their code exists. Three do not (R4-3).

## Checked, no finding
- The threat model is supplied and mapped: TPH1–TPH4, TPH11, TPH14 and TPH15 to slice 3; TPH6–TPH8 to slice 4; TPH9, TPH10 and TPH13 to slice 2; TPH12 to slice 1. The one gap is the slice-5 TPH11 scope (R4-3).
- The `unittest -v` line format and the `P4` vs `P4b` regex are correct.
- The baseline counts (4 `exit=0` lines, 3 hashes) match the snapshot scripts.
- The slice-1 surface row greps fit the `id\tkind\t…` format.
- The C103 time-watch Python fails closed when its line is missing.

## Limitations
- SMTC is unhealthy and the caller asked for native tools only, so no SMTC leg was run. **SMTC receipt:** none run (refused by caller policy). The evidence comes from native `Read`, `grep`, `sed` and `git` over the files cited, so the tier is Manual for code claims and Structural for ordering.
- I ran no make, test, scan or php. The Make 3.81 `-p` format and Opengrep's `--test` behaviour are from reading, not running.
- I did not read probe-6.md, threat-model-2.md, red-team-3.md, impact-1.md or impact-2.md in full; I read only the 03 rows that cite them.
- I read 00-status.md as it is in the working tree; it differs from fc84c38 by one line.
- The finding count goes over this agent's six-finding format because the caller's packet asked for every finding. R4-1 to R4-6 are the primary six.
