#!/usr/bin/env python3
"""php-map slice 14 (judgement calls 4 and 7): what group 14's sanitizer points (preg_match and
json_validate, sanitizer/allowlist) change in tools/compose.py's sink-sanitizer query
(q_sink_sanitizer: any sanitizer facet clears a function), per corpus: the points and the functions
holding them, and sink-sanitizer's function count as classified, without preg_match's points, and
without both (+overlay, the regress's default, and --map-only). Lists the functions only
preg_match's points clear.

Usage (from the repository root): python3 sanitizer14.py <name> <poi.jsonl> [...]
Refuses a records file with no points."""
import argparse, sys, types
sys.path.insert(0, "tools")
import compose

ap = argparse.ArgumentParser()
ap.add_argument("pairs", nargs="+")
a = ap.parse_args()
if len(a.pairs) % 2:
    sys.exit("error: give <name> <poi.jsonl> pairs")
q = types.SimpleNamespace(facet=None, all_sources=False)
key = lambda k: f"{k[0]}:{k[2]} {k[1]}"
for name, path in zip(a.pairs[::2], a.pairs[1::2]):
    for map_only in (False, True):
        pts = compose.load(path, False, map_only)
        if not pts:
            sys.exit(f"error: {path}: no points")
        tag = f"{name} {'map' if map_only else '+overlay'}"
        pm = {id(r) for r in pts if compose.role(r) == "sanitizer" and r["labels"]["api"] == "pcre.preg_match"}
        jv = {id(r) for r in pts if compose.role(r) == "sanitizer" and r["labels"]["api"] == "json.json_validate"}
        g = compose.by_function(pts)
        fpm = {k for k, rs in g.items() if any(id(r) in pm for r in rs)}
        sink_fns = {k for k, rs in g.items() if any(compose.role(r) == "sink" for r in rs)}
        w = {k for k, _ in compose.q_sink_sanitizer(g, q)}
        wo_pm = {k for k, _ in compose.q_sink_sanitizer(compose.by_function([r for r in pts if id(r) not in pm]), q)}
        wo_both = {k for k, _ in compose.q_sink_sanitizer(compose.by_function([r for r in pts if id(r) not in pm | jv]), q)}
        print(f"{tag}: preg_match points {len(pm)} in {len(fpm)} functions, {len(fpm & sink_fns)} of them holding a sink; "
              f"json_validate points {len(jv)}; sink functions {len(sink_fns)}; sink-sanitizer {len(w)} as classified, "
              f"{len(wo_pm)} without preg_match's points, {len(wo_both)} without both; cleared only by preg_match {len(wo_pm - w)}")
        if not map_only:
            for k in sorted(wo_pm - w):
                sinks = sorted({f"{r['where']['line']} {r['labels']['api']} {r['labels']['facet']}" for r in g[k] if compose.role(r) == "sink"},
                               key=lambda s: int(s.split()[0]))
                print(f"  cleared by preg_match: {key(k)}: " + ", ".join(sinks))
