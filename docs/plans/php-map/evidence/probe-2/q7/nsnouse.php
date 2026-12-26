<?php
namespace App;
function g3($c) { exec($c); $d = new PDO('x'); }          // L3 keep exec (fallback), drop PDO (App\PDO)
