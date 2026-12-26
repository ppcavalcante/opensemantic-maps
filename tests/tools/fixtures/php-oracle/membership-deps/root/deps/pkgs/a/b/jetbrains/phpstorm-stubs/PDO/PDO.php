<?php
// php-map P39 (C76): a dependency's copy of a stub path; its PDO must not count as the built-in
class PDO
{
    public function __construct(string $dsn) {}
    public function query(string $sql): void {}
}
