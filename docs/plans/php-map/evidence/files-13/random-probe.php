<?php
// php-map slice 13: what the random, randomness-using standard and gmp calls do on the pinned PHP
// 8.5.12: which repeat after a seed, which engine Randomizer uses, and what uniqid is made of.
// No file is written; no network.
// Usage: $PHP_BIN -n random-probe.php   (random-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: $msg\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", $e->getMessage(), "\n"; } }
function same($what, $a, $b) { echo "  $what: ", var_export($a === $b, true), "\n"; }

run("(1) mt_srand(42) makes mt_rand, rand, shuffle, str_shuffle and array_rand repeat", function () {
    $draw = function () { $a = range(1, 20); shuffle($a); return [mt_rand(), mt_rand(1, 100), rand(), rand(1, 100), str_shuffle('abcdefghij'), array_rand(range(1, 50), 3), $a]; };
    mt_srand(42); $x = $draw(); mt_srand(42); $y = $draw();
    same('the same sequence after the same seed', $x, $y);
    mt_srand(43); same('another seed, the same sequence', $draw(), $x);
});
run("(2) srand is mt_srand's alias, rand mt_rand's", function () {
    srand(7); $a = [rand(), mt_rand()]; mt_srand(7); $b = [mt_rand(), mt_rand()];
    same('srand(7) then rand, rand = mt_srand(7) then mt_rand, mt_rand', $a, $b);
});
run("(3) with no seed call, two processes draw different values (the engine seeds itself)", function () {
    $php = PHP_BINARY;
    $one = shell_exec(escapeshellarg($php) . ' -n -r ' . escapeshellarg('echo mt_rand();'));
    $two = shell_exec(escapeshellarg($php) . ' -n -r ' . escapeshellarg('echo mt_rand();'));
    same('two fresh processes, the same first mt_rand()', $one, $two);
});
run("(4) Randomizer: Mt19937(seed), PcgOneseq128XslRr64(seed) and Xoshiro256StarStar(seed) repeat; Secure and the default do not", function () {
    $d = fn($r) => [$r->getInt(1, 1000000), bin2hex($r->getBytes(8)), $r->shuffleArray(range(1, 10)), $r->pickArrayKeys(range(1, 30), 2), $r->nextInt(), $r->getFloat(0, 1), $r->nextFloat(), $r->shuffleBytes('abcdef'), $r->getBytesFromString('abc', 6)];
    foreach (['Random\Engine\Mt19937', 'Random\Engine\PcgOneseq128XslRr64', 'Random\Engine\Xoshiro256StarStar'] as $e) {
        same("$e(42), twice", $d(new Random\Randomizer(new $e(42))), $d(new Random\Randomizer(new $e(42))));
    }
    same('Secure, twice', $d(new Random\Randomizer(new Random\Engine\Secure())), $d(new Random\Randomizer(new Random\Engine\Secure())));
    echo "  new Randomizer() engine: ", get_class((new Random\Randomizer())->engine), "\n";
    echo "  Secure implements CryptoSafeEngine: ", var_export(new Random\Engine\Secure() instanceof Random\CryptoSafeEngine, true), "; Mt19937 does: ", var_export(new Random\Engine\Mt19937() instanceof Random\CryptoSafeEngine, true), "\n";
});
run("(5) Mt19937(seed) gives the sequence mt_srand(seed) gives mt_rand", function () {
    mt_srand(99); $a = [mt_rand(), mt_rand()];
    $r = new Random\Randomizer(new Random\Engine\Mt19937(99)); $b = [$r->nextInt(), $r->nextInt()];
    same('the first two values', $a, $b);
});
run("(6) an engine's generate() returns raw bytes; serialize exports its state, and unserialize restores a generator that continues the sequence", function () {
    $e = new Random\Engine\Xoshiro256StarStar(5);
    echo "  generate(): ", strlen($e->generate()), " bytes\n";
    $s = serialize($e);
    echo "  serialize: ", substr($s, 0, 48), "...\n";
    $next = bin2hex($e->generate());
    same('unserialize(serialize) continues with the same next value', bin2hex(unserialize($s)->generate()), $next);
    $m = new Random\Engine\Mt19937(5);
    echo "  Mt19937 __debugInfo keys: ", implode(' ', array_keys($m->__debugInfo())), "\n";
    $p = new Random\Engine\PcgOneseq128XslRr64(5); $q = new Random\Engine\PcgOneseq128XslRr64(5);
    $p->jump(3); $q->generate(); $q->generate(); $q->generate();
    same('Pcg jump(3) = three generate() calls', bin2hex($p->generate()), bin2hex($q->generate()));
    echo "  new Random\\Engine\\Secure() serialize: ";
    try { serialize(new Random\Engine\Secure()); echo "ok\n"; } catch (Throwable $t) { echo get_class($t), ": ", $t->getMessage(), "\n"; }
    $r = new Random\Randomizer(new Random\Engine\Mt19937(1)); $r->nextInt();
    $rs = serialize($r); $after = $r->nextInt();
    same('a Randomizer over Mt19937, unserialized, continues', unserialize($rs)->nextInt(), $after);
});
run("(7) lcg_value on 8.5.12, and getrandmax/mt_getrandmax", function () {
    $v = lcg_value(); echo "  lcg_value in [0,1): ", var_export($v >= 0 && $v < 1, true), "\n";
    echo "  getrandmax: ", getrandmax(), ", mt_getrandmax: ", mt_getrandmax(), "\n";
});
run("(8) uniqid: 13 hex digits of the time in seconds and microseconds; more_entropy appends a decimal from the combined LCG", function () {
    $a = uniqid(); $b = uniqid('p_', true);
    echo "  uniqid(): length ", strlen($a), ", hex: ", var_export(ctype_xdigit($a), true), "\n";
    $t = microtime(true); $u = uniqid(); $sec = hexdec(substr($u, 0, 8));
    echo "  its first 8 hex digits are the current Unix time: ", var_export(abs($sec - (int) $t) <= 1, true), "\n";
    echo "  uniqid('p_', true): length ", strlen($b), ", matches p_<13 hex><digit>.<8 digits>: ", var_export((bool) preg_match('/^p_[0-9a-f]{13}[0-9]\.[0-9]{8}$/', $b), true), "\n";
    $c = uniqid(); $d = uniqid();
    echo "  two consecutive uniqid() share their first 10 hex digits: ", var_export(substr($c, 0, 10) === substr($d, 0, 10), true), "\n";
});
run("(9) random_bytes, random_int: no seed affects them", function () {
    mt_srand(1); $a = [bin2hex(random_bytes(8)), random_int(1, PHP_INT_MAX)];
    mt_srand(1); $b = [bin2hex(random_bytes(8)), random_int(1, PHP_INT_MAX)];
    same('the same after the same mt_srand', $a, $b);
});
run("(10) gmp: gmp_random_seed makes gmp_random_bits and gmp_random_range repeat", function () {
    gmp_random_seed(42); $a = [gmp_strval(gmp_random_bits(64)), gmp_strval(gmp_random_range(0, 1000000))];
    gmp_random_seed(42); $b = [gmp_strval(gmp_random_bits(64)), gmp_strval(gmp_random_range(0, 1000000))];
    same('the same after the same seed', $a, $b);
    echo "  gmp_random exists on 8.5.12: ", var_export(function_exists('gmp_random'), true), "\n";
});
run("(11) the random errors and the IntervalBoundary enum", function () {
    echo "  IntervalBoundary cases: ", implode(' ', array_map(fn($c) => $c->name, Random\IntervalBoundary::cases())), "\n";
    try { (new Random\Randomizer())->getInt(5, 1); } catch (Throwable $t) { echo "  getInt(5, 1): ", get_class($t), "\n"; }
});
echo "done\n";
