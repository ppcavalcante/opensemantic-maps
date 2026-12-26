#!/usr/bin/env python3
"""php-map slice 14 (judgement calls 1-3): what group 14's sink points (deserialize, file-read, file-write,
code-eval, template-render and reflection, sinks13.py with the group) change in tools/compose.py's sink queries,
per corpus: the functions holding one, and sink-sanitizer's and source-sink's function counts as
classified, without group 14's sink points, and without json_decode's only (+overlay, the regress's default, and --map-only).

Usage (from the repository root): python3 sinks14.py <class-groups.tsv> <name> <poi.jsonl> [...]
Refuses a records file with no points and a groups file with no group-14 id."""
import argparse, sys, types
sys.path.insert(0, "tools")
import compose

ap = argparse.ArgumentParser()
ap.add_argument("groups")
ap.add_argument("pairs", nargs="+")
a = ap.parse_args()
if len(a.pairs) % 2:
    sys.exit("error: give <name> <poi.jsonl> pairs")
g14 = set()
for l in open(a.groups, encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    if f[0] == "14":
        g14.add(f[1])
if not g14:
    sys.exit("error: no group-14 id in " + a.groups)
q = types.SimpleNamespace(facet=None, all_sources=False)
key = lambda k: f"{k[0]}:{k[2]} {k[1]}"
for name, path in zip(a.pairs[::2], a.pairs[1::2]):
    for map_only in (False, True):
        pts = compose.load(path, False, map_only)
        if not pts:
            sys.exit(f"error: {path}: no points")
        tag = f"{name} {'map' if map_only else '+overlay'}"
        mine = [r for r in pts if compose.role(r) == "sink" and r["labels"]["api"] in g14]
        ids = {id(r) for r in mine}
        rest = [r for r in pts if id(r) not in ids]
        g, h = compose.by_function(pts), compose.by_function(rest)
        jd = {id(r) for r in mine if r["labels"]["api"] == "json.json_decode"}
        hj = compose.by_function([r for r in pts if id(r) not in jd])
        fns = sorted({k for k, rs in g.items() if any(id(r) in ids for r in rs)})
        out = {}
        for qn, fn in (("sink-sanitizer", compose.q_sink_sanitizer), ("source-sink", compose.q_source_sink)):
            w = {k for k, _ in fn(g, q)}
            wo = {k for k, _ in fn(h, q)}
            wj = {k for k, _ in fn(hj, q)}
            out[qn] = (len(w), len(wo), sorted(w - wo), len(wj), sorted(w - wj))
        print(f"{tag}: group-14 sink points {len(mine)} in {len(fns)} functions (json_decode's {len(jd)}); "
              + "; ".join(f"{qn} {w} as classified, {wo} without them, only through them {len(d)}; {wj} without json_decode's, only through them {len(dj)}"
                          for qn, (w, wo, d, wj, dj) in out.items()))
        ss = {x for x, _ in compose.q_sink_sanitizer(g, q)}
        for k in fns:
            apis = sorted({f"{r['where']['line']} {r['labels']['api']} {r['labels']['facet']}"
                           for r in g[k] if id(r) in ids}, key=lambda s: int(s.split()[0]))
            onss = "on sink-sanitizer" if k in ss else "not on sink-sanitizer"
            print(f"  {key(k)} [{onss}]: " + ", ".join(apis))
        for qn, (_, _, d, _, dj) in out.items():
            for k in d:
                print(f"  only through them, {qn}: {key(k)}" + (" (json_decode's)" if k in dj else ""))
