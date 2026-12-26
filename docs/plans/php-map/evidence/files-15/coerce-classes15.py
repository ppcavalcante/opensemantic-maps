#!/usr/bin/env python3
"""php-map slice 15, fix round 1 (MAJOR 3; judgement call 5): joins the hand classification
`coerce-classes15.tsv` to `cleared15.out`'s `coerce` blocks (the functions group 15's coercions alone clear
from sink - sanitizer), refusing a function in one and not the other, and counts each class per corpus,
and per class the functions with a process-exec sink.
Usage (from this directory): python3 coerce-classes15.py coerce-classes15.tsv cleared15.out"""
import collections, re, sys

CLASSES = ("reaches", "call-only", "none")
if len(sys.argv) != 3:
    sys.exit(__doc__)
cls = {}
for l in open(sys.argv[1]):
    if l.startswith("#") or not l.strip():
        continue
    c, loc, fn, k, _ = l.rstrip("\n").split("\t")
    if k not in CLASSES:
        sys.exit(f"error: unknown class {k!r} for {c} {loc} {fn}")
    cls[(c, loc, fn)] = k
blocks, cur = {}, None
for l in open(sys.argv[2]):
    m = re.match(r"== (\S+) (\S+) (\S+) (.+)$", l)
    if m:
        cur = (m.group(1), m.group(3), m.group(4)) if m.group(2) == "coerce" else None
        if cur:
            blocks[cur] = set()
    elif cur and l.startswith("  sink "):
        blocks[cur].add(l.split()[3])
if not blocks:
    sys.exit("error: no coerce block")
miss, extra = set(blocks) - set(cls), set(cls) - set(blocks)
if miss or extra:
    sys.exit(f"error: unclassified {sorted(miss)}; classified but not cleared {sorted(extra)}")
n = collections.Counter((c, k) for (c, _, _), k in cls.items())
pe = collections.Counter((key[0], cls[key]) for key, facets in blocks.items() if "process-exec" in facets)
for c in ("freshrss", "cacti"):
    tot = sum(v for (cc, _), v in n.items() if cc == c)
    print(f"{c}: {tot} functions: " + ", ".join(f"{k} {n[(c, k)]}" for k in CLASSES))
    print(f"{c}: with a process-exec sink: " + ", ".join(f"{k} {pe[(c, k)]}" for k in CLASSES))
