<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (i) K extends App\PDO, L extends \PDO
namespace App;
// ok: poi-php-sink-sql--PDO-PDO
class K extends PDO {}
// ruleid: poi-php-sink-sql--PDO-PDO
class L extends \PDO {}
