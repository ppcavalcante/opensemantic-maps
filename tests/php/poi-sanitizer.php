<?php
// Hand-written (php-map slice 9): group 9's HTML sanitizers on the shapes a PHP program writes
// them in: htmlspecialchars with explicit flags and charset, htmlentities, and strip_tags with
// allowed tags (judgement calls 8 and 11). Slice 10 added group 10's path sanitizers: basename,
// realpath and SplFileInfo's, through `new` and a subclass-typed parameter, but not through an
// untyped receiver (judgement call 9). Slice 11 added group 11's URL encoders and the RFC 822
// address-list parser (judgement calls 11 and 16). Slice 12 added group 12's SQL escapes
// through a typed parameter, the functions and SQLite3's static call, but not an untyped
// receiver, and pg_convert; ldap_escape is no point (judgement calls 4 and 14).
function cell($v) {
  // ruleid: poi-php-sanitizer-escape-html--standard-htmlspecialchars
  $a = '<td>' . htmlspecialchars($v, ENT_QUOTES, 'UTF-8') . '</td>';
  // ruleid: poi-php-sanitizer-escape-html--standard-htmlentities
  $b = htmlentities($v);
  // ruleid: poi-php-sanitizer-escape-html--standard-strip__tags
  $c = strip_tags($v, '<b><i>');
  return [$a, $b, $c];
}

function safe_path($base, $name) {
  // ruleid: poi-php-sanitizer-path-normalize--standard-basename
  $file = basename($name);
  // ruleid: poi-php-sanitizer-path-normalize--standard-realpath
  $real = realpath($base . '/' . $file);
  $info = new SplFileInfo($real);
  // ruleid: poi-php-sanitizer-path-normalize--SPL-SplFileInfo-getRealPath
  return $info->getRealPath();
}

function entry_name(DirectoryIterator $it) {
  // ruleid: poi-php-sanitizer-path-normalize--SPL-SplFileInfo-getFilename
  return $it->getFilename();
}

function name_of($o) {
  // ok: poi-php-sanitizer-path-normalize--SPL-SplFileInfo-getFilename
  return $o->getFilename();
}

function link_for($q, $seg, $params, $ch, $addrs) {
  // ruleid: poi-php-sanitizer-encode-url--standard-urlencode
  $a = '/search?q=' . urlencode($q);
  // ruleid: poi-php-sanitizer-encode-url--standard-rawurlencode
  $b = '/files/' . rawurlencode($seg);
  // ruleid: poi-php-sanitizer-encode-url--standard-http__build__query
  $c = '/list?' . http_build_query($params);
  // ruleid: poi-php-sanitizer-encode-url--curl-curl__escape
  $d = curl_escape($ch, $q);
  // ruleid: poi-php-sanitizer-allowlist--imap-imap__rfc822__parse__adrlist
  $e = imap_rfc822_parse_adrlist($addrs, 'example.invalid');
  return [$a, $b, $c, $d, $e];
}

function sql_literals(PDO $pdo, mysqli $my, $link, $conn, $s, $table, $row, $other) {
  // ruleid: poi-php-sanitizer-escape-sql--PDO-PDO-quote
  $a = $pdo->quote($s);
  // ruleid: poi-php-sanitizer-escape-sql--mysqli-mysqli-real__escape__string
  $b = "'" . $my->real_escape_string($s) . "'";
  // ruleid: poi-php-sanitizer-escape-sql--mysqli-mysqli__real__escape__string
  $c = mysqli_real_escape_string($link, $s);
  // ruleid: poi-php-sanitizer-escape-sql--pgsql-pg__escape__literal
  $d = pg_escape_literal($conn, $s);
  // ruleid: poi-php-sanitizer-escape-sql--pgsql-pg__escape__identifier
  $e = pg_escape_identifier($conn, $table);
  // ruleid: poi-php-sanitizer-escape-sql--sqlite3-SQLite3-escapeString
  $f = "'" . SQLite3::escapeString($s) . "'";
  // ruleid: poi-php-sanitizer-escape-sql--pgsql-pg__convert
  $g = pg_convert($conn, $table, $row);
  // an untyped receiver: no point
  // ok: poi-php-sanitizer-escape-sql--PDO-PDO-quote
  $h = $other->quote($s);
  // ldap_escape is excluded: no closed facet names LDAP (judgement call 4)
  $i = ldap_escape($s, '', LDAP_ESCAPE_FILTER);
  return [$a, $b, $c, $d, $e, $f, $g, $h, $i];
}

// php-map slice 14: preg_match, anchored or not, and json_validate are allowlist checks
// (judgement calls 4 and 7).
function checks($s, $json) {
  // ruleid: poi-php-sanitizer-allowlist--pcre-preg__match
  $a = preg_match('/\A[a-z0-9_]+\z/', $s);
  // ruleid: poi-php-sanitizer-allowlist--pcre-preg__match
  $b = preg_match('/[a-z]/', $s);
  // ruleid: poi-php-sanitizer-allowlist--json-json__validate
  $c = json_validate($json);
  return [$a, $b, $c];
}

// php-map slice 15: addslashes as a (weak) SQL escape (judgement call 4), the numeric coercions
// (judgement call 5; gmp, BcMath\Number and NumberFormatter's parse, judgement calls 16, 23), the
// mb regex tests (judgement call 13) and the spoof checker (judgement call 16). A cast, an is_* or
// ctype_* check and in_array are no point (judgement calls 5-7).
function slice15_sanitizers($s, $n, NumberFormatter $fmt, Spoofchecker $sc, $list, $other) {
  // ruleid: poi-php-sanitizer-escape-sql--standard-addslashes
  $a = "'" . addslashes($s) . "'";
  // ruleid: poi-php-sanitizer-type-coerce--standard-intval
  $b = intval($n);
  // ruleid: poi-php-sanitizer-type-coerce--standard-floatval
  $c = floatval($n);
  // ruleid: poi-php-sanitizer-type-coerce--standard-settype
  settype($n, 'integer');
  // ruleid: poi-php-sanitizer-type-coerce--standard-hexdec
  $d = hexdec($s);
  // ruleid: poi-php-sanitizer-type-coerce--gmp-gmp__init
  $e = gmp_init($s);
  // ruleid: poi-php-sanitizer-type-coerce--gmp-GMP
  $f = new GMP($s);
  // ruleid: poi-php-sanitizer-type-coerce--bcmath-BcMath_x5c_Number
  $g = new BcMath\Number($s);
  // ruleid: poi-php-sanitizer-type-coerce--intl-NumberFormatter-parse
  $h = $fmt->parse($s);
  // ruleid: poi-php-sanitizer-type-coerce--intl-numfmt__parse
  $i = numfmt_parse($fmt, $s);
  // ruleid: poi-php-sanitizer-allowlist--mbstring-mb__ereg
  $j = mb_ereg('^[0-9]+$', $s);
  // ruleid: poi-php-sanitizer-allowlist--mbstring-mb__ereg__match
  $k = mb_ereg_match('[a-z]+', $s);
  // ruleid: poi-php-sanitizer-allowlist--intl-Spoofchecker-isSuspicious
  $l = $sc->isSuspicious($s);
  // ok: poi-php-sanitizer-type-coerce--standard-intval
  $m = (int) $n; // a cast, not a call: no generated form matches a cast (Limits 3), no guard of the intval rule
  // ok: poi-php-sanitizer-type-coerce--standard-intval
  $o = $other->intval($n); // a method of the same name: checks the engine's function-call matching only, no guard
  $p = is_numeric($n) && ctype_digit($s) && in_array($s, $list, true);
  return [$a, $b, $c, $d, $e, $f, $g, $h, $i, $j, $k, $l, $m, $o, $p];
}
