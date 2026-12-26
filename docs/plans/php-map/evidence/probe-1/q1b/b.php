<?php
namespace App;
use function Other\exec;
use function Other\run as other_run;
function g($c) {
    exec($c);       // L6 resolves to Other\exec
    \exec($c);      // L7 global
    Other\exec($c); // L8 relative name -> App\Other\exec in PHP
    \Other\exec($c); // L9 fully qualified
    other_run($c);  // L10
}
