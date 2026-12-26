<?php
// php-map P24 (C24 (3), C44): typed, constructed, chained, method-result and catch receivers; method names in any case; a bases= subclass type
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f1(PDO $p, $s) { $p->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f2(PDO $p, $s) { $p->QUERY($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f3(\PDO $p, $s) { $p->Query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f4(Pdo\Mysql $p, $s) { $p->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f5(\Pdo\Sqlite $p, $s) { $p->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f6(pdo $p, $s) { $p->query($s); }
// ok: poi-php-sink-sql--PDO-PDO-query
function f7(Thing $p, $s) { $p->query($s); }
// ok: poi-php-sink-sql--PDO-PDO-query
function f8($p, $s) { $p->query($s); }
// ok: poi-php-sink-sql--PDO-PDO-query
function f9(PDO $p, $s) { $p->exec($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f10($s) { $db = new PDO('x'); $db->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f11($s) { (new PDO('x'))->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f12($s) { (new \PDO('x'))->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDOStatement-execute
function f13(PDO $db, $q) { $st = $db->prepare($q); $st->execute(); }
// ruleid: poi-php-sink-sql--PDO-PDOStatement-execute
function f14(PDO $db, $q) { $db->prepare($q)->execute(); }
// ok: poi-php-sink-sql--PDO-PDOStatement-execute
function f15(Thing $db, $q) { $st = $db->prepare($q); $st->execute(); }
// ruleid: poi-php-sink-sql--PDO-PDOStatement-execute
function f16(PDOStatement $st) { $st->EXECUTE(); }
// ruleid: poi-php-propagator-copy--Core-Exception-getMessage
function f17() { try { g(); } catch (PDOException $e) { $e->getMessage(); } }
// ruleid: poi-php-propagator-copy--Core-Exception-getMessage
function f18() { try { g(); } catch (\PDOException $e) { $e->getMessage(); } }
// ok: poi-php-propagator-copy--Core-Exception-getMessage
function f19() { try { g(); } catch (Thing $e) { $e->getMessage(); } }
// ruleid: poi-php-source-database--PDO-PDOException-errorInfo
function f20(PDOException $e) { return $e->errorInfo; }
// ok: poi-php-source-database--PDO-PDOException-errorInfo
function f21($e) { return $e->errorInfo; }
// ok: poi-php-source-database--PDO-PDOException-errorInfo
function f22(PDOException $e) { return $e->errorinfo; }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f23(PDO $p, $s) { $p?->query($s); }
