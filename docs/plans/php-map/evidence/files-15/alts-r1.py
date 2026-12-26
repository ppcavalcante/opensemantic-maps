#!/usr/bin/env python3
"""php-map slice 15, fix round 1 (MAJOR 1, call 6): what three D18.8 match: forms and one narrower
alternative would change in tools/compose.py's queries, per corpus, against this round's regress records
(group 15 as classified, overlay included). The alternative points come from the scratch scan of
files-15/cost15.py (scan-results/php-map/fix15/alt/<corpus>.poi.jsonl, map points only). Sets:
  gd-path   judgement call 19's D18.8 form: a gd writer (imagepng, imagejpeg, imagegif, ...) is sink/file-write
            only with a second argument that is not null; the regress's writer points with none are dropped
  strict    judgement call 7's D18.8 form: in_array and array_search as sanitizer/allowlist only with a literal
            true third argument or the named argument strict: true
  ctype     call 6's narrower alternative: the ctype_* predicates alone as sanitizer/allowlist
  cb-other  judgement call 8's D18.8 form: the callback functions as sink/reflection only when the callable is
            not a closure, a literal name, a literal [class, 'method'] pair, a first-class callable or __FUNCTION__
            (files-15/sites15.py's form())
  mb-4      judgement call 13's D18.8 form: mb_ereg_replace and its variants as sink/code-eval only with a fourth
            (options) argument
A call spanning lines is read from the file, as sites15.py does. Prints each set's point count and, +overlay and
map alone, sink-sanitizer's and source-sink's function counts with the set applied, and (+overlay) the functions
it changes. Usage (from the repository root): python3 alts-r1.py <name> <regress poi.jsonl> <alt poi.jsonl>
<corpus root> [...]. Refuses a records file with no points."""
import json, os, re, sys, types
sys.path.insert(0, "tools")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose
from sites15 import args, form, CB

WR = {f"gd.image{t}" for t in "avif bmp gd gd2 gif jpeg png wbmp webp xbm".split()} | {"gd.image2wbmp"}
CTYPE = {f"ctype.ctype_{f}" for f in "alnum alpha cntrl digit graph lower print punct space upper xdigit".split()}
MB = {f"mbstring.{f}" for f in "mb_ereg_replace mb_eregi_replace mbereg_replace mberegi_replace".split()}


def call_args(r, root, files):
    f, ln = r["where"]["file"], r["where"]["line"]
    fn = r["labels"]["api"].split(".")[-1]
    if f not in files:
        files[f] = open(f"{root}/{f}", encoding="utf-8", errors="replace").read().split("\n")
    text = " ".join(files[f][ln - 1:ln + 40])[:2000]
    m = re.search(r"(?<![\w$>:])" + re.escape(fn) + r"\s*\(", text)
    if not m:
        sys.exit(f"error: {f}:{ln} {fn}: call not found on its line")
    return [a.strip() for a in args(text[m.end():])]


def main():
    p = sys.argv[1:]
    if not p or len(p) % 4:
        sys.exit(__doc__)
    q = types.SimpleNamespace(facet=None, all_sources=False)
    key = lambda k: f"{k[0]}:{k[2]} {k[1]}"
    for i in range(0, len(p), 4):
        name, base_p, alt_p, root = p[i:i + 4]
        files = {}
        for map_only in (False, True):
            base = compose.load(base_p, False, map_only)
            alt = compose.load(alt_p, False, map_only)
            if not base or not alt:
                sys.exit(f"error: {base_p} or {alt_p}: no points")
            tag = f"{name} {'map' if map_only else '+overlay'}"
            role = compose.role
            api = lambda r: r["labels"]["api"]
            nopath = [r for r in base if role(r) == "sink" and api(r) in WR
                      and (len(a := call_args(r, root, files)) < 2 or a[1].lower() in ("", "null"))]
            wr = [r for r in base if role(r) == "sink" and api(r) in WR]
            strict = []
            for r in alt:
                if role(r) == "sanitizer" and api(r) in ("standard.in_array", "standard.array_search"):
                    a = call_args(r, root, files)
                    if (len(a) > 2 and a[2].lower() == "true") or any(re.fullmatch(r"strict\s*:\s*true", x, re.I) for x in a[2:]):
                        strict.append(r)
            ctype = [r for r in alt if role(r) == "sanitizer" and api(r) in CTYPE]
            cbo = []
            for r in alt:
                fn = api(r).split(".")[-1]
                if role(r) == "sink" and fn in CB:
                    a = call_args(r, root, files)
                    if form(a[CB[fn]] if len(a) > CB[fn] else "") == "OTHER":
                        cbo.append(r)
            mb = [r for r in base if api(r) in MB]
            mb4 = [r for r in mb if len(call_args(r, root, files)) > 3]
            ids = {id(r) for r in nopath}
            sets = {
                "as classified": base,
                "gd-path": [r for r in base if id(r) not in ids],
                "strict": base + strict,
                "ctype": base + ctype,
                "cb-other": base + cbo,
            }
            print(f"{tag}: points: gd writers {len(wr)}, with no path {len(nopath)}; strict in_array/array_search {len(strict)}; "
                  f"ctype {len(ctype)}; cb OTHER {len(cbo)}; mb_ereg_replace family {len(mb)}, with a fourth argument {len(mb4)}")
            ss = lambda pts: {k for k, _ in compose.q_source_sink(compose.by_function(pts), q)}
            sk = lambda pts: {k for k, _ in compose.q_sink_sanitizer(compose.by_function(pts), q)}
            S = {k: sk(v) for k, v in sets.items()}
            T = {k: ss(v) for k, v in sets.items()}
            print("  sink-sanitizer: " + "; ".join(f"{k} {len(v)}" for k, v in S.items()))
            print("  source-sink: " + "; ".join(f"{k} {len(v)}" for k, v in T.items()))
            if not map_only:
                for k in sets:
                    if k == "as classified":
                        continue
                    for f in sorted(S[k] ^ S["as classified"]):
                        print(f"  {k}: sink-sanitizer {'adds' if f in S[k] else 'drops'} {key(f)}")
                    for f in sorted(T[k] ^ T["as classified"]):
                        print(f"  {k}: source-sink {'adds' if f in T[k] else 'drops'} {key(f)}")


if __name__ == "__main__":
    main()
