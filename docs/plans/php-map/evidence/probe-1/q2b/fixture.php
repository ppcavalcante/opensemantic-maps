<?php
function f($DB, $db) {
    $a = $GLOBALS['x'];      // L3 hit globals-regex
    $GLOBALS['y'] = 2;       // L4 hit (write)
    $DB->query('s');         // L5 hit upper-var-regex
    $db->query('s');         // L6 miss upper-var-regex
    $s = $_SESSION['u'];     // L7
    $e = $_ENV['HOME'];      // L8
    $u = $_FILES['f']['tmp_name']; // L9
    $r = $_REQUEST['q'] . $_COOKIE['c']; // L10
    $n = $argc;              // L11
    $p = $HTTP_RAW_POST_DATA; // L12
    $q = $globals;           // L13 miss
}
