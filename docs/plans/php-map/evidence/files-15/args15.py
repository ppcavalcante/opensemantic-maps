"""php-map slice 15: each group-15 entry's `args` against its stub signature (args14.py, unchanged but the group; args12.py, unchanged but the group: args11.py, with one
change: a parameter the stub declares twice, once per PHP version range, as pg_query's `$connection`
(optional to 7.4, required from 8.0), counts once, at its first position; and a class that declares no constructor takes its first
base's (slice 14: the first base that declares one), as `bases=` in coverage/php-api-surface.txt gives it).

Usage: .venv/bin/python args15.py maps/php.yaml class-groups.tsv stub-params.tsv
For every group-15 entry (and every role of a `roles:` entry) that has `args`, prints the api,
the role, each index with the parameter name every stub declaration gives it, and the note's
first 110 characters, for a reader to judge; an index past every declaration's last parameter
(no variadic) prints MISSING and makes the exit 1. The judgement itself is the reader's
(slice-13.md, Checks run here)."""
import sys, yaml
m = yaml.safe_load(open(sys.argv[1]))
g15 = {l.split("\t")[1].strip() for l in open(sys.argv[2]) if l.split("\t")[0] == "15"}
sig = {}
for l in open(sys.argv[3]):
    d, k, ps = l.rstrip("\n").split("\t")
    names = list(dict.fromkeys(ps.split(","))) if ps else []   # a name the stub declares twice, once per
    sig.setdefault(f"{d}.{k}", []).append(names)                # PHP version range, counts once (slice 12)
bases = {}
for l in open("coverage/php-api-surface.txt"):
    f = l.rstrip("\n").split("\t")
    if len(f) == 5 and f[1] == "class":
        for kv in f[4].split(";"):
            if kv.startswith("bases="):
                bases[f[0]] = kv[6:].split(",")       # slice 14: every base, in order
bad = checked = 0
for e in m["entries"]:
    if e["api"] not in g15:
        continue
    roles = e.get("roles") or [e]
    for r in roles:
        if "args" not in r:
            continue
        checked += 1
        pkg, rest = e["api"].split(".", 1)
        key = pkg + "." + rest.split(".", 1)[0].rsplit("\\", 1)[-1] + ("." + rest.split(".", 1)[1] if "." in rest else "")
        decls = sig.get(key) or sig.get(key + ".__construct")  # a class entry: its constructor
        if decls is None and e["api"] in bases:                # or, declaring none, its base's (slice 12:
            for b in bases[e["api"]]:                          # Pdo\Mysql and the 8.4 driver classes; slice 14:
                decls = sig.get(b + ".__construct")            # the first base declaring one, as SimpleXMLIterator's
                if decls:                                      # SimpleXMLElement after Core.Countable)
                    break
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
