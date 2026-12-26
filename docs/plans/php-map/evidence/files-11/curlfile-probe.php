<?php
// php-map slice 11, fix round 1: CURLFile's properties (the curl.* glob's reason). No network.
// Usage: $PHP_BIN -n curlfile-probe.php
foreach (['name', 'mime', 'postname'] as $p) {
    $r = new ReflectionProperty('CURLFile', $p);
    echo "CURLFile.$p public=", var_export($r->isPublic(), true), ' readonly=', var_export($r->isReadOnly(), true), "\n";
}
$f = new CURLFile('/srv/a.txt');
$f->name = '/srv/b.txt';
echo 'after $f->name = \'/srv/b.txt\': getFilename() = ', $f->getFilename(), "\n";
