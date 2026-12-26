<?php
// php-map P42 (C127, slice-2 Limits 5 G1): a class-constant chain holding a stream URL is wider than the engine's propagation: no point, and the oracle counts stream-wider, not a site
class G {
  const BASE = 'php://input';
  const URL = self::BASE . '/v1';
  function g() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return file_get_contents(self::URL);
  }
  function h() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return file_get_contents(self::BASE);
  }
  // fix round 1: a local whose assignment is wider is wider too
  function k() {
    $u = self::URL;
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return file_get_contents($u);
  }
}
define('IN', 'php://input');
function f() {
  $u = IN;
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen($u, 'r');
}
// fix round 1: `.=` of literals is a form the engine propagates (measured); C128: the oracle counts it wider
function m() {
  $u = 'php://';
  $u .= 'input';
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen($u, 'r');
}
// fix round 1: the engine is flow-sensitive: a parameter reassigned a literal is a point (measured); C128: wider
function p($u) {
  $u = 'php://input';
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen($u, 'r');
}
// fix round 1: a `.=` reaches back to the write before it, here a constant the engine does not propagate
function r() {
  $u = IN;
  $u .= '/x';
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen($u, 'r');
}
