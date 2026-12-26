<?php
// php-map slice 14: which group-14 functions and classes the pinned PHP 8.5.12 does not define.
// Usage: $PHP_BIN -n exists14.php exists14-functions.txt exists14-classes.txt   (exists14.out holds its output)
// The lists are group 13's function rows' bare names and class, interface and enum rows' names.
foreach (file($argv[1], FILE_IGNORE_NEW_LINES) as $f) if (!function_exists($f)) echo "nofunc $f\n";
foreach (file($argv[2], FILE_IGNORE_NEW_LINES) as $c) if (!class_exists($c) && !interface_exists($c) && !enum_exists($c)) echo "noclass $c\n";
echo "checked ", count(file($argv[1])), " functions and ", count(file($argv[2])), " classes\n";
