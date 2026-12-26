# Hand fixture for rules/python/poi-propagator.yaml (T7, T8): probe-3 L5-L7 and
# X4 (feasibility-1.md Step 1). os.path.join is an alias of both posixpath.join
# and ntpath.join (C43), so a line spelled through os.path carries both ids;
# recall is unaffected, because the per-platform oracle emits each id there (C32).
import ntpath
import os
import os.path
import posixpath
from os import path
from os.path import join


def l5(a):
    # ruleid: poi-python-propagator-concat--ntpath-join, poi-python-propagator-concat--posixpath-join
    return os.path.join(a)


def l6(a):
    # ruleid: poi-python-propagator-concat--ntpath-join, poi-python-propagator-concat--posixpath-join
    return path.join(a)


def l7(a):
    # ruleid: poi-python-propagator-concat--ntpath-join, poi-python-propagator-concat--posixpath-join
    return join(a)


def by_id(a):
    # ruleid: poi-python-propagator-concat--posixpath-join
    posixpath.join(a)
    # ruleid: poi-python-propagator-concat--ntpath-join
    return ntpath.join(a)


def decoy(a, b):
    # a method named join on another receiver is neither
    return b.join(a)
