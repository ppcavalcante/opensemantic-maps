<?php
// php-map slice 13: what hash, the standard digests, crypt, password_* and sodium's calls do on
// the pinned PHP 8.5.12. The file digests read files in a fresh temporary directory under
// sys_get_temp_dir() (run with TMPDIR set to a scratch directory; removed at the end; printed as
// <tmp>). No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n hash-probe.php   (hash-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/hash-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], getcwd()], ['<tmp>', '<cwd>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "  warning: ", scrub($msg), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "  $what: ", is_object($v) ? get_class($v) : scrub(var_export($v, true)), "\n"; }
file_put_contents("$tmp/f.txt", "file content\n");

run("(1) md5, sha1 and hash give the digest of the data; hash's algorithm is its first argument", function () {
    show("md5('abc')", md5('abc'));
    show("hash('md5', 'abc') === md5('abc')", hash('md5', 'abc') === md5('abc'));
    show("hash('sha1', 'abc') === sha1('abc')", hash('sha1', 'abc') === sha1('abc'));
    show("hash('crc32b', 'abc') === sprintf('%08x', crc32('abc'))", hash('crc32b', 'abc') === sprintf('%08x', crc32('abc')));
    show("crc32('abc')", crc32('abc'));
    show('hash algorithms', count(hash_algos()));
    show('hash_hmac algorithms (crc32b among them)', in_array('crc32b', hash_hmac_algos(), true));
});
run("(2) the file digests read the file at the path given, through PHP's stream layer", function () use ($tmp) {
    show('md5_file === md5(content)', md5_file("$tmp/f.txt") === md5("file content\n"));
    show('sha1_file === sha1(content)', sha1_file("$tmp/f.txt") === sha1("file content\n"));
    show("hash_file('sha256') === hash(content)", hash_file('sha256', "$tmp/f.txt") === hash('sha256', "file content\n"));
    show('hash_hmac_file === hash_hmac(content)', hash_hmac_file('sha256', "$tmp/f.txt", 'k') === hash_hmac('sha256', "file content\n", 'k'));
    $c = hash_init('sha256'); hash_update_file($c, "$tmp/f.txt");
    show('hash_update_file then hash_final === hash(content)', hash_final($c) === hash('sha256', "file content\n"));
    show('md5_file of a data:// URL === md5 of its text', md5_file('data://text/plain,abc') === md5('abc'));
    show("hash_file of a php://filter URL", hash_file('md5', "php://filter/read=string.toupper/resource=$tmp/f.txt") === md5("FILE CONTENT\n"));
    show('md5_file of a path that does not exist', md5_file("$tmp/none.txt"));
    $s = fopen("$tmp/f.txt", 'r'); $c = hash_init('md5');
    show('hash_update_stream on an open stream, bytes read', hash_update_stream($c, $s));
});
run("(3) hash_init: with HASH_HMAC and a key it is an HMAC; update/final/copy continue it", function () {
    $c = hash_init('sha256', HASH_HMAC, 'key'); hash_update($c, 'msg'); $d = hash_copy($c);
    show('hash_final(HMAC context) === hash_hmac', hash_final($c) === hash_hmac('sha256', 'msg', 'key'));
    show('the copy finishes the same', hash_final($d) === hash_hmac('sha256', 'msg', 'key'));
    try { hash_init('sha256', HASH_HMAC); } catch (Throwable $t) { echo "  hash_init('sha256', HASH_HMAC) with no key: ", get_class($t), ": ", $t->getMessage(), "\n"; }
    try { new HashContext(); } catch (Throwable $t) { echo "  new HashContext: ", get_class($t), ": ", $t->getMessage(), "\n"; }
    $c = hash_init('md5'); hash_update($c, 'a');
    echo "  serialize(HashContext) begins: ", substr(serialize($c), 0, 24), "\n";
});
run("(4) hash_equals: constant-time string equality; a non-string throws", function () {
    show("hash_equals('abc', 'abc')", hash_equals('abc', 'abc'));
    show("hash_equals('abc', 'abd')", hash_equals('abc', 'abd'));
    show("hash_equals('abc', 'ab')", hash_equals('abc', 'ab'));
    try { hash_equals('abc', 123); } catch (Throwable $t) { echo "  hash_equals('abc', 123): ", get_class($t), "\n"; }
});
run("(5) the KDFs: hash_pbkdf2, hash_hkdf, mhash and mhash_keygen_s2k", function () {
    show('hash_pbkdf2 sha256, 1000 iterations, 32 hex', strlen(hash_pbkdf2('sha256', 'pw', 'salt', 1000, 32)));
    show('hash_hkdf sha256, 32 bytes', strlen(hash_hkdf('sha256', 'input key', 32, 'info', 'salt')));
    show('mhash exists', function_exists('mhash'));
    show('mhash(MHASH_SHA256, data) === hash sha256 raw', mhash(MHASH_SHA256, 'abc') === hash('sha256', 'abc', true));
    show('mhash with a key === hash_hmac raw', mhash(MHASH_SHA256, 'abc', 'k') === hash_hmac('sha256', 'abc', 'k', true));
    show('mhash_keygen_s2k, 16 bytes', strlen(mhash_keygen_s2k(MHASH_SHA256, 'pw', 'saltsalt', 16)));
    show('mhash_get_hash_name(MHASH_MD5)', mhash_get_hash_name(MHASH_MD5));
});
run("(6) crypt: the salt's prefix picks the method", function () {
    foreach (['ab' => 'DES, 2 chars', '_J9..rasm' => 'extended DES', '$1$rasmusle$' => 'MD5', '$2y$10$' . str_repeat('a', 22) => 'Blowfish',
              '$5$rounds=5000$usesomesillystri$' => 'SHA-256', '$6$rounds=5000$usesomesillystri$' => 'SHA-512', '$9$x' => 'unknown prefix', '' => 'empty salt'] as $salt => $what) {
        $h = crypt('password', $salt);
        echo "  $what: ", strlen($h), " chars, begins ", var_export(substr($h, 0, 4), true), "\n";
    }
    echo "  DES uses only 8 password characters: ", var_export(crypt('password-and-more', 'ab') === crypt('password', 'ab'), true), "\n";
});
run("(7) password_hash / password_verify / password_needs_rehash / password_get_info", function () {
    $h = password_hash('secret', PASSWORD_DEFAULT);
    show('PASSWORD_DEFAULT hash begins', substr($h, 0, 4));
    show('password_verify right', password_verify('secret', $h));
    show('password_verify wrong', password_verify('wrong', $h));
    $c = crypt('secret', '$1$rasmusle$');
    show('password_verify against a crypt() MD5 hash', password_verify('secret', $c));
    $d = crypt('secret', 'ab');
    show('password_verify against a crypt() DES hash', password_verify('secret', $d));
    show('password_verify against an md5() hex digest', password_verify('secret', md5('secret')));
    show('password_needs_rehash, cost 10 asked 12', password_needs_rehash($h, PASSWORD_BCRYPT, ['cost' => 12]));
    show('password_needs_rehash of a crypt MD5 hash', password_needs_rehash($c, PASSWORD_DEFAULT));
    show('password_get_info algoName', password_get_info($h)['algoName']);
    show('password_algos', password_algos());
    $a = password_hash('secret', PASSWORD_ARGON2ID);
    show('argon2id hash verifies', password_verify('secret', $a));
    try { password_hash(str_repeat('a', 73), PASSWORD_BCRYPT); echo "  bcrypt, 73-byte password: hashed\n"; } catch (Throwable $t) { echo "  bcrypt, 73-byte password: ", get_class($t), ": ", $t->getMessage(), "\n"; }
});
run("(8) sodium's comparisons: sodium_memcmp returns 0 on equal; sodium_compare orders little-endian numbers", function () {
    show("sodium_memcmp('abc', 'abc')", sodium_memcmp('abc', 'abc'));
    show("sodium_memcmp('abc', 'abd')", sodium_memcmp('abc', 'abd'));
    try { sodium_memcmp('abc', 'ab'); } catch (Throwable $t) { echo "  sodium_memcmp of unequal lengths: ", get_class($t), ": ", $t->getMessage(), "\n"; }
    show("sodium_compare(\"\\x01\\x00\", \"\\x00\\x01\")", sodium_compare("\x01\x00", "\x00\x01"));
    show("sodium_compare equal", sodium_compare("\x01\x00", "\x01\x00"));
    $n = "\xff\x00"; sodium_increment($n); show('sodium_increment("\xff\x00") bytes', bin2hex($n));
    $a = "\x01\x00"; sodium_add($a, "\x02\x00"); show('sodium_add bytes', bin2hex($a));
});
run("(9) sodium: secretbox, box, seal, AEAD, auth, generichash, shorthash, sign and kx round-trips", function () {
    $k = sodium_crypto_secretbox_keygen(); $n = random_bytes(SODIUM_CRYPTO_SECRETBOX_NONCEBYTES);
    show('secretbox_open(secretbox)', sodium_crypto_secretbox_open(sodium_crypto_secretbox('m', $n, $k), $n, $k));
    show('secretbox_open, wrong key', sodium_crypto_secretbox_open(sodium_crypto_secretbox('m', $n, $k), $n, sodium_crypto_secretbox_keygen()));
    $kp = sodium_crypto_box_keypair();
    show('box_seal_open(box_seal)', sodium_crypto_box_seal_open(sodium_crypto_box_seal('m', sodium_crypto_box_publickey($kp)), $kp));
    show('box_publickey_from_secretkey === box_publickey', sodium_crypto_box_publickey_from_secretkey(sodium_crypto_box_secretkey($kp)) === sodium_crypto_box_publickey($kp));
    show('scalarmult_base(secret) === box_publickey', sodium_crypto_scalarmult_base(sodium_crypto_box_secretkey($kp)) === sodium_crypto_box_publickey($kp));
    $ak = sodium_crypto_aead_xchacha20poly1305_ietf_keygen(); $an = random_bytes(24);
    show('aead decrypt(encrypt)', sodium_crypto_aead_xchacha20poly1305_ietf_decrypt(sodium_crypto_aead_xchacha20poly1305_ietf_encrypt('m', 'ad', $an, $ak), 'ad', $an, $ak));
    show('aead decrypt, other ad', sodium_crypto_aead_xchacha20poly1305_ietf_decrypt(sodium_crypto_aead_xchacha20poly1305_ietf_encrypt('m', 'ad', $an, $ak), 'xx', $an, $ak));
    $mk = sodium_crypto_auth_keygen(); $mac = sodium_crypto_auth('m', $mk);
    show('auth_verify right', sodium_crypto_auth_verify($mac, 'm', $mk));
    show('auth_verify wrong message', sodium_crypto_auth_verify($mac, 'x', $mk));
    show('generichash, no key, 32 bytes', strlen(sodium_crypto_generichash('m')));
    show('generichash with a key differs from without', sodium_crypto_generichash('m', sodium_crypto_generichash_keygen()) !== sodium_crypto_generichash('m'));
    $st = sodium_crypto_generichash_init(); sodium_crypto_generichash_update($st, 'm');
    show('generichash_init/update/final === generichash', sodium_crypto_generichash_final($st) === sodium_crypto_generichash('m'));
    show('shorthash, 8 bytes', strlen(sodium_crypto_shorthash('m', sodium_crypto_shorthash_keygen())));
    $skp = sodium_crypto_sign_keypair(); $sk = sodium_crypto_sign_secretkey($skp); $pk = sodium_crypto_sign_publickey($skp);
    $sig = sodium_crypto_sign_detached('m', $sk);
    show('sign_verify_detached right', sodium_crypto_sign_verify_detached($sig, 'm', $pk));
    show('sign_verify_detached wrong', sodium_crypto_sign_verify_detached($sig, 'x', $pk));
    show('sign_open(sign)', sodium_crypto_sign_open(sodium_crypto_sign('m', $sk), $pk));
    show('sign_seed_keypair from a fixed seed, twice equal', sodium_crypto_sign_seed_keypair(str_repeat('s', 32)) === sodium_crypto_sign_seed_keypair(str_repeat('s', 32)));
    $c = sodium_crypto_kx_keypair(); $s = sodium_crypto_kx_keypair();
    [$crx, $ctx] = sodium_crypto_kx_client_session_keys($c, sodium_crypto_kx_publickey($s));
    [$srx, $stx] = sodium_crypto_kx_server_session_keys($s, sodium_crypto_kx_publickey($c));
    show('kx: client rx === server tx', $crx === $stx);
    show('kdf_derive_from_key, 32 bytes', strlen(sodium_crypto_kdf_derive_from_key(32, 1, 'context!', sodium_crypto_kdf_keygen())));
    show('keygen lengths secretbox/auth/aead', [strlen($k), strlen($mk), strlen($ak)]);
    show('crypto_stream (keystream) length', strlen(sodium_crypto_stream(16, random_bytes(SODIUM_CRYPTO_STREAM_NONCEBYTES), sodium_crypto_stream_keygen())));
    $sk2 = sodium_crypto_secretstream_xchacha20poly1305_keygen();
    [$state, $hdr] = sodium_crypto_secretstream_xchacha20poly1305_init_push($sk2);
    $ct = sodium_crypto_secretstream_xchacha20poly1305_push($state, 'chunk');
    $ps = sodium_crypto_secretstream_xchacha20poly1305_init_pull($hdr, $sk2);
    show('secretstream pull(push)', sodium_crypto_secretstream_xchacha20poly1305_pull($ps, $ct)[0]);
});
run("(10) sodium_crypto_pwhash_str / _verify / _needs_rehash and pwhash", function () {
    $h = sodium_crypto_pwhash_str('secret', SODIUM_CRYPTO_PWHASH_OPSLIMIT_INTERACTIVE, SODIUM_CRYPTO_PWHASH_MEMLIMIT_INTERACTIVE);
    show('pwhash_str begins', substr($h, 0, 9));
    show('pwhash_str_verify right', sodium_crypto_pwhash_str_verify($h, 'secret'));
    show('pwhash_str_verify wrong', sodium_crypto_pwhash_str_verify($h, 'wrong'));
    show('password_verify on the same hash', password_verify('secret', $h));
    show('pwhash_str_needs_rehash, same limits', sodium_crypto_pwhash_str_needs_rehash($h, SODIUM_CRYPTO_PWHASH_OPSLIMIT_INTERACTIVE, SODIUM_CRYPTO_PWHASH_MEMLIMIT_INTERACTIVE));
    show('pwhash, 32 bytes', strlen(sodium_crypto_pwhash(32, 'secret', random_bytes(SODIUM_CRYPTO_PWHASH_SALTBYTES), SODIUM_CRYPTO_PWHASH_OPSLIMIT_INTERACTIVE, SODIUM_CRYPTO_PWHASH_MEMLIMIT_INTERACTIVE)));
    show('scryptsalsa208sha256 functions exist', function_exists('sodium_crypto_pwhash_scryptsalsa208sha256_str'));
});
run("(11) sodium's encoders: bin2hex/hex2bin, bin2base64/base642bin; memzero, pad/unpad", function () {
    show("sodium_hex2bin(sodium_bin2hex('ab'))", sodium_hex2bin(sodium_bin2hex('ab')));
    show("sodium_base642bin(sodium_bin2base64('ab', ORIGINAL))", sodium_base642bin(sodium_bin2base64('ab', SODIUM_BASE64_VARIANT_ORIGINAL), SODIUM_BASE64_VARIANT_ORIGINAL));
    $s = 'secret'; sodium_memzero($s); show('after sodium_memzero', $s);
    show('sodium_unpad(sodium_pad)', sodium_unpad(sodium_pad('abc', 16), 16));
    show('sodium_pad length', strlen(sodium_pad('abc', 16)));
});
foreach (glob("$tmp/*") as $f) unlink($f);
rmdir($tmp);
echo "done\n";
