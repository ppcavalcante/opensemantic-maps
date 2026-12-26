# threat-model-2: PHP map program design
<!-- Returned by sf-threat-model (agent a6b6d2038061a9b74), 2026-11-11, on 03-program-design.md at b1cfe31..0810cc7. Its proposed row numbers C70-C76 are renumbered in 03-program-design.md: C70 was already taken by Q20 (which settles TPH12), so TPH9-TPH15 land as C71-C76 (see ## Threat model there). -->

**Verdict: MODELED.** All 8 Gate 2 boundaries were rechecked, and I found 5 new ones (BPH9–BPH13). There are 7 retained threats, TPH9–TPH15, and each has a concrete mitigation and a verification property. Six of them must become C-rows (or a user decision) before Gate 3 is approved:
1. **TPH9, High.** C65's file-text guards let any repository hide sink and source points with comment text. Two comment lines (`namespace X` and `function exec(`) remove every global `exec(...)` point in a file, and a braced `namespace A {} namespace { new PDO(..) }` file hides `new PDO`. Proposed C70.
2. **TPH11, High.** The jail can write to the files that set up the jail. C66/C68's `open_basedir` includes `tools/oracle/php`, and Gate 3 put `launch.py`, `phar.lock`, `modules.tsv` and `deps/*.lock` there. The corpus `.git/` is also writable inside the jail. Any PHP code running in the jail can therefore escalate to unjailed execution on the next run. FFI (`ffi.enable=preload` is on in the CLI) bypasses both `open_basedir` and `disable_functions`. Proposed C72.
3. **TPH12, High, the user's decision.** C40's signature check is not delivered. `gpg` is absent, and the key is tied to PHPStan only through its bot account (research-3 UNKNOWN). P73's "tampered `.asc`" test is only a hash check. Either verify once at pin time or formally accept the risk. Proposed C73.
4. **TPH14, Medium.** The design names no reader for PHPStan's own output. Error-file and internal-error counts and the `#file` set would depend on parsing message text that corpus content can influence. Proposed C75.
5. **TPH10, Medium.** C65's whole-file guard regexes (`^\s*` and `[^;]*` inside a backtracking `.*` lookahead) are quadratic on hostile files. With `--timeout 0`, a scan of a hostile repository never ends. Proposed C71.
6. **TPH13, Medium.** The `lang/php.py` contract says every pattern token is fixed text or `re.escape`d text. In fact, class names are written literally (`new T`, `T::m`, `metavariable-type`, `extends T`, `{ ... T $P; ... }`). Nothing checks surface names against PHP's name grammar, and P31 as written cannot hold. Proposed C74.

Not blocking: **TPH15, Medium** (new P-rows and an exact-prefix rule for C67's membership test).

---

## Scope
- **Read in full:** `03-program-design.md` (C50–C69, the contracts, the call stack, P1–P77), `02-architecture.md` (C3–C49), `evidence/threat-model-1.md`, `evidence/probe-2.md`, `probe-3.md`, `probe-4.md` and `research-3.md`.
- **What I modelled:** only what Gate 3 adds or changes:
  - C66's launch line, C67's membership test, C68's stub reader;
  - C60's codeload hop, C57's name refusal, C58's floor reader, C59's escaping, C61's include leaves;
  - C65's guards, C64's literal class branches, the C40 signature check;
  - the launcher's reading of PHPStan's output.
- **How:** read-only. No source analysis of proposed code, nothing run, no `smtc`. Text derived from the corpora inside the evidence files was treated as data only.
- **Upstream gate:** `02-architecture.md` is present with C14–C49 resolved and C40 the user's. Gate 2 approval is taken from the packet.

## Entry points (new or changed at Gate 3; E1–E7 of threat-model-1 still apply)
- **E8:** PHPStan's `--error-format=json` stdout and its stderr (`display_errors=stderr`), read by `launch.py`.
- **E9:** the phar's internals outside `analyse`:
  - its Composer autoloader and the `.stub` text the stub reader reads (C68);
  - `PhpStormStubsMap`, found by scanning declared classes;
  - the BetterReflection file paths that C67 normalises.
- **E10:** whole-file corpus text, matched by C65's `pattern-not-regex` guards and read by C58's floor.
- **E11:** codeload's chunked HTTP/1.1 body (C60).
- **E12:** the `phpstan.phar.asc` file and where the signing key comes from (C40, research-3).

## Boundaries
| ID | Boundary | Status at Gate 3 |
|---|---|---|
| BPH1 | corpus + deps → PHPStan | changed by C66/C67/C69 → TPH11, TPH15 |
| BPH2 | lock → zipballs → phpdeps | changed by C60 → omitted item 1 |
| BPH3 | host → `php` process | changed by C66 (`-n` kept via `phpstan.restarted`, in-process via `disable_functions`) → TPH11 |
| BPH4 | phar → surface/oracle | changed by C68 → TPH13, TPH15 |
| BPH5 | supplements/surface → rule text | widened by C64/C24 literal class tokens → TPH13 |
| BPH6 | TSV → overlay, recall | C51–C54: nothing new beyond TPH6/C36 (P49, P55–P60) |
| BPH7 | corpus → engine → feed/compose/floor | C58, C59: omitted items 4, 5, 6 |
| BPH8 | bundled rules → cross-check | unchanged (P76) |
| **BPH9** | PHPStan stdout/stderr → `launch.py` → counts, `#file` | new → TPH14 |
| **BPH10** | corpus file text → C65 guard regexes in the engine | new → TPH9, TPH10 |
| **BPH11** | phar autoloader, `.stub` text, `PhpStormStubsMap`, BetterReflection paths → stub reader and membership → surface rows and site ids | new → TPH13, TPH15 |
| **BPH12** | jailed `php` → files it may write; native-code escapes | new → TPH11 |
| **BPH13** | GitHub release assets and key provenance → `phar.lock` | new → TPH12 |

## Assets
- A1–A6 as in threat-model-1:
  - A1: code execution and credentials on the host;
  - A2: recall integrity;
  - A3: surface integrity;
  - A4: anchor and `source-sink` integrity;
  - A5: confidentiality of host files;
  - A6: regress completing.
- **A7 (new):** the trust anchors: `tools/oracle/php/launch.py`, `phar.lock`, `modules.tsv`, the supplements and removals, `deps/*.lock`, and each corpus's `.git/config` and `.git/hooks/`.

## Retained threats (7 shown)

**TPH9: hiding points with file text through C65's guards.** High; A4 (A2 on pinned corpora only). BPH10. Tier: decision + structural.
- **Property.** Noninterference: text that does not change how PHP resolves a name must not remove a point.
- **Mechanism.**
  - `e4` is `(?msi)\A(?=.*^\s*namespace\s+[A-Za-z_])(?=.*^\s*function\s+exec\s*\().*\z`. `p1` is the `use`-based class guard. Both read raw text, not code.
  - A `namespace X` line and a `function exec(` line inside a block comment, heredoc or nowdoc satisfy `e4`. So does an un-visibility method in a namespaced file, which probe-2 §7 lists under "What the regex cannot see". `e4` then drops every `exec(...)` point in the file, although PHP falls back to the global `\exec`.
  - For `p1`, a fake `namespace` line in a comment hides `new PDO` in a global file. So does a real `namespace A {}` followed by a global `namespace { new PDO(..) }` block (probe-2 `braced.php:3`).
  - The cost is two comment lines, and it removes exactly the points that `source ∩ sink` and `sink − guard` join on, in any repository (C39). The oracle is not fooled, so only recall on the pinned corpora could ever show it.
- **Location.** `build/lang/php.py` forms 1 and 3 (C65), `FORMS["guards"]`.
- **Mitigation (proposed C70).**
  1. Drop `e4`. Functions keep C24's over-match as a known limit. In PHP, functions fall back to the global name, and file text cannot prove that a same-namespace function is declared. An extra point is the safe direction.
  2. Keep `p1` only in a form anchored to PHP's first-statement rule: from `\A`, the open tag, comments and `declare(...)` only, then `namespace <name>`. It must not fire when the file contains a braced global `namespace {` block. Classes do not fall back to the global name, so a real namespace as the first statement, with no `use T`, is exactly the shadowing case.
  3. C65's fallback order is unchanged: guards are still the first thing dropped.
- **Verification.** No comment, string, heredoc, nowdoc or braced global block removes a built-in point that PHP's resolution reaches.
  - **New P78:** `tests/php/guard-evasion.php` cases:
    - (a) a global file with a block comment holding `namespace X;` and `function exec(`, then `exec($c)` → ruleid;
    - (b) a nowdoc holding the same lines → ruleid;
    - (c) `namespace A {} namespace { new PDO($d); }` → ruleid on the global `new`;
    - (d) `namespace App;` as the real first statement, no `use PDO`, `new PDO` → ok.
  - P30 is extended: no function rule carries a file-text guard.
- **Evidence.** 03 C65 and `lang/php.py` items 1 and 3; probe-2 §7 (the `e4`/`p1` tables, "What the regex cannot see"); 02 C24.

**TPH10: quadratic guard regexes on hostile files.** Medium; A6, A4. BPH10. Tier: structural.
- **Property.** Complexity controlled by the attacker.
- **Mechanism.**
  - `\s` matches newlines. So `^\s*` at each line start can run across all the following blank lines, under a backtracking `(?s).*` lookahead. N blank lines cost O(N²) per guarded rule.
  - `p1`'s `(?:[^;]*,\s*)?` runs to EOF for each `use` line that has no `;`, which costs O(U·N).
  - About 1,000 guarded rules multiply this (probe-2 §8 extrapolation).
  - PHP scans run with `--timeout 0` (CLAUDE.md), so no per-rule timeout bounds it. Under regress, `limit.py` fails the corpus. A plain `tools/scan.sh` on a hostile repository does not end.
  - Whether the engine's PCRE match limit turns this into an error, and so a dropped guard or a dropped result, is not measured. P32 times Cacti only.
- **Location.** The guard text in `build/lang/php.py`.
- **Mitigation (proposed C71).** Write the guards in linear forms:
  - `^[ \t]*` for `^\s*` (the same meaning under `m`);
  - a lazy `[\s\S]*?` lookahead head;
  - possessive or bounded quantifiers in `p1`'s `use` clause (for example `(?:[^;,]*+,\s*+)*+`);
  - no unbounded quantifier that can span a newline nested inside the whole-file lookahead.

  The generator checks the shape of every guard it emits.
- **Verification.** Guard cost is linear in file size.
  - **New P79:** with the generated PHP rules, under `limit.py --seconds 120`, these files finish with the same points as with guards off:
    - a 2 MB file of blank lines;
    - 50,000 `use a,` lines with no `;`;
    - a 1 MB single line.
  - A structural property over every emitted guard regex.

**TPH11: the jail can write to its own trust anchors, and native code escapes it.** High; A1, A7, A2. BPH12, BPH3. Tier: structural + decision.
- **Property.** Isolation and ambient authority.
- **Mechanism.**
  - (a) `open_basedir` limits where PHP may read *and write*. It does not make anything read-only. C66 and C68 put `tools/oracle/php` in the jail, and Gate 3's Files list places these there: the unsandboxed Python `launch.py`, `phar.lock`, `modules.tsv`, `removals.tsv`, the supplements and `deps/cacti.lock`.
    - Any PHP running in the jail can rewrite them: the transferred phar (C40), a PHP-Parser or BetterReflection bug reached by corpus bytes, or a regression of TPH1.
    - It then gets unjailed execution as you on the next `launch.py` run, or re-pins the anchors.
    - The corpus root is in the jail too, so are its `.git/config` (`core.fsmonitor`) and `.git/hooks/`. The next `git` call by `corpus.py` would run them unsandboxed. Analysed files can also be changed between the oracle and the engine scan.
  - (b) `disable_functions` lists 8 process functions. With `-n`, `ffi.enable` defaults to `preload`, which enables FFI in the CLI. `FFI::cdef('int system(const char*);')` then bypasses both `disable_functions` and `open_basedir`. Probe-3 does not record whether FFI is among the 66 fingerprinted modules.
  - (c) `mail()` spawns `sendmail_path` from C, and `enable_dl` is on in the CLI.
- **Location.** `tools/oracle/php/launch.py` (the `oracle` and `stubs` lines), Makefile `regress-php`.
- **Mitigation (proposed C72).**
  1. `launch.py` copies `bootstrap.php`, `src/` and `stubs.php` into `<run>/ext/` (0700). `-a` and `open_basedir` name the run directory, never `tools/oracle/php`.
     - The oracle's jail becomes {corpus root, that corpus's own `.php-deps/<corpus>`, phar, run}.
     - The stub reader's jail becomes {phar, run}.
  2. Add `-d ffi.enable=0 -d enable_dl=0`, and add `dl,mail,mb_send_mail,putenv` to `disable_functions`. Record whether FFI is in `phar.lock`'s `-m` list.
  3. In `regress-php`, after the oracle and before any `git` command in that corpus:
     - compare a digest of `<corpus>/.git/config`, `.git/hooks/` and `.git/info/` with one taken before the oracle;
     - then run `corpus.py verify` (clean tree);
     - either failing fails the corpus. The deps digest trap stays.
  4. Record that `disable_functions` is the switch that keeps PHPStan in-process and a hardening layer. It is not TPH1's boundary.
- **Verification.** No PHP process started by `launch.py` can change a file outside its run directory without failing the run, or reach native code.
  - **New P80.** A test-only extension is passed through `launch.py`'s seam. It tries each of these, and each fails:
    - a write next to `launch.py`;
    - a write to `phar.lock`;
    - `FFI::cdef`, `dl('x.so')`, `mail()`, `putenv`.

    The sha256s of `launch.py` and the locks are unchanged.
  - P37 gains `ini_get('ffi.enable')==='0'`.
  - P74 gains: the oracle step writes `<corpus>/.git/config` → `<c>: corpus changed during oracle`, and the corpus fails.

**TPH12: C40's signature check is not delivered.** High; A1, A3. BPH13. Tier: decision + manual. Owner: you. Approval: not given.
- **Property.** Authenticity of the code that runs as you.
- **Mechanism.**
  - C40 added the `.asc` check as "the one independent check".
  - At Gate 3, `gpg` is absent, and only the signature packet's own issuer claim was read. A forged `.asc` can claim any issuer.
  - The 40-hex fingerprint comes from keys.openpgp.org, with no identity shown. PHPStan publishes no key statement (research-3 UNKNOWN).
  - `phar.lock` records the `.asc` sha256 and that fingerprint, and P73 only detects a changed `.asc` hash. The phar's only check is therefore a sha256 taken from the same GitHub channel that served it.
  - Least-confident item 4 defers the mechanism to you.
- **Mitigation (proposed C73), one of:**
  - **(A) One cryptographic check at pin time.**
    - Fetch `https://github.com/phpstan-bot.gpg` without credentials.
    - Check that its primary fingerprint is `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`, and that its key id equals the GitHub-verified signer of the 2.3.5 release commit (`51C67305FFC2E5C0`).
    - Run `gpg --verify` or `sqv` over the pinned phar, in a scratch `GNUPGHOME`, with a verifier you install for the occasion.
    - Save the transcript and the armoured key's sha256 in evidence, and scope the fingerprint to releases since 2023-03-12.
    - Each run keeps the sha256 pin. P73's text states that it checks a hash.
  - **(B) Accept the risk.** You record that the sha256 pin plus GitHub's "Immutable release" flag replace the signature check, with the rationale, you as owner and your approval. C40's text is amended so that no document claims a verified signature.
- **Verification.** No document or check claims a verified signature unless a verifier ran over the pinned bytes with the recorded key: the evidence transcript (manual) and P73 restated.

**TPH13: surface text written into pattern text without a grammar check.** Medium; A4, A3. BPH5, BPH11. Tier: structural.
- **Property.** Injection into the generated rule text.
- **Mechanism.**
  - Forms 3 (C24 (3), C44, C64) write class names literally:
    - `new T(...)`;
    - `T::m`;
    - `metavariable-type` with `T` and `\T`;
    - `class $C extends T`;
    - `class $C { ... T $P; ... }`, the literal branch kept to resolve aliases (probe-2 §4).
  - The schema's id grammar admits `$`, `:`, `/`, `+`, `-` and `.`. `surface_php.py`'s list of refusals has no rule on name grammar.
  - `stubs.php` writes rows parsed from stub text, but is not stated to use the oracle's guarded TSV writer.
  - A class name holding `$X` or `...` would become a metavariable or an ellipsis, which matches every class: one label on every `new`/static call in every file, and recall cannot see a wrong label (TPH6's `$DB`, here on the map side).
  - `returns=`/`type=` values are never checked to be surface ids. C55 (1) checks `bases=` only.
  - The contract's statement and P31 contradict the forms.
- **Mitigation (proposed C74).**
  - `surface_php.py` exits 3 when either of these holds:
    - a namespace segment of a class, interface, trait, enum or function name, or a method or property name, fails `^[A-Za-z_][A-Za-z0-9_]*$`;
    - a `returns=`/`type=` value is not a surface id.
  - `stubs.php` writes through the oracle's TSV writer, which refuses tab, CR, LF and control characters.
  - The generator asserts the same grammar before it writes a literal class token.
  - The contract text and P31 become: "surface text appears in rule text only as `re.escape`d regex text or as a PHP qualified name matching that grammar".
- **Verification.** No token derived from the surface in pattern text can be a metavariable, an ellipsis or a pattern operator.
  - P31 is restated as a property over all rules.
  - **New P81:** stub-reader or surface-builder fixture rows exit 3 with the committed surface unchanged: class `Foo$X`, `A...B`, a tab in `@since`, `returns=NoSuchClass`.

**TPH14: error counts and `#file` taken from PHPStan's message text.** Medium; A2, A6. BPH9. Tier: structural.
- **Property.** Fail-closed measurement; parsing output that corpus content can influence.
- **Mechanism.**
  - The extension never sees a file that PHPStan failed to parse. C37's per-file `error-file`/`internal-error` counts and P46's "`#file` = `corpus.py files` minus error files" must therefore come from PHPStan's JSON. No contract defines how that JSON is read.
  - File messages quote corpus tokens.
  - Non-file errors (internal errors) are free text that names the file inside the message. That is from general knowledge of PHPStan 2.x; probe-3 saw 0 such errors.
  - JSON paths may be relativised by `FuzzyRelativePathHelper`, which already hit an `open_basedir` warning (probe-3 §2).
  - If errors are attributed by text matching:
    - corpus-controlled text can name another file, which is then dropped from `#file`;
    - or a failed file goes unattributed, keeps its partial sites, and recall is inflated.
  - Copying any of that text into the TSV or stats re-opens TPH6's forged-line route.
- **Mitigation (proposed C75).**
  1. `#file` is written by the extension when PHPStan hands it the file's per-file node. Engineering measures which node arrives last. A listed file with no record is an error file by construction.
  2. `launch.py` reads PHPStan's JSON by structure only: `totals`, the `files` keys, `identifier`. Each non-file `errors` entry is one unattributed `internal-error`, which fails regress (C37). A `files` key that is not a listed file → exit 2. Stdout that is not exactly one JSON document → exit 1, and no TSV.
  3. No PHPStan message, path or stderr text reaches the TSV, the stats or the console. Only identifiers, counts and positions do.
- **Verification.** Whether a file is in `#file` depends only on whether PHPStan analysed it, never on message text.
  - **New P82:** canned JSON with these cases:
    - a non-file error naming another listed file → `internal-error 1`, both files keep their `#file` state;
    - a `files` key outside the list → exit 2;
    - a parse message holding `\n#fact\t…` → no TSV line from it;
    - text before the JSON → exit 1.
  - P45 is extended if an internal error can be triggered.

**TPH15: lookups inside the phar trust names that are not pinned.** Medium; A2, A3. BPH11, BPH1. Tier: structural.
- **Property.** Integrity of the membership test (C34).
- **Mechanism.**
  - (a) C67 normalises `ClassReflection::getFileName()`. If the "inside the pinned phar" check is a substring or suffix test, a corpus or deps class declared under a directory `…/jetbrains/phpstorm-stubs/PDO/` counts as a stub. Such copies are common, and phpdeps refuses the `jetbrains/phpstorm-stubs` package name, not packages that bundle a copy. The shadowing count is then undone.
  - (b) Prefix discovery scans `get_declared_classes()`. Taking the first match is fragile.
  - (c) The stub reader's `require` of the phar's autoloader, if relative, goes through `include_path`. Under `-n` that includes the Cellar pear directory, which is outside the pin.
  - (d) TPH4's canary spellings, which check that ids are spelled from the declaration and not the call text, are missing from P38, P39 and P42: `EXEC($x)`, `$db->QUERY()`, `php://filter/read=x/resource=y`.
- **Mitigation (proposed C76).**
  1. Compare against the exact prefix `phar://<realpath --phar>/vendor/jetbrains/phpstorm-stubs/`:
     - normalise segment by segment;
     - refuse any `..` left over, or any segment escaping `vendor/`;
     - require the `.stub` suffix;
     - map the next segment through C43's table.
  2. Accept exactly one `…\JetBrains\PHPStormStub\PhpStormStubsMap`, and only if its file is inside the pinned phar. Otherwise exit 2, and no TSV.
  3. `require 'phar://<abs pinned phar>/vendor/autoload.php'` by its absolute path, with `-d include_path=<run>`.
  4. Add to P38: `EXEC($x)` → `standard.exec` and `$db->QUERY($s)` → `PDO.PDO.query`. Add to P42: the filter URL → `stream.php://filter`.
- **Verification.** Only a declaration read from the pinned phar's phpstorm-stubs tree yields a site.
  - **New P83:** a unit test of the normaliser, where each of these is not a site:
    - another phar's path;
    - a corpus path under `jetbrains/phpstorm-stubs/PDO/`;
    - a `vendor/x/../../..` escape.
  - P39 gains a deps class `PDO` at `pkgs/a/b/jetbrains/phpstorm-stubs/PDO/PDO.php` → `#count shadowed`, no site.

## Omitted: 10, all low
1. **C60.**
   - Parse `Location` with `urlsplit`: https, host exactly `codeload.github.com`, no userinfo, no port.
   - Verify TLS on both hops.
   - Add a socket timeout and a total deadline: the size cap bounds bytes, not time, on a chunked body.

   The sha256 pin already protects the content.
2. **The link-free check (C33/C66).** `git ls-files -s` reads the index, not the working tree. It also runs `git` in a checkout whose local config (`core.fsmonitor`) the tools did not write, if the repository was not cloned by them (C39). Prefer an `os.lstat` walk. `open_basedir` already blocks targets outside the jail (probe-3 §8).
3. **C56.** `mkdtemp(dir="scan-results/php-map/run")` returns a relative path. Take its realpath before `-a` and `open_basedir`. A killed run leaves a directory holding the compiled container; it is never reused, so clean it at the next start.
4. **C59.** `K.<type>` for class `Foo`'s initialiser could equal the method anchor `K.Foo` of a class `K`. This only over-reports, and Java has the same case.
5. **C66 `display_errors=stderr`.** Warnings carry host paths (probe-3 §2). `launch.py` should show at most a capped, escaped tail of stderr.
6. **C58 floor.** It is linear, reads only listed files, and prints `file:line` and keys. `corpus.py` already refuses names it cannot print.
7. **C51 single scan.** If the engine refuses an overlay rule file, the map-alone result is lost too. This fails closed, and the overlay's reload and alphabet checks guard it.
8. **C57.** A refused file is hidden only from the oracle and the regress scan, and it is counted. `scan.sh` on a repository is unaffected.
9. **C61/C42.** `define('ROOT', $_GET['r']); include ROOT . '/x.php'` gets no point and no oracle site. This is C42's approved cost, not new at Gate 3. Add a Known limits line.
10. **C68's fallback** (the stub reader run as a PHPStan rule) must keep C66's launch line and read the stubs only inside the phar or from a copy in the run directory.

## Decisions to record
- **C70 (TPH9):** drop `e4`. Keep `p1` only with the first-statement anchor and the braced-global exemption. Amends C65.
- **C71 (TPH10):** linear guard forms, with a shape check and the P79 adversarial timing. Amends C65 and C46's cost slice.
- **C72 (TPH11):**
  - the extension is copied into the run directory, and `tools/oracle/php` leaves the jail;
  - `.php-deps/<corpus>` only;
  - `ffi.enable=0`, `enable_dl=0`, and `dl,mail,mb_send_mail,putenv` disabled;
  - a corpus `.git` digest and `corpus.py verify` after the oracle;
  - `disable_functions` is stated not to be TPH1's boundary.

  Amends C66, C68 and C33's list.
- **C73 (TPH12, yours):** option (A) pin-time verification with a transcript, or (B) accept the risk with rationale, owner and approval. Amends C40 and P73.
- **C74 (TPH13):** the name-grammar refusal in `surface_php.py` and the generator; `returns=`/`type=` must be surface ids; `stubs.php` uses the guarded writer; the contract and P31 are restated.
- **C75 (TPH14):** `#file` comes from the extension; PHPStan's JSON is read by structure only; non-file errors count against the run; no PHPStan text in outputs. Amends C37 and the `launch.py` contract.
- **C76 (TPH15):** the exact-prefix membership test, exactly one `PhpStormStubsMap` inside the phar, an absolute autoloader path, and TPH4's canaries put back in P38/P42. Sharpens C67 and C68.
- **New P-rows:** P78–P83. Extended: P30, P31, P37, P39, P42, P45, P73, P74.

Limitations:
- Not measured, from general knowledge only:
  - whether FFI is among Homebrew php's 66 modules, and the `ffi.enable=preload` CLI behaviour;
  - `open_basedir` allowing writes inside listed roots;
  - how the engine's PCRE backtracking and match limit behave on the C65 guards;
  - the shape of PHPStan 2.x internal errors in JSON;
  - BetterReflection paths for a deps copy of phpstorm-stubs.

  The P-rows above settle each one. The mitigations hold either way.
- research-3's settling check (gpg over the 2.3.5 assets) was not run. The fingerprint is unverified.
- TPH1–TPH8 are not repeated. Their mitigations stay intact at Gate 3 except where TPH11 (C33's jail list), TPH13 (P31) and TPH15 (TPH4's canaries) say otherwise.
- No receipt path was named, so no receipt was written. I have no write tool.

Relevant files:
- <repo>/docs/plans/php-map/03-program-design.md
- <repo>/docs/plans/php-map/02-architecture.md
- <repo>/docs/plans/php-map/evidence/threat-model-1.md
- <repo>/docs/plans/php-map/evidence/probe-2.md
- <repo>/docs/plans/php-map/evidence/probe-3.md
- <repo>/docs/plans/php-map/evidence/probe-4.md
- <repo>/docs/plans/php-map/evidence/research-3.md
