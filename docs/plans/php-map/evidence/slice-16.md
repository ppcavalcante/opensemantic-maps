# Slice 16: the bundled-rule cross-check for PHP (C5 (4), C30)

Status: implemented, witnessed (Witness of record, below) and qa VERIFIED (Reviews).

sf-implement built this on 2026-11-30 on branch `php-map` at `88b2367` ("php-map slice 16:
start"), after C149 recorded the user's confirmation of slice 15. Nothing is committed. Fix rounds
1 and 2 (below) answered the reviews; this record gives the state after round 2. The first run's
files are kept in `scan-results/php-map/s16/r0/`, round 1's in `scan-results/php-map/s16/r1-final/`.

## What was built

- `docs/plans/php-map/evidence/crosscheck-php.py` (new). The PHP cross-check. Its docstring is
  the contract: the git read, the fixed list, the pattern keys read, the name forms, the
  metavariable values, the four classes and the per-name line
  `<class>\t<name>\t<rule files>\t<disposition>`, the counts line and the 0 line. It takes the
  witness's flags: `--rules`, `--sha`, `--surface`, `--map`.
- `tests/tools/test_crosscheck_php.py` (new): P76 as 22 methods `test_PHP_P76_…` (9 before fix
  round 1, 19 before fix round 2), no docstrings (C100). Each builds a fixture rules repository in a temporary directory, laid out as
  `../opengrep/tests/semgrep-rules` is: an outer repository, with the rules a submodule-style
  checkout whose `.git` is a file (`git init --separate-git-dir`). Each runs the script through
  its command line with `-I`, as the witness runs it. The tests use the committed surface and a
  fixed scratch map: `standard.exec`, `superglobals.$_GET` and `stream.php://input` mapped,
  `PDO.PDO.query` excluded, everything else unreviewed. Expected blob hashes are computed with
  `hashlib` over the committed text, not by the script's git read. Four tests call the script in
  process or in a child with a patched constant: the repeated-position readings test
  (`rule_names`), the tree bomb (Popen wrapped to count git's bytes, as express's E46 tree-bomb
  test does), the backtracking budget (a child with `MAX_MATCH_SECONDS` set to 1) and the compile
  budget (in process, with the budget at 0.002 s).
- `Makefile`: `test_crosscheck_php` joins `PHP_TEST_MODULES` (C117). Nothing else changed.
- `docs/plans/php-map/evidence/crosscheck-names.md` (new): one `` - `name` — disposition `` line
  for each of the 112 unread, ambiguous and absent names (108 before fix round 1, 115 before fix
  round 2), each with its rule file and line.
- `docs/plans/php-map/evidence/witness-16.sh` (new; Deviation 1).
- This file.
- `maps/php.yaml`, `rules/`, `tests/*/generated/` and `coverage/` are unchanged. The cross-check
  found no in-scope name the map cannot classify, so no map correction is proposed.

### The reader's diff from the express reader

`diff docs/plans/express-map/evidence/crosscheck-express.py docs/plans/php-map/evidence/crosscheck-php.py`
removes 279 lines and adds 584 (the PHP file is 838 lines; 260 and 541 of 814 after fix round 1,
255 and 411 of 689 before it).

- **Unchanged.** `git()` is byte-identical (`diff` of the two `def git` bodies prints nothing).
  So are the exceptions `Refused`, `Unsafe` and `Over` and the caps `MAX_ENTRIES`, `MAX_TOTAL`,
  `MAX_RULE_TEXT`, `MAX_RECORD`, `MAX_GIT_OUT`, `MAX_ERR`, `MAX_BLOB` and `PATH`; only the comments
  on two caps now give php/lang's measures. It loads js-map's `crosscheck-javascript.py` by path,
  as express does, and uses only its `NoAliasLoader`, `AliasRefused`, `TooDeep`, `TooMany` and
  `strings` (with its `SKIP` keys).
- **`pinned_blobs`.** The listing is one `ls-tree -r -t` of `RULES_DIR = "php/lang"`, with
  `records=MAX_ENTRIES + 1`. Express looped over `javascript/express` and two named files, with
  no `-t`. With `-t` every tree is a record, counted toward `MAX_ENTRIES` and not read or
  skipped (fix round 1, security Minor 3). Express's `NAMED` and its "no blob" refusal are gone:
  the PHP list names no single file.
- **`rules_of`.** It keeps the rules whose `languages` hold `php` (express: `JS_LANGS`), and
  counts the rest as `not PHP`. A YAML error's or alias refusal's message is printed with
  `ascii()` (express prints it raw; fix round 1, security Minor 4).
- **Added from the first copy.** `MAX_REGEX` (256 bytes; php/lang's longest name-position regex
  at the pin is 58): a longer one is refused, exit 2.
- **Added in fix round 1.** `MAX_READINGS` (20,000) with js's `TooMany`, which express reached
  through js's `expand` and the first PHP copy dropped; `MAX_MATCH_SECONDS` (30) with `Slow`, an
  `Unsafe`; `NOT_A_CLASS`; `Index.spelled`, `Index.matched` and `Index.spent`; `head_names` and
  `matching`.
- **Added in fix round 2.** `Index.callee` (each surface method's six callee spellings),
  `Index.taken` (the run-wide readings count) and `fold`: `main` folds each rule's readings into
  the classes as it reads them, where express keeps a list of every reading. `matching` compiles
  the regex inside the timer.
- **Replaced.** Express's handler binding by arity (`ARITY`, `FUNCTION`, `ARROW`, `PARAM`,
  `params`, `handlers`), its `read` and `rule_names`, and its `--rules-repo` flag. In their place
  are the PHP name reader (`Index`, `function`, `klass`, `values_of`, `shown`, `expand`,
  `Universe`, `matching`, `member_names`, `one_member`, `head_names`, `rule_names`) and `--rules`.
  The output adds a `constants:` count line and an `unbalanced:` count line; express's
  `outside:` line and its `wild` reading class are dropped, since PHP has no module binding.
- **`main`.** The four class lines, the counts line and the 0 line are printed as express prints
  them (`crosscheck-express.py:524-528`). The refusal for an empty run says `no PHP rule in
  php/lang`, or `N rules, but no PHP name read`.

### Which keys count as names a rule matches

- **Read.** Every string outside js-map's `SKIP` keys:
  - `pattern`, `patterns`, `pattern-either`, `pattern-inside`, `pattern-not`,
    `pattern-not-inside`;
  - the taint keys, `pattern-sources`, `pattern-sinks`, `pattern-sanitizers` and
    `pattern-propagators`;
  - `metavariable-pattern`'s patterns.

  A negative pattern or a sanitizer counts: it names a call the rule treats as safe, a guard or
  a sanitizer, and the map must classify those too. Java's and Express's cross-checks read them
  the same way.
- **Not read.**
  - `message`, `metadata` and `fix`.
  - `pattern-regex` and `pattern-not-regex`: a regex over source text, with no parsed name
    (tainted-url-host's, a regex for a URL scheme followed by a `{`).
  - `metavariable-comparison`.
- **`metavariable-regex`, only in a name position.** It is read only where its metavariable
  stands where a name stands: a call's head `$F(`, a member `->$M(` or `::$M(`, or a class
  `new $C(`. curl-ssl-verifypeer-off's regex for a zero, false or null value on `$IS_VERIFIED`, an
  argument, is no name. Neither is tainted-sql-string's `(?i)(select|…)` on a string metavariable. This narrows
  express-map C102's rule-wide reading of regex values. The values themselves stay rule-wide:
  one metavariable's regex applies wherever it stands in that rule.
- **How a name-position regex is matched: what was measured.** Two probes on the pinned engine
  (`tools/_common.sh`'s `resolve_engine`, `--timeout 0`), scratch rules and files in
  `scan-results/php-map/s16/probe/` and `probe2/`:
  - **Anchoring.** A statement call on `$FUNC` with the regex `exec|system`, on a file calling `shell_exec($a);`,
    `execute($b);`, `exec($c);`, `mysystem($d);` and `system($e);`: the engine matched lines 3,
    4 and 6 (`execute`, `exec`, `system`), not `shell_exec` or `mysystem`. Anchored at the start
    only.
  - **Methods** (fix round 1). md5-used-as-password's sink, a call on `$FUNCTION` with a
    case-insensitive regex for any text holding `password`, matched `$zip->setPassword(md5($x));`, `$url->withPassword($p);`,
    `Foo::setPassword($p);`, `password_hash($p, 1);` and `$zip->setpassword($c);`.
  - **The callee text** (fix round 2, `probe4/`). A `$F(...)` rule with the regex `.*` reports
    the text its metavariable holds (the JSON's `abstract_content`): `exec`, `$pdo->exec`,
    `$stmt->execute`, `PDO::exec`, `$m->execute_query`, `$db->system`, `$this->exec`,
    `$a->b->exec`, `$o?->exec` and `$zip->setPassword`. A namespaced static call holds spaces
    for its separators: `\Uri WhatWg Url::parse` as written with a leading backslash, `Uri
    WhatWg Url::parse` without. exec-use's exact rule on the same file matched only `exec($c);`.
    So a call head's regex is given the whole callee text, receiver included. The round-1 probe
    matched methods only because `.*` runs past the receiver; round 1's reading of bare method
    names was wrong (the code review's round-2 Major).
  - **Case** (fix round 1). `^exec$` on `$F(...)` matched `exec($a);`, not `EXEC($b);`;
    `^setPassword$` on `$O->$M(...)` matched `$zip->setPassword(…)` (and `Foo::setPassword($p)`),
    not `$zip->setpassword($c)`; `^SplFileObject$` on `new $C(...)` matched `new
    SplFileObject($f)`, not `new splfileobject($g)`. Case-sensitive for all three positions.

  So the reader matches with `re.match` (start only), against the names as the surface declares
  them. It matches a call head's regex against the function and construct names, and against
  each surface method m's callee spellings: `$x->m`, `$this->m`, `$x?->m`, and `C::m` with C the
  declaring class short, in full with spaces (`Uri WhatWg Url::m`), and in full with a leading
  backslash. A method whose spelling the regex takes is read as `$ANY->m`, over every method of
  that name (the surface marks no method static).
  - `ftp_.+` takes the 36 surface `ftp_` functions.
  - md5-used-as-password's case-insensitive `password` regex takes the eight functions with
    `password` in their names. Through its leading wildcard it also takes four method names, `getPassword`, `getRawPassword`, `setPassword` and
    `withPassword`, over six method ids.
  - exec-use's `exec|passthru|…` takes its seven functions and no method.

  Not measured: whether PCRE and Python's `re` agree on every regex form (Limits 1).
- **Bare names in a `metavariable-pattern`.** php-ssrf's `$FUNCS` lists `curl_setopt`, `fopen`,
  `file_get_contents`, `curl_init` and `readfile`. Each bare name a `metavariable-pattern` on a
  call-head metavariable lists is read as a call to it.

### The name forms

The forms are in the docstring. Quoted literals are blanked first, after their stream URLs are
taken. The `$GLOBALS`-style metavariable spelling is resolved by the surface: a `$NAME` is a
superglobal only when it spells a `superglobals.*` id.

- **The receiver.** A receiver bound in the rule by `$V = new C(` or a typed parameter `(C $V`
  reads its member on C, through `bases=`. A scalar or pseudo type (`int`, `string`, `mixed`,
  `self`, …) or a construct (`print`) before `$V` binds nothing (fix round 1). Any other receiver's member is `$ANY->m`: ambiguous
  over every surface member of that name, even with one candidate, as express's unbound
  receivers are.
- **Constants.** `C::NAME` is a class constant, counted and not read (C4).
- **Declarations.** The name in `function f(` declares a function and is no name read (fix
  round 1).
- **Literals.** Quotes are paired one pattern string at a time. A string left with an unmatched
  quote is counted on the `unbalanced:` line and read with that quote ignored (fix round 1).
- **Constructs.** They are read with or without parentheses. `die` and `exit` give two
  candidates: the stubs hold `Core.die` and `Core.exit` as 8.4 functions beside `language.exit`
  (C43). Neither appears in php/lang.
- **Escaping.** A name made of rule text (a regex) is printed as its `ascii()` repr, with a
  backtick as `\x60`, when it is not plain printable ASCII. A stream literal must be printable
  ASCII. So no name splits a line or a disposition's code span.

## The cross-check on the pinned rules

    .venv/bin/python -I docs/plans/php-map/evidence/crosscheck-php.py --rules ../opengrep/tests/semgrep-rules \
        --sha f0a382de1184139c5a356eb64ccd9bdfcc8ce526 --surface coverage/php-api-surface.txt --map maps/php.yaml

After fix round 2 the run exits 0 in 2.20 s (`/usr/bin/time -p`), with nothing on stderr; a
second run printed byte-identical output (`cmp`). The two summary lines:

    counts bound 248 unread 20 ambiguous 14 absent 78
    in-scope names the map cannot classify: 0

Before fix round 1: `ambiguous 10` (`scan-results/php-map/s16/r0/cx.txt`). After round 1:
`ambiguous 17` (`scan-results/php-map/s16/r1-final/cx.txt`). The other counts and the 0 are the
same in all three. The run's readings from metavariable values total 74 (510 readings of all
kinds), against the run-wide `MAX_READINGS` of 20,000.

The other lines it prints:

    rules f0a382de1184139c5a356eb64ccd9bdfcc8ce526
    files 34
    entries skipped: link 0, submodule 0, other 34
    rules read 34, not PHP 0, not a mapping 0
    constants: class constants, not surface names (C4)	1
    dropped: open names (a metavariable with no values)	1
    dropped: members after a call result	0
    unbalanced: pattern strings with an unmatched quote, read with it ignored	0

- **Entries.** `other 34` are the `.php` test files beside the rules (`git ls-tree` of
  `php/lang` lists 68 blobs, 34 of them `.yaml`).
- **The constant** is tainted-callable's `PDO::FETCH_FUNC`.
- **The open name** is tainted-object-instantiation's constructor call on `$SINK`, which names no
  class.
- **No binding.** No rule binds a receiver: no `binding` line prints.
- **The inputs.** The map's SHA-256 is `282c53d3da37fcb2…` and the surface's `ad368a4a98ca6b47…`.
  Both are unchanged since `88b2367` (`git diff --quiet 88b2367 -- maps/php.yaml
  coverage/php-api-surface.txt`).
- **Read-only.** The rules checkout is untouched: `git status --porcelain` in it prints nothing,
  and its HEAD is `f0a382de`.

### Scope (C30)

- **Read.** Only `php/lang`. At `f0a382de`, `git ls-tree -r` lists 34 rule `.yaml` files there,
  of 68 entries.
- **Out of the map's scope.** The framework directories are not read: `php/laravel` (11 rule
  files of 22 entries), `php/symfony` (3 of 6), `php/wordpress-plugins` (11 of 22) and
  `php/doctrine` (2 of 4). Their rules name the frameworks' APIs.

### The file list and blob hashes the tool printed

    f24b40664ba42df569dd9f2edfae85612bca0f53  php/lang/security/assert-use.yaml
    e7e0791705879f051d5b7a8432ad62978de5ac37  php/lang/security/audit/assert-use-audit.yaml
    8df5710ebbb0a631c7b4b4f96a554e6c3fc86932  php/lang/security/audit/openssl-decrypt-validate.yaml
    a94943c47b7768b1f2903695dfc5e3d3e845f469  php/lang/security/backticks-use.yaml
    3ede9b6f53a1faa987267583a942879e461563ab  php/lang/security/base-convert-loses-precision.yaml
    d3f5e8e66849d3fdfe133b94625d7ffe10380eec  php/lang/security/curl-ssl-verifypeer-off.yaml
    a35a4f8861b236192e2f8eddb903c9d02f18bb62  php/lang/security/deserialization.yaml
    3d0f753b6c098f359e13c5f715ac31828f8e3221  php/lang/security/eval-use.yaml
    8eef408f62ca314f514c220182c42a7745caa204  php/lang/security/exec-use.yaml
    3cefe23c7ab52a7e7076eb4077d62857c85c4552  php/lang/security/file-inclusion.yaml
    aff39b7bf2d56fc58513a34d36498c2173c2e521  php/lang/security/ftp-use.yaml
    88f594e82d2a6956148e575c60f7da7c32f53302  php/lang/security/injection/echoed-request.yaml
    9cf2ebae59345084792ffa73a99bfe0445a1cc91  php/lang/security/injection/printed-request.yaml
    89d834c97056ca83e193f42fcd525e31dc4a93cb  php/lang/security/injection/tainted-callable.yaml
    b66e1062186bae234d4727d8464d88d3742dab3e  php/lang/security/injection/tainted-exec.yaml
    a2c1364cf1e37ca25230df054faf31910c3f3f30  php/lang/security/injection/tainted-filename.yaml
    f1c9e5e891c5f728857ae7fe87091d0367240aaa  php/lang/security/injection/tainted-object-instantiation.yaml
    0a19e3d9ad90700a6114b61e3b8314a175fcdd69  php/lang/security/injection/tainted-session.yaml
    df86689406d2da17e755890576ffea8eabde7359  php/lang/security/injection/tainted-sql-string.yaml
    2ca6a7736cae15ffe38c68b3ac195b6d69b53ab0  php/lang/security/injection/tainted-url-host.yaml
    c9bf6ba96be5fcf5c3c859d9322859933a6808a7  php/lang/security/ldap-bind-without-password.yaml
    45fdaf805bf39299d1b7b072b213a85cd7b2cfa9  php/lang/security/mb-ereg-replace-eval.yaml
    70618bafe88da7162191e019723cea34118aeac9  php/lang/security/mcrypt-use.yaml
    4365b082cdeb502ed7af8ae331edb1f8f9647578  php/lang/security/md5-loose-equality.yaml
    d2ae69e0352f9d0ef8140d7e0900818f49fdc52f  php/lang/security/md5-used-as-password.yaml
    25061c1f16b8295ae8d390fbe7537c440a067f7a  php/lang/security/openssl-cbc-static-iv.yaml
    d8b5bd9e8f297011043df9f05016c30b8c9dd306  php/lang/security/php-permissive-cors.yaml
    0b33f2b54206e9b67a431aa00c7b8049262cbdd4  php/lang/security/php-ssrf.yaml
    c8182fd89adbe1f3ed3575505c8487d1577feaf9  php/lang/security/phpinfo-use.yaml
    73076b07ce67561764a7c3b9d626b5313180ae77  php/lang/security/redirect-to-request-uri.yaml
    118fbc3e9e1d3f6e37a4e3d2b693f1cceebc1345  php/lang/security/tainted-exec.yaml
    ddf432ac8b1da825eee63d0b7854288cc8e6fe1e  php/lang/security/unlink-use.yaml
    0a55e4fa1795cc224f0850bd1c479bcde70496a4  php/lang/security/unserialize-use.yaml
    1fd763a636fe7be45688c6e47285a2f2ac5d7ac4  php/lang/security/weak-crypto.yaml

## The leftovers

All 112 are in `crosscheck-names.md`, one line each, with the rule file and line. That is 108
before fix round 1, 115 after it (7 ambiguous method names added), and 112 after fix round 2 (3 of
them dropped). They fall into six kinds, none an in-scope PHP API name the map cannot classify:

- **65 names of an extension modules.tsv holds out of scope.**
  - 46 absent names, among them Ev, event, memcached, yar, zookeeper, apcu, dio, eio, expect,
    fann, mailparse, ps, rrd, ssh2 and yaml.
  - interbase's `ibase_set_event_handler`: `tools/oracle/php/modules.tsv` gives "removed from PHP
    in 7.4", so no release of the 7.4-8.6 range has it.
  - mcrypt's regex, for any name that starts with `mcrypt_` or `mdecrypt_`: mcrypt was removed
    in 7.2.
  - `rar_open` and five Swoole functions, whose out-of-scope directories do not declare them.
  - 18 unread members of PECL classes (EventHttp, EventHttpConnection, EvLoop, EvWatcher,
    GearmanClient, Imagick, OAuthProvider, ZMQDevice).
  - The ambiguous `$ANY->prepare`. The rule means EvLoop's; its four in-scope namesakes are all
    mapped.
- **13 names no stub directory declares, of no php-src extension:** fdf (6), xattr (5),
  `runkit7_import` and `rnp_ffi_set_pass_provider`.
- **19 framework, library or test names, or methods the rule writes as bare calls:**
  - WordPress, Laravel, Twig, CodeIgniter, Drupal and Laminas escapers, and Laravel's `Route`;
  - PHPUnit's `assertTrue`, in two forms;
  - `include_safe`;
  - a user library's `get_random_bytes`;
  - `createCollation`, `setAuthorizer` and `real_escape_string` written as functions. Their
    member forms are read too.
- **2 constructs outside C4:** `isset` and `empty`. The surface's only ids with those names are
  the stubs' `standard.PS_UNRESERVE_PREFIX_isset` and `_empty`, excluded as stub artifacts
  (maps/php.yaml:2152, :2149).
- **9 ambiguous names where the rule's own member is a candidate**, each mapped or excluded.
  - On `$ARRAYITERATOR`: `uasort` and `uksort`.
  - On `$PDO`: `sqliteCreateCollation`.
  - On `$PDOSTATEMENT`: `fetchAll`.
  - On `$SQLITE3`: `createCollation` and `setAuthorizer`.
  - On `$ZIPARCHIVE`: `registerCancelCallback` and `registerProgressCallback`.
  - On `$MYSQLI`: `real_escape_string`.
- **4 ambiguous method names a call head's regex takes through its callee text** (fix rounds 1
  and 2), each candidate excluded. md5-used-as-password's regex (case-insensitive, any text holding `password`) takes
  `$ANY->getPassword`, `$ANY->getRawPassword`, `$ANY->setPassword` and `$ANY->withPassword`, over
  six excluded ids (below, item 8).

The evidence for each disposition:

- **The stub reader.** `tools/oracle/php/launch.py stubs` was run on the pinned phar into
  `scan-results/php-map/s16/stubs.tsv` (scratch, not committed). It gives 20,363 rows of names (20,566 lines, 203 of them `#` comments) over every
  stub directory, kept or out of scope, and each name's directory was looked up there.
- **The module table.** Each directory's scope is from `tools/oracle/php/modules.tsv` (there is
  no `modules.tsv` under `docs/plans/php-map/evidence/`).
- **"No stub declares it"** was checked by grep over those rows: 0 function, class or method rows
  for each such name.

## Names a bug rule cares about that the map excludes

248 names were bound: 139 to mapped ids and 109 to excluded ids. Fifteen more excluded ids are
candidates of ambiguous names: nine the rule's own receiver means (item 1), and six password
methods (item 8; since fix round 1). Each exclusion's reason was read in `maps/php.yaml`.
Each was decided in its group's slice, and the user confirmed that slice's judgement calls
(C142-C149). Every reason still holds; for each group, here is what the bug rule wanted and what
the exclusion costs.

1. **Callables run by a higher-order function or hook** (tainted-callable's sinks; 27): `Core.Fiber`,
   `Core.set_error_handler`, `Core.set_exception_handler`, `SPL.CallbackFilterIterator`,
   `SPL.RecursiveCallbackFilterIterator`, `SPL.iterator_apply`, `intl.IntlChar.enumCharTypes`,
   `ldap.ldap_set_rebind_proc`, `libxml.libxml_set_external_entity_loader`,
   `oci8.oci_register_taf_callback`, `readline.readline_completion_function`,
   `standard.array_filter`, `standard.array_map`, `standard.array_reduce`, `standard.array_walk`,
   `standard.array_walk_recursive`, `standard.header_register_callback`, `standard.ob_start`,
   `standard.register_shutdown_function`, `standard.register_tick_function`, `standard.uasort`,
   `standard.uksort`, `standard.usort` and the four `xml.xml_set_*_handler`.
   - **Candidates of ambiguous names:** `SPL.ArrayIterator.uasort`/`uksort`,
     `SPL.ArrayObject.uasort`/`uksort`, `PDO.PDO.sqliteCreateCollation`,
     `PDO.Pdo\Sqlite.createCollation`, `sqlite3.SQLite3.createCollation`,
     `zip.ZipArchive.registerCancelCallback` and `registerProgressCallback`.
   - **Why excluded:** an in-process hook, or a callable the program supplies. A function-name
     string from input is dispatch by name, which `call_user_func` (mapped sink/reflection)
     labels. Slice 15's call 8 for the array and SPL callbacks, slice 12's call 10 for the
     collations.
   - **Holds.** The cost: tainted-callable's question, whether an input string reaches a
     callable slot, has a sink point only at `call_user_func`, `call_user_func_array`,
     `forward_static_call(_array)`, `Closure::fromCallable` and `spl_autoload_register`.
   - **The SPL methods' reason.** `SPL.ArrayIterator.*` and `SPL.ArrayObject.*` are excluded as
     an in-memory container's members (slice 15's call 11). That reason does not say that
     `uasort`/`uksort` call a callable. The label equals `standard.uasort`'s, so no change is
     proposed; see Judgement call 5.
2. **String tests and transforms** (tainted-session's sanitizers, base-convert's sink and
   sanitizer, weak-crypto's `str_rot13`; 27):
   - `Core.str_contains`, `str_ends_with`, `str_starts_with`, `strcasecmp` and `strncmp`;
   - `pcre.preg_filter`, `preg_grep` and `preg_match_all`;
   - `standard.base_convert`, `bin2hex`, `crc32` and `str_rot13`;
   - `standard.strchr`, `stripos`, `stristr`, `strnatcasecmp`, `strnatcmp`, `strpbrk`,
     `strpos`, `strripos`, `strrpos`, `strspn`, `strstr`, `strtok`, `substr`,
     `substr_compare` and `substr_count`.

   Excluded as general string manipulation (D18.6: ad-hoc checks labelled sanitizers would hide
   unguarded sinks), encoders, or checksums. Holds. The rule's sanitizer list is a taint
   heuristic (a transformed value is no longer the raw key), not a set of dedicated validators.
3. **`superglobals.$_SESSION`** (tainted-session's sink, an assignment to a `$_SESSION` element). Excluded:
   the session's values are the program's own state, and no source facet fits. The decode is
   `session_start`'s sink/deserialize (slice 8's call 3). Holds. No facet labels a session
   write as a sink, so the rule's session-poisoning question has no point.
4. **File metadata and format probes** (tainted-filename's sinks, file-inclusion's sanitizer
   `linkinfo`; 31):
   - `apache.apache_lookup_uri`, `exif.exif_imagetype`, `fileinfo.finfo_file` and
     `mime_content_type`;
   - `opcache.opcache_invalidate` and `opcache_is_script_cached`;
   - `standard.clearstatcache`, `file_exists`, `fileatime`, `filectime`, `filegroup`,
     `fileinode`, `filemtime`, `fileowner`, `fileperms`, `filesize`, `filetype`, `fnmatch`,
     `ftok`, `getimagesize`, `is_dir`, `is_executable`, `is_file`, `is_link`, `is_readable`,
     `is_uploaded_file`, `is_writable`, `linkinfo`, `lstat`, `stat` and
     `stream_resolve_include_path`.

   Excluded as metadata or existence, not content: slice 10's calls 3, 7 and 8. Holds as
   confirmed (C144). The bundled rule lists them as sinks because a `phar://` path made PHP 7.x
   unserialize metadata on a stat. The surface includes 7.4, and the exclusion's own reason says
   7.x did so (8.5.12 does not), so on a 7.4 runtime these deserialize with no point.
   `getimagesize` also fetches a URL path. Both were the user's calls.
5. **ftp's remainder** (ftp-use flags every `ftp_` call; 14): `ftp.ftp_alloc`, `ftp_cdup`,
   `ftp_chdir`, `ftp_close`, `ftp_get_option`, `ftp_login`, `ftp_mdtm`, `ftp_nb_continue`,
   `ftp_pasv`, `ftp_pwd`, `ftp_quit`, `ftp_set_option`, `ftp_size` and `ftp_systype`.
   Navigation, metadata, options, closing, and the program's own login. Holds. The rule's
   concern is a plaintext protocol, and `ftp_connect` and the transfers are mapped, so a
   function using FTP has a point.
6. **`curl.curl_setopt`** (curl-ssl-verifypeer-off and php-ssrf). Excluded: the option constant
   decides what is set, and no generated form reads it. `curl_exec` carries the request (slice
   11's call 2, confirmed C145). Holds as the user's call. The cost: neither the rule's
   `CURLOPT_SSL_VERIFYPEER => 0` nor its `CURLOPT_URL` from input gets a point at the setter.
   `curl_init` (mapped sink/net-outbound) carries a URL given there.
7. **`standard.escapeshellarg` and `escapeshellcmd`** (the two tainted-exec rules' sanitizers).
   Excluded because `roles.yaml` has no shell-escape facet (slice 8's call 11; Python's
   `shlex.quote` is excluded for the same reason, python.yaml L16621). Holds while the
   vocabulary is closed; see Judgement call 1.
8. **Password metadata and server-side changes** (md5-used-as-password's `password` regex;
   6): `standard.password_algos`, `password_get_info` and `password_needs_rehash`, and
   `oci8.oci_password_change`, `oci8.ocipasswordchange` and `pgsql.pg_change_password`.
   Metadata, or the program's own credentials sent to the server. Holds. `password_hash` and
   `password_verify` are mapped (crypto/kdf; guard/authn and crypto/kdf).
   - **Methods the same regex takes** (fix round 1; candidates of `$ANY->getPassword`,
     `getRawPassword`, `setPassword` and `withPassword`): `zip.ZipArchive.setPassword`,
     `uri.Uri\Rfc3986\Uri.getPassword` and `getRawPassword`, `uri.Uri\WhatWg\Url.getPassword` and
     `withPassword`, and `uri.Uri\WhatWg\UrlBuilder.setPassword`.
   - **Weighed against the rule**, which asks whether an md5 digest is used as a stored password
     hash:
     - `ZipArchive.setPassword` sets the key that decrypts the archive. It is excluded with `zip.*`
       (slice 15's judgement call 10, as Python's `zipfile.ZipFile.setpassword`). An md5 there is a
       weak archive key, not a stored credential. Holds.
     - The four uri accessors (`getPassword`, `getRawPassword`) take no argument, so no md5 value
       reaches them. Holds.
     - `Url.withPassword` and `UrlBuilder.setPassword` put the value into a URL's userinfo, a URL
       component the map excludes with `uri.*`, as `url.URL.*` and `java.net.URI.*`. Holds.
The mapped labels the rules bind to were read beside each rule's intent. Examples:
`language.backtick` and `standard.exec` sink/process-exec, `standard.htmlspecialchars`
sanitizer/escape-html, `mysqli.mysqli_real_escape_string` sanitizer/escape-sql,
`standard.unserialize` sink/deserialize and `superglobals.$_GET` source/http-request. None reads
as a wrong label.

## Judgement calls

1. **A shell-escape sanitizer facet now meets the two-language bar** (the user's call; no edit
   here). `standard.escapeshellarg` and `escapeshellcmd` are the sanitizers of both bundled
   tainted-exec rules. The map excludes them only because `roles.yaml` has no shell-escape
   facet. Python's `shlex.quote` is excluded for the same reason (python.yaml L16621).
   - `roles.yaml`'s rule: a facet added after the first language map needs at least two
     languages exhibiting it. Python and PHP now both do.
   - So `sanitizer/escape-shell` could be opened. That is a schema change revalidating every
     map, not a correction of `maps/php.yaml`, so this slice proposes it and does not make it.
   - The cost of leaving it: `sink − sanitizer` lists every process-exec sink whose argument
     went through `escapeshellarg`.
   - **Caveat (code review, fix round 1): the two are not the same guard.** `escapeshellarg`
     quotes one argument. `escapeshellcmd` escapes metacharacters across a whole command string
     and does not stop argument injection (an input `--option=…` passes it). Labelling both under
     one escape facet would drop such sinks from `sink − sanitizer`. A facet would fit
     `escapeshellarg`, `shlex.quote`, `shlex.join` (python.yaml:16620) and `pipes.quote`
     (python.yaml:15659), not `escapeshellcmd`. The argument-injection behaviour is the PHP
     manual's account; it was not probed here.
   - **The other maps.** Go, Java, JavaScript and Express have no shell-escaper entry or
     exclusion: `grep -ci` for shell-escape spellings prints 0 in each. go.yaml:982 only notes,
     on `os/exec.Command`, that shell semantics come only through `sh -c`. So the two languages
     are Python and PHP.
2. **Which keys count.** Positive and negative patterns, and the taint keys sanitizers included,
   count. `metavariable-regex` counts only in a name position, and `pattern-regex` does not
   count. The alternative of reading every regex rule-wide (express-map C102) would make
   the zero, false or null regex and `(?i)(select|…)` into names. They would be unread leftovers with nothing to
   dispose of.
3. **Regex matching follows the engine as measured** (start only, case-sensitive, a call head
   given the whole callee text). Computed over the surface's function and construct names and
   method callee spellings, after fix round 2:
   - With full anchoring, exec-use's, ftp-use's and md5-used-as-password's regexes would read the
     same names.
   - Unanchored matching would add 30 names to exec-use's reading: functions such as
     `curl_exec` and `fpassthru`, and methods through their callee text, such as `$ANY->exec` and
     `$ANY->execute`. It would add 149 to weak-crypto's: every name holding `crypt`, `md5`,
     `sha1` or `str_rot13`, such as `openssl_encrypt`, `openssl_decrypt` and
     `$ANY->isEncryptionMethodSupported`.
   - The first version of this call said unanchored matching would add `shell_exec` to `exec`'s
     reading; `shell_exec` is in exec-use's own list, so that was wrong.
   - A regex naming a project's receiver variable (`\$pdo->exec`) matches none of the receiver
     spellings read (`$x`, `$this`), so the reader reads no method for it (Limits 8).
4. **An unbound receiver's member is ambiguous even with one candidate**, as express's are. The
   receiver's metavariable name (`$PDO`, `$SQLITE3`) is the rule author's hint, not a type. The
   dispositions use the hint to say which candidate the rule means. For `$EVLOOP->prepare`, the
   hint shows the four in-scope candidates are unrelated namesakes.
5. **`SPL.ArrayIterator.uasort`/`uksort`'s exclusion reason** (the container's members) does not
   name the callable dispatch that `standard.uasort`'s reason (slice 15's call 8) names. The
   label is the same (excluded). No change is proposed; the user may want the reason text
   aligned.
6. **The costs restated from earlier confirmed calls**, so the user sees them against the bug
   rules' own questions:
   - tainted-callable's 27 + 9 excluded callable slots (item 1 above);
   - md5-used-as-password's six excluded methods (item 8, fix round 1);
   - the stat family on a 7.4 runtime (item 4);
   - `curl_setopt`'s options (item 6);
   - the session write (item 3).

   None is re-opened here.

## Limits

1. **Python's `re` reads a name-position regex**, not the engine's PCRE. A form Python lacks (a
   global flag mid-pattern) or a repeat past its bound is an `unread` name, not a crash (tested).
   Since fix round 1 all matching in a run shares a 30 s budget (`MAX_MATCH_SECONDS`), enforced
   by an interval timer; a regex that backtracks past it is refused, exit 2 (tested with the
   budget at 1 s and `([a-z_]+)+!`). Since fix round 2 each regex is also compiled inside the
   timer, so compile time counts too: a 70-byte case-insensitive class regex takes about 17 ms to
   compile, and with the budget at 2 ms it is refused (tested). The pin's compiling and matching
   take 0.0054 s in all. The regex is capped
   at 256 bytes (php/lang's longest name-position regex is 58) and matched only against surface
   names (the longest function name is 55 characters,
   `sodium_crypto_sign_keypair_from_secretkey_and_publickey`). The timer needs the main thread
   and SIGALRM, so the script is for a POSIX main thread, as it is run.
2. **Readings are textual.** A `$V = new C(` binding holds rule-wide, across pattern branches, as
   express's bindings do. A metavariable's values are rule-wide too (Known limits Express (h)).
   A name in a comment inside a pattern would be read. Since fix round 1 quotes pair within one
   pattern string; inside a string, an unmatched quote in a comment can still pair with a later
   literal's quote and blank the text between. The `unbalanced:` count shows a string left with
   one (0 at the pin), not this case. Typed binding is a regex over the text (`BIND_TYPED`), not
   a parse.
3. **The rule's cost was measured on three 64 KB adversarial texts** (`x ` repeated, `x(`
   repeated, and `$a->b ` repeated): `rule_names` took at most 0.05 s each. Since fix round 1:
   - each name position with values is read once per rule (a member once per receiver). After
     fix round 2, 3,000 copies of `$F($X);`, `$a->$M();` or `new $C();` with the regex `''` took
     0.02 s or less each. Each gave as many readings as one copy: 3,899, 1,312 and 395.
   - readings from values over `MAX_READINGS` (20,000) are refused, exit 2. Since fix round 2 the
     cap is over the whole run, not each rule, and each rule's readings are folded into the
     classes as it is read, so no list of every reading is kept. The pin's run gives 74 readings
     from values, 510 of all kinds; its busiest rule, tainted-filename, gives 141 of all kinds.
   - metavariable regexes count toward `MAX_RULE_TEXT`.

   Before the round, `$F($X)` 3,000 times with `''` gave 11,709,000 readings in 10.17 s (the
   red), and the security review measured 7,761,000 readings and 2,249 MB on its own variant.
   Before round 2, a file of many rules each under the per-rule cap was read whole: the security
   review measured 200 rules giving 3,936,000 readings and 1,590 MB.
4. **Known limits Express (h), against this copy** (after fix rounds 1 and 2):

   | Express (h) item | In the PHP copy |
   |---|---|
   | raw rule id on stderr | fixed: the id is printed with `ascii()`, and so are YAML error and alias messages (tested) |
   | trees not re-hashed | carries: trees are listed (`-t`) and capped, not re-hashed |
   | no `GIT_CONFIG_NOSYSTEM` test | carries: the system config cannot be planted without root; the reader sets the variable, as express's does |
   | js-map's quadratic `NAMED_REQUIRE` | does not carry: never called |
   | binding-by-arity limits | do not carry: PHP has no handler binding |

   - **The readings cap.** Express's `TooMany` came through js-map's `expand`. The first PHP copy
     had its own `expand` and dropped the cap. Fix round 1 restored it per rule as
     `MAX_READINGS`, and fix round 2 made it run-wide.
   - **The security record.**
     - Security round 1 had one Major (no readings cap) and four Minors (backtracking regex, a
       tree of empty trees, raw text in errors, tests not ported), all fixed in fix round 1.
     - Security round 2 had one Major (the cap was per rule) and one Minor (compile time outside
       the budget), both fixed in fix round 2.
     - No third security round runs (the two-round bound), so round 2's fixes are checked by
       the code-review re-check and qa only.
5. **The hardening tests not repeated.** The tests repeat the top-level and SHA refusals, the
   caller's environment, the replace ref and the alias refusal. Since fix round 1 they also port
   express's tree-bomb and long-record test (with an empty-tree bomb added) and its escaped-error
   test (with YAML cases added). They do not repeat express's tests of the size caps, the
   header-size mismatch, the hash mismatch, the path alphabet, the promisor remote, or non-UTF-8
   blobs.
   - `git()` and the exceptions are byte-identical to express's, which those tests cover.
   - `pinned_blobs` differs in the listing call (one directory, `-t`, no named files) and the
     skipped trees.
6. **The disposition kinds rest on sources outside the stubs.** "PECL" and "framework"
   attributions name where each name comes from, from the rule's own text, the stub directory
   and modules.tsv's reason. The framework attributions (WordPress, Drupal, Laravel and so on)
   were not checked against those projects' sources here. Each one's "no stub declares it" was
   checked.
7. **The engine probes are not committed fixtures.** They were scratch rules and files in
   `scan-results/php-map/s16/probe/`, `probe2/` and `probe4/`, quoted above. The code review's
   own round-2 probe (`probe3/`, in its scratch directory) was not rerun; `probe4/` measures the
   same callee texts.
8. **Method readings rest on the receiver spellings chosen.** A call head's regex is tried on
   `$x->m`, `$this->m`, `$x?->m` and three `C::m` forms. A regex that names another receiver
   variable (`\$pdo->exec`) or a receiver chain (`\$a->b->`) takes none of them, so it reads an
   absent name, though the engine matches such a call (tested for `\$pdo->exec`). No rule at the
   pin writes a receiver into a call-head regex.

## Deviations

1. **`witness-16.sh`** (new, outside row 16's file list, as every earlier slice's `witness-N.sh`).
   - It runs the `Slice 16:` block's steps (1)-(2) and the test run with R="P76" in stage a, and
     `make check` with the immutability check before and after it in stage b. Logs go under the
     LOGDIR argument.
   - It writes the witness's `/tmp/php-cx.txt`, `/tmp/php-left.txt`, `/tmp/php-disp.txt` and
     `/tmp/php-test.txt` under LOGDIR instead, and wraps `make check` in `/usr/bin/time -p` for its
     real seconds, as `witness-15.sh` does. The commands are otherwise 04's.
   - It changes into the repository root relative to its own path, so it holds no machine path
     (witness-15.sh holds one).
2. **`04-slices.md` is not edited in the slice** (C120). The C-row recording the user's answer on
   slice 15 is C149, already committed (`d3d0a9a`).
3. **The cross-check loads js-map's `crosscheck-javascript.py` by path,** for `NoAliasLoader`,
   `AliasRefused`, `TooDeep`, `TooMany` and `strings`. This is express's precedent, not a new dependency.
   Neither js-map's nor express's tool changed (`git status` shows neither).

## Checks run here

- `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php`: `Ran 22 tests`, `OK` after
  fix round 2 (`Ran 19 tests` after fix round 1, `Ran 9 tests` before it, all `OK`).
- The cross-check above: exit 0, and the two summary lines. A second run printed byte-identical
  output (`cmp`), after fix round 1 as before it.
- Witness steps (1)-(2), run from `witness-16.sh`'s own `steps_a` with LOGDIR in scratch, after fix
  round 2: `exit=0`, `1`, `20 14 78`, `counts=0`, `0` (`20 17 78` after round 1, `20 10 78`
  before it). The immutability
  check: `diff=0`, `status=0`. The rules checkout's `git status --porcelain` prints nothing.
- `bash -n docs/plans/php-map/evidence/witness-16.sh`: syntax OK.
- `make -n php-test` names `test_crosscheck_php`.
- `MYPYPATH=build .venv-oracle/bin/mypy --ignore-missing-imports --follow-imports=silent` on
  the script and its test: `Success: no issues found in 2 source files`.
- **Not run here** (the machine is shared; the witness runs them): `make php-test`, `make check`
  and any `make regress*`.

## tdd lines

tdd: test_PHP_P76_only_php_lang_is_read_from_the_pinned_commit_and_an_untracked_file_is_not — red: `AssertionError: 2 != 0 : …/Python: can't open file '…/docs/plans/php-map/evidence/crosscheck-php.py': [Errno 2] No such file or directory` — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_an_alias_blob_is_refused — red: `AssertionError: 2 != 0 : …can't open file '…/crosscheck-php.py': [Errno 2] No such file or directory` — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_a_bad_sha_a_directory_inside_another_repository_and_the_callers_git_env_are_refused_or_ignored — red: `AssertionError: Tuples differ: (2, '') != (1, '')` (the script absent) — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_exec_get_pdo_query_and_php_input_each_bind_and_the_counts_sum_to_the_names_read — red: `AssertionError: 2 != 0 : …can't open file '…/crosscheck-php.py': [Errno 2] No such file or directory` — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_static_calls_new_unbound_members_constructs_and_absent_names — red: `AssertionError: Lists differ: ['bound\tSPL.SplFileObject\tphp/lang/security/a.ya[383 chars]wed'] != ['bound\tCore.Closure.fromCallable\tphp/lang/secur[1064 chars] it']` (the first reader read no static, unbound member or keyword construct). Then a second red, `First differing element 6: 'absent\tEvCheck…' != 'bound\tlanguage.exit…'`, was the test's own error: the surface holds `Core.die` beside `language.exit`, so `die` is ambiguous. The expectation was corrected to that — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php.Names.test_PHP_P76_static_calls_new_unbound_members_constructs_and_absent_names` passed
tdd: test_PHP_P76_metavariable_values_in_a_name_position_and_stream_literals — red: `AssertionError: Lists differ: ['bound\tcurl.curl_setopt\tphp/lang/security/a.yaml\tunrevie[216 chars]fix'] != ['bound\tcurl.curl_init\tphp/lang/security/a.yaml\tunreviewe[572 chars]fix']` — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_no_php_rule_no_name_read_and_a_regex_over_the_cap_are_refused — red: `AssertionError: Tuples differ: (1, '') != (2, '')` (the long regex was not refused) — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_a_name_position_regex_python_cannot_compile_is_unread_not_a_crash — red: `AssertionError: 1 != 0 : Traceback (most recent call last): … OverflowError: the repetition number is too large` — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_rule_text_in_a_name_is_printed_escaped — red: `AssertionError: Lists differ: ['bou[54 chars]ed', 'absent\t$F~zz\tq\tphp/lang/security/a.ya[216 chars]fix'] != ['bou[54 chars]ed', "absent\t$F~'zz\\tq'\tphp/lang/security/a[137 chars]hes"]` — green: `.venv/bin/python -m unittest -v tests.tools.test_crosscheck_php` passed
tdd: test_PHP_P76_a_call_head_regex_also_takes_the_methods_it_matches — red: `AssertionError: Lists differ: ['bou[576 chars]ewed'] != ['bou[576 chars]ewed', 'ambiguous\t$ANY->getPassword\tphp/lang[466 chars]wed']` (`scan-results/php-map/s16/r1/red-methods.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 10 tests OK (`scan-results/php-map/s16/r1/green-methods.txt`; the metavariable-values and escaped tests' expectations updated to the new absent text and to `exec|system`'s three method names, from grep over the surface)
tdd: test_PHP_P76_a_name_regex_is_matched_case_sensitively_against_the_declared_spellings — red: `AssertionError: Lists differ: ['bou[67 chars]nt\t$C~^SplFileObject$\tphp/lang/security/a.ya[203 chars]hes'] != ['bou[67 chars]nt\t$D~^splfileobject$\tphp/lang/security/a.ya[270 chars]wed']` (`scan-results/php-map/s16/r1/red-case.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 11 tests OK (`scan-results/php-map/s16/r1/green-case.txt`)
tdd: test_PHP_P76_an_unmatched_quote_in_one_pattern_string_does_not_blank_the_others — red: `AssertionError: 1 != 0 : error: 961c999aea36e7fc84e092acc95488856badc85d: 1 rules, but no PHP name read — nothing was cross-checked` (`scan-results/php-map/s16/r1/red-quote.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 12 tests OK (`scan-results/php-map/s16/r1/green-quote.txt`)
tdd: test_PHP_P76_a_scalar_type_or_a_construct_before_a_variable_binds_no_receiver — red: `AssertionError: Lists differ: ['binding\t$x\tint\tphp/lang/security/a.ya[96 chars]aml'] != []` (`scan-results/php-map/s16/r1/red-types.txt`; its fetchAll expectation then corrected from grep over the surface: SQLite3Result.fetchAll is a second candidate) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 13 tests OK (`scan-results/php-map/s16/r1/green-types.txt`)
tdd: test_PHP_P76_a_scalar_type_or_a_construct_before_a_variable_binds_no_receiver (a function declaration's name) — red: `AssertionError: Lists differ: ['bou[63 chars]ent\tf\tphp/lang/security/a.yaml\tno surface f[316 chars] it'] != ['bou[63 chars]ent\tg\tphp/lang/security/a.yaml\tno surface f[243 chars] it']`, `function f(` read as a call to f (`scan-results/php-map/s16/r1/red-decl.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 13 tests OK (`scan-results/php-map/s16/r1/green-types.txt`)
tdd: test_PHP_P76_a_regex_is_anchored_at_the_start_only_and_one_candidate_stays_ambiguous — pins behaviour the reader had; red on three mutants (`scan-results/php-map/s16/r1/mut/*.diff`): `c.match` as `c.fullmatch`: `AssertionError: Lists differ: ['absent\t$F~shell\tphp/lang/security/a.yam[167 chars]wed'] != ['bound\tstandard.shell_exec\tphp/lang/secu[139 chars]wed']`; as `c.search`: `AssertionError: Lists differ: ['bound\tstandard.escapeshellarg\tphp/lang/security/a.yaml\[267 chars]wed'] != ['bound\tstandard.shell_exec\tphp/lang/security/a.yaml\tunr[123 chars]wed']`; one candidate bound: `AssertionError: Lists differ: ['bou[60 chars]d', 'bound\tzip.ZipArchive.registerCancelCallb[38 chars]wed'] != ['bou[60 chars]d', 'ambiguous\t$ANY->registerCancelCallback\t[71 chars]wed']` — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php.Names.test_PHP_P76_a_regex_is_anchored_at_the_start_only_and_one_candidate_stays_ambiguous` passed on the restored script
tdd: test_PHP_P76_a_repeated_name_position_is_read_once_and_readings_past_the_cap_are_refused — red: `AssertionError: 11709000 != 3903` (real 10.17 s; `scan-results/php-map/s16/r1/red-test_PHP_P76_a_repeated_name_position_is_read_once_and_readings_past_the_cap_are_refused.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 16 tests OK (`scan-results/php-map/s16/r1/green-readings.txt`)
tdd: test_PHP_P76_metavariable_regexes_count_toward_the_rule_text_cap — red: `AssertionError: Tuples differ: (0, 'rules a10a9e6f4d04d8f5ac8f19bafd4f390[555 chars]0\n') != (2, '')` (`scan-results/php-map/s16/r1/red-test_PHP_P76_metavariable_regexes_count_toward_the_rule_text_cap.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 16 tests OK (`scan-results/php-map/s16/r1/green-readings.txt`)
tdd: test_PHP_P76_a_regex_that_backtracks_past_the_matching_budget_is_refused — red: `subprocess.TimeoutExpired: Command '[…'-I', '-c', "…cx.MAX_MATCH_SECONDS = 1…", '--rules', …]' timed out after 60 seconds` (real 60.28 s; `scan-results/php-map/s16/r1/red-budget.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 17 tests OK (`scan-results/php-map/s16/r1/green-budget.txt`; a first green run failed only on the message's wording, `'over the 1-second regex matching budget' not found in 'error: php/lang/security/a.yaml: $F: regex matching over the 1-second budget: refused'`, and the script's message was reworded to the test's)
tdd: test_PHP_P76_a_tree_bomb_is_cut_at_the_entry_cap_and_a_long_record_is_refused — red: `AssertionError: Unsafe not raised : empty trees` (real 0.60 s; `scan-results/php-map/s16/r1/red-treebomb.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 18 tests OK (`scan-results/php-map/s16/r1/green-treebomb.txt`)
tdd: test_PHP_P76_repository_text_in_an_error_is_printed_escaped — red: `AssertionError: '\u202e' unexpectedly found in 'error: php/lang/security/a.yaml: not YAML: while parsing a flow sequence\n  in "<unicode string>", line 7, column 10:\n        bad: [ x\u202ey\n …: refused\n' : yaml` (`scan-results/php-map/s16/r1/red-escaped.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 19 tests OK (`scan-results/php-map/s16/r1/green-escaped.txt`; the worktree case's path was first `/nonexistent/x…`, on which git fails before the top-level check (`fatal: Invalid path '/nonexistent'`, escaped); it was moved under the fixture's own directory, as express's `/tmp/x…` has an existing parent)
tdd: test_PHP_P76_a_call_head_regex_takes_a_method_only_through_the_callee_text_the_engine_gives — red: `AssertionError: Lists differ: ['bou[452 chars]nt\t$G~PDO::exec\tphp/lang/security/a.yaml\tno[522 chars]wed'] != ['bou[452 chars]nt\t$H~\\$pdo->exec\tphp/lang/security/a.yaml\[154 chars]wed']`; with it, test_PHP_P76_metavariable_values_in_a_name_position_and_stream_literals (its three `$ANY->exec*` lines dropped): `AssertionError: Lists differ: ['bou[634 chars]efix', 'ambiguous\t$ANY->exec\tphp/lang/securi[331 chars]wed'] != ['bou[634 chars]efix']` (`scan-results/php-map/s16/r2/red-callee.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 20 tests OK (`scan-results/php-map/s16/r2/green-callee.txt`)
tdd: test_PHP_P76_readings_are_capped_over_the_run_not_per_rule — red: `AssertionError: Tuples differ: (0, 'rules 0f28cf47d71179cc45eea17294215aa[365803 chars]8\n') != (2, '')` (`scan-results/php-map/s16/r2/red-runwide.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 21 tests OK (`scan-results/php-map/s16/r2/green-runwide.txt`)
tdd: test_PHP_P76_compiling_a_regex_is_inside_the_matching_budget — red: `AssertionError: Slow not raised` (`scan-results/php-map/s16/r2/red-compile.txt`) — green: `.venv/bin/python -m unittest tests.tools.test_crosscheck_php` passed, Ran 22 tests OK (`scan-results/php-map/s16/r2/green-compile.txt`; the test alone passed three more times)

## Fix round 1

Both reviews returned FIX FIRST. Every item was fixed red first; the tdd lines above, from
`test_PHP_P76_a_call_head_regex_also_takes_the_methods_it_matches` on, are this round's. Before
editing, the first run's script, test module, `crosscheck-names.md`, this file and the
cross-check's output were copied to `scan-results/php-map/s16/r0/`. `maps/` was not edited.

**The counts, before and after.** The cross-check on the pin went from `counts bound 248 unread 20
ambiguous 10 absent 78` to `counts bound 248 unread 20 ambiguous 17 absent 78`. `in-scope names the
map cannot classify: 0` holds in both. The 7 new names are all ambiguous method names; no bound,
absent or unread name changed. One absent name changed only its disposition text: `$FUNC~(mcrypt_|
mdecrypt_).+` now says `no surface function, construct or method matches`. `crosscheck-names.md`
went from 108 entries to 115. The test module went from 9 tests to 19.

### Code review

- **Major 1: a call head's regex takes methods.**
  - Changed: `$F(`'s regex is matched against function, construct and method names
    (`head_names`). A method name it takes is `$ANY->m`, ambiguous over every method of that name;
    the surface marks no method static, so no `C::m` form is read.
  - Measured on the engine (`probe2/`, quoted in "How a name-position regex is matched").
  - New P76 case with a case-insensitive `password` regex.
  - Result at the pin: `$ANY->getPassword`, `getRawPassword`, `setPassword` and `withPassword`
    (the six excluded ids, item 8 above, each weighed against the rule), and exec-use's
    `$ANY->exec`, `execute` and `execute_query` (item 9 and the mapped namesakes).
- **Minor 2: an unmatched quote.** Quotes are blanked per pattern string. A string left with an
  unmatched quote is counted (`unbalanced:`, 0 at the pin) and read with it ignored. What remains
  is in Limits 2.
- **Minor 3: case.** Class, method and function regexes are matched against the surface's declared
  spellings (`Index.spelled`), case-sensitively, as measured. New P76 case.
- **Minor 4: typed binding.** `NOT_A_CLASS` (scalar and pseudo types and the constructs) binds
  nothing.
  - The case also showed that `function f(` read `f` as a call. A declaration's name is now no
    name: a second red and green on the same test.
- **Minor 5: pins.** A P76 case for start-only anchoring (`shell`) and for one candidate staying
  ambiguous (`$Z->registerCancelCallback`). Both behaviours were already the reader's, so the reds
  are three mutants, kept in `scan-results/php-map/s16/r1/mut/`.
- **Record.**
  - "the nine" is now the eight functions and six methods.
  - "as the engine matches it" is replaced, in this file and the docstring, by what was measured:
    anchoring, methods, case.
  - interbase quotes modules.tsv's "removed from PHP in 7.4".
  - `isset`/`empty` cite `standard.PS_UNRESERVE_PREFIX_isset`/`_empty` (maps/php.yaml:2152, :2149).
  - witness-16.sh's `PHP_BIN` line is kept as 04's common setup line (04-slices.md:85), with a
    comment saying no slice-16 step uses it.
  - Every cite of the module table is `tools/oracle/php/modules.tsv`; no
    `docs/plans/php-map/evidence/modules.tsv` exists.
- **Judgement call 1 caveat.** Added: `escapeshellcmd` does not stop argument injection. Also cited:
  `shlex.join` (python.yaml:16620) and `pipes.quote` (:15659), and the other maps hold no shell
  escaper (go.yaml:982 only notes `sh -c`).

### Security review

- **Major 1: no cap on readings.**
  - Each name position with values is read once per rule (a member once per receiver).
  - Readings from values past `MAX_READINGS` (20,000) are refused as `too many readings`, exit 2.
  - Metavariable regexes count toward `MAX_RULE_TEXT`.
  - Two red tests. The repeat case's red: 11,709,000 readings against 3,903, in 10.17 s. Measures
    are in Limits 3.
- **Minor 2: a backtracking regex.** All matching shares `MAX_MATCH_SECONDS` (30 s) under
  `signal.setitimer`. A timeout raises `Slow`, an `Unsafe`, exit 2. Each regex is matched once per
  position (`Index.matched`).
  - The test runs the script in a child with the budget at 1 s. Its red was the child's own 60 s
    timeout.
- **Minor 3: a tree of empty trees.** The listing is `ls-tree -r -t`: trees are records, counted
  toward the cap and skipped from the entry counts. The real run's counts are unchanged: `files
  34`, `entries skipped: link 0, submodule 0, other 34`.
  - Test: three levels of 100 references to the empty tree were not refused before the change
    (red). After it, git is killed at record 501.
- **Minor 4: raw text in errors.** A YAML error's and an alias refusal's message, and the rule id
  in the text-cap and readings refusals, are printed with `ascii()`. The docstring states it.
  - Test: U+202E in a YAML error line, an alias line and a rule id, beside express's two git
    cases.
- **Minor 5: tests not ported.** Express's tree-bomb and long-record test is ported (as Minor 3's
  test), and so is the escaped-error test (Minor 4's).
- **Limits 4** now tabulates Known limits Express (h) against this copy, and says the readings cap
  was dropped in the first copy and restored here.

### Not fixed

Nothing was left unfixed. Two choices differ from the reviews' wording:

- A method hit is read as `$ANY->m` for static methods too, since the surface has no static marker.
- The matching budget is one budget per run, not one per regex. A run of many slow regexes
  therefore stops at 30 s in all.

## Fix round 2

The code review's re-check and security round 2 each returned FIX FIRST with one Major. Every item
was fixed red first; the last three tdd lines in "tdd lines" are this round's. Before editing,
round 1's script, test module, `crosscheck-names.md`, this file and the cross-check's output were
copied to `scan-results/php-map/s16/r1-final/`. `maps/` was not edited.

**The counts, before and after.** The cross-check on the pin went from `counts bound 248 unread 20
ambiguous 17 absent 78` (round 1) to `counts bound 248 unread 20 ambiguous 14 absent 78`.
`in-scope names the map cannot classify: 0` holds in both.
- The three names dropped are exec-use's `$ANY->exec`, `$ANY->execute` and
  `$ANY->execute_query`. The four password names stay.
- `crosscheck-names.md` went from 115 entries to 112.
- The test module went from 19 tests to 22.
- The run's readings from metavariable values total 74, 510 of all kinds; round 1's run gave 513
  of all kinds.

### Code review (re-check), Major: round 1 overcorrected

- **Finding.** The engine gives a call head's regex the whole callee text, receiver included, not
  the bare method name. So exec-use's regex does not match `$pdo->exec(...)`.
- **Measured here** (`probe4/`, quoted in "How a name-position regex is matched"). The callee
  texts are `$pdo->exec`, `PDO::exec`, `$this->exec`, `$a->b->exec` and `$o?->exec`. A namespaced
  static call is `\Uri WhatWg Url::parse`. exec-use's exact rule matched only `exec($c);`.
- **Changed.**
  - `Index.callee` holds each surface method's callee spellings: `$x->m`, `$this->m`, `$x?->m`,
    `C::m`, `NS C::m` and `\NS C::m`.
  - A call head's regex is matched against the function and construct names and those
    spellings. `head_names` reads `$ANY->m` only for a spelling it takes; functions keep the
    bare-name match.
- **Tests.**
  - `test_PHP_P76_metavariable_values_in_a_name_position_and_stream_literals` expects no
    `$ANY->exec*`.
  - A new test pins exec-use's exact regex (seven functions, no method), `PDO::exec` (reads
    `$ANY->exec`) and `\$pdo->exec` (absent; Limits 8).
- **Documents.**
  - `crosscheck-names.md` loses its three exec entries.
  - This file loses excluded item 9 and the "mapped namesakes" paragraph.
  - The docstring and "How a name-position regex is matched" say what was measured.
  - Judgement call 3's counts are recomputed over the new reading.

### Security round 2, Major: the readings cap was per rule

- **Finding.** The cap was per rule, so a file of many rules, each under it, filled memory.
- **Changed.**
  - `MAX_READINGS` counts over the whole run (`Index.taken`).
  - `main` folds each rule's readings into the classes as it reads them (`fold`), and no longer
    keeps a list of every reading.
- **Headroom.** The pin's run gives 74 readings from values against 20,000, 270 times under. Its
  510 readings of all kinds are 39 times under.
- **Test.** Ten rules each giving 3,899 readings (under the old per-rule cap) are now refused.

### Security round 2, Minor: compile time outside the budget

- **Changed.** `matching` takes the regex text and compiles it inside the timer, so compile time
  counts toward `MAX_MATCH_SECONDS` (`Index.spent`). A regex that does not compile still raises
  re's error, which `expand` turns into an `unread` name.
- **Test.** A new 70-byte case-insensitive class regex (about 17 ms to compile) over an empty set
  of names, with the budget at 2 ms, raises `Slow`. The test passed three more runs alone.

### The record

Limits 1, 3, 4, 7 and 8 are updated.
- Limits 4 gives the security record: round 1's Major and four Minors, and round 2's Major and
  Minor, all fixed.
- No third security round runs (the two-round bound). Round 2's fixes are checked by the code
  review's re-check and qa.

### Not fixed

Nothing. One choice to note: the receiver spellings tried are `$x`, `$this` and `$x?->`. A regex
naming a project's own receiver variable reads an absent name. No rule at the pin does this
(Limits 8).

## Witness of record

`bash docs/plans/php-map/evidence/witness-16.sh scan-results/php-map/w16 a`, then `… b`, run by the main agent on 2026-11-30 and 2026-12-01, after fix round 2 and the code review's SHIP. Neither stage reads this file.

- Stage a, 22:51:23–23:04:33 (load 8.99 / 7.76 / 6.72 at the start), on fix round 2's script and test module:
  - (1) The cross-check (C30): `counts bound 248 unread 20 ambiguous 14 absent 78`, `in-scope names the map cannot classify: 0`, `exit=0`, and that line's grep 1. It finished at 22:51:25.
  - (2) Every leftover disposed by hand: `20 14 78`, `counts=0`, `0`.
  - (3) `make php-test`, 22:51:25–23:04:33: the PHP modules `Ran 141 tests in 149.844s`, `OK (skipped=2)`; the shared modules `Ran 208 tests in 637.021s`, `OK (skipped=2)`; `exit=0`. The 22 `test_PHP_P76_…` tests each print `ok` (grep 22). `uptime` after: 9.82 / 11.16 / 9.82.
- Stage b, 23:04:45–01:27:41 (load 9.69 / 11.08 / 9.81 at the start of `make check`):
  - The immutability check before `make check`: diff=0, status=0.
  - `make check` exit=0, real 8,575.85 s: `Ran 862 tests in 5187.936s`, `OK (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---`. 862 is slice 15's 840 and this slice's 22 tests; 352 is slice 15's, since this slice added no fixture pair. Load average after: 6.02 / 5.85 / 6.55.
  - The immutability check after `make check`: diff=0, status=0.

Two earlier stage a runs are kept; their lines are not the measured ones. Each ran to the end with `exit=0`, `counts=0` and both test runs `OK (skipped=2)`, and no stage b followed either:
- `scan-results/php-map/w16-pre-fix1/`: from 22:11:47, on the first run's script, before fix round 1 (load 2.62 / 3.38 / 4.67 at the start, 9.18 / 8.72 / 7.13 after). `counts bound 248 unread 20 ambiguous 10 absent 78`; `Ran 128 tests in 111.637s` (9 P76 tests) and `Ran 208 tests in 594.268s`.
- `scan-results/php-map/w16-pre-fix2/`: from 22:40:15, on fix round 1's script, before fix round 2 (load 4.66 / 4.74 / 5.72 at the start, 9.80 / 7.87 / 6.74 after). `counts bound 248 unread 20 ambiguous 17 absent 78`; `Ran 138 tests in 115.476s` (19 P76 tests) and `Ran 208 tests in 543.291s`.

Logs of record: `scan-results/php-map/w16/` (`w16-a.txt`, `php-cx.txt`, `php-disp.txt`, `php-left.txt`, `w16-test.txt`, `php-test.txt`, `witness-16a.log`, `w16-b.txt`, `w16-check.log`, `witness-16b.log`), uncommitted.

## Reviews

- **code-review**: a fresh `sf-code-review` of the script, its tests, the Makefile line, `crosscheck-names.md`, `witness-16.sh` and this record, with the tdd lines forwarded verbatim.
  - Round 1: FIX FIRST, 1 Major and 4 Minor. The Major: a call head's regex (`$F(`) was matched against function names only, so no method name it takes was read. The Minors: an unmatched quote blanking the other pattern strings, case-insensitive matching, a scalar type or construct binding a receiver, and the start-only anchoring untested. Each was fixed red first (Fix round 1, Code review).
  - Re-check after fix round 1: FIX FIRST, 1 Major: round 1 overcorrected. The engine gives a call head's regex the whole callee text, so exec-use's regex never matches `$pdo->exec(…)` and its three `$ANY->exec*` readings were false. Fixed red first by matching the six callee spellings (Fix round 2).
  - Re-check after fix round 2: SHIP. It also checked security round 2's two fixes with mutants.
- **security** (`sf-security-review`, bounded to two rounds, on realistic threats from a pinned rules checkout):
  - Round 1: FIX FIRST, 1 Major and 4 Minor. The Major: the first copy dropped express's readings cap. The Minors: a backtracking regex with no matching budget, a tree of empty trees, raw repository text (a U+202E) in error messages, and express's hardening tests not ported. All fixed red first (Fix round 1, Security review).
  - Round 2: FIX FIRST, 1 Major and 1 Minor. The Major: the cap counted per rule, so many rules each under it filled memory. The Minor: compiling a regex was outside the matching budget. Both fixed red first (Fix round 2) and checked by the code review's re-check. No third round ran (the two-round bound).
- **qa** (`sf-verification`, the qa brief: row 16's acceptance re-run, all 112 dispositions, the test module once, the reader against express's, the witness against its logs, the tdd outputs, the saved engine probes, the judgement calls' citations, internal consistency, hygiene).
  - Pass 1: NOT VERIFIED, three gaps, all in the record's text; everything else held. The cross-check re-ran byte-identical to `w16/php-cx.txt` (`exit=0`, the 0 line once, `20 14 78`, `counts=0`, `comm` 0); every disposition checked against the stubs, `modules.tsv` and the surface; `Ran 22 tests`, `OK`; the hardening kept; the witness matched its logs; every tdd quote matched its file; the probes and judgement call 3's and Limits 3's counts recomputed; no machine path; nothing changed under `maps/`, `rules/`, `tests/php/`, `schema/`, `coverage/` or the other plans' evidence, and the rules checkout clean. The main agent fixed each (the files before: `scan-results/php-map/s16/qa1/slice-16.md`, `crosscheck-names.md`); no script, test, map or rule changed, so the witness stands:
    1. "The reader's diff" gave fix round 1's numbers (260 and 541 of 814). Now 279 and 584 of 838, measured with `diff … | grep -c`, with round 1's and the first copy's after it. The section now also names `MAX_REGEX`, a fix round 2 bullet (`Index.callee`, `Index.taken`, `fold`, the compile inside `matching`) and express's dropped `wild` reading class.
    2. "Five tests call the script in process …" named three. There are four: now "Four tests", naming all four.
    3. `crosscheck-names.md`'s `assertTrue` cited openssl-decrypt-validate.yaml :40 and :44, which are the `$REFERENCE::assertTrue` form read as the unread `$ANY::assertTrue`. It now cites :32 and :36 and says so.
    - Minors, taken: the PECL class list in the leftovers adds EventHttpConnection (`setCloseCallback`); `escapeHtml` is Magento's and Laminas's (echoed-request.yaml :36 sits under "Magento Escapes", :38 under "Laminas Escapes"); "20,566 rows" of `stubs.tsv` is now 20,363 rows of names (20,566 lines, 203 of them `#` comments), in both files; the stray blank line in the Ambiguous list is gone (the disposition list is still 112 names, and `comm -23` against `w16/php-left.txt` still prints 0); Deviation 1 names the `/usr/bin/time -p` wrapper.
  - Pass 2 (the same agent, re-checking): VERIFIED, no gaps. The two qa1 copies hash to pass 1's values; the script, test module, Makefile and `witness-16.sh` hash as in pass 1, so the witness stands; each fix and minor holds (279 and 584 of 838, `MAX_REGEX`, the round 2 bullet, `wild`; four tests; `assertTrue` at :32 and :36; EventHttpConnection; `escapeHtml`; 20,363 rows in both files; the blank line; Deviation 1 against `witness-16.sh:50`); `crosscheck-names.md` gives 112 names and `comm -23` and `comm -13` against `w16/php-left.txt` both print 0; nothing else in either file changed but Status and this entry. Pass 1 also re-ran the anchoring probe in `s16/probe/`, which kept no output: on the pinned engine it matched lines 3, 4 and 6 (`execute`, `exec`, `system`), as the record says.
