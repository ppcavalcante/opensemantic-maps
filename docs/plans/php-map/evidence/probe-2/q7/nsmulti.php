<?php
namespace App\Sub\Deep;
use Foo\Bar, PDO;
function g12($c) { $d = new PDO('x'); }                     // L4 keep PDO: grouped use
