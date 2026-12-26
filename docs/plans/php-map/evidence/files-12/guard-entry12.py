#!/usr/bin/env python3
"""php-map slice 12, fix round 1 (judgement call 12): what labelling the LDAP binds guard/authn
changes in tools/compose.py's one guard query, entrypoint-guard (q_entrypoint_guard), per corpus.

Usage (from the repository root): python3 guard-entry12.py <name> <poi.jsonl> [...]
For each corpus: the ldap bind sites (guard points whose api is ldap.*), the functions holding
them, the entrypoint functions and their apis, the functions holding both, and entrypoint-guard's
function count as classified and with the ldap guard points removed (+overlay, as the regress's
default, and --map-only). Refuses a records file with no points."""
import argparse, sys, types
sys.path.insert(0, "tools")
import compose

ap = argparse.ArgumentParser()
ap.add_argument("pairs", nargs="+")
a = ap.parse_args()
if len(a.pairs) % 2:
    sys.exit("error: give <name> <poi.jsonl> pairs")
q = types.SimpleNamespace(facet=None, all_sources=False)
for name, path in zip(a.pairs[::2], a.pairs[1::2]):
    for map_only in (False, True):
        pts = compose.load(path, False, map_only)
        if not pts:
            sys.exit(f"error: {path}: no points")
        tag = f"{name} {'map' if map_only else '+overlay'}"
        g = compose.by_function(pts)
        ldap_guard = [r for r in pts if compose.role(r) == "guard" and r["labels"]["api"].startswith("ldap.")]
        binds = sorted({(r["where"]["file"], r["where"]["line"], r["labels"]["api"]) for r in ldap_guard})
        bind_fns = {k for k, rs in g.items() if any(r in ldap_guard for r in rs)}
        ep_fns = {k: sorted({r["labels"]["api"] for r in rs if compose.role(r) == "entrypoint"}) for k, rs in g.items()}
        ep_fns = {k: v for k, v in ep_fns.items() if v}
        both = bind_fns & set(ep_fns)
        with_ = len(compose.q_entrypoint_guard(g, q))
        g2 = compose.by_function([r for r in pts if r not in ldap_guard])
        without = len(compose.q_entrypoint_guard(g2, q))
        print(f"{tag}: ldap guard points {len(binds)} in {len(bind_fns)} functions; entrypoint functions {len(ep_fns)}; holding both {len(both)}; entrypoint-guard {with_} as classified, {without} without the ldap guard points")
        for f, l, api in binds:
            print(f"  bind {f}:{l} {api}")
        for k in sorted(bind_fns):
            print(f"  bind function {k[0]}:{k[2]} {k[1]}")
        for k, v in sorted(ep_fns.items()):
            print(f"  entrypoint function {k[0]}:{k[2]} {k[1]}: {', '.join(v)}")
