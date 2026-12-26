<?php
class DT2 { static function createFromFormat($f, $v) {} }
function s1($v) {
    DateTime::createFromFormat('Y', $v);     // L4
    \DateTime::createFromFormat('Y', $v);    // L5
    datetime::createFromFormat('Y', $v);     // L6 lower-case class
    DateTime::CREATEFROMFORMAT('Y', $v);     // L7 upper-case method
    DT2::createFromFormat('Y', $v);          // L8 decoy
    $c = 'DateTime'; $c::createFromFormat('Y', $v); // L9 dynamic
}
function e1() {
    try { x(); } catch (Exception $e) { echo $e->getMessage(); }    // L12
    try { x(); } catch (\Exception $e) { echo $e->getMessage(); }   // L13
    try { x(); } catch (Exception $e) { echo $e->getMessage(); } finally { y(); }  // L14
    try { x(); } catch (TypeError | Exception $e) { echo $e->getMessage(); }  // L15 multi-catch
}
function e2(Exception $e) { return $e->getMessage(); }            // L17
function e3(PDOException $p) { return $p->errorInfo; }            // L18
function e4($o) { return $o->errorInfo; }                         // L19 untyped
class R { private PDO $db; private $u;
  function q($s) { return $this->db->query($s); }                 // L21
  function q2($s) { return $this->u->query($s); }                 // L22 decoy
}
