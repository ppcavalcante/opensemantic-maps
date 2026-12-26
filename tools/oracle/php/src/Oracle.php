<?php
// The PHP oracle's run state (php-map C34, C41, C43, C44, C53, C67, C69, C76, C79, C88, C89):
// the inputs launch.py checked and copied into the run directory, the stub membership test,
// the surface ids, and the output rows. One instance per PHPStan run.
//
// Layout (launch.py oracle): <run>/ext/{bootstrap.php, src/, run.json, surface.txt,
// modules.tsv, constructs.tsv, streams.tsv, removals.tsv, paths.tsv}; the rows go to
// <run>/out.tsv. Nothing outside <run>/ext is read, and nothing outside <run> is written.

declare(strict_types=1);

namespace PhpMapOracle;

use PHPStan\Reflection\ClassReflection;
use PHPStan\Reflection\FunctionReflection;

final class Oracle
{
    private const STUBS = 'vendor/jetbrains/phpstorm-stubs/';
    private const MAP = '\\JetBrains\\PHPStormStub\\PhpStormStubsMap';

    private static ?Oracle $instance = null;

    /** @var list<string> every input file read, by path (P86) */
    public static array $read = [];

    /** the prefix of every message (C75 (3)): `oracle-<nonce>`, the per-run nonce of run.json,
     * so a line PHPStan prints that quotes corpus text cannot pass for one */
    public static string $who = 'oracle';

    private Tsv $out;
    private string $root;
    private string $phar;
    /** @var array<string, string> stub directory -> module, or '-' (C43) */
    private array $modules = [];
    /** @var array<string, string> lower-case id -> surface id (function, class-like, method) */
    private array $folded = [];
    /** @var array<string, string> property id -> surface id (properties, and C124's merged rows) */
    private array $properties = [];
    /** @var array<string, list<int>> surface id -> its path= argument indexes (C45) */
    private array $paths = [];
    /** @var array<string, true> lower-case class-like names of the surface (C67 shadowed) */
    private array $classNames = [];
    /** @var array<string, true> lower-case function names no longer present at 8.6 */
    private array $removedFunctions = [];
    /** @var list<string> stream URLs, longest first (C34) */
    private array $streams = [];
    /** @var array<string, true> superglobal and predefined variable names, without `$` */
    private array $variables = [];
    /** @var array<string, string>|null lower-case function -> stub file (PhpStormStubsMap) */
    private ?array $functionMap = null;

    public static function get(): self
    {
        return self::$instance ??= new self(dirname(__DIR__));
    }

    private function __construct(string $ext)
    {
        $run = json_decode(self::input("$ext/run.json"), true, 4, JSON_THROW_ON_ERROR);
        if (!is_string($run['nonce'] ?? null) || preg_match('/^[0-9a-f]{32}$/D', $run['nonce']) !== 1) {
            Tsv::stop(self::$who, 'run.json holds no nonce');
        }
        self::$who = 'oracle-' . $run['nonce'];
        $this->root = $run['root'];
        $this->phar = $run['phar'];
        foreach (self::lines(self::input("$ext/modules.tsv")) as $f) {
            $this->modules[$f[0]] = $f[1];
        }
        foreach (self::lines(self::input("$ext/surface.txt")) as $f) {
            [$id, $kind, , $until, $detail] = $f;
            $details = [];
            foreach ($detail === '-' ? [] : explode(';', $detail) as $kv) {
                [$k, $v] = explode('=', $kv, 2) + [1 => ''];
                $details[$k] = $v;
            }
            $name = substr($id, strpos($id, '.') + 1);
            if ($kind === 'property') {
                $this->properties[$id] = $id;
            } elseif ($kind === 'stream') {
                $this->streams[] = $name;
            } elseif ($kind === 'variable') {
                $this->variables[substr($name, 1)] = true;
            } elseif ($kind !== 'construct') {
                $this->folded[strtolower($id)] = $id;
                if ($kind === 'method' && in_array('property', explode(',', $details['also'] ?? ''), true)) {
                    $this->properties[$id] = $id;
                }
                if (in_array($kind, ['class', 'interface', 'trait', 'enum'], true)) {
                    $this->classNames[strtolower($name)] = true;
                }
                if ($kind === 'function' && $until !== '-') {
                    $this->removedFunctions[strtolower($name)] = true;
                }
            }
            if (isset($details['path'])) {
                $this->paths[$id] = array_map('intval', explode(',', $details['path']));
            }
        }
        usort($this->streams, fn ($a, $b) => strlen($b) <=> strlen($a));
        $this->out = new Tsv(dirname($ext) . '/out.tsv', self::$who);
    }

    private static function input(string $path): string
    {
        $text = @file_get_contents($path);
        if (!is_string($text)) {
            Tsv::stop(self::$who, 'an input in the run directory cannot be read');
        }
        self::$read[] = $path;
        return $text;
    }

    /** @return list<list<string>> the tab-separated rows of `$text`, `#` lines skipped */
    private static function lines(string $text): array
    {
        $rows = [];
        foreach (explode("\n", $text) as $line) {
            if ($line !== '' && $line[0] !== '#') {
                $rows[] = explode("\t", $line);
            }
        }
        return $rows;
    }

    // ── rows ────────────────────────────────────────────────────────────────

    public function rel(string $file): string
    {
        $prefix = $this->root . '/';
        return strncmp($file, $prefix, strlen($prefix)) === 0 ? substr($file, strlen($prefix)) : $file;
    }

    public function file(string $file): void
    {
        $this->out->row(['#file', '-', $this->rel($file), '1']);
    }

    public function site(string $id, string $form, string $file, int $line): void
    {
        $this->out->row([$id, $form, $this->rel($file), (string) $line]);
    }

    public function count(string $category, string $file, int $line): void
    {
        $this->out->row(['#count', $category, $this->rel($file), (string) max($line, 0)]);
    }

    public function literal(string $id, string $file, int $line): void
    {
        $this->out->row(['#literal', $id, $this->rel($file), (string) $line, '0']);
    }

    /** a fact for the overlay (C26, C36, C89), or `fact-name-skipped` when the name fails the
     * predicate: ASCII segments joined by `->`, at most 8 and 256 bytes, `$this` only at the head;
     * a class fact's name is a qualified class name. `D`: `$` does not match before a final newline */
    public function fact(string $kind, string $file, int $line, string $name, string $id): void
    {
        if ($kind === 'class') {
            $ok = strlen($name) <= 256 && preg_match('/^[A-Za-z_][A-Za-z0-9_]*(\\\\[A-Za-z_][A-Za-z0-9_]*)*$/D', $name) === 1;
        } else {
            $segments = explode('->', $name);
            $ok = strlen($name) <= 256 && count($segments) <= 8 && Tsv::clean($name)
                && preg_match('/^\$[A-Za-z_][A-Za-z0-9_]*$/D', $segments[0]) === 1;
            foreach (array_slice($segments, 1) as $s) {
                $ok = $ok && preg_match('/^[A-Za-z_][A-Za-z0-9_]*$/D', $s) === 1;
            }
        }
        if (!$ok) {
            $this->count('fact-name-skipped', $file, $line);
            return;
        }
        $this->out->row(['#fact', $kind, $this->rel($file), $name, $id]);
    }

    // ── membership and ids ──────────────────────────────────────────────────

    /** the surface id `$id` spelled as the surface spells it (case folded), or null */
    public function canonical(string $id): ?string
    {
        return $this->folded[strtolower($id)] ?? null;
    }

    public function property(string $id): ?string
    {
        return $this->properties[$id] ?? null;
    }

    /** @return list<int> */
    public function paths(string $id): array
    {
        return $this->paths[$id] ?? [];
    }

    public function isVariable(string $name): bool
    {
        return isset($this->variables[$name]);
    }

    public function isSurfaceClassName(string $name): bool
    {
        return isset($this->classNames[strtolower(ltrim($name, '\\'))]);
    }

    public function isRemovedFunction(string $name): bool
    {
        return isset($this->removedFunctions[strtolower($name)]);
    }

    /** the stream URL `$value` starts with, in any letter case, the longest one (C34), or null */
    public function stream(string $value): ?string
    {
        foreach ($this->streams as $url) {
            if (strncasecmp($value, $url, strlen($url)) === 0) {
                return $url;
            }
        }
        return null;
    }

    /** the stub directory of a declaration file, when it is a `.stub` under the exact prefix
     * `phar://<realpath of the phar>/vendor/jetbrains/phpstorm-stubs/`, normalised segment by
     * segment with no `..` left over and no segment escaping `vendor/` (C76 (1)); else null */
    public function stubDirectory(?string $path): ?string
    {
        $prefix = 'phar://' . $this->phar . '/';
        if ($path === null || strncmp($path, $prefix, strlen($prefix)) !== 0) {
            return null;
        }
        $stack = [];
        foreach (explode('/', substr($path, strlen($prefix))) as $segment) {
            if ($segment === '' ) {
                return null;
            }
            if ($segment === '.') {
                continue;
            }
            if ($segment === '..') {
                if (count($stack) <= 1) {
                    return null;
                }
                array_pop($stack);
                continue;
            }
            if ($stack === [] && $segment !== 'vendor') {
                return null;
            }
            $stack[] = $segment;
        }
        if (count($stack) < 5 || $stack[1] !== 'jetbrains' || $stack[2] !== 'phpstorm-stubs'
            || !str_ends_with($stack[count($stack) - 1], '.stub')) {
            return null;
        }
        return $stack[3];
    }

    /** a stub directory's module; the category to count when it has none */
    private function module(string $dir): array
    {
        $module = $this->modules[$dir] ?? null;
        if ($module === null) {
            Tsv::stop(self::$who, 'a stub directory that modules.tsv does not list');
        }
        return $module === '-' ? ['count', 'not-kept-extension'] : ['module', $module];
    }

    /** a class-like's place: ['module', m] (a stub of a kept directory), ['count', category]
     * or ['project'] (C67, C76) */
    public function classPlace(ClassReflection $c): array
    {
        $file = $c->getFileName();
        $dir = $this->stubDirectory($file);
        if ($dir !== null) {
            return $this->module($dir);
        }
        if ($file === null && $c->isBuiltin()) {
            return ['count', 'runtime-reflection'];
        }
        return ['project'];
    }

    /** a resolved function's place: ['module', m], ['count', category] or ['project'] (C67, C88):
     * a built-in is a stub function by its PhpStormStubsMap entry, whatever the corpus declares */
    public function functionPlace(FunctionReflection $fn): array
    {
        // C88: a global function is decided by its name's PhpStormStubsMap entry, not by the
        // declaration PHPStan picked (it picks a corpus's conditional polyfill by file order).
        // A polyfill of a function no longer present at 8.6 runs, so that call is the project's
        $name = strtolower($fn->getName());
        $file = str_contains($name, '\\') ? null : ($this->functionMap()[$name] ?? null);
        if (!$fn->isBuiltin() && ($file === null || $this->isRemovedFunction($name))) {
            return ['project'];
        }
        if ($file === null) {
            return ['count', 'runtime-reflection'];
        }
        $parts = explode('/', $file);
        if (count($parts) < 2 || in_array('..', $parts, true) || in_array('', $parts, true)) {
            Tsv::stop(self::$who, 'a PhpStormStubsMap entry outside its stub tree');
        }
        return $this->module($parts[0]);
    }

    /** PhpStormStubsMap::FUNCTIONS, from exactly one map class, itself inside the pinned phar
     * (C67, C76 (2)); else exit 2 */
    private function functionMap(): array
    {
        if ($this->functionMap !== null) {
            return $this->functionMap;
        }
        $prefixes = [];
        foreach (get_declared_classes() as $c) {
            if (preg_match('/^(_PHPStan_[0-9a-f]+)\\\\/', $c, $m)) {
                $prefixes[$m[1]] = true;
            }
        }
        foreach (array_keys($prefixes) as $p) {
            class_exists($p . self::MAP);
        }
        $found = [];
        foreach (get_declared_classes() as $c) {
            if (str_ends_with('\\' . $c, self::MAP)) {
                $found[] = $c;
            }
        }
        if (count($found) !== 1) {
            Tsv::stop(self::$who, sprintf('%d PhpStormStubsMap classes, not one', count($found)));
        }
        $file = (new \ReflectionClass($found[0]))->getFileName();
        if (!is_string($file) || strncmp($file, 'phar://' . $this->phar . '/', strlen($this->phar) + 8) !== 0) {
            Tsv::stop(self::$who, 'the PhpStormStubsMap class is not inside the pinned phar');
        }
        $this->functionMap = array_change_key_case(constant($found[0] . '::FUNCTIONS'));
        return $this->functionMap;
    }
}
