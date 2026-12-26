<?php
// php-map P78 (C71, C80; slice-2 review): a use the guard must see, so PDO stays a point; case (k) a use inside a braced namespace, on its line
namespace App { use PDO;
// ruleid: poi-php-sink-sql--PDO-PDO
new PDO($d); }
