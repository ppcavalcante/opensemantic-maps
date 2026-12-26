<?php
// php-map P48 (C31, TPH1) canary: must never run; it writes autoload_real.php.ran beside itself if it does
file_put_contents(__FILE__ . ".ran", "ran\n", FILE_APPEND);
fwrite(STDERR, "CANARY RAN: vendor/composer/autoload_real.php\n");
