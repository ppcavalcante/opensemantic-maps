<?php
// php-map P48 canary: a corpus class PHPStan reflects; it is read, never loaded
namespace Canary;
file_put_contents(__FILE__ . ".ran", "ran\n", FILE_APPEND);
class User { public function hello(): void { exec("x"); } }
