# T35 (C62(1)), T7 D1-D3: a module-level `def open` shadows the builtin below it.
def open(p):
    return p


def use(p):
    open(p)  # NO-MATCH open
    return open(p).read()  # NO-MATCH open NO-MATCH read
