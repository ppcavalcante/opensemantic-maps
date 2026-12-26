## Delivered

The bundled-rule cross-check for PHP is built and reads **0**: over `php/lang` at the pinned `f0a382de`, `crosscheck-php.py` finds no in-scope name the map cannot classify (C5 (4), C30). Every one of the 112 leftovers is disposed by hand in `crosscheck-names.md`. No map correction was needed, so `maps/php.yaml`, `rules/`, `tests/*/generated/` and `coverage/` are unchanged. No file under `build/` or `tools/` changed, so no signature changed; the Makefile only adds a test module.

```diff
+ docs/plans/php-map/evidence/crosscheck-php.py    the PHP cross-check, 838 lines (express's reader: -279 +584)
+ tests/tools/test_crosscheck_php.py               P76 as 22 test_PHP_P76_… methods
~ Makefile                                         test_crosscheck_php joins PHP_TEST_MODULES (C117)
+ docs/plans/php-map/evidence/crosscheck-names.md  one disposition line for each of the 112 leftovers
+ docs/plans/php-map/evidence/witness-16.sh        (Deviation 1)
+ docs/plans/php-map/evidence/slice-16.md
```

The run reads 34 rule files (`rules read 34, not PHP 0, not a mapping 0`), exits 0 in 2.20 s, and a second run printed byte-identical output:

```text
counts bound 248 unread 20 ambiguous 14 absent 78
in-scope names the map cannot classify: 0
```

**The 112 leftovers, by kind** (none an in-scope PHP API name the map cannot classify):
- **65 out-of-scope extensions** in `tools/oracle/php/modules.tsv`: 46 absent PECL names (Ev, event, memcached, yar, apcu, ssh2, yaml, ...), interbase (removed in 7.4), mcrypt's regex (removed in 7.2), `rar_open` and five Swoole functions, 18 unread PECL class members, and the ambiguous `$ANY->prepare` (the rule means EvLoop's).
- **13 names no stub directory declares**: fdf (6), xattr (5), `runkit7_import`, `rnp_ffi_set_pass_provider`.
- **19 framework, library or test names**: WordPress, Laravel, Twig, CodeIgniter, Drupal and Laminas escapers, Laravel's `Route`, PHPUnit's `assertTrue`, `include_safe`, `get_random_bytes`, and three methods written as bare calls.
- **2 constructs outside C4**: `isset` and `empty`.
- **13 ambiguous names**: 9 where the rule's own member is a candidate (each mapped or excluded), and 4 password methods md5-used-as-password's case-insensitive `password` regex takes through the callee text (all candidates excluded).

**How names are read, as measured on the pinned engine.** Patterns, negative patterns and the taint keys, sanitizers included, count; `pattern-regex` does not; `metavariable-regex` counts only in a name position. A name-position regex is anchored at the start only and case-sensitive, and a call head's regex is given the whole callee text, receiver included (`$pdo->exec`, `PDO::exec`), so exec-use's `exec|...` takes no method.

**Names a bug rule cares about that the map excludes.** Of the 248 bound names, 139 bind to mapped ids and 109 to excluded ones, plus 15 excluded candidates of ambiguous names. Each exclusion was decided and confirmed in its group's slice (C142-C149), and each reason still holds. What the queries lose:

| Excluded group (rule) | What the rule's question gets |
|---|---|
| 27 callable slots + 9 candidates (tainted-callable) | a sink point only at `call_user_func`, `call_user_func_array`, `forward_static_call(_array)`, `Closure::fromCallable`, `spl_autoload_register` |
| 27 string tests and transforms (tainted-session, base-convert, weak-crypto) | no sanitizer point; the rule's list is a taint heuristic (D18.6) |
| `$_SESSION` write (tainted-session) | no point for session poisoning |
| 31 file metadata probes (tainted-filename) | on a 7.4 runtime a `phar://` stat deserializes with no point |
| 14 `ftp_` remainder (ftp-use) | `ftp_connect` and the transfers are mapped |
| `curl_setopt` (curl-ssl-verifypeer-off, php-ssrf) | no point for `CURLOPT_SSL_VERIFYPEER => 0` or `CURLOPT_URL`; `curl_init` carries a URL given there |
| `escapeshellarg`, `escapeshellcmd` (both tainted-exec) | no sanitizer point; Judgement call 1 |
| 6 password functions + 6 methods (md5-used-as-password) | `password_hash` and `password_verify` are mapped |

## Proof

Witness of record: `witness-16.sh`, stages a and b, run on 2026-11-30 and 2026-12-01 after fix round 2 and the code review's SHIP.
- Stage a: the cross-check `exit=0` with the two lines above; every leftover disposed (`20 14 78`, `counts=0`, `0`); `make php-test` exit 0, PHP modules `Ran 141 tests`, `OK (skipped=2)`, shared modules `Ran 208 tests`, `OK (skipped=2)`, the 22 `test_PHP_P76_…` tests each `ok`.
- Stage b: `make check` exit 0, real 8,575.85 s, `Ran 862 tests`, `OK (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---` (slice 15's 840 plus 22; no fixture pair added). The immutability check gave diff=0 status=0 before and after.

Red, then green. Every P76 test was red first, e.g. the readings cap `AssertionError: 11709000 != 3903` (10.17 s), the callee-text fix `Lists differ: [... '$G~PDO::exec' ...] != [... '$H~\\$pdo->exec' ...]`, the run-wide cap `Tuples differ: (0, ...) != (2, '')`, and the compile budget `Slow not raised`. Final green: `Ran 22 tests`, `OK`.

**Reviews.**
- **code-review.** Round 1: FIX FIRST, 1 Major (a call head's regex read functions only) and 4 Minor. Fix round 1 overcorrected: it read false `$ANY->exec*` methods, because the engine gives a call head's regex the whole callee text (measured in `probe4/`). The re-check returned FIX FIRST on that; fix round 2 matched six callee spellings. Re-check: SHIP.
- **security** (bounded to two rounds). Round 1: FIX FIRST, 1 Major (the readings cap dropped) and 4 Minor. Round 2: FIX FIRST, 1 Major (the cap counted per rule) and 1 Minor (regex compile outside the budget). All fixed red first; no third round ran (the two-round bound), so round 2's fixes are checked by the code-review re-check and qa.
- **qa.** Pass 1: NOT VERIFIED on three text gaps: stale reader's-diff numbers, "Five tests" where there are four, and `assertTrue` cited at the wrong lines. Fixed as text, no script or map changed, so the witness stands. Pass 2: VERIFIED.

## Limits

What the 0 does not cover:
1. The 0 counts bound names with an unreviewed id and ambiguous names with an unreviewed candidate; the map has 0 unreviewed, so the 0 rests on the 112 hand dispositions. `php/laravel`, `php/symfony`, `php/wordpress-plugins` and `php/doctrine` are not read (C30).
2. Python's `re` reads a name-position regex, not the engine's PCRE; agreement on every form is not measured. Matching and compiling share a 30 s budget; a regex is capped at 256 bytes.
3. Readings are textual: bindings and metavariable values are rule-wide, and a name in a comment inside a pattern would be read.
4. Method readings try `$x->m`, `$this->m`, `$x?->m` and three `C::m` forms; a regex naming another receiver (`\$pdo->exec`) reads an absent name. No rule at the pin does.
5. Carried from Known limits Express (h): trees are not re-hashed, and there is no `GIT_CONFIG_NOSYSTEM` test. Express's tests of the size caps, header-size and hash mismatches, path alphabet, promisor remote and non-UTF-8 blobs are not repeated.
6. The framework attributions (WordPress, Drupal, Laravel, ...) were not checked against those projects' sources; each "no stub declares it" was.
7. The engine probes are scratch files in `scan-results/php-map/s16/`, not committed fixtures.

## Next

Slice 17 is completion (C5): every surface name decided, +overlay recall at least 90.0% on FreshRSS and Cacti with map-alone beside it, the floor printed, every new `source-sink` function read, the cross-check 0, no seed marker left, and the docs updated (`CLAUDE.md`, `docs/TOOLING.md`, `docs/BASELINES.md`, `docs/DECISIONS.md` D28, `docs/ENGINE-NOTES.md` §9c). It gets code-review. First, row 16 needs your answer on its 6 judgement calls, recorded as a C-row, as C149 recorded slice 15's.

**Call 1, your decision: a `sanitizer/escape-shell` facet now meets the two-language bar.** `roles.yaml` lets a facet added after the first map in when two languages exhibit it: PHP `escapeshellarg`, and Python `shlex.quote` (python.yaml L16621), `shlex.join` (L16620) and `pipes.quote` (L15659). Go, Java, JavaScript and Express hold no shell escaper. Caveat: `escapeshellcmd` does not stop argument injection (an input `--option=...` passes it), so it would not belong under the facet. The cost while it stays closed: `sink − sanitizer` lists every process-exec sink whose argument went through `escapeshellarg`. Opening it changes `schema/roles.yaml`, which revalidates every map, outside this plan's slices.
- **(a) Record it as a follow-up for after php-map; no change now.** Recommended: slice 17 is completion and docs, and the change touches every map.
- **(b) Open the facet now as a correction**, adding work to this plan before slice 17.
- **(c) Decline it**; the cost above stays.

**The other calls.**
- **2.** Which keys count: patterns, negatives and taint keys yes; `metavariable-regex` only in a name position; `pattern-regex` no. Reading every regex rule-wide (express-map C102) would turn the zero, false or null regex and `(?i)(select|...)` into names.
- **3.** Regex matching follows the engine as measured. Unanchored matching would add 30 names to exec-use's reading and 149 to weak-crypto's.
- **4.** An unbound receiver's member is ambiguous even with one candidate, as express's are; the metavariable name is the rule author's hint, not a type.
- **5.** Optional wording: `SPL.ArrayIterator.uasort`/`uksort`'s reason (the container's members) does not name the callable dispatch `standard.uasort`'s does. Same label, excluded. Recommended: leave it.
- **6.** The costs restated from earlier confirmed calls (the table above); none is re-opened.

Deviations, for the record: (1) `witness-16.sh` is outside row 16's file list; (2) `04-slices.md` is not edited in the slice; (3) the cross-check loads js-map's `crosscheck-javascript.py` by path, express's precedent, and neither earlier tool changed.

## Recommendation

Confirm calls 1-6, with call 1 recorded as a follow-up for after php-map and no schema change now, and continue to slice 17 (completion: C5 met, docs updated). The witness of record is green, code-review ended at SHIP, both security rounds' findings are fixed, and qa is VERIFIED. The decision is yours.

Status: slice 16 is done. It was committed in 71531b5, with its proof line in d8b7084, on branch `php-map`, pushed. The proof line records code-review=PASS and qa=VERIFIED.

Sources: `docs/plans/php-map/evidence/slice-16.md` (What was built, the reader's diff, Which keys count, The name forms, The cross-check on the pinned rules, Scope (C30), The leftovers, Names a bug rule cares about that the map excludes, Judgement calls 1-6, Limits 1-8, Deviations 1-3, Checks run here, tdd lines, Fix rounds 1 and 2, Witness of record, Reviews); `docs/plans/php-map/evidence/crosscheck-names.md`; `docs/plans/php-map/04-slices.md` (rows 16 and 17, Slice 16 interfaces, C102, C149); `docs/plans/php-map/00-status.md` (slice 16 proof line); `schema/roles.yaml` (extension rules); commits 71531b5 and d8b7084.

Confirm slice 16's judgement calls 1-6 (with call 1, the sanitizer/escape-shell facet, recorded as a follow-up after php-map and no schema change now) and continue to slice 17, or name what to change?
