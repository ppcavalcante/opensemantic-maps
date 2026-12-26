"""php-map slice 13: every `<map>.yaml L<n>` a group-13 note or reason cites, with the api or match
on the cited line, so a wrong line shows (cites12.py with the group and without slice 12's glob
reasons: group 13 has no glob; run from the repository root)."""
import re, sys, yaml
group = dict(l.rstrip("\n").split("\t")[1::-1] for l in open("docs/plans/php-map/evidence/class-groups.tsv") if l.strip())
doc = yaml.safe_load(open("maps/php.yaml"))
lines = {}
def line(m, n):
    if m not in lines:
        lines[m] = open(f"maps/{m}").read().split("\n")
    t = lines[m][n - 1]
    k = re.search(r"\{(?:api|match): '?([^,']+)", t)
    return k.group(1) if k else "?"
texts = []
for e in doc["entries"]:
    if group.get(e["api"]) == "13":
        texts += [r.get("note", "") for r in e.get("roles", [e])]
for x in doc["exclusions"]:
    if group.get(x["match"]) == "13":
        texts.append(x["reason"])
seen, bad = set(), 0
for t in texts:
    for m in re.finditer(r"([\w./:]+(?: and [\w./:]+)?)[^,;()]*?, ([\w-]+\.yaml) L(\d+)(?:(?: and |-)L(\d+))?", t):
        names, mp = m.group(1), m.group(2)
        for n in filter(None, (m.group(3), m.group(4))):
            got = line(mp, int(n))
            key = (names, mp, n, got)
            if key in seen:
                continue
            seen.add(key)
            ok = any(got.endswith(w.split(".")[-1]) or w in got or got.split(".")[-1] in w for w in names.split(" and "))
            print(("ok  " if ok else "?   ") + f"{names} -> {mp} L{n}: {got}")
            bad += not ok
print(f"{len(seen)} distinct citations, {bad} to read by hand")
