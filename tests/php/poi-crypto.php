<?php
// Hand-written (php-map slice 10): group 10's crypto point, a phar's signature algorithm, on an
// archive made with `new` and on a typed parameter (judgement call 13).
function build_phar($path, PharData $data) {
  $phar = new Phar($path);
  // ruleid: poi-php-crypto-signature--Phar-Phar-setSignatureAlgorithm
  $phar->setSignatureAlgorithm(Phar::SHA256);
  // ruleid: poi-php-crypto-signature--Phar-PharData-setSignatureAlgorithm
  $data->setSignatureAlgorithm(Phar::MD5);
}

// Hand-written (php-map slice 13): group 13's crypto points on the shapes a PHP program writes
// them in: the generators, secure and not, through the functions, `new` and the Randomizer's
// methods on a typed parameter; the digests, MACs and KDFs; openssl's and sodium's ciphers,
// signatures and keys (slice-13.md, judgement calls 1-7).
function make_token(Random\Randomizer $r, $n) {
  // ruleid: poi-php-crypto-rng--random-mt__srand
  mt_srand(42);
  // ruleid: poi-php-crypto-rng--random-mt__rand
  $a = mt_rand(0, 99);
  // ruleid: poi-php-crypto-rng--random-rand
  $b = rand();
  // ruleid: poi-php-crypto-rng--random-srand
  srand(7);
  // ruleid: poi-php-crypto-rng--random-lcg__value
  $c = lcg_value();
  // ruleid: poi-php-crypto-rng--random-random__bytes
  $d = bin2hex(random_bytes(16));
  // ruleid: poi-php-crypto-rng--random-random__int
  $e = random_int(0, 9);
  // ruleid: poi-php-crypto-rng--standard-uniqid
  $f = uniqid('', true);
  // ruleid: poi-php-crypto-rng--standard-str__shuffle
  $g = substr(str_shuffle('abcdefghijklmnopqrstuvwxyz'), 0, $n);
  $list = range(1, 10);
  // ruleid: poi-php-crypto-rng--standard-shuffle
  shuffle($list);
  // ruleid: poi-php-crypto-rng--standard-array__rand
  $k = array_rand($list);
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Randomizer-getInt
  $h = $r->getInt(1, 6);
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Randomizer-getBytesFromString
  $i = $r->getBytesFromString('0123456789abcdef', 32);
  // ruleid: poi-php-crypto-rng--openssl-openssl__random__pseudo__bytes
  $j = openssl_random_pseudo_bytes(16);
  // ruleid: poi-php-crypto-rng--gmp-gmp__random__seed
  gmp_random_seed(1);
  // ruleid: poi-php-crypto-rng--gmp-gmp__random__bits
  $l = gmp_random_bits(64);
  return [$a, $b, $c, $d, $e, $f, $g, $h, $i, $j, $k, $l, $list];
}

function seeded_engine($seed, $other) {
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Mt19937
  $mt = new Random\Engine\Mt19937($seed);
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Randomizer
  $r = new \Random\Randomizer($mt);
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Randomizer-shuffleArray
  $s = $r->shuffleArray([1, 2, 3]);
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Mt19937-generate
  $raw = $mt->generate(); // ok: poi-php-crypto-rng--random-Random_x5c_Engine-generate
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Secure
  $sec = new Random\Engine\Secure();
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Xoshiro256StarStar
  $x = new Random\Engine\Xoshiro256StarStar($seed);
  // ok: poi-php-crypto-rng--random-Random_x5c_Randomizer-getInt
  $o = $other->getInt(1, 6);
  return [$s, $raw, $sec, $x, $o];
}

function any_engine(Random\Engine $e) {
  // ruleid: poi-php-crypto-rng--random-Random_x5c_Engine-generate
  return $e->generate();
}

function digests($data, $key, $path, $pw, $salt, $ctx) {
  // ruleid: poi-php-crypto-hash--standard-md5
  $a = md5($data);
  // ruleid: poi-php-crypto-hash--standard-sha1
  $b = sha1($data);
  // ruleid: poi-php-crypto-hash--hash-hash
  $c = hash('sha256', $data);
  // ruleid: poi-php-crypto-hash--hash-hash__hmac
  $d = hash_hmac('sha256', $data, $key);
  // ruleid: poi-php-crypto-hash--hash-hash__init
  $h = hash_init('sha256', HASH_HMAC, $key);
  // ruleid: poi-php-crypto-hash--standard-md5__file
  $e = md5_file($path); // ok: poi-php-crypto-hash--standard-md5
  // ruleid: poi-php-crypto-hash--hash-hash__file
  $f = hash_file('sha256', $path);
  // ruleid: poi-php-crypto-kdf--hash-hash__pbkdf2
  $g = hash_pbkdf2('sha256', $pw, $salt, 100000, 32);
  // ruleid: poi-php-crypto-kdf--hash-hash__hkdf
  $k = hash_hkdf('sha256', $key, 32, 'info', $salt);
  // ruleid: poi-php-crypto-kdf--standard-crypt
  $l = crypt($pw, $salt);
  // ruleid: poi-php-crypto-kdf--standard-password__hash
  $m = password_hash($pw, PASSWORD_DEFAULT);
  // ruleid: poi-php-crypto-hash--openssl-openssl__digest
  $n = openssl_digest($data, 'sha256');
  // ruleid: poi-php-crypto-kdf--openssl-openssl__pbkdf2
  $p = openssl_pbkdf2($pw, $salt, 32, 100000, 'sha256');
  // ok: poi-php-crypto-hash--hash-hash
  $q = $ctx->hash('sha256', $data);
  return [$a, $b, $c, $d, $e, $f, $g, $h, $k, $l, $m, $n, $p, $q];
}

function openssl_ops($data, $key, $iv, $pem, $pub, $cert, $passphrase) {
  // ruleid: poi-php-crypto-cipher--openssl-openssl__encrypt
  $ct = openssl_encrypt($data, 'aes-256-cbc', $key, 0, $iv);
  // ruleid: poi-php-crypto-cipher--openssl-openssl__decrypt
  $pt = openssl_decrypt($ct, 'aes-256-cbc', $key, 0, $iv);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkey__new
  $res = openssl_pkey_new(['private_key_bits' => 2048]);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkey__export
  openssl_pkey_export($res, $out, $passphrase);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkey__get__details
  $details = openssl_pkey_get_details($res);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkey__get__private
  $priv = openssl_pkey_get_private($pem, $passphrase);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkey__get__public
  $pk = openssl_pkey_get_public($pub);
  // ruleid: poi-php-crypto-signature--openssl-openssl__sign
  openssl_sign($data, $sig, $priv, OPENSSL_ALGO_SHA256);
  // ruleid: poi-php-crypto-signature--openssl-openssl__verify
  $ok = openssl_verify($data, $sig, $pk, OPENSSL_ALGO_SHA256);
  // ruleid: poi-php-crypto-signature--openssl-openssl__private__encrypt
  openssl_private_encrypt($data, $raw, $priv);
  // ruleid: poi-php-crypto-cipher--openssl-openssl__public__encrypt
  openssl_public_encrypt($data, $enc, $pk);
  // ruleid: poi-php-crypto-cipher--openssl-openssl__seal
  openssl_seal($data, $sealed, $ekeys, [$pk], 'aes-256-cbc', $siv);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__csr__new, poi-php-crypto-signature--openssl-openssl__csr__new
  $csr = openssl_csr_new(['commonName' => 'x'], $priv);
  // ruleid: poi-php-crypto-signature--openssl-openssl__csr__sign
  $x509 = openssl_csr_sign($csr, null, $priv, 365);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__x509__read
  $c = openssl_x509_read($cert);
  // ruleid: poi-php-crypto-signature--openssl-openssl__x509__verify
  $v = openssl_x509_verify($c, $pk);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkcs12__read
  openssl_pkcs12_read($data, $bundle, $passphrase);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__pkey__derive
  $shared = openssl_pkey_derive($pk, $priv);
  return [$pt, $out, $details, $ok, $raw, $enc, $sealed, $x509, $v, $bundle, $shared];
}

function sodium_ops($msg, $nonce, $key, $pw, $sig, $pub, $seed) {
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__secretbox__keygen
  $k = sodium_crypto_secretbox_keygen();
  // ruleid: poi-php-crypto-cipher--sodium-sodium__crypto__secretbox
  $box = sodium_crypto_secretbox($msg, $nonce, $k);
  // ruleid: poi-php-crypto-cipher--sodium-sodium__crypto__secretbox__open
  $plain = sodium_crypto_secretbox_open($box, $nonce, $k);
  // ruleid: poi-php-crypto-cipher--sodium-sodium__crypto__aead__xchacha20poly1305__ietf__encrypt
  $aead = sodium_crypto_aead_xchacha20poly1305_ietf_encrypt($msg, '', $nonce, $key);
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__box__keypair
  $kp = sodium_crypto_box_keypair();
  // ruleid: poi-php-crypto-cipher--sodium-sodium__crypto__box__seal
  $sealed = sodium_crypto_box_seal($msg, sodium_crypto_box_publickey($kp));
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__sign__seed__keypair
  $skp = sodium_crypto_sign_seed_keypair($seed);
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__sign__secretkey
  $sk = sodium_crypto_sign_secretkey($skp);
  // ruleid: poi-php-crypto-signature--sodium-sodium__crypto__sign__detached
  $s = sodium_crypto_sign_detached($msg, $sk);
  // ruleid: poi-php-crypto-signature--sodium-sodium__crypto__sign__verify__detached
  $ok = sodium_crypto_sign_verify_detached($sig, $msg, $pub);
  // ruleid: poi-php-crypto-hash--sodium-sodium__crypto__auth
  $mac = sodium_crypto_auth($msg, $key);
  // ruleid: poi-php-crypto-hash--sodium-sodium__crypto__auth__verify
  $good = sodium_crypto_auth_verify($mac, $msg, $key);
  // ruleid: poi-php-crypto-hash--sodium-sodium__crypto__generichash
  $gh = sodium_crypto_generichash($msg);
  // ruleid: poi-php-crypto-kdf--sodium-sodium__crypto__pwhash__str
  $stored = sodium_crypto_pwhash_str($pw, SODIUM_CRYPTO_PWHASH_OPSLIMIT_INTERACTIVE, SODIUM_CRYPTO_PWHASH_MEMLIMIT_INTERACTIVE);
  // ruleid: poi-php-crypto-kdf--sodium-sodium__crypto__kdf__derive__from__key
  $sub = sodium_crypto_kdf_derive_from_key(32, 1, 'context!', $key);
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__scalarmult
  $dh = sodium_crypto_scalarmult($sk, $pub);
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__box__publickey__from__secretkey
  $bp = sodium_crypto_box_publickey_from_secretkey($sk);
  // ruleid: poi-php-crypto-rng--sodium-sodium__crypto__core__ristretto255__scalar__random
  $sc = sodium_crypto_core_ristretto255_scalar_random();
  return [$plain, $aead, $sealed, $s, $ok, $good, $gh, $stored, $sub, $dh, $bp, $sc];
}

// php-map slice 13 fix round 1: the signing request's readers (judgement call 16), the key
// openssl_csr_new makes when the variable holds none (judgement call 17), and the ristretto255
// scalar multiplications (judgement call 7).
function csr_and_ristretto($csr, $n, $p) {
  // ruleid: poi-php-crypto-key-material--openssl-openssl__csr__get__public__key
  $pk = openssl_csr_get_public_key($csr);
  // ruleid: poi-php-crypto-key-material--openssl-openssl__csr__get__subject
  $subj = openssl_csr_get_subject($csr);
  $key = null;
  // ruleid: poi-php-crypto-key-material--openssl-openssl__csr__new, poi-php-crypto-signature--openssl-openssl__csr__new
  $req = openssl_csr_new(['commonName' => 'x'], $key);
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__scalarmult__ristretto255
  $q = sodium_crypto_scalarmult_ristretto255($n, $p);
  // ruleid: poi-php-crypto-key-material--sodium-sodium__crypto__scalarmult__ristretto255__base
  $b = sodium_crypto_scalarmult_ristretto255_base($n);
  return [$pk, $subj, $req, $key, $q, $b];
}
