<?php
// php-map slice 3 fix round 6 (P42, C128): direct operands the engine reads by position and source text, each measured first
// ok: poi-php-source-http-request--stream-php_c_s_sinput
echo file_get_contents(LATE2);
const LATE2 = 'php://input';
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
echo file_get_contents(LATE2);
function s_LF() {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(LATE3);
}
const LATE3 = 'php://input';
const LATE4 = 'php://input';
function s_LG() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(LATE4);
}
const CA1 = 'php://';
const CB1 = CA1 . 'input';
function s_CHA() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(CB1);
}
function s_CHB() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(CA1 . 'input');
}
class KW { const W = 'php://' . 'input'; function f() { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(self::W); } }
function s_ES1() {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents("php:\x2f/input");
}
function s_ES2() { // oracle: wider
  // ruleid: poi-php-source-ipc--stream-php_c_s_s
  return file_get_contents("php://\151nput");
}
function s_ES3() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents("php://input\0");
}
const ESC = "php:\x2f/input";
function s_ES4() {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(ESC);
}
function s_ES5() {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(<<<EOT
php:\x2f/input
EOT);
}
function s_ES6() {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents('php:' . "\x2f/input");
}
const CH = CB1 . 'input';
function s_CHC() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(CH);
}
function s_ES7() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(<<<EOT
php://input\0
EOT);
}
// oracle: wider
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
const SL = 'php://input'; echo file_get_contents(SL);
