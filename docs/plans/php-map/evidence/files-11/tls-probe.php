<?php
// php-map slice 11, fix round 1: (1) whether ftp_ssl_connect accepts a self-signed certificate
// (judgement call 20); (2) fsockopen with udp://, unix://, tls:// and ssl:// addresses (the
// fsockopen note; tcp:// is net-probe.out (5)), tls:// with the default context and with
// verify_peer off through stream_context_set_default (judgement call 8).
// Usage: $PHP_BIN -n tls-probe.php D   (D an empty scratch directory; the certificate and the
// unix socket go there). Listeners on 127.0.0.1 only: tls-server.php children, stopped by PID
// with proc_terminate, and in-process UDP and unix sockets. No other network.
$dir = $argv[1];
$php = PHP_BINARY;
$key = openssl_pkey_new(['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA]);
$csr = openssl_csr_new(['commonName' => 'probe.invalid'], $key, ['digest_alg' => 'sha256']);
$crt = openssl_csr_sign($csr, null, $key, 1, ['digest_alg' => 'sha256']);
openssl_x509_export_to_file($crt, "$dir/cert.pem");
openssl_pkey_export_to_file($key, "$dir/key.pem");
function child($php, $dir, $kind) {
    $p = proc_open([$php, '-n', __DIR__ . '/tls-server.php', $dir, $kind], [1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes);
    return [$p, (int) trim(fgets($pipes[1])), $pipes];
}
function done($p, $pipes) {
    stream_set_timeout($pipes[2], 5);
    $err = stream_get_contents($pipes[2]);
    proc_terminate($p); proc_close($p);
    foreach (explode("\n", trim($err)) as $l) { echo "  $l\n"; }
}
echo "== (1) ftp_ssl_connect to a listener with a self-signed certificate (CN probe.invalid)\n";
[$p, $port, $pipes] = child($php, $dir, 'ftp');
$f = @ftp_ssl_connect('127.0.0.1', $port, 5);
echo 'ftp_ssl_connect returned: ', is_object($f) ? get_class($f) : var_export($f, true), "\n";
$ok = $f ? @ftp_login($f, 'probe', 'probe') : false;
echo 'ftp_login returned: ', var_export($ok, true), $ok ? '' : ' (' . (error_get_last()['message'] ?? '') . ')', "\n";
if ($f) { @ftp_close($f); }
done($p, $pipes);
echo "== (2) fsockopen with udp://, unix://, tls:// and ssl://\n";
$u = stream_socket_server('udp://127.0.0.1:0', $en, $es, STREAM_SERVER_BIND);
$up = parse_url('x://' . stream_socket_get_name($u, false), PHP_URL_PORT);
$h = fsockopen('udp://127.0.0.1', $up);
fwrite($h, 'ping-udp');
echo 'udp:// listener received: ', stream_socket_recvfrom($u, 64), "\n";
chdir($dir);   // a relative socket path: the scratch directory's absolute path is too long for one
$x = stream_socket_server('unix://s.sock');
$h = fsockopen('unix://s.sock');
fwrite($h, 'ping-unix');
$c = stream_socket_accept($x, 5);
echo 'unix:// listener received: ', fread($c, 64), "\n";
[$p, $port, $pipes] = child($php, $dir, 'tls');
$try = function ($what, $h) { echo $what, ': ', $h ? 'read ' . trim((string) fgets($h)) : 'false', "\n"; };
$try('fsockopen tls:// with the default context', @fsockopen('tls://127.0.0.1', $port, $en, $es, 5));
$try('fsockopen ssl:// with the default context', @fsockopen('ssl://127.0.0.1', $port, $en, $es, 5));
stream_context_set_default(['ssl' => ['verify_peer' => false, 'verify_peer_name' => false]]);
$try('fsockopen tls:// after stream_context_set_default(verify_peer false)', @fsockopen('tls://127.0.0.1', $port, $en, $es, 5));
$try('stream_socket_client tls:// after the same', @stream_socket_client("tls://127.0.0.1:$port", $en, $es, 5));
done($p, $pipes);
