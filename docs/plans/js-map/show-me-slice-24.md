## Delivered

A new tool, `crosscheck-javascript.py`, reads Opengrep's bundled JavaScript and TypeScript rules (203 rule files at `f0a382de`, engine `43622ac0b`). It checks every name they use against the map and the surface, and on the bundled rules it prints `in-scope names the map cannot classify: 0`. That closes C6 (4). The map did not change: no name turned up that the map cannot classify, and `git log -1 -- maps/javascript.yaml rules/javascript` is still `7aacf28` (slice 23). No existing signature changed. The tool is new code.

```diff
+ docs/plans/js-map/evidence/crosscheck-javascript.py   the cross-check (docstring is the contract)
+ tests/tools/test_crosscheck_javascript.py             23 tests, all test_JS_T51_* (T51)
~ Makefile                                              JS_TEST_MODULES += test_crosscheck_javascript
+ docs/plans/js-map/evidence/crosscheck-names.md        101 `- disposition:` lines
+ docs/plans/js-map/evidence/tdd-slice-24.md            one tdd: line per cycle
  maps/, rules/, tests/javascript/, coverage/           unchanged
```

```
classified	158
ambiguous	29
absent	72
absent of a surface module	4
unread: members of an unbound receiver no module has	105
dropped: open members of an unbound receiver	12
dropped: members after a call result	10
in-scope names the map cannot classify: 0
```

Under C149 (your answer to Q48), the 0 counts classified names that have an unreviewed id, plus ambiguous names that have an unreviewed candidate. That is how the Java cross-check counts. Each ambiguous or absent name gets a hand disposition instead of a place in the count. The 101 dispositions:
- **14 ambiguous names that mean a mapped Node name:** the `vm` functions and classes (6), `crypto.createDecipheriv`, `createHash` and `createHmac`, `child_process.exec`, `execSync`, `spawn` and `spawnSync`, and `util.format`.
- **15 third-party or DOM methods with a Node namesake:** Express's `app.get`, `res.send`, `res.type` and `res.write`; pg's `connect`; mssql's `request`; jose's `JWT.sign`; vm2's and sandbox's `run`; node-expat's `parse` and `write`; sax's and the request's `on`; phantom's `page.open`; jqLite's `after` and `wrap`; `$FUNC.hash`; and `String.prototype.match`.
- **68 npm packages:** none of the 68 is in Node 26.7.0's `builtinModules`, and none is a surface module. They are out of scope by design (C11).
- **The `realpathync` typo:** `fs.realpathync` and `fs/promises.realpathync` are a rule's typo for `realpathSync`, which is mapped. This is not a Node API.
- **Two global members added in Rework 1:** `globalThis.exports.handler` is the program's own Lambda export. `globalThis.localStorage.setItem` is `globalThis.Storage.setItem` (excluded), which the tool reaches only through `type=`. Neither is a surface gap.

## Proof

- T51 -> `unittest -v tests.tools.test_crosscheck_javascript` -> `Ran 23 tests`, `OK`.
- The 0 line -> the tool on the bundled rules -> exit 0, `in-scope names the map cannot classify: 0`. The 101 ambiguous and absent names equal the 101 `- disposition:` lines (sorted sets equal). Rework 2's output is byte-identical to Rework 1's (`cmp`).
- CI -> `JS_REQUIRED=1 make check` -> exit 0, `Ran 593 tests`, `OK (skipped=113)`, `passed=304 failed=0`.
- Recall -> `make regress-javascript` -> pm2 98.1% map alone / 98.4% +overlay, verdaccio 80.1% / 95.8%. These are slice 23's figures, and the regress diff is empty.
- source-sink -> the 67 functions are slice 23's (pm2 66, verdaccio 1), with none new and none gone. Each `- read:` line carries slice 23's verdict forward.
- Reviews:
  - Code review: FIX FIRST (one MAJOR, the states test had no observed red), then SHIP.
  - Security: FINDINGS in both rounds, all MINOR. It stopped at the two-round bound, and QA verified the fixes.
  - QA: `sf-verification` on `99f49f7` returned VERIFIED.
- What the reworks hardened:
  - Rework 1 made rules that read no name a refusal (exit 1), refused a YAML alias (exit 2) and capped expansion at `MAX_READINGS` (1000; exit 2). It also skips and counts symlinked or outside-the-root rule files, and counts the dropped readings.
  - Rework 2 skips and counts `rules: null`, makes the cap count the receiver's values and modules, and spells out the skipped message in full.
- tdd -> `tdd-slice-24.md` has 24 lines over 23 tests, and each red was observed. One of them is a mutation red: the `== "unreviewed"` guard replaced by `True` gave `in-scope names the map cannot classify: 5 != … 2`.

## Limits

- The 0 does not cover instance members. 105 members of an unbound receiver match no module and stay unread, among them `headers`, `setHeader`, `writeHead`, `update` and `final`. The ones checked are decided in the map.
- Dropped readings are counted but not read: 12 open members (`$REQ.$F`) and 10 chains after a call result (`new URL(u).searchParams.get`).
- Regex values are read only from a plain alternation, and bare named functions with no import in the rule are not names.
- A TypeScript annotation names the global (`globalThis.Request`), and `type=` is not followed.
- `crypto.createCipher` and `createDecipher` were removed in Node 22.0.0, so they are outside the 22–26 surface by design.

## Next

Slice 25, completion, records that C6 is met. It needs `unreviewed 0` and +overlay recall ≥ 90.0% on both corpora, with map alone printed beside it. Every `source-sink` function gets a read line, and this slice's 0 line and the floor lines are cited again. `make check` and the regress diff must be clean. BASELINES.md gets a JavaScript section, CLAUDE.md gets Phase 7, DECISIONS.md gets D26, and TOOLING.md is updated. The only map change is removing seed markers.

## Recommendation

Continue. The 0 holds, all 101 dispositions are recorded, and the map, recall and source-sink results are slice 23's unchanged. Reviews and QA are clean. Slice 24 has no classification judgement calls to confirm, so the only decision is whether to go on to slice 25.

Slice 24 is complete. Its proof line is in `00-status.md`, at commit bc3b7cc.

Sources: `evidence/slice-24.md` (Files, The cross-check, Witness results, Recall, TDD, Deviations 2, Limits 1–6, Rework 1, Rework 2, Reviews); `evidence/crosscheck-names.md`; `evidence/tdd-slice-24.md`; `00-status.md` (slice 24 proof line); `04-slices.md` rows 24–25, C149, Slice 25 interfaces.

Continue to slice 25, or re-steer?
