<?php
// php-map P27 (C64): probe-2 q6b's lines; an indirect subclass declared in the same file (line 6 there) is reached, one whose parent is in another file is not
// ok: poi-php-sink-sql--PDO-PDO-query
class D1 extends PDO { function q($s) { return $this->query($s); } }          // L2: $this in a direct subclass
// ok: poi-php-sink-sql--PDO-PDO-query
class D2 extends A { function q($s) { return $this->query($s); } }            // L3: $this in an indirect subclass (A in a.php)
// ok: poi-php-sink-sql--PDO-PDO-query
class D3 extends A { function q($s) { return parent::query($s); } }           // L4: parent:: in an indirect subclass
class A2 extends PDO {}
// ruleid: poi-php-sink-sql--PDO-PDO-query
class D4 extends A2 { function q($s) { return parent::query($s); } }          // L6: indirect, A2 in this file
