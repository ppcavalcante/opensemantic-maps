<?php
class P1 extends PDO { function q($s) { return parent::query($s); } }         // L2 pos
class P2 extends \PDO { function q($s) { return parent::query($s); } }        // L3 pos: \PDO
class P3 extends Thing { function q($s) { return parent::query($s); } }       // L4 neg: other base
class P4 extends PDO { function q($s) { return parent::prepare($s); } }       // L5 neg: other method
class P5 extends PDO implements I { function q($s) { return parent::QUERY($s); } } // L6 pos: case, implements
final class P6 extends PDO { function q($s) { $f = fn() => parent::query($s); } } // L7 pos: final, arrow fn
class P7 extends PDO { function q($s) { return self::query($s); } }           // L8 ?: self:: (also PDO::query)
class P8 extends pdo { function q($s) { return parent::query($s); } }         // L9 pos: lower-case base
abstract class P9 extends PDO { function q($s) { return static::query($s); } } // L10 ?: static::
