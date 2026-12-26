import sqlite3
import pathlib


def typed_param(db: sqlite3.Connection, q):
    c = db.cursor()
    c.execute(q)  # EXPECT typed anchor, assign


def typed_chain(db: sqlite3.Connection, q):
    db.cursor().execute(q)  # EXPECT typed anchor, chained


def assigned(p, q):
    db = sqlite3.connect(p)
    c = db.cursor()
    c.execute(q)  # EXPECT assigned anchor


def with_assigned(p, q):
    with sqlite3.connect(p) as db:
        c = db.cursor()
        c.execute(q)  # EXPECT with anchor


def chained_ctor(p, q):
    sqlite3.connect(p).cursor().execute(q)  # EXPECT chained ctor
    c = sqlite3.connect(p).cursor()
    c.execute(q)  # EXPECT chained ctor assign


def untyped(db, q):
    c = db.cursor()
    c.execute(q)  # NO untyped
    db.cursor().execute(q)  # NO untyped chained


def own_rhs(console):
    console = console.copy()  # NO own rhs
    console.exists()  # NO untyped


def path_copy(p: pathlib.Path):
    x = p.copy(p)
    x.exists()  # EXPECT path-copy typed anchor


def reassigned(p: pathlib.Path):
    p = p.copy(p)  # EXPECT? typed p, own rhs guard applies only to the ctor branch
    p.exists()  # EXPECT
