#!/usr/bin/env python3
"""probe-1 items 3 (removed-name classes) and 4 (module timeline 9..27)."""
import collections, os, sys
sys.path.insert(0, "/tmp/java-surface-probe")
import importlib.util
spec = importlib.util.spec_from_file_location("a", "/tmp/java-surface-probe/analyze.py")
src = open("/tmp/java-surface-probe/analyze.py").read().replace("\nmain()\n", "\n")
a = {}
exec(compile(src, "analyze.py", "exec"), a)
load, names, nontool, se_closure, RELS, OUT = a["load"], a["names"], a["nontool"], a["se_closure"], a["RELS"], a["OUT"]

data = {r: load(r) for r in RELS}


def hierarchy(d):
    sup, members = {}, collections.defaultdict(set)
    for f in d["T"]:
        sup[f[3]] = f[8].split(",") if len(f) > 8 and f[8] else []
    for f in d["D"]:
        t, m = f[3].split("#")
        members[t].add(m)
    for f in d["F"]:
        t, _, fld = f[3].rpartition(".")
        members[t].add("." + fld)
    return sup, members


def inherited(d, sup, members, t, key):
    seen, stack = set(), list(sup.get(t, []))
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        if key in members.get(x, ()):
            return x
        stack += sup.get(x, [])
    return None


pt = {r: names(d, nontool) for r, d in data.items()}
ut = {}
for r in RELS:
    for n, k in pt[r].items():
        ut.setdefault(n, k)
rm = sorted(set(ut) - set(pt[27]))
d27 = data[27]
sup27, mem27 = hierarchy(d27)
types27 = {f[3] for f in d27["T"]}
cls = collections.Counter()
ex = collections.defaultdict(list)
for n in rm:
    k = ut[n]
    if k == "type":
        c = "type gone"
    else:
        if k == "method":
            t, m = n.split("#"); key = m
        else:
            t, _, fld = n.rpartition("."); key = "." + fld
        if t not in types27:
            c = "owner type gone"
        elif k == "field" and any(f[3] == n for f in d27["F"]):
            c = "field now a compile-time constant (C6-excluded)"
        else:
            via = inherited(d27, sup27, mem27, t, key)
            c = "still a member via supertype" if via else "member gone, owner type still present"
            if via:
                n = f"{n} (declared in {via} in 27)"
    cls[(k, c)] += 1
    ex[c].append(n)
print("## removed (non-tool) by class")
for (k, c), v in sorted(cls.items()):
    print(f"| {k} | {c} | {v} |")
for c, xs in ex.items():
    print(c, len(xs), xs[:12])

print("\n## module timeline 9..27 (modules outside java.se closure with >=1 unqualified export)")
allrel = list(range(9, 28))
mods = {}
for r in allrel:
    p = f"{OUT}/r{r}.tsv" if r in RELS else f"{OUT}/mods/m{r}.tsv"
    mods[r] = load(r, p)
tl = collections.defaultdict(dict)
seclos = {}
for r, d in mods.items():
    se = se_closure(d)
    seclos[r] = sorted(se)
    for m, info in d["mods"].items():
        if m in se:
            continue
        ups = sorted(p for (mm, p), e in d["pkgs"].items() if mm == m and e == "U")
        if ups:
            tl[m][r] = (ups, info["default"])


def ranges(rs):
    out, s, prev = [], None, None
    for r in rs:
        if s is None:
            s = prev = r
        elif r == prev + 1:
            prev = r
        else:
            out.append((s, prev)); s = prev = r
    if s is not None:
        out.append((s, prev))
    return ",".join(f"{x}" if x == y else f"{x}-{y}" for x, y in out)


for m in sorted(tl):
    rs = sorted(tl[m])
    pk = sorted(set(p for r in rs for p in tl[m][r][0]))
    nondef = [r for r in rs if not tl[m][r][1]]
    print(f"| {m} | {ranges(rs)} | {ranges(nondef) or '-'} | {', '.join(pk)} |")
print("\njava.se closure size by release:", {r: len(v) for r, v in seclos.items()})
base = set(seclos[27])
for r in allrel:
    diff = sorted(set(seclos[r]) ^ base)
    if diff:
        print(r, "closure differs from 27 by", diff)
