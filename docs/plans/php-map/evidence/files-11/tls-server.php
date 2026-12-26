<?php
// php-map slice 11, fix round 1: tls-probe.php's listener child, on 127.0.0.1 only.
// Usage: $PHP_BIN -n tls-server.php <dir with cert.pem> ftp|tls
// Prints its port, then serves: `ftp` one FTP connection: the greeting, AUTH TLS, the TLS
// handshake, then 331/230/200 replies until QUIT; `tls` four connections, each a TLS handshake
// (the server asks no client certificate) and "hello\n". Each command received and each outcome
// goes to stderr.
[$dir, $kind] = [$argv[1], $argv[2]];
$ctx = stream_context_create(['ssl' => ['local_cert' => "$dir/cert.pem", 'local_pk' => "$dir/key.pem", 'verify_peer' => false]]);
if ($kind === 'ftp') {
    $s = stream_socket_server('tcp://127.0.0.1:0', $en, $es, STREAM_SERVER_BIND | STREAM_SERVER_LISTEN, $ctx);
    echo parse_url('x://' . stream_socket_get_name($s, false), PHP_URL_PORT), "\n";
    $c = stream_socket_accept($s, 10);
    fwrite($c, "220 probe ready\r\n");
    while (($l = fgets($c)) !== false) {
        $cmd = strtoupper(strtok(trim($l), ' '));
        fwrite(STDERR, 'server got: ' . ($cmd === 'PASS' ? 'PASS <hidden>' : trim($l)) . "\n");
        if ($cmd === 'AUTH') {
            fwrite($c, "234 AUTH TLS ok\r\n");
            $ok = @stream_socket_enable_crypto($c, true, STREAM_CRYPTO_METHOD_TLS_SERVER);
            fwrite(STDERR, 'server handshake: ' . ($ok ? 'done' : 'failed: ' . (error_get_last()['message'] ?? '')) . "\n");
            if (!$ok) { break; }
            continue;
        }
        if ($cmd === 'QUIT') { fwrite($c, "221 bye\r\n"); break; }
        fwrite($c, ['USER' => "331 password\r\n", 'PASS' => "230 logged in\r\n"][$cmd] ?? "200 ok\r\n");
    }
    exit(0);
}
$s = stream_socket_server('tcp://127.0.0.1:0', $en, $es, STREAM_SERVER_BIND | STREAM_SERVER_LISTEN, $ctx);
echo parse_url('x://' . stream_socket_get_name($s, false), PHP_URL_PORT), "\n";
for ($i = 0; $i < 4; $i++) {
    $c = stream_socket_accept($s, 10);
    $ok = $c && @stream_socket_enable_crypto($c, true, STREAM_CRYPTO_METHOD_TLS_SERVER);
    $why = $ok ? 'handshake done' : 'handshake failed: ' . preg_replace('/^.*OpenSSL Error messages:\s*/s', '', error_get_last()['message'] ?? '');
    fwrite(STDERR, "server connection $i: $why\n");
    error_clear_last();
    if ($ok) { fwrite($c, "hello\n"); }
    if ($c) { fclose($c); }
}
