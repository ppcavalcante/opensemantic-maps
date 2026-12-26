#!/usr/bin/env python3
"""php-map slice 14, fix round 1 (judgement call 7): the functions `preg_match` alone takes off
`sink-sanitizer` (+overlay, as `sanitizer14.py` computes them), each with its `preg_match` lines
and its sink lines, and each `preg_match` point's pattern read from the line's text: `anchored`
when its literal starts at `^` or `\\A` and ends at `$`, `\\z` or `\\Z` before the closing
delimiter, `unanchored` for another literal, `non-literal` when the first argument is no string
literal; `capture` when the call passes a third argument. Then what `sink-sanitizer` lists if only
anchored points were sanitizers (java.yaml L3479's split of matches from find), per corpus.

Usage (from the repository root, after make regress-php):
  python3 preg-cleared14.py list <name> <poi.jsonl> [...]      one block per cleared function
  python3 preg-cleared14.py java <name> <poi.jsonl> [...]      the anchored-only counts
Refuses a records file with no points."""
import re, sys, types
sys.path.insert(0, "tools")
import compose

LIT = re.compile(r"""preg_match\s*\(\s*(['"])(.*?)(?<!\\)\1\s*([,)])""")


def form(code):
    m = LIT.search(code)
    if not m:
        return "non-literal", None
    pat = m.group(2)
    d = pat[:1]
    close = {"(": ")", "{": "}", "[": "]", "<": ">"}.get(d, d)
    end = pat.rfind(close)
    body = pat[1:end] if end > 0 else pat[1:]
    start = body.startswith("^") or body.startswith("\\\\A") or body.startswith("\\A")
    stop = body.endswith("$") or body.endswith("\\z") or body.endswith("\\Z") or body.endswith("\\\\z") or body.endswith("\\\\Z")
    return ("anchored" if start and stop else "unanchored"), pat


def capture(code):
    m = re.search(r"preg_match\s*\(", code)
    depth, args, i = 0, 1, m.end() if m else 0
    q = None
    while m and i < len(code):
        c = code[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            if depth == 0:
                break
            depth -= 1
        elif c == "," and depth == 0:
            args += 1
        i += 1
    return args >= 3


def main():
    mode, pairs = sys.argv[1], sys.argv[2:]
    if mode not in ("list", "java") or not pairs or len(pairs) % 2:
        sys.exit(__doc__)
    q = types.SimpleNamespace(facet=None, all_sources=False)
    for name, path in zip(pairs[::2], pairs[1::2]):
        pts = compose.load(path, False, False)
        if not pts:
            sys.exit(f"error: {path}: no points")
        ispm = lambda r: r["labels"]["api"] == "pcre.preg_match" and compose.role(r) == "sanitizer"
        g = compose.by_function(pts)
        base = {k for k, *_ in compose.q_sink_sanitizer(g, q)}
        nopm = {k for k, *_ in compose.q_sink_sanitizer(compose.by_function([r for r in pts if not ispm(r)]), q)}
        if mode == "list":
            for k in sorted(nopm - base):
                rs = g[k]
                print(f"== {name} {k[0]}:{k[2]} {k[1]}")
                for r in sorted(rs, key=lambda r: r["where"]["line"]):
                    w = r["where"]
                    if ispm(r):
                        f, _ = form(r["code"])
                        print(f"  pm {w['line']} [{f}{', capture' if capture(r['code']) else ''}] {r['code'].strip()[:160]}")
                    elif compose.role(r) == "sink":
                        print(f"  sink {w['line']} {r['labels']['api']} {r['labels'].get('facet', '')}")
            print(f"{name}: {len(nopm - base)} functions cleared only by preg_match")
        else:
            forms = {}
            for r in pts:
                if ispm(r):
                    f, _ = form(r["code"])
                    forms[f] = forms.get(f, 0) + 1
            anch = lambda r: not ispm(r) or form(r["code"])[0] == "anchored"
            alt = {k for k, *_ in compose.q_sink_sanitizer(compose.by_function([r for r in pts if anch(r)]), q)}
            print(f"{name}: preg_match points by form {dict(sorted(forms.items()))}; sink-sanitizer as classified {len(base)}, "
                  f"with only anchored literals as sanitizers {len(alt)}, without preg_match {len(nopm)}")
            for k in sorted(alt - base):
                print(f"  back on sink-sanitizer: {name} {k[0]}:{k[2]} {k[1]}")


if __name__ == "__main__":
    main()
