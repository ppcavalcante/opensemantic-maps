<?php
// php-map P28 (C41, C43; probe-1 §6): probe-1 q6's lines; eval, include and require without skip_literal, the backtick operator, and exit/die as one construct
function c($x, $f, $d, $a, $b) {
    // ruleid: poi-php-sink-code-eval--language-eval
    eval($x);                         // L3
    // ruleid: poi-php-sink-code-eval--language-include
    include $f;                       // L4
    // ruleid: poi-php-sink-code-eval--language-include
    include($f);                      // L5
    // ruleid: poi-php-sink-code-eval--language-require__once
    require_once __DIR__ . '/x.php';  // L6
    // ruleid: poi-php-sink-code-eval--language-require
    require 'y.php';                  // L7
    // ruleid: poi-php-sink-code-eval--language-include__once
    include_once($f);                 // L8
    // ruleid: poi-php-sink-code-eval--language-include
    $r = include $f;                  // L9 include as expression
    // ruleid: poi-php-sink-process-exec--language-backtick
    $o = `ls $d`;                     // L10 backticks
    $o2 = shell_exec("ls $d");        // L11
    echo $x;                          // L12
    echo $a, $b;                      // L13
    print $x;                         // L14
    print($x);                        // L15
    echo($x);                         // L16
    // ruleid: poi-php-sink-process-exec--language-exit
    exit($x);                         // L17
    // ruleid: poi-php-sink-process-exec--language-exit
    die('m');                         // L18
    // ruleid: poi-php-sink-process-exec--language-exit
    exit;                             // L19
    // ruleid: poi-php-sink-process-exec--language-exit
    die;                              // L20
    // ruleid: poi-php-sink-process-exec--language-exit
    exit();                           // L21
}
