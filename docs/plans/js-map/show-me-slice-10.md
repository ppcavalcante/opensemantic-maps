# Slice 10: the oracle prints per-file `#fact` lines, and the measurement ignores them

## Delivered

`jsmap.js oracle` now also prints `#fact\t<kind>\t<file>\t<name>\t<id>[,<id>…]`, and never a line number. `feasibility-js.py`'s `read_oracle` skips these lines, so its site counts do not move. Nothing reads the facts until slice 11's overlay builder. The oracle's command line did not change: slice 3's block (2) ran as written.

```diff
 tests/javascript/oracle/basic/expected.tsv   (only added #fact lines)
+#fact  receiver  src/a.ts  c         child_process.ChildProcessWithoutNullStreams
+#fact  receiver  src/a.ts  c.stdout  stream.Readable
+#fact  receiver  src/a.ts  req       http.IncomingMessage,stream.Readable
+#fact  receiver  src/a.ts  res       http.ServerResponse,stream.Writable
+  ... the same req and res for src/b.js; its require bindings fs, cp, exec, http get none
```

- `receiver`: an identifier or member chain (`this.context.stderr`) whose uses in the file all share a surface owner chain, nearest first.
- `call`: an identifier whose every use resolves to one surface function id.
- No fact when a name's head is a global or a Node module binding that the map's own forms already reach (C116). A bare `this` is no name.

Files: `tools/oracle/javascript/jsmap.js`, `tests/tools/test_jsmap.py`, `tests/javascript/oracle/facts/` (new), `basic/expected.tsv`, `docs/plans/js-map/evidence/feasibility-js.py`, `tests/tools/test_feasibility_javascript.py`.

## Proof

| Promise | Witness | Observed |
|---|---|---|
| Facts on both corpora | (2) slice 3 oracle + `grep -c '^#fact'` | pm2 receiver 185, call 0 (C116); verdaccio receiver 475, call 15; `fact-name-skipped` 0 |
| Facts would reach the misses | (3) `fact_projection.py`, line-text arithmetic | projected deciding ceiling with overlay: pm2 97.91% (2387/2438), verdaccio 96.50% (772/800); classes A-E 118/138 |
| Nothing else moved | (4) diff against round 2's oracle outputs | `same=0` on both; `expected.tsv` only `+#fact` |
| Tests | (1) `make js-test` at 7065546 | exit 0, both OK, T90 T90b T90c T90d T91 T92 ok |

The 97.91% and 96.50% are a projection on line text, not a scan. Slice 11's diagnostic scan measures what the overlay's rules actually hit.

Review path:
- Code review round 1 returned FIX FIRST. The head rule was too wide: it dropped pm2 `lib/God/ActionMethods.js:18` `var p = path`, whose `:794` `p.basename(…)` is a round 2 miss.
- Rework 1 narrowed the rule to the map's own binding forms, red first (`pred.js` lines 6-15). Round 2 returned SHIP, and security returned CLEAR.
- The first `make js-test` (at 80f346b) exited 2. T35 failed because a Rework 1 comment named `node:child_process`; T35 asserts that `jsmap.js` does not contain `child_process`. Commit 7065546 changed the comment only, and the rerun passed.
- QA: VERIFIED.

## Limits

- Carried forward, (1): the `.constants` one-step alias (`const k = crypto.constants; k.DH_CHECK_P_NOT_PRIME`) gets neither a fact nor a map point. This was found by inspection and not run; neither corpus has the shape.
- Carried forward, (2): the `x = require(…).a`, `{ a: x } = m` and `import x = require(…)` branches rest on probes, not on negative fixture cases. If one broke, the result would be extra facts, not lost recall.
- Facts are per file and by text: verdaccio's `localStorageWriteStream` gets none, so 5 class D misses stay unreached. Built-in owners also get facts (pm2 132 of 185, verdaccio 345 of 475).
- Slice 9's hash-pinned witness no longer holds at HEAD; slice 12 sets the new hash.
- QA's note: C111 (8)(f) abbreviates verdaccio.sites.tsv's sha256 as `d70c73dc…cd3`, but the file ends `…4cc8d3`. The file has not drifted, so this is a typo, carried to the next Gate 4 update. Slice 11 checks the file against the full hash.

## Next

Slice 11: `build/overlay_javascript.py` turns facts and entries into per-file rules that match only the names the facts give (C111 (3), D21). Its diagnostic scan replaces the projection; a result under either C109 bar returns BLOCKED before slice 12.

## Recommendation

Continue. Every witness passed, the reviews ended SHIP/CLEAR/VERIFIED, and the projected ceilings give slice 11 a reason to measure. The remaining limits are recorded and do not block the builder.

Status: slice 10 complete, proof line in 00-status.md (commit 590f3ff); slices 11-13 remain.

Sources: evidence/slice-10.md; evidence/tdd-slice-10.md; 04-slices.md row 10, C111 (2), C116, Slice 10 witness; 00-status.md.

Continue to slice 11, or re-steer?
