<?php
// php-map P39 (C47 (3)): a built-in from an out-of-scope stub directory (PECL apcu) is counted, not a site
function f(string $k) {
    return apcu_fetch($k);
}
