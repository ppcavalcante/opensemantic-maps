<?php
final readonly class P {
    public function m($c) { exec($c); }   // L3
}
function f($c) { exec($c); }   // L5
