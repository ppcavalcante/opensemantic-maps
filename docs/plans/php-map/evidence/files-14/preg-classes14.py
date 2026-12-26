#!/usr/bin/env python3
"""php-map slice 14, fix round 1 (judgement call 7): joins the hand classification `preg-classes14.tsv`
to `preg-cleared14.out` (the functions preg_match alone clears), refusing a function in one and not the
other, and counts each class per corpus. Also counts the functions whose every preg_match point tests
`^chk_…` (the first run's "26 of Cacti's 70", there from an unkept scratch count).
With `preg-java14.out` as a third argument, also counts by class the functions the anchored-only
alternative (java.yaml L3479's split) puts back on sink-sanitizer.
Usage (from this directory): python3 preg-classes14.py preg-classes14.tsv preg-cleared14.out [preg-java14.out]"""
import collections, re, sys

if len(sys.argv) not in (3, 4):
    sys.exit(__doc__)
cls = {}
for l in open(sys.argv[1]):
    if l.startswith("#") or not l.strip():
        continue
    c, loc, fn, k, _ = l.rstrip("\n").split("\t")
    cls[(c, loc, fn)] = k
blocks, cur = {}, None
for l in open(sys.argv[2]):
    m = re.match(r"== (\S+) (\S+) (.+)$", l)
    if m:
        cur = (m.group(1), m.group(2), m.group(3))
        blocks[cur] = []
    elif l.startswith("  pm ") and cur:
        blocks[cur].append(l)
if not blocks:
    sys.exit("error: no cleared function")
miss, extra = set(blocks) - set(cls), set(cls) - set(blocks)
if miss or extra:
    sys.exit(f"error: unclassified {sorted(miss)}; classified but not cleared {sorted(extra)}")
n = collections.Counter((c, k) for (c, _, _), k in cls.items())
for c in ("freshrss", "cacti"):
    tot = sum(v for (cc, _), v in n.items() if cc == c)
    print(f"{c}: {tot} functions: " + ", ".join(f"{k} {n[(c, k)]}" for k in ("key-name", "extraction", "sink-input", "other-check", "input-pattern")))
chk = [k for k, pms in blocks.items() if pms and all("'/^chk_" in p for p in pms)]
print(f"functions whose every preg_match point tests ^chk_: " + ", ".join(f"{c} {sum(1 for k in chk if k[0] == c)}" for c in ("freshrss", "cacti")))
if len(sys.argv) == 4:
    back = collections.Counter()
    for l in open(sys.argv[3]):
        if l.startswith("  back on sink-sanitizer: "):
            c, loc, fn = l.strip().split(" ", 5)[3:]
            back[(c, cls[(c, loc, fn)])] += 1
    if not back:
        sys.exit("error: no function put back in " + sys.argv[3])
    for c in ("freshrss", "cacti"):
        print(f"{c}: put back by the anchored-only alternative {sum(v for (cc, _), v in back.items() if cc == c)}: "
              + ", ".join(f"{k} {back[(c, k)]}" for k in ("key-name", "extraction", "sink-input", "other-check", "input-pattern")))
