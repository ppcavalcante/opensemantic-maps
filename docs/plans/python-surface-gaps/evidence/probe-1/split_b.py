"""probe 2b: split class (b) into removed-from-live-module / removed-module / re-homed (id became an alias or private)"""
import collections, json, sys, os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 5))
sys.path.insert(0, os.path.join(REPO, "build")); sys.path.insert(0, os.path.join(REPO, "tools", "oracle", "python"))
import surface_python as sp
VERS = ["3.10", "3.11", "3.12", "3.13", "3.14", "3.15"]
per = {v: json.load(open(f"/tmp/sg-probe/items-{v}-linux.json"))["items"] for v in VERS}
cls = json.load(open("/tmp/sg-probe/union-classes.json"))
versions = sp.read_versions(); governed = sp.stub_modules(versions)
live14 = {m for m, e in governed.items() if versions[e][0] <= (3, 14) and (versions[e][1] is None or versions[e][1] >= (3, 14))}
alias14 = {a: i for i, it in per["3.14"].items() for a in it["aliases"]}
committed_ids = {l.split("\t")[0] for l in open(f"{REPO}/coverage/python-api-surface.txt") if not l.startswith("#")}
alias_committed = {}
for l in open(f"{REPO}/coverage/python-api-surface.txt"):
    if l.startswith("#"): continue
    f = l.rstrip("\n").split("\t")
    for kv in f[4].split(";"):
        if kv.startswith("aliases="):
            for a in kv[8:].split(","): alias_committed[a] = f[0]
def owner(i):
    parts = i.split(".")
    return next((".".join(parts[:k]) for k in range(len(parts) - 1, 0, -1) if ".".join(parts[:k]) in governed), None)
buckets = collections.defaultdict(list)
for i in cls["b"]:
    m = owner(i)
    if i in alias14 or i in alias_committed:
        buckets["re-homed: id is an alias of another item at 3.14"].append((i, alias14.get(i) or alias_committed.get(i)))
    elif sp._private(i):
        buckets["private reachable class/member (Q17) not reached at 3.14"].append((i, None))
    elif m in live14:
        buckets["member/name removed from a module live at 3.14"].append((i, None))
    else:
        buckets["in a module removed before 3.14 (earlier than its last version)"].append((i, m))
for k, v in buckets.items():
    print(f"\n{k}: {len(v)}")
    print("  top:", collections.Counter(x[0].split(".")[0] for x in v).most_common(10))
    print("  e.g.", v[:12])
json.dump({k: v for k, v in buckets.items()}, open("/tmp/sg-probe/class-b-split.json", "w"), indent=0)
