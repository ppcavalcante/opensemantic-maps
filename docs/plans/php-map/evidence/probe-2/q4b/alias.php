<?php
namespace App;
use PDO as Conn;
class A1 { private Conn $c; function f($s) { $this->c->query($s); } }   // L4 pos: aliased type
class A2 { private pdo $c; function f($s) { $this->c->query($s); } }    // L5 pos: lower-case
class A3 { private PDO|null $c; function f($s) { $this->c->query($s); } } // L6 pos: union with null
class A4 { private Thing $c; function f($s) { $this->c->query($s); } }  // L7 neg
