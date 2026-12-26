<?php
// php-map slice 13, fix round 1: the claims the first run's notes took from the stub, and the
// verdicts of the S/MIME and CMS verifiers, on the pinned PHP 8.5.12, in a fresh temporary
// directory under sys_get_temp_dir() (run with TMPDIR set to a scratch directory; removed at the
// end; printed as <tmp>). Every key is a throwaway key the probe generates. No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n fix1-probe.php   (fix1-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/fix1-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], getcwd()], ['<tmp>', '<cwd>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "  warning: ", scrub($msg), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } while (openssl_error_string() !== false) {} }
function show($what, $v) { echo "  $what: ", is_object($v) ? get_class($v) : scrub(var_export($v, true)), "\n"; }
function files($tmp) { $f = array_map('basename', glob("$tmp/*")); sort($f); return implode(' ', $f); }
$conf = ['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA, 'digest_alg' => 'sha256'];
function selfsigned($cn, $conf, &$key) {
    $key = openssl_pkey_new($conf);
    $csr = openssl_csr_new(['commonName' => $cn], $key, $conf);
    return openssl_csr_sign($csr, null, $key, 1, $conf);
}
$crt = selfsigned('probe.invalid', $conf, $key);
openssl_x509_export($crt, $crtpem);
file_put_contents("$tmp/crt.pem", $crtpem);
openssl_pkey_export($key, $keypem);
file_put_contents("$tmp/key.pem", $keypem);
$other = selfsigned('other.invalid', $conf, $okey);
openssl_x509_export($other, $otherpem);
file_put_contents("$tmp/other.pem", $otherpem);
file_put_contents("$tmp/msg.txt", "probe message\n");

run("(1) openssl_pkcs7_verify: the verdict on the signature and the signer's chain to the CA files given", function () use ($tmp) {
    openssl_pkcs7_sign("$tmp/msg.txt", "$tmp/p7.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem", []);
    show('the signer as CA', openssl_pkcs7_verify("$tmp/p7.txt", 0, null, ["$tmp/crt.pem"]));
    show('another certificate as CA', openssl_pkcs7_verify("$tmp/p7.txt", 0, null, ["$tmp/other.pem"]));
    show('no CA list', openssl_pkcs7_verify("$tmp/p7.txt", 0));
    $t = str_replace('probe message', 'probe massage', file_get_contents("$tmp/p7.txt"));
    file_put_contents("$tmp/p7-altered.txt", $t);
    show('the altered file differs', $t !== file_get_contents("$tmp/p7.txt"));
    show('altered content, PKCS7_NOVERIFY', openssl_pkcs7_verify("$tmp/p7-altered.txt", PKCS7_NOVERIFY));
    $before = files($tmp);
    openssl_pkcs7_verify("$tmp/p7.txt", PKCS7_NOVERIFY);
    show('the two-argument form wrote no file', files($tmp) === $before);
});
run("(2) openssl_cms_verify: the same verdicts (DER encoding, so the content is in clear)", function () use ($tmp) {
    $d = OPENSSL_ENCODING_DER;
    openssl_cms_sign("$tmp/msg.txt", "$tmp/cms.der", "file://$tmp/crt.pem", "file://$tmp/key.pem", [], 0, $d);
    show('the signer as CA', openssl_cms_verify("$tmp/cms.der", 0, null, ["$tmp/crt.pem"], null, null, null, null, $d));
    show('another certificate as CA', openssl_cms_verify("$tmp/cms.der", 0, null, ["$tmp/other.pem"], null, null, null, null, $d));
    show('no CA list', openssl_cms_verify("$tmp/cms.der", 0, null, [], null, null, null, null, $d));
    $t = str_replace('probe message', 'probe massage', file_get_contents("$tmp/cms.der"));
    file_put_contents("$tmp/cms-altered.der", $t);
    show('the altered file differs', $t !== file_get_contents("$tmp/cms.der"));
    show('altered content, OPENSSL_CMS_NOVERIFY', openssl_cms_verify("$tmp/cms-altered.der", OPENSSL_CMS_NOVERIFY, null, [], null, null, null, null, $d));
    $before = files($tmp);
    openssl_cms_verify("$tmp/cms.der", OPENSSL_CMS_NOVERIFY, null, [], null, null, null, null, $d);
    show('no output path given: wrote no file', files($tmp) === $before);
});
run("(3) openssl_csr_export returns the request as PEM; openssl_csr_sign with no CA certificate self-signs, with one the CA is the issuer", function () use ($conf, $other, $okey) {
    $k = openssl_pkey_new($conf);
    $csr = openssl_csr_new(['commonName' => 'leaf.invalid'], $k, $conf);
    openssl_csr_export($csr, $out);
    show('csr_export begins', substr($out, 0, 35));
    $self = openssl_x509_parse(openssl_csr_sign($csr, null, $k, 1, $conf));
    show('no CA: issuer CN', $self['issuer']['CN']);
    $issued = openssl_x509_parse(openssl_csr_sign($csr, $other, $okey, 1, $conf));
    show('with a CA: issuer CN', $issued['issuer']['CN']);
    show('with a CA: subject CN', $issued['subject']['CN']);
});
run("(4) Random\\Engine\\Secure::generate: 8 bytes, two calls differ", function () {
    $e = new Random\Engine\Secure();
    $a = $e->generate(); $b = $e->generate();
    show('length', strlen($a));
    show('differ', $a !== $b);
});
run("(5) sodium box: open(box) round trip, false on altered data; the key-pair parts", function () {
    $alice = sodium_crypto_box_keypair(); $bob = sodium_crypto_box_keypair();
    $nonce = random_bytes(SODIUM_CRYPTO_BOX_NONCEBYTES);
    $toBob = sodium_crypto_box_keypair_from_secretkey_and_publickey(sodium_crypto_box_secretkey($alice), sodium_crypto_box_publickey($bob));
    $c = sodium_crypto_box('m', $nonce, $toBob);
    $fromAlice = sodium_crypto_box_keypair_from_secretkey_and_publickey(sodium_crypto_box_secretkey($bob), sodium_crypto_box_publickey($alice));
    show('box_open', sodium_crypto_box_open($c, $nonce, $fromAlice));
    $c[0] = chr(ord($c[0]) ^ 1);
    show('box_open, altered', sodium_crypto_box_open($c, $nonce, $fromAlice));
    show('box_keypair_from_secretkey_and_publickey of a pair\'s own halves === the pair',
        sodium_crypto_box_keypair_from_secretkey_and_publickey(sodium_crypto_box_secretkey($alice), sodium_crypto_box_publickey($alice)) === $alice);
    show('box_secretkey length', strlen(sodium_crypto_box_secretkey($alice)));
    $kx = sodium_crypto_kx_keypair();
    show('kx_secretkey length', strlen(sodium_crypto_kx_secretkey($kx)));
    $s = sodium_crypto_sign_keypair();
    show('sign_keypair_from_secretkey_and_publickey === the pair',
        sodium_crypto_sign_keypair_from_secretkey_and_publickey(sodium_crypto_sign_secretkey($s), sodium_crypto_sign_publickey($s)) === $s);
    show('sign_secretkey length', strlen(sodium_crypto_sign_secretkey($s)));
    show('a signature made with sign_secretkey verifies',
        sodium_crypto_sign_verify_detached(sodium_crypto_sign_detached('m', sodium_crypto_sign_secretkey($s)), 'm', sodium_crypto_sign_publickey($s)));
});
run("(6) sodium_crypto_scalarmult: X25519, both sides reach one 32-byte secret", function () {
    $a = random_bytes(32); $b = random_bytes(32);
    $ab = sodium_crypto_scalarmult($a, sodium_crypto_scalarmult_base($b));
    $ba = sodium_crypto_scalarmult($b, sodium_crypto_scalarmult_base($a));
    show('equal', $ab === $ba);
    show('length', strlen($ab));
});
run("(7) sodium_crypto_sign_ed25519_sk_to_curve25519: the X25519 secret key whose public key is pk_to_curve25519 of the Ed25519 one", function () {
    $s = sodium_crypto_sign_keypair();
    $x = sodium_crypto_sign_ed25519_sk_to_curve25519(sodium_crypto_sign_secretkey($s));
    show('scalarmult_base(sk_to_curve25519(sk)) === pk_to_curve25519(pk)',
        sodium_crypto_scalarmult_base($x) === sodium_crypto_sign_ed25519_pk_to_curve25519(sodium_crypto_sign_publickey($s)));
});
run("(8) ristretto255: the random point and scalar, and scalar multiplication of the base", function () {
    $p = sodium_crypto_core_ristretto255_random(); $q = sodium_crypto_core_ristretto255_random();
    show('random point: length, valid, two calls differ', [strlen($p), sodium_crypto_core_ristretto255_is_valid_point($p), $p !== $q]);
    $s = sodium_crypto_core_ristretto255_scalar_random(); $t = sodium_crypto_core_ristretto255_scalar_random();
    show('random scalar: length, two calls differ', [strlen($s), $s !== $t]);
    $s2 = sodium_crypto_core_ristretto255_scalar_random();
    $pa = sodium_crypto_scalarmult_ristretto255_base($s);
    $pb = sodium_crypto_scalarmult_ristretto255_base($s2);
    show('scalarmult_ristretto255(a, b*G) === scalarmult_ristretto255(b, a*G)',
        sodium_crypto_scalarmult_ristretto255($s, $pb) === sodium_crypto_scalarmult_ristretto255($s2, $pa));
});
run("(9) the scrypt password hash: str and str_verify", function () {
    $h = sodium_crypto_pwhash_scryptsalsa208sha256_str('pw', SODIUM_CRYPTO_PWHASH_SCRYPTSALSA208SHA256_OPSLIMIT_INTERACTIVE, SODIUM_CRYPTO_PWHASH_SCRYPTSALSA208SHA256_MEMLIMIT_INTERACTIVE);
    show('begins', substr($h, 0, 3));
    show('verify right', sodium_crypto_pwhash_scryptsalsa208sha256_str_verify($h, 'pw'));
    show('verify wrong', sodium_crypto_pwhash_scryptsalsa208sha256_str_verify($h, 'px'));
});
run("(10) secretstream rekey: both sides rekeyed still agree; one side alone does not", function () {
    $k = sodium_crypto_secretstream_xchacha20poly1305_keygen();
    [$push, $header] = sodium_crypto_secretstream_xchacha20poly1305_init_push($k);
    $pull = sodium_crypto_secretstream_xchacha20poly1305_init_pull($header, $k);
    $c1 = sodium_crypto_secretstream_xchacha20poly1305_push($push, 'one');
    show('pull before rekey', sodium_crypto_secretstream_xchacha20poly1305_pull($pull, $c1)[0]);
    sodium_crypto_secretstream_xchacha20poly1305_rekey($push);
    $c2 = sodium_crypto_secretstream_xchacha20poly1305_push($push, 'two');
    $pull2 = $pull;
    sodium_crypto_secretstream_xchacha20poly1305_rekey($pull2);
    show('both rekeyed', sodium_crypto_secretstream_xchacha20poly1305_pull($pull2, $c2)[0]);
    show('only the pusher rekeyed', sodium_crypto_secretstream_xchacha20poly1305_pull($pull, $c2));
    show('rekey returns', var_export(sodium_crypto_secretstream_xchacha20poly1305_rekey($push), true));
});
run("(11) sodium_crypto_auth_verify: a tag of the wrong length", function () {
    $k = sodium_crypto_auth_keygen();
    show('short tag', sodium_crypto_auth_verify('short', 'm', $k));
});
run("(12) the engines' __debugInfo keys", function () {
    foreach ([new Random\Engine\Mt19937(1), new Random\Engine\PcgOneseq128XslRr64(1), new Random\Engine\Xoshiro256StarStar(1)] as $e) {
        show(get_class($e), implode(' ', array_keys($e->__debugInfo())));
    }
});
run("(13) sodium_crypto_sign_publickey_from_secretkey of a pair's secret key === its public key", function () {
    $s = sodium_crypto_sign_keypair();
    show('equal', sodium_crypto_sign_publickey_from_secretkey(sodium_crypto_sign_secretkey($s)) === sodium_crypto_sign_publickey($s));
});

foreach (glob("$tmp/*") as $f) unlink($f);
rmdir($tmp);
echo "done\n";
