# T35 (C62(1)), T7 D4-D5: `open` imported from another module is not the builtin.
from mymod import open


def use(p):
    open(p)  # NO-MATCH open
    return open(p).read()  # NO-MATCH open NO-MATCH read
