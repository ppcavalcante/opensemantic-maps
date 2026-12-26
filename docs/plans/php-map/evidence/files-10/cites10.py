"""php-map slice 10: every `<map>.yaml L<n>` a group-10 note or reason (and language.exit's) cites,
with the api or match on the cited line, so a wrong line shows (run from the repository root)."""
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
    if group.get(e["api"]) == "10":
        texts += [r.get("note", "") for r in e.get("roles", [e])]
for x in doc["exclusions"]:
    if x["match"] == "language.exit" or group.get(x["match"]) == "10" or any(
            group.get(i) == "10" for i in [x["match"]]):
        texts.append(x["reason"])
texts += [x["reason"] for x in doc["exclusions"] if "*" in x["match"] and x["match"].split(".")[0] in
          ("io", "zip", "zlib", "bz2", "fileinfo", "Phar", "SPL", "standard")]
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
