<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (d) namespace App; as the first statement, no use PDO: PDO resolves to App\PDO; exec($c) stays a point, since a function rule has no guard
namespace App;
// ruleid: poi-php-sink-process-exec--standard-exec
exec($c);
new PDO($d);
