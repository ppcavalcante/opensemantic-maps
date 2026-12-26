#!/usr/bin/env python3
"""For each module outside the java.se closure with an unqualified export (and, for 8, each
package outside the SE 8 spec), does `javac --release N` without --add-modules see it?"""
import subprocess, re, sys, os
g = {}
exec(open("/tmp/java-surface-probe/analyze.py").read().replace("\nmain()\n", "\n"), g)
J = "/opt/homebrew/opt/openjdk/bin/javac"
SE8 = g["SE8"]
os.makedirs("/tmp/java-surface-probe/vis", exist_ok=True)
for r in g["RELS"]:
    d = g["load"](r)
    refs = []  # (label, type)
    if r == 8:
        for (m, p), e in sorted(d["pkgs"].items()):
            if p in SE8: continue
            t = next(f[3] for f in d["T"] if f[2] == p and "$" not in f[3] and f[5] == "public")
            refs.append((f"{m}:{p}", t))
    else:
        se = g["se_closure"](d)
        for m in sorted(d["mods"]):
            if m in se: continue
            ups = sorted(p for (mm, p), e in d["pkgs"].items() if mm == m and e == "U")
            if not ups: continue
            p = ups[0]
            t = next(f[3] for f in d["T"] if f[1] == m and f[2] == p and "$" not in f[3] and f[5] == "public")
            refs.append((f"{m}:{p}", t))
    src = "class Vis {\n" + "".join(f"  Object a{i} = {t}.class;\n" for i, (_, t) in enumerate(refs)) + "}\n"
    open("/tmp/java-surface-probe/vis/Vis.java", "w").write(src)
    pr = subprocess.run([J, "--release", str(r), "-Xlint:-options", "-Xmaxerrs", "1000", "-d", "/tmp/java-surface-probe/vis/cls", "/tmp/java-surface-probe/vis/Vis.java"], capture_output=True, text=True)
    bad = {}
    for mo in re.finditer(r"Vis\.java:(\d+): (error|warning): (.*)", pr.stderr):
        bad.setdefault(int(mo.group(1)) - 2, []).append(mo.group(2) + ": " + mo.group(3))
    print(f"## release {r}: {len(refs)} refs")
    for i, (lab, t) in enumerate(refs):
        print(f"| {r} | {lab} | {t} | {'; '.join(bad.get(i, [])) or 'compiles'} |")
subprocess.run(["rm", "-rf", "/tmp/java-surface-probe/vis/cls"])
