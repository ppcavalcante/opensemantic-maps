<?php
// L2: probe-3 fixture, calls and constant strings
namespace App;

const LOCAL_URL = 'php://input';
define('DEF_URL', 'php://stdin');

final class Cfg { public const URL = 'php://memory'; }

function run(string $c): void
{
    exec($c);                                   // L12 namespaced fallback to global exec
    \exec($c);                                  // L13 qualified
    EXEC($c);                                   // L14 other case
    $a = file_get_contents('php://input');      // L15 literal
    $u = 'php://input';
    $b = file_get_contents($u);                 // L17 local variable
    $c2 = file_get_contents(Cfg::URL);          // L18 class constant
    $d = file_get_contents(LOCAL_URL);          // L19 namespace const
    $e = file_get_contents(DEF_URL);            // L20 define()
    $f = file_get_contents('PHP://INPUT');      // L21 upper case
    $g = fopen('php://filter/read=string.rot13/resource=x', 'r'); // L22 filter
    $h = file_get_contents('php://' . 'input'); // L23 concatenation
    $i = file_get_contents(<<<'X'
php://input
X);                                             // L26 nowdoc
    $p = new \PDO('sqlite::memory:');           // L27 new
    $p->query('SELECT 1');                      // L28 method on built-in
    $s = \DateTime::createFromFormat('Y', '2026'); // L29 static
    apcu_fetch('k');                            // L30 PECL stub (not a php-src extension)
    $fn = 'exec'; $fn($c);                      // L31 dynamic: not a site
    call_user_func('exec', $c);                 // L32 call_user_func: resolves call_user_func only
    $x = str_contains('a', 'b');                // L33 PHP 8 built-in
    $r = new \Random\Randomizer();              // L34 namespaced class
    $r->getInt(1, 2);                           // L35
}
