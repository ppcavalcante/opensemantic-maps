# C59 case 1, T8: an `import` guard met through a public subclass's module. This
# file imports only http.client; an `import` entry's guard modules are its own
# module and the module of every public subclass, http.client among them for the
# io bases (http.client.HTTPResponse subclasses io.BufferedIOBase).
#
# io.BufferedIOBase.read was the case's entry until slice 22 reduced it to
# `via: [ctor, typed]` (C48 precision floor), so the untyped `x.read()` in f is
# now nobody's point: no rule fires on it. It carries no annotation because the
# harness fails any rule that fires on a line not annotated with its id, and
# refuses a negative annotation naming a rule with no positive in the same file
# (rule id mismatch). The HTTPResponse entry has the default via, no `import`,
# so it does not fire there either. The guard through http.client is exercised
# in f2, by the `import` entries io.IOBase.readlines and typing.IO.readlines.
import http.client


def f(x):
    return x.read()


def f2(x):
    # ruleid: poi-python-source-file-read--io-IOBase-readlines, poi-python-source-file-read--typing-IO-readlines
    return x.readlines()
