# Probe 1: widening the Python surface to 3.10–3.15 and to private module-level names

Run on 2026-09-27 by a probe subagent, read-only on the repository. Its scripts are copied in `probe-1/`: `build_version.py`, `union.py`, `split_b.py`, `private_names.py` and `tv_diff.py`. They import `build/` and `tools/oracle/python/` unchanged, with the pinned mypy 2.3.1 in `.venv-oracle`. The outputs were written under `/tmp/sg-probe/` and not kept. As a control, the probe regenerated the current surface: it was byte-identical to the committed `coverage/python-api-surface.txt`.

## 1. Each version builds (linux)

| version | live modules | build + walk | items |
|---|---:|---:|---:|
| 3.10 | 627 | 8.5 s | 20,550 |
| 3.11 | 633 | 8.3 s | 20,834 |
| 3.12 | 582 | 8.2 s | 19,944 |
| 3.13 | 494 | 9.8 s | 18,626 |
| 3.14 | 507 | 8.2 s | 18,905 |
| 3.15 | 516 | 9.1 s | 19,062 |

- There were 0 mypy errors at every version.
- 3.15 is accepted. mypy checks only the lower bound (3.10), and only in its config parser; `resolve.build` sets the version directly.
- 89 stubs have `(3, 15)` branches, and four modules start at 3.15: `profiling`, `math.integer`, `xml.utils` and `_remote_debugging`.
- The 3.14 build matches the committed linux items exactly.
- A build takes about 250 MB. win32 and darwin builds took 7.5–8.4 s.

## 2. Ids in some version 3.10–3.15 but not in the committed surface: 701 (linux)

- **(a) 3.15 only: 346.**
  - The largest groups are `profiling` 107, `os` 51, `socket` 29, `binascii` 16 and `ssl` 13.
  - By kind: 113 variables, 84 methods, 47 attributes, 44 functions, 32 properties, 26 classes.
- **(b) Absent in 3.14 but present earlier: 355.** By last version present: 3.10 103, 3.11 88, 3.12 41, 3.13 123.
  - 289 are genuine removals from a module that still exists.
  - **48 moved:** at 3.14 the id is an alias of another item. 40 are `typing_extensions.*` → `typing.*`; `typing.ForwardRef` → `annotationlib.ForwardRef`; `asyncio.exceptions.TimeoutError` → `builtins.TimeoutError`.
  - 16 are private classes that public items reach only in older versions, e.g. `_typeshed.wsgi.ErrorStream` and `_ctypes._CField`.
  - 2 are in a removed module: `smtpd.MailmanProxy` existed at 3.10 but not at 3.11, the version the current removed-module pass builds.
  - `ssl.wrap_socket` and `ssl.match_hostname` are present in 3.10–3.11. `urllib.request.URLopener` and `FancyURLopener` are present in 3.10–3.13. `importlib.abc.ResourceReader` is present in 3.10 only.
- **(c) Other: 0.**

## 3. Private module-level names at 3.14 (linux): 103 new items

- The probe's rule admits `_x` names (not dunders) that are defined in place in a public module and bound to a function or a `Var`. That gives 62 functions and 41 variables. They reach no new private classes, and no existing item is lost.
- The largest groups are `concurrent` 18, `asyncio` 17, `multiprocessing` 12, `sys` 11, `unittest` 10 and `xmlrpc` 5.
- `ssl._create_unverified_context` is a function with `returns=ssl.SSLContext`. `ssl._create_default_https_context` is a variable (a function assigned to a name) with no type recorded.
- TypeVars are excluded by mypy node type (`TypeVarExpr`, `ParamSpecExpr`, `TypeVarTupleExpr`), 349 in all. A check against the source text found 334 and agrees, apart from one TypeVar in a branch that is not bound at 3.14.
- Not admitted: 466 private classes (the Q17 rule governs those) and 368 private type aliases.
- **16 private names are imported, not defined in place**, e.g. `asyncio._enter_task` (from `_asyncio`), `ssl._DEFAULT_CIPHERS` (from `_ssl`), and `posix._exit` (which is `os._exit`). They need a rule.

## 4. `_pickle.load`

`site_id("_pickle.load")` and `_public_id("_pickle.load")` both return `pickle.load`, because `pickle` re-exports it; the same holds for `dump`, `dumps` and `loads`. The committed `pickle.load` line carries no `aliases=`: the walk records only spellings from public modules, and `_pickle` is private.

## 5. Cost

18 builds (6 versions × 3 platforms) at about 8.3 s each is about 150 s in one process, against 55.3 s for today's generator. The separate removed-module pass would no longer be needed: every removed module's last version is 3.10 or later (none earlier), so each one is live in some build in the range.

## Surprises that need rules

1. **48 moved ids:** the same object has a different id depending on the version.
2. **23 ids change kind between versions.** The current rule, that a callable kind wins, would decide some of them wrongly. For example, `pydoc.getpager` and the other pagers are functions up to 3.12 and variables from 3.13, and `ntpath.realpath` is a variable through 3.14 and a function at 3.15. Others: `shutil.ExecError` (a class, then an alias), `ipaddress.*.version` and `max_prefixlen` (property to attribute), and `memoryview.count`/`index` (attribute to method).
3. **189 committed ids are absent at 3.15**, so their lines would gain `removed=3.15`. Most are `sre_*` (156). The others include `http.server.CGIHTTPRequestHandler` and its members (8), `glob.glob0`/`glob1`, `ctypes.SetPointerType` and `cProfile.label`.
4. **16 private classes** are reached only in older versions.
5. **The union is smaller than the committed surface** (22,213 vs 22,396). The committed surface also carries win32/darwin-only items and removed modules; the additions come to 701.
