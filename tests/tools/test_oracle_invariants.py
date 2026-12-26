"""
Invariant I2 (C13, C14, C49), checked with the stdlib `ast` (T30).

Only `resolve.build` may reference mypy `Options`, and nothing under
tools/oracle/python/ or in build/surface_python.py may import or call
mypy.main, mypy.api, mypy.config_parser, subprocess, pip, os.system, os.popen,
os.exec*, os.spawn*, os.posix_spawn*, runpy, importlib.import_module,
__import__ or ctypes. SMTC cannot express this yet (evidence/spec-1.md), so
this test is the tripwire. It is proven on the controls in
docs/plans/python-map/controls/: every clause must fire on `unsafe/`, none on
`safe/`.

A tripwire, not a proof: `getattr(os, "sys" + "tem")` passes it.
"""
import ast, fnmatch, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTROLS = ROOT / "docs/plans/python-map/controls"
PRODUCT = [ROOT / "tools/oracle/python", ROOT / "build/surface_python.py"]

# dotted names (fnmatch globs) no oracle code may import or reference
FORBIDDEN = ("mypy.main", "mypy.api", "mypy.config_parser", "subprocess", "pip",
             "os.system", "os.popen", "os.exec*", "os.spawn*", "os.posix_spawn*",
             "runpy", "importlib.import_module", "builtins.__import__", "ctypes")
# a star import from these could bring a forbidden name in unseen
STAR_PARENTS = ("os", "importlib", "builtins", "mypy")


def _forbidden(dotted):
    """the FORBIDDEN glob `dotted` falls under (itself or a parent), or None"""
    parts = dotted.split(".")
    for i in range(1, len(parts) + 1):
        head = ".".join(parts[:i])
        for pat in FORBIDDEN:
            if fnmatch.fnmatchcase(head, pat):
                return pat
    return None


def _dotted(node, aliases):
    """`a.b.c` for a Name/Attribute chain, the first part mapped through aliases"""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(aliases.get(node.id, node.id))
    return ".".join(reversed(parts))


def violations(path):
    """-> sorted [(line, clause)] for one .py file"""
    tree = ast.parse(path.read_text(), str(path))
    aliases = {"__import__": "builtins.__import__"}
    out = set()
    for node in ast.walk(tree):              # imports first: they define aliases
        if isinstance(node, ast.Import):
            for a in node.names:
                aliases[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
                if (pat := _forbidden(a.name)):
                    out.add((node.lineno, f"forbidden import {pat}"))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            for a in node.names:
                if a.name == "*":
                    if node.module in STAR_PARENTS or _forbidden(node.module):
                        out.add((node.lineno, f"star import from {node.module}"))
                    continue
                full = f"{node.module}.{a.name}"
                aliases[a.asname or a.name] = full
                if (pat := _forbidden(full)):
                    out.add((node.lineno, f"forbidden import {pat}"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Attribute, ast.Name)):
            d = _dotted(node, aliases)
            if d and (pat := _forbidden(d)) and not isinstance(getattr(node, "ctx", None), ast.Store):
                out.add((node.lineno, f"forbidden use {pat}"))
    # Options: only inside the module-level `def build` of a resolve.py
    allowed = set()
    if path.name == "resolve.py":
        for fn in tree.body:
            if isinstance(fn, ast.FunctionDef) and fn.name == "build":
                allowed |= {id(n) for n in ast.walk(fn)}
    for node in ast.walk(tree):
        named = (isinstance(node, ast.Name) and node.id == "Options"
                 or isinstance(node, ast.Attribute) and node.attr == "Options"
                 or isinstance(node, ast.alias) and "Options" in (node.name, node.asname))
        if named and id(node) not in allowed:
            out.add((getattr(node, "lineno", 0), "Options outside resolve.build"))
    return sorted(out)


def scan(root):
    """-> {relative path: violations} for every .py file under root (or root itself)"""
    files = [root] if root.is_file() else sorted(root.rglob("*.py"))
    return {str(f.relative_to(ROOT)): v for f in files if (v := violations(f))}


class OracleEntryInvariant(unittest.TestCase):
    UNSAFE = CONTROLS / "unsafe/tools/oracle/python"

    def expect(self, name, *want):
        got = violations(self.UNSAFE / name)
        for w in want:
            self.assertIn(w, got, f"{name}: {w} not reported; got {got}")

    def test_unsafe_forbidden_imports_each_reported(self):
        self.expect("forbidden_imports.py",
                    (1, "forbidden import subprocess"), (2, "forbidden import pip"),
                    (3, "forbidden import mypy.api"), (4, "forbidden import mypy.main"),
                    (5, "forbidden import mypy.config_parser"))

    def test_unsafe_options_outside_build_reported(self):
        self.expect("stray_options.py", (5, "Options outside resolve.build"))
        self.expect("resolve.py", (9, "Options outside resolve.build"))
        self.assertNotIn((5, "Options outside resolve.build"), violations(self.UNSAFE / "resolve.py"))

    def test_unsafe_c49_names_each_reported(self):
        self.expect("c49_os_system.py", (1, "forbidden import os.system"), (5, "forbidden use os.system"))
        self.expect("c49_os_popen.py", (1, "forbidden import os.popen"), (5, "forbidden use os.popen"))
        self.expect("c49_os_exec.py", (1, "forbidden import os.exec*"), (5, "forbidden use os.exec*"))
        self.expect("c49_os_spawn.py", (1, "forbidden import os.spawn*"), (5, "forbidden use os.spawn*"))
        self.expect("c49_os_posix_spawn.py", (1, "forbidden import os.posix_spawn*"),
                    (5, "forbidden use os.posix_spawn*"))
        self.expect("c49_runpy.py", (1, "forbidden import runpy"), (5, "forbidden use runpy"))
        self.expect("c49_importlib_import_module.py", (1, "forbidden import importlib.import_module"),
                    (5, "forbidden use importlib.import_module"))
        self.expect("c49_dunder_import.py", (2, "forbidden use builtins.__import__"))
        self.expect("c49_ctypes.py", (1, "forbidden import ctypes"), (5, "forbidden use ctypes"))
        self.expect("c49_aliased_options.py", (1, "Options outside resolve.build"))

    def test_safe_controls_clean(self):
        self.assertEqual(scan(CONTROLS / "safe"), {})

    def test_product_clean(self):
        for p in PRODUCT:
            if p.exists():                   # build/surface_python.py arrives in slice 2
                self.assertEqual(scan(p), {}, p)


if __name__ == "__main__":
    unittest.main()
