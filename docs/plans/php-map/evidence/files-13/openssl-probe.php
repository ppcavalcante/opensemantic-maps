<?php
// php-map slice 13: what openssl's key, certificate, signature, cipher and file calls do on the
// pinned PHP 8.5.12, in a fresh temporary directory under sys_get_temp_dir() (run with TMPDIR set
// to a scratch directory; removed at the end; printed as <tmp>). Every key is a throwaway key the
// probe generates. No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n openssl-probe.php   (openssl-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/openssl-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], getcwd()], ['<tmp>', '<cwd>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "  warning: ", scrub($msg), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } while (openssl_error_string() !== false) {} }
function show($what, $v) { echo "  $what: ", is_object($v) ? get_class($v) : scrub(var_export($v, true)), "\n"; }
$conf = ['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA];

$key = openssl_pkey_new($conf);
openssl_pkey_export($key, $pem);
file_put_contents("$tmp/key.pem", $pem);
$pub = openssl_pkey_get_details($key)['key'];
file_put_contents("$tmp/pub.pem", $pub);
$csr = openssl_csr_new(['commonName' => 'probe.invalid'], $key, ['digest_alg' => 'sha256']);
$crt = openssl_csr_sign($csr, null, $key, 1, ['digest_alg' => 'sha256']);
openssl_x509_export($crt, $crtpem);
file_put_contents("$tmp/crt.pem", $crtpem);
openssl_csr_export($csr, $csrpem);
file_put_contents("$tmp/csr.pem", $csrpem);
file_put_contents("$tmp/msg.txt", "probe message\n");

run("(1) openssl_pkey_new: a new key; openssl_pkey_export returns the private key as PEM", function () use ($key) {
    show('pkey_new', $key);
    openssl_pkey_export($key, $out, 'pass phrase');
    echo "  export with a passphrase begins: ", strtok($out, "\n"), "\n";
});
run("(2) which calls read a key or certificate from a file:// path, from a bare path, and from PEM text", function () use ($tmp, $pem, $pub, $crtpem, $csrpem) {
    foreach (['openssl_pkey_get_private' => ['key.pem', $pem], 'openssl_get_privatekey' => ['key.pem', $pem],
              'openssl_pkey_get_public' => ['pub.pem', $pub], 'openssl_get_publickey' => ['pub.pem', $pub],
              'openssl_x509_read' => ['crt.pem', $crtpem], 'openssl_x509_parse' => ['crt.pem', $crtpem],
              'openssl_x509_fingerprint' => ['crt.pem', $crtpem], 'openssl_csr_get_subject' => ['csr.pem', $csrpem],
              'openssl_csr_get_public_key' => ['csr.pem', $csrpem]] as $f => [$file, $text]) {
        $a = @$f("file://$tmp/$file"); $b = @$f("$tmp/$file"); $c = @$f($text);
        $kind = fn($v) => $v === false ? 'false' : (is_object($v) ? get_class($v) : gettype($v));
        echo "  $f: file:// ", $kind($a), "; bare path ", $kind($b), "; PEM text ", $kind($c), "\n";
        while (openssl_error_string() !== false) {}
    }
    echo "  openssl_pkey_get_public also takes a certificate: ", get_class(openssl_pkey_get_public("file://$tmp/crt.pem")), "\n";
    echo "  a file:// path that does not exist, openssl_pkey_get_private: ", var_export(@openssl_pkey_get_private("file://$tmp/none.pem"), true), "\n";
});
run("(3) a file:// path through another wrapper: compress.zlib:// and data:// as the key argument", function () use ($tmp, $pem) {
    file_put_contents("compress.zlib://$tmp/key.pem.gz", $pem);
    show('openssl_pkey_get_private("file://compress.zlib://…")', @openssl_pkey_get_private("file://compress.zlib://$tmp/key.pem.gz"));
    show('openssl_pkey_get_private("compress.zlib://…")', @openssl_pkey_get_private("compress.zlib://$tmp/key.pem.gz"));
    show('openssl_pkey_get_private("data://text/plain;base64,…")', @openssl_pkey_get_private('data://text/plain;base64,' . base64_encode($pem)));
});
run("(4) openssl_pkey_get_details on a private key returns its private components", function () use ($key) {
    $d = openssl_pkey_get_details($key);
    echo "  top keys: ", implode(' ', array_keys($d)), "\n";
    echo "  rsa keys: ", implode(' ', array_keys($d['rsa'])), "\n";
    $p = openssl_pkey_get_details(openssl_pkey_get_public(openssl_pkey_get_details($key)['key']));
    echo "  on the public key, rsa keys: ", implode(' ', array_keys($p['rsa'])), "\n";
});
run("(5) the *_to_file exporters write the path given; a compress.zlib:// or file:// path is refused", function () use ($tmp, $key, $crt, $csr) {
    show('pkey_export_to_file', openssl_pkey_export_to_file($key, "$tmp/out-key.pem"));
    show('x509_export_to_file', openssl_x509_export_to_file($crt, "$tmp/out-crt.pem"));
    show('csr_export_to_file', openssl_csr_export_to_file($csr, "$tmp/out-csr.pem"));
    show('pkcs12_export_to_file', openssl_pkcs12_export_to_file($crt, "$tmp/out.p12", $key, 'p12 pass'));
    foreach (['out-key.pem', 'out-crt.pem', 'out-csr.pem', 'out.p12'] as $f) { echo "  $f exists: ", var_export(file_exists("$tmp/$f"), true), "\n"; }
    show('pkey_export_to_file to compress.zlib://', @openssl_pkey_export_to_file($key, "compress.zlib://$tmp/out-key.pem.gz"));
    echo "  out-key.pem.gz exists: ", var_export(file_exists("$tmp/out-key.pem.gz"), true), "\n";
    show('x509_export_to_file to file://', openssl_x509_export_to_file($crt, "file://$tmp/out-crt2.pem"));
    echo "  out-crt2.pem exists: ", var_export(file_exists("$tmp/out-crt2.pem"), true), "\n";
});
run("(6) pkcs12: export returns the bundle; openssl_pkcs12_read parses it with the passphrase, the private key included", function () use ($crt, $key) {
    openssl_pkcs12_export($crt, $p12, $key, 'p12 pass');
    show('pkcs12_read, right passphrase', openssl_pkcs12_read($p12, $certs, 'p12 pass'));
    echo "  parts: ", implode(' ', array_keys($certs)), "\n";
    show('pkcs12_read, wrong passphrase', openssl_pkcs12_read($p12, $certs2, 'wrong'));
});
run("(7) openssl_sign / openssl_verify, with key objects and with file:// keys", function () use ($tmp, $key) {
    show('sign', openssl_sign('data', $sig, $key, OPENSSL_ALGO_SHA256));
    show('verify, right data', openssl_verify('data', $sig, "file://$tmp/pub.pem", OPENSSL_ALGO_SHA256));
    show('verify, other data', openssl_verify('other', $sig, "file://$tmp/pub.pem", OPENSSL_ALGO_SHA256));
    show('sign with file:// key', openssl_sign('data', $sig2, "file://$tmp/key.pem", OPENSSL_ALGO_SHA256));
    show('verify with a garbage key', @openssl_verify('data', $sig, 'not a key', OPENSSL_ALGO_SHA256));
});
run("(8) private_encrypt is the PKCS#1 type-1 signature primitive; public_decrypt recovers it; public_encrypt/private_decrypt round-trip", function () use ($tmp, $key, $pub) {
    openssl_private_encrypt('secret', $enc, $key);
    openssl_public_decrypt($enc, $dec, $pub);
    show('public_decrypt recovers', $dec);
    openssl_public_encrypt('secret', $enc2, $pub, OPENSSL_PKCS1_OAEP_PADDING);
    openssl_private_decrypt($enc2, $dec2, "file://$tmp/key.pem", OPENSSL_PKCS1_OAEP_PADDING);
    show('private_decrypt (file:// key) recovers', $dec2);
    $raw = '';
    openssl_public_decrypt($enc, $raw, $pub, OPENSSL_NO_PADDING);
    echo "  the raw block begins 00 01 ff (type 1): ", bin2hex(substr($raw, 0, 3)), "\n";
    openssl_sign('secret', $s, $key, OPENSSL_ALGO_SHA256);
    echo "  private_encrypt equals openssl_sign of the same input (openssl_sign hashes it first): ", var_export($s === $enc, true), "\n";
});
run("(9) openssl_encrypt / openssl_decrypt: ECB takes no IV; a fixed IV gives the same ciphertext twice; GCM returns a tag that decrypt checks", function () {
    $k = str_repeat("k", 32);
    show('aes-256-ecb, twice equal', openssl_encrypt('block', 'aes-256-ecb', $k) === openssl_encrypt('block', 'aes-256-ecb', $k));
    $iv = str_repeat("\0", 16);
    show('aes-256-cbc with a fixed IV, twice equal', openssl_encrypt('block', 'aes-256-cbc', $k, 0, $iv) === openssl_encrypt('block', 'aes-256-cbc', $k, 0, $iv));
    $c = openssl_encrypt('block', 'aes-256-gcm', $k, 0, str_repeat("n", 12), $tag);
    show('gcm decrypt, right tag', openssl_decrypt($c, 'aes-256-gcm', $k, 0, str_repeat("n", 12), $tag));
    show('gcm decrypt, wrong tag', openssl_decrypt($c, 'aes-256-gcm', $k, 0, str_repeat("n", 12), str_repeat("t", 16)));
    show('cbc decrypt, wrong key', @openssl_decrypt(openssl_encrypt('block', 'aes-256-cbc', $k, 0, $iv), 'aes-256-cbc', str_repeat("x", 32), 0, $iv));
    show('openssl_cipher_iv_length aes-256-cbc', openssl_cipher_iv_length('aes-256-cbc'));
    show('openssl_cipher_key_length aes-256-cbc', openssl_cipher_key_length('aes-256-cbc'));
});
run("(10) openssl_seal / openssl_open round-trip", function () use ($tmp, $key, $pub) {
    show('seal', openssl_seal('sealed data', $sealed, $ekeys, [$pub], 'aes-256-cbc', $iv));
    show('open', openssl_open($sealed, $out, $ekeys[0], "file://$tmp/key.pem", 'aes-256-cbc', $iv));
    show('opened', $out);
});
run("(11) pkcs7: sign reads the input file and writes the output file; verify reads it and writes the signers' certificates and content files", function () use ($tmp) {
    show('pkcs7_sign', openssl_pkcs7_sign("$tmp/msg.txt", "$tmp/signed.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem", [], PKCS7_DETACHED));
    echo "  signed.txt exists: ", var_export(file_exists("$tmp/signed.txt"), true), "\n";
    show('pkcs7_verify, NOVERIFY', openssl_pkcs7_verify("$tmp/signed.txt", PKCS7_NOVERIFY, "$tmp/signers.pem", [], "$tmp/crt.pem", "$tmp/content.txt", "$tmp/p7.pem"));
    foreach (['signers.pem', 'content.txt', 'p7.pem'] as $f) { echo "  $f exists: ", var_export(file_exists("$tmp/$f"), true), "\n"; }
    show('pkcs7_verify, with the self-signed certificate as CA', openssl_pkcs7_verify("$tmp/signed.txt", 0, null, ["$tmp/crt.pem"]));
    show('pkcs7_verify, no CA', openssl_pkcs7_verify("$tmp/signed.txt", 0));
    show('pkcs7_sign, input through compress.zlib://', @openssl_pkcs7_sign("compress.zlib://$tmp/msg.txt", "$tmp/signed2.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem", []));
    show('pkcs7_encrypt', openssl_pkcs7_encrypt("$tmp/msg.txt", "$tmp/enc.txt", file_get_contents("$tmp/crt.pem"), []));
    show('pkcs7_decrypt', openssl_pkcs7_decrypt("$tmp/enc.txt", "$tmp/dec.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem"));
    show('decrypted file', file_get_contents("$tmp/dec.txt"));
    $p7 = file_get_contents("$tmp/p7.pem");
    show('pkcs7_read', openssl_pkcs7_read($p7, $certs));
    echo "  certificates read: ", count($certs), "\n";
});
run("(12) cms: sign, verify, encrypt and decrypt read and write files; cms_read reads the data given, not a file at its path", function () use ($tmp) {
    show('cms_sign', openssl_cms_sign("$tmp/msg.txt", "$tmp/cms.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem", [], 0));
    show('cms_verify, NOVERIFY', openssl_cms_verify("$tmp/cms.txt", OPENSSL_CMS_NOVERIFY, "$tmp/cms-signers.pem", [], null, "$tmp/cms-content.txt", "$tmp/cms-p7.pem"));
    foreach (['cms-signers.pem', 'cms-content.txt', 'cms-p7.pem'] as $f) { echo "  $f exists: ", var_export(file_exists("$tmp/$f"), true), "\n"; }
    show('cms_encrypt', openssl_cms_encrypt("$tmp/msg.txt", "$tmp/cms-enc.txt", file_get_contents("$tmp/crt.pem"), []));
    show('cms_decrypt', openssl_cms_decrypt("$tmp/cms-enc.txt", "$tmp/cms-dec.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem"));
    show('decrypted file', file_get_contents("$tmp/cms-dec.txt"));
    show('cms_sign, PEM encoding', openssl_cms_sign("$tmp/msg.txt", "$tmp/cms-pem.txt", "file://$tmp/crt.pem", "file://$tmp/key.pem", [], 0, OPENSSL_ENCODING_PEM));
    show('cms_read of the PEM-encoded signed file', openssl_cms_read("$tmp/cms-pem.txt", $certs));
    $errs = []; while (($e = openssl_error_string()) !== false) { $errs[] = $e; }
    echo "  its OpenSSL errors: ", implode(' | ', $errs), "\n";
    show('cms_read of a file that does not exist', @openssl_cms_read("$tmp/none.txt", $certs2));
    $errs = []; while (($e = openssl_error_string()) !== false) { $errs[] = $e; }
    echo "  its OpenSSL errors: ", implode(' | ', $errs), "\n";
    show('cms_read given the PEM file\'s CONTENT, not its path', openssl_cms_read(file_get_contents("$tmp/cms-pem.txt"), $certs3));
    echo "  certificates read: ", count($certs3 ?? []), "\n";
});
run("(13) openssl_x509_checkpurpose with a CA file, and without; openssl_x509_verify; openssl_x509_check_private_key", function () use ($tmp, $crt, $key, $pub) {
    show('checkpurpose SSL server, CA file is the self-signed certificate', openssl_x509_checkpurpose($crt, X509_PURPOSE_ANY, ["$tmp/crt.pem"]));
    show('checkpurpose, CA file does not exist', openssl_x509_checkpurpose($crt, X509_PURPOSE_ANY, ["$tmp/none.pem"]));
    show('checkpurpose, no CA list', openssl_x509_checkpurpose($crt, X509_PURPOSE_ANY));
    show('x509_verify with its own key', openssl_x509_verify($crt, $pub));
    $other = openssl_pkey_new(['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA]);
    show('x509_verify with another key', openssl_x509_verify($crt, openssl_pkey_get_details($other)['key']));
    show('x509_check_private_key, its key', openssl_x509_check_private_key($crt, $key));
    show('x509_check_private_key, another key', openssl_x509_check_private_key($crt, $other));
});
run("(14) openssl_spki_new / verify / export / export_challenge, on the SPKAC without its SPKAC= prefix", function () use ($key) {
    $spki = openssl_spki_new($key, 'challenge-string', OPENSSL_ALGO_SHA256);
    echo "  spki_new returns a string beginning: ", substr($spki, 0, 6), "\n";
    $spki = preg_replace('/^SPKAC=/', '', $spki);
    show('spki_verify', openssl_spki_verify($spki));
    echo "  spki_export begins: ", strtok(openssl_spki_export($spki), "\n"), "\n";
    show('spki_export_challenge', openssl_spki_export_challenge($spki));
});
run("(15) key agreement: openssl_pkey_derive (EC) and openssl_dh_compute_key (DH) give a shared secret", function () {
    $a = openssl_pkey_new(['private_key_type' => OPENSSL_KEYTYPE_EC, 'curve_name' => 'prime256v1']);
    $b = openssl_pkey_new(['private_key_type' => OPENSSL_KEYTYPE_EC, 'curve_name' => 'prime256v1']);
    $s1 = openssl_pkey_derive(openssl_pkey_get_details($b)['key'], $a);
    $s2 = openssl_pkey_derive(openssl_pkey_get_details($a)['key'], $b);
    echo "  derive: both sides equal: ", var_export($s1 === $s2, true), ", ", strlen($s1), " bytes\n";
    $dh = openssl_pkey_new(['private_key_type' => OPENSSL_KEYTYPE_DH, 'dh' => ['p' => hex2bin('ffffffffffffffffc90fdaa22168c234c4c6628b80dc1cd129024e088a67cc74020bbea63b139b22514a08798e3404ddef9519b3cd3a431b302b0a6df25f14374fe1356d6d51c245e485b576625e7ec6f44c42e9a637ed6b0bff5cb6f406b7edee386bfb5a899fa5ae9f24117c4b1fe649286651ece65381ffffffffffffffff'), 'g' => '2']]);
    $dh2 = openssl_pkey_new(['private_key_type' => OPENSSL_KEYTYPE_DH, 'dh' => openssl_pkey_get_details($dh)['dh']]);
    $k = openssl_dh_compute_key(openssl_pkey_get_details($dh2)['dh']['pub_key'], $dh);
    echo "  dh_compute_key: ", strlen($k), " bytes\n";
});
run("(16) openssl_digest and openssl_pbkdf2", function () {
    show('openssl_digest md5 equals md5()', openssl_digest('abc', 'md5') === md5('abc'));
    show('openssl_pbkdf2 equals hash_pbkdf2 sha1', bin2hex(openssl_pbkdf2('pw', 'salt', 20, 1000, 'sha1')) === hash_pbkdf2('sha1', 'pw', 'salt', 1000, 40));
});
run("(17) openssl_random_pseudo_bytes: the strong flag", function () {
    $b = openssl_random_pseudo_bytes(16, $strong);
    echo "  ", strlen($b), " bytes, strong: ", var_export($strong, true), "\n";
});
run("(18) the *_free functions on 8.5.12, and the key object after", function () use ($pem) {
    $k = openssl_pkey_get_private($pem);
    show('openssl_pkey_free', openssl_pkey_free($k));
    show('key still usable', openssl_sign('x', $s, $k, OPENSSL_ALGO_SHA256));
    show('openssl_free_key', openssl_free_key($k));
    show('openssl_x509_free', openssl_x509_free(openssl_x509_read(file_get_contents($GLOBALS['tmp'] . '/crt.pem'))));
});
run("(19) the key, certificate and CSR classes cannot be constructed", function () {
    foreach (['OpenSSLAsymmetricKey', 'OpenSSLCertificate', 'OpenSSLCertificateSigningRequest'] as $c) {
        try { new $c(); echo "  new $c: constructed\n"; } catch (Throwable $e) { echo "  new $c: ", get_class($e), ": ", $e->getMessage(), "\n"; }
    }
});
run("(20) openssl_get_cert_locations: the keys it returns (values are this build's paths, not printed)", function () {
    echo "  ", implode(' ', array_keys(openssl_get_cert_locations())), "\n";
    echo "  cipher methods: ", count(openssl_get_cipher_methods()), ", md methods: ", count(openssl_get_md_methods()), ", curves: ", count(openssl_get_curve_names()), "\n";
});
run("(21) openssl_csr_new with no key object fills the variable with a new key", function () {
    $k = null;
    $c = openssl_csr_new(['commonName' => 'probe.invalid'], $k);
    show('csr', $c);
    show('the key variable after', $k);
});

foreach (glob("$tmp/*") as $f) unlink($f);
rmdir($tmp);
echo "done\n";
