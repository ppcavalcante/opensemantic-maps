"""php-map slice 15 (tally14.py with the group): group 15's ids per package, mapped and excluded, and the mapped labels
(run from the repository root with .venv/bin/python)."""
import collections, sys
sys.path.insert(0, "build")
import yaml
from common import excluded_by, labels_of, load_surface, surface_header
group = dict(l.rstrip("\n").split("\t")[1::-1] for l in open("docs/plans/php-map/evidence/class-groups.tsv") if l.strip())
surface = load_surface("coverage/php-api-surface.txt")
surface = surface[0] if isinstance(surface, tuple) else surface
packages = surface_header("coverage/php-api-surface.txt")[1]
doc = yaml.safe_load(open("maps/php.yaml"))
mapped = {e["api"]: e for e in doc["entries"]}
rows = collections.defaultdict(lambda: [0, 0, 0, collections.Counter()])
total_labels = collections.Counter()
for s in surface.values():
    if group.get(s.id) != "15":
        continue
    r = rows[s.pkg]
    r[0] += 1
    if s.id in mapped:
        r[1] += 1
        for lab in labels_of(mapped[s.id]):
            r[3][f"{lab['role']}/{lab['facet']}"] += 1
            total_labels[f"{lab['role']}/{lab['facet']}"] += 1
    elif excluded_by(s, doc["exclusions"], packages):
        r[2] += 1
for p in sorted(rows, key=lambda p: -rows[p][0]):
    n, m, x, labs = rows[p]
    print(f"| {p} | {n} | {m} | {x} | " + ", ".join(f"{k} {v}" for k, v in sorted(labs.items(), key=lambda kv: (-kv[1], kv[0]))) + " |")
print(f"| total | {sum(r[0] for r in rows.values())} | {sum(r[1] for r in rows.values())} | {sum(r[2] for r in rows.values())} | |")
print("labels", sum(total_labels.values()), dict(sorted(total_labels.items(), key=lambda kv: (-kv[1], kv[0]))))
two = [a for a, e in mapped.items() if group.get(a) == "15" and len(labels_of(e)) > 1]
print("entries with two labels", len(two), two)
ex = [x["match"] for x in doc["exclusions"] if group.get(x["match"]) == "15"]
gl = [x["match"] for x in doc["exclusions"] if any(c in x["match"] for c in "*?[") and any(
      group.get(i) == "15" for i in surface if __import__("fnmatch").fnmatchcase(i, x["match"]))]
print("exclusion lines: exact", len(ex), "globs", len(gl), gl)
