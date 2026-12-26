#!/usr/bin/env python3
"""php-map slice 15 (Findings; judgement calls 7 and 8): the corpus sites of two alternatives' points, read from
the scratch scan of files-15/cost15.py (scan-results/php-map/fix15/alt/<corpus>.poi.jsonl), with the argument
that decides each:
  cb      every call of array_map, array_filter, array_walk(_recursive), array_reduce, usort, uasort, uksort,
          array_find(_key), array_any, array_all, iterator_apply and new CallbackFilterIterator: the callable's
          form (closure, a literal function name, a literal [class, 'method'] pair, a first-class callable,
          __FUNCTION__, none, or OTHER: an expression whose value the line does not show);
  member  every call of in_array and array_search: strict (a third argument true, or the named argument strict: true) or loose, and whether the
          needle on the line is request input (a superglobal, Cacti's get_request_var / get_nfilter_request_var /
          get_filter_request_var / isset_request_var, FreshRSS's Minz_Request::param*).
A call spanning lines is read from the file: the text from the call's line on, up to 2,000 characters.
Prints one line per OTHER callable and per loose call, then counts by form.
Usage (from the repository root): python3 sites15.py <name> <alt poi.jsonl> <corpus root> [...]"""
import json, re, sys

CB = {"array_map": 0, "array_filter": 1, "array_walk": 1, "array_walk_recursive": 1, "array_reduce": 1, "usort": 1,
      "uasort": 1, "uksort": 1, "array_find": 1, "array_find_key": 1, "array_any": 1, "array_all": 1,
      "iterator_apply": 1, "CallbackFilterIterator": 1, "RecursiveCallbackFilterIterator": 1}
REQ = re.compile(r"\$_(GET|POST|REQUEST|COOKIE|SERVER|FILES)\b|get_(n?filter_)?request_var|isset_request_var|Minz_Request::param")


def args(s):
    out, d, cur, q, i = [], 0, "", None, 0
    while i < len(s):
        ch = s[i]
        if q:
            cur += ch
            if ch == "\\":
                cur += s[i + 1:i + 2]
                i += 1
            elif ch == q:
                q = None
        elif ch in "'\"":
            q = ch
            cur += ch
        elif ch in "([{":
            d += 1
            cur += ch
        elif ch in ")]}":
            if d == 0:
                out.append(cur)
                return out
            d -= 1
            cur += ch
        elif ch == "," and d == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    return out + [cur]


def form(cb):
    cb = cb.strip()
    if cb == "":
        return "none"
    if re.match(r"^(static\s+)?(function|fn)\b", cb):
        return "closure"
    if re.match(r"^['\"][\w\\:]+['\"]$", cb):
        return "literal name"
    if re.match(r"^\[\s*(\$this|self::class|static::class|__CLASS__|'[\w\\]+'|\"[\w\\]+\"|\$\w+|[\w\\]+::class)\s*,\s*['\"]\w+['\"]\s*\]$", cb):
        return "literal [class, 'method']"
    if cb.endswith("(...)"):
        return "first-class callable"
    if cb == "__FUNCTION__":
        return "__FUNCTION__"
    return "OTHER"


def main():
    p = sys.argv[1:]
    if not p or len(p) % 3:
        sys.exit(__doc__)
    for i in range(0, len(p), 3):
        name, recs, root = p[i:i + 3]
        files, cbf, mem = {}, {}, {}
        n = 0
        for l in open(recs):
            r = json.loads(l)
            api, role = r["labels"]["api"], r["labels"]["role"]
            fn = api.split(".")[-1]
            kind = "cb" if role == "sink" and fn in CB else "member" if role == "sanitizer" and fn in ("in_array", "array_search") else None
            if not kind:
                continue
            n += 1
            f, ln = r["where"]["file"], r["where"]["line"]
            if f not in files:
                files[f] = open(f"{root}/{f}", encoding="utf-8", errors="replace").read().split("\n")
            text = " ".join(files[f][ln - 1:ln + 40])[:2000]
            m = re.search(r"(?<![\w$>:])" + re.escape(fn) + r"\s*\(", text)
            if not m:
                print(f"{name} {f}:{ln} {fn}: call not found on its line")
                continue
            a = args(text[m.end():])
            if kind == "cb":
                k = form(a[CB[fn]] if len(a) > CB[fn] else "")
                cbf[k] = cbf.get(k, 0) + 1
                if k == "OTHER":
                    print(f"{name} cb {f}:{ln} {fn}: {a[CB[fn]].strip()[:100]}")
            else:
                strict = (len(a) > 2 and a[2].strip().lower() == "true") or any(re.fullmatch(r"strict\s*:\s*true", x.strip(), re.I) for x in a[2:])
                req = bool(REQ.search(a[0])) if a else False
                k = ("strict" if strict else "loose") + (", request input" if req else "")
                mem[k] = mem.get(k, 0) + 1
                if not strict:
                    print(f"{name} member {f}:{ln} {fn}: needle {a[0].strip()[:80]} | haystack {a[1].strip()[:80] if len(a) > 1 else ''}")
        if not n:
            sys.exit(f"error: {recs}: no cb or member point")
        print(f"{name}: callables by form {dict(sorted(cbf.items()))}; in_array/array_search calls {dict(sorted(mem.items()))}")


if __name__ == "__main__":
    main()
