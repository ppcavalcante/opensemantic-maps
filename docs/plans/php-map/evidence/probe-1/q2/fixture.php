<?php
function f($argv2) {
    $a = $_GET['x'];               // L3 read index
    g($_GET);                      // L4 passed as argument
    if (isset($_GET['x'])) {}      // L5 isset
    $_GET['x'] = 1;                // L6 write
    $b = $_POST['y'];              // L7 other superglobal (decoy for get-*)
    $c = $_SERVER['HTTP_HOST'];    // L8
    $d = $_SERVER["HTTP_HOST"];    // L9 double-quoted key
    $e = $_get['x'];               // L10 lower-case: a different variable in PHP
    echo htmlspecialchars($y);     // L11 metavar-X should match
    $f = $GLOBALS['_GET']['x'];    // L12 via GLOBALS
    foreach ($_GET as $k => $v) {} // L13 foreach
    $g = $_GET['a']['b'];          // L14 nested index
    $h = "q={$_GET['q']}";          // L15 interpolation
    $i = "q=$_GET[q]";             // L16 simple interpolation
}
$n = $argv[1];                     // L18 argv top-level
$m = count($argv);                 // L19
function g2() { global $argv; return $argv[0]; }   // L20
$r = file_get_contents('http://x'); $hdr = $http_response_header[0]; // L21
$_COOKIE; extract($_REQUEST);      // L22
