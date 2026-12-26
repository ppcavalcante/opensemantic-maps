<?php
namespace App;
use function Other\exec;
function g($c) {
    exec($c);    // L5 miss ideally: imported Other\exec
    \exec($c);   // L6 hit: global exec
}
