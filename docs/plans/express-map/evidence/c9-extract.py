#!/usr/bin/env python3
"""The 65 C9 label rows (express-map C9, C57, C65, C78 (4)).

Usage: c9-extract.py ORACLE_TSV [--map maps/javascript.yaml] > c9-rows.tsv

Reads the `#framework` lines of js-map slice 25's verdaccio oracle TSV for the
six ids js-map slice-25.md lists, and expands each (id, file, line) by the
labels `maps/javascript.yaml` gives the id, into one row per label:

    <id> TAB <role> TAB <facet> TAB <file> TAB <line>

sorted, after one `#` header line. The per-label counts must equal C65's
(`url` 20, `headers` 12+12, `method` 4, `event:data` 1+1, `end` 9,
`setHeader` 6; 65 rows), else it prints each difference to stderr, writes
nothing and exits 1. A missing or unreadable input exits 2.
"""
import argparse
import os
import sys

import yaml

# id -> the number of #framework (file, line) sites per label (C65)
EXPECTED = {
    "http.IncomingMessage.url": 20,
    "http.IncomingMessage.headers": 12,
    "http.IncomingMessage.method": 4,
    "http.IncomingMessage.event:data": 1,
    "http.ServerResponse.end": 9,
    "http.ServerResponse.setHeader": 6,
}
# id -> the number of labels it must carry in the Node map (C65: 12+12, 1+1)
LABELS = {
    "http.IncomingMessage.headers": 2,
    "http.IncomingMessage.event:data": 2,
}
TOTAL = 65


def labels(map_path):
    m = yaml.safe_load(open(map_path, encoding="utf-8"))
    out = {}
    for e in m.get("entries") or []:
        if e.get("api") not in EXPECTED:
            continue
        roles = e.get("roles") or [{"role": e.get("role"), "facet": e.get("facet")}]
        out[e["api"]] = [(r["role"], r["facet"]) for r in roles]
    return out


def main(argv=None):
    root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.."))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tsv")
    ap.add_argument("--map", default=os.path.join(root, "maps/javascript.yaml"))
    a = ap.parse_args(argv)
    try:
        lab = labels(a.map)
        sites = set()
        with open(a.tsv, encoding="utf-8") as f:
            for line in f:
                cols = line.rstrip("\n").split("\t")
                if len(cols) == 4 and cols[0] == "#framework" and cols[1] in EXPECTED:
                    sites.add((cols[1], cols[2], int(cols[3])))
    except (OSError, ValueError, yaml.YAMLError) as e:
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    bad = []
    for i, want in EXPECTED.items():
        got = sum(1 for s in sites if s[0] == i)
        if got != want:
            bad.append(f"{i}: {got} #framework sites, expected {want}")
        nl = len(lab.get(i, []))
        if nl != LABELS.get(i, 1):
            bad.append(f"{i}: {nl} labels in the map, expected {LABELS.get(i, 1)}")
    rows = sorted((i, r, fc, fl, ln) for (i, fl, ln) in sites for (r, fc) in lab.get(i, []))
    if not bad and len(rows) != TOTAL:
        bad.append(f"{len(rows)} rows, expected {TOTAL}")
    if bad:
        for b in bad:
            print(f"error: {b}", file=sys.stderr)
        return 1
    print("# c9 rows (express-map C65): id, role, facet, file, line; from js-map slice 25's verdaccio oracle TSV")
    for r in rows:
        print("\t".join(map(str, r)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
