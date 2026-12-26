<?php
// php-map slice 3 fix round 2 (C88): guarded polyfills of built-ins, as FreshRSS lib/lib_rss.php and Cacti lib/functions.php write them
if (!function_exists('mb_strcut')) {
  function mb_strcut(string $s, int $start, ?int $length = null, ?string $enc = null): string { return substr($s, $start, $length); }
}
if (!function_exists('syslog')) {
  function syslog(int $priority, string $message): bool { return true; }
}
if (!function_exists('posix_kill')) {
  function posix_kill(int $pid, int $sig): bool { return false; }
}
if (!function_exists('each')) {
  function each(array &$a) { return false; }
}
