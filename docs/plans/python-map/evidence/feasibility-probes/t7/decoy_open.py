# decoy: a local function named `open` shadows the builtin; neither the
# builtins.open rule nor the open(...).read() ctor rule may fire here.
def open(p):
    return p


def use(p):
    open(p)  # T7 D1-decoy-open NO-MATCH q-builtins-open
def use2(p):
    open(p).read()  # T7 D2-decoy-open-read NO-MATCH ctor-io-TextIOBase-read
def use3(p):
    open(p)  # T7 D3-decoy-open-noshadow-variant NO-MATCH q-builtins-open-noshadow
