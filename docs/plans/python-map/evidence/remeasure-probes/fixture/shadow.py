# C62(1): a module-level `def open` shadows the builtin outside classes.
def open(p):
    return p


def use(p):
    return open(p)  # EXPECT builtins.open call main NO-MATCH
