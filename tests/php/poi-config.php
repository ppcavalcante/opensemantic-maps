<?php
// Hand-written (php-map slice 8): group 8's config points: process credentials, the
// session cookie's attributes, the execution time limit and a System V object's mode
// (judgement calls 12 and 18). Slice 9 added group 9's: cookies set positionally and with an
// options array, and a response header (header is also sink/redirect, judgement call 2).
// Slice 10 added group 10's: the file mode, owner and umask. Slice 11 added group 11's TLS
// points: a stream context and its setters, crypto on a connected stream, an explicit-TLS ftp
// connection, and a literal ssl://, tls:// or tlsv1.x:// address at a path= argument, but
// not at another argument nor built at run time (judgement calls 1, 8, 15). Slice 12 added
// group 12's: mysqli's TLS files through a typed parameter and the function, and LDAP's StartTLS;
// an LDAP option set by constant is no point (judgement calls 6 and 7).
function drop_privileges($uid, $gid) {
  // ruleid: poi-php-config-permission--posix-posix__setgid
  posix_setgid($gid);
  // ruleid: poi-php-config-permission--posix-posix__setuid
  posix_setuid($uid);
}

function setup() {
  // ruleid: poi-php-config-cookie--session-session__set__cookie__params
  session_set_cookie_params(['secure' => true, 'httponly' => true, 'samesite' => 'Lax']);
  // ruleid: poi-php-config-header--standard-set__time__limit
  set_time_limit(0);
  ini_set('max_execution_time', '0');
  // ruleid: poi-php-config-permission--shmop-shmop__open
  $seg = shmop_open(0xff3, 'c', 0644, 100);
  return $seg;
}

function login_cookie($token) {
  // ruleid: poi-php-config-cookie--standard-setcookie
  setcookie('sid', $token, ['secure' => true, 'httponly' => true, 'samesite' => 'Strict']);
  // ruleid: poi-php-config-cookie--standard-setrawcookie
  setrawcookie('pref', rawurlencode($token), 0, '/');
  // ruleid: poi-php-config-header--standard-header
  header("Content-Security-Policy: default-src 'self'");
}

function publish($path) {
  // ruleid: poi-php-config-permission--standard-umask
  $old = umask(0002);
  // ruleid: poi-php-config-permission--standard-chmod
  chmod($path, 0644);
  // ruleid: poi-php-config-permission--standard-chown
  chown($path, 'www-data');
  return $old;
}

function tls_settings($host, $addr, $ctx, $sock) {
  // ruleid: poi-php-config-tls--standard-stream__context__create
  $c = stream_context_create(['ssl' => ['verify_peer' => false, 'verify_peer_name' => false]]);
  // ruleid: poi-php-config-tls--standard-stream__context__set__option
  stream_context_set_option($ctx, 'ssl', 'allow_self_signed', true);
  // ruleid: poi-php-config-tls--standard-stream__socket__enable__crypto
  stream_socket_enable_crypto($sock, true, STREAM_CRYPTO_METHOD_TLSv1_0_CLIENT);
  // ruleid: poi-php-config-tls--ftp-ftp__ssl__connect
  $f = ftp_ssl_connect($host);
  // ruleid: poi-php-config-tls--stream-tls_c_s_s
  $a = stream_socket_client('tls://example.invalid:443', $errno, $errstr, 5, STREAM_CLIENT_CONNECT, $c);
  // ruleid: poi-php-config-tls--stream-tlsv1-0_c_s_s
  $b = fsockopen('tlsv1.0://example.invalid', 443);
  // ruleid: poi-php-config-tls--stream-ssl_c_s_s
  $s = stream_socket_server('ssl://0.0.0.0:8443', $errno, $errstr);
  // the address at argument 1, not at path=0: no stream point
  // ok: poi-php-config-tls--stream-tls_c_s_s
  file_put_contents($addr, 'tls://example.invalid:443');
  // an address built at run time reaches no stream row (C90)
  // ok: poi-php-config-tls--stream-tls_c_s_s
  $d = stream_socket_client("tls://$host:443");
  return [$c, $f, $a, $b, $s, $d];
}

function db_tls(mysqli $my, $link, $ldap, $key, $cert, $ca) {
  // ruleid: poi-php-config-tls--mysqli-mysqli-ssl__set
  $my->ssl_set($key, $cert, $ca, null, null);
  // ruleid: poi-php-config-tls--mysqli-mysqli__ssl__set
  mysqli_ssl_set($link, $key, $cert, $ca, null, null);
  // ruleid: poi-php-config-tls--ldap-ldap__start__tls
  ldap_start_tls($ldap);
  // an option constant no form reads: no point (judgement call 6)
  ldap_set_option($ldap, LDAP_OPT_X_TLS_REQUIRE_CERT, LDAP_OPT_X_TLS_NEVER);
}

// php-map slice 14: XSLTProcessor's security preferences through a typed parameter
// (judgement call 6).
function xsl_prefs(XSLTProcessor $p) {
  // ruleid: poi-php-config-permission--xsl-XSLTProcessor-setSecurityPrefs
  $p->setSecurityPrefs(XSL_SECPREF_NONE);
}
