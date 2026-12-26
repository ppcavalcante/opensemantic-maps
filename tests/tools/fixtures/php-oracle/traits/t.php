<?php
// php-map slice 3 fix round 1: a trait's uses belong to the trait's own file and line, once, whatever uses it
trait T {
  private PDO $db;
  function f($x, DOMDocument $doc) {
    exec($x);
    $this->db->query($x);
    $doc->formatOutput = true;
    return apcu_fetch($x);
  }
}
