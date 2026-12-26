<?php
// php-map slice 11: the router net-probe.php runs under `php -n -S 127.0.0.1:<port>`. Logs each
// request's method and URI to $NET_PROBE_LOG and answers on 127.0.0.1 only.
file_put_contents(getenv('NET_PROBE_LOG'), $_SERVER['REQUEST_METHOD'] . ' ' . $_SERVER['REQUEST_URI'] . "\n", FILE_APPEND);
$uri = $_SERVER['REQUEST_URI'];
header('X-Probe: ' . $_SERVER['REQUEST_METHOD']);
if ($uri === '/redirect') {
    header('Location: http://127.0.0.1:1/elsewhere', true, 302);
    exit;
}
if ($uri === '/wsdl') {
    header('Content-Type: text/xml');
    echo '<not-a-wsdl/>';
    exit;
}
header('Content-Type: text/plain');
echo "hello $uri";
