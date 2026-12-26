#!/usr/bin/env python3
"""
php-map slice 5: C133's count, the +overlay over-matches that sit on a call the oracle
counted `overrides-builtin` (a member a project subclass overrides, such as FreshRSS
`Minz_Pdo::prepare`). A scratch measurement, not a tool (C133 prefers it to a tool change).

    .venv/bin/python -I docs/plans/php-map/evidence/overrides-5.py MAP ORACLE_TSV POI_JSONL [--list]

Reads the regress's own files (scan-results/php-map/regress/<corpus>/oracle.tsv, poi.jsonl).
A point is an over-match when no oracle site of its api lies in its file within its line
range (tools/recall.py's rule, every form; the seed map has no skip_literal and no alias
group). Test points are left out, as recall leaves them out. Prints one line:

    over-match <N> (map <a>, overlay <b>); on overrides-builtin lines <M> (map <c>, overlay <d>)

and, with --list, one `<origin>\\t<api>\\t<file>:<line>\\t<function>` line per over-match on an
overrides-builtin line. N must equal recall's +overlay TOTAL over-match; the caller compares.
"""
import collections, json, sys

import yaml


def main(mp, tsv, poi, listing=False):
    apis = {e["api"] for e in yaml.safe_load(open(mp, encoding="utf-8"))["entries"]}
    sites, over = collections.defaultdict(set), collections.defaultdict(set)
    for raw in open(tsv, encoding="utf-8"):
        c = raw.rstrip("\n").split("\t")
        if c[0] == "#count" and len(c) == 4 and c[1] == "overrides-builtin":
            over[c[2]].add(int(c[3]))
        elif not c[0].startswith("#") and len(c) == 4 and c[0] in apis:
            sites[(c[0], c[2])].add(int(c[3]))
    n, m, rows = collections.Counter(), collections.Counter(), []
    for raw in open(poi, encoding="utf-8"):
        r = json.loads(raw)
        w, lab = r["where"], r["labels"]
        if w["test"] or lab["api"] not in apis:
            continue
        lo, hi = w["line"], w["end_line"]
        if any(lo <= s <= hi for s in sites[(lab["api"], w["file"])]):
            continue
        n[lab["origin"]] += 1
        if any(lo <= s <= hi for s in over[w["file"]]):
            m[lab["origin"]] += 1
            rows.append(f"{lab['origin']}\t{lab['api']}\t{w['file']}:{lo}\t{w['function']}")
    print(f"over-match {sum(n.values())} (map {n['map']}, overlay {n['overlay']}); "
          f"on overrides-builtin lines {sum(m.values())} (map {m['map']}, overlay {m['overlay']})")
    if listing:
        print("\n".join(sorted(rows)))


if __name__ == "__main__":
    main(*sys.argv[1:4], listing="--list" in sys.argv[4:])
