<?php
// php-map C24 (3) (slice-2 review): with via [ctor], a local the constructor initialised is a receiver; a typed parameter is not
// ruleid: poi-php-sink-sql--PDO-PDO-query
function a($d, $s) { $db = new PDO($d); return $db->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function b($d, $s) { $db = new \PDO($d); $n = 1; return $db->QUERY($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function c($d, $s) { return (new PDO($d))->query($s); }
// ok: poi-php-sink-sql--PDO-PDO-query
function d(PDO $p, $s) { return $p->query($s); }
// ok: poi-php-sink-sql--PDO-PDO-query
function e($d, $s) { $db = new Thing($d); return $db->query($s); }
// ok: poi-php-sink-sql--PDO-PDO-query
function f($d, $s) { $db = new PDO($d); return $other->query($s); }
