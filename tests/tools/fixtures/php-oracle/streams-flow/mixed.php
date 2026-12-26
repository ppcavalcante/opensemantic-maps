<?php
// php-map slice 3 fix round 7 (P42, C128): braced and unbraced namespaces mixed; PHPStan reports a parse error (#count error-file), the engine parses it
namespace M1;
const MX = 'php://input';
function m1() { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen(MX, 'r');
}
namespace M2 {
  function m2() { // oracle: gap
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen('php://input', 'r');
  }
}
