<?php
// php-map P27 (C44, C64): probe-2 q6's lines; parent::m inside class $C extends T or \T
// ruleid: poi-php-sink-sql--PDO-PDO-query
class P1 extends PDO { function q($s) { return parent::query($s); } }         // L2 pos
// ruleid: poi-php-sink-sql--PDO-PDO-query
class P2 extends \PDO { function q($s) { return parent::query($s); } }        // L3 pos: \PDO
// ok: poi-php-sink-sql--PDO-PDO-query
class P3 extends Thing { function q($s) { return parent::query($s); } }       // L4 neg: other base
// ok: poi-php-sink-sql--PDO-PDO-query
class P4 extends PDO { function q($s) { return parent::prepare($s); } }       // L5 neg: other method
// ruleid: poi-php-sink-sql--PDO-PDO-query
class P5 extends PDO implements I { function q($s) { return parent::QUERY($s); } } // L6 pos: case, implements
// ruleid: poi-php-sink-sql--PDO-PDO-query
final class P6 extends PDO { function q($s) { $f = fn() => parent::query($s); } } // L7 pos: final, arrow fn
// ok: poi-php-sink-sql--PDO-PDO-query
class P7 extends PDO { function q($s) { return self::query($s); } }           // L8 ?: self:: (also PDO::query)
// ruleid: poi-php-sink-sql--PDO-PDO-query
class P8 extends pdo { function q($s) { return parent::query($s); } }         // L9 pos: lower-case base
// ok: poi-php-sink-sql--PDO-PDO-query
abstract class P9 extends PDO { function q($s) { return static::query($s); } } // L10 ?: static::
