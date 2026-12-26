# The 27 bundled-rule names not in the surface, by category

Source: the 2026-09-27 static cross-check (`docs/BASELINES.md`, "Against the bundled Python rules"). Reproduce with `.venv/bin/python docs/plans/python-surface-gaps/evidence/crosscheck-static.py` from the repository root (the pinned rules at `../opengrep/tests/semgrep-rules/python`, `f0a382de`). It writes `/tmp/xc/static.json`; the `not-in-surface` rows are the 27 below. Each category was checked against the pinned typeshed (`.venv-oracle/lib/python3.14/site-packages/mypy/typeshed/stdlib`) and `coverage/python-api-surface.txt` on 2026-09-27.

## In scope and missing today: 8 (the success metric's starting value)

| name | why it is missing | stub evidence |
|---|---|---|
| `ssl.wrap_socket` | removed in 3.12 from a live module | `ssl.pyi` L331 `if sys.version_info < (3, 12):` |
| `urllib.request.URLopener` | removed in 3.14 | `urllib/request.pyi` L353 `if sys.version_info < (3, 14):` |
| `urllib.request.FancyURLopener` | removed in 3.14 | same block, L386 |
| `importlib.abc.ResourceReader` | removed in 3.11 | `importlib/abc.pyi` L91 `if sys.version_info < (3, 11):` |
| `ssl._create_unverified_context` | private function in a public module | `ssl.pyi` L444 |
| `ssl._create_default_https_context` | private variable in a public module | `ssl.pyi` L457 |
| `_pickle.load` | public function of a private module, re-exported by `pickle` as `pickle.load` (which is in the surface) | `_pickle.pyi` L33 |
| `_pickle.loads` | the same, as `pickle.loads` | `_pickle.pyi` L41 |

## Out of the count: 19

- **Already classified; the cross-check's name lookup did not follow the receiver (4):** `multiprocessing.Process.close` and `.kill` are `multiprocessing.process.BaseProcess.close`/`.kill` in the surface; `os.environ.get` and `os.environb.get` are reads of the classified `os.environ`/`os.environb` variables (`os._Environ.get` is in the surface).
- **Spellings that name no stdlib object (5):** `http.server.StreamRequestHandler` and `http.server.DatagramRequestHandler` (both live in `socketserver`; `http/server.pyi` only uses `socketserver.StreamRequestHandler` as a base), `importlib.source_hash` (it is `importlib.util.source_hash`), `multiprocessing.connection.Client.recv` (`Client` is a function), `ssl.get_ciphers` (an `SSLContext` method, `ssl.pyi` L403).
- **Module names, not items (2):** `importlib.resources`, `urllib.request`.
- **Python 2 or removed before 3.10, which the pinned stubs do not describe (8):** `os.popen2`, `os.popen3`, `os.popen4`, `urllib.urlopen`, `urllib.urlretrieve`, `urllib.URLopener`, `urllib.FancyURLopener` (Python 2), `base64.decodestring` (removed in 3.9).
