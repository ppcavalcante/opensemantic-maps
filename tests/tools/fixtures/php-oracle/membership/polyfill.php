<?php
// php-map P39 (C88, C125 (3)): a conditional polyfill of a built-in does not run at 8.6; the call is the built-in's
if (!function_exists('str_contains')) {
    function str_contains(string $haystack, string $needle): bool { return $needle === '' || strpos($haystack, $needle) !== false; }
}
function c(string $a, string $b): bool {
    return str_contains($a, $b);
}
