<?php
// L2: probe-3 fixture: a corpus declares the global class PDO (TPH4)
class PDO
{
    public function query(string $q): string { return $q; }   // L5
}

function use_it(): void
{
    $p = new PDO();          // L10
    $p->query('x');          // L11
    $p->commit();            // L12 not declared by the corpus class
}
