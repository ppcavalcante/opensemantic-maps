<?php
function f($c, $k) {
    $r = match ($k) { 1, 2 => exec($c), default => null };   // L3
    exec($c);   // L4
}
