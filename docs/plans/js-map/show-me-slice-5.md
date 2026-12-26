# Slice 5: the generator for JS/TS, and the seed map

## Delivered

`maps/javascript.yaml` holds the nine C88 seed entries and one exclusion, `os.EOL`. `make generate` builds them into 11 rules in 3 role files, and every rule lists `typescript` and `javascript`. It also writes 6 fixture files, one `.js` and one `.ts` per role. No signature of the Go, Python or Java paths changed: `generate.py` takes the old paths for them.

```diff
  build/lang/javascript.py   # + shapes: ES/CommonJS imports with node:, destructuring, globals with global=/aliases=,
                             #   chains (process.stdin), events, TS typed forms tied to their module; check_entries; Index; HANDED_OUT
  build/generate.py          # + LANGUAGES, EXTS, rule_id for javascript via rule_id_part (C62)
  build/common.py            # + vkey("node22"); NAME_KINDS["javascript"]
  schema/map.schema.json     # + javascript branch (api pattern refuses * ? [; as_of node\d+; differs); + skip_literal, JS only
+ maps/javascript.yaml       # seed: 9 entries, 1 exclusion (os.EOL)
+ rules/javascript/poi-{sink,source,propagator}.yaml   # GENERATED, 11 rules
+ tests/javascript/generated/poi-*/01.{js,ts}         # GENERATED, 6 files
+ tests/tools/test_lang_javascript.py, test_generate_javascript.py; test_validate.py, test_common.py
```

Your two answers during the slice changed the seed: **C94** made `globalThis.require` match only a computed specifier (`require(x)`), so a string literal such as `require('lodash')` gives no point. **C95** gave both `http.IncomingMessage` entries two labels, source/http-request and source/network. The map went from 9 to 11 rules.

## Proof

| Promise | Executed witness (main agent, 330fe12) | Observed |
|---|---|---|
| (1) generate and check | `make generate`; `make check`; languages one-liner | exit 0; exit 0, Ran 455 tests OK, rule tests passed=98 failed=0 (09:04-10:26); `[('typescript', 'javascript')]` |
| (2) JS tests (C85) | `make js-test` | exit 0, 2 OK lines, 0 skipped/FAIL/ERROR; T21 T21b T22-T29 T67 T69b T70b ok |
| (3) Go/Python/Java unchanged (C84) | `git diff --exit-code`; `regress-snapshot.sh`; `diff regress-before.txt` | exit 0; 3 `exit=0`, 18 `sha256`, diff empty |

Example check that was red before (T22, Rework): `out: tty.WriteStream` and `NodeJS.WriteStream` each gave an `fs.WriteStream.write` point.

- **Code review**, FIX FIRST at 87b2fdb, with three findings. MAJOR: the typed form matched a type by its short name. MAJOR: an https-only file got no `http.IncomingMessage` source, which hides a source∩sink. MINOR: destructuring from a module binding was not a spelling.
- **Recheck**, FIX FIRST at 681ece9. MAJOR: C94 was first built on `args`, which silently dropped literal calls of every entry with `args`. `skip_literal` replaced it.
- **Final review**: SHIP at 330fe12, and QA VERIFIED at 35964f7.
- SMTC was unavailable for most legs. The evidence is native reads, executed tests and pinned-engine probes.

## Limits

- **QA names contract changes that need your acceptance:**
  - **Deviation 6, against C68/C79.** A callable or constructible variable or property gets no read form. This avoids doubling every call's points. It costs recall on bare references in slice 7: `const r = require` gets no point.
  - **`HANDED_OUT`, against C33/03:119's surface-only derivation.** Two producer edges are written by hand from the typings: `http.Server` and `http.ClientRequest` hand out `http.IncomingMessage`, and `http.Server` hands out `http.ServerResponse`. The surface records no callback-parameter types.
  - **Deviation 3.** T28's `fs.*` is valid only in an exclusion's `match`, because 03 also says an entry's `api` refuses `*`.
  - **The new schema field `skip_literal`.** C94 decided the behaviour, not the field.
- C88's nine entries cover no `class` or `interface` row, so "one entry per kind" holds per C88 shape, not for all seven surface kinds.
- **Shadowing.** `function g(exec) { exec(x); }` under `import { exec }` is still a point.
- **Dynamic `import()`.** It gives no point.
- **Name-based producer guards (C33, Least confident 3).** In a file importing `fs`, any `.write(...)` is a point. Slice 6 measures this.
- **Typed forms that give no point.** A type alias, or a node type re-exported through a project module, gives no typed point.
- **Producers not listed.** http2 compatibility mode, `net.Server`'s `connection` socket and `tls.Server`'s `secureConnection` socket are not producers.
- Render: not applicable (Markdown).

## Next

Slice 6: feasibility, GO or STOP on both corpora (C20, C37). The verdict is GO only if, on both pm2 and verdaccio, the admitted ceiling is at least 90.0% and there are 0 outside-surface ids. A STOP goes to you with the measurement.

## Recommendation

Continue to slice 6, accepting deviations 3 and 6, `HANDED_OUT` and `skip_literal` as recorded. All three witness blocks pass, code review is SHIP and QA is VERIFIED. If you want C68/C79's read form kept on callable variables, or producers derived only from the surface, that change must come before slice 6, because slice 6 measures these shapes.

Status: Gates 1-4 APPROVED 2026-10-08. Slice 5 is [x], with completion commit 05461ca. The slice's commits include 87b2fdb, 84ddf5c, 25a32b8, 681ece9, 330fe12, 35964f7, 05461ca and c9b4d62. The loop boundary is slice 6.

Sources: 00-status.md Slice 5; 04-slices.md slice 5 row, Slice 5 interfaces, Witness commands Slice 5, C88, C94, C95; evidence/slice-5.md (What was built, Shapes measured, Deviations 1-9, Rework, Map change (C94, C95), Rework 2, Limits, Reviews); evidence/tdd-slice-5.md; maps/javascript.yaml; rules/javascript/.

Continue to slice 6, or what should change?
