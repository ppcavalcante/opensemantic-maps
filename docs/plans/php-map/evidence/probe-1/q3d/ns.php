<?php
namespace App;
use function Other\run as other_run;
function c($c) { other_run($c); }             // L4 aliased use function
function d() { return new PDO('x'); }         // L5 App\PDO (no use)
