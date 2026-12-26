# js-map feasibility round 2 (slice 9, C99 (4))

The one measured run of `docs/plans/js-map/evidence/feasibility-js.py` on pm2 and verdaccio. The main agent ran it on 2026-10-12, 03:07–03:11 (215 s, exit 0), with the Slice 9 witness command:

    feasibility-js.py --corpora pm2 verdaccio --surface coverage/javascript-api-surface.txt --out scan-results/js-map/feasibility

Its full stdout is `/tmp/js-feasibility-2.txt`, and its other outputs are in `scan-results/js-map/feasibility/`. The hash commit fixed the inputs before the run: the script's sha256 and the built-in id list (C99 (4)).

run base: 682c04d51126ff64de5492061e83ef3e257d17ff
script sha256: dbb3c86b1171f89c2f69fc4c941d7bce62164b31e8b1d8c09905d4352490814f

Verdict: STOP

The run printed `STOP`. Both corpora have 0 outside-surface ids, and there are 0 shape defects over every generated rule. pm2's deciding ceiling is above the 90.0% bar and verdaccio's is under it. GO needs both corpora at or above the bar (C99 (4)), so the verdict is STOP on verdaccio's ceiling alone.

## Summary

| corpus | deciding ceiling | admitted ceiling | admitted ceiling without built-ins | unfiltered ceiling | outside-surface ids | framework share | semantic-file share |
|---|---|---|---|---|---|---|---|
| pm2 | 96.55% (2354/2438) | 79.86% (2907/3640) | 96.55% (2354/2438) | 83.57% (3042/3640) | 0 | 0.00% (0/3640 sites; admitted 0) | 62.65% (52/83 files) |
| verdaccio | 81.50% (652/800) | 57.77% (1316/2278) | 73.75% (663/899) | 61.28% (1396/2278) | 0 | 5.31% (121/2278 sites; admitted 11) | 11.51% (32/278 files) |

Run-wide: `built-in ids: 2053` (equal to the committed list, as the witness checks), `shape defects: 0`. The engine refused 0 rules on either corpus.

## The run, per corpus

Each block below is copied from the run's stdout without change. It holds:
- the ceilings and shares;
- the oracle counts and the engine line;
- the per-form table (`form`: the oracle's site class);
- the site-form table (`site-form`: call, new, read, write, event);
- the per-shape table (`shape`: the generator's spelling or receiver form, `+w` for the write variant);
- the largest losses.

### pm2

```
pm2 deciding ceiling: 96.55% (2354/2438)
pm2 sites: 3640 in 83 files, 325 ids (0 with no form); oracle 1.1 s
pm2 oracle counts: not-in-surface 37, error-file 0, event-generic 2, unresolved 1, lib-reference 0, qualifier-read 1236
pm2 engine: 2081 rules in 1 scans, 83/83 files scanned, errors 0, warnings 0, rules refused 0, 91.3 s
pm2 form framework: sites 0, admitted 0, ceiling n/a
pm2 form inherited-unimported: sites 113, admitted 103, ceiling 91.15%
pm2 form event: sites 58, admitted 56, ceiling 96.55%
pm2 form builtin: sites 1202, admitted 553, ceiling 46.01%
pm2 form global: sites 1679, admitted 1644, ceiling 97.92%
pm2 form es-import: sites 0, admitted 0, ceiling n/a
pm2 form require: sites 490, admitted 483, ceiling 98.57%
pm2 form no-import: sites 5, admitted 5, ceiling 100.00%
pm2 form receiver-producer-imported: sites 90, admitted 62, ceiling 68.89%
pm2 form receiver-no-producer: sites 3, admitted 1, ceiling 33.33%
pm2 form outside: sites 0, admitted 0, ceiling n/a
pm2 site-form call: sites 2717, admitted 2210, ceiling 81.34%
pm2 site-form new: sites 157, admitted 157, ceiling 100.00%
pm2 site-form read: sites 686, admitted 468, ceiling 68.22%
pm2 site-form write: sites 22, admitted 16, ceiling 72.73%
pm2 site-form event: sites 58, admitted 56, ceiling 96.55%
pm2 shape global: pairs 61, admitted 58, results 1582, on a site 1571, sites credited 1569
pm2 shape destr: pairs 6, admitted 6, results 24, on a site 24, sites credited 24
pm2 shape destr-ns: pairs 2, admitted 2, results 2, on a site 2, sites credited 2
pm2 shape ns: pairs 69, admitted 69, results 448, on a site 448, sites credited 448
pm2 shape inline: pairs 7, admitted 7, results 9, on a site 9, sites credited 9
pm2 shape typed: pairs 28, admitted 28, results 177, on a site 177, sites credited 177
pm2 shape import: pairs 81, admitted 27, results 960, on a site 274, sites credited 65
pm2 shape var: pairs 58, admitted 55, results 722, on a site 667, sites credited 674
pm2 shape ctor: pairs 50, admitted 44, results 166, on a site 142, sites credited 131
pm2 shape global+w: pairs 11, admitted 8, results 51, on a site 40, sites credited 38
pm2 shape ns+w: pairs 5, admitted 5, results 9, on a site 9, sites credited 9
pm2 shape typed+w: pairs 6, admitted 6, results 12, on a site 12, sites credited 12
pm2 shape import+w: pairs 25, admitted 8, results 336, on a site 75, sites credited 15
pm2 shape var+w: pairs 21, admitted 21, results 401, on a site 401, sites credited 405
pm2 shape ctor+w: pairs 11, admitted 9, results 22, on a site 19, sites credited 15
pm2 unfiltered ceiling: 83.57% (3042/3640)
pm2 admitted ceiling: 79.86% (2907/3640)
pm2 admitted ceiling without built-ins: 96.55% (2354/2438)
pm2 outside-surface ids: 0
pm2 framework share: 0.00% (0/3640 sites; admitted 0)
pm2 semantic-file share: 62.65% (52/83 files)
pm2 loss: globalThis.Array.push missed 65/66 (builtin; no result 65, dropped 0; best typed 100.00% (1/1)) e.g. lib/API.js:1026, lib/API.js:1108, lib/API.js:1133
pm2 loss: globalThis.Array.length missed 64/64 (builtin; no result 64, dropped 0; best import+w 0.00% (0/1)) e.g. lib/API.js:717, lib/API.js:1090, lib/API.js:1172
pm2 loss: globalThis.Function.prototype missed 52/52 (builtin; no result 22, dropped 30; best import+w 37.04% (30/81)) e.g. lib/Client.js:48, lib/Client.js:130, lib/Client.js:190
pm2 loss: globalThis.Array.forEach missed 45/45 (builtin; no result 45, dropped 0; best -) e.g. lib/API.js:287, lib/API.js:1367, lib/API.js:1784
pm2 loss: globalThis.Array.indexOf missed 34/34 (builtin; no result 34, dropped 0; best import 0.00% (0/1)) e.g. lib/API.js:325, lib/API.js:1048, lib/API.js:1084
pm2 loss: globalThis.String.split missed 25/26 (builtin; no result 25, dropped 0; best typed 100.00% (1/1)) e.g. lib/API/Serve.js:458, lib/API/UX/helpers.js:159, lib/API/UX/pm2-ls.js:501
pm2 loss: globalThis.String.replace missed 24/24 (builtin; no result 24, dropped 0; best -) e.g. lib/API.js:1470, lib/API/Containerizer.js:158, lib/API/Containerizer.js:162
pm2 loss: globalThis.Promise.then missed 21/21 (builtin; no result 0, dropped 21; best import 60.00% (21/35)) e.g. lib/API/Containerizer.js:180, lib/API/Containerizer.js:219, lib/API/Containerizer.js:259
pm2 loss: globalThis.Array.concat missed 19/19 (builtin; no result 19, dropped 0; best -) e.g. lib/API.js:1080, lib/API.js:1094, lib/API.js:1167
pm2 loss: globalThis.String.toString missed 19/19 (builtin; no result 19, dropped 0; best -) e.g. lib/API/Containerizer.js:96, lib/API/Modules/TAR.js:283, lib/API/Modules/TAR.js:284
pm2 loss: globalThis.RegExp.test missed 16/22 (builtin; no result 16, dropped 0; best typed 100.00% (6/6)) e.g. lib/API/Modules/Modularizer.js:42, lib/API/UX/helpers.js:180, lib/API/pm2-plus/PM2IO.js:372
pm2 loss: globalThis.Number.toFixed missed 15/15 (builtin; no result 15, dropped 0; best -) e.g. lib/API/Dashboard.js:280, lib/API/Serve.js:294, lib/API/Serve.js:295
pm2 loss: globalThis.String.indexOf missed 15/15 (builtin; no result 15, dropped 0; best -) e.g. lib/API.js:757, lib/API.js:779, lib/API.js:1835
pm2 loss: globalThis.String.length missed 15/17 (builtin; no result 15, dropped 0; best typed+w 100.00% (2/2)) e.g. lib/API.js:1469, lib/API/Log.js:132, lib/API/Log.js:133
pm2 loss: globalThis.Array.map missed 14/14 (builtin; no result 14, dropped 0; best -) e.g. lib/API/Extra.js:261, lib/API/UX/pm2-ls.js:154, lib/API/UX/pm2-ls.js:161
```

### verdaccio

```
verdaccio deciding ceiling: 81.50% (652/800)
verdaccio sites: 2278 in 278 files, 337 ids (0 with no form); oracle 1.8 s (with its paths file)
verdaccio oracle counts: not-in-surface 80, error-file 0, event-generic 12, unresolved 3, lib-reference 0, qualifier-read 316
verdaccio engine: 2246 rules in 1 scans, 278/278 files scanned, errors 0, warnings 0, rules refused 0, 49.8 s
verdaccio form framework: sites 121, admitted 11, ceiling 9.09%
verdaccio form inherited-unimported: sites 15, admitted 7, ceiling 46.67%
verdaccio form event: sites 24, admitted 10, ceiling 41.67%
verdaccio form builtin: sites 1357, admitted 653, ceiling 48.12%
verdaccio form global: sites 218, admitted 180, ceiling 82.57%
verdaccio form es-import: sites 292, admitted 280, ceiling 95.89%
verdaccio form require: sites 0, admitted 0, ceiling n/a
verdaccio form no-import: sites 10, admitted 7, ceiling 70.00%
verdaccio form receiver-producer-imported: sites 174, admitted 146, ceiling 83.91%
verdaccio form receiver-no-producer: sites 67, admitted 22, ceiling 32.84%
verdaccio form outside: sites 0, admitted 0, ceiling n/a
verdaccio site-form call: sites 1570, admitted 930, ceiling 59.24%
verdaccio site-form new: sites 200, admitted 196, ceiling 98.00%
verdaccio site-form read: sites 464, admitted 175, ceiling 37.72%
verdaccio site-form write: sites 9, admitted 4, ceiling 44.44%
verdaccio site-form event: sites 35, admitted 11, ceiling 31.43%
verdaccio shape global: pairs 64, admitted 64, results 523, on a site 523, sites credited 524
verdaccio shape named: pairs 36, admitted 36, results 114, on a site 114, sites credited 115
verdaccio shape named-as: pairs 2, admitted 2, results 3, on a site 3, sites credited 3
verdaccio shape destr-ns: pairs 2, admitted 2, results 3, on a site 3, sites credited 3
verdaccio shape ns: pairs 51, admitted 51, results 164, on a site 164, sites credited 164
verdaccio shape typed: pairs 82, admitted 78, results 498, on a site 456, sites credited 457
verdaccio shape import: pairs 102, admitted 38, results 846, on a site 303, sites credited 161
verdaccio shape var: pairs 17, admitted 17, results 96, on a site 96, sites credited 97
verdaccio shape ctor: pairs 61, admitted 51, results 244, on a site 187, sites credited 185
verdaccio shape global+w: pairs 4, admitted 4, results 16, on a site 16, sites credited 16
verdaccio shape named+w: pairs 2, admitted 2, results 2, on a site 2, sites credited 2
verdaccio shape ns+w: pairs 4, admitted 4, results 6, on a site 6, sites credited 6
verdaccio shape typed+w: pairs 11, admitted 11, results 63, on a site 63, sites credited 64
verdaccio shape import+w: pairs 23, admitted 11, results 172, on a site 50, sites credited 27
verdaccio shape var+w: pairs 9, admitted 9, results 75, on a site 75, sites credited 75
verdaccio shape ctor+w: pairs 11, admitted 11, results 42, on a site 42, sites credited 43
verdaccio unfiltered ceiling: 61.28% (1396/2278)
verdaccio admitted ceiling: 57.77% (1316/2278)
verdaccio admitted ceiling without built-ins: 73.75% (663/899)
verdaccio outside-surface ids: 0
verdaccio framework share: 5.31% (121/2278 sites; admitted 11)
verdaccio semantic-file share: 11.51% (32/278 files)
verdaccio loss: globalThis.Array.length missed 153/153 (builtin; no result 145, dropped 8; best import+w 47.06% (8/17)) e.g. packages/admin-cli/src/commands/storage/access.ts:83, packages/admin-cli/src/commands/storage/access.ts:85, packages/admin-cli/src/commands/storage/cache.ts:88
verdaccio loss: globalThis.Array.push missed 91/93 (builtin; no result 91, dropped 0; best import 100.00% (2/2)) e.g. packages/admin-cli/src/commands/storage/cache.ts:86, packages/admin-cli/src/commands/storage/cache.ts:107, packages/admin-cli/src/commands/storage/doctor-checks.ts:27
verdaccio loss: globalThis.Array.map missed 38/40 (builtin; no result 38, dropped 0; best import 100.00% (2/2)) e.g. packages/admin-cli/src/commands/storage/cache.ts:148, packages/admin-cli/src/commands/storage/migrate.ts:143, packages/admin-cli/src/commands/storage/stats.ts:127
verdaccio loss: globalThis.Array.filter missed 33/33 (builtin; no result 30, dropped 3; best import 75.00% (3/4)) e.g. packages/admin-cli/src/commands/storage/doctor-checks.ts:38, packages/admin-cli/src/commands/storage/migrate.ts:81, packages/admin-cli/src/commands/storage/view-helpers.ts:61
verdaccio loss: globalThis.Array.join missed 33/35 (builtin; no result 33, dropped 0; best import 100.00% (2/2)) e.g. packages/admin-cli/src/commands/storage/cache.ts:89, packages/admin-cli/src/commands/storage/migrate.ts:119, packages/admin-cli/src/commands/storage/migrate.ts:123
verdaccio loss: globalThis.Array.includes missed 28/28 (builtin; no result 28, dropped 0; best -) e.g. packages/api/src/v1/profile.ts:136, packages/auth/src/utils.ts:124, packages/auth/src/utils.ts:178
verdaccio loss: globalThis.Error.message missed 25/25 (builtin,framework; no result 24, dropped 1; best import+w 10.00% (1/10)) e.g. packages/api/src/user.ts:166, packages/api/src/v1/login.ts:144, packages/api/src/v1/search.ts:68
verdaccio loss: globalThis.String.length missed 25/35 (builtin; no result 25, dropped 0; best typed+w 100.00% (10/10)) e.g. packages/admin-cli/src/commands/storage/cache.ts:148, packages/admin-cli/src/commands/storage/stats.ts:128, packages/admin-cli/src/commands/storage/storage-copy.ts:63
verdaccio loss: globalThis.Array.forEach missed 22/22 (builtin; no result 22, dropped 0; best -) e.g. packages/admin-cli/src/commands/storage/stats.ts:138, packages/admin-cli/src/commands/storage/view.ts:153, packages/config/src/address.ts:105
verdaccio loss: globalThis.Promise.catch missed 22/22 (builtin; no result 22, dropped 0; best -) e.g. packages/admin-cli/src/commands/storage/storage-copy.ts:117, packages/admin-cli/src/commands/storage/storage-copy.ts:118, packages/api/src/publish.ts:164
verdaccio loss: globalThis.Promise.then missed 22/23 (builtin; no result 22, dropped 0; best typed 100.00% (1/1)) e.g. packages/api/src/v1/search.ts:125, packages/auth/src/tfa-store.ts:367, packages/core/file-locking/src/legacy/lockfile.ts:12
verdaccio loss: stream.Writable.write missed 22/84 (receiver-no-producer; no result 22, dropped 0; best import 98.41% (62/63)) e.g. packages/admin-cli/src/commands/storage/base.ts:29, packages/admin-cli/src/commands/storage/base.ts:50, packages/admin-cli/src/commands/storage/cache.ts:52
verdaccio loss: globalThis.String.split missed 21/36 (builtin; no result 21, dropped 0; best typed 100.00% (15/15)) e.g. packages/api/src/stage.ts:180, packages/api/src/user.ts:77, packages/config/src/package-access.ts:39
verdaccio loss: globalThis.String.startsWith missed 17/25 (builtin; no result 17, dropped 0; best typed 100.00% (8/8)) e.g. packages/admin-cli/src/commands/storage/view-helpers.ts:42, packages/core/core/src/file-utils.ts:68, packages/core/core/src/ip-utils.ts:16
verdaccio loss: globalThis.Array.slice missed 15/15 (builtin; no result 8, dropped 7; best import 70.00% (7/10)) e.g. packages/admin-cli/src/commands/storage/view.ts:147, packages/api/src/stage.ts:247, packages/api/src/v1/search.ts:121
```

### The run's other lines

```
generated: 16082 of 17120 surface ids, 350309 branches (read and write forms); no form (C79): 1038 ids; 3.2 s
rule-test poi-propagator: 0.37 s, passed 2, failed 0
rule-test poi-propagator size: 2 rules, 2 fixture files
rule-test poi-sink: 0.37 s, passed 2, failed 0
rule-test poi-sink size: 5 rules, 2 fixture files
rule-test poi-source: 1.12 s, passed 2, failed 0
rule-test poi-source size: 4 rules, 2 fixture files
built-in ids: 2053
shape defects: 0
```

## Why verdaccio is under 90%

### Method

These are read-only reads of the run's own outputs. Nothing was rerun, and no measurement input was touched.
- The deciding set is the rows of `scan-results/js-map/feasibility/verdaccio.sites.tsv` whose class (column 5) is not `framework` and whose id is not in `scan-results/js-map/feasibility/built-in-ids.txt`. It holds 800 sites, 652 of them `admitted`, which reproduces the run's `81.50% (652/800)`.
- The 148 misses are the other rows: 108 `no-result` (no rule result on the line) and 40 `dropped` (a result existed, but the id's pair fell under the 80% admission rule).
- Every corpus line quoted below was read in `corpus/verdaccio` at the pinned commit.
- By site form, the 148 are 93 call, 37 read, 4 write and 14 event.

### The misses by class

The projected ceilings are arithmetic only, not measured. Each one assumes that every miss in its class, and nothing else, becomes admitted: (652 + n) / 800. The classes do not overlap, so the projections are not additive beyond that sum.

| class | misses | what explains it | projected deciding ceiling if fully reached |
|---|---|---|---|
| A. Receiver with no producer in the file | 71 | C98 | 90.38% (723/800) |
| B. A Node function reached through a binding another file exports | 19 | C99 (3)(l) | 83.88% (671/800) |
| D. A pair dropped by the 80% rule, on a receiver the file does not make | 40 | C99 (3)(k), as re-pinned by C104 | 86.50% (692/800) |
| C. A local alias holding a Node call's result (`promisify`, `createRequire`) | 3 | new | 81.88% (655/800) |
| E. A receiver typed only by an `as` assertion | 5 | new | 82.12% (657/800) |
| F. Read spellings the generator does not write: `x['host']` on an identifier name, a destructured member, `global.` | 6 | new | 82.25% (658/800) |
| G. A global qualifying a member with no surface id | 3 | the generator side of C101 (slice 8, T83: "the pattern cannot tell") | 81.88% (655/800) |
| H. A read of a callable global (`typeof require`) | 1 | new: a callable or constructible id has no read form (`uses`, C79) | 81.62% (653/800) |
| total | 148 | | 100.00% (800/800) |

### Each class, with corpus lines

**A. C98: 71 misses, 45 of them the oracle's `receiver-no-producer` class.** The receiver comes from a parameter, a field or a project function, and no Node producer appears in the file. C98 keeps such receivers out.
- `stream.Writable.write` ×22. Clipanion's context, for example `packages/admin-cli/src/commands/storage/base.ts:29`: `this.context.stderr.write(`.
- Express request headers ×10, for example `packages/middleware/src/middlewares/log.ts:56`: `const _auth = req.headers.authorization;`, and `packages/auth/src/auth.ts:532`: `const { authorization } = req.headers;`.
- Sockets ×13: `req.socket` ×12 (`net.Socket` calls, reads and events) and `res.socket?.destroy()` ×1 (`packages/middleware/src/middlewares/final.ts:62`). For example `packages/middleware/src/middlewares/log.ts:216`: `req.socket.on('close', onClose);`.
- `crypto.Hash` ×4 from a project function, for example `packages/api/src/stage.ts:179`: `shasum: cryptoUtils.createTarballHash().update(tarball).digest('hex'),`.
- `AbortController`/`AbortSignal` ×21 through a destructured parameter or an options field. The oracle classes these `global`, but the receiver is no global. For example `packages/proxy/src/proxy.ts:522`: `signal: abort ? abort.signal : undefined,` (`abort` is a parameter of `search({ url, abort, … }: ProxySearchParams)`), and `packages/search/src/search-pages.ts:25`: `options.abort.signal.throwIfAborted();`. C99 (3)(h) reaches only a value the file makes (`new AbortController()`).
- `NodeJS.ErrnoException.code` ×1, a callback parameter (`packages/plugins/htpasswd/src/htpasswd.ts:169`: `if (createError && createError.code !== 'EEXIST') {`).

**B. C99 (3)(l): 19 misses.** The callee is a binding that another file of the corpus makes from a Node function. The 19 are `fs/promises.*` ×14 (the oracle's `es-import` 11 and `no-import` 3) and `globalThis.Buffer.toString` ×5 (oracle class `global`). The oracle's twelfth `es-import` miss, `child_process.execFile.__promisify__`, is in class C.
- The `fs/promises.*` aliases: `packages/plugins/local-storage/src/local-fs.ts:53`: `await unlinkPromise(src);`, where `unlinkPromise` is `const unlinkPromise = fsP.unlink;` in `packages/plugins/local-storage/src/fs.ts:10`; and `packages/core/file-locking/src/readFile.ts:18`: `return readFile(name, 'utf8');`, with `readFile` imported from `./utils`.
- `Buffer.toString` ×5: `packages/plugins/htpasswd/src/crypt3.ts:24`: `return randomBytes(2).toString('base64');`, with `randomBytes` imported from `./crypto-utils`.

**D. C99 (3)(k)/C104: 40 misses, all `dropped`.** The id had results, but its only reaching pair was the import form, whose precision on verdaccio is under 80%. For example, `stream.PassThrough.on` import is `7 34 20.59% dropped` in `verdaccio.pairs.tsv`, and `stream.Duplex.event:error` import is `3 13 23.08%`. So the pair was dropped, and its correct sites with it.
- Most receivers are made by project code, so C104's precise in-file forms do not reach them:
  - `packages/store/src/storage.ts:396`: `remoteStream.on('data', (chunk: Buffer) => chunks.push(chunk));`, where `const remoteStream = proxy.fetchTarball(distFile.url, { throwHttpErrors: false });` at :391 calls a project method;
  - `packages/search/src/search.ts:100`: `bodyStream.on('error', …)`, with `bodyStream` a `.then` callback parameter;
  - `packages/store/src/storage.ts:540`: `localStream.on('open', …)`, with `localStream = await this.getLocalTarball(…)`.

  These are C98 receivers that the imprecise import form happened to hit.
- A few have an imported Node producer behind `await`. `packages/loaders/src/plugin-async-loader.ts:16`: `return stat.isDirectory();` follows `const stat = await lstat(pathFolder);` with `lstat` from `node:fs/promises`. The ctor form did not reach it, so whether `await` is covered by C104's forms is an open question this run raises. It is not settled here.
- Of the 40: 28 calls (25 `receiver-producer-imported` and 3 others), 11 events, and 1 read (`AbortSignal.reason`).

**C. New: 3 misses.** The callee is a local alias of a Node call's result, not of a Node member:
- `packages/cli/src/commands/env-info.ts:14`: `const { stdout } = await run(cmd, args, { timeout: 5000 });`, with `const run = promisify(execFile);` at :10 (id `child_process.execFile.__promisify__`);
- `packages/loaders/src/utils.ts:38`: `return requireModule(path) as PluginType<T>;`, with `const requireModule = createRequire(import.meta.filename);` at :17 (id `globalThis.require`), and the same in `packages/tools/plugin-verifier/src/diagnostics.ts:70`.

**E. New: 5 misses.** The receiver's type comes only from a type assertion. The typed form matches annotations, not `as`:
- `packages/admin-cli/src/commands/storage/base.ts:109`: `output.write(...)`, with `const output = this.context.stdout as NodeJS.WriteStream;` at :96;
- `base.ts:49`: `if (!input.isTTY) {`, with `const input = this.context.stdin as NodeJS.ReadStream;` at :48.

**F. New: 6 misses**, read spellings the generator does not write:
- bracket access on an identifier name, `packages/core/url/src/index.ts:125`: `} else if (requestOptions.headers['host']) {`. C105 brackets only names that are not identifiers.
- a destructured member read, `packages/proxy/src/agent.ts:20`: `const { protocol } = new URL(this.url);`.
- `global` for `globalThis` ×3, `packages/server/express/src/debug/index.ts:11`: `global.gc();`.

**G. C101's generator side: 3 misses.** The oracle keeps a global read that qualifies a member with no surface id, and the generator's read form excludes any qualified read (slice 8, T83):
- `packages/node-api/src/server.ts:121`: `if (typeof process.send === 'function') {`;
- `packages/server/express/src/debug/index.ts:17`: `main: process.main,`;
- `packages/tools/local-publish/src/index.ts:77`: `.catch(console.error);`.

**H. New: 1 miss.** `packages/core/i18n/src/loadTranslationFile.ts:17`: `if (typeof require !== 'undefined') {`. `globalThis.require` is callable, so `uses` gives it no read form.

### Per id

| class | site form | id | misses |
|---|---|---|---|
| A | call | `stream.Writable.write` | 22 |
| A | read | `globalThis.AbortController.signal` | 14 |
| A | call | `globalThis.AbortSignal.throwIfAborted` | 4 |
| A | read | `http.IncomingHttpHeaders.authorization` | 3 |
| A | call | `net.Socket.on` | 3 |
| A | call | `crypto.Hash.digest` | 2 |
| A | call | `crypto.Hash.update` | 2 |
| A | write | `http.IncomingHttpHeaders.authorization` | 2 |
| A | write | `http.IncomingHttpHeaders.cookie` | 2 |
| A | read | `http.IncomingHttpHeaders.host` | 2 |
| A | event | `net.Socket.event:close` | 2 |
| A | read | `net.Socket.remoteAddress` | 2 |
| A | call | `net.Socket.removeListener` | 2 |
| A | call | `globalThis.AbortSignal.addEventListener` | 1 |
| A | read | `globalThis.AbortSignal.reason` | 1 |
| A | call | `globalThis.AbortSignal.removeEventListener` | 1 |
| A | read | `globalThis.NodeJS.ErrnoException.code` | 1 |
| A | read | `http.IncomingHttpHeaders.via` | 1 |
| A | call | `net.Socket.destroy` | 1 |
| A | event | `net.Socket.event:error` | 1 |
| A | read | `net.Socket.localPort` | 1 |
| A | call | `net.Socket.off` | 1 |
| B | call | `globalThis.Buffer.toString` | 5 |
| B | call | `fs/promises.unlink` | 3 |
| B | call | `fs/promises.access` | 2 |
| B | call | `fs/promises.mkdir` | 2 |
| B | call | `fs/promises.writeFile` | 2 |
| B | call | `fs/promises.open` | 1 |
| B | call | `fs/promises.readFile` | 1 |
| B | call | `fs/promises.rename` | 1 |
| B | call | `fs/promises.rmdir` | 1 |
| B | call | `fs/promises.stat` | 1 |
| C | call | `globalThis.require` | 2 |
| C | call | `child_process.execFile.__promisify__` | 1 |
| D | call | `stream.PassThrough.on` | 7 |
| D | call | `stream.Readable.on` | 4 |
| D | call | `fs.Stats.isDirectory` | 3 |
| D | event | `stream.Duplex.event:error` | 3 |
| D | call | `stream.PassThrough.resume` | 3 |
| D | call | `stream.Writable.on` | 3 |
| D | call | `fs.ReadStream.on` | 2 |
| D | event | `stream.Duplex.event:end` | 2 |
| D | call | `stream.PassThrough.once` | 2 |
| D | event | `stream.Readable.event:error` | 2 |
| D | event | `fs.ReadStream.event:error` | 1 |
| D | event | `fs.ReadStream.event:open` | 1 |
| D | call | `fs.WriteStream.write` | 1 |
| D | call | `globalThis.AbortSignal.addEventListener` | 1 |
| D | read | `globalThis.AbortSignal.reason` | 1 |
| D | call | `readline.Interface.close` | 1 |
| D | call | `readline.Interface.question` | 1 |
| D | event | `stream.Writable.event:close` | 1 |
| D | event | `stream.Writable.event:error` | 1 |
| E | call | `globalThis.NodeJS.WriteStream.write` | 3 |
| E | read | `globalThis.NodeJS.ReadStream.isTTY` | 2 |
| F | read | `globalThis.gc` | 2 |
| F | read | `http.IncomingHttpHeaders.host` | 2 |
| F | call | `globalThis.gc` | 1 |
| F | read | `url.URL.protocol` | 1 |
| G | read | `globalThis.process` | 2 |
| G | read | `globalThis.console` | 1 |
| H | read | `globalThis.require` | 1 |

### Per class and site form

| class | site form | misses |
|---|---|---|
| A | call | 39 |
| A | event | 3 |
| A | read | 25 |
| A | write | 4 |
| B | call | 19 |
| C | call | 3 |
| D | call | 28 |
| D | event | 11 |
| D | read | 1 |
| E | call | 3 |
| E | read | 2 |
| F | call | 1 |
| F | read | 5 |
| G | read | 3 |
| H | read | 1 |
