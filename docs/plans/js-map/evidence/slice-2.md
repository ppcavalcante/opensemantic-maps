# Slice 2: the Node 22/24/26 surface — `jsmap.js surface`, `runtime`, `build/surface_javascript.py`

## Engineering

### What was built

- `tools/oracle/javascript/jsmap.js`, two new modes. Both run slice 1's environment guard and tool pin first: exit 3 on any variable outside PATH, HOME and LANG; exit 4 unless TypeScript is 6.0.3 and the three `@types/node` copies are pinned.
  - `surface --tool DIR --node {22|24|26}` builds one program per line:
    - the line's typings as the only type root, a virtual empty root file, and `lib.esnext.d.ts`;
    - every read refused outside `<tool>/node_modules`;
    - `/// <reference types="node" />` bound to that line's typings. `undici-types` holds that directive, and without the binding 22 and 24 loaded `@types/node` 26 as a second root.

    It walks every declaration in the line's typings and in TypeScript's lib with the oracle's own id rule (`idRule`, shared), so a surface id and an oracle id of one declaration are one string. It prints `#typings`, `#package` per module and `globalThis`, then `<id>\t<kind>\t<module>\t<detail>` per id, sorted.
  - `runtime --tool DIR` prints `<module>\t<export>` for each own enumerable export of each `builtinModules` entry. A leading `node:` is stripped first (C59). Modules load through `process.getBuiltinModule`, which loads only built-ins, so T52's one computed `require` is unchanged. Deprecation warnings are silenced.
- `build/surface_javascript.py --tool DIR --node FILE --out FILE [--keep FILE]` runs node and merges the lines.
  - Each run is `node --version`, then `jsmap.js surface` ×3, then `runtime`.
  - Every node run gets node by absolute path, the C55 allowlist (PATH=`<node dir>`:/usr/bin:/bin, a scratch HOME, LANG=C.UTF-8), the repository root as cwd, and `tools/limit.py --seconds $SURFACE_SECONDS` (default 600).
  - It merges per C11, C32, C66, C72, C73, C75 and C77, writes `--out` through a temp file renamed only on success, and reports kind transitions, folded events and runtime-only exports on stderr. Its docstring holds the full merge rule.
- `build/lang/javascript.py`, the reader parts only (C90 (3)): `KINDS`, `IMPLIED` (the flag a kind implies), `parse_detail`/`format_detail`, and `Index` over `bases=` with `ancestors()`.
- `Makefile`:
  - `JS_SURFACE` and `surface-javascript`, which passes `--keep` once the file exists;
  - `JS_TEST_MODULES` += `test_surface_javascript test_regress_javascript`;
  - C91: `JAVA_MAPS` greps `'^lang: java$$'`, `java-test` runs `JAVA_TEST_MODULES` (its 8 modules by name), and `regress-go` scans `GO_RULES := $(filter-out rules/javascript,$(wildcard rules/*))`.
- `coverage/javascript-api-surface.txt`: 17,120 items in 63 modules (counts below).
- Tests:
  - `tests/tools/test_jsmap.py` +12 methods (T1, T2, T3, T4, T5, T6, T15b, T69a, T70a), 43 in all;
  - `tests/tools/test_surface_javascript.py` (new; T15b, T19, T20, T66, T71);
  - `tests/tools/test_regress_javascript.py` (new; T47);
  - `tests/javascript/oracle/surface/`: canned runs and their README.

### How the expected values were derived

- T1–T5, T69a and T70a assert rows that were worked out from the typings text before comparing; each test line cites the `.d.ts` line it rests on.
  - T1's 16 exact rows come from that text and from 03's detail rules: `fs.d.ts:3263-3275`, `child_process.d.ts:885-907`, `url.d.ts:489/504` with `web-globals/url.d.ts:7`, `path.d.ts:64/163-170` with `path/posix.d.ts`, `stream.d.ts:7/80/1801`, `http.d.ts:1221`, and `cluster.d.ts:4/208/209/311/320/426`.
  - T3's 37 signals were copied from `types-node-22/process.d.ts:286-322`.
  - Two of T1's rows differed from my first reading of the text, and the text proved the run right:
    - `fs/promises.readFile` carries `aliases=fs.promises.readFile`. `fs.d.ts:4799` declares `export * as promises`, and C73 names this alias itself.
    - `events.once` carries `aliases=stream.once`. Stream's `export =` is `class Stream extends EventEmitter` (`stream.d.ts:7`, `:1801`), so the namespace statics are inherited; `require('stream').once` is the same function at runtime.
- T19's full expected surface was written by hand from the canned runs and the C-rows. Those runs (`tests/javascript/oracle/surface/`, README) are shaped like the measured real runs and probe-5.

### Witness

(1) The surface and the six names:
```text
$ make surface-javascript; echo "exit=$?"
17120
exit=0
(stderr) surface_javascript: kind transition - -> class -> variable: 1
         surface_javascript: kind transition class -> class -> interface: 2
         surface_javascript: kind transition class -> class -> variable: 17
         surface_javascript: kind transition method -> method -> function: 12
         surface_javascript: kind transition property -> interface -> interface: 1
         surface_javascript: kind transition property -> method -> method: 2
         surface_javascript: kind transition property -> property -> variable: 2
         surface_javascript: kind transition variable -> variable -> class: 1
         surface_javascript: kind transition variable -> variable -> function: 2
         surface_javascript: events folded onto a 26 ancestor: 8
         surface_javascript: runtime-only exports (no typings id): 190
         surface_javascript: 17120 items (class 111, event 515, function 811, interface 1075, method 5671, property 7872, variable 1065); 63 modules
$ cut -f1 coverage/javascript-api-surface.txt | grep -cxE 'fs\.readFileSync|fs/promises\.readFile|child_process\.exec|globalThis\.require|url\.URL|http\.IncomingMessage\.event:data'
6
```
WASI's `ExperimentalWarning` also reaches stderr (node prints it when `runtime` loads `node:wasi`). A second `make surface-javascript`, on the existing file with `--keep`, gave a byte-identical file.

(2) The surface loads:
```text
$ cut -f1 coverage/javascript-api-surface.txt | grep -v '^#' | sort | uniq -d | grep -c .
0
$ $PY -c '…load_surface…'
17120
fs/promises
globalThis
```

(3) The JS test run (C85), on the final code:
```text
$ make js-test 2>&1 | tee /tmp/js-test.txt; echo "exit=$?"      # 08:27:00-08:35:38
exit=0
Ran 58 tests in 30.402s / OK
Ran 84 tests in 487.489s / OK (skipped=1)
$ grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/js-test.txt
2
$ grep -cE '^test_JS_T[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/js-test.txt
0
$ grep -E '^test_JS_T[0-9]+[a-z]?_.* \.\.\. ok$' /tmp/js-test.txt | grep -oE '^test_JS_T[0-9]+[a-z]?_' | sort -u
test_JS_T1_ test_JS_T11a_ test_JS_T13_ test_JS_T14a_ test_JS_T15a_ test_JS_T15b_ test_JS_T19_ test_JS_T2_ test_JS_T20_ test_JS_T3_ test_JS_T4_ test_JS_T47_ test_JS_T5_ test_JS_T52_ test_JS_T57_ test_JS_T59_ test_JS_T6_ test_JS_T62_ test_JS_T63a_ test_JS_T65a_ test_JS_T66_ test_JS_T69a_ test_JS_T7_ test_JS_T70a_ test_JS_T71_ test_JS_T8_ test_JS_T9_
```
Every slice 2 row is there: T1–T6, T15b, T19, T20, T47, T66, T69a, T70a and T71. The one skip is slice 1's `test_corpus` APFS platform skip, which C85 allows. An earlier run, before the module-object events fix, also passed (7:04, 58 + 84 tests).

(4) The regress diff (C84, C91), with the final Makefile. It ran from 07:59:22 to 08:26:25 (27:03), at 1/5/15-minute load averages of 12.96/10.48/8.52 at the start and 14.97/21.29/21.58 at the end. Every Makefile edit came before it started; only `jsmap.js`, tests and docs changed during it.
```text
$ bash docs/plans/js-map/evidence/regress-snapshot.sh /tmp/js-regress-now.txt; echo "exit=$?"
exit=0
$ grep -c 'exit=0' /tmp/js-regress-now.txt
3
$ grep -c '^sha256 ' /tmp/js-regress-now.txt          # the baseline's count is 18
18
$ diff docs/plans/js-map/evidence/regress-before.txt /tmp/js-regress-now.txt
(nothing)
```
So C91's `regress-go` scan of `$(filter-out rules/javascript,$(wildcard rules/*))` (13 directories, given one by one) gives Go records, recall and compose output byte-identical to the old `rules` scan. Rule ids keep only their last segment in feed.

`make validate drift` also passed (exit 0, 7:02): the new surface file is read by no map.

### Kind transitions (C77) against probe-5

The counts are in witness (1). probe-5 is a lower bound from a rough walk, and the surface agrees with it where both count:
- class → class → variable: 17 (probe 17);
- class → class → interface: 2 (probe 2);
- variable → variable → function: 2 (probe 2, `fs.statSync`, `fs.lstatSync`);
- variable → variable → class: 1 (probe 1, `crypto.DiffieHellmanGroup`);
- `- → class → variable`: 1 (probe "class → V", `url.URLPattern`, absent from 22).

The surface finds what probe-5 left out:
- the function/method family: method → method → function 12 (22/24's `path` methods on the module object's `PlatformPath`), and property → method → method 2;
- property → property → variable: 2 (`path.sep`, `path.delimiter`);
- property → interface → interface: 1 (`crypto.webcrypto.CryptoKey`).

It does not count four of probe-5's shapes, because C67 gives those names one kind per line:
- `perf_hooks.Performance`, interface → interface → V in probe-5. In 22/24 `interface Performance` is the type of exactly one var, `const performance`, so by C67 (1) it takes the id `perf_hooks.performance`. `perf_hooks.Performance` first exists as a row in 26 (`since node26`).
- `cluster.Worker` (class + interface) and `console.Console` (V + interface) are each one merged row per line (C67 (3)).

Other merge measurements:
- **C32 fold: 8 events** of 22/24 fold onto the 26 ancestor that declares the key. They are `http2.Http2ServerResponse` close, drain, error, finish, pipe and unpipe (in 26 the class declares no `on`; `stream.Writable` does), and `http2.ClientHttp2Session` connect and stream (Http2Session's map).
- **Unfolded events** keep `removed=node26`: `globalThis.NodeJS.Process.event:multipleResolves` and `http2.ClientHttp2Session` altsvc and origin. 26.6.4 types `ClientHttp2Session.on` with `keyof ClientHttp2StreamEventMap` (`http2.d.ts:913`), so those keys are no 26 id.
- **C75 drops: 2** (`path.posix`, `path.win32`). They are property rows in 22/24 and only alias heads in 26.

### The surface, counted

- 17,120 items in 63 modules (`grep` and `cut` over the committed file):
  - by kind: class 111, event 515, function 811, interface 1075, method 5671, property 7872, variable 1065;
  - `since`: node22 14,550, node24 874, node26 1,696;
  - `removed=`: 640 (node24 239, node26 401).
- Detail fields:
  - `inherited` 6,719, `static-mixed` 19, `callable` 390, `constructible` 186;
  - `aliases=` 601, `global=` 35, `bases=` 463, `returns=` 2,191, `type=` 816;
  - a `deprecated` column other than `-`: 222.

### C11: runtime exports the typings lack

There are 190 (`runtime-only:` lines on stderr):
- `constants`: 44. These are the signals and the `UV_*` constants; the typings type it as an intersection without them.
- `sys`: 34, the deprecated alias of `util`, which has no typings.
- `process`: 22, all underscored internals except `binding`, `domain`, `initgroups`, `moduleLoadList`, `openStdin` and `reallyExit`.
- `_http_*` and `_tls_*` internals: 41.
- `module`: 11 (`_cache`, `_load`, `_resolveFilename`, …).
- The rest are 1–6 per module: `stream.destroy`, `stream.isDestroyed`, `fs.FileReadStream`, `fs.FileWriteStream`, `console.context`, `console.createTask`, `vm.createScript`, `url.resolveObject`, `zlib.codes`, `domain.active`, `domain.createDomain`, `events.init`, `events.usingDomains`, …

None of this is a classification decision; the list is the C11 cross-check input for the classification slices.

### Consistency with the oracle

Over the nine slice 1 fixture corpora (basic, events, membership, reads, aliases, signatures, unicode, errors, jail), every id the oracle emits with `--surface coverage/javascript-api-surface.txt` is a row of the committed surface. The basic fixture's TSV with the real surface is byte-identical to `expected.tsv`.

### Deviations from the approved design, and judgement calls

1. **`surface_javascript.py --node FILE`.** 03's declaration has no node path. The builder must run node by absolute path (C55), so the Makefile passes `$(NODE_BIN)/node`.
2. **`surface` prints a `#typings\t<ts>/<@types/node>` first line.** This is not in 03's Returns. It is the measured source of the surface's `# typings:` header (C54). `# node-runtime:` is `node --version` under the allowlist, checked equal to v26.7.0.
3. **T6's `NODE_OPTIONS=--require=x`.** With no file `x`, node exits 1 before `jsmap.js` runs (measured). The test uses an existing, empty preload, and then the guard gives exit 3.
4. **Member names are percent-encoded like event keys (C40 extended).** String-literal member names gave ids such as `http2.IncomingHttpHeaders.:authority`, `globalThis.NodeJS.RequireExtensions..js`, `globalThis.RegExp.$&` and `process.BuiltInModule.node:assert` (103 ids on 26, events aside), which split wrongly and hold glob or rule-id characters. The fix is in the shared `idRule`, so oracle ids encode the same way. No slice 1 fixture changes.
5. **Module objects (C60 extended).** A var that is its module's `export =` or `export default` target is the module object:
   - Examples: 22's `const path: path.PlatformPath`, 26's `var cluster: cluster.Cluster`, and 22/24's `const cluster: Cluster; export default cluster`.
   - Its id is the bare module name, never a row or a site.
   - The members of its type, its inherited members and its events are module-level: `path.join`, `cluster.fork`, `cluster.on`, `cluster.event:fork`. Without this, 22 gave `path.path.join` and 26 `cluster.cluster.fork`.
   - In the oracle, an id without a `.` is skipped as a module-object read (C60). This changes 26 oracle ids for `cluster` and `console`. No slice 1 fixture uses them.
6. **`returns=`/`type=`** list only the ids of `@types/node` classes and interfaces the declared type names.
   - Unions and intersections are flattened, type aliases resolved, and `Promise<T>` read as T, so `fs/promises.readFile` gives `returns=globalThis.Buffer` (C33's producers).
   - Lib types, primitives and the row's own id are left out.
   - `bases=` lists every pinned base, lib included, with type aliases resolved (`cluster._Worker` → `cluster.Worker`).
7. **One row per id:**
   - A top-level declaration counts only under its symbol's id. The global `interface URL` beside `var URL` gives nothing; the var gives `global=URL` on `url.URL` (C67 (2), C73).
   - An interface merges into the value under its id (C67 (3)). 22's `crypto.webcrypto.CryptoKey` property beside `interface CryptoKey`, and 26's `cluster.Worker` class beside its namespace interface, are one row each.
   - A static and an instance member under one id make one row with `static-mixed` (C72; 19 rows, `globalThis.Buffer.compare` among them).
   - Two values of one side from different symbols are printed twice, and the merge refuses them (C61). The real typings have none.
8. **Flags (C77 with C87 N2).**
   - On one line, a row never writes the flag its own kind implies: a class is not written `constructible`, a function or method not `callable`.
   - In the merge, a row whose kind never changed writes the union of the lines' written flags.
   - A row whose kind changed also counts each line's implied flag. That is what gives T71's `fs.statSync` `callable` and the class-then-function name `callable;constructible`. `path.join` (method → function) therefore writes `callable`.
9. **Alias paths (C73)** come from each built-in module's value exports (`getExportsAndPropertiesOfModule`).
   - The walk follows one namespace level (`fs.promises.readFile`, `path.posix.join`).
   - A module that only re-exports (`path/posix`) gives its first-level names only.
   - Type-only exports and paths that are themselves ids are left out.
   - So `path.join` carries `aliases=path.posix.join,path.win32.join,path/posix.join,path/win32.join`: C73's two, plus the two module spellings the typings declare.
10. **C32's fold**, read as: a 22/24-only event `C.event:k` whose class C, in 26, has an ancestor (by 26's `bases=`) declaring k is that ancestor's event, and it gets no row. An event with no such ancestor keeps `removed=`.
11. **`undici-types` is not a line's typings.** In 22/24 it is installed inside `types-node-22/node_modules/`. Counting it, and walking the file-local `declare namespace` blocks of its module files, gave spurious `globalThis.Dispatcher…`, `globalThis.Agent…` rows: the item count fell from 18,362 to 17,098 when both were fixed. In a module file only `declare module "…"` and `declare global` are walked.
12. **Kinds outside the closed set.**
    - The two enums of 26 (`ffi.types`, `quic.…cc`) are `variable` rows with `property` members.
    - A type alias gives no row; the members of an object-literal alias do.
13. **`deprecated` column:** the first line on which every declaration of the id is `@deprecated`.
14. **Runtime-only known names:** an export counts as known when it is an id, an alias path, or the head of either. `crypto.constants` is a namespace whose members are rows, and `fs.promises` heads `fs.promises.readFile`.
15. **TDD order.** `surface` was written before T1–T5, T69a and T70a, as one walk. Their reds were taken against HEAD's `jsmap.js` (exit 2, usage), and each feature was then mutated in turn: 8 mutants, 6 killed at first. The two survivors (the implied-flag filter and the module-object rule) led to two added T1 rows, and both were then killed.

    The merge and the Makefile tests were written first and seen red. The T19 fold, the T20 namespace-head case, the cluster events and the T2 segment property each came from reading a real run, and each was added red first. `tdd-slice-2.md` has one line per cycle.
16. **Typecheck.** The pinned `tsc --noEmit --allowJs --checkJs --types node --strict false` on `jsmap.js` exits 0, as for HEAD. TypeScript 6 defaults to `strict`, under which HEAD already reports 132 implicit-`any` errors, so slice 1's check was non-strict too. There is no Python typechecker (slice 2's prerequisites).
17. **C91's cost.** A new Java test module must now be added to `JAVA_TEST_MODULES` by hand. T47 compares that list with `tests/tools/test_*java*.py` minus the JS modules, so a missed module fails `make js-test`.

### Checks run

- `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_jsmap` (now 43 tests), `tests.tools.test_surface_javascript` (12) and `tests.tools.test_regress_javascript` (3), after each cycle.
- `node --check` and the pinned `tsc` (deviation 16) on `jsmap.js`: exit 0.
- `make surface-javascript` twice: identical files.
- The oracle on the nine fixture corpora with the committed surface (above).
- `make js-test` and the regress snapshot, below.

## Invariant dispositions (C86)

None deferred to slice 2: the three slice 1 invariants keep their existing-check lines (slice-1.md), and slice 2 adds no invariant row.

## Reviews

- code-review: SHIP at cb5eecf, with two MINOR items, both fixed by the main agent after review: the canned-runs README named `run_jsmap` for the stub, which is `run_node`; and T15b's polluted-environment test had no observed red, so its tdd line now records the reviewer's mutant red (`guard()` only in oracle mode: `runtime` exits 0 where the test expects 3). The reviewer reran the oracle from base and head over all nine slice 1 fixture corpora, with both surfaces: all 18 output pairs are byte-identical, so deviations 4 and 5 change no slice 1 oracle id. Advisory, not applied: `since = min(since, first)` in `merge()` never changes a value; C75 drops (2 ids) are not counted on stderr. Open judgement call (deviation 13): `deprecated` keeps the first line that marks an id, so `crypto.Hmac` and `events.listenerCount` read `node22` although 26 does not mark them.
- qa (sf-verification): VERIFIED at 8cee73b. Witness blocks (1) and (2) and the three JS test modules were rerun; the regress clause rests on the main agent's run on cb5eecf (exit 0, 3 `exit=0`, 18 sha256, empty diff). QA names four deviations that change an approved 03 contract and are recorded here only, not in a C-row: 1 (`surface_javascript.py --node FILE`), 2 (`surface` prints a `#typings` first line), 4 (member names percent-encoded like event keys, extending C40) and 5 (a module object's members are module-level, extending C60 to `export default`). They are put to the user at the slice 2 presentation.
- user: slice 2 accepted on 2026-10-09 ("continue" at the slice 2 presentation), with deviations 1, 2, 4 and 5 and the deviation 13 call as recorded here.
