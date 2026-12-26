<?php
// php-map P25 (C24 (3), C80): static calls T::m and \T::m; new T, new \T, anonymous and declared subclasses
// ruleid: poi-php-source-env--PDO-PDO-getAvailableDrivers
function s1() { return PDO::getAvailableDrivers(); }
// ruleid: poi-php-source-env--PDO-PDO-getAvailableDrivers
function s2() { return \PDO::getAvailableDrivers(); }
// ruleid: poi-php-source-env--PDO-PDO-getAvailableDrivers
function s3() { return pdo::GETAVAILABLEDRIVERS(); }
// ok: poi-php-source-env--PDO-PDO-getAvailableDrivers
function s4() { return Thing::getAvailableDrivers(); }
// ok: poi-php-source-env--PDO-PDO-getAvailableDrivers
function s5($c) { return $c::getAvailableDrivers(); }
// ruleid: poi-php-sink-sql--PDO-PDO
function n1($d) { return new PDO($d); }
// ruleid: poi-php-sink-sql--PDO-PDO
function n2($d) { return new \PDO($d); }
// ruleid: poi-php-sink-sql--PDO-PDO
function n3($d) { return new pdo($d); }
// ruleid: poi-php-sink-sql--PDO-PDO
function n4() { return new PDO; }
// ruleid: poi-php-sink-sql--PDO-PDO
function n5($d) { return new class($d) extends PDO {}; }
// ruleid: poi-php-sink-sql--PDO-PDO
function n6($d) { return new class($d) extends \PDO {}; }
// ruleid: poi-php-sink-sql--PDO-PDO
function n7() { return new class extends PDO {}; }
// ok: poi-php-sink-sql--PDO-PDO
function n8($d) { return new Thing($d); }
// ok: poi-php-sink-sql--PDO-PDO
function n9($d) { return new PDOStatement($d); }
// ok: poi-php-sink-sql--PDO-PDO
function n10($d) { return new class($d) implements PDOI {}; }
// ruleid: poi-php-sink-sql--PDO-PDO
class K1 extends PDO {}
// ruleid: poi-php-sink-sql--PDO-PDO
class K2 extends \PDO {}
// ok: poi-php-sink-sql--PDO-PDO
class K3 extends Thing {}
