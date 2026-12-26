<?php
// Hand-written (php-map slice 8): group 8's sources on the shapes a PHP program writes
// them in, beside the generated fixtures. $_SERVER carries two labels (judgement call 2);
// the exec family's output is source/ipc (judgement call 4); a write target, a compound
// assignment and a longer name are no point (C41; the name regex is anchored). Slice 10 added
// group 10's: the file and stream readers, php://stdin, a directory listing, an archive's
// member names and content through `new` and a chain, but not through an untyped receiver,
// and EXIF tags (judgement calls 2, 5 and 15). Slice 11 added group 11's: a response read
// back through a literal http(s):// URL at a path= argument (not at another argument), curl's
// response and transfer info, get_headers, DNS records, socket and stream reads, ftp listings,
// IMAP bodies, SNMP values through `new` and the functions, and SoapClient's responses through
// `new` but not an untyped receiver (judgement calls 1, 2, 13, 14). Slice 12 added group 12's:
// rows fetched through a typed parameter and a producer but not an untyped receiver, the
// procedural fetches, a NOTIFY payload, querySingle, a BLOB stream, LDAP entries and the
// whoami identity, and a dba value (judgement calls 2, 11, 13, 15, 17).
function request_line() {
  // ruleid: poi-php-source-http-request--superglobals-_D__SERVER, poi-php-source-env--superglobals-_D__SERVER
  $uri = $_SERVER['REQUEST_URI'];
  // ok: poi-php-source-http-request--superglobals-_D__SERVER
  $_SERVER['HTTPS'] = 'on';
  // ruleid: poi-php-source-http-request--superglobals-_D__FILES
  $name = $_FILES['upload']['name'];
  // ruleid: poi-php-source-http-request--filter-filter__input
  $q = filter_input(INPUT_GET, 'q');
  // ruleid: poi-php-source-http-request--standard-getallheaders
  $h = getallheaders();
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput, poi-php-source-file-read--standard-file__get__contents
  $body = file_get_contents('php://input');
  return [$uri, $name, $q, $h, $body];
}

function cli_main($argv_rest) {
  // ruleid: poi-php-source-cli-arg--superglobals-_Dargv
  $first = $argv[1] ?? '';
  // ok: poi-php-source-cli-arg--superglobals-_Dargv
  $argv ??= [];
  // ok: poi-php-source-cli-arg--superglobals-_Dargv
  $tail = $argv_rest;
  // ruleid: poi-php-source-cli-arg--standard-getopt
  $opts = getopt('v', ['path:']);
  // ruleid: poi-php-source-env--standard-getenv
  $home = getenv('HOME');
  // ruleid: poi-php-source-env--superglobals-_D__ENV
  $path = $_ENV['PATH'];
  // ruleid: poi-php-source-ipc--readline-readline
  $line = readline('> ');
  return [$first, $tail, $opts, $home, $path, $line];
}

function child_output($cmd) {
  // ruleid: poi-php-source-ipc--standard-exec
  $last = exec($cmd, $lines);
  // ruleid: poi-php-source-ipc--standard-shell__exec
  $all = shell_exec($cmd);
  // ruleid: poi-php-source-ipc--language-backtick
  $ls = `ls -l`;
  passthru($cmd);
  return [$last, $lines, $all, $ls];
}

function fetched($url) {
  // ruleid: poi-php-source-file-read--standard-file__get__contents
  $page = file_get_contents($url);
  // ruleid: poi-php-source-network--superglobals-_Dhttp__response__header
  $headers = $http_response_header;
  return [$page, $headers];
}

function ipc($key) {
  $shm = shm_attach($key);
  // ruleid: poi-php-source-ipc--sysvshm-shm__get__var
  $v = shm_get_var($shm, 1);
  return $v;
}

function read_inputs($path, $dir, $h) {
  // ruleid: poi-php-source-file-read--standard-file__get__contents
  $conf = file_get_contents($path);
  // ruleid: poi-php-source-file-read--standard-fgets
  while (($line = fgets($h)) !== false) {}
  // ruleid: poi-php-source-file-read--standard-fgetcsv
  $row = fgetcsv($h, 0, ',');
  // ruleid: poi-php-source-file-read--standard-fread
  $chunk = fread($h, 8192);
  // ruleid: poi-php-source-file-read--standard-stream__get__contents
  $rest = stream_get_contents($h);
  // ruleid: poi-php-source-file-read--standard-scandir
  $names = scandir($dir);
  // ruleid: poi-php-source-ipc--stream-php_c_s_sstdin
  $in = fopen('php://stdin', 'r');
  // ruleid: poi-php-source-file-read--SPL-DirectoryIterator
  foreach (new DirectoryIterator($dir) as $entry) {}
  $zip = new ZipArchive();
  $zip->open($path);
  // ruleid: poi-php-source-file-read--zip-ZipArchive-getNameIndex
  $name = $zip->getNameIndex(0);
  // ruleid: poi-php-source-file-read--zip-ZipArchive-getFromName
  $body = $zip->getFromName($name);
  // ruleid: poi-php-source-file-read--SPL-SplFileObject-fgets
  $first = (new SplFileObject($path))->fgets();
  // ruleid: poi-php-source-file-read--exif-exif__read__data
  $tags = exif_read_data($path);
  return [$conf, $row, $chunk, $rest, $names, $in, $body, $first, $tags];
}

function read_any($o) {
  // ok: poi-php-source-file-read--zip-ZipArchive-getFromName
  return $o->getFromName('x');
}

function remote_reads($url, $path, $host, $oid, $other) {
  // ruleid: poi-php-source-network--stream-https_c_s_s, poi-php-source-file-read--standard-file__get__contents
  $feed = file_get_contents('https://example.invalid/feed.xml');
  // the URL at argument 1, not at path=0: no stream point
  // ok: poi-php-source-network--stream-https_c_s_s
  file_put_contents($path, 'https://example.invalid/');
  $ch = curl_init($url);
  // ruleid: poi-php-source-network--curl-curl__exec
  $body = curl_exec($ch);
  // ruleid: poi-php-source-network--curl-curl__getinfo
  $type = curl_getinfo($ch, CURLINFO_CONTENT_TYPE);
  // ruleid: poi-php-source-network--curl-curl__multi__getcontent
  $more = curl_multi_getcontent($ch);
  // ruleid: poi-php-source-network--standard-get__headers
  $h = get_headers($url, true);
  // ruleid: poi-php-source-network--standard-http__get__last__response__headers
  $last = http_get_last_response_headers();
  // ruleid: poi-php-source-network--standard-dns__get__record
  $txt = dns_get_record($host, DNS_TXT);
  return [$feed, $body, $type, $more, $h, $last, $txt];
}

function socket_reads($sock, $stream) {
  // ruleid: poi-php-source-network--sockets-socket__read
  $a = socket_read($sock, 2048);
  // ruleid: poi-php-source-network--sockets-socket__recv
  socket_recv($sock, $b, 2048, 0);
  // ruleid: poi-php-source-network--sockets-socket__recvfrom
  socket_recvfrom($sock, $c, 512, 0, $from, $port);
  // ruleid: poi-php-source-network--standard-stream__socket__recvfrom
  $d = stream_socket_recvfrom($stream, 1500, 0, $peer);
  return [$a, $b, $c, $d];
}

function mail_reads($ftp, $imap, $n) {
  // ruleid: poi-php-source-network--ftp-ftp__nlist
  $names = ftp_nlist($ftp, '.');
  // ruleid: poi-php-source-network--imap-imap__fetchbody
  $part = imap_fetchbody($imap, $n, '1');
  // ruleid: poi-php-source-network--imap-imap__headerinfo
  $hdr = imap_headerinfo($imap, $n);
  return [$names, $part, $hdr];
}

function device_reads($host, $oid, $o) {
  $s = new SNMP(SNMP::VERSION_1, $host, 'public');
  // ruleid: poi-php-source-network--snmp-SNMP-walk
  $tree = $s->walk($oid);
  // ok: poi-php-source-network--snmp-SNMP-walk
  $other = $o->walk($oid);
  // ruleid: poi-php-source-network--snmp-snmpget
  $v = snmpget($host, 'public', $oid);
  // ruleid: poi-php-source-network--snmp-snmp3__get
  $w = snmp3_get($host, 'u', 'authNoPriv', 'SHA', 'a', '', '', $oid);
  return [$tree, $other, $v, $w];
}

function soap_reads($wsdl, $op, $args, $other) {
  $c = new SoapClient($wsdl, ['trace' => 1]);
  // ruleid: poi-php-source-network--soap-SoapClient-____soapCall
  $r = $c->__soapCall($op, $args);
  // ruleid: poi-php-source-network--soap-SoapClient-____getLastResponse
  $xml = $c->__getLastResponse();
  // ok: poi-php-source-network--soap-SoapClient-____getLastResponse
  $y = $other->__getLastResponse();
  return [$r, $xml, $y];
}

function db_reads(PDO $pdo, PDOStatement $st, mysqli $my, mysqli_result $res, SQLite3 $lite, $link, $conn, $other) {
  $q = $pdo->query('SELECT name FROM users');
  // ruleid: poi-php-source-database--PDO-PDOStatement-fetchAll
  $rows = $q->fetchAll();
  // ruleid: poi-php-source-database--PDO-PDOStatement-fetch
  $one = $st->fetch(PDO::FETCH_ASSOC);
  // ruleid: poi-php-source-database--PDO-PDOStatement-fetchObject
  $obj = $st->fetchObject('User');
  // an untyped receiver, as a project's own statement wrapper: no point
  // ok: poi-php-source-database--PDO-PDOStatement-fetch
  $x = $other->fetch();
  // ruleid: poi-php-source-database--mysqli-mysqli__result-fetch__assoc
  $a = $res->fetch_assoc();
  $r2 = $my->query('SELECT 1');
  // ruleid: poi-php-source-database--mysqli-mysqli__result-fetch__row
  $b = $r2->fetch_row();
  // ruleid: poi-php-source-database--mysqli-mysqli__fetch__assoc
  $c = mysqli_fetch_assoc(mysqli_query($link, 'SELECT 1'));
  // ruleid: poi-php-source-database--pgsql-pg__fetch__all
  $d = pg_fetch_all(pg_query($conn, 'SELECT 1'));
  // ruleid: poi-php-source-database--pgsql-pg__get__notify
  $n = pg_get_notify($conn);
  $lr = $lite->query('SELECT 1');
  // ruleid: poi-php-source-database--sqlite3-SQLite3Result-fetchArray
  $e = $lr->fetchArray();
  // ruleid: poi-php-source-database--sqlite3-SQLite3-querySingle
  $f = $lite->querySingle('SELECT v FROM kv', true);
  // ruleid: poi-php-source-database--sqlite3-SQLite3-openBlob
  $blob = $lite->openBlob('files', 'data', 1);
  return [$rows, $one, $obj, $x, $a, $b, $c, $d, $n, $e, $f, $blob];
}

function other_reads($oci, $odbc, $ldap, $base, $filter, $path) {
  // ruleid: poi-php-source-database--oci8-oci__fetch__array
  $a = oci_fetch_array($oci);
  // ruleid: poi-php-source-database--odbc-odbc__fetch__array
  $b = odbc_fetch_array($odbc);
  // ruleid: poi-php-source-network--ldap-ldap__get__entries
  $c = ldap_get_entries($ldap, ldap_search($ldap, $base, $filter));
  // ruleid: poi-php-source-network--ldap-ldap__exop__whoami
  $who = ldap_exop_whoami($ldap);
  // ruleid: poi-php-source-file-read--dba-dba__fetch
  $v = dba_fetch('k', dba_open($path, 'r', 'flatfile'));
  return [$a, $b, $c, $who, $v];
}

// php-map slice 14: parse_ini_file's settings, and the files XInclude and tidy_repair_file read;
// the decoders carry their sink half only (judgement call 2).
function included($path) {
  $d = new DOMDocument();
  // ruleid: poi-php-source-file-read--dom-DOMDocument-xinclude
  $d->xinclude();
  // ruleid: poi-php-source-file-read--standard-parse__ini__file
  $ini = parse_ini_file($path);
  // ruleid: poi-php-source-file-read--tidy-tidy__repair__file
  $r = tidy_repair_file($path);
  return [$ini, $r];
}

// php-map slice 14, fix round 1: the path loaders' result carries the content read
// (judgement call 20), through `new`, a method on a made object, a static call and a
// function; the text loaders and an untyped receiver carry none.
function loaded_files($path, $xml, $other) {
  $d = new DOMDocument();
  // ruleid: poi-php-source-file-read--dom-DOMDocument-load
  $d->load($path);
  // ruleid: poi-php-source-file-read--dom-DOMDocument-loadHTMLFile
  $d->loadHTMLFile($path);
  // ok: poi-php-source-file-read--dom-DOMDocument-load
  $d->loadXML($xml); // a different name: checks the engine's name matching, no guard of the load rule
  // ok: poi-php-source-file-read--dom-DOMDocument-load
  $other->load($path);
  // ruleid: poi-php-source-file-read--SimpleXML-simplexml__load__file
  $a = simplexml_load_file($path);
  // ok: poi-php-source-file-read--SimpleXML-simplexml__load__file
  $b = simplexml_load_string($xml); // a different name: checks the engine's name matching only
  // ruleid: poi-php-source-file-read--SimpleXML-SimpleXMLElement
  $c = new SimpleXMLElement($path, 0, true);
  // ruleid: poi-php-source-file-read--SimpleXML-SimpleXMLIterator
  $e = new SimpleXMLIterator($path, 0, true);
  // ruleid: poi-php-source-file-read--dom-Dom_x5c_XMLDocument-createFromFile
  $f = Dom\XMLDocument::createFromFile($path);
  // ruleid: poi-php-source-file-read--dom-Dom_x5c_HTMLDocument-createFromFile
  $g = \Dom\HTMLDocument::createFromFile($path);
  // ok: poi-php-source-file-read--dom-Dom_x5c_XMLDocument-createFromFile
  $h = Dom\XMLDocument::createFromString($xml); // a different name: checks the engine's name matching only
  // ruleid: poi-php-source-file-read--xmlreader-XMLReader-open
  $r = XMLReader::open($path);
  // ruleid: poi-php-source-file-read--xmlreader-XMLReader-fromUri
  $s = XMLReader::fromUri($path);
  // ruleid: poi-php-source-file-read--tidy-tidy
  $t = new tidy($path);
  // `new tidy()` reads nothing, but a point cannot tell it from the file form (judgement call 12)
  // ruleid: poi-php-source-file-read--tidy-tidy
  $u = new tidy();
  // ruleid: poi-php-source-file-read--tidy-tidy-parseFile
  $u->parseFile($path);
  // ruleid: poi-php-source-file-read--tidy-tidy__parse__file
  $v = tidy_parse_file($path);
  $j = new JsonIncrementalParser();
  // ruleid: poi-php-source-file-read--json-JsonIncrementalParser-parseFile
  $j->parseFile($path);
  return [$d, $a, $b, $c, $e, $f, $g, $h, $r, $s, $t, $u, $v, $j];
}

// php-map slice 15: a ResourceBundle's resources and gd's loaded images are the file's content
// (judgement calls 17, 18); fix round 1: so are getLocales' locale names (judgement call 17).
function slice15_sources($name, $dir, $path) {
  // ruleid: poi-php-source-file-read--intl-ResourceBundle-create
  $b = ResourceBundle::create($name, $dir);
  // ruleid: poi-php-source-file-read--intl-ResourceBundle
  $c = new ResourceBundle($name, $dir);
  // ruleid: poi-php-source-file-read--intl-ResourceBundle-getLocales
  $l = ResourceBundle::getLocales($dir);
  // ruleid: poi-php-source-file-read--intl-resourcebundle__locales
  $l2 = resourcebundle_locales($dir);
  // ruleid: poi-php-source-file-read--gd-imagecreatefromgif
  $im = imagecreatefromgif($path);
  // ruleid: poi-php-source-file-read--gd-imagecreatefromwebp
  $w = imagecreatefromwebp($path);
  // ok: poi-php-source-file-read--gd-imagecreatefromgif
  $t = imagecreatetruecolor(10, 10); // a different name: checks the engine's name matching only, no guard of the loader rule
  return [$b, $c, $l, $l2, $im, $w, $t];
}
