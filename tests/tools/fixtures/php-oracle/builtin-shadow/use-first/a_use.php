<?php
// php-map slice 3 fix round 2 (C88): each call is the built-in's, whatever a polyfill in another file declares
function u(string $s, int $pid): void {
  mb_strcut($s, 0, 3);
  syslog(LOG_INFO, $s);
  posix_kill($pid, 0);
}
// a polyfill of a function no longer present at 8.6 runs: its call is the project's, no site
function v(array $a) {
  return each($a);
}
