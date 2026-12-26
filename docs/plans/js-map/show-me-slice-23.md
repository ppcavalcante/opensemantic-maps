## Delivered

Every one of the 2,103 ids in slice 23's nineteen packages is now decided: 39 mapped, 2,064 excluded. With that the whole map is `17120 symbols — mapped 950, excluded 16170, unreviewed 0 (100.0% reviewed); packages done 60/60`: C6 (1) holds. The 42 entries (39 here, plus three `repl` rows) carry 46 labels: the `console` module's 13 writers and `util.log` (sink/log-write), readline input (source/ipc, 9 ids), `v8` deserialize/serialize, `v8.setFlagsFromString` and `test.run` (code-eval; `test.run` also process-exec), `util.format`/`inspect` (propagator/format), `util.parseArgs` (cli-arg), `assert.match` (sanitizer/allowlist), `AsyncLocalStorage.run`/`enterWith` (propagator/collection). `os`, `perf_hooks`, `diagnostics_channel`, `domain`, `timers`, `trace_events`, `util/types` and `test/reporters` are excluded whole.

```diff
  maps/javascript.yaml   +42 entries, +45 exclusions (25 exact ids, 20 globs); outside the slice only 3 repl rows
+ rules/javascript/poi-{propagator,sanitizer,sink,source}.yaml   84->93, 29->30, 383->406, 130->143 rules
  tests/javascript/generated/, coverage/javascript-coverage.json   regenerated (208 fixture files)
~ build/lang/javascript.py (_matchers)   predicts every module spelling of an entry (red first)
+ tests/tools/test_lang_javascript.py   test_two_entries_sharing_a_module_spelling_predict_each_others_module_lines
```

The generator fix: `console.<m>` and slice 16's `globalThis.Console.<m>` share the spelling `console.<m>`, and `_matchers` had assumed a module spelling is unique to its entry. It changed annotation lines only, in ten sink fixtures. No signatures changed.

`tdd: ... — red: FAILED (failures=3), AssertionError: Items in the second set but not the first: 'console.log' 'globalThis.Console.log' — green: Ran 2 tests, OK`

## Proof

- Decided ids -> witness block (1) on `76462d1` -> `0` unreviewed, `2103` decided.
- Rule tests -> `JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` -> exit 0, `Ran 580 tests` OK, `passed=304 failed=0`, 0 timed out; slowest pair 23.87 s. The first run (`0ea1aa2`) failed here: `incorrect lines: [50, 55, 59]` on `poi-sink/03.js`; the fix above made it pass.
- Recall -> `make regress-javascript`, against slice 22:

| corpus | map alone | +overlay | slice 22 (map / +overlay) |
|---|---|---|---|
| pm2 | 1470/1499 98.1% | 1475/1499 98.4% | 1447/1476 98.0% / 1452/1476 98.4% |
| verdaccio | 398/497 80.1% | 476/497 95.8% | 393/492 79.9% / 471/492 95.7% |

  All 23 new pm2 and 5 new verdaccio sites were found. Precision 100% and 99.8% (`notify.ts:47`). Regress diff empty.
- source-sink -> the same 67 functions (pm2 66, verdaccio 1). Four pm2 functions gained a readline source point; no other changed:
  - `CLI.prototype.attach` (`Extra.js:347`): typed lines sent to the attached process's stdin, by design.
  - `generateSample` (`NPM.js:105`): the typed module name reaches `sexec` shell strings unquoted, in nested `samplize`; a local user's own prompt.
  - `publish` (`NPM.js:128`): the answer is only compared with "Y"; reaches no sink.
  - `prompt` (`prompt.js:6`): only reads; callers decide where the answer goes.
- C34 (2) -> slice 22's 318 inherited rows: 0 mapped, 318 excluded, 0 `differs:`. Seven inherited rows have a mapped parent, all entries with its labels: `tty.ReadStream.connect`, `tty.WriteStream.connect`, `v8.DefaultDeserializer.readValue`, `v8.DefaultSerializer.writeValue`, `readline/promises.Interface.line`, `repl.REPLServer.question`, `repl.REPLServer.line`.
- Reviews -> label review FIX FIRST (one MAJOR: `readline.Interface.line` and the history event), then SHIP. Rework 1 mapped `readline.Interface.line` and `event:history` (and their `repl`/`readline/promises` rows), gave `test.run` process-exec, mapped `assert.match` and `v8.Serializer.writeValue`, and kept `diagnostics_channel` excluded with a corrected reason. Code review SHIP twice, security CLEAR, QA VERIFIED.
- The `.git` loss -> `.git` vanished during the second witness run's `make generate` (between 10:15 and 10:30); the cause is not known. At your agreement (Q47) it was restored from origin, and the two unpushed commits `0ea1aa2` and `b220bbe` were committed again as one (`082b0e0`); no working-tree file changed, and the witness ran on that committed tree.

## Limits

Each judgement call you confirm under C124, with its cost (`[!]` = look at hardest):

1. [!] `console` module's 13 writers are sink/log-write. Cost: in a file importing `console`, one call can get three points.
2. [!] Readline line input is source/ipc (9 ids). Cost: a readline over a file or socket is still ipc, which `compose.py` counts as external; `for await (const line of rl)` has no id.
3. [!] `os` excluded whole, `homedir`/`tmpdir`/`userInfo`/`hostname` included. Cost: `HOME`/`TMPDIR`-derived paths have no env point (pm2 4 + 7 sites, verdaccio 2).
4. `util.format`/`formatWithOptions`/`inspect`/`styleText` propagator/format; `util.log` log-write. Cost: `util.format.apply(...)` gets no point (5 pm2 sites), unseen by recall.
5. `util.parseArgs` is source/cli-arg. Cost: a non-argv list is still cli-arg.
6. [!] `util.promisify`/`callbackify` excluded. Cost: `promisify(exec)(cmd)` gets no point map alone.
7. [!] `util.stripVTControlCharacters` excluded (no facet). Cost: `log-write − sanitizer` cannot see terminal-escape stripping.
8. [!] `v8` deserializers sink/deserialize + source/deserialized; serializers propagator/format. Cost: `new v8.Deserializer(buf)` and the primitive readers get no point.
9. [!] `v8.setFlagsFromString` sink/code-eval, against Java's exclusion. Cost: a constant `'--expose-gc'` gets a code-eval point.
10. `v8.writeHeapSnapshot` sink/file-write. Cost: `v8.getHeapSnapshot().pipe(res)` has only the response point.
11. [!] `test.run` is process-exec + code-eval. Cost: one of the two is wrong for the isolation in use.
12. [!] `assert.match` sanitizer/allowlist; rest of `assert` excluded. Cost: verdaccio's `assert(validateName(filename))` guards (`storage.ts:215, 841, 1472`) have no point.
13. `AsyncLocalStorage.run`/`enterWith` propagator/collection. Cost: `getStore()` has no point.
14. `tty` excluded, but both `connect` rows are entries (C34 (2)). Cost: none measured.
15. The via choices rest on the probe (scratch files, not committed; every scan 0 errors).
16. [!] `diagnostics_channel` stays excluded. Cost: a core-channel subscriber reads inbound requests with no source or entrypoint point.

Carried forward: duplicate console points (Limits 1), `util.format.apply` (2), readline ipc whatever the stream (3), env-derived locations (4), assertions as checks (5), promisified calls (6), 37 of 42 entries checked by fixtures and probe only (7), a second point on `base.ts:55` (8), the time watch: rules +21,276 lines, scans 144.9 s and 125.5 s, `make check` 129m25s (9), slice 22's `FileHandle.writer` still open (10), core diagnostics channels unlabelled (11).

## Next

Slice 24 is the bundled-rule cross-check (C6 (4)): a new `crosscheck-javascript.py` walks Opengrep's bundled JavaScript and TypeScript rules and must print `in-scope names the map cannot classify: 0`. It starts once you confirm calls 1–16 (C124). Slice 25 then records completion: 0 unreviewed, +overlay recall ≥ 90.0% with map alone beside it, every `source-sink` function read, and BASELINES.md, CLAUDE.md, DECISIONS.md (D26) and TOOLING.md updated.

## Recommendation

Continue. The map is fully reviewed, rule tests, regress, reviews and QA are clean, recall rose on both corpora with nothing lost, and the one generator fix was red first. "Continue" confirms calls 1–16 as a C-row before slice 24; to re-steer, name a call to re-decide (the `[!]` ones: 1, 2, 3, 6, 7, 8, 9, 11, 12, 16).

Slice 23 is complete; its proof line is in `00-status.md`, at commit f5a2881.

Sources: `evidence/slice-23.md` (Files, Counts, Witness results, Recall, Judgement calls 1–16, source-sink hits read, Label review, Deviations 2 and 6, Limits 1–11, Rework 1, Rework 2); `evidence/tdd-slice-23.md`; `00-status.md` (slice 23 proof line); `04-slices.md` rows 23–25 and C147.

Continue to slice 24, or re-steer?
