# Probe 2: the PHP engine forms Gate 2 left open

Measured 2026-11-11 against Opengrep 1.30.0 (`../opengrep/bin/opengrep`, pin
`43622ac0b`, `--version` prints `1.30.0`), for Gate 3 of the PHP map. It
answers the probes that 02-architecture.md rows C24 (3), C41, C42 and C44 left
open before Gate 3 closes. Every rule and fixture cited is in `probe-2/<dir>/`.
`probe-2/run.sh` and `probe-2/summ.py` are probe-1's runner and summariser.
`run.sh` adds `RULE=` (a rule file other than `rule.yaml`) and `OUT=` (the
output name). `probe-2/q8/bench.sh` is the timing runner. Each probe ran from
the repository root, one engine process at a time, with probe-1's command:

    unset NODE_OPTIONS; ../opengrep/bin/opengrep scan --config <dir>/<rule> --json \
      --timeout 0 --taint-interfile --taint-interfile-depth=-1 --dataflow-traces \
      --output-enclosing-context <fixture files>

"Lines" below are the `start.line` of each result in the JSON. Where a line
holds more than one site, the `start.col` is given. Fixture lines carry a
`// Ln` comment with the line number and the expected answer (`pos`: a point,
`neg`: no point, `?`: no fixed answer). A run's `errors` are quoted where
there were any; otherwise `errors` was `[]`.

## Summary of shapes

| Question | Verdict | Shape for Gate 3 | Section |
|---|---|---|---|
| 1. `print`/`echo`/`<?=` guard | **works**: an interpolated string is non-literal, in a file the main parser reads | `print $X` (or `echo ..., $X, ...;`) + `metavariable-pattern` on `$X` with `pattern-not: '"..."'` | 1 |
| 2. superglobal writes | **works** | `$V` + name regex, with `pattern-not-inside` of `$L = $R`, `$L .= $R`, … focused on `$L`, plus `unset(...);` | 2 |
| 3. constant-path `include` | **works** as a "dynamic part" form; the literal-only form misses most of C42's set | `metavariable-pattern` on the operand: a `$`-variable, a call other than `dirname`, a static or method call | 3 |
| 4. typed-property receiver | **works** with a name comparison | `class $C { ... T $P; ... }` + `$this->$Q->m(...)` + `metavariable-comparison: str($P) == f"${$Q}"` | 4 |
| 5. dynamic callee | **no over-match**; no guard needed | `$F(...)` + `(?i)^\\?f$`, as C24 (1) | 5 |
| 6. `parent::` | **works** for direct subclasses; an indirect subclass in another file is not knowable | `class $C extends T { ... }` + `parent::$M(...)` + `(?i)` method regex, `T` and `\T` | 6 |
| 7. namespace guard | **works** without a `namespace` pattern, as a file-text regex | `pattern-not-regex` anchored on the whole file text | 7 |
| 8. case-insensitive member names | **costs 1.9×** per branch; one alternation regex costs 0.1× | `$X->$M(...)` + `metavariable-regex` | 8 |

## 1. The `print` and `echo` guard (C41) (`probe-2/q1`)

Rules (`q1/rule.yaml`): `print-mvp` is `print $X` + `metavariable-pattern` on
`$X` with `pattern-not: '"..."'`. `print-not` is `print $X` +
`pattern-not: print "..."`. `echo-mvp` is probe-1's `echo ..., $X, ...;` form.
`print-bare` is `print $X`, and `str-any` is `'"..."'` alone.

`q1/fixture.php` (inside `function f`):

| Line | Code | `print-bare` | `print-mvp` | `print-not` |
|---|---|---|---|---|
| 3 | `print $x;` | hit | hit | hit |
| 4 | `print("a$x");` | hit | hit | hit |
| 5 | `print "<td>$x</td>";` | hit | hit | hit |
| 6 | `print 'a' . $x;` | hit | hit | hit |
| 7 | `print 'lit';` | hit | — | — |
| 8 | `print "lit";` | hit | — | — |
| 9 | `print("lit");` | hit | — | — |
| 10 | `print "a{$x}b";` | hit | hit | hit |
| 11–13 | heredoc `<<<EOT` holding `$x` | hit (11) | hit | hit |
| 14–16 | nowdoc `<<<'EOT'` | hit (14) | — | — |
| 17 | `$r = print $x;` | hit | hit | hit |

`echo-mvp` on the same file hits lines 18 (`echo $x;`), 19 (`echo "a", $x;`),
20 (`echo "a$x", "b";`), 22 (`echo 'a' . $x, "b";`) and 24 (`echo "x{$y}";`).
It does not hit lines 21 (`echo "lit", 'lit2';`), 23 (`echo "lit";`) or 25
(`echo 'a', "b", 'c';`).

Templates. In `q1/tpl.php`, `echo-mvp` hits lines 2 (`<?= $x ?>`), 4
(`<?= "a$x" ?>`), 5 (`<?= 'a' . $x ?>`) and 9 (`<?= "<b>{$x}</b>" ?>`). It
does not hit line 3 (`<?= "lit" ?>`) or the inline HTML on lines 1 and 8.
`print-mvp` hits line 6 (`<?php print "<p>$x</p>"; ?>`), not line 7 (a
literal). In `q1/fn.php`, line 8 holds three short echoes inside a function
body. `echo-mvp` hits columns 4 (`<?= $x ?>`) and 29 (`<?= "c$x" ?>`), not
column 21 (`<?= "lit" ?>`). The same rules give `print` line 3 and `echo`
line 5, not the literals on lines 4 and 6.

Escapes and other operands (`q1/esc.php`):

| Line | Code | `print-mvp` |
|---|---|---|
| 3 | `print "a\n";` | — |
| 4 | `print "\$x";` | — |
| 5 | `echo "a\tb", 'c';` | — (`echo-mvp` too) |
| 6, 7, 8 | `"${x}"`, `"$x[0]"`, `"$x->p"` | hit |
| 9 | `print 'a$x';` | — |
| 10 | `print 1;` | **hit** |
| 11 | `print X_CONST;` | **hit** |

- **In a file the main parser reads, `'"..."'` in `pattern-not` or in
  `metavariable-pattern` does not treat an interpolated string as a literal.**
  Escape-only strings, nowdocs and single-quoted strings holding a `$` count
  as literals. Both guard spellings give the same lines.
- `'"..."'` alone does match the literal *fragments* of an interpolated
  string: `str-any` hits `q1/fixture.php` 4:10–4:11 (the `a` of `"a$x"`) and
  5:10–5:14. Only a whole-operand match removes a site.
- An integer and a constant are not string literals, so each is a site.
  C41's "some argument is not a plain string literal" gives the same answer,
  so the oracle has to count `print 1;` too.
- **A multi-argument short echo makes the file partially parsed, and then the
  guard is wrong.** `q1/tplmulti.php` line 5 is `<?= 'a', $x ?>`, which is valid
  PHP. The JSON error is `warn`, `PartialParsing`, ``Syntax error at line
  …tplmulti.php:5: `'a',` was unexpected``. In that file:
  - No `<?=` gives a result at all (lines 2, 4, 5 and 9 are lost).
  - `'"..."'` matches a whole interpolated string as one literal
    (`str-any` 6:13–6:24 `"<p>$x</p>"`, 10:39–10:44 `"a$x"`), so
    `print-mvp` drops `print "<p>$x</p>"` (line 6) and `print "a$x"`
    (line 10, column 33).
  - `echo $x;` inside a function is still hit (10:24).

**Adopt** for `print` `print $X` + `metavariable-pattern` on `$X` with
`pattern-not: '"..."'`, and probe-1's `echo ..., $X, ...;` form, which also
covers `<?=`. Count `PartialParsing` files apart in the rule tests: a site
in such a file can be lost or mislabelled as a literal.

## 2. Superglobal writes and reads (C41) (`probe-2/q2`, `q2b`, `q2c`, `q2u`)

`q2/fixture.php` (inside `function s`). `A` is probe-1's form, `pattern-not-inside`
of `$_SESSION[...] = $V;` and `$_SESSION = $V;`. `C` is the focus form below.

| Line | Code | bare | `A` | `C` |
|---|---|---|---|---|
| 3 | `$_SESSION['a'] = 1;` | hit | — | — |
| 4 | `$_SESSION['a'] .= 'x';` | hit | hit | — |
| 5 | `unset($_SESSION['a']);` | hit | hit | — |
| 6 | `$_SESSION = [];` | hit | — | — |
| 7 | `$_SESSION['a'] = $_SESSION['a'] + 1;` | hit | **—** | hit, column 20 (the read) |
| 8 | `$x = $_SESSION['a'];` | hit | hit | hit |
| 9 | `isset($_SESSION['a'])` | hit | hit | hit |
| 10 | `foreach ($_SESSION as $k => $w)` | hit | hit | hit |
| 11 | `$_SESSION['a']['b'] = 2;` | hit | hit | — |
| 12 | `$_SESSION[] = 3;` | hit | hit | — |
| 13 | `$_SESSION['n'] += 1;` | hit | hit | — |
| 14 | `$_SESSION['n']++;` | hit | hit | hit |
| 15 | `unset($_SESSION['a'], $_SESSION['b']);` | hit | hit | — |
| 16 | `unset($_SESSION);` | hit | hit | — |
| 17 | `g($_SESSION['a']);` | hit | hit | hit |
| 18 | `$_SESSION['b'] = $_SESSION['c'] ?? 0;` | hit | **—** | hit, column 20 |
| 19 | `[$_SESSION['p'], $y] = [1, 2];` | hit | hit | — |
| 20 | `$_SESSION['a'] ??= 'd';` | hit | hit | — |
| 21 | `$r = &$_SESSION['a'];` | hit | hit | hit |
| 22 | `return $_SESSION;` | hit | hit | hit |

Probe-1's form loses the read on the right of a write (lines 7, 18) and keeps
nested, append, compound and `unset` writes. The form that does what C41 asks
is rule `all-sg` (`q2b/rule.yaml`):

    patterns:
    - pattern: $V
    - metavariable-regex:
        metavariable: $V
        regex: ^\$(_(GET|POST|COOKIE|REQUEST|FILES|SERVER|ENV|SESSION)|GLOBALS)$
    - pattern-not-inside:
        patterns:
        - pattern-either:
          - pattern: $L = $R
          - pattern: $L = &$R
          - pattern: $L .= $R
          - pattern: $L += $R
          # … one branch per compound operator: -= *= /= %= **= |= &= ^= <<= >>= ??=
        - focus-metavariable: $L
    - pattern-not-inside: unset(...);

- On `q2/fixture.php` it gives lines 7, 8, 9, 10, 14, 17, 18, 21 and 22, the
  same as `C`.
- On `q2b/fixture.php` it gives one hit per read:
  - 10:16 (`$_POST` in `$_GET['x'] = $_POST['y']`);
  - 11:19 (`$GLOBALS['h']`);
  - 12:20 (`$_SERVER` after `$_COOKIE['c'] .=`);
  - 16:15 and 16:23 (`$_GET + $_POST` assigned to `$_REQUEST`);
  - 14 (`--$_SESSION['n']`).

  It drops lines 3–9 (each compound operator, `list()`, `= &$v`), 13 (`unset`)
  and 15 (the inner target of a chained assignment).
- The focus on `$L` keeps the read on the right. `$L = $R` also covers
  destructuring (`[...] =` and `list(...) =`), a reference assignment and a
  chained assignment's inner target. Rule `plusonly` (`=` and `+=` only)
  drops `q2b` lines 8, 9 and 15 and `q2` line 19.
- **Each compound operator needs its own branch**: `$L += $R` does not match
  `-=`, `*=`, `|=`, `<<=` or `**=` (`plusonly` keeps `q2b` lines 3–7).
- `list(..., $L, ...) = $R` and `unset(...)` without `;` are rule parse
  errors (`Invalid pattern for PHP: Stdlib.Parsing.Parse_error`).
  - `q2u`: `unset($X);` hits lines 5 and 16; `unset(...);`,
    `unset($X, ...);` and `unset(..., $X, ...);` hit 5, 15 and 16.
  - `unset($X)` is the rule parse error.
- `++`/`--` read and write. C41's write set does not name them, and the form
  above keeps them. If C41 is read to exclude them, `pattern-not-inside` of
  `$L++`, `$L--`, `++$L`, `--$L` focused on `$L` drops exactly those
  (`q2c` rule `incdec`: `q2c/fixture.php:14` and `b.php:14` gone, every other
  line kept).

**Adopt** `all-sg` (or one name per rule) with one focus branch per assignment
operator and `unset(...);`. A reference read `&$_SESSION[...]` stays a site.

## 3. Constant-path `include`/`require` (C42) (`probe-2/q3`)

Rules (`q3/rule.yaml`), each over the four keywords as `include $X`,
`include_once $X`, `require $X` and `require_once $X`:
- `litonly`: the JavaScript `skip_literal` analogue, `pattern-not: include "..."`
  for each keyword;
- `dynamic`: a point only when the operand holds a dynamic part:

      - metavariable-pattern:
          metavariable: $X
          pattern-either:
          - patterns:
            - pattern: $V
            - metavariable-regex: {metavariable: $V, regex: ^\$}
          - patterns:
            - pattern: $F(...)
            - metavariable-regex: {metavariable: $F, regex: (?i)^(?!\\?dirname$)}
          - pattern: $C::$M(...)
          - pattern: $O->$M(...)

`q3/fixture.php`, with `define('APP_ROOT', …)` and `const LIB = …` at the top
of the file, scanned alone and again with `q3/other.php`
(`define('OTHER_ROOT', …)`), same lines both times:

| Line | Operand | `litonly` | `dynamic` |
|---|---|---|---|
| 5, 17, 23 | `'a.php'`, `("b.php")`, `"plain.php"` | — | — |
| 6 | `__DIR__ . '/x.php'` | hit | — |
| 7 | `__FILE__` | hit | — |
| 8 | `dirname(__FILE__) . '/x'` | hit | — |
| 9 | `APP_ROOT . '/x.php'` (`define`, same file) | hit | — |
| 10 | `LIB . '/x.php'` (`const`, same file) | — (folded) | — |
| 11 | `OTHER_ROOT . '/x.php'` (another file) | hit | — |
| 12 | `__DIR__ . '/../' . 'y.php'` | hit | — |
| 13 | `$f` | hit | hit |
| 14 | `'x' . $_GET['p']` | hit | hit |
| 15 | `$dir . '/x.php'` | hit | hit |
| 16 | `"inc/$name.php"` | hit | hit |
| 18 | `(__DIR__ . '/c.php')` | hit | — |
| 19 | `dirname(__DIR__, 2) . '/d.php'` | hit | — |
| 20 | `self::BASE . '/e.php'` | hit | — |
| 21 | `__DIR__ . "/$name.php"` | hit | hit |
| 22 | `'lang/' . $lang . '.php'` | hit | hit |
| 24 | `sprintf('%s/x.php', __DIR__)` | hit | hit |
| 27, 29, 32 | `APP_ROOT`, `OTHER_ROOT`, `UNDEFINED_ANYWHERE . '/x.php'` | hit | — |
| 28, 31 | `LIB`, `'a' . 'b.php'` | — (folded) | — |
| 30 | `$p = 'x.php'; include $p;` | — (folded) | **hit** |
| 33–36 | `$GLOBALS[…] .`, `get_root() .`, `Cfg::path() .`, `$this->dir .` | hit | hit |
| 37, 38 | `\dirname(__FILE__) .`, `DIRNAME(__FILE__) .` | hit | — |
| 39 | `realpath(__DIR__ . '/x.php')` | hit | hit |

**Constant propagation** (`q3/def.php`, rule `def.yaml`):

| Line | Code | `file_get_contents("php://input")` |
|---|---|---|
| 4 | `file_get_contents(IN)`, `define('IN', …)` above | — |
| 5 | `file_get_contents(IN2)`, `const IN2 = …` above | hit |
| 6 | `define('IN3', …)` below the use | — |
| 8 | `file_get_contents(\IN2)` | — |
| 11 | `self::U`, class constant | hit |
| 12 | `include self::BASE . '/x.php'` with `BASE` declared below in the class | hit by `include "..."` |
| 14 | `include static::BASE . '/y.php'` | — |

- **`define()` does not propagate. Only a top-level `const` and a `self::`
  class constant do**, and `\NAME` does not. This corrects probe-1 §5: its
  line 25 held both `IN` (`define`) and `IN2` (`const`), and the hit came
  from `IN2`.
- **A constant defined in another file is unknown.** `q3/xfile.php` line 2,
  `file_get_contents(IN4)`, gives no hit even when `q3/other2.php` (`const IN4 =
  'php://input';`) is in the same scan. `OTHER_ROOT` (line 11, 29) is a point
  under `litonly` in both runs.
- `litonly` folds `const` locals and concatenations of literals, so it skips
  `include $p` (line 30). Every other C42 constant form (`__DIR__`,
  `__FILE__`, `dirname(__FILE__)`, a `define`d or unknown constant) gets a point.
- `dynamic` gives no point on any operand of C42's constant set, whether the
  constant is defined in the same file, defined elsewhere or never defined.
  It gives a point on every operand holding a variable, a call other than
  `dirname` (`sprintf`, `realpath`, `get_root`), a static or a method call.
  Two of its answers are not spelled out by C42's text:
  - `include $p` with `$p = 'x.php'` is a point, because the operand is a
    variable (`litonly` skips it by constant propagation);
  - `self::BASE . '/e.php'` is no point.

**Adopt** `dynamic` as C42's form. The oracle's `#literal` rule must use the
same leaves to agree with it: a string literal, `__DIR__`, `__FILE__`, a bare
constant name, `self::`/`static::` constants and `dirname(...)` of those,
joined by `.`. Under that rule `include $p` is a site and `realpath(…)` is
one.

## 4. Typed-property receivers (C24 (3)) (`probe-2/q4`, `q4b`, `q4c`)

**Binding the name directly fails.** `q4/first.yaml`: `class $C { ... PDO $P; ... }` with
`$this->$P->query(...)` gives 0 results. The same holds for `private PDO $P`,
for a promoted `__construct(..., PDO $P, ...)` and for `?PDO $P`. With an
unlinked `$Q` (rule `e-unlinked`), the JSON `metavars` show why: `$P` is
`$db` (with the sigil) and `$Q` is `db`. `metavariable-type` on `$P`
(`$this->$P->query`) and on the receiver `$R` (`$R->query`, `$R` = `$this->db`)
gives 0 results.

**Linking by comparison** (`q4c/rule.yaml`, 12 spellings on one fixture):

| Comparison | Lines on `q4c/fixture.php` |
|---|---|
| `str($Q) in str($P)` | 2, 3, 10, 11, 13, **18** (substring: `$this->d`, `$this->b` with `PDO $db`) |
| `"$" + str($Q) == str($P)`, `str($P) == "$" + str($Q)` | none |
| `str($P)[1:] == str($Q)`, `re.match(str($Q), str($P))` | none |
| `len(...)`, `.endswith(...)` | none |
| **`str($P) == f"${$Q}"`**, `str($P) == f"${str($Q)}"`, `f"${$Q}" == str($P)` | 2, 3, 10, 11, 13 |

The unsupported spellings fail **silently**: no result, `errors` `[]`, nothing
in stderr. The engine's evaluator (`../opengrep/src/engine/Eval_generic.ml`)
has string concatenation only for an f-string (`ConcatString`, line 270), and
`+` for numbers only (lines 418–423).

The adopted rule, `t-prop` (`q4/rule.yaml`):

    patterns:
    - pattern-either:
      - pattern-inside: |
          class $C { ... PDO $P; ... }
      - pattern-inside: |
          class $C { ... \PDO $P; ... }
      - pattern-inside: |
          class $C { ... ?PDO $P; ... }
      - pattern-inside: |
          class $C { ... ?\PDO $P; ... }
    - pattern: $this->$Q->query(...)
    - metavariable-comparison:
        comparison: str($P) == f"${$Q}"

`q4/fixture.php`:

| Line | Declaration, use | Result |
|---|---|---|
| 2 | `private PDO $db;` | `t-prop` hit |
| 3 | promoted `__construct(private PDO $db)` | `t-prop` hit (the class-body pattern takes promoted parameters) |
| 4 | `private ?PDO $db;` | `t-prop` hit |
| 5 | promoted `private ?PDO $db` | `t-prop` hit (`?PDO $P;` alone: `q4b` rule `nullable-only` hits 4, 5) |
| 6, 7, 8 | `Thing $db`; `PDO $db` with `$this->t`; untyped `$db` | — |
| 9 | `private \PDO $db;` | `t-prop` hit |
| 10 | `protected readonly PDO $db;` | `t-prop` hit |
| 11 | `private PDO $a, $b;` with `$this->b` | `t-prop` hit |
| 13, 14 | multi-line class: `$this->db` / `$this->other` | hit / — |
| 16 | `private static PDO $db;` with `self::$db->query` | `t-static` hit (`class $C { ... static PDO $P; ... }` + `self::$P->query(...)` or `static::$P->query(...)`; `$P` binds `$db` on both sides) |
| 17 | promoted `PDO $db` with `$this->t` (`Thing $t`) | — |
| 18 | `PDO $db` with `$this->d`, `$this->b` | — |
| 19 | `final class … extends Base implements I` | `t-prop` hit |
| 20 | `trait T1 { private PDO $db; … }` | only `t-trait` (`trait $C { ... PDO $P; ... }`) |
| 21 | `private PDO\|null $db;` | only `t-union` (`class $C { ... PDO\|null $P; ... }`) |
| 22 | `fn() => $this->db->query($s)` | `t-prop` hit |
| 23 | `$this->db?->query($s)` | `t-prop` hit (`->` in the pattern takes `?->`) |
| 24 | `$this->DB->query` with `PDO $db` | — (property names are case-sensitive in PHP too) |

Spellings (`q4b`, files `alias.php` in `namespace App; use PDO as Conn;` and
`fixture.php`):
- The literal branch `PDO $P` resolves an alias: it hits `alias.php` 4
  (`private Conn $c`) and 5 (`private pdo $c`).
- A `$T $P` branch with `metavariable-regex` `(?i)^\??\\?pdo(\|null)?$` on
  `$T` (rule `tvar-regex`) hits `?PDO`, `\PDO`, `pdo` and `PDO|null` in one
  branch: `alias.php` 5, 6 and `fixture.php` 2–5, 9–11, 13, 19, 21–23. It
  misses the alias (`alias.php` 4), because `$T` binds the written text
  (`Conn`, `?PDO`, `PDO|null`, `\PDO` in the JSON `metavars`).

**Adopt** two branches per type T, a literal `class $C { ... T $P; ... }`
(aliases) and `class $C { ... $T $P; ... }` with a `(?i)` regex over `?T`,
`\T`, `?\T` and `T|null`. Give each a `trait $C` twin. Use
`$this->$Q->m(...)` + `metavariable-comparison: str($P) == f"${$Q}"`, and a
`self::$P`/`static::$P` form for static properties. Not probed: `null|T`
order, a property declared in a parent class (another file), and the
namespace over-match of probe-1 §3 for the literal branch.

## 5. Dynamic callees (C41) (`probe-2/q5`)

`q5/fixture.php`, rule `fcc-regex` (`$F(...)` + `(?i)^\\?exec$`), `lit-exec`
(`exec(...)`) and `lit-qexec` (`\exec(...)`):

| Line | Code | `fcc-regex` | `exec(...)` | `\exec(...)` |
|---|---|---|---|---|
| 3 | `exec($c);` | hit (`$F` = `exec`) | hit | — |
| 4 | `\exec($c);` | hit (`\exec`) | — | hit |
| 5 | `$e = 'exec'; $e($c);` | — | — | — |
| 6 | `call_user_func('exec', $c);` | — | — | — |
| 7 | `('exec')($c);` | — | — | — |
| 8 | `'exec'($c);` | — | — | — |
| 9 | `$f = $name; $f($c);` | — | — | — |
| 10 | `call_user_func_array('exec', [$c]);` | — | — | — |
| 11 | `$g = '\exec'; $g($c);` | — | — | — |
| 12 | `EXEC($c);` | hit | hit | — |
| 15 | `const CB = 'exec'; … $h = CB; $h($c);` | — | — | — |

`metavariable-regex` reads the callee's source text (`$e`, `'exec'`), not its
propagated value, and the literal name pattern does not match a
constant-propagated variable callee. **No form over-matches; no guard is
needed.** C41's "a dynamic or string callee is never a site" holds for C24 (1)
as written.

## 6. `parent::` (C44) (`probe-2/q6`, `q6b`)

`q6/fixture.php` (one class per line), `q6/a.php` (`class A extends PDO {}`),
`q6/b.php` (`class B extends A`, `parent::query`) and `q6/ns.php`
(`namespace App; use PDO as Base;`), one scan:

| Rule | Lines |
|---|---|
| `parent-plain`: `class $C extends PDO { ... }` + `parent::query(...)` | fixture 2, 7 (arrow fn, `final`), 9 (`extends pdo`); ns 4 (`extends Base`, the alias); ns 5 (`extends PDO` with no `use`: `App\PDO`, **over-match**) |
| `parent-q`: `extends \PDO` | fixture 3 only |
| `parent-ci`: `extends PDO` + `parent::$M(...)` + `(?i)^query$` | fixture 2, 6 (`parent::QUERY`), 7, 9; ns 4, 5 |
| `parent-any-base`: `extends $B` + `(?i)^\\?pdo$` on `$B` + the method regex | fixture 2, 3, 6, 7, 9; ns 5; **not** ns 4 (the alias is lost) |
| `parent-bare`: `parent::query(...)` alone | also fixture 4 (`extends Thing`) and b.php 2 |
| `self-static`: `self::query`, `static::query`, `$this->query` in `extends PDO` | fixture 8, 10 |

Not hit by any class-context form: fixture 4 (`extends Thing`), 5
(`parent::prepare`) and `b.php` 2.

The literal `parent::query(...)` is case-sensitive (fixture 6 is missed), as
probe-1 §3 found for methods.

Indirect subclasses (`q6b`):
- `class $A extends PDO { ... } ... class $C extends $A { ... }` (as one
  `pattern-inside`, or as two) hits `q6b/fixture.php:6`, where `A2 extends
  PDO` is declared above `D4 extends A2` in the same file.
- It does not hit line 4, `D3 extends A` with `A` in `a.php`.
- `metavariable-type` with `type: PDO` on `$X` in `$X->query(...)` gives 0
  results. That includes `$this` in a direct subclass (line 2).
- **An indirect subclass across files cannot be known from the map**: a
  pattern sees one file, and `$this` gets no type. Only the oracle's facts
  (the overlay) can carry it.

**Adopt** `class $C extends T { ... }` and `class $C extends \T { ... }`, with
`parent::$M(...)` + `(?i)^m$`, and the same for `self::`/`static::` if C44
counts them. The literal `T` keeps alias resolution. An indirect subclass in
the same file needs the two-level form. In another file it is a miss that only
the overlay reaches.

## 7. A namespace guard without a `namespace` pattern (`probe-2/q7`)

Fixtures, one per case: `glob.php` (no namespace), `nsuse.php`
(`namespace App; use PDO;`), `nsnouse.php` (`namespace App;`), `nsfunc.php`
(`use PDO;`, `function exec` declared **below** the call), `nsfuncabove.php`
(declared above), `method.php` (a class with `public function exec` and a
free `exec($c)` call), `oldmethod.php` (no namespace, PHP4-style
`function exec` method), `braced.php` (`namespace App { … }` then
`namespace { … }`), `bracedglob.php` (only `namespace { … }`, probe-1's crash
case), `declare.php` (`declare(strict_types=1); namespace App;`),
`comment.php` (`namespace App;` and `use PDO;` only in comments),
`nsmulti.php` (`use Foo\Bar, PDO;`), `lcuse.php` (`use pdo;`),
`nsuseother.php` (`use Vendor\PDO;`).

Rules:
- `e1`: probe-1's `pattern-not-inside: function exec(...) { ... } ...`.
- `e2`: `e1` plus `function $OTHER(...) { ... } ... function exec(...) { ... }`.
- `e3`: `pattern-not-regex: (?ms)\A(?=.*^\s*function\s+exec\s*\().*\z`.
- `e4`: `pattern-not-regex: (?msi)\A(?=.*^\s*namespace\s+[A-Za-z_])(?=.*^\s*function\s+exec\s*\().*\z`.
- `p1`: `pattern-not-regex: (?msi)\A(?=.*^\s*namespace\s+[A-Za-z_])(?!.*^\s*use\s+(?:[^;]*,\s*)?\\?PDO\s*(?:[,;]|as\b)).*\z`.

| File:line | PHP calls | `e1` | `e2` | `e3` | `e4` |
|---|---|---|---|---|---|
| glob 2, nsuse 4, nsnouse 3, declare 4, comment 4, braced 2, braced 3, bracedglob 2, method 5 | global `exec` | hit | hit | hit | hit |
| nsfuncabove 4 | `App\exec` | — | — | — | — |
| nsfunc 4 | `App\exec` (declared below) | **hit** | — | — | — |
| method 4 (column 72) | global `exec` | **—** | **—** | hit | hit |
| oldmethod 4 | global `exec` | **—** | **—** | **—** | hit |

| File:line | PHP class | `new PDO(...)` | `p1` |
|---|---|---|---|
| glob 2, nsuse 4, nsfunc 4, nsmulti 4, lcuse 4, comment 4, bracedglob 2 | `\PDO` | hit | hit |
| nsnouse 3, declare 4, braced 2 | `App\PDO` | hit | — |
| nsuseother 4 | `Vendor\PDO` | hit | — |
| braced 3 (the global block) | `\PDO` | hit | **—** |

- **`pattern-not-regex` drops every match inside the regex's match.** A regex
  anchored `\A … \z` with lookaheads therefore acts as a file-level guard. None
  of the regex rules contains a `namespace` pattern, and `bracedglob.php`
  gives its results with `errors` `[]`.
- Probe-1's declaration guards (`e1`, `e2`) **over-drop**: a method named
  `exec` in the same class, PHP4-style or with a visibility, removes a true
  global `exec($c)` call (`method.php:4`, `oldmethod.php:4`).
- `e3` is fooled by a PHP4-style method at line start. `e4` requires a named
  namespace as well, which is sound: a global-namespace file cannot declare
  `function exec` (a redeclaration is fatal). `e4` is right on every file.
- `p1` is right on every file but one: in a file that mixes `namespace App
  { }` with a global `namespace { }` block, the global block's `new PDO` is
  dropped (`braced.php:3`). Its `(?i)` follows PHP, where `namespace`, `use`
  and class names are case-insensitive. Comments starting with `//` or `/*` do
  not trigger it.
- What the regex cannot see: a namespaced, indented `function exec(` method
  without a visibility; a `use` in a comment at line start; mixed braced
  namespaces (above).

**Adopt** `e4` per free function and `p1` per class (with the class name
`re.escape`d), as file-text `pattern-not-regex` guards. Each costs a full-file
regex per rule (section 8).

## 8. Case-insensitive member names: cost (`probe-2/q8`)

Probe-1 §9's fixture (`q8/fixture.php`, 2,000 lines, 75,884 bytes, a copy).
Three rules over the same 50 method names, of which 8 occur in the fixture:
- `lit.yaml`: 50 branches `$X->name(...)`;
- `rx.yaml`: 50 branches `$X->$M(...)` + `metavariable-regex` `(?i)^name$`;
- `alt.yaml`: one `$X->$M(...)` + one regex `(?i)^(name1|…|name50)$`.

Three runs each, alternating, by `q8/bench.sh` (`/usr/bin/time -l` and
`--time`; engine time is the sum of `time.targets[].match_times`). Load
averages, 1 minute, were 4.97 before and 5.29 after, on a shared machine.

| Rule | Results | `match_times` (s) | `run_time` (s) | wall (s) | max RSS |
|---|---|---|---|---|---|
| `lit` (50 literal) | 166 | 0.0237, 0.0236, 0.0238 | 0.061–0.063 | 0.18–0.19 | 143–144 MB |
| `rx` (50 regex) | 166 | 0.0452, 0.0461, 0.0458 | 0.085–0.088 | 0.21–0.22 | 157 MB |
| `alt` (1 alternation) | 166 | 0.0025, 0.0026, 0.0031 | 0.042–0.048 | 0.19–0.20 | 146–147 MB |

- The regex branch costs **1.9×** the literal branch (about 0.9 ms against
  0.5 ms per branch on 2,000 lines) and finds the same 166 sites. The fixture
  has no case variant.
- One alternation regex costs about **0.1×** the 50 literal branches. Which
  name matched is then only in `$M`, not in the branch.

The file-text guard of section 7 (`newrx.yaml`, `p1` for `ZipArchive`, against
`newbare.yaml`, `new ZipArchive(...)`) on the same fixture, three runs each:
- `match_times` was 0.0039, 0.0039 and 0.0051 s against 0.0015 s three times.
- That is about 2.5–3.6 ms more per rule on a 76 KB file.
- The fixture is `namespace Bench; use PDO;`, so all 13 `new ZipArchive`
  sites drop (`Bench\ZipArchive`), which is correct for PHP.

Extrapolated, not measured: about 1,000 guarded rules would add seconds per
76 KB file. It needs measuring on a corpus before every rule carries it.

**Adopt** `$X->$M(...)` + `(?i)` regex. Within one rule, prefer one
alternation over many regex branches where the generator can recover the
entry from `$M`.

## Limits of this probe

- Every finding rests on the hand-written fixture lines above, not on a
  corpus. No oracle site was compared.
- The cost figures are one fixture on a loaded machine. The regex guard's cost
  scales with file size and rule count, which was not measured.
- Not probed:
  - `null|T` union order; a typed property declared in a parent class in
    another file;
  - the literal property branch's namespace over-match;
  - `self::`/`static::` calls into a surface parent;
  - a `use function` alias combined with `e4`;
  - how `PartialParsing` files are distributed in a real corpus.
