<?php
namespace App {
    function d() { exec('a'); }               // L3
}
namespace {
    function e() { exec('b'); }               // L6 global block
}
