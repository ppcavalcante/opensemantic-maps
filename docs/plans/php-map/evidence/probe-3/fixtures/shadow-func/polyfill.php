<?php
// L2: probe-3 fixture: a Symfony-style polyfill of str_contains, and an unguarded one of a made-up name
if (!function_exists('str_contains')) {
    function str_contains(string $haystack, string $needle): bool { return '' === $needle || false !== strpos($haystack, $needle); }   // L4
}
function str_starts_with(string $h, string $n): bool { return false; }   // L6 unguarded redeclaration of a built-in

function use_it(): void
{
    str_contains('a', 'b');      // L10
    str_starts_with('a', 'b');   // L11
}
