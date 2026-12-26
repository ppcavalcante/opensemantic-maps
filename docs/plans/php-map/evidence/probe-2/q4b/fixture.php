<?php
class K1 { private PDO $db;                   function f($s) { $this->db->query($s); } }      // L2 pos: typed property
class K2 { public function __construct(private PDO $db) {} function f($s) { $this->db->query($s); } } // L3 pos: promoted
class K3 { private ?PDO $db;                  function f($s) { $this->db->query($s); } }      // L4 pos: nullable
class K4 { public function __construct(private ?PDO $db) {} function f($s) { $this->db->query($s); } } // L5 pos: promoted nullable
class K5 { private Thing $db;                 function f($s) { $this->db->query($s); } }      // L6 neg: other type
class K6 { private PDO $db; private Thing $t; function f($s) { $this->t->query($s); } }      // L7 neg: other property
class K7 { private $db;                       function f($s) { $this->db->query($s); } }      // L8 neg: untyped
class K8 { private \PDO $db;                  function f($s) { $this->db->query($s); } }      // L9 pos: \PDO
class K9 { protected readonly PDO $db;        function f($s) { $this->db->query($s); } }      // L10 pos: readonly
class K10 { private PDO $a, $b;               function f($s) { $this->b->query($s); } }      // L11 pos: two names
class K11 { private PDO $db;
  function f($s) { $this->db->query($s); }     // L13 pos: multi-line class
  function g($s) { $this->other->query($s); }  // L14 neg
}
class K12 { private static PDO $db;           function f($s) { self::$db->query($s); } }     // L16 pos?: static typed property
class K13 { public function __construct(public readonly PDO $db, private Thing $t) {} function f($s) { $this->t->query($s); } } // L17 neg: promoted other
class K14 { private PDO $db; function f($s) { $this->d->query($s); $this->b->query($s); } } // L18 neg: substring names
final class K15 extends Base implements I { private PDO $db; function f($s) { $this->db->query($s); } } // L19 pos: extends/implements/final
trait T1 { private PDO $db; function f($s) { $this->db->query($s); } }  // L20 pos?: trait
class K16 { private PDO|null $db; function f($s) { $this->db->query($s); } } // L21 ?: union with null
class K17 { private PDO $db; function f($s) { $fn = fn() => $this->db->query($s); } } // L22 pos: arrow fn
class K18 { private PDO $db; function f($s) { $this->db?->query($s); } }  // L23 pos?: nullsafe
class K19 { private PDO $db; function f($s) { $this->DB->query($s); } }   // L24 neg: property names are case-sensitive
