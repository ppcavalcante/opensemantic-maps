<?php
// The PHP oracle's syntactic sites (php-map C41, C61, C62, C63, C81, C82, C83): the one site
// rule build/lang/php.py's forms also apply, read from a file's whole AST when PHPStan hands the
// rule the file's FileNode, before any other node of that file (measured: slice 3, so the write
// marks below are set before the scoped callbacks read them).
//
// - echo/print/<?=: a site when some operand is not a single- or double-quoted string literal
//   without interpolation (C81); InlineHTML never;
// - include, include_once, require, require_once, eval, the backtick operator and exit/die:
//   always a site; an include operand built only of literal leaves is also `#literal` (C83);
// - a superglobal or predefined variable: a read is a site; a write target is not. A target is
//   the left side of `=`, `=&` and every compound assignment, a destructuring list, or an
//   argument of `unset`, except what sits in an index `$Z[$I]` or a dynamic property name
//   `$Z->{$I}`, which is read wherever it is (C41, C82; P22).

declare(strict_types=1);

namespace PhpMapOracle;

use PhpParser\Node;
use PhpParser\Node\Expr;
use PhpParser\Node\Scalar\String_;
use PhpParser\Node\Stmt;
use PhpParser\NodeFinder;

final class Syntax
{
    public const WRITE = 'phpMapOracleWrite';
    /** on a constant fetch and a `self::` constant fetch: the text the engine reads in it when it
     * is a constant operand, else null (operands() below, C128) */
    public const CONSTANT = 'phpMapOracleConstant';
    private const INCLUDES = [Expr\Include_::TYPE_INCLUDE => 'include', Expr\Include_::TYPE_INCLUDE_ONCE => 'include_once',
        Expr\Include_::TYPE_REQUIRE => 'require', Expr\Include_::TYPE_REQUIRE_ONCE => 'require_once'];

    /** @var array<string, array{Expr, int}> the current file's top-level `const` declarations by fully
     * qualified name: the value and the declaration's end line */
    public static array $constants = [];
    /** @var array<string, int> how many top-level `const` declarations the file has per short name */
    public static array $declared = [];

    /** @param list<Node> $stmts */
    public static function file(Oracle $o, string $file, array $stmts): void
    {
        $finder = new NodeFinder();
        self::$constants = [];
        self::$declared = [];
        foreach ($stmts as $s) {
            foreach ($s instanceof Stmt\Namespace_ ? $s->stmts : [$s] as $t) {
                if ($t instanceof Stmt\Const_) {
                    foreach ($t->consts as $c) {
                        $short = $c->name->toString();
                        self::$constants[($c->namespacedName ?? $c->name)->toString()] = [$c->value, $t->getEndLine()];
                        self::$declared[$short] = (self::$declared[$short] ?? 0) + 1;
                    }
                }
            }
        }
        $all = self::marks($stmts);
        foreach ($all as $n) {
            $line = $n->getStartLine();
            if ($n instanceof Expr\Variable && is_string($n->name) && $o->isVariable($n->name)
                && !$n->getAttribute(self::WRITE)) {
                $o->site('superglobals.$' . $n->name, 'ref', $file, $line);
            } elseif ($n instanceof Stmt\Echo_ || $n instanceof Expr\Print_) {
                $operands = $n instanceof Stmt\Echo_ ? $n->exprs : [$n->expr];
                foreach ($operands as $e) {
                    if (!self::plain($e)) {
                        $o->site($n instanceof Stmt\Echo_ ? 'language.echo' : 'language.print', 'call', $file, $line);
                        break;
                    }
                }
            } elseif ($n instanceof Expr\Include_) {
                $id = 'language.' . self::INCLUDES[$n->type];
                $o->site($id, 'call', $file, $line);
                if (self::literalOperand($finder, $n->expr)) {
                    $o->literal($id, $file, $line);
                }
            } elseif ($n instanceof Expr\Eval_) {
                $o->site('language.eval', 'call', $file, $line);
            } elseif ($n instanceof Expr\ShellExec) {
                $o->site('language.backtick', 'call', $file, $line);
            } elseif ($n instanceof Expr\Exit_) {
                $o->site('language.exit', 'call', $file, $line);
            }
        }
    }

    /** mark every write target under `$stmts` (an assignment's or `unset`'s), then operands():
     * a file's statements, or (`$trait`) a trait's node, which PHPStan traverses in each using
     * class's context; @return list<Node> all nodes */
    public static function marks(array $stmts, bool $trait = false): array
    {
        $all = (new NodeFinder())->find($stmts, fn (Node $n) => true);
        foreach ($all as $n) {
            if ($n instanceof Expr\Assign || $n instanceof Expr\AssignRef || $n instanceof Expr\AssignOp) {
                self::target($n->var, true);
            } elseif ($n instanceof Stmt\Unset_) {
                foreach ($n->vars as $v) {
                    self::target($v, true);
                }
            }
        }
        self::operands($stmts, $trait);
        return $all;
    }

    // ── stream operands (C128, amending C62; php-map slice 3 fix rounds 5-7) ────────────────
    // A stream site is a direct operand only: a literal, heredoc or nowdoc, a top-level `const` of
    // this file declared on an earlier line (fileConstant), a `self::` constant of the enclosing
    // class, trait or enum holding a literal and used outside any closure or named function in it,
    // or `.` of these; and only when the url PHPStan decodes
    // is the one the engine reads in the operand's source text (source(): no escape decoded). A local variable is never one, in any shape: its use is counted stream-wider. Fix
    // rounds 2-4 followed the engine's propagation through locals, and every round found false
    // sites past it; the measured cost of dropping it is in tests/tools/fixtures/php-oracle/
    // streams-flow/.

    /** the text the engine reads in a direct operand (C128), or null when `$e` is not one */
    public static function constant(Expr $e, int $depth = 0): ?string
    {
        if ($depth > 16) {
            return null;
        }
        if ($e instanceof String_) {
            return self::source($e);
        }
        if ($e instanceof Expr\BinaryOp\Concat) {
            $left = self::constant($e->left, $depth + 1);
            $right = $left === null ? null : self::constant($e->right, $depth + 1);
            return $right === null ? null : $left . $right;
        }
        if ($e instanceof Expr\ConstFetch || $e instanceof Expr\ClassConstFetch) {
            $text = $e->getAttribute(self::CONSTANT);
            return is_string($text) ? $text : null;
        }
        return null;
    }

    /** the text the engine reads in a string literal (fix round 6): its value, but its source text
     * between the quotes (a heredoc's body) once that holds a backslash: the engine decodes no escape */
    private static function source(String_ $s): string
    {
        $raw = $s->getAttribute('rawValue');
        if (!is_string($raw) || !str_contains($raw, '\\')) {
            return $s->value;
        }
        $quoted = in_array($s->getAttribute('kind'), [String_::KIND_SINGLE_QUOTED, String_::KIND_DOUBLE_QUOTED], true);
        return $quoted ? substr($raw, 1, -1) : $raw;
    }

    /** mark each `ConstFetch` naming a top-level `const` of this file, and each `self::` fetch of a
     * constant its class, trait or enum declares, with a literal value. A trait's body is marked
     * from its own node (`$trait`), as PHPStan traverses it in each using class: there a `const`
     * fetch is not marked, in either pass, so the order of the passes does not matter */
    private static function operands(array $stmts, bool $trait): void
    {
        $finder = new NodeFinder();
        $inTrait = [];
        foreach ($finder->findInstanceOf($stmts, Stmt\Trait_::class) as $t) {
            foreach ($finder->findInstanceOf($t->stmts, Expr\ConstFetch::class) as $c) {
                $inTrait[spl_object_id($c)] = true;
            }
        }
        foreach ($finder->findInstanceOf($stmts, Expr\ConstFetch::class) as $c) {
            $c->setAttribute(self::CONSTANT, $trait || isset($inTrait[spl_object_id($c)]) ? null : self::fileConstant($c, 0));
        }
        foreach ($finder->findInstanceOf($stmts, Stmt\ClassLike::class) as $class) {   // outer first: a nested class's own
            $inClosure = [];    // the engine reads no `self::` inside a closure (fix round 7) or a named function
                                // declared in a method (round 8: no class scope), an arrow fn in either included
            $scopeless = fn (Node $n): bool => $n instanceof Expr\Closure || $n instanceof Stmt\Function_;
            foreach ($finder->find($class->stmts, $scopeless) as $f) {
                foreach ($finder->findInstanceOf($f->stmts, Expr\ClassConstFetch::class) as $c) {
                    $inClosure[spl_object_id($c)] = true;
                }
            }
            foreach ($finder->findInstanceOf($class->stmts, Expr\ClassConstFetch::class) as $c) {
                $c->setAttribute(self::CONSTANT, isset($inClosure[spl_object_id($c)]) ? null : self::selfConstant($c, $class));
            }
        }
    }

    /** the engine's text of a top-level `const` (C128, fix round 6): written unqualified, its short name
     * declared once in this file, resolving (PHPStan keeps `originalName` and `namespacedName`) to that
     * declaration's own name, which ends on an earlier line than the fetch; its value a literal, `.` of
     * literals, or such a constant */
    private static function fileConstant(Expr\ConstFetch $fetch, int $depth): ?string
    {
        $written = $fetch->name->getAttribute('originalName') ?? $fetch->name;
        if (!$written instanceof Node\Name || !$written->isUnqualified() || $depth >= 16
            || (self::$declared[$written->toString()] ?? 0) !== 1) {
            return null;
        }
        $resolved = $fetch->name instanceof Node\Name\FullyQualified ? $fetch->name : $fetch->name->getAttribute('namespacedName');
        $entry = $resolved instanceof Node\Name && $resolved->getLast() === $written->toString()
            ? (self::$constants[$resolved->toString()] ?? null) : null;
        return $entry === null || $entry[1] >= $fetch->getStartLine() ? null : self::literal($entry[0], $depth + 1);
    }

    private static function literal(Expr $e, int $depth): ?string
    {
        if ($e instanceof String_) {
            return self::source($e);
        }
        if ($e instanceof Expr\BinaryOp\Concat) {
            $left = self::literal($e->left, $depth);
            $right = $left === null ? null : self::literal($e->right, $depth);
            return $right === null ? null : $left . $right;
        }
        return $e instanceof Expr\ConstFetch ? self::fileConstant($e, $depth) : null;
    }

    /** `self::C` where `$class` (a class, trait or enum) declares C with a literal value (slice-2
     * Limits 5 G1: a chain of constants is wider) */
    private static function selfConstant(Expr\ClassConstFetch $e, Stmt\ClassLike $class): ?string
    {
        if (!$e->class instanceof Node\Name || strtolower($e->class->toString()) !== 'self' || !$e->name instanceof Node\Identifier) {
            return null;
        }
        foreach ($class->getConstants() as $group) {
            foreach ($group->consts as $c) {
                if ($c->name->toString() === $e->name->toString()) {
                    return $c->value instanceof String_ ? self::source($c->value) : null;
                }
            }
        }
        return null;
    }

    /** mark the write target `$n`: its variables, except those in an index or a dynamic property
     * name; `$spine` while `$n` is the written expression itself (a property fetch there is a write) */
    private static function target(Node $n, bool $spine): void
    {
        if ($n instanceof Expr\Variable) {
            $n->setAttribute(self::WRITE, true);
            if (!is_string($n->name)) {
                self::target($n->name, false);
            }
            return;
        }
        if ($n instanceof Expr\ArrayDimFetch) {
            self::target($n->var, $spine);
            return;                                         // the index is read
        }
        if ($n instanceof Expr\PropertyFetch || $n instanceof Expr\NullsafePropertyFetch) {
            if ($spine) {
                $n->setAttribute(self::WRITE, true);
            }
            self::target($n->var, false);
            return;                                         // a dynamic name is read
        }
        if ($n instanceof Expr\List_ || $n instanceof Expr\Array_) {
            foreach ($n->items as $item) {
                if ($item !== null) {
                    self::target($item, true);
                }
            }
            return;
        }
        if ($n instanceof Node\ArrayItem) {
            if ($n->key !== null) {
                self::target($n->key, false);
            }
            self::target($n->value, true);
            return;
        }
        foreach ($n->getSubNodeNames() as $name) {
            $sub = $n->$name;
            foreach (is_array($sub) ? $sub : [$sub] as $child) {
                if ($child instanceof Node) {
                    self::target($child, false);
                }
            }
        }
    }

    /** a single- or double-quoted string literal with no interpolation (C81) */
    private static function plain(Expr $e): bool
    {
        return $e instanceof String_
            && in_array($e->getAttribute('kind'), [String_::KIND_SINGLE_QUOTED, String_::KIND_DOUBLE_QUOTED], true);
    }

    /** C83: an include operand with no variable (`$this` and static properties included), no call
     * but `dirname` (any case, `\` optional), no static and no method call */
    private static function literalOperand(NodeFinder $finder, Expr $e): bool
    {
        return $finder->findFirst($e, function (Node $n): bool {
            if ($n instanceof Expr\Variable || $n instanceof Expr\StaticPropertyFetch || $n instanceof Expr\StaticCall
                || $n instanceof Expr\MethodCall || $n instanceof Expr\NullsafeMethodCall) {
                return true;
            }
            if ($n instanceof Expr\FuncCall) {
                return !($n->name instanceof Node\Name && strtolower($n->name->toString()) === 'dirname');
            }
            return false;
        }) === null;
    }
}
