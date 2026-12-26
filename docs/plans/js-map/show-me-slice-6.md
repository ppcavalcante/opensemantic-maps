# Slice 6: feasibility. The verdict is STOP

## Delivered

The feasibility measurement ran on pm2 and verdaccio. It says **STOP**. All three STOP conditions of C82 hold, and as C82 requires, slice 6 changed no id rule, shape or oracle. No signature changed. The slice added only a measuring script and its tests.

```diff
+ docs/plans/js-map/evidence/feasibility-js.py   # oracle -> one rule per (id, shape form) -> scan.sh -> C37 80% admission -> GO/STOP
+ tests/tools/test_feasibility_javascript.py     # T15d (NODE_OPTIONS canary), T50 (hand-computed ceilings on two small corpora)
  Makefile                                       # JS_TEST_MODULES += test_feasibility_javascript
+ docs/plans/js-map/evidence/feasibility-1.md    # Verdict: STOP; per-form tables; the three causes
```

| | pm2 | verdaccio | GO needs (C37) |
|---|---|---|---|
| admitted ceiling | 80.16% (3,908/4,875) | 44.98% (1,658/3,686) | >= 90.0% on both |
| without built-ins | 94.55% (3,245/3,432) | 46.89% (739/1,576) | (printed only) |
| outside-surface ids | 0 | 98 (413 sites, all DOM names) | 0 on both |
| shape defects | 8 rules refused | 0 | (a STOP, C82) |

**The three causes, each checked against a site read in the corpus:**
1. **Built-in receivers that no shape reaches.** pm2 misses 780 built-in sites and verdaccio 1,169. For example, `apps_name.push(app.name)` (pm2 `lib/API.js:1026`) is `globalThis.Array.push` on an untyped array.
2. **The DOM lib in verdaccio's program.** `/// <reference lib="dom" />` reaches the oracle's single program through the front-end packages' imports, and it retypes Node globals in server files. `new URL(url)` (`packages/hooks/src/notify-request.ts:63`) becomes `globalThis.URL`, which is outside the surface.
3. **The `$M..member` shape defect.** The generator emits `$M..fork(...)` for 58 ids (`cluster` 35, `console` 23), and the engine refuses those rules.

**Main agent's diagnostic.** verdaccio was rerun without `packages/ui-components/` and `packages/plugins/ui-theme/`, with nothing committed changed: 51.31% (1329/2590), 67.06% (629/938) without built-ins, and 0 outside-surface ids. The DOM lib therefore explains the outside ids, but not the ceiling. The losses that remain:
- `this.context.stderr.write(` (admin-cli `base.ts:29`): a receiver with no producer in the file.
- `assert(…)` after a default import (`config.ts:98`).
- Express `req.headers` (`auth.ts:532`): the C38 framework sites, 117 of them, 11 admitted.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| (2) feasibility on both corpora | `feasibility-js.py --corpora pm2 verdaccio … \| tee /tmp/js-feasibility.txt`, then the five greps | exit 0, 119 s; the greps print 2, 2, 2, 4, 1; the last line reads `STOP` |
| (3) the evidence | feasibility-1.md | per-form tables, and `Verdict: STOP` |
| (1) JS tests | `JS_REQUIRED=1 … unittest -v tests.tools.test_feasibility_javascript` (one module only) | 2 tests OK, T15d and T50. Against the T15d mutant: `AssertionError: 1 != 0` |

Commits: 0e6c0c3 (the measurement) and 151661c (the diagnostic), both pushed.

## Limits

- `make js-test`, the witness for block (1), has not run yet. Only the single new module ran.
- Code review has not run, because under C82 a STOP goes to you before the reviews.
- No map entries were bound (deviation 5). Only the ids the oracle reports were scanned (deviation 1).
- Credit is by line span, as in java-map C65. "Built-in" is decided by head name, so `ImportMeta.dirname` counts as a built-in.
- SMTC was unavailable. The evidence is native reads and executed reproductions.

## Next

Under C82, STOP ends the build before slice 7. The fix is replanned as a Gate 4 update, and that update reruns the witnesses of the affected slices. No code is written until you choose.

## Recommendation

**I recommend A.**
- **A. Replan with a Gate 4 update, then re-measure in slice 6.**
  1. Oracle: keep a dependency's `/// <reference lib="dom" />` out of the program, and take verdaccio's browser packages (`packages/ui-components/`, `packages/plugins/ui-theme/`) out of scope as non-Node code.
  2. Generator shape fixes: the `$M..` defect (58 ids), calling a default import (`assert(…)`), and receivers with no producer in the file.
  3. Amend C37 so that GO is judged on the ceiling without built-ins. The ceiling with built-ins would still be printed, and recorded as a limit: pattern matching cannot reach members of untyped arrays or objects without types.

  To be candid: on today's numbers, verdaccio without built-ins is at 67.06%, and the Express sites (C38, 117) and the receivers with no producer stay hard. A GO after A is not assured.
- **B.** Lower or redefine the bar for JavaScript, for example per corpus or for Node-module ids only, without shape work.
- **C.** End js-map at this measurement and record it.

Status: Gates 1-4 APPROVED 2026-10-08. Slices 1-5 are [x]. Slice 6 is [ ]: STOP (C82), measured at 0e6c0c3, with the diagnostic at 151661c. Presentation setting: auto (Markdown). Render: not inspected.

Sources: 04-slices.md slice 6 row, C82, Slice 6 interfaces, Witness commands Slice 6; 02-architecture.md C20, C37, C38; evidence/feasibility-1.md; evidence/slice-6.md (Result, Deviations, Limits, Main agent's diagnostic); evidence/tdd-slice-6.md; /tmp/js-feasibility.txt; 00-status.md.

Replan with option A as a Gate 4 update, or what should change?
