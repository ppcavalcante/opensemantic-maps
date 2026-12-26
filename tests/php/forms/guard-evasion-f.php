<?php
// php-map P78 (C71, C80; probe-6 §2): file text cannot hide a point; case (f) a licence docblock naming namespace Foo;, declare and a // comment before namespace App\Db;
/**
 * Licence: part of the Foo project; see namespace Foo; for the rest.
 */
declare(strict_types=1);
// the database layer
namespace App\Db;
// ruleid: poi-php-sink-process-exec--standard-exec
exec($c);
new PDO($d);
