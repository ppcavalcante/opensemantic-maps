<?php
// The stub reader (php-map C34, C41, C43, C44, C68, C74), run only by `launch.py stubs`, under
// the jail of C66 and C73: `php -n`, open_basedir = {the phar, the run directory}.
//
//     php stubs.php <absolute phar> <absolute out.tsv>
//
// It lists the phar's entries with Phar (read-only) and refuses, exit 2, when an entry name
// holds a `..` segment, a leading `/`, a backslash or a NUL, or when Phar lists fewer entries
// than its manifest holds (Phar hides `../x` and `/x` names from a listing, and throws on a
// backslash or a control character). It reads the phpstorm-stubs commit from
// vendor/composer/installed.php as text, loads the phar's own autoloader by its absolute path
// to reach the bundled nikic/php-parser, and PARSES each `.stub` under
// vendor/jetbrains/phpstorm-stubs/, never includes one. A stub or PhpStormStubsMap.php that
// cannot be read is refused, exit 2, never read as empty.
//
// Output, through one writer that refuses a tab, CR, LF or control character in any field
// (exit 2):
//   #stubs-commit <40 hex>
//   #dir <directory>                          every directory holding a .stub
//   #count <name> <n>
//   <dir> <kind> <owner|-> <name> <since|-> <until|-> <removed|-> <deprecated|-> <bases|-> <returns|-> <type|->
// kind: function class interface trait enum method property variable. A function or class-like
// is printed only when PhpStormStubsMap.php maps its name to this file (the map is what PHP's
// resolution through the stubs reads, C43); members follow their class-like; variables are the
// `$name = …;` statements of superglobals/. since/until are the PhpStormStubsElementAvailable
// from/to, else the @since tag; removed is @removed; deprecated is the Deprecated attribute's
// since, else the @deprecated tag's version, else `yes` for an unversioned mark. bases are
// the extends and implements names, returns and type the class names of the declared type and
// of LanguageLevelTypeAware's types (self and static as the owner), all fully qualified.
// Messages name counts only, never stub text or a path.

declare(strict_types=1);

use PhpParser\Node;

function stop(int $code, string $msg): void
{
    fwrite(STDERR, "stubs.php: $msg\n");
    exit($code);
}

if ($argc !== 3) {
    stop(2, 'usage: stubs.php <phar> <out>');
}
[, $phar, $outPath] = $argv;
$root = 'phar://' . $phar . '/';
$stubs = $root . 'vendor/jetbrains/phpstorm-stubs/';

// entry names (C34, C68)
try {
    $archive = new Phar($phar, 0);
    $names = [];
    foreach (new RecursiveIteratorIterator($archive) as $entry) {
        $path = $entry->getPathname();
        if (strncmp($path, $root, strlen($root)) !== 0) {
            stop(2, 'a phar entry outside the archive root');
        }
        $names[] = substr($path, strlen($root));
    }
    $manifest = count($archive);
} catch (Throwable $e) {
    stop(2, 'phar entry names refused (the archive could not be listed)');
}
$bad = 0;
foreach ($names as $name) {
    if ($name === '' || $name[0] === '/' || strpbrk($name, "\\\0") !== false
        || in_array('..', explode('/', $name), true)) {
        $bad++;
    }
}
if ($bad > 0 || $manifest !== count($names)) {
    stop(2, sprintf('phar entry names refused: %d bad, %d in the manifest, %d listed', $bad, $manifest, count($names)));
}

// the one TSV writer, shared with the oracle's extension (C36, C74): launch.py copies it to
// <run>/ext/src/Tsv.php beside this file
require __DIR__ . '/src/Tsv.php';
$out = new PhpMapOracle\Tsv($outPath, 'stubs.php');
function row(array $fields): void
{
    global $out;
    $out->row($fields);
}

// the stubs commit, read as text (C21)
$installed = @file_get_contents($root . 'vendor/composer/installed.php');
if (!is_string($installed)
    || !preg_match("~'jetbrains/phpstorm-stubs'\\s*=>\\s*array\\s*\\((?:(?!\\),).)*?'reference'\\s*=>\\s*'([0-9a-f]{40})'~s", $installed, $m)) {
    stop(2, 'no jetbrains/phpstorm-stubs reference in vendor/composer/installed.php');
}
row(['#stubs-commit', $m[1]]);

require $root . 'vendor/autoload.php';
$parser = (new PhpParser\ParserFactory())->createForNewestSupportedVersion();
$finder = new PhpParser\NodeFinder();

// PhpStormStubsMap.php: name (lower case) -> stub file, read from its AST
$map = ['CLASSES' => [], 'FUNCTIONS' => []];
$mapText = @file_get_contents($stubs . 'PhpStormStubsMap.php');
if (!is_string($mapText)) {
    stop(2, 'cannot read PhpStormStubsMap.php');
}
foreach ($finder->findInstanceOf($parser->parse($mapText), Node\Const_::class) as $c) {
    $k = $c->name->toString();
    if (isset($map[$k]) && $c->value instanceof Node\Expr\Array_) {
        foreach ($c->value->items as $it) {
            $map[$k][strtolower($it->key->value)] = $it->value->value;
        }
    }
}
if ($map['CLASSES'] === [] || $map['FUNCTIONS'] === []) {
    stop(2, 'PhpStormStubsMap.php lists no classes or functions');
}

const BUILTIN_TYPES = ['int', 'float', 'string', 'bool', 'false', 'true', 'null', 'array', 'mixed', 'void',
    'never', 'iterable', 'callable', 'object', 'resource', 'parent', 'scalar', 'numeric', 'integer', 'double',
    'boolean', 'callback', 'list', 'non-empty-string', 'number', ''];

function version_of(?string $doc, string $tag): string
{
    if ($doc !== null && preg_match('/@' . $tag . '[ \t]+(\S+)/', $doc, $m)) {
        return $m[1];
    }
    return '-';
}

function attr_args(Node $n, string $last): ?array
{
    foreach (property_exists($n, 'attrGroups') ? $n->attrGroups : [] as $g) {
        foreach ($g->attrs as $a) {
            if ($a->name->getLast() === $last) {
                return $a->args;
            }
        }
    }
    return null;
}

function arg_string(array $args, string $name, int $position): ?string
{
    foreach ($args as $i => $arg) {
        $hit = $arg->name !== null ? $arg->name->toString() === $name : $i === $position;
        if ($hit && $arg->value instanceof Node\Scalar\String_) {
            return $arg->value->value;
        }
    }
    return null;
}

/** [since, until, removed, deprecated] */
function marks(Node $n): array
{
    $doc = $n->getDocComment() ? $n->getDocComment()->getText() : null;
    $since = version_of($doc, 'since');
    $until = '-';
    $avail = attr_args($n, 'PhpStormStubsElementAvailable');
    if ($avail !== null) {
        $since = arg_string($avail, 'from', 0) ?? '-';
        $until = arg_string($avail, 'to', 1) ?? '-';
    }
    $deprecated = '-';
    $dep = attr_args($n, 'Deprecated');
    if ($dep !== null) {
        $deprecated = arg_string($dep, 'since', 99) ?? 'yes';
    } elseif ($doc !== null && preg_match('/@deprecated\b[ \t]*(\S*)/', $doc, $m)) {
        $deprecated = preg_match('/^\d+(\.\d+)*$/', $m[1]) ? $m[1] : 'yes';
    }
    return [$since, $until, version_of($doc, 'removed'), $deprecated];
}

function type_names(?Node $type, ?string $owner): array
{
    if ($type === null) {
        return [];
    }
    if ($type instanceof Node\NullableType) {
        return type_names($type->type, $owner);
    }
    if ($type instanceof Node\UnionType || $type instanceof Node\IntersectionType) {
        $out = [];
        foreach ($type->types as $t) {
            $out = array_merge($out, type_names($t, $owner));
        }
        return $out;
    }
    if ($type instanceof Node\Name) {
        $s = $type->toString();
        $l = strtolower($s);
        if ($l === 'self' || $l === 'static') {
            return $owner === null ? [] : [$owner];
        }
        return in_array($l, BUILTIN_TYPES, true) ? [] : [$s];
    }
    return [];
}

function text_type_names(string $text, ?string $owner): array
{
    $out = [];
    foreach (preg_split('/[|&()?]/', $text) as $part) {
        $s = ltrim(trim($part), '\\');
        $l = strtolower($s);
        if ($l === 'self' || $l === 'static') {
            if ($owner !== null) {
                $out[] = $owner;
            }
        } elseif (!in_array($l, BUILTIN_TYPES, true) && strpbrk($s, '[]<>{} ') === false) {
            $out[] = $s;   // `X[]`, `array<…>` and shapes are arrays, not the class
        }
    }
    return $out;
}

/** the declared type's class names, and LanguageLevelTypeAware's */
function declared(Node $n, ?Node $type, ?string $owner): string
{
    $names = type_names($type, $owner);
    $llta = attr_args($n, 'LanguageLevelTypeAware');
    if ($llta !== null) {
        foreach ($llta as $arg) {
            if ($arg->value instanceof Node\Expr\Array_) {
                foreach ($arg->value->items as $it) {
                    if ($it->value instanceof Node\Scalar\String_) {
                        $names = array_merge($names, text_type_names($it->value->value, $owner));
                    }
                }
            } elseif ($arg->value instanceof Node\Scalar\String_) {
                $names = array_merge($names, text_type_names($arg->value->value, $owner));
            }
        }
    }
    $names = array_values(array_unique($names));
    sort($names);
    return $names === [] ? '-' : implode(',', $names);
}

$files = [];
foreach ($names as $name) {
    if (strncmp($name, 'vendor/jetbrains/phpstorm-stubs/', 32) === 0 && substr($name, -5) === '.stub'
        && substr_count($name, '/') >= 4) {
        $files[] = substr($name, 32);
    }
}
sort($files);
$dirs = [];
foreach ($files as $rel) {
    $dirs[explode('/', $rel)[0]] = true;
}
foreach (array_keys($dirs) as $dir) {
    row(['#dir', (string) $dir]);
}

$counts = ['files' => 0, 'not-in-map' => 0, 'anonymous' => 0];
foreach ($files as $i => $rel) {
    $dir = explode('/', $rel)[0];
    $text = @file_get_contents($stubs . $rel);
    if (!is_string($text)) {
        stop(2, sprintf('a stub could not be read (stub %d of %d, in sorted order)', $i + 1, count($files)));
    }
    $ast = $parser->parse($text);
    $traverser = new PhpParser\NodeTraverser();
    $traverser->addVisitor(new PhpParser\NodeVisitor\NameResolver());
    $ast = $traverser->traverse($ast);
    $counts['files']++;
    foreach ($finder->find($ast, fn ($n) => $n instanceof Node\Stmt\Function_ || $n instanceof Node\Stmt\ClassLike) as $n) {
        if ($n instanceof Node\Stmt\ClassLike && $n->name === null) {
            $counts['anonymous']++;
            continue;
        }
        $name = $n->namespacedName->toString();
        $isFunction = $n instanceof Node\Stmt\Function_;
        if (($map[$isFunction ? 'FUNCTIONS' : 'CLASSES'][strtolower($name)] ?? null) !== $rel) {
            $counts['not-in-map']++;
            continue;
        }
        [$since, $until, $removed, $deprecated] = marks($n);
        if ($isFunction) {
            row([$dir, 'function', '-', $name, $since, $until, $removed, $deprecated, '-', declared($n, $n->returnType, null), '-']);
            continue;
        }
        $bases = [];
        if ($n instanceof Node\Stmt\Class_) {
            $kind = 'class';
            $bases = array_merge($n->extends ? [$n->extends] : [], $n->implements);
        } elseif ($n instanceof Node\Stmt\Interface_) {
            $kind = 'interface';
            $bases = $n->extends;
        } elseif ($n instanceof Node\Stmt\Enum_) {
            $kind = 'enum';
            $bases = $n->implements;
        } else {
            $kind = 'trait';
        }
        $baseNames = array_map(fn ($b) => $b->toString(), $bases);
        sort($baseNames);
        row([$dir, $kind, '-', $name, $since, $until, $removed, $deprecated, $baseNames === [] ? '-' : implode(',', $baseNames), '-', '-']);
        foreach ($n->getMethods() as $method) {
            [$since, $until, $removed, $deprecated] = marks($method);
            row([$dir, 'method', $name, $method->name->toString(), $since, $until, $removed, $deprecated, '-',
                declared($method, $method->returnType, $name), '-']);
        }
        foreach ($n->getProperties() as $property) {
            [$since, $until, $removed, $deprecated] = marks($property);
            foreach ($property->props as $prop) {
                row([$dir, 'property', $name, $prop->name->toString(), $since, $until, $removed, $deprecated, '-', '-',
                    declared($property, $property->type, $name)]);
            }
        }
    }
    if ($dir === 'superglobals') {
        foreach ($ast as $stmt) {
            if ($stmt instanceof Node\Stmt\Expression && $stmt->expr instanceof Node\Expr\Assign
                && $stmt->expr->var instanceof Node\Expr\Variable && is_string($stmt->expr->var->name)) {
                [$since, $until, $removed, $deprecated] = marks($stmt);
                row([$dir, 'variable', '-', '$' . $stmt->expr->var->name, $since, $until, $removed, $deprecated, '-', '-', '-']);
            }
        }
    }
}
foreach ($counts as $k => $v) {
    row(['#count', $k, (string) $v]);
}
$out->close();
