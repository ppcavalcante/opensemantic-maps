<?php
declare(strict_types=1);
namespace App;
function g10($c) { exec($c); $d = new PDO('x'); }          // L4 keep exec, drop PDO
