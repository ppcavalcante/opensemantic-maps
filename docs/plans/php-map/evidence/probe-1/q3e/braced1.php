<?php
namespace App {
    function d() { exec('a'); return new PDO('x'); }     // L3 App\PDO
}
namespace Other {
    function e() { exec('b'); }                          // L6
}
