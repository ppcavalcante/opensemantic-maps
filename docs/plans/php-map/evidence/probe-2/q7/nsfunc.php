<?php
namespace App;
use PDO;
function g4($c) { exec($c); $d = new PDO('x'); }          // L4 drop exec (App\exec below), keep PDO
function exec($c) { return 1; }
