## Delivered

Every one of the 1,220 `globalThis:other` ids is now decided: 119 mapped, 1,101 excluded, 0 unreviewed. The whole map: 17120 symbols, mapped 226, excluded 3162, unreviewed 13732.

| group | what is mapped | label |
|---|---|---|
| process | `process.env`; `argv`, `argv0`, `execArgv`; `stdin`; `stdout`/`stderr`; `event:message` | source/env; source/cli-arg; source/ipc; sink/log-write; source/ipc |
| process calls | `dlopen`, `execve`, `emitWarning`, `loadEnvFile`, `getBuiltinModule`, `writeReport`; `umask`, `setuid`/`setgid`/`seteuid`/`setegid`/`setgroups` | code-eval, process-exec, log-write, file-read, reflection, file-write; config/permission |
| console | 13 methods (`log`, `error`, `warn`, `trace`, …), as `console.*` and `Console.*` | sink/log-write |
| CommonJS loader | `require` (re-decided), `module.require`/`paths`, `require.extensions`; `require.cache` | sink/code-eval; sink/reflection |
| fetch/WebSocket | `fetch`; `new WebSocket`, `new EventSource` | sink/net-outbound + source/network; sink/net-outbound |
| Web Crypto | `SubtleCrypto.*`, `Crypto.getRandomValues`/`randomUUID` | crypto: key-material, cipher, kdf, rng, signature, hash |
| Buffer/atob | `Buffer.from`, `atob`, deprecated `new Buffer` | propagator/copy |
| Storage | `getItem`, `key` | source/file-read |
| permission | `process.permission.has`; `drop` | guard/authz; config/permission |
| signals | 35 catchable signal events | entrypoint/event |

Labels: sink 46, source 9, entrypoint 35, crypto 19, config 7, guard 1, propagator 3. New role files: `rules/javascript/poi-{crypto,guard}.yaml`.

Generator changes under C133, each red first (`evidence/tdd-slice-16.md`; `tests.tools.test_lang_javascript` 44 tests OK):
- `build/lang/javascript.py` `_matchers`/`name_hits`: predict the engine's name resolution. A destructuring setup line (`const { env: _d } = require('node:process');`) reads the id, and a global member matches its namesake module's bindings (`assert(_x)` under `import { assert } from 'console'`).
- `Index.bind_entries` refuses `skip_literal` on a typed-only entry by id (`ValueError`), replacing an `IndexError` in `synth`.
- `Index.value_chains`: `require.main`, `process.mainModule` and `module.parent` now reach `module.require`/`paths`.
- `tests/javascript/poi-{sink,source}.{js,ts}`: 8 `// ruleid:` lines added for `process.stdout`, `process.stderr` and `fetch(u)`. No existing line changed.

## Proof

```diff
- pm2       map      oracle sites 185, found 179 -> 96.8%
+ pm2       map      oracle sites 973, found 967 -> 99.4%;  precision 100.0%
- pm2       +overlay oracle sites 185, found 180 -> 97.3%
+ pm2       +overlay oracle sites 973, found 968 -> 99.5%;  precision 100.0%
- verdaccio map      oracle sites 116, found  85 -> 73.3%
+ verdaccio map      oracle sites 159, found 128 -> 80.5%;  precision 100.0%
- verdaccio +overlay oracle sites 116, found 115 -> 99.1%
+ verdaccio +overlay oracle sites 159, found 158 -> 99.4%;  precision 100.0%
```

pm2's 788 new sites come from mapping console and process (`console.log` 300, `Process.env` 176, `console.error` 142, `Process.stdout` 62, …). Every new site is found map alone. The misses are the earlier slices'. No slice 16 id has a miss.

All 63 pm2 `source-sink` functions were read by hand, and verdaccio has none. The label review found that 34 of them pair a source with log-write sinks only. Some examples:
- `lib/Common.js:515` Common.log: no flow. The `PM2_SILENT` flags only gate the `console.log`.
- `lib/API/UX/helpers.js:170` openEditor: real flow. `VISUAL`/`EDITOR` become the spawned binary.
- `lib/Common.js:359` resolveNodeInterpreter: real flow. `NVM_DIR` builds the shell string run by `execSync`.
- `lib/API/pm2-plus/PM2IO.js:341` open: real flow, checked first. `SUDO_USER` is checked against a regex and then passed to `execFile`. The inline regex is no guard id.
- `lib/ProcessContainerForkBun.js:1`: by design. `require(process.env.pm_exec_path)` loads the app script.

Direct witness at 874d098:
- `RULE_TEST_SECONDS=300 make check` exit 0: 565 tests OK, rule tests `passed=148 failed=0`, 0 timed out, slowest JS pair 2.36 s.
- `make js-test` exit 0: 189 and 131 tests OK.
- The regress diff printed nothing (18 sha256).

Reviews:
- code review: FIX FIRST, then SHIP.
- security: CLEAR twice.
- label review: FIX FIRST, then SHIP.
- QA: VERIFIED. Its one MINOR, the via split (58/57/4 corrected to 57/57/5), was fixed after the verdict.

## Judgement calls (C124)

Confirm or correct each one by number. `[!]` marks the flagged calls.

1. [!] `process.stdout`/`stderr` are sink/log-write on the handle, and stdio members are excluded. Cost: every handle reference is a point, `isTTY` and `columns` included (62 + 8 pm2 sites).
2. [!] 13 console methods are sink/log-write, and `count`, `time`, `group`/`groupEnd`, `clear` and the like are excluded. Cost: pm2's 442 console sites make most of its 63 source-sink functions.
3. [!] `process.env` is source/env, `[var, typed]`, and reads and writes are both points. Cost: `process.env.FOO = x` is a source point, and `const { env } = process` gets none.
9. [!] `require.cache` is sink/reflection, `require.extensions` sink/code-eval; `require.main`/`resolve` are excluded. Cost: reads of the cache are points (pm2 1), and `require.main === module` is no cli-main point.
10. [!] `process.getBuiltinModule` is sink/reflection with `skip_literal: [0]`. Cost: a computed built-in name is reflection, not code-eval.
13. [!] `Buffer.from`, `atob` and the deprecated `new Buffer` are propagator/copy. `Buffer.from` is `[typed]` after 5 verdaccio over-matches. `btoa` and `Buffer.write` are excluded. Cost: array copies are points, and `buf.write(s, 'base64')` gets no point.
14. [!] `Storage.getItem`/`key` are source/file-read, and `setItem`/`removeItem`/`clear` are excluded. Cost: `sessionStorage`, which is in memory, gets the same point.
4. `argv`, `argv0` and `execArgv` are source/cli-arg. Cost: `process.argv = …` writes are points.
5. `process.stdin` is source/ipc on the handle. Cost: the point is at the handle, not at the data.
6. The 35 catchable signals are entrypoint/event, and `SIGKILL`/`SIGSTOP` are excluded. Cost: `SIGWINCH`/`SIGCHLD`/`SIGPIPE` handlers are entrypoints too.
7. `process` `event:message` is source/ipc, and `send`/`disconnect`/`channel`/`connected` and the lifecycle events are excluded. Cost: a message the child sends gets no point.
8. The CommonJS loader rows agree with slice 15's. `NodeModule.require` is `[typed]` with no `skip_literal`. Cost: a literal specifier on a `NodeModule` value is a point.
11. `fetch` is both net-outbound `[0, 1]` and source/network. `new WebSocket`/`EventSource` are net-outbound. `Request`/`Response`/`Headers`/`FormData` are excluded. Cost: response bodies and WebSocket messages get no point.
12. Web Crypto members are mapped here, though slice 20 owns their parents. Cost: slice 20 must label the parents the same way or give a `differs:` reason.
15. Timers and `process.nextTick` are excluded. Cost: none for code-eval, and entrypoint/scheduled stays unused.
16. `permission.has` is guard/authz, and `drop` is config/permission. Cost: the model is opt-in, and neither corpus uses it.
17. `ProcessReport.writeReport` is sink/file-write, and its settings are excluded. Cost: the report path set through settings has no point, and `getReport()` is no source.
18. `process.loadEnvFile` is sink/file-read only. Cost: it is no source/env point itself.
19. `emitWarning` is log-write, `dlopen` code-eval `[1]`, `execve` process-exec, `umask`/`set*id`/`setgroups` config/permission, and `kill`/`chdir`/`exit`/`cwd` excluded. Cost: `umask()` with no argument, a read, is a point.
20. `Global.URL`/`URLSearchParams` are excluded. Cost: `new global.URL(x)` may be labelled apart from `url.URL` (slice 18).
21. The NodeJS and WHATWG stream interfaces, Blob and File are excluded. Cost: if slice 18 or 22 maps a parent, C34 (2) flags the row.
22. DOM-style events, `EventTarget`, `AbortController` and the listener types are excluded. Cost: `addEventListener` callbacks are no entrypoints.
23. `__dirname`, `__filename`, `exports`, `import.meta.*`, `global` and the whole `process` read are excluded. Cost: none measured.

## Limits

1. Inherited rows are decided before their parents' slices (Web Crypto: 20; stdio streams: 18 and 22; Blob/File and WHATWG streams: 22; `CryptoKey`: 20).
2. Writes are points: `process.env.X = v`, `process.argv = …` and every stdout/stderr reference.
3. The var form starts at the bare `process`, so `globalThis.process.env` and destructuring from the bare global get no point.
4. The engine conflates the CommonJS `module` with the `module` built-in, and the fixtures pin it.
5. WebSocket messages and fetch Response bodies and headers are not surface ids.
6. No corpus measures Web Crypto, Storage, WebSocket, EventSource, atob, dlopen, execve, the permission calls, `require.extensions`, `module.require`/`paths` or most console methods and signals. Fixtures only.
7. The namesake and destructuring predictions can silently turn a decoy into another entry's positive.
8. A global rule whose head names a module also fires on that module's bindings (wrong for `module`).
9. A local `process` binding or parameter gets the var form's points.
10. `value_chains` builds chains without the `IDENT`/`RESERVED` guard. Today all 65 are identifiers.
11. `value_chains` gives `Crypto.subtle`, `Navigator.locks` and bare `crypto` chains to owners slices 20 and 23 will re-decide.

## Next

Slice 17, classification of files (`fs`, `fs/promises`, `path`, `vfs`, `sqlite`; 1113 ids). Per C124, it waits on your answer to judgement calls 1–23.

## Recommendation

Continue. Every witness passes, precision is 100% on both corpora, the regress diff is empty, and all 63 source-sink functions were read. Calls 1, 2 and 3 decide how noisy pm2's intersections are. Calls 9, 10, 13 and 14 set labels that no other language has fixed.

Status: slice 16 is complete, and its proof line is in 00-status.md (0436bcf). Slice 17 is next. Answering "continue" confirms judgement calls 1–23 as recorded. A correction should name the call number.

Sources: evidence/slice-16.md (Counts, Recall, Judgement calls, source-sink hits read, Label review, Deviations, Limits, Rework 1, Direct witness, Reviews); evidence/tdd-slice-16.md; 04-slices.md row 16, C133; 00-status.md; show-me-slice-15.md (slice 15 recall).

Continue to slice 17, or re-steer?
