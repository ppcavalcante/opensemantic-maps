# Slice 8: generator shape fixes for the measured miss classes (C99 (3), C100)

## Engineering

### What was built

All in `build/lang/javascript.py`; nothing outside row 8's files changed.

- **(e) Module-object members.** `_join` returned `head.` for an empty path, so a member of a module object was written `$M..fork(...)` and `require($S)..fork(...)`. The engine refused these rules (`Rule parse error … Invalid pattern for TypeScript … $M..fork(...)`). The fixtures had the same `ns_cluster..fork` text. `_join` now returns the head alone when the path is empty.
- **(f) Default and `export =` imports.** `EXPORT_EQUALS` is a hand list, cited from the typings (the same in @types/node 22.20.5, 24.19.1 and 26.6.4). It names the value each `export =` module exports: `assert.assert`, `assert/strict.strict`, `events.EventEmitter`, `module.Module`, `stream.Stream` and `test.test`.
  - That value gets the module's own `ns` and `inline` spellings with an empty path: `$M(...)` under `import $M from M`, `import * as $M from M` or `$M = require(M)`, plus `require(M)(...)`.
  - The object-valued `export =` modules (path, console, cluster, process, constants, path/posix, path/win32) already reach their members through the module object.
- **(g) CommonJS member aliases.** The `destr` and `destr-ns` spellings also take `const|let|var $F = require($S).head;` and `… = $M.head;` (`_destructured(…, alias=True)`).
  - Only an id whose uses are all calls or `new` takes them (`_alias_ok`). A member's owner always takes them, because the alias line is no use of the member.
  - The fixtures write `var _d = require('m').head;` and `const _e = ns_m.head;`.
- **(h), (j), (k) A receiver the file makes: a new `ctor` via.** The schema already lists `ctor` ("values returned by functions yielding T"). `VIA` is now `("typed", "import", "var", "ctor")`, and `ctor` is last, so every existing branch keeps its place.
  - `Index.makers(types)` lists the one-expression makers of a receiver type, by kind:
    - a module's class (`new`);
    - a module's function, or a method of its module object (`call`, e.g. `fs.createWriteStream`, `cluster.fork`);
    - a global constructible value (`gnew`, `AbortController`);
    - a global function (`gcall`);
    - a method of a global value (`static`, `Buffer.from`).
    Each maker comes with its `global=` name and its alias paths. A method of a module's class is no maker.
  - `Index.hops(types)` gives the properties that hold a receiver (`AbortController.signal`, `ChildProcess.stdout`), with their owners and the owners' subtypes.
  - `producer_patterns` writes each maker kind with its name in a `$PN` metavariable-regex:
    - `$M.$PN(...)` under the namespace guard;
    - `$PN(...)` bare, under its own binding from the module: `import { $PN }`, `import { $PN as $PA }`, `{ $PN }` or `{ $PN: $PA }` from `require($S)`, or `$PA = require($S).$PN` (rework finding 1; it was C33's file-level import guard);
    - `require($S).$PN(...)`;
    - `new` variants of the first two;
    - global makers with no guard.
  - Each maker gives two branches per use form. The bound branch is `$V = <maker>; … $V.m` (a `pattern-inside`), and no other assignment to `$V` comes between (rework finding 2). The chained branch is `<maker>.m`. Each also has a hop variant, `$V.$HP.m` or `<maker>.$HP.m`.
  - Fixtures write one maker of each kind, through `ns_<module>` or the global name, both bound (`const _b = …; _b.m(…)`) and chained. `name_hits` gained two matcher kinds:
    - a member on `_b` where the body's `const _b =` line writes one of the entry's makers;
    - an entry's own `ns_<module>` spelling, so a maker line that is also another entry's call is annotated.
- **(i) `import.meta`.** `HELD = {"globalThis.ImportMeta": ("import.meta",)}`. `global_chains` adds it, so the `var` form reaches `import.meta.dirname` and `import.meta.url` as it reaches `process.stdin`. ImportMeta is declared at lib.es5.d.ts:629 and extended at @types/node 26.6.4 web-globals/importmeta.d.ts:6.
- **(l)** Nothing was built. T87 pins that no point is given.
- The module docstring lists the new forms.

C33's producer guard and C98 stand. No name-only member form was added. The `ctor` forms need the maker on the receiver's binding in the same file. Receivers with no producer in the file stay out.

### The classes

class (e): reached
class (f): reached
class (g): reached
class (h): reached
class (i): reached
class (j): reached
class (k): reached
class (l): out of reach — the callee is bound by a re-export in another file (`export { unlink as unlinkPromise } from 'node:fs/promises'` in b.ts, called in a.ts), which a one-file pattern cannot read; T87 pins no `fs/promises.unlink` point in a.ts, and its c.ts control (the same call on a direct import) gets one

Each class is reached on its test row: T77, T78, T79, T83, T84, T85 and T86. The diagnostic run below checks it on its named corpus line. (k)'s named line is verdaccio `storage.ts:381`, `new PassThrough()`, re-pinned by C104 (user answer Q23): `stream.PassThrough.emit` `ctor` is 20/20 admitted on that file (storage.ts:381/529/994/1482 `new PassThrough()`). The earlier named line, `storage.ts:396`, is a recorded C98 limit (Limits 1): its receiver is made in another package.

### Rule count

- `maps/javascript.yaml`: 11 rules in 3 role files and 6 fixture files, before (adddbde) and after. The map is unchanged.
- Rule text: `poi-propagator.yaml` 13,232 → 15,908 bytes, `poi-sink.yaml` 8,997 → 15,337, `poi-source.yaml` 32,602 → 54,092. After the rework: 15,908 (unchanged), 22,915 and 77,878 bytes (`wc -c`), 85,337 → 116,701 in all.
- Branches over every surface id in both variants (feasibility-js.py `every_id`, no corpus): 228,939 at adddbde → 317,077 now (+38.5%). Shape defects stay at 0. The `families` split adds up to `shapes` for every id (0 refused), and `ctor` is its own family (8,146 ids, 2,840 `+w`).

### Deviations

1. **`ctor` joins the default `VIA`, beside `import`.** `test_JS_T86_default_via_keeps_the_import_form` pins it (rework finding 4). A default-via entry still gets C33's name-only import form. So `other.on('data')` on a project object, in a file importing a producer module, is still a point under default via. The precise receiver form is the separate `ctor` family. T85 and T86 assert their negatives under `via: [ctor]`, and the feasibility script scores `ctor` as its own pair. Classification picks `via:` per entry, as Java's `via: [typed]` entries do. Dropping `import` from the default would lose the receivers no one-file maker reaches: callback parameters (HANDED_OUT) and function parameters. That is a decision for the user, not for this slice.
2. **Hand lists.** `EXPORT_EQUALS` and `HELD` are hand-written from the typings, as `HANDED_OUT` is. The surface records neither `export =` nor what holds an ImportMeta, and changing the surface is outside row 8's files.
3. **Maker names are matched across the producing modules, not paired.** `$M.$PN(...)` takes `$M` bound to any producing module and `$PN` any maker name. A bare maker is tied to its own binding (rework finding 1): the name it is called by must be imported or required from a producing module, as `$PN` or under an alias `$PA`. Which producing module, and which maker name of that kind, is still not paired: `import { createReadStream as mk } from 'fs'` makes `mk(p)` a maker of every type some producing module's function returns. A hop pairs any holding property with any hop owner's maker.
4. **The member alias is limited to call and `new` ids** (`_alias_ok`). On a read or write id, the alias line is itself a read, which the inline or namespace spelling already reports.
5. **Fixtures exercise one maker of each kind,** through `ns_<module>` or the global name. The bare and inline maker branches are checked by hand tests: T86's `new PassThrough()` under `import { PassThrough }`, and T79's `exec(c)` after `var exec = require('child_process').exec`. No generated fixture line exercises them.
6. **Reds.** T85 and T86 are red only against adddbde's generator (`ValueError: … via ctor not valid for javascript`; T86 also with HEAD's default via, where the import form names `other.on`). The `ctor` form was built in the T83 cycle. T87 and the second T79 test pin behaviour, and their red was not observed (tdd-slice-8.md).

### Limits

1. **`storage.ts:396` stays dropped, a C98 limit beside (l) (C104).** At verdaccio `storage.ts:391`, `remoteStream = proxy.fetchTarball(…)` comes from a method of `ProxyStorage`, which is imported from `@verdaccio/proxy`. So `remoteStream.on('data', …)` at :396 has no maker in the file. `stream.PassThrough.on` misses 7/7 (import 7/34 = 20.59%, dropped). The other six sites are `.on(…)` chained on `remoteStream`'s `.on(…)` results (486, 492, 505) or on a `stream` parameter (1438, 1447). This is C98's "receivers with no producer in the file", not a shape the generator lacks. C104 re-pinned (k) to `storage.ts:381`, a receiver the file builds.
2. **Per-id scoring and the class hierarchy.** Most `ctor` results that miss a same-id site are on the right object with a neighbouring id (diagnostic run, `scan-results/s8/off.py`):
   - `child_process.ChildProcess.stdout` fires where the oracle says `ChildProcessWithoutNullStreams.stdout` (spawn's overloads);
   - `stream.Writable.once` fires where the oracle says `fs.WriteStream.once`;
   - `stream.Readable.emit` fires where the oracle says `stream.PassThrough.emit`;
   - `readline.Interface.question` fires where the oracle says `readline/promises.Interface.question`.

   Feasibility scores each id alone, so a subtype without its own entry is a receiver (C34 (3)), and those pairs drop (`ChildProcess.stdout` `ctor` 3/5, `stream.Readable.on` `ctor` 5/7 on pm2). A map with entries for both ids would split them through `bind_entries`.
3. **Makers.** These are not makers:
   - instance methods returning the type, including `this` chains (`fs.createWriteStream(f).once(…).on('open')`, pm2 `Utility.js:176`);
   - an `await` of a promise-returning maker (`returns=` names the Promise);
   - module or global variables of the type (those are the `var` form);
   - a function re-exported through a project module (verdaccio `crypt3.ts:24`, `randomBytes` from `./crypto-utils`; as class (l)).
4. **Binding scope.** The bound form is `pattern-inside` `$V = <maker>; …`, so the use must follow the binding in its block. A field set in a constructor and used in another method is not reached.
   - Reassignment (rework finding 2). A use after `$V = <anything but the maker>` in the same block is no point. The guard is a `pattern-not-inside` over `$V = $VY; …` with the maker taken out by an equal-range `pattern-not`. The first form, `$V = <maker>; … $V = $VY; …`, also dropped the uses before the reassignment: the engine excludes by range containment (`Range_with_metavars.difference_ranges`), and that sequence's range starts at the maker.
   - Cost, probed on the fix: `let v = fs.createWriteStream(p); v.write(x); v = fs.createWriteStream(q); v.write(x); v = o; v.write(x); v = fs.createWriteStream(q); v.write(x)` gives points on the first two uses only. A re-make after a reassignment is lost, because the `v = o; …` range covers it.
   - A reassignment in a nested block, or a mutation that is no assignment (`Object.assign`, a callee), is not seen.
5. **Generic maker names.** Before the rework, a bare `$PN(...)` such as `get(…)` or `request(…)`, in a file importing `http`, was a maker by name, because the file guard was C33's. Code review probed `import fs from 'node:fs'; import { createWriteStream } from 'my-lib'; const w = createWriteStream(p); w.write(x)`, which gave `fs.WriteStream.write` under `via: [ctor]`. The bare form now needs the called name's own binding from a producing module (rework finding 1, T86 `test_JS_T86_a_bare_maker_is_tied_to_its_own_import`). What is left is Deviation 3's unpaired name. The diagnostic `ctor` pairs below (pm2 44/50, verdaccio 51/61, `+w` 9/11 and 11/11) were measured before the rework and were not run again.
6. **`export =` overlap.** `import events from 'events'; events.once(…)` is now both `events.once` and, through the owner spelling, `events.EventEmitter.once` (the static). They are one function at run time. Two mapped entries would give two points on the line.
7. **Rule size.** The branch count grew 38.5%. The diagnostic scan took 25.3 s (pm2) and 31.3 s (verdaccio) at load 10.65. `make check`'s and slice 9's run time are not measured here.

### Diagnostic feasibility run (diagnostic, not the slice 9 measurement)

This was one run, not the slice 9 measurement, and it changes nothing committed:

    .venv/bin/python docs/plans/js-map/evidence/feasibility-js.py --corpora pm2 verdaccio --surface coverage/javascript-api-surface.txt --out scan-results/js-map/feasibility-s8 --losses 40

- It ran 10:34:19–10:35:21 on 2026-10-11 (62.6 s), with exit 0. Load averages at the end were 10.65, 6.56 and 5.67.
- It used the script unchanged from slice 7, so it judges GO on the old line, not C99 (4)'s deciding ceiling. It printed `STOP`.

Printed lines (diagnostic):

    generated: 16082 of 17120 surface ids, 317077 branches (read and write forms); no form (C79): 1038 ids; language built-in ids: 2005; 0.9 s
    pm2 admitted ceiling: 79.73% (2902/3640)
    pm2 admitted ceiling without built-ins: 96.23% (2349/2441)
    pm2 form receiver-producer-imported: sites 90, admitted 62, ceiling 68.89%
    pm2 form event: sites 58, admitted 56, ceiling 96.55%
    pm2 shape ctor: pairs 50, admitted 44, results 167, on a site 143, sites credited 132
    verdaccio admitted ceiling: 57.68% (1314/2278)
    verdaccio admitted ceiling without built-ins: 72.42% (625/863)
    verdaccio form receiver-producer-imported: sites 174, admitted 146, ceiling 83.91%
    verdaccio form event: sites 24, admitted 10, ceiling 41.67%
    verdaccio form global: sites 182, admitted 142, ceiling 78.02%
    verdaccio shape ctor: pairs 61, admitted 51, results 244, on a site 187, sites credited 185
    verdaccio framework share: 5.31% (121/2278 sites; admitted 11)
    pm2 outside-surface ids: 0
    verdaccio outside-surface ids: 0
    shape defects: 0

The named corpus lines (`verdaccio.sites.tsv`, `pm2.sites.tsv`: id, form, file, line, class, status, crediting forms):

    assert.assert                          call  packages/config/src/config.ts                     98   es-import                   admitted  ns
    globalThis.AbortSignal.throwIfAborted  call  packages/api/src/v1/search.ts                     111  global                      admitted  ctor
    globalThis.Buffer.toString             call  packages/api/src/stage.ts                         357  global                      admitted  ctor
    globalThis.ImportMeta.dirname          read  packages/admin-cli/src/cli.ts                     21   builtin                     admitted  var,var+w
    fs.WriteStream.event:close             event packages/plugins/local-storage/src/local-fs.ts    277  event                       admitted  ctor
    fs.WriteStream.once                    call  packages/plugins/local-storage/src/local-fs.ts    277  receiver-producer-imported  admitted  ctor
    stream.PassThrough.on                  call  packages/store/src/storage.ts                     396  receiver-producer-imported  dropped
    fs/promises.unlink                     call  packages/plugins/local-storage/src/local-fs.ts    53   es-import                   no-result
    child_process.spawn                    call  lib/API/Containerizer.js (pm2)                    15   require                     admitted  destr
    cluster.fork                           call  lib/God/ClusterMode.js (pm2)                      59   require                     admitted  ns

These numbers are not comparable with feasibility-1.md's: slice 7 changed the oracle (sites per corpus 4,875 → 3,640 and 3,686 → 2,278). Seen in passing, and not a slice 8 class: `globalThis.process` misses 14/14 on pm2 (global+w 14/551). The rule still fires on the `process.env` qualifier reads that C101 took out of the sites. That is for slice 9's measurement. The rework fixes the rule side (finding 3); this run was not repeated.

### Checks run

- During the loop: single test methods of `tests.tools.test_lang_javascript.Slice8Shapes` (tdd-slice-8.md).
- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_javascript tests.tools.test_generate_javascript tests.tools.test_validate tests.tools.test_common`: `Ran 55 tests`, OK. `test_JS_T77_`, `T78_`, `T79_` (two), `T83_`, `T84_`, `T85_`, `T86_` and `T87_` are each `... ok`.
- `make generate`: exit 0 (`maps/javascript.yaml: 11 rules in 3 role files; 6 fixture files`). `git status --short rules tests coverage` shows only `rules/javascript/`, `tests/javascript/generated/` and `tests/tools/test_lang_javascript.py`. `coverage/javascript-coverage.json` is unchanged.
- `.venv/bin/python build/generate.py --check maps/javascript.yaml`: `generated output matches maps/`.
- The engine's rule-test harness over `rules/javascript/*.yaml` and `tests/javascript/generated/*`, as `tools/test-rules.sh` runs it: 6 ok, 0 failed, 0 rules with no `ruleid:` line.
- Not run by the implementer, per the brief: `make check`, `make js-test` and the regress snapshot. The main agent runs the witness.
- SMTC was not used: it is UNHEALTHY in this repository (sf-smtc-doctor 2026-10-09: `smtc search symbol` kills the daemon). The evidence is native reads, executed tests and pinned-engine scans.

### Rework after code review (FIX FIRST)

Code review at 11ee1b6 raised four MINOR findings. Each was fixed red first. The tdd lines are in tdd-slice-8.md, and all changes are in `build/lang/javascript.py` and `tests/tools/test_lang_javascript.py`.

1. **A bare maker was matched by name under the file-level import guard** (javascript.py:577 at 11ee1b6). `producer_patterns` now writes two bare branches per maker kind:
   - `$PN(...)` under `import { $PN } from $S`;
   - `$PA(...)` under `_bound_maker()`, which is `import { $PN as $PA }`, `{ $PN: $PA } = require($S)` (this also takes the shorthand `{ $PN }`), or `$PA = require($S).$PN`, each with `const`, `let` or `var`.

   Both branches keep the module regex on `$S` and the name regex on `$PN`. One finding came from the red run: `import { $PN as $PA }` does not match a plain `import { createWriteStream }`, hence the separate `$PN` branch.

   Test: `test_JS_T86_a_bare_maker_is_tied_to_its_own_import`. The review's probe gives no point, and `fs.createWriteStream(p).write(x)` in the same file still does. Every binding form gives its point. Limit 5 and Deviation 3 are updated.
2. **The bound form ignored reassignment** (javascript.py:839). `_bound(p, gp)` adds this to the `pattern-inside`:

       pattern-not-inside: {patterns: [pattern: "$V = $VY; ...", pattern-not: {patterns: [pattern: "$V = <maker>; ...", <maker guard>]}]}

   The planned `pattern-not-inside: $V = <maker>; ... $V = $VY; ...` was tried first and failed: it also dropped the use before the reassignment (tdd line). Test: `test_JS_T86_a_reassigned_receiver_is_no_longer_made`. The cost, a re-make after a reassignment, is in Limit 4.
3. **The global value read fired on a bare global head that qualifies a member.** For a value id's `global` spelling under the read or write form, `_not_qualifier(e)` adds `pattern-not-inside: <G>.$QP` and `pattern-not-inside: globalThis.<G>.$QP`.

   Test: `test_JS_T83_a_bare_global_qualifier_is_no_read_point`, on `globalThis.process`:
   - `process.env.HOME`, `process.on('exit', g)` and `globalThis.process.exit(1)` give no point;
   - `const p = process` and `g(globalThis.process)` stay points.

   `globalThis.Buffer` is `constructible` in the surface, so the generator gives it no read form, and `const B = Buffer` has no rule side to test. The test uses `const p = process` for the same case.

   Limit: the pattern cannot tell whether the member has a surface id, so `JSON.notAMember(x)` also gives no read point. The oracle keeps that read (04-slices.md, the qualifier reads row).

   The pm2 numbers (`globalThis.process` 14/551, `globalThis.console` 8/451) were not run again: feasibility runs are outside this rework's brief.
4. **Deviation 1 was prose only.** `test_JS_T86_default_via_keeps_the_import_form` pins it: with the default `via`, `other.on('data', cb)` on a project object, in a file importing `node:stream`, is a `stream.PassThrough.on` point. Its red was not observed on the tree, since it pins existing behaviour. It was observed on a mutant with `import` dropped from `VIA` (tdd line).
5. **A maker destructured from a module binding was no longer a maker** (MINOR, code review at d1cd5b8, new with finding 1's fix; javascript.py:572). `import fs from 'node:fs'; const { createWriteStream } = fs;` then `createWriteStream(p)` bound no maker, so `w.write(x)` gave no `fs.WriteStream.write` point; at 11ee1b6 it did. `_bound_maker` now also takes `{ $PN: $PA } = $M;` (which matches the shorthand) and `$PA = $M.$PN;`, each with `const`, `let` or `var`, with `$M` bound to the module by `_ns_guard()` (namespace or default import, or a require alias). The module regex on `$S` still applies.

   Test: `test_JS_T86_a_maker_destructured_from_a_module_binding`. Every form from an ES default import and from a require alias gives its point. The same names taken from a binding of 'my-lib' give none, and finding 1's 'my-lib' negative (`test_JS_T86_a_bare_maker_is_tied_to_its_own_import`) still passes.

   The class (k) context and Limits 1 now follow C104: (k)'s named line is `storage.ts:381` (`new PassThrough()`), and `:396` is a C98 limit. T86's test comment cites `storage.ts:5/381`.

   Checks for item 5:
   - `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_javascript tests.tools.test_generate_javascript tests.tools.test_validate tests.tools.test_common`: `Ran 60 tests`, OK, with the new test `... ok`.
   - `make generate`: exit 0. Only `rules/javascript/poi-sink.yaml` and `poi-source.yaml` changed; `.venv/bin/python build/generate.py --check maps/javascript.yaml` gives `generated output matches maps/`.
   - Rule text: 116,701 → 177,685 bytes (`wc -c rules/javascript/*.yaml`). `poi-propagator.yaml` is unchanged at 15,908; `poi-sink.yaml` went 22,915 → 37,657 and `poi-source.yaml` 77,878 → 124,120. The six new `_bound_maker` branches each carry `_ns_guard()`, and `_bound_maker` is repeated in every bound branch's reassignment guard.
   - The engine's rule-test harness over `rules/javascript/*.yaml` and `tests/javascript/generated/*`, as `tools/test-rules.sh` runs it: 6 ok, 0 failed, 0 rules with no `ruleid:` line.
   - Not run, per the brief: `make check`, `make js-test`, regress and the feasibility script.

Rework checks:

- Rule text: 85,337 → 116,701 bytes (`wc -c rules/javascript/*.yaml`). `poi-propagator.yaml` is unchanged at 15,908; `poi-sink.yaml` went 15,337 → 22,915 and `poi-source.yaml` 54,092 → 77,878. The growth is the reassignment guard, which repeats each maker and its guard inside every bound branch.
- The branch count over every surface id was not run again.
- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_javascript tests.tools.test_generate_javascript tests.tools.test_validate tests.tools.test_common`: `Ran 59 tests`, OK. The four new tests are each `... ok`.
- `make generate`: exit 0. Only `rules/javascript/poi-sink.yaml` and `poi-source.yaml` changed. `tests/javascript/generated/` and `coverage/` did not.
- `.venv/bin/python build/generate.py --check maps/javascript.yaml`: `generated output matches maps/`.
- The engine's rule-test harness over `rules/javascript/*.yaml` and `tests/javascript/generated/*`, as `tools/test-rules.sh` runs it: 6 ok, 0 failed, 0 rules with no `ruleid:` line.
- Not run, per the brief: `make check`, `make js-test`, regress and the feasibility script.

## Reviews and the main agent's witness

- code-review: round 1 FIX FIRST (MAJOR: class (k)'s named line `storage.ts:396` is C98 territory, settled by C104 (user answer Q23, Gate 4 approved 2026-10-11); four MINORs fixed in d1cd5b8); round 2 SHIP with one new MINOR (a maker destructured from a module binding), fixed in 8c480a9; round 3 SHIP. Round 3 timed the source rules on two verdaccio files: 0.18 s (adddbde) → 0.37 s (8c480a9); the every-id cost is slice 9's to measure.
- Witness at 8c480a9, 11:21–12:38 on 2026-10-11 (load averages about 5–6): (1) `make generate` exit=0, no generated file moved; `make check` exit=0, `Ran 475 tests … OK (skipped=113)`, rule tests `passed=98 failed=0 no-fixture=0`, about 69 minutes. (2) `make js-test` exit=0, both runs OK, 0 `test_JS_T` lines skipped, FAIL or ERROR; T77, T78, T79, T83–T87 and slice 5's rows ok. (3) `class (e)`…`(k): reached` once each, `class (l): out of reach — …` once. (4) Go/Python/Java generated files: `git diff --exit-code` exit=0.

- user: slice 8 accepted on 2026-10-11 ("continue" at the slice 8 presentation), with the deviations and Limits as recorded here; the default `via` keeps `import` beside `ctor` (Deviation 1).
