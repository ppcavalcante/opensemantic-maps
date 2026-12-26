<?php
// php-map P22 (C41; slice-2 review): a line that writes and reads keeps its read; only the superglobal as the written or unset base is not a point
class T {
  function t($c) {
    // ruleid: poi-php-source-http-request--superglobals-_D__SESSION
    $c[$_SESSION['k']] = 1;
    // ruleid: poi-php-source-http-request--superglobals-_D__POST
    $this->{$_POST['f']} = 1;
    // ruleid: poi-php-source-http-request--superglobals-_D__GET
    unset($c[$_GET['k']]);
    // ruleid: poi-php-source-http-request--superglobals-_D__GET
    $c[$_GET['k']] .= 'x';
    // ruleid: poi-php-source-http-request--superglobals-_D__GET
    [$c[$_GET['i']], $y] = [1, 2];
    // ruleid: poi-php-source-http-request--superglobals-_D__POST
    $_GET[$_POST['k']] = 1;
    // ruleid: poi-php-source-http-request--superglobals-_D__POST
    unset($_GET[$_POST['k']]);
  }
}
