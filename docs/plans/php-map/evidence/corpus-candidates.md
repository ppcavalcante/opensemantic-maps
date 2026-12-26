# PHP map: corpus candidates (C6)

Measured 2026-11-11. C6 picks the two open-source PHP projects pinned as
corpora. Recall is scored against the PHPStan 2.3.5 oracle (C16, C17), so a
good corpus:

- calls PHP's built-ins directly, not through a framework;
- commits a `composer.lock`, or has no dependencies;
- already type-checks under PHPStan;
- is small enough to scan well under an hour;
- is a real, maintained application that handles requests, files, SQL,
  processes or deserialization.

Nothing was installed, built or run. Composer, npm, make and every script in
the clones were left alone. Each clone is
`git clone --depth 1 --no-recurse-submodules` of the default branch into the
session scratchpad (`$S/php-corpora/<name>`), one at a time. The clones were
read only with git, grep, find, wc and `python3 -I`. Every count is a grep
over the checkout.

## Method

```
S=<session scratchpad>
git clone -q --depth 1 --no-recurse-submodules https://github.com/$repo.git $S/php-corpora/$name
git -C $S/php-corpora/$name rev-parse HEAD                          # item 1
git -C $S/php-corpora/$name log -1 --format=%cI
git -C $S/php-corpora/$name rev-parse --abbrev-ref HEAD             # the default branch
head LICENSE* COPYING*; composer.json "license"                     # item 1
EXCL=<per-candidate list> python3 -I $S/scripts/measure.py $S/php-corpora/$name   # items 2-8
git -C … ls-files | grep -E '(^|/)vendor/' | grep -c '\.php$'       # committed vendor code
```

`$S/scripts/one.sh` wraps these steps for one candidate, and
`$S/scripts/measure.py` does the counting. measure.py never executes anything
from the clone.

**Scope (item 2).** measure.py walks the clone and keeps every `.php` file,
with these exceptions:

- It skips directories named `vendor node_modules 3rdparty test tests testing
  testdata fixtures __tests__`, and every directory whose name starts with `.`.
- It skips files ending `Test.php` or `TestCase.php`.
- It skips each candidate's `EXCL` paths: bundled third-party code and test
  trees under other names (see the scope column).

"lines" counts newlines. Localisation files (`lang/`, `localization/`) are
`.php` and stay in the count.

**Built-in counts (item 6).** These are Python regexes over each file with its
comments removed: `//`, `#` (but not `#[`) and `/* */`. Strings are kept, so
`'php://input'` counts. Each count is of occurrences, not lines.

The function patterns use a lookbehind, `(?<![\w$>:])\\?name\s*\(`, so that:

- method calls (`->exec(`), static calls (`::exec(`), variables and longer
  names (`html_header(`) do not count;
- a leading `\` does count.

A declaration (`function exec(`) is dropped. Function names match
case-insensitively.

| column | pattern |
|---|---|
| sg | `\$_(GET\|POST\|REQUEST\|COOKIE\|SERVER\|FILES\|ENV\|SESSION)\b` |
| in | `php://input` |
| proc | `exec shell_exec system passthru proc_open popen` |
| unser | `unserialize` |
| eval | `eval` |
| inc$ | an `include`/`include_once`/`require`/`require_once` statement whose argument, up to `;`, contains a `$`. This is approximate: it catches `include "$dir/x.php"` and misses `include CONST . f()`. The total number of include/require statements is in the notes. |
| file | `file_get_contents fopen file_put_contents move_uploaded_file` |
| net | `curl_exec fsockopen stream_socket_client` |
| sql | `\bmysqli_\w*`, the bare word `PDO` (class and `PDO::` constants), `->query(`, `->prepare(` on any receiver. This is approximate. |
| hdr | `header setcookie` |

**Markers (item 7)** are counted on the raw text: `phpcs:ignore`,
`@codingStandardsIgnore`, `@psalm-suppress\s+Tainted`, `@phpstan-ignore`,
`nosemgrep` and `NOSONAR`. On top of the six asked for, phan-taint-check's
`SecurityCheck-*` suppressions were counted with
`grep -rhoE 'SecurityCheck-[A-Za-z]+'`.

**Composer (items 3, 4, 8).** measure.py reads each `composer.json` within two
directory levels of the root, outside the skipped directories. It reports:

- `require.php`;
- the `require` keys under `symfony/`, `laravel/`, `illuminate/`, `laminas/`,
  `zendframework/` and `yiisoft/`;
- for a `composer.lock` beside the `composer.json`: `packages` and
  `packages-dev`, and each `dist.shasum` as non-empty, empty or missing.

"fw files" counts the in-scope files with a `use Symfony\|Illuminate\|Laminas\|Zend\|yii\…`
line. It measures how much of the code imports a framework, not how much the
framework hides.

**PHPStan (item 5).** measure.py looks for `phpstan*.neon`, `*.neon.dist`,
`*.dist.neon` and `psalm*.xml` within two levels. A `find -maxdepth 3` found
the rest: `.phpstan.neon` (Cacti), `phpstan/config.neon` (Composer) and
`.phan/` (MediaWiki). The level is the `level:` line; Grav sets its level on
the command line instead. The size of a baseline is its number of
`message:`/`rawMessage:` entries, with the sum of their `count:` values in
brackets.

Scan time was not measured, since no scans were allowed on the shared machine.
Lines are the proxy. One reference point is growthbook's back-end, 284k lines,
which took 2,040 s under the JavaScript and Express rules (CLAUDE.md, Known
limits Express (j)). That is a different language and rule set, so it predicts
nothing here.

## Results: project facts (items 1–5, 8)

Every `composer.lock` measured has all its `dist` entries as GitHub zipballs
(`api.github.com/repos/…/zipball/<sha>`) with `"shasum": ""`. A dist is pinned
only by its commit `reference`, so a reviewed lock would have to take its own
hash at review time. "lock" gives runtime + dev packages.

| candidate | HEAD (date, branch) | licence | `require.php` | scope: files / lines (extra exclusions) | framework `require` (fw files) | lock (runtime + dev) | PHPStan level; baseline |
|---|---|---|---|---|---|---|---|
| vrana/adminer | 38cdecba2a413483109d9c37edeacf16346c7985 (2026-11-04, main) | Apache-2.0 or GPL-2.0-only | `>=7.4` | 176 / 44,808 | none (0) | none, and none needed: `require` is php, ext-json, ext-session | `conf/phpstan.neon` level 6 with checkNullables and a strict-rules subset; no baseline; 35 `ignoreErrors`; `require-dev` pins phpstan/phpstan 2.3.5 |
| Cacti/cacti | 42a8591b78c588f9060c7f6a36e1101341665d65 (2026-11-10, develop) | GPL-2.0-only | `^8.3` | 461 / 244,958 | 12 symfony/* (console, filesystem, finder, http-foundation, lock, mailer, notifier, password-hasher, process, security-core, security-csrf, validator), plus slim/slim ^4.14 (37 Symfony, 1 Slim) | 62 + 72 | `.phpstan.neon` level 8; baseline 1,261 entries (2,335); psalm errorLevel 8 |
| composer/composer | d9d851d93b71ba914200ccfdda2d03fc0f2c51aa (2026-11-10, main) | MIT | `^7.2.5 \|\| ^8.0` | 323 / 79,435 | symfony/console, filesystem, finder, process, 4 polyfills (69) | 30 + 6 | `phpstan/config.neon` level 8; `baseline.neon` 880 (1,339) + `baseline-8.4.neon` 57 (89) |
| dokuwiki/dokuwiki | b17325710c666925e619382c4c43e41d9807cf06 (2026-11-09, master) | GPL-2.0 | `>=8.2` | 1,270 / 146,080 (`_test`) | none (0) | 14 + 0; `vendor/` also committed (791 files) | none (phpcs and rector only) |
| FreshRSS/FreshRSS | 6af8ebcbff9f10ec8fc7573879aa6151bc68ac56 (2026-11-10, edge) | AGPL-3.0 | `>=8.2` | 505 / 95,099 (`lib/{simplepie,phpmailer,phpgt,marienfressinaud}`) | none (0); its own Minz layer | 0 + 32; the 4 runtime libraries are committed under `lib/` (67 files) | `phpstan.dist.neon` level 10, phpVersion 8.2–8.5; no baseline; 3 `ignoreErrors` |
| getgrav/grav | ae7dae8b4186cbffe469ff231d8cb606caffcbc1 (2026-11-10, develop) | MIT | `^8.3` | 574 / 129,828 | 11 symfony/* (cache, console, dotenv, event-dispatcher, http-client, process, var-dumper, var-exporter, yaml, 2 polyfills) (61) | 62 + 48 | `tests/phpstan/phpstan.neon`; level only on the command line: `-l 2` over `system/src`, `-l 6` over its Framework subset; no baseline |
| kanboard/kanboard | 37ef9101bf45ac7b963d79fe0c117729a891cfdb (2026-11-08, main) | MIT | `>=8.1.0` | 1,031 / 135,885 (`libs`) | symfony/console, finder, string, 3 contracts (44) | 18 + 27; `vendor/` also committed (241 files) | none |
| matomo-org/matomo | 9451e9ca91ecde0fc1a86dd3c0c69391473e86a8 (2026-11-11, 6.x-dev) | GPL-3.0+ | `>=8.1.0` | 2,497 / 389,562 (`libs`; 30-odd plugin submodules not cloned) | symfony/console, event-dispatcher, monolog-bridge, process, 2 polyfills (8) | 52 + 35 | `phpstan.neon` level 5; baseline 629 (707) |
| wikimedia/mediawiki | f26319a3b5e9cbd1cc8ba4e4839ef1c5f5c752a7 (2026-11-11, master) | GPL-2.0-or-later | `>=8.3.0` | 3,892 / 802,405 | symfony/event-dispatcher, mailer, mime, yaml, 3 polyfills (6) | **none** (66 `require` keys) | none (phan: `.phan/`) |
| nextcloud/server | c6aeaca10355170b65dabbb2edf144c96da003a4 (2026-11-11, master) | AGPL-3.0 (COPYING; composer.json has none) | `^8.3` | 4,483 / 537,083 (`build`) | none in `require`, which is php plus exts. Its runtime libraries come from the `3rdparty` submodule, not cloned (280 files import Symfony) | root lock 0 + 1 | none (psalm errorLevel 4; `build/psalm-baseline.xml` 429 files, 1,542 issues) |
| osTicket/osTicket | 8d38b0619649a50ee7cbbf37085f5d297fdc6f36 (2026-06-17, develop) | GPL-2.0 | no root composer.json; README "PHP version 8.2 - 8.4" | 482 / 122,039 (bundled `include/{pear,mpdf,laminas-mail,fpdf}` and 7 single-file libraries) | none at root; laminas-mail is bundled (3) | **none** at root (the bundled mpdf and laminas-mail carry locks of 7 and 71) | none |
| phpbb/phpbb | 8a4e4fd993d377a2f2d552cca11046c9042c569d (2026-11-09, master) | GPL-2.0-only | `^8.2` (`phpBB/composer.json`) | 1,325 / 305,216 | 16 symfony/*, among them http-kernel, routing, dependency-injection, twig-bridge (132) | 86 + 66 | none (psalm errorLevel 5) |
| phpmyadmin/phpmyadmin | f2beb4ceee0cc5fbfee145ee4d88db8acdb01784 (2026-11-10, master) | GPL-2.0-only | `^8.2` | 764 / 146,117 | symfony/config, dependency-injection, expression-language, 4 polyfills; laminas/laminas-httphandlerrunner (15) | 34 + 108 | `phpstan.neon.dist` level max; baseline 2,687 (5,134); psalm level 1 with a 4,802-issue baseline |
| roundcube/roundcubemail | 45a630ccf41f48e587c08f36b2f028e76e6acd88 (2026-11-09, master) | GPL-3.0-or-later | `>=8.1` | 286 / 106,720 | 2 polyfills only (0) | **none** (17 runtime packages: guzzle, pear/*, …) | `phpstan.neon.dist` level 4; no baseline; 16 `ignoreErrors` |
| shaarli/Shaarli | c8d6b6f44c66bbd881643ad53e99e738f2df7acb (2026-11-08, master) | MIT (composer.json); COPYING says zlib/libpng | `>=7.4` | 145 / 19,998 | none of the four, but slim/slim ^3.0 (45 files import Slim) | 17 + 32 | none |
| YOURLS/YOURLS | b5b94b944b945ff91963ca02d456e48034e1778c (2026-11-10, master) | MIT | `^8.1` | 50 / 15,932 | 2 polyfills only (0) | 14 + 0; `includes/vendor/` also committed (204 files) | none |

Cacti was added as a candidate: it is a classic request-driven PHP app that
also runs commands from CLI pollers.

## Results: direct built-in use and markers (items 6, 7)

Counts are over the scope of the table above.

| candidate | sg | in | proc | unser | eval | inc$ | file | net | sql | hdr | **total** | per kLOC | markers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| adminer | 1,032 | 0 | 2 | 1 | 0 | 24 | 42 | 1 | 95 | 41 | **1,238** | 27.6 | none |
| cacti | 1,483 | 1 | 105 | 5 | 1 | 87 | 138 | 7 | 39 | 562 | **2,428** | 9.9 | @phpstan-ignore 36, nosemgrep 1 |
| composer | 34 | 0 | 5 | 0 | 2 | 67 | 77 | 0 | 7 | 2 | **194** | 2.4 | @phpstan-ignore 37 |
| dokuwiki | 180 | 3 | 6 | 4 | 1 | 56 | 57 | 2 | 39 | 87 | **435** | 3.0 | phpcs:ignore 4 |
| freshrss | 373 | 4 | 11 | 0 | 1 | 29 | 75 | 3 | 404 | 173 | **1,073** | 11.3 | @phpstan-ignore 54 |
| grav | 118 | 2 | 5 | 13 | 0 | 31 | 141 | 1 | 40 | 29 | **380** | 2.9 | @phpstan-ignore 19 |
| kanboard | 16 | 1 | 1 | 1 | 0 | 26 | 23 | 1 | 508 | 7 | **584** | 4.3 | none |
| matomo | 424 | 2 | 43 | 1 | 0 | 25 | 97 | 2 | 181 | 11 | **786** | 2.0 | phpcs:ignore 19, @phpstan-ignore 1 |
| mediawiki | 111 | 2 | 18 | 30 | 5 | 64 | 235 | 3 | 201 | 3 | **672** | 0.8 | phpcs:ignore 359, NOSONAR 1; phan `SecurityCheck-*` 42 |
| nextcloud | 96 | 4 | 6 | 10 | 0 | 94 | 169 | 2 | 81 | 103 | **565** | 1.1 | none |
| osticket | 2,199 | 1 | 11 | 5 | 5 | 84 | 59 | 4 | 10 | 78 | **2,456** | 20.1 | none in scope |
| phpbb | 216 | 1 | 2 | 31 | 9 | 364 | 112 | 6 | 61 | 31 | **833** | 2.7 | phpcs:ignore 1 |
| phpmyadmin | 1,347 | 1 | 3 | 1 | 0 | 6 | 36 | 1 | 155 | 12 | **1,562** | 10.7 | phpcs:ignore 28, @phpstan-ignore 15 |
| roundcube | 1,000 | 3 | 22 | 13 | 1 | 38 | 73 | 4 | 175 | 42 | **1,371** | 12.8 | @phpstan-ignore 96 |
| shaarli | 43 | 0 | 0 | 2 | 0 | 6 | 36 | 3 | 0 | 7 | **97** | 4.9 | none |
| yourls | 243 | 0 | 0 | 1 | 0 | 2 | 7 | 0 | 10 | 14 | **277** | 17.4 | none |

`@codingStandardsIgnore`, `@psalm-suppress Tainted…` and `nosemgrep` were 0
everywhere in scope, except Cacti's single `nosemgrep`. osTicket's 7
`phpcs:ignore` and 7 `@codingStandardsIgnore` are all in its bundled libraries.

None of the `phpcs:ignore` markers is a security sniff, except MediaWiki's.
Measured by sniff name:

- phpMyAdmin, Matomo, FreshRSS and DokuWiki mostly silence
  `Generic.PHP.NoSilencedErrors`, `Generic.Files.LineLength`, PSR naming and
  Slevomat style. phpMyAdmin has 3 `Generic.PHP.ForbiddenFunctions`.
- MediaWiki has 10 `MediaWiki.Usage.ForbiddenFunctions` on dangerous
  functions: eval 4, assert 3, passthru 2, extract 1.
- MediaWiki also has 42 phan-taint-check suppressions: DoubleEscaped 18,
  XSS 16, SQLInjection 6, ReDoS 1, RCE 1.

So MediaWiki is the only candidate with a security-lint floor (C8). On every
other candidate the floor would be 0/0, as on the JavaScript and Express
corpora.

Total include/require statements in scope, to read beside inc$:

| adminer | cacti | composer | dokuwiki | freshrss | grav | kanboard | matomo | mediawiki | nextcloud | osticket | phpbb | phpmyadmin | roundcube | shaarli | yourls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 134 | 1,181 | 124 | 136 | 128 | 38 | 79 | 149 | 624 | 320 | 905 | 397 | 27 | 64 | 17 | 38 |

Further counts (same method, not part of the total) show where a candidate's
emphasis lies:

| candidate | `getenv`/`putenv` | `unlink rename mkdir rmdir copy chmod symlink tempnam tmpfile` | `ZipArchive`/`PharData`/`Phar`/`phar://`/`gzopen` | any `curl_*(` | `$argv`/`$argc` |
|---|---|---|---|---|---|
| adminer | 1 | 17 | 3 | 0 | 1 |
| cacti | 55 | 153 | 9 | 34 | 8 |
| composer | 5 | 50 | 163 | 50 | 0 |
| dokuwiki | 7 | 88 | 2 | 0 | 5 |
| freshrss | 7 | 57 | 4 | 30 | 3 |
| grav | 11 | 147 | 62 | 0 | 17 |
| phpmyadmin | 3 | 7 | 7 | 18 | 0 |
| roundcube | 4 | 50 | 10 | 0 | 0 |

## Notes on the rows

- **Spot checks.** A plain `grep -rhoE` over Adminer, tests included, gives
  1,060 superglobals against measure.py's 1,032 without them. Some counts
  were broken down by name:
  - Cacti's 562 hdr are mostly `header('Location: …')` redirects, 23 of
    them in `plugins.php`.
  - Cacti's proc are `shell_exec` 47, `exec` 40, `proc_open` 12, `popen` 3
    and `system` 2.
  - phpMyAdmin's superglobals are `$_POST` 718, `$_SESSION` 428 and
    `$_REQUEST` 116 (`src/Controllers/Table/Structure/SaveController.php`
    alone has 66 `$_POST`).
  - The sql column is mostly the word `PDO` on Kanboard (403 of 508) and
    FreshRSS (350 of 404), and `->query(` on Roundcube (145) and Adminer (74).
- **Adminer.** Its PHPStan config analyses `adminer/` and `editor/`, not
  `plugins/`, and reads the MySQL driver first for its annotations. Its 35
  `ignoreErrors` include undefined methods and properties on `Adminer\Driver`
  and `Adminer\Result`, because each database driver defines the same class
  names under a runtime condition. Its SQL reaches many database extensions
  directly: `pg_*(` 42, `oci_*(` 19 (oci8 was removed in 8.4, C9),
  `sqlsrv_*(` 17, `mysqli` 12, `SQLite3` 5 and `PDO` 69.
- **Cacti.** Symfony is imported for Validator (25 files), Notifier (14),
  Mailer (9), Console (9), Mime (5), Process, Lock and Finder (3 each). Only
  one `new Process(` site exists, against 105 direct process calls, so
  Symfony does not hide the built-ins. Slim is used only by
  `api/public/index.php`. The default branch, `develop`, is the 1.3 line in
  development, not the released 1.2.x. Its PHPStan bootstrap loads
  `include/vendor/autoload.php`, so the oracle needs the locked packages.
- **FreshRSS.** `excludePaths.analyse` in `phpstan.dist.neon` is exactly
  the four vendored libraries excluded here. They are committed, so PHPStan
  can scan them with no fetch. The lock holds only dev tools (phpunit,
  phpstan and its rule sets).
  - Feed fetching mostly goes through the bundled SimplePie, which is out of
    scope. In scope remain `file_get_contents(` 32, `curl_init(` 5,
    `curl_exec(` 3 and `curl_setopt*(` 14.
  - `p/` holds the public entry points, the API ones among them; 4
    `php://input` reads are in scope.
- **Composer.** Most process work goes through Symfony Process
  (`ProcessExecutor`), so it has only 5 direct process calls. HTTP goes
  through `curl_multi_*` (50 `curl_*(` calls) and stream wrappers; archive
  handling (163) is its strength. It is a CLI, so it reads 34 superglobals
  and no request input.
- **MediaWiki** has no committed lock, and its type checker is phan. At 802k
  lines it is 3.3 times Cacti. It is the only candidate with real
  security-lint suppressions.
- **Nextcloud's** runtime libraries live in the `3rdparty` submodule, which
  has its own repository and was not cloned. 280 in-scope files import
  Symfony through it, and its own OCP/AppFramework layer wraps most
  request handling.
- **osTicket's** default branch was last committed on 2026-06-17 (release
  notes for v1.18.4). It has no root `composer.json`, bundles its libraries
  in `include/`, and has no PHPStan configuration.
- **Shaarli** is built on Slim 3, a framework outside the four named, with
  45 of its 145 files importing it.
- **Line counts include localisation files.** Examples are DokuWiki's
  `inc/lang` and `lib/plugins/*/lang`, MediaWiki's `languages/` (62k lines)
  and Roundcube's `program/localization` (not `.php`, so not counted).

## Ranking

Each candidate is ranked on four things, in this order:

1. direct, broad built-in use: the total, its density, and how many of the
   ten columns reach 5;
2. oracle readiness: PHPStan level and baseline, and dependencies a reviewed
   lock can supply;
3. framework share;
4. size.

| # | candidate | why |
|---|---|---|
| 1 | FreshRSS | 1,073 uses (11.3/kLOC) across superglobals, SQL, headers, files, processes and outbound fetches. PHPStan level 10 with no baseline. No runtime packages to fetch. No framework. 95k lines |
| 2 | Cacti | The most uses (2,428), and the only candidate heavy on processes (105) and environment (55). PHPStan level 8, but with a 1,261-entry baseline. Lock of 62 runtime packages. Symfony in 37 of 461 files, not hiding built-ins. 245k lines |
| 3 | Adminer | The densest (27.6/kLOC), with SQL across 6 database extensions. No dependencies at all. Pins PHPStan 2.3.5 itself (level 6, 35 ignores). 45k lines. Thin on processes, unserialize and network |
| 4 | Roundcube | 1,371 uses with breadth (process 22, unserialize 13). No framework. But **no lock** for 17 runtime packages, and PHPStan only at level 4 |
| 5 | phpMyAdmin | 1,562 uses, superglobal- and SQL-heavy. PHPStan max, but the largest baseline (2,687 entries). Symfony DI in 15 files. Lock of 34 |
| 6 | osTicket | 2,456 uses (20.1/kLOC), but no PHPStan configuration, no root Composer, bundled libraries, and no commit since June |
| 7 | Composer | The CLI candidate (archives, curl_multi, files), but process work goes through Symfony Process and few built-ins are in the list (194). PHPStan 8 with an 880-entry baseline |
| 8 | YOURLS | Request-driven but only 16k lines. No PHPStan |
| 9 | DokuWiki | File-based storage, no framework, lock committed, but no PHPStan and only 3.0 uses/kLOC |
| 10 | Kanboard | SQL goes through its own PicoDB layer (PDO). Little else. No PHPStan |
| 11 | Grav | Symfony in 61 files. PHPStan at level 2 |
| 12 | Shaarli | Built on Slim 3. 20k lines, 97 uses |
| 13 | phpBB | Symfony kernel, routing and DI in 132 files. 305k lines. Psalm only |
| 14 | Matomo | 390k lines at 2.0 uses/kLOC. PHPStan 5 with a 629-entry baseline |
| 15 | Nextcloud | 537k lines at 1.1 uses/kLOC. Its own framework; runtime libraries in a submodule. Psalm only |
| 16 | MediaWiki | 802k lines at 0.8 uses/kLOC. No lock; phan, not PHPStan. The only candidate with a security-lint floor |

## Picks

1. **FreshRSS/FreshRSS @ `6af8ebcbff9f10ec8fc7573879aa6151bc68ac56`** is the
   request-driven web app. A feed reader with a web UI, a public API and a
   CLI, it reads requests, runs PDO SQL, sets headers, writes files and
   fetches from the network. Of all the candidates, it is the one PHPStan
   already checks hardest: level 10 with no baseline.
   - Costs:
     - 95,099 lines in scope (505 files).
     - No framework share.
     - No missing lock. The runtime libraries are committed in `lib/`, and
       its lock holds only dev tools, so the oracle needs no fetch at all.
     - The licence is AGPL-3.0.
   - Weak spots:
     - unserialize is 0 and eval 1.
     - Most outbound HTTP is inside SimplePie, out of scope: in-scope net is
       3, `curl_*` 30.
     - The default branch is `edge`.
2. **Cacti/cacti @ `42a8591b78c588f9060c7f6a36e1101341665d65`** is the
   process-heavy one. A monitoring app whose CLI pollers and web UI shell
   out to rrdtool, SNMP and ping, it has the most process (105),
   environment (55), file-mutation (153) and header (562) uses of any
   candidate.
   - Costs:
     - Size: 244,958 lines (461 files), 2.6 times FreshRSS and the largest
       candidate worth picking. Scan time is unmeasured.
     - Framework share: 37 of 461 files import Symfony (Validator, Notifier,
       Mailer, Console), and 1 imports Slim. Only one process call goes
       through Symfony Process.
     - Lock: 62 runtime + 72 dev packages, all GitHub zipballs with an empty
       shasum. The PHPStan bootstrap needs them.
     - PHPStan level 8 carries a 1,261-entry baseline (2,335 errors).
     - `develop` is the 1.3 development line, not the released 1.2.x.

**The alternate is vrana/adminer @ `38cdecba2a413483109d9c37edeacf16346c7985`.**
Take it if Cacti's size or lock is too costly. It has no dependencies at all,
44,808 lines, and pins PHPStan 2.3.5 itself. Its 1,238 uses reach six database
extensions, among them oci8, which was removed in 8.4. The cost is
Adminer + FreshRSS: two request-driven apps, with almost no processes (2),
unserialize (1) or network (1).

Neither pick has a security-lint marker in scope, so the C8 floor would be 0/0
on both. MediaWiki is the only candidate with one (42 phan `SecurityCheck-*`
and 10 `ForbiddenFunctions` suppressions), at 802k lines with no lock.

Ruled out:

- On framework share: Shaarli (Slim 3), phpBB (Symfony kernel and DI), Grav
  (Symfony in 61 files) and Nextcloud (its own framework, libraries in a
  submodule).
- On oracle readiness: Roundcube (no lock, PHPStan level 4), osTicket (no
  PHPStan, no Composer, stale), DokuWiki, Kanboard and YOURLS (no PHPStan),
  and MediaWiki (no lock, phan).
- On size and density: Matomo, MediaWiki, Nextcloud.
- On thin direct use: Composer (194 uses; Symfony Process carries its
  process work).
