"""probe 3 + 4 at 3.14 linux.
3: a copy of Resolver.items's module-level walk (subclass, repo untouched) that also admits
   `_x` names (not `__x__` dunders) bound to a function (FuncDef/OverloadedFuncDef/Decorator)
   or a variable (Var) in the PUBLIC live modules. TypeVar/ParamSpec/TypeVarTuple are
   detected by mypy node type (TypeVarExpr/ParamSpecExpr/TypeVarTupleExpr, which mypy's
   semantic analyser makes of `_T = TypeVar("_T")`), cross-checked against the stub AST
   (AssignmentStmt whose rvalue is a call to TypeVar/ParamSpec/TypeVarTuple).
4: site_id / _public_id of `_pickle.load`."""
import collections, dataclasses, json, os, sys, time
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 5))
sys.path.insert(0, os.path.join(REPO, "build")); sys.path.insert(0, os.path.join(REPO, "tools", "oracle", "python"))
import surface_python as sp, resolve
from resolve import _private, _module_kind, _TYPING_MACHINERY, _stub_names, _aliased_class
from mypy.modulefinder import BuildSource
from mypy.nodes import (AssignmentStmt, CallExpr, NameExpr, RefExpr, IfStmt, MypyFile, TypeAlias, Var,
                        FuncDef, OverloadedFuncDef, Decorator, TypeInfo)

def dunder(n): return n.startswith("__") and n.endswith("__") and len(n) > 4

class Probe(resolve.Resolver):
    def items(self, public, admit_private=False):
        found, aliases = {}, collections.defaultdict(set)
        stub_builtins = _stub_names(self.modules["builtins"]) if "builtins" in self.modules else set()
        self.not_items = collections.Counter()
        self.reachable, self._queue = set(), []
        self.priv = collections.Counter(); self.priv_ids = {}; self.priv_typevars = []; self.priv_rebound = []
        for m in sorted(set(public) & self.modules.keys()):
            for name, st in sorted(self.modules[m].names.items()):
                node = st.node
                private_name = name.startswith("_")
                if node is None or isinstance(node, MypyFile) or (m == "builtins" and name not in stub_builtins):
                    continue
                if private_name:
                    if not admit_private or dunder(name):
                        continue
                    if isinstance(node, _TYPING_MACHINERY):
                        self.priv_typevars.append(f"{m}.{name}"); continue
                    kind = _module_kind(node)
                    if kind not in ("function", "variable"):
                        self.priv[f"skipped {type(node).__name__}"] += 1; continue
                    if node.fullname != f"{m}.{name}":         # imported from elsewhere, not defined here
                        self.priv_rebound.append((f"{m}.{name}", node.fullname, st.module_public)); continue
                    iid = node.fullname
                    if iid not in found:
                        self._item(node, iid, kind, found)
                        self.priv_ids[iid] = kind
                    continue
                if isinstance(node, _TYPING_MACHINERY):
                    continue
                if not (st.module_public or node.fullname == f"{m}.{name}"):
                    continue
                if isinstance(node, TypeAlias) and (info := _aliased_class(node)) \
                        and _private(info.fullname) and self._public_id(info.fullname):
                    node = info
                iid = self._public_id(node.fullname) if node.fullname else None
                if not iid or self._module_of(iid) not in self.stdlib:
                    self.not_items[f"unresolved {type(node).__name__}"] += 1
                    continue
                for spelling in (f"{m}.{name}", name if m == "builtins" else None):
                    if spelling and spelling != iid:
                        aliases[iid].add(spelling)
                if iid not in found:
                    self._item(node, iid, _module_kind(node), found)
        while self._queue:
            info = self._queue.pop()
            if info.fullname not in found:
                self._item(info, info.fullname, "class", found)
        for iid, a in aliases.items():
            if iid in found:
                found[iid] = dataclasses.replace(found[iid], aliases=tuple(sorted(a)))
        return iter([found[i] for i in sorted(found)])

def ast_typevars(f):
    """module-level `_x = TypeVar/ParamSpec/TypeVarTuple(...)` in the stub source (incl. if-blocks)"""
    out, todo = set(), list(f.defs)
    while todo:
        d = todo.pop()
        if isinstance(d, AssignmentStmt) and isinstance(d.rvalue, CallExpr) and isinstance(d.rvalue.callee, RefExpr) \
                and d.rvalue.callee.name in ("TypeVar", "ParamSpec", "TypeVarTuple"):
            out |= {lv.name for lv in d.lvalues if isinstance(lv, NameExpr)}
        elif isinstance(d, IfStmt):
            for b in d.body: todo += b.body
            if d.else_body: todo += d.else_body.body
    return out

versions = sp.read_versions(); governed = sp.stub_modules(versions)
live = sorted(m for m, e in governed.items() if versions[e][0] <= (3, 14) and (versions[e][1] is None or versions[e][1] >= (3, 14)))
t0 = time.time()
res = resolve.build([BuildSource(None, "__surface__", "".join(f"import {m}\n" for m in live))], "linux", (3, 14))
print(f"build {time.time()-t0:.1f}s")
r = Probe(res.files)
base = {i.id: i for i in r.items(live)}
r2 = Probe(res.files)
wide = {i.id: i for i in r2.items(live, admit_private=True)}
new = sorted(set(wide) - set(base))
lost = sorted(set(base) - set(wide))
direct = [i for i in new if i in r2.priv_ids]
extra = [i for i in new if i not in r2.priv_ids]
print(f"\n== 3: base items {len(base)}; widened {len(wide)}; new {len(new)} (lost {len(lost)})")
print(f"  private module-level names admitted: {len(direct)}  by kind: {dict(collections.Counter(r2.priv_ids[i] for i in direct))}")
print(f"  new items reached through them (Q17 private classes + their members): {len(extra)} by kind: {dict(collections.Counter(wide[i].kind for i in extra))}")
print("   e.g.", extra[:15])
print(f"  top modules (admitted names):", collections.Counter(i.split('.')[0] for i in direct).most_common(15))
print(f"  top modules (all new):", collections.Counter(i.split('.')[0] for i in new).most_common(15))
print(f"  private names skipped by node type: {dict(r2.priv)}")
print(f"  excluded as type variables (mypy node type): {len(r2.priv_typevars)}  e.g. {r2.priv_typevars[:6]}")
print(f"  imported private names not defined in place (not admitted): {len(r2.priv_rebound)}  e.g. {r2.priv_rebound[:8]}")
# cross-check the TypeVar detection against the stub AST
astv = {f"{m}.{n}" for m in live if m in res.files for n in ast_typevars(res.files[m]) if n.startswith("_") and not dunder(n)}
print(f"  AST cross-check: {len(astv)} private TypeVar-family assignments in stub source; "
      f"not caught by node type: {sorted(astv - set(r2.priv_typevars))[:10]}; admitted anyway: {sorted(astv & set(direct))[:10]}")
# private Vars whose declared type is TypeVar-ish or `TypeAlias`-like left as Var
vtypes = collections.Counter()
for i in direct:
    if r2.priv_ids[i] == "variable":
        node = res.files[r2._module_of(i)].names[i.rsplit('.',1)[1]].node
        vtypes[type(node.type).__name__ if node.type is not None else "None(untyped)"] += 1
print(f"  admitted variables by mypy type class: {dict(vtypes)}")
for want in ["ssl._create_unverified_context", "ssl._create_default_https_context"]:
    it = wide.get(want)
    print(f"  {want}: {'present' if it else 'ABSENT'} {it and (it.kind, it.returns, it.type)}")
step = max(1, len(direct)//25)
print("  sample admitted:", [(i, r2.priv_ids[i]) for i in direct[::step]][:25])
json.dump({"direct": {i: r2.priv_ids[i] for i in direct}, "extra": {i: wide[i].kind for i in extra},
           "typevars": r2.priv_typevars, "rebound": r2.priv_rebound}, open("/tmp/sg-probe/private-3.14-linux.json", "w"), indent=0)

print("\n== 4")
rr = resolve.Resolver(res.files)
print("  '_pickle' in stdlib:", "_pickle" in rr.stdlib)
print("  site_id('_pickle.load') ->", repr(rr.site_id("_pickle.load")))
print("  _public_id('_pickle.load') ->", repr(rr._public_id("_pickle.load")))
print("  pickle.names['load'].node.fullname ->", res.files["pickle"].names["load"].node.fullname,
      "module_public:", res.files["pickle"].names["load"].module_public)
pl = base.get("pickle.load")
print("  pickle.load item:", pl and (pl.kind, pl.aliases))
for n in ("dump", "dumps", "loads"):
    print(f"  site_id('_pickle.{n}') ->", repr(rr.site_id(f'_pickle.{n}')))
