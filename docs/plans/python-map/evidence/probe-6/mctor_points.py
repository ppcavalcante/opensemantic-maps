"""probe-6: points of a variant that a method-constructor branch produced (a `$R`
binding), per entry, split into true (an oracle site of that api on the line
span) and extra. Usage: probe6/mctor_points.py <variant> [corpus ...]"""
import collections, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
v = sys.argv[1]
for c in sys.argv[2:] or ["pip", "borg"]:
    d = ROOT / "probe6/out" / v
    sites = collections.defaultdict(set)
    for line in open(d / f"{c}.oracle.tsv"):
        sym, form, f, ln = line.rstrip("\n").split("\t")
        if not sym.startswith("#"):
            sites[(sym, f)].add(int(ln))
    tally = collections.Counter()
    for line in open(d / f"{c}.poi.jsonl"):
        r = json.loads(line)
        b = r.get("bindings") or {}
        if "$R" not in b or r["where"].get("test"):
            continue
        w, api = r["where"], r["labels"]["api"]
        hit = any(w["line"] <= s <= (w.get("end_line") or w["line"]) for s in sites[(api, w["file"])])
        tally[(api, "true" if hit else "extra")] += 1
    print(f"== {c} ({v}): points with a $R binding")
    for (api, k), n in sorted(tally.items()):
        print(f"   {api:40} {k:5} {n}")
