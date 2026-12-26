<?php
// php-map slice 3 fix round 6 (P42, C128): one constant name declared in two files (dup-b.php), measured first
const DUP = 'php://input';
function g1() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen(DUP, 'r');
}
