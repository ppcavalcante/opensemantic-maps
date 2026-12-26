## Delivered

Every one of the 2,160 code-execution ids is now decided: 100 mapped, 2,060 excluded, 0 unreviewed.

| package | ids | mapped | excluded |
|---|---:|---:|---:|
| child_process | 503 | 26 | 477 |
| cluster | 101 | 11 | 90 |
| ffi | 115 | 34 | 81 |
| inspector | 729 | 2 | 727 |
| inspector/promises | 62 | 1 | 61 |
| module | 102 | 6 | 96 |
| process | 130 | 0 | 130 |
| repl | 106 | 4 | 102 |
| sea | 5 | 0 | 5 |
| vm | 141 | 12 | 129 |
| wasi | 17 | 3 | 14 |
| worker_threads | 149 | 1 | 148 |
| **total** | **2,160** | **100** | **2,060** |

- `maps/javascript.yaml`: 100 entries (106 labels) and 167 exclusions (85 exact ids, 82 globs). The seed entry `child_process.exec` stays sink/process-exec, now with args `[0, 1]` and no `skip_literal`. New role files `rules/javascript/poi-{config,entrypoint}.yaml`. Labels: sink reflection 30, code-eval 29, process-exec 19, file-write 2, file-read 1; source ipc 21; entrypoint rpc 1; config permission 3.
- `build/lang/javascript.py`: `FIXTURE_ITEMS = 10` splits the generated fixtures. The reason: the engine drops every match of a file over its 10,000-match per-file cap. `poi-sink/01.js` measured 15,107 and printed `Too many matches`, with 0 findings. At 10, the largest file is 1,866 (`poi-sink/03.js`), 19% of the cap.
- `render` keeps an entry's `ok:` decoys only in a file where it has a `ruleid:` line, because a `.js` file with only `ok:` lines fails ("rule id mismatch", "No unit tests found"). Tests: `FixtureSplit` 1–3.
- C131, `tests/tools/test_feasibility_javascript.py` T50: the expected role list is now read from the committed `rules/javascript/poi-*.yaml`, so it no longer pins three roles.

## Proof

```diff
- pm2       map      TOTAL oracle sites 135, found 135 -> recall 100.0%; precision 100.0%
+ pm2       map      TOTAL oracle sites 185, found 179 -> recall 96.8%;  precision 100.0%
- pm2       +overlay TOTAL oracle sites 135, found 135 -> recall 100.0%; precision 100.0%
+ pm2       +overlay TOTAL oracle sites 185, found 180 -> recall 97.3%;  precision 100.0%
- verdaccio map      TOTAL oracle sites 114, found  85 -> recall 74.6%;  precision 100.0%
+ verdaccio map      TOTAL oracle sites 116, found  85 -> recall 73.3%;  precision 100.0%
- verdaccio +overlay TOTAL oracle sites 114, found 113 -> recall 99.1%;  precision 100.0%
+ verdaccio +overlay TOTAL oracle sites 116, found 115 -> recall 99.1%;  precision 100.0%
```

pm2's 50 new sites are all slice 15 ids. verdaccio's 2 new sites are `execFile.__promisify__` at `env-info.ts:14`, which only the overlay reaches. pm2 misses: `ForkMode.js:128/158/191` stdout/stderr (both), `ForkMode.js:226` (map alone), `ClusterMode.js:70` (both). Each is a maker bound inside a `try`.

The 6 pm2 `source-sink` functions were read by hand. Each is a real co-location with no flow into the sink:
- `lib/API/Version.js:246` exec: runs the post-update command and collects that child's own output.
- `lib/Client.js:209` launchDaemon: spawns the daemon, and the source is its ready message, only debug-logged.
- `lib/God/ForkMode.js:88` (+overlay only): the managed app's IPC `msg.type` names the `God.bus` event it is re-emitted as. It does not reach the spawn.
- `lib/TreeKill.js:7`: a `parseInt`-checked pid and a constant `ps`; the stdout is parsed into pids for `process.kill`.
- `lib/binaries/DevCLI.js:42` postExecCmd: runs the `--post-exec` option and mirrors the child's output.
- `lib/tools/sexec.js:8` _exec: pm2's shell helper, which pipes the child's own output to the terminal.

Witness run 2 at 39ed7b4:
- `RULE_TEST_SECONDS=300 make check` exit 0: 560 tests OK, rule tests `passed=126 failed=0`, 0 timed out, slowest JS pair 1.27 s.
- `make js-test` exit 0, T50 ok.
- The regress diff is empty (18 sha256).
- Witness run 1 had failed on T50 alone; C131 reopened Gate 4 and Rework 3 fixed it.

Reviews:
- code-review: SHIP.
- security: CLEAR.
- label review: FIX FIRST, then SHIP.
- QA: VERIFIED, with two info notes: the plan-state files are not named in row 15's cell, and the `vm.Module.evaluate` note says "abstract" where `vm.d.ts:699` declares a class with no constructor.

## Judgement calls (C124)

Confirm or correct each one by number. `[!]` marks the flagged calls: 1, 2, 4, 5 and 6.

1. [!] `ChildProcess.send`/`cluster.Worker.send` are excluded; `ChildProcess.stdin` is process-exec. Cost: `child.send({cmd: x})` gets no point.
2. [!] `cluster.fork` is sink/process-exec. Cost: every cluster start is a point, even with a constant env (pm2 1).
3. `exec.__promisify__`/`execFile.__promisify__` are mapped. Cost: map alone always misses them (verdaccio 2 sites).
4. [!] `inspector.Session.post` (both modules) is sink/reflection, `[ctor, typed]`. Cost: a `code-eval` query misses `post('Runtime.evaluate', …)`. The reviewer's alternative is a second label, code-eval on args `[1]`, which would make pm2's 4 profiling posts code-eval points.
5. [!] `inspector.open` is both entrypoint/rpc and sink/code-eval. Cost: two points per call; `entrypoint − guard` lists it with no guard that could apply.
6. [!] The six stdio redeclarations of `ChildProcessByStdio`/`ChildProcessWithoutNullStreams` are `[typed]`. Cost: 4 +overlay sites on pm2. The other choice costs 2 over-matches and triple points.
7. `vm.Script.runIn*`, `WASI.start/initialize` and `SourceTextModule`/`SyntheticModule.evaluate` are `[ctor, typed]`; `vm.Module.evaluate` is `[typed]`. Cost: an instance made in another function gets no point.
8. `ExecException.stdout/stderr` are `[typed]`. Cost: `exec(cmd, (err) => use(err.stderr))` is unseen.
9. The `event:message`/`event:line` entries are `[ctor, typed]`. Cost: `ForkMode.js:226` map alone and `ClusterMode.js:70` are missed.
10. A child's IPC message is source/ipc only, with no deserialize. Cost: a `deserialize` query does not list IPC listeners.
11. `child_process.*Options*` are excluded. Cost: options built field by field elsewhere get no point of their own.
12. `exec`/`execSync` have no `skip_literal`. Cost: constant commands are points.
13. `ClusterSettings.execArgv` uses the default via; `exec/args/cwd` are process-exec and `uid/gid` config/permission, `[typed]`. Cost: `cluster.settings.exec = x` gets no point; reads of `execArgv` are points too.
14. `module.Module.require` is code-eval with `skip_literal: [0]`; `Module.paths` is code-eval `[ctor, typed]`. Cost: reads of a made Module's `paths` are points.
15. `module.register`/`registerHooks` are code-eval with no `skip_literal`. Cost: constant hook registrations are points.
16. `module.enableCompileCache` is file-write; `flushCompileCache` is excluded. Cost: a flush is no point, though it writes.
17. `module.wrap`, `stripTypeScriptTypes` and `createRequire` are excluded. Cost: `req(x)` from `createRequire` gets no point.
18. `vm.SyntheticModule.evaluate` is code-eval (C34 (2)). Cost: a code-eval point where no code text is run.
19. `vm.createContext` and `codeGeneration: {strings: false}` are excluded. Cost: `sink − guard` cannot see a context that forbids string eval.
20. `wasi.WASI` is config/permission; `start`/`initialize` are code-eval. Cost: the point is on the run, not on `WebAssembly.compile`/`instantiate` (slice 21).
21. `repl.start`/`new repl.REPLServer` are code-eval, `setupHistory` file-read and file-write, `event:line` source/ipc. Cost: a custom `eval` is not marked.
22. ffi: `dlopen`/`DynamicLibrary` and the symbol lookups are code-eval; the raw-memory functions are reflection; `registerCallback` is excluded. Cost: 28 reflection entries that no corpus measures.
23. `worker_threads.Worker` is code-eval; all messaging ids are excluded. Cost: data a worker receives is no source.
24. `sea.*` is excluded as packaged data (C85). Cost: no file-read points.
25. `inspector.console.*` and the `Network`/`DOMStorage` report functions are excluded. Cost: a log-write query does not list them.
26. `child_process.fork` is process-exec only, not code-eval. Cost: a `code-eval` query misses `fork(modulePath)`.
27. The spawn calls carry no config/permission for `uid`/`gid` (like Python's `subprocess.Popen`). Cost: a `config/permission` query misses `spawn(cmd, args, {uid: 0})`.

## Limits

1. Inherited rows (`module.Module.*`, the readline members of `repl.REPLServer`, the EventEmitter members) are decided before their parent's slice (16, 23, 22).
2. `name_hits` does not predict name resolution through a named import or destructuring; a later fixture's `incorrect lines` will name it.
3. `__promisify__` is overlay-only.
4. No corpus measures `vm` beyond `runInThisContext`, `worker_threads.Worker`, `module`, `repl`, `ffi`, `wasi` or `inspector.open`; fixtures only.
5. The ctor form needs the maker and the use in one block.
6. A fixture file made only of `[typed]` entries would leave a `.js` file with no annotation; no slice 15 file is in that case.
7. Pruned `ok:` decoys disappear silently, so an entry loses its negative checks in the other extension.

## Next

Slice 16, classification of the globalThis ids that are not language built-ins (C128 (3)). Per C124, it waits on your answer to judgement calls 1–27.

## Recommendation

Continue. Every witness passes, precision is 100% on both corpora, the regress diff is empty, and all 6 source-sink functions were read. Calls 1, 2, 4, 5 and 6 are the ones to check. Call 4 has a reviewer alternative to choose from.

Status: slice 15 completed, and its proof line is in 00-status.md (cdf748c). Slice 16 is next. Answering "continue" confirms judgement calls 1–27 as recorded. A correction should name the call number.

Sources: evidence/slice-15.md (Counts, Recall, Judgement calls, source-sink hits read, Label review, Deviations, Limits, Reworks 1–3, Direct witness runs 1–2, Reviews); 04-slices.md row 15, C131; 00-status.md.

Continue to slice 16, or re-steer?
