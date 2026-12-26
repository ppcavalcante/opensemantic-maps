# Slice 4: classify the 127 ids whose last part starts with `_`

Subject: HEAD 4ea64be plus this slice's uncommitted changes, branch
`python-bundled-crosscheck`, 2026-09-29. Engine: `../opengrep/bin/opengrep`
(1.30.0, 43622ac0b). Only `maps/python.yaml` was edited by hand; `rules/python/`,
`tests/python/generated/` and `coverage/python-coverage.json` are `make generate`
output. The TDD lines are in `tdd-slice-4.md`.

## Method

- The 127 ids are `coverage.py --list unreviewed` at the start (after slice 3, the
  whole unreviewed list; every one has a last part starting with `_`).
- Rule used for "public role" versus "implementation helper" (04-slices.md, Slice 4
  interfaces). A private name has a public role when programs outside its module
  call or assign it as API: `ssl._create_unverified_context`,
  `ssl._create_default_https_context`, `os._exit`, `sys._getframe`, `sys._xoptions`.
  Those are labelled by their effect, and where the effect has a committed twin, as
  the twin is. An implementation helper is called only by its own module. It is
  excluded, and the reason names the public point that reaches it: mapped
  (`html.unescape`) or excluded (`xml.sax.make_parser`). The exception is a helper
  that another module's non-surface code also calls: it is then the only surface id
  where the effect happens on that path, so it is labelled by the effect
  (`multiprocessing.spawn._main`, corrected after QA; see judgement call 5).
- A module-level alias of a public object (`multiprocessing.reduction._dump = dump`,
  and the eight sibling aliases) is the same object, so it copies its twin's
  decision. This is slice 3's duplicate rule, and the precedent is
  `multiprocessing.reduction.AbstractReducer.dump` ("the same function as
  reduction.dump").
- `_ctypes._CField` copies `_ctypes.CField`'s exclusion reason character for character
  (slice-2.md record 6). Its members `.offset` and `.size` were done in slice 3 with
  the same text.
- Bodies were read in CPython 3.14.7 (`/opt/homebrew/Cellar/python@3.14/3.14.7`)
  where the label depended on them. Line numbers cited in notes and reasons are from
  that tree. The stubs are mypy 2.3.1's typeshed (`.venv-oracle`).
- Every exclusion names one id; 0 globs were added (no `match:` or `api:` value in
  the diff contains `*`, `?` or `[`). No committed line changed.
- The edit was appended by a scratch helper, and then `build/fmt_map.py maps/python.yaml`
  put the file in canonical form (`fmt_map.py --check` passes). The map diff is 130
  added lines (127 ids and 3 new section headers: `asyncio.base_tasks`,
  `asyncio.mixins`, `html`) and 0 removed lines.

## Groups classified

127 ids: **4 entries** (4 labels) and **123 exclusions**.

| Group | Ids | Entries | Exclusions | Entry labels |
|---|---|---|---|---|
| crosscheck-imported: the two `ssl._create_*` cross-check names, `os._exit`, and the C14 imported items (6 `asyncio._*` from `_asyncio`, `ssl._DEFAULT_CIPHERS`, `ssl._OPENSSL_API_VERSION`) | 11 | 2 | 9 | config/tls 2 |
| asyncio-internals: `asyncio.base_futures`, `base_tasks`, `events`, `format_helpers`, `mixins`, `sslproto` | 21 | 0 | 21 | |
| concurrent-futures: `concurrent.futures.process` 13, `.thread` 5 | 18 | 0 | 18 | |
| multiprocessing: `reduction` 9, `context` 2, `forkserver` 1, `resource_tracker` 1, `spawn` 1 | 14 | 2 | 12 | propagator/format 1, sink/deserialize 1 |
| runtime: `sys` 13, `os._clearenv`, `atexit` 3, `subprocess` 2, `threading` 1 | 20 | 0 | 20 | |
| library-helpers: `_ctypes._CField`, `argparse` 2, `email`, `enum`, `functools`, `genericpath`, `heapq`, `html`, `http.cookies` 2, `logging` 4, `msilib` 3, `py_compile`, `random`, `sysconfig`, `tkinter`, `tokenize`, `typing` 2, `typing_extensions` 2, `unittest.util` 10, `xml.sax`, `xmlrpc.client` 5 | 43 | 0 | 43 | |
| **Total** | **127** | **4** | **123** | 4 labels |

The four entries:
- `ssl._create_unverified_context`: config/tls. Its defaults are `cert_reqs=CERT_NONE`
  and `check_hostname=False` (ssl.py L730–L736, L757–L762), so it is the context
  literal with verification off. It is labelled as its twin
  `ssl.create_default_context` is (config/tls only), although it also passes
  `certfile`/`keyfile` to `load_cert_chain` and `cafile`/`capath`/`cadata` to
  `load_verify_locations` (as `create_default_context` does with its CA arguments).
- `ssl._create_default_https_context`: config/tls, as a variable. The generated rule
  for a variable matches a call, a reference and an assignment. `http.client`
  calls it when no context is passed (http/client.py L848), so
  `ssl._create_default_https_context = ssl._create_unverified_context` turns
  verification off for every later default `urllib`/`http.client` HTTPS request.
  That assignment gets one point, on its left side. The right side is a function
  value, not a call, and the generated fixture marks a bare
  `_ = ssl._create_unverified_context` as `ok` (`poi-config/01.py`).
- `multiprocessing.reduction._dump`: propagator/format, as `multiprocessing.reduction.dump`
  and `AbstractReducer.dump` (typeshed `multiprocessing/reduction.pyi` L67
  `_dump = dump`).
- `multiprocessing.spawn._main`: sink/deserialize, as `multiprocessing.spawn.spawn_main`.
  It unpickles the preparation data and the process object from the fd it is given.
  It has two callers: `spawn_main`, and `multiprocessing.forkserver._serve_one`
  (forkserver.py L393, CPython 3.14.7), which is not a surface item. So for
  forkserver-started children it is the only surface id where the unpickling happens.
  This was an exclusion in the first version of this slice; QA found the second caller
  (see judgement call 5).

## The 16 imported names (C14; Gate 3 Least confident 1)

Source: `probe-1/private_names.py` rerun at 3.14 linux with its `priv_rebound` list
printed in full (a copy in `/tmp`, since deleted). It lists 16 bindings `M._x` whose
node is defined elsewhere. They resolve to 9 surface items and 7 spellings of those
items or of committed ones:

| # | Binding | Defined as | Surface id | Decision |
|---|---|---|---|---|
| 1 | `asyncio._enter_task` | `_asyncio._enter_task` | item `asyncio._enter_task` | excluded: task scheduling (as `asyncio.current_task`) |
| 2 | `asyncio._get_running_loop` | `_asyncio._get_running_loop` | item `asyncio._get_running_loop` | excluded: loop getters/setters (as `asyncio.get_running_loop`) |
| 3 | `asyncio._leave_task` | `_asyncio._leave_task` | item `asyncio._leave_task` | excluded: task scheduling |
| 4 | `asyncio._register_task` | `_asyncio._register_task` | item `asyncio._register_task` | excluded: task scheduling |
| 5 | `asyncio._set_running_loop` | `_asyncio._set_running_loop` | item `asyncio._set_running_loop` | excluded: loop getters/setters |
| 6 | `asyncio._unregister_task` | `_asyncio._unregister_task` | item `asyncio._unregister_task` | excluded: task scheduling |
| 7 | `asyncio.events._get_running_loop` | `_asyncio._get_running_loop` | alias of item 2 (surface `aliases=`) | decided with item 2 |
| 8 | `asyncio.events._set_running_loop` | `_asyncio._set_running_loop` | alias of item 5 | decided with item 5 |
| 9 | `asyncio.tasks._enter_task` | `_asyncio._enter_task` | alias of item 1 | decided with item 1 |
| 10 | `asyncio.tasks._leave_task` | `_asyncio._leave_task` | alias of item 3 | decided with item 3 |
| 11 | `asyncio.tasks._register_task` | `_asyncio._register_task` | alias of item 4 | decided with item 4 |
| 12 | `asyncio.tasks._unregister_task` | `_asyncio._unregister_task` | alias of item 6 | decided with item 6 |
| 13 | `posix._exit` | `os._exit` | alias of item `os._exit` | excluded: process exit (as `os.abort`, `sys.exit`) |
| 14 | `ssl._DEFAULT_CIPHERS` | `_ssl._DEFAULT_CIPHERS` | item `ssl._DEFAULT_CIPHERS` | excluded: a compiled-in constant, read once into `_RESTRICTED_SERVER_CIPHERS` (ssl.py L121, L275); rebinding it changes no context. `SSLContext.set_ciphers` is the config point (as `ssl.OPENSSL_VERSION`) |
| 15 | `ssl._OPENSSL_API_VERSION` | `_ssl._OPENSSL_API_VERSION` | item `ssl._OPENSSL_API_VERSION` | excluded: version information (as `ssl.OPENSSL_VERSION_INFO`) |
| 16 | `typing._Never` | `typing.Never` (`module_public` False) | alias of the committed `typing.Never` (surface L21120) | already excluded (typing machinery); not re-decided |

Slice-2.md's "8 imported" at 3.14 linux is items 1–6, 14 and 15. `os._exit` counts
there as defined in place, because it is defined in `os`. None of the 16 is a
helper with a public role except `os._exit`.

## Judgement calls to confirm

1. **The rule for "public role" versus "implementation helper"** (Method, second
   bullet). A private name is labelled by its effect when code outside its module
   calls or assigns it, or when non-surface code reaches the effect only through it.
   A helper that only its own module's surface functions call is excluded, and the
   reason names the public point.
2. **`os._exit` is excluded, not mapped.** It ends the process without cleanup and
   starts nothing. Its twins `os.abort` and `sys.exit` are excluded as process exit,
   and no facet fits (`process-exec` is "starts a process or replaces the current
   image"). Effect on borg's oracle: `recall.py` scores only map entries, so borg's two
   `os._exit` sites (`src/borg/helpers/process.py` L54, L60) add no scored site. The
   borg TOTAL is below.
3. **`ssl._create_unverified_context` has only config/tls**, like its twin
   `create_default_context`. It does not get `ssl.wrap_socket`'s sink/file-read and
   crypto/key-material, although it loads `certfile`/`keyfile` when given them.
4. **`html._replace_charref` is excluded as a helper whose public point is mapped.** It
   is `html.unescape`'s `re.sub` callback (html/__init__.py L91, L132; its only
   caller), and it takes a match object. Labelling it would put a second point on
   the same effect only where the helper is called directly.
5. **`multiprocessing.spawn._main` is mapped sink/deserialize (corrected after QA).**
   The first version excluded it as a helper reached only through `spawn_main`. That
   premise was false: `multiprocessing.forkserver._serve_one` (forkserver.py L393) also
   calls `spawn._main(child_r, parent_sentinel)`, and `_serve_one` is not a surface
   item. Under effect-not-constructor ("label the call that performs the effect") it
   is labelled like `spawn_main`.
6. **`xml.sax._create_parser` is excluded, following `xml.sax.make_parser`.** Its body
   is `__import__(parser_name, …).create_parser()` (xml/sax/__init__.py L92–L94), an
   import by name, which is the `importlib.import_module` sink/code-eval effect.
   - Its only caller is `make_parser`, whose committed exclusion ("reader
     construction") does not mention that `parser_list` and `PY_SAX_PARSER` choose
     modules to import.
   - Labelling the helper while its public caller stays excluded would be
     inconsistent. So both stay excluded, and the committed `make_parser` decision is
     flagged here for the user, not re-decided.
7. **`asyncio.sslproto._create_transport_context` is excluded as a helper.** It
   returns `ssl.create_default_context()` and drops `check_hostname` only when there
   is no `server_hostname` (sslproto.py L47–L57). Only `SSLProtocol` calls it (L295),
   and `SSLProtocol` is itself excluded with the same pointer to
   `create_default_context`/`start_tls`.
8. **`sys._xoptions` is excluded as `sys.flags` and `sys.warnoptions` are.** The `-X`
   options come from the interpreter command line, but they configure the interpreter.
   The program's own arguments are `sys.argv`/`sys.orig_argv` (source/cli-arg).
9. **`random._inst` is excluded.** It is the hidden `random.Random` whose bound
   methods are the mapped module functions. A call through it resolves by its
   `type=random.Random` to the mapped `random.Random` members.
10. **`py_compile._get_default_invalidation_mode` is excluded**, although it reads
   `SOURCE_DATE_EPOCH` from the environment. It returns only an enum member, as
   `py_compile.PycInvalidationMode` does.

## Witness

From the repository root, on the final (formatted) map after the QA correction
(`multiprocessing.spawn._main` moved to an entry). `maps/python.yaml` sha256
`ccaf30b1a62bf684d31b85f53ce334edf2280df8342cc44ed363e3a7afae1081`. The first run,
before the correction, is summarised after the list.

1. T28: `.venv/bin/python build/coverage.py maps/python.yaml` printed
   `coverage/python-coverage.json: 23134 symbols — mapped 2266, excluded 20868, unreviewed 0 (100.0% reviewed); packages done 656/656`.
   Before any change it printed `… mapped 2262, excluded 20745, unreviewed 127 (99.45% reviewed); packages done 614/656`.
2. Classified-count: `2` after. It was `0` before, because both ids were in the
   starting `--list unreviewed` output.
   `{ … --list mapped; … --list excluded; } | cut -f1 | grep -cxE 'ssl\._create_unverified_context|os\._exit'`
3. `make check`: exit 0, 14:16 wall (`time`: 797.28 s user).
   - every map `ok (0 errors)`;
   - `generated output matches maps/`;
   - `coverage/python-coverage.json matches maps/`;
   - `T44: 0 of 2723 surface classes use the MRO fallback: []`;
   - `--- passed=70 failed=0 no-fixture=0 ---`.

   No rule test timed out, so no pair needed a rerun.
4. `make regress`: exit 0, 10:44 wall. Recall is ≥ 90.0% on both corpora (C27, T29).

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

   Both lines equal slice 3's and the first run's. The Go corpora print the numbers in
   `docs/BASELINES.md`: caddy 93.9% map / 97.6% overlay, filebrowser 99.6% / 100%.

`make generate`: exit 0, 9:45 wall.
- `maps/python.yaml: 2511 rules in 8 role files; 8 fixture files`. That is slice 3's
  2,507 + 4, one rule per label.
- Changed generated files: `rules/python/poi-config.yaml`,
  `rules/python/poi-propagator.yaml`, `rules/python/poi-sink.yaml`,
  `tests/python/generated/poi-config/01.py`, `tests/python/generated/poi-propagator/01.py`,
  `tests/python/generated/poi-sink/01.py`, `coverage/python-coverage.json`.

First run, before the QA correction: 3 entries and 124 exclusions.
- T28 printed `mapped 2265, excluded 20869, unreviewed 0`, and the classified-count
  was `2`.
- `make generate` built 2510 rules (10:11 wall).
- `make check` passed with `passed=70 failed=0` (14:56 wall).
- `make regress` printed the same pip and borg TOTAL lines as above (9:44 wall).

**`os._exit` effect on borg (asked for in the packet).**
- `scan-results/borg.oracle.tsv` has two `os._exit call` rows
  (`src/borg/helpers/process.py` L54, L60). They were there before this slice too: the
  oracle file is byte-identical to slice 3's.
- `os._exit` is excluded, and `recall.py` scores only map entries, so it adds no
  scored site: borg stays at 1,358 oracle sites.
- `private-name=0` on borg is unchanged. Since slice 2 these rows are items, not
  counted private names.

## New `source-sink` functions

None, in either run.
- **Rerun after the correction.** The first run's `scan-results/{pip,borg}.poi.jsonl`
  and `.oracle.tsv` were copied aside before the rerun, and the same comparison was
  made against them.
  - The `source-sink` lists are identical: pip 18, borg 34, `diff` empty.
  - Points: pip 1,330 = 1,330 and borg 1,393 = 1,393, with 0 only-old and 0 only-new.
  - Both oracle files are byte-identical.
  - `multiprocessing.spawn._main` has no site in pip or borg (grep of both corpora
    for `spawn._main` and `from multiprocessing.spawn import`: nothing).
- **First run, before.** Before `make regress` overwrote them, slice 3's `scan-results/pip.poi.jsonl`,
  `borg.poi.jsonl`, `pip.oracle.tsv` and `borg.oracle.tsv` were copied aside, and
  `compose.py source-sink` was run on the copies: pip 18 functions, borg 34
  (slice 3's lists).
- **After.** The `source-sink` lists are identical (`diff` empty). The point records,
  compared as sets without the rule-hash `id`, are also identical: pip 1,330 = 1,330
  and borg 1,393 = 1,393, with 0 only-old and 0 only-new. Both oracle files are
  byte-identical.
- **Why none fires.** A grep of `corpus/pip` and `corpus/borg` for
  `_create_unverified_context`, `_create_default_https_context`, `reduction._dump`,
  `_dump` and `spawn._main` finds nothing. The four entries have no site in either corpus, so only the
  generated fixtures exercise them. The excluded names that do occur are pip
  `_vendor/pkg_resources/__init__.py` L743 and L3411 (`sys._getframe`) and borg
  `os._exit` (above, plus `src/borg/testsuite/archiver/__init__.py` L613 and L622).

## Direct witness, main agent (first run, before the QA correction)

Run on the uncommitted slice 4 tree with `/tmp/sg4-witness.sh`:
- (1) T28: `23134 symbols — mapped 2265, excluded 20869, unreviewed 0 (100.0% reviewed); packages done 656/656`.
- (2) The classified-count is `2`.
- (3) `make check`: exit 0, `passed=70 failed=0`.
- (4) T29, `make regress`: exit 0.
  - pip: recall 92.3%, precision 93.2%; 18 `source-sink` functions.
  - borg: recall 93.4%, precision 91.3%; 34 `source-sink` functions.
  - Both are unchanged, so there are no new hits.

## Direct witness, main agent (after the spawn._main correction)

Run on map sha256 `ccaf30b1…` with `/tmp/sg4-witness.sh`:
- (1) `23134 symbols — mapped 2266, excluded 20868, unreviewed 0 (100.0% reviewed); packages done 656/656`.
- (2) The classified-count is 2.
- (3) `make check`: exit 0, `passed=70 failed=0`.
- (4) `make regress`: exit 0.
  - pip: recall 92.3%, precision 93.2%; 18 `source-sink` functions.
  - borg: recall 93.4%, precision 91.3%; 34 `source-sink` functions.
  - Both are unchanged.

## Reviews and verdicts (main agent)

- **QA (`sf-verification`), first pass:** VERIFIED on map `2fa03ee4…`, with one flag.
  - Flag: the premise for `multiprocessing.spawn._main` was false. `forkserver._serve_one` (forkserver.py L393) also calls it, and `_serve_one` is not a surface item.
  - Corrected: the id is now mapped as sink/deserialize, like `spawn_main`.
- **QA recheck:** VERIFIED on map `ccaf30b1…`.
  - The added ids are still exactly the 127.
  - The `spawn._main` label and note are accurate.
  - The counts and the 10 judgement calls agree with the map.
  - Nothing outside slice 4's files changed.
- **Open for the user:** judgement call 3. `ssl._create_unverified_context` is labelled config/tls only. It also calls `load_cert_chain(certfile, keyfile)` (ssl.py L766–767), and `ssl.wrap_socket` and `SSLContext.load_cert_chain` carry sink/file-read and crypto/key-material for that.
