<?php
namespace App {
    function d() { return new PDO('x'); }     // L3 App\PDO
}
namespace {
    function e() { return new PDO('x'); }     // L6 global namespace block
}
