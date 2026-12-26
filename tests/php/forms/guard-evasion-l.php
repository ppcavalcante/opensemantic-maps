<?php
// php-map P78 (C71, C80; slice-2 review): a use the guard must see, so PDO stays a point; case (l) a use after a block comment on its line
namespace App;
/* x */ use PDO;
// ruleid: poi-php-sink-sql--PDO-PDO
new PDO($d);
