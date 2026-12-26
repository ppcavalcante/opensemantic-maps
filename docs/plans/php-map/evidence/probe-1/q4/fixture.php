<?php
function m(PDO $db, $s) {
    $db->QUERY($s);                 // L3 method name upper-case
    $db->Query($s);                 // L4
}
function z($p, $d) {
    $z = new ZipArchive();          // L7
    $z2 = new ZipArchive;           // L8 no parens
    $z3 = new \ZipArchive();        // L9
    $z->extractTo($d);              // L10 ctor-typed member
    $z2->extractTo($d);             // L11 ctor no parens
    $f = new \SplFileObject($p);    // L12
    $g = new SplFileObject($p, 'r'); // L13
    $o = new class extends Foo {};  // L14
    $o2 = new class($p) extends Foo { function x() {} };  // L15
    $o3 = new class implements Bar {};  // L16 decoy
}
class Sub extends Foo {}            // L18
class A1 { public PDO $db;    function q($s) { $this->db->query($s); } }      // L19
class A2 { protected readonly PDO $db; function q($s) { $this->db->query($s); } } // L20
class A3 { private ?PDO $db;  function q($s) { $this->db->query($s); } }      // L21
class A4 { function __construct(private PDO $db) {} function q($s) { $this->db->query($s); } } // L22
