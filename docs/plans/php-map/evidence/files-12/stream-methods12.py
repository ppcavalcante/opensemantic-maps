#!/usr/bin/env python3
"""php-map slice 12, fix round 1 (Limits 7): the stream rows' points per corpus, and those whose
line calls a method named like a path= method form (open, load, loadHTMLFile, createFromFile,
file, openUri; build/lang/php.py `_stream` matches them on any receiver or class).
Usage (from the repository root, after make regress-php): python3 stream-methods12.py"""
import json, re, sys
rx = re.compile(r"(->|::)\s*(open|load|loadHTMLFile|createFromFile|file|openUri)\s*\(", re.I)
for c in ("freshrss", "cacti"):
    pts = [json.loads(l) for l in open(f"scan-results/php-map/regress/{c}/poi.jsonl")]
    if not pts:
        sys.exit(f"error: {c}: no points")
    st = [r for r in pts if "--stream-" in r["rule"]]
    hit = [r for r in st if rx.search(r["code"])]
    print(f"{c}: stream points {len(st)}; on a line calling a path= method name {len(hit)}")
    for r in st:
        w = r["where"]
        print(f"  {'METHOD ' if r in hit else ''}{w['file']}:{w['line']} {r['labels']['api']}: {r['code'].strip()[:100]}")
