## Delivered

Every one of slice 17's 1,113 ids is now decided: 188 mapped, 925 excluded, 0 unreviewed (fs 118/664, fs/promises 43/82, path 6/20, sqlite 20/139, vfs 1/20). The whole map: 17120 symbols, mapped 412, excluded 4087, unreviewed 12621. The 188 entries carry 210 labels.

| effect | what is mapped | label |
|---|---|---|
| file reads | `readFile`, `readdir` (Sync, `__promisify__`, `fs/promises` forms add the source), `fs.read`/`readv`, `createReadStream`/`new fs.ReadStream`, `ReadStream.read`/`event:data`, `openAsBlob`, `Dir.read`; `access` (all forms); `glob`; `vfs.RealFSProvider` | sink/file-read, source/file-read |
| file writes | `writeFile`, `open` (args `[0, 1, 2]`), `fs.write`/`writev` (`[1]`), `ftruncate`, `utimes`, `mkdtemp`, `Utf8Stream`; `copyFile`/`cp` (read + write) | sink/file-write |
| write streams | `fs.WriteStream.write` (seed, kept), `WriteStream.end` | sink/file-write |
| FileHandle | 15 members, `[ctor, typed]`; `fs/promises.open` and `opendir` also carry source/file-read | sink, config, source |
| permissions | `chmod`/`chown` families, `FileHandle.chmod`/`chown` | config/permission |
| path helpers | `path.join` (seed, kept), `path.format`; `path.resolve` (both); `basename`, `normalize`, `relative`, `realpath` (non-callback forms) | propagator/concat; sanitizer/path-normalize |
| sqlite | `exec`, `prepare`, `SQLTagStore.*`; `StatementSync.all`/`get`/`iterate`; `loadExtension`/`enableLoadExtension`; `deserialize`; `setAuthorizer`; `enableDefensive`, `limits`, three `DatabaseSyncOptions` fields; `new DatabaseSync`, `backup` | sql, database, code-eval, deserialize, guard/authz, config, file-write |

New role file: `rules/javascript/poi-sanitizer.yaml` (the first sanitizer entries). No generator change.

Under C135, one existing `ruleid:` line in each of `tests/javascript/poi-sink.{js,ts}` was extended:

```diff
- // ruleid: poi-javascript-sink-file-write--fs-WriteStream-write
+ // ruleid: poi-javascript-sink-file-write--fs-WriteStream-write, poi-javascript-sink-file-write--fs-createWriteStream
```

A stacked second line failed with `missed lines: [11], incorrect lines: [12]`. After the change: `4/4: ✓ All tests passed`.

## Proof

```diff
- pm2       map      oracle sites  973, found  967 -> 99.4%
+ pm2       map      oracle sites 1254, found 1247 -> 99.4%;  precision 100.0%
- pm2       +overlay oracle sites  973, found  968 -> 99.5%
+ pm2       +overlay oracle sites 1254, found 1249 -> 99.6%;  precision 100.0%
- verdaccio map      oracle sites  159, found  128 -> 80.5%
+ verdaccio map      oracle sites  308, found  262 -> 85.1%;  precision 100.0%
- verdaccio +overlay oracle sites  159, found  158 -> 99.4%
+ verdaccio +overlay oracle sites  308, found  307 -> 99.7%;  precision 100.0%
```

With +overlay, no slice 17 id has a miss. The 16 map-alone misses are function values aliased across files (verdaccio 15, pm2 1).

pm2 still has the same 63 `source-sink` functions as slice 16, and verdaccio has none. File-read and database sources are not external sources, so the new file sinks added no pairs. 24 of the 63 gained slice 17 points: 15 have file sinks and were read for this slice, and 9 have only path or `fs.chown` points and were read again. Seven of them have a real flow from an environment variable into a slice 17 file sink:
- `lib/API.js:669` API._startScript: `process.env.PWD` names where `fs.writeFileSync` writes the app config.
- `lib/API/Extra.js:617` generateSample: `process.env.PWD` names where `ecosystem.config.js` is written.
- `lib/API/Startup.js:198` startup: `USER`/`LOGNAME`/`HOME` name the init-script destination of `fs.writeFileSync`.
- `lib/ProcessContainer.js:36` ProcessContainer: the pid file path decoded from `process.env.pm2_env` is written.
- `lib/ProcessContainerBun.js:31` ProcessContainer: the same pid-file write.
- `lib/API/Serve.js:1` `<module>`: `PM2_HOME` is joined to `agent.json5`, which `fs.readFileSync` reads.
- `lib/Common.js:359` resolveNodeInterpreter: `NVM_DIR`/`NVM_HOME` reach `fs.accessSync`.

Direct witness at 8e96f37:
- `RULE_TEST_SECONDS=300 make check` exit 0: 565 tests OK, rule tests `passed=192 failed=0`, 0 timed out, slowest JS pair 3.37 s.
- `make js-test` exit 0: 189 and 131 tests OK.
- The regress diff printed nothing (18 sha256).

Reviews:
- code review: SHIP twice, with three and then two MINORs, all fixed.
- label review: FIX FIRST, then SHIP. Its MAJOR was that FileHandle and async Dir content got no source in untyped code. The fix: `fs/promises.open` and `opendir` now carry source/file-read.
- security: not run, since no tool code changed (C125).
- QA: VERIFIED, no findings.

## Judgement calls (C124)

Confirm or correct each one by number. `[!]` marks the flagged calls.

1. [!] Callback `readFile`/`readdir`/`realpath` carry the sink only, and the other forms add the source. Cost: pm2's 13+2 and verdaccio's 3+1 callback sites have no source point.
2. [!] `path.resolve` is propagator/concat and sanitizer/path-normalize ("does NOT confine"). Cost: every caller (pm2 39, verdaccio 29) drops out of `sink − sanitizer`.
3. [!] `basename`, `normalize` and `relative` are sanitizers, `path.format` is a propagator, and the lexical helpers are excluded. Cost: `basename` (pm2 13, verdaccio 4) drops functions from `sink − sanitizer`, and `path.parse(p).base` gets no point.
5. [!] `access` (all forms) is sink/file-read, and `exists`/`stat` are excluded as metadata. Cost: pm2's 25 `existsSync` and 12 `statSync` sites are no points, while its 6 `access` sites are sinks.
6. [!] `open` (all forms) is sink/file-write on `[0, 1, 2]`, and `fs/promises.open` adds source/file-read. Cost: a read-only open is a file-write point.
11. [!] Read streams are sink+source at the create, and `read`/`event:data` are sources. Cost: a `data` read gets two source points, and the excluded consumers rely on the create.
12. [!] `WriteStream.write`/`end` are sink/file-write, and `FileHandle.createWriteStream` is excluded. Cost: a bare `end()` is a point, and slice 22 may conflict (Limits 1).
14. [!] FileHandle's 15 members are `[ctor, typed]`, and the openers carry the source. Cost: in untyped JS the read is marked at the `open`, and every awaited open is a source point.
19. [!] sqlite follows sqlite3/JDBC: `exec`/`prepare` sql, `all`/`get`/`iterate` database, `run` excluded. Cost: untyped `stmt.all()` and `this.db.exec(q)` get no point, and a project `.prepare(`/`.iterate(` beside `node:sqlite` over-matches.
20. [!] `SQLTagStore.all`/`get`/`iterate` are sql+database, and `run` is sql, all `[typed]`. Cost: an untyped tag store gets no point, and a literal template is a sql point anyway.
4. `path.join` stays propagator/concat. Cost: none new.
7. Listing calls: non-callback `readdir`, `fs/promises.opendir` and `Dir.read` are sources, and `glob` is a sink only. Cost: glob's returned names get no source.
8. `copyFile`/`cp` carry file-read and file-write. Cost: two points per call.
9. `chmod`/`chown` are config/permission, and `utimes` is file-write. Cost: an env-named `chown` is no `source-sink` pair (`Daemon.js:110`, :139).
10. Non-callback `realpath` forms are sanitizers, and the callback forms are excluded. Cost: a callback `realpath` marks no function as sanitized.
13. `new fs.ReadStream`/`WriteStream` are mapped like their create functions. Cost: none measured, 0 sites.
15. `Utf8Stream` constructor, `write` and `reopen` are file-write. Cost: none measured.
16. `mkdtemp` and its disposable forms are file-write, and `DisposableTempDir.remove` is excluded. Cost: that removal has no point.
17. `watch`/`watchFile`/`unwatchFile` are excluded as metadata. Cost: change-event file names get no source.
18. `fs.openAsBlob` is sink+source/file-read. Cost: none measured.
21. Other sqlite: extensions are code-eval, `setAuthorizer` is guard/authz, `enableDefensive`/`limits`/options are config, `deserialize` is `[ctor, typed]`, `backup` is file-write `[1]`, and `applyChangeset`/`function`/`aggregate` are excluded. Cost: options written as a literal get no point, and a changeset gets no deserialize point.
22. `vfs.RealFSProvider` is sink/file-read, and the rest of vfs is excluded. Cost: reads through a virtual fs have no point.
23. `fs.write`/`writev` are file-write on `[1]`, `ftruncate` is file-write, and `close`/`fsync` are excluded. Cost: writes to fd 1 or 2 are file-write points.

## Limits

1. Inherited `stream`/`events` rows (`ReadStream.read`, `WriteStream.write`/`end`, …) are decided before slice 22, which C34 (2) flags on conflict.
2. Function values aliased across files (verdaccio `fs.ts`, pm2 `var p = path`) are map-alone misses (15) that only the overlay credits.
3. `await` hides a made FileHandle or Dir, so their reads are marked at the open, and untyped handle writes have only the open's sink.
4. No surface id carries VirtualFileSystem's fs methods or `Dirent.name`.
5. No corpus measures sqlite, vfs, `Utf8Stream`, FileHandle members, `Dir.read`, `openAsBlob`, `glob`, `cp`, `copyFile` and the other listed calls. Fixtures and probe only.
6. Default-via `DatabaseSync` members and `StatementSync.iterate` match by name in any file importing `node:sqlite`.
7. sqlite constructor options written as a literal get no point. A literal-key form is a later choice (C133 (b)).

## Next

Slice 18, classification of network (`http`, `https`, `net`, `tls`, `dns`, `dns/promises`, `dgram`, `url`, `querystring`, `punycode`; 2306 ids). Per C124, it waits on your answer to judgement calls 1–23.

## Recommendation

Continue. Every witness passes, precision is 100% on both corpora, the regress diff is empty, all 63 source-sink functions were read, and QA found nothing. Calls 2 and 3 decide how much `sink − sanitizer` loses. Calls 14, 19 and 20 trade untyped recall for precision.

Status: slice 17 is complete, and its proof line is in 00-status.md (9499b71). Slice 18 is next. Answering "continue" confirms judgement calls 1–23 as recorded. A correction should name the call number.

Sources: evidence/slice-17.md (Files, Counts, Witness results, Recall, Judgement calls, source-sink hits read, Label review, Deviations, Limits, Rework 1, Direct witness, Reviews); 04-slices.md rows 17–18, C135; 00-status.md; show-me-slice-16.md (slice 16 recall).

Continue to slice 18, or re-steer?
