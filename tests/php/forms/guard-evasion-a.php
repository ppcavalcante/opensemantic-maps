<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (a) a global file whose block comment holds namespace X; and function exec(
/* namespace X;
   function exec($c) {} */
// ruleid: poi-php-sink-process-exec--standard-exec
exec($c);
// ruleid: poi-php-sink-sql--PDO-PDO
new PDO($d);
