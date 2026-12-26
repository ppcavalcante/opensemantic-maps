# Slice 1: the oracle lists a fixture's Node uses from a pinned tool root, jailed; baseline saved

## Delivered

`jsmap.js oracle` now runs the real TypeScript checker on a fixture and lists every Node and built-in use with its surface-shaped id, from a pinned tool root, refusing a polluted environment and any read outside its roots. No existing signature changed; this is all new code, and no regress recipe input changed apart from the Makefile's js-* targets.

```diff
+ tools/oracle/javascript/package.json, package-lock.json  # typescript 6.0.3, @types/node 26.6.4, 22.20.5, 24.19.1; 7 packages
+ tools/oracle/javascript/jsmap.js       # oracle mode: C27 guard (exit 3), C48 pin (exit 4), jail, C24 membership, id rule
+ tests/javascript/oracle/               # basic/ (hand-derived expected.tsv) + canaries events/ membership/ jail/ jail-read/ unicode/ aliases/ signatures/ errors/ tworoots/
+ tests/tools/test_jsmap.py              # 31 test_JS_T<N> methods (20 -> 27 -> 31 across the reworks)
  Makefile                               # NODE_BIN literal, NPM_VERSION := 11.19.0, js-tool, js-test, JS_TEST_MODULES
  .gitignore                             # tools/oracle/javascript/node_modules/
+ docs/plans/js-map/evidence/regress-snapshot.sh, regress-before.txt   # the Go/Python/Java baseline (C84)
```

Two review-driven reworks, each fix red first:

- **Rework 1** (code review FIX FIRST, security FIX): events of the ten `InternalEventEmitter` classes now take the receiver's class (`net.Server.event:connection`, not `events.InternalEventEmitter`); destructured and string-bracket reads are read sites; forged TSV lines from file names (tab+LF naming `#count\tforged\tx\t9`) exit 1; the environment guard is an allowlist (`PATH`, `HOME`, `LANG`; `__CF_USER_TEXT_ENCODING` on darwin only); `make js-tool` refuses an npm other than 11.19.0; an empty or duplicate `--files` list exits 1.
- **Rework 2** (code SHIP with three minor gaps, security FIX): `UNPRINTABLE` is `[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]`, so invisible and bidi characters are fatal; every stderr message goes through `ascii` (ESC shows as `\u001b`); `srv['on'](...)` is a member call and an event; union receivers are counted, not named; assignment and for-of destructuring are read sites.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| (0) Go/Python/Java baseline saved, deterministic | `regress-snapshot.sh` twice, `diff` | 3 `exit=0`, 18 `sha256` lines, rerun diff empty |
| (1) tool package installs | `make js-tool`; TypeScript version | exit 0, `added 7 packages`, 6.0.3; `NPM_VERSION=0.0.0` exits 2 |
| (2) oracle on `basic/`, byte for byte | `jsmap.js oracle ...`; `diff expected.tsv` | exit 0, diff empty, 4 distinct T7 sites |
| (3) JS tests (C85) | `make js-test` | exit 0, `Ran 31 tests ... OK`, `Ran 84 tests ... OK (skipped=1)`; T7 T8 T9 T11a T13 T14a T15a T52 T57 T59 T62 T63a T65a ok |
| (4) C86 invariant lines | `grep` in slice-1.md | 3 dispositions, existing check |

TDD: at 588d8a0, 17 mutant runs of 16 mutations; 16 killed first run, and "no C61 callee id" was killed after `require.resolve('./x')` was added to T63a. 7 more in Rework 1 and 6 in Rework 2, all killed first run. The one skip is a platform skip: APFS refuses file names that are not valid UTF-8.

The first baseline attempt is not the baseline: `make regress-java` exited 2 with `limit: tools/scan.sh: timed out after 1800s` at a 15-minute load of 9.43 from another project. No code was involved, so nothing was patched; it was rerun unchanged at lower load and passed (21:06 wall; the matching rerun 21:52).

The three invariants keep existing tests, because SMTC could not express them (C86):

- **Jail** (C23, C49): REJECT. Kept as `test_JS_T11a_...`; it covers fixture paths only, not every CompilerHost method (`...base`, `readDirectory`).
- **Membership by real path** (C24, C57): UNKNOWN. Kept as `test_JS_T9_...` and `T59`; it covers fixture declarations only.
- **Version check and environment refusal** (C27, C48, C55): REJECT. Kept as `test_JS_T15a_...` and `T52`; `oracle` mode only, and slices 2 and 4 owe T15b and T15c.

## Limits

- Not handled (no site, no count): `for ({ env } of xs)`, array patterns, rest elements, computed keys, `process[k]`, `catch` binding patterns.
- Blank-rendering characters (U+3164, U+2800, U+00A0, ...) can still appear in a printed path. They cannot forge a line, and TJS14/C53 scope is control and bidi characters.
- Union receivers are counted (`#count not-in-surface`, `#count event-generic`), not named.
- Not emitted yet: `--paths` (a usage error, exit 2), `#framework` and `#unresolved`, all owed by slice 3. `basic/expected.tsv` gains `#framework` lines then.
- `--surface` is a committed fixture surface until slice 2. `make test` was not run, since no map, rule or generator changed.

## Next

Slice 2: the JS/TS surface for Node 22, 24 and 26 exists, loads with every id split by its module, and lists the runtime exports the typings lack. It also lands the C91 Makefile selector fixes and T15b, and must show an empty regress diff against this baseline.

## Recommendation

Continue to slice 2. All five witness blocks pass and the reviews read code-review=SHIP, security=CLEAR, qa=VERIFIED (completion commit 657b7ee). The open items are recorded limits owned by later slices, not defects in this one.

Status: Gates 1-4 APPROVED 2026-10-08; slice 1 [x] (proof line in 00-status.md); loop boundary slice 2.

Sources: 00-status.md Slice 1; 04-slices.md slice 1 row, C84-C86, C91, Witness commands; evidence/slice-1.md; evidence/tdd-slice-1.md; evidence/regress-before.txt.

Continue to slice 2, or what should change?
