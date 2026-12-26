<?php
namespace App3;
function k($c) {
    exec($c);    // L4 hit: falls back to global exec
}
