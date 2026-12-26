<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (c) a braced global namespace block after a braced named one
namespace A {}
// ruleid: poi-php-sink-process-exec--standard-exec, poi-php-sink-sql--PDO-PDO
namespace { exec($c); new PDO($d); }
