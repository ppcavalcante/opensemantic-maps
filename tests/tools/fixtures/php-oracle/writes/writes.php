<?php
// php-map P87 (C82): a reference assignment and destructuring targets are writes, no site
function w($v, $r) {
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  $_SESSION['a'] = &$v;
  // ok: poi-php-source-http-request--superglobals-_D__SESSION
  [$_SESSION['p'], $y] = $r;
  // ok: poi-php-source-http-request--superglobals-_D__POST
  ['k' => [$_POST['x']]] = $r;
}
