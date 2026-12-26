"""probe 2: union of linux items over 3.10-3.15 vs the committed surface"""
import collections, json, os, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 5))
VERS = ["3.10", "3.11", "3.12", "3.13", "3.14", "3.15"]
per = {v: json.load(open(f"/tmp/sg-probe/items-{v}-linux.json"))["items"] for v in VERS}
committed = {}
for line in open(f"{REPO}/coverage/python-api-surface.txt", encoding="utf-8"):
    if line.startswith("#") or not line.strip():
        continue
    f = line.rstrip("\n").split("\t")
    committed[f[0]] = (f[1], f[4])
union = set().union(*per.values())
new = sorted(union - committed.keys())
print(f"committed {len(committed)}; union over versions {len(union)}; new {len(new)}")
earlier = VERS[:4]
cls = {"a": [], "b": [], "c": []}
for i in new:
    in_ = {v for v in VERS if i in per[v]}
    if in_ == {"3.15"}:
        cls["a"].append(i)
    elif "3.14" not in in_ and in_ & set(earlier):
        cls["b"].append(i)
    else:
        cls["c"].append(i)
top = lambda i: i.split(".")[0]
for k, ids in cls.items():
    print(f"\n== class ({k}): {len(ids)}")
    print("  top modules:", collections.Counter(map(top, ids)).most_common(15))
    kinds = collections.Counter(per[max(v for v in VERS if i in per[v])][i]["kind"] for i in ids)
    print("  kinds:", dict(kinds))
    step = max(1, len(ids) // 20)
    print("  examples:", ids[::step][:20])
    if k == "b":   # which version did each disappear after?
        last = collections.Counter(max(v for v in earlier if i in per[v]) for i in ids)
        print("  last version present:", dict(sorted(last.items())))
        # did the item's module survive to 3.14?
        live14 = {i.rsplit(".", 1)[0] for i in per["3.14"]} | {top(i) for i in per["3.14"]}
        mods14 = set(json.load(open("/tmp/sg-probe/items-3.14-linux.json"))["items"])
    if k == "c":
        for i in ids[:40]:
            print("   c:", i, {v: per[v][i]["kind"] for v in VERS if i in per[v]})
for want in ["ssl.wrap_socket", "ssl.match_hostname", "urllib.request.URLopener",
             "urllib.request.FancyURLopener", "importlib.abc.ResourceReader"]:
    c = next((k for k, ids in cls.items() if want in ids), None)
    print(f"{want}: class {c}; present in", [v for v in VERS if want in per[v]], per[VERS[0]].get(want, {}).get("kind"))
# 3.14 linux ids not in the committed surface (should be 0) and committed ids missing from 3.14 linux build
c14 = set(per["3.14"]) - committed.keys()
print("\n3.14-linux ids not in committed:", len(c14), sorted(c14)[:10])
lin = {i for i, (k, d) in committed.items() if "linux" in d and "removed=" not in d}
print("committed linux live ids not in 3.14-linux build:", len(lin - set(per["3.14"])), sorted(lin - set(per["3.14"]))[:10])
# kind differs between versions for one id
diff = {i: {v: per[v][i]["kind"] for v in VERS if i in per[v]} for i in union}
diff = {i: d for i, d in diff.items() if len(set(d.values())) > 1}
print("\nids whose kind differs between versions:", len(diff))
for i in sorted(diff)[:40]:
    print("  ", i, diff[i])
# kind in committed vs 3.15 / versions
kd = [(i, committed[i][0], {v: per[v][i]["kind"] for v in VERS if i in per[v]}) for i in union & committed.keys()
      if any(per[v].get(i, {}).get("kind", committed[i][0]) != committed[i][0] for v in VERS)]
print("\nids already committed whose kind differs in some version:", len(kd))
for x in kd[:30]:
    print("  ", x)
# committed ids that vanish in 3.15 (removed in 3.15)
gone15 = sorted(set(per["3.14"]) - set(per["3.15"]))
print("\nin 3.14 but not 3.15 (would be removed=3.15):", len(gone15), collections.Counter(map(top, gone15)).most_common(10), gone15[:15])
json.dump(cls, open("/tmp/sg-probe/union-classes.json", "w"), indent=0)
