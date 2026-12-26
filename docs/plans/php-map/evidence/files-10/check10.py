"""php-map slice 10: the map's group-10 bounds (run from the repository root with .venv/bin/python;
pass the start commit's map as the first argument, e.g. a `git show 4dfb5f0:maps/php.yaml` copy).
(1) every group-10 id is decided, mapped or excluded; (2) every exclusion glob of the map covers the ids
of one group only; (3) every id outside group 10 has the same disposition,
labels or reason as in the start map, but the reasons of language.exit (C143 (1)) and, from fix round 1,
standard.fprintf and standard.vfprintf (slice-10.md, Fix round 1): each still excluded; (4) no group-10 entry
keeps the seed marker. Prints a line per check and exits 1 on any refusal."""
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
g10 = [s.id for s in syms if group.get(s.id) == "10"]
undecided = [i for i in g10 if dn[i][0] == "unreviewed"]
print(f"(1) group 10: {len(g10)} ids; mapped {sum(dn[i][0] == 'mapped' for i in g10)}, "
      f"excluded {sum(dn[i][0] == 'excluded' for i in g10)}, unreviewed {len(undecided)}")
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
changed = [i for i in dn if group.get(i) != "10" and dn[i] != do[i]]
print(f"(3) ids outside group 10 whose disposition, labels or reason changed: {changed}")
TEXT_ONLY = {"language.exit", "standard.fprintf", "standard.vfprintf"}
bad += any(i not in TEXT_ONLY or dn[i][0] != do[i][0] or dn[i][0] != "excluded" for i in changed)
seeds = [e["api"] for e in new["entries"] if group.get(e["api"]) == "10" and "seed, provisional" in repr(e)]
print(f"(4) group-10 entries with the seed marker: {len(seeds)}")
bad += bool(seeds)
sys.exit(1 if bad else 0)
