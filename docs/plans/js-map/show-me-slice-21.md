## Delivered

Every one of the 2,053 `globalThis:built-in` ids is now decided, with 0 unreviewed. The `globalThis` language built-ins get these labels: `eval`/`Function` are code-eval, `Reflect.*`/`Object.assign`/`defineProperty` are reflection, `JSON.parse` is deserialize, the number conversions are type-coerce, the URI coders are encode-url and copy, `RegExp.test` is allowlist, and `Math.random` is rng.

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| globalThis:built-in | 2,053 | 35 | 2,018 |

```diff
  maps/javascript.yaml       +35 mapped (31 first run, +4 in Rework 1); seeds Function and JSON.parse re-decided
- globalThis.JSON.parse      sink/deserialize
+ globalThis.JSON.parse      sink/deserialize args [0, 1] + source/deserialized
- globalThis.Object.assign   excluded ("no name is computed", false)
+ globalThis.Object.assign   sink/reflection (no args: every argument after the target)
  rules/javascript/, tests/javascript/generated/, coverage/javascript-coverage.json   regenerated
  build/lang/javascript.py   C133 (b): a bare global call under a named import of its name, red first
  tests/tools/test_regress_javascript.py   C145: T48's HANDLER_TS `exec(String(…))` -> `exec(`${…}`)`
  evidence/feasibility-js.py --no-rule-test-timing   C144, red first; T50 still times every role
```

No signatures changed. Whole map: 900 rules in 8 role files, 186 fixture files.

## Proof

- Decided ids -> witness block (1) -> `0` unreviewed, `2053` decided (35 mapped, 2,018 excluded).
- Rule tests -> `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` -> exit 0, `Ran 579 tests` OK, `passed=282 failed=0`, 0 timed out; slowest pair 12.69 s.
- Recall -> `make regress-javascript`:
  - pm2: map alone 1447/1476 (98.0%), +overlay 1452/1476 (98.4%), precision 100%.
  - verdaccio: map alone 385/484 (79.5%), +overlay 463/484 (95.7%), precision 99.8%. The one over-match is `notify.ts:47`, a correct RegExp point that the oracle misses because of `noImplicitAny`.
  - The regress diff is empty.
- C144 -> `time … unittest tests.tools.test_feasibility_javascript` -> 9597 s before (2026-10-20 profile), 2198 s after, 22 tests OK.
- source-sink -> 67 functions read. Two are new, both from `Object.assign`:
  - pm2 `lib/API.js:1352` (`pm2 restart --update-env`): a real flow, by design. `process.env` is copied onto a fresh object, and an `__proto__` variable is ignored.
  - verdaccio `local-database.ts:321 getTokenDb`: no flow. `Object.assign(Object.create(null), …)` is the hardening, not the gadget.
- Reviews -> label review FIX FIRST twice, then SHIP; code review SHIP twice; security CLEAR twice; qa VERIFIED.

## Limits

Each judgement call you confirm, with its cost (`[!]` = the calls to look at hardest):

1. [!] `JSON.parse` also gets source/deserialized. Cost: `source-sink` does not count it (compose's EXTERNAL), so the 39 new points show only with `--all-sources`.
2. [!] `eval`/`Function` are code-eval; the generator constructors are excluded. Cost: `(0, eval)(s)`, a renamed `eval` and `Object.getPrototypeOf(function*(){}).constructor` get no point.
3. [!] Reflection is a property accessed by a key that can be data: `Reflect.*`, `Object.defineProperty`/`defineProperties`/`assign` and both `getOwnPropertyDescriptor`. `hasOwn`, `Reflect.apply` and `setPrototypeOf` are excluded. Cost: 24 pm2 and 12 verdaccio `Object.assign` points; every compiled CommonJS module gets an `__esModule` point; `o[k] = v` has no id.
4. [!] `RegExp.test` is allowlist; `exec`, `match` and `new RegExp` are excluded. Cost: a regex literal `/…/.test(s)` gets no point. Map alone finds 6 of 22 pm2 sites and 1 of 10 verdaccio sites.
5. `Math.random` is crypto/rng. Cost: randomness used for jitter or sampling is a point too.
6. `parseInt`, `parseFloat`, `Number`, `BigInt` and the `Number.*` parsers are type-coerce; `Boolean` and the `is*` predicates are excluded. Cost: a `Number.isInteger(x)` check gets no point.
7. `String(x)` is format; the `String.prototype` methods are excluded. Cost: string checks and `s.link(u)` get no point.
8. `encodeURI*`/`escape` are encode-url; the decoders are copy. Cost: `encodeURI` and `escape` let `/ ? # & =` and `+ /` through.
9. `JSON.stringify` is format. Cost: none beyond the points.
10. The Uint8Array base64/hex decoders are copy; the encoders are excluded. Cost: they come from TS `lib.esnext`, not `@types/node`, and `fromBase64(s).setFromHex(h)` gets no point.
11. Collections, iterators, promises and disposables are excluded. Cost: `Array.join` gets no concat point, and a `then` callback is no entrypoint.
12. Errors are excluded. Cost: an exposed `Error.stack` has no facet.
13. Dates, Temporal and Intl are excluded. Cost: `Intl.ListFormat.format` gets no concat point.
14. Binary buffers are excluded. Cost: none measured.
15. `Proxy` is excluded. Cost: a `get` trap that dispatches by name gets no point.
16. Type-only interfaces are excluded. Cost: none.
17. Every entry uses the default via, based on the probe. Cost: as in calls 4 and 10.

Carried forward:
- The regex-literal receiver is not built (Limits 1).
- Computed `o[k]` has no id (Limits 2).
- `.map(Number)` and `.map(String)` function values are not matched (Limits 3).
- A shadowed global gets two points (Limits 5).
- `eval`, `Reflect.*` and the Uint8Array decoders have no corpus site: fixtures and the probe check them (Limits 6).
- T15d no longer runs the rule-test step under the `NODE_OPTIONS` canary (Limits 10).

## Next

Slice 22 classifies streams, zlib, buffer and events (2276 ids). It starts once you confirm slice 21's judgement calls (C124).

## Recommendation

Continue. Rule tests, regress, every review and QA are clean, and both new source-sink functions read as by design or hardening. "Continue" confirms calls 1–17 as a C-row before slice 22; to re-steer, name any call you want re-decided.

Slice 21 is complete; its proof line is in `00-status.md`, at commit 61b2242.

Sources: `evidence/slice-21.md` (Files, Counts, Recall, Judgement calls 1–17, source-sink hits read, Label review, Reviews, Deviations, Limits 1–11, Rework 1, Rework 2); `00-status.md` (slice 21 proof line); `04-slices.md` rows 21, 22, C144 and C145.

Continue to slice 22, or re-steer?
