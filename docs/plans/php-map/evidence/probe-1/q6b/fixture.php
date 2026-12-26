<?php
function c($x, $a, $b) {
    echo $a, $b;           // L3 two args
    echo "lit";            // L4 literal only
    echo "a", $b;          // L5
    print $x;              // L6
    exit($x);              // L7
    die('m');              // L8
    exit;                  // L9
}
