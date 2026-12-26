# C44: a method constructor `$R.cursor(...)` builds a sqlite3.Cursor only in a
# file importing sqlite3. Rule: `cursor` = sqlite3.Cursor.execute via [ctor].
import sqlite3


def local(db, q):
    c = db.cursor()
    c.execute(q)  # MATCH cursor


def chained(db, q):
    db.cursor().execute(q)  # MATCH cursor
