# T7 hand fixture (slice 5, C53(1)). Every probed line ends with
#   # T7 <label> <expect: MATCH|NO-MATCH|?> <rule id>   (? = a probe, recorded, not asserted)
# feasibility.py scans this directory with ../t7-rules.yaml and checks that the
# rule fires (or does not) on exactly that line. The oracle is also run on this
# directory with --receiver-forms, so each member line's receiver form is the
# oracle's, not a guess.
import asyncio
import http.server
import io
import os
import os.path
import pathlib
import sqlite3
import subprocess
import subprocess as sp
import typing
from os import path
from os.path import join
from sqlite3 import connect
from subprocess import run
from subprocess import run as r2

from helper import get_conn


# probe-3 L1-L18 (evidence/probe-3.md)
def f1(x):
    subprocess.run(x)  # T7 L1 MATCH q-subprocess-run
def f2(x):
    sp.run(x)  # T7 L2 MATCH q-subprocess-run
def f3(x):
    run(x)  # T7 L3 MATCH q-subprocess-run
def f4(x):
    r2(x)  # T7 L4 MATCH q-subprocess-run
def f5(a):
    os.path.join(a)  # T7 L5 MATCH q-posixpath-join
def f6(a):
    path.join(a)  # T7 L6 MATCH q-posixpath-join
def f7(a):
    join(a)  # T7 L7 MATCH q-posixpath-join
def f8(p, q):
    c = sqlite3.connect(p)
    c.execute(q)  # T7 L8 MATCH ctor-sqlite3-Connection-execute
def f9(p, q):
    c = connect(p)
    c.execute(q)  # T7 L9 MATCH ctor-sqlite3-Connection-execute
def f10(c: sqlite3.Connection, q):
    c.execute(q)  # T7 L10 MATCH typed-sqlite3-Connection-execute
def f11(p):
    return open(p).read()  # T7 L11 MATCH ctor-io-TextIOBase-read
def f12(p):
    with open(p) as fh:
        return fh.read()  # T7 L12 MATCH ctor-io-TextIOBase-read
class K:
    def __init__(self, p):
        self.conn = sqlite3.connect(p)
    def g(self, q):
        self.conn.execute(q)  # T7 L13 MATCH import-sqlite3-Connection-execute
def f14(q):
    sqlite3.connect(":memory:").execute(q)  # T7 L14 MATCH ctor-sqlite3-Connection-execute
def f15(c, q):
    c.execute(q)  # T7 L15 MATCH import-sqlite3-Connection-execute
def f16(p):
    x: sqlite3.Connection = sqlite3.connect(p)
    x.execute("s")  # T7 L16 MATCH typed-sqlite3-Connection-execute
def f17(p):
    with sqlite3.connect(p) as c:
        c.execute("s")  # T7 L17 MATCH ctor-sqlite3-Connection-execute
def f18(p):
    fh = open(p)
    fh.read()  # T7 L18 MATCH ctor-io-TextIOBase-read


# the slice-5 additions (04-slices.md, Slice 5 interfaces item 1; C55)
def x1(p):
    open(p).read()  # T7 X1-open-read MATCH ctor-io-TextIOBase-read
def x2(p):
    open(p, "rb").read()  # T7 X2-open-rb-read MATCH ctor-io-BufferedIOBase-read
def x3(s):
    eval(s)  # T7 X3-eval MATCH q-builtins-eval
def x3b(p):
    open(p)  # T7 X3b-open-noshadow-variant MATCH q-builtins-open-noshadow
def x4(a):
    os.path.join(a)  # T7 X4-os-path-join MATCH q-posixpath-join
async def x5(p):
    await asyncio.create_subprocess_exec(p)  # T7 X5-asyncio-alias MATCH q-asyncio-subprocess-create_subprocess_exec
async def x5b(p):
    await asyncio.create_subprocess_exec(p)  # T7 X5b-alias-needed ? q-cse-id-only
def x6(conn: sqlite3.Connection, q):
    conn.cursor().execute(q)  # T7 X6-method-ctor MATCH ctor-sqlite3-Cursor-execute
def x6b(conn: sqlite3.Connection, q):
    cur = conn.cursor()
    cur.execute(q)  # T7 X6b-method-ctor-local MATCH ctor-sqlite3-Cursor-execute


# one line per receiver form (03-program-design.md, oracle.py receiver-form table)
def rf_module():
    os.environ.get("A")  # T7 RF-module MATCH q-os-environ-get
def rf_module2():
    pathlib.Path.home()  # T7 RF-module-classmethod MATCH q-pathlib-Path-home
def rf_construct(a):
    subprocess.Popen(a).wait()  # T7 RF-construct MATCH ctor-subprocess-Popen-wait
def rf_local_ctor(a):
    pr = subprocess.Popen(a)
    pr.wait()  # T7 RF-local-ctor MATCH ctor-subprocess-Popen-wait
def rf_local_annotated(p, q):
    y: sqlite3.Connection = get_conn()
    y.execute(q)  # T7 RF-local-annotated MATCH typed-sqlite3-Connection-execute
def rf_parameter_annotated(c: sqlite3.Connection, q):
    c.execute(q)  # T7 RF-parameter-annotated MATCH typed-sqlite3-Connection-execute
def rf_return(q):
    get_conn().execute(q)  # T7 RF-return MATCH import-sqlite3-Connection-execute
def rf_local_other(q):
    z = get_conn()
    z.execute(q)  # T7 RF-local-other MATCH import-sqlite3-Connection-execute
class Holder:
    def __init__(self, c: sqlite3.Connection):
        self.c = c
    def rf_attribute(self, q):
        self.c.execute(q)  # T7 RF-attribute MATCH import-sqlite3-Connection-execute
class Handler(http.server.BaseHTTPRequestHandler):
    def rf_self(self):
        self.rfile.read(1)  # T7 RF-self MATCH import-socketserver-StreamRequestHandler-rfile
def rf_parameter(c: sqlite3.Connection, q):
    # an unannotated def parameter is Any to mypy (L15); a lambda parameter is typed by inference
    list(map(lambda k: k.execute(q), [c]))  # T7 RF-parameter MATCH import-sqlite3-Connection-execute

# the import-only forms are NOT reached by ctor or typed (they leave that ceiling)
def rf_return_ct(q):
    get_conn().execute(q)  # T7 RF-return-by-ctor NO-MATCH ctor-sqlite3-Connection-execute
def rf_local_other_ct(q):
    z = get_conn()
    z.execute(q)  # T7 RF-local-other-by-typed NO-MATCH typed-sqlite3-Connection-execute
def rf_parameter_ct(c: sqlite3.Connection, q):
    list(map(lambda k: k.execute(q), [c]))  # T7 RF-parameter-by-typed NO-MATCH typed-sqlite3-Connection-execute

# builtins receivers: are the ctor/typed shapes usable for builtins members (half of all member rows)?
def b1(s: str):
    s.split(",")  # T7 B1-typed-builtins.str ? typed-builtins-str-split
def b2(s: str):
    s.split(",")  # T7 B2-typed-short-str ? typed-short-str-split
def b3():
    xs: list[str] = []
    xs.append("a")  # T7 B3-typed-generic-list ? typed-builtins-list-append
def b3b():
    xs: list[str] = []
    xs.append("a")  # T7 B3b-typed-short-generic-list ? typed-short-list-append
def b4(t):
    xs = list(t)
    xs.append("a")  # T7 B4-ctor-builtins-list ? ctor-builtins-list-append
def b6(c: "sqlite3.Connection | None", q):
    if c is not None:
        c.execute(q)  # T7 B6-typed-union-string-annotation ? typed-sqlite3-Connection-execute
def b7(c: sqlite3.Connection | None, q):
    if c is not None:
        c.execute(q)  # T7 B7-typed-union-annotation ? typed-sqlite3-Connection-execute
def b8(c: "sqlite3.Connection", q):
    c.execute(q)  # T7 B8-typed-string-annotation ? typed-sqlite3-Connection-execute
def b9(c: typing.Optional[sqlite3.Connection], q):
    if c is not None:
        c.execute(q)  # T7 B9-typed-optional-annotation ? typed-sqlite3-Connection-execute
def b10(s: str):
    ",".join([s])  # T7 B10-literal-receiver ? literal-builtins-str-join
    b"".join([b""])  # T7 B11-bytes-literal-receiver ? literal-builtins-str-join
