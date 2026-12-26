<?php
namespace App;
use PDO as Base;
class N1 extends Base { function q($s) { return parent::query($s); } }        // L4 pos: aliased base
class N2 extends PDO { function q($s) { return parent::query($s); } }         // L5 neg in PHP: App\PDO (no use)
