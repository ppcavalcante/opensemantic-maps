"""
The one place that runs mypy, and the one mapping from mypy names to public
standard-library ids (Gate 2 C13, C17, C18). surface_python.py and oracle.py
both go through it, so the surface and the oracle cannot disagree on a name.

mypy is pinned (requirements.txt, hash-checked) and so is the typeshed it
bundles: `check_pins` refuses another mypy version, a compiled (mypyc) mypy,
or a typeshed tree whose digest differs. Stubs are analysed, never imported.
"""
import collections, dataclasses, errno, hashlib, importlib.machinery, io, os, shutil, tempfile

import mypy
import mypy.build
import mypy.options
import mypy.version
from mypy.fscache import FileSystemCache
from mypy.modulefinder import BuildSource
from mypy.nodes import (AssignmentStmt, ClassDef, Decorator, FuncDef, IfStmt, Import, ImportFrom,
                        MypyFile, NameExpr, OverloadedFuncDef, ParamSpecExpr, TypeAlias, TypeInfo,
                        TypeVarExpr, TypeVarTupleExpr, Var)
from mypy.types import (Instance, LiteralType, Overloaded, TupleType, TypeVarType, UnionType,
                        get_proper_type)

MYPY_VERSION = "2.3.1"
# sha256 over typeshed/stdlib/** (VERSIONS included) and typeshed/stubs/mypy-extensions/**,
# the two trees mypy reads (_Confined): see _typeshed_digest. Measured on the
# hash-pinned install of requirements.txt, 2026-09-23 (755 files: 754 stdlib + the
# mypy_extensions stub), and cross-checked with a find/shasum pipeline computing the same.
TYPESHED_SHA256 = "4f10402d252bfb24f1a0d1a27a4daa1d18b8dbe42d85f6ff484f8e8247a382b5"

PLATFORMS = ("linux", "win32", "darwin")

MYPY_DIR = os.path.dirname(os.path.abspath(mypy.__file__))
TYPESHED = os.path.join(MYPY_DIR, "typeshed")
STDLIB = os.path.join(MYPY_DIR, "typeshed", "stdlib")
# mypy loads mypy_extensions as a core module from its own bundled stub
MYPY_EXT_STUBS = os.path.join(MYPY_DIR, "typeshed", "stubs", "mypy-extensions")


class _NotInSurface:
    def __repr__(self):
        return "NotInSurface"


NotInSurface = _NotInSurface()   # site_id: a stdlib name with no public id


@dataclasses.dataclass(frozen=True)
class Item:
    """One surface item (C18). `platforms`, `added` and `removed` are filled in
    by the caller, which knows what the builds were for (Resolver.items leaves
    them empty)."""
    id: str
    kind: str                       # function class variable alias method attribute property (C28)
    platforms: frozenset = frozenset()
    removed: str | None = None      # "3.N", the first version without it
    returns: tuple = ()             # class ids: public, or reachable private (C44, Q17)
    aliases: tuple = ()             # other spellings: public, private-module (C43, C8)
    bases: tuple = ()               # public class ids (C44)
    deprecated: bool = False
    type: tuple = ()                # a variable, attribute or property's class ids (Q17)
    added: str | None = None        # "3.N", the first version with it, when after 3.10


# a class-level Decorator is a property when one of these decorates it (C28)
PROPERTY_DECORATORS = frozenset({"builtins.property", "functools.cached_property", "abc.abstractproperty"})
_TYPING_MACHINERY = (TypeVarExpr, ParamSpecExpr, TypeVarTupleExpr)   # never items (C28)


class PinError(Exception):
    """the installed mypy or its typeshed is not the pinned one"""


DIGESTED = ("stdlib", "stubs/mypy-extensions")    # under TYPESHED


def _typeshed_digest():
    """sha256 of `<path>\\0<sha256 of content>\\n` over every file under the
    DIGESTED trees of TYPESHED, path relative to TYPESHED (`stdlib/os/path.pyi`,
    `stubs/mypy-extensions/mypy_extensions.pyi`), in sorted path order: any added,
    removed, renamed or edited stub (or VERSIONS) changes it."""
    rel = {}
    for tree in DIGESTED:
        for d, _, names in os.walk(os.path.join(TYPESHED, *tree.split("/"))):
            for n in names:
                f = os.path.join(d, n)
                rel[os.path.relpath(f, TYPESHED).replace(os.sep, "/")] = f
    h = hashlib.sha256()
    for r in sorted(rel):
        with open(rel[r], "rb") as fh:
            content = hashlib.sha256(fh.read()).hexdigest()
        h.update(f"{r}\0{content}\n".encode())
    return h.hexdigest()


def check_pins():
    """Raise PinError unless mypy is MYPY_VERSION, pure Python, with the pinned typeshed."""
    if mypy.version.__version__ != MYPY_VERSION:
        raise PinError("mypy version")
    # a mypyc wheel ships mypy/<module>.cpython-*.so beside the .py files
    if any(n.endswith(tuple(importlib.machinery.EXTENSION_SUFFIXES)) for n in os.listdir(MYPY_DIR)):
        raise PinError("compiled mypy")
    if _typeshed_digest() != TYPESHED_SHA256:
        raise PinError("typeshed digest")


class _Confined(FileSystemCache):
    """mypy's file cache, blind outside `roots`: a path whose real path is under
    none of them does not exist for mypy, so an import of it resolves as a
    missing module (Any, counted) and its content is never read. mypy follows
    `.pyi` stubs even with follow_imports="skip" (build.py: "Stubs are always
    normal"), so without this an unlisted stub symlinked out of the corpus is
    read (security review S1, reproduced)."""

    def __init__(self, roots):
        super().__init__()
        self.roots = tuple(os.path.join(os.path.realpath(r), "") for r in roots)

    def _inside(self, path):
        real = os.path.join(os.path.realpath(path), "")
        return any(real.startswith(r) for r in self.roots)

    def stat_or_none(self, path):
        return super().stat_or_none(path) if self._inside(path) else None

    def _refuse(self, path):
        # with an errno: mypy asserts one and reports an internal error without it
        return FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), path)

    def listdir(self, path):
        if not self._inside(path):
            raise self._refuse(path)
        return super().listdir(path)

    def read(self, path):
        if not self._inside(path):
            raise self._refuse(path)
        return super().read(path)


def build(sources, platform, version):
    """Run mypy's semantic analysis and type check on `sources` (mypy BuildSources)
    for `platform` at python `version`, and return the BuildResult.

    The Options are built here and nowhere else (I2), so nothing from a corpus
    (mypy.ini, pyproject.toml, setup.cfg, MYPYPATH, a seeded .mypy_cache) can
    add a plugin, an interpreter to query, or a search path. Imports of modules
    that are not sources are skipped (C39); typeshed stubs are still followed.
    mypy reads only under the common directory of the sources' real paths, the
    pinned stdlib and mypy's own mypy-extensions stub (_Confined), and runs from an empty temp directory, because mypy
    always puts the working directory on its search path (a `json.pyi` there
    replaced the stdlib's). mypy writes to cache_dir even with incremental off
    (measured: CACHEDIR.TAG, missing_stubs), so that gets a fresh temp dir too.
    Both are removed afterwards. Paths in the result are absolute.
    """
    check_pins()
    os.environ.pop("MYPYPATH", None)        # compute_search_paths reads it directly
    o = mypy.options.Options()
    o.platform = platform
    o.python_version = version
    o.preserve_asts = True                  # else the ASTs are freed after the build (probe-1)
    o.export_types = True
    o.check_untyped_defs = True
    o.follow_imports = "skip"
    o.follow_imports_for_stubs = False
    o.python_executable = None              # the default, sys.executable, adds its site-packages
    o.incremental = False
    # defaults this build relies on; a mypy that changes one must be looked at
    want = {"plugins": [], "config_file": None, "install_types": False, "custom_typeshed_dir": None,
            "mypy_path": [], "num_workers": 0, "report_dirs": {}}
    if (bad := [k for k, v in want.items() if getattr(o, k) != v]):
        raise PinError(f"mypy Options defaults changed: {', '.join(bad)}")

    absolute = [BuildSource(s.path and os.path.abspath(s.path), s.module, s.text,
                            s.base_dir and os.path.abspath(s.base_dir), s.followed) for s in sources]
    # real paths: a textual prefix through a symlink (`up -> ..`) could resolve anywhere
    dirs = [os.path.dirname(os.path.realpath(s.path)) for s in absolute if s.path and s.text is None]
    roots = [STDLIB, MYPY_EXT_STUBS] + ([os.path.commonpath(dirs)] if dirs else [])
    cwd = os.getcwd()
    work = tempfile.mkdtemp(prefix="oracle-mypy-")   # everything after this is undone in finally
    try:
        o.cache_dir = os.path.join(work, "cache")
        os.mkdir(os.path.join(work, "cwd"))
        os.chdir(os.path.join(work, "cwd"))
        # mypy's own printing must never reach the caller's stdout (the oracle TSV)
        err = io.StringIO()
        try:
            return mypy.build.build(absolute, o, fscache=_Confined(roots), stdout=err, stderr=err)
        except SystemExit:                  # mypy's INTERNAL ERROR path exits 2 after printing
            first = (err.getvalue().strip().splitlines() or ["no message"])[0]
            raise RuntimeError(f"mypy internal error: {first}") from None
    finally:
        os.chdir(cwd)
        shutil.rmtree(work, ignore_errors=True)


def is_stub_of(module, path):
    """True when `path` is the pinned typeshed stub of `module` itself: its real
    path is STDLIB/<module path>.pyi or STDLIB/<module path>/__init__.pyi. A
    corpus `subprocess.pyi` linked to another stub (`_typeshed/__init__.pyi`)
    is under STDLIB after realpath but is not subprocess's stub (F1)."""
    base = os.path.join(STDLIB, *module.split("."))
    real = os.path.realpath(path)
    return real in (os.path.realpath(base + ".pyi"), os.path.realpath(os.path.join(base, "__init__.pyi")))


def _private(dotted):
    return any(part.startswith("_") for part in dotted.split("."))


def _version(text):
    major, minor = text.strip().split(".")
    return int(major), int(minor)


def read_versions():
    """typeshed stdlib/VERSIONS -> {module: (first, last or None)}"""
    out = {}
    with open(os.path.join(STDLIB, "VERSIONS")) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            mod, rng = line.split(":")
            lo, _, hi = rng.partition("-")
            out[mod.strip()] = (_version(lo), _version(hi) if hi.strip() else None)
    return out


class Resolver:
    """Public ids for mypy's resolved names (C18).

    mypy names the DEFINING symbol (probe-1): `_sqlite3.connect`,
    `posixpath.join`, `_io._TextIOBase.read`. The public id is
      - the fullname itself when no part of it is private (`posixpath.join`;
        `os.path.join` is one of its aliases, C43);
      - else the name a public module re-exports it under, the module with the
        fewest dots first, then by name (`_sqlite3.connect` -> `sqlite3.connect`);
      - for a member declared on a private class, the member under the public
        class nearest that declaring class in the receiver's MRO whose own MRO
        contains it (`_io._TextIOBase.read` on an `_io.TextIOWrapper` ->
        `io.TextIOBase.read`: the MRO is TextIOWrapper, io.TextIOBase,
        _io._TextIOBase, ...; but on `encodings.big5.StreamReader(Codec,
        MultibyteStreamReader, ...)` the private MultibyteStreamReader's `read`
        is StreamReader's, since Codec does not inherit it). `items` lists
        members by the same rule;
      - for a private class with no public id that a public item's return or
        declared type names (Q17, `reachable`), the class's own fullname
        (`os._Environ`, the type of `os.environ`), and for its members the
        member under it, by the same rule.
    `modules` must come from `build` with the platform being resolved.
    `shadowed` holds the loaded modules that carry a stdlib module's name but
    were read from outside the pinned typeshed stdlib (a corpus `subprocess.py`).
    """

    def __init__(self, modules):
        self.modules = modules
        self.stdlib = {m for m, f in modules.items() if f.path and is_stub_of(m, f.path)}
        self._reexport = {}              # private fullname -> public id
        for m in sorted(self.stdlib, key=lambda m: (m.count("."), m)):
            if _private(m):
                continue
            for name, st in modules[m].names.items():
                node = st.node
                if name.startswith("_") or not st.module_public or node is None or isinstance(node, MypyFile):
                    continue
                if node.fullname and _private(node.fullname):
                    self._reexport.setdefault(node.fullname, f"{m}.{name}")
        # a public type alias of a private class (`threading.Lock = _thread.lock`):
        # the private definition takes the public name, the first such alias id
        # (`socket.SocketType`, a re-export of `_socket.SocketType = _socket.socket`,
        # counts too); an id that alias's fullname resolves to the class (_alias_class)
        named, self._alias_class = collections.defaultdict(set), {}
        for m in self.stdlib:
            if _private(m):
                continue
            for name, st in modules[m].names.items():
                node = st.node
                if not isinstance(node, TypeAlias) or name.startswith("_") \
                        or not (info := _aliased_class(node)) or not _private(info.fullname):
                    continue
                aid = node.fullname if not _private(node.fullname) else self._reexport.get(node.fullname)
                if aid:
                    named[info.fullname].add(aid)
                    self._alias_class[node.fullname] = info.fullname
        for full, ids in named.items():
            self._reexport.setdefault(full, min(ids))
        # private module-level functions and variables (python-surface-gaps C13,
        # C14), recognised by node type (_admitted_private), never by the name's
        # shape: defined in place in a public module, an item under its own
        # fullname (`os._exit`); a `_`-named binding of a private definition the
        # public pass above left unmapped, the spelling in the public module with
        # the fewest dots, then by name (`_asyncio._enter_task` -> `asyncio._enter_task`)
        self._admitted, self._reexport_private = set(), {}
        for m in sorted(self.stdlib, key=lambda m: (m.count("."), m)):
            if _private(m):
                continue
            for name, st in sorted(modules[m].names.items()):
                node = st.node
                if not _admitted_private(name, node):
                    continue
                if node.fullname == f"{m}.{name}":
                    self._admitted.add(node.fullname)
                elif _private(node.fullname) and node.fullname not in self._reexport:
                    self._reexport_private.setdefault(node.fullname, f"{m}.{name}")
        versions = read_versions()
        self.shadowed = {m for m in modules if m not in self.stdlib
                         and any(".".join(m.split(".")[:i]) in versions for i in range(1, m.count(".") + 2))}
        self._reach = None               # reachable private classes, for site_id (_ensure_reach)
        self._reach_items = None         # the items that walk produced

    def _ensure_reach(self):
        """the Q17 walk over every loaded public stdlib module, once"""
        if self._reach is None:
            public = sorted(m for m in self.stdlib if not _private(m))
            self._reach_items = {i.id: i for i in self.items(public)}
            self._reach = self.reachable
        return self._reach

    def all_items(self):
        """{id: Item} over every loaded public stdlib module (the walk site_id uses)"""
        self._ensure_reach()
        return self._reach_items

    def module_of(self, fullname):
        """the longest loaded module that is a proper prefix of `fullname`, or None"""
        return self._module_of(fullname)

    def is_stdlib(self, fullname):
        """True when `fullname` is defined in a module read from the pinned stdlib"""
        return self._module_of(fullname) in self.stdlib

    def shadows(self, fullname):
        """True when `fullname` is defined in a module that shadows a stdlib one"""
        return self._module_of(fullname) in self.shadowed

    def _module_of(self, fullname):
        """the longest loaded module that is a proper prefix of fullname, or None"""
        parts = fullname.split(".")
        for i in range(len(parts) - 1, 0, -1):
            if (m := ".".join(parts[:i])) in self.modules:
                return m
        return None

    def _public_id(self, fullname):
        """in this order: a public alias of a private class; the fullname when no
        part is private; a public re-export; an admitted private name defined in
        place (C14); a `_`-named re-export (C13's second pass)"""
        fullname = self._alias_class.get(fullname, fullname)
        if not _private(fullname):
            return fullname
        return self._reexport.get(fullname) or (fullname if fullname in self._admitted else None) \
            or self._reexport_private.get(fullname)

    def _class_id(self, fullname):
        """the public id, else the fullname of a reachable private class (Q17)"""
        return self._public_id(fullname) or (fullname if fullname in self._ensure_reach() else None)

    def site_id(self, fullname, receiver=None):
        """Public id of the definition `fullname` -> str; NotInSurface for a stdlib
        name with no public id; None for a name outside the stdlib.
        With `receiver` (the TypeInfo of the object the member is read from),
        fullname is `<declaring class fullname>.<member>`."""
        owner, _, member = fullname.rpartition(".")
        if receiver is None:
            if self._module_of(fullname) not in self.stdlib:
                return None
            return self._class_id(fullname) or NotInSurface
        mro = [c.fullname for c in receiver.mro]
        if owner not in mro or self._module_of(owner) not in self.stdlib:
            return None
        if member.startswith("_") or not member.isidentifier():   # `x-redefinition`: mypy's, not a name
            return NotInSurface
        if (pid := self._class_id(owner)):
            return f"{pid}.{member}"         # a public (or reachable) class's member, once at that class
        declaring = receiver.mro[mro.index(owner)]
        for c in reversed(receiver.mro[:mro.index(owner)]):
            if declaring in c.mro and self._module_of(c.fullname) in self.stdlib \
                    and (pid := self._class_id(c.fullname)):
                return f"{pid}.{member}"
        return NotInSurface

    # -- the surface (C18, C28, C43, C44) --

    def items(self, public):
        """-> the Items reachable from the modules `public` (loaded ones only), sorted by id.

        One item per defining object: a name every public module spells the same
        object under is one item, its id the object's public id (`_public_id`),
        every other public spelling an alias (C43), and `builtins` names also
        their bare spelling. A class's members are its own and those of each
        private class in its MRO that no public class after it in that MRO
        already exposes, whichever class defines a name first in the MRO (the
        rule site_id follows). Class-level nodes that are not items are counted
        in `self.not_items` by node type. A `builtins` name is an item only if
        builtins.pyi itself binds it (`_stub_names`): mypy injects None, True,
        False, reveal_type, reveal_locals and __debug__ into that symbol table,
        and the stub defines none of them. (Not "has a source line": mypy's
        core classes object, bool and function keep line -1 too.)

        A private class with no public id becomes a class item under its own
        fullname when an item's return type (functions, methods) or declared
        type (variables, attributes, properties) names it: union members and
        overload items followed, type arguments stripped (`_class_ids`). Its
        members count as public for the rule, so reachability is transitive.
        `self.reachable` is the set of those classes' fullnames. A name that is
        not an identifier (mypy's `<field>-redefinition`) is never an item."""
        found, aliases = {}, collections.defaultdict(set)
        stub_builtins = _stub_names(self.modules["builtins"]) if "builtins" in self.modules else set()
        self.not_items = collections.Counter()
        self.reachable, self._queue = set(), []
        for m in sorted(set(public) & self.modules.keys()):
            for name, st in sorted(self.modules[m].names.items()):
                node = st.node
                private = name.startswith("_")
                if private and not _admitted_private(name, node) or node is None or isinstance(node, MypyFile) \
                        or isinstance(node, _TYPING_MACHINERY) or (m == "builtins" and name not in stub_builtins):
                    continue
                # re-exported (explicitly, or by `*` under __all__), or defined in place
                # whether or not __all__ lists it: code calls those too; an admitted
                # private name also when merely imported (C14)
                if not (private or st.module_public or node.fullname == f"{m}.{name}"):
                    continue
                if isinstance(node, TypeAlias) and (info := _aliased_class(node)) \
                        and _private(info.fullname) and self._public_id(info.fullname):
                    node = info                   # the private class under its public name
                iid = self._public_id(node.fullname) if node.fullname else None
                if not iid or self._module_of(iid) not in self.stdlib:
                    self.not_items[f"unresolved {type(node).__name__}"] += 1
                    continue
                # the definition's own fullname when it is in a private module (C8:
                # `_pickle.load` for `pickle.load`)
                defined = node.fullname if _private(self._module_of(node.fullname) or "") else None
                for spelling in (f"{m}.{name}", name if m == "builtins" else None, defined):
                    if spelling and spelling != iid:
                        aliases[iid].add(spelling)
                if iid not in found:
                    self._item(node, iid, _module_kind(node), found)
        while self._queue:                        # reachable private classes (Q17)
            info = self._queue.pop()
            if info.fullname not in found:
                self._item(info, info.fullname, "class", found)
        for iid, a in aliases.items():
            if iid in found:
                found[iid] = dataclasses.replace(found[iid], aliases=tuple(sorted(a)))
        return iter([found[i] for i in sorted(found)])

    def _item(self, node, iid, kind, found):
        if kind is None:
            self.not_items[type(node).__name__] += 1
            return
        returns = self._returns(node) if kind in ("function", "method") else ()
        declared = self._declared(node) if kind in ("variable", "attribute", "property") else ()
        bases = self._bases(node) if kind == "class" else ()
        found[iid] = Item(iid, kind, returns=returns, bases=bases, deprecated=_deprecated(node), type=declared)
        if kind == "class":
            self._members(node, iid, found)

    def _members(self, info, cid, found):
        exposers = [c for c in info.mro[1:] if self._public_id(c.fullname)]
        mine = {info} | {c for c in info.mro[1:] if not self._public_id(c.fullname)
                         and not any(c in x.mro for x in exposers)}
        first = {}
        for c in info.mro:
            for n in c.names:
                first.setdefault(n, c)
        for n, c in sorted(first.items(), key=lambda kv: kv[0]):
            if n.startswith("_") or not n.isidentifier() or c not in mine:
                continue
            node = c.names[n].node
            kind = _member_kind(node, f"{c.fullname}.{n}")
            if kind is None:
                self.not_items[type(node).__name__] += 1
            else:
                self._item(node, f"{cid}.{n}", kind, found)

    def _bases(self, info):
        """the public base ids in declaration order (C75): builtins.object left
        out, a private base replaced in place by its own ordered public bases,
        a repeat dropped after its first occurrence"""
        out = []
        for b in info.bases:
            pid = self._public_id(b.type.fullname)
            for x in ([pid] if pid else self._bases(b.type)):
                if x != "builtins.object" and x not in out:
                    out.append(x)
        return tuple(out)

    def _returns(self, node):
        out = set()
        for sig in _signatures(node):
            self._class_ids(sig.ret_type, out)
        return tuple(sorted(out))

    def _declared(self, node):
        """class ids of a variable or attribute's declared type, or a property's value"""
        if not isinstance(node, Var):
            return self._returns(node)
        out = set()
        if node.type is not None:
            self._class_ids(node.type, out)
        return tuple(sorted(out))

    def _class_ids(self, t, out):
        """class ids of a return or declared type: union members, tuple and
        literal fallbacks, `Self` as its class; type arguments dropped. A private
        stdlib class with no public id is named by its fullname and queued as
        reachable (Q17)."""
        t = get_proper_type(t)
        if isinstance(t, UnionType):
            for u in t.items:
                self._class_ids(u, out)
        elif isinstance(t, TupleType):
            self._class_ids(t.partial_fallback, out)
        elif isinstance(t, LiteralType):
            self._class_ids(t.fallback, out)
        elif isinstance(t, TypeVarType) and t.name == "Self":
            self._class_ids(t.upper_bound, out)
        elif isinstance(t, Instance):
            if (pid := self._public_id(t.type.fullname)):
                out.add(pid)
            elif self._module_of(t.type.fullname) in self.stdlib:
                out.add(t.type.fullname)
                if t.type.fullname not in self.reachable:
                    self.reachable.add(t.type.fullname)
                    self._queue.append(t.type)


def _aliased_class(alias):
    """the class a type alias names without type arguments, or None"""
    t = get_proper_type(alias.target)
    return t.type if isinstance(t, Instance) and not t.args else None


def _stub_names(f):
    """the names a stub's own statements bind at module level (inside
    `if sys.version_info` / `sys.platform` blocks too)"""
    names, todo = set(), list(f.defs)
    while todo:
        d = todo.pop()
        if isinstance(d, (ClassDef, FuncDef, OverloadedFuncDef, Decorator)):
            names.add(d.name)
        elif isinstance(d, AssignmentStmt):
            names |= {lv.name for lv in d.lvalues if isinstance(lv, NameExpr)}
        elif isinstance(d, ImportFrom):
            names |= {alias or name for name, alias in d.names}
        elif isinstance(d, Import):
            names |= {alias or name.split(".")[0] for name, alias in d.ids}
        elif isinstance(d, IfStmt):
            for b in d.body:
                todo += b.body
            if d.else_body:
                todo += d.else_body.body
    return names


def _admitted_private(name, node):
    """C14: a `_x` name (one leading underscore) bound to a function or a
    variable; TypeVar and its kin are other node types, never admitted"""
    return name.startswith("_") and not name.startswith("__") \
        and isinstance(node, (FuncDef, OverloadedFuncDef, Decorator, Var))


def _module_kind(node):
    """C28, module level"""
    if isinstance(node, (FuncDef, OverloadedFuncDef, Decorator)):
        return "function"
    if isinstance(node, TypeInfo):
        return "class"
    if isinstance(node, Var):
        return "variable"
    if isinstance(node, TypeAlias):
        return "alias"
    return None


def _is_property(dec):
    return any(getattr(d, "fullname", None) in PROPERTY_DECORATORS for d in dec.original_decorators)


def _member_kind(node, declared):
    """C28, class level; `declared` is <declaring class>.<name> (a nested class
    is one whose fullname is that, not a class referenced from the body)"""
    if isinstance(node, Decorator):
        return "property" if _is_property(node) else "method"
    if isinstance(node, OverloadedFuncDef):
        first = node.items[0] if node.items else None
        return "property" if isinstance(first, Decorator) and _is_property(first) else "method"
    if isinstance(node, FuncDef):
        return "method"
    if isinstance(node, Var):
        return "attribute"
    if isinstance(node, TypeInfo) and node.fullname == declared:
        return "class"
    return None


def _signatures(node):
    """the CallableTypes of a function or method, every overload"""
    if isinstance(node, Decorator):
        node = node.func
    t = get_proper_type(node.type) if node.type is not None else None
    if isinstance(t, Overloaded):
        return t.items
    if t is not None and hasattr(t, "ret_type"):
        return [t]
    if isinstance(node, OverloadedFuncDef):
        return [s for i in node.items for s in _signatures(i)]
    return []


def _deprecated(node):
    return bool(getattr(node, "deprecated", None)
                or isinstance(node, Decorator) and getattr(node.func, "deprecated", None))
