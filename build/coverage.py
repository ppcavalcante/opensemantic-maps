#!/usr/bin/env python3
"""
Per-symbol coverage of a map against its enumerated surface.

    python3 build/coverage.py maps/go.yaml                  # writes coverage/go-coverage.json
    python3 build/coverage.py maps/go.yaml --list unreviewed --pkg net/http

Every surface symbol is in exactly one state:
    mapped      an entry exists (under at least one role)
    excluded    an exclusion covers it, with a reason
    unreviewed  neither

Completeness is decided per SYMBOL. Per-(package, role) numbers are a rollup of
that, never the other way round: a (net/http, sink) cell with one entry is not
"done" while 180 other net/http symbols are unreviewed. See DECISIONS.md D8/D12.
"""
import argparse, collections, json, pathlib, sys
from common import ROOT, excluded_by, labels_of, load_map, load_surface, surface_header


def dispositions(doc, surface):
    mapped = {e["api"]: e for e in doc["entries"]}
    exclusions = doc.get("exclusions") or []
    packages = surface_header(doc["surface"])[1]      # None for Go
    out = {}
    for sid, sym in surface.items():
        if sid in mapped:
            out[sid] = ("mapped", mapped[sid])
        else:
            ex = excluded_by(sym, exclusions, packages)
            out[sid] = ("excluded", ex) if ex else ("unreviewed", None)
    return out


def report(doc, surface, disp):
    total = collections.Counter(s for s, _ in disp.values())
    by_kind = collections.defaultdict(collections.Counter)
    pkgs = collections.defaultdict(lambda: {"mapped": 0, "excluded": 0, "unreviewed": 0,
                                            "roles": collections.Counter()})
    for sid, (state, what) in disp.items():
        sym = surface[sid]
        by_kind[sym.kind][state] += 1
        p = pkgs[sym.pkg]
        p[state] += 1
        if state == "mapped":
            for lab in labels_of(what):
                p["roles"][lab["role"]] += 1
    n = len(disp)
    reviewed = total["mapped"] + total["excluded"]
    packages = {}
    for name in sorted(pkgs):
        p = pkgs[name]
        size = p["mapped"] + p["excluded"] + p["unreviewed"]
        packages[name] = {
            "symbols": size, "mapped": p["mapped"], "excluded": p["excluded"],
            "unreviewed": p["unreviewed"],
            "status": "done" if p["unreviewed"] == 0 else ("untouched" if p["unreviewed"] == size else "partial"),
            "entries_by_role": dict(sorted(p["roles"].items())),
        }
    status = collections.Counter(p["status"] for p in packages.values())
    return {
        "_generated": "by build/coverage.py from " + doc["surface"] + " — do not edit",
        "lang": doc["lang"],
        "surface": doc["surface"],
        "summary": {
            "symbols": n,
            "mapped": total["mapped"],
            "excluded": total["excluded"],
            "unreviewed": total["unreviewed"],
            "reviewed_pct": round(100 * reviewed / n, 2) if n else 0.0,
            "packages": len(packages),
            "packages_done": status["done"],
            "packages_partial": status["partial"],
            "packages_untouched": status["untouched"],
        },
        "by_kind": {k: dict(sorted(v.items())) for k, v in sorted(by_kind.items())},
        "packages": packages,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("map")
    ap.add_argument("--list", choices=["mapped", "excluded", "unreviewed"])
    ap.add_argument("--pkg", help="restrict --list to one package")
    ap.add_argument("--check", action="store_true", help="fail if the coverage file is stale")
    a = ap.parse_args()
    doc = load_map(a.map)
    surface = load_surface(doc["surface"])
    disp = dispositions(doc, surface)
    if a.list:
        for sid, (state, _) in sorted(disp.items()):
            if state == a.list and (not a.pkg or surface[sid].pkg == a.pkg):
                print(f"{sid}\t{surface[sid].kind}")
        return
    rep = report(doc, surface, disp)
    out = ROOT / "coverage" / f"{pathlib.Path(a.map).stem}-coverage.json"
    text = json.dumps(rep, indent=1) + "\n"
    if a.check:
        if not out.exists() or out.read_text() != text:
            sys.exit(f"error: {out.relative_to(ROOT)} is stale — run make coverage")
        print(f"{out.relative_to(ROOT)} matches maps/")
        return
    out.write_text(text)
    s = rep["summary"]
    print(f"{out.relative_to(ROOT)}: {s['symbols']} symbols — mapped {s['mapped']}, "
          f"excluded {s['excluded']}, unreviewed {s['unreviewed']} "
          f"({s['reviewed_pct']}% reviewed); packages done {s['packages_done']}/{s['packages']}")


if __name__ == "__main__":
    sys.exit(main())
