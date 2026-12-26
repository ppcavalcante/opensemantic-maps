<?php
namespace App;
use PDO;
function g2($c) { exec($c); $d = new PDO('x'); }          // L4 keep both: global exec fallback, PDO imported
