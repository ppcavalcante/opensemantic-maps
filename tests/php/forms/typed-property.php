<?php
// php-map P26 (C64): probe-2 q4's lines; a typed or promoted property receiver, linked by name
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K1 { private PDO $db;                   function f($s) { $this->db->query($s); } }      // L2 pos: typed property
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K2 { public function __construct(private PDO $db) {} function f($s) { $this->db->query($s); } } // L3 pos: promoted
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K3 { private ?PDO $db;                  function f($s) { $this->db->query($s); } }      // L4 pos: nullable
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K4 { public function __construct(private ?PDO $db) {} function f($s) { $this->db->query($s); } } // L5 pos: promoted nullable
// ok: poi-php-sink-sql--PDO-PDO-query
class K5 { private Thing $db;                 function f($s) { $this->db->query($s); } }      // L6 neg: other type
// ok: poi-php-sink-sql--PDO-PDO-query
class K6 { private PDO $db; private Thing $t; function f($s) { $this->t->query($s); } }      // L7 neg: other property
// ok: poi-php-sink-sql--PDO-PDO-query
class K7 { private $db;                       function f($s) { $this->db->query($s); } }      // L8 neg: untyped
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K8 { private \PDO $db;                  function f($s) { $this->db->query($s); } }      // L9 pos: \PDO
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K9 { protected readonly PDO $db;        function f($s) { $this->db->query($s); } }      // L10 pos: readonly
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K10 { private PDO $a, $b;               function f($s) { $this->b->query($s); } }      // L11 pos: two names
class K11 { private PDO $db;
  // ruleid: poi-php-sink-sql--PDO-PDO-query
  function f($s) { $this->db->query($s); }     // L13 pos: multi-line class
  // ok: poi-php-sink-sql--PDO-PDO-query
  function g($s) { $this->other->query($s); }  // L14 neg
}
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K12 { private static PDO $db;           function f($s) { self::$db->query($s); } }     // L16 pos?: static typed property
// ok: poi-php-sink-sql--PDO-PDO-query
class K13 { public function __construct(public readonly PDO $db, private Thing $t) {} function f($s) { $this->t->query($s); } } // L17 neg: promoted other
// ok: poi-php-sink-sql--PDO-PDO-query
class K14 { private PDO $db; function f($s) { $this->d->query($s); $this->b->query($s); } } // L18 neg: substring names
// ruleid: poi-php-sink-sql--PDO-PDO-query
final class K15 extends Base implements I { private PDO $db; function f($s) { $this->db->query($s); } } // L19 pos: extends/implements/final
// ruleid: poi-php-sink-sql--PDO-PDO-query
trait T1 { private PDO $db; function f($s) { $this->db->query($s); } }  // L20 pos?: trait
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K16 { private PDO|null $db; function f($s) { $this->db->query($s); } } // L21 ?: union with null
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K17 { private PDO $db; function f($s) { $fn = fn() => $this->db->query($s); } } // L22 pos: arrow fn
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K18 { private PDO $db; function f($s) { $this->db?->query($s); } }  // L23 pos?: nullsafe
// ok: poi-php-sink-sql--PDO-PDO-query
class K19 { private PDO $db; function f($s) { $this->DB->query($s); } }   // L24 neg: property names are case-sensitive
