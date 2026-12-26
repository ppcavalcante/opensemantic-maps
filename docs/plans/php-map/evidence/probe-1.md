# Probe 1: PHP pattern shapes on the pinned engine

Measured 2026-11-11 against Opengrep 1.30.0 (`../opengrep/bin/opengrep`, pin
`43622ac0b`, `--version` prints `1.30.0`), for the Gate 2 architecture of the
PHP map. Every rule and fixture cited is in `probe-1/<dir>/`; `probe-1/run.sh`
and `probe-1/summ.py` are the runner and the JSON summariser used. Each probe
ran, from the repository root, one engine process at a time:

    unset NODE_OPTIONS; ../opengrep/bin/opengrep scan --config <dir>/rule.yaml --json \
      --timeout 0 --taint-interfile --taint-interfile-depth=-1 --dataflow-traces \
      --output-enclosing-context <fixture files>

"Lines" below are the `start.line` of each result in the JSON. Fixture lines
carry a `// Ln` comment with the line number and what the line is. A run's
`errors` are quoted where there were any; otherwise `errors` was `[]`.

## Summary of shapes

| Map shape | Verdict | Section |
|---|---|---|
| name-only free functions | **supported**, with two spellings (`f(...)` and `\f(...)`) and a `use function` guard | 1 |
| literal superglobals | **supported** for the 8 names the engine special-cases; `$GLOBALS` and any upper-case variable need a regex form | 2 |
| typed receivers | **supported via `metavariable-type` only**; no inline typed-metavariable syntax parses | 3 |
| constructor-bound receivers | **supported**: `metavariable-type` alone types a `new` local; `pattern-inside` forms also work | 3, 4 |
| string-literal stream URLs | **supported**: literal or `metavariable-regex` on `"$S"`, with constant propagation | 5 |
| construct forms | **supported** for eval, include/require (4 kinds), backticks, echo, print, exit/die; `echo` needs a guard against inline HTML | 6 |
| anchors | **supported**: `extra.enclosing_context`; top-level code gives `[]` | 7 |

## 1. Bare function calls (`probe-1/q1`, `q1b`, `q1c`)

`q1/a.php`, rule `exec(...)` and rule `\exec(...)`:

| Line | Code | `exec(...)` | `\exec(...)` |
|---|---|---|---|
| 3 | `exec($c);` | hit | — |
| 4 | `\exec($c);` | — | hit |
| 5 | `EXEC($c);` | hit | — |
| 6 | `Exec($c, $out);` | hit | — |
| 7 | `$obj->exec($c);` | — | — |
| 8 | `Foo::exec($c);` | — | — |
| 9 | `$obj?->exec($c);` | — | — |
| 10 | `$e = 'exec'; $e($c);` | — | — |
| 11 | `$x = exec(...);` (first-class callable) | — | — |
| 12 | `call_user_func('exec', $c);` | — | — |

- The bare pattern is case-insensitive both ways: `EXEC(...)` as a pattern also
  hits `exec($c)` and `EXEC($c)` (`q1b/a.php` lines 3, 5).
- The **qualified pattern is case-sensitive** and neither spelling covers the
  other: `\EXEC($c)` (`q1b/a.php:4`) is hit by neither `exec(...)` nor
  `\exec(...)`. `$F(...)` + `metavariable-regex` `(?i)^\\?exec$` on `$F` hits
  all of lines 3, 4, 5 (`q1b` rule `fcc-regex`), so one rule folds both
  spellings and every case.
- Methods, static methods, nullsafe calls, dynamic and string callables are
  never hit: a free-function name does not match a member of the same name.

Namespaces (`q1/b.php`, `c.php`, `d.php`; `q1b/b.php`, `c.php`):

| File:line | Code | PHP calls | `exec(...)` |
|---|---|---|---|
| q1/b.php:5 | `exec($c)` under `use function Other\exec;` | `Other\exec` | **hit** (over-match) |
| q1/c.php:5 | `exec($c)` with `function exec()` declared in `namespace App2` | `App2\exec` | **hit** (over-match) |
| q1/d.php:4 | `exec($c)` in `namespace App3`, nothing declared | global `exec` (fallback) | hit |
| q1b/b.php:8 | `Other\exec($c)` (relative: `App\Other\exec`) | not `exec` | — |

- The engine resolves `use function`: pattern `Other\exec(...)` hits
  `q1b/b.php:6` (bare `exec` under `use function Other\exec;`) and also line 8,
  the relative name `Other\exec(...)`, which PHP reads as `App\Other\exec`
  (over-match by text). `Other\run(...)` hits `other_run($c)` under
  `use function Other\run as other_run;` (`q3d/ns.php:4`). A pattern starting
  with `\` (`\Other\exec(...)`) hits only that literal spelling (`q1b/b.php:9`).
- Guards that work:
  - `pattern-not-inside: use function $NS\exec; ...` drops `q1b/b.php:6` and
    keeps `q1b/c.php:5` (a file with an unrelated `use function Other\shell;`).
    `use function $F; ...` also drops it, but drops every `exec` in any file
    with any `use function`.
  - `pattern-not-inside: function exec(...) { ... } ...` drops `q1/c.php:5`
    (declared above the use). For a declaration **below** the use
    (`q1c/after.php`), it does not; `pattern-not-inside: namespace $N; ...
    function exec(...) { ... }` does (and keeps `q1c/plain.php:4`). That form
    carries the namespace-pattern crash of section 3.
  - `pattern-not-inside: namespace $N; ...` alone drops every call in a
    namespaced file, including the true global fallback (`q1b/c.php:5`): too
    strong.
- A first-class callable `exec(...)` or `strlen(...)` is not hit by the name
  pattern. `$F(...)` hits it with `$F` bound to the text `...`
  (`q8r2/fcc.php:2`, three results), so the callee name is lost. Only
  `pattern-regex` `\bstrlen\(\.\.\.\)` finds it, and it also hits the same text
  in a comment (`q8e/tree/fcc.php:2`, results at columns 17 and 33).

**Supports name-only free functions**, as two branches (`f(...)`, `\f(...)`) or
one `$F(...)` + case-insensitive regex, with the `use function $NS\f;` guard.
A same-namespace user function of the same name is an over-match unless the
guard is used. First-class callables are a known miss.

## 2. Superglobals and predefined variables (`probe-1/q2`, `q2b`)

`q2/fixture.php`, all inside `function f`:

| Line | Code | `$_GET` | `$_GET[...]` |
|---|---|---|---|
| 3 | `$a = $_GET['x'];` | hit | hit |
| 4 | `g($_GET);` | hit | — |
| 5 | `isset($_GET['x'])` | hit | hit |
| 6 | `$_GET['x'] = 1;` (write) | hit | hit |
| 7 | `$b = $_POST['y'];` | — | — |
| 10 | `$e = $_get['x'];` (another variable in PHP) | — | — |
| 12 | `$GLOBALS['_GET']['x']` | — | — |
| 13 | `foreach ($_GET as $k => $v)` | hit | — |
| 14 | `$_GET['a']['b']` | hit | hit |
| 15 | `"q={$_GET['q']}"` | hit | hit |
| 16 | `"q=$_GET[q]"` | hit | hit |

- `$_GET` in a pattern is the **literal variable, not a metavariable**. The
  engine special-cases exactly eight names: `$_SERVER`, `$_GET`, `$_POST`,
  `$_FILES`, `$_COOKIE`, `$_SESSION`, `$_REQUEST`, `$_ENV`
  (`../opengrep/src/rule/Mvar.ml` lines 29–46, whose comment says `$GLOBALS`
  was left out). `q2b` rule `session-env` hits `$_SESSION`, `$_ENV`,
  `$_FILES`, `$_REQUEST`, `$_COOKIE` (lines 7–10).
- `$_SERVER['HTTP_HOST']` hits both `'HTTP_HOST'` and `"HTTP_HOST"` keys
  (`q2` lines 8, 9).
- **`$GLOBALS` in a pattern is a metavariable**: rule `globals` hit every line
  of `q2/fixture.php` with an expression (19 lines). Any `$` + upper-case name
  is one (`AST_generic.is_metavar_name`: `[A-Z_][A-Z0-9_]*`). The literal form
  is `pattern: $V` + `metavariable-regex: {metavariable: $V, regex:
  ^\$GLOBALS$}`, which hits `q2b` lines 3 and 4 only; the same form hits
  `$HTTP_RAW_POST_DATA` (`q2b:12`) and a variable named `$DB` (`q2b:5`, not
  `$db` on line 6).
- Lower-case predefined variables are literal: `$argv` hits `q2` lines 18
  (top level), 19 and 20 (`global $argv;` in a function); `$argc` hits
  `q2b:11`; `$http_response_header` hits `q2:21`.
- A metavariable `$X` in a pattern does not collide with PHP variables: `htmlspecialchars($X)`
  hits only line 11. The collision runs the other way: a PHP variable whose
  name is upper case cannot be written literally in a pattern.
- `$_GET` matches its own write target (line 6). `pattern-not-inside:
  $_GET[...] = $V;` plus `$_GET = $V;` removes line 6 and keeps the rest
  (rule `get-not-write`).
- One rule for all superglobals: `$V` + `metavariable-regex`
  `^\$_(GET|POST|COOKIE|REQUEST|FILES|SERVER|ENV)$` hits lines 3–9, 13–16, 22.

**Supports literal superglobals** for the eight names, written bare.
`$GLOBALS` and any upper-case predefined variable need the `$V` + regex form.

## 3. Methods through typed receivers (`probe-1/q3`, `q3b`, `q3c`, `q3d`, `q3e`, `q4`)

**Inline typed metavariables do not parse in PHP.** `'($X : PDO)->query(...)'`,
`'($X : \PDO)->query(...)'` and `(PDO $X)->query(...)` each give `Rule parse
error … Invalid pattern for PHP: Stdlib.Parsing.Parse_error` (`q3/r-go.yaml`,
`q3/r-java.yaml`). Unquoted, the Go form is a YAML error first. The only typed
form is `metavariable-type`.

`q3/fixture.php`, `$X->query(...)` with `metavariable-type` on `$X`:

| Line | Code | `type: PDO` | `type: \PDO` |
|---|---|---|---|
| 3 | `function p1(PDO $db, $s) { $db->query($s); }` | hit | — |
| 4 | `p2(\PDO $db …)` | — | hit |
| 5 | `p3(?PDO $db …)` nullable | — | — |
| 6 | `p4(PDO\|null $db …)` union | — | — |
| 7 | `p5(pdo $db …)` lower case | hit | — |
| 8 | `p6(Thing $db …)` decoy | — | — |
| 9 | `p7($db …)` untyped | — | — |
| 10 | `$db = new PDO('…'); $db->query($s);` | **hit** | — |
| 11 | `$db = new \PDO('x'); …` | — | hit |
| 12 | `$db = new pdo('x'); …` | hit | — |
| 13 | `(new PDO('x'))->query($s);` | — | — |
| 14 | `$t = new Thing(); $t->query($s);` decoy | — | — |
| 18 | `$this->db->query($s)` with `private PDO $db;` | — | — |
| 23 | `$this->conn->query($s)` with promoted `private PDO $conn` | — | — |
| 27 | `$g->query()` with only a `/** @var PDO $g */` docblock | — | — |

- **A constructor-initialised local is typed by `metavariable-type` alone**
  (lines 10, 12; `q4` lines 10–11 for `ZipArchive` with and without
  parentheses). This differs from Python (§9a), where it is not.
- The type is matched by its **written spelling**, case-insensitively for the
  class name: `PDO` and `\PDO` are separate forms, and each needs its own rule
  branch.
- Imports resolve (`q3b`): with `namespace App; use PDO;`, `type: PDO` hits the
  `PDO $db` parameter and `new PDO` local (`a.php` 4, 6); `use PDO as Conn;`
  makes `Conn $db` and `new Conn(...)` hit `type: PDO` (`c.php` 4, 5).
  `type: \PDO` still hits only the literal `\PDO` (`a.php` 5, 7).
- **Namespace over-match**: in `namespace App;` with no `use PDO;`, `PDO`
  means `App\PDO` in PHP, but `type: PDO` and `new PDO(...)` still hit
  (`q3b/b.php` 3, 4). `type: App\PDO` hits nothing. A guard that keeps the
  unqualified form only outside a namespace or under `use PDO;` works
  (`q3d` rule `ns-guarded-unqualified`: hits `glob.php:2` and `nsuse.php:4`, not
  `ns.php:5`, nor `q3e/braced1.php:3` in `namespace App { … }`).
- **Engine failure with namespace patterns**: a rule that contains the
  pattern `namespace $N; ...` or `namespace $N { ... }` makes the engine fail
  on any file with an anonymous global block `namespace { … }`. The JSON error
  is `warn`, `Other syntax error … Failure: name_of_ids: empty ids`. **Every
  rule in the run then gives 0 results for that file**, a plain `exec(...)`
  rule included (`q3e/ns-guard-crash.yaml` on `q3e/braced2.php` and
  `braced3.php`: 0 results). Without that rule, the same files give
  `exec` at lines 3 and 6. `use PDO; ...` as a pattern does not trigger it.
- Method names are **case-sensitive** in `$X->query(...)` and in a static
  call: `$db->QUERY($s)` and `$db->Query($s)` miss (`q4` lines 3, 4), and
  `DateTime::CREATEFROMFORMAT(…)` misses (`q3c:7`). PHP method names are
  case-insensitive. `$X->$M(...)` + `metavariable-regex` `(?i)^query$` hits
  both (`q4` rule `method-regex-ci`).
- Not typed: nullable, union, typed properties, promoted properties, catch
  parameters, docblocks, method results (`$st = $db->prepare($q);
  $st->execute()`, `q3d/fixture.php:3`), and subtypes (`SplFileObject $f` for
  `type: SplFileInfo`, `q3d:8`, miss; `SplFileInfo $i`, `q3d:9`, hit).
- Recovery shapes, each measured:
  - typed property: `pattern-inside: class $C { ... PDO $db; ... }` +
    `$this->db->query(...)` hits `public PDO`, `protected readonly PDO` and a
    promoted `private PDO $db` (`q4` lines 19, 20, 22), not `private ?PDO`
    (line 21). The property name must be written (`$this->$P->query(...)`
    matches any property, `q3c` lines 21, 22).
  - method result: `pattern-inside: $S = $D->prepare(...); ...` +
    `metavariable-type` on `$D` + `$S->execute(...)` hits `q3d:3`. The chained
    `$D->prepare(...)->execute(...)` hits `q3d:5`.
  - catch: `pattern-inside: try { ... } catch (Exception $E) { ... }` hits
    `q3c` lines 12 and 15 (`catch (TypeError | Exception $e)`), not line 13
    (`\Exception`) nor line 14 (a `try` with `finally`), as in Java (§9b).
  - chained constructor: `(new PDO(...))->query(...)` hits `q3/fixture.php:13`.
- Static calls (`q3c`): `DateTime::createFromFormat(...)` hits `DateTime::`
  and `datetime::` (lines 4, 6), not `\DateTime::` (line 5, hit by
  `\DateTime::createFromFormat(...)`), not the decoy `DT2::` (line 8) nor
  `$c::createFromFormat` (line 9).
- Property reads: `$X->errorInfo` + `metavariable-type: PDOException` hits the
  typed parameter only (`q3c:18`); the bare `$X->errorInfo` also hits the
  untyped `$o->errorInfo` (`q3c:19`). `$e->getMessage()` with
  `type: Exception` hits a typed parameter (`q3c:17`), not a catch parameter.

**Supports typed receivers** only as `metavariable-type`, in two spellings
(`T`, `\T`), with a case-insensitive method regex. The namespace over-match has
a guard, but namespace patterns cost every point in files with a global
`namespace { }` block. **Supports constructor-bound receivers** directly through
`metavariable-type`.

## 4. Constructors (`probe-1/q4`)

| Line | Code | Rule | Result |
|---|---|---|---|
| 7 | `new ZipArchive();` | `new ZipArchive(...)` | hit |
| 8 | `new ZipArchive;` (no parentheses) | `new ZipArchive(...)` | hit |
| 9 | `new \ZipArchive();` | `new \ZipArchive(...)` | hit (only this spelling) |
| 7, 8 | as above | `new ZipArchive` | hit both; not line 9 |
| 12 | `new \SplFileObject($p);` | `new \SplFileObject(...)` | hit |
| 13 | `new SplFileObject($p, 'r');` | `new SplFileObject(...)` | hit |
| 14 | `new class extends Foo {};` | `new class extends Foo { ... }` | hit |
| 15 | `new class($p) extends Foo { … };` | `new class extends Foo { ... }` | **miss** |
| 14, 15 | as above | `new class(...) extends Foo { ... }` | hit both |
| 16 | `new class implements Bar {};` | both anonymous forms | — |
| 18 | `class Sub extends Foo {}` | `class $C extends Foo { ... }` | hit; lines 14, 15 not |

`new PDO(...)` also hits `new pdo('x')` and an aliased `new Conn(...)` under
`use PDO as Conn;` (`q3b/c.php:5`). **Supports constructor shapes** in two
spellings (`new T(...)`, `new \T(...)`). An anonymous subclass needs the
`new class(...) extends T { ... }` form.

## 5. Stream URLs as string literals (`probe-1/q5`)

`q5/fixture.php`; "const" means the engine's constant propagation:

| Line | Code | `file_get_contents("php://input")` | `$F("$S", ...)` + regex `^php://input$` | `"$S"` + regex `^phar://` |
|---|---|---|---|---|
| 3 | `file_get_contents("php://input")` | hit | hit | — |
| 4 | `file_get_contents('php://input')` | hit | hit | — |
| 5 | `fopen('php://input', 'r')` | — (`fopen('php://input', ...)` hits) | hit | — |
| 6 | `fopen("php://stdin", 'r')` | — | — | — |
| 7 | `'phar://' . $p` | — | — | hit |
| 8 | `"phar://$p/x.txt"` | — | — | hit |
| 9–11 | heredoc `<<<EOT php://input EOT` | hit (line 9) | hit | — |
| 12–14 | nowdoc `<<<'EOT' phar://… EOT` | — | — | hit (12, 13) |
| 16 | `$u = 'php://input'; file_get_contents($u)` | **hit** (const) | hit | — |
| 17 | `'phar://' . $p . '/a'` | — | — | hit |
| 18 | `'PHP://INPUT'` | — | — | — |
| 20 | `"phar://{$p}"` | — | — | hit |
| 21 | `sprintf('phar://%s', $p)` | — | — | hit (format string) |
| 25 | `file_get_contents(IN)`, `IN2` (`define`, `const`) | **hit** (const) | hit | — |
| 26 | `file_get_contents(self::U)` (class const) | **hit** (const) | hit | — |

- Quote style does not matter: `"php://input"` and `'php://input'` patterns
  give the same lines (3, 4, 9, 16, 25, 26).
- **Constant propagation resolves** a local, a `define`d constant, a
  top-level `const` and a class constant (lines 16, 25, 26), for both the
  literal and the regex form.
- `metavariable-regex` on `"$S"` sees the string's content without quotes.
  `$S` + regex `^["']php://input["']$` sees the literal's source text and
  hits literals only (lines 3, 4, 5, 15, 23, 24, 26), the assignments and
  definitions, not the propagated uses.
- `"'phar://' . $X"` hits lines 7 and 17 (the left operand of a longer
  concatenation too), not the interpolated line 8.
  `$F(<... "$S" ...>, ...)` + `^phar://` hits lines 7, 8, 12, 17, 20 and 21.
- The scheme is compared case-sensitively: `'PHP://INPUT'` (line 18) is hit by
  no form; PHP accepts it. A `(?i)` regex would cover it (not run).

**Supports string-literal stream URLs**: a literal argument for an exact URL
and `"$S"` + `metavariable-regex` for a scheme prefix, both through constant
propagation. A string inside an argument is reached by `<... "$S" ...>`.

## 6. Language constructs (`probe-1/q6`, `q6b`)

`q6/fixture.php` (inside `function c`) and `q6/tpl.php` (a template):

| Construct | Pattern | Lines hit | Not hit |
|---|---|---|---|
| `eval($x)` (3) | `eval(...)` | 3 | |
| `include $f;` (4), `include($f);` (5), `$r = include $f;` (9) | `include $X`, `include $X;` or `include(...)` | 4, 5, 9 (each form) | 6–8 |
| `require_once __DIR__ . '/x.php';` (6) | `require_once $X` | 6 | |
| `require 'y.php';` (7) | `require $X` | 7 | |
| `include_once($f);` (8) | `include_once $X` | 8 | |
| `` `ls $d` `` (10) | `` `...` `` | 10 | `` `$X` `` hits nothing |
| `shell_exec("ls $d")` (11) | `shell_exec(...)` | 11 | |
| `echo $x;` (12), `echo($x);` (16) | `echo $X;` | 12, 16 | 13 |
| `echo $a, $b;` (13) | `echo ...;` | 12, 13, 16 | |
| `print $x;` (14), `print($x);` (15) | `print $X` or `print(...)` | 14, 15 | |
| `exit($x)`, `die('m')`, `exit;`, `die;`, `exit();` (17–21) | `exit(...)` or `die(...)` | 17–21 | |
| | `exit;` | 19, 20, 21 | |
| `q6b`: `exit($x)` (7), `die('m')` (8), `exit;` (9) | `exit` with one argument, `$X` | 7, 8 | 9 |

- `echo(...)` is a rule parse error (`Invalid pattern for PHP:
  Stdlib.Parsing.Parse_error`).
- `exit` and `die` are one construct to the engine: either keyword's
  pattern hits both.
- **Inline HTML is an `echo` of a string.** `echo $X;` hits `tpl.php` line 1
  (`<html><body>`), each `<?= … ?>`, each `<?php echo …; ?>`, and the HTML
  between tags (9 results on 4 lines). The form that keeps the expression
  echoes and drops literals and inline HTML is:

      patterns:
      - pattern: echo ..., $X, ...;
      - metavariable-pattern:
          metavariable: $X
          patterns:
          - pattern-not: '"..."'

  It hits `q6b/fixture.php` lines 3 (`echo $a, $b;`) and 5 (`echo "a", $b;`),
  not 4 (`echo "lit";`), and `tpl.php` lines 2, 3, 4 only.
  `pattern-not: echo ..., "...", ...;` drops line 5 as well, and
  `focus-metavariable` followed by `pattern-not: '"..."'` drops nothing.
- Template code has no function: `enclosing_context` is `[]` for every
  `tpl.php` result.

**Supports construct forms** for all of them, with the `echo` form above.
`exit`/`die` cannot be told apart.

## 7. Anchors (`probe-1/q7`)

`q7/fixture.php` (in `namespace App\Svc;`), rule `exec(...)`, all 12 lines hit.
The JSON field is `extra.enclosing_context`, a list of `{kind, name, start,
end}`, innermost first:

| Line | Code | `enclosing_context` (kind name) |
|---|---|---|
| 3 | top-level `exec('top');` | `[]` |
| 4 | `function fn1` | `[function fn1]` |
| 6 | method `m` of `class K` | `[function m, class K]` |
| 8 | closure `function () use ($c) {…}` in static method `s` | `[function s, class K]` |
| 9 | arrow `fn($x) => exec($x)` in `s` | `[function s, class K]` |
| 13 | top-level closure | `[]` |
| 14 | top-level arrow function | `[]` |
| 16 | trait method | `[function t, class T]` |
| 17 | enum method | `[function e, class E]` |
| 18 | method of `new class { … }` | `[function an]` (no class level) |
| 19 | `function inner` declared in `function outer` | `[function inner, function outer]` |
| 20 | top-level `if` block | `[]` |
| q8r/h1.php:4 | property hook `set(string $v) { … }` | `[function set, class U]` |
| q8r2/r1b.php:3 | method in `final readonly class P` (PartialParsing) | `[function m, class P]` |

- The namespace is never a level. A class constant initialiser gives
  `[class K]` (`q5:26`).
- Closures and arrow functions are not levels: they anchor to the enclosing
  named function, or to `[]` at top level, as in Python (§9a).
- Top-level script code, templates and top-level closures have `[]` (Python's
  is `null`). `feed.py` needs a file-scope anchor for them.

**Supports anchors** for functions, methods (class, trait, enum), hooks and
nested functions. Anonymous-class methods lose their class, and top-level code
needs a file anchor.

## 8. Rule ids and parsing (`probe-1/q8`, `q8s`, `q8r`, `q8r2`, `q8e`)

**Rule ids.** Each id alone, rule `exec(...)` on `q8/fixture.php`:

| id | Result |
|---|---|
| `poi-php-sink-PDO::query` | rc 7, `Invalid YAML … Expected a valid rule ID at id` |
| `poi-php-source-$_GET` | rc 7, same error |
| `poi-php-ns-Foo\Bar` | rc 7, same error |
| `poi-php-x:y` | rc 7, same error |
| `poi-php-source-_GET.PDO-query` | accepted, 1 result |

The engine accepts `^[a-zA-Z0-9._-]*$` only (`../opengrep/src/rule/Rule_ID.ml`
line 47). One bad id refuses the whole rule file. PHP ids such as
`PDO::query`, `$_GET` and `Foo\Bar` need an escape in the rule id.

**PHP 8.x syntax**, each file with `exec($c)` lines after the construct:

| File | Construct | Result |
|---|---|---|
| `q8s/attr.php` | `#[Attribute]`, `#[A, Route("/x", methods: ["GET"])]` | parsed, line 5 hit |
| `q8s/enum.php` | backed `enum` with `case`, `const`, a method | parsed, lines 5, 7 hit |
| `q8s/match.php` | `match` with an arm calling `exec` | parsed, lines 3, 4 hit |
| `q8s/named.php` | named arguments `exec(command: $c)` | parsed, line 2 hit |
| `q8s/nullsafe.php` | `$o?->a?->b()` | parsed, line 2 hit |
| `q8s/fcc.php` | `strlen(...)` | parsed, line 2 hit (`strlen(...)` pattern: no hit, section 1) |
| `q8s/hooks.php`, `q8r/h1.php` | 8.4 property hooks `set(…) {…}`, `get =>`, `private(set)` | parsed, no error; calls inside a hook hit (`h1.php:4`, `strtolower` and `exec`) |
| `q8s/misc84.php` | 8.4 `new Foo()->bar()` | parsed, line 3 hit |
| `q8s/neverdnf.php` | `never`, DNF type `(A&B)\|null`, `static` | parsed, line 4 hit |
| `q8r/r2.php`, `r3.php`, `r4.php`, `r6.php` | `public readonly int $i;`, `readonly Foo`, promoted `public readonly string` | parsed, no error |
| `q8r/r5.php` | `readonly class P` (8.2) | parsed, no error |
| `q8r/r1.php`, `q8r2/r1b.php`, `q8r2/r1c.php` | `final readonly class`, `abstract readonly class` | **`PartialParsing`** warn, "`readonly` was unexpected" at the `readonly` token; calls inside the class still hit with `[function m, class P]` |
| `q8s/readonly.php` (r1 + r2 + r4 together) | as above | `PartialParsing` with three ranges (lines 2 and 3); line 4 hit |
| `q8s/inlinehtml.php` | `<html>`, `<?php … ?>` blocks, a function body split by `?>…<?php` | parsed, lines 4, 5 hit |

**File extensions** (`q8e/tree`, one `exec("x")` file per extension, scanned as
a directory): `.php`, `.phtml`, `.tpl` and an extension-less file with a
`#!/usr/bin/env php` shebang are scanned. `.inc`, `.php3`, `.php4`, `.php5`,
`.php7`, `.php8`, `.phps`, `.module`, `.ctp`, `.install`, `.theme` and `.hh`
(Hack) are not, and the JSON names no skipped path. This matches the engine's
language table (`../opengrep/interfaces/semgrep_interfaces/lang.json`: php
exts `.php`, `.tpl`, `.phtml`; shebang `php`). Passed as explicit targets,
`a.inc`, `a.php5` and `a.module` are also not scanned: `paths.scanned` is `[]`,
`Ran 2 rules on 0 files`, rc 0. With `--scan-unknown-extensions`, the three are
scanned and hit (same rule and files, with the flag added). A project's `.inc` files therefore need
an explicit file list and that flag. Note also that `.tpl` (often Smarty, not
PHP) is parsed as PHP.

## 9. Cost (`probe-1/q9`)

`q9/fixture.php`: 2,000 lines, 75,884 bytes, 166 generated classes, each with
a typed parameter, a function call, a `new`, an arrow function and a
`$_GET` loop. `q9/rule.yaml`: one rule, 50 `pattern-either` branches (30 bare
function calls, 10 `new T(...)`, 10 `$X->m(...)` + `metavariable-type`).
`q9/one.yaml`: `exec(...)` alone. Three runs each, alternating, with
`/usr/bin/time -l` and `--time`; `uptime` load averages before and after were
6.39–6.92 (1 min) on a shared machine.

| Rule | Results | wall (s) | max RSS | engine `match_times` | `parse_time` |
|---|---|---|---|---|---|
| 1 branch | 7 | 0.10, 0.10, 0.10 | 130 MB | 0.0017 s | 0.035–0.041 s |
| 50 branches | 499 | 0.33, 0.33, 0.33 | 155 MB | 0.0246 s | 0.035–0.041 s |

The 50-branch match costs about 0.5 ms per branch on 2,000 lines. A first,
unrepeated run with `time -p` read 0.84 s and 1.81 s (cold start). This is a
rough figure only: Python's and JavaScript's per-rule costs grew with real
corpora (ENGINE-NOTES §9a, Known limits JavaScript (j)).

## Limits of this probe

- Each finding rests on the hand-written fixture lines above, not on a
  corpus. No oracle site was compared.
- Every fixture is a single file. Cross-file typing (a property or function
  declared in another file) was not probed; ENGINE-NOTES §9 and §9b found it
  absent for Go and Java.
- `(?i)` on a stream-scheme regex, Hack files and the `--scan-unknown-extensions`
  cost were not measured.
