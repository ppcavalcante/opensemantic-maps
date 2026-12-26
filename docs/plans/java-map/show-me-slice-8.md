## Delivered

Slice 8 classifies I/O, files and archives: every one of the 1,946 ids of its twelve packages is mapped or excluded with a reason (245 mapped, 1,701 excluded, unreviewed 0). It adds the first propagator and sanitizer entries. No tool code and no `build/` file changed, so signatures are unchanged. Diff from 9ce9e6d to dd49061:

```text
maps/java.yaml                      changed: 245 entries (270 labels), 271 exclusions (104 exact, 167 globs); 33 via: [typed]
rules/java/poi-{config,entrypoint,sink,source}.yaml   regenerated
rules/java/poi-{propagator,sanitizer}.yaml            new (generated)
tests/java/generated/poi-*/01.java  regenerated, one per role; coverage/java-coverage.json regenerated
tests/tools/test_lang_java.py       changed: T23 retargeted (red: AssertionError: 217 != 8), then L4: each seed id stays decided
                                    (red: "java.lang.System.getProperty: a seed id is neither mapped nor excluded")
```

Labels: sink 114, source 108, config/permission 23, sanitizer 13, propagator 8, entrypoint/event 4. Seed entries `FileInputStream` (gains source/file-read) and `PosixFilePermission.OTHERS_WRITE` were re-decided (C57).

## Proof

```text
promise               -> witness (N=8, final bytes)            -> observed (direct witness, main agent)
coverage              -> (1) coverage.py per package           -> unreviewed 0; mapped + excluded 1946
CI contract           -> (2) make generate && make check       -> exit=0; passed=76 failed=0; timed out 0; 875 s
recall/precision C75  -> (3) make regress-java                 -> remoting 104/104 (1.0000), Stapler 31/32 (0.9688); precision 100.0% both
floor                 -> (3) floor lines                       -> remoting 14/39 (was 3/39), Stapler 3/25 (was 2/25); real 90.96 s
Go/Python (C59)       -> (4) regress diff                      -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                     -> 1: remoting ClassFilter.java:202 loadPatternOverride (real co-location, no defect claimed)
```

The one miss is `File.getAbsoluteFile` at Stapler `AbstractWebAppMain.java:175` (a non-JDK producer). Four `Path.startsWith` over-matches (Stapler precision 88.2%) were fixed with `via: [typed]`. Reviews: label review **FIX, FIX, then SHIP** in round 3 (C81); **qa=VERIFIED**.

## Judgement calls (C72: confirm or correct each before slice 9)

Decided by rule or precedent, listed for completeness: **3** open-for-read/write openers are sink/file-write (`os.OpenFile`, `builtins.open`) | **13** decompressors `GZIPInputStream`, `InflaterInputStream`, `Inflater.inflate` are propagator/copy (but see flag below) | **17** non-confining path calls are sanitizer/path-normalize, "does NOT confine" (D18.2) | **19** `Path.resolve`/`resolveSibling` propagator/concat (`filepath.Join`) | **20** `File.list` sink + source/file-read (`os.listdir`); `listFiles`, `Files.list`/`walk`/`find`/... sink/file-read only | **22** `transferTo` source/file-read, `FileChannel.transferFrom` sink/file-write | **23** `Console.readLine`/`readPassword`/..., `IO.readln`, `FileDescriptor.in` source/ipc.

Open (choice -> alternative). **Bold** = flagged by implementer or reviewers:

| # | API(s) | choice | alternative |
|---|---|---|---|
| 1 | `InputStream`/`Reader`/`Writer` read/write, wrappers, generic channels | excluded; file types mapped | source/file-read on `InputStream.read`/`Reader.read` |
| 2 | `FileInputStream`, `FileReader`, `Files.newInputStream`, `newBufferedReader`, SPI | add source/file-read on the stream | path sink only (`os.Open`) |
| 4 | `PrintWriter`/`PrintStream` constructors | excluded (gap: `new PrintWriter(userPath)`) | sink/file-write, or hand-fixture entry |
| 5 | `SocketChannel.open` | sink/net-outbound | exclude (loses `JnlpAgentEndpoint.java:231`) |
| 6 | `ServerSocketChannel`/`AsynchronousServerSocketChannel`/`DatagramChannel.bind`, `MulticastChannel.join` | entrypoint/event | exclude `DatagramChannel.bind` |
| **7** | filter installers/builders (`setObjectInputFilter`, `Config.createFilter`, ...) | config/permission; `checkInput` stays sanitizer/allowlist | **facet open**: no config facet names a deserialization policy |
| 8 | `ObjectInputStream.resolveClass`/`resolveProxyClass` | sink/code-eval (`find_class`) | sink/reflection (slice 10 `Class.forName` must agree) |
| 9 | `defaultReadObject`, `readFields`, `GetField.get` | sink/deserialize + source/deserialized | exclude as hook steps |
| 10 | `ObjectStreamClass.getName` | source/deserialized | exclude as metadata |
| **11** | `DataInput`/`DataInputStream`/`ObjectInputStream` `read<X>` (33 entries) | source/deserialized | both roles, or keep excluded; **over-labels remoting `Checksum.java:33` `in.readLong()`** |
| 12/31 | `ZipFile`/`JarFile` constructors | sink/file-write + deserialize (`OPEN_DELETE`) | file-read + deserialize |
| **13** | `InflaterOutputStream` vs `Inflater.inflate` | **asymmetry**: constructor excluded, `inflate` mapped | map the constructor propagator/copy, or exclude `inflate` |
| 14 | `PosixFilePermission.OTHERS_WRITE` | config/permission | exclude (Python excludes `stat.S_IWOTH`; T23 kind check would fail) |
| 15 | `PosixFilePermissions.asFileAttribute` | config/permission; `fromString` excluded | map `fromString` instead |
| 16 | `Files.setAttribute`, SPI `setAttribute`; `DosFileAttributeView.setReadOnly` | config/permission | sink/file-write |
| 18 | `Path.startsWith` | sanitizer/path-normalize, typed-only | exclude under D18.6 |
| 21 | `Files.mismatch`; `probeContentType` | sink/file-read; excluded | map `probeContentType` |
| 24 | `FilePermission`, `JarEntry.getCodeSigners`, `PathMatcher.matches`, `Manifest` | excluded | guard/authz, guard/authn, sanitizer/allowlist, sink/deserialize |
| 25 | `FileSystemProvider` methods | labels of the `Files` callers | exclude the SPI |
| 26 | `newByteChannel` (Files, SecureDirectoryStream, SPI) | + source/file-read | file-write only |
| 27 | `FileChannel.map` | source/file-read + sink/file-write | source only, or map `force` |
| 28 | `ObjectStreamField.getName` | excluded | source/deserialized |
| 29 | `Externalizable.readExternal`/`writeExternal`, `validateObject` | excluded | entrypoint/event |
| 30 | `FileSystems.newFileSystem`, SPI `newFileSystem` | sink/file-write + deserialize | add file-read |
| **32** | every path sanitizer and instance channel entry | **typed-only** (breadth) | restrict only measured entries, or fix the generator |
| **33** | `File` instance sinks/config, SPI sinks, other instance entries | **keep chain forms** (can only create a co-location) | typed-only everywhere (loses `f.getParentFile().mkdirs()` etc.) |

## Limits

- Limit 1, open generator limit: producer chains `$X.$P(...).m(...)` match by producer name only. Calls 32 and 33 handle it in the map; chain exposures such as `req.getFile("x").delete()` remain. A generator fix touches `build/lang/java.py`'s C65 forms and so is a routing decision (Gate 4 update).
- `make check` time: 875 s for generate and check together, under the 300 s per-file limit (C83); the 920 s upper figure in the request is not in slice-8.md.
- `DataInput.read<X>` reaches ten `javax.imageio.stream` types (Limits 7). Slice 5 limit 2 stays open; slice 9 is a candidate.
- Judgement calls 1-33 are unconfirmed (C72). render: not inspected.

## Next

Slice 9, classified: network (1,358 ids). Under C72 it starts after your answer on calls 1-33; each answer becomes a row in 04-slices.md, and a correction is applied before slice 9.

## Recommendation

Confirm the calls, deciding the flagged ones explicitly: call 7's facet, call 13's asymmetry, call 11's `Checksum.java:33` cost, and the 32/33 line. All five witness blocks passed, the label review shipped in round 3, and QA verified.

Slice 8 is complete. The completion commit is dd49061; the proof-line commit 5f8752b has been pushed.

Sources: evidence/slice-8.md (Files, Counts, Witness results, Recall/floor/regress, over-matches fixed, Judgement calls 1-33, source-sink hits read, Label review, Deviations, tdd, Limits, Direct witness, Reviews); 04-slices.md (slice 8 and 9 rows, Slice 8 interfaces, C72, C75, C81); 00-status.md Slice 8.

Confirm slice 8's judgement calls as listed, or say which to change?
