#!/usr/bin/env python3
"""php-map slice 15 (judgement call 5, as slice 14's preg-cleared14.py): the functions group 15's
sanitizer/type-coerce points alone take off sink-sanitizer (+overlay), on the records files-15/cost15.py
reads (slice 14's witness regress plus the scratch scan of group 15's entries), each with its coerce lines
and its sink lines. Then the same for addslashes.
Usage (from the repository root): python3 cleared15.py <name> <base poi.jsonl> <alt poi.jsonl> [...]
Refuses a records file with no points."""
import sys, types
sys.path.insert(0, "tools")
sys.path.insert(0, "docs/plans/php-map/evidence/files-15")
import compose
from cost15 import cat

p = sys.argv[1:]
if not p or len(p) % 3:
    sys.exit(__doc__)
q = types.SimpleNamespace(facet=None, all_sources=False)
for i in range(0, len(p), 3):
    name, bp, ap = p[i:i + 3]
    base, alt = compose.load(bp, False), compose.load(ap, False)
    if not base or not alt:
        sys.exit("error: no points")
    keep = [r for r in alt if cat(r) in ("coerce", "addsl", "san15", "sink15", "other15")]
    pts = base + keep
    g = compose.by_function(pts)
    full = {k for k, _ in compose.q_sink_sanitizer(g, q)}
    for which in ("coerce", "addsl"):
        wo = {k for k, _ in compose.q_sink_sanitizer(compose.by_function([r for r in pts if cat(r) != which or r in base]), q)}
        got = sorted(wo - full)
        for k in got:
            print(f"== {name} {which} {k[0]}:{k[2]} {k[1]}")
            for r in sorted(g[k], key=lambda r: r["where"]["line"]):
                if r in keep and cat(r) == which:
                    print(f"  {which} {r['where']['line']} {r['labels']['api']} {r['code'].strip()[:150]}")
                elif compose.role(r) == "sink":
                    print(f"  sink {r['where']['line']} {r['labels']['api']} {r['labels']['facet']}")
        print(f"{name}: {len(got)} functions cleared only by {which}")
