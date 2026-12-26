# Probe 6: echo/print folding and the scoped class guard (Gate 3, red-team-3 R3-2, R3-3, R3-7)

2026-11-11, measured by the main agent with Opengrep 1.30.0 (`../opengrep/bin/opengrep`, pin `43622ac0b`), through `evidence/probe-2/run.sh` (the always-on flags plus `--timeout 0`). Rules and fixtures are in `probe-6/`. The adversarial files for section 3 were generated in the scratchpad and are not committed; the generator is the Python in section 3.

## 1. Echo/print and constant propagation (R3-3)

`probe-6/echo/`: the C63 forms (`echo ..., $X, ...;` and `print $X`, with `metavariable-pattern` `pattern-not: '"..."'`), with and without `options: {constant_propagation: false}`.

| Line | Code | C63 form | With `constant_propagation: false` |
|---|---|---|---|
| 3 | `$s = 'lit'; … echo $s;` | no point | point |
| 4 | `echo 'a' . 'b';` | no point | point |
| 6 | `const C = 'x'; … print C;` | no point | point |
| 7 | `print X_UNDEFINED;` | point | point |
| 8 | `echo "lit";` | no point | no point |
| 9 | `echo $_GET['q'];` | point | point |
| 10 | `echo "a$s";` (`$s` folded) | **no point** | point |
| 11 | `print $s;` | no point | point |
| 13 | `$t = f(); echo $t;` | point | point |

`probe-6/echo2/`: a plain heredoc and a plain nowdoc, for `print` and `echo`. With constant propagation they give no point; without it, all four give a point. `print 'x';` and `echo "y";` give no point either way.

`probe-6/echo-q1/`: probe-2's q1 fixtures (`fixture.php`, `esc.php`, `tpl.php`, `tplmulti.php`, `fn.php`), rerun with constant propagation off. Every line is the same as probe-2 §1, except `fixture.php:14`, the nowdoc, which becomes a point.

**Finding.** C63's form removes every operand that folds to a string. The oracle cannot copy the engine's folding, so recall would measure the folding. With `constant_propagation: false` the map's rule is syntactic. The only non-site is a single- or double-quoted string literal with no interpolation. Heredocs and nowdocs are sites.

## 2. The first-statement class guard, scoped per branch (R3-2)

`probe-6/p1/`: eleven files and eight rules. The guard regex is:

    (?smi)\A<\?php(?:\s++|/\*.*?\*/|//[^\n]*+|#(?!\[)[^\n]*+|declare\s*+\([^)]{0,256}\)\s*+;)*+namespace\s++[A-Za-z_\\][A-Za-z0-9_\\]{0,256}+\s*+[;{](?!.*?\bnamespace\s*+\{)(?!.*?^[ \t]*+use\s[^;]{0,4096}?\bPDO\b).*\z

| File | Content | Literal `new PDO(...)` | Rule-wide guard | Guard on the unqualified branch only |
|---|---|---|---|---|
| a-comment | global file, `/* namespace X; */` | point | point | point |
| b-nowdoc | global file, `namespace X;` in a nowdoc | point | point | point |
| c-braced | `namespace A {} namespace { new PDO($d); }` | point | point | point |
| d-ns | `namespace App;`, no `use` | point | none | **none** |
| e-fq | `namespace App;`, `new \PDO($d)` | none (`new PDO(...)` does not match `new \PDO`) | **none (dropped)** | **point** (`new \PDO` branch) |
| f-docblock | docblock naming `namespace Foo;`, `declare(strict_types=1);`, a `//` comment, then `namespace App\Db;` | point | none | **none** |
| g-use | `namespace App; use PDO;` | point | point | point |
| h-groupuse | `namespace App; use Foo\{Bar, PDO};` | point | point | point |
| i-bracedns | `namespace App { new PDO($d); }` | point | none | **none** |
| k-global | global file | point | point | point |

`j-extends.php`: `class $K extends $C {...}` with `$C` matched by `(?i)^\\?PDO$` matches both `extends PDO` and `extends \PDO`; with `(?i)^PDO$`, only `extends PDO`. A `new $C(...)` with a `metavariable-regex` also separates `PDO` from `\PDO`. The scan reported no errors.

**Finding.** R3-2 holds: the rule-wide guard drops `new \PDO` in a namespaced file. Put on the unqualified branch alone, the guard is exact on all eleven files.

## 3. Cost and size of the scoped guard (R3-7)

`probe-6/p1lin/rule.yaml` is the `branch-p1` rule alone. Each file starts with `<?php`, then `namespace App;` (unless noted), and ends with `new PDO($d);`, so the right answer is no point.

| File | Size | Wall time (scan) | Result |
|---|---|---|---|
| 2,000,000 blank lines | 2.0 MB | 1.42 s | point (guard did not fire) |
| the same, global (no namespace) | 2.0 MB | 1.40 s | point (right) |
| 50,000 `use a,` lines inside a `/* */` comment | 0.35 MB | 0.11 s | point (the bounded `use` clause reached `PDO` in `new PDO`) |
| one 1 MB string line | 1.0 MB | 0.11 s | point (guard did not fire) |
| 200,000 `/* c */` lines before `namespace App;` | 1.6 MB | 0.27 s | point (guard did not fire) |
| 1,000 / 10,000 / 100,000 / 200,000 / 400,000 blank lines | — | — | none (guard fired) |
| 700,000 and 1,000,000 blank lines | — | — | point (guard did not fire) |
| Cacti `lib/functions.php` (323,385 bytes, the largest analysed file of either corpus) with `namespace App;` prepended | 0.32 MB | 0.19 s | none (guard fired) |

Generator: `'<?php\nnamespace App;\n' + '\n'*n + 'new PDO($d);\n'`, and the analogues. FreshRSS's largest analysed file is 80,101 bytes and Cacti's is 323,385 (probe-3's file lists).

**Finding.** No run took more than 1.5 s. When the guard cannot fire (a file over roughly 0.4–0.7 MB, or `use` text within 4,096 characters of a use of the class), it keeps the point: an over-report, never a lost point. No engine error was reported.

## Limits

These are single runs. The size threshold between 400,000 and 700,000 blank lines was not narrowed further, and its cause (a PCRE limit, presumably) is not identified. Only `PDO` was probed as the class.
