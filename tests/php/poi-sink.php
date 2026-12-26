<?php
// Hand-written (php-map slice 8): group 8's sinks on the shapes a PHP program writes them
// in, beside the generated fixtures: include with and without a dynamic part (skip_literal
// [0], C61), reflection reached through `new` and a typed parameter but not through an
// untyped one, callables, $GLOBALS reads but not writes (C41), FFI's static calls, and a COM
// component. Slice 9 added group 9's sinks: echo, print and `<?=` with an operand that is not a
// plain quoted literal, constant propagation off (C41, C63, C81), the printf family, the dumps
// and diagnostics, readfile and highlighting, fpassthru, and header as a redirect. Slice 10
// added group 10's: the file writers and readers, a stream row at a path= argument, named or
// positional, but not at another argument, the upload move, archives opened with `new` and
// their members, the SPL file classes reached through `new`, a typed parameter and a subclass,
// but not through an untyped receiver, and the log writers (judgement calls 1-3, 5, 8). Slice 11
// added group 11's: a literal http(s):// URL at a path= argument, but not at another argument
// nor built at run time (judgement call 1), the socket openers with literal and runtime
// addresses, curl's init, exec and upload file, DNS lookups, mail, ftp, imap, SNMP through
// `new` and the functions, and SoapClient through `new` and a typed parameter, but not an
// untyped receiver (judgement calls 2, 6, 9, 13, 14). Slice 12 added group 12's: connections
// (new PDO, PDO::connect, the 8.4 driver classes, mysqli, pg_connect, oci_connect, odbc_connect,
// ldap_connect), SQL text through `new`, a typed parameter, a subclass and a producer, but not
// an untyped receiver nor a bound value, pg_query with and without its connection, the
// database files (SQLite3, Pdo\Sqlite, dba_open), loadExtension, the COPY and large-object
// file transfers, the debug writers, the LDAP operations, and a stream literal at a database
// opener's argument, which is no point, beside one at a path= argument (judgement calls 1, 3,
// 8, 9, 11, 13, 16). Fix round 1 added dba's insert, replace and delete, and ssl_set's paths
// on a typed mysqli and the function, but not an untyped receiver (judgement calls 6, 13).
function load_page($page) {
  // ruleid: poi-php-sink-code-eval--language-include
  include $page . '.php';
  // ok: poi-php-sink-code-eval--language-require__once
  require_once __DIR__ . '/lib/common.php';
  // ok: poi-php-sink-code-eval--language-include__once
  include_once 'config.php';
  // ok: poi-php-sink-code-eval--language-include
  include PLUGIN_DIR . 'menu.php';
  // ruleid: poi-php-sink-code-eval--language-require
  require dirname(__FILE__) . '/' . $page;
  // ruleid: poi-php-sink-code-eval--language-include__once
  include_once $page;
  // ruleid: poi-php-sink-code-eval--language-require__once
  require_once PLUGIN_DIR . $page;
  // ruleid: poi-php-sink-code-eval--SPL-spl__autoload__register
  spl_autoload_register(function ($c) { return null; });
  // ruleid: poi-php-sink-code-eval--language-eval
  eval($page);
}

function shell($cmd) {
  // ruleid: poi-php-sink-process-exec--standard-exec
  exec($cmd, $out);
  // ruleid: poi-php-sink-process-exec--standard-system
  system($cmd);
  // ruleid: poi-php-sink-process-exec--standard-proc__open
  $p = proc_open($cmd, [], $pipes);
  // ruleid: poi-php-sink-process-exec--language-backtick
  $x = `$cmd`;
  $safe = escapeshellarg($cmd);
  // ruleid: poi-php-sink-process-exec--pcntl-pcntl__exec
  pcntl_exec('/bin/ls', [$safe]);
  return [$out, $p, $x];
}

function reflect($cls, $name, $obj, $args) {
  // ruleid: poi-php-sink-reflection--Reflection-ReflectionMethod
  $m = new ReflectionMethod($cls, $name);
  // ruleid: poi-php-sink-reflection--Reflection-ReflectionMethod-invoke
  $m->invoke($obj);
  // ruleid: poi-php-sink-reflection--Reflection-ReflectionProperty
  $p = new ReflectionProperty($cls, $name);
  // ruleid: poi-php-sink-reflection--Reflection-ReflectionProperty-setValue
  $p->setValue($obj, $args);
  $v = $p->getValue($obj);
  $rc = new ReflectionClass($cls);
  $short = $rc->getShortName();
  // ruleid: poi-php-sink-reflection--standard-call__user__func__array
  $r = call_user_func_array([$obj, $name], $args);
  // ruleid: poi-php-sink-reflection--Core-Closure-fromCallable
  $f = Closure::fromCallable($name);
  // ruleid: poi-php-sink-reflection--standard-extract
  extract($args);
  // ruleid: poi-php-sink-reflection--standard-constant
  $c = constant($name);
  return [$v, $short, $r, $f, $c];
}

function make(ReflectionClass $rc, array $args, $name) {
  // ruleid: poi-php-sink-reflection--Reflection-ReflectionClass-getMethod
  $m = $rc->getMethod($name);
  // ruleid: poi-php-sink-reflection--Reflection-ReflectionClass-newInstanceArgs
  return [$m, $rc->newInstanceArgs($args)];
}

function untyped($prop, $factory, $router, $obj, $name, array $args) {
  // ok: poi-php-sink-reflection--Reflection-ReflectionProperty-setValue
  $prop->setValue($obj, $args);
  // ok: poi-php-sink-reflection--Reflection-ReflectionClass-newInstanceArgs
  $made = $factory->newInstanceArgs($args);
  // ok: poi-php-sink-reflection--Reflection-ReflectionClass-getMethod
  $route = $router->getMethod($name);
  return [$made, $route];
}

function globals($k) {
  // ruleid: poi-php-sink-reflection--superglobals-_DGLOBALS
  $v = $GLOBALS[$k];
  // ok: poi-php-sink-reflection--superglobals-_DGLOBALS
  $GLOBALS['last'] = 1;
  return $v;
}

function native($decl, $a, $b) {
  // ruleid: poi-php-sink-code-eval--FFI-FFI-cdef
  $ffi = FFI::cdef($decl, 'libc.so.6');
  // ruleid: poi-php-sink-reflection--FFI-FFI-memcpy
  FFI::memcpy($a, $b, 16);
  // ruleid: poi-php-sink-code-eval--com__dotnet-COM
  $shell = new COM('WScript.Shell');
  return [$ffi, $shell];
}

function session_and_log($msg) {
  // ruleid: poi-php-sink-deserialize--session-session__start
  session_start();
  // ruleid: poi-php-sink-log-write--Core-trigger__error
  trigger_error($msg, E_USER_WARNING);
}

function render_row($row, $q) {
  // ruleid: poi-php-sink-html-render--language-echo
  echo '<td>', $row['name'], '</td>';
  // ok: poi-php-sink-html-render--language-echo
  echo '<tr>', "</tr>";
  // ruleid: poi-php-sink-html-render--language-print
  print "<p>$q</p>";
  // ok: poi-php-sink-html-render--language-print
  print '<hr>';
  $label = 'Search';
  // ruleid: poi-php-sink-html-render--language-echo
  echo $label;
  // ruleid: poi-php-sink-html-render--standard-printf
  printf('<td>%s</td>', $row['id']);
  // ruleid: poi-php-sink-html-render--standard-vprintf
  vprintf('<td>%s %s</td>', [$row['a'], $row['b']]);
}

function page_template($title) {
?>
<!-- ruleid: poi-php-sink-html-render--language-echo -->
<h1><?= $title ?></h1>
<!-- ok: poi-php-sink-html-render--language-echo -->
<p><?= 'static' ?></p>
<?php
}

function debug_dump($obj) {
  // ruleid: poi-php-sink-html-render--standard-print__r
  print_r($obj);
  // ruleid: poi-php-sink-html-render--standard-print__r
  $logged = print_r($obj, true);
  // ruleid: poi-php-sink-html-render--standard-var__dump
  var_dump($obj, $logged);
  // ruleid: poi-php-sink-html-render--standard-var__export
  var_export($obj);
  // ruleid: poi-php-sink-html-render--standard-debug__zval__dump
  debug_zval_dump($obj);
  // ruleid: poi-php-sink-html-render--Core-debug__print__backtrace
  debug_print_backtrace();
  // ruleid: poi-php-sink-html-render--standard-phpinfo
  phpinfo(INFO_VARIABLES);
  // ruleid: poi-php-sink-html-render--standard-highlight__string
  highlight_string($obj->code);
}

function download($name, $fh) {
  // ruleid: poi-php-sink-file-read--standard-readfile
  readfile('/var/files/' . $name);
  // ruleid: poi-php-sink-file-read--standard-highlight__file
  highlight_file($name);
  // ruleid: poi-php-sink-file-read--standard-show__source
  show_source($name);
  // ruleid: poi-php-sink-html-render--standard-fpassthru
  fpassthru($fh);
}

function go_back($url) {
  // ruleid: poi-php-sink-redirect--standard-header
  header('Location: ' . $url);
}

function export_rows($rows, $path, $dir, $name) {
  // ruleid: poi-php-sink-file-write--standard-fopen, poi-php-sink-html-render--stream-php_c_s_soutput
  $out = fopen('php://output', 'w');
  foreach ($rows as $row) {
    // ruleid: poi-php-sink-file-write--standard-fputcsv
    fputcsv($out, $row);
  }
  // ruleid: poi-php-sink-file-write--standard-fwrite
  fwrite($out, "\n");
  // the stream URL at argument 1, not at path=0: a file-write point and no stream point
  // ruleid: poi-php-sink-file-write--standard-file__put__contents
  file_put_contents($path, 'php://output');
  // ruleid: poi-php-sink-log-write--stream-php_c_s_sstderr, poi-php-sink-file-write--standard-fopen
  $err = fopen('php://stderr', 'w');
  // ruleid: poi-php-sink-log-write--stream-php_c_s_sstdout, poi-php-sink-file-write--standard-fopen
  $log = fopen(mode: 'w', filename: 'php://stdout');
  // ruleid: poi-php-sink-file-read--standard-copy, poi-php-sink-file-write--standard-copy
  copy($path, $dir . '/backup.csv');
  // ruleid: poi-php-sink-file-write--standard-rename
  rename($path, $dir . '/' . $name);
  // ruleid: poi-php-sink-file-write--standard-unlink
  @unlink($path);
  // ruleid: poi-php-sink-file-write--standard-mkdir
  mkdir($dir . '/cache', 0700, true);
  // ruleid: poi-php-sink-file-write--standard-tempnam
  $tmp = tempnam(sys_get_temp_dir(), 'exp');
  // ruleid: poi-php-sink-file-write--SPL-SplFileObject
  $csv = new SplFileObject($tmp, 'a');
  // ruleid: poi-php-sink-file-write--SPL-SplFileObject-fwrite
  $csv->fwrite($name);
  return [$err, $log, $csv];
}

function store_upload($name) {
  // ruleid: poi-php-sink-file-write--standard-move__uploaded__file
  move_uploaded_file($_FILES['f']['tmp_name'], '/var/uploads/' . $name);
}

function unpack_plugin($tmpfile, $dir) {
  // ruleid: poi-php-sink-file-write--Phar-PharData, poi-php-sink-deserialize--Phar-PharData
  $archive = new PharData($tmpfile);
  // ruleid: poi-php-sink-file-write--Phar-PharData-extractTo
  $archive->extractTo($dir, null, true);
  // ruleid: poi-php-sink-deserialize--Phar-PharData-getMetadata
  $meta = $archive->getMetadata();
  $zip = new ZipArchive();
  // ruleid: poi-php-sink-file-write--zip-ZipArchive-open, poi-php-sink-deserialize--zip-ZipArchive-open
  if ($zip->open($tmpfile) === true) {
    // ruleid: poi-php-sink-file-write--zip-ZipArchive-extractTo
    $zip->extractTo($dir);
  }
  return $meta;
}

function open_db($db, $dsn) {
  // ok: poi-php-sink-file-write--zip-ZipArchive-open
  $db->open($dsn);
}

function list_logs(string $dir, SplFileObject $log, DirectoryIterator $it) {
  // ruleid: poi-php-sink-file-read--SPL-DirectoryIterator
  foreach (new DirectoryIterator($dir) as $entry) {}
  // ruleid: poi-php-sink-file-read--standard-scandir
  $names = scandir($dir);
  // ruleid: poi-php-sink-file-read--standard-glob
  $logs = glob($dir . '/*.log');
  // ruleid: poi-php-sink-file-write--SPL-SplFileObject-fwrite
  $log->fwrite(implode(',', $names));
  // ruleid: poi-php-sink-html-render--SPL-SplFileObject-fpassthru
  $log->fpassthru();
  // ruleid: poi-php-sink-file-read--SPL-SplFileInfo-getLinkTarget
  $target = $it->getLinkTarget();
  // ruleid: poi-php-sink-file-read--zlib-readgzfile
  readgzfile($dir . '/' . $logs[0]);
  return $target;
}

function write_any($o) {
  // ok: poi-php-sink-file-write--SPL-SplFileObject-fwrite
  $o->fwrite('x');
}

function audit($msg) {
  // ruleid: poi-php-sink-log-write--standard-error__log
  error_log('login failed for ' . $msg);
  // ruleid: poi-php-sink-log-write--standard-syslog
  syslog(LOG_WARNING, $msg);
}

function fetch_remote($url, $path, $page, $host, $port, $dns) {
  // ruleid: poi-php-sink-net-outbound--stream-https_c_s_s, poi-php-sink-file-read--standard-file__get__contents
  $feed = file_get_contents('https://example.invalid/feed.xml');
  // ruleid: poi-php-sink-net-outbound--stream-http_c_s_s, poi-php-sink-file-write--standard-fopen
  $fh = fopen("http://example.invalid/data.csv", 'r');
  // the URL at argument 1, not at path=0: a file-write point and no stream point
  // ruleid: poi-php-sink-file-write--standard-file__put__contents
  file_put_contents($path, 'https://example.invalid/');
  // a URL built at run time reaches no stream row (C90): a file-read point only
  // ruleid: poi-php-sink-file-read--standard-file__get__contents
  $doc = file_get_contents('https://docs.example.invalid/' . $page);
  // ruleid: poi-php-sink-net-outbound--stream-ftp_c_s_s, poi-php-sink-file-read--standard-file
  $lines = file('ftp://example.invalid/pub/list.txt');
  // ruleid: poi-php-sink-net-outbound--standard-fsockopen
  $sock = fsockopen("udp://$dns", 53);
  // ruleid: poi-php-sink-net-outbound--standard-fsockopen
  $tls = fsockopen('tls://example.invalid', 443);
  // ruleid: poi-php-sink-net-outbound--standard-stream__socket__client
  $c = stream_socket_client('tcp://' . $host . ':' . $port, $errno, $errstr, 5);
  // ruleid: poi-php-sink-net-outbound--standard-stream__socket__sendto
  stream_socket_sendto($c, 'ping', 0, $host);
  // ruleid: poi-php-sink-net-outbound--standard-get__headers
  $h = get_headers($url, true);
  // ruleid: poi-php-sink-file-read--standard-get__meta__tags, poi-php-sink-net-outbound--standard-get__meta__tags
  $tags = get_meta_tags($url);
  return [$feed, $fh, $doc, $lines, $sock, $tls, $h, $tags];
}

function curl_fetch($url, $body, $upload) {
  // ruleid: poi-php-sink-net-outbound--curl-curl__init
  $ch = curl_init($url);
  curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
  // ruleid: poi-php-sink-file-read--curl-CURLFile
  curl_setopt($ch, CURLOPT_POSTFIELDS, ['file' => new CURLFile($upload)]);
  curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
  // ruleid: poi-php-sink-net-outbound--curl-curl__exec
  $out = curl_exec($ch);
  // ruleid: poi-php-sink-file-read--curl-curl__file__create
  $f = curl_file_create($upload, 'text/plain');
  $mh = curl_multi_init();
  // ruleid: poi-php-sink-net-outbound--curl-curl__multi__exec
  curl_multi_exec($mh, $running);
  return [$out, $f];
}

function curl_upload($upload) {
  // ruleid: poi-php-sink-file-read--curl-CURLFile
  return new CURLFile($upload, 'application/octet-stream', 'report.csv');
}

function lookups($host, $ip) {
  // ruleid: poi-php-sink-net-outbound--standard-gethostbyname
  $a = gethostbyname($host);
  // ruleid: poi-php-sink-net-outbound--standard-gethostbyaddr
  $n = gethostbyaddr($ip);
  // ruleid: poi-php-sink-net-outbound--standard-dns__get__record
  $txt = dns_get_record($host, DNS_TXT);
  // ruleid: poi-php-sink-net-outbound--standard-checkdnsrr
  $mx = checkdnsrr($host, 'MX');
  // ruleid: poi-php-sink-net-outbound--sockets-socket__addrinfo__lookup
  $ai = socket_addrinfo_lookup($host, 'https');
  return [$a, $n, $txt, $mx, $ai];
}

function notify($to, $subject, $body, $from) {
  // ruleid: poi-php-sink-net-outbound--standard-mail, poi-php-sink-process-exec--standard-mail
  mail($to, $subject, $body, 'From: ' . $from, '-f' . $from);
  // ruleid: poi-php-sink-net-outbound--mbstring-mb__send__mail, poi-php-sink-process-exec--mbstring-mb__send__mail
  mb_send_mail($to, $subject, $body);
}

function raw_socket($host, $port, $payload) {
  $s = socket_create(AF_INET, SOCK_STREAM, SOL_TCP);
  // ruleid: poi-php-sink-net-outbound--sockets-socket__connect
  socket_connect($s, $host, $port);
  socket_write($s, $payload);
  $u = socket_create(AF_INET, SOCK_DGRAM, SOL_UDP);
  // ruleid: poi-php-sink-net-outbound--sockets-socket__sendto
  socket_sendto($u, $payload, strlen($payload), 0, $host, $port);
}

function ftp_sync($host, $remote, $local) {
  // ruleid: poi-php-sink-net-outbound--ftp-ftp__connect
  $c = ftp_connect($host, 21);
  ftp_login($c, 'anonymous', '');
  // ruleid: poi-php-sink-net-outbound--ftp-ftp__get, poi-php-sink-file-write--ftp-ftp__get
  ftp_get($c, $local, $remote, FTP_BINARY);
  // ruleid: poi-php-sink-net-outbound--ftp-ftp__put, poi-php-sink-file-read--ftp-ftp__put
  ftp_put($c, $remote . '.bak', $local, FTP_BINARY);
  // ruleid: poi-php-sink-net-outbound--ftp-ftp__delete
  ftp_delete($c, $remote);
}

function mailbox($mbox, $user, $pass, $dir, $raw) {
  // ruleid: poi-php-sink-net-outbound--imap-imap__open
  $m = imap_open($mbox, $user, $pass);
  // ruleid: poi-php-sink-file-write--imap-imap__savebody
  imap_savebody($m, $dir . '/1.eml', 1);
  // ruleid: poi-php-sink-net-outbound--imap-imap__mail__move
  imap_mail_move($m, '1:3', 'Archive');
  // ruleid: poi-php-sink-deserialize--imap-imap__rfc822__parse__headers
  return imap_rfc822_parse_headers($raw);
}

function poll_device($host, $oid, $o) {
  // ruleid: poi-php-sink-net-outbound--snmp-SNMP
  $s = new SNMP(SNMP::VERSION_2c, $host, 'public');
  // ruleid: poi-php-sink-net-outbound--snmp-SNMP-get
  $v = $s->get($oid);
  // ruleid: poi-php-sink-net-outbound--snmp-SNMP-set
  $s->set($oid, 's', 'x');
  // ok: poi-php-sink-net-outbound--snmp-SNMP-get
  $w = $o->get($oid);
  // ruleid: poi-php-sink-net-outbound--snmp-snmp2__get
  $x = snmp2_get($host, 'public', $oid);
  // ruleid: poi-php-sink-net-outbound--snmp-snmp3__walk
  $y = snmp3_walk($host, 'u', 'authPriv', 'SHA', 'a', 'AES', 'p', $oid);
  // ruleid: poi-php-sink-file-read--snmp-snmp__read__mib
  snmp_read_mib($host . '.mib');
  return [$v, $w, $x, $y];
}

function soap_call($wsdl, $op, $args, $loc, SoapClient $sc, $other) {
  // ruleid: poi-php-sink-net-outbound--soap-SoapClient
  $c = new SoapClient($wsdl, ['trace' => 1]);
  // ruleid: poi-php-sink-net-outbound--soap-SoapClient-____setLocation
  $c->__setLocation($loc);
  // ruleid: poi-php-sink-net-outbound--soap-SoapClient-____soapCall
  $r = $c->__soapCall($op, $args);
  // ruleid: poi-php-sink-net-outbound--soap-SoapClient-____doRequest
  $x = $sc->__doRequest('<x/>', $loc, 'urn:a', SOAP_1_1);
  // ok: poi-php-sink-net-outbound--soap-SoapClient-____soapCall
  $y = $other->__soapCall($op, $args);
  return [$r, $x, $y];
}

function db_writes($dsn, $user, $pass, $sql, $id, $table, $row, $path, PDO $pdo, $other) {
  // ruleid: poi-php-sink-net-outbound--PDO-PDO
  $db = new PDO($dsn, $user, $pass);
  // ruleid: poi-php-sink-sql--PDO-PDO-query
  $r = $db->query("SELECT * FROM item WHERE id = $id");
  // ruleid: poi-php-sink-sql--PDO-PDO-exec
  $pdo->exec('DELETE FROM ' . $table);
  // ruleid: poi-php-sink-sql--PDO-PDO-prepare
  $st = $pdo->prepare($sql);
  // the statement's values are bound, not SQL text: no point (judgement call 1)
  $st->execute([$id]);
  // ruleid: poi-php-sink-html-render--PDO-PDOStatement-debugDumpParams
  $st->debugDumpParams();
  // an untyped receiver, as a project's own PDO wrapper: no point
  // ok: poi-php-sink-sql--PDO-PDO-query
  $q = $other->query($sql);
  // ruleid: poi-php-sink-net-outbound--PDO-PDO-connect
  $c = PDO::connect($dsn);
  // ruleid: poi-php-sink-net-outbound--PDO-Pdo_x5c_Mysql
  $my = new Pdo\Mysql($dsn, $user, $pass);
  // ruleid: poi-php-sink-sql--PDO-PDO-query
  $my->query('SELECT * FROM ' . $table);
  // ruleid: poi-php-sink-file-write--PDO-Pdo_x5c_Sqlite
  $lite = new Pdo\Sqlite('sqlite:' . $path);
  // ruleid: poi-php-sink-code-eval--PDO-Pdo_x5c_Sqlite-loadExtension
  $lite->loadExtension($row);
  // ruleid: poi-php-sink-sql--PDO-PDO-pgsqlCopyFromFile, poi-php-sink-file-read--PDO-PDO-pgsqlCopyFromFile
  $pdo->pgsqlCopyFromFile($table, $path);
  return [$r, $q, $c];
}

function sqlite_store($path, $sql, $name, SQLite3 $typed, $other) {
  // ruleid: poi-php-sink-file-write--sqlite3-SQLite3
  $db = new SQLite3($path);
  // ruleid: poi-php-sink-sql--sqlite3-SQLite3-exec
  $db->exec($sql);
  // ruleid: poi-php-sink-sql--sqlite3-SQLite3-querySingle
  $n = $typed->querySingle("SELECT count(*) FROM t WHERE k = '$name'");
  // ruleid: poi-php-sink-code-eval--sqlite3-SQLite3-loadExtension
  $typed->loadExtension($name);
  // ok: poi-php-sink-sql--sqlite3-SQLite3-exec
  $other->exec($sql);
  // SQLite opens its file itself, not through PHP's stream wrappers (files-12/stream-probe.out
  // (1), (5)), and group 12 has no path= row: no stream point; the open's own point stays (it
  // opened a relative path https:/example.invalid/app.db, (5))
  // ruleid: poi-php-sink-file-write--sqlite3-SQLite3
  $remote = new SQLite3('https://example.invalid/app.db'); // ok: poi-php-sink-net-outbound--stream-https_c_s_s
  // at a path= argument the literal is a stream point
  // ruleid: poi-php-sink-net-outbound--stream-https_c_s_s, poi-php-sink-file-read--standard-file__get__contents
  $dump = file_get_contents('https://example.invalid/app.sql');
  return [$n, $remote, $dump];
}

function mysql_writes($host, $user, $pass, $sql, $id, $link, mysqli $my) {
  // ruleid: poi-php-sink-net-outbound--mysqli-mysqli
  $m = new mysqli($host, $user, $pass, 'app');
  // ruleid: poi-php-sink-sql--mysqli-mysqli-query
  $r = $m->query("SELECT * FROM item WHERE id = $id");
  // ruleid: poi-php-sink-sql--mysqli-mysqli-multi__query
  $my->multi_query($sql);
  // ruleid: poi-php-sink-net-outbound--mysqli-mysqli__connect
  $l = mysqli_connect($host, $user, $pass);
  // ruleid: poi-php-sink-sql--mysqli-mysqli__query
  $s = mysqli_query($l, 'DELETE FROM item WHERE id = ' . $id);
  // ruleid: poi-php-sink-sql--mysqli-mysqli__stmt
  $st = new mysqli_stmt($link, $sql);
  // ruleid: poi-php-sink-net-outbound--mysqli-mysqli__real__connect
  mysqli_real_connect($link, $host, $user, $pass);
  return [$r, $s, $st];
}

function pg_writes($cs, $sql, $id, $table, $row, $oid, $path) {
  // ruleid: poi-php-sink-net-outbound--pgsql-pg__connect
  $conn = pg_connect($cs);
  // ruleid: poi-php-sink-sql--pgsql-pg__query
  $r = pg_query($conn, "SELECT * FROM item WHERE id = $id");
  // the deprecated form with no connection: the SQL at argument 0
  // ruleid: poi-php-sink-sql--pgsql-pg__query
  $s = pg_query('SELECT 1 FROM ' . $table);
  // ruleid: poi-php-sink-sql--pgsql-pg__prepare
  pg_prepare($conn, 'q', $sql);
  // ruleid: poi-php-sink-sql--pgsql-pg__insert
  pg_insert($conn, $table, $row);
  // ruleid: poi-php-sink-file-read--pgsql-pg__lo__import
  $o = pg_lo_import($conn, $path);
  // ruleid: poi-php-sink-file-write--pgsql-pg__lo__export
  pg_lo_export($conn, $oid, $path);
  // ruleid: poi-php-sink-file-write--pgsql-pg__trace
  pg_trace($path);
  return [$r, $s, $o];
}

function other_dbs($user, $pass, $cs, $sql, $dsn, $path, $res) {
  // ruleid: poi-php-sink-net-outbound--oci8-oci__connect
  $c = oci_connect($user, $pass, $cs);
  // ruleid: poi-php-sink-sql--oci8-oci__parse
  $st = oci_parse($c, $sql);
  // ruleid: poi-php-sink-net-outbound--odbc-odbc__connect
  $o = odbc_connect($dsn, $user, $pass);
  // ruleid: poi-php-sink-sql--odbc-odbc__exec
  $r = odbc_exec($o, $sql);
  // ruleid: poi-php-sink-html-render--odbc-odbc__result__all
  odbc_result_all($res);
  // ruleid: poi-php-sink-file-write--dba-dba__open
  $d = dba_open($path, 'c', 'flatfile');
  // ruleid: poi-php-sink-file-write--dba-dba__insert
  dba_insert($user, $sql, $d);
  // ruleid: poi-php-sink-file-write--dba-dba__replace
  dba_replace($user, $sql, $d);
  // ruleid: poi-php-sink-file-write--dba-dba__delete
  dba_delete($user, $d);
  return [$st, $r, $d];
}

function db_tls_paths(mysqli $my, $link, $other, $key, $cert, $ca) {
  // ruleid: poi-php-sink-file-read--mysqli-mysqli-ssl__set
  $my->ssl_set($key, $cert, $ca, null, null);
  // ruleid: poi-php-sink-file-read--mysqli-mysqli__ssl__set
  mysqli_ssl_set($link, $key, $cert, $ca, null, null);
  // ok: poi-php-sink-file-read--mysqli-mysqli-ssl__set
  $other->ssl_set($key, $cert, $ca, null, null);
}

function directory_ops($uri, $dn, $pw, $base, $filter, $entry) {
  // ruleid: poi-php-sink-net-outbound--ldap-ldap__connect
  $l = ldap_connect($uri);
  // ruleid: poi-php-sink-net-outbound--ldap-ldap__bind
  ldap_bind($l, $dn, $pw);
  // ruleid: poi-php-sink-net-outbound--ldap-ldap__search
  $sr = ldap_search($l, $base, "(uid=$filter)");
  // ruleid: poi-php-sink-net-outbound--ldap-ldap__modify
  ldap_modify($l, $dn, $entry);
  // ruleid: poi-php-sink-net-outbound--ldap-ldap__exop__whoami
  $who = ldap_exop_whoami($l);
  return [$sr, $who];
}

// php-map slice 13: the file digests' and openssl's paths (judgement calls 3 and 6): a key or
// certificate loader's file:// argument, the exporters' and S/MIME calls' plain paths, and a
// stream literal at hash_file's path= argument but not at hash_hmac_file's key.
function key_files($path, $keyfile, $certfile, $out, $in, $ca, $key, $cert) {
  // ruleid: poi-php-sink-file-read--standard-md5__file
  $a = md5_file($path);
  // ruleid: poi-php-sink-file-read--standard-sha1__file
  $b = sha1_file($path);
  // ruleid: poi-php-sink-file-read--hash-hash__file
  $c = hash_file('sha256', $path);
  // ruleid: poi-php-sink-file-read--hash-hash__hmac__file
  $d = hash_hmac_file('sha256', $path, $key);
  $ctx = hash_init('sha256');
  // ruleid: poi-php-sink-file-read--hash-hash__update__file
  hash_update_file($ctx, $path);
  // ruleid: poi-php-sink-file-read--openssl-openssl__pkey__get__private
  $priv = openssl_pkey_get_private("file://$keyfile");
  // ruleid: poi-php-sink-file-read--openssl-openssl__x509__read
  $x = openssl_x509_read('file://' . $certfile);
  // ruleid: poi-php-sink-file-write--openssl-openssl__pkey__export__to__file
  openssl_pkey_export_to_file($priv, $out);
  // ruleid: poi-php-sink-file-write--openssl-openssl__x509__export__to__file
  openssl_x509_export_to_file($x, "$out.pem");
  // ruleid: poi-php-sink-file-read--openssl-openssl__pkcs7__sign, poi-php-sink-file-write--openssl-openssl__pkcs7__sign
  openssl_pkcs7_sign($in, $out, $cert, $priv, []);
  // ruleid: poi-php-sink-file-read--openssl-openssl__pkcs7__verify, poi-php-sink-file-write--openssl-openssl__pkcs7__verify
  $v = openssl_pkcs7_verify($in, 0, $out, [$ca]);
  // ruleid: poi-php-sink-file-read--openssl-openssl__x509__checkpurpose
  $p = openssl_x509_checkpurpose($x, X509_PURPOSE_ANY, [$ca]);
  // ruleid: poi-php-sink-file-read--hash-hash__file, poi-php-sink-net-outbound--stream-https_c_s_s
  $e = hash_file('sha256', 'https://example.invalid/release.tar.gz');
  // ruleid: poi-php-sink-file-read--hash-hash__hmac__file
  $f = hash_hmac_file('sha256', $path, 'https://example.invalid/key'); // ok: poi-php-sink-net-outbound--stream-https_c_s_s
  return [$a, $b, $c, $d, $v, $p, $e, $f];
}

// php-map slice 13 fix round 1: the signing request's readers read a file:// path (judgement call
// 16); openssl_pkcs7_verify's two-argument form writes nothing and still gets the file-write point
// (judgement call 15).
function csr_files($csrfile, $in) {
  // ruleid: poi-php-sink-file-read--openssl-openssl__csr__get__public__key
  $pk = openssl_csr_get_public_key("file://$csrfile");
  // ruleid: poi-php-sink-file-read--openssl-openssl__csr__get__subject
  $s = openssl_csr_get_subject('file://' . $csrfile);
  // ruleid: poi-php-sink-file-read--openssl-openssl__pkcs7__verify, poi-php-sink-file-write--openssl-openssl__pkcs7__verify
  $v = openssl_pkcs7_verify($in, PKCS7_NOVERIFY);
  return [$pk, $s, $v];
}

// php-map slice 14: group 14's decoders and loaders (judgement calls 1, 3, 5, 12 and 19):
// unserialize, json_decode and unpack; the XML loaders through `new`, a static call, a qualified
// name and a typed parameter, but not an untyped receiver; a literal URL at a
// path loader's path= argument, but not at loadXML's text; XInclude, the validators and the
// writers; XSLT and the PHP-function registrations (judgement calls 9 and 10); xml_parse, tidy,
// parse_ini_file and XMLWriter's file.
function decode_inputs($bytes, $json, $bin) {
  // ruleid: poi-php-sink-deserialize--standard-unserialize
  $a = unserialize($bytes);
  // ruleid: poi-php-sink-deserialize--json-json__decode
  $b = json_decode($json, true);
  // ruleid: poi-php-sink-deserialize--standard-unpack
  $c = unpack('Nlen/nport', $bin);
  return [$a, $b, $c];
}

function xml_loads($xml, $path, $xsd, $out, $other, Dom\XMLDocument $typed) {
  $d = new DOMDocument();
  // ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
  $d->loadXML($xml, LIBXML_NOENT);
  // ruleid: poi-php-sink-deserialize--dom-DOMDocument-load, poi-php-sink-file-read--dom-DOMDocument-load
  $d->load($path);
  // ruleid: poi-php-sink-deserialize--dom-DOMDocument-load, poi-php-sink-file-read--dom-DOMDocument-load, poi-php-sink-net-outbound--stream-https_c_s_s
  $d->load('https://example.invalid/feed.xml');
  // ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
  $d->loadXML('https://example.invalid/feed.xml'); // ok: poi-php-sink-net-outbound--stream-https_c_s_s
  // ruleid: poi-php-sink-file-read--dom-DOMDocument-xinclude
  $d->xinclude();
  // ruleid: poi-php-sink-file-read--dom-DOMDocument-schemaValidate
  $d->schemaValidate($xsd);
  // ruleid: poi-php-sink-file-read--dom-DOMDocument-validate
  $d->validate();
  // ruleid: poi-php-sink-file-write--dom-DOMDocument-save
  $d->save($out);
  // an untyped receiver: no point
  // ok: poi-php-sink-deserialize--dom-DOMDocument-loadXML
  $other->loadXML($xml);
  // ruleid: poi-php-sink-deserialize--SimpleXML-simplexml__load__string
  $s = simplexml_load_string($xml);
  // ruleid: poi-php-sink-deserialize--SimpleXML-simplexml__load__file, poi-php-sink-file-read--SimpleXML-simplexml__load__file, poi-php-sink-net-outbound--stream-https_c_s_s
  $f = simplexml_load_file('https://example.invalid/feed.xml');
  // ruleid: poi-php-sink-deserialize--SimpleXML-SimpleXMLElement, poi-php-sink-file-read--SimpleXML-SimpleXMLElement
  $e = new SimpleXMLElement($path, 0, true);
  // ruleid: poi-php-sink-file-write--SimpleXML-SimpleXMLElement-asXML
  $s->asXML($out);
  // ruleid: poi-php-sink-deserialize--dom-Dom_x5c_XMLDocument-createFromString
  $n = \Dom\XMLDocument::createFromString($xml);
  // ruleid: poi-php-sink-deserialize--dom-Dom_x5c_HTMLDocument-createFromFile, poi-php-sink-file-read--dom-Dom_x5c_HTMLDocument-createFromFile
  $h = Dom\HTMLDocument::createFromFile($path);
  // ruleid: poi-php-sink-file-read--dom-Dom_x5c_XMLDocument-xinclude
  $typed->xinclude();
  // ruleid: poi-php-sink-deserialize--xmlreader-XMLReader-open, poi-php-sink-file-read--xmlreader-XMLReader-open
  $r = XMLReader::open($path);
  return [$s, $f, $e, $n, $h, $r];
}

function markup(Dom\Element $el, $html, Dom\DocumentFragment $frag) {
  // ruleid: poi-php-sink-deserialize--dom-Dom_x5c_Element-innerHTML
  $el->innerHTML = $html;
  // ruleid: poi-php-sink-deserialize--dom-Dom_x5c_Element-insertAdjacentHTML
  $el->insertAdjacentHTML(Dom\AdjacentPosition::BeforeEnd, $html);
  // ruleid: poi-php-sink-deserialize--dom-Dom_x5c_DocumentFragment-appendXml
  $frag->appendXml($html);
}

function transform(XSLTProcessor $p, DOMDocument $xsl, DOMDocument $doc, $out, $prof, $any) {
  // ruleid: poi-php-sink-reflection--xsl-XSLTProcessor-registerPHPFunctions
  $p->registerPHPFunctions();
  // ruleid: poi-php-sink-code-eval--xsl-XSLTProcessor-importStylesheet, poi-php-sink-file-read--xsl-XSLTProcessor-importStylesheet
  $p->importStylesheet($xsl);
  // ruleid: poi-php-sink-file-write--xsl-XSLTProcessor-setProfiling
  $p->setProfiling($prof);
  // ruleid: poi-php-sink-template-render--xsl-XSLTProcessor-transformToUri, poi-php-sink-file-read--xsl-XSLTProcessor-transformToUri, poi-php-sink-file-write--xsl-XSLTProcessor-transformToUri
  $p->transformToUri($doc, $out);
  $x = new DOMXPath($doc);
  // ruleid: poi-php-sink-reflection--dom-DOMXPath-registerPhpFunctions
  $x->registerPhpFunctions();
  // a project object's method of the same name, on an untyped receiver: no point
  // ok: poi-php-sink-reflection--dom-DOMXPath-registerPhpFunctions
  $any->registerPhpFunctions();
  // ruleid: poi-php-sink-template-render--xsl-XSLTProcessor-transformToXml, poi-php-sink-file-read--xsl-XSLTProcessor-transformToXml
  return $p->transformToXml($doc);
}

function other_formats($data, $path, $cfg, $out) {
  $p = xml_parser_create();
  // ruleid: poi-php-sink-deserialize--xml-xml__parse
  xml_parse($p, $data, true);
  // ruleid: poi-php-sink-file-read--tidy-tidy__parse__file, poi-php-sink-deserialize--tidy-tidy__parse__file
  $t = tidy_parse_file($path, $cfg);
  // ruleid: poi-php-sink-file-read--tidy-tidy, poi-php-sink-deserialize--tidy-tidy
  $u = new tidy($path);
  // ruleid: poi-php-sink-file-read--standard-parse__ini__file
  $ini = parse_ini_file($path, true);
  $w = new XMLWriter();
  // ruleid: poi-php-sink-file-write--xmlwriter-XMLWriter-openUri
  $w->openUri($out);
  return [$t, $u, $ini];
}

// php-map slice 15: compact by a variable name (judgement call 10), the SPL containers'
// unserialize through a typed parameter and `new`, but not an untyped receiver (judgement call 11),
// mb_ereg_replace (judgement call 13), bindtextdomain and ResourceBundle (judgement calls 17, 21),
// gd's loaders, writers and fonts (judgement calls 18-20), and enchant's and pspell's dictionary
// files (judgement call 22). The array callbacks and array_search are no point (judgement calls 7, 8).
// Fix round 1: ResourceBundle::getLocales and resourcebundle_locales (judgement call 17), and the
// word-list files both read and written (judgement call 22).
function slice15_sinks($name, $data, ArrayObject $ao, SplObjectStorage $st, $other, $re, $rep, $s, $dir, $path, $out, $font, $png, $broker, $cfg, $words) {
  // ruleid: poi-php-sink-reflection--standard-compact
  $v = compact($name);
  // ruleid: poi-php-sink-deserialize--SPL-ArrayObject-unserialize
  $ao->unserialize($data);
  // ruleid: poi-php-sink-deserialize--SPL-SplObjectStorage-unserialize
  $st->unserialize($data);
  $it = new ArrayIterator([]);
  // ruleid: poi-php-sink-deserialize--SPL-ArrayIterator-unserialize
  $it->unserialize($data);
  $ll = new SplDoublyLinkedList();
  // ruleid: poi-php-sink-deserialize--SPL-SplDoublyLinkedList-unserialize
  $ll->unserialize($data);
  // an untyped receiver: no point
  // ok: poi-php-sink-deserialize--SPL-ArrayObject-unserialize
  $other->unserialize($data);
  // ruleid: poi-php-sink-code-eval--mbstring-mb__ereg__replace
  $r = mb_ereg_replace($re, $rep, $s);
  // ruleid: poi-php-sink-code-eval--mbstring-mb__eregi__replace
  $q = mb_eregi_replace($re, $rep, $s);
  // ruleid: poi-php-sink-file-read--gettext-bindtextdomain
  bindtextdomain('messages', $dir);
  // ruleid: poi-php-sink-file-read--intl-ResourceBundle-create
  $b = ResourceBundle::create($name, $dir);
  // ruleid: poi-php-sink-file-read--intl-ResourceBundle
  $c = new ResourceBundle($name, $dir);
  // ruleid: poi-php-sink-file-read--intl-resourcebundle__create
  $d = resourcebundle_create($name, $dir);
  // ruleid: poi-php-sink-file-read--intl-ResourceBundle-getLocales
  $loc = ResourceBundle::getLocales($dir);
  // ruleid: poi-php-sink-file-read--intl-resourcebundle__locales
  $loc2 = resourcebundle_locales($dir);
  // ruleid: poi-php-sink-file-read--gd-imagecreatefrompng, poi-php-sink-deserialize--gd-imagecreatefrompng
  $im = imagecreatefrompng($path);
  // ruleid: poi-php-sink-file-read--gd-imagecreatefromjpeg, poi-php-sink-deserialize--gd-imagecreatefromjpeg
  $jp = imagecreatefromjpeg($path);
  // ruleid: poi-php-sink-deserialize--gd-imagecreatefromstring
  $st2 = imagecreatefromstring($png);
  // ruleid: poi-php-sink-file-write--gd-imagepng
  imagepng($im, $out);
  // ruleid: poi-php-sink-file-write--gd-imagejpeg
  imagejpeg($im, $out, 90);
  // ruleid: poi-php-sink-file-read--gd-imagettftext, poi-php-sink-deserialize--gd-imagettftext
  imagettftext($im, 9, 0, 4, 20, 0, $font, $s);
  // ruleid: poi-php-sink-file-read--gd-imageftbbox, poi-php-sink-deserialize--gd-imageftbbox
  $box = imageftbbox(9, 0, $font, $s);
  // ruleid: poi-php-sink-file-read--gd-imageloadfont, poi-php-sink-deserialize--gd-imageloadfont
  $f = imageloadfont($font);
  // ok: poi-php-sink-file-write--gd-imagepng
  imagestring($im, 1, 5, 5, $s, 0); // a different name: checks the engine's name matching only, no guard of the writer rule
  // ruleid: poi-php-sink-file-read--enchant-enchant__broker__set__dict__path
  enchant_broker_set_dict_path($broker, ENCHANT_MYSPELL, $dir);
  // ruleid: poi-php-sink-file-read--enchant-enchant__broker__request__pwl__dict, poi-php-sink-file-write--enchant-enchant__broker__request__pwl__dict
  $pwl = enchant_broker_request_pwl_dict($broker, $path);
  // ruleid: poi-php-sink-file-read--pspell-pspell__config__personal, poi-php-sink-file-write--pspell-pspell__config__personal
  pspell_config_personal($cfg, $path);
  // ruleid: poi-php-sink-file-read--pspell-pspell__config__repl, poi-php-sink-file-write--pspell-pspell__config__repl
  pspell_config_repl($cfg, $path);
  // ruleid: poi-php-sink-file-read--pspell-pspell__new__personal, poi-php-sink-file-write--pspell-pspell__new__personal
  $words2 = pspell_new_personal($path, 'en');
  // ruleid: poi-php-sink-file-read--pspell-pspell__config__dict__dir
  pspell_config_dict_dir($cfg, $dir);
  // ruleid: poi-php-sink-file-write--pspell-pspell__save__wordlist
  pspell_save_wordlist($words);
  // a callback named by a string is no point (judgement call 8)
  $m = array_map('trim', [$s]);
  return [$v, $r, $q, $b, $c, $d, $loc, $loc2, $jp, $st2, $box, $f, $pwl, $words2, $m];
}
