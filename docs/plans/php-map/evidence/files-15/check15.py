"""php-map slice 15 (check14.py with the group, check (4) extended to exclusions, and check (5)): the map's
group-15 bounds (run from the repository root with .venv/bin/python; pass the start commit's map as the first
argument, e.g. a `git show 221110b:maps/php.yaml` copy).
(1) every group-15 id is decided, mapped or excluded; (2) every exclusion glob of the map covers the ids
of one group only; (3) every id outside group 15 has the same disposition, labels or reason as in the
start map; (4) no entry or exclusion of the map keeps the seed marker (slice 15: the seed standard.abs is an
exclusion); (5) no surface id is unreviewed. Prints a line per check and exits 1 on any refusal."""
import sys
sys.path.insert(0, "build")
import yaml
from common import excluded_by, glob_covers, load_surface, surface_header

GROUPS = "docs/plans/php-map/evidence/class-groups.tsv"
group = dict(l.rstrip("\n").split("\t")[1::-1] for l in open(GROUPS) if l.strip() and not l.startswith("#"))
surface = load_surface("coverage/php-api-surface.txt")
surface = surface[0] if isinstance(surface, tuple) else surface
syms = list(surface.values()) if isinstance(surface, dict) else list(surface)
packages = surface_header("coverage/php-api-surface.txt")[1]


def disp(doc):
    mapped = {e["api"]: e for e in doc["entries"]}
    out = {}
    for s in syms:
        if s.id in mapped:
            out[s.id] = ("mapped", repr(mapped[s.id]))
        else:
            x = excluded_by(s, doc.get("exclusions") or [], packages)
            out[s.id] = ("excluded", x["reason"]) if x else ("unreviewed", "")
    return out


new, old = yaml.safe_load(open("maps/php.yaml")), yaml.safe_load(open(sys.argv[1]))
dn, do = disp(new), disp(old)
bad = 0
g15 = [s.id for s in syms if group.get(s.id) == "15"]
undecided = [i for i in g15 if dn[i][0] == "unreviewed"]
print(f"(1) group 15: {len(g15)} ids; mapped {sum(dn[i][0] == 'mapped' for i in g15)}, "
      f"excluded {sum(dn[i][0] == 'excluded' for i in g15)}, unreviewed {len(undecided)}")
bad += bool(undecided)
globs = [x["match"] for x in new["exclusions"] if any(c in x["match"] for c in "*?[")]
by_group = {}
for g in globs:
    gs = {group.get(s.id) for s in syms if glob_covers(g, s, packages)}
    if len(gs) != 1:
        print(f"(2) REFUSED {g}: covers ids of groups {sorted(map(str, gs))}")
        bad += 1
    for x in gs:
        by_group[x] = by_group.get(x, 0) + 1
print(f"(2) {len(globs)} globs, each walked over the whole surface; globs covering each group: {by_group}")
changed = [i for i in dn if group.get(i) != "15" and dn[i] != do[i]]
print(f"(3) ids outside group 15 whose disposition, labels or reason changed: {changed}")
bad += bool(changed)
seeds = [e["api"] for e in new["entries"] if "seed, provisional" in repr(e)]
seeds += [x["match"] for x in new["exclusions"] if "seed, provisional" in repr(x)]
print(f"(4) entries and exclusions with the seed marker, any group: {len(seeds)} {seeds}")
bad += bool(seeds)
unrev = [i for i in dn if dn[i][0] == "unreviewed"]
print(f"(5) surface ids unreviewed: {len(unrev)} of {len(dn)}")
bad += bool(unrev)
sys.exit(1 if bad else 0)
