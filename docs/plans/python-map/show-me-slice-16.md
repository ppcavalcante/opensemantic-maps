## Delivered

Every id in slice 16's modules is now decided in `maps/python.yaml`. Those modules are `asyncio`, `concurrent`, `multiprocessing`, `threading`, `queue`, `sched` and `contextvars`, plus the removed `asyncore` and `asynchat`. The slice decided 1,277 ids: 130 entries (140 labels) and 1,147 exclusions. No signature changed: Engineering made no generator, test or hand-fixture change.

```diff
 maps/python.yaml      +1,366 lines, 0 deleted (no existing decision changed)
-  entries   981                 exclusions 5,423
+  entries 1,111 (1,181 labels)  exclusions 6,570
 coverage/python-coverage.json   22,396 items: 1,111 mapped, 6,570 excluded,
                                 14,715 unreviewed                (generated)
 rules/python/   1,181 rules, 2,963,512 -> 3,325,355 bytes        (generated)
 tests/python/generated/                                          (generated)
```

| group | modules | ids | entries | exclusions |
|---|---|---:|---:|---:|
| A | asyncio core | 296 | 38 | 258 |
| B | asyncio I/O | 181 | 31 | 150 |
| C | multiprocessing connection, context, managers, reduction, util | 253 | 32 | 221 |
| D | multiprocessing (rest), concurrent | 351 | 18 | 333 |
| E | threading, queue, sched, contextvars, asyncore, asynchat | 196 | 11 | 185 |

**The one main-agent edit to a fragment: reconciling C with D.** Group C labelled `context.BaseContext.Manager`, `BaseContext.Pool` and `managers.SyncManager.Pool` as sink/process-exec. Group D excluded `multiprocessing.Pool`, `multiprocessing.Manager` and `process.BaseProcess.start`. D's reasons: these run the program's own Python callable, which is the goroutine analogue with no Go entry (go.yaml L1531), and they steer no binary or argv, so `os/exec.Command` (L982) does not apply. The main agent sided with D. If every pool were a process-exec sink, every function using one would become a source∩sink candidate, which is the "untyped receivers that make every function contain a sink" failure in CLAUDE.md. As a result, C's three factories became exclusions, and `managers.BaseManager.start` keeps only entrypoint/rpc. `set_executable` stays sink/process-exec because it chooses the binary.

**Judgement calls to confirm.** All eight were kept as classified, except item 1:
1. Worker starts are not process-exec (`Pool`, `Manager`, `Process.start`, `Executor.submit`, and the context and SyncManager factories). `set_executable` is process-exec, and `BaseManager.start` is entrypoint/rpc.
2. Unpickling reads (`Connection.recv`, `queues.Queue.get`/`get_nowait`, `SimpleQueue.get`, `ForkingPickler.loads`) are sink/deserialize and also a source, whose facet follows the transport: network, ipc or deserialized.
3. `answer_challenge` is crypto/hash, and `deliver_challenge` is guard/authn.
4. The `multiprocessing.util` logging helpers are sink/log-write, although they do nothing until `get_logger`/`log_to_stderr` is called.
5. `contextvars.ContextVar.set` is propagator/collection (`context.WithValue`, go.yaml L42). It is the map's first propagator/collection entry.
6. Named pipes (`IocpProactor.connect_pipe`, `ProactorEventLoop.create_pipe_connection`) are outbound network, because a `\\server\pipe` address reaches another host over SMB.
7. Timers and schedulers (`threading.Timer`, `sched.scheduler.enter`/`enterabs`, `loop.call_later`/`call_at`/`call_soon`) are excluded. No map uses entrypoint/scheduled.
8. Stream accessors carry network labels. `create_datagram_endpoint` is net-outbound and entrypoint/event. `get_extra_info` is source/network, so `peercert` is visible, but every `get_extra_info('peername')` call also gets a point. `StreamReader.read*` is source/network even when it reads a subprocess pipe.

## Proof

Before this slice, 1,277 ids in these modules were unreviewed. Afterwards, none are.

```
unreviewed ids in slice 16's modules -> 0
make check       exit 0; Ran 183 tests OK (skipped=92); passed=70 failed=0
make oracle-test Ran 148 tests OK (skipped=4); T46 0 mismatches (Engineering)
make regress     exit 0; Go corpora: no Go-visible file changed
  pip   recall 92.3%  precision 93.4%  points 1337 -> 1337, diff empty
  borg  recall 93.7%  precision 88.8%  points 1460 -> 1460, diff empty
source-sink      pip 18 functions (=), borg 34 (=); no new hits to read
scan wall time   pip 101.38 s, then 126.34 s on a repeat; borg 151.36 s
fragment check   scan-results/slice16/check.py -> ALL OK
```

The Reviews column for this row is `none`, and the fragment check stands in (`reviews: fragment-check=OK`). C54 holds: recall is at least 90% on both corpora. `io.BufferedIOBase.read` and `logging.Logger.info` stay carried by name to slice 22. Every scan finished under 9% of `SCAN_SECONDS` (1800).

## Limits

- **The corpora cannot witness this slice's labels**, as in slice 15. pip and borg use none of the 1,277 ids (`comm`: 0 and 0), so their points are identical. The 130 new entries are checked only by the generated fixtures and the precedent citations.
- **Scan time is noisy on this machine.** The same pip scan varied by 25% between runs, under load averages of 19–41. A trend against slice 15 (68 s / 94 s) therefore cannot be measured here, and the quiet-machine re-time is still open.
- Peer bytes that arrive as a parameter of an override (`collect_incoming_data`, `data_received`) are invisible. Only `listen`/`create_server` and explicit `recv`/`read` calls are labelled.
- `asyncore.file_dispatcher` inherits `dispatcher.recv`, so a pipe read through it is labelled source/network.

## Next

Slice 17 is "Classified: data formats, parsers and archives". It covers `xml`, `pyexpat`, `json`, `pickle`, `pickletools`, `copyreg`, `marshal`, `shelve`, `dbm`, `sqlite3`, `csv`, `configparser`, `plistlib`, `tomllib`, `zipfile`, `tarfile`, `zlib`, `gzip`, `bz2`, `lzma`, `compression`, `base64`, `binascii`, `struct`, `codecs`, `html` and `quopri`, plus the removed `xdrlib`, `uu` and `mailcap`. C50 counted 2,488 items; that count is re-measured at the slice's start, with a split if it exceeds 3,500. Its acceptance is as slice 13, and its Reviews column is `none`.

## Recommendation

Continue to Slice 17. Slice 16's witness passes, no existing decision changed, and C54 shows no shortfall. First confirm the eight judgement calls or name the ones to change. Item 1 is the main agent's own call.

Slice 16 complete (router complete-slice recorded); slices 1–16 done, 17–22 open; Gates 1–4 approved.

Sources: evidence/slice-16.md; 04-slices.md (Slice 16 and 17 rows, `### Slice 16 interfaces`, `### Slice 17 interfaces`, C50); 00-status.md (slice 16 proof line, C54 note); commits 2c264a7, 92b7e22.

Continue to Slice 17 (classify data formats, parsers and archives), or what should change?
