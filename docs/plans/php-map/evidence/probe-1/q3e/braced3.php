<?php
namespace App {
    function d() { exec('z'); return new PDO('x'); }     // L3 App\PDO
}
namespace {
    function e() { exec('z'); return new PDO('x'); }     // L6 global namespace block
}
