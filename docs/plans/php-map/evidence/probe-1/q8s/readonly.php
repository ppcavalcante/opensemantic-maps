<?php
final readonly class P { public function __construct(public readonly string $s) {} }
class Q { public readonly int $i; }
function f($c) { exec($c); }   // L4
