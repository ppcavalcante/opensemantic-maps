<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (g) a group use naming PDO: the guard does not fire (an over-report when Foo\PDO is not \PDO)
namespace App;
use Foo\{Bar, PDO};
// ruleid: poi-php-sink-sql--PDO-PDO
new PDO($d);
