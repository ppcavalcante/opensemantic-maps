<?php
// The PHP oracle's extension loader (php-map C66, C73, C94), run by PHPStan through `-a` from
// the run directory's copy, <run>/ext/bootstrap.php, before the container is built (a
// bootstrapFiles entry cannot load a rule class in 2.3.5, probe-3 §4). It loads only the
// extension under <run>/ext/src/, then, when launch.py was given --probe (tests only, C94), the
// probe copied to <run>/ext/probe.php, under the same launch line and jail.
declare(strict_types=1);

foreach (['Tsv', 'Oracle', 'Syntax', 'SiteRule'] as $name) {
    require_once __DIR__ . "/src/$name.php";
}
if (is_file(__DIR__ . '/probe.php')) {
    require __DIR__ . '/probe.php';
}
