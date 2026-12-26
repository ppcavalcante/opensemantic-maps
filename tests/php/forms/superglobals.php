<?php
// php-map P22 (C41, C63): probe-2 q2's lines; a read is a site, a write target is not
function s($v) {
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] = 1;                    // L3 neg: write
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] .= 'x';                 // L4 neg: compound write
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  unset($_SESSION['a']);                 // L5 neg: unset
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION = [];                        // L6 neg: whole write
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] = $_SESSION['a'] + 1;   // L7 pos: read on the right
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  $x = $_SESSION['a'];                   // L8 pos: read
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  if (isset($_SESSION['a'])) {}          // L9 pos: isset
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  foreach ($_SESSION as $k => $w) {}     // L10 pos: foreach
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a']['b'] = 2;               // L11 neg: nested write
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION[] = 3;                       // L12 neg: append write
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['n'] += 1;                   // L13 neg: compound arithmetic
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['n']++;                      // L14 ?: increment (reads and writes)
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  unset($_SESSION['a'], $_SESSION['b']); // L15 neg: unset two
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  unset($_SESSION);                      // L16 neg: unset whole
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  g($_SESSION['a']);                     // L17 pos: argument
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['b'] = $_SESSION['c'] ?? 0;  // L18 pos: read on the right
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  [$_SESSION['p'], $y] = [1, 2];         // L19 neg: list-destructuring write
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] ??= 'd';                // L20 ?: null-coalescing assignment
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  $r = &$_SESSION['a'];                  // L21 ?: reference
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  return $_SESSION;                      // L22 pos
}
