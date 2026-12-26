#!/usr/bin/env python3
"""signal.py <oracle.tsv>...: item-4 counts (sites whose id starts with a prefix)."""
import sys, collections
P = ["java.lang.Runtime", "java.lang.ProcessBuilder", "java.io.File", "java.nio.file", "java.net",
     "javax.xml", "java.io.ObjectInputStream", "javax.crypto", "java.security", "java.lang.reflect", "java.sql"]
for path in sys.argv[1:]:
    c = collections.Counter(); forms = collections.Counter(); ids = set(); fileclass = 0
    for line in open(path):
        idt, form, f, ln = line.rstrip("\n").split("\t")
        if idt.startswith("#"): continue
        forms[form] += 1; ids.add(idt)
        for p in P:
            if idt == p or idt.startswith(p + ".") or (p == "java.io.File" and idt.startswith(p)):
                c[p] += 1
        if idt == "java.io.File" or idt.startswith("java.io.File."): fileclass += 1
        if idt in ("java.lang.Runtime.exec", "java.lang.ProcessBuilder.start", "java.lang.ProcessBuilder"): c["exec"] += 1
    print(path, "sites", sum(forms.values()), dict(forms), "distinct ids", len(ids))
    print("  ", " | ".join(f"{p}={c[p]}" for p in P), f"| (java.io.File class only={fileclass}) | Runtime.exec+ProcessBuilder(+.start)={c['exec']}")
