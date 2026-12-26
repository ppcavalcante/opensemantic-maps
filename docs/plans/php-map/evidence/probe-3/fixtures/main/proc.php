<?php
// L2: probe-3 fixture: names a disable_functions run would remove at runtime
function spawn(string $c): void
{
    $h = proc_open($c, [], $pipes);   // L5
    pcntl_exec('/bin/true');          // L6
    \pcntl_fork();                    // L7
}
