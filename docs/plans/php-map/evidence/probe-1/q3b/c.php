<?php
namespace App;
use PDO as Conn;
function c1(Conn $db, $s) { $db->query($s); }          // L4 alias
function c2($s) { $db = new Conn('x'); $db->query($s); }  // L5 alias ctor
