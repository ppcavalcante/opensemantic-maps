# Slice 8: generator shape fixes for the measured miss classes

## Delivered

The generator now reaches classes (e)-(k) of C99 (3), each red first; class (l), the cross-file re-export, is pinned out of reach (T87). All code is in `build/lang/javascript.py`; `maps/javascript.yaml` is unchanged (11 rules, 3 role files, 6 fixture files), and nothing outside row 8's files changed. A new `ctor` via (already in the schema) gives a point on a receiver the file itself makes.

```diff
  build/lang/javascript.py
    (e) _join: `$M.fork(...)`, no longer `$M..fork(...)` (the engine refused it: Rule parse error)
    (f) EXPORT_EQUALS (hand list): `$M(...)` and `require(M)(...)` for assert, events, stream, ...
    (g) _destructured(..., alias=True): `const|let|var $F = require($S).head;`, only for call/new ids (_alias_ok)
-   VIA = ("typed", "import", "var")
+   VIA = ("typed", "import", "var", "ctor")            # (h) (j) (k)
+   Index.makers(types), Index.hops(types)              # new / call / gnew / gcall / static makers; holding properties
+   producer_patterns: bound `$V = <maker>; ... $V.m` and chained `<maker>.m`, each with a hop variant
+   _bound_maker: a bare maker tied to its own binding from a producing module (rework 1, rework 2)
+   pattern-not-inside `$V = $VY; ...` minus the maker: a reassigned receiver is no longer made (rework 2)
+   _not_qualifier: `process` in `process.env.HOME` is no `globalThis.process` read (rework 3)
    (i) HELD = {"globalThis.ImportMeta": ("import.meta",)}
  tests/tools/test_lang_javascript.py   # class Slice8Shapes: T77-T79, T83-T87 and the rework tests
  rules/javascript/, tests/javascript/generated/   # regenerated
```

Rule text grew 85,337 -> 116,701 -> 177,685 bytes across the two reworks (the reassignment guard repeats each maker); round 3 timed the source rules on two verdaccio files at 0.18 s (adddbde) -> 0.37 s (8c480a9). The every-id cost is slice 9's to measure.

## Proof

| Promise | Executed witness (main agent, at 8c480a9) | Observed |
|---|---|---|
| (1) generate and check | `make generate`; `make check` | exit 0, no generated file moved; exit 0, `Ran 475 tests ... OK (skipped=113)`, rule tests `passed=98 failed=0 no-fixture=0`, about 69 minutes |
| (2) JS tests (C85) | `make js-test` | exit 0, both OK; T77, T78, T79, T83-T87 and slice 5's rows ok |
| (3) one line per class | grep on slice-8.md | `class (e)`...`(k): reached` once each; `class (l): out of reach — ...` once |
| (4) other languages | `git diff --exit-code` on Go/Python/Java generated files | exit 0 |

Red before, e.g. T77 `Invalid pattern for TypeScript ... $M..fork(...)`; T86 rework `createWriteStream` imported from 'my-lib' was a maker. QA ran the generator on copies of the named corpus files: a point on every named line, none on `storage.ts:396`.

Diagnostic run at 11ee1b6 (before the rework, old script, not the decision): pm2 96.23% and verdaccio 72.42% without built-ins, framework sites still in; it printed `STOP`. Slice 9 measures the deciding ceiling (C99 (4)).

Reviews: code-review FIX FIRST (MAJOR: (k)'s line `storage.ts:396` is C98 territory, settled by C104; four MINORs fixed in d1cd5b8) -> SHIP with one new MINOR (fixed in 8c480a9) -> SHIP; qa VERIFIED. Commits 11ee1b6, d1cd5b8, 8c480a9, 171d786, 05b1a55 and the C104 Gate 4 update (68e1bd4 ... 5fc2260), all pushed.

## Limits

- `storage.ts:396` stays dropped: its receiver comes from `@verdaccio/proxy`, a C98 limit beside (l); C104 re-pinned (k) to `storage.ts:381`.
- Deviation 1: `ctor` joins the default `VIA` beside `import`, so the name-only import form still fires (`other.on('data')`, T86 pin). QA saw `Buffer.toString`/`throwIfAborted` points on receivers the file did not build (`local-fs.ts:199`, `storage.ts:281`), likely that form; slice 9 measures precision. Dropping `import` from the default is your decision.
- Maker names are matched across producing modules, not paired (Deviation 3); `EXPORT_EQUALS` and `HELD` are hand lists.
- Per-id scoring splits the hierarchy (`ChildProcess.stdout` vs `ChildProcessWithoutNullStreams.stdout`); instance methods, `await`ed makers and project re-exports are no makers; a field set in a constructor, a nested reassignment or a re-make after a reassignment is not reached.
- `events.once` also gives `events.EventEmitter.once` (`export =` overlap); `JSON.notAMember(x)` loses its read point.
- SMTC was not used (daemon unhealthy). Render: not inspected.

## Next

Slice 9, feasibility round 2: the `jsmap.js builtins` mode and the script changes, then the script hash and built-in id list committed first, then exactly one run; GO or STOP on the deciding ceiling (>= 90.0% on both corpora, 0 outside ids, 0 shape defects). A STOP goes to you.

## Recommendation

Continue to slice 9. All four witness blocks pass, every class is reached or pinned, and the reviews end SHIP and VERIFIED. If you want `import` dropped from the default via, say so before slice 9 fixes its inputs.

Status: Gates 1-4 APPROVED (Gate 4 update C104, 2026-10-11). Slice 8 is [x], completion commit 05b1a55. The loop boundary is slice 9. Presentation setting: auto (Markdown).

Sources: 00-status.md Slice 8; 04-slices.md row 8, C99 (3), C98, C100, C104, Witness commands Slice 8, Slice 8 interfaces, row 9; evidence/slice-8.md (What was built, Rule count, Deviations, Limits, Diagnostic feasibility run, both rework sections, Reviews and the main agent's witness); evidence/tdd-slice-8.md.

Continue to slice 9, or what should change?
