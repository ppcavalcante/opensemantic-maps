# Probe 1 — mypy as the Python recall oracle (Gate 2, C3)

Date: 2026-09-23 · Run by the main agent (settling check from research-2.md §4) · Verdict: **PASS, with a naming normalisation to design**

## Setup
- mypy **2.3.1** from PyPI, installed pure-Python (`pip install --no-binary mypy mypy==2.3.1`): the compiled wheel rejects Python subclasses of its visitor (`TypeError: interpreted classes cannot inherit from compiled traits`).
- Options: `export_types = True`, `check_untyped_defs = True`, `python_version = (3, 14)`, `incremental = False`, `preserve_asts = True` (without it the module AST is freed after the build and a walk visits nothing).
- Walk: `mypy.traverser.TraverserVisitor` over the module; a `MemberExpr` with a `fullname` is a static reference (module attribute); otherwise its receiver type from `BuildResult.types` gives the owner, taken as the first class in the receiver's MRO that declares the name (skipping the program's own classes).

## Fixture
```python
     1	import os
     2	import sqlite3
     3	import subprocess
     4	from http.server import BaseHTTPRequestHandler
     5	
     6	p = subprocess.Popen(["x"])
     7	p.communicate()
     8	os.path.join("a", "b")
     9	data = open("f").read()
    10	conn = sqlite3.connect("db")
    11	conn.execute("select 1")
    12	
    13	
    14	class H(BaseHTTPRequestHandler):
    15	    def do_GET(self):
    16	        body = self.rfile.read(10)
    17	        self.wfile.write(self.path.encode())
    18	
    19	
    20	def untyped(req, cmd):
    21	    subprocess.run(cmd, shell=True)
    22	    return req.read()
    23	
    24	
    25	try:
    26	    pass
    27	except ValueError, TypeError:
    28	    pass
    29	t = t"{p}"
```

## Probe script
```python
from mypy import build
from mypy.modulefinder import BuildSource
from mypy.options import Options
from mypy.traverser import TraverserVisitor
from mypy.types import get_proper_type, Instance

o = Options(); o.export_types = True; o.check_untyped_defs = True; o.python_version = (3, 14); o.incremental = False; o.preserve_asts = True
res = build.build([BuildSource("fixture.py", "fixture")], o)
print("errors:", res.errors[:5])

def owner(info, name):
    """the class in the MRO that DECLARES name, skipping the program's own classes"""
    for c in info.mro:
        if name in c.names and not c.fullname.startswith("fixture"):
            return c.fullname
    return info.fullname

class V(TraverserVisitor):
    def visit_name_expr(self, n):
        if n.fullname and not n.fullname.startswith(("fixture", "builtins.")):
            print(n.line, "name  ", n.fullname)
    def visit_member_expr(self, n):
        super().visit_member_expr(n)
        if n.fullname:
            print(n.line, "static", n.fullname); return
        t = get_proper_type(res.types.get(n.expr))
        if isinstance(t, Instance):
            print(n.line, "typed ", f"{owner(t.type, n.name)}.{n.name}")
        else:
            print(n.line, "untyp ", f"*[{type(t).__name__}].{n.name}")
res.files["fixture"].accept(V())
```

## Observed output (sorted, `line kind target`)
```
errors: []
6 name   subprocess
6 static subprocess.Popen
7 typed  subprocess.Popen.communicate
8 name   os
8 static os.path
8 static posixpath.join
9 typed  _io._TextIOBase.read
10 name   sqlite3
10 static _sqlite3.connect
11 typed  sqlite3.Connection.execute
14 name   http.server.BaseHTTPRequestHandler
16 name   body
16 name   self
16 typed  _io._BufferedIOBase.read
16 typed  socketserver.StreamRequestHandler.rfile
17 name   self
17 typed  _io._BufferedIOBase.write
17 typed  builtins.str.encode
17 typed  http.server.BaseHTTPRequestHandler.path
17 typed  socketserver.StreamRequestHandler.wfile
21 name   cmd
21 name   subprocess
21 static subprocess.run
22 name   req
22 untyp  *[AnyType].read
```

## Reading
| Fixture line | Site | Resolved | Verdict |
|---|---|---|---|
| 6 | `subprocess.Popen([...])` | `subprocess.Popen` | exact |
| 7 | `p.communicate()` (receiver inferred from a stdlib return) | `subprocess.Popen.communicate` | exact |
| 8 | `os.path.join(...)` | `posixpath.join` | resolved; **platform alias** — must normalise to `os.path.join` |
| 9 | `open("f").read()` | `_io._TextIOBase.read` | resolved; **private declaring class** — must normalise to a public owner |
| 10 | `sqlite3.connect(...)` | `_sqlite3.connect` | resolved; **private re-export** — must normalise to `sqlite3.connect` |
| 11 | `conn.execute(...)` | `sqlite3.Connection.execute` | exact |
| 16–17 | `self.rfile.read`, `self.wfile.write`, `self.path` in a `BaseHTTPRequestHandler` subclass | `socketserver.StreamRequestHandler.rfile`, `_io._BufferedIOBase.read/write`, `http.server.BaseHTTPRequestHandler.path` | resolved through the MRO; `_io` needs normalising |
| 21 | `subprocess.run(cmd, shell=True)` in an unannotated function | `subprocess.run` | exact (`check_untyped_defs`) |
| 22 | `req.read()`, `req` an unannotated parameter | `*[AnyType].read` | **not resolvable** — count separately, never as a miss (research-2 §3) |
| 27, 29 | `except ValueError, TypeError:` (PEP 758), `t"{p}"` (PEP 750) | no errors | 3.14 syntax parses |

`errors: []` — the build reported no errors.

## Consequences for the design (Gate 3)
1. **Normalisation is required and is a design item, not a blocker.** mypy names the DEFINING symbol: private implementation modules (`_io`, `_sqlite3`, `_socket`), platform modules (`posixpath`/`ntpath` for `os.path`), private base classes (`_io._TextIOBase`). The surface's public ids and the oracle's resolved names must meet in one alias table (public id ↔ mypy fullname), plausibly generated by resolving each public stub name with mypy itself so both sides share one rule.
2. **Unresolvable receivers** (`Any`) are reported as a separate count, as research-2 §3 required.
3. **`check_untyped_defs` and `preserve_asts` are required options**; mypy must be pinned to an exact version and run pure-Python.
4. Local names (`self`, `req`, `body`) appear as `NameExpr` with non-module fullnames; the oracle filters by node kind (only module-level stdlib symbols).
