<?php
// The PHP oracle's one PHPStan rule (php-map C25, C34, C41, C44, C45, C62, C67, C69, C88, C89, C128).
// It reports nothing to PHPStan; every observation is a row of Oracle's TSV.
//
// - FileNode: `#file`, then Syntax's sites (constructs, superglobals, `#literal`);
// - a function call PHPStan resolves to a built-in with a PhpStormStubsMap entry in a kept
//   directory: a site of that function, whatever the corpus declares (C88); `$f()` and
//   `call_user_func('f')` of a surface function are `dynamic-callee` (C41, C53);
// - a method call, static call or property fetch: a site of the declaring class's member when
//   that class is a stub (C44, C67, C76); a project override of a stub member is
//   `overrides-builtin`, a project class named like a surface class `shadowed`;
// - `new T`: a site of T's class id; `new S` of a project class whose constructor a stub class T
//   declares is a site of T, with a class fact (C69, C89);
// - a stream URL constant at a `path=` argument or an include operand: a site of the stream,
//   when a direct operand (C128: a literal, a top-level const, `self::C`, `.` of these), else
//   `stream-wider`; a local variable always is (C45, C62, C128).
//
// Ids are spelled from the declarations, through the surface's own spelling (C34, C76 (4)).

declare(strict_types=1);

namespace PhpMapOracle;

use PhpParser\Node;
use PhpParser\Node\Expr;
use PhpParser\Node\Name;
use PhpParser\Node\Scalar\String_;
use PHPStan\Analyser\Scope;
use PHPStan\Node\FileNode;
use PHPStan\Node\InTraitNode;
use PHPStan\Reflection\ClassReflection;
use PHPStan\Reflection\ReflectionProvider;
use PHPStan\Rules\Rule;

/** @implements Rule<Node> */
final class SiteRule implements Rule
{
    private const CALLBACKS = ['call_user_func', 'call_user_func_array'];

    private Oracle $o;
    private ?Bindings $bindings = null;

    public function __construct(private ReflectionProvider $rp)
    {
        $this->o = Oracle::get();
        $run = json_decode(file_get_contents(dirname(__DIR__) . '/run.json'),true,flags: JSON_THROW_ON_ERROR);
        if ($run['bindings'] ?? false) {
            require_once __DIR__ . '/Bindings.php';
            $this->bindings = new Bindings($rp);
        }
    }

    public function getNodeType(): string
    {
        return Node::class;
    }

    public function processNode(Node $node, Scope $scope): array
    {
        $file = $scope->getFile();
        if ($node instanceof InTraitNode) {
            // emitted with the trait's parsed node just before its statements are traversed: the
            // write marks Syntax::file sets on the trait's file may not exist yet, or on other objects
            Syntax::marks([$node->getOriginalNode()], true);
            return [];
        }
        if ($scope->isInTrait()) {
            // PHPStan analyses a trait body once per using class (not a method the class
            // overrides: measured), with the class's file, and only when the trait's own file is
            // analysed (listed; TraitUseHandler's isAnalysedFile). Its rows take the trait's own
            // file and line, from every user's analysis; assemble keeps each row once
            $file = (string) $scope->getTraitReflection()->getFileName();
        }
        if ($node instanceof FileNode) {
            $this->o->file($file);
            Syntax::file($this->o, $file, $node->getNodes());
        } elseif ($node instanceof Expr\FuncCall) {
            $this->funcCall($node, $scope, $file);
        } elseif ($node instanceof Expr\MethodCall || $node instanceof Expr\NullsafeMethodCall) {
            if ($node->name instanceof Node\Identifier) {
                $this->member('method', $scope->getType($node->var)->getObjectClassReflections(), $node->name->toString(),
                    $node, $scope, $file, $node->var);
            }
        } elseif ($node instanceof Expr\PropertyFetch || $node instanceof Expr\NullsafePropertyFetch) {
            if ($node->name instanceof Node\Identifier) {
                $this->member('property', $scope->getType($node->var)->getObjectClassReflections(), $node->name->toString(),
                    $node, $scope, $file, $node->var);
            }
        } elseif ($node instanceof Expr\StaticCall) {
            if ($node->class instanceof Name && $node->name instanceof Node\Identifier) {
                $class = $scope->resolveName($node->class);
                if ($this->rp->hasClass($class)) {
                    $this->member('method', [$this->rp->getClass($class)], $node->name->toString(), $node, $scope, $file, null);
                }
            }
        } elseif ($node instanceof Expr\New_) {
            $this->newCall($node, $scope, $file);
        } elseif ($node instanceof Expr\Include_) {
            $this->streamOperand($node->expr, $scope, $file, $node->getStartLine());
        }
        // after the site work, and Bindings never throws: --bindings cannot change the TSV
        if (!$scope->isInTrait()) $this->bindings?->processNode($node,$scope);
        return [];
    }

    private function funcCall(Expr\FuncCall $node, Scope $scope, string $file): void
    {
        $line = $node->getStartLine();
        if (!$node->name instanceof Name) {
            if ($this->namesSurfaceFunction($scope->getType($node->name), $scope)) {
                $this->o->count('dynamic-callee', $file, $line);
            }
            return;
        }
        if (!$this->rp->hasFunction($node->name, $scope)) {
            if ($this->o->isRemovedFunction($node->name->getLast())) {
                $this->o->count('removed-at-phpversion', $file, $line);
            }
            return;
        }
        $fn = $this->rp->getFunction($node->name, $scope);
        $id = $this->place($this->o->functionPlace($fn), $fn->getName(), $file, $line);
        if ($id === null) {
            return;
        }
        $this->o->site($id, 'call', $file, $line);
        $args = $node->getArgs();
        if (in_array(strtolower($fn->getName()), self::CALLBACKS, true) && isset($args[0]) && $args[0]->name === null
            && $this->namesSurfaceFunction($scope->getType($args[0]->value), $scope)) {
            $this->o->count('dynamic-callee', $file, $line);
        }
        $this->streamArgs($id, $args, $scope, $file, $line);
    }

    /** whether a callee's constant strings name a built-in surface function */
    private function namesSurfaceFunction(\PHPStan\Type\Type $type, Scope $scope): bool
    {
        foreach ($type->getConstantStrings() as $s) {
            $value = $s->getValue();
            if (preg_match('/^\\\\?[A-Za-z_][A-Za-z0-9_\\\\]*$/D', $value) !== 1) {
                continue;
            }
            $name = new Name\FullyQualified(ltrim($value, '\\'));
            if ($this->rp->hasFunction($name, null)) {
                $fn = $this->rp->getFunction($name, null);
                $place = $this->o->functionPlace($fn);
                if ($place[0] === 'module' && $this->o->canonical($place[1] . '.' . $fn->getName()) !== null) {
                    return true;
                }
            }
        }
        return false;
    }

    /** a place and a name -> the surface id, or null after counting what it is */
    private function place(array $place, string $name, string $file, int $line): ?string
    {
        if ($place[0] === 'count') {
            $this->o->count($place[1], $file, $line);
            return null;
        }
        if ($place[0] !== 'module') {
            return null;
        }
        $id = $this->o->canonical($place[1] . '.' . $name);
        if ($id === null) {
            $this->o->count('not-in-surface', $file, $line);
        }
        return $id;
    }

    /** @param list<ClassReflection> $classes */
    private function member(string $kind, array $classes, string $name, Expr $node, Scope $scope, string $file, ?Expr $receiver): void
    {
        $line = $node->getStartLine();
        foreach ($classes as $c) {
            $has = $kind === 'method' ? $c->hasMethod($name) : $c->hasInstanceProperty($name);
            if (!$has) {
                continue;
            }
            $m = $kind === 'method' ? $c->getMethod($name, $scope) : $c->getInstanceProperty($name, $scope);
            $declaring = $m->getDeclaringClass();
            $place = $this->o->classPlace($declaring);
            if ($place[0] === 'project') {
                if ($this->overridesStub($declaring, $kind, $name)) {
                    $this->o->count('overrides-builtin', $file, $line);
                } elseif ($this->o->isSurfaceClassName($declaring->getName())) {
                    $this->o->count('shadowed', $file, $line);
                }
                continue;
            }
            if ($place[0] === 'count') {
                $this->o->count($place[1], $file, $line);
                continue;
            }
            $raw = $place[1] . '.' . $declaring->getName() . '.' . ($kind === 'method' ? $m->getName() : $name);
            $id = $kind === 'method' ? $this->o->canonical($raw) : $this->o->property($raw);
            if ($id === null) {
                $this->o->count('not-in-surface', $file, $line);
                continue;
            }
            $this->o->site($id, $kind === 'property' && $node->getAttribute(Syntax::WRITE) ? 'write' : ($kind === 'method' ? 'call' : 'ref'),
                $file, $line);
            if ($receiver !== null) {
                $this->receiverFact($receiver, $file, $line, $this->o->canonical($place[1] . '.' . $declaring->getName()));
            }
            if ($kind === 'method' && $node instanceof Expr\CallLike) {
                $this->streamArgs($id, $node->getArgs(), $scope, $file, $line);
            }
        }
    }

    /** whether a project class's member `$name` overrides a stub class-like's (C44) */
    private function overridesStub(ClassReflection $c, string $kind, string $name): bool
    {
        foreach (array_merge($c->getParents(), $c->getInterfaces()) as $a) {
            if ($this->o->classPlace($a)[0] !== 'project'
                && ($kind === 'method' ? $a->hasNativeMethod($name) : $a->hasInstanceProperty($name))) {
                return true;
            }
        }
        return false;
    }

    private function receiverFact(Expr $receiver, string $file, int $line, ?string $classId): void
    {
        $name = self::render($receiver);
        if ($name !== null && $classId !== null) {
            $this->o->fact('receiver', $file, $line, $name, $classId);
        }
    }

    /** a receiver as text: `$v`, `$v->a->b`, `C::$x`; null for any other expression */
    private static function render(Expr $e): ?string
    {
        if ($e instanceof Expr\Variable) {
            return is_string($e->name) ? '$' . $e->name : null;
        }
        if ($e instanceof Expr\PropertyFetch && $e->name instanceof Node\Identifier) {
            $base = self::render($e->var);
            return $base === null ? null : $base . '->' . $e->name->toString();
        }
        if ($e instanceof Expr\StaticPropertyFetch && $e->class instanceof Name && $e->name instanceof Node\VarLikeIdentifier) {
            return $e->class->toString() . '::$' . $e->name->toString();
        }
        return null;
    }

    private function newCall(Expr\New_ $node, Scope $scope, string $file): void
    {
        $line = $node->getStartLine();
        if ($node->class instanceof Node\Stmt\Class_) {
            $extends = $node->class->extends;
            if ($extends === null || !$this->rp->hasClass($scope->resolveName($extends))) {
                return;
            }
            $c = $this->rp->getClass($scope->resolveName($extends));
            $own = $node->class->getMethod('__construct') !== null;
        } elseif ($node->class instanceof Name) {
            if (!$this->rp->hasClass($scope->resolveName($node->class))) {
                return;
            }
            $c = $this->rp->getClass($scope->resolveName($node->class));
            $own = false;
        } else {
            return;
        }
        $place = $this->o->classPlace($c);
        if ($place[0] !== 'project') {
            if ($own) {
                $this->o->count('overrides-builtin', $file, $line);
                return;
            }
            $id = $this->place($place, $c->getName(), $file, $line);
            if ($id !== null) {
                $this->o->site($id, 'call', $file, $line);
                $this->constructorStreams($c, $node, $scope, $file, $line);
            }
            return;
        }
        if ($this->o->isSurfaceClassName($c->getName())) {
            $this->o->count('shadowed', $file, $line);
            return;
        }
        if (!$c->hasConstructor()) {
            return;
        }
        $declaring = $c->getConstructor()->getDeclaringClass();
        $dplace = $this->o->classPlace($declaring);
        if ($dplace[0] === 'project') {
            if ($this->overridesStub($declaring, 'method', '__construct')) {
                $this->o->count('overrides-builtin', $file, $line);
            }
            return;
        }
        $id = $this->place($dplace, $declaring->getName(), $file, $line);
        if ($id !== null) {
            $this->o->site($id, 'call', $file, $line);
            $this->o->fact('class', $file, $line, $c->getName(), $id);
            $this->constructorStreams($declaring, $node, $scope, $file, $line);
        }
    }

    private function constructorStreams(ClassReflection $c, Expr\New_ $node, Scope $scope, string $file, int $line): void
    {
        if (!$c->hasConstructor()) {
            return;
        }
        $ctor = $c->getConstructor();
        $place = $this->o->classPlace($ctor->getDeclaringClass());
        if ($place[0] === 'module') {
            $id = $this->o->canonical($place[1] . '.' . $ctor->getDeclaringClass()->getName() . '.' . $ctor->getName());
            if ($id !== null) {
                $this->streamArgs($id, $node->getArgs(), $scope, $file, $line);
            }
        }
    }

    // ── streams (C45, C62, C128) ────────────────────────────────────────────

    /** @param list<Node\Arg> $args */
    private function streamArgs(string $id, array $args, Scope $scope, string $file, int $line): void
    {
        $paths = $this->o->paths($id);
        if ($paths === []) {
            return;
        }
        foreach ($args as $i => $arg) {
            if ($arg->unpack || ($arg->name === null && !in_array($i, $paths, true))) {
                continue;               // a named argument counts whatever its name (slice 2, call 11)
            }
            $this->streamOperand($arg->value, $scope, $file, $line);
        }
    }

    private function streamOperand(Expr $e, Scope $scope, string $file, int $line): void
    {
        $values = $scope->getType($e)->getConstantStrings();
        $urls = [];
        foreach ($values as $v) {
            $url = $this->o->stream($v->getValue());
            if ($url !== null) {
                $urls[$url] = true;
            }
        }
        if ($urls === []) {
            return;
        }
        $text = Syntax::constant($e);
        if (count($values) !== 1 || $text === null || !isset($urls[$this->o->stream($text) ?? ''])) {
            $this->o->count('stream-wider', $file, $line);   // not the url the engine reads in the operand's text
            return;
        }
        foreach (array_keys($urls) as $url) {
            $this->o->site('stream.' . $url, 'call', $file, $line);
        }
    }
}
