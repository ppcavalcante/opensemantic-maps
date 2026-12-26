<?php
// php-map P78 (C71, C80; slice-2 review): a use the guard must see, so PDO stays a point; case (n) a second use on one line
namespace App;
use Foo\Bar; use PDO;
// ruleid: poi-php-sink-sql--PDO-PDO
new PDO($d);
