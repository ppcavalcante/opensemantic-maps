<?php
function s($p, $d) {
    $a = file_get_contents("php://input");      // L3
    $b = file_get_contents('php://input');      // L4
    $c = fopen('php://input', 'r');             // L5
    $d2 = fopen("php://stdin", 'r');            // L6 decoy for input
    $e = file_get_contents('phar://' . $p);     // L7 concat
    $f = file_get_contents("phar://$p/x.txt");  // L8 interpolated
    $g = file_get_contents(<<<EOT
php://input
EOT);                                           // L9-11 heredoc
    $h = file_get_contents(<<<'EOT'
phar://archive.phar/x
EOT);                                           // L12-14 nowdoc
    $u = 'php://input';
    $i = file_get_contents($u);                 // L16 const-prop
    $j = file_exists('phar://' . $p . '/a');    // L17 concat 3
    $k = file_get_contents('PHP://INPUT');      // L18 case variant (PHP schemes are case-insensitive)
    $l = file_get_contents('compress.zlib://' . $p); // L19
    $m = file_get_contents("phar://{$p}");      // L20 complex interpolation
    $n = file_get_contents(sprintf('phar://%s', $p)); // L21 sprintf
}
define('IN', 'php://input');
const IN2 = 'php://input';
function t() { return [file_get_contents(IN), file_get_contents(IN2)]; }   // L25 constants
class K { const U = 'php://input'; function r() { return file_get_contents(self::U); } } // L26
