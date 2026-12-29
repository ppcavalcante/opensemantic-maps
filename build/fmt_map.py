#!/usr/bin/env python3
"""
Canonical layout for maps: entries and exclusions grouped by package, sorted,
one line each. Stable order keeps a thousand-entry map reviewable as diffs.

    python3 build/fmt_map.py maps/go.yaml            # rewrite in place
    python3 build/fmt_map.py --check maps/go.yaml    # fail if not canonical

The comment block above `lang:` is preserved; comments elsewhere are not —
put reasoning in `note:` / `reason:`, where it travels into the rules.
"""
import sys
import yaml
from common import pkg_of_pattern, split_api, surface_header


def one_line(d):
    return yaml.safe_dump(d, default_flow_style=True, sort_keys=False, width=10**6,
                          allow_unicode=True).strip()


def render(text):
    doc = yaml.safe_load(text)
    lines = text.splitlines()
    header = []
    for ln in lines:
        if ln.startswith("lang:"):
            break
        header.append(ln)
    out = header + [f"lang: {doc['lang']}", f"surface: {doc['surface']}", "", "entries:"]
    packages = surface_header(doc["surface"])[1]      # None for Go: path-based split
    by = {}
    for e in doc["entries"]:
        by.setdefault(split_api(e["api"], packages)[0], []).append(e)
    for pkg in sorted(by):
        out.append(f"  # ── {pkg} " + "─" * max(3, 60 - len(pkg)))
        for e in sorted(by[pkg], key=lambda e: e["api"]):
            out.append(f"  - {one_line(e)}")
    if doc.get("exclusions"):
        out += ["", "exclusions:"]           # a map with none (a seed, csharp-map C114) has no key
    byx = {}
    for x in doc.get("exclusions") or []:
        byx.setdefault(pkg_of_pattern(x["match"], packages), []).append(x)
    for pkg in sorted(byx):
        out.append(f"  # ── {pkg} " + "─" * max(3, 60 - len(pkg)))
        # exact matches before globs: the first matching exclusion names the reason
        for x in sorted(byx[pkg], key=lambda x: (any(c in x["match"] for c in "*?["), x["match"])):
            out.append(f"  - {one_line(x)}")
    return "\n".join(out) + "\n"


def canon(doc):
    """Order-insensitive view of a map, to prove formatting changed no data."""
    import json
    key = lambda d: json.dumps(d, sort_keys=True)
    return (doc["lang"], doc["surface"], sorted(map(key, doc["entries"])),
            sorted(map(key, doc.get("exclusions") or [])))


def main():
    check = "--check" in sys.argv
    paths = [a for a in sys.argv[1:] if a != "--check"]
    bad = False
    for p in paths:
        text = open(p).read()
        new = render(text)
        if canon(yaml.safe_load(new)) != canon(yaml.safe_load(text)):
            sys.exit(f"error: formatting {p} would change its data — bug in fmt_map.py")
        if check:
            if new != text:
                print(f"{p}: not canonical — run make fmt", file=sys.stderr)
                bad = True
        else:
            open(p, "w").write(new)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
