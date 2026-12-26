<?php
declare(strict_types=1);

namespace PhpMapOracle;

use PhpParser\Node;
use PhpParser\Node\Expr;
use PhpParser\Node\Stmt;
use PHPStan\Analyser\Scope;
use PHPStan\Analyser\ArgumentsNormalizer;
use PHPStan\Reflection\ReflectionProvider;

// Source indexing only; PHPStan supplies the selected function reflection.
final class Bindings {
    private array $definitions = [];
    private array $files = [];
    private array $methods = [];
    private string $root;
    public function __construct(private ReflectionProvider $reflection) {
        $input = json_decode(file_get_contents(dirname(__DIR__) . '/run.json'), true, flags: JSON_THROW_ON_ERROR);
        $this->root = $input['root'];
        $parser = (new \PhpParser\ParserFactory())->createForNewestSupportedVersion();
        foreach ($input['files'] as $file) {
            $path = $this->root . '/' . $file;
            $this->files[$path] = $file;
            try {
                $nodes = $parser->parse(file_get_contents($path));
            } catch (\PhpParser\Error $error) {
                file_put_contents(dirname(__DIR__,2) . '/bindings-diagnostics.jsonl', json_encode($file . ': ' . $error->getMessage(),JSON_THROW_ON_ERROR|JSON_INVALID_UTF8_SUBSTITUTE) . "\n", FILE_APPEND);
                continue;
            }
            $traverser = new \PhpParser\NodeTraverser();
            $traverser->addVisitor(new \PhpParser\NodeVisitor\NameResolver());
            $nodes = $traverser->traverse($nodes);
            $finder = new \PhpParser\NodeFinder();
            foreach ($finder->findInstanceOf($nodes, Stmt\Function_::class) as $fn) {
                $name = $fn->namespacedName->toString();
                $parameters = [];
                foreach ($fn->params as $param) {
                    $parameters[] = ['name'=>$param->var->name,'kind'=>$param->variadic?'variadic':($param->default !== null?'defaulted':($param->byRef?'by-reference':'positional')),'source'=>$this->span($file,$param)];
                }
                $this->definitions[strtolower($name)][] = ['name'=>$name,'source'=>$this->span($file,$fn),'parameters'=>$parameters];
            }
            foreach ($finder->findInstanceOf($nodes, Stmt\ClassLike::class) as $class) {
                if (!isset($class->namespacedName)) continue;
                $owner = $class->namespacedName->toString();
                foreach ($class->getMethods() as $method) {
                    if ($method->stmts === null) continue;
                    $parameters=[];
                    foreach ($method->params as $param) {
                        $parameters[]=['name'=>$param->var->name,'kind'=>$param->variadic?'variadic':($param->default!==null?'defaulted':($param->byRef?'by-reference':'positional')),'source'=>$this->span($file,$param)];
                    }
                    $this->methods[strtolower($owner.'::'.$method->name->toString())][]=['name'=>$owner.'::'.$method->name->toString(),'source'=>$this->span($file,$method),'parameters'=>$parameters];
                }
            }
        }
    }
    private function span(string $file,Node $node): array {
        return ['file'=>$file,'start'=>$node->getStartFilePos(),'end'=>$node->getEndFilePos()+1];
    }
    public function getNodeType(): string { return Node::class; }
    // SiteRule calls this after its own work. Nothing here may escape into PHPStan's Analyser,
    // whose catch would drop the rest of the file's analysis and so change the TSV (slice-2
    // review item 5): a failure becomes one bindings-diagnostics line, or nothing.
    public function processNode(Node $node,Scope $scope): array {
        try {
            $this->frame($node,$scope);
        } catch (\Throwable $error) {
            try {
                file_put_contents(dirname(__DIR__,2) . '/bindings-diagnostics.jsonl', json_encode('bindings: ' . get_class($error) . ': ' . $error->getMessage(),JSON_THROW_ON_ERROR|JSON_INVALID_UTF8_SUBSTITUTE) . "\n", FILE_APPEND);
            } catch (\Throwable) {
            }
        }
        return [];
    }

    private function frame(Node $node,Scope $scope): void {
        $call = $node instanceof Expr\FuncCall || $node instanceof Expr\MethodCall || $node instanceof Expr\NullsafeMethodCall || $node instanceof Expr\StaticCall;
        if (!$call || !isset($this->files[$scope->getFile()])) return;
        if (!$node instanceof Expr\NullsafeMethodCall && $node->isFirstClassCallable()) return;
        $file = $this->files[$scope->getFile()];
        $target = null;
        if ($node instanceof Expr\FuncCall && $node->name instanceof Node\Name && $this->reflection->hasFunction($node->name,$scope)) {
            $fn = $this->reflection->getFunction($node->name,$scope);
            $choices = $this->definitions[strtolower($fn->getName())] ?? [];
            if (count($choices)===1 && isset($this->files[(string)$fn->getFileName()]) && $choices[0]['source']['file']===$this->files[(string)$fn->getFileName()]) $target=$choices[0];
        }
        $method = !$node instanceof Expr\FuncCall;
        $receiver = null;
        $classes = [];
        if (($node instanceof Expr\MethodCall || $node instanceof Expr\NullsafeMethodCall)) {
            $receiver = $this->span($file,$node->var);
            $classes = $scope->getType($node->var)->getObjectClassReflections();
        } elseif ($node instanceof Expr\StaticCall && $node->class instanceof Node\Name) {
            $name = $scope->resolveName($node->class);
            if ($this->reflection->hasClass($name)) $classes=[$this->reflection->getClass($name)];
            $receiver = $this->span($file,$node->class);
        }
        // Multiple receiver classes remain unresolved; no spelling-only target selection.
        if ($method && count($classes)===1 && $node->name instanceof Node\Identifier && $classes[0]->hasMethod($node->name->toString())) {
            $reflection = $classes[0]->getMethod($node->name->toString(),$scope);
            $owner=$reflection->getDeclaringClass();
            $choices=$this->methods[strtolower($owner->getName().'::'.$reflection->getName())]??[];
            if (count($choices)===1 && isset($this->files[(string)$owner->getFileName()]) && $choices[0]['source']['file']===$this->files[(string)$owner->getFileName()]) $target=$choices[0];
        }
        $args = [];
        foreach ($node->getArgs() as $arg) {
            $arg = $arg->getAttribute(ArgumentsNormalizer::ORIGINAL_ARG_ATTRIBUTE) ?? $arg;
            $args[] = ['kind'=>$arg->unpack?'spread':($arg->name!==null?'named':'positional'),'name'=>$arg->name?->toString(),'source'=>$this->span($file,$arg->value)];
        }
        $frame = ['language'=>'php','backend'=>'phpstan-function-reflection','dispatch'=>$target!==null?'static-declaration':'unresolved','receiver'=>$target!==null?'none':'unresolved','call'=>$this->span($file,$node),'arguments'=>$args,'target'=>$target,'gaps'=>$target===null?['callee-is-not-a-direct-project-function-declaration']:[]];
        if ($method && $target!==null) {
            $frame['dispatch']='method-declaration-candidate';
            $frame['receiver']=$node instanceof Expr\StaticCall?'class-qualified':'explicit';
            $frame['gaps'][]='runtime-receiver-identity-unproven';
        }
        if ($receiver!==null) $frame['receiverSource']=$receiver;
        file_put_contents(dirname(__DIR__,2) . '/bindings.jsonl', json_encode($frame,JSON_THROW_ON_ERROR|JSON_UNESCAPED_SLASHES|JSON_INVALID_UTF8_SUBSTITUTE) . "\n", FILE_APPEND);
    }
}
