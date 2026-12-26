<?php
function c($x, $f, $d, $a, $b) {
    eval($x);                         // L3
    include $f;                       // L4
    include($f);                      // L5
    require_once __DIR__ . '/x.php';  // L6
    require 'y.php';                  // L7
    include_once($f);                 // L8
    $r = include $f;                  // L9 include as expression
    $o = `ls $d`;                     // L10 backticks
    $o2 = shell_exec("ls $d");        // L11
    echo $x;                          // L12
    echo $a, $b;                      // L13
    print $x;                         // L14
    print($x);                        // L15
    echo($x);                         // L16
    exit($x);                         // L17
    die('m');                         // L18
    exit;                             // L19
    die;                              // L20
    exit();                           // L21
}
