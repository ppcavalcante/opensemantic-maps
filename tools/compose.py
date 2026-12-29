#!/usr/bin/env python3
"""
Composition queries over points-of-interest records (tools/feed.py output).

    python3 tools/compose.py poi.jsonl source-sink
    python3 tools/compose.py poi.jsonl sink-sanitizer --facet process-exec
    python3 tools/compose.py poi.jsonl entrypoint-guard
    python3 tools/compose.py poi.jsonl source-sink-calls --calls oracle.tsv --depth 2
    python3 tools/compose.py poi.jsonl source-sink --all-sources --include-tests --json
    python3 tools/compose.py poi.jsonl source-sink --map-only

Points are joined by enclosing function: (file, function, function_line), and
function_column on JavaScript/TypeScript records. --map-only drops the points of
the per-project overlay (labels.origin: overlay) first: the map's own list.

Co-location is a reason to look, not evidence of a flow. Two artefacts dominate
a naive intersection and are removed by default (measured on caddy, BASELINES.md):

  * A dual-role API is a source AND a sink at the same point (os.ReadFile). A
    point never intersects itself: a pair must be two different call sites.
  * A sink's own output is a source (Client.Do then resp.Body, ReadFile's bytes).
    By default only EXTERNAL sources count (http-request, cli-arg, env, ipc) —
    input the program did not produce by its own operation. --all-sources
    restores the rest (network, file-read, database, deserialized).

Test code (_test.go, testdata/) is excluded unless --include-tests.

source-sink-calls joins over the STATIC call graph the go/types oracle prints
(#call lines): a function with an external source whose callees, up to --depth
calls away, hold a sink. Interface calls and function values have no static
callee and are not followed. Still co-location, not a flow — no taint engine.

--by-origin (express-map C51, C66) prints, instead of the list, how many of the
query's functions come from each map origin: a record's origin is the longest
known stem <s> for which its `rule`, less an `overlay-` prefix, starts with
`poi-<s>-` (each JS map's stem, `javascript-ext-express` before `javascript`; Go,
Python, Java and PHP by their language); a record with no `rule` or no known stem is
`other`; a function whose points have more than one origin counts once in
`mixed`. Lines `by-origin <bucket> <n>`, then `by-origin total <n>`, the sum.
"""
import argparse, collections, json, pathlib, re, sys, unicodedata
from feed import CS_EXT, JS_EXT, PHP_EXT, js_name   # tools/feed.py: the one JS name rule (js-map C28, C56)

# `deserialized`, `network`, `file-read` and `database` are the output of the
# program's own operation (a decode, a request it sent, a read, a query): their
# INPUT is where external data entered. Counting them made two json.Unmarshal
# calls in one function "intersect" (measured on caddy, G3).
EXTERNAL = {"http-request", "cli-arg", "env", "ipc"}


def load(path, include_tests, map_only=False):
    pts = []
    for line in open(path):
        r = json.loads(line)
        w = r["where"]
        if not w.get("function") or (w.get("test") and not include_tests):
            continue
        if map_only and r["labels"].get("origin") == "overlay":
            continue                 # the map's own composition: no per-project overlay point (TJS28)
        pts.append(r)
    return pts


def by_function(pts):
    """{(file, function, function_line, function_column): [record]}: the column is
    None on records without one (Go, Python, Java), so one key shape joins every
    language; two JS arrows on one line are two functions (js-map C44)"""
    g = collections.defaultdict(list)
    for r in pts:
        w = r["where"]
        g[(w["file"], w["function"], w.get("function_line"), w.get("function_column"))].append(r)
    return g


def role(r):
    return r["labels"].get("role")


def point(r):
    return (r["where"]["line"], r["where"].get("end_line"), r["labels"].get("api"))


def q_source_sink(g, a):
    out = []
    for key, rs in g.items():
        srcs = [r for r in rs if role(r) == "source"
                and (a.all_sources or r["labels"].get("facet") in EXTERNAL)]
        sinks = [r for r in rs if role(r) == "sink" and (not a.facet or r["labels"]["facet"] == a.facet)]
        # Same line + same api is one call wearing two roles; same line with
        # different apis is a source nested in a sink's arguments — keep it.
        pairs = [(s, k) for s in srcs for k in sinks if point(s) != point(k)]
        if pairs:
            used = {id(x) for p in pairs for x in p}
            out.append((key, [r for r in rs if id(r) in used]))
    return out


def q_sink_sanitizer(g, a):
    out = []
    for key, rs in g.items():
        sinks = [r for r in rs if role(r) == "sink" and (not a.facet or r["labels"]["facet"] == a.facet)]
        if sinks and not any(role(r) == "sanitizer" for r in rs):
            out.append((key, sinks))
    return out


def q_entrypoint_guard(g, a):
    out = []
    for key, rs in g.items():
        eps = [r for r in rs if role(r) == "entrypoint"]
        if eps and not any(role(r) == "guard" for r in rs):
            out.append((key, eps))
    return out


def calls_from(path):
    """Static call graph from the go/types oracle: (file, line) -> {(file, line)}."""
    g = collections.defaultdict(set)
    for line in open(path):
        if line.startswith("#call\t"):
            _, callee, cfile, cline = line.rstrip("\n").split("\t")
            efile, eline = callee.rsplit(":", 1)
            g[(cfile, int(cline))].add((efile, int(eline)))
    return g


def q_source_sink_calls(g, a):
    """Functions holding an external source whose callees — up to --depth calls
    away, static edges only — hold a sink. Co-location over calls: a reason to
    look, not a flow."""
    if not a.calls:
        sys.exit("error: source-sink-calls needs --calls <oracle.tsv>")
    edges = calls_from(a.calls)
    by_pos = {(k[0], k[2]): k for k in g}
    out = []
    for key, rs in g.items():
        srcs = [r for r in rs if role(r) == "source" and (a.all_sources or r["labels"].get("facet") in EXTERNAL)]
        if not srcs:
            continue
        seen, frontier, found = {key[::2]}, [(key[::2], [])], []
        for _ in range(a.depth):
            nxt = []
            for pos, path in frontier:
                for callee in edges.get(pos, ()):
                    if callee in seen:
                        continue
                    seen.add(callee)
                    cpath = path + [callee]
                    k = by_pos.get(callee)
                    sinks = [r for r in g.get(k, []) if role(r) == "sink"
                             and (not a.facet or r["labels"]["facet"] == a.facet)] if k else []
                    if sinks:
                        found.append((cpath, k, sinks))
                    nxt.append((callee, cpath))
            frontier = nxt
        if found:
            pts = list(srcs)
            for cpath, k, sinks in found:
                for s in sinks:
                    s = dict(s); s["via"] = " -> ".join(by_pos[p][1] if p in by_pos else f"{p[0]}:{p[1]}" for p in cpath)
                    pts.append(s)
            out.append((key, pts))
    return out


def map_stems():
    """the origins a rule id can name, longest first: Go, Python, Java, PHP and C# by their
    language (their framework maps keep it, express-map C45; php-map C29; csharp-map C32) and
    every JS map's stem"""
    stems = {"go", "python", "java", "javascript", "php", "csharp"}
    for m in sorted((pathlib.Path(__file__).resolve().parent.parent / "maps").glob("*.yaml")):
        with open(m, encoding="utf-8", errors="replace") as f:
            head = [next(f, "") for _ in range(50)]
        if "lang: javascript\n" in head:
            stems.add(m.stem)
    return sorted(stems, key=lambda s: (-len(s), s))


def by_origin(res):
    """[(bucket, n)] of the query's functions by origin, then mixed, other and total"""
    stems = map_stems()

    def origin(r):
        rid = re.sub(r"^overlay-", "", r.get("rule") or "")
        return next((s for s in stems if rid.startswith(f"poi-{s}-")), "other")
    counts = collections.Counter()
    for _, rs in res:
        found = {origin(r) for r in rs}
        counts[found.pop() if len(found) == 1 else "mixed"] += 1
    named = sorted(b for b in counts if b not in ("mixed", "other"))
    return [(b, counts[b]) for b in named] + [("mixed", counts["mixed"]), ("other", counts["other"]),
                                               ("total", sum(counts.values()))]


def js_path(path):
    """a JS/TS path as compose prints it: every Cc, Cf, Cs, Zl or Zp character as
    \\uXXXX (UTF-16 units), the rule feed.py applies to names, never cut (C56)"""
    out = []
    for c in path:
        if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp"):
            n = ord(c)
            units = [n] if n < 0x10000 else [0xD800 + ((n - 0x10000) >> 10), 0xDC00 + ((n - 0x10000) & 0x3FF)]
            out.append("".join(f"\\u{u:04x}" for u in units))
        else:
            out.append(c)
    return "".join(out)


def shown(f, fn):
    """(file, function) as printed: escaped and cut on a JS/TS, PHP or C# file, by its
    extension, never on a Go, Python or Java one (C44, C56; php-map C38; csharp-map C44).
    feed.py has already escaped a PHP or C# name and written its <file> or <top-level>
    anchor; js_name leaves both as they are"""
    return (js_path(f), js_name(fn)) if f.endswith(JS_EXT + PHP_EXT + CS_EXT) else (f, fn)


QUERIES = {"source-sink": q_source_sink, "sink-sanitizer": q_sink_sanitizer,
           "entrypoint-guard": q_entrypoint_guard, "source-sink-calls": q_source_sink_calls}


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("records")
    ap.add_argument("query", choices=sorted(QUERIES))
    ap.add_argument("--facet", help="restrict sinks to one facet")
    ap.add_argument("--all-sources", action="store_true",
                    help="count sources produced by the program's own operations too")
    ap.add_argument("--include-tests", action="store_true")
    ap.add_argument("--calls", help="go/types oracle output: enables source-sink-calls")
    ap.add_argument("--depth", type=int, default=2, help="call depth for source-sink-calls")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--map-only", action="store_true",
                    help="drop per-project overlay points (labels.origin: overlay) before joining")
    ap.add_argument("--by-origin", action="store_true",
                    help="print the functions' counts per map origin instead of the list (not with --json)")
    a = ap.parse_args()
    if a.by_origin and a.json:
        ap.error("--by-origin is a separate call, not combined with --json")
    g = by_function(load(a.records, a.include_tests, a.map_only))
    res = sorted(QUERIES[a.query](g, a), key=lambda x: x[0][:2])
    if a.by_origin:
        for bucket, n in by_origin(res):
            print(f"by-origin {bucket} {n}")
    elif a.json:
        for (f, fn, ln, col), rs in res:
            f, fn = shown(f, fn)
            out = {"file": f, "function": fn, "function_line": ln}
            if col is not None:
                out["function_column"] = col
            out["points"] = [{"line": r["where"]["line"], "role": role(r),
                              "facet": r["labels"]["facet"], "api": r["labels"]["api"],
                              "origin": r["labels"].get("origin", "map")} for r in rs]
            print(json.dumps(out))
    else:
        for (f, fn, ln, col), rs in res:
            f, fn = shown(f, fn)
            print(f"{f}:{ln} {fn}" if col is None else f"{f}:{ln}:{col} {fn}")
            for r in sorted(rs, key=lambda r: r["where"]["line"]):
                via = f"   (in {r['via']})" if r.get("via") else ""
                print(f"    {r['where']['line']:5}  {role(r):10} {r['labels']['facet']:15} {r['labels']['api']}{via}")
    print(f"{len(res)} functions ({a.query}; {len(g)} functions with points)", file=sys.stderr)


if __name__ == "__main__":
    main()
