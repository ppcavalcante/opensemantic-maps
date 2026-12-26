## Delivered

Every one of the 2,125 `crypto` ids in `evidence/class-groups.tsv` is now decided, with 0 unreviewed. Hashes, HMACs, ciphers, signatures, keys, Diffie-Hellman, KDFs, randomness and `crypto.subtle` get crypto points; `timingSafeEqual` and the X509Certificate host checks are guards; `setEngine` is the slice's one sink.

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| crypto | 2,125 | 114 | 2,011 |

```diff
  maps/javascript.yaml            +114 entries (crypto 109, guard/authn 4, sink/code-eval 1),
                                  +70 exclusions (35 exact, 35 globs)
  rules/javascript/poi-{crypto,guard,sink}.yaml   regenerated; the other five role files unchanged
  tests/javascript/generated/, coverage/javascript-coverage.json    regenerated
  every earlier rule byte-identical: added crypto 109, guard 4, sink 1; removed 0; changed 0
  no generator, hand fixture or feasibility fixture changed (no tdd-slice-20.md)
```

What Rework 1 changed (label review SHIP and code review SHIP, both with MINORs):

```diff
- crypto.scrypt / scryptSync     args [0, 1, 2]
+ crypto.scrypt / scryptSync     args [0, 1, 2, 3]   (N, r and p in the options argument)
  crypto.Cipher/Decipher update/final   notes corrected (@types/node 22 returns them)
  calls 3 and 13, Limits 2       the bare `crypto` chain's wrong receivers recorded; via unchanged
```

No signatures changed. Coverage of the whole map: `17120 symbols — mapped 817, excluded 9874, unreviewed 6429 (62.45% reviewed)`.

## Proof

- Decided ids -> witness block (1) -> `0` unreviewed and `2125` decided.
- Generator and rule tests -> `RULE_TEST_SECONDS=300 make check` -> exit 0, `Ran 576 tests` OK, `passed=276 failed=0`, 0 timed out; slowest JS pair 12.78 s. `make js-test` exit 0, both runs OK (the last slice to run it, C142).
- Recall -> `make regress-javascript` -> pm2 map 1275/1287 99.1%, +overlay 1277/1287 99.2%; verdaccio map 296/383 77.3%, +overlay 372/383 97.1%; precision 100%. The 22 new oracle sites (2 pm2, 20 verdaccio) are all found map alone; no crypto site is missed. The regress diff is empty.
- Scans -> 114.5 s (pm2) and 88.5 s (verdaccio), of 900.
- Hits read -> the `source-sink` lists are byte-identical to slice 19's (65 on pm2, 0 on verdaccio). One function holds a slice 20 point, `lib/API.js:56 API.constructor` (`crypto.randomBytes`, line 88), read again: randomness names a `/tmp` home, no external source. Every new point was read at its line, verdaccio's `aes-256-ctr` token cipher and unsalted SHA-1 `verifyPassword` among them.
- Reviews -> label review SHIP; code review SHIP (rounds 1 and 2); qa VERIFIED. Security not run: no tool code changed (C125).
- Evidence limit: only `createHash`, `randomBytes`, `randomUUID`, `timingSafeEqual`, `createCipheriv`, `createDecipheriv` and `Cipheriv`/`Decipheriv` `update`/`final` have oracle sites. The other labels are checked by the generated fixtures and the probe only (Limits 6).

## Limits

The `[!]` judgement calls you confirm, with what each costs:

- **1, hash and HMAC labelled at the constructor; `update`/`digest`/`copy` excluded.** A function that only updates or digests a hash made elsewhere gets no point (verdaccio `stage.ts:179`, `storage.ts:1478-1539`). Weak algorithms are argument 0, not labels.
- **2, a cipher labelled at its constructor and at `update`/`final`.** One encryption gives three or four points in one function (verdaccio `aesEncrypt`).
- **3, `crypto.webcrypto.getRandomValues`/`randomUUID` are `[typed]`.** In a file with no crypto import, the global `crypto.randomUUID()` and `crypto.getRandomValues(a)` get no point.
- **7, `timingSafeEqual` is guard/authn.** Every constant-time comparison is a guard point, also one that compares no secret.
- **9, Diffie-Hellman constructors are crypto/key-material, as their operations are.** One key exchange gives four or five points in a function.
- **12, `setEngine` is sink/code-eval.** An engine id that names a built-in engine is a code-eval point too.
- **13, `crypto.subtle` follows slice 16's labels, with the default via.** `globalThis.crypto.subtle.sign(…)` and `crypto.webcrypto.subtle.sign(…)` get no point, and the `crypto.subtle` chain matches any binding named `crypto`, a project module or a local object included.

Calls 4–6, 8, 10, 11 and 14–18 have no `[!]`. Their costs include:

- `createSign(a).update(d).sign(k)` gets only the `createSign` point (call 4).
- `privateEncrypt` used for confidentiality is labelled as signing (call 5).
- `final − setAuthTag` cannot be asked (call 6); `checkIssued` alone gets no point (call 8).
- A weak modulus, a low scrypt cost or a literal passphrase has no point of its own (calls 10, 16).
- verdaccio's SSLv2/SSLv3 switch-off has no point (call 14); turning FIPS mode off has none (call 15).
- The JS rules grew to 520,544 lines (Limits 7). DiffieHellmanGroup's rows carry DiffieHellman's labels by hand (Limits 8).

Limits 1 hands slice 22 1,261 inherited crypto rows (stream.Transform, stream.Writable, stream.TransformOptions), excluded here. If slice 22 maps their parents, each needs the parent's labels or a `differs:` reason.

## Next

Slice 21 classifies the `globalThis` language built-ins (2053 ids). Its entry condition is your confirmation of slice 20's judgement calls (C124). From row 21 the witness runs `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` with no separate `make js-test` (C142, Gate 4 re-approved today).

## Recommendation

Continue. The decision count, rule tests, recall and every review are clean, and no crypto site is missed. What remains are the costs listed above, most not measured on a corpus. "Continue" confirms calls 1–18 as a C-row before slice 21. Name any call you want re-decided to re-steer.

Slice 20 is complete; its proof line is in `00-status.md`, at commit 4cc76bc.

Sources: `evidence/slice-20.md` (Files, Counts, Recall, Judgement calls 1–18, source-sink hits read, Label review, Direct witness, Reviews, Limits 1–8, Rework 1); `00-status.md` (slice 20 proof line); `04-slices.md` rows 20, 21 and C142.

Continue to slice 21, or re-steer?
