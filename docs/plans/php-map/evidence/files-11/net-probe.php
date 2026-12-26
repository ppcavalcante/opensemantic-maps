<?php
// php-map slice 11: the network behaviour group 11's notes cite, on PHP 8.5.12, against
// listeners on 127.0.0.1 only (a `php -n -S` child running net-router.php, and UDP and TCP
// sockets this script binds). Nothing leaves the host.
// Usage, from an empty scratch directory D: $PHP_BIN -n net-probe.php D
$dir = $argv[1];
$log = "$dir/requests.log";
putenv("NET_PROBE_LOG=$log");
$s = stream_socket_server('tcp://127.0.0.1:0');
$port = (int) substr(strrchr(stream_socket_get_name($s, false), ':'), 1);
fclose($s);
$php = PHP_BINARY;
$srv = proc_open([$php, '-n', '-S', "127.0.0.1:$port", __DIR__ . '/net-router.php'], [1 => ['file', '/dev/null', 'w'], 2 => ['file', '/dev/null', 'w']], $pipes);
for ($i = 0; $i < 50 && !@fsockopen('127.0.0.1', $port); $i++) { usleep(100000); }
$base = "http://127.0.0.1:$port";
$reqs = function () use ($log) { $r = is_file($log) ? file($log, FILE_IGNORE_NEW_LINES) : []; @unlink($log); return $r; };
$show = fn ($v) => preg_replace("/Date: [^']*/", "Date: <date>", str_replace((string) $port, "P", var_export($v, true)));
echo "== (1) stream_get_transports()\n", implode(' ', stream_get_transports()), "\n";

echo "== (2) file_get_contents of an http:// URL, then http_get_last_response_headers()\n";
$body = file_get_contents("$base/a");
echo "body: ", $show($body), "\n";
echo "http_get_last_response_headers(): ", $show(http_get_last_response_headers()), "\n";
echo "requests: ", $show($reqs()), "\n";

echo "== (3) get_headers\n";
echo "returned: ", $show(get_headers("$base/b")), "\n";
echo "requests: ", $show($reqs()), "\n";

echo "== (4) curl: curl_init with a URL sends nothing; curl_exec without and with CURLOPT_RETURNTRANSFER\n";
$h = curl_init("$base/c");
usleep(300000);
echo "requests after curl_init: ", $show($reqs()), "\n";
ob_start();
$r = curl_exec($h);
$out = ob_get_clean();
echo "without RETURNTRANSFER: returned ", $show($r), ", output buffer ", $show($out), "\n";
curl_setopt($h, CURLOPT_RETURNTRANSFER, true);
echo "with RETURNTRANSFER: returned ", $show(curl_exec($h)), "\n";
echo "requests: ", $show($reqs()), "\n";
$h = curl_init("$base/redirect");
curl_setopt($h, CURLOPT_RETURNTRANSFER, true);
curl_exec($h);
$i = curl_getinfo($h);
echo "curl_getinfo after a 302: http_code ", $show($i['http_code']), ", content_type ", $show($i['content_type']), ", redirect_url ", $show($i['redirect_url']), "\n";
$reqs();

echo "== (5) fsockopen with a tcp:// host, then fwrite and fread on the stream\n";
$f = fsockopen('tcp://127.0.0.1', $port);
fwrite($f, "GET /d HTTP/1.0\r\nHost: x\r\n\r\n");
$resp = stream_get_contents($f);
echo "status line read back: ", $show(strtok($resp, "\r\n")), "\n";
echo "requests: ", $show($reqs()), "\n";

echo "== (6) SoapClient: WSDL mode fetches the WSDL at new; non-WSDL mode sends nothing at new\n";
try { new SoapClient("$base/wsdl", ['cache_wsdl' => WSDL_CACHE_NONE]); echo "constructed\n"; }
catch (Throwable $e) { echo get_class($e), " (the WSDL is not valid)\n"; }
echo "requests after new SoapClient(wsdl): ", $show($reqs()), "\n";
$c = new SoapClient(null, ['location' => "$base/soap", 'uri' => 'urn:x', 'exceptions' => true]);
usleep(300000);
echo "requests after new SoapClient(null, location): ", $show($reqs()), "\n";
try { $c->__soapCall('op', [1]); } catch (Throwable $e) { echo get_class($e), " (the reply is not SOAP)\n"; }
echo "requests after __soapCall: ", $show($reqs()), "\n";

echo "== (7) SNMP: new SNMP sends no packet; get does\n";
$u = stream_socket_server('udp://127.0.0.1:0', $en, $es, STREAM_SERVER_BIND);
$up = (int) substr(strrchr(stream_socket_get_name($u, false), ':'), 1);
stream_set_blocking($u, false);
$snmp = new SNMP(SNMP::VERSION_1, "127.0.0.1:$up", 'public', 200000, 0);
usleep(300000);
echo "bytes after new SNMP: ", strlen((string) stream_socket_recvfrom($u, 65535)), "\n";
@$snmp->get('1.3.6.1.2.1.1.1.0');
echo "bytes after SNMP::get: ", strlen((string) stream_socket_recvfrom($u, 65535)) > 0 ? '> 0' : '0', "\n";

echo "== (8) URL parsing with a base: an absolute input replaces the base host\n";
$b = new Uri\Rfc3986\Uri('https://good.example/a/');
echo "Rfc3986 new Uri('https://evil.example/x', base) host: ", (new Uri\Rfc3986\Uri('https://evil.example/x', $b))->getHost(), "\n";
echo "Rfc3986 new Uri('//evil.example/x', base) host: ", (new Uri\Rfc3986\Uri('//evil.example/x', $b))->getHost(), "\n";
echo "Rfc3986 base->resolve('//evil.example/x') host: ", $b->resolve('//evil.example/x')->getHost(), "\n";
$w = new Uri\WhatWg\Url('https://good.example/a/');
echo "WhatWg new Url('https://evil.example/x', base) host: ", (new Uri\WhatWg\Url('https://evil.example/x', $w))->getAsciiHost(), "\n";
echo "WhatWg base->resolve('//evil.example/x') host: ", $w->resolve('//evil.example/x')->getAsciiHost(), "\n";
echo "WhatWg new Url('b', base) path: ", (new Uri\WhatWg\Url('b', $w))->getPath(), "\n";

proc_terminate($srv);
proc_close($srv);
echo "done\n";
