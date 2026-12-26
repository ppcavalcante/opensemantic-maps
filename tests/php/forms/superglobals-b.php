<?php
// php-map P22 (C41, C63): probe-2 q2b's lines; each compound operator, list() and a reference assignment is a write
function t($v) {
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] -= 1;                   // L3 neg
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] *= 2;                   // L4 neg
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] |= 2;                   // L5 neg
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] <<= 2;                  // L6 neg
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] **= 2;                  // L7 neg
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  list($_SESSION['p'], $y) = [1, 2];     // L8 neg: list() write
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['r'] = &$v;                  // L9 neg: reference assignment
  // ruleid: poi-php-source-http-request--superglobals-_D__POST
  $_GET['x'] = $_POST['y'];              // L10 pos POST, neg GET
  // ruleid: poi-php-source-http-request--superglobals-_DGLOBALS
  $GLOBALS['g'] = $GLOBALS['h'];         // L11 pos h, neg g
  // ruleid: poi-php-source-http-request--superglobals-_D__SERVER
  $_COOKIE['c'] .= $_SERVER['QUERY_STRING']; // L12 pos SERVER, neg COOKIE
  unset($_FILES['f']);                   // L13 neg
  // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
  --$_SESSION['n'];                      // L14 ?: pre-decrement
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $a = $_SESSION['a'] = 5;               // L15 neg: chained assignment target
  // ruleid: poi-php-source-http-request--superglobals-_D__GET, poi-php-source-http-request--superglobals-_D__POST
  $_REQUEST = $_GET + $_POST;            // L16 pos GET, POST; neg REQUEST
}
