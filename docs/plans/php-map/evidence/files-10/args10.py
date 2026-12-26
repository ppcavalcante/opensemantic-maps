"""php-map slice 10, fix round 1: each group-10 entry's `args` against its stub signature.

Usage: .venv/bin/python args10.py maps/php.yaml class-groups.tsv stub-params.tsv
For every group-10 entry (and every role of a `roles:` entry) that has `args`, prints the api,
the role, each index with the parameter name every stub declaration gives it, and the note's
first 110 characters, for a reader to judge; an index past every declaration's last parameter
(no variadic) prints MISSING and makes the exit 1. The judgement itself is the reader's
(slice-10.md, Fix round 1)."""
import sys, yaml
m = yaml.safe_load(open(sys.argv[1]))
g10 = {l.split("\t")[1].strip() for l in open(sys.argv[2]) if l.split("\t")[0] == "10"}
sig = {}
for l in open(sys.argv[3]):
    d, k, ps = l.rstrip("\n").split("\t")
    sig.setdefault(f"{d}.{k}", []).append(ps.split(",") if ps else [])
bad = checked = 0
for e in m["entries"]:
    if e["api"] not in g10:
        continue
    roles = e.get("roles") or [e]
    for r in roles:
        if "args" not in r:
            continue
        checked += 1
        decls = sig.get(e["api"]) or sig.get(e["api"] + ".__construct")  # a class entry: its constructor
        if decls is None:
            print(f"NOSIG {e['api']}"); bad += 1; continue
        cols = []
        for i in r["args"]:
            names = sorted({(p[i] if i < len(p) else ("MISSING" if not (p and p[-1].startswith("..."))
                                                         else p[-1])) for p in decls})
            if "MISSING" in names: bad += 1
            cols.append(f"{i}={'|'.join(names)}")
        print(f"{e['api']}\t{r['role']}/{r['facet']}\t{' '.join(cols)}\t{(r.get('note') or e.get('note') or '')[:110]}")
print(f"checked {checked} args lists, {bad} missing", file=sys.stderr)
sys.exit(1 if bad else 0)
