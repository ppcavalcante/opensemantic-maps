"""php-map slice 15 (unprobed14.py with the group; unprobed13.py with the group): every group-15 mapped note that cites no files-15 output, and so
rests on the stub or on precedent (minor 3). Run from the repository root:
  .venv/bin/python docs/plans/php-map/evidence/files-15/unprobed15.py maps/php.yaml docs/plans/php-map/evidence/class-groups.tsv
Prints each api, role/facet and note start; the last line counts them. Refuses an empty group."""
import re, sys, yaml
g15 = {l.split("\t")[1].strip() for l in open(sys.argv[2]) if l.split("\t")[0] == "15"}
if not g15:
    sys.exit("no group-15 id")
m = yaml.safe_load(open(sys.argv[1]))
n = 0
for e in m["entries"]:
    if e["api"] not in g15:
        continue
    for r in e.get("roles", [e]):
        note = r.get("note", "")
        if re.search(r"files-15/[\w-]+\.out|stub's documentation", note):
            continue
        n += 1
        print(f"{e['api']}\t{r['role']}/{r['facet']}\t{note[:110]}")
print(f"{n} notes cite no files-15 output and do not say they rest on the stub")
