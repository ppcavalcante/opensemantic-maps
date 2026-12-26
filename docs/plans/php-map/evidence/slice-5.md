## What was built

Slice 5 wires the PHP map into `make regress-php` end to end on FreshRSS and Cacti, with the seed
map (C104). Nothing outside `rules/php`, `tests/php` and `coverage/php-*` among the generated
files changed (the immutability check below).

- `tools/phpdeps.py` (new; C35, C60, C78 (1); P50–P53, P84). Four subcommands:
  - `check-lock LOCK` (exit 2 on a bad line, naming its number): four tab-separated ASCII fields
    `<vendor>/<package>\t<version>\thttps://api.github.com/repos/<owner>/<repo>/zipball/<40 hex>\t<sha256>`,
    no duplicate name, no `.`/`..` repository, and none of C34's names
    (`phpstan/*`, `jetbrains/phpstorm-stubs`, `nikic/php-parser`, the better-reflection forks).
  - `fetch LOCK DIR`: when `verify` already passes, no request is made (P53). Otherwise each
    zipball is fetched from `api.github.com`, which must answer exactly one 302 to
    `https://codeload.github.com` (the origin compared as written: no userinfo, port, other host,
    `http`, or a second redirect), and codeload must answer 200, chunked or with a length. The
    request carries `User-Agent: phpdeps` and `Accept-Encoding: identity`, and no credentials.
    The body is capped at 128 MiB, read with a per-read socket timeout re-armed to what is left
    of a 900 s deadline, hashed, and compared with the lock. The deadline is wall clock per
    package (fix round 1): a watchdog timer, armed before the first connection, shuts the
    connection down when it passes (on a duplicate of the TCP socket's descriptor, taken before
    the TLS handshake through http.client's `_create_connection` hook), so a header line, a
    chunk-size line or a body sent one byte at a time ends there too (P84); a connection made
    after it is shut at once.
    Extraction refuses unprintable names, backslashes, absolute paths, `..`, empty segments,
    symlinks and special modes, encrypted entries and any compression but stored or deflated
    (fix round 1: these raised an uncaught `RuntimeError`/`NotImplementedError`), a file beside
    the top directory, names equal under NFC and
    case folding, file/directory collisions, more than 100,000 members, a file over 32 MiB, a
    total over 512 MiB, an inflate ratio over 200 above 1 MiB, and a top directory that is not
    one `…-<ref[:7]>`. Files are written `O_EXCL|O_NOFOLLOW`, mode 0644 (P52). The tree is
    built in a staging directory beside DIR and swapped in whole, with a `.manifest`.
  - `verify LOCK DIR` (exit 1): DIR holds exactly `.manifest`, a regular file, and `pkgs/`, a
    directory, neither a symlink (fix round 1); the manifest's lock
    lines equal the lock; every file's sha256 is the manifest's; no stray, missing, changed or
    executable file; the packages are exactly the lock's names.
  - `digest DIR [--skip NAME]` (exit 1): one sha256 over every path's mode, file content and
    symlink target, leaving out the named top-level entries. `regress-php` digests `.php-deps`
    with it (C35), and each corpus's `.git` with `--skip objects` (C87).
- `tools/oracle/php/deps/cacti.lock` (new; reviewed below): 62 packages.
- `maps/php.yaml` (new, the seed, C104): 13 entries and 1 exclusion. Sinks: `PDO.PDO`
  (net-outbound), `PDO.PDO.exec`, `prepare`, `query` (sql), `language.backtick`,
  `standard.exec` (process-exec), `language.eval` (code-eval), `standard.unserialize`
  (deserialize). Sources (http-request): `stream.php://input`, `$_COOKIE`, `$_GET`, `$_POST`,
  `$_REQUEST`. Every note starts `seed, provisional (C104):` and cites its precedent in an
  earlier map. `make generate` wrote `rules/php/poi-sink.yaml`, `poi-source.yaml`,
  `tests/php/generated/poi-{sink,source}/01.php` and `coverage/php-coverage.json` (6,016
  symbols: 13 mapped, 1 excluded, 6,002 unreviewed); real 1,240.68 s.
- `Makefile`:
  - `php-deps` runs each corpus's `fetch` under `$(LIMIT) --seconds $(PHP_DEPS_SECONDS)`
    (tools/limit.py, 3,600 s; fix round 1), which also bounds name resolution, the one wait the
    per-package watchdog cannot cut.
  - `php-deps`: for every `PHP_CORPORA` corpus with a lock, `check-lock`, `fetch`, `verify`,
    then `<c>: N packages verified`; no lock at all is an error.
  - `regress-php` (C51, C73, C87, C114, C118), per corpus: `corpus.py verify` and `files`; the
    deps tree verified against its lock; the scan-dirs list (the deps tree, then
    `PHP_SCAN_DIRS_<c>`, absolute); the `.git` digest (every path but `objects/`); the oracle
    through `PHP_ORACLE` under `ORACLE_SECONDS`; the `.git` digest compared before any git
    command, then `corpus.py verify` again (either failing: `<c>: corpus changed during
    oracle`); `oracle s:`; the overlay; one scan of `rules/php` with the corpus's own overlay,
    timed (`scan s:`); feed; recall map-alone and +overlay (an `error-file` or
    `internal-error` count fails the corpus); the phpcs floor; `source-sink` map list printed,
    +overlay list as JSON, both counts and the by-origin lines. `.php-deps` is digested before
    the loop and again in an `EXIT` trap: a difference is `error: <deps> changed during
    regress-php`.
  - `regress` appends `regress-php`; `PHP_TEST_MODULES` gains `test_phpdeps` and
    `test_regress_php`; `.PHONY`; the stale `regress` and `SCAN_SECONDS_<corpus>` comments.
- `tests/tools/test_phpdeps.py` (new): P50–P53, P77, P84 against a local TLS server with a
  test CA; P54 measured (`PHP_MEASURE`).
- `tests/tools/test_regress_php.py` (new): P72 (dry runs; the recipe's own `scan_dirs` run in
  bash) and P74 (`make regress-php` for real on fixture corpora, with the pinned oracle or a
  stub `PHP_ORACLE`, C94).
- `tests/tools/test_regress_javascript.py`: `MakefileSelectors` gains a PHP map, and E43 checks
  that regress-php's one scan takes `rules/php` and its corpus's own overlays only (C111).
- `.gitignore` already held `.php-deps/` and `.php-tool/` (slice 1); P77 checks them.
- Evidence scripts: `lock-5.py` (the lock review) and `overrides-5.py` (C133's count).

## Measurements

The measured lines below (`- recall:`, `- time:`, `- oracle:`) come from the witness of record's stage a (`bash evidence/witness-5.sh scan-results/php-map/w5 a`, 2026-11-18 18:42:56–18:46:07, after fix round 1, load 9.97 / 12.52 / 13.39 at the start), which witness step (4) compares them with. Engineering's earlier run of the same commands (2026-11-18, load averages 20–36) is kept beside them where it differs.

### `make php-deps`
- First run (fetch): exit 0, `cacti: 62 packages verified`, real 44.20 s. The tree is 26 MB,
  3,262 files under `pkgs/`, the review's count.
- Second run: real 1.16 s, no request (verify passes first, P53).

### `make regress-php` (witness: exit 0; real 112.70 s; `uptime` right after: 12.65 / 12.50 / 13.25. Engineering's run: real 254.76 s, load 36.43 / 31.41 / 25.05 after)

FreshRSS (641 files; scan-dirs `lib/marienfressinaud lib/phpgt lib/phpmailer lib/simplepie`):
- oracle 23.2 s; scan 3.4 s (engineering's run: 57.1 s, 9.5 s) (`299 findings, 9 errors`); engine errors 9, partial parse 9 (the
  nine `PartialParsing` files of slice 4).
- map: 149 sites, 149 found, recall 100.0%; 202 points, 1 over-match, precision 99.5%.
- +overlay: 149/149, recall 100.0%; 293 points, 92 over-matches, precision 68.6%.
  - **C133:** 91 of the 92 over-matches sit on calls the oracle counted `overrides-builtin`:
    `PDO.PDO.prepare` 57, `exec` 22, `query` 12, all on `$this->pdo` (a `Minz_Pdo`). The other
    is the map's class point below. Without the 91, +overlay would be 202 points, 1 over-match.
    `overrides-5.py` gives `over-match 92 (map 1, overlay 91); on overrides-builtin lines 91
    (map 0, overlay 91)`, and its 92 equals recall's.
- test-file sites 453; `overrides-builtin=206`; every other counted category 0.
- floor: `0/0 (no markers in scope)`, `0/0 (no blocks in scope)`; 1 phpcs marker with no
  listed code.
- `source-sink` map 0, +overlay 0.

Cacti (459 files; scan-dirs `.php-deps/cacti/pkgs`):
- oracle 73.1 s; scan 8.4 s (engineering's run: 162.0 s, 16.9 s) (`176 findings, 0 errors`); engine errors 0, partial parse 0.
- map: 173 sites, 172 found, recall 99.4%; 174 points, 0 over-match, precision 100.0%. The miss
  is `lib/database.php:1450`, `$db_conn->prepare(…)` after `$db_conn instanceof PDO`: no type
  in view for the map.
- +overlay: 173/173, recall 100.0%; 176 points, 1 over-match, precision 99.4%. C133's count is
  0 (`overrides-5.py`: `over-match 1 (map 0, overlay 1); on overrides-builtin lines 0`).
- `overrides-builtin=4`, `dynamic-callee=5`; every other counted category 0.
- floor: both 0/0; 0 phpcs markers with no listed code.
- `source-sink` map 0, +overlay 0.

- recall: freshrss map 149/149 100.0%
- recall: freshrss +overlay 149/149 100.0%
- recall: cacti map 172/173 99.4%
- recall: cacti +overlay 173/173 100.0%
- time: oracle freshrss 23.2 s, oracle cacti 73.1 s, scan freshrss 3.4 s, scan cacti 8.4 s, regress 112.70 s, load 12.65/12.50/13.25

No value is over half its limit (`ORACLE_SECONDS` and `SCAN_SECONDS` are 1,800), so no time
watch is opened.

### Cacti's oracle with dependencies (witness step (3); P47's second half, C106 (2), C118)

The regress's own `files` and `scan-dirs` lists, `/usr/bin/time -l`, under `tools/limit.py
--seconds 1800`: witness exit 0, 18:44:50–18:46:07, load 12.65 / 12.50 / 13.25 at the start. Engineering's run: 154.75 s, 664,403,968 max RSS, at load 25.45 after.

- oracle: cacti 76.94 s, 664272896 max RSS

Its TSV with `refused.tsv` appended (empty) is byte-identical to the regress's `oracle.tsv`.
Against slice 3's run without dependencies (67.01 s, 634,486,784 max RSS, under a lower load):
20,843 sites against 20,833, 60 receiver facts against 54, the same 9 counts and 459 `#file`
lines. The dependencies' types add 12 site rows and remove 2: 7 `Core.Exception` in
`lib/CactiEmailChannel.php`, `CactiMailerTransport.php` and `CactiMd5FileFinder.php`, 3
`SPL.SplFileInfo` members and 1 `Core.Countable.count`; `lib/functions.php:7000`'s
`Core.Throwable.getMessage` becomes `Core.Exception.getMessage`, and `cli/md5sum.php:171`'s
`Core.Throwable.getMessage` is gone.

### Lock review

Cacti's `composer.lock` at the pinned commit `42a8591b78c588f9060c7f6a36e1101341665d65`
(sha256 `37713c0b6f672f5218012c302c6ba9831fb467e429961d72f93153e5d326ca4c`) was read as data
by `evidence/lock-5.py` (json under an 8 MiB cap; `packages` only, never `packages-dev`):

    .venv/bin/python -I docs/plans/php-map/evidence/lock-5.py corpus/cacti/composer.lock \
      scan-results/php-map/lock-review/zips > cacti.lock 2> review.tsv     # exit=0

- 62 packages, all `type: library` (no `composer-plugin`), each with a `zip` dist at
  `https://api.github.com/repos/<owner>/<repo>/zipball/<ref>` and a `git` source at
  `https://github.com/<owner>/<repo>.git` naming the same repository (case-insensitive), with
  the URL's ref equal to `dist.reference` and `source.reference`. No package has a non-GitHub
  source, so the plan held (62, all GitHub).
- None is a C34 name: `cut -f1 tools/oracle/php/deps/cacti.lock | grep -cxE
  'jetbrains/phpstorm-stubs|nikic/php-parser|phpstan/.*'` prints 0.
- Each zipball was fetched once by phpdeps's own `_get` (api.github.com, one 302 to
  codeload.github.com, `User-Agent: phpdeps`, no credentials), hashed, and extracted under
  phpdeps's refusals into a temporary directory. The sha256 column is from that fetch.
  `make php-deps` then fetched all 62 again, independently, and every sha256 matched.
- 16 packages live under a GitHub owner other than their Composer vendor; composer.lock's
  dist and source agree on each, and each is the project's own home: `firebase/php-jwt`
  (googleapis), `guzzlehttp/*` (guzzle), `league/oauth2-*` (thephpleague), `onelogin/php-saml`
  (SAML-Toolkits), `psr/*` (php-fig), `slim/slim` (slimphp).
- Totals: 5,593,452 zip bytes; 3,262 files, 18,305,398 bytes extracted. The largest zip is
  `lipis/flag-icons` (1,463,780 bytes, 574 files). The highest inflate ratio of an entry over
  64 KiB is 10.9 (`symfony/polyfill-intl-idn`), against phpdeps's cap of 200.
- `tools/oracle/php/deps/cacti.lock` is the script's stdout unchanged: 62 lines,
  `check-lock` exit 0, sha256 `bf4a82a88a8c2f6744c08af2138a53fdd570071b10e0ff9200ac980bb875dc60`.
- The review checks provenance and shape, not the packages' code: what runs is PHPStan reading
  them as data inside the jail, never Composer.

| package | version | source | ref | sha256 (own fetch) | zip bytes | files |
|---|---|---|---|---|---|---|
| doctrine/lexer | 3.0.1 | https://github.com/doctrine/lexer | `31ad66abc0fc9e1a1f2d9bc6a42668d2fbbcd6dd` | `45704eb5352caba856b7af3955e5d31f6e6c0d491d0a23641c10b5d06eb75ff9` | 5591 | 6 |
| egulias/email-validator | 4.0.4 | https://github.com/egulias/EmailValidator | `d42c8731f0624ad6bdc8d3e5e9a4524f68801cfa` | `76ab413a7b2a4331245bbc2a9bc447a3712ebdea969e6f7cd8dce4eff5c63f02` | 56251 | 90 |
| firebase/php-jwt | v7.2.1 | https://github.com/googleapis/php-jwt | `0501f5729b9e2448516674aff07c7d1727869b8e` | `22aac93a4ef3d44eac8c97880937b495d8a9af30b3e3c2930f05c4ee53c16c02` | 27471 | 13 |
| greew/oauth2-azure-provider | v2.0.0 | https://github.com/greew/oauth2-azure-provider | `92078ba8c76003e8164da2b4c02104a833d8391b` | `c62dfd1252700205d5725d98a6b84ff38c68138ef67210925dbcb742284d1995` | 8716 | 9 |
| guzzlehttp/guzzle | 7.15.5 | https://github.com/guzzle/guzzle | `ee80339fd9177ba44c49cdb653ff02a4d1106b9a` | `49280de46505771825392e12de0cc3e33819094fe5e23e413b882b9f2ae8572e` | 179826 | 53 |
| guzzlehttp/promises | 2.5.3 | https://github.com/guzzle/promises | `cde49999552d185d64715fe9c1f77a2aadd2f9f1` | `d2f5ca4a1fab3238facd329b690b76323261d84528487a8ea370d10d828a5d33` | 28535 | 21 |
| guzzlehttp/psr7 | 2.13.1 | https://github.com/guzzle/psr7 | `95e7828100de18b4e269fb1703be530082d5166d` | `3d3cf10932da10289604a3ce3e651af1af0282c22b821f3535b7acb0bee0dc20` | 96773 | 37 |
| hayageek/oauth2-yahoo | 2.0.5 | https://github.com/hayageek/oauth2-yahoo | `57fb5b979fdca93bd087e62a3a3c67d2e31c0cfd` | `1e691e86a213fa3f9001bdef4f60452422927acea51521d5d40728d7701b97f4` | 9014 | 11 |
| jfcherng/php-color-output | 3.0.0 | https://github.com/jfcherng/php-color-output | `6c7bf16686cc6a291647fcb87491640a2d5edd20` | `9e4e302da49fcec14987a688162e5014c3fb9ebba553bd84928dcb5bfdc82756` | 23355 | 10 |
| jfcherng/php-diff | 7.0.1 | https://github.com/jfcherng/php-diff | `38bd25b2ca59e2fe0d8dd209b5557ca193b73a43` | `0770dd6e79bd6f4eeb1b51597906a21720f62fe4d7df77214c2ae78ce9de53ea` | 101470 | 73 |
| jfcherng/php-mb-string | 2.0.1 | https://github.com/jfcherng/php-mb-string | `8407bfefde47849c9e7c9594e6de2ac85a0f845d` | `d11c735fe7248e26d9e76d4b891d4a2cd658c13122fd52091341d62e6abfd0a2` | 23478 | 7 |
| jfcherng/php-sequence-matcher | 5.0.0 | https://github.com/jfcherng/php-sequence-matcher | `99dcf7480e4ef0a4c7a21a6aafa34c0cb2f112db` | `fa158200670b5a7dce93593b8a7b3c4b02d21e2b19e40bde7f579da13d136fcb` | 29572 | 8 |
| league/oauth2-client | 2.9.1 | https://github.com/thephpleague/oauth2-client | `8cedfef9d01a8d1fd2ecfabb41734b17592c4b71` | `57cf2c62e256a95a8c2cfd16b3d5e25f944338f91a1104852cd0dd42bbc72dc6` | 36394 | 31 |
| league/oauth2-google | 5.0.0 | https://github.com/thephpleague/oauth2-google | `23ba9a808fd88d7c9a9fdec5548c4861b3a4b295` | `9c98c910de7281069327916c4f5c281b547bdab6b04886086dc0eb20f486bee5` | 10050 | 8 |
| lipis/flag-icons | v7.6.0 | https://github.com/lipis/flag-icons | `0d8909b00aa8418802a5abf2afa82356b129a7ef` | `445f4b51f21007df32d725d088942dec1df171577806807ffb73ff87533e3cf8` | 1463780 | 574 |
| mikepultz/netdns2 | v2.0.8 | https://github.com/mikepultz/netdns2 | `37dcffabf099a33871a9870834a6976f92d4b2ec` | `2180651e10b6a4106607edf2fb2f4e752cd4a7f36c2dd72560e0fd8890d61ba5` | 251129 | 155 |
| myclabs/php-enum | 1.8.5 | https://github.com/myclabs/php-enum | `e7be26966b7398204a234f8673fdad5ac6277802` | `3e75c7c7210fea69d68c896c7faee756d21a70b3a940a27d72f0a4030f39f1f8` | 8549 | 7 |
| nikic/fast-route | 1.3.1 | https://github.com/nikic/FastRoute | `7476684f39bb9124b3be69ed3d84b66723920298` | `f147bf4ed09cb9d273eb28355db8355ba5d77a4aea6e986190e25d8a658178e7` | 20413 | 24 |
| onelogin/php-saml | 4.3.2 | https://github.com/SAML-Toolkits/php-saml | `26b3a47349415e5b7aa300ba4ab7fc316c65f19e` | `be6c2aa729ed69b670477b5a9bbd7f7d71489070373a4df8760707bff9caa34d` | 109115 | 35 |
| paragonie/constant_time_encoding | v3.1.3 | https://github.com/paragonie/constant_time_encoding | `d5b01a39b3415c2cd581d3bd3a3575c1ebbd8e77` | `a2997299df0a6307136355ec36e8aee3c0b730e3602f80a7dcf2839dc30662dc` | 23613 | 14 |
| php-mqtt/client | v2.3.2 | https://github.com/php-mqtt/client | `97df2f592599f72fb7975eb504333a8df3841ea9` | `b9e09c8420009a452888b99c2c7037c0a8d02ef46badacb3b120f58d5099bedc` | 100941 | 70 |
| phpseclib/phpseclib | 4.0.2 | https://github.com/phpseclib/phpseclib | `1fe20b9acb08ce810cec24d8a9d02e7c13426e4c` | `e7e19b48f0ea967b1e8959faa420cebd87fd5baecaf540b8ca36258b8010206a` | 795912 | 548 |
| psr/container | 2.0.2 | https://github.com/php-fig/container | `c71ecc56dfe541dbd90c5360474fbc405f8d5963` | `3111f5b69d3a0f690f5f92d7aeacfb247f5ebd3c175088cce4b098e5d1b06ad7` | 3631 | 7 |
| psr/event-dispatcher | 1.0.0 | https://github.com/php-fig/event-dispatcher | `dbefd12671e8a14ec7f180cab83036ed26714bb0` | `4d6a674cfd89a9957ead82e31ee4df785b2b1d215693add73184729a9a66d116` | 4270 | 8 |
| psr/http-client | 1.0.3 | https://github.com/php-fig/http-client | `bb5906edc1c324c9a05aa0873d40117941e5fa90` | `5d3fc583e721d451a0cc2073680476236199cd1680a0d9da1756e8152496deb5` | 4428 | 8 |
| psr/http-factory | 1.1.0 | https://github.com/php-fig/http-factory | `2b4765fddfe3b508ac62f829e852b1501d3f6e8a` | `a3c397252b6c1c15e60ad6fae927d61edbf4059f3473080bb1b3b40deabf80d2` | 5608 | 9 |
| psr/http-message | 2.0 | https://github.com/php-fig/http-message | `402d35bcb92c70c026d1a6a9883f06b2ead23d71` | `d561d2c36e2e3c0ee8b54e0e9652b3bfa13cd763e5e6f93400969001f3a7968d` | 21950 | 13 |
| psr/http-server-handler | 1.0.2 | https://github.com/php-fig/http-server-handler | `84c4fb66179be4caaf8e97bd239203245302e7d4` | `b4e05ba08e4a03f66b4a94936bf0a4f8f885f69bfe64d770a0c867d64340aa31` | 2712 | 4 |
| psr/http-server-middleware | 1.0.2 | https://github.com/php-fig/http-server-middleware | `c1481f747daaa6a0782775cd6a8c26a1bf4a3829` | `4bc24a30f219b1eb46f8f175fe27e125cf8b029d4ce3e6c4f34b2429c6877b82` | 2851 | 4 |
| psr/log | 3.0.2 | https://github.com/php-fig/log | `f16e1d5863e37f8d8c2a01719f5b34baa2b714d3` | `1e8dcf2df933fc3440b29146c5ca4e93ece51c5c7a9ac9653d926ec971c90892` | 6811 | 11 |
| ralouphie/getallheaders | 3.0.3 | https://github.com/ralouphie/getallheaders | `120b605dfeb996808c31b6477290a714d356e822` | `ef0165da5690da666ab4cb88bb4cec0d50372e3e7c922532c5795a3567b367af` | 2957 | 4 |
| robrichards/xmlseclibs | 3.1.5 | https://github.com/robrichards/xmlseclibs | `03062be78178cbb5e8f605cd255dc32a14981f92` | `1caac7b3d6339f5865125f0c2c164e8c8e687014c5599289d70cd1a6e465ede5` | 29312 | 11 |
| slim/slim | 4.15.3 | https://github.com/slimphp/Slim | `3675bf6baac66b07032575b7bef4200b60b7974b` | `6bae49b69dde75d3f346e9dbbe7b5a7385e6b68aa7307ea9edbc1d7401eacd00` | 74423 | 76 |
| stevenmaguire/oauth2-keycloak | 6.1.1 | https://github.com/stevenmaguire/oauth2-keycloak | `31bb3b1fa15b444212ed43facc898fafc7c2707a` | `c3ab0ef00eb77d81a00e23ea3462c04a26e367f96bea99abf5fc9c779b8b3d54` | 28839 | 16 |
| stevenmaguire/oauth2-microsoft | 2.2.0 | https://github.com/stevenmaguire/oauth2-microsoft | `f24f79d8c47224d24a1240270ca3b0a4c1521ed4` | `2168848147f89edea065f366840ae3d6d64437f2107cc632073818ccfe5d210d` | 11670 | 12 |
| symfony/console | v7.4.22 | https://github.com/symfony/console | `8012f842110b414fd1cc641adb0ed8423353b0bb` | `accf262d8aac866c7d29419b594b6bd35678d4b7a091bfdef3a24ff110a52193` | 218911 | 140 |
| symfony/deprecation-contracts | v3.7.1 | https://github.com/symfony/deprecation-contracts | `f3202fa1b5097b0af062dc978b32ecf63404e31d` | `3d91410609aa4f579406a4908e2960155fc3efd6c643884869f875aa73f9687d` | 3345 | 5 |
| symfony/event-dispatcher | v7.4.17 | https://github.com/symfony/event-dispatcher | `d269974ee93c61d03620ffee358355bfdb471d66` | `db81a45d0607975454ccbcb3e750e71e6ff7a0020ef4da0a3c85abe78124ebec` | 18812 | 14 |
| symfony/event-dispatcher-contracts | v3.7.1 | https://github.com/symfony/event-dispatcher-contracts | `c7de7a00ffb67842132da02ea92988a39ccd9f4e` | `cd447f381c65803dbd3fdc94146b2f4c88f921e783ad3a12feb14417d54b7b6d` | 4069 | 6 |
| symfony/filesystem | v7.4.21 | https://github.com/symfony/filesystem | `fd0e3462be6d32a0d130e8423e4940a7688162d8` | `c2e160c16e38fbfe18de54e685da412166630616faa533b8ece7437195a1f4f3` | 19937 | 12 |
| symfony/finder | v7.4.22 | https://github.com/symfony/finder | `e13420a8e0a76bdde1e7be09f923e62ad13739f2` | `89a94b4769f842bde0ee23a176c0646f295f8ac86410863898067ff0a80d77a1` | 32716 | 27 |
| symfony/http-foundation | v7.4.21 | https://github.com/symfony/http-foundation | `58c89144c7a36dd89c3d01917e9fa3a72d8aaf31` | `8499d1ca275fd9712cb2000faa409dfca5e10df2d6ffe718686f39c01f42e48e` | 177662 | 119 |
| symfony/lock | v7.4.21 | https://github.com/symfony/lock | `a349566fa790ecad53f8445e1812c39ebf741801` | `16aebd673687fab1ec8b16b38a57c8f2cc6388e648d8ed99891c6040dcb3bb92` | 54052 | 44 |
| symfony/mailer | v7.4.19 | https://github.com/symfony/mailer | `6f6f2441bef07a42d2617b9b3aadf04a321aa514` | `755df696d69972b3b2c4cbcad3640fd374f02ac32f63aca3c6a285d9b3fe2f11` | 68830 | 69 |
| symfony/mime | v7.4.19 | https://github.com/symfony/mime | `f8ac7d0a800bcabbcd1f7de56594cf05e6cd5693` | `22e034d539b9e387faf5ed5c250c9d60d0766f9e9f2c4a3b097ee9bc4db08d64` | 118125 | 74 |
| symfony/notifier | v7.4.17 | https://github.com/symfony/notifier | `be788cebc25df422ecf2aaafa8aabae74c1e2fff` | `1277140d5734d5fa9ee132b8dc398f60df3affd19c46da406be3f207a5cf0721` | 68719 | 89 |
| symfony/password-hasher | v7.4.8 | https://github.com/symfony/password-hasher | `18a7d92126c95962f7efbcc9e421ba710a366847` | `c6871e30c7917d87305b945ee4e873ae28cc1e990b1af0a44e57209ca5436273` | 22490 | 22 |
| symfony/polyfill-ctype | v1.37.0 | https://github.com/symfony/polyfill-ctype | `141046a8f9477948ff284fa65be2095baafb94f2` | `922b0c6b24d1bcb6447d051edc1fc4526bcca5f88ddc4a27d885507872ceecc1` | 4807 | 6 |
| symfony/polyfill-intl-grapheme | v1.43.3 | https://github.com/symfony/polyfill-intl-grapheme | `5a8f33c87aeecffce24e721b5064fab05f4becf8` | `6e2ffe9c281ab91182be8df23d7d5e753fe740e8162cb92294fdd3ad51921bfd` | 12238 | 7 |
| symfony/polyfill-intl-idn | v1.42.0 | https://github.com/symfony/polyfill-intl-idn | `51b5ff5ba85452b31ec6f55490b08148612339d9` | `30f4923d01361c9b44c48a07da7441477d726dc03ba7c03beaaaafe87a812089` | 61852 | 16 |
| symfony/polyfill-intl-normalizer | v1.43.0 | https://github.com/symfony/polyfill-intl-normalizer | `ebd57ccc7edb93d632e184efbe7693d2517bab3b` | `e7bb394e4d67b5c50ce78bb408ffe26f774a3fc39c8cd08b8bf1f5265a31f3fc` | 72193 | 13 |
| symfony/polyfill-mbstring | v1.43.3 | https://github.com/symfony/polyfill-mbstring | `122889ed24dc000165bcbfd77ec412f15cbdfc6a` | `560bc33ca56b79d9c285d9a2f14058ac489b6e6341df75c4e49cf87434c6e3ce` | 38177 | 13 |
| symfony/polyfill-php80 | v1.43.0 | https://github.com/symfony/polyfill-php80 | `9c6a5d6b01ca51d486c813e9a9c0ed55f208bb74` | `51579864c52acda1b834811f2f7f9818301641329387492c33d2a29de4d54bc5` | 8258 | 11 |
| symfony/polyfill-php82 | v1.43.0 | https://github.com/symfony/polyfill-php82 | `843bbe8b2a7934307b749751eede0f111f5d1cfc` | `ab96ee62e8db90679222c8fcfd40a0557de830f46e0950ddb1e0bf4d91d4e22f` | 13861 | 17 |
| symfony/polyfill-php83 | v1.41.0 | https://github.com/symfony/polyfill-php83 | `5ea99087fb99c273a9b9236ed4c31e78b16103c6` | `9a171f0e0c7223f26306ac51b88f8c84444d9f4aeeb822e9213ba2a110de09c3` | 12239 | 18 |
| symfony/process | v7.4.22 | https://github.com/symfony/process | `a5a6912edbbfc4c98cd080bc4bbe37c8e7eeb20a` | `b8932fbb18e1539e72d1ba89bbefe1a70fd7d84f3cbf489805ccbae34c95be6c` | 40159 | 27 |
| symfony/security-core | v7.4.21 | https://github.com/symfony/security-core | `02ef0f2d923f903725fabc15b480aafd030b6a12` | `6f8ccdeb282747fed9191629e9376058233df30226bc69c10771574d8c9d1dac` | 175350 | 165 |
| symfony/security-csrf | v7.4.8 | https://github.com/symfony/security-csrf | `16b3aa2f67d02fb0dbd013a8759bbe90daaa9c5d` | `dbb87eee74612cbaefb439342fd50394b248b3ed26a5665301e5f9e4ae393e91` | 15273 | 15 |
| symfony/service-contracts | v3.7.3 | https://github.com/symfony/service-contracts | `15e6a07ec2a2c75ceb1b21dd98105ee8456d2257` | `ec305155895d781bc8bec81011a35dea55c88f849b2a6a2e0b689195f4b0f66d` | 14630 | 17 |
| symfony/string | v7.4.22 | https://github.com/symfony/string | `8dff7da3a56638f1d189c5368183294102de4ced` | `b0e1fc84d78e5afb24a6de1cd21f690131efa095de4e8d3fb33901403340049e` | 47954 | 23 |
| symfony/translation-contracts | v3.7.1 | https://github.com/symfony/translation-contracts | `ccb206b98faccc511ebae8e5fad50f2dc0b30621` | `a56c767440ea61bf22d16b2bc8102b1cf07c635da7a47bc809b4d4699a741820` | 10720 | 9 |
| symfony/validator | v7.4.21 | https://github.com/symfony/validator | `6c9b169bf3a1e46b2f2edc1c47be36c3b879d793` | `a68f4a84d349e3c2dea1e001febfe5a41ed436bcd09afe0b4ca37afee4b462af` | 648663 | 297 |

### Reads

`source-sink` is 0 functions on both corpora, map and +overlay, so no function is new and the
reads check has nothing to list. The 0 was checked from the records: no non-test function in
either `poi.jsonl` holds both a source and a sink point.
- FreshRSS's sources are in its API entry points and installer (`p/api/greader.php` `parse` 63,
  `p/api/fever.php` `process` 21, `p/api/pshb.php` 16, `app/install.php` `saveStep2` 16); its
  sinks are in the DAO classes (`app/Models/*DAO*.php`), `lib/Minz/Pdo.php` (5 PDO points) and
  `lib/Minz/ModelPdo.php` (2), `standard.exec` in `updateController`'s `migrateToGitEdge`,
  `getCurrentGitBranch`, `hasGitUpdate` and `gitPull` and in `app/install.php`
  `getProcessUsername`, and `language.eval` in `cli/i18n/I18nFile.php` `process`.
- Cacti's sources are mostly its request-variable helpers (`lib/html_utility.php`
  `validate_store_request_vars` and `get_filter_request_var`, 11 each) and `include/global.php`;
  its sinks are `standard.exec` (37) in utility and CLI functions, `unserialize` (5), the
  connection in `db_connect_real` (2) and `prepare` in `lib/database.php` (2). Data reaches the sinks through project functions, which a
  function-level join does not follow.

Read by hand, to check meaning, not because `source-sink` listed them:
- C133's 91 FreshRSS over-matches (listed by re-running `evidence/overrides-5.py`; its earlier output under
  `scan-results/php-map/regress/freshrss/` was removed when the witness's regress recreated that
  directory). Each is `$this->pdo->exec|prepare|query(<sql>)` in a DAO class or
  `lib/Minz/ModelPdo.php` `fetchAny`. `Minz_Pdo` (`lib/Minz/Pdo.php:56-79`) overrides each as
  `preSql` (replace the `` `_ `` table prefix, invalidate the HTTP cache on
  UPDATE/INSERT/DELETE) and then `parent::<m>` with the same SQL text. So the text still
  reaches PDO's own method, and sink/sql's meaning holds on every one. 10 of the 91 pass a
  literal SQL string (`CategoryDAO.php` 15, 29, 31, 33, 35, 41, 77, 79,
  `DatabaseDAOSQLite.php:82`, `FeedDAO.php:17`); 5 append `$search` to `$sql`.
- FreshRSS's map over-match, `lib/Minz/Pdo.php:9`: the `PDO.PDO` class point spans
  `abstract class Minz_Pdo extends PDO { … }` (lines 9–79, anchored `<file>`). The connection is
  `parent::__construct($dsn, …)` at line 15, which the oracle lists as `PDO.PDO.__construct`, an
  id the seed does not map. The label's meaning (this class connects with a DSN) holds; the
  point is not at the call.
- Cacti's +overlay over-match, `lib/database.php:650` in `db_execute_prepared`:
  `$db_conn->prepare($sql)`. `$db_conn` is a `mixed` parameter narrowed by `is_object`, or a
  `$database_sessions[…]` entry, so PHPStan has no PDO type there and lists no site; the
  file-wide fact `$db_conn PDO.PDO` gives the point. At run time it is Cacti's PDO connection:
  the point is right and counted an over-match.
- Every `language.eval`, `standard.unserialize` and `stream.php://input` point (17): FreshRSS
  `cli/i18n/I18nFile.php:86` `eval($content)` and 3 in tests; `php://input` in
  `lib/Minz/Request.php:572`, `p/api/fever.php:36`, `p/api/greader.php:1148`,
  `p/api/pshb.php:12` and Cacti `lib/csp_report_endpoint.php:166`, each reading the request
  body; Cacti's 5 `unserialize` calls (`lib/cache.php:577`, `lib/functions.php:6051`, `6091`,
  `10897`, `lib/reports.php:49`) all pass `['allowed_classes' => false]`; FreshRSS's 3 are in
  tests.

### Checks run here

- `make php-test`: exit 0, 17:59:05–18:14:48 (real 942.93 s; load 22.67 / 29.00 / 25.46 before,
  9.11 / 16.18 / 20.85 after). `Ran 114 tests`, `OK (skipped=2)` and `Ran 208 tests`,
  `OK (skipped=2)`: 2 `OK` lines. The no-skip grep printed 0; the R loop (P50 P51 P52 P53 P72
  P74 P77 P84) printed nothing.
- `make php-measure ROWS="P54"`: exit 0, P54 ok (its first run errored on a test bug, see
  tdd-slice-5.md).
- The seed check (witness step (6)) printed 0.
- The reads check printed 0 (no `source-sink` function on either corpus).
- The immutability check printed diff=0 and status=0, after `make generate` and again at the end.
- Not run here, as asked: `make check` and `regress-snapshot.sh`.

## Witness of record

`bash docs/plans/php-map/evidence/witness-5.sh scan-results/php-map/w5 a`, then `… b`, run by the main agent on 2026-11-18 after fix round 1. Step (4) compares slice-5.md's measured lines with this run, so the main agent set them from stage a's logs between the stages.

- Stage a, 18:42:56–18:46:07 (load 9.97 / 12.52 / 13.39 at the start):
  - (1) `make php-deps` exit=0, `cacti: 62 packages verified` (1), C34 names 0, `### Lock review` 1.
  - (2) `make regress-php` exit=0, real 112.70 s, `uptime` after 12.65 / 12.50 / 13.25. `== freshrss` 1, `== cacti` 1, TOTAL lines 4, floor lines 4, `oracle s:`/`scan s:` lines 4.
  - (3) lists exit=0; Cacti's oracle with dependencies exit=0, 76.94 s real, 664,272,896 max RSS; the `- oracle:` line grep 1.
- Stage b, 18:46:18–23:05:20 (the last write to `witness-5b.log`):
  - (4) recall lines 4; time line 1; the regress-seconds-and-load grep 1; no value over half its limit (0, `time-watch=0`); the four `- recall:` lines match the regress's (4); every `oracle s:`/`scan s:` value matches; `source-sink` +overlay is 0 functions on both corpora, so the reads check prints 0 unread.
  - (5) `make php-test` exit=0, 18:46:18–19:02:26: `Ran 115 tests`, `OK (skipped=2)` and `Ran 208 tests`, `OK (skipped=2)`, 2 `OK` lines; the no-skip grep 0; the R loop (P50–P53, P72, P74, P77, P84) printed nothing. `make php-measure ROWS="P54"` exit=0, P54 ok.
  - (6) seed entries with an output effect: 0.
  - The immutability check: diff=0, status=0.
  - (9) both invariant greps 1; no name is KEEP.
  - (7) `make check` exit=0, 19:02:28–22:11:07, real 11,319.05 s: `Ran 836 tests in 6559.029s`, `OK (skipped=116)`, `--- passed=338 failed=0 no-fixture=0 ---`. Load average after: 13.01 / 15.14 / 15.68.
  - (8) `regress-snapshot.sh` exit=0, 22:11:07–23:05:19; the diff against `evidence/regress-before.txt` printed nothing (diff=0). Load average after: 20.78 / 31.45 / 32.69.
  - The immutability check after `make check`: diff=0, status=0.

An earlier witness run (stage a 18:16–18:19 and stage b from 18:19) was stopped by the main agent at step (5) when security round 1 asked for fixes to `phpdeps.py`; its step (4) had passed. Logs: `scan-results/php-map/w5-run1/`. Logs of record: `scan-results/php-map/w5/` (`witness-5a.log`, `w5-a.txt`, `witness-5b.log`, `w5-short.txt`, `w5-check.log`, `w5-regress.txt`, `php-regress.txt`, `php-load.txt`, `php-test.txt`, `php-measure.txt`), uncommitted.

## Invariants

- invariant: deps-digest — existing check: tests/tools/test_regress_php.py: test_PHP_P74_a_deps_file_changed_during_the_run_trips_the_digest_trap
- invariant: no-unnoticed-write — existing check: tests/tools/test_regress_php.py: test_PHP_P74_a_git_write_during_the_oracle_fails_the_corpus_before_any_git

## Limits

1. **`source-sink` is empty on both corpora with the seed.** Sources and sinks sit in different
   functions (Reads above), so the slice's reads check holds vacuously. Whether a larger map
   changes this is for slices 8–15.
2. **Over-match on overridden members (C133).** FreshRSS +overlay precision is 68.6%; 91 of its
   92 over-matches are `Minz_Pdo` overrides, whose meaning holds (Reads). C26 accepts them; the
   number is reported beside precision, not removed from it.
3. **Facts are file-wide and by name, and the oracle has no site where PHPStan lacks a type.**
   Cacti's one +overlay over-match (`db_execute_prepared`) is a right point the oracle cannot
   type, so precision there counts a correct point against the map.
4. **A class entry's point spans a subclass declaration.** `class Minz_Pdo extends PDO` gives a
   `PDO.PDO` point over lines 9–79, not at `parent::__construct`.
5. **Times follow the load.** In engineering's run (load 23.58 before, 36.43 after) Cacti's
   oracle took 162.0 s in the regress and 154.75 s alone. In the witness of record (load
   9.97–12.65) it took 73.1 s and 76.94 s, against 67.01 s without dependencies in slice 3
   (and 65.8 s / 65.13 s in a stopped witness run before fix round 1): at that load the
   dependencies add little, and engineering's figures were mostly the load's; the split is
   not measured.
6. **The lock review checks provenance and shape, not code.** It relies on GitHub's TLS and the
   lock's sha256; a package's content was not read.
7. **P74 needs the pinned php and engine.** The clean, oracle-limit, parse-error and PHPRC
   cases skip without the phar (`needs_tool`); the class skips without the engine.
8. **`oracle s:` is more than the oracle.** It is timed from before the launcher starts to
   after the `.git` digest comparison and the second `corpus.py verify`, so it includes both
   (C87, C73 (3)).
9. **Name resolution has no per-package bound.** `phpdeps`'s watchdog can only shut a socket
   that exists; a `getaddrinfo` that hangs is bounded by `make php-deps`'s
   `PHP_DEPS_SECONDS` (3,600 s for the whole lock), not by the 900 s `DEADLINE`. A direct
   `phpdeps.py fetch` outside make has no such bound.
10. **The deadline tests allow 3 s past the deadline** (`MARGIN`, for a machine at load 30 and
    more). Each case they bound would end 10 s or more past the deadline without it.
11. **A theoretical race in `_Watchdog._fire`** (security round 2, reasoned, not reproduced).
    `_fire` copies its socket list under the lock but calls `shutdown` outside it while `close()`
    may be closing them, so a reused descriptor number could in theory be shut. The worst case is a
    failed next package: the fetch exits 1 and keeps the old tree. It needs the 900 s deadline to
    expire as a package completes. Holding the lock across both is optional hardening, not done.

## Deviations

1. **`phpdeps.py digest DIR [--skip NAME]`.** 03 declares `digest DIR`. `--skip` (single
   top-level names only) lets C87's `.git` digest, every path but `objects/`, be taken by the
   same Python code as the deps digest, as 03's Call stack asks for "a Python digest".
2. **The seed has one exclusion**, `standard.abs` (as_of php8.6). `make generate` refused the
   map without one: `build/fmt_map.py` writes an empty `exclusions:` as null, and
   `schema/map.schema.json` requires an array (`maps/php.yaml: schema: exclusions: None is not
   of type 'array'`). C104 names entries only.
3. **Two evidence scripts are added** beside the slice's file list: `lock-5.py`, so the lock can
   be rebuilt and re-reviewed, and `overrides-5.py`, C133's count (C133 prefers a measured
   script to a tool change).
4. **P74 has one case beyond the plan's list**: a deps tree that fails `verify` stops the corpus
   (`<c>: deps failed`) before the oracle starts. The clean case also asserts that the pinned
   oracle's TSV for the fixture equals the TSV the stub-oracle cases replay.
5. **The regress prints more than C118's lines**: scan.sh's summary line, `engine errors:`,
   `partial parse:` and the by-origin lines (as regress-javascript does).
6. **`.gitignore` is unchanged.** It already held `.php-deps/` and `.php-tool/` from slice 1;
   P77's red was taken by mutation in a scratch repository (fix round 1).
7. **`PHP_DEPS_SECONDS` is a new Makefile variable** (3,600 s), for the `$(LIMIT)` around
   `phpdeps fetch` that security round 1 asked for. 03 bounds fetch by C78 (1)'s per-package
   deadline only; the outer limit adds to it and conflicts with nothing in the design.
8. **`_get` turns a `ValueError` from http.client into a `FetchError`** (`download failed
   (ValueError)`, or `over the total deadline` once the watchdog fired), beside `OSError` and
   `HTTPException`: a chunk-size line cut short by the watchdog can surface as one.
9. **The `_create_connection` hook is an http.client internal** (present in the pinned Python
   3.14). If a later Python drops it, `_open` watches the connected TLS socket after the
   request is sent instead, so the response's header, chunk-size and body reads stay bounded,
   but the TLS handshake no longer is. No test covers that fallback; P84's slow-line cases
   would pass either way.

## Judgement calls to confirm

1. **Seed labels are single-label.** `standard.exec` and `language.backtick` return the
   command's output, and `unserialize` returns decoded data; none is labelled a source in the
   seed, so an `exec` caller is not a source ∩ sink by itself. The classification slices
   re-decide each.
2. **`unserialize` with `allowed_classes => false` keeps sink/deserialize.** All of Cacti's
   non-test calls pass it; an option argument is not a form the generator writes (as
   JavaScript (c)). The point marks the decode, whatever its options.
3. **Literal SQL gets a point.** 10 of the 91 C133 lines (and more elsewhere) pass a literal
   SQL string to `exec` or `prepare`; the seed sets no `skip_literal`.
4. **The `PDO.PDO` class point on `extends PDO`** (Limits 4) comes from PHP's own
   `class $K extends $C` branch (03 C80, with C85), a departure from Java's C32, where a
   class entry matches constructors, anonymous classes and an explicit `super(…)` only, never
   a subclass declaration (CLAUDE.md Known limits Java (f)). Keep the branch, so a class that
   extends `PDO` is marked as a connection, or follow C32 and map `PDO.PDO.__construct`, which
   would put the point at `parent::__construct($dsn, …)`.
5. **C133's 91 are read as right in meaning** and stay counted as over-matches, per C133.

## tdd lines

The 31 lines of `tdd-slice-5.md`, in order, are copied here.

tdd: test_PHP_P50_check_lock_refuses_a_bad_line_naming_its_number — red: AssertionError: Tuples differ: (2, '', "/opt/homebrew/Cellar/python@3.14/[208 chars]y\n") != (0, '', '') (tools/phpdeps.py absent: python could not open the file) — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P51_one_302_to_codeload_then_a_chunked_200_is_fetched_and_nothing_else — red: AttributeError: module 'phpdeps' has no attribute 'fetch' — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P52_unsafe_zip_entries_are_refused_and_a_clean_zip_is_written_0644 — red not observed before the change: `_extract` was written with fetch in the P51 cycle, so the test passed on its first run. Seen red by mutation only (the backslash, symlink, duplicate, ratio and top-directory checks and the fchmod removed, files opened 0755): FAIL [a backslash] AssertionError: 0 != 1, [a ratio bomb] AssertionError: 0 != 1, [a wrong top directory] AssertionError: 0 != 1, [a clean zip, an exec bit in it] AssertionError: {'big.txt': 493, …} != {'bin/run': 420, …}. Removing the symlink check alone, or the NFC/case duplicate check alone, did not turn red: the special-mode check still refuses S_IFLNK, and O_EXCL refuses the second spelling on this case- and normalization-insensitive APFS volume — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P53_verify_refuses_a_changed_extra_or_executable_file_and_digest_moves_each_time — red: AssertionError: Tuples differ: (2, '', "usage: phpdeps.py [-h] {check-loc[106 chars])\n") != (0, '', '') (no verify subcommand) — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P53_digest_skip_leaves_out_one_top_level_entry — red: AssertionError: '' == '' (no digest subcommand: both runs printed nothing) — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P53_fetch_keeps_a_tree_that_verifies_without_a_request — red: AssertionError: Tuples differ: (1, 'error: <scratch>[119 chars]t\n') != (0, '') (fetch re-requested the emptied routes: no short-circuit on a verifying tree) — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P84_the_production_location_check_takes_codeloads_exact_origin_only — red: FAIL [https://CODELOAD.github.com/x] AssertionError: FetchError not raised (urlsplit lower-cases `hostname`; the check now compares the netloc as written). The other twelve Locations were refused on the first run, by the check written in the P51 cycle; seen red by mutation only (scheme, userinfo, `@` and port checks removed): FetchError not raised for `:443`, `u@`, `u:p@`, `http:` and `example.org\@` — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P84_a_location_with_userinfo_a_port_or_http_and_a_stalled_body_are_refused — red not observed before the change: the Location check and the deadline were written in the P51 cycle. Seen red by mutation only: with the Location check reduced to the host, FAIL [userinfo] and [a user alone] AssertionError: 0 != 1; with the per-read `sock.settimeout` removed, FAIL [a trickled chunked body] AssertionError: 3.012568874983117 not less than 2.7. [another port], [no port] and [http] stayed refused under the mutation (the connection fails, or `_open` refuses a non-https URL), and [a stalled chunked body] too (the connection's own timeout is min(60, deadline)) — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps` passed
tdd: test_PHP_P77_the_deps_and_tool_trees_are_gitignored — red not observed: `.php-deps/` and `.php-tool/` were already in .gitignore (slice 1, C56), so the row pins existing behaviour and passed on its first run — green: `.venv/bin/python -m unittest -v tests.tools.test_phpdeps.Ignored` passed
tdd: test_PHP_P72_regress_php_runs_the_php_map_only_with_one_scan_and_no_probe — red (the test written after the recipe, so run against `git show HEAD:Makefile` put in place for the run and then restored, cmp-checked): ERROR: setUpClass (tests.tools.test_regress_php.Selectors) AssertionError: make -n regress-php exited 2: make: *** No rule to make target `regress-php'.  Stop. — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.Selectors` passed
tdd: test_PHP_P72_regress_runs_regress_php_and_the_go_scan_takes_no_php_rules — red: the same setUpClass error, from the same run on HEAD's Makefile — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.Selectors` passed
tdd: test_PHP_P72_each_corpus_gets_its_scan_dirs_list — red: the same setUpClass error, from the same run on HEAD's Makefile — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.Selectors` passed
tdd: test_PHP_P72_php_deps_visits_the_corpora_with_a_lock — red: the same setUpClass error, from the same run on HEAD's Makefile — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.Selectors` passed
tdd: test_EX_E43_no_go_scan_takes_the_express_rules (its regress-php half, C111) — red (on HEAD's Makefile, put in place for the run and restored): AssertionError: 0 != 1 : ['"corpus/$c" rules/go rules/go-ext-chi rules/java rules/python scan-results/$c.overlay.yaml', '"corpus/$c" rules/python', '"corpus/$c" rules/java', '"corpus/$c" $rs "$d"/*.overlay.yaml'] (a first version, selecting by the `"$d"/*.overlay.yaml` suffix, also matched regress-javascript's `$rs` scan and was corrected to select by `rules/php`) — green: `.venv/bin/python -m unittest tests.tools.test_regress_javascript.MakefileSelectors` passed
tdd: test_PHP_P74_regress_php_prints_both_totals_the_floor_timings_and_source_sink — red (the tests written after the recipe, so the class was run on `git show HEAD:Makefile` put in place and restored, cmp-checked): AssertionError: 2 != 0 : make: *** No rule to make target `regress-php'.  Stop. — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed (its first green run failed on the test, not the recipe: no counted category is printed when every count is 0, so the expected ` error-file=0 internal-error=0 ` was replaced by the suffix `; skipped literal 0; test-file sites 0`, and the stub cases' TSV is now asserted equal to the pinned oracle's own TSV for the fixture)
tdd: test_PHP_P74_a_deps_file_changed_during_the_run_trips_the_digest_trap — red (HEAD's Makefile): AssertionError: Lists differ: [] != ['error: <scratch>[64 chars]php']; by mutation (the trap's `"$after" != "$before"` comparison removed): AssertionError: 0 == 0 : == tph-a-deps-file-43227 — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed (its first run failed on the test's stub TSV, whose `#file` line lacked the `-` and `1` columns: `error: line 2: 'src/app.php' has no #file line in this TSV`)
tdd: test_PHP_P74_a_deps_tree_that_fails_verify_stops_the_corpus_before_the_oracle — red (HEAD's Makefile): AssertionError: Lists differ: [] != ['error: tph-a-deps-tree-84827: deps failed'] — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed
tdd: test_PHP_P74_an_oracle_over_its_limit_fails_the_corpus_with_no_total — red (HEAD's Makefile): AssertionError: Lists differ: [] != ['error: tph-an-oracle-ov-84827: oracle failed'] — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed
tdd: test_PHP_P74_a_parse_error_file_fails_the_corpus_with_no_total — red (HEAD's Makefile): AssertionError: Lists differ: [] != ['error: tph-a-parse-erro-84827: error-file failed (1 files)'] — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed
tdd: test_PHP_P74_phprc_in_the_parent_environment_is_refused_by_the_launcher — red (HEAD's Makefile): AssertionError: 'launch.py oracle: refusing to run php: PHPRC set' not found in "make: *** No rule to make target `regress-php'.  Stop.\n" — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed
tdd: test_PHP_P74_a_scan_over_its_limit_fails_the_corpus_and_leaves_no_scan_json — red (HEAD's Makefile): AssertionError: Lists differ: [] != ['error: tph-a-scan-over-84827: scan failed'] — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed (its first run stopped at `overlay failed`, the stub TSV's `#file` line above)
tdd: test_PHP_P74_a_git_write_during_the_oracle_fails_the_corpus_before_any_git — red (HEAD's Makefile): AssertionError: Lists differ: [] != ['error: tph-a-git-write-84827: corpus changed during oracle'] ([config] and [commondir]); by mutation (`corpus.py verify` moved before the `.git` digest comparison): [config] AssertionError: Lists differ: ['git -c core.fsmonitor=false -c core.hook[699 chars] -z'] != [] and [commondir] AssertionError: Lists differ: ['git -c core.fsmonitor=false -c core.hook[139 chars]vel'] != [] — green: `.venv/bin/python -m unittest -v tests.tools.test_regress_php.RegressPhp` passed
tdd: test_PHP_P54_make_php_deps_verifies_cactis_62_packages — red not observed against the product (the row was written after `php-deps` existed); its first measured run failed on the test itself: TypeError: 'module' object is not callable (a local `import phpdeps` shadowed the file's `phpdeps()` CLI helper; now `import phpdeps as module`) — green: `make php-measure ROWS="P54"` passed
tdd: test_PHP_P84_a_header_or_chunk_size_line_sent_slowly_ends_at_the_deadline (security Minor 1) — red: [a 302 header line] AssertionError: 16.132150624878705 not less than 5.0; [a 200 header line] AssertionError: 16.12462433287874 not less than 5.0; [a chunk-size line] AssertionError: 16.11610683402978 not less than 5.0 — green: `.venv/bin/python -m unittest tests.tools.test_phpdeps` passed
tdd: test_PHP_P84_a_location_with_userinfo_a_port_or_http_and_a_stalled_body_are_refused (margin, code review) — red not observed: a test-only change, the margin raised from 0.7 s to MARGIN = 3.0 s for a loaded machine, with the stalled body now stalling 12 s and the trickled body running 13.5 s so each still ends far past deadline + MARGIN without the deadline — green: `.venv/bin/python -m unittest tests.tools.test_phpdeps` passed
tdd: test_PHP_P72_php_deps_visits_the_corpora_with_a_lock (the fetch under tools/limit.py, security Minor 1) — red: AssertionError: Regex didn't match: 'tools/limit\\.py (--mem-mb \\S+ )?--seconds [0-9]+ -- \\S*python\\S* -I tools/phpdeps\\.py fetch ' not found in '\t  .venv/bin/python -I tools/phpdeps.py fetch "$l" .php-deps/$c || exit 1; \\' — green: `.venv/bin/python -m unittest tests.tools.test_regress_php.Selectors` passed
tdd: test_PHP_P53_verify_refuses_a_changed_extra_or_executable_file_and_digest_moves_each_time [a symlinked DIR/pkgs], [a symlinked DIR/.manifest] (security and code review Minor 2) — red: [a symlinked DIR/pkgs] AssertionError: Tuples differ: (0, '') != (1, ''); [a symlinked DIR/.manifest] AssertionError: Tuples differ: (0, '') != (1, '') — green: `.venv/bin/python -m unittest tests.tools.test_phpdeps` passed
tdd: test_PHP_P52_unsafe_zip_entries_are_refused_and_a_clean_zip_is_written_0644 (the refusal's reason, code review Minor 3) — red (by mutation; on this APFS volume the write is refused anyway, so only the reason tells): the NFC/case-fold check removed: [A.php beside a.php] and [one name in NFC and NFD] AssertionError: 'two entry paths equal after NFC and case-folding' not found in "error: …/c.lock: line 1: doctrine/lexer@1.0.1: [Errno 17] File exists: …"; the file/directory check removed: [a file and a directory of one name] AssertionError: 'a file and a directory equal after NFC and case-folding' not found in "error: …: [Errno 17] File exists: …" — green: `.venv/bin/python -m unittest tests.tools.test_phpdeps` passed
tdd: test_PHP_P52_unsafe_zip_entries_are_refused_and_a_clean_zip_is_written_0644 [an encrypted entry], [an unsupported compression method] (security, out of scope, fixed) — red: [an encrypted entry] RuntimeError: File <ZipInfo filename='doctrine-lexer-31ad66a/e.php' compress_type=deflate filemode='-rw-r--r--' file_size=1 compress_size=3> is encrypted, password required for extraction; [an unsupported compression method] NotImplementedError: That compression method is not supported (both uncaught, no `line N`) — green: `.venv/bin/python -m unittest tests.tools.test_phpdeps` passed
tdd: test_PHP_P54_make_php_deps_verifies_cactis_62_packages (code review Minor 4) — red (`PHP_MEASURE=1 .venv/bin/python -m unittest tests.tools.test_phpdeps.MeasuredLock` with `git show HEAD:Makefile` put in place and restored, cmp-checked): AssertionError: 2 != 0 : make: *** No rule to make target `php-deps'.  Stop. — green: `make php-measure ROWS="P54"` passed
tdd: test_PHP_P77_the_deps_and_tool_trees_are_gitignored (code review Minor 4) — red (by mutation in a scratch repository: `git init`, the test file copied to tests/tools/, and .gitignore copied without its `.php-deps/` line; the real .gitignore untouched, `git diff --quiet -- .gitignore` held): AssertionError: Tuples differ: (0, '.php-tool/phpstan.phar\n') != (0, '.php-deps/x\n.php-tool/phpstan.phar\n') — green: the same scratch run with the unchanged .gitignore passed, and `.venv/bin/python -m unittest tests.tools.test_phpdeps` passed

## Reviews

- **code-review.**
  - Round 1: SHIP, with 4 Minor: P52 unable to fail on a case- and NFC-insensitive volume when its duplicate checks are removed; `verify` following a symlinked `pkgs`; P54 and P77 never red; judgement call 4 citing Java as precedent where Java's C32 does the opposite. It checked the lock against `corpus/cacti/composer.lock` (62 packages, all `library`, names, versions and URLs equal) and accepted deviations 1–3. All four went to fix round 1.
  - Re-check after fix round 1: SHIP. All four settled; its probes of the watchdog found no descriptor or thread leak over 300 cycles and 0 errors over 200 close-against-fire races.
- **security** (TPH5, TPH11; C34, C35, C60, C73 (3), C78 (1), C87, C109; bounded to two rounds).
  - Round 1: FAIL on 2 Minor: C78 (1)'s total deadline not holding against a header or chunk-size line sent one byte at a time (a 2 s deadline ran 6.1–6.2 s); `verify` accepting a symlinked `pkgs`. No archive, redirect or lock input wrote outside its package directory, and every failure kept the old tree. Both fixed in fix round 1, with the out-of-scope traceback on encrypted or unsupported zip entries.
  - Round 2: PASS. The slow-line and stalled-handshake probes end at about 2.3 s, the fallback path at 2.0 s; symlinked `pkgs` and `.manifest` are refused; no leak; another package's connection is never shut. One theoretical race in `_Watchdog._fire` (a reused descriptor number) is fail-closed at worst and left as optional hardening (Limits).
- **qa (sf-verification).** Round 1: NOT VERIFIED, only on four claims in this file: stage b end time, a cited output file the regress had removed, FreshRSS sinks listed incompletely, and a quoted string that made the step (4) grep print 2. The code, all nine done-when items, C133 (re-run: 92, 91 on overridden members), the lock table against composer.lock, the design rows and all 31 tdd lines held. Re-check after the corrections: VERIFIED.
