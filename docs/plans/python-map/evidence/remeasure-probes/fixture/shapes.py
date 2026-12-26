# Slice 8 shape fixture: one line per approved shape (C33, C43, C44, C62).
# `# EXPECT <api> <mode> <branch> <MATCH|NO-MATCH>`: the rule for (api, mode,
# branch) must (not) report a point starting on this line.
import os
import os.path
import sys
import pathlib
import zipfile
from pathlib import Path


def qualified(a, b):
    os.path.join(a, b)  # EXPECT posixpath.join call main MATCH
    subprocess_run = 1  # EXPECT subprocess.run call main NO-MATCH


def builtin_bare(p):
    return open(p)  # EXPECT builtins.open call main MATCH


class Store:
    def open(self, p):
        return open(p)  # EXPECT builtins.open call main MATCH


def variables(x):
    print(sys.argv)  # EXPECT sys.argv read main MATCH
    sys.path = [x]  # EXPECT sys.path write main MATCH
    sys.path.insert(0, x)  # EXPECT sys.path write main NO-MATCH


def ctor_assign(p):
    z = zipfile.ZipFile(p)
    return z.namelist()  # EXPECT zipfile.ZipFile.namelist call main MATCH


def ctor_with(p, n):
    with zipfile.ZipFile(p) as z:
        return z.read(n)  # EXPECT zipfile.ZipFile.read call main MATCH


def ctor_chained(p):
    return zipfile.ZipFile(p).namelist()  # EXPECT zipfile.ZipFile.namelist call main MATCH


def ctor_builtin(p):
    f = open(p)
    return f.read()  # EXPECT io.TextIOBase.read call main MATCH


def typed_qualified(p: pathlib.Path):
    return p.read_text()  # EXPECT pathlib.Path.read_text call main MATCH


def typed_from(p: Path):
    return p.write_text("x")  # EXPECT pathlib.Path.write_text call main MATCH


def typed_builtin(s: str, x):
    return s.format(x)  # EXPECT builtins.str.format call main MATCH


def literal(x):
    return "{}".format(x)  # EXPECT builtins.str.format call main MATCH


def holder():
    return os.environ.get("HOME")  # EXPECT os._Environ.get call main MATCH


def class_object(p):
    return pathlib.Path.mkdir(p)  # EXPECT pathlib.Path.mkdir call main MATCH


def untyped(z):
    return z.namelist()  # EXPECT zipfile.ZipFile.namelist call main NO-MATCH


class Based(object):
    def open(self, p):
        return open(p)  # EXPECT builtins.open call main MATCH
