<?php
// php-map slice 12, fix round 1: does mysqli's ssl_set open the paths it is given at the call?
// It is given paths that do not exist; no connection is made. No network.
// Usage: $PHP_BIN -n ssl-set-probe.php   (ssl-set-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: $msg\n"; return true; });
$p = '/nonexistent-ssl-set-probe';
echo "(1) mysqli::ssl_set with a key, certificate, CA file and CA directory that do not exist\n";
$m = mysqli_init();
echo "  returns: ", var_export($m->ssl_set("$p/key.pem", "$p/cert.pem", "$p/ca.pem", "$p/capath", null), true), "\n";
echo "(2) mysqli_ssl_set, the same paths\n";
$l = mysqli_init();
echo "  returns: ", var_export(mysqli_ssl_set($l, "$p/key.pem", "$p/cert.pem", "$p/ca.pem", "$p/capath", null), true), "\n";
echo "done\n";
