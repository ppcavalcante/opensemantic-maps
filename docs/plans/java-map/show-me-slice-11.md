## Delivered

Slice 11 classifies security and crypto. Every one of the 2,656 ids in its 31 packages is mapped or excluded with a reason: 214 mapped, 2,442 excluded, unreviewed 0. No tool code changed, and no C75 fix was needed. Diff from 86d1ba3 to 869382b:

```text
maps/java.yaml                      214 entries (216 labels), 358 exclusions (105 exact, 253 globs); 59 via: [typed]
                                    C57 entry HostnameVerifier re-decided and kept config/tls (call 29)
rules/java/poi-{config,crypto,guard,sink,source}.yaml   regenerated; entrypoint/propagator/sanitizer byte-identical
                                    955 rules in 8 role files; crypto 62 -> 17,544 lines, config 5,066 -> 14,628
tests/java/generated/poi-*/0N.java  regenerated; poi-crypto/02.java new (crypto fixtures split in two)
coverage/java-coverage.json         50240 symbols, mapped 921, excluded 11825, unreviewed 37494
docs/plans/java-map/04-slices.md    only row C87 (your confirmation of slice 10's calls)
```

Labels: crypto 109 (key-material 65, cipher 13, signature 11, rng 9, kdf 6, hash 5), config 64 (tls 62, permission 2), guard 22 (authn 16, authz 6), source 14, sink 7. Signatures are unchanged: `build/lang/java.py`, `tests/tools/test_lang_java.py` and the hand fixtures did not change. Go and Python generated files did not move (T26).

## Proof

```text
promise               -> witness (N=11)                           -> observed
coverage              -> (1) coverage.py per package              -> unreviewed 0; mapped + excluded 2656
CI contract           -> (2) make generate && make check          -> exit=0; passed=83 failed=0; timed out 0; Ran 323 tests OK
recall/precision C75  -> (3) make regress-java                    -> remoting 389/394 (0.9873), Stapler 155/158 (0.9810); precision 100.0% both
floor, time           -> (3) floor lines; /usr/bin/time           -> remoting 33/39 (was 31/39), Stapler 8/25; real 328.35 s (bound 1,200 s)
Go/Python (C59)       -> (4) regress diff                         -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                        -> 8 functions (remoting 7, Stapler 1), 8 reads
```

All 53 remoting oracle sites on slice-11 ids were found; Stapler has none. Label review gave **FIX, then SHIP** in round 2. In round 1 the MAJOR was that `GSSContext.getMIC`/`verifyMIC` were labelled crypto/signature; they are now crypto/hash. **qa=VERIFIED** on the second run; the first run failed only on one stale count.

**The 8 source-sink functions are slice 10's, and they are unchanged.** Slice 11 added no source or sink point to any of them. It added crypto/rng in `runWithStdinStdout` and two config/tls points in `openURLConnection`. The notable new remoting points, read at the pinned commit:

- `Engine.getSSLContext`: with `noCertificateCheck`, `SSLContext.init` at `:1281` installs a trust-all `NoCheckTrustManager`.
- `Launcher.parseJnlpArguments` (`:786`-`:792`): `Cipher.getInstance("AES/CFB8/NoPadding")`/`init`/`doFinal` decrypt the JNLP file. This is unauthenticated CFB8.
- `KeyUtils.equals` and `JnlpProtocol4Handler.onReceiveHeaders` (`:331`): `MessageDigest.isEqual` compares secrets in constant time (guard/authn).
- `JnlpAgentEndpointResolver.openURLConnection:635`: `setHostnameVerifier` is where callers pass `NoCheckHostnameVerifier`.

## Limits

- **Limits 1, open.** Chain forms over-match on non-JDK receivers. All 65 chain-kept entries gave their point in `R.java` (184 lines): 3 sink, 3 source, 28 config/tls and 31 crypto, none of them guard. Example: `Lib.getInstance().nextBytes(b)`. These can create a source-sink co-location but cannot hide one. Precision stayed 100% on both corpora.
- **Limits 4, open.** Named trust-all classes are not matched (C32 covers anonymous classes and `super(...)` only), and neither are lambdas. This covers `NoCheckTrustManager`, `NoCheckHostnameVerifier` and `BlindTrustX509ExtendedTrustManager`. Their installation calls are the points that remain.
- **Limits 7, for slice 16.** `java.util.Random` is `SecureRandom`'s superclass. Slice 16 must decide a `differs:` or `SecureRandom` entries for the inherited `nextInt`, `nextDouble` and `ints`.
- `make check` took 1,331-1,407 s. The slowest file, `poi-sink/01.java`, took 72-75 s against C83's 300 s.
- Judgement calls 1-54 are unconfirmed (C72). render: not inspected.

## Judgement calls (C72: confirm or correct each before slice 12)

Decided by rule or precedent, listed for completeness:

- **1** `MessageDigest.getInstance` crypto/hash; hash-state methods and `Digest*Stream` excluded
- **2** `MessageDigest.isEqual` guard/authn
- **5** `Certificate`/`X509Certificate`/`X509CRL`/`SignedObject.verify` crypto/signature
- **8** `CertPathValidator.validate` and the trust managers' `check*Trusted` guard/authn, typed-only
- **9** `HostnameVerifier.verify` guard/authn, typed-only
- **11** `Key.getEncoded` (and its 3 overrides) crypto/key-material
- **16** `CertificateFactory.generate*` and `KeyFactory.generatePrivate`/`Public` crypto/key-material; their `getInstance` excluded
- **20** `EncryptedPrivateKeyInfo`, `PEMDecoder.decode`, `PEMEncoder.encode` crypto/key-material; `PEM.decode` excluded
- **23** `SecureRandom` class and its members crypto/rng
- **30** `SSLContext.getInstance`/`init`/`setDefault`/`createSSLEngine` config/tls; `getDefault` and the factories excluded
- **31** the `HttpsURLConnection` TLS setters and `KeyManagerFactory`/`TrustManagerFactory.init` config/tls
- **33** `SSLEngine.unwrap` source/network; `wrap` excluded
- **48** principal types and `NTSystem`/`UnixSystem`/`SolarisSystem` excluded
- **49** cert/CRL data fields, session caches and `SSLEngineResult` statuses excluded
- **50** enum types excluded (C69), except `Option.SOFT_FAIL`

Decided parts of mixed calls:

- **4** `Signature.sign`/`verify` crypto/signature
- **6** `Cipher.init` and the cipher operations
- **8** the validators
- **14** `load`/`getKey`/`getEntry`/`store`/`setCertificateEntry`
- **17** the generate calls
- **19** `generateSecret`/`encapsulate`/`decapsulate`/`deriveKey`
- **32** the `SSL*` and `SSLParameters` setters (C85 confirmed slice-9's `HttpsParameters` ids, not these)
- **34** the peer accessors

Open (choice -> alternative). **Bold** = flagged:

| # | API(s) | choice | alternative |
|---|---|---|---|
| 3 | `Mac.getInstance`, `Mac.init` | both crypto/hash; state methods excluded | map only one of them |
| **4** | `Signature.verify`; `Signature.getInstance` | **verify is crypto/signature, not guard** (Go precedent); `getInstance` crypto/signature, `initSign`/`initVerify` excluded | map `initSign`/`initVerify` |
| 6 | `Cipher.getInstance` | crypto/cipher (the transformation string; "AES" alone is ECB) | only `getInstance` + `init` |
| 7 | `Cipher.wrap`/`unwrap` | crypto/key-material | crypto/cipher |
| 8 | `CertPathBuilder.build` | guard/authn | exclude as path construction |
| 10 | key specs except `SecretKeySpec` (and `EncryptionKey`) | excluded (a hard-coded IV/salt shows only at `Cipher.init`/`generateSecret`) | `IvParameterSpec`/`GCMParameterSpec` cipher, `PBEKeySpec` kdf |
| 12 | private-key component getters, `PBEKey.getPassword` | crypto/key-material | exclude; rely on `getEncoded` |
| **13** | `KeyStore.getInstance` | **key-material only. DEPARTS from the collapsed-overload rule (C84/C85)**, because measured: file-read would make `Engine.getCacertsKeyStore` a false source-sink | follow the rule: sink/file-read + key-material |
| 14 | `KeyStore.setEntry`/`setKeyEntry`, `KeyStore.Builder` | excluded (the `TrustedCertificateEntry` trust-anchor case is unlabelled) | config/tls on `setEntry` |
| 15 | `Security.setProperty`; `getProperty`; provider add/remove | config/tls; excluded; excluded | `getProperty` source/env |
| 17 | `KeyPairGenerator`/`KeyGenerator` `getInstance`, `initialize`/`init`; `AlgorithmParameterGenerator.getInstance`/`init` | mapped key-material; APG's excluded | only the generate calls; map APG's too |
| 18 | `SecretKeyFactory.getInstance`/`generateSecret` | crypto/kdf (also covers DES conversions) | crypto/key-material |
| 19 | `KeyAgreement`/`KEM`/`KDF` `getInstance`; `init`/`doPhase`/`new*capsulator` | mapped; set-up excluded | none stated |
| 21 | `NullCipher` | crypto/cipher | exclude |
| 22 | `SealedObject`/`SignedObject.getObject` | sink/deserialize + source/deserialized, typed-only | crypto/cipher / crypto/signature |
| 24 | `X509Certificate.checkValidity` | excluded (date check) | guard/authn with a note |
| 25 | `PKIXParameters`, `PKIXBuilderParameters`, `TrustAnchor`; policy setters | config/tls; policy setters excluded | policy setters config/tls |
| 26 | `CRL.isRevoked` | excluded | guard/authn, typed |
| 27 | `CertStore` (LDAP, URI) | excluded | sink/net-outbound |
| 28 | `PKIXRevocationChecker` setters, `Option.SOFT_FAIL` | config/tls; other options excluded | also `ONLY_END_ENTITY` |
| **29** | `HostnameVerifier`, `X509TrustManager`, `X509ExtendedTrustManager`, `X509KeyManager`, `X509ExtendedKeyManager` | **config/tls on the callback interfaces** (anonymous class/`super` only) | guard/authn; or exclude |
| 32 | `setUseClientMode`, session/ALPN/DTLS settings | excluded | `setUseClientMode` config/tls |
| 34 | `getRequestedServerNames`; `exportKeyingMaterialKey`/`Data` | excluded | source/network; crypto/key-material |
| 35 | `SSLSocketFactory.createSocket` | keeps sink/net-outbound | a `differs:` label |
| 36 | `AccessController`/`AccessControlContext.checkPermission`, `checkGuard`, `GuardedObject.getObject`, `Acl.checkPermission`; `implies`, `doPrivileged` | guard/authz (follows slice-10 call 34; these ids not confirmed); excluded | `Policy`/`ProtectionDomain.implies` guard/authz; `doPrivileged` config/permission |
| 37 | both `Policy.setPolicy` | config/permission (follows slice-10 call 12; ids not confirmed) | none stated |
| 38 | `SecureClassLoader.defineClass`; constructor | sink/code-eval (follows slice-10 call 20); excluded | none stated |
| **39** | `Provider.configure` | **sink/code-eval** (SunPKCS11 `library` loads native code); chain kept | sink/file-read; or exclude |
| 40 | `*Spi` classes, `LoginModule` | excluded (follows slice-9 call 14; its ids were sockets only) | none stated |
| **41** | `LoginContext.login`; `login` of `Krb5`/`Ldap`/`Jndi`/`KeyStoreLoginModule` | **guard/authn**, typed-only; `Configuration`, `ConfigFile` excluded | `setConfiguration` config/permission |
| **42** | `evaluateResponse`, `acceptSecContext`; SASL/GSS `wrap`/`unwrap`; **`getMIC`/`verifyMIC`**; `GSSContext.export` | guard/authn; crypto/cipher; **crypto/hash (round-1 fix)**; key-material | exclude the layer; crypto/signature; `verifyMIC` guard/authn |
| 43 | `TextCallbackHandler`, `handle` | source/ipc | exclude |
| 44 | `KeyTab.getInstance`/`getUnboundInstance`; `getKeys`; `KerberosKey` | sink/file-read; key-material; crypto/kdf | `KerberosKey` key-material |
| 45 | `XMLSignature.validate`; `sign`; `Reference`/`SignatureValue.validate`, dereferencers | guard/authn; signature; excluded | crypto labels; dereference net-outbound |
| 46 | `JarSigner.sign` | crypto/signature; builder settings excluded | none stated |
| **47** | `javax.smartcardio` | **excluded package-wide** | source/ipc on `transmit`/`getData` |
| **51** | `ConfigFile`, `Policy.getInstance`, `Configuration.getInstance` (URIParameter), `KeyStore.Builder.newInstance` (File) | **unlabelled. DEPARTS from the C84/C85 rule, with no measurement of its own** (it reuses call 13's reason) | sink/file-read on all four |
| **52** | `AuthorizeCallback.setAuthorized` | **excluded** | guard/authz; or config/permission |
| **53** | `DSAKeyPairGenerator.initialize` (cast form) | **excluded**; the typed `KeyPairGenerator.initialize` does not reach it | crypto/key-material, typed-only |
| **54** | `ExtendedGSSContext.inquireSecContext` (session key via `KRB5_GET_SESSION_KEY`) | **excluded** with `com.sun.security.jgss.*` | crypto/key-material, typed-only |

## Next

Slice 12, classified: XML and web services (3,519 ids). Under C72 it starts after your answer on calls 1-54. Each answer becomes a row in 04-slices.md, and a correction is applied before slice 12.

## Recommendation

Continue, and decide the flagged calls explicitly:

- Calls 13 and 51 depart from a rule you confirmed. Call 13 rests on a measured false source-sink; call 51 has no measurement of its own.
- Call 4 is a Go-precedent choice (crypto/signature, not guard).
- Calls 29, 39, 41, 42, 47 and 52-54 have live alternatives.

All five witness blocks passed, the label review shipped in round 2, and QA verified.

Slice 11 is complete. The completion commit is 869382b, which also carries row C87; the proof-line commit af09eb6 has been pushed.

Sources: evidence/slice-11.md (Files, Counts, Witness results, Recall/floor/regress, typed-only line and probe, Judgement calls 1-54, source-sink hits read, Label review rounds 1-2, Deviations, tdd, Limits, Direct witness, Reviews); 04-slices.md (slice 11 and 12 rows, C87).

Confirm slice 11's judgement calls as listed, or say which to change?
