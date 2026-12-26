# Red team 1: PHP map (Gate 2)

sf-red-team, 2026-11-11, on 02-architecture.md at 97c64ca (verdict NEEDS REVISION). That agent has no write tool, so the main agent saved its returned result here, unchanged; its census scripts are copied to `evidence/red-team-1/`. F1–F6 and the MINOR notes are adopted as C41–C47; the scope questions they raise go to the user.
**Verdict: NEEDS REVISION.** There is no BLOCKER, but there are six MAJOR findings. Each one needs a C-row or an amended C-row before approval.

Review kind: red-team · Review: independent · Threat model: MODELED (supplied, TPH1–TPH8 / C31–C39 applied)
Subject: architecture `docs/plans/php-map/02-architecture.md`=0ff3ffe370bbca66aed340c4c8c2eb8aefcbf881ef561c67857b6aadc89b406e; `01-product.md`=06a7f6e06f6b59c43132d611820f8832a8a10642223e8aa518b3c16468a44d7b; `evidence/threat-model-1.md`=sha256 of the pre-release text, withheld; `evidence/probe-1.md`=6fda98c5cacc46a9559cd9ed0b21ab534921eb5b3b50c04652dcb5802b21cbfc (the text red-teamed; release slice 7 rework 1 reworded one table cell, line 312, for C4); `evidence/research-1.md`=9806b3f1c93a9a51c68d8691131dd97fae796be1280f1218451abec10076d93f; `evidence/research-2.md`=f814dbce0c9a2e1dae99522b85065e9104bdacb9e6d1f66d9045ba9345720052; `evidence/repository-structure.md`=sha256 of the pre-release text, withheld; `evidence/corpus-candidates.md`=4d603f0fb2d6632cfc5fa0056159ec3d5c8888b5169ae5217bae5c8851fbe487 (HEAD 97c64ca)
Bottom line: A syntax census says the +overlay ≥ 90% bar is reachable on both corpora. The shapes that neither the map nor the overlay can reach are small. Two other things are not settled:
- **What the bar is counted over.** Construct and superglobal sites are not defined on the oracle side, and Cacti's 3,526 `print` statements make that gap decisive.
- **What "0 unreviewed" is counted over.** The kept stub directories, the module table and the detail fields are not defined.

Two cost risks follow from the forms as drafted. Cacti's `source-sink` list would have about 200 entries to read by hand, and the cost of the generic forms has not been measured.

- **F1 MAJOR (Hard bar).** The oracle's site rule for `echo`/`print`, the other constructs and the superglobals is not defined. C34 as written emits none of these sites.
- **F2 MAJOR (Coverage).** `include`/`require` with a constant path, plus `<file>` anchors, give Cacti about 200 `source-sink` entries to read by hand (C5 (3)).
- **F3 MAJOR (Dependencies).** The surface universe is undefined: there is no table saying which of the 202 stub directories are kept, or under which module. C14's re-pin to the GA cannot move the stub-derived surface.
- **F4 MAJOR (Foundations).** C22 has no `bases=`/`returns=`/`type=`, which C24's typed and recovery forms need. Receivers whose type is a project subclass have no defined id, so FreshRSS's whole PDO layer is invisible.
- **F5 MAJOR (Verifiability).** "A function whose stub declares a path or URL parameter" (C18) cannot be derived from the stubs, so the generator and the oracle will derive different lists.
- **F6 MAJOR (Risk order).** The cost of the `$F(...)`/`$X->$M(...)` + regex forms has not been measured at full entry scale on a 245k-line corpus.

## Findings

**F1 — MAJOR · Hard bar · C24 (4), C25, C34 (02-architecture.md:20, :21, :30)**
- **What the rows say:**
  - C25 lists "the constructs" as an oracle collector.
  - C24 (4) guards `echo`/`print` against string literals and inline HTML.
  - Neither row says the oracle applies the same filter.
- **What the probe covers:** probe-1 §6 measured the guard for `echo` only. It ran no `print` guard, and no case where the only argument is an interpolated string (`print "<td>$x</td>"`).
- **Census** (text, comments stripped; scripts below):
  - Cacti has 3,526 lines that begin with a `print` statement, and 0 `echo`.
    - 626 of them (17.8%) print only a plain string literal.
    - 71 print only an interpolated string.
  - FreshRSS has 159 `<?=`, 75 `echo` and 71 `print`.
- **Precedent puts printing on the map:** `builtins.print` is sink/log-write (maps/python.yaml:266), and `express.Response.send` is html-render.
- **Scale:** Cacti has 14,970 calls to any built-in function name, mapped or not, and 1,483 superglobal mentions. So `print` is plausibly a third or more of Cacti's mapped-use denominator. If the oracle counts the 626 literal prints and the guard drops them, Cacti loses roughly 6 points. This is an estimate, not a measurement.
- **C34 as written emits no superglobal or construct site.** It says a site is emitted "only when the resolved declaration is internal and its source file is a phpstorm-stubs file". Superglobals, predefined variables and constructs resolve to no declaration. C34 gives stream URLs their own id rule, but not these two kinds.
- **Further parity gaps:**
  - **Superglobal writes.** C24 (2) excludes writes. The probe measured only `$_GET[...] = $V` and `$_GET = $V`. Cacti has 62 `unset($_SESSION…)`, 2 compound writes, and 5 lines that write and read the same superglobal; there the not-inside guard drops the read.
  - **`$argv` and `$argc`.** They are matched by name anywhere, parameters included (probe §2).
  - **Dynamic callees.** C25 does not say whether a constant-string callee is a site. Cacti has 200 string-callable arguments, 70 `call_user_func` and 97 `$x(` calls.
- **Consequence:** the largest part of Cacti's C5 (2) denominator has a site rule defined on one side only. The bar could then fail because of a definition mismatch, and recall cannot show which.
- **Smallest fix:** add one C-row that defines construct and variable sites syntactically, shared by the oracle and the map:
  - an `echo`/`print` site exists only when some argument is not a `Scalar\String_`;
  - an interpolated string is treated the same way on both sides;
  - `InlineHTML` is never a site;
  - variable sites are matched by name, with the same write set as the map's guard;
  - dynamic or string callees are never sites;
  - C34's stub-origin rule applies to function, class, method and property ids only.

  Before Gate 3 closes, probe two engine forms: the `print` guard, and `'"..."'` against an interpolated string.

**F2 — MAJOR · Coverage · C24 (4), C27 (:20, :23); Gate 1 C5 (3)**
- **Evidence:**
  - C27 anchors top-level code to `<file>`. C24 (4) has no constant-path skip for `include`/`require`.
  - `skip_literal` is JavaScript-only (schema/map.schema.json:367-370). It exists exactly for this case: `globalThis.require` is sink/code-eval with `skip_literal: [0]` (maps/javascript.yaml:648, js-map C94).
  - Cacti has 1,480 `include`/`require` occurrences, mostly with constant paths:
    - `require_once(CACTI_PATH_LIBRARY . '/poller.php')` ×67;
    - `require('./include/auth.php')` ×57;
    - `require(__DIR__ . '/../include/cli_check.php')` ×53.

    Only 87 of 1,181 statements have a `$` in the path (corpus-candidates).
  - A proxy census (`ss.py`, `ss2.py`) splits function bodies by brace matching and treats the rest of each file as `<file>`. It counts a function that holds both a raw source (superglobals, `$argv`, getenv, `php://input`, getallheaders) and a sink:
    - **Cacti:** 140 of 461 `<file>` scopes and 76 functions.
    - Counting only includes with a `$` in the path, `<file>` scopes with a non-print sink fall from 138 to 30; 106 more remain through `print` alone.
    - **FreshRSS:** 15 `<file>` scopes and 13 functions.
    - Earlier maps' largest lists were 66 functions (pm2) and 40 (growthbook).
- **Consequence:** C5 (3) means reading about 200 Cacti entries by hand. Most are whole page scripts joined at file granularity: a fixed `require` and a `$_SERVER` read 300 lines apart. That is the "every function contains a sink" outcome CLAUDE.md's design test rejects, and it would overrun the reading slice.
- **Smallest fix:**
  - Extend `skip_literal` to PHP as a constant-expression rule: a literal, or `__DIR__`/a defined constant concatenated with literals.
  - Have the oracle emit `#literal` lines, so recall drops those sites as it does for JS (recall.py:399-414).
  - Re-run this census before confirming Cacti (C19's alternate is Adminer).
  - Show the user the print-only count when the `echo`/`print` label is decided.

**F3 — MAJOR · Dependencies · C14, C15, C21, C22, C34 (:10, :11, :17, :18, :30)**
- **Directories** (read with `gh api` at phpstorm-stubs `f690ff36`):
  - There are 202 directories, 195 of them indexed in `PhpStormStubsMap.php` (1,516 classes, 5,277 functions). Their names are not php-src extension names:
    - `Core`, and `standard`, which also holds the SAPI functions `getallheaders`/`apache_request_headers` (standard/standard_4.php:807, :816);
    - `superglobals/_superglobals.php`, which assigns the nine superglobals, `$argc`, `$argv`, `$http_response_header` and `$php_errormsg`, plus the pre-7.4 `$HTTP_*_VARS` and `$HTTP_RAW_POST_DATA`;
    - `Zend OPcache`, with a space in the name (`php -n -m` prints it the same way);
    - `io`, 8.6's `Io\Poll`, which UPGRADING lists under Standard;
    - the SAPI directories: `apache` (`virtual`, `apache_getenv`, `apache_setenv`, `apache_lookup_uri`), `fpm` (`fastcgi_finish_request`), `litespeed`, `phpdbg`;
    - `com_dotnet`;
    - extensions removed before 7.4: `mysql`, `mssql`, `sybase`, `mcrypt`, `regex`, `interbase`, `recode`, `wddx`, `SQLite`.
  - BetterReflection 6.75.0.4's `CORE_EXTENSIONS` (PhpStormStubsSourceStubber.php:86) is a third list:
    - it includes `apache`, `fpm` and the pre-7.4 extensions;
    - it omits `uri`, `io`, `superglobals` and `com_dotnet`;
    - version marks are applied only to its members (:586-646), so every other directory, PECL included, is visible at every `phpVersion`.
- **Row-level gaps:**
  - C15 keeps "extensions that shipped with PHP in 7.4–8.6" but gives no list. C34's "kept extension directory" and "fixed table" depend on that same undefined list.
  - C22's `superglobals` supplement module, for names "no stub declares", collides with a stubs directory of that name that does declare them.
  - `Core/Core.php:1191-1198` declares `exit` and `die` as functions `@since 8.4`, and C22 also lists them as `language` constructs: two ids for one construct. The engine cannot tell `exit` from `die` (probe §6).
  - pdo_oci has no directory, so C15's pdo_oci removal applies to nothing.
- **C14 contradicts C21.** C14 re-pins to the php-8.6.0 GA "before any classification". But C21 takes every stub-derived name from the phar's fixed commit (2026-11-01, built against "8.6-rc", research-1 §3b). A GA rebuild can change only the php-src supplements.
- **Consequence:**
  - C5 (1) "0 unreviewed" is counted over an undefined set.
  - The surface and the oracle can draw it differently: C25's closed surface then exits 3, or drops sites silently.
  - Request- and include-like SAPI names such as `virtual` fall in or out unnoticed.
- **Smallest fix:**
  - Commit one reviewed table, `stub dir → module | out of scope (reason)`, covering all 202 directories. Derive it from php-src `ext/` and `sapi/` at 7.4.0 … 8.6.0, and give it a sha256 header that both `surface_php.py` and the oracle (C34) check.
  - Index names through `PhpStormStubsMap.php`, which is what the stubber resolves by.
  - Decide the SAPI directories explicitly; this may need a user question against Gate 1 C1.
  - Use the stubs' `superglobals` file as the variable source, or rename the supplement module.
  - Give `exit`/`die` one construct id, and exclude `Core.exit`/`Core.die` as duplicates.
  - Amend C14: the GA re-pin covers the supplements only, with the RC→GA UPGRADING diff recorded as a check.

**F4 — MAJOR · Foundations · C22, C24 (3), C25, C26**
- **No detail fields:** C22 defines ids, kinds and `added=`/`removed=` only. The Java and JS surfaces carry `bases=`, `returns=` and `type=` (repository-structure §2), and their generators need them.
- **`metavariable-type` does not match subtypes** (probe §3, q3d:8: `SplFileObject $f` misses `type: SplFileInfo`). So:
  - parent-declared members (`SplFileInfo.getFilename`, `DOMNode.nodeValue`, `Exception.getMessage`) need one branch per subclass, which needs `bases=`;
  - the method-result form (q3d:3) needs `PDO::prepare` → `PDOStatement`, which needs `returns=`.
- **FreshRSS's PDO layer is invisible to both the oracle and the map:**
  - `abstract class Minz_Pdo extends PDO` (lib/Minz/Pdo.php:9) overrides `prepare`, `exec`, `query` and `lastInsertId`, and calls the parent versions through `parent::` (:15, :48, :59, :68, :77). The connection is held as `protected Minz_Pdo $pdo` (lib/Minz/ModelPdo.php:28).
  - In scope, `$this->pdo->prepare(` (58), `exec(` (24) and `query(` (12) resolve to the corpus's own override. They are neither sites nor points.
  - The only `PDO.PDO.prepare/query/exec` sites are the `parent::` lines. No C24 form reaches them, and C36 refuses `parent`.
  - The inherited calls (`errorInfo` 74, `commit` 11, `rollBack` 9, `beginTransaction` 8, `inTransaction` 8) have a `Minz_Pdo` receiver. C25's "receiver name → resolved surface class" does not say which id it prints for them.
- **Consequence:**
  - The surface format has to change after rows are committed.
  - FreshRSS was picked for SQL ("sql 404"), yet it gets no SQL sink point at all, and recall cannot show that, because the oracle misses those calls too.
- **Smallest fix:**
  - Add `bases=` and `returns=`/`type=` to C22.
  - Make facts print declaring-class ids for receivers whose type is a project subclass of a surface class.
  - Add a `parent::m(...)` form inside `class $C extends T` (the class-context `pattern-inside` worked, probe §3), or record the gap as a known limit.
  - Add `#count overrides-builtin`.

**F5 — MAJOR · Verifiability · C11, C18, C25 (:9, :14, :21)**
- **The stubs mark no parameter as a path.** Examples: `fopen($filename)`, `copy($from, $to)`, `opendir($directory)`, `tempnam($directory)`, `stream_socket_client($address)`, `md5_file($filename)`. A `$context` parameter marks some stream-aware functions, but not `md5_file`, `getimagesize`, `parse_ini_file`, `file_exists`, `touch` or `highlight_file`.
- **Cases C24 (5)'s form does not reach or the rows leave open:**
  - Methods and constructors (`SplFileObject`, `XMLReader::open`, `DOMDocument::load`, `ZipArchive::open`, `PharData`) are outside C24 (5)'s free-function `$F("$S", ...)` form.
  - `include` is a construct, yet C18 lists it among the functions.
  - Socket transports (`tcp://`, `ssl://`, `tls://`, `unix://`) are neither in nor out of C13.
  - Cacti uses `openssl_pkey_get_*('file://…')` 3 times, through a parameter named `$private_key`.
- **The two sides propagate constants differently.** PHPStan's constant-string types (ternaries, class constants in other files) are wider than the engine's propagation (probe §5).
- **Bar impact is small** (in scope: FreshRSS 5 stream literals, Cacti 9). The risk is rework when two independently built lists disagree.
- **Smallest fix:**
  - Add a committed, reviewed `path=` argument-index detail on function, method and constructor rows, read by both the generator and the oracle.
  - State the `include`/`require` rule.
  - Decide whether transports are surface names.
  - Limit oracle stream sites to the propagation forms probe §5 measured, or count the wider set as a named `#count`.

**F6 — MAJOR · Risk order · C24 (1), (3); Constraints "Run time" (:84)**
- **Evidence:**
  - C24 picks `$F(...)` + `metavariable-regex` for every function and `$X->$M(...)` + regex for every method. Neither carries a literal name the engine could prefilter by.
  - Probe §9 timed 50 literal-name branches on one 2,000-line file, not these forms, and calls its own figure rough.
  - Cacti is 244,958 lines with 14,970 built-in-name calls. growthbook (284k lines) took 2,040–2,886 s of its 3,600 s limit (Known limits Express (j)), and the generic JS forms grew cost fastest (Known limits JavaScript (j)).
- **Consequence:** the cost shows up only after hundreds of entries are classified, which reverses CLAUDE.md Strategy 5.
- **Smallest fix:**
  - Before classification, scan Cacti with a synthetic map in which every surface function and method is mapped (`SCAN_FILES`, `limit.py`) and record the time per rule.
  - If the time is too high, fall back to the literal two-branch form. Probe §1 shows bare `exec(...)` is case-insensitive both ways; only `\EXEC(...)` would be lost.
  - Or use one alternation rule per role.

## Further notes (MINOR, not among the six)
- **C31 (:27):** `-c <our committed neon>` plus "static, no `includes`" cannot hold the per-corpus file lists, `scanDirectories` and `scanFiles` that "one emitter that quotes NEON" produces. State that `-c` names a per-run neon generated from a committed template, with no `includes`.
- **C37 (:33):** define `error-file` as a parse or internal error only, following JS's split between `error-file` and `semantic-file` (recall.py:80, jsmap.js:636-642). Cacti's PHPStan baseline has 1,261 entries (783 `Cannot access offset…`, 246 `Parameter…`). A count of rule errors per file would fail Cacti on every run.
- **Q6 (PECL and removed names):**
  - **What happens now:** under C34, a name resolved into a non-kept directory gets no site and no count. So does an `@removed` name hidden at `phpVersion` 8.6 (`each`, Core.php:215-218; `create_function`, Core.php:847-850).
  - **Fix:** add `#count not-kept-extension` and `#count removed-at-phpversion` to PHP's COUNTED.
  - **Bar impact:** none. PECL-named calls in scope are about 0 (Cacti's `rrd_*` are its own functions).
- **C28:** whether PHPStan analyses explicitly listed `.phtml` files (FreshRSS has 89) without `fileExtensions: [php, phtml]` is unmeasured. Set it in the neon.

## Checked clean
- **Sizing:** there are no slices at Gate 2.
- **Security:**
  - `-n` does not starve PHPStan: `env -i php -n -m` on Homebrew 8.5.12 lists the same extensions as `php -m`, all static, Phar and tokenizer included.
  - PHPStan 2.3.5 accepts `phpVersion` up to 80699 (`conf/parametersSchema.neon:126` at tag 2.3.5), so C25's 8.6 is valid.
  - C33's `open_basedir` measurement sits at Gate 3, with a stop for the user.
  - C34–C36 cover TPH4–TPH6. The C31 wording conflict is in the notes above.
- **Census answer to question 1** (supports F1's scope): the shapes neither the map nor the overlay reaches are small.

  | Shape | FreshRSS | Cacti |
  |---|---|---|
  | `parent::` calls (mostly to project classes) | 62 | 11 |
  | Static-property receivers | 28 | 0 |
  | Array-element receivers | 11 | 3 |
  | Call-result chains (mostly project; Cacti's mostly tests and `api/public/index.php`) | 158 | 224 |
  | First-class callables | 0 | 0 |
  | Namespaced files | 0 | 23 |

  Cacti's baseline is offset and parameter errors, not unresolved built-in receivers. Its database handles sit in `global $database_sessions` (lib/database.php:49), so PHPStan types them `mixed` and they drop out of the denominator rather than count as misses. A full oracle census before Gate 3 is not needed beyond F1's `print`/interpolation probe and F2's re-count.

## Limitations
- **No engine run.** No engine, oracle or PHPStan was run, and no tests or make targets. The census uses text regexes over comment-stripped source with strings kept, so counts are approximate, and print's share of the denominator is an inference.
- **Clones and fetched sources.** The FreshRSS and Cacti clones in the scratchpad were verified at the C19 commits. phpstorm-stubs `f690ff36…` and BetterReflection 6.75.0.4 were read through `gh api`, not from the phar.
- **Not read:** `../opengrep`, so C30's reader is untested. PHPStan's override resolution and its handling of `.phtml` come from general knowledge.

SMTC receipt: no leg was run. The packet said SMTC is unhealthy and not to call it, so the fallback was native read-only tools (`git`, `grep`, `python3 -I` over the clones, `gh api` reads at pinned refs). Tier: Manual. Fidelity: text only, with no functions analysed by SMTC.

Evidence files (scratchpad; copy them into `evidence/` if you want them kept):
- <scratch>/scratchpad/rt1/census.py
- <scratch>/scratchpad/rt1/fcalls.py
- <scratch>/scratchpad/rt1/ss.py
- <scratch>/scratchpad/rt1/ss2.py
- <scratch>/scratchpad/rt1/mhelp.py
- <scratch>/scratchpad/rt1/fresh.json
- <scratch>/scratchpad/rt1/cacti.json
- <scratch>/scratchpad/rt1/map.php
- <scratch>/scratchpad/rt1/stubber.php
- <scratch>/scratchpad/rt1/Core.php
- <scratch>/scratchpad/rt1/standard_standard_4.php
