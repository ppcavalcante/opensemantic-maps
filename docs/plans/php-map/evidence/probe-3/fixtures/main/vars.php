<?php
// L2: probe-3 fixture, superglobals and constructs
$a = $_GET['q'];                 // L3 read
$_GET['q'] = 'x';                // L4 write
$_SESSION['u'] .= 'y';           // L5 compound write
unset($_COOKIE['c']);            // L6 unset
$_POST = [];                     // L7 whole write
$b = $_SERVER['HTTP_HOST'] ?? ''; // L8 read
$_REQUEST['k'] = $_REQUEST['k'] . '1'; // L9 write and read on one line
$g = $GLOBALS['x'] ?? null;      // L10 GLOBALS
$n = $argc + count($argv);       // L11 predefined variables
foo($_FILES);                    // L12 whole read as argument
echo $a;                         // L13 echo non-literal
echo 'plain';                    // L14 echo literal
print "v=$b";                    // L15 print interpolated
include 'other.php';             // L16 include literal
require_once __DIR__ . '/x.php'; // L17 require_once constant expr
include $a;                      // L18 include variable
eval($a);                        // L19 eval
$o = `ls $a`;                    // L20 shell exec
if ($a === 'q') { exit(1); }     // L21 exit
if ($a === 'r') { die('bye'); }  // L22 die
?>
<p>inline html</p>
<?= $a ?>
<?php
function foo(mixed $x): void {}
