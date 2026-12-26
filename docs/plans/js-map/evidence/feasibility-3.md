# js-map feasibility round 3 (slice 12, C109, C111 (4), C120)

The one measured run of `docs/plans/js-map/evidence/feasibility-js.py` on pm2 and verdaccio, with the overlay (D21). The main agent ran it on 2026-10-14, starting at 08:08:00 CEST, with 1-, 5- and 15-minute load averages of 3.75, 4.51 and 5.04. It ran the Slice 12 witness block (2) under `bash -x` after `unset OPENGREP_BIN`, so the engine was `engine.yaml`'s:

    feasibility-js.py --corpora pm2 verdaccio --surface coverage/javascript-api-surface.txt --out scan-results/js-map/feasibility

The script exited 0. Its full stdout is `/tmp/js-feasibility-3.txt` (203 lines), and its other outputs are in `scan-results/js-map/feasibility/`. The transcript is in slice-12.md, "Phase B". The hash commit fixed the inputs before the run: the script's sha256 and the built-in id list (C99 (4), C111 (4)). Witness (2)'s input diff printed `inputs=0`, its status check printed `0`, and the run's `built-in-ids.txt` equals the list in the hash commit (the diff printed nothing).

run base: 88895355f22662d39d0da0f51f9e59df7d6067a8
script sha256: 2d5f870293ec4bdcd23a1d313745e723e15bdcd67f26b2382eaa54ca26df3b3c
engine: 1.30.0 ae7b1020506f264c9f1eb31d1bc07bc843df1596028a9ffac2197676190101a3
deps verified: pm2 exit 0, verdaccio exit 0
stop checks failed: none

Verdict: GO

## The verdict

The run printed `GO`, and no stop check failed (C120 (1)):
- `map-alone-diff`: the map-alone `deciding ceiling` lines equal feasibility-2.md's byte for byte (`map-alone-same=0`);
- `out-of-scope`: both corpora print `overlay out-of-scope: 0` (`out-of-scope-zero=2`);
- `deps`: `jsdeps.py verify` exited 0 on both corpora's locks and trees (`deps: pm2=0 verdaccio=0`);
- `oracle-differs`: the run's oracle outputs, sorted, equal slice 11's post-C117 outputs (`oracle-same=0`; sha256 pm2 `d1e405d6…f060`, verdaccio `53358e94…05d2`, C120 (2)).

C109's bar holds on both corpora:
- the deciding ceiling with overlay is pm2 97.91% and verdaccio 96.38%, against 90.0%;
- the overlay precision is pm2 97.66% and verdaccio 98.17%, against 95.0%;
- both corpora have 0 outside-surface ids, and there are 0 shape defects over every generated rule and every overlay rule.

GO rests on D21. The overlay's facts come from the same checker and the same dependency typings that make the oracle's sites, so the overlay is credited on sites that its own source typed. That independence cost is TJS27's accepted risk, owned by the user (C106, C109), and it is why the map-alone lines stay printed beside the overlay's. The map alone is unchanged from round 2: pm2 96.55% and verdaccio 81.50%, so verdaccio alone would still be STOP under C99 (4). C109 decides on the ceiling with overlay instead.

Overlay precision counts an overlay result as right when an oracle site of the same id lies on a line it spans, one result per site (C111 (7)(d)). It is an id-agreement check with the oracle, not a label check: a result whose type the checker got wrong, or whose map label is wrong, still scores as credited (CLAUDE.md, "Recall cannot see a wrong label").

## Summary

| corpus | deciding ceiling (map alone) | deciding ceiling with overlay | overlay precision | uncredited | out-of-scope | deciding sites admitted only by the overlay | overlay rules | overlay scan s | outside-surface ids |
|---|---|---|---|---|---|---|---|---|---|
| pm2 | 96.55% (2354/2438) | 97.91% (2387/2438) | 97.66% (125/128) | no site 0, other id 3 | 0 | 33 | 2218 | 1.3 | 0 |
| verdaccio | 81.50% (652/800) | 96.38% (771/800) | 98.17% (429/437) | no site 5, other id 3 | 0 | 119 | 6244 | 10.8 | 0 |

Run-wide: `built-in ids: 2053`, which equals the committed list, and `shape defects: 0`. The engine reported 0 errors and 0 warnings and refused 0 rules on either corpus.

The map's scan took 44.6 s on pm2 and 44.5 s on verdaccio, in one chunk each (2,081 and 2,300 rules). The overlay's took 1.3 s (one chunk) and 10.8 s (three chunks: 5.0 + 5.3 + 0.5 s). Both overlays have exactly slice 11's rule counts (2,218 and 6,244).

**Against slice 11's projection.** The run reproduces it:
- the ceilings with overlay, 97.91% and 96.38%;
- the precisions, 97.66% and 98.17%;
- the uncredited splits, pm2 `0`/`3` and verdaccio `5`/`3`;
- the overlay-only counts, 33 and 119.

The uncredited results are the same results the projection read (slice-11.md (5)), checked with `awk -F'\t' '$7!="credited"'` over `scan-results/js-map/feasibility/{pm2,verdaccio}.overlay.tsv`:
- **pm2, 3 `other id`:** `lib/API.js:289` (`NodeJS.WriteStream.bufferSize` against `net.Socket.bufferSize`), `lib/API.js:294` (`.write`), and `lib/API/Serve.js:230` (`http.IncomingHttpHeaders.authorization`).
- **verdaccio, 5 `no site`:** `audit.ts:81`, `final.ts:44`, `storage-utils.ts:592/593` and `storage.ts:2100`, each a second same-id use on one line.
- **verdaccio, 3 `other id`:** `base.ts:55/57` (`readline` against `readline/promises`) and `search.ts:107` (`stream.Readable.event:end`).

**Against round 2.** verdaccio has 2,308 sites, not round 2's 2,278. The 30 added are C117's `#framework` sites (slice-11.md (2b)), so the framework share is 151 sites, not 121, and the map got 2,300 rules for its larger id set, not 2,246. Its `admitted ceiling` lines move with them: 57.06% (1317/2308), and without built-ins 71.47% (664/929). The deciding set leaves out `#framework` sites, so the deciding line is unchanged (C118 (4)). pm2's lines equal round 2's apart from the timings.

## The run, per corpus

Each block below is the run's stdout, copied without change. Round 3's lines (`deciding ceiling with overlay` to `overlay scan s`) follow the map-alone `deciding ceiling` line. Round 2's lines follow unchanged, and the `overlay-only id:` lines close each block. slice-12.md reads the first site of each overlay-only id.

### pm2

```
pm2 deciding ceiling: 96.55% (2354/2438)
pm2 deciding ceiling with overlay: 97.91% (2387/2438)
pm2 overlay precision: 97.66% (125/128)
pm2 overlay uncredited: no site 0, other id 3
pm2 overlay out-of-scope: 0
pm2 deciding sites admitted only by the overlay: 33
pm2 overlay rules: 2218
pm2 overlay scan s: 1.3
pm2 sites: 3640 in 83 files, 325 ids (0 with no form); oracle 1.2 s
pm2 oracle counts: not-in-surface 37, error-file 0, event-generic 2, unresolved 1, lib-reference 0, qualifier-read 1236
pm2 engine: 2081 rules in 1 scans, 83/83 files scanned, errors 0, warnings 0, rules refused 0, 44.6 s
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
pm2 overlay-only id: child_process.ChildProcess.event:exit 1 e.g. lib/God/ForkMode.js:272
pm2 overlay-only id: child_process.ChildProcess.event:message 1 e.g. lib/God/ForkMode.js:226
pm2 overlay-only id: child_process.ChildProcess.stdout 3 e.g. lib/API/Version.js:258
pm2 overlay-only id: child_process.ChildProcessWithoutNullStreams.on 3 e.g. lib/God/ForkMode.js:226
pm2 overlay-only id: child_process.ChildProcessWithoutNullStreams.once 1 e.g. lib/God/ForkMode.js:272
pm2 overlay-only id: child_process.ChildProcessWithoutNullStreams.stderr 2 e.g. lib/God/ForkMode.js:128
pm2 overlay-only id: child_process.ChildProcessWithoutNullStreams.stdout 2 e.g. lib/God/ForkMode.js:128
pm2 overlay-only id: child_process.ChildProcessWithoutNullStreams.unref 1 e.g. lib/God/ForkMode.js:296
pm2 overlay-only id: child_process.ExecException.code 2 e.g. lib/tools/sexec.js:39
pm2 overlay-only id: fs.Stats.mtime 1 e.g. lib/API/Serve.js:329
pm2 overlay-only id: fs.Stats.size 1 e.g. lib/API/Serve.js:328
pm2 overlay-only id: fs.Stats.uid 1 e.g. lib/Client.js:325
pm2 overlay-only id: globalThis.NodeJS.ErrnoException.code 2 e.g. lib/API/Serve.js:403
pm2 overlay-only id: http.IncomingMessage.url 2 e.g. lib/API/pm2-plus/auth-strategies/WebAuth.js:121
pm2 overlay-only id: http.ServerResponse.end 3 e.g. lib/HttpInterface.js:61
pm2 overlay-only id: http.ServerResponse.writeHead 1 e.g. lib/templates/sample-apps/http-server/api.js:5
pm2 overlay-only id: path.basename 1 e.g. lib/God/ActionMethods.js:794
pm2 overlay-only id: stream.Readable.on 5 e.g. lib/API/Version.js:258
```

### verdaccio

```
verdaccio deciding ceiling: 81.50% (652/800)
verdaccio deciding ceiling with overlay: 96.38% (771/800)
verdaccio overlay precision: 98.17% (429/437)
verdaccio overlay uncredited: no site 5, other id 3
verdaccio overlay out-of-scope: 0
verdaccio deciding sites admitted only by the overlay: 119
verdaccio overlay rules: 6244
verdaccio overlay scan s: 10.8
verdaccio sites: 2308 in 278 files, 340 ids (0 with no form); oracle 1.6 s (with its paths file)
verdaccio oracle counts: not-in-surface 80, error-file 0, event-generic 12, unresolved 3, lib-reference 0, qualifier-read 316
verdaccio engine: 2300 rules in 1 scans, 278/278 files scanned, errors 0, warnings 0, rules refused 0, 44.5 s
verdaccio form framework: sites 151, admitted 12, ceiling 7.95%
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
verdaccio site-form read: sites 489, admitted 176, ceiling 35.99%
verdaccio site-form write: sites 14, admitted 4, ceiling 28.57%
verdaccio site-form event: sites 35, admitted 11, ceiling 31.43%
verdaccio shape global: pairs 64, admitted 64, results 523, on a site 523, sites credited 524
verdaccio shape named: pairs 36, admitted 36, results 114, on a site 114, sites credited 115
verdaccio shape named-as: pairs 2, admitted 2, results 3, on a site 3, sites credited 3
verdaccio shape destr-ns: pairs 2, admitted 2, results 3, on a site 3, sites credited 3
verdaccio shape ns: pairs 51, admitted 51, results 164, on a site 164, sites credited 164
verdaccio shape typed: pairs 82, admitted 78, results 498, on a site 456, sites credited 457
verdaccio shape import: pairs 104, admitted 39, results 848, on a site 304, sites credited 162
verdaccio shape var: pairs 17, admitted 17, results 96, on a site 96, sites credited 97
verdaccio shape ctor: pairs 61, admitted 51, results 244, on a site 187, sites credited 185
verdaccio shape global+w: pairs 4, admitted 4, results 16, on a site 16, sites credited 16
verdaccio shape named+w: pairs 2, admitted 2, results 2, on a site 2, sites credited 2
verdaccio shape ns+w: pairs 4, admitted 4, results 6, on a site 6, sites credited 6
verdaccio shape typed+w: pairs 11, admitted 11, results 63, on a site 63, sites credited 64
verdaccio shape import+w: pairs 25, admitted 12, results 175, on a site 51, sites credited 28
verdaccio shape var+w: pairs 9, admitted 9, results 75, on a site 75, sites credited 75
verdaccio shape ctor+w: pairs 11, admitted 11, results 42, on a site 42, sites credited 43
verdaccio unfiltered ceiling: 60.53% (1397/2308)
verdaccio admitted ceiling: 57.06% (1317/2308)
verdaccio admitted ceiling without built-ins: 71.47% (664/929)
verdaccio outside-surface ids: 0
verdaccio framework share: 6.54% (151/2308 sites; admitted 12)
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
verdaccio loss: http.IncomingMessage.url missed 21/21 (framework; no result 21, dropped 0; best import+w 0.00% (0/2)) e.g. packages/api/src/package.ts:90, packages/api/src/package.ts:103, packages/middleware/src/middlewares/encode-pkg.ts:20
verdaccio loss: globalThis.String.startsWith missed 17/25 (builtin; no result 17, dropped 0; best typed 100.00% (8/8)) e.g. packages/admin-cli/src/commands/storage/view-helpers.ts:42, packages/core/core/src/file-utils.ts:68, packages/core/core/src/ip-utils.ts:16
verdaccio overlay-only id: child_process.execFile.__promisify__ 1 e.g. packages/cli/src/commands/env-info.ts:14
verdaccio overlay-only id: crypto.Hash.digest 1 e.g. packages/store/src/storage.ts:1539
verdaccio overlay-only id: crypto.Hash.update 1 e.g. packages/store/src/storage.ts:1478
verdaccio overlay-only id: fs.ReadStream.event:error 1 e.g. packages/plugins/local-storage/src/local-fs.ts:355
verdaccio overlay-only id: fs.ReadStream.event:open 1 e.g. packages/plugins/local-storage/src/local-fs.ts:337
verdaccio overlay-only id: fs.ReadStream.on 2 e.g. packages/plugins/local-storage/src/local-fs.ts:337
verdaccio overlay-only id: fs.Stats.isDirectory 3 e.g. packages/core/file-locking/src/legacy/utils.ts:12
verdaccio overlay-only id: fs.WriteStream.write 1 e.g. packages/logger/src/prettify.ts:110
verdaccio overlay-only id: fs/promises.access 2 e.g. packages/plugins/local-storage/src/local-fs.ts:215
verdaccio overlay-only id: fs/promises.mkdir 2 e.g. packages/plugins/local-storage/src/local-database.ts:281
verdaccio overlay-only id: fs/promises.open 1 e.g. packages/plugins/local-storage/src/local-fs.ts:177
verdaccio overlay-only id: fs/promises.readFile 1 e.g. packages/core/file-locking/src/readFile.ts:18
verdaccio overlay-only id: fs/promises.rename 1 e.g. packages/plugins/local-storage/src/local-fs.ts:50
verdaccio overlay-only id: fs/promises.rmdir 1 e.g. packages/plugins/local-storage/src/local-fs.ts:142
verdaccio overlay-only id: fs/promises.stat 1 e.g. packages/plugins/local-storage/src/local-fs.ts:153
verdaccio overlay-only id: fs/promises.unlink 3 e.g. packages/plugins/local-storage/src/local-fs.ts:53
verdaccio overlay-only id: fs/promises.writeFile 2 e.g. packages/plugins/local-storage/src/local-database.ts:289
verdaccio overlay-only id: globalThis.AbortController.signal 14 e.g. packages/proxy/src/proxy.ts:522
verdaccio overlay-only id: globalThis.AbortSignal.addEventListener 2 e.g. packages/plugins/memory/src/memory-handler.ts:218
verdaccio overlay-only id: globalThis.AbortSignal.reason 2 e.g. packages/proxy/src/proxy.ts:546
verdaccio overlay-only id: globalThis.AbortSignal.removeEventListener 1 e.g. packages/search/src/search-pages.ts:67
verdaccio overlay-only id: globalThis.AbortSignal.throwIfAborted 4 e.g. packages/search/src/search-pages.ts:25
verdaccio overlay-only id: globalThis.NodeJS.ErrnoException.code 1 e.g. packages/plugins/htpasswd/src/htpasswd.ts:169
verdaccio overlay-only id: globalThis.NodeJS.ReadStream.isTTY 2 e.g. packages/admin-cli/src/commands/storage/base.ts:49
verdaccio overlay-only id: globalThis.NodeJS.WriteStream.write 3 e.g. packages/admin-cli/src/commands/storage/base.ts:109
verdaccio overlay-only id: globalThis.require 2 e.g. packages/loaders/src/utils.ts:38
verdaccio overlay-only id: http.IncomingHttpHeaders.authorization 3 e.g. packages/middleware/src/middlewares/log.ts:56
verdaccio overlay-only id: http.IncomingHttpHeaders.cookie 2 e.g. packages/middleware/src/middlewares/log.ts:63
verdaccio overlay-only id: http.IncomingHttpHeaders.host 2 e.g. packages/core/tarball/src/getLocalRegistryTarballUri.ts:20
verdaccio overlay-only id: http.IncomingHttpHeaders.via 1 e.g. packages/middleware/src/middlewares/antiLoop.ts:13
verdaccio overlay-only id: net.Socket.destroy 1 e.g. packages/middleware/src/middlewares/final.ts:62
verdaccio overlay-only id: net.Socket.event:close 2 e.g. packages/middleware/src/middlewares/log.ts:216
verdaccio overlay-only id: net.Socket.event:error 1 e.g. packages/middleware/src/middlewares/log.ts:217
verdaccio overlay-only id: net.Socket.localPort 1 e.g. packages/api/src/v1/login.ts:48
verdaccio overlay-only id: net.Socket.off 1 e.g. packages/web/src/api/search.ts:85
verdaccio overlay-only id: net.Socket.on 3 e.g. packages/middleware/src/middlewares/log.ts:216
verdaccio overlay-only id: net.Socket.remoteAddress 2 e.g. packages/middleware/src/middlewares/log.ts:105
verdaccio overlay-only id: net.Socket.removeListener 2 e.g. packages/middleware/src/middlewares/log.ts:149
verdaccio overlay-only id: readline.Interface.close 1 e.g. packages/admin-cli/src/commands/storage/base.ts:116
verdaccio overlay-only id: readline.Interface.question 1 e.g. packages/admin-cli/src/commands/storage/base.ts:114
verdaccio overlay-only id: stream.Duplex.event:end 1 e.g. packages/store/src/storage.ts:397
verdaccio overlay-only id: stream.Duplex.event:error 2 e.g. packages/store/src/storage.ts:409
verdaccio overlay-only id: stream.PassThrough.on 4 e.g. packages/store/src/storage.ts:396
verdaccio overlay-only id: stream.PassThrough.once 2 e.g. packages/store/src/storage.ts:397
verdaccio overlay-only id: stream.PassThrough.resume 3 e.g. packages/store/src/storage.ts:416
verdaccio overlay-only id: stream.Readable.event:error 2 e.g. packages/search/src/search.ts:100
verdaccio overlay-only id: stream.Readable.on 4 e.g. packages/search/src/search.ts:100
verdaccio overlay-only id: stream.Writable.write 22 e.g. packages/admin-cli/src/commands/storage/base.ts:29
```

### The run's other lines

```
generated: 16082 of 17120 surface ids, 350309 branches (read and write forms); no form (C79): 1038 ids; 3.0 s
rule-test poi-propagator: 0.32 s, passed 2, failed 0
rule-test poi-propagator size: 2 rules, 2 fixture files
rule-test poi-sink: 0.33 s, passed 2, failed 0
rule-test poi-sink size: 5 rules, 2 fixture files
rule-test poi-source: 1.05 s, passed 2, failed 0
rule-test poi-source size: 4 rules, 2 fixture files
built-in ids: 2053
shape defects: 0
GO
```
