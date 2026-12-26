<?php
// L2: probe-3 fixture for TPH3: include strings PHPStan's include rule stats
function jail(): void
{
    include '/etc/hosts';                          // L5 existing file outside every allowed root
    include '/etc/no-such-file-probe3';            // L6 missing file outside
    include 'ftp://canary.invalid/x.php';          // L7 URL wrapper
    include 'phar:///nonexistent/probe3.phar/x';   // L8 phar wrapper
    include __DIR__ . '/inc.php';                  // L9 itself, inside the corpus root
}
