#!/usr/bin/env python3
"""table.py: markdown rows for item 3 from out/<n>.<m>.{stats.json,time,tsv}."""
import json, re, sys, os, collections
os.chdir("/tmp/java-oracle-probe/out")
runs = [r.split(":") for r in sys.argv[1:]]
print("| Candidate | Run | .java files | JDK sites | call | ref | write | distinct ids | javac errors | unresolved call / new / method-ref | select on error type | sites in class w/ erroneous supertype | wall (s) | peak RSS (MB) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for n, m in runs:
    s = json.load(open(f"{n}.{m}.stats.json")); c = s["counts"]
    t = open(f"{n}.{m}.time").read()
    real = re.search(r"([\d.]+) real", t).group(1); rss = int(re.search(r"(\d+)\s+maximum resident", t).group(1)) // 2**20
    ids = {l.split("\t")[0] for l in open(f"{n}.{m}.tsv") if not l.startswith("#")}
    tot = sum(c.get(f"sites.{f}", 0) for f in ("call", "ref", "write"))
    print(f"| {n} | ({m}) | {c['files']} | {tot} | {c.get('sites.call',0)} | {c.get('sites.ref',0)} | {c.get('sites.write',0)} | {len(ids)} | "
          f"{s['diagnostics'].get('ERROR',0)} | {c.get('unresolved.call',0)} / {c.get('unresolved.new',0)} / {c.get('unresolved.method-ref',0)} | "
          f"{c.get('unresolved.select-on-error-type',0)} | {c.get('sites-in-class-with-erroneous-supertype',0)} | {real} | {rss} |")
print()
print("| Candidate | Run | JDK method calls | receiver = declaring class | differs: explicit JDK receiver | differs: explicit project/3rd-party receiver | differs: implicit this | differs: this./super. | on java.lang.Object | decl. class not public |")
print("|---|---|---|---|---|---|---|---|---|---|")
for n, m in runs:
    c = json.load(open(f"{n}.{m}.stats.json"))["counts"]
    ts = c.get("recv.differs.this/super.jdk-receiver", 0) + c.get("recv.differs.this/super.project-receiver", 0)
    print(f"| {n} | ({m}) | {c['jdk.calls']} | {c.get('recv.same',0)} | {c.get('recv.differs.explicit.jdk-receiver',0)} | {c.get('recv.differs.explicit.project-receiver',0)} | {c.get('recv.differs.implicit-this',0)} | {ts} | {c.get('jdk.calls.java.lang.Object',0)} | {c.get('decl-not-public',0)} |")
