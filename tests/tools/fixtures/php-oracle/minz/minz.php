<?php
// php-map P40 (C44, C69, C89): probe-3 fixture, a project subclass of PDO
class Minz_Pdo extends PDO
{
    #[\Override]
    public function prepare(string $query, array $options = []): PDOStatement|false   // L6 override
    {
        return parent::prepare($query, $options);                                     // L8 parent:: call
    }
}

final class Repo
{
    private Minz_Pdo $pdo;
    public function __construct() { $this->pdo = new Minz_Pdo('sqlite::memory:'); }  // L15 new subclass
    public function go(): void
    {
        $this->pdo->commit();       // L18 inherited
        $this->pdo->prepare('x');   // L19 override
        $this->pdo->query('y');     // L20 inherited
    }
}
