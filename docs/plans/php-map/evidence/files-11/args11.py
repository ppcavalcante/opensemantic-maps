"""php-map slice 11: each group-11 entry's `args` against its stub signature (args10.py, with a
namespaced class or function keyed by its last name segment, as stub-params.php prints it).

Usage: .venv/bin/python args11.py maps/php.yaml class-groups.tsv stub-params.tsv
For every group-11 entry (and every role of a `roles:` entry) that has `args`, prints the api,
the role, each index with the parameter name every stub declaration gives it, and the note's
first 110 characters, for a reader to judge; an index past every declaration's last parameter
(no variadic) prints MISSING and makes the exit 1. The judgement itself is the reader's
(slice-11.md, Checks run here)."""
import sys, yaml
m = yaml.safe_load(open(sys.argv[1]))
g11 = {l.split("\t")[1].strip() for l in open(sys.argv[2]) if l.split("\t")[0] == "11"}
sig = {}
for l in open(sys.argv[3]):
    d, k, ps = l.rstrip("\n").split("\t")
    sig.setdefault(f"{d}.{k}", []).append(ps.split(",") if ps else [])
bad = checked = 0
for e in m["entries"]:
    if e["api"] not in g11:
        continue
    roles = e.get("roles") or [e]
    for r in roles:
        if "args" not in r:
            continue
        checked += 1
        pkg, rest = e["api"].split(".", 1)
        key = pkg + "." + rest.split(".", 1)[0].rsplit("\\", 1)[-1] + ("." + rest.split(".", 1)[1] if "." in rest else "")
        decls = sig.get(key) or sig.get(key + ".__construct")  # a class entry: its constructor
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
