"""php-map slice 15 (recall14.py with the group): group 15's rows of each corpus's recall table (oracle sites, found, extra), summed and
listed per api and role. Run from the repository root with .venv/bin/python after `make regress-php`."""
g = dict(l.rstrip("\n").split("\t")[1::-1] for l in open("docs/plans/php-map/evidence/class-groups.tsv") if l.strip())
for c in ("freshrss", "cacti"):
    for k in ("map", "overlay"):
        tot = [0, 0, 0]; rows = []
        for l in open(f"scan-results/php-map/regress/{c}/php.recall-{k}.txt"):
            p = l.split()
            if len(p) == 7 and p[2].isdigit() and g.get(p[0]) == "15":
                o, f, x = int(p[2]), int(p[3]), int(p[5])
                tot[0] += o; tot[1] += f; tot[2] += x
                if o or x:
                    rows.append(f"{p[0]} {p[1]} {o}/{f} extra {x}")
        print(c, k, "group-15 sites", tot[0], "found", tot[1], "extra", tot[2])
        for r in rows:
            print("   ", r)
