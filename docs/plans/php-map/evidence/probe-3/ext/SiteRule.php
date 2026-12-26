<?php

declare(strict_types=1);

namespace ProbeOracle;

use PhpParser\Node;
use PhpParser\Node\Expr;
use PhpParser\Node\Stmt;
use PHPStan\Analyser\Scope;
use PHPStan\DependencyInjection\Container;
use PHPStan\Reflection\ReflectionProvider;
use PHPStan\Rules\Rule;

/**
 * Probe 3 (php-map): a minimal oracle rule. It reports nothing to PHPStan
 * (returns []); every observation is one line in <TMPDIR>/probe-sites.tsv,
 * written by Out::line, which refuses tab, CR, LF and control characters.
 *
 * Line kinds:
 *   call   <form> <file> <line> <written> <resolved> <builtin> <declaring> <map-file> <located> <args>
 *   var    <file> <line> <name> <inAssign> <undefinedAllowed>
 *   dim    <file> <line> <name> <inAssign>
 *   write  <file> <line> <nodeClass> <rootName>
 *   construct <file> <line> <nodeClass> <constant-string-of-operand>
 *   unres  <form> <file> <line> <written> <why>
 *
 * @implements Rule<Node>
 */
final class SiteRule implements Rule
{
    private const VARS = ['GLOBALS', '_SERVER', '_GET', '_POST', '_FILES', '_COOKIE', '_SESSION', '_REQUEST', '_ENV',
        'argc', 'argv', 'http_response_header', 'php_errormsg'];

    private ReflectionProvider $rp;
    private Container $container;
    /** @var array{0: array<string,string>, 1: array<string,string>}|null */
    private ?array $map = null;

    public function __construct(ReflectionProvider $rp, Container $container)
    {
        $this->rp = $rp;
        $this->container = $container;
    }

    public function getNodeType(): string
    {
        return Node::class;
    }

    public function processNode(Node $node, Scope $scope): array
    {
        $f = $scope->getFile();
        $l = (string) $node->getStartLine();
        try {
            if ($node instanceof Expr\FuncCall) {
                $this->func($node, $scope, $f, $l);
            } elseif ($node instanceof Expr\MethodCall || $node instanceof Expr\NullsafeMethodCall) {
                $this->method($node, $scope, $f, $l);
            } elseif ($node instanceof Expr\StaticCall) {
                $this->staticCall($node, $scope, $f, $l);
            } elseif ($node instanceof Expr\New_) {
                $this->newCall($node, $scope, $f, $l);
            } elseif ($node instanceof Expr\Variable && is_string($node->name) && in_array($node->name, self::VARS, true)) {
                Out::line(['var', $f, $l, '$' . $node->name, self::b($scope->isInExpressionAssign($node)), self::b($scope->isUndefinedExpressionAllowed($node))]);
            } elseif ($node instanceof Expr\ArrayDimFetch && self::root($node) !== null && in_array(substr((string) self::root($node), 1), self::VARS, true)) {
                Out::line(['dim', $f, $l, (string) self::root($node), self::b($scope->isInExpressionAssign($node))]);
            } elseif ($node instanceof Expr\Assign || $node instanceof Expr\AssignOp || $node instanceof Expr\AssignRef) {
                Out::line(['write', $f, $l, self::short($node), (string) self::root($node->var)]);
            } elseif ($node instanceof Stmt\Unset_) {
                foreach ($node->vars as $v) {
                    Out::line(['write', $f, $l, 'Unset_', (string) self::root($v)]);
                }
            } elseif ($node instanceof Stmt\Echo_) {
                foreach ($node->exprs as $e) {
                    Out::line(['construct', $f, $l, 'Echo_', self::consts($scope, $e)]);
                }
            } elseif ($node instanceof Expr\Print_ || $node instanceof Expr\Eval_ || $node instanceof Expr\Exit_) {
                Out::line(['construct', $f, $l, self::short($node), $node->expr === null ? '-' : self::consts($scope, $node->expr)]);
            } elseif ($node instanceof Expr\Include_) {
                Out::line(['construct', $f, $l, 'Include_/' . $node->type, self::consts($scope, $node->expr)]);
            } elseif ($node instanceof Expr\ShellExec) {
                Out::line(['construct', $f, $l, 'ShellExec', '-']);
            } elseif ($node instanceof Stmt\InlineHTML) {
                Out::line(['construct', $f, $l, 'InlineHTML', '-']);
            }
        } catch (\Throwable $t) {
            Out::line(['unres', 'exception', $f, $l, self::short($node), get_class($t) . ': ' . $t->getMessage()]);
        }
        return [];
    }

    private function func(Expr\FuncCall $node, Scope $scope, string $f, string $l): void
    {
        if (!$node->name instanceof Node\Name) {
            Out::line(['unres', 'func', $f, $l, 'dynamic', 'non-Name callee']);
            return;
        }
        $written = $node->name->toCodeString();
        if (!$this->rp->hasFunction($node->name, $scope)) {
            Out::line(['unres', 'func', $f, $l, $written, 'hasFunction=no']);
            return;
        }
        $fn = $this->rp->getFunction($node->name, $scope);
        $file = method_exists($fn, 'getFileName') ? (string) $fn->getFileName() : '(no getFileName)';
        Out::line(['call', 'func', $f, $l, $written, $fn->getName(), self::b($fn->isBuiltin()), '-',
            $this->mapFile('f', $fn->getName()), get_class($fn) . ' file=' . $file . ' ' . $this->brFunction($fn->getName()),
            $this->args($scope, $node->getArgs())]);
    }

    private function method(Expr $node, Scope $scope, string $f, string $l): void
    {
        /** @var Expr\MethodCall|Expr\NullsafeMethodCall $node */
        if (!$node->name instanceof Node\Identifier) {
            Out::line(['unres', 'method', $f, $l, 'dynamic', 'non-Identifier name']);
            return;
        }
        $type = $scope->getType($node->var);
        $name = $node->name->toString();
        $recv = implode('|', $type->getObjectClassNames());
        if (!$type->hasMethod($name)->yes()) {
            Out::line(['unres', 'method', $f, $l, '(' . $recv . ')->' . $name, 'hasMethod=' . $type->hasMethod($name)->describe()]);
            return;
        }
        $m = $type->getMethod($name, $scope);
        $dc = $m->getDeclaringClass();
        Out::line(['call', 'method', $f, $l, '(' . $recv . ')->' . $name, $dc->getName() . '::' . $m->getName(), self::b($dc->isBuiltin()),
            $dc->getName(), $this->mapFile('c', $dc->getName()), $this->brClass($dc), $this->args($scope, $node->getArgs())]);
    }

    private function staticCall(Expr\StaticCall $node, Scope $scope, string $f, string $l): void
    {
        if (!$node->class instanceof Node\Name || !$node->name instanceof Node\Identifier) {
            Out::line(['unres', 'static', $f, $l, 'dynamic', 'non-Name class or name']);
            return;
        }
        $cls = $scope->resolveName($node->class);
        $name = $node->name->toString();
        $written = $node->class->toString() . '::' . $name;
        if (!$this->rp->hasClass($cls)) {
            Out::line(['unres', 'static', $f, $l, $written, 'hasClass(' . $cls . ')=no']);
            return;
        }
        $c = $this->rp->getClass($cls);
        if (!$c->hasMethod($name)) {
            Out::line(['unres', 'static', $f, $l, $written, 'hasMethod=no on ' . $c->getName()]);
            return;
        }
        $m = $c->getMethod($name, $scope);
        $dc = $m->getDeclaringClass();
        Out::line(['call', 'static', $f, $l, $written . ' [' . $c->getName() . ']', $dc->getName() . '::' . $m->getName(), self::b($dc->isBuiltin()),
            $dc->getName(), $this->mapFile('c', $dc->getName()), $this->brClass($dc), $this->args($scope, $node->getArgs())]);
    }

    private function newCall(Expr\New_ $node, Scope $scope, string $f, string $l): void
    {
        if (!$node->class instanceof Node\Name) {
            Out::line(['unres', 'new', $f, $l, 'dynamic-or-anonymous', '-']);
            return;
        }
        $cls = $scope->resolveName($node->class);
        if (!$this->rp->hasClass($cls)) {
            Out::line(['unres', 'new', $f, $l, $node->class->toString(), 'hasClass(' . $cls . ')=no']);
            return;
        }
        $c = $this->rp->getClass($cls);
        $decl = $c->hasConstructor() ? $c->getConstructor()->getDeclaringClass()->getName() . '::__construct' : '(no constructor)';
        Out::line(['call', 'new', $f, $l, $node->class->toString(), $c->getName(), self::b($c->isBuiltin()), $decl,
            $this->mapFile('c', $c->getName()), $this->brClass($c), $this->args($scope, $node->getArgs())]);
    }

    /** @param list<Node\Arg> $args */
    private function args(Scope $scope, array $args): string
    {
        $out = [];
        foreach (array_slice($args, 0, 3) as $i => $a) {
            $out[] = $i . '=' . self::consts($scope, $a->value);
        }
        return $out === [] ? '-' : implode(' ', $out);
    }

    private static function consts(Scope $scope, Expr $e): string
    {
        $t = $scope->getType($e);
        $vals = [];
        foreach ($t->getConstantStrings() as $s) {
            $vals[] = json_encode(substr($s->getValue(), 0, 60), JSON_UNESCAPED_SLASHES);
        }
        return $vals === [] ? '~' . substr($t->describe(\PHPStan\Type\VerbosityLevel::typeOnly()), 0, 40) : implode('|', $vals);
    }

    /** Which phpstorm-stubs file PhpStormStubsMap (inside the phar) names for a function or class. */
    private function mapFile(string $kind, string $name): string
    {
        if ($this->map === null) {
            $cls = null;
            foreach (get_declared_classes() as $c) {
                if (str_ends_with($c, '\\JetBrains\\PHPStormStub\\PhpStormStubsMap')) {
                    $cls = $c;
                    break;
                }
            }
            if ($cls === null) {
                foreach (get_declared_classes() as $c) {
                    if (preg_match('/^(_PHPStan_[0-9a-f]+)\\\\/', $c, $m)) {
                        $cand = $m[1] . '\\JetBrains\\PHPStormStub\\PhpStormStubsMap';
                        if (class_exists($cand)) {
                            $cls = $cand;
                        }
                        break;
                    }
                }
            }
            if ($cls === null) {
                $this->map = [[], []];
            } else {
                $this->map = [array_change_key_case(constant($cls . '::FUNCTIONS')), array_change_key_case(constant($cls . '::CLASSES'))];
                Out::line(['#map', $cls, (string) count($this->map[0]), (string) count($this->map[1])]);
            }
        }
        $key = strtolower(ltrim($name, '\\'));
        $v = $kind === 'f' ? ($this->map[0][$key] ?? null) : ($this->map[1][$key] ?? null);
        return $v ?? '(not in map)';
    }

    private function brClass(\PHPStan\Reflection\ClassReflection $c): string
    {
        try {
            $fn = $c->getFileName();
            $nr = $c->getNativeReflection();
            $s = 'file=' . ($fn ?? 'null') . ' native-internal=' . self::b($nr->isInternal());
            if (method_exists($nr, 'getBetterReflection')) {
                $br = $nr->getBetterReflection();
                $ls = $br->getLocatedSource();
                $s .= ' located=' . self::short($ls) . ' ext=' . ($br->getExtensionName() ?? 'null') . ' lsfile=' . ($ls->getFileName() ?? 'null');
            }
            return $s;
        } catch (\Throwable $t) {
            return 'br-error ' . get_class($t) . ': ' . $t->getMessage();
        }
    }

    private function brFunction(string $name): string
    {
        try {
            $reflector = $this->container->getService('betterReflectionReflector');
            $br = $reflector->reflectFunction($name);
            $ls = $br->getLocatedSource();
            return 'br-internal=' . self::b($br->isInternal()) . ' located=' . self::short($ls) . ' ext=' . ($br->getExtensionName() ?? 'null') . ' lsfile=' . ($ls->getFileName() ?? 'null');
        } catch (\Throwable $t) {
            return 'br-error ' . get_class($t) . ': ' . substr($t->getMessage(), 0, 80);
        }
    }

    private static function root(Node $n): ?string
    {
        while ($n instanceof Expr\ArrayDimFetch || $n instanceof Expr\PropertyFetch || $n instanceof Expr\StaticPropertyFetch) {
            $n = $n instanceof Expr\StaticPropertyFetch ? $n->class : $n->var;
        }
        if ($n instanceof Expr\Variable && is_string($n->name)) {
            return '$' . $n->name;
        }
        return null;
    }

    private static function short(object $o): string
    {
        $c = get_class($o);
        $p = strrpos($c, '\\');
        return $p === false ? $c : substr($c, $p + 1);
    }

    private static function b(bool $v): string
    {
        return $v ? 'yes' : 'no';
    }
}

final class Out
{
    /** @var resource|null */
    private static $fh = null;

    /** @param list<string> $fields */
    public static function line(array $fields): void
    {
        if (self::$fh === null) {
            $fh = fopen(sys_get_temp_dir() . '/probe-sites.tsv', 'ab');
            if ($fh === false) {
                throw new \RuntimeException('cannot open probe-sites.tsv');
            }
            self::$fh = $fh;
        }
        foreach ($fields as $i => $v) {
            $fields[$i] = preg_replace('/[\x00-\x1f\x7f]/', '?', $v);
        }
        fwrite(self::$fh, implode("\t", $fields) . "\n");
    }
}
