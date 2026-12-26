<?php
namespace App;
use PDO;
class Db { public function exec($sql) { return 1; } function run($c) { exec($c); $this->exec($c); } } // L4 keep exec($c): a method named exec is not a function
function g6($c) { exec($c); }                             // L5 keep
