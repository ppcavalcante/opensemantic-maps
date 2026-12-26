<?php
function f($c) {
    exec($c);            // L3
    \EXEC($c);           // L4
    EXEC($c);            // L5
    $x = exec(...);      // L6 first-class callable
}
