#!/usr/bin/env python3
"""
Turn an Opengrep JSON scan into points-of-interest records.

    ./bin/opengrep scan --config rules/go \
        --taint-interfile --taint-interfile-depth=-1 \
        --dataflow-traces --output-enclosing-context \
        --json --quiet --output scan.json targets/caddy
    python3 feed.py scan.json --root targets/caddy > poi.jsonl
    python3 feed.py scan.json --root corpus/pm2 --anchors anchors.tsv > poi.jsonl

A JavaScript/TypeScript point is anchored by `jsmap.js anchors` output
(--anchors, required when the scan holds one): the innermost function-like span
holding it, else <module> at 1:1, with a `function_column` only these records
carry (js-map C35, C47, C56).

One record per finding: where it is, what fired, what the rule says, the code,
and whatever structural evidence Opengrep could produce. It asserts nothing
about exploitability and reaches no verdict — it marks a place worth looking.
"""
import argparse, json, pathlib, re, sys, collections, unicodedata

CWE_RE = re.compile(r"CWE-(\d+)")


def listify(v):
    if v is None:
        return None
    return v if isinstance(v, list) else [v]


def flatten_trace(node, acc, depth=0):
    """dataflow_trace nests CliCall frames arbitrarily deep; flatten to ordered hops."""
    if depth > 64 or node is None:
        return
    if isinstance(node, list):
        if node and node[0] == "CliLoc" and len(node) > 1:
            loc, text = node[1][0], node[1][1]
            acc.append({"file": loc.get("path"), "line": loc.get("start", {}).get("line"),
                        "expr": (text or "").strip()[:160]})
            return
        if node and node[0] == "CliCall" and len(node) > 1:
            inner = node[1]
            if inner and isinstance(inner[0], list) and len(inner[0]) > 1:
                loc, name = inner[0][0], inner[0][1]
                acc.append({"file": loc.get("path"), "line": loc.get("start", {}).get("line"),
                            "expr": f"call {name}"})
            for part in inner[1:]:
                flatten_trace(part, acc, depth + 1)
            return
        for part in node:
            flatten_trace(part, acc, depth + 1)


_SRC = {}
_TOP = re.compile(r"^(func|var|const|type)\b")
_VAR = re.compile(r"^(?:var\s+)?\t?(\w+)(?:\s*,\s*\w+)*(?:\s+[^=]+)?\s*=")


def go_package_decl(path, line):
    """The package-level declaration enclosing `line` in a gofmt'd Go file, as
    (name, start_line), or None. Opengrep gives no enclosing context inside a
    package-level closure — `var h = withUser(func(w, r) {...})` — which is
    exactly how many Go handlers are written; without this they drop out of
    every composition query (measured: filebrowser's command handler)."""
    if path not in _SRC:
        try:
            _SRC[path] = pathlib.Path(path).read_text(errors="replace").splitlines()
        except OSError:
            _SRC[path] = []
    src = _SRC[path]
    for i in range(min(line, len(src)) - 1, -1, -1):
        text = src[i]
        if text.startswith(("var (", "const (")):
            return None                          # inside a block: handled below
        if _TOP.match(text):
            if text.startswith("var "):
                m = _VAR.match(text)
                return (m.group(1), i + 1) if m else None
            return None                          # func/type/const: not a closure var
        if text.startswith("\t") and i and _VAR.match(text) and _in_var_block(src, i):
            return _VAR.match(text).group(1), i + 1
    return None


def _in_var_block(src, i):
    for j in range(i - 1, -1, -1):
        if src[j].startswith("var ("):
            return True
        if src[j] and not src[j][0].isspace() and not src[j].startswith(("//", ")")):
            return False
        if src[j].startswith(")"):
            return False
    return False


JS_EXT = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx")   # tools/corpus.py's javascript
_JS_TEST_NAME = re.compile(r"\.(?:test|spec)\.[^/]*$")
# tools/corpus.py's php; its own tuple, never JS_EXT's: a PHP point needs no --anchors,
# takes its own test rule and anchors, and has no function_column (php-map C59, impact-2 H5)
PHP_EXT = (".php", ".phtml")


def is_test(path):
    """Test code: Go by file suffix and testdata/; Python by pytest's file names
    and a tests/ or testing/ directory; Java by a src/test/ directory (Maven's
    and Gradle's layout); JavaScript/TypeScript by a __tests__/, test/ or tests/
    directory and *.test.* / *.spec.* names (jest's and mocha's layouts); PHP by a
    tests/ or test/ directory and a *Test.php name (PHPUnit's layout, php-map C27)."""
    if path.endswith(PHP_EXT):
        return path.endswith("Test.php") or any(d in f"/{path}" for d in ("/test/", "/tests/"))
    if path.endswith(JS_EXT):
        return (bool(_JS_TEST_NAME.search(path.rsplit("/", 1)[-1]))
                or any(d in f"/{path}" for d in ("/__tests__/", "/test/", "/tests/")))
    if path.endswith(".py"):
        base = path.rsplit("/", 1)[-1]
        return (base.startswith("test_") or base.endswith("_test.py") or base == "conftest.py"
                or any(d in f"/{path}" for d in ("/tests/", "/testing/")))
    if path.endswith(".java"):
        return "/src/test/" in f"/{path}"
    return path.endswith("_test.go") or "/testdata/" in f"/{path}"


# A JLS 3.3 unicode escape: a backslash preceded by an even number of
# backslashes, then `u`. Counted anywhere in the file, with no literal tracking:
# `"\u0022 + exec(c) + \u0022"` closes and reopens the literal (java-map C47).
_JLS_ESCAPE = re.compile(r"(?<!\\)(?:\\\\)*\\u")
_BIDI = re.compile("[\u202a-\u202e\u2066-\u2069]")


def java_escapes(path):
    """does the .java file at `path` hold a JLS unicode escape? None when it
    cannot be read: an unreadable file is never reported clean"""
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return bool(_JLS_ESCAPE.search(text))


def hidden(c):
    return unicodedata.category(c) in ("Cf", "Cc") and c not in "\t\r"   # CR: a CRLF file is clean


_JAVA_SRC = {}


def declaration_hides(path, fname, fline, line):
    """does any line from `fline` (where the engine starts the method, annotations
    included) through `line` (the hit) hold a format or control character? The
    engine cuts a name at one (`audit\u202eLog` is `audit`), so the name alone
    cannot show it (TJ15(b)). No attempt is made to find the declaration line:
    every line in the range counts, body lines included. That over-counts, which
    C47 accepts: the counter means "look here". `fname` is unused."""
    if path not in _JAVA_SRC:
        # lines numbered as the engine numbers them: by LF only. A lone CR ends no
        # engine line (a CR-only file is one line), and str.splitlines() would also
        # break at \x0b \x0c \x1c-\x1e \x85 \u2028 \u2029, hiding those characters
        # and shifting every later line number
        try:
            with open(path, encoding="utf-8", errors="replace", newline="") as f:
                _JAVA_SRC[path] = f.read().split("\n")
        except OSError:
            _JAVA_SRC[path] = []
    src = _JAVA_SRC[path]
    return any(hidden(c) for i in range(max(fline, 1) - 1, min(line, len(src))) for c in src[i])


def visible(name):
    """`name` with every Cf, C0 and C1 character written as \\uXXXX (C47)"""
    return "".join(f"\\u{ord(c):04x}" if unicodedata.category(c) in ("Cf", "Cc") else c for c in name)


_POSITION = re.compile(r"[1-9][0-9]*")
NAME_CAP = 200
CUT_MARK = "\\u2026"                 # jsmap.js's marker: escaping never produces U+2026
_NAME_UNIT = re.compile(r"\\u[0-9a-fA-F]{4}|\\.|.", re.S)
_HIGH = re.compile(r"\\u[dD][89abAB]")
_LOW = re.compile(r"\\u[dD][c-fC-F]")


def load_anchors(path):
    """jsmap.js anchors output -> ({file: [(start line, start col, end line, end col,
    kind, name)]}, {files whose parse failed}). A line that is neither a 7-field span
    with positive integer positions and a name nor `#count\tanchor-failure\t<file>\t<n>`
    exits 2 (js-map C71). Lines end at LF only, as the lister writes them."""
    spans, failed = collections.defaultdict(list), set()
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        lines = f.read().split("\n")
    if lines[-1] == "":
        lines.pop()
    for n, line in enumerate(lines, 1):
        f = line.split("\t")
        if len(f) == 4 and f[:2] == ["#count", "anchor-failure"] and f[2] and _POSITION.fullmatch(f[3]):
            failed.add(f[2])
        elif len(f) == 7 and f[0] and f[5] and f[6] and all(_POSITION.fullmatch(x) for x in f[1:5]):
            spans[f[0]].append((int(f[1]), int(f[2]), int(f[3]), int(f[4]), f[5], f[6]))
        else:
            print(f"feed: --anchors line {n}: neither a span (7 fields, positive integer positions, "
                  "a kind and a name) nor an anchor-failure count", file=sys.stderr)
            sys.exit(2)
    return spans, failed


def js_name(name):
    """an anchor name as a JS record carries it (js-map C28, C56): every raw Cc, Cf,
    Cs, Zl or Zp character as \\uXXXX (UTF-16 units, as JSON writes them), then cut
    at NAME_CAP characters (an escape counts as one, as jsmap.js counts them) with
    CUT_MARK, never between the escapes of a surrogate pair. The lister has already
    escaped and cut, so its names pass unchanged; this holds for any --anchors file"""
    shown = "".join("".join(f"\\u{u:04x}" for u in _utf16(c))
                    if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") else c for c in name)
    units = _NAME_UNIT.findall(shown)
    cut = units[-1:] == [CUT_MARK]
    if cut:
        units.pop()
    if len(units) > NAME_CAP:
        # never between the two escapes of a surrogate pair: jsmap.js cuts the same way
        keep = NAME_CAP - 1 if _HIGH.match(units[NAME_CAP - 1]) and _LOW.match(units[NAME_CAP]) else NAME_CAP
        units, cut = units[:keep], True
    return "".join(units) + (CUT_MARK if cut else "")


def php_name(name):
    """a name from the engine as a PHP record carries it (php-map C38, C59): js_name's
    escaping and cap, then a leading `<` written as \\u003c, so a name can never read as
    feed's own <file> or K.<type> anchor (PHP cannot spell `<` in a name, the engine might)"""
    shown = js_name(name)
    return "\\u003c" + shown[1:] if shown.startswith("<") else shown


def _utf16(c):
    n = ord(c)
    if n < 0x10000:
        return [n]
    n -= 0x10000
    return [0xD800 + (n >> 10), 0xDC00 + (n & 0x3FF)]


def js_anchor(spans, line, col):
    """(function, function_line, function_column, scope) of the innermost span holding
    (line, col), the end exclusive (js-map C35, C47), else <module> at 1:1 (C56)"""
    holding = [s for s in spans if (s[0], s[1]) <= (line, col) < (s[2], s[3])]
    if not holding:
        return "<module>", 1, 1, "module"
    s = max(holding, key=lambda s: ((s[0], s[1]), (-s[2], -s[3])))
    return js_name(s[5]), s[0], s[1], s[4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_json")
    ap.add_argument("--root", required=True)
    ap.add_argument("--kind", choices=["audit", "vuln", "all"], default="all",
                    help="audit = places to review (high recall); vuln = asserted defects")
    ap.add_argument("--min-severity", choices=["INFO", "WARNING", "ERROR"])
    ap.add_argument("--anchors", help="jsmap.js anchors output: decides every .js/.ts point's anchor (js-map C47)")
    a = ap.parse_args()
    anchors = load_anchors(a.anchors) if a.anchors else None

    SEV = {"INFO": 0, "WARNING": 1, "ERROR": 2}
    data = json.loads(pathlib.Path(a.scan_json).read_text())
    stats = collections.Counter()
    if anchors and anchors[1]:
        stats["js_anchor_failure"] = len(anchors[1])

    # Every .java file the engine read, point or not: escapes can hide a file's
    # only sink from the engine (TJ15(a)). Paths are as the engine printed them,
    # so feed runs from the directory the scan ran in.
    for path in sorted({p for p in (data.get("paths") or {}).get("scanned") or [] if p.endswith(".java")}):
        found = java_escapes(path)
        if found is None:
            stats["unreadable_java"] += 1
        elif found:
            stats["unicode_escape_files"] += 1

    # The engine's per-file errors on PHP files (php-map C37, C59): a PartialParsing file can
    # give 0 points with only a warning. Counted for PHP paths only, and written only when
    # non-zero, so no other language's stats gain a key (impact-2 H2)
    php_errors = [e for e in data.get("errors") or [] if isinstance(e, dict)
                  and isinstance(e.get("path"), str) and e["path"].endswith(PHP_EXT)]
    partial = sum(1 for e in php_errors if e.get("type") == "PartialParsing"
                  or isinstance(e.get("type"), list) and e["type"][:1] == ["PartialParsing"])
    if php_errors:
        stats["engine_errors"] = len(php_errors)
    if partial:
        stats["partial_parse"] = partial

    records = []
    for r in data.get("results", []):
        stats["total"] += 1
        if any(c in r["path"] for c in "\t\r\n"):
            stats["refused_path"] += 1              # would break every TSV/line join downstream
            continue
        extra = r.get("extra", {})
        meta = extra.get("metadata", {})

        subs = [s.lower() for s in (listify(meta.get("subcategory")) or [])]
        kind = "vuln" if "vuln" in subs else ("audit" if "audit" in subs else "unlabelled")
        stats[kind] += 1
        if a.kind != "all" and kind != a.kind:
            continue
        sev = extra.get("severity", "INFO")
        if a.min_severity and SEV.get(sev, 0) < SEV[a.min_severity]:
            continue

        enc = (extra.get("enclosing_context") or [{}])[0]
        hops = []
        if extra.get("dataflow_trace"):
            stats["with_trace"] += 1
            t = extra["dataflow_trace"]
            flatten_trace(t.get("taint_source"), hops)
            for iv in t.get("intermediate_vars") or []:
                loc = iv.get("location", {})
                hops.append({"file": loc.get("path"), "line": loc.get("start", {}).get("line"),
                             "expr": iv.get("content")})
            flatten_trace(t.get("taint_sink"), hops)

        path = r["path"]
        if path.startswith(a.root):
            path = path[len(a.root):].lstrip("/")
        if "overlay_file" in meta and path != meta["overlay_file"]:
            # an overlay rule describes one file, but its `paths:` include matches
            # by suffix (js-map C111 (7)(c), (8)(d)): a point in another file is
            # dropped and counted, never a record
            stats["overlay_out_of_scope"] += 1
            continue

        cwes = sorted({int(x) for s in (listify(meta.get("cwe")) or [])
                       for x in CWE_RE.findall(str(s))})

        # The join key for composition is (file, function, function_line): a bare
        # name collides (two ServeHTTP methods in one file). A match that IS a
        # declaration (an entrypoint signature) has no enclosing context; its own
        # $F binding names it (Go only: a JS `function` line is the lister's, js-map
        # C47). No context and no $F means package level.
        binds = extra.get("metavars") or {}
        fname, fline, scope = enc.get("name"), (enc.get("start") or {}).get("line"), enc.get("kind")
        js = r["path"].endswith(JS_EXT)
        if js:
            # The anchor lister decides every .js/.ts anchor; the engine's innermost
            # context, when it gives one, is a counted cross-check (js-map C35, C47)
            if anchors is None:
                print(f"feed: {r['path']!r} is JavaScript/TypeScript: give --anchors (jsmap.js anchors)",
                      file=sys.stderr)
                sys.exit(2)
            fname, fline, fcol, scope = js_anchor(anchors[0].get(path, ()), r["start"]["line"], r["start"].get("col", 1))
            start = enc.get("start") or {}
            if enc and (scope == "module" or (start.get("line"), start.get("col")) != (fline, fcol)):
                stats["js_anchor_mismatch"] += 1
        elif not fname and r["path"].endswith(".go") and "$F" in binds and extra.get("lines", "").lstrip().startswith("func"):
            fname, fline, scope = binds["$F"].get("abstract_content"), r["start"]["line"], "function"
        elif not fname and r["path"].endswith(".go") and (decl := go_package_decl(r["path"], r["start"]["line"])):
            fname, fline, scope = decl[0], decl[1], "package-var"
        elif not fname and r["path"].endswith(".py"):
            fname, fline, scope = "<module>", 1, "module"   # module level: the file is the anchor
        elif not fname and r["path"].endswith(PHP_EXT):
            # top-level script code, a template or a top-level closure: the engine gives no
            # context, and the file is the anchor (php-map C27, C59)
            fname, fline, scope = "<file>", 1, "file"
        elif not fname:
            scope = "package"
        if r["path"].endswith(PHP_EXT) and scope == "class":
            # a class constant or property initialiser: the class is the innermost context, and
            # the type is the anchor, as Java's; gated on PHP_EXT, so a Python point whose
            # innermost context is a class keeps it (php-map C59, impact-2 H1: pip's LinkHash)
            types = [c.get("name") or "" for c in (extra.get("enclosing_context") or []) if c.get("kind") == "class"]
            fname, scope = ".".join([*(php_name(t) for t in reversed(types)), "<type>"]), "type"
        elif r["path"].endswith(PHP_EXT) and scope != "file":
            fname = php_name(fname)                     # the engine's name, escaped (C38, C59)
        if r["path"].endswith(".java"):
            # Outside a method (a field initialiser, static {}, an enum constant's
            # argument) the engine's innermost context is a class: the type is the
            # anchor, named by the engine's class chain, never parsed here (C44)
            types = [c.get("name") or "" for c in (extra.get("enclosing_context") or []) if c.get("kind") == "class"]
            if scope == "class" or not fname:
                fname, scope = ".".join([*reversed(types), "<type>"]), "type"
                fline = fline if types else 1
            shown = visible(fname)
            if shown != fname or (scope == "function" and isinstance(fline, int)
                                  and declaration_hides(r["path"], fname, fline, r["start"]["line"])):
                stats["invisible_names"] += 1
            fname = shown
            if _BIDI.search(extra.get("lines") or ""):
                stats["bidi_lines"] += 1

        where = {
            "file": path,
            "line": r["start"]["line"],
            "end_line": r.get("end", {}).get("line"),
            "function": fname,
            "function_line": fline,
        }
        if js:
            where["function_column"] = fcol             # JS only: Go/Python/Java records stay byte-identical
        where.update(scope=scope, test=is_test(path))
        records.append({
            "id": extra.get("fingerprint"),
            "kind": kind,
            "rule": r["check_id"].split(".")[-1],
            "says": (extra.get("message") or "").strip(),
            "where": where,
            "code": (extra.get("lines") or "").strip()[:400],
            "bindings": {k: v.get("abstract_content")
                         for k, v in (extra.get("metavars") or {}).items()} or None,
            "flow": hops or None,
            "labels": {
                # The composition keys. Generated rules carry role/facet/api in
                # metadata; seed rules used `poi:` for the role. Without these
                # every source ∩ sink query silently returns nothing.
                "role": meta.get("role") or meta.get("poi"),
                "facet": meta.get("facet"),
                "api": meta.get("api"),
                "severity": sev,
                "category": meta.get("category"),
                "technology": listify(meta.get("technology")),
                "cwe": cwes or None,
                "owasp": listify(meta.get("owasp")),
                "confidence": meta.get("confidence"),
                "likelihood": meta.get("likelihood"),
                "impact": meta.get("impact"),
                # "overlay": from a per-project rule (build/overlay.py), else "map"
                "origin": "overlay" if meta.get("overlay") else "map",
            },
            "fix": extra.get("fix"),
        })

    # A per-project overlay rule re-finds many sites a map rule already found
    # (a typed parameter also has a uniform name). One site is one point: keep
    # the map's record and drop the overlay duplicate.
    have = {(r["where"]["file"], r["where"]["line"], r["where"]["end_line"],
             r["labels"]["api"], r["labels"]["role"])
            for r in records if r["labels"]["origin"] == "map"}
    for rec in records:
        k = (rec["where"]["file"], rec["where"]["line"], rec["where"]["end_line"],
             rec["labels"]["api"], rec["labels"]["role"])
        if rec["labels"]["origin"] == "overlay" and k in have:
            stats["overlay_duplicate"] += 1
            continue
        stats["emitted"] += 1
        print(json.dumps(rec, separators=(",", ":")))

    print(json.dumps(dict(stats), separators=(",", ":")), file=sys.stderr)


if __name__ == "__main__":
    main()
