"""probe-6: per-entry found/extra of a variant against v0, and every oracle site
v0 found that the variant loses (with its source line). Same scoring as
tools/recall.py (forms, name groups, --scan read set, test files excluded).

    .venv/bin/python probe6/compare.py <variant> [<corpus> ...]
"""
import collections, json, os, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
sys.path.insert(0, str(ROOT / "tools"))
from common import labels_of, load_map, load_surface, name_groups  # noqa: E402
from recall import forms_for  # noqa: E402

DOC = load_map(ROOT / "maps/python.yaml")
SURFACE = load_surface(DOC["surface"])
ALIAS = {(a, k[2]): set(g) for k, g in name_groups(DOC, SURFACE).items() for a in g}


def score(d, c):
    oracle, checked = collections.defaultdict(set), set()
    for line in open(d / f"{c}.oracle.tsv"):
        sym, form, f, ln = line.rstrip("\n").split("\t")
        if sym == "#file":
            checked.add(f)
        elif not sym.startswith("#") and sym in SURFACE:
            oracle[(sym, form)].add((f, int(ln)))
    read = json.load(open(d / f"{c}.json"))["paths"]["scanned"]
    skipped = {f for f in checked if not any(p == f or p.endswith("/" + f) for p in read)}
    checked -= skipped
    points = collections.defaultdict(list)
    for line in open(d / f"{c}.poi.jsonl"):
        r = json.loads(line)
        w = r["where"]
        if w.get("test") or w["file"] not in checked:
            continue
        points[(r["labels"]["api"], r["labels"]["role"])].append((w["file"], w["line"], w.get("end_line") or w["line"]))
    out = {}
    for ent in DOC["entries"]:
        if "match" in ent:
            continue
        sym = SURFACE[ent["api"]]
        for lab in labels_of(ent):
            forms = forms_for(sym, lab["role"])
            want = {s for s in set().union(*(oracle[(sym.id, fm)] for fm in forms)) if s[0] not in skipped}
            grp = ALIAS.get((sym.id, lab["role"]), {sym.id})
            pts = [p for a in grp for p in points[(a, lab["role"])]]
            covered = {s for s in want if any(p[0] == s[0] and p[1] <= s[1] <= p[2] for p in pts)}
            gwant = set().union(*(oracle[(a, fm)] for a in grp for fm in forms))
            own = points[(sym.id, lab["role"])]
            extra = {p for p in own if not any(p[0] == s[0] and p[1] <= s[1] <= p[2] for s in gwant)}
            out[(sym.id, lab["role"])] = (len(want), covered, extra)
    return out


def src(c, f, ln):
    try:
        return (ROOT / "corpus" / c / f).read_text().splitlines()[ln - 1].strip()
    except (OSError, IndexError):
        return "?"


def main():
    v, b = sys.argv[1], os.environ.get("BASE", "v0")
    for c in sys.argv[2:] or ["pip", "borg"]:
        base, var = score(ROOT / "probe6/out" / b, c), score(ROOT / "probe6/out" / v, c)
        print(f"== {c}: {v} vs {b} — entries whose found or extra changed")
        print(f"{'api':44} {'role':10} {'oracle':>6} {'found':>11} {'extra':>11}")
        lost = []
        for k in sorted(base):
            (n, cb, xb), (_, cv, xv) = base[k], var[k]
            if len(cb) != len(cv) or len(xb) != len(xv):
                print(f"{k[0]:44} {k[1]:10} {n:6} {len(cb):5}->{len(cv):<5} {len(xb):5}->{len(xv):<5}")
            lost += [(k, s) for s in sorted(cb - cv)]
        print(f"-- lost true sites: {len(lost)}")
        for (api, role), (f, ln) in lost:
            print(f"   {api} [{role}] {f}:{ln}  | {src(c, f, ln)}")


if __name__ == "__main__":
    main()
