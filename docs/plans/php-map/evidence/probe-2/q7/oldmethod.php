<?php
class Legacy {
    function exec($sql) { return 1; }
    function run($c) { return exec($c); }                  // L4 keep: PHP4-style method named exec, global call
}
