<?php
// php-map P39 (C76): the scan directory's PDO sits at a path that names jetbrains/phpstorm-stubs/PDO/, and is no stub
function u(string $s): void {
    $p = new PDO($s);
    $p->query($s);
}
