<?php
namespace App4;
function h($c) {
    exec($c);    // L4 App4\exec declared below
}
function exec($c) { return $c; }
