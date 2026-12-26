## What problem do we have?

Go, Python, Java and JavaScript/TypeScript have a map, and Express has a
framework map; PHP has none. Opengrep's bundled PHP rules (61 rules at
`f0a382de`) each fire only when they judge a pattern wrong, so a reader of a
PHP codebase cannot ask "where does untrusted data enter, and where does it
reach something irreversible?" and trust the answer is complete. In PHP much
of that input arrives through the superglobals and stream URLs such as
`php://input`, and some of the most dangerous operations (`eval`, `include`,
backticks) are language constructs: a list of functions alone sees none.

## How will we solve it?

The first PHP map decides every name PHP and its bundled extensions provide,
as an entry or as an exclusion with a reason.

```text
point the tools at a PHP codebase -> in seconds, a labelled map of where it
                                     reads untrusted input, runs commands,
                                     includes or opens files, makes network
                                     calls, evaluates code, runs SQL or
                                     unserializes data
ask what was looked at            -> every name labelled or excluded with a
                                     reason; 0 unreviewed
```

```text
in the map                                               row
PHP itself and the extensions bundled with it            C1
PHP 7.4 through the latest 8.x, each name marked with    C2
  the release that added or removed it (create_function)
extensions that shipped in that range, later moved to    C9
  PECL (imap, oci8, pspell, xmlrpc)
functions; classes with their methods and properties     C4
the 9 superglobals ($_GET, $_POST, $_COOKIE, $_SERVER..) C4
other predefined variables: $argv, $argc,                C12
  $http_response_header, $php_errormsg
every stream URL PHP provides: php://input, php://stdin, C10, C13
  php://filter, http://, ftp://, data://, zip://, phar://
call-like constructs: eval, include/require, backticks,  C4
  echo/print, exit/die
left out
fixed-value constants (PHP_EOL, ENT_QUOTES)              C4
frameworks (Laravel, Symfony, WordPress, Doctrine)       C1
PECL extensions never shipped with 7.4+ (redis, imagick) C1
releases before 7.4 (C2); Hack and HHVM                  Non-goals
```

Ini directive names (`allow_url_include`) and stream-context option keys
(`verify_peer`) are not names of their own: they stay values passed to
functions the map decides (`ini_set`, `stream_context_create`), as
options-literal keys are in JavaScript (QA O-2).

Deferred to Gate 2: the latest-8.x pin and how each version's surface is
enumerated (C3), the two corpora (C6), the oracle, PHPStan the candidate (C7),
the floor's suppression marker (C8), and how stream URLs are enumerated and
matched (C11).

## How will we confirm it is solved?

Planned, not run yet. The four checks of C5:

```text
every surface name           -> decided, 0 unreviewed    -> coverage report
uses of mapped names on two  -> >= 90% found by the map  -> recall tool vs
  pinned projects (C6)          + project overlay;          type-checking
                                map-alone and floor (C8)    oracle (C7)
                                reported beside it
each new source-sink function -> read by hand before a   -> hand read
                                 result is quoted
in-scope names the bundled   -> 0                        -> cross-check
  PHP rules match, unclassified
```

Recommendation: approve Gate 1. The scope reaches where PHP input actually
arrives (superglobals, predefined variables, stream URLs) and its dangerous
constructs, and the done bar is the one the JavaScript map ended with (js-map
C6 as amended by C114).

Limits:
- The overlay is built from the same type checker recall is scored against,
  so +overlay recall is not independent; map-alone recall is shown beside it.
- C9's PECL history and C13's stream URLs come from the PHP manual as the
  authors know it, with no research artifact; Gate 2 (C3, C11) enumerates both
  from a pinned source.
- Whether the oracle can report uses of stream URLs, superglobals and
  constructs is decided at Gate 2 (C7, C11).
- No UI.

Status: Gate 1 QA READY (`gate-1-qa.md`), no blocking finding;
`router gate-qa verify --gate 1` returned READY. O-1 is an optional wording
fix to C11's decision source.

Sources: `docs/plans/php-map/01-product.md` (C1-C13, Problem, Success metric,
Non-goals, Announcement, Screens); `docs/plans/php-map/gate-1-qa.md` (O-1,
O-2, Limitations).

Approve Gate 1, or what should change?
