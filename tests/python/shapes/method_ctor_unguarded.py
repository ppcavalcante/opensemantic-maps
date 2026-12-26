# C44: the same method constructor in a file that never imports sqlite3 is some
# other `.cursor()`. Rule: `cursor` = sqlite3.Cursor.execute via [ctor].
def local(db, q):
    c = db.cursor()
    c.execute(q)  # NO-MATCH cursor


def chained(db, q):
    db.cursor().execute(q)  # NO-MATCH cursor
