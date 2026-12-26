<?php
// php-map slice 3 fix round 6 (P42, C128): the second declaration of dup-a.php's constant
const DUP = 'not';
function g2() {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen(DUP, 'r');
}
function g3() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen('php://input', 'r');
}
