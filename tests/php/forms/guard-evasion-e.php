<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (e) namespace App; with new \PDO
namespace App;
// ruleid: poi-php-sink-sql--PDO-PDO
new \PDO($d);
// ok: poi-php-sink-sql--PDO-PDO
new PDO($d);
