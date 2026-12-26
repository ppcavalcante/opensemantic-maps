<?php
// php-map C124: mysqli::stat is a method and a property, one merged method row; both are points
// ruleid: poi-php-source-database--mysqli-mysqli-stat
function a(mysqli $m) { return $m->stat; }
// ruleid: poi-php-source-database--mysqli-mysqli-stat
function b(mysqli $m) { return $m->stat(); }
// ruleid: poi-php-source-database--mysqli-mysqli-stat
function c(\mysqli $m) { return $m->STAT(); }
// ok: poi-php-source-database--mysqli-mysqli-stat
function d(Thing $m) { return $m->stat; }
// ok: poi-php-source-database--mysqli-mysqli-stat
function e(mysqli $m) { return $m->Stat; }
// ok: poi-php-source-database--mysqli-mysqli-stat
function f($m) { return $m->stat; }
