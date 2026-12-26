<?php
function f($c, $obj) {
    exec($c);            // L3 hit: bare
    \exec($c);           // L4 hit: fully qualified
    EXEC($c);            // L5 hit: case-insensitive name
    Exec($c, $out);      // L6 hit
    $obj->exec($c);      // L7 miss: method
    Foo::exec($c);       // L8 miss: static method
    $obj?->exec($c);     // L9 miss: nullsafe method
    $e = 'exec'; $e($c); // L10 miss (dynamic; no pattern)
    $x = exec(...);      // L11 first-class callable
    call_user_func('exec', $c); // L12 string callable
    myexec($c);          // L13 miss
}
