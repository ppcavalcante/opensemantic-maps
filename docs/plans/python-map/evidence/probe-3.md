# Probe 3: Opengrep 1.30.0 Python matching shapes

Question (02-architecture §Constraints, first bullet; C20): which rule shapes the engine supports for Python, per call-site form, and how points anchor. Every shape `build/lang/python.py` may emit must be one measured here.

Method: `../opengrep/bin/opengrep` 1.30.0, `scan --json` (plus `--output-enclosing-context` for anchoring), run on the fixture `t.py` below with rule files `r.yaml`, `r2.yaml` and `r3.yaml`. Scratch directory: session `scratchpad/pyeng/`.

## Results

| Form (fixture line) | Shape | Matched |
|---|---|---|
| `subprocess.run(x)` (L1) | `subprocess.run(...)` | yes |
| `import subprocess as sp; sp.run(x)` (L2) | same | yes |
| `from subprocess import run; run(x)` (L3) | same | yes |
| `from subprocess import run as r2; r2(x)` (L4) | same | yes |
| `os.path.join(a)` / `from os import path; path.join(a)` / `from os.path import join; join(a)` (L5–7) | `os.path.join(...)` | yes, all three |
| `c = sqlite3.connect(p); c.execute(q)` (L8) and the from-import ctor (L9) | `execute` on `$C`, inside an assignment of `sqlite3.connect`'s result to `$C` | yes |
| `with sqlite3.connect(p) as c: c.execute(...)` (L17) | `pattern-inside: with sqlite3.connect(...) as $C: ...` | yes |
| `sqlite3.connect(...).execute(q)` (L14) | `sqlite3.connect(...).execute(...)` | yes |
| `open(p).read()` (L11); `with open(p) as fh: fh.read()` (L12) | `open(...).read(...)`; `with open(...) as $F: ... $F.read(...)` | yes |
| `def f(c: sqlite3.Connection): c.execute(q)` (L10); `x: sqlite3.Connection = ...` (L16) | `execute` on `$C`, with `$C` typed `sqlite3.Connection` by `metavariable-type` | yes, annotated names only |
| the same with `type: Connection` (short name) | | no |
| an inferred local `c = sqlite3.connect(p)` (L8) | `metavariable-type` | **no**: the engine infers no type from a constructor |
| `self.conn.execute(q)` (L13); untyped parameter `c.execute(q)` (L15) | only `$X.execute(...)` + `pattern-inside: import sqlite3 ...` (name + import guard) | yes, by name only |
| `(sqlite3.Connection $C).execute(...)` and `($C: sqlite3.Connection).execute(...)` (Go-style typed metavariable) | | **parse error** in Python patterns |

Anchoring (`anchor.py`, with `--output-enclosing-context`):
- A call inside a method has context `[function m, class A]`.
- A call inside a lambda anchors to the enclosing `def`.
- A module-level call has `enclosing_context: null`, so `feed.py` must label it module scope.

## What this fixes for Gate 3

- **Module-level functions, classes and module variables:** the qualified pattern alone covers every import spelling, because the engine resolves imports. No import guard is needed.
- **Methods have four shapes:**
  1. a constructor local, via `pattern-inside` (assignment and `with ... as`);
  2. a chained call on the constructor result;
  3. `metavariable-type` with the fully-qualified public type (annotated names only);
  4. name + import guard.
- **Go's typed-metavariable shape (ENGINE-NOTES §9) does not carry over.**
- **Attribute receivers, untyped parameters, and values returned from other functions:** these are reachable only by shape 4. Whether that is precise enough, and how large a share of oracle sites these forms are, is exactly the C20 measurement.

## Fixture and rules

### t.py
```
import subprocess
import subprocess as sp
from subprocess import run
from subprocess import run as r2
import os
import os.path
from os import path
from os.path import join
import sqlite3
from sqlite3 import connect
import io

def f1(x):
    subprocess.run(x)          # L1 qualified
def f2(x):
    sp.run(x)                  # L2 module alias
def f3(x):
    run(x)                     # L3 from-import
def f4(x):
    r2(x)                      # L4 from-import alias
def f5(a):
    os.path.join(a)            # L5 dotted
def f6(a):
    path.join(a)               # L6 from os import path
def f7(a):
    join(a)                    # L7 from os.path import join
def f8(p, q):
    c = sqlite3.connect(p)
    c.execute(q)               # L8 method on ctor local
def f9(p, q):
    c = connect(p)
    c.execute(q)               # L9 method on from-import ctor local
def f10(c: sqlite3.Connection, q):
    c.execute(q)               # L10 annotated parameter
def f11(p):
    return open(p).read()      # L11 method on return value
def f12(p):
    with open(p) as fh:
        return fh.read()       # L12 with-as
class K:
    def __init__(self, p):
        self.conn = sqlite3.connect(p)
    def g(self, q):
        self.conn.execute(q)   # L13 attribute receiver
def f14(q):
    sqlite3.connect(":memory:").execute(q)  # L14 chained
def f15(c, q):
    c.execute(q)               # L15 untyped param (name-only)
def f16(p):
    x: sqlite3.Connection = sqlite3.connect(p)
    x.execute("s")             # L16 annotated local
def f17(p):
    with sqlite3.connect(p) as c:
        c.execute("s")         # L17 with ctor
def f18(p):
    fh = open(p)
    fh.read()                  # L18 open local
```

### r.yaml
```
rules:
- {id: q-subprocess-run, languages: [python], severity: INFO, message: m, pattern: subprocess.run(...)}
- {id: q-os-path-join, languages: [python], severity: INFO, message: m, pattern: os.path.join(...)}
- id: typed-conn-execute
  languages: [python]
  severity: INFO
  message: m
  pattern: (sqlite3.Connection $C).execute(...)
- id: ctor-local-execute
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern-either:
    - pattern: |
        $C = sqlite3.connect(...)
        ...
        $C.execute(...)
    - pattern: sqlite3.connect(...).execute(...)
- id: open-read
  languages: [python]
  severity: INFO
  message: m
  pattern-either:
  - pattern: open(...).read(...)
  - pattern: |
      with open(...) as $F:
        ...
        $F.read(...)
- id: name-execute-import-scoped
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $X.execute(...)
  - pattern-inside: |
      import sqlite3
      ...
```

### r2.yaml
```
rules:
- id: typed-conn-execute
  languages: [python]
  severity: INFO
  message: m
  pattern: '($C: sqlite3.Connection).execute(...)'
- id: typed-conn-execute-short
  languages: [python]
  severity: INFO
  message: m
  pattern: '($C: Connection).execute(...)'
- id: ctor-focus
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $C.execute(...)
  - pattern-either:
    - pattern-inside: |
        $C = sqlite3.connect(...)
        ...
    - pattern-inside: |
        with sqlite3.connect(...) as $C:
          ...
- id: read-textio
  languages: [python]
  severity: INFO
  message: m
  pattern: '($F: io.TextIOWrapper).read(...)'
```

### r3.yaml
```
rules:
- id: mvtype-full
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $C.execute(...)
  - metavariable-type: {metavariable: $C, type: sqlite3.Connection}
- id: mvtype-short
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $C.execute(...)
  - metavariable-type: {metavariable: $C, type: Connection}
- id: mvtype-textio
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $F.read(...)
  - metavariable-type: {metavariable: $F, type: io.TextIOWrapper}
- id: arg-typed
  languages: [python]
  severity: INFO
  message: m
  pattern: 'foo(($C: sqlite3.Connection))'
```

### anchor.py
```
import subprocess
subprocess.run("x")
class A:
    def m(self):
        subprocess.run("y")
        f = lambda: subprocess.run("z")
```

## Addendum: import guard spellings and from-imported annotations

These probes settle the Gate 3 draft's least-confident items 2 and 3. Each fixture is a separate file in `g/`, scanned with `r4.yaml`.

| File | Content | `guard-import` (`pattern-inside: import sqlite3 ...`) | `guard-either` (import / from / alias) | `mvtype` (`type: sqlite3.Connection`) |
|---|---|---|---|---|
| a_import.py | `import sqlite3` | match | match | — |
| b_from.py | `from sqlite3 import connect` | match | match | — |
| c_alias.py | `import sqlite3 as s3` | match | match | — |
| d_none.py | `import json` | no match | no match | — |
| e_local.py | `import sqlite3` inside the function | match | match | — |
| f_fromanno.py | `from sqlite3 import Connection; def f(c: Connection)` | match | match | **match** |
| h_aliasanno.py | `import sqlite3 as s3; def f(c: s3.Connection)` | match | match | **match** |

Findings:
- A single `pattern-inside: import M ...` already covers every import spelling, including a function-local import, and excludes files without the import.
- `metavariable-type` resolves from-imported and aliased annotations to the fully qualified type.

### r4.yaml
```
rules:
- id: guard-import
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $X.execute(...)
  - pattern-inside: |
      import sqlite3
      ...
- id: guard-either
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $X.execute(...)
  - pattern-either:
    - pattern-inside: |
        import sqlite3
        ...
    - pattern-inside: |
        from sqlite3 import $N
        ...
    - pattern-inside: |
        import sqlite3 as $A
        ...
- id: mvtype
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $C.execute(...)
  - metavariable-type: {metavariable: $C, type: sqlite3.Connection}
```

## Addendum 2: guard-module prefix semantics (gate-3-qa QA7-R2)

The fixtures in `g3/` each contain one import line and `def f(x): x.rfile.read(1)`. They were scanned with `r5.yaml`.

| File (import) | guard `import http` | guard `import http.server` | guard `import logging` |
|---|---|---|---|
| http.py (`import http`) | match | — | — |
| httpclient.py (`import http.client`) | match | — | — |
| httpserver.py (`import http.server`) | match | match | — |
| fromserver.py (`from http.server import BaseHTTPRequestHandler`) | match | match | — |
| fromhttp.py (`from http import server`) | match | match | — |
| loghandlers.py (`import logging.handlers`) | — | — | match |

A guard `import G ...` is met by any import of `G` or of a submodule `G.x`, and also by `from G import x` or `from P import s` where `P.s` is `G` or a submodule of it. It is not met by importing a parent package, or a sibling submodule, of `G`. Go's generate.py L129 applies the same path-prefix rule.

### r5.yaml
```
rules:
- id: guard-http
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $X.rfile.read(...)
  - pattern-inside: |
      import http
      ...
- id: guard-http-server
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $X.rfile.read(...)
  - pattern-inside: |
      import http.server
      ...
- id: guard-logging
  languages: [python]
  severity: INFO
  message: m
  patterns:
  - pattern: $X.rfile.read(...)
  - pattern-inside: |
      import logging
      ...
```

Host make: `GNU Make 3.81` (`make --version`); `.SHELLFLAGS` needs 3.82+, so recipes set `set -euo pipefail` themselves (gate-3-qa QA7-R1).
