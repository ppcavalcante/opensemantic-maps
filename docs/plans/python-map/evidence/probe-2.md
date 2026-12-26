# Probe 2: surface size under a reachable-name item definition

Question (red-team-2 finding 1): if an item is a name *reachable* from a public
module (re-exports and star imports resolved, inherited members included), how
big is the surface, and does it contain the names the declared-only count missed?

Method: mypy 2.3.1 (probe venv, pure-Python install), `python_version=(3,14)`,
`incremental=False`. One synthetic module `import`s every public module that
VERSIONS keeps for 3.14 (529 after expanding packages and dropping `_`-prefixed
modules). `mypy.build.build()` runs semantic analysis on the stubs only. Then each
module's symbol table is walked (`module_public`, no `_` names). Nothing is imported
or executed. Build time is 7.5 s, with 15 stub errors and 13 modules missing (not
loaded under 3.14).

## Result

| Definition | Items |
|---|---|
| declared in place (the Gate 2 draft's rule) | 15,439 |
| reachable, each class listing every inherited member | 38,838 (30,208 are members) |
| **reachable, one item per defining object** | **16,719** |

The last row uses these rules:
- A public re-export collapses to its public definition (1,168 cases).
- A name whose definition is private (`sqlite3.connect` → `_sqlite3`) gets the public id.
- A member inherited from a *private* base is attributed to the public class that exposes it.
- A member of a *public* base is counted once, at that base.

Spot checks: all five are present as items in the reachable surface: `os.path.join`, `sqlite3.connect`, `io.TextIOWrapper.read`, `subprocess.run` and `asyncio.create_subprocess_exec`. In the declared-only count, `os.path.join` and `sqlite3.connect` are absent.

## Limits

- The per-object de-duplication breaks at the first public base in the MRO, so it is approximate (±a few hundred).
- The 26 removed modules are not loaded under 3.14; they need a second pass at their last version.
- Overloads and `sys.version_info` branches are one symbol-table entry each, so no double count.

## Script

```python
import os, sys, time, collections
import mypy, mypy.build, mypy.options, mypy.modulefinder
from mypy.nodes import TypeInfo, FuncBase, Var, OverloadedFuncDef, Decorator, TypeAlias, MypyFile
ts = os.path.join(os.path.dirname(mypy.__file__), "typeshed", "stdlib")
mods = []
for line in open(os.path.join(ts, "VERSIONS")):
    line = line.split("#")[0].strip()
    if not line: continue
    m, rng = line.split(":"); lo, _, hi = rng.strip().partition("-")
    if hi.strip() and tuple(map(int, hi.strip()[2:].split("."))) < (14,) and hi.strip().startswith("3."): continue
    if m.startswith("_") : continue
    mods.append(m.strip())
# expand to submodules present on disk
allmods = set()
for m in mods:
    p = os.path.join(ts, *m.split("."))
    if os.path.isdir(p):
        for root, _, files in os.walk(p):
            for f in files:
                if f.endswith(".pyi"):
                    rel = os.path.relpath(os.path.join(root, f), ts)[:-4].replace(os.sep, ".")
                    if rel.endswith(".__init__"): rel = rel[:-9]
                    if not any(s.startswith("_") for s in rel.split(".")): allmods.add(rel)
    else: allmods.add(m)
src = "\n".join(f"import {m}" for m in sorted(allmods))
o = mypy.options.Options(); o.python_version=(3,14); o.incremental=False; o.follow_imports="silent"
t=time.time()
res = mypy.build.build([mypy.modulefinder.BuildSource("x.py","x",src)], o)
print("build s", round(time.time()-t,1), "errors", len(res.errors))
kinds = collections.Counter(); items=set(); defd=set()
for m in sorted(allmods):
    f = res.files.get(m)
    if not f: kinds["missing-module"]+=1; continue
    for name, st in f.names.items():
        if name.startswith("_") or not st.module_public: continue
        node = st.node
        if isinstance(node, MypyFile): continue
        items.add(f"{m}.{name}")
        if getattr(node,"fullname","").rpartition(".")[0]==m: defd.add(f"{m}.{name}")
        if isinstance(node, TypeInfo):
            kinds["class"]+=1
            seen=set()
            for base in node.mro:
                if base.fullname=="builtins.object": continue
                for mn in base.names:
                    if mn.startswith("_") or mn in seen: continue
                    seen.add(mn); items.add(f"{m}.{name}.{mn}"); kinds["member"]+=1
                    if base is node: defd.add(f"{m}.{name}.{mn}")
        elif isinstance(node,(FuncBase,Decorator)): kinds["func"]+=1
        elif isinstance(node,Var): kinds["var"]+=1
        else: kinds[type(node).__name__]+=1
print("modules", len(allmods)); print(dict(kinds))
print("items reachable", len(items), "declared-in-place", len(defd), "added by resolution", len(items-defd))
for s in ["os.path.join","sqlite3.connect","io.TextIOWrapper.read","subprocess.run","asyncio.create_subprocess_exec"]:
    print(s, s in items)

# Hybrid: one item per defining OBJECT. A member inherited from a private base is
# attributed to each public class that first exposes it; public-base members are
# counted once at the public base.
def priv(fn): return any(p.startswith("_") for p in fn.split("."))
objs=set(); aliases=0
for m in sorted(allmods):
    f=res.files.get(m)
    if not f: continue
    for name, st in f.names.items():
        if name.startswith("_") or not st.module_public or isinstance(st.node, MypyFile): continue
        node=st.node; fn=getattr(node,"fullname","") or f"{m}.{name}"
        key = fn if not priv(fn) else f"{m}.{name}"
        if key!=f"{m}.{name}": aliases+=1
        objs.add(key)
        if isinstance(node, TypeInfo):
            for base in node.mro:
                if base.fullname=="builtins.object": continue
                if base is not node and not priv(base.fullname): break  # public base owns the rest
                for mn in base.names:
                    if not mn.startswith("_"): objs.add(f"{key}.{mn}")
print("hybrid items", len(objs), "(public re-exports collapsed to their definition:", aliases, ")")
```

## Output

```
build s 7.6 errors 15
modules 529
{'class': 2309, 'member': 30208, 'func': 2504, 'var': 3606, 'TypeAlias': 209, 'missing-module': 13, 'TypeVarExpr': 2}
items reachable 38838 declared-in-place 15439 added by resolution 23399
os.path.join True
sqlite3.connect True
io.TextIOWrapper.read True
subprocess.run True
asyncio.create_subprocess_exec True
hybrid items 16719 (public re-exports collapsed to their definition: 1168 )
```

## Addendum: per platform (gate-2-qa QA2-Q1)

The same script, with `Options.platform` set per run (`reachp.py <platform>`). Each run writes its item set to `objs-<platform>.json`.

| Platform | Items |
|---|---|
| linux | 17,169 |
| win32 | 16,181 |
| darwin (the host; the 16,719 above) | 16,719 |
| **union of all three** | **17,712** |
| present on all three | 15,788 |
| present on only one or two | 1,924 |
