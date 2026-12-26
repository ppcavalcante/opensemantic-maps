#!/usr/bin/env python3
"""floor.py <root> <files-list>: lint-suppression marker lines (item 5)."""
import re, sys, collections, pathlib
root, lst = pathlib.Path(sys.argv[1]), sys.argv[2]
M = {
    "NOSONAR": re.compile(r"NOSONAR"),
    "@SuppressFBWarnings": re.compile(r"@(edu\.umd\.cs\.findbugs\.annotations\.)?SuppressFBWarnings\b"),
    "nosemgrep": re.compile(r"nosemgrep", re.I),
    "@SuppressWarnings": re.compile(r"@(java\.lang\.)?SuppressWarnings\s*\("),
    "CodeQL/lgtm": re.compile(r"\blgtm\b|codeql", re.I),
    "PMD/checkstyle": re.compile(r"NOPMD|CHECKSTYLE[:.]?\s*OFF|@SuppressWarnings\(\s*\"PMD", re.I),
}
lines = collections.Counter(); ex = collections.defaultdict(list)
fb_keys = collections.Counter(); sw_keys = collections.Counter()
for rel in open(lst).read().split():
    text = (root / rel).read_text(encoding="utf-8", errors="replace").splitlines()
    for i, l in enumerate(text, 1):
        for k, rx in M.items():
            if rx.search(l):
                lines[k] += 1
                if len(ex[k]) < 3: ex[k].append(f"{rel}:{i}: {l.strip()[:140]}")
                if k in ("@SuppressFBWarnings", "@SuppressWarnings"):
                    # the annotation may span lines: take up to the closing paren
                    blob = " ".join(text[i-1:i+6]); blob = blob[blob.find("Suppress"):]
                    blob = blob[:blob.find(")") + 1]
                    keys = re.findall(r'"([^"]+)"', blob.split("justification")[0])
                    for key in keys:
                        (fb_keys if k == "@SuppressFBWarnings" else sw_keys)[key] += 1
for k in M:
    print(f"{k}\t{lines[k]}")
    for e in ex[k]: print("   ", e)
print("SuppressFBWarnings keys:", dict(fb_keys.most_common()))
print("SuppressWarnings keys:", dict(sw_keys.most_common()))
