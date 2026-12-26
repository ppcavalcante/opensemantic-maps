<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (b) a nowdoc holding the same lines
$s = <<<'EOT'
namespace X;
function exec($c) {}
EOT;
// ruleid: poi-php-sink-process-exec--standard-exec
exec($c);
// ruleid: poi-php-sink-sql--PDO-PDO
new PDO($d);
