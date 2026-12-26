# Slice 12: feasibility round 3, the script and its tests (C109, C111 (4), (7), (8))

## Engineering

This is phase A only: the script and its tests. The measurement on pm2 and verdaccio has not been run. The hash commit comes after code review, so a review fix never lands after it.

### What was built

- **`feasibility-js.py`, round 3.** After the map scan of each corpus, the script builds and scans the overlay.
  - **Build.** It calls `build/overlay_javascript.py`'s `build(tsv, root, surface, "surface", built_ins)` in-process (C111 (8)(b)):
    - `tsv` is the run's own oracle output for the corpus (step 2);
    - `root` is the corpus root;
    - `surface` is the run's `--surface`;
    - `built_ins` is the run's built-in id set, the same list it writes to `built-in-ids.txt`.

    So the overlay covers every non-built-in surface id (C111 (8)(e)). A builder refusal stops the run with exit 1 and nothing on stdout, naming the builder's reason. The builder's file is not changed.
  - **Scan.** The overlay's rules are the builder's dicts, written as JSON (`json.dumps`, as the map rules are; C111 (8)(b) counts this as written through the dumper). `scan()` runs them through `tools/scan.sh` with the corpus's `SCAN_FILES` and the always-on flags, as for the map rules, in chunks of their own after the map rules (deviation 2). The rendered YAML is kept as `<out>/<corpus>.overlay.yaml`, per target and never committed.
  - **Drop.** A result whose file differs from its rule's `overlay_file` is dropped and counted (`overlay out-of-scope`, C111 (7)(c)). It is never credited and is not in the precision denominator.
  - **Credit.** It uses the same rule as slice 11's `overlay-projection.py` (C111 (7)(d), TJS27):
    - results are distinct by id, file, start and end line and start and end column;
    - each result, in sorted order, takes the first unused oracle site of its id in its file on a line it spans, its start line first;
    - an uncredited result is `other id` when a site of another id lies on a line it spans, else `no site`;
    - overlay results are not filtered by the 80% rule.
  - **Never in the map's tables (TJS28).** Overlay results go into their own set. The pair table, the 80% admission, `sites.tsv`, `pairs.tsv` and every round 2 line are computed from the map's results alone, as before.
  - **Printed per corpus**, right after the map-alone `deciding ceiling` line:
    - `<c> deciding ceiling with overlay: P% (h/n)`. The denominator is the deciding one: no built-in id's site and no `#framework` site. A site counts when the map admits it or an overlay result is credited to it.
    - `<c> overlay precision: P% (credited/results)`, over the in-scope results, all of non-built-in ids.
    - `<c> overlay uncredited: no site <n>, other id <m>`.
    - `<c> overlay out-of-scope: N`.
    - `<c> deciding sites admitted only by the overlay: N`.
    - `<c> overlay rules: N`.
    - `<c> overlay scan s: T`, one decimal.

    Round 2's lines follow unchanged, then the `loss:` lines, then one `<c> overlay-only id: <id> <k> e.g. <file>:<line>` line per id that has a deciding site only the overlay admits (deviation 3). Every in-scope result and its credit is written to `<out>/<corpus>.overlay.tsv`.
  - **GO per C109.** GO needs every corpus to meet four conditions:
    - `deciding ceiling with overlay` ≥ `GO_PERCENT` (90.0);
    - `overlay precision` ≥ `PRECISION_PERCENT` (95.0);
    - 0 outside-surface ids;
    - 0 shape defects.

    `PRECISION_PERCENT` is a module constant beside `ADMIT_PERCENT` and `GO_PERCENT`, and no argument or environment variable reads it. The map-alone ceiling is printed and no longer decides.
  - **Shape defects** include the overlay's rules: an overlay rule the engine refuses in the corpus scan is a defect of its id (`the engine refused its <c> overlay rule: …`).
- **`read_oracle`** (the item carried from slice 11's code review): a `#fact` line with other than 5 columns is refused (exit 1) before it is set aside.
- **Tests**, `tests/tools/test_feasibility_javascript.py`:
  - `OracleLines.test_JS_T92_a_fact_line_without_five_columns_is_refused`. It loads the script as a module and reads three malformed `#fact` lines and one good one.
  - `OverlayLeaks` (T96b), one corpus, `feasibility-overlay-scope`:
    - `src/x/b.js` is T50's `b.js` with line 4 calling `res.end()` twice;
    - `src/deep/src/x/b.js` holds a project object named `res`, so the `src/x/b.js` rule's `paths:` include matches it by suffix.

    Four tests share the run:
    - the drop (`overlay out-of-scope: 1`, `overlay rules` and `overlay scan s` present);
    - one-to-one credit (`overlay precision: 50.00% (1/2)`, `overlay uncredited: no site 1, other id 0`);
    - the map alone unmoved (`deciding ceiling: 66.67% (2/3)` first, `admitted ceiling: 66.67% (2/3)`, the dropped import pair `1/5` in `pairs.tsv`, the site `dropped` in `sites.tsv`, while `deciding ceiling with overlay: 100.00% (3/3)` and `deciding sites admitted only by the overlay: 1`);
    - the overlay-only id line and `overlay.tsv`.
  - `RoundThreeBar` (T96), corpora `feasibility-bar-pass` and `feasibility-bar-stop`:
    - with both: pass at `90.00% (9/10)` and `95.00% (19/20)`, stop at `90.00% (18/20)`, `no site 1, other id 1`, and `STOP`;
    - with the stop corpus left out: `GO`, while the pass corpus's map-alone `deciding ceiling` is `80.00% (8/10)`.

    Every literal is worked out by hand in the comment above the fixtures.
  - T50 and T92 (slice 9's rows) keep `T50_LINES` unchanged. Their verdict is now C109's `GO`, with new hand-derived `T50_ROUND3_LINES` (deviation 1). T15d, T15f, T80 and T81 are unchanged.

### Deviations and judgement calls

1. **T50 and T92 now expect `GO`.**
   - Under C99 (4), T50's corpora were STOP on feasibility-mixed's map-alone 87.50%. C109 decides on the ceiling with overlay instead.
   - The `res` fact in `b.js` credits line 4, the site the map drops, and the `req` fact in `c.ts` credits its `#framework` site. So mixed is `100.00% (8/8)` with the overlay and `100.00% (2/2)` precision.
   - feasibility-good has no fact (`fs` is a Node module binding, `JSON` a global), so its overlay has 0 rules and 0 results.
   - The T50 and T92 rows do not pin a verdict (03 "GO/STOP line"; T92 "T50's literal lines unchanged"). Only the test code did, so the literal follows C109. `T50_LINES` is untouched.
   - The red was the slice 9 literal failing after the GO cycle (`tdd-slice-12.md`).
2. **"Scans the map rules and the overlay together" (C111 (4)) is one `scan()` procedure over the same files in the same run, with the overlay's rules in chunks of their own after the map's.**
   - Mixing them in one chunk would leave no measurable `overlay scan s` (TJS30).
   - It would also change the map's chunking, which round 2's map-alone lines rest on.
   - At `--chunk 3000`, round 2's map rules were one chunk per corpus (feasibility-2.md: pm2 2,081 rules, verdaccio 2,246), and stay so.
   - Slice 11's overlays (pm2 2,218 rules, verdaccio 6,244) give 1 and 3 overlay chunks.
3. **The script prints `overlay-only id:` lines and writes `overlay.tsv`.** Neither is a witness line. They give phase B the ids and a first site to read for slice-12.md's `- overlay-only id:` list (C111 (7)(d)). The typing file of the fact's owner is not printed: it needs reading.
4. **An overlay with no result.** Its precision prints `n/a (0/0)`. Since Rework 1 (C120 (4), red-team-6 finding 4), that passes the bar only when the overlay has 0 rules (a corpus with no fact, T15d's), and an overlay with rules and no result fails it. Phase A let every 0/0 pass.
5. **No separate empty-target parse of the overlay.** The corpus scan parses every overlay rule, and `engine_report` names any `Rule parse error`, which becomes a shape defect. Slice 11's empty-target parse of both corpora's overlays refused 0.
6. **A builder refusal exits 1, not 2.** Exit 2 is the builder's own contract. feasibility's contract is exit 1 with nothing on stdout for any input it will not measure.

### Limits

1. Credit is per line, not per column, since the oracle's sites carry no column. Two same-id uses on one line give one site, so the second result is `no site` (TJS27's surplus). Slice 11 measured 5 such results on verdaccio.
2. A `paths:` include matches by suffix (C111 (8)(d)). The drop is the guard. It holds only for results the engine reports, and is not a proof over every engine path.
3. `overlay scan s` is wall time on a shared machine, as round 2's engine seconds are.
4. As slice 9 Limits 4: concurrent runs still share `scan-results/<corpus>.json` and `.err`, named by the corpus root's basename.
5. The module now runs the script 15 times (T15d, T50/T92, T80, T81 ×3, T96 ×2, T96b, T96c ×4, T96d ×2), each with the empty-target parse of about 24,000 rules.

### Checks run

- Per cycle, the touched test class only, `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_feasibility_javascript.<Class>` (`tdd-slice-12.md`).
- `.venv/bin/python -m py_compile` on the script and the test module after each green step. No type checker is installed in `.venv`.
- Three reds by temporary mutation, each reverted, with `grep -c MUTATION` printing 0 after:
  - the site table marking overlay-credited sites admitted;
  - the `overlay_file` comparison removed;
  - the precision clause removed from GO.
- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_feasibility_javascript`, once at the end: `Ran 14 tests in 549.047s`, `OK`. Every test is `... ok`: T15d, T15f, T50, T92 (both), T80, T81 (both), T96 (both) and T96b (four). None was skipped.
- Not run, as instructed: `make js-test`, `make check`, `make regress`, the corpus oracle and the corpus feasibility run.
- SMTC was not used: it is UNHEALTHY in this repository. Native reads, executed tests and pinned-engine runs are the evidence.

### Rework 1 (code review SHIP with two MINORs; red-team-6 NEEDS REVISION; C120 (4), (6))

Each change went red first (`tdd-slice-12.md`). The new tests use a fake engine (`FAULT_ENGINE`): a Python wrapper that runs the pinned engine and injects one fault into the corpus scans only. Those are the scans `tools/scan.sh` passes `--taint-interfile`; the empty-target parse gets no fault. Its modes are:
- `error-map` and `error-overlay`: the report gains an error at level `error`;
- `no-results`: the overlay scans report no result;
- `refuse-one` and `refuse-all`: one or every overlay rule gets T81's unparsable `Zqx.%27%22(...)`, and the refused apis are written to a marker file the test reads.

1. **Engine errors exit 1** (red-team-6 finding 1). An error at level `error` in any corpus scan, map or overlay, stops the run in `scan()` with exit 1 and nothing on stdout. The message names the scan and the engine's message. Warnings stay counted.
   - A chunk with refused rules is rescanned without them before its errors are read, so a `Rule parse error` is still a refusal and not an exit.
   - The empty-target parse is not a scan. It is unchanged: a failure naming no parse error already exits 1 there.
   - Test: `test_JS_T96c_an_engine_error_in_a_corpus_scan_exits_1`, with subtests `error-map` and `error-overlay` on T96b's corpus.
   - Measured on round 2: `pm2 engine: … errors 0` and `verdaccio engine: … errors 0` (feasibility-2.md), so the change does not touch the inputs of the one run.
2. **An overlay with rules and no result fails the precision bar** (finding 4; deviation 4 above).
   - `test_JS_T96c_an_overlay_with_rules_and_no_result_fails_the_precision_bar` builds a corpus of a.js, b.js and E5's e.js. Its deciding sites are 11, of which the map admits 10, so the ceiling is 90.91% with and without the overlay. The fake engine removes the overlay's results, and the result is `n/a (0/0)` and `STOP`. Without the fault it would be GO.
   - `test_JS_T96c_an_overlay_with_no_rule_leaves_the_verdict_to_the_other_bars` uses T15d's corpus: `overlay rules: 0`, `n/a (0/0)`, `GO`.
3. **Every overlay rule refused is a STOP, not an exit 1** (code review MINOR 1).
   - With every rule refused, no chunk is scanned and `scan()` used to raise `the engine scanned no file`. It now raises that only when some rule was not refused.
   - Each refused rule's id is a shape defect: `test_JS_T96d_every_overlay_rule_refused_is_a_stop_not_an_exit_1`. Its `shape defect:` ids equal the marker's list, and the run prints `STOP`.
   - The map scan follows the same rule.
4. **A refused overlay rule is a shape defect** (code review MINOR 2): `test_JS_T96d_a_refused_overlay_rule_is_a_shape_defect`.
   - It runs T96's pass corpus, GO as it stands, with one overlay rule refused, which is not the rule of an id any result is credited to.
   - The ceiling and the precision keep `90.00% (9/10)` and `95.00% (19/20)`.
   - The output has `shape defects: 1`, and one `shape defect: <the marker's api>: the engine refused its feasibility-bar-pass overlay rule: Rule parse error…`, then `STOP`.
   - Phase A already counted such a rule, so the red came from a mutation.

Checks run (Rework 1):
- Per cycle, the touched test only (`tdd-slice-12.md`).
- `py_compile` on both files after each green.
- Three reds by temporary mutation, each reverted, with `grep -c MUTATION` printing 0 after:
  - every 0/0 precision failing;
  - the overlay's refused rules dropped from the defects;
  - plus the earlier three.
- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_feasibility_javascript`, once at the end: `Ran 19 tests in 961.243s`, `OK`, every test `... ok`, none skipped.

#### Red-team-6 finding 5: C117 framework sites and the map's pair admission (C120 (6))

`#framework` sites take part in map pair admission (feasibility-js.py `measure`, the pair table counts a result on any oracle site of its id). A site C117 added could therefore lift a dropped map pair, and change the map-alone line against feasibility-2.md. The three ids C117 gives sites to are `http.IncomingMessage.url`, `http.IncomingMessage.method` and `http.ServerResponse.headersSent` (slice-11.md (2b)).

Round 2's files, as kept:
- `scan-results/js-map/round2/<c>.oracle.tsv` (sha256 pm2 `3ce8903d…d313`, verdaccio `ee09c587…9948`, C111 (8)(f));
- `scan-results/js-map/feasibility/<c>.pairs.tsv`, written by the round 2 run (Oct 12 03:10–03:11, beside its `sites.tsv`; `feasibility/verdaccio.sites.tsv` has round 2's sha256 `d70c73dc…4cc8d3`).

Commands and output (`P` is the three ids at the start of a line, followed by a tab):

```text
$ P=$'^(http\\.IncomingMessage\\.url|http\\.IncomingMessage\\.method|http\\.ServerResponse\\.headersSent)\t'
$ grep -cE "$P" scan-results/js-map/round2/verdaccio.oracle.tsv
0
$ grep -cE "$P" scan-results/js-map/feasibility/verdaccio.pairs.tsv
0
$ grep -cE "$P" scan-results/js-map/feasibility/verdaccio.sites.tsv
0
$ grep -cE "$P" scan-results/js-map/verdaccio.oracle.tsv    # slice 11's post-C117 output, for contrast
30
$ grep -cE "$P" scan-results/js-map/round2/pm2.oracle.tsv
3
$ grep -cE "$P" scan-results/js-map/feasibility/pm2.pairs.tsv
2
$ grep -E "$P" scan-results/js-map/feasibility/pm2.pairs.tsv
http.IncomingMessage.url	import	3	4	75.00%	dropped
http.IncomingMessage.url	import+w	3	4	75.00%	dropped
$ grep -E "^#framework\t(http\.IncomingMessage\.url|http\.IncomingMessage\.method|http\.ServerResponse\.headersSent)\t" scan-results/js-map/round2/pm2.oracle.tsv | wc -l
       0
$ diff <(grep -vE '^#fact|fact-name-skipped' scan-results/js-map/pm2.oracle.tsv | sort) <(sort scan-results/js-map/round2/pm2.oracle.tsv)
$
```

For verdaccio, the corpus whose oracle output C117 changed (30 added sites, slice-11.md (5)):

C117 ids in round 2: sites 0, pairs 0

On both corpora, then (pm2 adds no C117 site, its post-C117 oracle without `#fact` lines equals round 2's; verdaccio's 30 C117 sites have ids with no round 2 site or pair):

C117 sites that can lift a round 2 pair: 0

**pm2 differed from C120 (6)'s first wording; C120 (6) was corrected to these facts in 2806e0f (Gate 4 re-approved 2026-10-14), and the conclusion holds there.**
- pm2 has three round 2 sites of `http.IncomingMessage.url`, none of them `#framework`: `lib/API/Serve.js:240`, `lib/API/pm2-plus/auth-strategies/WebAuth.js:121` and `lib/HttpInterface.js:28`. It also has two dropped round 2 pairs, `import` and `import+w`, each 3/4 (75.00%).
- These are round 2's own sites, not C117's. pm2's post-C117 oracle output (`scan-results/js-map/pm2.oracle.tsv`, sha256 `d1e405d6…f060`) has no line beyond round 2's apart from `#fact` and `fact-name-skipped` lines (the `diff` above is empty; slice-11.md: `pm2 added sites: 0`).
- So on neither corpus can a C117 site lift a dropped map pair. The map-alone lines rest on the same sites as round 2.

## Invariant dispositions (C86)

SMTC is UNHEALTHY, so `sf-spec-authoring` could not run. Each disposition is the existing check:

- invariant: the map-alone measurement is not changed by the overlay (C86; C113, TJS28) — existing check: tests/tools/test_feasibility_javascript.py: test_JS_T96b_the_overlay_never_moves_the_map_alone_measurement, test_JS_T96_go_on_the_bars_with_the_map_alone_under_them, test_JS_T50_ceilings_shares_and_the_verdict_on_two_small_corpora. Limit: the tests pin the behaviour on fixtures. In T96b a dropped map pair's site is credited by the overlay while the map-alone `deciding ceiling`, `admitted ceiling`, `pairs.tsv` and `sites.tsv` keep the map's values. T96 and T50 keep their map-alone literals beside the overlay's. They do not prove every code path. Phase B's witness adds the corpus check: round 3's `deciding ceiling` lines equal feasibility-2.md's byte for byte.
- invariant: every overlay point lies in its fact's file and name, drop half in feasibility (C86; C111 (7)(c), TJS26 (3)) — existing check: tests/tools/test_feasibility_javascript.py: test_JS_T96b_a_result_outside_its_overlay_file_is_dropped_and_counted, test_JS_T96b_two_results_on_one_line_with_one_site_credit_once. Limit: the tests pin the drop on one fixture, a `paths:` suffix match (`src/deep/src/x/b.js` under the `src/x/b.js` rule). The result is counted as `overlay out-of-scope: 1`, never credited, and kept out of the precision denominator (`1/2`, not `1/3`). They do not prove every code path. The rule half (scope and name) is slice 11's invariant, and feed's drop is slice 13's.

## Hash commit (C99 (4), C111 (4), C120)

Witness (1) passed at 70d4ade before this commit: `make js-test` exit 0 (real 1,498.35 s). Its two runs ended `Ran 169 tests` OK and `Ran 106 tests` OK (skipped=1), and the skipped/FAIL/ERROR grep printed 0. The ok rows included T15d, T50, T80, T81, T88, T89, T92, T96, T96b, T96c and T96d. The built-in id list below is the output of `feasibility-js.py --built-ins-only --surface coverage/javascript-api-surface.txt` at this commit: 2,053 ids, every one a surface id, identical to slice-9.md's list.

script sha256: 2d5f870293ec4bdcd23a1d313745e723e15bdcd67f26b2382eaa54ca26df3b3c

```built-in-ids
globalThis.AggregateError
globalThis.AggregateError.errors
globalThis.AggregateError.prototype
globalThis.Array
globalThis.Array.at
globalThis.Array.concat
globalThis.Array.copyWithin
globalThis.Array.entries
globalThis.Array.every
globalThis.Array.fill
globalThis.Array.filter
globalThis.Array.find
globalThis.Array.findIndex
globalThis.Array.findLast
globalThis.Array.findLastIndex
globalThis.Array.flat
globalThis.Array.flatMap
globalThis.Array.forEach
globalThis.Array.from
globalThis.Array.fromAsync
globalThis.Array.includes
globalThis.Array.indexOf
globalThis.Array.isArray
globalThis.Array.join
globalThis.Array.keys
globalThis.Array.lastIndexOf
globalThis.Array.length
globalThis.Array.map
globalThis.Array.of
globalThis.Array.pop
globalThis.Array.prototype
globalThis.Array.push
globalThis.Array.reduce
globalThis.Array.reduceRight
globalThis.Array.reverse
globalThis.Array.shift
globalThis.Array.slice
globalThis.Array.some
globalThis.Array.sort
globalThis.Array.splice
globalThis.Array.toLocaleString
globalThis.Array.toReversed
globalThis.Array.toSorted
globalThis.Array.toSpliced
globalThis.Array.toString
globalThis.Array.unshift
globalThis.Array.values
globalThis.Array.with
globalThis.ArrayBuffer
globalThis.ArrayBuffer.byteLength
globalThis.ArrayBuffer.detached
globalThis.ArrayBuffer.isView
globalThis.ArrayBuffer.maxByteLength
globalThis.ArrayBuffer.prototype
globalThis.ArrayBuffer.resizable
globalThis.ArrayBuffer.resize
globalThis.ArrayBuffer.slice
globalThis.ArrayBuffer.transfer
globalThis.ArrayBuffer.transferToFixedLength
globalThis.ArrayBufferTypes
globalThis.ArrayBufferTypes.ArrayBuffer
globalThis.ArrayBufferTypes.SharedArrayBuffer
globalThis.ArrayBufferView
globalThis.ArrayBufferView.buffer
globalThis.ArrayBufferView.byteLength
globalThis.ArrayBufferView.byteOffset
globalThis.ArrayIterator
globalThis.ArrayLike
globalThis.ArrayLike.length
globalThis.AsyncDisposable
globalThis.AsyncDisposableStack
globalThis.AsyncDisposableStack.adopt
globalThis.AsyncDisposableStack.defer
globalThis.AsyncDisposableStack.disposeAsync
globalThis.AsyncDisposableStack.disposed
globalThis.AsyncDisposableStack.move
globalThis.AsyncDisposableStack.prototype
globalThis.AsyncDisposableStack.use
globalThis.AsyncGenerator
globalThis.AsyncGenerator.next
globalThis.AsyncGenerator.return
globalThis.AsyncGenerator.throw
globalThis.AsyncGeneratorFunction
globalThis.AsyncGeneratorFunction.length
globalThis.AsyncGeneratorFunction.name
globalThis.AsyncGeneratorFunction.prototype
globalThis.AsyncGeneratorFunctionConstructor
globalThis.AsyncGeneratorFunctionConstructor.length
globalThis.AsyncGeneratorFunctionConstructor.name
globalThis.AsyncGeneratorFunctionConstructor.prototype
globalThis.AsyncIterable
globalThis.AsyncIterableIterator
globalThis.AsyncIterator
globalThis.AsyncIterator.next
globalThis.AsyncIterator.return
globalThis.AsyncIterator.throw
globalThis.AsyncIteratorObject
globalThis.AsyncIteratorObject.next
globalThis.AsyncIteratorObject.return
globalThis.AsyncIteratorObject.throw
globalThis.Atomics
globalThis.Atomics.add
globalThis.Atomics.and
globalThis.Atomics.compareExchange
globalThis.Atomics.exchange
globalThis.Atomics.isLockFree
globalThis.Atomics.load
globalThis.Atomics.notify
globalThis.Atomics.or
globalThis.Atomics.pause
globalThis.Atomics.store
globalThis.Atomics.sub
globalThis.Atomics.wait
globalThis.Atomics.waitAsync
globalThis.Atomics.xor
globalThis.BigInt
globalThis.BigInt.asIntN
globalThis.BigInt.asUintN
globalThis.BigInt.prototype
globalThis.BigInt.toLocaleString
globalThis.BigInt.toString
globalThis.BigInt.valueOf
globalThis.BigInt64Array
globalThis.BigInt64Array.BYTES_PER_ELEMENT
globalThis.BigInt64Array.at
globalThis.BigInt64Array.buffer
globalThis.BigInt64Array.byteLength
globalThis.BigInt64Array.byteOffset
globalThis.BigInt64Array.copyWithin
globalThis.BigInt64Array.entries
globalThis.BigInt64Array.every
globalThis.BigInt64Array.fill
globalThis.BigInt64Array.filter
globalThis.BigInt64Array.find
globalThis.BigInt64Array.findIndex
globalThis.BigInt64Array.findLast
globalThis.BigInt64Array.findLastIndex
globalThis.BigInt64Array.forEach
globalThis.BigInt64Array.from
globalThis.BigInt64Array.includes
globalThis.BigInt64Array.indexOf
globalThis.BigInt64Array.join
globalThis.BigInt64Array.keys
globalThis.BigInt64Array.lastIndexOf
globalThis.BigInt64Array.length
globalThis.BigInt64Array.map
globalThis.BigInt64Array.of
globalThis.BigInt64Array.prototype
globalThis.BigInt64Array.reduce
globalThis.BigInt64Array.reduceRight
globalThis.BigInt64Array.reverse
globalThis.BigInt64Array.set
globalThis.BigInt64Array.slice
globalThis.BigInt64Array.some
globalThis.BigInt64Array.sort
globalThis.BigInt64Array.subarray
globalThis.BigInt64Array.toLocaleString
globalThis.BigInt64Array.toReversed
globalThis.BigInt64Array.toSorted
globalThis.BigInt64Array.toString
globalThis.BigInt64Array.valueOf
globalThis.BigInt64Array.values
globalThis.BigInt64Array.with
globalThis.BigIntToLocaleStringOptions
globalThis.BigIntToLocaleStringOptions.compactDisplay
globalThis.BigIntToLocaleStringOptions.currency
globalThis.BigIntToLocaleStringOptions.currencyDisplay
globalThis.BigIntToLocaleStringOptions.localeMatcher
globalThis.BigIntToLocaleStringOptions.maximumFractionDigits
globalThis.BigIntToLocaleStringOptions.maximumSignificantDigits
globalThis.BigIntToLocaleStringOptions.minimumFractionDigits
globalThis.BigIntToLocaleStringOptions.minimumIntegerDigits
globalThis.BigIntToLocaleStringOptions.minimumSignificantDigits
globalThis.BigIntToLocaleStringOptions.notation
globalThis.BigIntToLocaleStringOptions.numberingSystem
globalThis.BigIntToLocaleStringOptions.style
globalThis.BigIntToLocaleStringOptions.unit
globalThis.BigIntToLocaleStringOptions.unitDisplay
globalThis.BigIntToLocaleStringOptions.useGrouping
globalThis.BigUint64Array
globalThis.BigUint64Array.BYTES_PER_ELEMENT
globalThis.BigUint64Array.at
globalThis.BigUint64Array.buffer
globalThis.BigUint64Array.byteLength
globalThis.BigUint64Array.byteOffset
globalThis.BigUint64Array.copyWithin
globalThis.BigUint64Array.entries
globalThis.BigUint64Array.every
globalThis.BigUint64Array.fill
globalThis.BigUint64Array.filter
globalThis.BigUint64Array.find
globalThis.BigUint64Array.findIndex
globalThis.BigUint64Array.findLast
globalThis.BigUint64Array.findLastIndex
globalThis.BigUint64Array.forEach
globalThis.BigUint64Array.from
globalThis.BigUint64Array.includes
globalThis.BigUint64Array.indexOf
globalThis.BigUint64Array.join
globalThis.BigUint64Array.keys
globalThis.BigUint64Array.lastIndexOf
globalThis.BigUint64Array.length
globalThis.BigUint64Array.map
globalThis.BigUint64Array.of
globalThis.BigUint64Array.prototype
globalThis.BigUint64Array.reduce
globalThis.BigUint64Array.reduceRight
globalThis.BigUint64Array.reverse
globalThis.BigUint64Array.set
globalThis.BigUint64Array.slice
globalThis.BigUint64Array.some
globalThis.BigUint64Array.sort
globalThis.BigUint64Array.subarray
globalThis.BigUint64Array.toLocaleString
globalThis.BigUint64Array.toReversed
globalThis.BigUint64Array.toSorted
globalThis.BigUint64Array.toString
globalThis.BigUint64Array.valueOf
globalThis.BigUint64Array.values
globalThis.BigUint64Array.with
globalThis.Boolean
globalThis.Boolean.prototype
globalThis.Boolean.valueOf
globalThis.Buffer.BYTES_PER_ELEMENT
globalThis.Buffer.at
globalThis.Buffer.buffer
globalThis.Buffer.byteOffset
globalThis.Buffer.copyWithin
globalThis.Buffer.entries
globalThis.Buffer.every
globalThis.Buffer.filter
globalThis.Buffer.find
globalThis.Buffer.findIndex
globalThis.Buffer.findLast
globalThis.Buffer.findLastIndex
globalThis.Buffer.forEach
globalThis.Buffer.join
globalThis.Buffer.keys
globalThis.Buffer.length
globalThis.Buffer.map
globalThis.Buffer.reduce
globalThis.Buffer.reduceRight
globalThis.Buffer.set
globalThis.Buffer.setFromBase64
globalThis.Buffer.setFromHex
globalThis.Buffer.some
globalThis.Buffer.sort
globalThis.Buffer.toBase64
globalThis.Buffer.toHex
globalThis.Buffer.toLocaleString
globalThis.Buffer.toReversed
globalThis.Buffer.toSorted
globalThis.Buffer.valueOf
globalThis.Buffer.values
globalThis.Buffer.with
globalThis.CallableFunction
globalThis.CallableFunction.apply
globalThis.CallableFunction.bind
globalThis.CallableFunction.call
globalThis.ClassAccessorDecoratorContext
globalThis.ClassAccessorDecoratorContext.access
globalThis.ClassAccessorDecoratorContext.access.get
globalThis.ClassAccessorDecoratorContext.access.has
globalThis.ClassAccessorDecoratorContext.access.set
globalThis.ClassAccessorDecoratorContext.addInitializer
globalThis.ClassAccessorDecoratorContext.kind
globalThis.ClassAccessorDecoratorContext.metadata
globalThis.ClassAccessorDecoratorContext.name
globalThis.ClassAccessorDecoratorContext.private
globalThis.ClassAccessorDecoratorContext.static
globalThis.ClassAccessorDecoratorResult
globalThis.ClassAccessorDecoratorResult.get
globalThis.ClassAccessorDecoratorResult.init
globalThis.ClassAccessorDecoratorResult.set
globalThis.ClassAccessorDecoratorTarget
globalThis.ClassAccessorDecoratorTarget.get
globalThis.ClassAccessorDecoratorTarget.set
globalThis.ClassDecoratorContext
globalThis.ClassDecoratorContext.addInitializer
globalThis.ClassDecoratorContext.kind
globalThis.ClassDecoratorContext.metadata
globalThis.ClassDecoratorContext.name
globalThis.ClassFieldDecoratorContext
globalThis.ClassFieldDecoratorContext.access
globalThis.ClassFieldDecoratorContext.access.get
globalThis.ClassFieldDecoratorContext.access.has
globalThis.ClassFieldDecoratorContext.access.set
globalThis.ClassFieldDecoratorContext.addInitializer
globalThis.ClassFieldDecoratorContext.kind
globalThis.ClassFieldDecoratorContext.metadata
globalThis.ClassFieldDecoratorContext.name
globalThis.ClassFieldDecoratorContext.private
globalThis.ClassFieldDecoratorContext.static
globalThis.ClassGetterDecoratorContext
globalThis.ClassGetterDecoratorContext.access
globalThis.ClassGetterDecoratorContext.access.get
globalThis.ClassGetterDecoratorContext.access.has
globalThis.ClassGetterDecoratorContext.addInitializer
globalThis.ClassGetterDecoratorContext.kind
globalThis.ClassGetterDecoratorContext.metadata
globalThis.ClassGetterDecoratorContext.name
globalThis.ClassGetterDecoratorContext.private
globalThis.ClassGetterDecoratorContext.static
globalThis.ClassMethodDecoratorContext
globalThis.ClassMethodDecoratorContext.access
globalThis.ClassMethodDecoratorContext.access.get
globalThis.ClassMethodDecoratorContext.access.has
globalThis.ClassMethodDecoratorContext.addInitializer
globalThis.ClassMethodDecoratorContext.kind
globalThis.ClassMethodDecoratorContext.metadata
globalThis.ClassMethodDecoratorContext.name
globalThis.ClassMethodDecoratorContext.private
globalThis.ClassMethodDecoratorContext.static
globalThis.ClassSetterDecoratorContext
globalThis.ClassSetterDecoratorContext.access
globalThis.ClassSetterDecoratorContext.access.has
globalThis.ClassSetterDecoratorContext.access.set
globalThis.ClassSetterDecoratorContext.addInitializer
globalThis.ClassSetterDecoratorContext.kind
globalThis.ClassSetterDecoratorContext.metadata
globalThis.ClassSetterDecoratorContext.name
globalThis.ClassSetterDecoratorContext.private
globalThis.ClassSetterDecoratorContext.static
globalThis.ConcatArray
globalThis.ConcatArray.join
globalThis.ConcatArray.length
globalThis.ConcatArray.slice
globalThis.DOMException.cause
globalThis.DOMException.stack
globalThis.DataView
globalThis.DataView.buffer
globalThis.DataView.byteLength
globalThis.DataView.byteOffset
globalThis.DataView.getBigInt64
globalThis.DataView.getBigUint64
globalThis.DataView.getFloat16
globalThis.DataView.getFloat32
globalThis.DataView.getFloat64
globalThis.DataView.getInt16
globalThis.DataView.getInt32
globalThis.DataView.getInt8
globalThis.DataView.getUint16
globalThis.DataView.getUint32
globalThis.DataView.getUint8
globalThis.DataView.prototype
globalThis.DataView.setBigInt64
globalThis.DataView.setBigUint64
globalThis.DataView.setFloat16
globalThis.DataView.setFloat32
globalThis.DataView.setFloat64
globalThis.DataView.setInt16
globalThis.DataView.setInt32
globalThis.DataView.setInt8
globalThis.DataView.setUint16
globalThis.DataView.setUint32
globalThis.DataView.setUint8
globalThis.Date
globalThis.Date.UTC
globalThis.Date.getDate
globalThis.Date.getDay
globalThis.Date.getFullYear
globalThis.Date.getHours
globalThis.Date.getMilliseconds
globalThis.Date.getMinutes
globalThis.Date.getMonth
globalThis.Date.getSeconds
globalThis.Date.getTime
globalThis.Date.getTimezoneOffset
globalThis.Date.getUTCDate
globalThis.Date.getUTCDay
globalThis.Date.getUTCFullYear
globalThis.Date.getUTCHours
globalThis.Date.getUTCMilliseconds
globalThis.Date.getUTCMinutes
globalThis.Date.getUTCMonth
globalThis.Date.getUTCSeconds
globalThis.Date.now
globalThis.Date.parse
globalThis.Date.prototype
globalThis.Date.setDate
globalThis.Date.setFullYear
globalThis.Date.setHours
globalThis.Date.setMilliseconds
globalThis.Date.setMinutes
globalThis.Date.setMonth
globalThis.Date.setSeconds
globalThis.Date.setTime
globalThis.Date.setUTCDate
globalThis.Date.setUTCFullYear
globalThis.Date.setUTCHours
globalThis.Date.setUTCMilliseconds
globalThis.Date.setUTCMinutes
globalThis.Date.setUTCMonth
globalThis.Date.setUTCSeconds
globalThis.Date.toDateString
globalThis.Date.toISOString
globalThis.Date.toJSON
globalThis.Date.toLocaleDateString
globalThis.Date.toLocaleString
globalThis.Date.toLocaleTimeString
globalThis.Date.toString
globalThis.Date.toTemporalInstant
globalThis.Date.toTimeString
globalThis.Date.toUTCString
globalThis.Date.valueOf
globalThis.Disposable
globalThis.DisposableStack
globalThis.DisposableStack.adopt
globalThis.DisposableStack.defer
globalThis.DisposableStack.dispose
globalThis.DisposableStack.disposed
globalThis.DisposableStack.move
globalThis.DisposableStack.prototype
globalThis.DisposableStack.use
globalThis.Error
globalThis.Error.cause
globalThis.Error.isError
globalThis.Error.message
globalThis.Error.name
globalThis.Error.prototype
globalThis.Error.stack
globalThis.ErrorOptions
globalThis.ErrorOptions.cause
globalThis.EvalError
globalThis.EvalError.prototype
globalThis.FinalizationRegistry
globalThis.FinalizationRegistry.prototype
globalThis.FinalizationRegistry.register
globalThis.FinalizationRegistry.unregister
globalThis.Float16Array
globalThis.Float16Array.BYTES_PER_ELEMENT
globalThis.Float16Array.at
globalThis.Float16Array.buffer
globalThis.Float16Array.byteLength
globalThis.Float16Array.byteOffset
globalThis.Float16Array.copyWithin
globalThis.Float16Array.entries
globalThis.Float16Array.every
globalThis.Float16Array.fill
globalThis.Float16Array.filter
globalThis.Float16Array.find
globalThis.Float16Array.findIndex
globalThis.Float16Array.findLast
globalThis.Float16Array.findLastIndex
globalThis.Float16Array.forEach
globalThis.Float16Array.from
globalThis.Float16Array.includes
globalThis.Float16Array.indexOf
globalThis.Float16Array.join
globalThis.Float16Array.keys
globalThis.Float16Array.lastIndexOf
globalThis.Float16Array.length
globalThis.Float16Array.map
globalThis.Float16Array.of
globalThis.Float16Array.prototype
globalThis.Float16Array.reduce
globalThis.Float16Array.reduceRight
globalThis.Float16Array.reverse
globalThis.Float16Array.set
globalThis.Float16Array.slice
globalThis.Float16Array.some
globalThis.Float16Array.sort
globalThis.Float16Array.subarray
globalThis.Float16Array.toLocaleString
globalThis.Float16Array.toReversed
globalThis.Float16Array.toSorted
globalThis.Float16Array.toString
globalThis.Float16Array.valueOf
globalThis.Float16Array.values
globalThis.Float16Array.with
globalThis.Float32Array
globalThis.Float32Array.BYTES_PER_ELEMENT
globalThis.Float32Array.at
globalThis.Float32Array.buffer
globalThis.Float32Array.byteLength
globalThis.Float32Array.byteOffset
globalThis.Float32Array.copyWithin
globalThis.Float32Array.entries
globalThis.Float32Array.every
globalThis.Float32Array.fill
globalThis.Float32Array.filter
globalThis.Float32Array.find
globalThis.Float32Array.findIndex
globalThis.Float32Array.findLast
globalThis.Float32Array.findLastIndex
globalThis.Float32Array.forEach
globalThis.Float32Array.from
globalThis.Float32Array.includes
globalThis.Float32Array.indexOf
globalThis.Float32Array.join
globalThis.Float32Array.keys
globalThis.Float32Array.lastIndexOf
globalThis.Float32Array.length
globalThis.Float32Array.map
globalThis.Float32Array.of
globalThis.Float32Array.prototype
globalThis.Float32Array.reduce
globalThis.Float32Array.reduceRight
globalThis.Float32Array.reverse
globalThis.Float32Array.set
globalThis.Float32Array.slice
globalThis.Float32Array.some
globalThis.Float32Array.sort
globalThis.Float32Array.subarray
globalThis.Float32Array.toLocaleString
globalThis.Float32Array.toReversed
globalThis.Float32Array.toSorted
globalThis.Float32Array.toString
globalThis.Float32Array.valueOf
globalThis.Float32Array.values
globalThis.Float32Array.with
globalThis.Float64Array
globalThis.Float64Array.BYTES_PER_ELEMENT
globalThis.Float64Array.at
globalThis.Float64Array.buffer
globalThis.Float64Array.byteLength
globalThis.Float64Array.byteOffset
globalThis.Float64Array.copyWithin
globalThis.Float64Array.entries
globalThis.Float64Array.every
globalThis.Float64Array.fill
globalThis.Float64Array.filter
globalThis.Float64Array.find
globalThis.Float64Array.findIndex
globalThis.Float64Array.findLast
globalThis.Float64Array.findLastIndex
globalThis.Float64Array.forEach
globalThis.Float64Array.from
globalThis.Float64Array.includes
globalThis.Float64Array.indexOf
globalThis.Float64Array.join
globalThis.Float64Array.keys
globalThis.Float64Array.lastIndexOf
globalThis.Float64Array.length
globalThis.Float64Array.map
globalThis.Float64Array.of
globalThis.Float64Array.prototype
globalThis.Float64Array.reduce
globalThis.Float64Array.reduceRight
globalThis.Float64Array.reverse
globalThis.Float64Array.set
globalThis.Float64Array.slice
globalThis.Float64Array.some
globalThis.Float64Array.sort
globalThis.Float64Array.subarray
globalThis.Float64Array.toLocaleString
globalThis.Float64Array.toReversed
globalThis.Float64Array.toSorted
globalThis.Float64Array.toString
globalThis.Float64Array.valueOf
globalThis.Float64Array.values
globalThis.Float64Array.with
globalThis.Function
globalThis.Function.apply
globalThis.Function.arguments
globalThis.Function.bind
globalThis.Function.call
globalThis.Function.caller
globalThis.Function.length
globalThis.Function.name
globalThis.Function.prototype
globalThis.Function.toString
globalThis.Generator
globalThis.Generator.next
globalThis.Generator.return
globalThis.Generator.throw
globalThis.GeneratorFunction
globalThis.GeneratorFunction.length
globalThis.GeneratorFunction.name
globalThis.GeneratorFunction.prototype
globalThis.GeneratorFunctionConstructor
globalThis.GeneratorFunctionConstructor.length
globalThis.GeneratorFunctionConstructor.name
globalThis.GeneratorFunctionConstructor.prototype
globalThis.IArguments
globalThis.IArguments.callee
globalThis.IArguments.length
globalThis.ImportAssertions
globalThis.ImportAttributes
globalThis.ImportCallOptions
globalThis.ImportCallOptions.assert
globalThis.ImportCallOptions.with
globalThis.Infinity
globalThis.Int16Array
globalThis.Int16Array.BYTES_PER_ELEMENT
globalThis.Int16Array.at
globalThis.Int16Array.buffer
globalThis.Int16Array.byteLength
globalThis.Int16Array.byteOffset
globalThis.Int16Array.copyWithin
globalThis.Int16Array.entries
globalThis.Int16Array.every
globalThis.Int16Array.fill
globalThis.Int16Array.filter
globalThis.Int16Array.find
globalThis.Int16Array.findIndex
globalThis.Int16Array.findLast
globalThis.Int16Array.findLastIndex
globalThis.Int16Array.forEach
globalThis.Int16Array.from
globalThis.Int16Array.includes
globalThis.Int16Array.indexOf
globalThis.Int16Array.join
globalThis.Int16Array.keys
globalThis.Int16Array.lastIndexOf
globalThis.Int16Array.length
globalThis.Int16Array.map
globalThis.Int16Array.of
globalThis.Int16Array.prototype
globalThis.Int16Array.reduce
globalThis.Int16Array.reduceRight
globalThis.Int16Array.reverse
globalThis.Int16Array.set
globalThis.Int16Array.slice
globalThis.Int16Array.some
globalThis.Int16Array.sort
globalThis.Int16Array.subarray
globalThis.Int16Array.toLocaleString
globalThis.Int16Array.toReversed
globalThis.Int16Array.toSorted
globalThis.Int16Array.toString
globalThis.Int16Array.valueOf
globalThis.Int16Array.values
globalThis.Int16Array.with
globalThis.Int32Array
globalThis.Int32Array.BYTES_PER_ELEMENT
globalThis.Int32Array.at
globalThis.Int32Array.buffer
globalThis.Int32Array.byteLength
globalThis.Int32Array.byteOffset
globalThis.Int32Array.copyWithin
globalThis.Int32Array.entries
globalThis.Int32Array.every
globalThis.Int32Array.fill
globalThis.Int32Array.filter
globalThis.Int32Array.find
globalThis.Int32Array.findIndex
globalThis.Int32Array.findLast
globalThis.Int32Array.findLastIndex
globalThis.Int32Array.forEach
globalThis.Int32Array.from
globalThis.Int32Array.includes
globalThis.Int32Array.indexOf
globalThis.Int32Array.join
globalThis.Int32Array.keys
globalThis.Int32Array.lastIndexOf
globalThis.Int32Array.length
globalThis.Int32Array.map
globalThis.Int32Array.of
globalThis.Int32Array.prototype
globalThis.Int32Array.reduce
globalThis.Int32Array.reduceRight
globalThis.Int32Array.reverse
globalThis.Int32Array.set
globalThis.Int32Array.slice
globalThis.Int32Array.some
globalThis.Int32Array.sort
globalThis.Int32Array.subarray
globalThis.Int32Array.toLocaleString
globalThis.Int32Array.toReversed
globalThis.Int32Array.toSorted
globalThis.Int32Array.toString
globalThis.Int32Array.valueOf
globalThis.Int32Array.values
globalThis.Int32Array.with
globalThis.Int8Array
globalThis.Int8Array.BYTES_PER_ELEMENT
globalThis.Int8Array.at
globalThis.Int8Array.buffer
globalThis.Int8Array.byteLength
globalThis.Int8Array.byteOffset
globalThis.Int8Array.copyWithin
globalThis.Int8Array.entries
globalThis.Int8Array.every
globalThis.Int8Array.fill
globalThis.Int8Array.filter
globalThis.Int8Array.find
globalThis.Int8Array.findIndex
globalThis.Int8Array.findLast
globalThis.Int8Array.findLastIndex
globalThis.Int8Array.forEach
globalThis.Int8Array.from
globalThis.Int8Array.includes
globalThis.Int8Array.indexOf
globalThis.Int8Array.join
globalThis.Int8Array.keys
globalThis.Int8Array.lastIndexOf
globalThis.Int8Array.length
globalThis.Int8Array.map
globalThis.Int8Array.of
globalThis.Int8Array.prototype
globalThis.Int8Array.reduce
globalThis.Int8Array.reduceRight
globalThis.Int8Array.reverse
globalThis.Int8Array.set
globalThis.Int8Array.slice
globalThis.Int8Array.some
globalThis.Int8Array.sort
globalThis.Int8Array.subarray
globalThis.Int8Array.toLocaleString
globalThis.Int8Array.toReversed
globalThis.Int8Array.toSorted
globalThis.Int8Array.toString
globalThis.Int8Array.valueOf
globalThis.Int8Array.values
globalThis.Int8Array.with
globalThis.Intl.Collator
globalThis.Intl.Collator.compare
globalThis.Intl.Collator.resolvedOptions
globalThis.Intl.Collator.supportedLocalesOf
globalThis.Intl.CollatorOptions
globalThis.Intl.CollatorOptions.caseFirst
globalThis.Intl.CollatorOptions.collation
globalThis.Intl.CollatorOptions.ignorePunctuation
globalThis.Intl.CollatorOptions.localeMatcher
globalThis.Intl.CollatorOptions.numeric
globalThis.Intl.CollatorOptions.sensitivity
globalThis.Intl.CollatorOptions.usage
globalThis.Intl.DateTimeFormat
globalThis.Intl.DateTimeFormat.format
globalThis.Intl.DateTimeFormat.formatRange
globalThis.Intl.DateTimeFormat.formatRangeToParts
globalThis.Intl.DateTimeFormat.formatToParts
globalThis.Intl.DateTimeFormat.prototype
globalThis.Intl.DateTimeFormat.resolvedOptions
globalThis.Intl.DateTimeFormat.supportedLocalesOf
globalThis.Intl.DateTimeFormatOptions
globalThis.Intl.DateTimeFormatOptions.calendar
globalThis.Intl.DateTimeFormatOptions.dateStyle
globalThis.Intl.DateTimeFormatOptions.day
globalThis.Intl.DateTimeFormatOptions.dayPeriod
globalThis.Intl.DateTimeFormatOptions.era
globalThis.Intl.DateTimeFormatOptions.formatMatcher
globalThis.Intl.DateTimeFormatOptions.fractionalSecondDigits
globalThis.Intl.DateTimeFormatOptions.hour
globalThis.Intl.DateTimeFormatOptions.hour12
globalThis.Intl.DateTimeFormatOptions.hourCycle
globalThis.Intl.DateTimeFormatOptions.localeMatcher
globalThis.Intl.DateTimeFormatOptions.minute
globalThis.Intl.DateTimeFormatOptions.month
globalThis.Intl.DateTimeFormatOptions.numberingSystem
globalThis.Intl.DateTimeFormatOptions.second
globalThis.Intl.DateTimeFormatOptions.timeStyle
globalThis.Intl.DateTimeFormatOptions.timeZone
globalThis.Intl.DateTimeFormatOptions.timeZoneName
globalThis.Intl.DateTimeFormatOptions.weekday
globalThis.Intl.DateTimeFormatOptions.year
globalThis.Intl.DateTimeFormatPart
globalThis.Intl.DateTimeFormatPart.type
globalThis.Intl.DateTimeFormatPart.value
globalThis.Intl.DateTimeFormatPartTypesRegistry
globalThis.Intl.DateTimeFormatPartTypesRegistry.day
globalThis.Intl.DateTimeFormatPartTypesRegistry.dayPeriod
globalThis.Intl.DateTimeFormatPartTypesRegistry.era
globalThis.Intl.DateTimeFormatPartTypesRegistry.fractionalSecond
globalThis.Intl.DateTimeFormatPartTypesRegistry.hour
globalThis.Intl.DateTimeFormatPartTypesRegistry.literal
globalThis.Intl.DateTimeFormatPartTypesRegistry.minute
globalThis.Intl.DateTimeFormatPartTypesRegistry.month
globalThis.Intl.DateTimeFormatPartTypesRegistry.second
globalThis.Intl.DateTimeFormatPartTypesRegistry.timeZoneName
globalThis.Intl.DateTimeFormatPartTypesRegistry.unknown
globalThis.Intl.DateTimeFormatPartTypesRegistry.weekday
globalThis.Intl.DateTimeFormatPartTypesRegistry.year
globalThis.Intl.DateTimeRangeFormatPart
globalThis.Intl.DateTimeRangeFormatPart.source
globalThis.Intl.DisplayNames
globalThis.Intl.DisplayNames.of
globalThis.Intl.DisplayNames.prototype
globalThis.Intl.DisplayNames.resolvedOptions
globalThis.Intl.DisplayNames.supportedLocalesOf
globalThis.Intl.DisplayNamesOptions
globalThis.Intl.DisplayNamesOptions.fallback
globalThis.Intl.DisplayNamesOptions.languageDisplay
globalThis.Intl.DisplayNamesOptions.localeMatcher
globalThis.Intl.DisplayNamesOptions.style
globalThis.Intl.DisplayNamesOptions.type
globalThis.Intl.DurationFormat
globalThis.Intl.DurationFormat.format
globalThis.Intl.DurationFormat.formatToParts
globalThis.Intl.DurationFormat.prototype
globalThis.Intl.DurationFormat.resolvedOptions
globalThis.Intl.DurationFormat.supportedLocalesOf
globalThis.Intl.DurationFormatOptions
globalThis.Intl.DurationFormatOptions.days
globalThis.Intl.DurationFormatOptions.daysDisplay
globalThis.Intl.DurationFormatOptions.fractionalDigits
globalThis.Intl.DurationFormatOptions.hours
globalThis.Intl.DurationFormatOptions.hoursDisplay
globalThis.Intl.DurationFormatOptions.localeMatcher
globalThis.Intl.DurationFormatOptions.microseconds
globalThis.Intl.DurationFormatOptions.microsecondsDisplay
globalThis.Intl.DurationFormatOptions.milliseconds
globalThis.Intl.DurationFormatOptions.millisecondsDisplay
globalThis.Intl.DurationFormatOptions.minutes
globalThis.Intl.DurationFormatOptions.minutesDisplay
globalThis.Intl.DurationFormatOptions.months
globalThis.Intl.DurationFormatOptions.monthsDisplay
globalThis.Intl.DurationFormatOptions.nanoseconds
globalThis.Intl.DurationFormatOptions.nanosecondsDisplay
globalThis.Intl.DurationFormatOptions.numberingSystem
globalThis.Intl.DurationFormatOptions.seconds
globalThis.Intl.DurationFormatOptions.secondsDisplay
globalThis.Intl.DurationFormatOptions.style
globalThis.Intl.DurationFormatOptions.weeks
globalThis.Intl.DurationFormatOptions.weeksDisplay
globalThis.Intl.DurationFormatOptions.years
globalThis.Intl.DurationFormatOptions.yearsDisplay
globalThis.Intl.ListFormat
globalThis.Intl.ListFormat.format
globalThis.Intl.ListFormat.formatToParts
globalThis.Intl.ListFormat.prototype
globalThis.Intl.ListFormat.resolvedOptions
globalThis.Intl.ListFormat.supportedLocalesOf
globalThis.Intl.ListFormatOptions
globalThis.Intl.ListFormatOptions.localeMatcher
globalThis.Intl.ListFormatOptions.style
globalThis.Intl.ListFormatOptions.type
globalThis.Intl.Locale
globalThis.Intl.Locale.baseName
globalThis.Intl.Locale.getCalendars
globalThis.Intl.Locale.getCollations
globalThis.Intl.Locale.getHourCycles
globalThis.Intl.Locale.getNumberingSystems
globalThis.Intl.Locale.getTextInfo
globalThis.Intl.Locale.getTimeZones
globalThis.Intl.Locale.getWeekInfo
globalThis.Intl.Locale.language
globalThis.Intl.Locale.maximize
globalThis.Intl.Locale.minimize
globalThis.Intl.Locale.toString
globalThis.Intl.LocaleOptions
globalThis.Intl.LocaleOptions.baseName
globalThis.Intl.LocaleOptions.calendar
globalThis.Intl.LocaleOptions.caseFirst
globalThis.Intl.LocaleOptions.collation
globalThis.Intl.LocaleOptions.hourCycle
globalThis.Intl.LocaleOptions.language
globalThis.Intl.LocaleOptions.numberingSystem
globalThis.Intl.LocaleOptions.numeric
globalThis.Intl.LocaleOptions.region
globalThis.Intl.LocaleOptions.script
globalThis.Intl.NumberFormat
globalThis.Intl.NumberFormat.format
globalThis.Intl.NumberFormat.formatRange
globalThis.Intl.NumberFormat.formatRangeToParts
globalThis.Intl.NumberFormat.formatToParts
globalThis.Intl.NumberFormat.prototype
globalThis.Intl.NumberFormat.resolvedOptions
globalThis.Intl.NumberFormat.supportedLocalesOf
globalThis.Intl.NumberFormatOptions
globalThis.Intl.NumberFormatOptions.compactDisplay
globalThis.Intl.NumberFormatOptions.currency
globalThis.Intl.NumberFormatOptions.currencyDisplay
globalThis.Intl.NumberFormatOptions.currencySign
globalThis.Intl.NumberFormatOptions.localeMatcher
globalThis.Intl.NumberFormatOptions.maximumFractionDigits
globalThis.Intl.NumberFormatOptions.maximumSignificantDigits
globalThis.Intl.NumberFormatOptions.minimumFractionDigits
globalThis.Intl.NumberFormatOptions.minimumIntegerDigits
globalThis.Intl.NumberFormatOptions.minimumSignificantDigits
globalThis.Intl.NumberFormatOptions.notation
globalThis.Intl.NumberFormatOptions.numberingSystem
globalThis.Intl.NumberFormatOptions.roundingIncrement
globalThis.Intl.NumberFormatOptions.roundingMode
globalThis.Intl.NumberFormatOptions.roundingPriority
globalThis.Intl.NumberFormatOptions.signDisplay
globalThis.Intl.NumberFormatOptions.style
globalThis.Intl.NumberFormatOptions.trailingZeroDisplay
globalThis.Intl.NumberFormatOptions.unit
globalThis.Intl.NumberFormatOptions.unitDisplay
globalThis.Intl.NumberFormatOptions.useGrouping
globalThis.Intl.NumberFormatOptionsCurrencyDisplayRegistry
globalThis.Intl.NumberFormatOptionsCurrencyDisplayRegistry.code
globalThis.Intl.NumberFormatOptionsCurrencyDisplayRegistry.name
globalThis.Intl.NumberFormatOptionsCurrencyDisplayRegistry.narrowSymbol
globalThis.Intl.NumberFormatOptionsCurrencyDisplayRegistry.symbol
globalThis.Intl.NumberFormatOptionsSignDisplayRegistry
globalThis.Intl.NumberFormatOptionsSignDisplayRegistry.always
globalThis.Intl.NumberFormatOptionsSignDisplayRegistry.auto
globalThis.Intl.NumberFormatOptionsSignDisplayRegistry.exceptZero
globalThis.Intl.NumberFormatOptionsSignDisplayRegistry.negative
globalThis.Intl.NumberFormatOptionsSignDisplayRegistry.never
globalThis.Intl.NumberFormatOptionsStyleRegistry
globalThis.Intl.NumberFormatOptionsStyleRegistry.currency
globalThis.Intl.NumberFormatOptionsStyleRegistry.decimal
globalThis.Intl.NumberFormatOptionsStyleRegistry.percent
globalThis.Intl.NumberFormatOptionsStyleRegistry.unit
globalThis.Intl.NumberFormatOptionsUseGroupingRegistry
globalThis.Intl.NumberFormatOptionsUseGroupingRegistry.always
globalThis.Intl.NumberFormatOptionsUseGroupingRegistry.auto
globalThis.Intl.NumberFormatOptionsUseGroupingRegistry.min2
globalThis.Intl.NumberFormatPart
globalThis.Intl.NumberFormatPart.type
globalThis.Intl.NumberFormatPart.value
globalThis.Intl.NumberFormatPartTypeRegistry
globalThis.Intl.NumberFormatPartTypeRegistry.compact
globalThis.Intl.NumberFormatPartTypeRegistry.currency
globalThis.Intl.NumberFormatPartTypeRegistry.decimal
globalThis.Intl.NumberFormatPartTypeRegistry.exponentInteger
globalThis.Intl.NumberFormatPartTypeRegistry.exponentMinusSign
globalThis.Intl.NumberFormatPartTypeRegistry.exponentSeparator
globalThis.Intl.NumberFormatPartTypeRegistry.fraction
globalThis.Intl.NumberFormatPartTypeRegistry.group
globalThis.Intl.NumberFormatPartTypeRegistry.infinity
globalThis.Intl.NumberFormatPartTypeRegistry.integer
globalThis.Intl.NumberFormatPartTypeRegistry.literal
globalThis.Intl.NumberFormatPartTypeRegistry.minusSign
globalThis.Intl.NumberFormatPartTypeRegistry.nan
globalThis.Intl.NumberFormatPartTypeRegistry.percent
globalThis.Intl.NumberFormatPartTypeRegistry.percentSign
globalThis.Intl.NumberFormatPartTypeRegistry.plusSign
globalThis.Intl.NumberFormatPartTypeRegistry.unit
globalThis.Intl.NumberFormatPartTypeRegistry.unknown
globalThis.Intl.NumberFormatRangePartTypeRegistry
globalThis.Intl.NumberFormatRangePartTypeRegistry.approximatelySign
globalThis.Intl.NumberRangeFormatPart
globalThis.Intl.NumberRangeFormatPart.source
globalThis.Intl.NumberRangeFormatPart.type
globalThis.Intl.NumberRangeFormatPart.value
globalThis.Intl.PluralRules
globalThis.Intl.PluralRules.resolvedOptions
globalThis.Intl.PluralRules.select
globalThis.Intl.PluralRules.supportedLocalesOf
globalThis.Intl.PluralRulesOptions
globalThis.Intl.PluralRulesOptions.localeMatcher
globalThis.Intl.PluralRulesOptions.maximumFractionDigits
globalThis.Intl.PluralRulesOptions.maximumSignificantDigits
globalThis.Intl.PluralRulesOptions.minimumFractionDigits
globalThis.Intl.PluralRulesOptions.minimumIntegerDigits
globalThis.Intl.PluralRulesOptions.minimumSignificantDigits
globalThis.Intl.PluralRulesOptions.type
globalThis.Intl.RelativeTimeFormat
globalThis.Intl.RelativeTimeFormat.format
globalThis.Intl.RelativeTimeFormat.formatToParts
globalThis.Intl.RelativeTimeFormat.resolvedOptions
globalThis.Intl.RelativeTimeFormat.supportedLocalesOf
globalThis.Intl.RelativeTimeFormatOptions
globalThis.Intl.RelativeTimeFormatOptions.localeMatcher
globalThis.Intl.RelativeTimeFormatOptions.numeric
globalThis.Intl.RelativeTimeFormatOptions.style
globalThis.Intl.ResolvedCollatorOptions
globalThis.Intl.ResolvedCollatorOptions.caseFirst
globalThis.Intl.ResolvedCollatorOptions.collation
globalThis.Intl.ResolvedCollatorOptions.ignorePunctuation
globalThis.Intl.ResolvedCollatorOptions.locale
globalThis.Intl.ResolvedCollatorOptions.numeric
globalThis.Intl.ResolvedCollatorOptions.sensitivity
globalThis.Intl.ResolvedCollatorOptions.usage
globalThis.Intl.ResolvedDateTimeFormatOptions
globalThis.Intl.ResolvedDateTimeFormatOptions.calendar
globalThis.Intl.ResolvedDateTimeFormatOptions.dateStyle
globalThis.Intl.ResolvedDateTimeFormatOptions.day
globalThis.Intl.ResolvedDateTimeFormatOptions.dayPeriod
globalThis.Intl.ResolvedDateTimeFormatOptions.era
globalThis.Intl.ResolvedDateTimeFormatOptions.formatMatcher
globalThis.Intl.ResolvedDateTimeFormatOptions.fractionalSecondDigits
globalThis.Intl.ResolvedDateTimeFormatOptions.hour
globalThis.Intl.ResolvedDateTimeFormatOptions.hour12
globalThis.Intl.ResolvedDateTimeFormatOptions.hourCycle
globalThis.Intl.ResolvedDateTimeFormatOptions.locale
globalThis.Intl.ResolvedDateTimeFormatOptions.minute
globalThis.Intl.ResolvedDateTimeFormatOptions.month
globalThis.Intl.ResolvedDateTimeFormatOptions.numberingSystem
globalThis.Intl.ResolvedDateTimeFormatOptions.second
globalThis.Intl.ResolvedDateTimeFormatOptions.timeStyle
globalThis.Intl.ResolvedDateTimeFormatOptions.timeZone
globalThis.Intl.ResolvedDateTimeFormatOptions.timeZoneName
globalThis.Intl.ResolvedDateTimeFormatOptions.weekday
globalThis.Intl.ResolvedDateTimeFormatOptions.year
globalThis.Intl.ResolvedDisplayNamesOptions
globalThis.Intl.ResolvedDisplayNamesOptions.fallback
globalThis.Intl.ResolvedDisplayNamesOptions.languageDisplay
globalThis.Intl.ResolvedDisplayNamesOptions.locale
globalThis.Intl.ResolvedDisplayNamesOptions.style
globalThis.Intl.ResolvedDisplayNamesOptions.type
globalThis.Intl.ResolvedDurationFormatOptions
globalThis.Intl.ResolvedDurationFormatOptions.days
globalThis.Intl.ResolvedDurationFormatOptions.daysDisplay
globalThis.Intl.ResolvedDurationFormatOptions.fractionalDigits
globalThis.Intl.ResolvedDurationFormatOptions.hours
globalThis.Intl.ResolvedDurationFormatOptions.hoursDisplay
globalThis.Intl.ResolvedDurationFormatOptions.locale
globalThis.Intl.ResolvedDurationFormatOptions.microseconds
globalThis.Intl.ResolvedDurationFormatOptions.microsecondsDisplay
globalThis.Intl.ResolvedDurationFormatOptions.milliseconds
globalThis.Intl.ResolvedDurationFormatOptions.millisecondsDisplay
globalThis.Intl.ResolvedDurationFormatOptions.minutes
globalThis.Intl.ResolvedDurationFormatOptions.minutesDisplay
globalThis.Intl.ResolvedDurationFormatOptions.months
globalThis.Intl.ResolvedDurationFormatOptions.monthsDisplay
globalThis.Intl.ResolvedDurationFormatOptions.nanoseconds
globalThis.Intl.ResolvedDurationFormatOptions.nanosecondsDisplay
globalThis.Intl.ResolvedDurationFormatOptions.numberingSystem
globalThis.Intl.ResolvedDurationFormatOptions.seconds
globalThis.Intl.ResolvedDurationFormatOptions.secondsDisplay
globalThis.Intl.ResolvedDurationFormatOptions.style
globalThis.Intl.ResolvedDurationFormatOptions.weeks
globalThis.Intl.ResolvedDurationFormatOptions.weeksDisplay
globalThis.Intl.ResolvedDurationFormatOptions.years
globalThis.Intl.ResolvedDurationFormatOptions.yearsDisplay
globalThis.Intl.ResolvedListFormatOptions
globalThis.Intl.ResolvedListFormatOptions.locale
globalThis.Intl.ResolvedListFormatOptions.style
globalThis.Intl.ResolvedListFormatOptions.type
globalThis.Intl.ResolvedNumberFormatOptions
globalThis.Intl.ResolvedNumberFormatOptions.compactDisplay
globalThis.Intl.ResolvedNumberFormatOptions.currency
globalThis.Intl.ResolvedNumberFormatOptions.currencyDisplay
globalThis.Intl.ResolvedNumberFormatOptions.currencySign
globalThis.Intl.ResolvedNumberFormatOptions.locale
globalThis.Intl.ResolvedNumberFormatOptions.maximumFractionDigits
globalThis.Intl.ResolvedNumberFormatOptions.maximumSignificantDigits
globalThis.Intl.ResolvedNumberFormatOptions.minimumFractionDigits
globalThis.Intl.ResolvedNumberFormatOptions.minimumIntegerDigits
globalThis.Intl.ResolvedNumberFormatOptions.minimumSignificantDigits
globalThis.Intl.ResolvedNumberFormatOptions.notation
globalThis.Intl.ResolvedNumberFormatOptions.numberingSystem
globalThis.Intl.ResolvedNumberFormatOptions.roundingIncrement
globalThis.Intl.ResolvedNumberFormatOptions.roundingMode
globalThis.Intl.ResolvedNumberFormatOptions.roundingPriority
globalThis.Intl.ResolvedNumberFormatOptions.signDisplay
globalThis.Intl.ResolvedNumberFormatOptions.style
globalThis.Intl.ResolvedNumberFormatOptions.trailingZeroDisplay
globalThis.Intl.ResolvedNumberFormatOptions.unit
globalThis.Intl.ResolvedNumberFormatOptions.unitDisplay
globalThis.Intl.ResolvedNumberFormatOptions.useGrouping
globalThis.Intl.ResolvedPluralRulesOptions
globalThis.Intl.ResolvedPluralRulesOptions.locale
globalThis.Intl.ResolvedPluralRulesOptions.maximumFractionDigits
globalThis.Intl.ResolvedPluralRulesOptions.maximumSignificantDigits
globalThis.Intl.ResolvedPluralRulesOptions.minimumFractionDigits
globalThis.Intl.ResolvedPluralRulesOptions.minimumIntegerDigits
globalThis.Intl.ResolvedPluralRulesOptions.minimumSignificantDigits
globalThis.Intl.ResolvedPluralRulesOptions.pluralCategories
globalThis.Intl.ResolvedPluralRulesOptions.type
globalThis.Intl.ResolvedRelativeTimeFormatOptions
globalThis.Intl.ResolvedRelativeTimeFormatOptions.locale
globalThis.Intl.ResolvedRelativeTimeFormatOptions.numberingSystem
globalThis.Intl.ResolvedRelativeTimeFormatOptions.numeric
globalThis.Intl.ResolvedRelativeTimeFormatOptions.style
globalThis.Intl.ResolvedSegmenterOptions
globalThis.Intl.ResolvedSegmenterOptions.granularity
globalThis.Intl.ResolvedSegmenterOptions.locale
globalThis.Intl.SegmentData
globalThis.Intl.SegmentData.index
globalThis.Intl.SegmentData.input
globalThis.Intl.SegmentData.isWordLike
globalThis.Intl.SegmentData.segment
globalThis.Intl.SegmentIterator
globalThis.Intl.Segmenter
globalThis.Intl.Segmenter.prototype
globalThis.Intl.Segmenter.resolvedOptions
globalThis.Intl.Segmenter.segment
globalThis.Intl.Segmenter.supportedLocalesOf
globalThis.Intl.SegmenterOptions
globalThis.Intl.SegmenterOptions.granularity
globalThis.Intl.SegmenterOptions.localeMatcher
globalThis.Intl.Segments
globalThis.Intl.Segments.containing
globalThis.Intl.TextInfo
globalThis.Intl.TextInfo.direction
globalThis.Intl.WeekInfo
globalThis.Intl.WeekInfo.firstDay
globalThis.Intl.WeekInfo.weekend
globalThis.Intl.getCanonicalLocales
globalThis.Intl.supportedValuesOf
globalThis.Iterable
globalThis.IterableIterator
globalThis.Iterator
globalThis.Iterator.from
globalThis.Iterator.next
globalThis.Iterator.return
globalThis.Iterator.throw
globalThis.IteratorObject
globalThis.IteratorObject.drop
globalThis.IteratorObject.every
globalThis.IteratorObject.filter
globalThis.IteratorObject.find
globalThis.IteratorObject.flatMap
globalThis.IteratorObject.forEach
globalThis.IteratorObject.map
globalThis.IteratorObject.next
globalThis.IteratorObject.reduce
globalThis.IteratorObject.return
globalThis.IteratorObject.some
globalThis.IteratorObject.take
globalThis.IteratorObject.throw
globalThis.IteratorObject.toArray
globalThis.IteratorReturnResult
globalThis.IteratorReturnResult.done
globalThis.IteratorReturnResult.value
globalThis.IteratorYieldResult
globalThis.IteratorYieldResult.done
globalThis.IteratorYieldResult.value
globalThis.JSON
globalThis.JSON.parse
globalThis.JSON.stringify
globalThis.Map
globalThis.Map.clear
globalThis.Map.delete
globalThis.Map.entries
globalThis.Map.forEach
globalThis.Map.get
globalThis.Map.getOrInsert
globalThis.Map.getOrInsertComputed
globalThis.Map.groupBy
globalThis.Map.has
globalThis.Map.keys
globalThis.Map.prototype
globalThis.Map.set
globalThis.Map.size
globalThis.Map.values
globalThis.MapIterator
globalThis.Math
globalThis.Math.E
globalThis.Math.LN10
globalThis.Math.LN2
globalThis.Math.LOG10E
globalThis.Math.LOG2E
globalThis.Math.PI
globalThis.Math.SQRT1_2
globalThis.Math.SQRT2
globalThis.Math.abs
globalThis.Math.acos
globalThis.Math.acosh
globalThis.Math.asin
globalThis.Math.asinh
globalThis.Math.atan
globalThis.Math.atan2
globalThis.Math.atanh
globalThis.Math.cbrt
globalThis.Math.ceil
globalThis.Math.clz32
globalThis.Math.cos
globalThis.Math.cosh
globalThis.Math.exp
globalThis.Math.expm1
globalThis.Math.f16round
globalThis.Math.floor
globalThis.Math.fround
globalThis.Math.hypot
globalThis.Math.imul
globalThis.Math.log
globalThis.Math.log10
globalThis.Math.log1p
globalThis.Math.log2
globalThis.Math.max
globalThis.Math.min
globalThis.Math.pow
globalThis.Math.random
globalThis.Math.round
globalThis.Math.sign
globalThis.Math.sin
globalThis.Math.sinh
globalThis.Math.sqrt
globalThis.Math.tan
globalThis.Math.tanh
globalThis.Math.trunc
globalThis.NaN
globalThis.NewableFunction
globalThis.NewableFunction.apply
globalThis.NewableFunction.bind
globalThis.NewableFunction.call
globalThis.NodeJS.AsyncIterator.next
globalThis.NodeJS.AsyncIterator.return
globalThis.NodeJS.AsyncIterator.throw
globalThis.NodeJS.ErrnoException.cause
globalThis.NodeJS.ErrnoException.message
globalThis.NodeJS.ErrnoException.name
globalThis.NodeJS.ErrnoException.stack
globalThis.NodeJS.Iterator.drop
globalThis.NodeJS.Iterator.every
globalThis.NodeJS.Iterator.filter
globalThis.NodeJS.Iterator.find
globalThis.NodeJS.Iterator.flatMap
globalThis.NodeJS.Iterator.forEach
globalThis.NodeJS.Iterator.map
globalThis.NodeJS.Iterator.next
globalThis.NodeJS.Iterator.reduce
globalThis.NodeJS.Iterator.return
globalThis.NodeJS.Iterator.some
globalThis.NodeJS.Iterator.take
globalThis.NodeJS.Iterator.throw
globalThis.NodeJS.Iterator.toArray
globalThis.Number
globalThis.Number.EPSILON
globalThis.Number.MAX_SAFE_INTEGER
globalThis.Number.MAX_VALUE
globalThis.Number.MIN_SAFE_INTEGER
globalThis.Number.MIN_VALUE
globalThis.Number.NEGATIVE_INFINITY
globalThis.Number.NaN
globalThis.Number.POSITIVE_INFINITY
globalThis.Number.isFinite
globalThis.Number.isInteger
globalThis.Number.isNaN
globalThis.Number.isSafeInteger
globalThis.Number.parseFloat
globalThis.Number.parseInt
globalThis.Number.prototype
globalThis.Number.toExponential
globalThis.Number.toFixed
globalThis.Number.toLocaleString
globalThis.Number.toPrecision
globalThis.Number.toString
globalThis.Number.valueOf
globalThis.Object
globalThis.Object.assign
globalThis.Object.constructor
globalThis.Object.create
globalThis.Object.defineProperties
globalThis.Object.defineProperty
globalThis.Object.entries
globalThis.Object.freeze
globalThis.Object.fromEntries
globalThis.Object.getOwnPropertyDescriptor
globalThis.Object.getOwnPropertyDescriptors
globalThis.Object.getOwnPropertyNames
globalThis.Object.getOwnPropertySymbols
globalThis.Object.getPrototypeOf
globalThis.Object.groupBy
globalThis.Object.hasOwn
globalThis.Object.hasOwnProperty
globalThis.Object.is
globalThis.Object.isExtensible
globalThis.Object.isFrozen
globalThis.Object.isPrototypeOf
globalThis.Object.isSealed
globalThis.Object.keys
globalThis.Object.preventExtensions
globalThis.Object.propertyIsEnumerable
globalThis.Object.prototype
globalThis.Object.seal
globalThis.Object.setPrototypeOf
globalThis.Object.toLocaleString
globalThis.Object.toString
globalThis.Object.valueOf
globalThis.Object.values
globalThis.Promise
globalThis.Promise.all
globalThis.Promise.allSettled
globalThis.Promise.any
globalThis.Promise.catch
globalThis.Promise.finally
globalThis.Promise.prototype
globalThis.Promise.race
globalThis.Promise.reject
globalThis.Promise.resolve
globalThis.Promise.then
globalThis.Promise.try
globalThis.Promise.withResolvers
globalThis.PromiseFulfilledResult
globalThis.PromiseFulfilledResult.status
globalThis.PromiseFulfilledResult.value
globalThis.PromiseLike
globalThis.PromiseLike.then
globalThis.PromiseRejectedResult
globalThis.PromiseRejectedResult.reason
globalThis.PromiseRejectedResult.status
globalThis.PromiseWithResolvers
globalThis.PromiseWithResolvers.promise
globalThis.PromiseWithResolvers.reject
globalThis.PromiseWithResolvers.resolve
globalThis.PropertyDescriptor
globalThis.PropertyDescriptor.configurable
globalThis.PropertyDescriptor.enumerable
globalThis.PropertyDescriptor.get
globalThis.PropertyDescriptor.set
globalThis.PropertyDescriptor.value
globalThis.PropertyDescriptor.writable
globalThis.PropertyDescriptorMap
globalThis.Proxy
globalThis.Proxy.revocable
globalThis.ProxyHandler
globalThis.ProxyHandler.apply
globalThis.ProxyHandler.construct
globalThis.ProxyHandler.defineProperty
globalThis.ProxyHandler.deleteProperty
globalThis.ProxyHandler.get
globalThis.ProxyHandler.getOwnPropertyDescriptor
globalThis.ProxyHandler.getPrototypeOf
globalThis.ProxyHandler.has
globalThis.ProxyHandler.isExtensible
globalThis.ProxyHandler.ownKeys
globalThis.ProxyHandler.preventExtensions
globalThis.ProxyHandler.set
globalThis.ProxyHandler.setPrototypeOf
globalThis.QuotaExceededError.cause
globalThis.QuotaExceededError.stack
globalThis.RangeError
globalThis.RangeError.prototype
globalThis.ReadonlyArray
globalThis.ReadonlyArray.at
globalThis.ReadonlyArray.concat
globalThis.ReadonlyArray.entries
globalThis.ReadonlyArray.every
globalThis.ReadonlyArray.filter
globalThis.ReadonlyArray.find
globalThis.ReadonlyArray.findIndex
globalThis.ReadonlyArray.findLast
globalThis.ReadonlyArray.findLastIndex
globalThis.ReadonlyArray.flat
globalThis.ReadonlyArray.flatMap
globalThis.ReadonlyArray.forEach
globalThis.ReadonlyArray.includes
globalThis.ReadonlyArray.indexOf
globalThis.ReadonlyArray.join
globalThis.ReadonlyArray.keys
globalThis.ReadonlyArray.lastIndexOf
globalThis.ReadonlyArray.length
globalThis.ReadonlyArray.map
globalThis.ReadonlyArray.reduce
globalThis.ReadonlyArray.reduceRight
globalThis.ReadonlyArray.slice
globalThis.ReadonlyArray.some
globalThis.ReadonlyArray.toLocaleString
globalThis.ReadonlyArray.toReversed
globalThis.ReadonlyArray.toSorted
globalThis.ReadonlyArray.toSpliced
globalThis.ReadonlyArray.toString
globalThis.ReadonlyArray.values
globalThis.ReadonlyArray.with
globalThis.ReadonlyMap
globalThis.ReadonlyMap.entries
globalThis.ReadonlyMap.forEach
globalThis.ReadonlyMap.get
globalThis.ReadonlyMap.has
globalThis.ReadonlyMap.keys
globalThis.ReadonlyMap.size
globalThis.ReadonlyMap.values
globalThis.ReadonlySet
globalThis.ReadonlySet.difference
globalThis.ReadonlySet.entries
globalThis.ReadonlySet.forEach
globalThis.ReadonlySet.has
globalThis.ReadonlySet.intersection
globalThis.ReadonlySet.isDisjointFrom
globalThis.ReadonlySet.isSubsetOf
globalThis.ReadonlySet.isSupersetOf
globalThis.ReadonlySet.keys
globalThis.ReadonlySet.size
globalThis.ReadonlySet.symmetricDifference
globalThis.ReadonlySet.union
globalThis.ReadonlySet.values
globalThis.ReadonlySetLike
globalThis.ReadonlySetLike.has
globalThis.ReadonlySetLike.keys
globalThis.ReadonlySetLike.size
globalThis.ReferenceError
globalThis.ReferenceError.prototype
globalThis.Reflect.apply
globalThis.Reflect.construct
globalThis.Reflect.defineProperty
globalThis.Reflect.deleteProperty
globalThis.Reflect.get
globalThis.Reflect.getOwnPropertyDescriptor
globalThis.Reflect.getPrototypeOf
globalThis.Reflect.has
globalThis.Reflect.isExtensible
globalThis.Reflect.ownKeys
globalThis.Reflect.preventExtensions
globalThis.Reflect.set
globalThis.Reflect.setPrototypeOf
globalThis.RegExp
globalThis.RegExp.$%26
globalThis.RegExp.$%27
globalThis.RegExp.$%2B
globalThis.RegExp.$%60
globalThis.RegExp.$1
globalThis.RegExp.$2
globalThis.RegExp.$3
globalThis.RegExp.$4
globalThis.RegExp.$5
globalThis.RegExp.$6
globalThis.RegExp.$7
globalThis.RegExp.$8
globalThis.RegExp.$9
globalThis.RegExp.$_
globalThis.RegExp.compile
globalThis.RegExp.dotAll
globalThis.RegExp.escape
globalThis.RegExp.exec
globalThis.RegExp.flags
globalThis.RegExp.global
globalThis.RegExp.hasIndices
globalThis.RegExp.ignoreCase
globalThis.RegExp.input
globalThis.RegExp.lastIndex
globalThis.RegExp.lastMatch
globalThis.RegExp.lastParen
globalThis.RegExp.leftContext
globalThis.RegExp.multiline
globalThis.RegExp.prototype
globalThis.RegExp.rightContext
globalThis.RegExp.source
globalThis.RegExp.sticky
globalThis.RegExp.test
globalThis.RegExp.unicode
globalThis.RegExp.unicodeSets
globalThis.RegExpExecArray
globalThis.RegExpExecArray.0
globalThis.RegExpExecArray.groups
globalThis.RegExpExecArray.index
globalThis.RegExpExecArray.indices
globalThis.RegExpExecArray.input
globalThis.RegExpIndicesArray
globalThis.RegExpIndicesArray.groups
globalThis.RegExpMatchArray
globalThis.RegExpMatchArray.0
globalThis.RegExpMatchArray.groups
globalThis.RegExpMatchArray.index
globalThis.RegExpMatchArray.indices
globalThis.RegExpMatchArray.input
globalThis.RegExpStringIterator
globalThis.Set
globalThis.Set.add
globalThis.Set.clear
globalThis.Set.delete
globalThis.Set.difference
globalThis.Set.entries
globalThis.Set.forEach
globalThis.Set.has
globalThis.Set.intersection
globalThis.Set.isDisjointFrom
globalThis.Set.isSubsetOf
globalThis.Set.isSupersetOf
globalThis.Set.keys
globalThis.Set.prototype
globalThis.Set.size
globalThis.Set.symmetricDifference
globalThis.Set.union
globalThis.Set.values
globalThis.SetIterator
globalThis.SharedArrayBuffer
globalThis.SharedArrayBuffer.byteLength
globalThis.SharedArrayBuffer.grow
globalThis.SharedArrayBuffer.growable
globalThis.SharedArrayBuffer.maxByteLength
globalThis.SharedArrayBuffer.prototype
globalThis.SharedArrayBuffer.slice
globalThis.String
globalThis.String.anchor
globalThis.String.at
globalThis.String.big
globalThis.String.blink
globalThis.String.bold
globalThis.String.charAt
globalThis.String.charCodeAt
globalThis.String.codePointAt
globalThis.String.concat
globalThis.String.endsWith
globalThis.String.fixed
globalThis.String.fontcolor
globalThis.String.fontsize
globalThis.String.fromCharCode
globalThis.String.fromCodePoint
globalThis.String.includes
globalThis.String.indexOf
globalThis.String.isWellFormed
globalThis.String.italics
globalThis.String.lastIndexOf
globalThis.String.length
globalThis.String.link
globalThis.String.localeCompare
globalThis.String.match
globalThis.String.matchAll
globalThis.String.normalize
globalThis.String.padEnd
globalThis.String.padStart
globalThis.String.prototype
globalThis.String.raw
globalThis.String.repeat
globalThis.String.replace
globalThis.String.replaceAll
globalThis.String.search
globalThis.String.slice
globalThis.String.small
globalThis.String.split
globalThis.String.startsWith
globalThis.String.strike
globalThis.String.sub
globalThis.String.substr
globalThis.String.substring
globalThis.String.sup
globalThis.String.toLocaleLowerCase
globalThis.String.toLocaleUpperCase
globalThis.String.toLowerCase
globalThis.String.toString
globalThis.String.toUpperCase
globalThis.String.toWellFormed
globalThis.String.trim
globalThis.String.trimEnd
globalThis.String.trimLeft
globalThis.String.trimRight
globalThis.String.trimStart
globalThis.String.valueOf
globalThis.StringIterator
globalThis.SuppressedError
globalThis.SuppressedError.error
globalThis.SuppressedError.prototype
globalThis.SuppressedError.suppressed
globalThis.Symbol
globalThis.Symbol.asyncDispose
globalThis.Symbol.asyncIterator
globalThis.Symbol.description
globalThis.Symbol.dispose
globalThis.Symbol.for
globalThis.Symbol.hasInstance
globalThis.Symbol.isConcatSpreadable
globalThis.Symbol.iterator
globalThis.Symbol.keyFor
globalThis.Symbol.match
globalThis.Symbol.matchAll
globalThis.Symbol.metadata
globalThis.Symbol.prototype
globalThis.Symbol.replace
globalThis.Symbol.search
globalThis.Symbol.species
globalThis.Symbol.split
globalThis.Symbol.toPrimitive
globalThis.Symbol.toString
globalThis.Symbol.toStringTag
globalThis.Symbol.unscopables
globalThis.Symbol.valueOf
globalThis.SyntaxError
globalThis.SyntaxError.prototype
globalThis.TemplateStringsArray
globalThis.TemplateStringsArray.raw
globalThis.Temporal.DateLikeObject
globalThis.Temporal.DateLikeObject.calendar
globalThis.Temporal.DateLikeObject.day
globalThis.Temporal.DateLikeObject.era
globalThis.Temporal.DateLikeObject.eraYear
globalThis.Temporal.DateLikeObject.month
globalThis.Temporal.DateLikeObject.monthCode
globalThis.Temporal.DateLikeObject.year
globalThis.Temporal.DateTimeLikeObject
globalThis.Temporal.DisambiguationOptions
globalThis.Temporal.DisambiguationOptions.disambiguation
globalThis.Temporal.Duration
globalThis.Temporal.Duration.abs
globalThis.Temporal.Duration.add
globalThis.Temporal.Duration.blank
globalThis.Temporal.Duration.compare
globalThis.Temporal.Duration.days
globalThis.Temporal.Duration.from
globalThis.Temporal.Duration.hours
globalThis.Temporal.Duration.microseconds
globalThis.Temporal.Duration.milliseconds
globalThis.Temporal.Duration.minutes
globalThis.Temporal.Duration.months
globalThis.Temporal.Duration.nanoseconds
globalThis.Temporal.Duration.negated
globalThis.Temporal.Duration.prototype
globalThis.Temporal.Duration.round
globalThis.Temporal.Duration.seconds
globalThis.Temporal.Duration.sign
globalThis.Temporal.Duration.subtract
globalThis.Temporal.Duration.toJSON
globalThis.Temporal.Duration.toLocaleString
globalThis.Temporal.Duration.toString
globalThis.Temporal.Duration.total
globalThis.Temporal.Duration.valueOf
globalThis.Temporal.Duration.weeks
globalThis.Temporal.Duration.with
globalThis.Temporal.Duration.years
globalThis.Temporal.DurationLikeObject
globalThis.Temporal.DurationLikeObject.days
globalThis.Temporal.DurationLikeObject.hours
globalThis.Temporal.DurationLikeObject.microseconds
globalThis.Temporal.DurationLikeObject.milliseconds
globalThis.Temporal.DurationLikeObject.minutes
globalThis.Temporal.DurationLikeObject.months
globalThis.Temporal.DurationLikeObject.nanoseconds
globalThis.Temporal.DurationLikeObject.seconds
globalThis.Temporal.DurationLikeObject.weeks
globalThis.Temporal.DurationLikeObject.years
globalThis.Temporal.DurationRelativeToOptions
globalThis.Temporal.DurationRelativeToOptions.relativeTo
globalThis.Temporal.DurationRoundingOptions
globalThis.Temporal.DurationToStringOptions
globalThis.Temporal.DurationTotalOptions
globalThis.Temporal.DurationTotalOptions.unit
globalThis.Temporal.Instant
globalThis.Temporal.Instant.add
globalThis.Temporal.Instant.compare
globalThis.Temporal.Instant.epochMilliseconds
globalThis.Temporal.Instant.epochNanoseconds
globalThis.Temporal.Instant.equals
globalThis.Temporal.Instant.from
globalThis.Temporal.Instant.fromEpochMilliseconds
globalThis.Temporal.Instant.fromEpochNanoseconds
globalThis.Temporal.Instant.prototype
globalThis.Temporal.Instant.round
globalThis.Temporal.Instant.since
globalThis.Temporal.Instant.subtract
globalThis.Temporal.Instant.toJSON
globalThis.Temporal.Instant.toLocaleString
globalThis.Temporal.Instant.toString
globalThis.Temporal.Instant.toZonedDateTimeISO
globalThis.Temporal.Instant.until
globalThis.Temporal.Instant.valueOf
globalThis.Temporal.InstantToStringOptions
globalThis.Temporal.InstantToStringOptions.timeZone
globalThis.Temporal.Now.instant
globalThis.Temporal.Now.plainDateISO
globalThis.Temporal.Now.plainDateTimeISO
globalThis.Temporal.Now.plainTimeISO
globalThis.Temporal.Now.timeZoneId
globalThis.Temporal.Now.zonedDateTimeISO
globalThis.Temporal.OverflowOptions
globalThis.Temporal.OverflowOptions.overflow
globalThis.Temporal.PlainDate
globalThis.Temporal.PlainDate.add
globalThis.Temporal.PlainDate.calendarId
globalThis.Temporal.PlainDate.compare
globalThis.Temporal.PlainDate.day
globalThis.Temporal.PlainDate.dayOfWeek
globalThis.Temporal.PlainDate.dayOfYear
globalThis.Temporal.PlainDate.daysInMonth
globalThis.Temporal.PlainDate.daysInWeek
globalThis.Temporal.PlainDate.daysInYear
globalThis.Temporal.PlainDate.equals
globalThis.Temporal.PlainDate.era
globalThis.Temporal.PlainDate.eraYear
globalThis.Temporal.PlainDate.from
globalThis.Temporal.PlainDate.inLeapYear
globalThis.Temporal.PlainDate.month
globalThis.Temporal.PlainDate.monthCode
globalThis.Temporal.PlainDate.monthsInYear
globalThis.Temporal.PlainDate.prototype
globalThis.Temporal.PlainDate.since
globalThis.Temporal.PlainDate.subtract
globalThis.Temporal.PlainDate.toJSON
globalThis.Temporal.PlainDate.toLocaleString
globalThis.Temporal.PlainDate.toPlainDateTime
globalThis.Temporal.PlainDate.toPlainMonthDay
globalThis.Temporal.PlainDate.toPlainYearMonth
globalThis.Temporal.PlainDate.toString
globalThis.Temporal.PlainDate.toZonedDateTime
globalThis.Temporal.PlainDate.until
globalThis.Temporal.PlainDate.valueOf
globalThis.Temporal.PlainDate.weekOfYear
globalThis.Temporal.PlainDate.with
globalThis.Temporal.PlainDate.withCalendar
globalThis.Temporal.PlainDate.year
globalThis.Temporal.PlainDate.yearOfWeek
globalThis.Temporal.PlainDateTime
globalThis.Temporal.PlainDateTime.add
globalThis.Temporal.PlainDateTime.calendarId
globalThis.Temporal.PlainDateTime.compare
globalThis.Temporal.PlainDateTime.day
globalThis.Temporal.PlainDateTime.dayOfWeek
globalThis.Temporal.PlainDateTime.dayOfYear
globalThis.Temporal.PlainDateTime.daysInMonth
globalThis.Temporal.PlainDateTime.daysInWeek
globalThis.Temporal.PlainDateTime.daysInYear
globalThis.Temporal.PlainDateTime.equals
globalThis.Temporal.PlainDateTime.era
globalThis.Temporal.PlainDateTime.eraYear
globalThis.Temporal.PlainDateTime.from
globalThis.Temporal.PlainDateTime.hour
globalThis.Temporal.PlainDateTime.inLeapYear
globalThis.Temporal.PlainDateTime.microsecond
globalThis.Temporal.PlainDateTime.millisecond
globalThis.Temporal.PlainDateTime.minute
globalThis.Temporal.PlainDateTime.month
globalThis.Temporal.PlainDateTime.monthCode
globalThis.Temporal.PlainDateTime.monthsInYear
globalThis.Temporal.PlainDateTime.nanosecond
globalThis.Temporal.PlainDateTime.prototype
globalThis.Temporal.PlainDateTime.round
globalThis.Temporal.PlainDateTime.second
globalThis.Temporal.PlainDateTime.since
globalThis.Temporal.PlainDateTime.subtract
globalThis.Temporal.PlainDateTime.toJSON
globalThis.Temporal.PlainDateTime.toLocaleString
globalThis.Temporal.PlainDateTime.toPlainDate
globalThis.Temporal.PlainDateTime.toPlainTime
globalThis.Temporal.PlainDateTime.toString
globalThis.Temporal.PlainDateTime.toZonedDateTime
globalThis.Temporal.PlainDateTime.until
globalThis.Temporal.PlainDateTime.valueOf
globalThis.Temporal.PlainDateTime.weekOfYear
globalThis.Temporal.PlainDateTime.with
globalThis.Temporal.PlainDateTime.withCalendar
globalThis.Temporal.PlainDateTime.withPlainTime
globalThis.Temporal.PlainDateTime.year
globalThis.Temporal.PlainDateTime.yearOfWeek
globalThis.Temporal.PlainDateTimeToStringOptions
globalThis.Temporal.PlainDateToStringOptions
globalThis.Temporal.PlainDateToStringOptions.calendarName
globalThis.Temporal.PlainDateToZonedDateTimeOptions
globalThis.Temporal.PlainDateToZonedDateTimeOptions.plainTime
globalThis.Temporal.PlainDateToZonedDateTimeOptions.timeZone
globalThis.Temporal.PlainMonthDay
globalThis.Temporal.PlainMonthDay.calendarId
globalThis.Temporal.PlainMonthDay.day
globalThis.Temporal.PlainMonthDay.equals
globalThis.Temporal.PlainMonthDay.from
globalThis.Temporal.PlainMonthDay.monthCode
globalThis.Temporal.PlainMonthDay.prototype
globalThis.Temporal.PlainMonthDay.toJSON
globalThis.Temporal.PlainMonthDay.toLocaleString
globalThis.Temporal.PlainMonthDay.toPlainDate
globalThis.Temporal.PlainMonthDay.toString
globalThis.Temporal.PlainMonthDay.valueOf
globalThis.Temporal.PlainMonthDay.with
globalThis.Temporal.PlainMonthDayToPlainDateOptions
globalThis.Temporal.PlainMonthDayToPlainDateOptions.era
globalThis.Temporal.PlainMonthDayToPlainDateOptions.eraYear
globalThis.Temporal.PlainMonthDayToPlainDateOptions.year
globalThis.Temporal.PlainTime
globalThis.Temporal.PlainTime.add
globalThis.Temporal.PlainTime.compare
globalThis.Temporal.PlainTime.equals
globalThis.Temporal.PlainTime.from
globalThis.Temporal.PlainTime.hour
globalThis.Temporal.PlainTime.microsecond
globalThis.Temporal.PlainTime.millisecond
globalThis.Temporal.PlainTime.minute
globalThis.Temporal.PlainTime.nanosecond
globalThis.Temporal.PlainTime.prototype
globalThis.Temporal.PlainTime.round
globalThis.Temporal.PlainTime.second
globalThis.Temporal.PlainTime.since
globalThis.Temporal.PlainTime.subtract
globalThis.Temporal.PlainTime.toJSON
globalThis.Temporal.PlainTime.toLocaleString
globalThis.Temporal.PlainTime.toString
globalThis.Temporal.PlainTime.until
globalThis.Temporal.PlainTime.valueOf
globalThis.Temporal.PlainTime.with
globalThis.Temporal.PlainTimeToStringOptions
globalThis.Temporal.PlainYearMonth
globalThis.Temporal.PlainYearMonth.add
globalThis.Temporal.PlainYearMonth.calendarId
globalThis.Temporal.PlainYearMonth.compare
globalThis.Temporal.PlainYearMonth.daysInMonth
globalThis.Temporal.PlainYearMonth.daysInYear
globalThis.Temporal.PlainYearMonth.equals
globalThis.Temporal.PlainYearMonth.era
globalThis.Temporal.PlainYearMonth.eraYear
globalThis.Temporal.PlainYearMonth.from
globalThis.Temporal.PlainYearMonth.inLeapYear
globalThis.Temporal.PlainYearMonth.month
globalThis.Temporal.PlainYearMonth.monthCode
globalThis.Temporal.PlainYearMonth.monthsInYear
globalThis.Temporal.PlainYearMonth.prototype
globalThis.Temporal.PlainYearMonth.since
globalThis.Temporal.PlainYearMonth.subtract
globalThis.Temporal.PlainYearMonth.toJSON
globalThis.Temporal.PlainYearMonth.toLocaleString
globalThis.Temporal.PlainYearMonth.toPlainDate
globalThis.Temporal.PlainYearMonth.toString
globalThis.Temporal.PlainYearMonth.until
globalThis.Temporal.PlainYearMonth.valueOf
globalThis.Temporal.PlainYearMonth.with
globalThis.Temporal.PlainYearMonth.year
globalThis.Temporal.PlainYearMonthToPlainDateOptions
globalThis.Temporal.PlainYearMonthToPlainDateOptions.day
globalThis.Temporal.RoundingOptions
globalThis.Temporal.RoundingOptions.roundingIncrement
globalThis.Temporal.RoundingOptions.roundingMode
globalThis.Temporal.RoundingOptions.smallestUnit
globalThis.Temporal.RoundingOptionsWithLargestUnit
globalThis.Temporal.RoundingOptionsWithLargestUnit.largestUnit
globalThis.Temporal.TimeLikeObject
globalThis.Temporal.TimeLikeObject.hour
globalThis.Temporal.TimeLikeObject.microsecond
globalThis.Temporal.TimeLikeObject.millisecond
globalThis.Temporal.TimeLikeObject.minute
globalThis.Temporal.TimeLikeObject.nanosecond
globalThis.Temporal.TimeLikeObject.second
globalThis.Temporal.ToStringRoundingOptions
globalThis.Temporal.ToStringRoundingOptionsWithFractionalSeconds
globalThis.Temporal.ToStringRoundingOptionsWithFractionalSeconds.fractionalSecondDigits
globalThis.Temporal.TransitionOptions
globalThis.Temporal.TransitionOptions.direction
globalThis.Temporal.YearMonthLikeObject
globalThis.Temporal.ZonedDateTime
globalThis.Temporal.ZonedDateTime.add
globalThis.Temporal.ZonedDateTime.calendarId
globalThis.Temporal.ZonedDateTime.compare
globalThis.Temporal.ZonedDateTime.day
globalThis.Temporal.ZonedDateTime.dayOfWeek
globalThis.Temporal.ZonedDateTime.dayOfYear
globalThis.Temporal.ZonedDateTime.daysInMonth
globalThis.Temporal.ZonedDateTime.daysInWeek
globalThis.Temporal.ZonedDateTime.daysInYear
globalThis.Temporal.ZonedDateTime.epochMilliseconds
globalThis.Temporal.ZonedDateTime.epochNanoseconds
globalThis.Temporal.ZonedDateTime.equals
globalThis.Temporal.ZonedDateTime.era
globalThis.Temporal.ZonedDateTime.eraYear
globalThis.Temporal.ZonedDateTime.from
globalThis.Temporal.ZonedDateTime.getTimeZoneTransition
globalThis.Temporal.ZonedDateTime.hour
globalThis.Temporal.ZonedDateTime.hoursInDay
globalThis.Temporal.ZonedDateTime.inLeapYear
globalThis.Temporal.ZonedDateTime.microsecond
globalThis.Temporal.ZonedDateTime.millisecond
globalThis.Temporal.ZonedDateTime.minute
globalThis.Temporal.ZonedDateTime.month
globalThis.Temporal.ZonedDateTime.monthCode
globalThis.Temporal.ZonedDateTime.monthsInYear
globalThis.Temporal.ZonedDateTime.nanosecond
globalThis.Temporal.ZonedDateTime.offset
globalThis.Temporal.ZonedDateTime.offsetNanoseconds
globalThis.Temporal.ZonedDateTime.prototype
globalThis.Temporal.ZonedDateTime.round
globalThis.Temporal.ZonedDateTime.second
globalThis.Temporal.ZonedDateTime.since
globalThis.Temporal.ZonedDateTime.startOfDay
globalThis.Temporal.ZonedDateTime.subtract
globalThis.Temporal.ZonedDateTime.timeZoneId
globalThis.Temporal.ZonedDateTime.toInstant
globalThis.Temporal.ZonedDateTime.toJSON
globalThis.Temporal.ZonedDateTime.toLocaleString
globalThis.Temporal.ZonedDateTime.toPlainDate
globalThis.Temporal.ZonedDateTime.toPlainDateTime
globalThis.Temporal.ZonedDateTime.toPlainTime
globalThis.Temporal.ZonedDateTime.toString
globalThis.Temporal.ZonedDateTime.until
globalThis.Temporal.ZonedDateTime.valueOf
globalThis.Temporal.ZonedDateTime.weekOfYear
globalThis.Temporal.ZonedDateTime.with
globalThis.Temporal.ZonedDateTime.withCalendar
globalThis.Temporal.ZonedDateTime.withPlainTime
globalThis.Temporal.ZonedDateTime.withTimeZone
globalThis.Temporal.ZonedDateTime.year
globalThis.Temporal.ZonedDateTime.yearOfWeek
globalThis.Temporal.ZonedDateTimeFromOptions
globalThis.Temporal.ZonedDateTimeFromOptions.offset
globalThis.Temporal.ZonedDateTimeLikeObject
globalThis.Temporal.ZonedDateTimeLikeObject.offset
globalThis.Temporal.ZonedDateTimeLikeObject.timeZone
globalThis.Temporal.ZonedDateTimeToStringOptions
globalThis.Temporal.ZonedDateTimeToStringOptions.offset
globalThis.Temporal.ZonedDateTimeToStringOptions.timeZoneName
globalThis.ThisType
globalThis.TypeError
globalThis.TypeError.prototype
globalThis.TypedPropertyDescriptor
globalThis.TypedPropertyDescriptor.configurable
globalThis.TypedPropertyDescriptor.enumerable
globalThis.TypedPropertyDescriptor.get
globalThis.TypedPropertyDescriptor.set
globalThis.TypedPropertyDescriptor.value
globalThis.TypedPropertyDescriptor.writable
globalThis.URIError
globalThis.URIError.prototype
globalThis.Uint16Array
globalThis.Uint16Array.BYTES_PER_ELEMENT
globalThis.Uint16Array.at
globalThis.Uint16Array.buffer
globalThis.Uint16Array.byteLength
globalThis.Uint16Array.byteOffset
globalThis.Uint16Array.copyWithin
globalThis.Uint16Array.entries
globalThis.Uint16Array.every
globalThis.Uint16Array.fill
globalThis.Uint16Array.filter
globalThis.Uint16Array.find
globalThis.Uint16Array.findIndex
globalThis.Uint16Array.findLast
globalThis.Uint16Array.findLastIndex
globalThis.Uint16Array.forEach
globalThis.Uint16Array.from
globalThis.Uint16Array.includes
globalThis.Uint16Array.indexOf
globalThis.Uint16Array.join
globalThis.Uint16Array.keys
globalThis.Uint16Array.lastIndexOf
globalThis.Uint16Array.length
globalThis.Uint16Array.map
globalThis.Uint16Array.of
globalThis.Uint16Array.prototype
globalThis.Uint16Array.reduce
globalThis.Uint16Array.reduceRight
globalThis.Uint16Array.reverse
globalThis.Uint16Array.set
globalThis.Uint16Array.slice
globalThis.Uint16Array.some
globalThis.Uint16Array.sort
globalThis.Uint16Array.subarray
globalThis.Uint16Array.toLocaleString
globalThis.Uint16Array.toReversed
globalThis.Uint16Array.toSorted
globalThis.Uint16Array.toString
globalThis.Uint16Array.valueOf
globalThis.Uint16Array.values
globalThis.Uint16Array.with
globalThis.Uint32Array
globalThis.Uint32Array.BYTES_PER_ELEMENT
globalThis.Uint32Array.at
globalThis.Uint32Array.buffer
globalThis.Uint32Array.byteLength
globalThis.Uint32Array.byteOffset
globalThis.Uint32Array.copyWithin
globalThis.Uint32Array.entries
globalThis.Uint32Array.every
globalThis.Uint32Array.fill
globalThis.Uint32Array.filter
globalThis.Uint32Array.find
globalThis.Uint32Array.findIndex
globalThis.Uint32Array.findLast
globalThis.Uint32Array.findLastIndex
globalThis.Uint32Array.forEach
globalThis.Uint32Array.from
globalThis.Uint32Array.includes
globalThis.Uint32Array.indexOf
globalThis.Uint32Array.join
globalThis.Uint32Array.keys
globalThis.Uint32Array.lastIndexOf
globalThis.Uint32Array.length
globalThis.Uint32Array.map
globalThis.Uint32Array.of
globalThis.Uint32Array.prototype
globalThis.Uint32Array.reduce
globalThis.Uint32Array.reduceRight
globalThis.Uint32Array.reverse
globalThis.Uint32Array.set
globalThis.Uint32Array.slice
globalThis.Uint32Array.some
globalThis.Uint32Array.sort
globalThis.Uint32Array.subarray
globalThis.Uint32Array.toLocaleString
globalThis.Uint32Array.toReversed
globalThis.Uint32Array.toSorted
globalThis.Uint32Array.toString
globalThis.Uint32Array.valueOf
globalThis.Uint32Array.values
globalThis.Uint32Array.with
globalThis.Uint8Array
globalThis.Uint8Array.BYTES_PER_ELEMENT
globalThis.Uint8Array.at
globalThis.Uint8Array.buffer
globalThis.Uint8Array.byteLength
globalThis.Uint8Array.byteOffset
globalThis.Uint8Array.copyWithin
globalThis.Uint8Array.entries
globalThis.Uint8Array.every
globalThis.Uint8Array.fill
globalThis.Uint8Array.filter
globalThis.Uint8Array.find
globalThis.Uint8Array.findIndex
globalThis.Uint8Array.findLast
globalThis.Uint8Array.findLastIndex
globalThis.Uint8Array.forEach
globalThis.Uint8Array.from
globalThis.Uint8Array.fromBase64
globalThis.Uint8Array.fromHex
globalThis.Uint8Array.includes
globalThis.Uint8Array.indexOf
globalThis.Uint8Array.join
globalThis.Uint8Array.keys
globalThis.Uint8Array.lastIndexOf
globalThis.Uint8Array.length
globalThis.Uint8Array.map
globalThis.Uint8Array.of
globalThis.Uint8Array.prototype
globalThis.Uint8Array.reduce
globalThis.Uint8Array.reduceRight
globalThis.Uint8Array.reverse
globalThis.Uint8Array.set
globalThis.Uint8Array.setFromBase64
globalThis.Uint8Array.setFromHex
globalThis.Uint8Array.slice
globalThis.Uint8Array.some
globalThis.Uint8Array.sort
globalThis.Uint8Array.subarray
globalThis.Uint8Array.toBase64
globalThis.Uint8Array.toHex
globalThis.Uint8Array.toLocaleString
globalThis.Uint8Array.toReversed
globalThis.Uint8Array.toSorted
globalThis.Uint8Array.toString
globalThis.Uint8Array.valueOf
globalThis.Uint8Array.values
globalThis.Uint8Array.with
globalThis.Uint8ClampedArray
globalThis.Uint8ClampedArray.BYTES_PER_ELEMENT
globalThis.Uint8ClampedArray.at
globalThis.Uint8ClampedArray.buffer
globalThis.Uint8ClampedArray.byteLength
globalThis.Uint8ClampedArray.byteOffset
globalThis.Uint8ClampedArray.copyWithin
globalThis.Uint8ClampedArray.entries
globalThis.Uint8ClampedArray.every
globalThis.Uint8ClampedArray.fill
globalThis.Uint8ClampedArray.filter
globalThis.Uint8ClampedArray.find
globalThis.Uint8ClampedArray.findIndex
globalThis.Uint8ClampedArray.findLast
globalThis.Uint8ClampedArray.findLastIndex
globalThis.Uint8ClampedArray.forEach
globalThis.Uint8ClampedArray.from
globalThis.Uint8ClampedArray.includes
globalThis.Uint8ClampedArray.indexOf
globalThis.Uint8ClampedArray.join
globalThis.Uint8ClampedArray.keys
globalThis.Uint8ClampedArray.lastIndexOf
globalThis.Uint8ClampedArray.length
globalThis.Uint8ClampedArray.map
globalThis.Uint8ClampedArray.of
globalThis.Uint8ClampedArray.prototype
globalThis.Uint8ClampedArray.reduce
globalThis.Uint8ClampedArray.reduceRight
globalThis.Uint8ClampedArray.reverse
globalThis.Uint8ClampedArray.set
globalThis.Uint8ClampedArray.slice
globalThis.Uint8ClampedArray.some
globalThis.Uint8ClampedArray.sort
globalThis.Uint8ClampedArray.subarray
globalThis.Uint8ClampedArray.toLocaleString
globalThis.Uint8ClampedArray.toReversed
globalThis.Uint8ClampedArray.toSorted
globalThis.Uint8ClampedArray.toString
globalThis.Uint8ClampedArray.valueOf
globalThis.Uint8ClampedArray.values
globalThis.Uint8ClampedArray.with
globalThis.WeakKeyTypes
globalThis.WeakKeyTypes.object
globalThis.WeakKeyTypes.symbol
globalThis.WeakMap
globalThis.WeakMap.delete
globalThis.WeakMap.get
globalThis.WeakMap.getOrInsert
globalThis.WeakMap.getOrInsertComputed
globalThis.WeakMap.has
globalThis.WeakMap.prototype
globalThis.WeakMap.set
globalThis.WeakRef
globalThis.WeakRef.deref
globalThis.WeakRef.prototype
globalThis.WeakSet
globalThis.WeakSet.add
globalThis.WeakSet.delete
globalThis.WeakSet.has
globalThis.WeakSet.prototype
globalThis.decodeURI
globalThis.decodeURIComponent
globalThis.encodeURI
globalThis.encodeURIComponent
globalThis.escape
globalThis.eval
globalThis.isFinite
globalThis.isNaN
globalThis.parseFloat
globalThis.parseInt
globalThis.unescape
```

## Phase B: the run (C99 (4), C111 (4), C120)

The main agent ran witness block (2) once, on 2026-10-14 at 08:08:00 CEST, under `bash -x`, with load averages 3.75 4.51 5.04.
- Run base: the hash commit `88895355f22662d39d0da0f51f9e59df7d6067a8`.
- Engine: `<home>/Projects/opengrep/bin/opengrep`, version 1.30.0, sha256 `ae7b1020506f264c9f1eb31d1bc07bc843df1596028a9ffac2197676190101a3`, after `unset OPENGREP_BIN`.
- Result: `GO`, with no stop check failed (`D=[ pm2=0 verdaccio=0] O=[0] M=[0] X=[2]`).

The measurement is in feasibility-3.md. This phase wrote only evidence: no script, oracle or scan was rerun.

### Witness (2) transcript

This is the `bash -x` transcript (`w12-run.transcript` in the session scratchpad), with two edits:
- The script's 203 lines of stdout are replaced by one bracketed line. They are `/tmp/js-feasibility-3.txt`, copied in full in feasibility-3.md. Its stderr progress lines stay.
- Witness (2) counts the commits that change the number of `script` + ` sha256: ` strings in this file, and must find only the hash commit. So in 4 transcript lines, the commands that grep and `git log -S` for that string, the string is written `SCRIPT_SHA256_PREFIX`. Nothing else is changed.

```text
+ PY=.venv/bin/python
+ source <scratch>/scratchpad/w12-2.sh
++ unset NODE_OPTIONS
++ set -o pipefail
++ grep -c '^SCRIPT_SHA256_PREFIX' docs/plans/js-map/evidence/slice-12.md
1
++ git log --format=%H '-SSCRIPT_SHA256_PREFIX' -- docs/plans/js-map/evidence/slice-12.md
++ wc -l
       1
+++ git log -n1 --format=%H '-SSCRIPT_SHA256_PREFIX' -- docs/plans/js-map/evidence/slice-12.md
++ H=88895355f22662d39d0da0f51f9e59df7d6067a8
++ git merge-base --is-ancestor 88895355f22662d39d0da0f51f9e59df7d6067a8 HEAD
++ echo hash-first=0
hash-first=0
+++ shasum -a 256 docs/plans/js-map/evidence/feasibility-js.py
+++ cut '-d ' -f1
++ grep -c '^SCRIPT_SHA256_PREFIX2d5f870293ec4bdcd23a1d313745e723e15bdcd67f26b2382eaa54ca26df3b3c$' docs/plans/js-map/evidence/slice-12.md
1
++ git diff --exit-code 88895355f22662d39d0da0f51f9e59df7d6067a8 HEAD -- docs/plans/js-map/evidence/feasibility-js.py tools/oracle/javascript build rules/javascript tests/javascript/generated coverage/javascript-api-surface.txt maps/javascript.yaml corpus.yaml tools/corpus.py tools/scan.sh tools/_common.sh tools/limit.py tools/test-rules.sh engine.yaml Makefile tools/jsdeps.py docs/plans/js-map/evidence/feasibility-2.md
++ echo inputs=0
inputs=0
++ git status --porcelain --untracked-files=all -- docs/plans/js-map/evidence/feasibility-js.py tools/oracle/javascript build rules/javascript tests/javascript/generated coverage/javascript-api-surface.txt maps/javascript.yaml corpus.yaml tools/corpus.py tools/scan.sh tools/_common.sh tools/limit.py tools/test-rules.sh engine.yaml Makefile tools/jsdeps.py docs/plans/js-map/evidence/feasibility-2.md ':(exclude)**/.smtc-cache/**'
++ wc -l
       0
++ D=
++ for c in pm2 verdaccio
++ .venv/bin/python tools/jsdeps.py verify tools/oracle/javascript/deps/pm2.lock .js-deps/pm2
++ D=' pm2=0'
++ for c in pm2 verdaccio
++ .venv/bin/python tools/jsdeps.py verify tools/oracle/javascript/deps/verdaccio.lock .js-deps/verdaccio
++ D=' pm2=0 verdaccio=0'
++ echo 'deps: pm2=0 verdaccio=0'
deps: pm2=0 verdaccio=0
++ unset OPENGREP_BIN
++ .venv/bin/python docs/plans/js-map/evidence/feasibility-js.py --corpora pm2 verdaccio --surface coverage/javascript-api-surface.txt --out scan-results/js-map/feasibility
++ tee /tmp/js-feasibility-3.txt
  [empty-target parse 0: 3000 rules, 0 refused, 8.0 s]
  [empty-target parse 1: 3000 rules, 0 refused, 7.1 s]
  [empty-target parse 2: 3000 rules, 0 refused, 3.9 s]
  [empty-target parse 3: 3000 rules, 0 refused, 5.2 s]
  [empty-target parse 4: 3000 rules, 0 refused, 5.1 s]
  [empty-target parse 5: 3000 rules, 0 refused, 8.0 s]
  [empty-target parse 6: 3000 rules, 0 refused, 13.7 s]
  [empty-target parse 7: 3000 rules, 0 refused, 10.7 s]
  [empty-target parse 8: 288 rules, 0 refused, 0.2 s]
== pm2
  [pm2: 83 files, 3640 sites, oracle 1.2 s]
  [pm2: rules scan 1, 2081 rules, 5062 results, 44.6 s]
  [pm2: overlay scan 1, 2218 rules, 128 results, 1.3 s]
== verdaccio
  [verdaccio: 278 files, 2308 sites, oracle 1.6 s]
  [verdaccio: rules scan 1, 2300 rules, 2939 results, 44.6 s]
  [verdaccio: overlay scan 1, 3000 rules, 203 results, 5.0 s]
  [verdaccio: overlay scan 2, 3000 rules, 225 results, 5.3 s]
  [verdaccio: overlay scan 3, 244 rules, 9 results, 0.5 s]
[the script's stdout, 203 lines, equal to /tmp/js-feasibility-3.txt: copied in feasibility-3.md]
++ echo exit=0
exit=0
++ shasum -a 256 scan-results/js-map/slice11/pm2.oracle.tsv scan-results/js-map/slice11/verdaccio.oracle.tsv
++ cut -c1-64
d1e405d6312eb9945bdd186d98b85c8c5b7cebf3e2c25ce3396fde0b8ef4f060
53358e94382e05adeacbd4aa0f73121e4c391f45e9904734f7b1494f126e05d2
++ O=0
++ for c in pm2 verdaccio
+++ sort scan-results/js-map/slice11/pm2.oracle.tsv
++ diff /dev/fd/63 /dev/fd/62
+++ sort scan-results/js-map/feasibility/pm2.oracle.tsv
++ for c in pm2 verdaccio
+++ sort scan-results/js-map/slice11/verdaccio.oracle.tsv
++ diff /dev/fd/63 /dev/fd/62
+++ sort scan-results/js-map/feasibility/verdaccio.oracle.tsv
++ echo oracle-same=0
oracle-same=0
+++ grep -E '^(pm2|verdaccio) deciding ceiling: ' docs/plans/js-map/evidence/feasibility-2.md
++ diff /dev/fd/63 /dev/fd/62
+++ grep -E '^(pm2|verdaccio) deciding ceiling: ' /tmp/js-feasibility-3.txt
++ M=0
++ echo map-alone-same=0
map-alone-same=0
+++ grep -cE '^(pm2|verdaccio) overlay out-of-scope: 0$' /tmp/js-feasibility-3.txt
++ X=2
++ echo out-of-scope-zero=2
out-of-scope-zero=2
++ grep -cE '^(pm2|verdaccio) overlay out-of-scope: [0-9]+$' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) deciding sites admitted only by the overlay: [0-9]+$' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) overlay rules: [0-9]+$' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) overlay uncredited: no site [0-9]+, other id [0-9]+$' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) overlay scan s: [0-9.]+$' /tmp/js-feasibility-3.txt
2
++ git show 88895355f22662d39d0da0f51f9e59df7d6067a8:docs/plans/js-map/evidence/slice-12.md
++ sed -n '/^```built-in-ids$/,/^```$/p'
++ sed '1d;$d'
++ diff - scan-results/js-map/feasibility/built-in-ids.txt
++ grep -cE '^(pm2|verdaccio) deciding ceiling with overlay: ' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) overlay precision: ' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) deciding ceiling: ' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(pm2|verdaccio) outside-surface ids: ' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(built-in ids|shape defects): [0-9]+$' /tmp/js-feasibility-3.txt
2
++ grep -cE '^(GO|STOP)$' /tmp/js-feasibility-3.txt
1
+ echo 'VARS D=[ pm2=0 verdaccio=0] O=[0] M=[0] X=[2]'
VARS D=[ pm2=0 verdaccio=0] O=[0] M=[0] X=[2]
```

### Overlay-only ids (C111 (7)(d))

These are one line per `overlay-only id:` line the run printed: 18 for pm2 and 48 for verdaccio, 66 lines over 64 ids. `globalThis.NodeJS.ErrnoException.code` and `stream.Readable.on` occur in both corpora.

How each line was made:
- **read:** the first site the run named for the id. Each was read at the corpus's pinned commit, and each overlay result on it is `credited` in `scan-results/js-map/feasibility/<c>.overlay.tsv`.
- **The fact:** in every case a `#fact` line in the run's own `<c>.oracle.tsv` names the receiver (or, for a call fact, the callee) on that line.
- **typing:** the declaration of the member the id stands for, under `tools/oracle/javascript/node_modules/`. For a member the fact's owner inherits, it is the ancestor on the fact's owner chain that declares it. Each line was found by a search over `@types/node` and TypeScript's lib, then checked by hand at the line given.

None of the 66 typings is in TypeScript's lib. Every one is `@types/node`.

- overlay-only id: child_process.ChildProcess.event:exit — read: lib/God/ForkMode.js:272 — typing: @types/node/child_process.d.ts:14 (`ChildProcessEventMap` "exit"); pm2, 1 site
- overlay-only id: child_process.ChildProcess.event:message — read: lib/God/ForkMode.js:226 — typing: @types/node/child_process.d.ts:15 (`ChildProcessEventMap` "message"); pm2, 1 site
- overlay-only id: child_process.ChildProcess.stdout — read: lib/API/Version.js:258 — typing: @types/node/child_process.d.ts:65 (`ChildProcess.stdout`); pm2, 3 sites
- overlay-only id: child_process.ChildProcessWithoutNullStreams.on — read: lib/God/ForkMode.js:226 — typing: @types/node/events.d.ts:831 (`InternalEventEmitter.on`, which `ChildProcess` extends with `ChildProcessEventMap`, child_process.d.ts:472); pm2, 3 sites
- overlay-only id: child_process.ChildProcessWithoutNullStreams.once — read: lib/God/ForkMode.js:272 — typing: @types/node/events.d.ts:833 (`InternalEventEmitter.once`, as `.on`); pm2, 1 site
- overlay-only id: child_process.ChildProcessWithoutNullStreams.stderr — read: lib/God/ForkMode.js:128 — typing: @types/node/child_process.d.ts:478 (`ChildProcessWithoutNullStreams.stderr`); pm2, 2 sites
- overlay-only id: child_process.ChildProcessWithoutNullStreams.stdout — read: lib/God/ForkMode.js:128 — typing: @types/node/child_process.d.ts:477 (`ChildProcessWithoutNullStreams.stdout`); pm2, 2 sites
- overlay-only id: child_process.ChildProcessWithoutNullStreams.unref — read: lib/God/ForkMode.js:296 — typing: @types/node/child_process.d.ts:452 (`ChildProcess.unref`); pm2, 1 site
- overlay-only id: child_process.ExecException.code — read: lib/tools/sexec.js:39 — typing: @types/node/child_process.d.ts:793 (`ExecException.code`); pm2, 2 sites
- overlay-only id: fs.Stats.mtime — read: lib/API/Serve.js:329 — typing: @types/node/fs.d.ts:48 (`StatsBase.mtime`); pm2, 1 site
- overlay-only id: fs.Stats.size — read: lib/API/Serve.js:328 — typing: @types/node/fs.d.ts:40 (`StatsBase.size`); pm2, 1 site
- overlay-only id: fs.Stats.uid — read: lib/Client.js:325 — typing: @types/node/fs.d.ts:37 (`StatsBase.uid`); pm2, 1 site
- overlay-only id: globalThis.NodeJS.ErrnoException.code — read: lib/API/Serve.js:403 — typing: @types/node/globals.d.ts:102 (`NodeJS.ErrnoException.code`); pm2, 2 sites
- overlay-only id: http.IncomingMessage.url — read: lib/API/pm2-plus/auth-strategies/WebAuth.js:121 — typing: @types/node/http.d.ts:1448 (`IncomingMessage.url`); pm2, 2 sites
- overlay-only id: http.ServerResponse.end — read: lib/HttpInterface.js:61 — typing: @types/node/stream.d.ts:955 (`Writable.end`; neither `ServerResponse` nor `OutgoingMessage` declares `end` in http.d.ts); pm2, 3 sites
- overlay-only id: http.ServerResponse.writeHead — read: lib/templates/sample-apps/http-server/api.js:5 — typing: @types/node/http.d.ts:935 (`ServerResponse.writeHead`); pm2, 1 site
- overlay-only id: path.basename — read: lib/God/ActionMethods.js:794 — typing: @types/node/path.d.ts:119 (`path.basename`; the fact names the module object `p`); pm2, 1 site
- overlay-only id: stream.Readable.on — read: lib/API/Version.js:258 — typing: @types/node/stream.d.ts:709 (`Readable.on`); pm2, 5 sites
- overlay-only id: child_process.execFile.__promisify__ — read: packages/cli/src/commands/env-info.ts:14 — typing: @types/node/child_process.d.ts:1082 (`namespace execFile` `__promisify__`, the type `util.promisify` returns); verdaccio, 1 site
- overlay-only id: crypto.Hash.digest — read: packages/store/src/storage.ts:1539 — typing: @types/node/crypto.d.ts:298 (`Hash.digest`); verdaccio, 1 site
- overlay-only id: crypto.Hash.update — read: packages/store/src/storage.ts:1478 — typing: @types/node/crypto.d.ts:287 (`Hash.update`); verdaccio, 1 site
- overlay-only id: fs.ReadStream.event:error — read: packages/plugins/local-storage/src/local-fs.ts:355 — typing: @types/node/stream.d.ts:72 (`ReadableEventMap` "error", which `ReadStreamEventMap` extends, fs.d.ts:385); verdaccio, 1 site
- overlay-only id: fs.ReadStream.event:open — read: packages/plugins/local-storage/src/local-fs.ts:337 — typing: @types/node/fs.d.ts:388 (`ReadStreamEventMap` "open"); verdaccio, 1 site
- overlay-only id: fs.ReadStream.on — read: packages/plugins/local-storage/src/local-fs.ts:337 — typing: @types/node/fs.d.ts:433 (`ReadStream.on`); verdaccio, 2 sites
- overlay-only id: fs.Stats.isDirectory — read: packages/core/file-locking/src/legacy/utils.ts:12 — typing: @types/node/fs.d.ts:27 (`StatsBase.isDirectory`); verdaccio, 3 sites
- overlay-only id: fs.WriteStream.write — read: packages/logger/src/prettify.ts:110 — typing: @types/node/stream.d.ts:918 (`Writable.write`); verdaccio, 1 site
- overlay-only id: fs/promises.access — read: packages/plugins/local-storage/src/local-fs.ts:215 — typing: @types/node/fs/promises.d.ts:680 (`access`); verdaccio, 2 sites
- overlay-only id: fs/promises.mkdir — read: packages/plugins/local-storage/src/local-database.ts:281 — typing: @types/node/fs/promises.d.ts:782 (`mkdir`); verdaccio, 2 sites
- overlay-only id: fs/promises.open — read: packages/plugins/local-storage/src/local-fs.ts:177 — typing: @types/node/fs/promises.d.ts:728 (`open`); verdaccio, 1 site
- overlay-only id: fs/promises.readFile — read: packages/core/file-locking/src/readFile.ts:18 — typing: @types/node/fs/promises.d.ts:1342 (`readFile`); verdaccio, 1 site
- overlay-only id: fs/promises.rename — read: packages/plugins/local-storage/src/local-fs.ts:50 — typing: @types/node/fs/promises.d.ts:734 (`rename`); verdaccio, 1 site
- overlay-only id: fs/promises.rmdir — read: packages/plugins/local-storage/src/local-fs.ts:142 — typing: @types/node/fs/promises.d.ts:752 (`rmdir`); verdaccio, 1 site
- overlay-only id: fs/promises.stat — read: packages/plugins/local-storage/src/local-fs.ts:153 — typing: @types/node/fs/promises.d.ts:964 (`stat`); verdaccio, 1 site
- overlay-only id: fs/promises.unlink — read: packages/plugins/local-storage/src/local-fs.ts:53 — typing: @types/node/fs/promises.d.ts:1030 (`unlink`); verdaccio, 3 sites
- overlay-only id: fs/promises.writeFile — read: packages/plugins/local-storage/src/local-database.ts:289 — typing: @types/node/fs/promises.d.ts:1238 (`writeFile`); verdaccio, 2 sites
- overlay-only id: globalThis.AbortController.signal — read: packages/proxy/src/proxy.ts:522 — typing: @types/node/web-globals/abortcontroller.d.ts:6 (`AbortController.signal`); verdaccio, 14 sites
- overlay-only id: globalThis.AbortSignal.addEventListener — read: packages/plugins/memory/src/memory-handler.ts:218 — typing: @types/node/web-globals/abortcontroller.d.ts:20 (`AbortSignal.addEventListener`); verdaccio, 2 sites
- overlay-only id: globalThis.AbortSignal.reason — read: packages/proxy/src/proxy.ts:546 — typing: @types/node/web-globals/abortcontroller.d.ts:18 (`AbortSignal.reason`); verdaccio, 2 sites
- overlay-only id: globalThis.AbortSignal.removeEventListener — read: packages/search/src/search-pages.ts:67 — typing: @types/node/web-globals/abortcontroller.d.ts:30 (`AbortSignal.removeEventListener`); verdaccio, 1 site
- overlay-only id: globalThis.AbortSignal.throwIfAborted — read: packages/search/src/search-pages.ts:25 — typing: @types/node/web-globals/abortcontroller.d.ts:19 (`AbortSignal.throwIfAborted`); verdaccio, 4 sites
- overlay-only id: globalThis.NodeJS.ErrnoException.code — read: packages/plugins/htpasswd/src/htpasswd.ts:169 — typing: @types/node/globals.d.ts:102 (`NodeJS.ErrnoException.code`); verdaccio, 1 site
- overlay-only id: globalThis.NodeJS.ReadStream.isTTY — read: packages/admin-cli/src/commands/storage/base.ts:49 — typing: @types/node/tty.d.ts:46 (`tty.ReadStream.isTTY`, which `NodeJS.ReadStream` extends); verdaccio, 2 sites
- overlay-only id: globalThis.NodeJS.WriteStream.write — read: packages/admin-cli/src/commands/storage/base.ts:109 — typing: @types/node/net.d.ts:114 (`net.Socket.write`, on `NodeJS.WriteStream`'s chain through `tty.WriteStream`); verdaccio, 3 sites
- overlay-only id: globalThis.require — read: packages/loaders/src/utils.ts:38 — typing: @types/node/module.d.ts:711 (`var require: NodeJS.Require`; the call fact names `requireModule`); verdaccio, 2 sites
- overlay-only id: http.IncomingHttpHeaders.authorization — read: packages/middleware/src/middlewares/log.ts:56 — typing: @types/node/http.d.ts:26 (`IncomingHttpHeaders.authorization`); verdaccio, 3 sites
- overlay-only id: http.IncomingHttpHeaders.cookie — read: packages/middleware/src/middlewares/log.ts:63 — typing: @types/node/http.d.ts:36 (`IncomingHttpHeaders.cookie`); verdaccio, 2 sites
- overlay-only id: http.IncomingHttpHeaders.host — read: packages/core/tarball/src/getLocalRegistryTarballUri.ts:20 — typing: @types/node/http.d.ts:43 (`IncomingHttpHeaders.host`); verdaccio, 2 sites
- overlay-only id: http.IncomingHttpHeaders.via — read: packages/middleware/src/middlewares/antiLoop.ts:13 — typing: @types/node/http.d.ts:75 (`IncomingHttpHeaders.via`); verdaccio, 1 site
- overlay-only id: net.Socket.destroy — read: packages/middleware/src/middlewares/final.ts:62 — typing: @types/node/stream.d.ts:649 (`Readable.destroy`, merged into `Duplex`, stream.d.ts:1222; net.d.ts declares no `destroy`); verdaccio, 1 site
- overlay-only id: net.Socket.event:close — read: packages/middleware/src/middlewares/log.ts:216 — typing: @types/node/net.d.ts:68 (`SocketEventMap` "close"); verdaccio, 2 sites
- overlay-only id: net.Socket.event:error — read: packages/middleware/src/middlewares/log.ts:217 — typing: @types/node/stream.d.ts:72 (`ReadableEventMap` "error", through `DuplexEventMap`, which `SocketEventMap` extends, net.d.ts:67); verdaccio, 1 site
- overlay-only id: net.Socket.localPort — read: packages/api/src/v1/login.ts:48 — typing: @types/node/net.d.ts:347 (`Socket.localPort`); verdaccio, 1 site
- overlay-only id: net.Socket.off — read: packages/web/src/api/search.ts:85 — typing: @types/node/net.d.ts:433 (`Socket.off`); verdaccio, 1 site
- overlay-only id: net.Socket.on — read: packages/middleware/src/middlewares/log.ts:216 — typing: @types/node/net.d.ts:435 (`Socket.on`); verdaccio, 3 sites
- overlay-only id: net.Socket.remoteAddress — read: packages/middleware/src/middlewares/log.ts:105 — typing: @types/node/net.d.ts:369 (`Socket.remoteAddress`); verdaccio, 2 sites
- overlay-only id: net.Socket.removeListener — read: packages/middleware/src/middlewares/log.ts:149 — typing: @types/node/net.d.ts:454 (`Socket.removeListener`); verdaccio, 2 sites
- overlay-only id: readline.Interface.close — read: packages/admin-cli/src/commands/storage/base.ts:116 — typing: @types/node/readline.d.ts:184 (`Interface.close`); verdaccio, 1 site
- overlay-only id: readline.Interface.question — read: packages/admin-cli/src/commands/storage/base.ts:114 — typing: @types/node/readline.d.ts:160 (`Interface.question`); verdaccio, 1 site
- overlay-only id: stream.Duplex.event:end — read: packages/store/src/storage.ts:397 — typing: @types/node/stream.d.ts:71 (`ReadableEventMap` "end", through `DuplexEventMap`, stream.d.ts:1104); verdaccio, 1 site
- overlay-only id: stream.Duplex.event:error — read: packages/store/src/storage.ts:409 — typing: @types/node/stream.d.ts:72 (`ReadableEventMap` "error", through `DuplexEventMap`, stream.d.ts:1104); verdaccio, 2 sites
- overlay-only id: stream.PassThrough.on — read: packages/store/src/storage.ts:396 — typing: @types/node/stream.d.ts:1196 (`Duplex.on`); verdaccio, 4 sites
- overlay-only id: stream.PassThrough.once — read: packages/store/src/storage.ts:397 — typing: @types/node/stream.d.ts:1198 (`Duplex.once`); verdaccio, 2 sites
- overlay-only id: stream.PassThrough.resume — read: packages/store/src/storage.ts:416 — typing: @types/node/stream.d.ts:319 (`Readable.resume`); verdaccio, 3 sites
- overlay-only id: stream.Readable.event:error — read: packages/search/src/search.ts:100 — typing: @types/node/stream.d.ts:72 (`ReadableEventMap` "error"); verdaccio, 2 sites
- overlay-only id: stream.Readable.on — read: packages/search/src/search.ts:100 — typing: @types/node/stream.d.ts:709 (`Readable.on`); verdaccio, 4 sites
- overlay-only id: stream.Writable.write — read: packages/admin-cli/src/commands/storage/base.ts:29 — typing: @types/node/stream.d.ts:918 (`Writable.write`); verdaccio, 22 sites

### Read while listing (a record, not a gate)

1. **A cast decides one credited point.** `packages/logger/src/prettify.ts:110`, `destination.write(line + '\n');`, is `fs.WriteStream.write`. But `destination` is `buildSafeSonicBoom({…}) as unknown as WriteStream` (`:101-107`), a SonicBoom, not an `fs.WriteStream`. The oracle's site, the fact and the overlay result all take the assertion, so the result is credited. This is the case feasibility-3.md describes, an id-agreement check rather than a label check. The label `fs.WriteStream.write` is right for what the code claims, not for what runs.
2. **Dependency typings decide the largest overlay-only id.** `stream.Writable.write` (22 sites) comes from `this.context.stderr`/`stdout` in verdaccio's admin-cli. Its owner is clipanion's typing in the corpus deps, `.js-deps/verdaccio/node_modules/clipanion/lib/advanced/Cli.d.ts:36` (`stdout: Writable`) and `:43` (`stderr: Writable`). `@types/node` declares only the member. So 22 of verdaccio's 119 overlay-only sites rest on a dependency's `.d.ts`: TJS27's independence cost, measured.
   - Likewise, the `req`/`res` sites in verdaccio's middleware (`IncomingHttpHeaders.*`, `net.Socket.*`) are typed through the project's `$RequestExtend` (`packages/middleware/src/types.ts:5`, `Request & { … }` over Express's typings).
3. **Two overlay-only sites are security-relevant calls through a local alias** (feasibility-2.md class C):
   - `packages/loaders/src/utils.ts:38`, `requireModule(path)`: a `globalThis.require` call, module loading, through `createRequire`;
   - `packages/cli/src/commands/env-info.ts:14`, `run(cmd, args, …)`: `child_process.execFile.__promisify__`, process execution, through `promisify(execFile)`.

   The map alone gives neither point. The second id is the typings' `namespace execFile` member `__promisify__`, not `execFile`. Whatever label the map gives `execFile` does not reach it.
4. **pm2's `lib/templates/sample-apps/http-server/api.js:5`** (`res.writeHead(200);`) is a sample app shipped under `lib/`, inside the corpus scope. The point is real code, but not pm2's own server.
5. **pm2's `http.IncomingMessage.url`.** Its 2 overlay-only sites, `WebAuth.js:121` and `HttpInterface.js:28`, are 2 of the 3 round 2 sites under the dropped `import` pairs (Rework 1, finding 5). The overlay admits them. The third, `lib/API/Serve.js:240`, stays `dropped`, with no overlay result.
6. **A call and its event are two ids on one line.** One line can give two overlay-only ids: `cspr.once('exit', …)` (`lib/God/ForkMode.js:272`) gives both `child_process.ChildProcessWithoutNullStreams.once` and `child_process.ChildProcess.event:exit`. Each has its own oracle site, so it is no double credit.
7. **No read showed a wrong id.** Every first site is the member its id names on the receiver the fact names. The only gap between label and runtime object is item 1's cast.

### Witness (3) and (4)

Run on 2026-10-14 after this section was written, read-only, from the repository root:
- block (2)'s variables were set by block (2)'s own commands: `H` (the `git log -S`), `O` (the oracle diffs), `M` (the map-alone diff) and `X` (the out-of-scope count), over the run's files;
- `D` is the run's own value from the transcript above (`deps: pm2=0 verdaccio=0`), since `jsdeps.py verify` belongs to block (2)'s run;
- blocks (3) and (4) were then run exactly as written in 04-slices.md, under `bash -x`, with the `sed`/`grep -q`/`shasum` helper lines of the trace left out;
- `script` + ` sha256: ` is written `SCRIPT_SHA256_PREFIX`, as in the transcript above.

Every line printed its expected value. The diff of the overlay lines printed nothing.

```text
+ unset NODE_OPTIONS
+ set -o pipefail
++ git log -n1 --format=%H '-SSCRIPT_SHA256_PREFIX' -- docs/plans/js-map/evidence/slice-12.md
+ H=88895355f22662d39d0da0f51f9e59df7d6067a8
+ D=' pm2=0 verdaccio=0'
+ O=0
+ for c in pm2 verdaccio
++ sort scan-results/js-map/slice11/pm2.oracle.tsv
+ diff /dev/fd/63 /dev/fd/62
++ sort scan-results/js-map/feasibility/pm2.oracle.tsv
+ for c in pm2 verdaccio
++ sort scan-results/js-map/slice11/verdaccio.oracle.tsv
+ diff /dev/fd/63 /dev/fd/62
++ sort scan-results/js-map/feasibility/verdaccio.oracle.tsv
+ diff /dev/fd/63 /dev/fd/62
+ M=0
++ grep -cE '^(pm2|verdaccio) overlay out-of-scope: 0$' /tmp/js-feasibility-3.txt
+ X=2
+ echo 'vars: H=88895355f22662d39d0da0f51f9e59df7d6067a8 D=[ pm2=0 verdaccio=0] O=0 M=0 X=2'
vars: H=88895355f22662d39d0da0f51f9e59df7d6067a8 D=[ pm2=0 verdaccio=0] O=0 M=0 X=2
+ grep -cE '^Verdict: (GO|STOP)$' docs/plans/js-map/evidence/feasibility-3.md
1
+ F=
+ '[' 0 = 0 ']'
+ '[' 2 = 2 ']'
+ '[' ' pm2=0 verdaccio=0' = ' pm2=0 verdaccio=0' ']'
+ '[' 0 = 0 ']'
+ F=
+ F=none
+ grep -c '^stop checks failed: none$' docs/plans/js-map/evidence/feasibility-3.md
1
+ V=GO
+ grep -c '^Verdict: GO$' docs/plans/js-map/evidence/feasibility-3.md
1
+ E=<home>/Projects/opengrep/bin/opengrep
+ grep -c '^engine: [^ ]* ae7b1020506f264c9f1eb31d1bc07bc843df1596028a9ffac2197676190101a3$' docs/plans/js-map/evidence/feasibility-3.md
1
+ diff /dev/fd/63 /dev/fd/62
+ grep -c '^run base: 88895355f22662d39d0da0f51f9e59df7d6067a8$' docs/plans/js-map/evidence/feasibility-3.md
1
+ grep -c '^SCRIPT_SHA256_PREFIX2d5f870293ec4bdcd23a1d313745e723e15bdcd67f26b2382eaa54ca26df3b3c$' docs/plans/js-map/evidence/feasibility-3.md
1
+ grep -c 'GO rests on D21' docs/plans/js-map/evidence/feasibility-3.md
1
+ grep -cE '^deps verified: pm2 exit [0-9]+, verdaccio exit [0-9]+$' docs/plans/js-map/evidence/feasibility-3.md
1
+ grep -cE '^C117 sites that can lift a round 2 pair: 0$' docs/plans/js-map/evidence/slice-12.md
1
+ grep -c 'an id-agreement check with the oracle, not a label check' docs/plans/js-map/evidence/feasibility-3.md
1
+ grep -cE '^- overlay-only id: [^ ]+ — read: [^ ]+:[0-9]+ — typing: .+$' docs/plans/js-map/evidence/slice-12.md
66
+ grep -cE '^- invariant: .* — (existing check: |KEEP: )' docs/plans/js-map/evidence/slice-12.md
2
++ grep -c '^- invariant: .* — KEEP: ' docs/plans/js-map/evidence/slice-12.md
++ grep -cE '^verify-cert: .* PASS$' docs/plans/js-map/evidence/slice-12.md
+ '[' 0 -eq 0 ']'
+ echo keep-verified=0
keep-verified=0
```

## Reviews and QA

- code-review, phase A (a22b953): SHIP with two MINORs: an overlay with every rule refused exited 1, and no test covered a refused overlay rule. Both were settled in 0e4c1a3 (Rework 1, C120 (4)).
- red-team-6 (evidence/red-team-6.md): NEEDS REVISION, findings 1–5. They were resolved by C120, which the user approved with Gate 4 on 2026-10-14.
- code-review round 2 (0e4c1a3): SHIP. A scope note was confirmed with the Gate 4 approval: the exit 1 on an engine error applies to corpus scans, not to the empty-target parse.
- qa (sf-verification, base 8889535, HEAD 28e4c03): VERIFIED. Witness blocks (1)–(4) hold, and block (2)'s read-only checks rerun with no drift. The GO was rebuilt independently from `<c>.sites.tsv` and `<c>.overlay.tsv`. Three overlay-only lines were spot-checked against the corpus and the typings. Phase B changed no frozen input. Observation: pm2's `lib/API/Serve.js:230` is a second use of one id on a line, labelled `other id` by the script's stated rule; precision is unaffected.

- user: slice 12 accepted on 2026-10-14 ("continue" at the slice 12 presentation), with the GO, its D21 basis and the Limits as recorded here.
