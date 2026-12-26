<?php
// php-map slice 3 fix round 6 (P42, C128): one constant name in two namespaces, and its controls, each measured first
namespace N1 {
  const X = 'php://input';
  function f1() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(X, 'r');
  }
  function f11() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(\N1\X, 'r');
  }
}
namespace {
  const GE = 'php://input';
  const GF = 'php://input';
}
namespace C5 {
  const GE = 'not';
}
namespace D5 {
  function f8() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(GE, 'r');
  }
  function f9() { // oracle: wider
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(GF, 'r');
  }
  function f10() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(\GF, 'r');
  }
}
namespace E5 {
  use const N1\X;
  use const N1\X as Y;
  function f12() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(X, 'r');
  }
  function f13() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(Y, 'r');
  }
}
namespace {
  function f14() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(GE, 'r');
  }
}
namespace N2 {
  const Z = 'not';
}
namespace E6 {
  use const N1\X as Z;
  function f15() {
    // ok: poi-php-source-http-request--stream-php_c_s_sinput
    return fopen(Z, 'r');
  }
}
