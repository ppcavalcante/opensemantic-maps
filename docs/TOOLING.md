# Tooling reference

Scripts in `tools/`. All resolve the repo root as the **parent** of `tools/`,
and the engine via `$OPENGREP_BIN` → `engine.yaml` → `$PATH`.

Most of the time you want the `Makefile`, not the scripts:

| target | does |
|---|---|
| `make check` | validate maps → generated output current → coverage current → unit tests (`tests/tools/`) → rule tests. **The CI contract** (D13). No corpus. The first `make check` creates `.venv` with `PYTHON` (3.11–3.14) and downloads its Python packages from PyPI, hash-pinned in `requirements.txt`; every run needs the engine built per `docs/BUILD.md` |
| `make generate` | `maps/` → `rules/`, `tests/*/generated/`, `coverage/*-coverage.json` |
| `make regress` | `regress-go`, per Go corpus: oracle → overlay → scan (rules + overlay) → recall map-only and +overlay, gosec floor, `source-sink` counts; then `regress-python`, per Python corpus (pip, borg): `corpus.py verify` → `corpus.py files` → mypy oracle on linux, darwin, win32, merged → `SCAN_FILES` scan → feed → recall → `# nosec` floor → `source-sink`; then `regress-java`, `regress-javascript` and `regress-php` (below). A failed step prints `error: <corpus>: <step> failed` and publishes no recall line |
| `make regress-java` | per Java corpus (remoting, stapler): `corpus.py verify` → `corpus.py files` → `javadeps.py verify` (the classpath from the reviewed lock) → `JavaMap.java oracle` under `env -i` and `limit.py` → `SCAN_FILES` scan of `rules/java` → feed → recall (map alone; the run fails on any `error-file`) → `@SuppressFBWarnings` floor → `source-sink`. `.java-deps/` is digested before and after; a change fails the run. Needs the pinned JDK and `make java-deps` |
| `make surface` | re-enumerate the Go API surface after a toolchain bump |
| `make oracle-venv` | build `.venv-oracle/`: mypy 2.3.1 pure-Python, every distribution hash-pinned (`tools/oracle/python/requirements.txt`). Network: PyPI |
| `make oracle-test` | the unit tests again with `.venv-oracle`'s Python, including the ones that need mypy |
| `make surface-python` | re-enumerate the Python surface from the pinned mypy's typeshed (needs `oracle-venv`) |
| `make surface-java` | re-enumerate the Java surface, releases 8–27, from the pinned JDK (`JAVA_HOME`); refuses a JDK whose fingerprint is not `JAVA_FINGERPRINT` |
| `make java-fingerprint` | print the pinned JDK's canonical fingerprint, the value `JAVA_FINGERPRINT` holds |
| `make java-test` | the Java tests with `JAVA_REQUIRED=1`, so a missing JDK fails instead of skipping: every `tests/tools/test_*java*.py`, then the Java rows of the shared tools' test modules |
| `make java-deps` | check each lock in `tools/oracle/java/deps/`, fetch its jars into `.java-deps/<corpus>/` and verify them. Network: Maven Central and repo.jenkins-ci.org |
| `make regress-javascript` | per JS corpus (pm2, verdaccio, growthbook): `corpus.py verify` → `corpus.py files` → `jsdeps.py verify` → `jsmap.js oracle` (with `--paths` where the corpus has a paths file, and, for a corpus whose `corpus.yaml` entry has `express:`, the Express surface and `--express <major>` from `corpus.py express`) and `jsmap.js anchors` under `env -i` and `limit.py` → `overlay_javascript.py --entries <map>`, once per JS map whose corpus list holds the corpus → `SCAN_FILES` scan of those maps' `rules/<stem>/` plus their overlays (`  scan s:` line; growthbook under `SCAN_SECONDS_growthbook`, 3,600 s, the rest under `SCAN_SECONDS`, 1,800 s; express-map C91) → `feed.py --anchors` → per map, `recall.py --overlay` twice, `--map-only` (`map TOTAL` and `framework`) and with the overlay (`+overlay TOTAL`); on the Express map also `claimed map-alone`, `no-callback-row`, `shapes`, and on verdaccio the two C9 lines (`--c9`, below) → the floor, `--same-line` and `--next-line` → `compose.py source-sink --map-only` and `--json` (`source-sink map N`, `source-sink +overlay N`) → `compose.py source-sink --by-origin`, map alone and +overlay. The corpus lists are per map, `JS_CORPORA_javascript` (pm2 verdaccio growthbook) and `JS_CORPORA_javascript-ext-express` (verdaccio growthbook); a map with an empty list prints `<map> skipped (empty corpus list)` (express-map C26, C50, C58). Outputs in `scan-results/js-map/regress/<c>/`. `.js-deps/` is digested before and after; a change, an `error-file` or a `refused-read` fails the run. Needs `make js-tool` and `make js-deps` |
| `make js-tool` | install the tool package `tools/oracle/javascript/` (TypeScript 6.0.3 and `@types/node` 22.20.5, 24.19.1, 26.6.4 under npm aliases) from its `package-lock.json` with `npm ci --ignore-scripts`, after checking node is v26.7.0 and npm 11.19.0. Network: the npm registry |
| `make js-test` | the JS test modules (`JS_TEST_MODULES`) and the JS rows of the shared ones with `JS_REQUIRED=1`, so a missing node, engine or tool package fails instead of skipping. From js-map C142, witnesses run `JS_REQUIRED=1 make check` instead |
| `make js-deps` | `jsdeps.py check-lock`, `fetch` and `verify` for each lock in `tools/oracle/javascript/deps/`, into `.js-deps/<corpus>/`. Network: registry.npmjs.org |
| `make surface-javascript` | re-enumerate the JS/TS surface of Node 22, 24 and 26 through `build/surface_javascript.py` (`--keep` the committed surface: an id that would leave fails the build) |
| `make surface-express` | re-enumerate the Express 4.x and 5.x surface through `build/surface_express.py` (below), with the Node surface as its base; the file is replaced only on success (express-map C46) |
| `make feasibility-express` | the Express feasibility report (express-map slice 6, C66, C71): reuses the last `make regress-javascript`'s oracle TSV, files, anchors and Node records per Express corpus, and scores the committed probe map `docs/plans/express-map/evidence/probe-map.yaml` on them (below). Run the regress first |
| `make php-tool` | fetch or verify the pinned `phpstan.phar` (PHPStan 2.3.5) and its `.asc` into `.php-tool/` against `tools/oracle/php/phar.lock`'s two sha256 pins (a missing file is fetched over https through exactly one redirect, to the lock's `redirect-host`), then `launch.py check` the pinned Homebrew php 8.5.12 (`PHP_BIN`): its sha256, version and `php -n -m` list (php-map C17, C35, C70, C77). Network: github.com |
| `make surface-php` | re-enumerate the PHP surface, 7.4 and 8.0–8.6, from the phar's phpstorm-stubs through `build/surface_php.py` (below), with the committed surface as `--keep`, so a build that drops one of its ids is refused (php-map C21, C22). Needs `make php-tool` |
| `make php-test` | the PHP test modules (`PHP_TEST_MODULES`) and the shared ones it changes (`PHP_SHARED_TESTS`) with `PHP_REQUIRED=1`, so a missing php, phar or engine fails instead of skipping (php-map C100, C117) |
| `make php-measure ROWS="P46b P69"` | the measured rows that skip under `php-test` and `check` (`PHP_MEASURE unset`), run alone with `PHP_MEASURE=1 PHP_REQUIRED=1`; no `ROWS`, or a named row that does not print `... ok`, fails (php-map C113) |
| `make php-deps` | `phpdeps.py check-lock`, `fetch` (under `limit.py`, `PHP_DEPS_SECONDS`, 3,600 s) and `verify` for each corpus with a lock in `tools/oracle/php/deps/` (Cacti), into `.php-deps/<corpus>/pkgs/`. No Composer, plugin or package script runs. Network: api.github.com, codeload.github.com |
| `make regress-php` | per PHP corpus (freshrss, cacti): `corpus.py verify` → `corpus.py files` → `phpdeps.py verify` (a corpus with a lock) → the scan-dirs list (the deps tree, then `PHP_SCAN_DIRS_<corpus>`: FreshRSS's four bundled libraries, php-map C114) → `launch.py oracle`, jailed, under `ORACLE_SECONDS` (1,800 s), with the corpus's `.git` digested before and after (a change fails the corpus, C73 (3), C87) and `  oracle s:` → `overlay_php.py --entries <map>` per PHP map → ONE `SCAN_FILES` scan of `rules/php` and the overlay (`  scan s:`; cacti under `SCAN_SECONDS_cacti`, 3,600 s, php-map C137) → `feed.py` (`engine errors`, `partial parse`) → per map `recall.py --overlay`, `--map-only` (`map TOTAL`) and with the overlay (`+overlay TOTAL`); an `error-file` or `internal-error` fails the corpus → `floor.py --phpcs` → `compose.py source-sink` (the map's list printed, `source-sink map N`, `source-sink +overlay N`) → `--by-origin`, both ways. Outputs in `scan-results/php-map/regress/<c>/`. `.php-deps/` is digested before and on exit; a change fails the run (php-map C35). Needs `make php-tool` and `make php-deps` |

The first `make check` on a fresh clone downloads its Python packages from PyPI
into `.venv` (`requirements.txt`, every file hash-pinned) and needs the Opengrep
engine built per `docs/BUILD.md`, at `OPENGREP_BIN` or `../opengrep`. An engine
found only on `PATH` is used with a `note:` line on stderr naming it.

### Optional suites (`*_REQUIRED`)

Under `make check` the tests that need an outside tool skip, each with a reason
naming its variable. Each target below sets the variable, so a missing tool
fails instead of skipping. The pins are the macOS arm64 ones every measurement
was taken with (Homebrew in `/opt/homebrew`).

| variable | target | needs |
|---|---|---|
| `GO_REQUIRED` | `make go-test` | the Go toolchain, Go 1.26 (`go.mod`'s `go 1.26.0`, run with `GOTOOLCHAIN=local`; not a Homebrew pin), and the Go module proxy (`proxy.golang.org`, `sum.golang.org`) |
| `ORACLE_REQUIRED` | `make oracle-test` | `.venv-oracle` from `make oracle-venv`: mypy 2.3.1, hash-pinned from PyPI (no Homebrew pin) |
| `JAVA_REQUIRED` | `make java-test` | Homebrew openjdk 27 (`JAVA_HOME`, `/opt/homebrew/Cellar/openjdk/27/…`, checked against `JAVA_FINGERPRINT`) |
| `JS_REQUIRED` | `make js-test` | Homebrew node 26.7.0 (`/opt/homebrew/Cellar/node/26.7.0/bin`, npm 11.19.0) and `make js-tool` |
| `PHP_REQUIRED` | `make php-test` | Homebrew php 8.5.12 (`/opt/homebrew/Cellar/php/8.5.12_1/bin/php`) and `make php-tool` |

The `build/` scripts (`validate.py`, `generate.py`, `coverage.py`,
`surface_go.py`, `surface_python.py`, `surface_java.py`,
`surface_javascript.py`, `surface_express.py`, `surface_php.py`, `overlay.py`,
`overlay_javascript.py`, `overlay_php.py`) document
themselves in their headers. For Java, `generate.py` splits each role's generated fixtures
into files of at most `FIXTURE_BUDGET // rule-file lines` entries
(`build/lang/java.py`; java-map C78, C92), so that no rule-test file nears
`RULE_TEST_SECONDS`.

---

## `tools/scan.sh`

```sh
tools/scan.sh <target> [ruleset ...]
DEPTH=8 tools/scan.sh <target> <ruleset>     # override taint depth
SCAN_FILES=scan-results/pip.files tools/scan.sh corpus/pip rules/python   # listed files only
```

Scans `<target>` with each ruleset (`--config` per entry) and writes three
artifacts to `scan-results/<basename>.{json,sarif,md}`. The `.md` is a readable
report: summary, severity breakdown, by-rule table, and every finding with its
code.

**It sets the documented flag contract and you should not bypass it:**

```
--taint-interfile --taint-interfile-depth=-1 --taint-intrafile
--dataflow-traces --output-enclosing-context
```

`--output-enclosing-context` is the one that matters most — without it every
record has `"function": null` and composition is impossible. Measured: with the
flag, 230/230 caddy points anchor to a function; without it, 0.

Depth is uncapped because a cap silently under-reports. The script surfaces
`the interfile search stopped at depth N` warnings rather than leaving them in
stderr.

**`SCAN_FILES=<list>`** (the Python corpora): scans exactly the files listed,
one path per line relative to `<target>` — the same list the oracle reads
(`corpus.py files`), so both sides of recall see one scope. The script deletes
the old `scan-results/<basename>.json` first, reads the list with
`while IFS= read -r` into an array under `set -f` and quotes every path, so
names such as `a b.py`, `[x].py`, `*.py` and `-r.py` are scanned as named; an
argument list too long for the OS fails the run rather than truncating it. An
empty list is an error. It writes JSON only (no SARIF, no report) and adds
`--timeout 0`: the engine's per-rule timeout (5 s) silently drops a large rule's
points on a file (C72); a runaway rule is bounded by `limit.py`'s wall clock
instead. Measured with the pinned engine: explicitly listed files are scanned
even when the target's `.semgrepignore` names them (`tests/tools/test_scan.py`)
or they sit under `tests/`, which the default ignores skip (a one-off probe,
2026-09-24). Without `SCAN_FILES` the script is unchanged.

---

## `tools/test-rules.sh`

```sh
tools/test-rules.sh
```

Runs Opengrep's rule test harness over every rule file under `rules/`, against
each of its fixtures:

- `tests/<lang>/<base>.<ext>` — hand-written (tricky entries, engine behaviour)
- `tests/<lang>/generated/<base>/*.<ext>` — synthesized by `build/generate.py`

One harness run per fixture file (the harness pairs one config with one
target; a directory target needs a directory config).

Fixture convention:

```go
// ruleid: poi-go-sink-process-exec
exec.Command("sh", "-c", userInput)

// ok: poi-go-sink-process-exec
notExec.Command("safe")

// todoruleid: poi-go-sink-process-exec   <- a known miss, recorded; passes
f("ls")
```

`<name>.fixed.<ext>` tests autofix output where a rule declares `fix:`.

Every run passes `--timeout 0` and runs under `tools/limit.py` at
`RULE_TEST_SECONDS` (default 600); a timeout prints `FAIL … timed out`
(java-map C39, C48). The Java plan's witnesses set `RULE_TEST_SECONDS=300`.

**Exits 2 if it finds nothing to test.** This matters: the earlier version
reported `passed=0 failed=0` and exited 0 when its paths were wrong, which is a
green light on zero work.

---

## `tools/fetch-corpus.sh` and `tools/corpus.py`

```sh
tools/fetch-corpus.sh                              # = corpus.py fetch
.venv/bin/python tools/corpus.py verify pip        # exit 0 only at the pin, clean tree
.venv/bin/python tools/corpus.py files pip --refused scan-results/pip.refused.tsv
```

`fetch-corpus.sh` runs `corpus.py fetch`: it clones each entry in `corpus.yaml`
into `corpus/<name>` (https only, no submodules), checks out the pinned
40-character SHA, and verifies every corpus, present or new, is at its pin with
a clean tree. `corpus/` is gitignored; the manifest is the source of truth, so
regression numbers are reproducible on any machine. `corpus.py` is the only
reader of `corpus.yaml`. `files` prints the in-scope `.py` files (`paths:`
minus `exclude:`, from `git ls-files` at the verified pin) — the one scope the
oracle, the scan and the floor share — and writes one `#count refused-path`
line per path it refuses: a name that is not strict UTF-8, not printable or
starts with `#`; a symlink, submodule or path outside the root; a file whose
bytes differ from the pinned blob.

## `tools/limit.py`

```sh
.venv/bin/python tools/limit.py --seconds 1800 [--mem-mb 8192] -- <cmd> <args...>
```

Bounds a run: on timeout it kills the child's process group and exits 124.
`--mem-mb` is enforced on Linux only; macOS runs unbounded (C42). `make regress`
wraps `corpus.py files`, the oracle and the Python scan in it (`FILES_SECONDS`,
`ORACLE_SECONDS`, `SCAN_SECONDS`, `LIMIT_MEM_MB`).

---

## `tools/feed.py`

```sh
python3 tools/feed.py scan-results/caddy.json --root corpus/caddy > poi.jsonl
python3 tools/feed.py scan.json --root <root> --kind audit --min-severity WARNING
```

Converts an Opengrep JSON scan into **points-of-interest records**, one JSON
object per line. It reaches no verdict and asserts nothing about
exploitability — it marks a place worth looking.

### Record schema

```jsonc
{
  "id":    "string",        // Opengrep fingerprint — stable across runs, use for dedup
  "kind":  "audit|vuln|unlabelled",   // from the rule's subcategory
  "rule":  "string",        // bare rule id, path prefix stripped
  "says":  "string",        // the rule's own message
  "where": {
    "file":      "string",  // relative to --root
    "line":      0,
    "end_line":  0,
    "function":  "string|null",   // enclosing function — REQUIRES --output-enclosing-context
    "function_line": 0,           // where that function starts — part of the join key
    "scope":     "function|class|package|package-var|module|null",
    "test":      false            // Go: _test.go or testdata/; Python: see below
  },
  "code":     "string",           // the matched source, truncated to 400 chars
  "bindings": {"$VAR": "string"}, // metavariable bindings, or null
  "flow":     [                   // flattened dataflow trace, or null
    {"file": "string", "line": 0, "expr": "string"}
  ],
  "labels": {
    "role":       "source|sink|…|null",   // from rule metadata (or seed `poi:`)
    "facet":      "string|null",
    "api":        "string|null",          // the surface symbol, e.g. os/exec.Command
    "severity":   "INFO|WARNING|ERROR",
    "category":   "string|null",
    "technology": ["string"],
    "cwe":        [78],
    "owasp":      ["string"],
    "confidence": "HIGH|MEDIUM|LOW|null",
    "likelihood": "HIGH|MEDIUM|LOW|null",
    "impact":     "HIGH|MEDIUM|LOW|null"
  },
  "fix": "string|null"            // autofix replacement, if the rule declares one
}
```

Stats go to **stderr** as a single JSON object, so stdout stays clean JSONL.

### Notes on the fields

- **`id`** is Opengrep's fingerprint. It is stable across runs for the same
  match, which makes it usable as a cache key if a consumer wants to remember a
  decision about a point.
- **`where.function`** is the field that makes composition work. It is `null`
  unless the scan used `--output-enclosing-context`. `scan.sh` always does.
  A match that *is* a declaration (an entrypoint signature) has no enclosing
  context; `feed.py` names it from the rule's `$F` binding. With neither, the
  point is at package level (`var x = os.Getenv(…)`) and `scope` says so.
- **Package-level closures** (`var h = withUser(func(w, r) {...})`, a common Go
  handler style) get no enclosing context from Opengrep. For `.go` files
  `feed.py` recovers the enclosing `var` from the gofmt'd source and sets
  `scope: package-var`. Without it filebrowser's command-execution handler —
  its CVE site — dropped out of every composition query.
- **Python module level**: a match in a `.py` file with no enclosing context
  gets `scope: module`, `function: "<module>"`, `function_line: 1` — the file
  is the anchor, so module-level code still joins.
- **Python test files**: `test` is true for `test_*.py`, `*_test.py`,
  `conftest.py`, or a path with a `tests/` or `testing/` directory.
- **Java outside a method** (a field initialiser, `static {}`, an enum
  constant's argument): the engine's innermost context is a class, so the type
  is the anchor: `scope: type`, `function: "<Outer>.<Inner>.<type>"` from the
  engine's class chain (java-map C44). feed never parses Java to find it.
- **Java test files**: `test` is true for a path with a `src/test/` directory.
- **JavaScript/TypeScript anchors** (js-map C35, C47, C56): with `--anchors
  FILE`, the output of `jsmap.js anchors`, the anchor lister decides every
  `.js`/`.ts` point's function: the innermost function-like span holding it
  (declarations, methods, arrows, function expressions), named from its
  binding or `<anonymous>:<line>`, with `function_column`; a point in no span
  is `<module>` at 1:1. The engine's own anchor is only a cross-check, counted
  as `js_anchor_mismatch`, and a failure as `js_anchor_failure`. Names are
  escaped by file extension. An overlay record outside its rule's
  `overlay_file` is dropped and counted as `overlay_out_of_scope` (js-map
  C111 (7)(c)).
- **Java text a reader sees** (java-map C47): the stderr stats count
  `unicode_escape_files`, every scanned `.java` file holding a JLS `\u` escape,
  point or not, since an escape can hide a file's only sink from the engine;
  `invisible_names`, a function name with a format or control character, written
  as `\uXXXX` in the record; and `bidi_lines`. Lines are numbered by LF only, as
  the engine numbers them.
- **Refused paths**: a result whose path contains a tab, CR or LF is dropped
  and counted in the stderr stat `refused_path` (it would break every TSV and
  line-oriented join downstream). The stat appears only when non-zero.
- **The join key is `(file, function, function_line)`** — a bare name collides
  (two `ServeHTTP` methods in one file).
- **`labels.role/facet/api`** were missing until 2026-09-22: every composition
  query silently returned nothing. They are the reason records exist.
- **`flow`** flattens Opengrep's nested `dataflow_trace` (which nests `CliCall`
  frames arbitrarily deep) into an ordered hop list. Present only for taint-mode
  rules.
- **`labels.confidence`** and friends are the *rule's own* self-assessment,
  carried through as priors. They are **not** filtered on — see
  `DECISIONS.md` D4.

### Composition

Use `tools/compose.py`, below. The group-by that used to be documented here
read `.labels.role`, which `feed.py` did not emit, and returned 0.

---

## `tools/compose.py`

```sh
python3 tools/compose.py poi.jsonl source-sink            # external sources only
python3 tools/compose.py poi.jsonl source-sink --all-sources --include-tests
python3 tools/compose.py poi.jsonl sink-sanitizer --facet process-exec
python3 tools/compose.py poi.jsonl entrypoint-guard --json
```

The composition queries, joined on `(file, function, function_line)`, with the
semantics that remove the artefacts measured on caddy (D16): a point never
intersects itself (same line + same api — `os.ReadFile` is a source and a sink at
once); by default only external sources count (`http-request`, `cli-arg`, `env`,
`ipc` — not the output of the program's own request, read, query or decode);
test files are excluded.

`compose.py --map-only` drops the per-project overlay's points
(`labels.origin: overlay`) before joining, so the query runs on the map's own
points; `--json` gives each point its `origin` (`map` or `overlay`). For a JS
record the join key also holds `function_column` (js-map C44), and text output
prints `:col`. `regress-javascript` prints both counts: `source-sink map` from
`--map-only`, and `source-sink +overlay`, a superset (js-map C111 (7)(e)).

`compose.py source-sink --by-origin` (express-map C51, C66) prints, instead of
the list, how many of the query's functions come from each map: a point's
origin is the longest map stem its `rule` starts with after `poi-` (an
`overlay-` prefix dropped; `javascript-ext-express` before `javascript`), a
function whose points come from more than one map counts once as `mixed`, and a
point with no known stem is `other`. It prints `by-origin <bucket> <n>` lines
and `by-origin total <n>`, their sum, and refuses `--json`. `regress-javascript`
runs it map alone and +overlay, as `  by-origin map …` and `  by-origin +overlay …`.

---

## `tools/oracle/go` and `tools/recall.py`

```sh
go build -C tools/oracle/go -o "$PWD/scan-results/oracle" .
(cd corpus/caddy && ../../scan-results/oracle ./... > ../../scan-results/caddy.oracle.tsv)
python3 tools/recall.py maps/go.yaml scan-results/caddy.oracle.tsv poi.jsonl
```

The oracle type-checks a Go module with `go/types` and prints every stdlib use,
resolved exactly, as `symbol form file line` (`form`: call, ref, write, key,
lit, decl), plus a `#file` line per file checked. `recall.py` compares it with
the scan, per (entry, role): recall, over-match and each miss by file:line.
It counts only the form a rule is meant to match (config fields: writes and
literal keys; source fields: reads), skips `match:` overrides (they match a
deliberate subset), and ignores points in files the oracle did not type-check
(other GOOS). Needs the corpus's module deps (`go mod download`).

For a Python map (`lang: python`) the oracle is `tools/oracle/python/oracle.py`
(mypy; forms `call`, `ref`, `write`, `value`). The scored forms per kind:
`function`, `class`, `method` → `call`; `variable`, `alias` → `ref`, `call`,
plus `write` in a WRITE role (`config`, `sink`; C69); `attribute`, `property` →
`ref`, or `ref` and `write` in a WRITE role (C70). A function value (form `ref`
in Go, `value` in Python) is counted in `fnval`, not as a miss.

Oracle lines are checked: `#file`, `#call`, `#fact` and
`#count <category> <file> <line>` are known; any other line that is not four
tab fields with an integer line number, or a `#count` of an unknown category,
prints `error: <tsv>:<n>: malformed oracle line` and exits 2 with no TOTAL. The
`#count` categories are `any`, `unchecked`, `not-in-surface`, `shadowed`,
`removed-module`, `dunder`, `private-name`, `ambiguous` and `refused-path`;
when the TSV has any `#count` line, TOTAL ends with
`; counted any=N unchecked=N … refused-path=N` (Go TSVs have none, so Go TOTAL
text is unchanged). For a Python map an oracle id that is not in the map's
surface counts as `not-in-surface`; any `not-in-surface` prints the categories
to stderr and exits 3 with no TOTAL.

For a Java map (`lang: java`) the oracle is `tools/oracle/java/JavaMap.java`
(below). The scored forms (java-map C32): a class, interface, enum or record →
`call` and `ref` (a construction, an anonymous class, `T::new`); a method →
`call` and `ref` (a method reference); an annotation → `ref`; a field or enum
constant → `ref`, plus `write` in a WRITE role (`config`, `sink`). Nothing is a
function value. Ids with one member name along a JDK supertype chain form a
hierarchy group, and members of a group with the same role and facet cover each
other (C27). The TSV must hold exactly one `#jdk` line, equal to the map
surface's fingerprint (C42). Its `#count` categories are `not-in-surface`,
`refused-path`, `error-file`, `erroneous-supertype`, `module-info`,
`unicode-escape`, `excluded-module`, `unresolved`, `constant` and
`array-member`; `regress-java` fails the run on a non-zero `error-file`.

For a JavaScript map (`lang: javascript`) the oracle is
`tools/oracle/javascript/jsmap.js oracle` (below). The scored forms (js-map
C68, C79): a function or method → `call`; a class → `new`; a variable or
property → `read` and `write`; an event → `event`; on every kind `callable`
adds `call` and `constructible` adds `new`. Same-name members along a declared
supertype chain form a hierarchy group, as for Java (C34). The TSV's `#node`
and `#typings` lines must equal the surface's headers byte for byte, else exit
4 (C54). Beside TOTAL it prints `unresolved <n>` (a bare specifier no
dependency resolves, `#unresolved`, C93) and `skipped literal <n>`: a call or
`new` site whose `#literal` line covers every position of the entry's
`skip_literal` is left out for that entry, since C94 gives it no point by
design (C121, C127). `#framework` lines mark sites whose receiver type comes
from a dependency package; their misses print as `framework <missed>/<total>`
(C38, C42). Its `#count` categories are `not-in-surface`, `refused-path`,
`refused-read`, `error-file`, `semantic-file`, `event-generic`,
`unicode-escape`, `declare-module`, `declare-global`, `no-default-lib`,
`lib-reference`, `qualifier-read` and `fact-name-skipped`, none a site.

`recall.py --overlay FILE` scores records scanned with a per-project overlay.
The overlay's `# tsv-sha256:` header must be the sha256 of the oracle TSV
given, else exit 2: an overlay is scored only against the oracle run it was
built from (js-map C111 (7)(f)). JS records holding an `origin: overlay`
record without `--overlay` also exit 2 (T95e). `regress-javascript` runs it
twice, with `--map-only` (the map's own recall) and without (the +overlay
recall, which decides js-map C6 (2), C114).

---

## `tools/floor.py` (formerly `gosec_recall.py`)

```sh
python3 tools/floor.py corpus/caddy poi.jsonl --misses
python3 tools/floor.py corpus/pip poi.jsonl --marker '#\s*nosec' --ext .py --comment '#' \
    --same-line --label nosec-reviewed --files scan-results/pip.files --allow-empty
```

Coverage of the lines maintainers marked with a lint suppression — Go's
`//nolint:gosec`, Python's `# nosec` — each one a place a security linter fired
and a human reviewed. An independent recall floor that needs no oracle. The
defaults are the Go floor and print `gosec-reviewed lines covered: N/M (P%)`.

| flag | default | does |
|---|---|---|
| `--marker RE` | `nolint:.*gosec` | grep basic regex of a reviewed line |
| `--ext` | `.go` | search files ending in this; repeatable (`floor.py --ext .js --ext .ts …`, js-map C46, C69), and one `--ext X` gives only `X` |
| `--comment` | `//` | a directive line starts with this (for `--next-line`) |
| `--next-line` / `--same-line` | next-line | a standalone directive applies to the next line / a marker covers only its own line (bandit) |
| `--label` | `gosec-reviewed` | names the lines in the output |
| `--files LIST` | — | search only the listed files (relative to root, one per line) |
| `--allow-empty` | off | no marker in scope prints `<label> lines covered: 0/0 (no markers in scope)` and exits 0; without it, exit 1 |
| `--spans FILE` `--keys FILE` | — | Java's span mode (java-map C36, C45, C51): a floor site is a `@SuppressFBWarnings` declaration from the oracle's spans file that names a key listed in `tools/oracle/java/fsb-security-keys.txt` (find-sec-bugs 1.14.0's 144 security patterns). It is covered when a point starts inside the declaration's lines. It prints `fsb-reviewed lines covered` (member declarations), `fsb-reviewed types covered` (type declarations) and `fsb spans with no listed key`. No corpus text is printed |

A point covers a line when it starts there. Some gosec rules are not about API
constructs (secret-named fields, integer overflow, bounds); those misses are
expected and listed, not hidden. The Makefile calls `floor.py` directly; the
`gosec_recall.py` shim was deleted in slice 12.

The JavaScript floor (`regress-javascript`, js-map C9, C46) runs `floor.py
--ext` once per JS extension (`.js .mjs .cjs .jsx .ts .mts .cts .tsx`) with
`--allow-empty`, twice: `--same-line` and `--next-line`, labelled
`security-directive same-line` and `security-directive next-line`. Its marker
(`JS_FLOOR_MARKER`) is an ESLint disable directive naming one of
eslint-plugin-security's eight Node-built-in rules, or `nosemgrep`,
`noopengrep` or `njsscan-ignore` naming a rule; never a bare directive.

## `tools/oracle/java/JavaMap.java` and `tools/javadeps.py`

```sh
make surface-java                      # the surface, through build/surface_java.py
make java-deps                         # the locked jars, through javadeps.py
make regress-java                      # the oracle, per corpus, as below
```

One source file, run by the pinned JDK's source launcher, so no build output
can go stale (java-map C34). Each caller builds the child environment from an
allowlist (`PATH=/usr/bin:/bin`, `HOME`, `TMPDIR`, `LANG=C.UTF-8`) and passes an
empty directory as `--class-path`. JavaMap exits 3 if `JAVA_TOOL_OPTIONS`,
`JDK_JAVA_OPTIONS`, `_JAVA_OPTIONS`, `CLASSPATH` or `JDK_JAVAC_OPTIONS` is set
(C16, C41).

- **`surface --release N`** (8 ≤ N ≤ 27) lists release N's public and
  protected API from `ct.sym`, with a `#fingerprint` line. `build/surface_java.py`
  runs it for each release under `tools/limit.py` and merges the releases into
  `coverage/java-api-surface.txt`. Each item carries `added=`, `removed=`,
  `bases=`, `returns=`, `type=`, `static`/`static-mixed`, `preview=` and
  `inherited`. With `--keep`, a committed id that would leave the surface fails
  the build. The file is replaced only on success.
- **`oracle --root --files --classpath --jars --surface --spans --shapes`**
  type-checks the listed corpus files with javac at release 27, using one fixed
  option list (`--print-options` prints it). It writes the four-column contract
  `<id> <form> <file> <line>`, with `#file`, `#count` and one `#jdk` line. The
  spans file (`@SuppressFBWarnings` declarations, for the floor) and the shapes
  file (each site's shape class, ENGINE-NOTES §9b) are renamed into place only
  on success. Exit codes: 4 when the running JDK is not the surface's, 2 on a
  refused `--files` line, 1 on a refused classpath entry or any failure, with
  nothing on stdout (C17, C21, C42, C46).
- **`tools/javadeps.py`** is the only place a jar is trusted (C19).
  - `check-lock` checks a lock's syntax and hosts.
  - `fetch` downloads over https from `repo1.maven.org` or
    `repo.jenkins-ci.org` and checks the SHA-256 and the host's `.sha1`. It
    refuses a manifest `Class-Path`.
  - `verify` prints the classpath only when the directory holds exactly the
    lock's jars.
  - `digest` hashes a directory, so `regress-java` can show `.java-deps/` did
    not change.
- **The locks** (`tools/oracle/java/deps/<corpus>.lock`) are made once per
  corpus pin by `make-lock.sh`, which runs Maven only inside a disposable podman
  container of a pinned image digest (C18, C43, C49).

The cross-check against the bundled Java rules is plan evidence, not a tool:
`docs/plans/java-map/evidence/crosscheck-java.py --map maps/java.yaml --surface
coverage/java-api-surface.txt --rules ../opengrep/tests/semgrep-rules/java`
buckets each name a rule uses as unique-jdk, ambiguous, absent, constant or
member-only. It prints `in-scope names the map cannot classify: N` (java-map
C28; slice-19.md).

## `tools/oracle/javascript/jsmap.js` and `tools/jsdeps.py`

```sh
make js-tool                           # the pinned tool package, once
make surface-javascript                # the surface, through build/surface_javascript.py
make js-deps                           # the locked dependency tarballs, through jsdeps.py
make regress-javascript                # the oracle and anchors, per corpus, as above
```

One script in the tool package `tools/oracle/javascript/`, whose
`package-lock.json` pins TypeScript 6.0.3 and `@types/node` 22.20.5, 24.19.1
and 26.6.4 (js-map C16, C21, C48). Each caller runs the pinned node (v26.7.0)
by absolute path, with an environment built from an allowlist (C27, C55); every
mode takes `--tool DIR` and loads TypeScript and the typings only from under
it. The modes, each documented in the script's header:

- **`surface --node {22|24|26}`** and **`runtime`**: one Node line's API under
  the id rule, and each built-in module's runtime exports.
  `build/surface_javascript.py` merges the three lines into
  `coverage/javascript-api-surface.txt` (17,120 ids), each with
  `since=`/`removed=`, `bases=`, `returns=`, `type=`, `global=`, `aliases=`,
  `callable`/`constructible`, `static-mixed` and `inherited` (C11, C32, C72,
  C73, C77).
- **`oracle --tool --surface --root --files --deps [--paths]`** type-checks the
  listed corpus files (JavaScript with `checkJs`) against the pinned typings,
  resolving bare specifiers only against the locked dependencies (`--deps`)
  and `--paths`, never outside the jail (C23, C49). A use is a Node use when
  its declaration lies in the pinned `@types/node` or TypeScript's lib, by real
  path (C24). It writes the four-column contract `<id> <form> <file> <line>`,
  plus `#file`, `#node`, `#typings`, `#framework`, `#unresolved`, `#literal`,
  `#fact` and `#count` lines.
- **`anchors --tool --root --files`**: every function-like span of the listed
  files, for `feed.py --anchors` (C17, C47).
- **`builtins --tool --surface`**: the `globalThis` ids that are language
  built-ins (C102), for the feasibility evidence.

**`tools/jsdeps.py`** is the only installer of corpus packages; no package
manager and no package code runs (C22, C26).
- `check-lock` checks a lock's syntax: name, strict semver, the one registry
  URL the name and version give, and a sha512 integrity (C51).
- `fetch` downloads over https from registry.npmjs.org, checks the integrity,
  extracts into `DIR/node_modules/<name>/` and writes `DIR/.manifest`.
- `verify` exits 0 only when the directory holds exactly the lock's files, as
  the manifest records them (C71).
- `digest` hashes a directory, so `regress-javascript` can show `.js-deps/`
  did not change.

The locks (`tools/oracle/javascript/deps/<corpus>.lock`) were made once per
corpus pin by `make-lock.py` (`npm-resolve` for pm2, which ships no lock;
`pnpm` from verdaccio's `pnpm-lock.yaml`) and reviewed (C18, C22, C89).
verdaccio's workspace packages map to its own source through
`tools/oracle/javascript/paths/verdaccio.json` (C93).

The cross-check against the bundled JS/TS rules is plan evidence, not a tool:
`docs/plans/js-map/evidence/crosscheck-javascript.py --map maps/javascript.yaml
--surface coverage/javascript-api-surface.txt --rules
../opengrep/tests/semgrep-rules/javascript ../opengrep/tests/semgrep-rules/typescript`
prints `in-scope names the map cannot classify: N` (js-map C6 (4), C149;
slice-24.md).

## The Express map's tools (express-map, D27)

```sh
make surface-express                   # the Express surface, through build/surface_express.py
make regress-javascript                # the Express map on verdaccio and growthbook, with the C9 lines
make feasibility-express               # the slice 6 report, after a regress
```

**`build/surface_express.py`** (express-map C3, C28, C46, C53, C61 (d)) runs
`jsmap.js surface --express 4` and `--express 5` over the tool package's two
pinned Express typing sets (`@types/express` 4.17.25 with
`@types/express-serve-static-core` 4.19.9, and 5.0.6 with 5.1.3), with the Node
surface as `--base`, and merges them with the committed supplement
`coverage/express-4x-supplement.txt` (names the typings lack, each source file's
sha256 pinned in the script's `SOURCES`) into
`coverage/javascript-ext-express-api-surface.txt` (394 ids). An id of either run
is an item; one only the 4.x run has gets `removed=express5`. Rows carry
`bases=` into the Node surface, `inherited` on members Express inherits from a
Node type, and `callback=` on every route and middleware method: the argument
runs that take a handler and, per handler arity, its parameters' surface ids
(C25, C62; parsed by `build/common.py`'s `parse_callback`). node runs through
js-map C27's launcher: the script refuses `NODE_OPTIONS` and the other variables
C27 names, so `make surface-express` runs it under `env -u NODE_OPTIONS`. Any
refusal exits 3 with the old file untouched. The header documents every check.

**`jsmap.js oracle --express {4|5}`** (express-map C6, C14, C15, C24, C30, C34)
reads both surfaces (`--surface` twice). Members Express declares get Express
ids (`express.Request.body`); members Express inherits or redeclares over Node
keep their Node ids (`http.IncomingMessage.url`) and carry a `shape=` fifth
column. Every site on an Express receiver is tagged with one shape of the closed
set `inline-route typed chain module maker` (claimed, C43) or `alias wrapper
destructured untyped-receiver other` (unclaimed). The TSV holds one
`#typings express<N>` line. The major comes from `corpus.yaml`'s `express:`
field, checked against the corpus's reviewed lock by `corpus.py express NAME`
(C54), never from corpus files. The typing closure is the tool package's; a
corpus lock that holds one of `jsdeps.PINNED_CLOSURE`'s packages is refused, and
`make-lock.py` drops them (C14, C48).

**`tools/recall.py` on the Express map** (express-map C18, C19, C41, C49, C56,
C57). A JS map's recall keeps only its own surface's sites; a site of the other
JS surface is `other-map`. It prints `sites N, inherited K, other-map M, outside
0` and exits 3 unless N - K + M is the TSV's site count. On a map whose surface
holds Express ids it also prints:
- `claimed map-alone F/C (P%)` (with `--map-only`): the sites in a claimed shape,
  the second bar of C29;
- `no-callback-row N`: inline-route sites with no `callback=` row above them,
  which must be 0 (C37);
- `shapes <tag>=<n> …`, summing to N;
- with **`recall.py --c9 FILE`**, on verdaccio only: `c9 overlay F/65` (every
  point, Node or Express, overlays included) or, with `--map-only`,
  `c9 claimed-map F/C` (the rows whose site is in a claimed shape). FILE must be
  `docs/plans/express-map/evidence/c9-rows.tsv`, the 65 Express-handler
  `req`/`res` uses the Node map alone missed on verdaccio in js-map slice 25; its
  sha256 is pinned (`C9_SHA256`) and every row must be a Node site of the TSV,
  else exit 3. A row is found by a Node point of its id's hierarchy, or by an
  Express point of the inherited row whose parent it is, one point to one row,
  with equal labels (C19).

An Express point on an inherited row (`express.Request.headers`) is credited to
its Node site on the Express map's lines and the C9 lines only; the Node map's
lines never see it, so they stay byte-identical (C19, C36).

**`make feasibility-express`** (express-map C27 (5), C38, C66, C71) is the
report taken before any classification. Per Express corpus it reuses the
regress's oracle TSV, file list, anchors and Node records (each overlay must name
that TSV's sha256), generates the probe map into
`scan-results/express-map/feasibility/rules/` (never `rules/`), overlays and
scans it alone, and prints `feasibility <c> claimed-shape share`, `probe claimed
map-alone` and `+overlay`; then the two C9 lines and one `feasibility c9
remaining <id> <file>:<line> shape=<tag>` per row the overlay misses. The
slice 6 report is `docs/plans/express-map/evidence/feasibility-1.md`.

The cross-check against the bundled Express rules is plan evidence, not a tool:
`docs/plans/express-map/evidence/crosscheck-express.py --map
maps/javascript-ext-express.yaml --surface
coverage/javascript-ext-express-api-surface.txt --rules-repo
../opengrep/tests/semgrep-rules --sha f0a382de1184139c5a356eb64ccd9bdfcc8ce526`
reads the rule blobs with git at that commit, binds handler parameters by arity
(2: req, res; 3: req, res, next; 4: err, req, res, next) in a fixed file list,
and prints `in-scope names the map cannot classify: N` (express-map C7, C20,
C60; slice-11.md).

## The PHP map's tools (php-map, D28)

```sh
make php-tool                          # fetch or verify the pinned phpstan.phar, check the pinned php
make surface-php                       # the PHP surface, 7.4-8.6, through build/surface_php.py
make php-deps                          # Cacti's reviewed dependency zipballs into .php-deps/
make regress-php                       # the oracle, overlay, scan, recall, floor and source-sink, per corpus
make php-test                          # the PHP tests, PHP_REQUIRED=1
```

**`tools/oracle/php/launch.py`** is the one launcher of every PHP run (php-map
C17, C32, C66, C68, C73, C77); run it with `python3 -I`. `check --php P --phar
F [--lock L]` compares the php binary's sha256, the phar's and its `.asc`'s
sha256, php's version and its `php -n -m` list against `phar.lock` (PHPStan
2.3.5, phpstorm-stubs `f690ff36`, Homebrew php 8.5.12). No run verifies the
signature: that was done once, at pin time
(`docs/plans/php-map/evidence/signature-check.md`). Before php starts it refuses
`PHPRC`, a non-empty `PHP_INI_SCAN_DIR`, an `XDEBUG_*` variable, a relative
path, and a `vendor/`, `autoload.php`, `composer.json` or `turbo-ext/` beside
the phar or in its two parents. `stubs --out TSV` runs `stubs.php`, the stub
reader, over the phar's phpstorm-stubs; `oracle --root R --files LIST
[--scan-dirs LIST] --surface S --out TSV` runs PHPStan with the oracle's
extension (`bootstrap.php`, `src/`) on the listed files. Both run in a per-run
directory under `scan-results/php-map/run/`, `env -i` with four variables,
`open_basedir` set to the phar, the run directory and (for the oracle) the root
and scan directories, and `sendmail_path=/usr/bin/false`; the output is renamed
into place only on exit 0. Exit 2 is a refused input, 4 a table whose
`# sha256` header differs or a surface bound to another phar or stubs commit.
The header documents every check.

The oracle's five reviewed tables sit beside it: `modules.tsv` (each stub
directory to a module, or `-` for none), `constructs.tsv` (the language
constructs that are surface items, `language.<name>`: `eval`, `include`,
`include_once`, `require`, `require_once`, `echo`, `print`, `exit` and the
backtick), `streams.tsv` (the stream wrappers and transports the pinned php
lists, `stream.<url>`), `removals.tsv` (extension removals the stubs do not
mark) and `paths.tsv` (the arguments that take a stream URL, read into `path=`).
Each carries `# sha256` of its body and `# source <path> <sha256>` lines,
pinned in `build/surface_php.py`'s `SOURCES` (php-map C18, C93).

**`build/surface_php.py`** (php-map C15, C18, C21, C22, C36, C41, C43–C45,
C68, C74, C93) reads the five tables, runs `launch.py stubs`, and writes
`coverage/php-api-surface.txt` (6,016 ids): every name some declaration makes
available in 7.4 or 8.0–8.6, with `added=`/`removed=`/`deprecated`, `bases=`,
`returns=` and `type=` as surface ids, and `also=property` on a method row that
is also a property (C124). `--keep` the committed surface refuses a build that
drops an id.

**The oracle's output** is one `symbol form file line` site per use of a
surface id, `#file`, `#literal` (an include whose operand is a literal, left
out of recall by the entry's `skip_literal`, C42, C61), `#count` (parse errors
and PHPStan's own errors), and `#fact` lines for the overlay:

    #fact\treceiver\t<file>\t<$v or $v->a->b>\t<class id>[,<class id>...]
    #fact\tclass\t<file>\t<a project class's qualified name>\t<surface class id>

**`build/overlay_php.py --root DIR --surface FILE --entries MAP TSV`** (php-map
C26, C36, C89; D21) turns each fact into one rule per (file, entry, label),
`paths:`-scoped to that file: a receiver fact selects the method and property
entries of the classes it lists, matched as `$V->$M(...)` or `$V->$N` with the
name in an anchored `metavariable-regex`; a class fact selects `new $C(...)` for
a project class whose constructor a surface class declares (`new Minz_Pdo(...)`
is a site of `PDO.PDO`). An entry whose `via` is `[typed]` only gets none. The
header records the TSV's sha256, which `recall.py --overlay` checks. A malformed
fact, an id in no surface, a second fact for one name, or a path that is
absolute, unnormalised or outside `--root` exits 2 with nothing on stdout.

**`tools/phpdeps.py`** is the only installer of corpus packages (php-map C28,
C34, C35, C60, C78): `check-lock LOCK`, `fetch LOCK DIR` (GitHub zipballs,
each checked against its reviewed sha256, extracted to
`DIR/pkgs/<vendor>/<package>/`; `DIR` is replaced only when every line
succeeded), `verify LOCK DIR`, and `digest DIR [--skip NAME]` (the regress's
before/after trap, and `digest <corpus>/.git --skip objects` around the
oracle). A lock line is `<name>\t<version>\t<url>\t<sha256>`, made by hand once
per pin from the corpus's `composer.lock` and reviewed; PHPStan's own packages
are refused, since the oracle takes them from the phar only. No Composer,
plugin or package script runs. `tools/oracle/php/deps/cacti.lock` holds 62
packages; FreshRSS has no lock.

**`recall.py` on a PHP map** drops the oracle's sites in the files
`feed.is_test` flags, printed as `test-file sites <n>` beside the TOTAL, and
exits 3 when no site is left (php-map C130); include sites the oracle marks
`#literal` leave the denominator as `skipped literal <n>`.

**`floor.py --phpcs KEYS --files LIST`** is PHP's floor (php-map C20, C58): a
`phpcs:ignore` or `phpcs:disable` naming a code that a line of
`tools/oracle/php/floor-keys.txt` covers is a site, and it is covered when a
point starts on one of its lines. Bare markers, `phpcs:ignoreFile`, the legacy
`@codingStandardsIgnore*` and `NOSONAR` are counted apart. The header
documents the block rules.

The cross-check against the bundled PHP rules is plan evidence, not a tool:
`.venv/bin/python -I docs/plans/php-map/evidence/crosscheck-php.py --rules
../opengrep/tests/semgrep-rules --sha f0a382de1184139c5a356eb64ccd9bdfcc8ce526
--surface coverage/php-api-surface.txt --map maps/php.yaml` reads every
`.yaml`/`.yml` blob under `php/lang` at that commit with git (the framework
directories are out of scope) and prints the in-scope names the map cannot
classify (php-map C5 (4), C30; slice-16.md).

## `build/overlay.py` — the per-project overlay (D21)

```sh
python3 build/overlay.py --root corpus/caddy scan-results/caddy.oracle.tsv maps/*.yaml \
  > scan-results/caddy.overlay.yaml
tools/scan.sh corpus/caddy rules scan-results/caddy.overlay.yaml
```

Reads the oracle's `#fact kind scope name owners` lines and emits rules for
that target only, `paths:`-scoped to one package directory (or one file). Never
committed. `make regress` builds it for every corpus.

Oracle output, in full: `symbol form file line` sites; `#file - <file> 1` per
file type-checked; `#call` static call edges (D20); `#fact` lines (D21).

`recall.py` options: `--map-only` ignores overlay points (the map's own
recall); `--scan <scan.json>` sets apart sites in files the engine never read;
`--overlay <overlay.yaml>` checks the overlay was built from this oracle TSV
(above). `feed.py` records carry `labels.origin` (`map` or `overlay`) and drop
an overlay point a map rule already made.

For JavaScript the builder is `build/overlay_javascript.py --root DIR
--surface FILE --entries {surface|MAP} [--built-ins FILE] TSV` (js-map C111
(3)). It reads the oracle's `#fact <kind> <file> <name> <ids>` lines, which
name a receiver chain with its owner chain or a callee with its one id, per
file. It emits one rule per (file, entry), `paths:`-scoped to that file and
built from `build/lang/javascript.py`'s own member forms, with the fact names in
an anchored `metavariable-regex`. Its header records the TSV's sha256, which
`recall.py --overlay` checks. A fact name that is no identifier chain, or a file
outside `--root`, is refused with exit 2 and nothing written (TJS24–TJS30).

