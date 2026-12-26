<?php
// php-map slice 12: when the network database and directory clients of the pinned PHP 8.5.12
// connect, and what they send, measured against a TCP recorder this script opens on 127.0.0.1
// (it accepts and reads, and never answers: no database or LDAP server runs); plus the escapes
// that need no connection. Run through net-db-probe.sh, which bounds it to 120 s.
// Usage: $PHP_BIN -n net-db-probe.php   (net-db-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: ", preg_replace('/ PID=\d+/', ' PID=<pid>', str_replace([$GLOBALS['tmp'], (string) $GLOBALS['port']], ['<tmp>', '<port>'], $msg)), "\n"; return true; });
$tmp = sys_get_temp_dir() . '/net-db-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
$port = 0;
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", str_replace([$GLOBALS['tmp'], (string) $GLOBALS['port']], ['<tmp>', '<port>'], $e->getMessage()), "\n"; } }
function recorder() {
    $s = stream_socket_server('tcp://127.0.0.1:0', $no, $err);
    $GLOBALS['port'] = (int) substr(strrchr(stream_socket_get_name($s, false), ':'), 1);
    return $s;
}
function pending($srv, $what) {   // did a connection reach the recorder? if so, what bytes came first
    $r = [$srv]; $w = $e = null;
    if (!stream_select($r, $w, $e, 0, 300000)) { echo "  after $what: no connection reached the recorder\n"; return; }
    $c = stream_socket_accept($srv, 1);
    stream_set_timeout($c, 1);
    $b = (string) fread($c, 4096);
    fclose($c);
    $show = preg_replace('/[^\x20-\x7e]+/', '.', $b);
    echo "  after $what: a connection reached the recorder; first ", strlen($b), " bytes, printable: ", $show, "\n";
}

run("(1) ldap_connect makes no connection; ldap_bind connects and sends the DN and the password in clear", function () {
    $srv = recorder();
    $l = ldap_connect("ldap://127.0.0.1:" . $GLOBALS['port']);
    echo "  ldap_connect gave ", get_debug_type($l), "\n";
    pending($srv, 'ldap_connect');
    ldap_set_option($l, LDAP_OPT_PROTOCOL_VERSION, 3);
    ldap_set_option($l, LDAP_OPT_NETWORK_TIMEOUT, 2);
    ldap_set_option($l, LDAP_OPT_TIMEOUT, 2);
    echo "  ldap_bind: ", var_export(@ldap_bind($l, 'cn=probe,dc=example,dc=invalid', 'probe-secret'), true), "\n";
    pending($srv, 'ldap_bind');
});
run("(2) pg_connect connects at the call and sends the user and database (sslmode=disable)", function () {
    $srv = recorder();
    $c = @pg_connect("host=127.0.0.1 port=" . $GLOBALS['port'] . " user=probe dbname=probedb password=probe-secret connect_timeout=2 sslmode=disable");
    echo "  pg_connect: ", var_export($c, true), "\n";
    pending($srv, 'pg_connect');
});
run("(3) mysqli_init makes no connection; mysqli_real_connect connects", function () {
    $srv = recorder();
    $m = mysqli_init();
    mysqli_report(MYSQLI_REPORT_OFF);
    pending($srv, 'mysqli_init');
    mysqli_options($m, MYSQLI_OPT_CONNECT_TIMEOUT, 1);
    mysqli_options($m, MYSQLI_OPT_READ_TIMEOUT, 1);
    echo "  mysqli_real_connect: ", var_export(@mysqli_real_connect($m, '127.0.0.1', 'probe', 'probe-secret', 'probedb', $GLOBALS['port']), true), "\n";
    pending($srv, 'mysqli_real_connect');
});
run("(4) new PDO('mysql:...') connects in the constructor", function () {
    $srv = recorder();
    ini_set('mysqlnd.net_read_timeout', '1');   // the recorder never sends the server greeting
    try { new PDO("mysql:host=127.0.0.1;port=" . $GLOBALS['port'] . ";dbname=probedb", 'probe', 'probe-secret', [PDO::ATTR_TIMEOUT => 1]); }
    catch (PDOException $e) { echo "  PDOException: ", str_replace((string) $GLOBALS['port'], '<port>', $e->getMessage()), "\n"; }
    pending($srv, 'new PDO');
});
run("(5) with no connection open, pg_escape_string and pg_unescape_bytea work, pg_escape_literal refuses", function () {
    echo "  pg_escape_string: ", pg_escape_string("it's"), "\n";
    echo "  pg_unescape_bytea(<backslash>x41): ", pg_unescape_bytea('\x41'), "\n";
    echo "  pg_escape_literal: "; var_dump(pg_escape_literal("it's"));
});
run("(6) ldap_escape: with LDAP_ESCAPE_FILTER, LDAP_ESCAPE_DN, and no flag", function () {
    $v = "a*b(c)\\d,e=f+g";
    echo "  value:  $v\n  filter: ", ldap_escape($v, '', LDAP_ESCAPE_FILTER), "\n  dn:     ", ldap_escape($v, '', LDAP_ESCAPE_DN), "\n  none:   ", ldap_escape($v), "\n";
});
run("(7) ldap_explode_dn and ldap_dn2ufn parse a DN", function () {
    echo "  ", json_encode(ldap_explode_dn('cn=a,ou=b,dc=c', 0)), " ", ldap_dn2ufn('cn=a,ou=b,dc=c'), "\n";
});
run("(8) odbc_connection_string_quote and _should_quote", function () {
    foreach (['plain', 'pa;ss', 'pa}ss'] as $v) { echo "  $v: should ", var_export(odbc_connection_string_should_quote($v), true), " -> ", odbc_connection_string_quote($v), "\n"; }
});
run("(9) mysqli_debug with an o,<file> option (this build's mysqlnd)", function () use ($tmp) {
    var_dump(mysqli_debug("d:t:o,$tmp/trace.txt"));
    echo "  trace file written: ", var_export(file_exists("$tmp/trace.txt"), true), "\n";
});
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($tmp, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST) as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($tmp);
echo "done\n";
