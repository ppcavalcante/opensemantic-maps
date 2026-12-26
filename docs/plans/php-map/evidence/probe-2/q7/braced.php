<?php
namespace App { function g7($c) { exec($c); $d = new PDO('x'); } }   // L2 keep exec, drop PDO
namespace { function g8($c) { exec($c); $d = new PDO('x'); } }       // L3 keep both: global block
