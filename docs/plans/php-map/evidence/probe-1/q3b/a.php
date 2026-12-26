<?php
namespace App;
use PDO;
function a1(PDO $db, $s) { $db->query($s); }           // L4 imported
function a2(\PDO $db, $s) { $db->query($s); }          // L5 FQ
function a3($s) { $db = new PDO('x'); $db->query($s); }   // L6 imported ctor
function a4($s) { $db = new \PDO('x'); $db->query($s); }  // L7 FQ ctor
