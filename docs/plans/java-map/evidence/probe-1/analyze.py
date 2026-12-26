#!/usr/bin/env python3
"""Summarise SurfaceProbe TSVs for probe-1.md (items 2-4)."""
import collections, os, sys

OUT = "/tmp/java-surface-probe/out"
RELS = [8, 11, 17, 21, 25, 27]
SE8 = set(open("/tmp/java-surface-probe/se8-spec-packages.txt").read().split())


def load(rel, path=None):
    path = path or f"{OUT}/r{rel}.tsv"
    d = dict(mods={}, req=collections.defaultdict(list), pkgs={}, pkgmod={}, T=[], D=[], F=[])
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        k = f[0]
        if k == "M":
            d["mods"][f[1]] = dict(default=f[2] == "Y", forRemoval=f[3] == "Y")
        elif k == "R":
            d["req"][f[1]].append((f[2], f[3] == "Y"))
        elif k == "P":
            d["pkgs"][(f[1], f[2])] = f[3]
            d["pkgmod"][f[2]] = f[1]
        else:
            d[k].append(f)
    return d


def se_closure(d, root="java.se"):
    # java.base is always read (mandated); java.se only lists it as transitive from 24 on
    seen, stack = set(), [root, "java.base"]
    while stack:
        m = stack.pop()
        if m in seen:
            continue
        seen.add(m)
        stack += [r for r, t in d["req"].get(m, []) if t]
    return seen


def visible(d, f):  # member/type row in an unqualified-exported package
    return d["pkgs"].get((f[1], f[2])) == "U"


TOOL = {"jdk.compiler", "jdk.javadoc", "jdk.jshell", "jdk.jdi", "jdk.attach", "jdk.jconsole", "jdk.jartool"}
def nontool(mod, pkg):
    return mod.split(":")[-1] not in TOOL


def names(d, pred=lambda mod, pkg: True):
    """surface names per C5/C6: types, method names, non-constant fields incl. enum constants."""
    s = {}
    for f in d["T"]:
        if visible(d, f) and pred(f[1], f[2]):
            s[f[3]] = "type"
    for f in d["D"]:
        if visible(d, f) and pred(f[1], f[2]):
            s[f[3]] = "method"
    for f in d["F"]:
        if visible(d, f) and pred(f[1], f[2]) and f[4] == "N":
            s[f[3]] = "field"
    return s


def main():
    data = {r: load(r) for r in RELS}
    print("## per-release (unqualified-exported packages only)")
    print("| release | modules (all in ct.sym view) | modules with >=1 unqualified export | java.se closure | packages (unq. exported) | types | method names | fields non-constant | enum constants | fields constant (C6-excluded) | forRemoval types/methods/fields | preview types / preview-flagged items |")
    for r, d in data.items():
        vis = [f for f in d["T"] if visible(d, f)]
        dm = [f for f in d["D"] if visible(d, f)]
        fl = [f for f in d["F"] if visible(d, f)]
        nc = sum(1 for f in fl if f[5] == "FIELD" and f[4] == "N")
        ec = sum(1 for f in fl if f[5] == "ENUM_CONSTANT")
        cc = sum(1 for f in fl if f[4] == "Y")
        upk = [p for p, e in d["pkgs"].items() if e == "U"]
        if r == 8:
            nm, nmu, sec = "-", "-", "-"
        else:
            nm = len(d["mods"])
            nmu = len({m for (m, p), e in d["pkgs"].items() if e == "U"})
            sec = len(se_closure(d))
        fr = (sum(f[6] == "Y" for f in vis), sum(f[4] == "Y" for f in dm), sum(f[7] == "Y" for f in fl))
        pv_types = sum(f[7] == "Y" for f in vis)
        pv_all = pv_types + sum(f[6] == "Y" for f in dm) + sum(f[8] == "Y" for f in fl)
        print(f"| {r} | {nm} | {nmu} | {sec} | {len(upk)} | {len(vis)} | {len(dm)} | {nc} | {ec} | {cc} | {fr[0]}/{fr[1]}/{fr[2]} | {pv_types} / {pv_all} |")
        other = [(p, e) for (m, p), e in d["pkgs"].items() if e != "U"]
        if other:
            print(f"|   | not unqualified-exported: {other} |")

    print("\n## union")
    per = {r: names(d) for r, d in data.items()}
    union = {}
    for r in RELS:
        for n, k in per[r].items():
            union.setdefault(n, k)
    by = collections.Counter(union.values())
    print("union", len(union), dict(by))
    for r in RELS:
        print("release", r, len(per[r]), dict(collections.Counter(per[r].values())))
    removed = sorted(set(union) - set(per[27]))
    added = sorted(set(per[27]) - set(per[8]))
    print("removed (in some release, not 27):", len(removed), dict(collections.Counter(union[n] for n in removed)))
    print("added (in 27, not 8):", len(added), dict(collections.Counter(union[n] for n in added)))
    # removed broken down by last release present and by top package prefix
    last = collections.Counter()
    for n in removed:
        lr = max(r for r in RELS if n in per[r])
        last[lr] += 1
    print("removed by last release present:", dict(sorted(last.items())))
    # by the module (or 8 ct.sym group) of the last release containing it
    def owner(n):
        for r in reversed(RELS):
            if n in per[r]:
                d = data[r]
                for kind in ("T", "D", "F"):
                    pass
                return r
    pref = collections.Counter()
    for n in removed:
        pkg = n.split("#")[0].rsplit(".", 1)[0] if "#" in n else n.rsplit(".", 1)[0]
        pref[".".join(pkg.split(".")[:3])] += 1
    print("removed by package prefix (top 25):", pref.most_common(25))
    # examples: spread across prefixes
    ex, seenp = [], set()
    for n in removed:
        p = ".".join(n.split(".")[:3])
        if p not in seenp and len(ex) < 12:
            seenp.add(p); ex.append((n, union[n], [r for r in RELS if n in per[r]]))
    print("removed examples:")
    for e in ex:
        print("  ", e)
    # names present, removed, and not in 8 (came and went)
    cw = [n for n in removed if n not in per[8]]
    print("removed but not in 8 (came and went inside 11-25):", len(cw), cw[:10])
    # removed names outside java.se-era EE/CORBA
    eeprefix = ("javax.xml.ws", "javax.xml.bind", "javax.jws", "javax.xml.soap", "javax.activation",
                "org.omg", "javax.rmi.CORBA", "javax.activity", "javax.transaction", "javax.annotation",
                "com.sun.org.glassfish", "jdk.nashorn", "javax.xml.ws")
    ncorba = [n for n in removed if not n.startswith(eeprefix)]
    print("removed outside Java EE/CORBA/nashorn prefixes:", len(ncorba))
    ex2, seenp = [], set()
    for n in ncorba:
        p = ".".join(n.split(".")[:3])
        if p not in seenp and len(ex2) < 15:
            seenp.add(p); ex2.append((n, union[n], [r for r in RELS if n in per[r]]))
    for e in ex2:
        print("  ", e)
    with open(f"{OUT}/union.tsv", "w") as fo:
        for n in sorted(union):
            fo.write(f"{n}\t{union[n]}\t{','.join(str(r) for r in RELS if n in per[r])}\n")

    print("\n## union excluding tool modules", sorted(TOOL))
    pt = {r: names(d, nontool) for r, d in data.items()}
    ut = {}
    for r in RELS:
        for n, k in pt[r].items():
            ut.setdefault(n, k)
    print("union", len(ut), dict(collections.Counter(ut.values())))
    for r in RELS:
        print("release", r, len(pt[r]), dict(collections.Counter(pt[r].values())))
    rm = sorted(set(ut) - set(pt[27])); ad = sorted(set(pt[27]) - set(pt[8]))
    print("removed:", len(rm), dict(collections.Counter(ut[n] for n in rm)))
    print("added 27-not-8:", len(ad), dict(collections.Counter(ut[n] for n in ad)))
    last = collections.Counter(max(r for r in RELS if n in pt[r]) for n in rm)
    print("removed by last release present:", dict(sorted(last.items())))
    for pre in ("java.lang.", "java.io.", "java.util.", "java.net.", "java.security.", "javax.net.", "java.nio.", "sun.", "com.sun.management", "jdk.net"):
        xs = [n for n in rm if n.startswith(pre)]
        print("  removed", pre, len(xs), xs[:14])

    print("\n## item 4: modules outside java.se closure with >=1 unqualified export")
    allmods = collections.defaultdict(dict)
    for r in RELS[1:]:
        d = data[r]
        se = se_closure(d)
        for m in d["mods"]:
            if m in se:
                continue
            ups = sorted(p for (mm, p), e in d["pkgs"].items() if mm == m and e == "U")
            if ups:
                allmods[m][r] = ups
    for m in sorted(allmods):
        rs = sorted(allmods[m])
        pk = sorted(set(p for r in rs for p in allmods[m][r]))
        ntypes = {r: sum(1 for f in data[r]["T"] if f[1] == m and visible(data[r], f)) for r in rs}
        print(f"| {m} | {','.join(map(str, rs))} | {len(pk)} | {ntypes} | {', '.join(pk)} |")

    print("\n## item 4: release 8 packages outside the Java SE 8 spec (217 packages)")
    d8 = data[8]
    p8 = {p: m for (m, p), e in d8["pkgs"].items()}
    outside = sorted(p for p in p8 if p not in SE8)
    missing = sorted(SE8 - set(p8))
    print("release-8 packages:", len(p8), "in SE8 spec:", len(set(p8) & SE8), "outside:", len(outside), "spec packages absent:", missing)
    for p in outside:
        nt = sum(1 for f in d8["T"] if f[2] == p)
        print(f"| {p} | {p8[p]} | {nt} |")
    # which ct.sym groups hold SE8 packages
    print("SE8 packages by ct.sym group:", collections.Counter(p8[p] for p in p8 if p in SE8))


main()
