# T40 (C69): a variable is the bare `M.N` in every role. Rules: `rmtree` =
# shutil.rmtree as a sink (a WRITE role), `environ` = os.environ as a source.
import os
import shutil
from shutil import rmtree as rt


def call(p):
    shutil.rmtree(p)  # MATCH rmtree


def from_import_alias_call(p):
    rt(p)  # MATCH rmtree


def reference():
    g = shutil.rmtree  # MATCH rmtree
    return g


def assignment(v):
    shutil.rmtree = v  # MATCH rmtree


def longer_name():
    return shutil.rmtree_x  # NO-MATCH rmtree


def in_a_call_chain(k):
    return os.environ.get(k)  # MATCH environ


def other_receiver(d, k):
    return d.environ.get(k)  # NO-MATCH environ
