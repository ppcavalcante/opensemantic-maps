# T39 (C62(4)): module-variable and class-object receivers. Rules: `get` =
# os._Environ.get, `home` = pathlib.Path.home, `fromhex` = builtins.bytes.fromhex.
import os
import pathlib
from os import environ
from pathlib import Path


def module_variable(k):
    return os.environ.get(k)  # MATCH get


def from_imported_variable(k):
    return environ.get(k)  # MATCH get


def class_object():
    return pathlib.Path.home()  # MATCH home


def from_imported_class():
    return Path.home()  # MATCH home


def builtin_class_object(s):
    return bytes.fromhex(s)  # MATCH fromhex


def untyped(d, k, x, b):
    d.get(k)  # NO-MATCH get
    x.home()  # NO-MATCH home
    return b.fromhex(k)  # NO-MATCH fromhex
