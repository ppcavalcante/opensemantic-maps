<?php
class Q { public function __construct(public readonly string $s) {} }
function f($c) { exec($c); }   // L3
