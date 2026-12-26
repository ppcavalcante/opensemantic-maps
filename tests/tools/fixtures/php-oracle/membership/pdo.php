<?php
// php-map P39 (C34, C67): a corpus class named like a surface class is the corpus's: every use is shadowed
class PDO
{
    public function __construct(string $dsn) {}
    public function query(string $sql): void {}
}
function m(string $s): void {
    $p = new PDO($s);
    $p->query($s);
}
