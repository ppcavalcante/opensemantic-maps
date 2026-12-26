#!/usr/bin/env python3
"""
Ground truth for Python recall: mypy resolves every standard-library use in a
corpus, and each is printed under its public surface id (resolve.Resolver).

    .venv-oracle/bin/python tools/oracle/python/oracle.py \\
        --root corpus/pip --files scan-results/pip.files --platform linux > pip.linux.tsv

`--files` lists the files to analyse, one path per line relative to --root
(corpus.py files). Analysis is always at Python 3.14, for one platform per run
(`os.path.join` is `posixpath.join` on linux and darwin, `ntpath.join` on
win32); the three runs are merged with `LC_ALL=C sort -u`.

Output, sorted and de-duplicated (TSV):

    <id>      <form>  <file>  <line>     one stdlib use
    #file     -       <file>  1          a listed file mypy type-checked
    #count    <category>  <file>  <line> a use the oracle cannot resolve

form is one of (as the Go oracle, 03-program-design.md)
    call   the callee of a call, or a decorator applied bare (`@functools.cache`)
    write  a target: assigned, augmented, deleted, starred, `with ... as`, `for`,
           or subscript-stored (`os.environ["A"] = "b"` writes os.environ)
    ref    any other use of a variable, alias, attribute or property (a read)
    value  a function, method or class used without being called (`f = os.system`)

#count categories (C36 as amended by Q17), one line per (category, file, line):
    any             the receiver's type is Any (an uninstalled third-party module,
                    an unannotated parameter) or comes through a stub __getattr__
                    (`optparse.Values().x`): never a miss
    unchecked       the file has a mypy blocking error such as a syntax error: it is
                    dropped from the build, one line per file, and has no #file line
    shadowed        the use resolves into a module with a stdlib module's name read
                    from outside the pinned typeshed stdlib (checked by real path),
                    or is an Any site in a file importing a stdlib module mypy found
                    outside typeshed and skipped; never a site
    removed-module  an Any site in a file that imports a module removed before 3.14
    dunder          a stdlib `__x__` name or member (`super().__init__()`)
    private-name    a stdlib definition with a `_`-prefixed part that is not an
                    item (`optparse.Option._long_opts`, `_thread.start_new_thread`;
                    a private module-level function or variable of a public
                    module, such as `os._exit`, is an item)
    not-in-surface  any other stdlib definition that is not an item (none is
                    reachable at this pin; C36 fails recall on it)
    ambiguous       the member is declared first by a corpus class in a way that
                    may not exist at runtime (a bare annotation `x: T` outside a
                    dataclass/attrs/NamedTuple/TypedDict, or a def under
                    `if TYPE_CHECKING:`) and then by a stdlib class: which one a
                    use reaches is not decidable statically, so no id
Uses through `super()` are sites like any member use.

--receiver-forms <tsv> (C47, feasibility only) also writes, never to stdout,
one line per member site (a method, attribute or property on a receiver):

    <id>  <receiver form>  <file>  <line>  <guarded|unguarded>

receiver form, first match (03-program-design.md, the oracle.py table):
    any                  the receiver's type is Any; id `-`, always unguarded
    self                 the member was looked up on a corpus class (self.rfile in
                         a handler subclass, super().x)
    module               a stdlib name or class (os.environ.get, pathlib.Path.home)
    construct / return   a call whose callee is a stdlib site / anything else
    attribute            any other attribute read (self.conn.execute)
    parameter-annotated / parameter   a def or lambda parameter, annotated or not
    local-annotated      a name declared `x: T`
    local-ctor           a name bound (=, :=, with-as) to a stdlib call's result
    local-other          any other receiver (other names, literals, subscripts)
guarded: the file imports, anywhere and by prefix (`import logging.handlers`
imports `logging`), the module of the id's owner class or of one of its public
subclasses (items' bases=, transitively).

Listed files that share a module name (two top-level conftest.py) are built
separately, so each is checked. Every --files entry must be a plain relative
path (printable: no NUL, tab or other control character; no `.`, `..` or absolute path) to a regular file whose real path is
under --root, and mypy is given those real paths. Its reads are confined to the
common directory of the listed files' real paths (all under realpath(--root))
plus the pinned typeshed stdlib and the mypy-extensions stub (resolve.build): a
stub outside, even one symlinked in, does not exist for it. Unlisted `.pyi`
stubs inside that directory ARE followed (mypy always follows stubs); a
stdlib-named one is counted `shadowed`.

It runs no corpus code and installs nothing: mypy only parses and analyses.
Exit 2, with one line on stderr and nothing on stdout: a pin mismatch
(resolve.check_pins), a --files list that is empty or not UTF-8, an entry that
is not a plain relative path, an entry that is not a regular file under --root
after realpath, or no file type-checked at all. Exit 1: a
blocking error in a module mypy followed but was not listed (a malformed stub
in the corpus), or a mypy internal error.
"""
import argparse, ast, collections, os, re, sys, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resolve  # noqa: E402
from mypy.errors import CompileError  # noqa: E402
from mypy.modulefinder import BuildSource  # noqa: E402
from mypy.nodes import (LDEF, CallExpr, Decorator, FuncBase, FuncDef, Import, ImportAll,  # noqa: E402
                        ImportFrom, IndexExpr, MemberExpr, MypyFile, NameExpr, OverloadedFuncDef, RefExpr,
                        StarExpr, StrExpr, TypeInfo, Var)
from mypy.traverser import TraverserVisitor  # noqa: E402
from mypy.types import (AnyType, CallableType, Instance, LiteralType, TupleType, TypedDictType,  # noqa: E402
                        TypeType, TypeVarType, UnionType, get_proper_type)

VERSION = (3, 14)
# mypy puts the keywords in builtins' symbol table; they are not uses of anything
KEYWORDS = {"builtins.True", "builtins.False", "builtins.None"}
# mypy's fastparse lowers f"x{a!r}" to "".join(["x", "{!r:{}}".format(a, "")]): a
# `join` on StrExpr("") at the ast.JoinedStr's position (visit_JoinedStr) and a
# `format` on this StrExpr at each ast.FormattedValue's (visit_FormattedValue).
# Neither is written in the corpus: no site, no #count (C61)
FSTRING_RECEIVERS = {"join": {""}, "format": {"{:{}}", "{!r:{}}", "{!s:{}}", "{!a:{}}"}}


def module_name(root, rel):
    """-> (module, base_dir), crawling up through packages (`__init__.py`) as mypy
    does, never above root"""
    dirs, stem = rel.split("/")[:-1], rel.split("/")[-1][:-len(".py")]
    names = dirs if stem == "__init__" else dirs + [stem]
    k = len(dirs)
    while k > 0 and os.path.isfile(os.path.join(root, *dirs[:k], "__init__.py")):
        k -= 1
    return ".".join(names[k:]) or "__init__", os.path.join(root, *dirs[:k])


def receivers(t):
    """-> ([TypeInfo], any?) for a receiver type"""
    t = get_proper_type(t)
    if isinstance(t, AnyType):
        return [], True
    if isinstance(t, Instance):
        return [t.type], False
    if isinstance(t, (TupleType,)):
        return [t.partial_fallback.type], False
    if isinstance(t, (LiteralType, TypedDictType)):
        return [t.fallback.type], False
    if isinstance(t, TypeType) and isinstance(t.item, Instance):
        return [t.item.type], False
    if isinstance(t, CallableType) and t.is_type_obj():
        return [t.type_object()], False
    if isinstance(t, TypeVarType):
        return receivers(t.upper_bound)
    if isinstance(t, UnionType):
        out, anyt = [], False
        for it in t.items:
            r, a = receivers(it)
            out += r
            anyt = anyt or a
        return out, anyt
    return [], False


def imports(f):
    """the modules the file `f` imports, anywhere in it; relative imports left out"""
    out = set()
    for imp in f.imports:
        if isinstance(imp, Import):
            out |= {n for n, _ in imp.ids}
        elif isinstance(imp, (ImportFrom, ImportAll)) and not imp.relative:
            out.add(imp.id)
    return out


def prefixes(names):
    """names with their parents: `import logging.handlers` imports `logging` too"""
    return {".".join(n.split(".")[:i]) for n in names for i in range(1, n.count(".") + 2)}


def any_category(names, resolver, find, versions):
    """what an Any site counts as in a file importing the modules `names`:
    `shadowed` when one is a 3.14 stdlib module that resolved to a file other
    than its pinned typeshed stub (loaded from the corpus, or found there and
    skipped: an unlisted corpus `subprocess.py`); `removed-module` when one is
    gone before 3.14 (C25); else `any`. An import that resolved nowhere (winreg
    on linux, `email.nosuch`) is not shadowing (F5). `find` is mypy's module
    finder for the build; a module's range is that of its longest prefix listed
    in typeshed's VERSIONS."""
    def span(n):
        return next((versions[p] for p in sorted(prefixes([n]), key=len, reverse=True) if p in versions), None)

    def elsewhere(n):
        if n in resolver.modules:
            return n in resolver.shadowed
        path = find.find_module(n)
        return isinstance(path, str) and not resolve.is_stub_of(n, path)
    spans = [(n, span(n)) for n in names]
    if any(sp and sp[0] <= VERSION and (sp[1] is None or sp[1] >= VERSION) and elsewhere(n) for n, sp in spans):
        return "shadowed"
    if any(sp and sp[1] is not None and sp[1] < VERSION for _, sp in spans):
        return "removed-module"
    return "any"


def fstring_positions(path):
    """-> {member: {(line, column)}}: where mypy places the receivers it
    synthesises for the f-strings in the file at `path` (FSTRING_RECEIVERS)"""
    with open(path, "rb") as fh:
        tree = ast.parse(fh.read(), path)
    out = {"join": set(), "format": set()}
    for n in ast.walk(tree):
        if isinstance(n, (ast.JoinedStr, ast.FormattedValue)):
            out["join" if isinstance(n, ast.JoinedStr) else "format"].add((n.lineno, n.col_offset))
    return out


def category(fullname):
    """the #count category of a stdlib definition that is not an item: `dunder`
    (the member or name is `__x__`), `private-name` (some part is `_`-prefixed:
    `optparse.Option._long_opts`, `_thread.start_new_thread`), else `not-in-surface`"""
    name = fullname.rpartition(".")[2]
    if name.startswith("__") and name.endswith("__"):
        return "dunder"
    if any(part.startswith("_") for part in fullname.split(".")):
        return "private-name"
    return "not-in-surface"


class Sites(TraverserVisitor):
    """Collects (id, form, line) and (category, line) for one module, and the
    member sites --receiver-forms classifies (`forms`)."""

    def __init__(self, resolver, types, fstrings=None):
        super().__init__()
        self.r, self.types = resolver, types
        self.fstrings = fstrings or {}        # fstring_positions() of the module's file
        self.calls, self.stores = set(), set()
        self.sites, self.counts = set(), set()
        self.members = []                     # (id or "-", receiver expr, receiver TypeInfo, line): C47
        self.std_callees = set()              # id() of callees that are stdlib sites
        self.defs = collections.defaultdict(list)   # id(Var) -> the values bound to it (None: unknown)
        self.annotated = set()                # id(Var) of names declared `x: T` (PEP 526)
        self.params = {}                      # id(Var) of a parameter -> annotated?

    def visit_call_expr(self, e):
        self.calls.add(id(e.callee))
        super().visit_call_expr(e)

    def _store(self, lv):
        if lv is None:
            return
        self.stores.add(id(lv))
        if isinstance(lv, StarExpr):          # (*sys.argv,) = []
            self._store(lv.expr)
        elif isinstance(lv, IndexExpr):       # os.environ["A"] = "b" writes os.environ
            self._store(lv.base)
        for item in getattr(lv, "items", ()):     # a, b.c = ...
            self._store(item)

    def _bind(self, target, value):
        if isinstance(target, NameExpr) and isinstance(target.node, Var):
            self.defs[id(target.node)].append(value)
        for item in getattr(target, "items", ()):     # a, b = ...: not one value each
            self._bind(item, None)

    def visit_assignment_stmt(self, s):
        for lv in s.lvalues:
            self._store(lv)
            self._bind(lv, s.rvalue)
            if s.new_syntax and isinstance(lv, NameExpr) and isinstance(lv.node, Var):
                self.annotated.add(id(lv.node))
        super().visit_assignment_stmt(s)

    def visit_func(self, f):                  # def and lambda
        for arg in f.arguments:
            self.params[id(arg.variable)] = arg.type_annotation is not None
        super().visit_func(f)

    def visit_assignment_expr(self, e):       # (x := value)
        self._bind(e.target, e.value)
        super().visit_assignment_expr(e)

    def visit_operator_assignment_stmt(self, s):
        self._store(s.lvalue)
        super().visit_operator_assignment_stmt(s)

    def visit_del_stmt(self, s):
        self._store(s.expr)
        super().visit_del_stmt(s)

    def visit_with_stmt(self, s):
        for t, value in zip(s.target, s.expr):
            self._store(t)
            self._bind(t, value)
        super().visit_with_stmt(s)

    def visit_for_stmt(self, s):
        self._store(s.index)
        self._bind(s.index, None)
        super().visit_for_stmt(s)

    def visit_decorator(self, d):             # a bare decorator is applied: a call
        self.calls.update(id(x) for x in d.decorators)
        super().visit_decorator(d)

    def visit_class_def(self, c):
        self.calls.update(id(x) for x in c.decorators)
        super().visit_class_def(c)

    def _emit(self, e, fullname, node, receiver=None, recv=None):
        sid = self.r.site_id(fullname, receiver)
        if sid is resolve.NotInSurface:
            self.counts.add((category(fullname), e.line))
            return
        if sid is None:                       # not stdlib; counted when it shadows a stdlib module
            if self.r.shadows(fullname):
                self.counts.add(("shadowed", e.line))
            return
        if id(e) in self.calls:
            form = "call"
        elif id(e) in self.stores:
            form = "write"
        elif isinstance(node, TypeInfo) or isinstance(node, FuncBase) and not node.is_property \
                or isinstance(node, Decorator) and not node.var.is_property:
            form = "value"
        else:
            form = "ref"
        self.sites.add((sid, form, e.line))
        if form == "call":
            self.std_callees.add(id(e))
        if recv is not None:
            self.members.append((sid, recv, receiver, e.line))

    def visit_name_expr(self, e):
        if e.fullname and e.fullname not in KEYWORDS and e.kind != LDEF and e.node is not None \
                and not isinstance(e.node, MypyFile):
            self._emit(e, e.fullname, e.node)

    def visit_member_expr(self, e):
        super().visit_member_expr(e)
        if isinstance(e.expr, StrExpr) and e.expr.value in FSTRING_RECEIVERS.get(e.name, ()) \
                and (e.expr.line, e.expr.column) in self.fstrings.get(e.name, ()):
            return                            # synthesised from an f-string (C61)
        if e.fullname:                        # module attribute: static, no receiver
            if e.node is not None and not isinstance(e.node, MypyFile):
                self._emit(e, e.fullname, e.node)
            return
        if isinstance(e.expr, RefExpr) and isinstance(e.expr.node, MypyFile) \
                and e.expr.node.fullname in self.r.shadowed:
            self.counts.add(("shadowed", e.line))  # a name the shadowing module lacks
            return
        if isinstance(e.expr, RefExpr) and isinstance(e.expr.node, TypeInfo):
            infos, anyt = [e.expr.node], False    # Class.member
        else:
            infos, anyt = receivers(self.types.get(e.expr))
        resolved = False
        for info in infos:
            decl, ambiguous = self.declaring(info.mro, e.name)
            if ambiguous:
                resolved = True
                self.counts.add(("ambiguous", e.line))
            elif decl is not None:
                resolved = True
                self._emit(e, f"{decl.fullname}.{e.name}", decl.names[e.name].node, info, e.expr)
            elif (hook := next((c for c in info.mro if "__getattr__" in c.names), None)) \
                    and self.r.is_stdlib(hook.fullname):
                anyt = True                   # optparse.Values().x: typed by the stub's __getattr__
        if anyt and not resolved:             # `TextIO | Any` resolved through TextIO
            self.counts.add(("any", e.line))
            self.members.append(("-", None, None, e.line))

    def declaring(self, mro, name):
        """-> (the first class in `mro` declaring `name`, ambiguous?). Ambiguous
        when that class is a corpus class whose declaration may not exist at
        runtime (`_maybe_absent`: a bare annotation, a TYPE_CHECKING-only def)
        and a later stdlib class declares the name: which one a call reaches is
        not decidable statically, so the site is `#count ambiguous`, never an
        id and never silence."""
        found = [c for c in mro if name in c.names]
        if not found:
            return None, False
        first = found[0]
        if not self.r.is_stdlib(first.fullname) and _maybe_absent(first, first.names[name].node) \
                and any(self.r.is_stdlib(c.fullname) for c in found[1:]):
            return first, True
        return first, False

    def visit_super_expr(self, e):            # super().x: the member after the enclosing class
        super().visit_super_expr(e)
        if e.info is None:
            return
        decl, ambiguous = self.declaring(e.info.mro[1:], e.name)
        if ambiguous:
            self.counts.add(("ambiguous", e.line))
        elif decl is not None:
            self._emit(e, f"{decl.fullname}.{e.name}", decl.names[e.name].node, e.info, e)

    # -- receiver forms (C47) --

    def receiver_form(self, recv, info):
        """the 03-program-design receiver form of a member site: `recv` is the
        receiver expression, `info` the class the member was looked up on"""
        if not self.r.is_stdlib(info.fullname):
            return "self"                     # a corpus class inheriting the member: self.rfile
        if isinstance(recv, RefExpr) and recv.fullname and self.r.is_stdlib(recv.fullname):
            return "module"                   # os.environ.get(), pathlib.Path.home()
        if isinstance(recv, CallExpr):        # sqlite3.connect(p).execute(q) / get_conn().execute(q)
            return "construct" if id(recv.callee) in self.std_callees else "return"
        if isinstance(recv, MemberExpr):
            return "attribute"                # self.conn.execute(q)
        if isinstance(recv, NameExpr) and isinstance(recv.node, Var):
            if id(recv.node) in self.params:  # def f(c: sqlite3.Connection) / lambda k: ...
                return "parameter-annotated" if self.params[id(recv.node)] else "parameter"
            if id(recv.node) in self.annotated:
                return "local-annotated"      # x: sqlite3.Connection = ...
            if any(isinstance(v, CallExpr) and id(v.callee) in self.std_callees for v in self.defs[id(recv.node)]):
                return "local-ctor"           # c = sqlite3.connect(p); with open(p) as f
        return "local-other"

    def forms(self):
        """-> {(id, receiver form, line)} for the member sites"""
        return {(sid, "any" if recv is None else self.receiver_form(recv, info), line)
                for sid, recv, info, line in self.members}


class Guards:
    """An entry's guard modules (C47): the module of its owner class T plus the
    module of every public subclass of T, from the items' `bases=`, transitively."""

    def __init__(self, resolver):
        self.r, self.cache, self._children = resolver, {}, None

    def children(self):
        if self._children is None:
            self._children = collections.defaultdict(set)
            for it in self.r.all_items().values():
                for b in it.bases:
                    self._children[b].add(it.id)
        return self._children

    def __call__(self, sid):
        owner = sid.rpartition(".")[0]
        if owner not in self.cache:
            seen, todo = {owner}, [owner]
            while todo:
                for c in self.children()[todo.pop()] - seen:
                    seen.add(c)
                    todo.append(c)
            self.cache[owner] = {m for c in seen if (m := self.r.module_of(c))}
        return self.cache[owner]


def _maybe_absent(info, node):
    """True when a corpus class's declaration of a member may not exist at
    runtime: an annotation-only Var (no value, not inferred; a ClassVar too) in
    a class that does not turn annotations into fields (dataclass, attrs,
    dataclass_transform, NamedTuple, TypedDict), a dataclass field with no
    default that __init__ does not set (`field(init=False)`), or a definition
    that exists for mypy only (`if TYPE_CHECKING:`)"""
    if isinstance(node, Var):
        # a dataclass field(init=False) with no default: dataclasses deletes the
        # class attribute (the field() value) and __init__ never sets it (C2)
        field = next((f for f in info.metadata.get("dataclass", {}).get("attributes", ())
                      if f.get("name") == node.name), None)
        if field is not None and not field.get("is_in_init", True) and not field.get("has_default", True):
            return True
        # a ClassVar is never a field: with no value it creates nothing (C1)
        fields = not node.is_classvar and (
            "dataclass" in info.metadata or "attrs" in info.metadata or info.is_named_tuple
            or info.typeddict_type is not None or any(c.dataclass_transform_spec for c in info.mro))
        return not (node.has_explicit_value or node.is_inferred or fields)
    return _mypy_only(node)


def _mypy_only(node):
    """True for a function, overload or decorated function defined only under
    `if TYPE_CHECKING:` (or `if MYPY:`): it does not exist at runtime"""
    if isinstance(node, Decorator):
        node = node.func
    if isinstance(node, OverloadedFuncDef):
        parts = list(node.items) + ([node.impl] if node.impl else [])
        return bool(parts) and all(_mypy_only(p) for p in parts)
    return isinstance(node, FuncDef) and node.is_mypy_only


def blocker_line(messages):
    for m in messages:
        if (hit := re.search(r":(\d+):(?:\d+:)? error:", m)):
            return int(hit[1])
    return 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--files", required=True)
    ap.add_argument("--platform", required=True, choices=resolve.PLATFORMS)
    ap.add_argument("--receiver-forms", metavar="TSV",
                    help="also write each member site's receiver form to TSV (feasibility, C47)")
    ap.add_argument("--bindings", help="write versioned static declaration bindings to JSON")
    a = ap.parse_args()
    try:
        with open(a.files, encoding="utf-8") as fh:
            rels = [line.rstrip("\n") for line in fh if line.strip()]
    except UnicodeDecodeError as e:
        fail(2, f"--files is not UTF-8: {e}")
    if not rels:
        fail(2, "--files lists no file")
    root = os.path.realpath(a.root) + os.sep
    for rel in rels:                          # corpus.py filtered already; this is the second guard
        # only plain relative paths: realpath resolves a symlink before `..`, while
        # mypy is handed abspath, which applies `..` to the text; the two must agree
        if not rel.isprintable() or os.path.isabs(rel) or os.path.normpath(rel) != rel \
                or {".", ".."} & set(rel.split("/")):
            fail(2, f"--files entry is not a plain relative path: {rel!r}")
        path = os.path.join(a.root, rel)
        if not os.path.realpath(path).startswith(root) or not os.path.isfile(path):
            fail(2, f"--files entry is not a regular file under --root: {rel!r}")
    try:
        resolve.check_pins()
    except resolve.PinError as e:
        fail(2, f"pin mismatch: {e}")

    # mypy takes one file per module name: two listed files with one name (two
    # top-level conftest.py) go to different builds, each checked in full
    groups = []                               # [{module: (rel, BuildSource)}]
    for rel in sorted(set(rels)):
        mod, base = module_name(a.root, rel)
        group = next((g for g in groups if mod not in g), None)
        if group is None:
            groups.append(group := {})
        # mypy gets real paths (each proved under realpath(--root) above); output keeps rel
        group[mod] = (rel, BuildSource(os.path.realpath(os.path.join(a.root, rel)), mod,
                                       base_dir=os.path.realpath(base)))
    out, forms = set(), set() if a.receiver_forms else None
    bindings = [] if a.bindings else None
    binding_diagnostics = []
    compiler_diagnostics = []
    for group in groups:
        out |= check(group, a.platform, forms, bindings, binding_diagnostics, compiler_diagnostics)
    if not any(row[0] == "#file" for row in out):
        fail(2, f"no file was type-checked ({len(rels)} listed, every one unchecked)")
    if bindings is not None:              # after the refusal: a refused run writes no sidecar
        with open(a.bindings, "w", encoding="utf-8") as fh:
            json.dump({"schemaVersion": 1, "language": "python", "frames": bindings, "diagnostics": binding_diagnostics, "compilerDiagnostics": compiler_diagnostics}, fh)
    if forms is not None:
        with open(a.receiver_forms, "w", encoding="utf-8") as fh:
            fh.writelines("\t".join(map(str, row)) + "\n" for row in sorted(forms))
    for row in sorted(out):
        print("\t".join(map(str, row)))


def check(group, platform, forms=None, bindings=None, binding_diagnostics=None, compiler_diagnostics=None):
    """Build one group of sources with unique module names -> its output rows;
    adds its --receiver-forms rows to `forms` when that is a set"""
    out, rel_of = set(), {mod: rel for mod, (rel, _) in group.items()}
    sources = [src for _, src in group.values()]
    res = None
    while sources:
        try:
            res = resolve.build(sources, platform, VERSION)
            break
        except CompileError as e:             # a blocking error stops the whole build
            if e.module_with_blocker not in rel_of:   # in a stub mypy followed: fail closed
                fail(1, "mypy blocking error outside the listed files: "
                        + next((m for m in e.messages if "error:" in m), "; ".join(e.messages)))
            out.add(("#count", "unchecked", rel_of.pop(e.module_with_blocker), blocker_line(e.messages)))
            sources = [s for s in sources if s.module != e.module_with_blocker]
        except RuntimeError as e:             # mypy crashed: no partial output
            fail(1, str(e))
    if res is not None:
        if bindings is not None:
            from bindings import collect
            frames, evidence = collect(res, {m: group[m] for m in rel_of}, binding_diagnostics)
            bindings.extend(frames)
            if compiler_diagnostics is not None:
                compiler_diagnostics.extend(evidence)
        resolver = resolve.Resolver(res.files)
        guards, versions = Guards(resolver), resolve.read_versions()
        paths = {src.module: src.path for src in sources}
        for mod, rel in rel_of.items():
            v = Sites(resolver, res.types, fstring_positions(paths[mod]))
            res.files[mod].accept(v)
            out.add(("#file", "-", rel, 1))
            out |= {(sid, form, rel, line) for sid, form, line in v.sites}
            names = imports(res.files[mod])
            anycat = any_category(names, resolver, res.manager.find_module_cache, versions)
            out |= {("#count", anycat if cat == "any" else cat, rel, line) for cat, line in v.counts}
            if forms is not None:
                mine = prefixes(names)
                forms |= {(sid, form, rel, line, "guarded" if sid != "-" and guards(sid) & mine else "unguarded")
                          for sid, form, line in v.forms()}
    return out


def fail(code, msg):
    print(f"oracle: {msg}", file=sys.stderr)
    sys.exit(code)


if __name__ == "__main__":
    main()
