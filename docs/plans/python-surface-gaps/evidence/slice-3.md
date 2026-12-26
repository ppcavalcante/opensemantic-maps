# Slice 3: classify the 611 new ids whose last part does not start with `_`

Subject: HEAD 7c0ae57 plus this slice's uncommitted changes, branch
`python-bundled-crosscheck`, 2026-09-29. Engine: `../opengrep/bin/opengrep`
(1.30.0, 43622ac0b). Only `maps/python.yaml` was edited by hand; `rules/python/`,
`tests/python/generated/` and `coverage/python-coverage.json` are `make generate`
output. The TDD lines are in `tdd-slice-3.md`.

## Method

- The 611 ids are `coverage.py --list unreviewed` at the start, filtered with
  `grep -vE '\._[^.]*$'` (the witness's own filter). The 127 ids whose last part
  starts with `_` were not touched; they are slice 4. `_ctypes._CField` itself is
  one of them, so only its members `.offset` and `.size` are classified here.
- Each id was given a twin or a live sibling whose committed decision it copies
  (the slice rules: a removed member like its live siblings, a re-owned member
  like its folded twin's siblings, N5 and the unlinked duplicates exactly like
  their twin, C11's override with its base entry's label). An id with no fitting
  twin got its own reason or note, citing the nearest precedent.
- Removed members were read in the pinned CPython sources available here where
  the label depended on the body: 3.11.6 (`~/.pyenv`) for `webbrowser.Grail`,
  `webbrowser.Galeon` and the `certfile`/`keyfile`/`ssl_version` attributes; 3.12
  for `webbrowser.MacOSX`; 3.13 for `urllib.request.URLopener`. The 3.15 additions
  were read in typeshed only (mypy 2.3.1's stubs); no 3.15 source is pinned.
- Every exclusion names one id (`match:` without `*?[`); 0 globs were added (the
  diff's new `match:` values contain no glob character).
- After the edit, `build/fmt_map.py maps/python.yaml` put the file in canonical
  form, which `make check` requires. It changed only the quoting of 7 new lines.
  The final map diff is 632 added lines (611 ids and 21 new section headers) and
  0 removed lines.

## Groups classified

611 ids: **64 entries** (68 labels) and **547 exclusions**. No committed decision
changed.

| Group | Ids | Entries | Exclusions | Entry labels |
|---|---|---|---|---|
| ssl-urllib: `ssl.*`, `urllib.*` (the cross-check names) | 50 | 16 | 34 | config/tls 5, sink/net-outbound 5, sink/file-read 3, source/ipc 2, crypto/rng 1, crypto/key-material 1, guard/authn 1, source/network 1, sink/file-write 1 |
| asyncio: child watchers, policies, `trsock`, `coroutines`, `taskgroups` | 74 | 13 | 61 | source/network 7, sink/net-outbound 4, entrypoint/event 1, crypto/cipher 1 |
| import-system: `importlib.*`, `_typeshed.importlib`, `pkgutil`, `zipimport`, `modulefinder`, `site`, `sys`, `types.LazyImportType` | 62 | 4 | 58 | sink/code-eval 3, propagator/concat 1 |
| twins: `_typeshed.wsgi.*`, `zipfile.CompleteDirs`, `_ctypes._CField` members | 13 | 5 | 8 | source/http-request 3, sink/log-write 2 |
| profiling: `profiling.*` (3.15), `pstats` | 108 | 8 | 100 | sink/file-write 7, sink/file-read 1 |
| os-platform: `os`, `stat`, `socket`, `resource`, `mmap`, `genericpath`, `pty`, `winreg`, `multiprocessing.reduction` | 101 | 1 | 100 | sink/file-write 1 |
| net-clients: `ftplib`, `http`, `imaplib`, `poplib`, `smtplib`, `smtpd`, `webbrowser` | 20 | 7 | 13 | sink/process-exec 3, sink/net-outbound 2, config/tls 1, entrypoint/event 1 |
| data: `binascii`, `zlib`, `hashlib`, `json`, `xml`, `wave`, `dbm`, `shelve`, `sqlite3`, `configparser`, `gettext`, `locale`, `calendar`, `datetime`, `decimal`, `math`, `unicodedata`, `builtins`, `re`, `sre_*`, `gzip` | 101 | 9 | 92 | sanitizer/allowlist 4, propagator/copy 3, propagator/format 1, crypto/kdf 1 |
| language: `ast`, `dis`, `opcode`, `inspect`, `symtable`, `token(ize)`, `typing`, `types`, `unittest`, `pdb`, `pydoc`, `warnings`, `threading`, `tkinter`, `_tkinter`, `turtle`, `ipaddress`, `pathlib` | 82 | 1 | 81 | sink/file-write 1 |
| **Total** | **611** | **64** | **547** | 68 labels |

All labels over the slice: sink/net-outbound 11, sink/file-write 10, source/network 8,
config/tls 6, sink/file-read 4, sanitizer/allowlist 4, sink/code-eval 3,
sink/process-exec 3, propagator/copy 3, source/http-request 3, entrypoint/event 2,
sink/log-write 2, source/ipc 2, and 1 each of guard/authn, crypto/rng, crypto/kdf,
crypto/key-material, crypto/cipher, propagator/concat, propagator/format.

The rules named in the slice plan:
- **Cross-check names.** `ssl.wrap_socket` is an entry with three labels: config/tls
  (it builds a context whose `verify_mode` defaults to `CERT_NONE`), sink/file-read and
  crypto/key-material (keyfile, certfile and ca_certs are loaded by path).
  `ssl.match_hostname` is guard/authn (crypto/x509.Certificate.VerifyHostname,
  go.yaml L238). `urllib.request.URLopener` and `FancyURLopener` are excluded as opener
  classes, as `OpenerDirector` is. Their members follow the live handler twins:
  `open` is sink/net-outbound + source/network; `open_http(s)` and `open_ftp` are
  net-outbound; `open_file` and `open_local_file` are sink/file-read; `retrieve` is
  net-outbound + file-write. The redirect, auth and error hooks and `open_data` are
  excluded as their handler twins are.
- **Re-owned members.** The six `get_child_watcher`/`set_child_watcher` ids on
  `AbstractEventLoopPolicy`, `DefaultEventLoopPolicy` and `WindowsSelectorEventLoopPolicy`
  are excluded with the policy siblings' reason, extended to name the watcher.
- **C11.** `importlib.resources.simple.ResourceContainer.joinpath` is propagator/concat,
  the label of its base entry `importlib.resources.abc.Traversable.joinpath`.
- **N5 and the unlinked duplicates.**
  - `asyncio.windows_events.WindowsProactorEventLoopPolicy` copies
    `asyncio.DefaultEventLoopPolicy`.
  - `zipfile.CompleteDirs`, `.make` and `.resolve_dir` copy `zipfile._path.CompleteDirs.*`.
  - `_typeshed.wsgi.ErrorStream`/`InputStream` and their 6 members copy `wsgiref.types.*`:
    3 source/http-request, 2 sink/log-write and 3 exclusions.
  - `_ctypes._CField.offset` and `.size` copy `_ctypes.CField.*`.

## Judgement calls to confirm

1. **`asyncio.trsock.TransportSocket`'s removed methods follow the socket, not their
   live siblings.** The class's live members are excluded because "it has no
   recv/send/connect". Until 3.11, though, the class forwarded `recv*`, `connect*`,
   `sendto`, `sendmsg`, `listen`, `makefile` and `sendmsg_afalg` to the socket, with a
   DeprecationWarning. These 13 methods are entries labelled as their
   `socket.SocketType`/`socket.socket` twins are. The other 10, such as `send` and
   `accept`, are excluded as their twins are.
2. **`_typeshed.importlib.LoaderProtocol.load_module` is sink/code-eval**, as
   `importlib.abc.Loader.load_module` is. Its `_typeshed.importlib` siblings are
   excluded as stub-only shapes. The difference: `pkgutil.get_loader` and `find_loader`
   return this type, so `get_loader(n).load_module(n)` is a typed call that runs code.
   The class itself is excluded, as its siblings are.
3. **`FancyURLopener.get_user_passwd` is source/ipc**, as `prompt_user_passwd` is. It
   returns cached credentials, and prompts on the terminal only on a cache miss.
4. **`webbrowser.Grail.open` is sink/net-outbound**, not process-exec like
   `BaseBrowser.open`. In the 3.11.6 source (L405–L449) it connects to Grail's Unix
   socket under `<tempdir>/.grail-unix` and sends `LOAD <url>`, and starts no process.
   The destination is fixed; the URL is the payload.
5. **`site.StartupState` (3.15).** `addsitedir` and `addsitepackages` are
   sink/code-eval, as `site.addsitedir` and `site.addsitepackages` are. `process()` and
   the class are excluded. This reads the stub only: `__slots__` names
   `_importexecs`/`_entrypoints`, so collection and execution appear to be split.
   No 3.15 source is pinned to confirm it.
6. **`profiling.sampling.stack_collector.DiffFlamegraphCollector` is sink/file-read**
   for `baseline_binary_path`. This is a stub-only reading: whether the file is opened
   at construction or at export is not verified.
7. **GeckoCollector's `SpillColumn` and `GeckoThreadSpill` are excluded.** They take a
   directory and write files, but they are internals under the collector's own
   `TemporaryDirectory`. `export(filename)` is the mapped write, on `Collector` and on
   each of the 6 concrete collectors, following interface-at-interface.
8. **`xml.utils.is_valid_name`/`is_valid_text` (3.15) are sanitizer/allowlist**
   ("a strict grammar"). `builtins.str.isidentifier` is excluded as general value
   manipulation, so this is a line drawn between them.
9. **`types.FrameLocalsProxyType` and its `copy`/`pop`/`setdefault`/`update` are
   excluded.** `types.FrameType.f_locals` (sink/reflection) stays the one point.
10. **The removed `certfile`/`keyfile`/`cert_file`/`key_file` attributes are excluded
    as records.** Verified in 3.11.6: `__init__` loads them before anyone reads the
    attribute. `ftplib.FTP_TLS.ssl_version` is config/tls, because it picks the default
    context's protocol and AUTH TLS versus AUTH SSL (3.11.6 `ftplib.py` L716–L752).
11. **`binascii.a2b_hqx` and `rledecode_hqx` (removed 3.11) are propagator/copy**, as
    `a2b_uu` and `zlib.decompress` are. The 3.15 base-85 decoders
    `a2b_ascii85`/`a2b_base85` stay excluded, as `base64.a85decode`/`b85decode` are.
12. **The child-watcher classes and their `add_child_handler` are excluded.** The
    handler runs when the program's own child exits (the `call_soon` precedent); this
    is not entrypoint/event as for `signal.signal`.

## Witness

From the repository root, on the final (formatted) map:

1. Remaining-count: `611` before any change; `0` after.
   `.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | cut -f1 | grep -cvE '\._[^.]*$'`
2. Classified-count: `0` before; `2` after.
   `{ … --list mapped; … --list excluded; } | cut -f1 | grep -cxE 'ssl\.wrap_socket|urllib\.request\.URLopener'`
3. `make check`: exit 0, 820.7 s wall.
   - every map `ok (0 errors)`;
   - `generated output matches maps/`;
   - `coverage/python-coverage.json matches maps/`;
   - `T44: 0 of 2723 surface classes use the MRO fallback: []`;
   - `--- passed=70 failed=0 no-fixture=0 ---`.

   No rule test timed out, so no pair needed a rerun.
4. `make regress`: exit 0, 566.4 s wall. Recall is ≥ 90.0% on both corpora (C27).

   ```
   == pip
       1339 findings, 0 errors
       map      TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1357, over-match 92 -> precision 93.2%; function values (invisible to patterns) 16; counted any=740 unchecked=0 not-in-surface=0 shadowed=0 removed-module=17 dunder=64 private-name=12 ambiguous=0 refused-path=0
   18 functions (source-sink; 530 functions with points)
   == borg
       1414 findings, 0 errors
       map      TOTAL oracle sites 1358, found 1268 -> recall 93.4%; points 1420, over-match 123 -> precision 91.3%; function values (invisible to patterns) 6; counted any=2743 unchecked=0 not-in-surface=0 shadowed=0 removed-module=0 dunder=37 private-name=0 ambiguous=0 refused-path=0
   34 functions (source-sink; 479 functions with points)
   ```

   Both lines equal slice 2's (and 88fa712's). The Go corpora print the numbers in
   `docs/BASELINES.md`, e.g. caddy 93.9% map / 97.6% overlay.

`make generate`: exit 0, 586.1 s.
- `maps/python.yaml: 2507 rules in 8 role files; 8 fixture files`. That is 2,439 + 68,
  one rule per label.
- `coverage/python-coverage.json: 23134 symbols — mapped 2262, excluded 20745, unreviewed 127 (99.45% reviewed); packages done 614/656`.

## New `source-sink` functions: none

- **Before.** Before `make regress` overwrote them, slice 2's `scan-results/pip.poi.jsonl`
  and `borg.poi.jsonl` were copied aside, together with their `compose.py source-sink`
  output. They are the 88fa712 rules' output: pip 100 lines / 18 functions, borg
  191 lines / 34 functions, as slice-2.md records.
- **After.** The `source-sink` lists are identical (`diff` empty). The point records,
  compared as sets without the rule-hash `id`, are also identical: pip 1,330 = 1,330
  and borg 1,393 = 1,393, with 0 only-old and 0 only-new. None of the 64 new entries
  fires on pip or borg, so there is no new hit to read.
- **Why none fires.** A grep of the scanned files for the new entries' names found only:
  - pip `network/session.py:148` `ssl.OPENSSL_VERSION`, which is not a new id;
  - borg `archiver/key_cmds.py:105` `manager.export(args.path)`, which is borg's own
    `KeyManager.export`. The `profiling.sampling` `export` rules match it neither by type
    nor by import.
- **Scope of this check.** pip and borg use only ids decided in the first entry set
  (CLAUDE.md), and these 64 entries are removed or 3.15 names. So recall on the two
  corpora cannot confirm these labels; only the generated fixtures exercise them.

## Direct witness, main agent

Run on the uncommitted slice 3 tree with `/tmp/sg3-witness.sh`:
- (1) remaining-count: `0`.
- (2) classified-count: `2`.
- (3) `make check`: exit 0, `passed=70 failed=0`.
- (4) `make regress`: exit 0.
  - pip: `recall 92.3%`, `precision 93.2%`; 18 `source-sink` functions.
  - borg: `recall 93.4%`, `precision 91.3%`; 34 `source-sink` functions.
  - Both are unchanged from slice 2, so there are no new hits to read.

## Reviews and verdicts (main agent)

- **QA (`sf-verification`):** VERIFIED on `maps/python.yaml` `e00783a7…`. Findings:
  - 611 ids classified. 0 committed lines changed. 0 globs. Every exclusion has a reason.
  - 13 of the 14 duplicates, and N5's 3 ids, carry labels identical to their twins'. `_ctypes._CField` itself is left for slice 4.
  - `ResourceContainer.joinpath` has `Traversable.joinpath`'s label.
  - 133 removed ids were sampled against their live siblings.
- **Flagged for the user; kept as classified, not re-decided:**
  - **Call 7:** the Gecko spill classes (`SpillColumn`, `GeckoThreadSpill`) are excluded. The stub shows they write files at a path the caller chooses. That conflicts with the letter of `effect-not-constructor`/`sink/file-write`; `tempfile.TemporaryDirectory` is mapped as sink/file-write.
  - **Call 1:** the removed methods of `TransportSocket` are labelled like `socket.SocketType`, not like the class's live members. That follows the effect, but departs from the literal slice rule. The committed class reason ("it has no recv/send/connect") is now inaccurate for 3.10.
  - **Borderline:** `inspect.formatargspec` is excluded, while its sibling `inspect.formatargvalues` is propagator/format.
  - **Side note:** the committed `webbrowser.BaseBrowser.open` note ("every controller starts a process here") is inaccurate for `Grail`.
