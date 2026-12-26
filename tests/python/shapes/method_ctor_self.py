# T45 (C76): a name-only method constructor `$X = $R.n(...)` never matches its
# own right-hand side; any later use of $X still does. Rules (sink, via
# [ctor, typed]): `copy` = pathlib.Path.copy, `replace` = pathlib.Path.replace,
# `execute` = sqlite3.Cursor.execute.
import pathlib
import sqlite3


def self_assigned_copy(console):
    # pip wheel.py:274 — a dict's copy, not pathlib.Path.copy
    console = console.copy()  # NO-MATCH copy


def self_assigned_replace(url, a, b):
    url = url.replace(a, b)  # NO-MATCH replace


def cursor(db, q):
    c = db.cursor()
    c.execute(q)  # MATCH execute


def use_after_self_assignment(x):
    x = x.copy()  # NO-MATCH copy
    x.copy()  # MATCH copy


def use_inside_another_assignment(z, v):
    y = z.copy()  # NO-MATCH copy
    w = v.copy(y.copy())  # MATCH copy


def reassigned_from_an_earlier_binding(q):
    p = q.copy()  # NO-MATCH copy
    p = p.copy(p.exists())  # MATCH copy
