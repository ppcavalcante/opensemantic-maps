#!/usr/bin/env python3
"""php-map slice 13 (judgement calls 3 and 6): what group 13's sink points (sink/file-read and
sink/file-write, all openssl, hash and the file digests) change in tools/compose.py's sink queries,
per corpus: the functions holding one, and sink-sanitizer's and source-sink's function counts as
classified and without group 13's sink points (+overlay, the regress's default, and --map-only).

Usage (from the repository root): python3 sinks13.py <class-groups.tsv> <name> <poi.jsonl> [...]
Refuses a records file with no points and a groups file with no group-13 id."""
import argparse, sys, types
sys.path.insert(0, "tools")
import compose

ap = argparse.ArgumentParser()
ap.add_argument("groups")
ap.add_argument("pairs", nargs="+")
a = ap.parse_args()
if len(a.pairs) % 2:
    sys.exit("error: give <name> <poi.jsonl> pairs")
g13 = set()
for l in open(a.groups, encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    if f[0] == "13":
        g13.add(f[1])
if not g13:
    sys.exit("error: no group-13 id in " + a.groups)
q = types.SimpleNamespace(facet=None, all_sources=False)
key = lambda k: f"{k[0]}:{k[2]} {k[1]}"
for name, path in zip(a.pairs[::2], a.pairs[1::2]):
    for map_only in (False, True):
        pts = compose.load(path, False, map_only)
        if not pts:
            sys.exit(f"error: {path}: no points")
        tag = f"{name} {'map' if map_only else '+overlay'}"
        mine = [r for r in pts if compose.role(r) == "sink" and r["labels"]["api"] in g13]
        ids = {id(r) for r in mine}
        rest = [r for r in pts if id(r) not in ids]
        g, h = compose.by_function(pts), compose.by_function(rest)
        fns = sorted({k for k, rs in g.items() if any(id(r) in ids for r in rs)})
        out = {}
        for qn, fn in (("sink-sanitizer", compose.q_sink_sanitizer), ("source-sink", compose.q_source_sink)):
            w = {k for k, _ in fn(g, q)}
            wo = {k for k, _ in fn(h, q)}
            out[qn] = (len(w), len(wo), sorted(w - wo))
        print(f"{tag}: group-13 sink points {len(mine)} in {len(fns)} functions; "
              + "; ".join(f"{qn} {w} as classified, {wo} without them, only through them {len(d)}"
                          for qn, (w, wo, d) in out.items()))
        for k in fns:
            apis = sorted({f"{r['where']['line']} {r['labels']['api']} {r['labels']['facet']}"
                           for r in g[k] if id(r) in ids}, key=lambda s: int(s.split()[0]))
            onss = "on sink-sanitizer" if k in {x for x, _ in compose.q_sink_sanitizer(g, q)} else "not on sink-sanitizer"
            print(f"  {key(k)} [{onss}]: " + ", ".join(apis))
        for qn, (_, _, d) in out.items():
            for k in d:
                print(f"  only through them, {qn}: {key(k)}")
