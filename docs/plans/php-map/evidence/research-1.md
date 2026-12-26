# Research 1: PHP releases and surface sources (php-map C3)

Gathered by `sf-research` on 2026-11-11 (verdict ANSWERED; section 3 PARTIAL). That agent has no write tool, so the main agent wrote this file from its returned findings, unchanged. The decision it serves is C3 in `02-architecture.md`.

```text
Verdict: ANSWERED
Question: Which PHP release is "the latest 8.x" for a map covering PHP 7.4 through the latest 8.x, and which machine-readable source enumerates the surface (functions; classes, interfaces and traits with their methods and properties; bundled extensions, including those that shipped in 7.4–8.x and later moved to PECL; no constants) with per-release added/removed marks? (Questions 1–4 of the packet.)
Decision: php-map C3: the upper release bound and the surface source.
Answer: On 2026-11-11 the newest GA release is PHP 8.5.12 (21 Oct 2026). PHP 8.6.0 is at RC: RC5 is announced, an RC6 tag exists, and GA is planned for 19 Nov 2026. No single source gives the whole surface with per-symbol added/removed marks. Below, "unbundling" means an extension leaving the PHP distribution for PECL.
- php-src `*.stub.php` at release tags is the primary source for 8.0+. It has nothing for 7.4.
- phpstorm-stubs covers 7.4–8.6, including xmlrpc, through `@since`/`@removed` tags and `PhpStormStubsElementAvailable`. It is a third-party source, and it marks no extension's unbundling.
- php-8-stubs (8.0–8.6) does not mark unbundling either.
- So per-symbol marks need a per-release diff, plus extension-level removals taken from UPGRADING. Details below.
Findings: see sections 1–4.
Conflicts: (a) The php-src tag php-8.6.0RC6 (10 Nov 2026) is not announced on php.net, whose schedule goes RC5 → GA. (b) php-src tag dates run about 2 days before php.net release dates (php-8.5.12 tagged 19 Oct, released 21 Oct). (c) php-8-stubs' README says "8.0 through 8.5", but its update workflow extracts PHP-8.6. (d) doc-en gives `imap_is_open` as "PHP 8 >= 8.2.1"; phpstorm-stubs says `@since 8.2`.
Settling check: none for the decision-bearing facts. See "Limitations" for minor open items.
Omitted: 0
Limitations: listed at the end.
```

## 1. Newest release, RCs, supported branches

**Verdict: ANSWERED**

**Newest GA release: PHP 8.5.12, released 21 Oct 2026.** It was a security release, together with 8.4.27, 8.3.36 and 8.2.35 on the same day.
- php.net's releases JSON lists `"8.5.12": "21 Oct 2026"`, `"8.4.27"`, `"8.3.36"` and `"8.2.35"`, all on 21 Oct 2026 (https://www.php.net/releases/index.php?json&max=10&version=8).
- The php.net home page shows the 21 Oct 2026 security releases, which fix CVE-2026-109618/109619 (https://www.php.net/).
- Windows-only rebuilds followed on 26 Oct (8.5.12-1 and so on). They leave the runtime version unchanged.
- The rendered page https://www.php.net/releases/index.php showed 8.5.11 (24 Sep 2026) as the newest, but only the first 100k characters were read. The JSON endpoint and the home page both show 8.5.12.
- php-src tags (https://github.com/php/php-src/tags) are php-8.5.12, php-8.4.27, php-8.3.36 and php-8.2.35, dated 19 Oct 2026. Pending patch RCs: php-8.5.13RC1 (3 Nov) and php-8.4.28RC1 (4 Nov).

**8.6 is in RC; GA is planned for 19 Nov 2026.**
- php.net home page (https://www.php.net/):
  - "PHP 8.6.0 RC5 available for testing", 05 Nov 2026: "The next release will be the first GA release, PHP 8.6.0, planned for 19 November 2026".
  - RC4 on 21 Oct, RC3 on 08 Oct, RC2 on 24 Sep. RC1 was skipped after a packaging mistake.
- Schedule (https://wiki.php.net/todo/php86):
  - Alpha 1: 2 Jul 2026.
  - Betas: 13 Aug to 10 Sep.
  - RC2 to RC5: 24 Sep to 5 Nov.
  - GA: 19 Nov 2026.
  - Release managers: Daniel Scherzer, Matteo Beccati and Joe Ferguson.
- php-src also has a tag **php-8.6.0RC6 dated 10 Nov 2026** (https://github.com/php/php-src/tags). php.net does not announce it, and the wiki schedule does not list it.
- php.net lists no 8.7 or 9.0 release.

**Supported branches** (https://www.php.net/supported-versions.php; the page reads "Today: 11 Nov 2026"):

| Branch | Initial release | Active until | Security until | Status on 2026-11-11 |
|---|---|---|---|---|
| 8.5 | 20 Nov 2025 | 31 Dec 2027 | 31 Dec 2029 | Active |
| 8.4 | 21 Nov 2024 | 31 Dec 2026 | 31 Dec 2028 | Active |
| 8.3 | 23 Nov 2023 | 31 Dec 2025 | 31 Dec 2027 | Security-only |
| 8.2 | 8 Dec 2022 | 31 Dec 2024 | 31 Dec 2026 | Security-only (EOL 31 Dec 2026) |

- 8.1 and 8.0 are EOL. Their last releases were 8.1.34 (18 Dec 2025) and 8.0.30 (3 Aug 2023). 7.4 is EOL.
- Policy: 2 years of active support, then 2 years of security-only support.

**Decision linkage for C3:** "The latest 8.x" is **8.5** if it means the latest GA branch on 2026-11-11, and **8.6** if C3 can wait for, or anticipate, the 19 Nov 2026 GA. Every candidate source below already tracks 8.6:
- php-src has a PHP-8.6 branch;
- php-8-stubs' workflow extracts PHP-8.6;
- phpstorm-stubs' `PHP_VERSIONS` includes "8.6" and it has a `Reflection8.6.json` cache, pinned to "8.6-rc".

So choosing 8.6 costs no extra source. The cost is that the 8.6 surface would be read from an RC until 19 Nov.

## 2. Extensions removed or added between 7.4 and 8.6

**Verdict: ANSWERED**

Primary sources: php-src `UPGRADING` on each branch, and the `ext/` listings of the PHP-7.4 and PHP-8.6 branches.

**Bundled in some 7.4–8.x release and later unbundled (all moved to PECL):**

| Extension | Shipped in | Removed in | Source |
|---|---|---|---|
| xmlrpc | 7.4 | 8.0 ("The xmlrpc extension has been unbundled and moved to PECL.") | https://raw.githubusercontent.com/php/php-src/PHP-8.0/UPGRADING §8 |
| imap | 7.4–8.3 | 8.4 | https://raw.githubusercontent.com/php/php-src/PHP-8.4/UPGRADING §8; RFC https://wiki.php.net/rfc/unbundle_imap_pspell_oci8; https://www.php.net/manual/en/migration84.removed-extensions.php |
| oci8 | 7.4–8.3 | 8.4 | same |
| pdo_oci | 7.4–8.3 | 8.4 | same |
| pspell | 7.4–8.3 | 8.4 | same |

- Removed in 7.4 itself, so never in the 7.4–8.x range: interbase, recode and wddx (https://raw.githubusercontent.com/php/php-src/PHP-7.4/UPGRADING §8; https://www.php.net/manual/en/migration74.removed-extensions.php). These are out of scope unless C3 says otherwise.
- UPGRADING §8 ("Removed Extensions and SAPIs") is empty for 8.1, 8.2, 8.3, 8.5 and 8.6 (the PHP-8.x/UPGRADING files at https://raw.githubusercontent.com/php/php-src/PHP-8.N/UPGRADING).
- php.net's `migration80.removed-extensions.php` returned 404, so the 8.0 removal rests on php-src UPGRADING.

**Added in the range:**
- **ffi**, 7.4: "A new extension which provides a simple way to call native functions…" (PHP-7.4 UPGRADING §2).
- **random**, 8.2: "New extension that organizes and consolidates existing implementations related to random number generators" (PHP-8.2 UPGRADING §2).
- **uri**, 8.5: "An always enabled uri extension is added…" (PHP-8.5 UPGRADING §9).
- **lexbor**, 8.5: "An always enabled lexbor extension is added. It contains the lexbor library that was separated from ext/dom…" (PHP-8.5 UPGRADING §9). Neither php-8-stubs nor php-src's stub-based extraction has a lexbor stub (observed), which suggests it has no userland API.
- **dl_test** has a directory on PHP-8.6. It is a test extension, and php-8-stubs' extractor excludes it with `ext/skeleton` and `ext/zend_test` (https://raw.githubusercontent.com/phpstan/php-8-stubs/main/extractor/extract.php).
- No new extension in 8.0, 8.1, 8.3, 8.4 or 8.6. 8.6's new poll API (`Io\Poll\*`, `StreamPollHandle`; RFC https://wiki.php.net/rfc/poll_api) is listed under "Standard" in §7, not as a new extension (https://raw.githubusercontent.com/php/php-src/PHP-8.6/UPGRADING).

**"Always enabled" changes**, which matter for what any build exposes:
- hash: 7.4.
- json: 8.0.
- opcache: always built and loaded from 8.5. The `--enable-opcache` flag was removed (PHP-8.5 UPGRADING §1).

**Cross-check by `ext/` listing (observed):**
- PHP-7.4 has `imap`, `oci8`, `pdo_oci`, `pspell` and `xmlrpc`, which PHP-8.6 lacks. PHP-8.6 still has a leftover `imap/tests` path.
- PHP-8.6 has `dl_test`, `lexbor`, `random` and `uri`, which PHP-7.4 lacks.
- Sources: https://github.com/php/php-src/tree/PHP-7.4/ext and https://github.com/php/php-src/tree/PHP-8.6/ext.
- Windows-only `com_dotnet` and API-less `mysqlnd` exist in both.

## 3. Candidate surface sources compared

**Verdict: PARTIAL.** Each source is characterised. Two details stay unverified: whether php-8-stubs captures properties completely, and where Psalm's CallMaps come from (see Limitations).

### 3a. php-src `*.stub.php`

- **Exists from 8.0; absent in 7.4.**
  - `ext/standard/basic_functions.stub.php` returns 404 on PHP-7.4 (https://github.com/php/php-src/blob/PHP-7.4/ext/standard/basic_functions.stub.php).
  - `build/gen_stub.php` exists on PHP-8.0 (https://github.com/php/php-src/blob/PHP-8.0/build/gen_stub.php).
- **The 8.0 stubs hold functions and methods only, with no properties.**
  - 8.0's `gen_stub.php` accepts only `Stmt\ClassMethod` class members and throws "Not implemented" on anything else. Its only file tag is `generate-function-entries`.
  - Its CLI options: `force-regeneration`, `parameter-stats`, `help`, `verify`, `generate-methodsynopses`, `replace-methodsynopses` (https://raw.githubusercontent.com/php/php-src/PHP-8.0/build/gen_stub.php).
  - **8.1 adds `generate-class-entries` and `class PropertyInfo`**, so properties are declared in stubs from 8.1 (https://raw.githubusercontent.com/php/php-src/PHP-8.1/build/gen_stub.php).
- **Coverage of bundled extensions:**
  - Spot checks on PHP-8.0 found stubs in extensions later unbundled or platform-specific: `ext/oci8/oci8.stub.php`, `ext/imap/php_imap.stub.php`, and `ext/com_dotnet/com_extension.stub.php` with `com_persist.stub.php` (https://github.com/php/php-src/tree/PHP-8.0/ext/oci8, …/imap, …/com_dotnet).
  - php-8-stubs, which is extracted mechanically from these files, covers Zend/, 69 extensions and 6 SAPIs. That is indirect evidence that every API-bearing extension has stubs.
  - **xmlrpc never had a php-src stub**: it was removed in 8.0, the same release stubs arrived.
- **Per-release marks:** none. A stub records only what that tree contains, so added/removed comes from diffing release tags (`php-8.0.0` … `php-8.5.12`, `php-8.6.0RCn`).
  - Use tags, not branch tips. A branch tip carries later patch-level additions: doc-en says `imap_is_open` arrived in 8.2.1, yet it shows up in the PHP-8.2 branch stub.
  - Spot check: `imap_is_open` is absent on PHP-8.1 and present on PHP-8.2 and PHP-8.3 (https://raw.githubusercontent.com/php/php-src/PHP-8.1/ext/imap/php_imap.stub.php, …/PHP-8.2/…, …/PHP-8.3/…).
- **Licence:**
  - PHP-8.4: "The PHP License, version 3.01" (https://raw.githubusercontent.com/php/php-src/PHP-8.4/LICENSE).
  - PHP-8.6: a BSD-style three-condition text that names no licence, "Copyright © 1999–2026, The PHP Group and Contributors" (https://raw.githubusercontent.com/php/php-src/PHP-8.6/LICENSE). This is observed only; the licence change was not traced to an RFC.

### 3b. JetBrains phpstorm-stubs

- **Latest tag: v2026.2.**
  - GitHub tag dated 22 Jul 2026, commit 709e512. Earlier tags: v2026.1 (28 Apr 2026, 2cdd054) and v2025.3 (19 Jan 2026, d1ee5e5) (https://github.com/JetBrains/phpstorm-stubs/tags).
  - Packagist `jetbrains/phpstorm-stubs` shows v2026.2 dated 2026-06-12 13:19 UTC (a commit date) and says it was published 2026-07-22 (https://packagist.org/packages/jetbrains/phpstorm-stubs).
- **Licence:** Apache-2.0, and it "contains material by the PHP Documentation Group, licensed with CC-BY 3.0" (README, https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/README.md; Packagist licence field Apache-2.0).
- **Coverage:**
  - "all built-in PHP stuff and most standard extensions". Non-standard extensions are "provided as is".
  - Top-level directories include core and bundled extensions, plus `xmlrpc`, `imap`, `interbase`, `FFI`, `uri` and `io`.
  - They also include many PECL and vendor extensions: apcu, imagick, memcached, amqp, ds, ddtrace, swoole-like names and others (https://github.com/JetBrains/phpstorm-stubs/tree/master, …/tree/master/xmlrpc, …/tree/master/uri).
- **Version marks:**
  - `@since X.Y` docblock tags; for example, `Random\Engine\Mt19937` has `@since 8.2` (https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/random/random.php).
  - `@removed X.Y`; for example, `each()` and `create_function()` have `@removed 8.0` (https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/Core/Core.php).
  - `#[Deprecated(since:)]`.
  - `#[PhpStormStubsElementAvailable(from:, to:)]`:
    - Defined in `meta/attributes/internal/PhpStormStubsElementAvailable.php` with targets `TARGET_FUNCTION|TARGET_METHOD|TARGET_PARAMETER`. There is no class or property target. Its docblock says it is for "PhpStorm internal use only".
    - The file defines no semantics. Versions come from `Deprecated::PHP_VERSIONS`, which runs "5.3"…"8.6" (https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/meta/attributes/internal/PhpStormStubsElementAvailable.php, https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/meta/attributes/Deprecated.php).
    - In practice it is mostly on parameters, e.g. `Directory::close(#[PhpStormStubsElementAvailable(from: '5.3', to: '7.4')] $dir_handle = null)` (standard/standard_0.php).
  - Semantics, as implemented by BetterReflection (the consumer):
    - `@since` is inclusive.
    - `@removed R` means the element is present through R−1.
    - `from` is inclusive.
    - `to` is inclusive of the whole minor version (patch defaults to 99).
    - See 4 for the source.
- **Completeness gaps (observed):**
  - **Unbundling is not marked.** `imap/imap.php` has 0 `@removed` tags, and `imap_open` has neither `@since` nor `@removed` (https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/imap/imap.php).
  - **Validation is partial.** The validators check stubs against per-version reflection caches `tests/cache/Reflection5.6.json` … `Reflection8.6.json` (https://github.com/JetBrains/phpstorm-stubs/tree/master/tests/cache). The pinned patch versions are in `php-versions.json`, e.g. 8.4 → 8.4.26 and 8.6 → "8.6-rc".
  - The caches come from Docker images that install only some extensions:
    - **7.4's image** installs ffi, zip, imap, gmp, sockets, intl, gd, ldap, bz2, mysqli, bcmath, calendar, dba, exif, gettext, opcache, pcntl, pdo_mysql, shmop, sysv*, xml, soap, pgsql, pspell, ftp, pdo_dblib and pdo_odbc. It has **no xmlrpc, oci8, pdo_oci, enchant, tidy, xsl, odbc or snmp** (https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/tests/DockerImages/7.4/Dockerfile).
    - **8.4's image** omits imap and pspell on purpose (https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/tests/DockerImages/8.4/Dockerfile).
    - So `@since`/`@removed` on extensions outside these lists are not reflection-checked.
  - The README says PhpDoc checks run "for the latest version only".
  - The `Reflection<ver>.json` caches are themselves machine-readable per-release reflection dumps of the extensions installed in each image.
- **Packagist:** yes, `jetbrains/phpstorm-stubs`.

### 3c. PHPStan's sources

- **phpstan/php-8-stubs** (https://github.com/phpstan/php-8-stubs; Packagist https://packagist.org/packages/phpstan/php-8-stubs, latest **0.4.44, 2026-10-28**):
  - Licence: "Dual-licensed under MIT and PHP-3.01".
  - The stubs are "automatically extracted from php-src… never hand-written". They cover `Zend/`, 69 `ext/` and 6 `sapi/`.
  - **Production:** `update.yml` checks out php-src PHP-8.0 (base extraction), then runs `extract.php --update -- 8.0 8.1`, and so on through `-- 8.5 8.6` (https://raw.githubusercontent.com/phpstan/php-8-stubs/main/.github/workflows/update.yml). It runs daily and auto-tags. The README still says "PHP 8.0 through 8.5".
  - **Marks** are `#[\Since('x.y')]`, inclusive, and `#[\Until('x.y')]`, exclusive: `Until('8.4')` means absent from 8.4. The extractor computes `untilId = (x*10000+y*100+99) - 100` (https://raw.githubusercontent.com/phpstan/php-8-stubs/main/extractor/extract.php).
  - Granularity: top-level class, function, interface, trait and enum units. Method and class-constant changes inside a class are diffed. **Properties are printed with the class but not compared in update mode**, and the 8.0 baseline stubs could not declare properties.
  - **Unbundling is not marked:** `stubs/ext/imap/imap_open.php` carries only `Until('8.1')`/`Since('8.1')` for the resource→`IMAP\Connection` change. It has no 8.4 removal (https://raw.githubusercontent.com/phpstan/php-8-stubs/main/stubs/ext/imap/imap_open.php).
  - The `stubs/ext` list includes imap, oci8, pspell, random and uri, but no pdo_oci and no lexbor (https://github.com/phpstan/php-8-stubs/tree/main/stubs/ext).
  - No 7.4.
- **functionMap** in phpstan-src, default branch 2.3.x:
  - Files: `resources/functionMap.php`, `functionMap_bleedingEdge.php`, `functionMap_php74delta.php`, `functionMap_php80delta.php` (+ `_bleedingEdge`), and `functionMap_php81delta.php` … `functionMap_php85delta.php`. **There is no 8.6 delta** (https://github.com/phpstan/phpstan-src/tree/2.3.x/resources).
  - The header says it was copied from Phan's `FunctionSignatureMap.php` and edited by hand.
  - It includes `Class::method` keys (e.g. `ArrayIterator::count`) and PECL entries (apcu, AMQP, cubrid), and **no properties** (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/resources/functionMap.php).
  - Deltas hold `'new'`/`'old'` **signature changes only**. For example, the 8.4 delta's `'old'` holds only `round` and `simplexml_import_dom`, with no imap, oci8 or pspell removals (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/resources/functionMap_php84delta.php).
  - It is a type-signature overlay, not an enumeration with removals.
  - Licence: phpstan is MIT (Packagist). The map also carries Phan's copyright notices.

### 3d. Other machine-readable listings

- **php.net manual, doc-en `reference/*/versions.xml`** (https://github.com/php/doc-en; licence CC-BY 3.0 per https://www.php.net/manual/en/cc.license.php):
  - One entry per function, and per method as `class::method`, e.g. `<function name='random\randomizer::getfloat' from='PHP 8 >= 8.3.0'/>`, with patch-level `from` and an optional `deprecated=`.
  - **No properties and no removal marks.** imap entries still read "PHP 8"; removal shows only as a missing major, e.g. `imap_header` "PHP 4, PHP 5, PHP 7" (https://raw.githubusercontent.com/php/doc-en/master/reference/imap/versions.xml, https://raw.githubusercontent.com/php/doc-en/master/reference/random/versions.xml).
  - Hand-maintained.
- **Roave/BetterReflection** ships no stubs of its own. It `require`s `jetbrains/phpstorm-stubs` at `"2026.2"`; licence MIT; php `~8.4.1 || ~8.5.0 || ~8.6.0` (https://raw.githubusercontent.com/Roave/BetterReflection/6.76.x/composer.json).
- **Psalm** (vimeo/psalm 6.x):
  - Full per-version maps `dictionaries/CallMap_70.php`…`CallMap_85.php`, an `autogen/` copy, and `PropertyMap.php` (https://github.com/vimeo/psalm/tree/6.x/dictionaries).
  - No 8.6. How the maps are generated was not found.

**Summary table**

| Source | Per release | Added/removed per symbol | Methods | Properties | 7.4 | xmlrpc / imap-family | Licence |
|---|---|---|---|---|---|---|---|
| php-src stubs | yes (tags) | by diff only | yes | from 8.1 | no | no / until 8.3 | PHP-3.01 (8.4); BSD-style text (8.6) |
| phpstorm-stubs v2026.2 | one tree, all versions | `@since`/`@removed`, ElementAvailable; unbundling unmarked | yes | yes (`@since`/`@removed` only) | yes | yes / yes | Apache-2.0 + CC-BY 3.0 |
| php-8-stubs 0.4.44 | one tree, 8.0–8.6 | Since/Until; unbundling unmarked | yes | not diffed | no | no / yes | MIT + PHP-3.01 |
| phpstan functionMap | base + deltas to 8.5 | signature changes only | yes | no | yes (delta) | partial | MIT (Phan-derived) |
| doc-en versions.xml | one tree | `from` only | yes | no | yes | yes | CC-BY 3.0 |

**Decision linkage:**
- Only phpstorm-stubs enumerates 7.4 together with xmlrpc and the 8.4-unbundled extensions in one tree. Its marks are third-party, partly reflection-validated, and silent on unbundling.
- php-src stubs at release tags are the only primary per-release enumeration, from 8.0 on, with properties from 8.1.
- With either choice, extension-level removals (xmlrpc in 8.0; imap, oci8, pdo_oci and pspell in 8.4) must be applied from UPGRADING, not read from per-symbol marks.

## 4. What PHPStan itself uses, and how `phpVersion` selects the API

**Verdict: ANSWERED**

- **Symbol existence and reflection** come from **jetbrains/phpstorm-stubs**, read through BetterReflection's `PhpStormStubsSourceStubber`.
  - The config reference says the bundled phpstorm-stubs "provide the signatures of built-in PHP functions, classes, and constants" (https://phpstan.org/config-reference).
  - phpstan-src 2.3.x `composer.json` pins `jetbrains/phpstorm-stubs` at `dev-master#f690ff36686b88114a0192df2b08c74768b5eafb`, `phpstan/php-8-stubs` at `0.4.43` and `ondrejmirtes/better-reflection` at `6.75.0.6` (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/composer.json).
  - The latest PHPStan release is 2.3.5 (2026-11-03, MIT; https://packagist.org/packages/phpstan/phpstan). Its exact locked pins were not read; the pins above are the 2.3.x branch's.
- **`phpVersion` → stubber:**
  - `PhpStormStubsSourceStubberFactory::create()` passes `$this->phpVersion->getVersionId()` to `PhpStormStubsSourceStubber` (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/BetterReflection/SourceStubber/PhpStormStubsSourceStubberFactory.php).
  - The stubber filters by `@since` (inclusive), `@removed` (upper bound = R−1) and `PhpStormStubsElementAvailable` (`from` inclusive, `to` with patch 99), plus deprecation (https://raw.githubusercontent.com/ondrejmirtes/BetterReflection/6.75.0.6/src/SourceLocator/SourceStubber/PhpStormStubsSourceStubber.php).
  - It filters **only for extensions in its `CORE_EXTENSIONS` list**, which includes imap, oci8, pspell, xmlrpc, wddx, interbase, recode and random, but **not `uri`**.
  - Because imap has no `@removed`, PHPStan run at `phpVersion: 80400` still sees imap functions (an inference from the two sources).
- **`phpVersion` → signatures:**
  - `SignatureMapProviderFactory::create()` returns `FunctionSignatureMapProvider` when `getVersionId() < 80000`, else `Php8SignatureMapProvider` (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/SignatureMap/SignatureMapProviderFactory.php).
  - `FunctionSignatureMapProvider` loads `functionMap.php`, then applies each delta when `getVersionId() >= 70400` … `>= 80500`. For each delta it unsets the `'old'` keys and writes the `'new'` ones (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/SignatureMap/FunctionSignatureMapProvider.php).
  - `Php8SignatureMapProvider` builds `new Php8StubsMap($phpVersion->getVersionId())` from php-8-stubs. It falls back to the functionMap for symbols not in the stubs map, and merges functionMap return types into the native ones (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/SignatureMap/Php8SignatureMapProvider.php).
- **Setting forms:**
  - `phpVersion` is an integer such as `70400`, or since 2.0 a `{min, max}` range.
  - The default is `null`, meaning the runtime version, or `config.platform.php` from the last `composer.json` found (https://phpstan.org/config-reference).

**Decision linkage:** if PHPStan becomes the oracle, its notion of "exists in version X" is phpstorm-stubs' `@since`/`@removed`. The PECL-moved extensions are not removed at 8.4 or 8.0 for it either. A map surface built from the same source would agree with the oracle on existence but would inherit the same unmarked unbundling.

## Limitations

- php-8-stubs' property handling comes from reading `extract.php`, not from inspecting generated class stubs.
- How a PHPStan `phpVersion` range (`min`/`max`) maps to the single version id passed to the stubber was not traced.
- How Psalm's CallMaps are generated was not found.
- The php-src 8.6 LICENSE text was not matched to an RFC.
- php.net's `migration80.removed-extensions.php` returned 404; php-src UPGRADING was used instead.
- `php-8.6.0RC6` is seen only as a GitHub tag. php.net does not announce it.

## URLs relied on

- https://www.php.net/supported-versions.php
- https://www.php.net/releases/index.php
- https://www.php.net/releases/index.php?json&max=10&version=8
- https://www.php.net/
- https://wiki.php.net/todo/php86
- https://github.com/php/php-src/tags
- https://raw.githubusercontent.com/php/php-src/PHP-7.4/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.0/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.1/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.2/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.3/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.4/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.5/UPGRADING
- https://raw.githubusercontent.com/php/php-src/PHP-8.6/UPGRADING
- https://www.php.net/manual/en/migration84.removed-extensions.php
- https://www.php.net/manual/en/migration74.removed-extensions.php
- https://wiki.php.net/rfc/unbundle_imap_pspell_oci8
- https://wiki.php.net/rfc/poll_api
- https://github.com/php/php-src/tree/PHP-7.4/ext
- https://github.com/php/php-src/tree/PHP-8.6/ext
- https://github.com/php/php-src/blob/PHP-7.4/ext/standard/basic_functions.stub.php (404)
- https://github.com/php/php-src/blob/PHP-8.0/build/gen_stub.php
- https://raw.githubusercontent.com/php/php-src/PHP-8.0/build/gen_stub.php
- https://raw.githubusercontent.com/php/php-src/PHP-8.1/build/gen_stub.php
- https://github.com/php/php-src/tree/PHP-8.0/ext/oci8
- https://github.com/php/php-src/tree/PHP-8.0/ext/imap
- https://github.com/php/php-src/tree/PHP-8.0/ext/com_dotnet
- https://raw.githubusercontent.com/php/php-src/PHP-8.1/ext/imap/php_imap.stub.php
- https://raw.githubusercontent.com/php/php-src/PHP-8.2/ext/imap/php_imap.stub.php
- https://raw.githubusercontent.com/php/php-src/PHP-8.3/ext/imap/php_imap.stub.php
- https://raw.githubusercontent.com/php/php-src/PHP-8.4/LICENSE
- https://raw.githubusercontent.com/php/php-src/PHP-8.6/LICENSE
- https://github.com/JetBrains/phpstorm-stubs/tree/master
- https://github.com/JetBrains/phpstorm-stubs/tags
- https://packagist.org/packages/jetbrains/phpstorm-stubs
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/README.md
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/CONTRIBUTING.md
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/meta/attributes/internal/PhpStormStubsElementAvailable.php
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/meta/attributes/Deprecated.php
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/Core/Core.php
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/standard/standard_0.php
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/random/random.php
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/imap/imap.php
- https://github.com/JetBrains/phpstorm-stubs/tree/master/xmlrpc
- https://github.com/JetBrains/phpstorm-stubs/tree/master/uri
- https://github.com/JetBrains/phpstorm-stubs/tree/master/tests/cache
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/tests/cache/php-versions.json
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/tests/REFLECTION_PARSER_README.md
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/tests/DockerImages/7.4/Dockerfile
- https://raw.githubusercontent.com/JetBrains/phpstorm-stubs/master/tests/DockerImages/8.4/Dockerfile
- https://github.com/phpstan/php-8-stubs
- https://raw.githubusercontent.com/phpstan/php-8-stubs/main/README.md
- https://packagist.org/packages/phpstan/php-8-stubs
- https://raw.githubusercontent.com/phpstan/php-8-stubs/main/extractor/extract.php
- https://raw.githubusercontent.com/phpstan/php-8-stubs/main/.github/workflows/update.yml
- https://github.com/phpstan/php-8-stubs/tree/main/stubs/ext
- https://raw.githubusercontent.com/phpstan/php-8-stubs/main/stubs/ext/imap/imap_open.php
- https://github.com/phpstan/phpstan-src/tree/2.3.x/resources
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/resources/functionMap.php
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/resources/functionMap_php84delta.php
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/composer.json
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/SignatureMap/SignatureMapProviderFactory.php
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/SignatureMap/FunctionSignatureMapProvider.php
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/SignatureMap/Php8SignatureMapProvider.php
- https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/src/Reflection/BetterReflection/SourceStubber/PhpStormStubsSourceStubberFactory.php
- https://raw.githubusercontent.com/ondrejmirtes/BetterReflection/6.75.0.6/src/SourceLocator/SourceStubber/PhpStormStubsSourceStubber.php
- https://phpstan.org/config-reference
- https://packagist.org/packages/phpstan/phpstan
- https://raw.githubusercontent.com/Roave/BetterReflection/6.76.x/composer.json
- https://github.com/Roave/BetterReflection
- https://github.com/vimeo/psalm/tree/6.x/dictionaries
- https://github.com/vimeo/psalm/tree/6.x/dictionaries/autogen
- https://raw.githubusercontent.com/php/doc-en/master/reference/imap/versions.xml
- https://raw.githubusercontent.com/php/doc-en/master/reference/random/versions.xml
- https://www.php.net/manual/en/cc.license.php
