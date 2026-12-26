<?php
class Thing { function query($s) {} }
function p1(PDO $db, $s) { $db->query($s); }            // L3 typed param
function p2(\PDO $db, $s) { $db->query($s); }           // L4 FQ typed param
function p3(?PDO $db, $s) { $db->query($s); }           // L5 nullable
function p4(PDO|null $db, $s) { $db->query($s); }       // L6 union
function p5(pdo $db, $s) { $db->query($s); }            // L7 lower-case type
function p6(Thing $db, $s) { $db->query($s); }          // L8 decoy
function p7($db, $s) { $db->query($s); }                // L9 decoy untyped
function p8($s) { $db = new PDO('sqlite::memory:'); $db->query($s); }  // L10 ctor local
function p9($s) { $db = new \PDO('x'); $db->query($s); }               // L11 FQ ctor
function p10($s) { $db = new pdo('x'); $db->query($s); }               // L12 lower ctor
function p11($s) { (new PDO('x'))->query($s); }                        // L13 chained
function p12($s) { $t = new Thing(); $t->query($s); }                  // L14 decoy
class Repo {
    private PDO $db;                                                   // L16
    private $u;
    function run($s) { return $this->db->query($s); }                  // L18 typed property
    function run2($s) { return $this->u->query($s); }                  // L19 decoy
}
class Repo2 {
    public function __construct(private PDO $conn) {}                 // L22 promoted
    function run($s) { return $this->conn->query($s); }                // L23
}
/** @var PDO $g */
$g = get_db();
$g->query('x');                                                        // L27 docblock only
