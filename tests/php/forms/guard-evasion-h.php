<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (h) a braced named namespace
namespace App {
    // ruleid: poi-php-sink-process-exec--standard-exec
    exec($c);
    new PDO($d);
}
