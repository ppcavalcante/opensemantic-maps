"""Measure a cloned PHP project for php-map C6 (items 2-8). Read-only.

Usage: python3 -I measure.py <clone dir> [<scope subdir>]
Prints a JSON object. Never executes anything from the clone.
"""
import json, os, re, sys

ROOT = "."


SKIP_DIRS = {"vendor", "node_modules", "3rdparty", "test", "tests", "testing",
             "testdata", "fixtures", "__tests__"}


def skip_dir(name):
    return name.startswith(".") or name.lower() in SKIP_DIRS


def skip_file(name):
    return name.endswith("Test.php") or name.endswith("TestCase.php")


EXCL = {x.strip().strip("/") for x in os.environ.get("EXCL", "").split(",") if x.strip()}


def php_files(top):
    for d, dirs, files in os.walk(top):
        rel = os.path.relpath(d, top)
        dirs[:] = sorted(x for x in dirs if not skip_dir(x)
                         and os.path.normpath(os.path.join(rel, x)) not in EXCL)
        for f in sorted(files):
            if os.path.normpath(os.path.join(rel, f)) in EXCL:
                continue
            if f.endswith(".php") and not skip_file(f):
                p = os.path.join(d, f)
                if os.path.isfile(p) and not os.path.islink(p):
                    yield p


def strip_comments(src):
    """Drop //, # (not #[) and /* */ comments; keep strings. Approximate:
    heredocs are scanned as code."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in "'\"":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1]); i = j + 1
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("\n" * src.count("\n", i, j)); i = j
        elif src.startswith("//", i) or (c == "#" and not src.startswith("#[", i)):
            j = i
            while j < n and src[j] != "\n" and not src.startswith("?>", j):
                j += 1
            i = j
        else:
            out.append(c); i += 1
    return "".join(out)


