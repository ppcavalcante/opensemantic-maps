# red-team-3: PHP map program design
<!-- Returned by sf-red-team (agent a673f80139d42b51e), 2026-11-11, on 03-program-design.md at 9d8a482. Adopted as C79-C92 in 03-program-design.md. -->
**Verdict: REVISE**

The design cannot be approved as written. No finding is a BLOCKER: every gap below has a small, local fix. But there are nine MAJOR findings. One leaves the oracle unable to read its own inputs under the C73 jail (R3-1). One guard silently drops valid points (R3-2). Four make the oracle and the map define a site differently, so recall would measure that difference rather than the map (R3-3 to R3-6). Two make hard-property checks pass vacuously (R3-7, R3-8). One leaves a gap in the `.git` digest (R3-9).

Review: independent · Tier: Manual (native read only; SMTC unhealthy per packet) · Subject: design `docs/plans/php-map/03-program-design.md`=ab0d7db09b6528075d9144ede3478b374d2b1002793f4f768a204641f4db576f; `02-architecture.md`=945c1cc591c29356fac85b1b5dbab0046b51627fba4958da69c69fae43e28da7; `evidence/threat-model-2.md`=sha256 of the pre-release text, withheld (HEAD 9d8a482) · Threat model: MODELED (supplied: threat-model-2, applied below)

## Findings (most severe first)

**R3-1 · MAJOR · C73 (1), the `launch.py` contract (03:129-149), C43, C45**
- **Evidence:**
  - C73 (03:28) copies only `bootstrap.php`, `src/` and `stubs.php` into `<run>/ext/`. It shrinks the oracle's jail to {corpus root, `.php-deps/<corpus>`, phar, run}.
  - The extension still needs files outside that jail:
    - C43's module table (C76 (1): "the next segment maps through C43's table"; C43 02:39 says the oracle checks the table's sha256 header);
    - C45's `path=` details, which only the surface (`--surface S` = `coverage/php-api-surface.txt`, 03:133) carries;
    - the stream supplement, for C34's longest-prefix match;
    - `removed=`, for `removed-at-phpversion`.
  - All of these live in `tools/oracle/php/` or `coverage/` (03:40, 03:115).
- **Failure:** in slice 2, `file_get_contents` of the table or surface fails under `open_basedir`.
  - Best case, the run fails.
  - Worst case, an empty table makes every built-in `not-kept-extension` and recall runs on near-zero sites.
  - No P-line checks the oracle side of C43's hash (P11 checks `surface_php.py` only).
- **Fix:**
  - `launch.py` checks the sha256 headers of `modules.tsv`, the supplements and the surface (or an extract of just the `path=`/`removed=`/stream rows), then copies them into `<run>/ext/`. The extension reads only those copies.
  - Add a P-line: a tampered table makes `launch.py oracle` exit before php starts.
  - Extend P80: a read of `tools/oracle/php/modules.tsv` fails.

**R3-2 · MAJOR · C71 (03:26), `lang/php.py` item 3 (03:97), P78 (03:317)**
- **Evidence:**
  - `p1` is a whole-file `pattern-not-regex`. It "drops every match inside the regex's match" (probe-2 §7, 532:459).
  - The probed rule applied it rule-wide to `new PDO(...)` (`probe-2/q7/rule.yaml:41-47`).
  - The design attaches `p1` to the class rule, which also holds the `new \T(...)` and `new class(...) extends \T` branches.
  - In `namespace App;` with no `use PDO`, `new \PDO(...)` is the global class, which is how namespaced code normally writes it. The guard drops it.
  - No q7 fixture had a fully qualified `\PDO` (`nsnouse.php` and `nsuseother.php` only mention it in comments). P78 (d) tests only the unqualified `new PDO`.
  - This breaks the design's own invariant (03:338) that no file text "removes a point PHP's resolution reaches".
  - FreshRSS and Cacti are mostly global-namespace code, so recall can never show the loss. That is exactly a check passing vacuously.
- **Fix:**
  - Put `p1` inside the unqualified `new T` and `extends T` branches only, never rule-wide.
  - Add P78 (e): `namespace App;` with `new \PDO($d)` → ruleid.
  - Add P78 (f): a license docblock plus `declare(strict_types=1);` before `namespace App;`, with no `use` and `new PDO` → ok. This proves the first-statement prefix really skips comments and `declare`.

**R3-3 · MAJOR · C63 / C41 echo-print guard (03:18; 02:37)**
- **Evidence:**
  - The map's guard is `metavariable-pattern` with `pattern-not: '"..."'`. String-literal patterns match the engine's constant-propagated values: probe-2 §3 shows `include "..."` removing `LIB` (a top-level `const`), `$p = 'x.php'; include $p` and `'a' . 'b.php'`, each marked "(folded)" (probe-2:220, 234, 235).
  - So `$s='lit'; echo $s;`, `echo 'a' . 'b';` and `const C='x'; print C;` get no map point. The oracle's rule ("not a plain string literal") makes each of them a site.
  - C63's "`print CONST;` is a site on both sides" was measured only on an undefined constant (`probe-2/q1/esc.php:11`, `X_CONST` is defined nowhere).
- **Failure:** on Cacti's 4,882 `Print_` nodes (probe-3 §5), every folded operand becomes a map-alone miss that the overlay cannot recover. Recall then measures folding, not the map.
- **Fix:** pick one rule and use it on both sides.
  - Either set `options: {constant_propagation: false}` on the echo/print rules (probe it),
  - or make the oracle skip an operand whose form is in C62's engine-propagated set: a literal, a local variable assigned a literal, a top-level `const`, a `self::` constant, or a concatenation of these.
  - Add those three lines to P23 and to the oracle test of R3-4.

**R3-4 · MAJOR · C41 / C63 write set (the `launch.py` "Uses" line, 03:148); the invariant at 03:333**
- **Evidence:**
  - The oracle's write set comes from `Assign`, `AssignOp` and `Unset_` nodes (probe-3 §5, 297:161).
  - The map also excludes `$L = &$R` targets and destructuring targets (probe-2 §2 `all-sg`, 532:150-156, 167-171).
  - PHP-Parser's `Expr\AssignRef` is a separate class from `Assign`. A `List_`/`Array_` target has no single "root variable".
- **Failure:**
  - `$_SESSION['a'] = &$v;` and `[$_SESSION['p'], $y] = …` become oracle sites with no map point.
  - None of this is tested. P22 and P23 are map-side rule tests only, and P38 has one `$_GET` ref. No P-line runs the probe-2 q1/q2/q2b fixtures through the oracle. Only the include half of the invariant at 03:333 is checked (P41).
- **Fix:**
  - Add `AssignRef` to the write set, and descend `List_`/`Array_` items on the left of an assignment.
  - Add an oracle P-line that runs probe-2's q1, q2 and q2b fixtures. Expect exactly P22/P23's ruleid lines, plus the folding lines from R3-3.

**R3-5 · MAJOR · C61 (03:16), P41 (03:280) against P28 (03:267)**
- **Evidence:**
  - The map gives a point when the operand contains a `$`-variable, a call other than `dirname`, a static call or a method call (probe-2 §3).
  - The oracle's `#literal` is a whitelist of leaves: string literals, `__DIR__`, `__FILE__`, a bare constant name, `self::`/`static::` constants and `dirname(...)` of those, joined by `.`.
  - These are not complements.
    - `dirname(__DIR__, 2) . '/d.php'` (q3 line 19) has an integer argument. That is not a leaf, so the oracle makes it a site. P28 marks it ok, and P41 requires `#literal` "exactly on the operands P28 marks ok". **As written, P41 cannot pass.**
    - These operands are also oracle sites with no map point: `Cfg::DIR . '/x.php'`, `parent::BASE`, `__CLASS__`/`__NAMESPACE__`, `PATHS['x']`, a ternary of constants.
    - `\dirname`/`DIRNAME` (lines 37-38) need case-insensitive, `\`-tolerant name matching, which C61 does not state.
- **Fix:** define the oracle's `#literal` as the exact complement of the map's triggers. An operand is literal when it contains no `Variable` (including `$this` and static properties), no `FuncCall` other than `dirname` (case-insensitive, `\` optional), no `StaticCall` and no `(Nullsafe)MethodCall`. Add `Cfg::DIR .`, an integer `dirname` level and a ternary of constants to P28 and P41.

**R3-6 · MAJOR · C44 / C54; `Index.subclasses` (03:91); item 3 (03:97); P33 (03:272) against P8 (03:247)**
- **Evidence:**
  - Typed forms branch over the whole `bases=` closure, with no skip for a subclass that redeclares the member. Java's generator skips mapped overrides (`generate.py` `bind_entries`, C27(3)) and its recall gives hierarchy credit.
  - PHP drops hierarchy credit because "one site has one id" (C54).
  - PHPStan spells a call on a redeclaring stub subclass at that subclass (`getDeclaringClass`, probe-3 §4/§6).
  - The plan contradicts itself: P8 says `SplTempFileObject.fgets` is redeclared, yet P33 expects the `SplFileObject.fgets` entry to fire on a `SplTempFileObject $f` receiver. The oracle would put that site at `SPL.SplTempFileObject.fgets`.
- **Failure:** every such point counts as an over-match for the base entry. If the override is mapped, the line gets two points.
- **Fix:**
  - Make it `subclasses(T, m)`: stop at a subclass, and its descendants, whose surface has its own row for `m`, mapped or not.
  - Fix P33's expectation, or add P33b with a redeclared member.

**R3-7 · MAJOR · C72 (03:27), P30 (03:269), P79 (03:318)**
- **Evidence (linearity):** C72 allows "possessive *or* bounded" quantifiers in the `use` clause. Possessive quantifiers stop backtracking inside one attempt, but the whole-file `(?!.*^[ \t]*use…)` lookahead still starts a fresh forward scan at every `use` line. With U `use` lines and no `;`, that is O(U·N), which TPH10's own `(?:[^;,]*+,\s*+)*+` suggestion does not avoid.
- **Evidence (P30):** P30 checks the generator against its own shape rule, so it is tautological.
- **Evidence (P79 cannot fail):**
  - C71's form fails at offset 0 unless the file starts `<?php` … `namespace X`. None of P79's three files (blank lines, `use a,` lines, one long line) does, so the expensive lookahead never runs.
  - The files also contain no `new PDO` site, so "same points as guards off" is 0 = 0. The engine's rule prefilter probably skips them too.
  - The `use` file without `;` does not parse.
- **Fix:**
  - Require a bounded `use` clause (e.g. `[^;]{0,4096}`) and say so in C72.
  - Rewrite P79's files as valid PHP: `<?php namespace App;` + `/*` + 50,000 `use a,` lines + `*/` + `new PDO($d);`, and the same for blank lines and one long line.
  - Expected: under the bound, and the same points as that file without the comment.

**R3-8 · MAJOR · P46 (03:285) with C75 (1); P36 (03:275); P74 (03:313)**
- **Evidence:**
  - **P46 is a tautology.** C75 defines an error file as "a listed file with no `#file` line". So "`#file` = listed − error files" holds by construction. It can fail only on a non-listed `#file`, which C33 already refuses.
  - **P36 cannot fail.** Its symlinked scan dir is refused by C78 (2)/P85's `os.lstat` walk before php starts, so "no site or fact" holds trivially. Its `include '/etc/hosts'` is stat'ed only by `include.fileNotFound`, and that rule never runs under `customRulesetUsed` (probe-3 §2). P36 passes with or without `open_basedir`.
  - **P74 accepts both outcomes.** "Passes with `PHPRC` stripped … or refused" contradicts P34 and the contract (03:139: exit 2).
- **Fix:**
  - P46: check against an independent source. The listed files without `#file` must equal the JSON `files` keys carrying parse identifiers plus the files counted as internal errors, and `error-file` must equal that count.
  - P36: test the jail through P80's extension seam, with reads of `/etc/hosts` and of a file outside the run directory, expecting failure.
  - P74: expect exit 2 only.

**R3-9 · MAJOR (defence in depth) · C73 (3) (03:28), P74**
- **Evidence:**
  - The digest covers only `.git/config`, `hooks/` and `info/`.
  - The jailed process can write `.git/commondir`. Git then reads `config`, `hooks` and `info` from the directory it names (gitrepository-layout).
  - `corpus.py` overrides only `core.fsmonitor` and `core.hooksPath` on the command line (`tools/corpus.py:108-113`). Its own comment says repo-local filter drivers still run inside `git status`.
  - A commondir config holding a `filter.*.clean` driver, an attributes line and one touched file therefore runs unjailed at `corpus.py verify`. The digest still matches.
- **Fix:** digest every path under `.git/` except `objects/` (top-level listing, `commondir`, `config.worktree`, `HEAD`, `packed-refs`, `info/`, `hooks/`). Add a P74 case that writes `.git/commondir`.

**R3-10 · MINOR · C67 (03:22)**
- **Evidence:** C67 counts a function whose BetterReflection source is a deps polyfill as `shadowed`. Cacti's scanned Symfony polyfills declare `mb_*`, `str_contains` and others (threat-model-1:153). At `phpVersion` 8.6 PHP calls the built-in, and PHPStan itself says built-in (probe-3 §4, contradiction 5).
- **Failure:** those uses leave recall's denominator, and every map point on a mapped polyfilled name counts as an over-match.
- **Fix:** count `shadowed` only for an unconditional declaration. Otherwise count it as a site, or under a separate `polyfilled` count.

**R3-11 · MINOR · C69 (03:24) against the overlay contract (03:151-161)**
- **Evidence:** C69 calls `new Minz_Pdo(…)` → `PDO.PDO` an "overlay-only site". But the overlay matches only `$V`/`$V->$Q` receivers from C36 facts, and a `new` has no receiver.
- **Failure:** neither side can reach it, so it is a permanent +overlay miss.
- **Fix:** add a class-name fact plus a `new $C(...)` + `(?i)^\\?Name$` overlay form, or record it as a miss on both sides.

**R3-12 · MINOR · C34 / C18 against item 5 (03:99)**
- **Evidence:** the oracle chooses the longest stream prefix. The map emits `(?i)^<url>` per entry, with no exclusion of longer sibling rows.
- **Failure:** if the supplement holds both `php://` and `php://input`, one line gets two points and one of them is an over-match.
- **Fix:** add a negative lookahead for longer siblings. Also add a concatenation, a nowdoc and a local-variable line to P29 and P42 (C62 lists these forms; no map-side test covers them).

**R3-13 · MINOR · unmarked amendments**
- C68 changes C43's "202 directories" to 199, and C41/C43's `_superglobals.php` to `.stub`, without "Amends C43/C41".
- C78 (2) replaces C33's `git ls-files -s` link check without "Amends C33".
- **Fix:** add the "Amends" markers.

**R3-14 · MINOR · C73 (2)**
- **Evidence:** `ffi.enable=0`, `enable_dl=0` and `disable_functions=…,putenv,dl,mail,mb_send_mail` were measured on the bare CLI only (probe-5:22, "no PHPStan in the process").
- **Failure:** an unguarded `putenv` in PHPStan or Symfony Console would make every run fatal.
- **Fix:** make the first slice-2 step a P47 run with C73's exact line, before anything depends on it.

## Answers to questions 1–6
1. **Vacuous or tautological checks.**
   - Vacuous: P79, P36, P46 and P74's "or" (R3-7, R3-8). P30's linearity half only repeats the generator's own shape rule.
   - Missing: oracle-side tests for echo/print and superglobals (R3-4).
   - Every other P-line is red today because its source does not exist yet (files absent at 9d8a482), and each can fail once implemented.
2. **C61–C65 and C71–C72 against probe-2.**
   - Line by line they match: P22 = q2 lines 7–10, 14, 17, 18, 21, 22; P26 = the q4 table; P27 = q6; P28 = the q3 `dynamic` column; C65's 1.9× and 2.5–3.6 ms figures.
   - The exceptions: C61's leaf prose (R3-5), C63's folding claim, which was never probed (R3-3), and C64's `null|T` order, also not probed.
   - C71's first-statement `p1` is expressible as one PCRE `pattern-not-regex`. It is linear only with a bounded `use` clause, not with possessive quantifiers alone (R3-7), and it must be scoped per branch (R3-2).
3. **Can PHPStan still run under C66, C73 and C75?**
   - Yes for PHPStan's own needs. The only reads outside the jail measured are `realpath`/`is_file` probes that give warnings and change no output (probe-3 §2). The `-a` file in `<run>/ext` is inside the jail, and `-a` runs before container compilation (probe-3 §4).
   - No for our extension's inputs (R3-1).
   - C73's flags have not been run with PHPStan (R3-14).
4. **Same site rule on both sides?** No, in four places: echo/print folding (R3-3), the superglobal write set (R3-4), include leaves (R3-5) and redeclared members (R3-6). R3-10 and R3-11 add smaller gaps.
5. **Ordering.** No finding. C51's single scan comes after the oracle and the overlay. The `.git` digest is taken before the oracle and compared before the first later `git` call. `phpdeps verify` runs before the oracle. The refused-path count is appended after the oracle, as in JavaScript's flow.
6. **Effect on Go, Python, Java, JavaScript or Express output.** No finding.
   - `rule_id` stays keyed on `lang`, and only `javascript.py` defines `rule_id_part`.
   - `GO_RULES` excludes `rules/php`, which today does not exist (P72).
   - The `feed`, `recall` and `compose` changes are gated on `PHP_EXT` or `lang` (impact-2 H1–H5 are all adopted).
   - `corpus.yaml` must land with `LANGS` (impact-3).

## Checked, no finding
- Coverage, dependencies, risk order, foundations and sizing: clean, apart from the findings above.
- C50 (encoder move), C51, C52 and C53 against `recall.py:399-426` and `:615-648`.
- C56–C60, C66 against probe-3 §1–§3, C70/C77 against signature-check, C74, C76.
- Threat model: every TPH9–TPH15 decision maps to a P-line. The gaps are R3-2, R3-7, R3-8 and R3-9.

## Limitations
- Nothing was run (packet constraint). SMTC was not used (unhealthy), so the tier is Manual.
- Taken from general knowledge, not measured:
  - that string-literal patterns match constant-propagated values inside `metavariable-pattern` (R3-3; inferred from probe-2 §3);
  - the engine's rule prefilter and its behaviour at the PCRE match limit (R3-7);
  - git's `commondir` semantics (R3-9);
  - whether phpstorm-stubs actually redeclare mapped members in subclasses (R3-6 rests on the plan's own P8);
  - whether PHPStan or Symfony call `putenv` without a guard (R3-14).
- SMTC receipt: no legs run. They were refused by the packet constraint ("SMTC is unhealthy… use native tools only"). Native reads only: the 02/03 design documents, probe-2/3/5, threat-model-2, impact-1/2/3, and `generate.py`, `recall.py`, `corpus.py` and `Makefile` at HEAD 9d8a482.
