# decoy: `open` imported from a non-stdlib module
from mymod import open


def use(p):
    open(p)  # T7 D4-decoy-from-import-open ? q-builtins-open
def use2(p):
    open(p)  # T7 D5-decoy-from-import-noshadow-variant NO-MATCH q-builtins-open-noshadow
