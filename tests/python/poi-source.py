# Hand fixture for rules/python/poi-source.yaml (T7, T8): the probe-3 read forms
# (feasibility-1.md Step 1 L11, L12, L18, X1, X2), a base/override pair (C59),
# and two same-named method constructors from different modules.
#
# Every source rule that fires on a line is annotated on it. Importing zipfile
# meets zipfile.ZipFile.read's and zipfile.ZipFile.open's `import` guard, so
# those two are name hits on every `.read(` or `.open(` line below.
# io.BufferedIOBase.read is `via: [ctor, typed]` since slice 22 (C48 precision
# floor), so it is no longer a name hit through the http.client import.
import http.client
import pathlib
import zipfile


def x1(p):
    # T8: open() builds every io reader, so each read entry whose constructors
    # include builtins.open reaches it, unless every reader open() builds
    # overrides it (C75): not io.RawIOBase.read (io.FileIO overrides it), nor
    # io.IOBase.read
    # ruleid: poi-python-source-file-read--io-BufferedIOBase-read, poi-python-source-file-read--io-FileIO-read, poi-python-source-file-read--io-TextIOBase-read, poi-python-source-file-read--typing-IO-read, poi-python-source-file-read--zipfile-ZipFile-read
    return open(p).read()


def l12(p):
    with open(p) as fh:
        # ruleid: poi-python-source-file-read--io-BufferedIOBase-read, poi-python-source-file-read--io-FileIO-read, poi-python-source-file-read--io-TextIOBase-read, poi-python-source-file-read--typing-IO-read, poi-python-source-file-read--zipfile-ZipFile-read
        return fh.read()


def l18(p):
    fh = open(p)
    # ruleid: poi-python-source-file-read--io-BufferedIOBase-read, poi-python-source-file-read--io-FileIO-read, poi-python-source-file-read--io-TextIOBase-read, poi-python-source-file-read--typing-IO-read, poi-python-source-file-read--zipfile-ZipFile-read
    return fh.read()


def x2(p):
    # ruleid: poi-python-source-file-read--io-BufferedIOBase-read, poi-python-source-file-read--io-FileIO-read, poi-python-source-file-read--io-TextIOBase-read, poi-python-source-file-read--typing-IO-read, poi-python-source-file-read--zipfile-ZipFile-read
    return open(p, "rb").read()


def base_override(x: http.client.HTTPResponse):
    # T8 (C59): HTTPResponse overrides BufferedIOBase.read; the subclass-typed
    # line carries only its own (and the zipfile name hit), not
    # io.BufferedIOBase.read, io.IOBase.read or typing.IO.read, whose `read`
    # HTTPResponse overrides (C75)
    # ruleid: poi-python-source-network--http-client-HTTPResponse-read, poi-python-source-file-read--zipfile-ZipFile-read
    return x.read()


def two_method_ctors(r, n):
    # T8: `$R.open(...)` is a method constructor in pathlib (pathlib.Path.open)
    # and in zipfile (zipfile.ZipFile.open); each read entry that either reaches
    # is annotated, and zipfile.ZipFile.open itself is a name hit
    # ruleid: poi-python-source-file-read--io-BufferedIOBase-read, poi-python-source-file-read--io-FileIO-read, poi-python-source-file-read--io-TextIOBase-read, poi-python-source-file-read--typing-IO-read, poi-python-source-file-read--zipfile-ZipFile-open, poi-python-source-file-read--zipfile-ZipFile-read
    return r.open(n).read()


def untyped(q):
    # only the name hits
    # ruleid: poi-python-source-file-read--zipfile-ZipFile-read
    return q.read()
