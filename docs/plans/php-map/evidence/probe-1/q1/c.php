<?php
namespace App2;
function exec($c) { return $c; }
function h($c) {
    exec($c);    // L5 miss ideally: App2\exec user function
    \exec($c);   // L6 hit
}
