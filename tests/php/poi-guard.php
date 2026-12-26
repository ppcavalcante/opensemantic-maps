<?php
// Hand-written (php-map slice 12): group 12's guards on the shapes a PHP program writes them
// in: an LDAP bind checking a user's password (judgement call 12), and SQLite's authorizer on
// SQLite3 and Pdo\Sqlite, through `new` and a typed parameter but not an untyped receiver
// (judgement call 10).
function check_password($ldap, $dn, $pw, $mech, $authc) {
  // ruleid: poi-php-guard-authn--ldap-ldap__bind
  $ok = ldap_bind($ldap, $dn, $pw);
  // ruleid: poi-php-guard-authn--ldap-ldap__sasl__bind
  $ok2 = ldap_sasl_bind($ldap, null, $pw, $mech, null, $authc);
  return $ok && $ok2;
}

function restrict(SQLite3 $typed, $path, $other) {
  $policy = fn($action, ...$args) => $action === SQLite3::READ ? SQLite3::DENY : SQLite3::OK;
  // ruleid: poi-php-guard-authz--sqlite3-SQLite3-setAuthorizer
  $typed->setAuthorizer($policy);
  $p = new Pdo\Sqlite('sqlite:' . $path);
  // ruleid: poi-php-guard-authz--PDO-Pdo_x5c_Sqlite-setAuthorizer
  $p->setAuthorizer($policy);
  // ok: poi-php-guard-authz--sqlite3-SQLite3-setAuthorizer
  $other->setAuthorizer($policy);
}

// Hand-written (php-map slice 13): group 13's guards: the constant-time comparisons and the
// password checks (judgement call 5), and openssl_x509_checkpurpose's chain check; a project's
// own method named like a guard function gets no point.
function login($pw, $stored, $token, $expected, $cert, $ca) {
  // ruleid: poi-php-guard-authn--hash-hash__equals
  $t = hash_equals($expected, $token);
  // ruleid: poi-php-guard-authn--sodium-sodium__memcmp
  $u = sodium_memcmp($expected, $token) === 0;
  // ruleid: poi-php-guard-authn--standard-password__verify
  $v = password_verify($pw, $stored);
  // ruleid: poi-php-guard-authn--sodium-sodium__crypto__pwhash__str__verify
  $w = sodium_crypto_pwhash_str_verify($stored, $pw);
  // ruleid: poi-php-guard-authn--openssl-openssl__x509__checkpurpose
  $x = openssl_x509_checkpurpose($cert, X509_PURPOSE_SSL_SERVER, [$ca]);
  return $t && $u && $v && $w && $x;
}

class LegacyAuth {
  public function check($pw, $stored) {
    // ok: poi-php-guard-authn--standard-password__verify
    return $this->password_verify($pw, $stored);
  }
  private function password_verify($pw, $stored) { return $pw === $stored; }
}

// php-map slice 13 fix round 1: the S/MIME and CMS verdicts and sodium's MAC check are guards
// (judgement call 5); openssl_verify, a raw signature primitive, is not.
function verify_message($in, $ca, $mac, $msg, $key, $data, $sig, $pub) {
  // ruleid: poi-php-guard-authn--openssl-openssl__pkcs7__verify
  $a = openssl_pkcs7_verify($in, 0, null, [$ca]);
  // ruleid: poi-php-guard-authn--openssl-openssl__cms__verify
  $b = openssl_cms_verify($in, 0, null, [$ca]);
  // ruleid: poi-php-guard-authn--sodium-sodium__crypto__auth__verify
  $c = sodium_crypto_auth_verify($mac, $msg, $key);
  $d = openssl_verify($data, $sig, $pub, OPENSSL_ALGO_SHA256);
  return $a && $b && $c && $d === 1;
}
