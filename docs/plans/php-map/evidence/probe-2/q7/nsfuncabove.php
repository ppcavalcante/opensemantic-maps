<?php
namespace App;
function exec($c) { return 1; }
function g5($c) { exec($c); }                              // L4 drop exec (App\exec above)
