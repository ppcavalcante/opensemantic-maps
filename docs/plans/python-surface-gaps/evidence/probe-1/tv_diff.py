"""why node-type TypeVar detection (349) exceeds the stub-AST count (334)"""
import json, re, os
d = json.load(open("/tmp/sg-probe/private-3.14-linux.json"))
S = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 5)) + "/.venv-oracle/lib/python3.14/site-packages/mypy/typeshed/stdlib"
out = []
for full in d["typevars"]:
    m, n = full.rsplit(".", 1)
    p = os.path.join(S, *m.split(".")) + ".pyi"
    if not os.path.exists(p): p = os.path.join(S, *m.split("."), "__init__.pyi")
    src = open(p).read()
    if not re.search(rf"^\s*{re.escape(n)}\s*=\s*(TypeVar|ParamSpec|TypeVarTuple)\(", src, re.M):
        line = next((l.strip() for l in src.splitlines() if re.search(rf"\b{re.escape(n)}\b", l)), "?")
        out.append((full, line[:90]))
print(len(out)); [print(" ", x) for x in out]
