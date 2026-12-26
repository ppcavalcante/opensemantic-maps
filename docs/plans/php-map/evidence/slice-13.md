# Slice 13: classified — group 13, crypto and randomness

Status: implemented and witnessed (Witness of record, below); qa VERIFIED. sf-implement classified group 13 on
2026-11-22, on branch `php-map` from start commit `72a5b5e` (C146, the user's confirmation of
slice 12's judgement calls 1-24).

## What was built

- **`maps/php.yaml`**: every one of group 13's 341 ids (`class-groups.tsv`, C97 (5)) is decided:
  **215 mapped, 126 excluded, 0 unreviewed** (after fix round 1; the first run's 211 and 130).
  Ids outside group 13 are unchanged.
  - `files-13/check13.py`, run against `git show 72a5b5e:maps/php.yaml`, prints each bound:
    341 ids, 0 unreviewed; the map's 93 exclusion globs are slice 12's, each covering the ids of
    one group only (59 group 8, 19 group 10, 7 group 11, 8 group 12); no id outside group 13
    changed its disposition, labels or reason; no group-13 entry has the seed marker
    (`check13.out`).
  - Exclusions: 126 lines, all exact ids, no glob. No package of group 13 is whole: `standard`
    and `gmp` hold other groups' ids, and the four crypto packages' remainders were each decided
    by name.
  - The header comment now says slice 13 decided group 13 and groups 14-15 stay unreviewed,
    and that the exclusion globs cover group 8, 10, 11, 12 or 13.
- **Generated** by `make generate`: `rules/php/poi-{crypto,guard,sink,propagator}.yaml`,
  `tests/php/generated/` (the same four roles), `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-crypto.php`, `poi-guard.php`, `poi-sink.php` and
  `poi-propagator.php` (extended), the shapes a PHP program writes group 13's names in (tdd
  lines below); fix round 1 added the three verdicts' guard points, the signing request's
  readers, `openssl_csr_new`'s key and the ristretto255 multiplications.
- **`docs/plans/php-map/evidence/files-13/`** (new; Deviations 2): the probes, counts and checks
  the map's notes and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its output kept
  beside it with no machine path in it. No probe reaches the internet or starts a server; the
  keys are throwaway keys each probe makes in a temporary directory.
  - `openssl-probe.php` / `.out`, sections (1)-(21): key generation and export, which calls read
    a `file://` path, a bare path and PEM text, `file://` through another wrapper, the key
    details, the `*_to_file` exporters, pkcs12, sign and verify, the raw RSA primitives,
    `openssl_encrypt`'s ECB and fixed-IV behaviour and GCM's tag, seal and open, pkcs7 and CMS
    (`cms_read` given a path and given the content), `x509_checkpurpose`, `x509_verify`,
    `x509_check_private_key`, SPKI, key agreement, `openssl_digest`, `openssl_pbkdf2`,
    `openssl_random_pseudo_bytes`, the deprecated `*_free` functions, the three opaque classes,
    `openssl_get_cert_locations`' keys and `csr_new`'s key out-parameter.
  - `random-probe.php` / `.out`, sections (1)-(11): seeding and repetition for `mt_rand`,
    `rand`, `shuffle`, `str_shuffle` and `array_rand`; `srand` as `mt_srand`'s alias; self-seeding;
    the engines under a `Randomizer`; `Mt19937` against `mt_srand`; serialization; `lcg_value`'s
    deprecation; `getrandmax`; `uniqid`'s structure; `random_bytes` and `random_int` against a
    seed; the gmp generators; the errors and `IntervalBoundary`.
  - `hash-probe.php` / `.out`, sections (1)-(11): `md5`, `sha1`, `hash` and `crc32`; the file
    digests through the stream layer; `hash_init` with HMAC; `hash_equals`; the KDFs; `crypt`'s
    salt prefixes; `password_hash` and `password_verify` against `crypt` and `md5` hashes;
    `sodium_memcmp` and `sodium_compare`; sodium's round trips; `pwhash`; sodium's encoders.
  - `fix1-probe.php` / `.out` (fix round 1), sections (1)-(13): `openssl_pkcs7_verify` and
    `openssl_cms_verify` with the signer, another certificate and no CA list as the CA, on
    altered content, and with no output path; `csr_export` and `csr_sign`;
    `Random\Engine\Secure::generate`; sodium's box, its key-pair joins and secret halves;
    `scalarmult`; `sign_ed25519_sk_to_curve25519`; ristretto255's random calls and scalar
    multiplications; the scrypt `str_verify`; the secretstream's `rekey`; `auth_verify` given a
    short tag; the engines' `__debugInfo` keys; `sign_publickey_from_secretkey`.
  - `exists13.php` / `.out` with `exists13-functions.txt` (265) and `exists13-classes.txt` (19):
    which group-13 functions and classes the pinned 8.5.12 defines (judgement call 11).
  - `counts13.sh` / `.out`: the oracle's site lines per group-13 name on both corpora.
  - `check13.py`, `cites13.py`, `tally13.py`, `args13.py`, `recall13.py`, `ss-group13.py`, each
    with its `.out` (`args13.err` holds its count line, printed on stderr): the map's bounds, its
    cited lines, the counts below, each `args` list beside the stub's parameter names, group 13's
    rows of the recall tables, and the `source-sink` functions holding a group-13 point.
  - `guard-entry13.py` / `.out` (judgement call 5) and `sinks13.py` / `.out` (judgement calls 3
    and 6): what group 13's guard and sink points change in `tools/compose.py`'s queries.
  - `unprobed13.py` (fix round 1) with `unprobed13.out` and `unprobed13-r0.out`: the group-13
    notes that cite no `files-13` output and do not say they rest on the stub (0 now; 17 in the
    first run's map).
  - `stub-params.php` (slice 12's; Deviations 3) and its output `stub-params.tsv`.
  - `new-functions.tsv`: the functions read here (0 lines; Reads).
- **`docs/plans/php-map/evidence/witness-13.sh`** (Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| sodium | 154 | 110 | 44 | crypto/key-material 47, crypto/cipher 31, crypto/hash 13, crypto/kdf 7, crypto/rng 5, crypto/signature 4, guard/authn 4, propagator/copy 2 |
| openssl | 88 | 53 | 35 | crypto/key-material 27, sink/file-read 17, crypto/signature 13, sink/file-write 12, crypto/cipher 10, guard/authn 3, crypto/hash 1, crypto/kdf 1, crypto/rng 1 |
| random | 55 | 26 | 29 | crypto/rng 26 |
| hash | 25 | 11 | 14 | crypto/hash 6, crypto/kdf 3, sink/file-read 3, guard/authn 1 |
| standard | 15 | 11 | 4 | crypto/hash 4, crypto/rng 4, crypto/kdf 3, sink/file-read 2, guard/authn 1 |
| gmp | 4 | 4 | 0 | crypto/rng 4 |
| **total** | **341** | **215** | **126** | |

The 215 entries carry 255 labels (after fix round 1; the first run's 211 carried 245); 30
entries carry more than one: 6 of them three (the pkcs7 and CMS sign, encrypt and decrypt: their
crypto label, sink/file-read and sink/file-write) and 2 four (the pkcs7 and CMS verify: those
three and guard/authn):

- crypto 210: key-material 74, cipher 41, rng 40, hash 24, signature 17, kdf 14;
- sink 34: file-read 22, file-write 12;
- guard/authn 9; propagator/copy 2.

(`files-13/tally13.py` over the entries whose id `class-groups.tsv` puts in group 13; its last
lines list the multi-label entries and the exclusion lines.)

### Labels by family, with the precedent each follows

- **Generators** (judgement calls 1, 2 and 10). Every generator and seeder is crypto/rng, the
  secure ones and the others alike, and the note says which: `math/rand.Intn` (go.yaml L556),
  `crypto/rand.Read` (go.yaml L130), `random.seed` (python.yaml L1783), `secrets.token_bytes`
  (python.yaml L1822), `java.util.Random` (java.yaml L977), `java.security.SecureRandom`
  (java.yaml L800), `globalThis.Math.random` (javascript.yaml L520), `crypto.randomBytes`
  (javascript.yaml L175). The `Randomizer`'s draws and `Random\Engine::generate` follow
  `java.util.random.RandomGenerator.nextInt` (java.yaml L1172). `uniqid` is crypto/rng noted
  "NOT random", as `uuid.uuid1` (python.yaml L2341). Excluded: the engines' serialization
  hooks, `jump`, `getrandmax`, the interfaces, the enum and the errors.
- **Digests and MACs** (judgement calls 3 and 4). `md5`, `sha1`, `hash`, `hash_hmac`,
  `hash_init`, `mhash`, `openssl_digest` and sodium's `auth`, `generichash` and `shorthash` are
  crypto/hash, the weak ones noted: `crypto/md5.Sum` (go.yaml L113), `hashlib.md5` (python.yaml
  L838), `crypto.createHash` (javascript.yaml L146), `crypto/hmac.New` (go.yaml L110). The file
  digests are also sink/file-read on their path (call 3). `crc32` is excluded (call 4). The
  state functions and `HashContext` are excluded: `hash_init` is the digest's point.
- **Comparisons and password checks** (judgement call 5). `hash_equals` and `sodium_memcmp` are
  guard/authn (`crypto/subtle.ConstantTimeCompare`, go.yaml L184; `hmac.compare_digest`,
  python.yaml L855); `password_verify` and sodium's two `*_str_verify` guard/authn and
  crypto/kdf; `openssl_x509_checkpurpose` guard/authn and sink/file-read on its CA paths; the
  whole-message verdicts `openssl_pkcs7_verify`, `openssl_cms_verify` and
  `sodium_crypto_auth_verify` guard/authn beside their crypto label (fix round 1:
  javax.xml.crypto.dsig.XMLSignature.validate, java.yaml L1629;
  github.com/golang-jwt/jwt/v5.Parse, go-ext-jwt.yaml L11;
  multiprocessing.connection.deliver_challenge, python.yaml L1366).
- **KDFs and password hashing.** `password_hash`, `crypt`, `hash_pbkdf2`, `hash_hkdf`,
  `openssl_pbkdf2`, `mhash_keygen_s2k` and sodium's `pwhash`, `pwhash_str` and
  `kdf_derive_from_key` are crypto/kdf (`crypto/pbkdf2.Key`, go.yaml L126; `hashlib.pbkdf2_hmac`, python.yaml L840;
  `crypto.pbkdf2`, javascript.yaml L168). `password_needs_rehash`, `password_get_info`,
  `password_algos` and sodium's `pwhash_str_needs_rehash` are excluded.
- **Signatures** (judgement calls 5 and 14). `openssl_sign`, `openssl_verify`,
  `openssl_x509_verify`, `openssl_private_encrypt`, `openssl_public_decrypt`, the CSR and SPKI
  signers, the pkcs7 and CMS sign and verify, and sodium's `sign`, `sign_detached`,
  `sign_open` and `sign_verify_detached` are crypto/signature (`crypto/ed25519.Sign`, go.yaml
  L97; `java.security.Signature.sign`, java.yaml L811; `crypto.sign`, javascript.yaml L184).
  The pkcs7 and CMS verify are guard/authn as well (call 5); the raw checks are not.
  `openssl_csr_new` is also crypto/key-material, for the key it makes when given none (call 17).
- **Ciphers** (judgement calls 9 and 14). `openssl_encrypt`, `openssl_decrypt`, `seal`,
  `open`, `public_encrypt`, `private_decrypt`, the pkcs7 and CMS encrypt and decrypt, and
  sodium's AEADs, `secretbox`, `box`, `box_seal`, `stream`, `secretstream` and `ipcrypt` are
  crypto/cipher (`crypto/cipher.AEAD.Seal`, go.yaml L53; `crypto.createCipheriv`,
  javascript.yaml L141).
- **Keys** (judgement calls 6, 7, 12, 16 and 17). Key generation, import, export, derivation and
  agreement are crypto/key-material (`crypto/ecdh.PrivateKey.ECDH`, go.yaml L80;
  `crypto.generateKeyPairSync`, javascript.yaml L159); the six loaders and the signing request's
  two readers also sink/file-read on a `file://` argument (calls 6 and 16), the `*_to_file`
  exporters sink/file-write on their path.
  Excluded: certificate fields, the fingerprint (call 8), lengths, algorithm lists, error
  strings, `*_free`, the opaque classes, public halves (call 7), the ristretto arithmetic but
  its two scalar multiplications (call 7), the secretstream's `rekey` (call 17),
  `Openssl\Session`.
- **Encoders.** sodium's `hex2bin` and `base642bin` are propagator/copy; `bin2hex`,
  `bin2base64`, `memzero`, `pad`, `unpad`, `ip2bin`, `bin2ip`, the version functions and
  `SodiumException` are excluded (call 13).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 326.67 s; load 26.90 / 22.04 / 15.21 before, `uptime` right after 20.06 / 29.79 / 22.33. Engineering's fix round 1 run: real 282.62 s; load 7.27 / 8.85 / 7.97 before, 20.40 / 15.93 / 11.35 after. Its first run: real 157.95 s; load 4.91 / 4.80 / 8.11 before, 8.83 / 6.26 / 8.13 after)

The measured lines below are the witness of record's stage a, `scan-results/php-map/w13/`, 2026-11-22 19:07:52-19:13:19 CET, on the 1,033 rules fix round 1's `make generate` wrote. Its totals, points, over-matches and `source-sink` counts equal engineering's fix round 1 run (a `diff` of the `TOTAL`, `over-match` and `source-sink` lines of the two `php-regress.txt`: empty). Engineering's times are beside the witness's where they differ. The first stage a, 18:24:10-18:27:20, real 189.69 s, ran on the first run's rules and is kept in `scan-results/php-map/w13-pre-fix1/`.

Fix round 1 changed Cacti's lines: `openssl_csr_new`'s new key-material label adds 1 oracle site
and 3 points (below). FreshRSS's lines are identical in both of engineering's runs.

Engineering's run of fix round 1: `scan-results/php-map/fix13/r1/` (`php-regress.txt`,
`regress-load-before.txt`, `regress-load-after.txt`), 2026-11-22 18:54:08-18:58:50 by `date`, on
the 1,033 rules fix round 1's `make generate` wrote (`grep -c '^- id:'` over `rules/php/*.yaml`).

Engineering's first run: `scan-results/php-map/fix13/` (`php-regress.txt`, `regress-load-before.txt`,
`regress-load-after.txt`), 2026-11-22 18:08:23-18:11:01 by `date`, on the 1,023 rules this
slice's `make generate` wrote (778 at `72a5b5e`; `grep -c '^- id:'` over `rules/php/*.yaml`).

- **FreshRSS**: oracle 38.2 s, scan 113.1 s (engineering's fix round 1 run: 22.8 s, 53.9 s; its first run: 18.8 s, 29.4 s) (`4825 findings, 9 errors`); engine errors 9, as
  in slices 7-12.
  - map 3672/3932, +overlay 3698/3932 (4799 and 4917 points).
  - Group 13 added 79 oracle sites (3853 → 3932), and the map found all 79, map alone and with
    the overlay, with no over-match (`files-13/recall13.out`): `sha1` 28, `rand` 10,
    `hash_equals` 8, `random_bytes` 8, `hash` 7, `md5` 5, `hash_hmac`, `random_int`,
    `password_verify` and `uniqid` 2 each, `crypt`, `password_hash` and `shuffle` 1 each
    (`password_verify`'s 2 site lines count once per label, guard and crypto; so do
    Cacti's two-label sites below).
  - The scan's 87 group-13 findings are those 79 points and 8 in `tests/`, which the recall
    sets apart as test-file sites (a scratch count over `poi.jsonl`'s `where.test`).
  - Over-matches: map 1, +overlay 92, as slice 12.
  - Floor `0/0` and `0/0`. `source-sink` map 33, +overlay 33.
- **Cacti**: oracle 84.7 s, scan 80.4 s (engineering's fix round 1 run: 71.7 s, 124.6 s; its first run: 54.7 s, 47.6 s) (`8833 findings, 0 errors`; 8832 in the first run); engine errors 0.
  - map 8587/8595, +overlay 8594/8595 (9734 and 9750 points; the witness's first stage a, on the
    first run's rules: 8586/8594, 8593/8594, 9731 and 9747).
  - Group 13 added 151 oracle sites (8444 → 8595), all found map alone and with the overlay,
    with no over-match (`recall13.out`): among them `md5_file`'s 10 crypto/hash and 10
    sink/file-read points, the openssl loaders' 5 and 5, the 2 exporters' file-write
    points, and `openssl_csr_new`'s 1 site line (`cli/genkey.php:277`) under each of its two
    crypto labels. Fix round 1's key-material label is the 151st site, and the 3 more points:
    `tools/recall.py` counts each label's points by api and role (L728, L734), and both labels
    are crypto, so the call's 2 points count once per label. Every site is a function call: none of group 13's classes or methods has a site on
    either corpus.
  - Over-matches: map 3, +overlay 11, as slice 12.
  - Floor `0/0` and `0/0`. `source-sink` map 243, +overlay 243.

(The per-api misses are the `misses / over-matches` blocks of
`scan-results/php-map/regress/<corpus>/php.recall-{map,overlay}.txt`.)

- recall: freshrss map 3672/3932 93.4%
- recall: freshrss +overlay 3698/3932 94.0%
- recall: cacti map 8587/8595 99.9%
- recall: cacti +overlay 8594/8595 100.0%
- time: oracle freshrss 38.2 s, oracle cacti 84.7 s, scan freshrss 113.1 s, scan cacti 80.4 s, regress 326.67 s, load 20.06/29.79/22.33

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600; `make -pn regress-php`), so no time watch is opened. Both
+overlay lines are above 90.0%, so no recall watch is opened (C103). The scans took longer
than slice 12's witness for FreshRSS and less for Cacti (FreshRSS 55.4 → 113.1 s, Cacti
92.9 → 80.4 s) with 255 more rules, at a 1-minute load of 26.90 before and 20.06 after (5- and
15-minute 29.79 and 22.33 after), against 19.89 after slice 12's; the rules and the load are
not separated. The first stage a, on the first run's rules at a load of 3.53 before, took 29.3 s
and 68.9 s. The largest value, FreshRSS's scan, is 6.3% of `SCAN_SECONDS`.

Group 13's names with oracle sites and no point, each excluded (`counts13.out`): Cacti's
`mt_getrandmax` (8 site lines), `openssl_cipher_iv_length` (2) and `password_needs_rehash` (2).
The oracle lists every surface name's typed uses, so excluded names stay out of the recall's
denominator.

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **0**. The
+overlay lists are 33 (FreshRSS) and 243 (Cacti), as in slice 12, and every function on them
was read in an earlier slice.

- The set was computed as the witness's reads check keys it: `"\(.file):\(.function_line)"`
  and `.function` from `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`, less
  the keys of every earlier slice's `- read:` lines (a scratch script, slice 12's with the slice
  number changed; it wrote the empty `files-13/new-functions.tsv`).
- Only 2 functions on either +overlay list hold a group-13 point (`files-13/ss-group13.out`),
  both Cacti's and both read before:
  - `cli/genkey.php:1 <file>` (read in slice 9): `openssl_pkey_get_private` and
    `openssl_pkey_get_public` file-read (228, 229) on `"file://$privkey"` and
    `"file://$pubkey"`, the paths the operator gives on the command line (`cli_check.php`),
    and the two `*_to_file` exporters' file-write (287, 307) into `CACTI_PATH_PKI` (33).
  - `lib/poller.php:1706 resource_cache_out` (read in slice 10): `md5_file($mypath)` (1730),
    before the copy the slice-10 read covers.
- Neither function's pair changed: each was on the list before group 13 for its other sinks
  (`files-13/sinks13.out`: `source-sink` is 243 functions with and without group 13's sink
  points). Both were re-read at the new lines only; no `- read:` line is added (C105).

## Findings

The brief's four lists, each read in the code. "Site" is an oracle site line
(`counts13.out`).

1. **Non-cryptographic generators making a password, token, salt or id.**
   - Cacti `lib/auth.php:514` (`user_copy`, a new user): `$user_auth['password'] =
     mt_rand(100000, 10000000)`, stored as is. Cacti's password check cannot match a 6-8 digit
     string, so it is a placeholder that disables password login, not a secret.
   - Not secrets, each read: Cacti `user_admin.php:602` `reset_perms = mt_rand()`, a change
     marker `is_user_perms_valid` (`lib/auth.php:4512`) compares with the session's copy and
     never sends to a client; temporary names (`lib/functions.php:9482`
     `uniqid((string) mt_rand())`, `cli/splice_rrd.php:70` `uniqid('', true)`,
     `include/csrf.php:350`, `plugins.php:442`/`464` and `install/functions.php:541` `rand()`
     table names); `poller.php:974` `rand()` as a pid; `aggregate_graphs.php:1882` `rand()` tag
     keys; `graphs.php:2624` an `mt_rand()` cache-buster; `lib/installer.php:962` `mt_rand(2, 64)`
     as a test input; `snmp_cred_version`'s `uniqid('', true)` (`lib/api_device.php:1252`,
     `lib/snmp.php:1693`, `lib/utility.php:834`), a cache version. FreshRSS's `rand()` sites
     choose housekeeping one time in 31 (`app/Controllers/feedController.php:766`, `963`,
     `app/Utils/httpUtil.php:53`, `501`, and `app/Models/FormAuth.php:144`, 1 in 11), sleep
     jitter (`p/api/query.php:49`, `54`, `118`) and a favicon's cache age (`p/f.php:42`, `73`);
     `shuffle($users)` orders the refresh (`app/actualize_script.php:70`);
     `lib/Minz/Request.php:467`'s `uniqid()` keys a session's notification
     (`setNotification`, 475); `lib/lib_install.php:116`'s `generateSalt` hashes
     `uniqid(more_entropy: true)` with `random_bytes(32)`.
   - The other generator sites are `random_bytes` and `random_int` (Cacti 15 and 15, FreshRSS
     10 and 2) and Cacti's `openssl_random_pseudo_bytes` (1).
2. **md5, sha1 or crc32 for a password or token.**
   - Read and not for a secret: Cacti `lib/auth.php:4206` (the SHA-1 prefix the Pwned
     Passwords range API takes), `lib/rrd.php:527` (the RRDtool proxy's RSA key pinned by an MD5
     fingerprint from `phpseclib`, compared with `hash_equals` at 529), `lib/snmp.php:1736`
     (`sha1` of the SNMP credentials as a key of an in-process map, 1807, 1949),
     `lib/rrd.php:5892`-`5893` (`sha1(random_int(…))` variable names). No `crc32` site on either
     corpus; FreshRSS's `hash('crc32b', …)` (`app/Models/Feed.php:496`) names a legacy favicon.
3. **`==`/`!=` comparisons of a hash or token where `hash_equals` could be used.**
   - Cacti compares its tokens with `hash_equals` at 10 site lines (`guard-entry13.out`).
   - FreshRSS `p/api/pshb.php:51`: `$hubJson['key'] !== $key`, a cross-check after `$key` was
     already used to find the feed by file name (`keys/' . $key . '.txt'`, 29); a timing
     difference tells nothing the lookup did not.
4. **`openssl_*` calls with a fixed IV or ECB: none.** Cacti's only `openssl_encrypt`
   (`lib/auth.php:4410`) uses `CACTI_SECRET_CIPHER`, `aes-256-gcm` (39), with an IV of
   `openssl_cipher_iv_length` bytes from `openssl_random_pseudo_bytes` (4407) and a tag;
   `openssl_decrypt` (4449) takes the IV and tag from the stored value, and GCM refuses a wrong
   tag (`openssl-probe.out` (9)). FreshRSS calls no `openssl_*` function.
5. **Withheld pending disclosure.** Findings in Cacti `compat_password_verify` (`lib/auth.php`),
   `cli/copy_user.php` and `import_public_key_meets_minimum` (`lib/import.php`), and in FreshRSS
   `updateKey` (`app/Utils/feverUtil.php`) and `checkToken` (`p/api/greader.php`); their notes are
   kept privately until each project has them.

### Judgement calls

Each is kept as classified until the user confirms it (C97's per-slice confirmation, as slices
8-12). The cost names what a query loses or gains; `tools/compose.py`'s default sources are
http-request, cli-arg, env and ipc (L48); a source and a sink with the same line and api are one
call (`point()` L79-L80, L91); `q_sink_sanitizer` (L98-L104) lists a function with a sink and no
sanitizer point of any facet, and `q_entrypoint_guard` (L107-L113) a function with an entrypoint
and no guard point. No crypto point takes part in any of the three queries: `role(r) == "crypto"`
is none of source, sink, sanitizer, entrypoint or guard, so a crypto label changes the
inventory, not a query's function list.

1. **Every generator is crypto/rng, secure or not; the note says which.**
   - Mapped: `mt_rand`, `rand`, `lcg_value`, `mt_srand`, `srand`, `shuffle`, `str_shuffle`,
     `array_rand`, `uniqid` (judgement call 10), the gmp generators and seed, the three seedable
     engines and their `generate`, `Random\Engine::generate`, the `Randomizer` and its nine
     draws; and the secure ones, `random_bytes`, `random_int`, `Random\Engine\Secure` and its
     `generate`, `openssl_random_pseudo_bytes`, sodium's `randombytes_*` and the two ristretto255
     random calls. The seeders are points, as `math/rand.Seed` (go.yaml L576), `random.seed`
     (python.yaml L1783) and `java.util.Random.setSeed` (java.yaml L989).
   - Measured: `mt_srand(42)` makes `mt_rand`, `rand`, `shuffle`, `str_shuffle` and
     `array_rand` repeat; `srand` is `mt_srand`'s alias; two fresh processes with no seed call
     draw differently; `Mt19937(42)`, `PcgOneseq128XslRr64(42)` and `Xoshiro256StarStar(42)`
     repeat under a `Randomizer`, `Secure` does not; `new Randomizer()` uses `Secure`;
     `Mt19937(99)` gives `mt_srand(99)`'s sequence; `gmp_random_seed` makes the gmp draws
     repeat; `random_bytes` and `random_int` ignore `mt_srand` (`files-13/random-probe.out`
     (1)-(5), (9), (10)).
   - Precedent: every map labels its non-secure generators crypto/rng with "NOT
     cryptographically secure" (math/rand.Intn, go.yaml L556; random.randint, python.yaml
     L1779; java.util.Random, java.yaml L977; globalThis.Math.random, javascript.yaml L520)
     and its secure ones crypto/rng (crypto/rand.Read, go.yaml L130; secrets.token_bytes,
     python.yaml L1822; java.security.SecureRandom, java.yaml L800; crypto.randomBytes,
     javascript.yaml L175).
   - The `Randomizer` and its draws, and `Random\Engine::generate`, follow
     `java.util.random.RandomGenerator.nextInt` (java.yaml L1172): the label cannot say which
     engine runs, the note names both cases.
   - Cost as classified: a query for crypto/rng returns both kinds, and only the note tells a
     `random_bytes` from an `mt_rand`. Cost of the alternative (exclude the non-secure ones):
     a token made by `mt_rand` or `str_shuffle` would have no point at all, the case this
     label exists for (Findings 1 lists the corpora's uses; none makes a secret token).

2. **The engines' and `Randomizer`'s `__unserialize` are excluded, departing from Python's
   `random.Random.setstate`** (python.yaml L1759, crypto/rng "restoring a saved state makes the
   output reproducible").
   - Measured: `unserialize(serialize($engine))` continues the saved sequence, for an engine
     and for a `Randomizer` over `Mt19937`; `Secure` refuses serialization
     (`random-probe.out` (6)).
   - The hook is what `unserialize()` calls; a program rarely names it. The map's other
     unserialization hooks are excluded the same way ("the unserialization hook: unserialize
     is the point", `uri.Uri\Rfc3986\Uri.__unserialize`, this map), and `getstate` is excluded
     in Python too (random.Random.getstate, python.yaml L16263).
   - Cost as classified: an explicit `$engine->__unserialize($state)` gets no point; a
     restore through `unserialize()` gets that call's point only, a deserialize point, not an
     rng one. Cost of the alternative: one more crypto/rng row per engine on a call no corpus
     writes (0 oracle sites, `files-13/counts13.out`).

3. **The file digests are sink/file-read on their path, besides crypto/hash**: `md5_file`,
   `sha1_file`, `hash_file`, `hash_hmac_file` (both labels) and `hash_update_file` (file-read
   only; `hash_init` is the digest's point). `hash_update_stream` is excluded: the stream's open
   is the point.
   - Measured: each opens the path through PHP's stream layer: a `data://` URL and a
     `php://filter` URL are read, a missing path warns "Failed to open stream"
     (`files-13/hash-probe.out` (2)).
   - Precedent: no other map has a by-path digest. `hashlib.file_digest` (python.yaml L837)
     takes an open file and is crypto/hash only. The readers that open a path are
     sink/file-read (`os.ReadFile`, go.yaml L942; `standard.file_get_contents`, this map).
   - Departs from slice 10's exclusions of calls that open a path but return no content:
     the stat family (slice-10 call 3; `standard.filesize`, this map) and the format probes
     (`standard.getimagesize`, `finfo_file`, slice-10 call 7). A digest is a function of the
     whole content: it confirms a guessed file's content, and a `phar://`, `php://filter`
     or URL path reaches its wrapper as `file_get_contents` does.
   - On the corpora: Cacti's 10 `md5_file` and FreshRSS's 1 `sha1_file` oracle site lines
     (`counts13.out`) get a file-read point (the FreshRSS one is in `tests/`, a test-file site the recall sets apart).
   - Cost as classified: on Cacti (`files-13/sinks13.out`, +overlay and map alone), the
     10 `md5_file` points are in 9 functions. One, `get_md5_hash` (`lib/functions.php:9265`),
     is on `sink − sanitizer` only through its point: it hashes one of the program's own
     include files for a cache-busting URL (its caller, 9386). `source-sink` is 243 functions
     with and without them; the one digest holder on it, `resource_cache_out`, was there for
     its other sinks (Reads). FreshRSS has no point: its `sha1_file` site is in `tests/`.
   - Cost of the alternative (crypto/hash only): a traversal into `md5_file($_GET['f'])`
     has no sink point, and `source-sink` misses it.

4. **`crc32` is excluded; `hash('crc32b', …)` keeps `hash`'s point.**
   - Measured: `crc32('abc')` equals `hash('crc32b', 'abc')` (`hash-probe.out` (1)).
   - Precedent: hash/crc32.* (go.yaml L1379), binascii.crc32 (python.yaml L4233), zlib.crc32
     (python.yaml L24109), java.util.zip.CRC32* (java.yaml L3506): non-cryptographic
     checksums, excluded in every map.
   - Cost as classified: a CRC used as an id or an integrity check gets no point, while the
     same value through `hash('crc32b')` gets a crypto/hash point (the form cannot read the
     algorithm name). FreshRSS's `Feed.php:496` (`hash('crc32b', …)` for a legacy favicon
     name) is such a point. Cost of the alternative: every CRC in an archive or protocol
     check would be a crypto point.

5. **The comparisons, the password checks and the whole-message verdicts are guard/authn; the
   raw signature primitives are crypto/signature only** (rewritten in fix round 1; the first
   run had the three verdicts crypto only, and said every map did).
   - guard/authn: `hash_equals` and `sodium_memcmp` (constant-time equality: crypto/hmac.Equal,
     go.yaml L109; crypto/subtle.ConstantTimeCompare, go.yaml L184; hmac.compare_digest,
     python.yaml L855; java.security.MessageDigest.isEqual, java.yaml L792;
     crypto.timingSafeEqual, javascript.yaml L202); `password_verify`,
     `sodium_crypto_pwhash_str_verify` and `…scryptsalsa208sha256_str_verify` (the credential
     check, with crypto/kdf beside it: `BasicAuth`, go-ext-echo.yaml L127, guard/authn, and
     `ldap.ldap_bind`, this map, slice 12 call 12, guard/authn with a second label);
     `openssl_x509_checkpurpose` (the chain check: crypto/x509.Certificate.Verify, go.yaml
     L237; java.security.cert.CertPathValidator.validate, java.yaml L820).
   - guard/authn as well as their crypto label (fix round 1): `openssl_pkcs7_verify` and
     `openssl_cms_verify` (`args` [0], the input path whose content is checked; the CA and
     untrusted-certificates paths at 3 and 4, and `openssl_cms_verify`'s detached-signature file
     at 7, keep their file-read label, and the flags are never listed) and
     `sodium_crypto_auth_verify` ([0, 1], the tag and the message compared, as `hash_equals`'s
     two strings; the key at 2 stays in the crypto/hash list). Each returns the verdict on a
     whole message: the S/MIME and CMS calls check the signature over the content and, unless
     the no-verify flag is given, the signer's chain against the CA files, as
     `openssl_x509_checkpurpose` does; `auth_verify` checks a MAC in constant time, the work
     `hash_hmac` and `hash_equals` do in two calls, the second a guard.
     - Precedent, the verdicts: javax.xml.crypto.dsig.XMLSignature.validate (java.yaml L1629,
       guard/authn, "the boolean is the verdict"), github.com/golang-jwt/jwt/v5.Parse
       (go-ext-jwt.yaml L11, guard/authn: "verifies the token"), and
       multiprocessing.connection.deliver_challenge (python.yaml L1366, guard/authn: it checks
       the peer's HMAC with hmac.compare_digest).
     - Measured: `openssl_pkcs7_verify` and `openssl_cms_verify` return true with the signer's
       certificate as the CA, false with another CA, false with no CA list, and false on altered
       content with the no-verify flag (`files-13/fix1-probe.out` (1), (2); `openssl-probe.out`
       (11), (12)); `sodium_crypto_auth_verify` returns true or false, and throws on a tag of
       the wrong length (`hash-probe.out` (9); `fix1-probe.out` (11)).
   - crypto/signature only: `openssl_verify`, `openssl_x509_verify`, `openssl_spki_verify`,
     sodium's `sign_open` and `sign_verify_detached`. Each checks one signature over the bytes
     or key it is given and says nothing of whose key it is: crypto/ed25519.Verify (go.yaml
     L98), java.security.Signature.verify (java.yaml L812) and crypto.verify (javascript.yaml
     L203) are crypto/signature only. Measured: `openssl_verify` returns 1 on the right data, 0 on
     other data and false with a key it cannot use (`openssl-probe.out` (7)).
   - Measured, the password checks and comparisons: `password_verify` accepts a
     `password_hash` hash, a `crypt()` MD5 or DES hash and a sodium `pwhash_str` hash, and
     refuses an `md5()` hex digest (`hash-probe.out` (7), (10)); `hash_equals` throws on a
     non-string; `sodium_memcmp` returns 0 or -1 and throws on unequal lengths ((4), (8)).
   - Cost as classified, measured on both corpora's `poi.jsonl` with `files-13/guard-entry13.py`
     (`guard-entry13.out`, fix round 1's regress): FreshRSS has 10 group-13 guard points in 10
     functions and no entrypoint function, so `entrypoint − guard` is 0 in every variant. Cacti
     has 11 points in 9 functions; none of its 16 entrypoint functions holds one, and
     `entrypoint − guard` is 16 as classified, 16 without group 13's guard points and 16 without
     the password checks only, map alone and +overlay alike. Neither corpus calls the three
     verdicts (0 site lines, `counts13.out`), so their guard label adds no point here. On these
     corpora the label changes no query's list; a query for guard points lists 10 and 9 more
     functions.
   - Cost of the first run's choice (the three verdicts crypto only): `entrypoint − guard` is 0 and 16, the same
     on these corpora (`guard-entry13.out`, "without fix round 1's three"). In a project whose
     webhook or message handler is an entrypoint and checks the message with
     `openssl_pkcs7_verify` or `sodium_crypto_auth_verify` alone, the handler would be listed on
     `entrypoint − guard`; and the map disagreed with itself: `openssl_x509_checkpurpose`'s chain
     check was a guard, the same check inside `openssl_pkcs7_verify` was not.
   - Cost of the alternative not taken (the raw primitives guard/authn too): Cacti's 5 `openssl_verify` site lines are in
     4 functions (`guard-entry13.out`, "functions holding a raw signature primitive"; a scratch
     listing of their points): `import_read_package_data` (`lib/import.php:635`) and
     `import_package` (724), `package_template` (`lib/package.php:727`) and
     `package_file_get_contents` (`package_import.php:659`, 702). None is an entrypoint
     function, so `entrypoint − guard` stays 16; FreshRSS has none. Two of them show why the raw
     call is no verdict: `import_read_package_data` verifies a package against the public key
     the package itself carries (`import_package_get_public_key`, `lib/import.php:423-430`),
     whose trust is a separate check (the comment at 629, "A preview skips the trust gate"),
     and `package_template` verifies the signature it has just made. As guards, such functions
     would leave `entrypoint − guard` in a project where they are handlers.
   - Cost of the alternative for the password checks (crypto/kdf only): the same counts on these
     corpora. The 3 `password_verify` site lines (FreshRSS `app/Models/FormAuth.php:56` and
     `p/api/greader.php:221`, Cacti `lib/auth.php:4551`) would carry no guard point, and in a
     project whose login handler is an entrypoint and checks the password with
     `password_verify` alone, the handler would be listed on `entrypoint − guard`.

6. **openssl's six key and certificate loaders, and the signing request's two readers, are
   sink/file-read on argument 0; the other calls that take a key or certificate are not.**
   - The loaders: `openssl_pkey_get_private`, `openssl_get_privatekey`,
     `openssl_pkey_get_public`, `openssl_get_publickey`, `openssl_x509_read` and
     `openssl_x509_parse`, crypto/key-material and sink/file-read; and, since fix round 1,
     `openssl_csr_get_public_key` and `openssl_csr_get_subject` (judgement call 16).
   - Measured: each reads a `file://` path and parses PEM text; a bare path, a missing
     `file://` path, `file://compress.zlib://…`, `compress.zlib://…` and `data://…` give
     false: the read is OpenSSL's own, not PHP's stream layer (`openssl-probe.out` (2), (3)).
     `openssl_sign` with a `file://` key and `openssl_private_decrypt` with one also work ((7),
     (8)); `openssl_x509_fingerprint` reads one too, as do the two CSR readers, loaders since fix
     round 1 ((2)).
   - Precedent: crypto/tls.LoadX509KeyPair (go.yaml L220) is sink/file-read and
     crypto/key-material, crypto/tls.X509KeyPair (go.yaml L222) key-material only; PHP has one
     call for both, and a string argument can be either.
   - On the corpora: Cacti's 5 loader site lines (`counts13.out`) are 3 `file://` paths
     (`cli/genkey.php:228` and `229`, `lib/package.php:390`) and 2 PEM strings
     (`lib/html_form.php:811`, a stored setting's certificate, and one in a function whose
     finding is withheld pending disclosure): 2 file-read points on calls that read no file as
     called.
   - Cost as classified: on Cacti (`sinks13.out`), the 5 loader points are in 4
     functions: `cli/genkey.php`'s file scope (2, the operator's `file://` paths),
     `form_cert_box` (`lib/html_form.php:786`, a stored setting's PEM), `get_package_public_key`
     (`lib/package.php:388`, a fixed `file://` path) and one whose finding is withheld
     pending disclosure (Findings 5).
     `source-sink` is 243 functions with and without them;
     `cli/genkey.php` was on it for its other sinks (Reads).
   - Cost of the alternative (no file-read on the loaders): `genkey.php`'s CLI-given key paths
     have no sink. Of labelling every key or certificate argument (sign, verify, encrypt,
     export, …): a file-read point on most openssl calls, almost all with a key object.
   - `openssl_x509_fingerprint` is excluded (a digest: crypto.X509Certificate.*,
     javascript.yaml L1183; crypto/x509.*, go.yaml L1288; judgement calls 8 and 16), so its
     `file://` read has no point (Limits 3). The first run excluded the two CSR readers with
     it; fix round 1 maps them (judgement call 16).
   - The plain-path calls are sink/file-read or file-write whatever: the exporters'
     `*_to_file` path, the S/MIME and CMS input, output and certificate-file paths, and
     `openssl_x509_checkpurpose`'s CA list. Measured: they take a plain filesystem path;
     `compress.zlib://` and `file://` are refused ((5), (11)).
   - `openssl_cms_read` is crypto/key-material only: its `$input_filename` is the data. Given
     the PEM file's path, a missing path or the PEM text, only the text returned true
     (`openssl-probe.out` (12)).

7. **A public key derived from a secret key is crypto/key-material; the public half of a key
   pair is excluded.**
   - Mapped: `sodium_crypto_box_publickey_from_secretkey`,
     `sodium_crypto_sign_publickey_from_secretkey` and `sodium_crypto_scalarmult_base`, as
     crypto.subtle.getPublicKey (javascript.yaml L196), whose input is a private key.
     Measured: `box_publickey_from_secretkey` and `scalarmult_base` of the secret key equal
     `box_publickey` (`hash-probe.out` (9)); `sign_publickey_from_secretkey` of the secret key
     equals `sign_publickey` (`fix1-probe.out` (13)).
   - Excluded: `sodium_crypto_{box,kx,sign,kem,kem_mlkem768}_publickey` and
     `…ed25519_pk_to_curve25519`, as Go's public-key accessors (crypto.*, go.yaml L1252;
     crypto/ed25519.*, go.yaml L1266; crypto/mlkem.*, go.yaml L1274). The secret halves
     (`*_secretkey`) are mapped, as crypto/ed25519.PrivateKey.Seed (go.yaml L95).
   - The ristretto255 scalar multiplications are crypto/key-material, as X25519's
     `scalarmult` and `scalarmult_base` (fix round 1; the first run excluded them with the rest
     of the arithmetic). Measured: `scalarmult_ristretto255(a, b*G)` equals
     `scalarmult_ristretto255(b, a*G)`, the key agreement `scalarmult` gives
     (`fix1-probe.out` (8), (6)): `scalarmult_ristretto255` is labelled as crypto/ecdh.PrivateKey.ECDH
     (go.yaml L80), `…_base` as crypto.subtle.getPublicKey (javascript.yaml L196). The rest of
     the arithmetic (point addition and subtraction; scalar addition, subtraction,
     multiplication, complement, negation, inversion and reduction; `is_valid_point`;
     `from_hash`: 11 ids) stays excluded, as crypto/elliptic.* (go.yaml L1268); its two random
     calls are crypto/rng.
   - Departs from Go for the derivations (crypto/ecdh.*, go.yaml L1262, excludes "public-key
     accessors") and for the two ristretto255 multiplications (crypto/elliptic.*, go.yaml
     L1268, excludes "deprecated curve arithmetic"), and follows JavaScript; the two maps
     disagree.
   - Cost as classified: five more key-material rows, on calls none of the corpora makes (0
     sodium sites, `counts13.out`). Cost of Go's choice: a function that holds a secret key
     only to derive its public key, or that agrees a key over ristretto255, has no key-material
     point. Cost of the first run's split: a protocol built on ristretto255 had no key point
     where the same protocol on X25519 had one.

8. **`openssl_x509_fingerprint` is excluded**, as the fingerprints in crypto.X509Certificate.*
   (javascript.yaml L1183) and Go's certificate fields (crypto/x509.*, go.yaml L1288).
   - It reads a `file://` path as the loaders do (`openssl-probe.out` (2)); that read has no
     point, as at the other calls that use or compute something of a certificate (judgement
     call 16, Limits 3).
   - Cost: a certificate pin computed with it gets no point; the comparison of the pin gets
     `hash_equals`'s if it uses one. Cacti's RRDtool proxy pins an MD5 fingerprint from
     `phpseclib`'s `getFingerprint('md5')` (Findings 2), outside the surface either way.

9. **Decryption and verification outputs are no source.** `openssl_decrypt`,
   `openssl_private_decrypt`, `openssl_open`, the pkcs7 and CMS decrypts and sodium's opens
   and decrypts are crypto/cipher only, as crypto/cipher.AEAD.Open (go.yaml L52) and
   crypto/rsa.DecryptOAEP (go.yaml L137). Cost: a decrypted value that came from a request
   (an encrypted cookie) is traced only by the request's own source.

10. **`uniqid` is crypto/rng, noted "NOT random"**, as uuid.uuid1 (python.yaml L2341), a
    time-based id. Measured: 13 hex digits whose first 8 are the Unix time; with
    `more_entropy` a decimal from the combined LCG is appended (`random-probe.out` (8)).
    Cost: a query for rng points lists it beside the generators; the note tells it apart.
    Cost of excluding it: Cacti's and FreshRSS's 8 `uniqid` site lines (`counts13.out`),
    used for a request id, temporary file names, a salt's input and a configuration version
    (Findings 1), would
    have no point.
    - Contrary precedent: java.rmi.server.UID* (java.yaml L2943) is excluded as "an
      identifier unique to its host". This map follows Python's `uuid.uuid1` instead, for the
      cost above: the corpora use `uniqid` for a salt's input and temporary file names
      (Findings 1), and with the Java choice those uses would have no point.

11. **Ids absent from the pinned 8.5.12 are labelled from the stub's documentation**: 50
    functions and 3 classes (`files-13/exists13.out`): 8.6's `ipcrypt`, `kem`, `xof`,
    `bin2ip`/`ip2bin` and `Openssl\*`; `gmp_random` (removed in 8.0); `sodium_crypto_kx`, the
    `sodium_randombytes_*` functions and the `sodium_library_version_*`/`sodium_version_string`
    functions, which the stub declares `@since 7.2` and 8.5.12 does not define.
    - Cost: their labels are not probed; each note says so. A corpus on 8.6 would be the
      first measurement.

12. **`Openssl\Psk` is crypto/key-material; `Openssl\Session` and its members are excluded.**
    A pre-shared key is a key (javax.crypto.spec.SecretKeySpec, java.yaml L1244;
    crypto.createSecretKey, javascript.yaml L150); a session is resumption state
    (ssl.SSLSession, python.yaml L18231; crypto/tls.*, go.yaml L1286). `Psk.psk` and
    `Psk.identity` are excluded as the constructor's values read back. Cost: an
    `Openssl\Session::import` of attacker bytes has no point; Python and Go take the same
    cost.

13. **sodium's `hex2bin` and `base642bin` are propagator/copy; `bin2hex` and `bin2base64`
    are excluded**, as encoding/hex.DecodeString and encoding/base64.Encoding.DecodeString
    (go.yaml L330, L315) and base64.b64decode (python.yaml L222) against the encoders
    (go.yaml L1329, L1321; python.yaml L4119). standard's `hex2bin`, `bin2hex`,
    `base64_decode` and `base64_encode` are group 14's and unreviewed; group 14 decides
    whether they match.

14. **`openssl_private_encrypt` and `openssl_public_decrypt` are crypto/signature;
    `openssl_public_encrypt` and `openssl_private_decrypt` are crypto/cipher**, as
    crypto.privateEncrypt, crypto.publicDecrypt (javascript.yaml L171, L173) and
    crypto.publicEncrypt, crypto.privateDecrypt (L174, L170). Measured: `private_encrypt`'s
    block is PKCS#1 type 1 (`0001ff…`) and is not `openssl_sign`'s output, which hashes first
    (`openssl-probe.out` (8)). Cost: a program that encrypts with the private key to hide
    data (not to sign) is listed as a signature.

15. **`openssl_pkcs7_verify` and `openssl_cms_verify` are sink/file-write on their output paths
    whatever the call's arity** (fix round 1, label question A). The roles' `args` ([2, 5, 6]:
    the signers' certificates, the content and the PKCS#7 structure) are metadata; the
    generator's function form is `openssl_pkcs7_verify(...)`, so a call that passes no output
    path gets the point too.
    - Measured: the two-argument `openssl_pkcs7_verify($in, PKCS7_NOVERIFY)` and a
      `openssl_cms_verify` with no output path wrote no file (`files-13/fix1-probe.out` (1),
      (2)); `poi-sink.php`'s `csr_files` pins the point on the two-argument form.
    - On the corpora: neither calls either function (0 oracle site lines, `counts13.out`).
    - Cost as classified: its file-read point on the input path already puts the function on
      `sink − sanitizer` when no sanitizer point is in the function (`tools/compose.py` L102),
      and on `source-sink` when a source is beside it in the function (L86-L91); the file-write point adds an effect the call does
      not have, so `--facet file-write` (`tools/compose.py` L88, L101) lists the function for
      both queries though nothing is written.
    - Alternative: a D18.8 entry (`tricky: true` with a `match:`) whose pattern needs a third
      argument (`openssl_pkcs7_verify($A, $B, $C, ...)`). The mutant `r1-pkcs7verify-arity`
      (tdd lines) is that pattern: it misses the two-argument line. Costs, as slice 11 measured
      for its curl alternative (slice-11.md call 2, confirmed as excluded in C145):
      - a hand-written pattern beside the generated forms, which needs a hand-written fixture
        (`build/generate.py` L216-L224 refuses a tricky entry without one);
      - recall cannot see it: `tools/recall.py` skips every `match:` entry (L692), so the
        verifies' sites would leave the denominator;
      - it still gives the point to a call that passes `null` at 2 and stops there, or names
        only the signers' file;
      - the `match:` is the body of every label of its entry (`build/generate.py` L129), so the
        guard, crypto and file-read labels would lose the two-argument call too, unless the
        file-write label were written as an entry of its own.
      The generated form is kept.

16. **The signing request's two readers are crypto/key-material and sink/file-read, as the
    certificate's and key's; `openssl_x509_fingerprint` stays excluded** (fix round 1, label
    question B; the first run excluded all three).
    - Mapped: `openssl_csr_get_public_key` (the request's public key, as `openssl_pkey_get_public`
      given a certificate and `openssl_spki_export` give theirs, this map;
      java.security.KeyFactory.generatePublic, java.yaml L779) and `openssl_csr_get_subject` (the
      request's subject fields, as `openssl_x509_parse` gives a certificate's, this map), each
      crypto/key-material and sink/file-read on argument 0, as crypto/x509.ParseCertificateRequest
      (go.yaml L252) and crypto/tls.LoadX509KeyPair (go.yaml L220).
    - Measured: both read a `file://` path and parse PEM text; a bare path is not read
      (`openssl-probe.out` (2)).
    - The rule, labelling the effect: a call whose job is to load a certificate, a signing
      request or a key and return it or its fields is a loader, and its argument, PEM text or a
      `file://` path, gets sink/file-read (now eight calls, judgement call 6). A call that takes
      one to use it (sign, verify, encrypt, export, `checkpurpose`'s certificate) or to compute
      something of it (`openssl_x509_fingerprint`'s digest, an identifier: crypto.X509Certificate.*,
      javascript.yaml L1183; crypto/x509.*, go.yaml L1288) gets no file-read, though OpenSSL reads
      a `file://` path at `openssl_sign`'s and `openssl_private_decrypt`'s key and at the
      fingerprint's certificate (`openssl-probe.out` (2), (7), (8)).
    - Not the same reasoning as `hash_update_file` (judgement call 3): its parameter is a path
      and every call reads a file; the openssl argument is a path only when it starts `file://`.
    - On the corpora: 0 sites of the three (`counts13.out`).
    - Cost as classified: two more key-material and two more file-read rows; a `file://` read
      through a sign, verify, export or fingerprint call has no point (Limits 3). Cost of the
      first run's choice: a request read from a `file://` path had no point while the same read
      of a certificate did.
    - Contrary precedent for the subject reader's crypto label: crypto/x509.* (go.yaml L1288)
      excludes "certificate/CRL/CSR data fields read after parsing". `openssl_csr_get_subject`
      parses the request and returns its subject in one call, as `openssl_x509_parse` (this map,
      crypto/key-material) does for a certificate, and is labelled with it; a crypto label joins
      no query, so the cost is in the inventory only (one more key-material row). The alternative
      (sink/file-read only) would part it from `openssl_x509_parse`. Cost of labelling every call that reads a `file://` key or
      certificate: a file-read point on most openssl calls, almost all with a key object
      (judgement call 6).

17. **`openssl_csr_new` is crypto/key-material as well as crypto/signature; the secretstream's
    `rekey` stays excluded** (fix round 1, label question E).
    - `openssl_csr_new` with a variable holding no key fills it with a new private key
      (`openssl-probe.out` (21)): the effect of `openssl_pkey_new` (this map) and
      crypto/rsa.GenerateKey (go.yaml L142). The key-material label's `args` is [1], the key
      variable. The form cannot tell an empty variable from a key object, so every
      `openssl_csr_new` gets both points (`poi-crypto.php`'s `openssl_ops` line, with a key,
      carries both).
      - On the corpora: Cacti's `cli/genkey.php:277` (`counts13.out`), which passes the key it
        loaded at 228 or made at 246 and exported as PEM at 252: the key-material point is on a
        call that makes none.
      - Cost of the first run's choice (crypto/signature only): a key generated by
        `openssl_csr_new` had no key-material point.
    - `sodium_crypto_secretstream_xchacha20poly1305_rekey` replaces the state's key with one
      derived from it, in place, and returns null; a pusher that rekeys alone is no longer read
      by its puller (`fix1-probe.out` (10)). No key goes in or comes out: it is state plumbing,
      as the hash-state methods (hashlib.blake2b.update, python.yaml L10943; `hash.hash_update`,
      this map), and the stream's key has its points at `init_push` and `init_pull`.
      - Cost: a stream that rekeys gets no point for it; its pushes and pulls keep theirs.
        Alternative, crypto/kdf (as `sodium_crypto_kdf_derive_from_key`, this map): a point on a
        call with no key argument to name. 0 sites on the corpora.

## Limits

1. **Most group-13 labels have 0 corpus sites.** Neither corpus calls sodium, the `random`
   extension's classes, gmp's generators or most of openssl (`files-13/counts13.out`); FreshRSS
   uses only the digests, `rand`, `random_bytes`, `random_int`, `uniqid`, `shuffle`, `crypt`,
   the password functions and `hash_equals`. Those labels are checked by fixtures and probes only.
2. **50 functions and 3 classes are not on the pinned 8.5.12** (judgement call 11): their
   labels rest on the stub's documentation.
3. **The forms do not read an argument's value**, so these have no point or one that does not
   tell the case:
   - the algorithm name (`hash('md5', …)` and `hash('sha256', …)` are one label; `crc32b`
     through `hash` keeps its point, judgement call 4);
   - `openssl_encrypt`'s cipher name and IV: an ECB mode, a fixed IV or a zero IV is in the
     note only (`openssl-probe.out` (9));
   - `crypt`'s salt prefix and `password_hash`'s algorithm and cost;
   - a `file://` string at a key or certificate argument of a call other than the six loaders
     and the two signing-request readers (judgement calls 6 and 16: `openssl_sign`,
     `openssl_private_decrypt`, `openssl_x509_fingerprint`, …), and a `Randomizer`'s engine
     when it was built elsewhere;
   - a seed's value: `mt_srand(time())` and `mt_srand(42)` are one point.
   A D18.8 entry (`tricky: true` with a `match:`) could read a literal; none is written.
4. **An engine or a `Randomizer` held in an untyped variable gets no point** for its
   `generate` or draws (the typed and ctor forms only; the fixture's `$other->getInt(1, 6)`
   is the negative). A `Randomizer` passed as a typed parameter or made with `new` in the
   function gets them.
5. **The raw signature checks are not guards** (judgement call 5, rewritten in fix round 1): a
   function that checks a signature with `openssl_verify`, `openssl_x509_verify`,
   `openssl_spki_verify`, `sodium_crypto_sign_open` or `sodium_crypto_sign_verify_detached`
   gets no guard point, whether or not it checks the key's trust elsewhere; one that verifies a
   whole S/MIME or CMS message, a sodium MAC with `sodium_crypto_auth_verify`, or a MAC with
   `hash_hmac` and `hash_equals`, gets one. On Cacti, the 4 functions with `openssl_verify`
   carry no guard point for it, and none is an entrypoint function (`guard-entry13.out`).
6. **Functions read before are not re-read** (C105), as slice 12 Limits 8.
7. **A loader's file-read point does not tell a path from PEM text** (judgement call 6): of
   Cacti's 5 loader points, 2 are on PEM strings (`lib/html_form.php:811`, and one in a function
   whose finding is withheld pending disclosure; `sinks13.out`).
8. **The S/MIME and CMS verifies' file-write point does not read the arity** (judgement call
   15): a two-argument `openssl_pkcs7_verify`, which writes nothing, gets it.
9. **`openssl_csr_new`'s key-material point does not tell a made key from a given one**
   (judgement call 17): Cacti's one call passes a key and still gets it.

## Deviations

1. **`witness-13.sh`** (new, outside row 13's file list) was written at 17:23:31, after the
   start commit `72a5b5e` (17:20:46; the file's mtime and the commit's date), and is
   `witness-12.sh` with N=13, the logs named `w13-*`, `witness-13.sh` and
   `slice-13.md` in its comments and usage, and its immutability base `e4e31fb` (`diff` of the
   two: 30 changed lines, 15 each side).
2. **`evidence/files-13/`** (new, outside row 13's file list): the probes, counts and checks the
   map's notes, the reads and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its
   output kept beside it, with no machine path in it. The probes make their keys, certificates
   and files in a temporary directory they remove; none reaches the internet or opens a socket
   (a grep for socket and curl calls over the four probes printed 0 each). `random-probe.php`
   (3) runs two child `php -n -r 'echo mt_rand();'` processes. Fix round 1 added
   `fix1-probe.php` and `unprobed13.py` there under the same rules (`### Checks run here (fix
   round 1)`).
3. **`files-13/stub-params.php` is slice 12's with its comment changed** (the slice number and
   the stub directories read: openssl, sodium, random, hash, gmp, standard; `diff` of the two:
   2 lines). `args13.py` is `args12.py` with the group changed (`diff`: 6 lines, the docstring,
   its usage line and the group test).
4. **The stream-row fixtures** (the brief's "a file-point positive at the path argument and a
   negative off it"): the positive, `hash_file('sha256', 'https://example.invalid/…')`
   (`poi-sink.php:581`), has no red: the stream rows already list every `path=` function of the
   surface, `hash_file` among them, mapped or not (`build/lang/php.py`'s `_stream`), so the
   `https://` row's rule matched that line before this slice. Its file-read point, beside it, is
   new and has its red. The negative, the same literal at `hash_hmac_file`'s key (583), has its
   red in the `https-anycall` mutant (tdd lines).
5. **`04-slices.md` is not edited** (the brief's file list excludes it), as slices 10-12.
   `docs/plans/express-map/.gate-3-review.json` is modified in the working tree and untouched
   by this slice.
6. **`tests/tools/test_oracle_php.py` (P37, slice 3's oracle jail test) is fixed here**, by the
   main agent, outside row 13's file list. The first two runs of the witness's stage b failed
   `make check` on P37 alone (`Witness of record`), and both times on the same race. The test samples the
   oracle's `php` children with `ps`. Its filter skipped an exiting process shown as `(php)`
   but not an exited, not yet reaped one, which macOS `ps -o args=` shows as `<defunct>`. So
   the one oracle process was counted twice: `{(59411, '/opt/homebrew/Cellar/php/8.5.12_1/bin/php
   -n -d allow_url_fopen=0'), (59411, '<defunct>')}` in the first run, the same with pid 45923 in
   the second. The launcher reaps `php` in `communicate()` (`tools/oracle/php/launch.py`
   L148-L156), so the window is short; P37 passed in slices 10-12's `make check` and alone 3 of 3
   before the fix (4.87-4.91 s; those three runs' output was not kept). The filter now also skips `<defunct>` (L1005-L1008); what the
   test asserts is unchanged. `files-13/zombie-args.py` (`.out`) shows it on an unreaped
   `/bin/sleep 0`: `zombie args: ['<defunct>'] stat: Z`, `old filter counts it: True  new filter
   counts it: False`. After the fix P37 alone passed 3 of 3 (`scan-results/php-map/w13/
   p37-alone-after-fix.txt`), and the third stage b's `make check` ran on it. The race has no
   deterministic red in the suite; the two failed logs are its record.

## Checks run here

The first run's checks, kept as its record; fix round 1's are in `### Checks run here (fix
round 1)`, under `## Fix round 1`.

- `build/validate.py maps/php.yaml`: `maps/php.yaml: ok (0 errors)`;
  `build/fmt_map.py --check maps/php.yaml` exit 0 (`scan-results/php-map/fix13/validate.txt`,
  `fmt.txt`; also run before `make generate`).
- `files-13/check13.py` against `git show 72a5b5e:maps/php.yaml` (`check13.out`): (1) 341 ids,
  mapped 211, excluded 130, unreviewed 0; (2) 93 globs, 59 covering group 8, 19 group 10, 7
  group 11 and 8 group 12, none two groups; (3) no id outside group 13 changed; (4) 0 seed
  markers in group 13. Exit 0.
- `files-13/args13.py` (`args13.out`; its count line is its stderr, `args13.err`): `checked 179
  args lists, 0 missing`, exit 0. Every list was read beside the stub's names: each names the
  data, the key or passphrase, the IV or additional data, a path, or the password and hash
  compared, never an algorithm name, an options or flags integer, a padding constant, a key or
  context handle's identity, or a length. The notes name them.
- `files-13/cites13.py` (`cites13.out`): `154 distinct citations, 1 to read by hand`; the one is
  (corrected in fix round 1: the line was L1252, `### Checks run here (fix round 1)`)
  `random.Random\Engine\Mt19937.__unserialize`'s "departs from … python.yaml L1759", whose
  line is `random.Random.setstate`, the api the reason names. The citations in this file were
  checked by a scratch script that prints the api on each cited line: all name the api the
  text names (the two-line and bare `L<n>` ones by hand). The "this map" ones by a grep of each
  id in `maps/php.yaml`.
- `files-13/exists13.php` (`exists13.out`): `checked 265 functions and 19 classes`; 50
  `nofunc` and 3 `noclass` lines (judgement call 11).
- `make generate` (detached): started 17:44:14 (`generate.log`'s first line), log written
  17:56:33 (its mtime), about 739 s; not run under `time`, and its exit status was not captured.
  Its log ends with each map's coverage line, and `build/generate.py --check maps/php.yaml`
  afterwards printed `maps/php.yaml: 1023 rules in 8 role files; 8 fixture files` and
  `generated output matches maps/`, exit 0 (`fix13/drift-php.txt`). Load 7.39 / 17.27 / 18.47
  during it (17:48), 5.54 / 7.75 / 12.84 after (`generate-load-during.txt`,
  `generate-load-after.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 907, excluded 2385, unreviewed 2724
    (slice 12's 696, 2255 and 3065, with group 13's 211 and 130).
  - `rules/php/`: 1023 rules in 8 role files (778 at `72a5b5e`): crypto 4 → 209, guard 5 → 11,
    sink 431 → 463, propagator 24 → 26.
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file
  (`fix13/green-<role>.txt`): `poi-crypto.php` 74/74, `poi-guard.php` 9/9, `poi-sink.php`
  180/180, `poi-propagator.php` 19/19, and the unchanged `poi-source.php` 63/63,
  `poi-sanitizer.php` 19/19, `poi-config.php` 21/21, `poi-entrypoint.php` 10/10.
- The positives' reds cover every group-13 id a hand fixture annotates (93 of group 13's 245
  rule ids; the generated fixtures carry every one): each red's list equals the fixture's new
  `ruleid` ids (crypto 72, guard 5, sink 14, propagator 2; `fix13/redcmp.txt`, a scratch
  comparison against the fixtures at `72a5b5e`).
- The PHP rule tests (`tools/test-rules.sh`'s loop restricted to `rules/php/`, a scratch copy,
  `--timeout 0`): `passed=16 failed=0`, every PHP rule with a positive, real 12.36 s
  (`fix13/php-rule-tests.txt`).
- `make php-test` (detached, `/usr/bin/time -p`): real 604.29 s, exit 0; `Ran 119 tests in
  103.624s`, `OK (skipped=2)` and `Ran 208 tests in 500.258s`, `OK (skipped=2)`; load 4.06 /
  6.71 / 11.96 before, 3.78 / 4.62 / 8.11 after (`fix13/php-test.txt`,
  `php-test-load-before.txt`, `php-test-load-after.txt`).
- `make regress-php` (detached, timed): above.
- The probes, each rerun after its last edit, exit 0: `openssl-probe.php`, `random-probe.php`,
  `hash-probe.php`, `exists13.php`; each output identical to the kept `.out`
  (`diff -q`). A grep for `Users`, `/private` and `/var/` over the `.out` files printed one line,
  `openssl-probe.out`'s heading (8), whose `public_encrypt/private_decrypt` matched; no path. `counts13.sh`, `recall13.py`, `ss-group13.py`,
  `guard-entry13.py` and `sinks13.py` exit 0 on this regress's records.
- The classification witness's step (1) with N=13 (a scratch copy of its lines,
  `fix13/step1.txt`): `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 341;
  unreviewed ∩ group 13: 0; decided ∩ group 13: 341; seed exit=0 and seed ∩ group 13: 0.
- The immutability check (the same copy, `fix13/step1.txt`): `diff=0`, `status=0`.
- The reads' key set: no `- read:` line is added; the earlier slices' reads cover both +overlay
  lists (`files-13/new-functions.tsv`, 0 lines).
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are runs against scratch rules built by `generate.build(...,
out_root=scan-results/php-map/fix13/out)` from a copy of `maps/php.yaml` without group 13's 211
entries (`fix13/redbuild.log`: `dropped 211 group-13 entries`, 778 rules in 8 role files;
outputs `fix13/red-<role>.txt`). The negatives' reds are mutant role files, each the regenerated
role file with one rule's guard removed (`scan-results/php-map/fix13/mut/<name>.yaml`, made by a
scratch script; outputs `mut/red-<name>.txt`). Every green is the run on the rules this slice's
`make generate` wrote (`fix13/green-<role>.txt`), `opengrep scan --test --timeout 0 --config
rules/php/poi-<role>.yaml tests/php/poi-<role>.php`. Each red's "no YAML rule" list equals the
fixture's new `ruleid` ids (`fix13/redcmp.txt`). The first run's lines keep its counts (74/74,
9/9, 180/180); fix round 1's lines, after them, have their reds against the first run's rules
regenerated from its map (`scan-results/php-map/fix13/r1/out0/`), their mutants under
`fix13/mut/r1-*` (outputs `fix13/r1/mut-verify-as-guard.txt` and
`fix13/r1/mut-pkcs7verify-arity.txt`), and their greens on the rules fix round 1's `make generate` wrote
(`fix13/r1/green-<role>.txt`: crypto 79/79, guard 12/12, sink 182/182), the earlier lines
passing in the same runs. Fix round 1 also says plainly, in three lines below, that their
negatives exercise no guard of the generated rule (the review's Minor 5).

tdd: hand crypto fixture `tests/php/poi-crypto.php`, group 13's positives (12-186: the generators and seeders through the functions (`mt_srand`, `mt_rand`, `rand`, `srand`, `lcg_value`, `random_bytes`, `random_int`, `uniqid`, `str_shuffle`, `shuffle`, `array_rand`, `openssl_random_pseudo_bytes`, `gmp_random_seed`, `gmp_random_bits`), the `Randomizer`'s draws on a typed parameter and through `new`, the engines through `new` and `Mt19937::generate`, `Random\Engine::generate` on a typed parameter; the digests, MACs and KDFs; openssl's ciphers, keys, signatures and digest; sodium's ciphers, keys, signatures, MAC, hash, KDFs and ristretto255's random scalar) — red: against the scratch rules: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-crypto.php 'ruleid' annotation with no YAML rule=poi-php-crypto-cipher--openssl-openssl__decrypt, poi-php-crypto-cipher--openssl-openssl__encrypt, poi-php-crypto-cipher--openssl-openssl__public__encrypt, poi-php-crypto-cipher--openssl-openssl__seal, poi-php-crypto-cipher--sodium-sodium__crypto__aead__xchacha20poly1305__ietf__encrypt, poi-php-crypto-cipher--sodium-sodium__crypto__box__seal, poi-php-crypto-cipher--sodium-sodium__crypto__secretbox, poi-php-crypto-cipher--sodium-sodium__crypto__secretbox__open, poi-php-crypto-hash--hash-hash, poi-php-crypto-hash--hash-hash__file, poi-php-crypto-hash--hash-hash__hmac, poi-php-crypto-hash--hash-hash__init, poi-php-crypto-hash--openssl-openssl__digest, poi-php-crypto-hash--sodium-sodium__crypto__auth, poi-php-crypto-hash--sodium-sodium__crypto__auth__verify, poi-php-crypto-hash--sodium-sodium__crypto__generichash, poi-php-crypto-hash--standard-md5, poi-php-crypto-hash--standard-md5__file, poi-php-crypto-hash--standard-sha1, poi-php-crypto-kdf--hash-hash__hkdf, poi-php-crypto-kdf--hash-hash__pbkdf2, poi-php-crypto-kdf--openssl-openssl__pbkdf2, poi-php-crypto-kdf--sodium-sodium__crypto__kdf__derive__from__key, poi-php-crypto-kdf--sodium-sodium__crypto__pwhash__str, poi-php-crypto-kdf--standard-crypt, poi-php-crypto-kdf--standard-password__hash, poi-php-crypto-key-material--openssl-openssl__pkcs12__read, poi-php-crypto-key-material--openssl-openssl__pkey__derive, poi-php-crypto-key-material--openssl-openssl__pkey__export, poi-php-crypto-key-material--openssl-openssl__pkey__get__details, poi-php-crypto-key-material--openssl-openssl__pkey__get__private, poi-php-crypto-key-material--openssl-openssl__pkey__get__public, poi-php-crypto-key-material--openssl-openssl__pkey__new, poi-php-crypto-key-material--openssl-openssl__x509__read, poi-php-crypto-key-material--sodium-sodium__crypto__box__keypair, poi-php-crypto-key-material--sodium-sodium__crypto__box__publickey__from__secretkey, poi-php-crypto-key-material--sodium-sodium__crypto__scalarmult, poi-php-crypto-key-material--sodium-sodium__crypto__secretbox__keygen, poi-php-crypto-key-material--sodium-sodium__crypto__sign__secretkey, poi-php-crypto-key-material--sodium-sodium__crypto__sign__seed__keypair, poi-php-crypto-rng--gmp-gmp__random__bits, poi-php-crypto-rng--gmp-gmp__random__seed, poi-php-crypto-rng--openssl-openssl__random__pseudo__bytes, poi-php-crypto-rng--random-Random_x5c_Engine-generate, poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Mt19937, poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Mt19937-generate, poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Secure, poi-php-crypto-rng--random-Random_x5c_Engine_x5c_Xoshiro256StarStar, poi-php-crypto-rng--random-Random_x5c_Randomizer, poi-php-crypto-rng--random-Random_x5c_Randomizer-getBytesFromString, poi-php-crypto-rng--random-Random_x5c_Randomizer-getInt, poi-php-crypto-rng--random-Random_x5c_Randomizer-shuffleArray, poi-php-crypto-rng--random-lcg__value, poi-php-crypto-rng--random-mt__rand, poi-php-crypto-rng--random-mt__srand, poi-php-crypto-rng--random-rand, poi-php-crypto-rng--random-random__bytes, poi-php-crypto-rng--random-random__int, poi-php-crypto-rng--random-srand, poi-php-crypto-rng--sodium-sodium__crypto__core__ristretto255__scalar__random, poi-php-crypto-rng--standard-array__rand, poi-php-crypto-rng--standard-shuffle, poi-php-crypto-rng--standard-str__shuffle, poi-php-crypto-rng--standard-uniqid, poi-php-crypto-signature--openssl-openssl__csr__new, poi-php-crypto-signature--openssl-openssl__csr__sign, poi-php-crypto-signature--openssl-openssl__private__encrypt, poi-php-crypto-signature--openssl-openssl__sign, poi-php-crypto-signature--openssl-openssl__verify, poi-php-crypto-signature--openssl-openssl__x509__verify, poi-php-crypto-signature--sodium-sodium__crypto__sign__detached, poi-php-crypto-signature--sodium-sodium__crypto__sign__verify__detached` — green: `74/74: ✓ All tests passed`
tdd: poi-crypto.php `$raw = $mt->generate();` (61) on a `Random\Engine\Mt19937` gives no `Random\Engine::generate` point (the subclass redeclares `generate`; its own rule is the point) — red: the mutant `fix13/mut/enginegenerate-untyped.yaml`, the rule as `$X->generate(...)`: `73/74: 1 unit tests did not pass: ✖ poi-php-crypto-rng--random-Random_x5c_Engine-generate missed lines: [], incorrect lines: [61]` — green: the poi-crypto.php run above, 74/74
tdd: poi-crypto.php `$o = $other->getInt(1, 6);` (67) on an untyped receiver gives no `Randomizer.getInt` point — red: the mutant `fix13/mut/getint-untyped.yaml`, the rule as `$X->getInt(...)`: `73/74: 1 unit tests did not pass: ✖ poi-php-crypto-rng--random-Random_x5c_Randomizer-getInt missed lines: [], incorrect lines: [67]` — green: the poi-crypto.php run above, 74/74
tdd: poi-crypto.php `$e = md5_file($path);` (88) gives no `md5` point. This exercises no guard or form of the generated rule, a bare `md5(...)`: it pins the engine's exact-name matching against an invented prefix pattern (fix round 1, Minor 5) — red: the mutant `fix13/mut/md5-prefix.yaml`, the rule as any function whose name begins `md5`: `73/74: 1 unit tests did not pass: ✖ poi-php-crypto-hash--standard-md5 missed lines: [], incorrect lines: [88]` — green: the poi-crypto.php run above, 74/74
tdd: poi-crypto.php `$q = $ctx->hash('sha256', $data);` (104), a method named `hash`, gives no `hash` point. This exercises no guard or form of the generated rule, a bare `hash(...)`: it pins that the engine's function pattern does not match a method call, against an invented method form (fix round 1, Minor 5) — red: the mutant `fix13/mut/hash-method.yaml`, the rule with `$O->hash(...)` added: `73/74: 1 unit tests did not pass: ✖ poi-php-crypto-hash--hash-hash missed lines: [], incorrect lines: [104]` — green: the poi-crypto.php run above, 74/74
tdd: hand guard fixture `tests/php/poi-guard.php`, group 13's positives (25-40: `hash_equals`, `sodium_memcmp`, `password_verify`, `sodium_crypto_pwhash_str_verify`, `openssl_x509_checkpurpose`) — red: against the scratch rules: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-guard.php 'ruleid' annotation with no YAML rule=poi-php-guard-authn--hash-hash__equals, poi-php-guard-authn--openssl-openssl__x509__checkpurpose, poi-php-guard-authn--sodium-sodium__crypto__pwhash__str__verify, poi-php-guard-authn--sodium-sodium__memcmp, poi-php-guard-authn--standard-password__verify` — green: `9/9: ✓ All tests passed`
tdd: poi-guard.php `return $this->password_verify($pw, $stored);` (45), a project's own method, gives no `password_verify` point. This exercises no guard or form of the generated rule, a bare `password_verify(...)`: it pins that the engine's function pattern does not match a method call, against an invented method form (fix round 1, Minor 5) — red: the mutant `fix13/mut/passwordverify-method.yaml`, the rule with `$O->password_verify(...)` added: `8/9: 1 unit tests did not pass: ✖ poi-php-guard-authn--standard-password__verify missed lines: [], incorrect lines: [45]` — green: the poi-guard.php run above, 9/9
tdd: hand sink fixture `tests/php/poi-sink.php`, group 13's positives (551-585: the file digests' file-read on their path, `hash_update_file`, the loaders' `file://` argument, the two `*_to_file` exporters, `openssl_pkcs7_sign` and `openssl_pkcs7_verify` (file-read and file-write), `openssl_x509_checkpurpose`'s CA list, and `hash_file` and `hash_hmac_file` with a literal URL) — red: against the scratch rules: `[00.78][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-file-read--hash-hash__file, poi-php-sink-file-read--hash-hash__hmac__file, poi-php-sink-file-read--hash-hash__update__file, poi-php-sink-file-read--openssl-openssl__pkcs7__sign, poi-php-sink-file-read--openssl-openssl__pkcs7__verify, poi-php-sink-file-read--openssl-openssl__pkey__get__private, poi-php-sink-file-read--openssl-openssl__x509__checkpurpose, poi-php-sink-file-read--openssl-openssl__x509__read, poi-php-sink-file-read--standard-md5__file, poi-php-sink-file-read--standard-sha1__file, poi-php-sink-file-write--openssl-openssl__pkcs7__sign, poi-php-sink-file-write--openssl-openssl__pkcs7__verify, poi-php-sink-file-write--openssl-openssl__pkey__export__to__file, poi-php-sink-file-write--openssl-openssl__x509__export__to__file` — green: `180/180: ✓ All tests passed`. The `https://` stream point at `hash_file`'s path (581) has no red: the row's rule matched there before this slice (Deviations 4)
tdd: poi-sink.php `$f = hash_hmac_file('sha256', $path, 'https://example.invalid/key');` (583) gives no `https://` stream point, the literal being at the key, not the `path=` argument, while `hash_file`'s path literal (581) gets the row's point — red: the mutant `fix13/mut/https-anycall.yaml`, the row's rule matching the literal at any argument of any call or `new`: `179/180: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--stream-https_c_s_s missed lines: [], incorrect lines: [285, 460, 583]` (285 and 460 are slices 11's and 12's negatives) — green: the poi-sink.php run above, 180/180
tdd: hand propagator fixture `tests/php/poi-propagator.php`, sodium's decoders (60-67: `sodium_hex2bin`, `sodium_base642bin`) — red: against the scratch rules: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-copy--sodium-sodium__base642bin, poi-php-propagator-copy--sodium-sodium__hex2bin` — green: `19/19: ✓ All tests passed`
tdd: fix round 1's crypto positives in `tests/php/poi-crypto.php`: `openssl_csr_get_public_key` and `openssl_csr_get_subject` as crypto/key-material, `openssl_csr_new` as crypto/key-material beside crypto/signature (with a null key variable, 196-198, and on the first run's line with a key, 133-134), and `sodium_crypto_scalarmult_ristretto255` and its `_base` as crypto/key-material (188-204) — red: against the first run's rules, regenerated from the first run's map (`scan-results/php-map/fix13/r1/out0/`, 1023 rules, the count the first run's `make generate` wrote): `[00.20][ERROR]: Found rule id mismatch - file=tests/php/poi-crypto.php 'ruleid' annotation with no YAML rule=poi-php-crypto-key-material--openssl-openssl__csr__get__public__key, poi-php-crypto-key-material--openssl-openssl__csr__get__subject, poi-php-crypto-key-material--openssl-openssl__csr__new, poi-php-crypto-key-material--sodium-sodium__crypto__scalarmult__ristretto255, poi-php-crypto-key-material--sodium-sodium__crypto__scalarmult__ristretto255__base` — green: `79/79: ✓ All tests passed`
tdd: fix round 1's guard positives in `tests/php/poi-guard.php`: `openssl_pkcs7_verify`, `openssl_cms_verify` and `sodium_crypto_auth_verify` as guard/authn (50-58) — red: against the first run's rules (as above): `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-guard.php 'ruleid' annotation with no YAML rule=poi-php-guard-authn--openssl-openssl__cms__verify, poi-php-guard-authn--openssl-openssl__pkcs7__verify, poi-php-guard-authn--sodium-sodium__crypto__auth__verify` — green: `12/12: ✓ All tests passed`
tdd: poi-guard.php `$d = openssl_verify($data, $sig, $pub, OPENSSL_ALGO_SHA256);` (59), a raw signature check, gives no guard point (judgement call 5). No generated guard rule names `openssl_verify`, so this pins the classification, not a rule's guard: it turns red if a guard entry for the raw primitive is added — red: the mutant `fix13/mut/r1-verify-as-guard.yaml`, the `openssl_pkcs7_verify` guard rule widened with `openssl_verify(...)`: `11/12: 1 unit tests did not pass: missed lines: [], incorrect lines: [59]` — green: the poi-guard.php run above, 12/12
tdd: fix round 1's sink positives in `tests/php/poi-sink.php`: `openssl_csr_get_public_key` and `openssl_csr_get_subject` with a `file://` path as sink/file-read (591-594) — red: against the first run's rules (as above): `[00.86][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-file-read--openssl-openssl__csr__get__public__key, poi-php-sink-file-read--openssl-openssl__csr__get__subject` — green: `182/182: ✓ All tests passed`
tdd: poi-sink.php `$v = openssl_pkcs7_verify($in, PKCS7_NOVERIFY);` (596), the two-argument form, gets the file-write point though it writes nothing (judgement call 15; the rules existed in the first run, so the first run's rules pass it and it has no rule-absent red) — red: the mutant `fix13/mut/r1-pkcs7verify-arity.yaml`, the file-write rule as `openssl_pkcs7_verify($A, $B, $C, ...)`, call 15's D18.8 alternative: `181/182: 1 unit tests did not pass: missed lines: [596], incorrect lines: []` — green: the poi-sink.php run above, 182/182

## Fix round 1

The independent label review (C102) returned FIX FIRST: 1 Major, 5 Minor and 5 label
questions. Every item and what changed, in `maps/php.yaml` (`$S/fix13r1.py`, a scratch script
that edits the entries and lays the file out with `build/fmt_map.py`'s render), the hand
fixtures and this file:

- **Major: call 5 was wrong about precedent, and the slice disagreed with itself.** Three maps
  label whole-message verifiers guard/authn (java.yaml L1629, go-ext-jwt.yaml L11, python.yaml
  L1366), and `openssl_pkcs7_verify` and `openssl_cms_verify` check the signer's chain as
  `openssl_x509_checkpurpose` does. `openssl_pkcs7_verify`, `openssl_cms_verify` (guard `args`
  [0], the input path whose content is checked) and `sodium_crypto_auth_verify` ([0, 1], the
  tag and message compared) are now guard/authn as well, each keeping its crypto label; the raw
  primitives stay crypto/signature only. Call 5 is rewritten with both sides' precedent, the
  costs re-measured (`guard-entry13.py`, extended with the first run's count and the primitives'
  alternative), and Limits 5 and the Labels by family follow. The verdicts were probed
  (`files-13/fix1-probe.out` (1), (2), (11)).
- **Minor 1:** the C-row is C97 (5) (04-slices.md row 13: "crypto and randomness (C97 (5))").
  The other C-rows this file cites (C97's per-slice confirmation, C102, C103, C105, C145, C146)
  were read in 04-slices.md and name what the text says.
- **Minor 2: wrong neighbours.** The four SHAKE256 and TurboSHAKE256 notes now cite
  crypto/sha3.SumSHAKE256 (go.yaml L173), crypto/sha3.NewSHAKE256 (L167) and hashlib.shake_256
  (python.yaml L852); `openssl_pkey_get_public` and `openssl_get_publickey` cite
  java.security.KeyFactory.generatePublic (java.yaml L779); the three derived-public-key notes
  and call 7 cite crypto/ecdh.* (go.yaml L1262) as the departure. `cites13.py` re-run:
  `161 distinct citations, 2 to read by hand`, both departures the notes name
  (`### Checks run here (fix round 1)`).
- **Minor 3: notes resting on the stub.** `files-13/unprobed13.py` lists every group-13 note
  that cites no `files-13` output and does not say it rests on the stub: 17 in the first run's
  map (`unprobed13-r0.out`), 0 now (`unprobed13.out`). Each of the 17 claims was probed
  (`fix1-probe.php`, sections (3)-(9) and (13)) or already was (`hash-probe.out` (7), (10)), and
  the note cites it. `sodium_crypto_sign_publickey_from_secretkey` cited `hash-probe.out` (9),
  which probed only the box key; it now cites `fix1-probe.out` (13).
- **Minor 4: copy-paste slips.** The Pcg and Xoshiro `__debugInfo` reasons now cite their own
  `__states` key (`fix1-probe.out` (12)); `openssl_x509_free`'s reason no longer says "the key
  stays usable"; `openssl_pkcs7_encrypt`'s and `openssl_cms_encrypt`'s notes say "the
  recipients' certificates", not "the certificates and key".
- **Minor 5: three negatives guard nothing.** The `md5-prefix`, `hash-method` and
  `passwordverify-method` mutants remove no form of the generated rule, which is a bare
  `md5(...)`, `hash(...)` and `password_verify(...)`: they pin the engine's exact-name and
  function-versus-method matching against invented patterns. The tdd lines now say so.
- **Label question A** is judgement call 15 (the verifiers' file-write on any arity, kept).
- **Label question B** is judgement call 16: `openssl_csr_get_public_key` and
  `openssl_csr_get_subject` are now crypto/key-material and sink/file-read; the fingerprint
  stays excluded, its reason rewritten.
- **Label question C:** call 10 cites `java.rmi.server.UID*` (java.yaml L2943) as contrary
  precedent.
- **Label question D:** call 7. `sodium_crypto_scalarmult_ristretto255` and its `_base` are now
  crypto/key-material, as X25519's; a probe showed the same agreement
  (`fix1-probe.out` (8)).
- **Label question E** is judgement call 17: `openssl_csr_new` gains crypto/key-material; the
  secretstream's `rekey` stays excluded, its reason rewritten from a probe.

Group 13 after the round: **215 mapped, 126 excluded, 0 unreviewed** (`check13.out`). The
round changed 4 dispositions (the CSR readers and the two ristretto255 multiplications, from
excluded to mapped), added 10 labels, and changed 33 notes and reasons; no id outside group 13
changed (`check13.py` (3)).

### Checks run here (fix round 1)

- `build/validate.py maps/php.yaml`: `maps/php.yaml: ok (0 errors)`; `build/fmt_map.py --check
  maps/php.yaml` exit 0 (`scan-results/php-map/fix13/r1/validate.txt`, `fmt.txt`), before
  `make generate`. The map was edited by the scratch script on the first run's map, whose copy
  (`php.yaml.r0` in the scratch directory) the reds were built from.
- `files-13/check13.py` against `git show 72a5b5e:maps/php.yaml` (`check13.out`), exit 0: (1) 341
  ids, mapped 215, excluded 126, unreviewed 0; (2)-(4) as the first run (93 globs, none two
  groups; no id outside group 13 changed; 0 seed markers in group 13). Only line (1) differs
  from the first run's output.
- A scratch comparison of the first run's map with this one, per id and label: 10 labels added
  (the three guards, the two CSR readers' 2 each, `openssl_csr_new`'s key-material, the two
  ristretto255 multiplications), 4 exclusions removed (those four ids), 33 notes and reasons
  changed (28 notes, 5 exclusion reasons: the fingerprint, `x509_free`, the Pcg and Xoshiro
  `__debugInfo`, `rekey`), none removed otherwise.
- `files-13/args13.py` (`args13.out`; its count line on stderr, `args13.err`): `checked 189 args
  lists, 0 missing`, exit 0 (179 before: the 10 new labels). The new lists, read beside the
  stub's names: `openssl_pkcs7_verify` and `openssl_cms_verify` guard `0=$input_filename`;
  `sodium_crypto_auth_verify` guard `0=$mac 1=$message`; the CSR readers `0=$csr` for both
  labels; `openssl_csr_new` key-material `1=$private_key`; `scalarmult_ristretto255`
  `0=$n 1=$p` and `…_base` `0=$n`.
- `files-13/cites13.py` (`cites13.out`), exit 0: `161 distinct citations, 2 to read by hand`
  (154 and 1 before). The two are the departures, `departs -> go.yaml L1262: crypto/ecdh.*`
  (the three derived public keys) and `departs -> go.yaml L1268: crypto/elliptic.*` (the two
  ristretto255 multiplications), each the api the note departs from. A correction to the first
  run's checks above: its one line to read by hand was `departs -> go.yaml L1252: crypto.*`
  (`cites13.out` as the first run left it), not `Mt19937.__unserialize`'s python.yaml L1759,
  which the script matched itself (`ok . -> python.yaml L1759: random.Random.setstate`, in both
  runs). The `<map>.yaml L<n>` citations this round added to this file were listed by a scratch
  script with the api on each cited line, and the ones split over two lines by hand (go.yaml
  L80, L95, L98, L109, L142, L184, L220, L237, L252, L1262, L1266, L1268, L1274, L1288;
  go-ext-jwt.yaml L11; go-ext-echo.yaml L127; python.yaml L855, L1366, L10943; java.yaml L779,
  L792, L812, L820, L1629, L2943; javascript.yaml L159, L196, L202, L203, L1183); each is the
  api cited. `build/generate.py` L129 and L216-L224 and `tools/recall.py` L692, L728 and L734
  were read at those lines.
- `files-13/unprobed13.py` (`unprobed13.out`, `unprobed13-r0.out`): `0 notes cite no files-13
  output and do not say they rest on the stub`, against 17 on the first run's map, exit 0.
- `files-13/tally13.py` (`tally13.out`): the counts table and the 255 labels above.
- `fix1-probe.php`, run with `$PHP_BIN -n` and `TMPDIR` in the scratch directory, exit 0; rerun
  after its last edit, its output identical to `fix1-probe.out` (`diff -q`); a grep for `Users`,
  `/private` and `/var/` over it printed 0 lines, and one for socket and curl calls over the
  probe 0. Its keys and files are made in a temporary directory it removes.
- `make generate` (detached, `/usr/bin/time -p`): real 861.19 s, exit 0 (`fix13/r1/generate.log`);
  load 4.91 / 5.04 / 5.40 at 18:38:40 before, 9.20 / 9.48 / 8.10 at 18:53:01 after
  (`generate-load-before.txt`, `generate-load-after.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 911, excluded 2381, unreviewed 2724 (the
    first run's 907 and 2385).
  - `rules/php/`: 1033 rules in 8 role files (1023 in the first run): crypto 209 → 214, guard
    11 → 14, sink 463 → 465.
  - `build/generate.py --check maps/php.yaml` afterwards: `maps/php.yaml: 1033 rules in 8 role
    files; 8 fixture files`, `generated output matches maps/`, exit 0, real 7.75 s
    (`fix13/r1/drift-php.txt`).
- The hand fixtures on the regenerated role files (`fix13/r1/green-<role>.txt`): `poi-crypto.php`
  79/79, `poi-guard.php` 12/12, `poi-sink.php` 182/182, and the unchanged `poi-propagator.php`
  19/19, `poi-source.php` 63/63, `poi-sanitizer.php` 19/19, `poi-config.php` 21/21,
  `poi-entrypoint.php` 10/10.
- The reds, against the first run's rules regenerated from the first run's map
  (`scan-results/php-map/fix13/r1/out0/`, 1023 rules, the count the first run's `make generate`
  wrote; `fix13/r1/redbuild.log`): each "no YAML rule" list is the fixture's new `ruleid` ids
  (crypto 5, guard 3, sink 2; `fix13/r1/red-<role>.txt`). Two mutants (tdd lines).
- The PHP rule tests (the first run's scratch loop, `--timeout 0`): `passed=16 failed=0`, every
  PHP rule with a positive, real 13.36 s (`fix13/r1/php-rules.txt`, `php-rules.time`).
- `make php-test`: not run. The fixtures this round changed are `tests/php/poi-crypto.php`,
  `poi-guard.php` and `poi-sink.php`, and `make generate` rewrote
  `tests/php/generated/poi-{crypto,guard,sink}/01.php` (`diff -rq` against a copy of
  `tests/php/` taken at the round's start); the PHP rule tests above run all six. Nothing under
  `tests/tools/` or the other `tests/php/` directories changed.
- `make regress-php` (detached, `/usr/bin/time -p`): real 282.62 s, exit 0; load 7.27 / 8.85 /
  7.97 at 18:54:08 before, 20.40 / 15.93 / 11.35 at 18:58:50 after
  (`fix13/r1/php-regress.txt`, `regress-load-before.txt`, `regress-load-after.txt`).
- On this regress's records, each exit 0: `recall13.py` (`recall13.out`: Cacti's group-13 sites
  150 → 151, the new row `openssl.openssl_csr_new crypto 1/1 extra 0`, map alone and +overlay;
  FreshRSS unchanged), `ss-group13.py`, `sinks13.py` and `counts13.sh` (each output identical to
  the first run's), `guard-entry13.py` (`guard-entry13.out`, call 5's numbers), and the reads'
  key set (the first run's scratch script: `files-13/new-functions.tsv`, 0 lines).
- The classification witness's step (1) with N=13 (`fix13/r1/step1.txt`): `unreviewed exit=0`,
  `mapped exit=0`, `excluded exit=0`; want 341; unreviewed ∩ group 13: 0; decided ∩ group 13:
  341; seed exit=0 and seed ∩ group 13: 0. The immutability check: `diff=0`, `status=0`.
- Every number this round changed was grepped for in this file: 211, 130, 245, 26, 150, 8594,
  8586, 8593, 9731, 9747, 8832, 1,023, "six loaders", the C97 sub-row, "L1252" and "crypto
  only". The remaining hits are the first run's record (Measurements' first-run paragraph and
  the witness's first stage a, on the first run's rules; the first run's checks and tdd lines), each
  named as the first run's; call 7's public halves, excluded as crypto.* (go.yaml L1252,
  "public-key accessors"), as their map lines say; this section's own record of the old values;
  or unrelated (a Findings line number).
- Not run here, by the brief: `make check` and the witness itself.

## Witness of record

`bash docs/plans/php-map/evidence/witness-13.sh scan-results/php-map/w13 a`, then `… b`, run by the main agent on 2026-11-22 and 23, after fix round 1 and the four fixes made after the re-check (Reviews). Between the stages the main agent set this file's `- time:` line, the `regress-php` heading and the per-corpus times from stage a's logs; the `- recall:` and `- read:` lines were engineering's and matched unchanged. Stage b ran three times; the first two failed `make check` on P37 alone (Deviation 6), and the third is of record.

- Stage a, 19:07:52–19:13:19 (load 26.90 / 22.04 / 15.21 at the start):
  - (2) `make regress-php` exit=0, real 326.67 s, `uptime` after 20.06 / 29.79 / 22.33. `== freshrss` 1, `== cacti` 1; `source-sink` map 33 and +overlay 33 (FreshRSS), map 243 and +overlay 243 (Cacti).
- Stage b of record, 22:52:14 on 2026-11-22 to 00:59:52 on 2026-11-23 (load 4.54 / 4.58 / 3.71 at the start of `make check`):
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 341; unreviewed ∩ group 13: 0; decided ∩ group 13: 341; seed exit=0 and seed ∩ group 13: 0.
  - (3) recall lines 4; time line 1; `326.67 20.06/29.79/22.33` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, real 7,657.96 s: `Ran 840 tests in 4561.496s`, `OK (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---` (352 in slice 12; this slice added no fixture pair). Load average after: 1.76 / 1.95 / 2.13.
  - The immutability check after `make check`: diff=0, status=0.
- The two failed stage b runs, before the P37 fix, each with step (1), (3), (4) and both immutability checks as above. Their `make check` stopped at `unit`, so `validate` and `drift` passed but the rule tests did not run:
  - `scan-results/php-map/w13/b1-p37-race/`: 19:13:49–21:18:49, load 13.10 / 27.18 / 21.64 at the start; `check exit=2`, real 7,500.00 s, `Ran 840 tests in 6261.224s`, `FAILED (failures=1, skipped=116)`.
  - `scan-results/php-map/w13/b2-p37-race/`: 21:19:35–22:50:28, load 9.51 / 10.99 / 10.27; `check exit=2`, real 5,453.01 s, `Ran 840 tests in 4729.153s`, `FAILED (failures=1, skipped=116)`.

  The one failure each time is P37, `AssertionError: 2 != 1`, the same pid counted with its arguments and as `<defunct>` (Deviation 6).

The first stage a is kept in `scan-results/php-map/w13-pre-fix1/`: 18:24:10–18:27:20, real 189.69 s, on the first run's rules, before fix round 1, with the same `source-sink` counts (33, 33, 243, 243).

Logs of record: `scan-results/php-map/w13/` (`w13-a.txt`, `php-regress.txt`, `php-load.txt`, `witness-13a.log`, `w13-short.txt`, `w13-check.log`, `w13-b-stdout.txt`, `p37-alone-after-fix.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the exclusions, the judgement calls, the reads, the probes and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 1 Major, 5 Minor and label questions A–E. Every item and its fix is in Fix round 1 above. The Major: whole-message verifiers (`openssl_pkcs7_verify`, `openssl_cms_verify`, `sodium_crypto_auth_verify`) are now guard/authn, as the other maps' verifiers are.
  - Re-check after fix round 1: SHIP. It found the Major, the five Minors and questions A–E fixed or honestly handled. It recomputed the counts (215 mapped, 126 excluded; 1033 rules; coverage 911/2381/2724; 189 args lists, 0 missing; 255 labels), found no id outside group 13 changed, and read the Cacti `openssl_verify` lines call 5 cites. It left 4 Minor items, which the main agent fixed in this file's text; no map, rule or fixture changed:
    - call 15's cost now says the verifier reaches `source-sink` only "when a source is beside it in the function" (`tools/compose.py` L86-L91, where L91 forms the pairs), and on `sink − sanitizer` "when no sanitizer point is in the function" (L102, the qa pass's gap 3);
    - call 5's Cacti comment line is `lib/import.php:629`, not 628;
    - the first run's Checks line that named `Mt19937.__unserialize`'s L1759 as the citation to read by hand now points to its correction in fix round 1;
    - call 16 now cites crypto/x509.* (go.yaml L1288) as contrary precedent for `openssl_csr_get_subject`'s crypto/key-material, which changes no query.

    No further review round ran after these four fixes; the qa pass below checks them.
  - Deviation 6's test fix was made after the re-check and is not in its scope; the qa pass below checks it.
- **qa** (sf-verification): VERIFIED, with four wording gaps, none blocking. The main agent fixed them; no map, rule, fixture, test or log changed:
  - Deviation 6 said P37 passed alone 3 of 3 before the fix, with no log; it now says those runs' output was not kept.
  - Call 5 called argument 7 of `openssl_cms_verify` a CA path; it is the detached-signature file (`stub-params.tsv` L60), as the map's note says. The call now names it.
  - `tools/compose.py`'s cites: `q_sink_sanitizer` starts at L98, not L97, and the pairs are formed at L91, so the range is L86-L91. Call 15's cost now says the function is on `sink − sanitizer` only when no sanitizer point is in it (L102).
  - The tdd prose now names the fix round 1 mutants' outputs, `fix13/r1/mut-verify-as-guard.txt` and `fix13/r1/mut-pkcs7verify-arity.txt`.

  Not checkable: the first run's `cites13.out` was overwritten by fix round 1's run, so the correction that its one line to read by hand was go.yaml L1252 rests on the record alone.

  It found sound:
  - every acceptance item, recounted with `build/coverage.py` and its own parse (341 ids, 215 mapped, 126 excluded, 0 unreviewed; totals 911 / 2381 / 2724 of 6016; 126 exact exclusions and no new glob; 1033 rules; 255 labels and 30 multi-label entries; `validate.py` and `generate.py --check` exit 0);
  - no id outside group 13 changed against 72a5b5e;
  - the witness of record against the logs, both failed stage b runs and the first stage a included;
  - `check13`, `cites13`, `args13`, `tally13`, `recall13`, `ss-group13`, `unprobed13`, `counts13`, `guard-entry13`, `sinks13` and `zombie-args` re-run, identical to their outputs, and `fix1-probe.php`, `hash-probe.php` and `exists13.php` re-run identical;
  - the reads (276 functions, 0 unread; spot-checks on both corpora);
  - about 80 cited lines;
  - the tdd evidence, and the four changed hand fixtures re-run (79/79, 12/12, 182/182, 19/19);
  - the labels, all in the closed vocabulary, none contradicting its note;
  - the four fixes made after the label review's re-check;
  - Deviation 6: the diff is the filter alone and every assertion is unchanged; P37 alone passed (5.079 s).
