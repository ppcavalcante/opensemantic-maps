<?php
// php-map P26 (C64; slice-2 adversarial B1): a typed or promoted property with an initialiser or a default
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D1 { private ?PDO $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D2 { public function __construct(private ?PDO $pdo = null) {} function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D3 { private static ?PDO $inst = null; static function q($s) { return self::$inst->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D4 { private PDO|null $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D5 { private ?PDO $pdo; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D6 { protected \PDO $pdo = X; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D7 { public function __construct(private PDO $pdo = new PDO('x')) {} function q($s) { return $this->pdo->query($s); } }
// ok: poi-php-sink-sql--PDO-PDO-query
class D8 { private ?Thing $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ok: poi-php-sink-sql--PDO-PDO-query
class D9 { private ?PDO $pdo = null; function q($s) { return $this->other->query($s); } }
// ok: poi-php-sink-sql--PDO-PDO-query
class D10 { public function __construct(private ?Thing $pdo = null) {} function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D11 { var ?PDO $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D12 { public readonly ?PDO $pdo; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D13 { private null|PDO $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D14 { private null|PDO $pdo; function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D15 { public function __construct(private null|PDO $pdo = null) {} function q($s) { return $this->pdo->query($s); } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D16 { private PDO | null $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ok: poi-php-sink-sql--PDO-PDO-query
class D17 { private null|Thing $pdo = null; function q($s) { return $this->pdo->query($s); } }
// ok: poi-php-sink-sql--PDO-PDO-query
class D18 { private null|PDOX $pdo; function q($s) { return $this->pdo->query($s); } }
