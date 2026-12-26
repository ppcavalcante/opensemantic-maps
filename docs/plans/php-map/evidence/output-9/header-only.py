# php-map slice 9: of the +overlay source-sink functions no earlier slice read (new-functions.tsv,
# 171 rows), how many have standard.header as their only sink, and how many of those have no
# header line naming Location (judgement call 2). Run from the repo root after make regress-php:
#   .venv/bin/python docs/plans/php-map/evidence/output-9/header-only.py docs/plans/php-map/evidence/output-9/new-functions.tsv
import json, sys, re
new = {tuple(l.rstrip("\n").split("\t")) for l in open(sys.argv[1])}
for c in ("freshrss", "cacti"):
    root = f"corpus/{c}"
    tot = only_hdr = only_nonloc = 0
    names = []
    for l in open(f"scan-results/php-map/regress/{c}/source-sink-overlay.jsonl"):
        r = json.loads(l)
        k = (c, f"{r['file']}:{r['function_line']}", r["function"])
        if k not in new: continue
        tot += 1
        sinks = [p for p in r["points"] if p["role"] == "sink"]
        if all(p["api"] == "standard.header" for p in sinks):
            only_hdr += 1
            src = open(f"{root}/{r['file']}", errors="replace").read().split("\n")
            if not any("location" in src[p["line"]-1].lower() for p in sinks):
                only_nonloc += 1; names.append(f"{r['file']}:{r['function_line']} {r['function']}")
    print(c, "new", tot, "header-only", only_hdr, "header-only-no-Location-line", only_nonloc)
    for n in names: print("   ", n)
