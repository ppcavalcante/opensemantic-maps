# Hand fixture for rules/python/poi-sink.yaml (T7, T8): the probe-3 forms
# L1-L18 (evidence/probe-3.md, feasibility-1.md Step 1) that reach a sink, the
# slice-5 additions, and the name-group and decoy cases. Every sink rule that
# fires on a line is annotated on it: the test runs the whole role file.
import asyncio
import os
import sqlite3
import subprocess
import subprocess as sp
from sqlite3 import connect
from subprocess import run
from subprocess import run as r2


def l1(x):
    # ruleid: poi-python-sink-process-exec--subprocess-run
    subprocess.run(x)


def l2(x):
    # ruleid: poi-python-sink-process-exec--subprocess-run
    sp.run(x)


def l3(x):
    # ruleid: poi-python-sink-process-exec--subprocess-run
    run(x)


def l4(x):
    # ruleid: poi-python-sink-process-exec--subprocess-run
    r2(x)


def l8(p, q):
    # ruleid: poi-python-sink-file-write--sqlite3-connect
    c = sqlite3.connect(p)
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
    c.execute(q)


def l9(p, q):
    # ruleid: poi-python-sink-file-write--sqlite3-connect
    c = connect(p)
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
    c.execute(q)


def l10(c: sqlite3.Connection, q):
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
    c.execute(q)


def l11(p):
    # ruleid: poi-python-sink-file-write--builtins-open
    return open(p).read()


def l12(p):
    # ruleid: poi-python-sink-file-write--builtins-open
    with open(p) as fh:
        return fh.read()


class K:
    def __init__(self, p):
        # ruleid: poi-python-sink-file-write--sqlite3-connect
        self.conn = sqlite3.connect(p)

    def l13(self, q):
        # the `import` name shape: the only shape that reaches an attribute receiver
        # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
        self.conn.execute(q)


def l14(q):
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute, poi-python-sink-file-write--sqlite3-connect
    sqlite3.connect(":memory:").execute(q)


def l15(c, q):
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
    c.execute(q)


def l16(p):
    # ruleid: poi-python-sink-file-write--sqlite3-connect
    x: sqlite3.Connection = sqlite3.connect(p)
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
    x.execute("s")


def l17(p):
    # ruleid: poi-python-sink-file-write--sqlite3-connect
    with sqlite3.connect(p) as c:
        # ruleid: poi-python-sink-sql--sqlite3-Connection-execute
        c.execute("s")


def l18(p):
    # ruleid: poi-python-sink-file-write--builtins-open
    fh = open(p)
    return fh.read()


def x2(p):
    # ruleid: poi-python-sink-file-write--builtins-open
    return open(p, "rb").read()


def x3(s):
    # ruleid: poi-python-sink-code-eval--builtins-eval
    eval(s)


def x4(a):
    # a propagator, not a sink: no sink rule fires
    return os.path.join(a)


async def x5(p):
    # the alias spelling (C43)
    # ruleid: poi-python-sink-process-exec--asyncio-subprocess-create_subprocess_exec
    await asyncio.create_subprocess_exec(p)
    # ruleid: poi-python-sink-process-exec--asyncio-subprocess-create_subprocess_exec
    await asyncio.subprocess.create_subprocess_exec(p)


def x5b(c):
    # asyncio.run spells asyncio.runners.run, which the seed map does not list
    # (unreviewed until slice 15): no sink rule fires
    asyncio.run(c)


def x6(conn: sqlite3.Connection, q):
    # T8: the Cursor rule through its method constructor, the Connection rule by name
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute, poi-python-sink-sql--sqlite3-Cursor-execute
    conn.cursor().execute(q)


def x6b(conn: sqlite3.Connection, q):
    cur = conn.cursor()
    # ruleid: poi-python-sink-sql--sqlite3-Connection-execute, poi-python-sink-sql--sqlite3-Cursor-execute
    cur.execute(q)


def decoy_reference():
    # T8: a reference is not a call
    # ok: poi-python-sink-process-exec--subprocess-run
    f = subprocess.run
    return f


def decoy_local_open(p):
    def open(x):
        return x
    # ok: poi-python-sink-file-write--builtins-open
    return open(p)


# T7 D1: a module-level `def open` shadows the builtin in everything below it,
# so it comes last.
def open(p):
    return p


def decoy_module_open(p):
    # ok: poi-python-sink-file-write--builtins-open
    return open(p).read()
