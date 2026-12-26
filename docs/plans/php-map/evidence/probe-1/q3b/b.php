<?php
namespace App;
function b1(PDO $db, $s) { $db->query($s); }           // L3 no import: App\PDO in PHP
function b2($s) { $db = new PDO('x'); $db->query($s); }   // L4 App\PDO
