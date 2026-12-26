<?php
class Q { public readonly int $i; public function m($c) { exec($c); } }   // L2 same class as error
function f($c) { exec($c); }   // L3
