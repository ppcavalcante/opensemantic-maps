## What problem do we have?

Gate 2 decided which module does what. It left the engine forms, the PHPStan
launch and the namespace guards to be measured here, and the measurements and
reviews changed the design:
- PHPStan 2.3.5 contradicted the Gate 2 launch in four ways. `bootstrapFiles`
  cannot load our rule. PHPStan re-execs itself without `-n`. It spawns a
  worker on a TCP socket. It loads `turbo-ext/*.so` from beside the phar
  (C66, probe-3).
- The threat model (MODELED) found two High risks:
  - TPH9: two comment lines removed every `exec(...)` point in a file,
    because the file-text guards read raw text.
  - TPH11: every jail root was writable, and FFI let PHP code call libc past
    `open_basedir` and `disable_functions` (measured in probe-5).
- The red team returned REVISE with 14 findings (R3-1 to R3-14). Among them:
  constant folding lost echo/print points, and a guard dropped
  `new \PDO(...)` in namespaced files.

Left as they were, recall would measure the engine's folding rather than the
map, and corpus text could hide points or reach the host.

## How will we solve it?

Gate 3 fixes every module's contract (C50–C96), the call stack and the test
plan P1–P87 (with P4b, P33b). One block per new module:

```text
build/lang/php.py                    # generator contract + measured forms
  EXT = "php"; VIA = ("typed", "ctor"); WRITE_ROLES = ("config", "sink")
  rule_id_part                       # re-exported from common (C50)
  Index(surface).subclasses(T, m)    # bases= closure; stops at a subclass
                                     #   with its own row for m (C84)
  Index.stream_names()               # id[len("stream."):]
  check_entries(doc, surface)        # C55's three refusals, via validate.py
  FORMS = {"function", "method", "guards"}  # C46/C65 cost fallback switch
  one rule per (entry, label), a pattern-either of:
    1 functions     $F(...) + (?i)^\\?<re.escape(name)>$; no file-text
                    guard (C71)
    2 superglobals  C63's $V form; writes excluded
    3 methods       metavariable-type T and \T over subclasses(T, m);
                    $X->$M(...); T::m; typed properties, parent:: (C64)
      classes       new T(...), new \T(...), new class(...) extends T;
                    p1 guard only on unqualified new T / extends T (C80)
    4 constructs    echo/print with constant_propagation: false (C81);
                    include/require dynamic-part form (C61, C83); eval,
                    backtick, shell_exec; exit/die as one id
    5 streams       a constant at a path= argument, (?i)^<re.escape(url)>
                    with a negative lookahead per longer row (C90)
  ValueError: skip_literal off an include; a class token outside C74's
              grammar; a guard failing C72's shape check

build/surface_php.py --php P --phar F --oracle tools/oracle/php --out S
                     [--keep S]
  # stubs.php via launch.py stubs -> modules.tsv (the phar's 199
  #   directories, C68) -> removals + supplements -> php-api-surface.txt
  # header: # phpstan-stubs: <phar sha256> <stubs commit>      (C52)
  # ids: standard.exec, PDO.PDO.query, superglobals.$_GET,
  #      language.include, stream.php://input, stream.tcp://
  # exit 3, committed surface unchanged: stubs commit != f690ff36...;
  #   a sha256 mismatch in modules/constructs/streams/removals/paths.tsv
  #   (C93); a name outside ^[A-Za-z_][A-Za-z0-9_]*$ (C74); --keep loss

tools/oracle/php/launch.py {check | oracle | stubs}        # python3 -I
  oracle --php P --phar F --root R --files LIST [--scan-dirs LIST]
         --surface S --out TSV [--probe FILE]  # --probe: tests only (C94)
  # TSV: #phpstan\t<phar sha256>\t<stubs commit>\t0, #file,
  #      <id>\t<file>\t<line>\t<form>, #literal, #fact, #count
  # exit 2: PHPRC, PHP_INI_SCAN_DIR, XDEBUG_*; vendor/, composer.json,
  #   turbo-ext/ beside the phar; a NEON-unsafe path; a files key not
  #   listed; not exactly one PhpStormStubsMap inside the phar
  # exit 4: php, phar or .asc sha256, -m list, table or binding (C79)
  # exit 1, no TSV: killed, over --seconds, stdout not one JSON document
  # JSON read by structure; no PHPStan text reaches any output (C75)
tools/oracle/php/src/SiteRule.php, bootstrap.php (-a), stubs.php
  # a site needs phar://<realpath>/vendor/jetbrains/phpstorm-stubs/ (C76)
  # a built-in function is a site whatever the corpus declares (C88)
  # new Minz_Pdo(...) -> PDO.PDO, T's class id (C69)

build/overlay_php.py --root R --surface S --entries maps/php.yaml TSV
  # one rule per (file, entry, label), paths: scoped to the file;
  # receiver by ^re.escape(name)$; new $C(...) for a C69 fact (C89)
  # exit 2: fact for a file with no #file, forged or duplicate fact,
  #   glob in a path, no reload, a namespace pattern; exit 1: empty

tools/phpdeps.py {check-lock | fetch | verify | digest}    # python3 -I
  # lock: <name>\t<version>\t<url>\t<sha256>
  # api.github.com 302 -> codeload.github.com, one chunked hop (C60);
  #   urlsplit, TLS on both hops, socket timeout + deadline (C78)
  # .php-deps/<corpus>/pkgs/<vendor>/<package>/, never vendor/
```

Existing modules, changed:

```text
build/common.py         rule_id_part moved, body unchanged; vkey("php8.6");
                        NAME_KINDS["php"]                         (C50)
build/generate.py       rule_id(lang, lab, api, stem=None): encoder by
                        lang; ValueError outside ^[A-Za-z0-9._-]+$ (C50)
                        "standard.exec" -> poi-php-sink-process-exec--
                                           standard-exec
schema/map.schema.json  php branch; skip_literal, differs allowed  (C55)
tools/recall.py         php branch: COUNTED_PHP, #phpstan bound to the
                        surface header (exit 4), forms_for(.., "php")
tools/feed.py           PHP_EXT, <file> and K.<type> anchors,
                        engine_errors/partial_parse, \u003c escape (C59)
tools/compose.py        php stem; tools/corpus.py .php/.phtml + C57
tools/floor.py          --phpcs KEYS --files LIST                 (C58)
Makefile, .gitignore    php-tool, surface-php, php-deps, php-test,
                        regress-php; PHP_ORACLE overridable (C94);
                        .php-deps/, .php-tool/
build/validate.py       no code change: reaches php.check_entries
```

`make regress-php`, per corpus, with one scan (C51): `corpus.py verify` ->
`phpdeps.py verify` (cacti) -> `.git` digest -> `limit.py` -> `launch.py
oracle` -> digest compared, `corpus.py verify` -> `overlay_php.py` ->
`scan.sh` (`rules/php` + overlay) -> `feed.py` -> `recall.py` (map alone,
+overlay) -> `floor.py --phpcs` -> `compose source-sink`.

Your decisions:

```text
Q20  verify phpstan.phar.asc once, at pin time, in a scratch      C70
     keyring: GOODSIG/VALIDSIG for CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0,
     the phpstan-bot key; every later run checks the sha256 pins
Q21  keep Cacti after the census re-run; Adminer stays unused      C96
```

Trade-offs you accept with this design:
- **No namespace guard on function rules** (C71). A project function named
  like a built-in gets an extra point. An extra point is the safe direction.
- **The class guard has a size limit** (C85, probe-6 §3). On a file over
  about 0.4–0.7 MB, or with `use` text within 4,096 characters of the class
  name, it stops firing and keeps the point: an over-report. Cacti's largest
  analysed file is 323 KB, and the guard fired on it.
- **echo/print run with constant propagation off** (C81). Heredocs, nowdocs,
  `$s` holding a literal and `'a' . 'b'` are sites on both sides. Only a
  single- or double-quoted literal without interpolation is not.
- **PHPStan runs jailed** (C73, C87, probe-5). The extension is copied into
  `<run>/ext/`, and the jail is {corpus root, its own deps, phar, run}. The
  launch adds `ffi.enable=0` and `enable_dl=0`, and disables
  `dl,mail,mb_send_mail,putenv`. A Python digest of `.git/` except
  `objects/` is taken around the oracle. If PHPStan fails for lack of a
  listed function, the slice removes only that one and shows you (C92).
- **The census** (C95, a text proxy that over-counts). Cacti has about 93
  non-print `source-sink` scopes (63 functions, 30 `<file>`), down from 203.
  Another 118 are print-only, and you see them again when `echo`/`print` is
  classified (C96). FreshRSS has 19 non-print and 9 print-only.
- **`define()`d constants**: no stream site (`#count stream-wider`, C62).
  `define('ROOT', $_GET['r']); include ROOT . '/x.php'` gets no point and no
  oracle site (C78 (9)).

What does not change: Go, Python, Java, JavaScript and Express rules,
fixtures and coverage do not move (C29, Makefile drift). Of 111,144 ids
simulated under the new hook, 0 differ (impact-1). feed, recall and compose
change only for `.php`/`.phtml` paths and `lang: php` maps (impact-2 H1–H5).
One change reaches beyond PHP: a bare `tools/fetch-corpus.sh` now also clones
freshrss and cacti (impact-3).

## How will we confirm it is solved?

All planned, none run yet:

| Behaviour | Tests | Guards |
|---|---|---|
| PHP ids encoded and injective; JS ids unchanged | P1–P5, P4b | core, boundary |
| schema, `bases=`, `differs`, stream names | P6–P9 | error |
| surface build, hashes, name grammar | P10–P19, P81 | core, error, security |
| engine forms per kind, subclass branches | P21–P29, P33, P33b | core, boundary |
| no `namespace` pattern; file text hides no point | P30, P78 | security |
| surface text in rules only escaped | P31 | security |
| guard cost on 2 MB, 1 MB and `use`-comment files | P79 | performance |
| cost fallback on Cacti | P32 | performance |
| launcher refusals, jail, FFI, inputs copied | P20, P34–P37, P80, P85, P86 | security |
| oracle sites, membership, `#literal`, streams | P38–P42, P87 | core |
| fail closed; PHPStan output by structure | P43–P46, P82, P83 | error, security |
| corpus code never runs (canary corpus) | P48 | security |
| overlay rules and refusals | P49 | core, error |
| lock, fetch, redirect, extraction | P50–P54, P84 | security |
| recall's php branch | P55–P61 | core, error |
| feed, compose, corpus files, phpcs floor | P62–P71 | core, boundary |
| Makefile wiring, regress failures, ignores | P72–P74, P77 | core, error |
| oracle cost on both corpora | P47 | performance |
| the deciding regress; cross-check reads 0 | P75, P76 | core |

Security and performance: no corpus code runs, the jail and its digest catch
writes, PHPStan output is read by structure only, a stub counts only under
the pinned phar's exact prefix, and surface names are grammar-checked before
they reach rule text. Every guard is anchored at `\A` and bounded. The cost
fallback drops the guards first, then literal function and method names.
PHPStan measured 17.8 s and 389 MB on FreshRSS, and 59.3 s and 641 MB on
Cacti without its dependencies (C66).

DRY and separation: `rule_id_part` lives once, in `common`. `validate.py`
reaches PHP through its existing hook. The map and the oracle share one site
rule (C41, C81, C83), and the extension and `stubs.php` share one TSV writer
(C74). `phpdeps.py` and `overlay_php.py` copy the neutral parts of jsdeps and
`overlay_javascript.py` instead of importing them, so those stay unchanged.

Recommendation: approve Gate 3. Every module has a contract with a planned
check. Both High threats are closed by design rows backed by probes (C71, C80
for TPH9; C73, C87 for TPH11). All 14 red-team findings are adopted as
C79–C92.

Limits:
- Least confident (the document's list): the stub reader (C68), which no
  probe ran outside `analyse` (fallback: a PHPStan rule over the stubs;
  P13). The guard's 0.4–0.7 MB limit, whose cause is not identified.
  C61's include form must agree with the oracle's `#literal` (P28, P41). The
  `.asc` key is tied to PHPStan only through its GitHub bot account.
  `PartialParsing` file counts are unmeasured (P64). Which node gives
  `#file` is measured in slice 2 (C75).
- The census is a text proxy. The real `source-sink` list is measured at the
  deciding regress (P75).
- QA observation O1: P30 should read pattern keys only, because an entry's
  `note` that says "namespace" would otherwise fail it.
- Slice numbers in the invariants are provisional; Gate 4 fixes them.

Status: Gate 3 QA READY on round 3, sealed and verified (`gate-qa verify
--gate 3` printed {"verdict":"READY","files":10}). Rounds 1 and 2 were
REVISE. Round 1's findings became C93–C95 and the census re-run. Round 2's
were three wording fixes (G3Q-1, G3Q-7, G3Q-8).

Sources: `docs/plans/php-map/03-program-design.md` (C50–C96, Files, Modules
and interfaces, Call stack, Test plan, Threat model, Least confident);
`gate-3-qa.md`; `02-architecture.md`; `evidence/` (threat-model-2.md,
red-team-3.md, probe-3.md, probe-5.md, probe-6.md, census-3.md,
signature-check.md, impact-1.md, impact-2.md, impact-3.md).

Approve Gate 3, or what should change?
