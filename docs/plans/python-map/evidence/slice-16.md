# Slice 16: classified async and concurrency

Branch `python-map`, base `6425a57`.

**Size check (C50).** On the committed surface, the slice's 9 modules hold 1,305 items; 1,277 of them were unreviewed. The other 28 were already decided in `entry-set-1.yaml` or slice 13 (C67). The Slice 16 interfaces section says 961, which is an older count. Both are under C50's 3,500 limit, so the slice was not split.

**Method (as slices 13 and 15).**
- Five classifier subagents ran in parallel, one per group, with no `via` and no `import`.
- The main agent checked the fragments mechanically with `scan-results/slice16/check.py`, which printed `ALL OK`.
- An Engineering subagent merged them unchanged.

| group | modules | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | asyncio core (events, base_events, futures, tasks, locks, queues, runners, …) | 296 | 38 | 40 | 258 |
| B | asyncio I/O (streams, subprocess, transports, protocols, *_events, windows_utils) | 181 | 31 | 32 | 150 |
| C | multiprocessing connection, context, managers, reduction, util | 253 | 32 | 35 | 221 |
| D | multiprocessing (rest), concurrent | 351 | 18 | 22 | 333 |
| E | threading, queue, sched, contextvars, asyncore, asynchat | 196 | 11 | 11 | 185 |
| total | | 1,277 | 130 | 140 | 1,147 |

**Main-agent reconciliation of C with D (the one edit to a fragment).** The two groups disagreed about starting a worker:
- **D** excluded `multiprocessing.Pool`, `multiprocessing.Manager` and `process.BaseProcess.start`. They run the program's own Python callable, which is the goroutine analogue and has no Go entry (go.yaml L1531). No binary or argv is steered, so `os/exec.Command` (L982) does not apply.
- **C** labelled `context.BaseContext.Manager`, `BaseContext.Pool` and `managers.SyncManager.Pool` as sink/process-exec, and gave `managers.BaseManager.start` sink/process-exec plus entrypoint/rpc, citing `os.fork`.

The main agent sided with D, because labelling every pool a process-exec sink would make every function using one a source∩sink candidate: the "untyped receivers that make every function contain a sink" failure in CLAUDE.md. So:
- C's three factories became exclusions, with a reason that names this reconciliation;
- `BaseManager.start` keeps only entrypoint/rpc, because the server it starts listens and unpickles requests.

`set_executable` stays sink/process-exec in both groups, because it chooses the binary.

## Diff summary

- **`maps/python.yaml`:** entries went from 981 to 1,111 (1,181 labels), and exclusions from 5,423 to 6,570. `git diff --numstat` shows 1,366 lines added and 0 deleted, so no existing decision changed (C67).
- **Generated:**
  - `rules/python/`: 1,181 rules (sink 511, source 351, config 94, sanitizer 81, entrypoint 73, propagator 50, crypto 19, guard 2), growing from 2,963,512 to 3,325,355 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 1,111 are mapped, 6,570 excluded and 14,715 unreviewed.
- Engineering made no generator, test or hand-fixture change.

## Witness (main agent)

```
unreviewed ids in slice 16's modules       -> 0
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (Engineering's run)        -> Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress                                -> exit 0
  pip   1337 findings, 0 errors; TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1355, over-match 90 -> precision 93.4%
  borg  1460 findings, 0 errors; TOTAL oracle sites 1358, found 1273 -> recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed
points before/after (file, line, api, role; slice 15's poi.jsonl saved at scan-results/slice16/before/)
  pip 1337 -> 1337, borg 1460 -> 1460, diff empty on both
source-sink                                 -> pip 18 functions (=), borg 34 (=)
scan wall time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   101.38 s, then 126.34 s on a repeat run   (5.6% / 7.0% of SCAN_SECONDS 1800)
  borg  151.36 s                                  (8.4% of SCAN_SECONDS 1800)
```

**Why nothing moved on the corpora.** As in slice 15, pip and borg use none of the 1,277 ids decided here (`comm` of the oracle ids with the slice's id lists: 0 and 0). The new entries could only add over-match through a shape, and they added none.

**Scan time is noisy on this machine.** The same pip scan took 101 s and then 126 s, a 25% spread, with load averages of 19–41 from other work (smtc-daemon, go builds, other Python jobs). The trend against slice 15 (68 s / 94 s at 1,041 rules) therefore cannot be separated from noise. Every run is below 9% of `SCAN_SECONDS`. The quiet-machine re-time is still open.

## C54

Recall is at least 90% on both corpora, and the points are identical to slice 15. `io.BufferedIOBase.read` and `logging.Logger.info` stay **carried by name to slice 22**.

## New source-sink hits read by hand

There are none: the point lists are identical.

## Judgement calls to confirm

The classifiers and Engineering flagged these decisions. They were kept as classified, except item 1, the main agent's reconciliation.
1. **Worker starts are not process-exec** (`Pool`, `Manager`, `Process.start`, `Executor.submit`, and the context and SyncManager factories). `set_executable` is, and `BaseManager.start` is entrypoint/rpc.
2. **Unpickling reads carry two labels: sink/deserialize and a source.** `multiprocessing.connection.Connection.recv`, `queues.Queue.get`/`get_nowait`, `SimpleQueue.get` and `reduction.ForkingPickler.loads` are sink/deserialize (the encoding/gob precedent). Their source facet follows the transport: network for `Connection` (sockets and socketpairs), ipc for `PipeConnection` and the queues, and deserialized for `ForkingPickler.loads`.
3. **One handshake gets two roles.** `answer_challenge` is crypto/hash, while `deliver_challenge` is guard/authn, because only the deliver side verifies the peer's HMAC.
4. **The `multiprocessing.util` logging helpers** (`debug`, `info`, `sub_debug`, `sub_warning`, `warn`) are sink/log-write, although they are no-ops until `get_logger`/`log_to_stderr` is called.
5. **`contextvars.ContextVar.set` is propagator/collection** (`context.WithValue`, go.yaml L42). This is the map's first propagator/collection entry.
6. **Named pipes are treated as outbound network** in `IocpProactor.connect_pipe` and `ProactorEventLoop.create_pipe_connection`, because a `\\server\pipe` address reaches another host over SMB.
7. **Timers and schedulers are excluded:** `threading.Timer`, `sched.scheduler.enter`/`enterabs` and `loop.call_later`/`call_at`/`call_soon`. go.yaml has no entrypoint/scheduled precedent, since `time.AfterFunc` is in the time remainder (L1583). No map uses entrypoint/scheduled.
8. **Stream accessors carry network labels:**
   - `create_datagram_endpoint` has two labels: net-outbound for `remote_addr` and entrypoint/event for `local_addr`.
   - `get_extra_info` is source/network so that `peercert` (the mTLS identity) is visible, which also puts a point on every `get_extra_info('peername')` call.
   - `StreamReader.read*` is source/network even when the stream is a subprocess pipe. A typed `proc.stdout.read()` therefore carries both the network point and the ipc point from `Process.stdout`.

## Limits

- **The corpora cannot witness this slice's labels.** pip and borg use no newly decided id (the same as slice 15). The 130 new entries are checked by the generated fixtures and the precedent citations only.
- Scan times vary by about 25% between runs on this machine, so a trend across slices is not measurable here.
- An async_chat or asyncio protocol server receives peer bytes as a parameter of an override (`collect_incoming_data`, `data_received`). The map labels call sites, so those sources are invisible. Only `listen`/`create_server` and explicit `recv`/`read` calls are labelled.
- `asyncore.file_dispatcher` inherits `dispatcher.recv` without an override id, so a pipe read through it is labelled source/network.
