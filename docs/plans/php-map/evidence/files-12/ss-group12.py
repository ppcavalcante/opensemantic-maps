"""php-map slice 12: the +overlay source-sink functions of both corpora that hold a group-12 point,
with those points' apis and roles (run from the repository root after make regress-php)."""
import json
g12 = {l.split("\t")[1].strip() for l in open("docs/plans/php-map/evidence/class-groups.tsv") if l.split("\t")[0] == "12"}
n = 0
for c in ("freshrss", "cacti"):
    for l in open(f"scan-results/php-map/regress/{c}/source-sink-overlay.jsonl"):
        r = json.loads(l)
        p = sorted({(x["api"], x["role"], x["facet"]) for x in r["points"] if x["api"] in g12})
        if p:
            n += 1
            print(c, f"{r['file']}:{r['function_line']}", r["function"], " ".join(f"{a} {ro}/{f}" for a, ro, f in p))
print(n, "functions")
