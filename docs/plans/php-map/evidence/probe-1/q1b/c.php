<?php
namespace App;
use function Other\shell;
function g($c) {
    exec($c);       // L5 global exec (fallback), unrelated use function
}
