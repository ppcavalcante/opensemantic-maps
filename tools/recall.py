#!/usr/bin/env python3
"""
Measured recall and over-match of generated rules against the go/types oracle.

    go build -C tools/oracle/go -o "$PWD/scan-results/oracle" .
    (cd corpus/caddy && ../../scan-results/oracle ./... > ../../scan-results/caddy.oracle.tsv)
    python3 tools/feed.py scan-results/caddy.json --root corpus/caddy > poi.jsonl
    python3 tools/recall.py maps/go.yaml scan-results/caddy.oracle.tsv poi.jsonl

For every (entry, role) it compares the sites the oracle resolved exactly with
the points the rule produced:

    recall    oracle sites covered by a point for the same api / oracle sites
    extra     points for the api that cover no oracle site — over-match

The oracle counts only the FORM the rule is meant to match (a config field
counts writes and literal keys, a source field counts reads, a function counts
calls). Function VALUES (`f := exec.Command`) are reported separately: the
pattern engine cannot see them, by design (ENGINE-NOTES §9).

Entries with a `match:` override are skipped: their rule matches a deliberate
subset (fmt.Fprintf only into a ResponseWriter) that the oracle cannot know.
For JavaScript, a call or `new` site whose `#literal` line holds every position
of the entry's `skip_literal` is left out the same way, for that entry only: C94
gives it no point by design (`require('lodash')`); their number is printed
beside the TOTAL as `skipped literal <n>` (js-map C121, C127). A PHP map does the same
for an include whose operand the oracle marks `#literal` (php-map C42, C61).
Test files are excluded on both sides. A PHP run drops the oracle's sites in the
files feed.is_test flags, counted as `test-file sites <n>` beside the TOTAL, and
exits 3 when no site is left (php-map C130). `--map-only` ignores points from the
per-project overlay (build/overlay.py), giving the map's own recall.
`--scan <scan.json>` sets apart files the engine never read (its default
ignores skip test/ directories): not a map miss, reported as a count.

A JavaScript map is one of several over one oracle TSV (express-map C18, C41, C49):
its sites are its own surface's ids; a site whose id is another JS surface's (the
`# base:` surface, or that of another `lang: javascript` map in the map's directory)
is other-map, and on a map whose surface holds Express ids a Node-id site with a
`shape=` tag is also its inherited site. Beside the framework line it prints
`sites N, inherited K, other-map M, outside 0`, and exits 3 when N - K + M is not
the TSV's site count, an id is in no surface, or N is 0 (a map is run only on a
corpus of its list). Another map's `#literal` lines are skipped; the `express-*`
`#count` categories are accepted from every TSV and printed only on such a map's
TOTAL line. `#typings` lines are keyed by typing set: the Node set and `#node` must
equal the surface's (or its base's) headers, an `express<N>` set appears at most
once, and a map whose surface holds Express ids needs exactly one, equal to one of
its `# typings: express<N> …` headers (exit 4 otherwise).

A PHP map (php-map C25, C52-C54) is closed over its surface, like Python, Java and
JavaScript: a site whose id is in no surface exits 3, while the oracle's own
`#count not-in-surface` is a count. Its TSV holds exactly one `#phpstan` line, equal to
the surface's `# phpstan-stubs:` header (exit 4 otherwise), and its `#count` categories
are COUNTED_PHP, each row a line. An overlay record needs --overlay, as on JavaScript.
build/lang/php.py is imported inside the PHP branch only (php-map impact-2 H3).

On a map whose surface holds Express ids (express-map slice 4):
- every Express site carries one `shape=` tag of the closed set SHAPES, read by
  position (exit 2 on an unknown tag, or none on an Express-id site; C56);
- an inherited site (a Node-id site so tagged) counts under the Express row X.m
  whose Node parent it is (the nearest ancestor of X holding the member, C41),
  in the denominator only when X.m is mapped; an Express point credits such a
  site one to one (one point, one site) with equal labels (C19, C36); the Node
  map's lines never see that credit;
- beside the sites line it prints `claimed map-alone F/C (P%)` (with
  --map-only; the sites whose tag is claimed, C30, C43), `no-callback-row N` (an
  inline-route site with no Express call of a `callback=` row at or above it in
  its file, C37) and `shapes <tag>=<n> …`, whose counts sum to N (C56);
- `--c9 FILE` (the 65 rows of docs/plans/express-map/evidence/c9-rows.tsv, its
  sha256 pinned, each a Node site of this TSV, else exit 3; C57, C65) prints
  `c9 overlay F/65` (every point, Node or Express, the overlays' included) or,
  with --map-only, `c9 claimed-map F/C` (the rows whose site is claimed); a row
  is found by a Node point of its id's hierarchy or by an Express point of the
  inherited row whose parent it is, one to one, with the row's labels (C9, C19).
"""
import collections, hashlib, json, os, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
from common import labels_of, load_map, load_surface, name_groups   # noqa: E402
from lang.python import WRITE_ROLES as PY_WRITE_ROLES                # noqa: E402


# the oracle's #count categories (C36, C63(5)), in TOTAL suffix order
COUNTED = ("any", "unchecked", "not-in-surface", "shadowed", "removed-module", "dunder",
           "private-name", "ambiguous", "refused-path")
# the Java oracle's (java-map C32, C42): a Java map uses these instead
COUNTED_JAVA = ("not-in-surface", "refused-path", "error-file", "erroneous-supertype", "module-info",
                "unicode-escape", "excluded-module", "unresolved", "constant", "array-member")
JAVA_WRITE_ROLES = ("config", "sink")
# the JS/TS oracle's (jsmap.js oracle; js-map 03 "oracle", C99 (2)): none is a site
COUNTED_JS = ("not-in-surface", "refused-path", "refused-read", "error-file", "semantic-file", "event-generic",
              "unicode-escape", "declare-module", "declare-global", "no-default-lib", "lib-reference",
              "qualifier-read", "fact-name-skipped")
# the PHP oracle's (php-map C53; tools/oracle/php/launch.py COUNTED_PHP): none is a site; one
# row per (category, file, line), so a count is of lines (php-map C129)
COUNTED_PHP = ("not-in-surface", "refused-path", "error-file", "internal-error", "rule-error", "shadowed",
               "runtime-reflection", "fact-name-skipped", "overrides-builtin", "stream-wider",
               "not-kept-extension", "removed-at-phpversion", "dynamic-callee")
# the oracle's Express categories (express-map C16, C28, C55, C63): accepted from every
# JS TSV, printed only on the TOTAL line of a map whose surface holds Express ids (C49)
COUNTED_EXPRESS = ("express-not-in-surface", "express-event-generic", "express-fact-name-skipped",
                   "express-augment", "express-closure")
# the oracle's shape tag, a fifth column on a site whose receiver's chain holds an
# Express type (express-map C30, C36): a Node-id site so tagged is the Express map's
# inherited site (C41). The closed set, claimed first (jsmap.js SHAPES; C35, C42, C56)
SHAPES = ("inline-route", "typed", "chain", "module", "maker",
          "alias", "wrapper", "destructured", "untyped-receiver", "other")
CLAIMED = SHAPES[:5]
# the C# oracle's (csharp-map C67, C90; tools/oracle/csharp/CsMap/Oracle.cs Categories), in its
# order: none is a site, and each row is a count of uses in one file. A non-zero CS_FATAL count
# fails the corpus with no TOTAL (C45); `shadow-unreached` is reported only (C90)
COUNTED_CSHARP = ("not-in-surface", "refused-path", "syntax-error-file", "razor-error-file", "timeout-file",
                  "semantic-error", "unbound", "unbound-surface-name", "expression-too-complex", "shadowed",
                  "package-overridden", "escaped-spelling", "fact-name-skipped", "line-remap", "viewimports-skipped",
                  "import-skipped", "unevaluated-property", "unevaluated-condition", "shadow-unreached")
CS_FATAL = ("syntax-error-file", "razor-error-file", "timeout-file")
# C49 (c), C58, C77: the C# oracle's shape tags on handler and bound-data sites, and the tags the
# claimed map-alone bar counts; Express's SHAPES and CLAIMED are its own
CS_SHAPES = ("direct-base", "partial-part", "indirect-base", "method-group", "lambda", "other", "property", "component")
CS_CLAIMED = frozenset({"direct-base", "lambda", "property", "component"})
CS_TAGGED = ("handler", "param")                  # the site kinds a shape tag is read on (C77, C89)
# express-map C57, C65: the C9 rows, extracted once in slice 1; recall --c9 takes
# that file only
C9_ROWS = 65
C9_SHA256 = "722f8a1d2bb4f3c84dd25224151ee2724363f50331d4d325120682a1711901ab"


JS_KIND_FORMS = {"function": {"call"}, "method": {"call"}, "class": {"new"}, "variable": {"read", "write"},
                 "property": {"read", "write"}, "event": {"event"}, "interface": set()}


def forms_for(sym, role, lang=None):
    if lang == "javascript":
        # js-map C68, C79: the kind's own forms, then on every kind `callable`
        # adds call and `constructible` adds new (an interface has none of its own)
        from lang.javascript import parse_detail
        _, flags = parse_detail(sym.detail)
        return (JS_KIND_FORMS[sym.kind] | ({"call"} if "callable" in flags else set())
                | ({"new"} if "constructible" in flags else set()))
    if lang == "java":
        # C32: a construction or a constructor reference (`T::new`); a call or a
        # method reference (`Files::exists`); `@A` is a ref of A; a field is read,
        # and in a WRITE role also written. Nothing is a function value in Java.
        if sym.kind == "annotation":
            return {"ref"}
        if sym.kind in ("field", "enum-constant"):
            return {"ref"} | ({"write"} if role in JAVA_WRITE_ROLES else set())
        return {"call", "ref"}
    if lang == "csharp":
        # csharp-map 03 `tools/recall.py`, C89, C102, C104: a method is called; a property or field
        # read, and in a WRITE role also written; an event read and written (subscribed); a type
        # or construct is constructed (call) or used as an attribute (attr). An entrypoint label
        # adds the handler kind, a source label on a class, method or attribute the param kind
        # (C116 (4)); a binding attribute labelled source takes param only; an interface or an
        # enum is no mapped kind. lang.csharp only here, never at module level
        from lang.csharp import WRITE_ROLES as CS_WRITE_ROLES, BOUND_PARAMETER, BOUND_PROPERTY, COMPONENT_PARAMETER
        if sym.kind in ("interface", "enum"):
            return set()
        if sym.kind in ("property", "field"):
            return {"ref"} | ({"write"} if role in CS_WRITE_ROLES else set())
        if sym.kind == "event":
            return {"ref", "write"}
        if role == "source" and sym.id in BOUND_PARAMETER + BOUND_PROPERTY + COMPONENT_PARAMETER:
            return {"param"}
        forms = {"call"} if sym.kind == "method" else {"call", "attr"}
        if role == "entrypoint" and sym.kind in ("method", "class"):
            forms.add("handler")
        if role == "source" and sym.kind in ("method", "class", "attribute"):
            forms.add("param")
        return forms
    if lang == "php":
        # php-map C54: a call (`new` is printed as call) of every kind but these two; a
        # superglobal is read only (C41 excludes writes on both sides); a property is read,
        # and in a WRITE role also written. lang.php only here, never at module level (H3)
        from lang.php import WRITE_ROLES as PHP_WRITE_ROLES
        if sym.kind == "variable":
            return {"ref"}
        if sym.kind == "property":
            return {"ref"} | ({"write"} if role in PHP_WRITE_ROLES else set())
        return {"call"}
    if sym.kind in ("func", "method", "imethod"):
        return {"call"}
    # Python kinds (a `detail` is never parsed): a WRITE-role variable, alias,
    # attribute or property is matched bare, so every read is a point (C69, C70)
    write = {"write"} if role in PY_WRITE_ROLES else set()
    if sym.kind in ("function", "class"):
        return {"call"}
    if sym.kind in ("variable", "alias"):
        return {"ref", "call"} | write
    if sym.kind in ("attribute", "property"):
        return {"ref"} | write
    if sym.kind == "var":
        return {"ref", "call"}
    if sym.kind == "field":
        return {"write", "key"} if role in ("config", "sink") else {"ref"}
    if sym.detail.startswith("struct"):
        return {"lit"}
    if sym.detail.startswith("func("):
        return {"decl"}
    return {"call"}


def js_hierarchy(surface):
    """-> api -> api and every surface id with its member on a class or interface
    above or below its owner (the `bases=` closure of lang.javascript.Index); an
    event's key may hold a dot, so it is split at `.event:`"""
    from lang.javascript import Index
    idx = Index(surface)

    def hierarchy(api):
        t, sep, m = api.partition(".event:")
        if not sep:
            t, _, m = api.rpartition(".")
        else:
            m = "event:" + m
        return {f"{x}.{m}" for x in idx.ancestors(t) + idx.subtypes(t) if f"{x}.{m}" in surface} | {api}
    return hierarchy


def owner_member(api):
    """(owner, member) of a JS id; an event's key may hold a dot, so it is split at `.event:`"""
    t, sep, m = api.partition(".event:")
    if sep:
        return t, "event:" + m
    t, _, m = api.rpartition(".")
    return t, m


def inherited_rows(surface, base):
    """{Node id O.m: Express id X.m} for every `inherited` row X.m of an Express surface:
    O is the nearest ancestor of X (across both surfaces) whose row O.m is in the Node
    surface, the id the oracle gives such a use (express-map C41, as validate's parent,
    C67); a Node id two rows would claim exits 3"""
    from lang.javascript import Index, parse_detail
    idx = Index(surface, base)
    out = {}
    for sid in sorted(surface):
        if "inherited" not in parse_detail(surface[sid].detail)[1]:
            continue
        owner, member = owner_member(sid)
        parent = next((f"{a}.{member}" for a in idx.ancestors(owner)[1:] if f"{a}.{member}" in base), None)
        if parent is None:
            continue
        if parent in out:
            print(f"error: {parent}: the Node parent of both {out[parent]} and {sid} (express-map C41)", file=sys.stderr)
            sys.exit(3)
        out[parent] = sid
    return out


def one_to_one(sites, points, covers):
    """a maximum matching of points to sites, each point crediting at most one site and
    each site credited at most once (express-map C19, C36) -> the credited sites"""
    sites, owner = sorted(sites), {}

    def augment(s, seen):
        for j, p in enumerate(points):
            if j in seen or not covers(p, s):
                continue
            seen.add(j)
            if j not in owner or augment(owner[j], seen):
                owner[j] = s
                return True
        return False
    for s in sites:
        augment(s, set())
    return set(owner.values())


def covers(p, s):
    """a point (file, start, end[, …]) covers a site (file, line)"""
    return p[0] == s[0] and p[1] <= s[1] <= p[2]


def shape_rank(a, b):
    """of two tags of one site line, the one first in SHAPES (claimed first, C56)"""
    return a if b is None or (a is not None and SHAPES.index(a) <= SHAPES.index(b)) else b


JS_EXT = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx")   # tools/corpus.py's javascript
PHP_EXT = (".php", ".phtml")                                              # tools/corpus.py's php (php-map C54)
CS_EXT = (".cs", ".cshtml", ".razor")                                     # tools/corpus.py's csharp (csharp-map C88)
CS_VIEWS = (".cshtml", ".razor")                                          # read through their shadows (C87)


def shown(path):
    """a JS/TS, PHP or C# path as a listing prints it (js-map C56, php-map C38, csharp-map C44):
    every Cc, Cf, Cs, Zl or Zp character as \\uXXXX in UTF-16 units, as feed.py writes names;
    other paths unchanged"""
    if not path.endswith(JS_EXT + PHP_EXT + CS_EXT):
        return path
    out = []
    for c in path:
        if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp"):
            n = ord(c)
            units = [n] if n < 0x10000 else [0xD800 + ((n - 0x10000) >> 10), 0xDC00 + ((n - 0x10000) & 0x3FF)]
            out.append("".join(f"\\u{u:04x}" for u in units))
        else:
            out.append(c)
    return "".join(out)


def overlay_tsv_sha256(path):
    """the `# tsv-sha256: <hex>` an overlay's leading comment block records
    (build/overlay_javascript.py render()), or None"""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith("#"):
                break
            m = re.fullmatch(r"# tsv-sha256: ([0-9a-f]{64})\n?", line)
            if m:
                return m.group(1)
    return None


def surface_binding(path):
    """the #node and #typings lines a JS surface's `# node-runtime:` and `# typings:`
    headers stand for (C54), or None when either header is missing"""
    head = {}
    for line in (ROOT / path).read_text().splitlines():
        if not line.startswith("#"):
            break
        for key in ("node-runtime", "typings"):
            if line.startswith(f"# {key}: "):
                head[key] = line[len(f"# {key}: "):]
    if set(head) != {"node-runtime", "typings"}:
        return None
    return [f"#node\t{head['node-runtime']}\t-\t0", f"#typings\t{head['typings']}\t-\t0"]


def phpstan_binding(path):
    """the #phpstan line a PHP surface's `# phpstan-stubs: <phar sha256> <stubs commit>` header
    stands for (php-map C52), or None when the header block holds no such line or two"""
    heads = []
    for line in (ROOT / path).read_text().splitlines():
        if not line.startswith("#"):
            break
        if line.startswith("# phpstan-stubs:"):
            heads.append(re.fullmatch(r"# phpstan-stubs: ([0-9a-f]{64}) ([0-9a-f]{40})", line))
    if len(heads) != 1 or heads[0] is None:
        return None
    return f"#phpstan\t{heads[0].group(1)}\t{heads[0].group(2)}\t0"


def express_typings(path):
    """{typing set: the `#typings` line} for a surface's `# typings: express<N> …` headers
    (express-map C15, C49)"""
    out = {}
    for line in (ROOT / path).read_text().splitlines():
        if not line.startswith("#"):
            break
        m = re.fullmatch(r"# typings: ((express\d+) .*)", line)
        if m:
            out[m.group(2)] = f"#typings\t{m.group(1)}\t-\t0"
    return out


def dotnet_binding(path):
    """the #dotnet line a C# surface's `# dotnet-ref: <sha256> <sdk>` header stands for
    (csharp-map C68), or None when the header block holds no such line or two"""
    heads = []
    for line in (ROOT / path).read_text().splitlines():
        if not line.startswith("#"):
            break
        if line.startswith("# dotnet-ref:"):
            heads.append(re.fullmatch(r"# dotnet-ref: ([0-9a-f]{64}) ([0-9A-Za-z.+-]+)", line))
    if len(heads) != 1 or heads[0] is None:
        return None
    return f"#dotnet\t{heads[0].group(1)}\t{heads[0].group(2)}\t0"


def load_feed():
    """tools/feed.py as a module (is_test, Shadows), loaded from recall's own directory as build/
    is (ROOT), never from sys.path: it runs under `python -I` too"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("feed", ROOT / "tools" / "feed.py")
    feed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(feed)
    return feed


def surface_base(path):
    """the surface a JS surface's `# base: <file> <sha256>` header names, beside it, or None"""
    p = ROOT / path
    with open(p, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                break
            m = re.fullmatch(r"# base: (\S+) [0-9a-f]{64}\n?", line)
            if m:
                return str(p.parent / m.group(1))
    return None


def other_js_surfaces(map_path, doc):
    """the ids of every other surface a JS map's sites may come from (express-map C18,
    C41): its surface's base, and the surface (with its base) of each other
    `lang: javascript` map in the map's directory"""
    paths = {surface_base(doc["surface"])}
    here = pathlib.Path(map_path).resolve()
    for other in sorted(here.parent.glob("*.yaml")):
        if other.resolve() == here:
            continue
        with open(other, encoding="utf-8", errors="replace") as f:
            head = [next(f, "") for _ in range(50)]
        if "lang: javascript\n" not in head:
            continue
        surface = load_map(other)["surface"]
        paths |= {surface, surface_base(surface)}
    ids = set()
    for p in sorted(x for x in paths if x):
        ids |= set(load_surface(p))
    return ids


def c9_line(rows, recs, inherit_of, node_site, base_path, map_only):
    """express-map C9, C19, C57, C65: of the C9 rows (id, role, facet, file, line), those
    a point finds: a Node point of the id's hierarchy (the Node map's own rule, js-map C34
    (1)) or an Express point of the inherited row whose parent the id is, one to one,
    each with the row's role and facet. `c9 overlay F/65` counts every point given;
    with --map-only, `c9 claimed-map F/C` counts the rows whose site's tag is claimed"""
    hierarchy = js_hierarchy(load_surface(base_path))
    found = set()
    for i, (sid, role, facet, f, ln) in enumerate(rows):
        group = hierarchy(sid)
        if any(covers(p, (f, int(ln))) and p[3] in group and p[4:] == (role, facet) for p in recs):
            found.add(i)
    rest = [i for i in range(len(rows)) if i not in found]
    xpts = [p for p in recs if p[3] in inherit_of.values()]
    found |= one_to_one(rest, xpts, lambda p, i: covers(p, (rows[i][3], int(rows[i][4])))
                        and p[3] == inherit_of.get(rows[i][0]) and p[4:] == tuple(rows[i][1:3]))
    if not map_only:
        return f"c9 overlay {len(found)}/{len(rows)}"
    claimed = {i for i, r in enumerate(rows) if node_site.get((r[0], r[3], int(r[4]))) in CLAIMED}
    return f"c9 claimed-map {len(found & claimed)}/{len(claimed)}"


def main():
    map_path, oracle_path, poi_path = sys.argv[1:4]
    map_only = "--map-only" in sys.argv[4:]        # ignore per-project overlay points
    # --scan <scan.json>: files the engine did not read (its default ignores
    # skip test/ and tests/ directories) are reported apart, not as misses
    scan = sys.argv[sys.argv.index("--scan") + 1] if "--scan" in sys.argv else None
    # --overlay <overlay.yaml>: the per-project overlay the records were scanned
    # with; its header must name the sha256 of this oracle TSV (js-map C111 (7)(f))
    overlay = sys.argv[sys.argv.index("--overlay") + 1] if "--overlay" in sys.argv[4:-1] else None
    # --c9 <rows>: the 65 C9 label rows (express-map C57, C65), on an Express map
    c9 = sys.argv[sys.argv.index("--c9") + 1] if "--c9" in sys.argv[4:-1] else None
    # --shadows <manifest> --shadows-sha256 <hex>: a C# run's shadow manifest and the sha256 its
    # TSV's #shadows line names, so a scanned shadow counts its view as read (csharp-map C81, C87)
    shadows_path = sys.argv[sys.argv.index("--shadows") + 1] if "--shadows" in sys.argv[4:-1] else None
    shadows_sha = sys.argv[sys.argv.index("--shadows-sha256") + 1] if "--shadows-sha256" in sys.argv[4:-1] else None
    if overlay is not None:
        want = overlay_tsv_sha256(overlay)
        have = hashlib.sha256(pathlib.Path(oracle_path).read_bytes()).hexdigest()
        if want != have:
            print(f"error: {overlay}: tsv-sha256 {want or '(none)'} is not the sha256 of {oracle_path} ({have}): "
                  "the overlay was built from another oracle run", file=sys.stderr)
            sys.exit(2)
    doc = load_map(map_path)
    surface = load_surface(doc["surface"])

    oracle = collections.defaultdict(set)          # (api, form) -> {(file, line)}
    checked = set()                                # files the oracle type-checked
    counted = collections.Counter()                # #count category -> uses (C36)
    lang = doc["lang"]
    java = lang == "java"
    js = lang == "javascript"
    php = lang == "php"
    cs = lang == "csharp"
    closed = lang in ("python", "java", "javascript", "php", "csharp")   # a Go oracle reports ids of every map
    categories = (COUNTED_JAVA if java else COUNTED_JS if js else COUNTED_PHP if php else COUNTED_CSHARP if cs
                  else COUNTED)
    if (shadows_path or shadows_sha) and not cs:
        print(f"error: --shadows is a C# map's (C# map guard, csharp-map C87), not {lang}'s", file=sys.stderr)
        sys.exit(2)
    if bool(shadows_path) != bool(shadows_sha):
        print("error: --shadows and --shadows-sha256 go together (csharp-map C81)", file=sys.stderr)
        sys.exit(2)
    # express-map C18, C41, C49: a JS map's sites are its own surface's; another JS
    # surface's are other-map, an Express-map inherited site is both
    express = js and any(i.startswith("express.") for i in surface)
    other = (other_js_surfaces(map_path, doc) - set(surface)) if js else set()
    accepted = categories + COUNTED_EXPRESS if js else categories
    if express:
        categories = categories + COUNTED_EXPRESS
    if c9 and not express:
        print(f"error: --c9 needs a map whose surface holds Express ids, not {doc['surface']}", file=sys.stderr)
        sys.exit(2)
    shape_count = collections.Counter()            # Express map: tag -> its site lines (C56)
    site_tag = {}                                  # Express map: (id, file, line) -> tag
    node_site = {}                                 # Express map: (Node id, file, line) -> tag or None
    inherited = collections.defaultdict(dict)      # Express map: (Node id, form) -> {(file, line)}
    calls = collections.defaultdict(list)          # Express map: file -> [(line, id)] of its call sites
    per_map = collections.Counter()                # JS: own, inherited, other-map site lines
    typing_sets = collections.defaultdict(list)    # JS: Express typing set -> its #typings lines
    tags = (("#file", "#count", "#jdk") if java else ("#file", "#count", "#node", "#typings", "#framework", "#unresolved") if js
            else ("#file", "#count", "#phpstan") if php else ("#file", "#count", "#dotnet", "#extra") if cs
            else ("#file", "#count"))
    jdk = []                                       # the Java oracle's #jdk lines (C42)
    phpstan = []                                   # the PHP oracle's #phpstan lines (php-map C52)
    test_sites = 0                                 # PHP, C#: site lines in files feed.is_test flags (C130, C77)
    if php or cs:
        # tools/feed.py's is_test, the points' own test flag (load_feed)
        feed = load_feed()
        php_is_test = feed.is_test
    dotnet, shadow_lines = [], []                  # C#: the #dotnet and #shadows lines (C68, C81)
    extras = collections.defaultdict(set)          # C#: (id, file) -> the lines of its #extra lines (C104)
    cs_tag = {}                                    # C#: (id, kind, file, line) -> shape tag (C77)
    binding = []                                   # the JS oracle's #node and #typings lines (C54)
    outside = collections.Counter()                # JS: site ids outside the surface
    framework = set()                              # JS: (id, file, line) of each #framework site
    unresolved = 0                                 # JS: #unresolved lines
    literal = {}                                   # JS: (id, file, line) -> {literal argument positions}
    has_count = False
    # Java, JS and PHP lines are read untranslated: C42, C54 and php-map C52 compare #jdk,
    # #node, #typings and #phpstan byte for byte, so a CR is refused, never turned into a newline
    # read as UTF-8 whatever the locale; a byte that is not becomes a lone surrogate
    # (surrogateescape), found on its own line and refused there, never a traceback
    tsv = open(oracle_path, encoding="utf-8", errors="surrogateescape",
               newline="\n" if java or js or php or cs else None)
    for n, line in enumerate(tsv, 1):
        if not line.isascii():
            try:
                line.encode("utf-8")
            except UnicodeEncodeError:
                print(f"error: {oracle_path}:{n}: not UTF-8", file=sys.stderr)
                sys.exit(2)
        row = line.rstrip("\n").split("\t")
        if (java or js or php or cs) and "\r" in line:
            print(f"error: {oracle_path}:{n}: malformed oracle line (a carriage return)", file=sys.stderr)
            sys.exit(2)
        if row[0] in ("#call", "#fact"):
            continue                               # call edges, facts: not sites
        if not cs and (row[0] in ("#dotnet", "#shadows", "#extra") or row[0] == "#count" and len(row) > 1
                       and row[1] in COUNTED_CSHARP and row[1] not in accepted):
            # a C# oracle's line on another map: refused by name, never read as that map's
            # (csharp-map C30; red-team-2 F13)
            print(f"error: {oracle_path}:{n}: a C# oracle line on a {lang} map (C# map guard)", file=sys.stderr)
            sys.exit(2)
        if cs and row[0] == "#shadows":
            # C81: `#shadows\t<sha256 of the manifest>`, one at most
            if len(row) != 2 or not re.fullmatch(r"[0-9a-f]{64}", row[1]) or shadow_lines:
                print(f"error: {oracle_path}:{n}: malformed oracle line (#shadows)", file=sys.stderr)
                sys.exit(2)
            shadow_lines.append(row[1])
            continue
        if (js or php or cs) and row[0] == "#literal":
            # C128 (2): `#literal\t<id>\t<file>\t<line>\t<i>[,<i>…]`, beside a call or `new` site;
            # PHP's marks an include operand built of literal leaves only (php-map C42, C61)
            if not (len(row) == 5 and row[3].isascii() and row[3].isdigit()
                    and all(i.isascii() and i.isdigit() for i in row[4].split(","))):
                print(f"error: {oracle_path}:{n}: malformed oracle line", file=sys.stderr)
                sys.exit(2)
            key = (row[1], row[2], int(row[3]))
            if key not in literal and row[1] in other:
                continue                           # the other map's mark (express-map C49)
            if key in literal or row[1] not in surface:
                # one mark per site line, of a surface id (the oracle prints no other)
                print(f"error: {oracle_path}:{n}: a duplicate `#literal` line or one whose id is not "
                      f"in {doc['surface']}", file=sys.stderr)
                sys.exit(2)
            literal[key] = {int(i) for i in row[4].split(",")}
            continue
        tag = None
        if js and len(row) == 5 and not row[0].startswith("#") and row[4].startswith("shape="):
            # C56: the fifth column, by position; a tag outside the closed set is refused
            tag, row = row[4][len("shape="):], row[:4]
            if tag not in SHAPES:
                print(f"error: {oracle_path}:{n}: unknown shape tag {tag!r} (express-map C56)", file=sys.stderr)
                sys.exit(2)
        if cs and len(row) == 5 and not row[0].startswith("#") and row[4].startswith("shape="):
            # C49 (c), C58, C77: read on handler and bound-data sites only, from the closed set
            tag, row = row[4][len("shape="):], row[:4]
            if tag not in CS_SHAPES or row[1] not in CS_TAGGED:
                print(f"error: {oracle_path}:{n}: shape tag {tag!r} on a {row[1]!r} site (csharp-map C77)",
                      file=sys.stderr)
                sys.exit(2)
        if (len(row) != 4 or not (row[3].isascii() and row[3].isdigit())
                or row[0].startswith("#") and row[0] not in tags
                or row[0] == "#count" and row[1] not in accepted):
            print(f"error: {oracle_path}:{n}: malformed oracle line", file=sys.stderr)
            sys.exit(2)
        sym, form, f, ln = row
        if js and not sym.startswith("#"):
            # express-map C41: N own sites (an inherited one among them), M the other map's
            if sym in surface:
                per_map["own"] += 1
                if express:
                    if tag is None:
                        print(f"error: {oracle_path}:{n}: an Express site with no shape tag (express-map C56)",
                              file=sys.stderr)
                        sys.exit(2)
                    shape_count[tag] += 1
                    site_tag[(sym, f, int(ln))] = shape_rank(tag, site_tag.get((sym, f, int(ln))))
                    if form == "call":
                        calls[f].append((int(ln), sym))
            elif sym in other:
                per_map["other"] += 1
                if express:
                    key = (sym, f, int(ln))
                    node_site[key] = shape_rank(tag, node_site.get(key))
                if express and tag:
                    per_map["own"] += 1
                    per_map["inherited"] += 1
                    shape_count[tag] += 1
                    inherited[(sym, form)][(f, int(ln))] = tag
                continue
        if sym == "#file":
            checked.add(f)
        elif sym == "#count":
            counted[form] += int(ln) if cs else 1   # C#: a row is a file's count of uses (Oracle.cs)
            has_count = True
        elif sym == "#dotnet":
            dotnet.append(line.rstrip("\n"))
        elif sym == "#extra":
            if form not in surface:
                print(f"error: {oracle_path}:{n}: an #extra line whose id is not in {doc['surface']}", file=sys.stderr)
                sys.exit(3)
            extras[(form, f)].add(int(ln))         # C104 (2): a [Parameter] no route makes a site
        elif sym == "#jdk":
            jdk.append(line.rstrip("\n"))
        elif sym == "#phpstan":
            phpstan.append(line.rstrip("\n"))
        elif sym in ("#node", "#typings"):
            if js and sym == "#typings" and re.match(r"express\d+ ", form):
                typing_sets[form.split(" ")[0]].append(line.rstrip("\n"))   # express-map C49
                continue
            binding.append(line.rstrip("\n"))
        elif sym == "#unresolved":
            unresolved += 1                        # a bare specifier nothing resolves (C93)
        elif sym == "#framework":
            framework.add((form, f, int(ln)))     # beside its site line: a C38 site (C42)
        elif closed and sym not in surface:
            # the oracle resolved what the surface lacks; jsmap.js's and the PHP
            # extension's own `#count not-in-surface` (a declaration its id rule
            # cannot name) is no site and stays a count
            (outside if js or php or cs else counted)["not-in-surface"] += 1
        elif (php or cs) and php_is_test(f):
            test_sites += 1                        # C130: as feed's `test` points, never compared
        else:
            oracle[(sym, form)].add((f, int(ln)))
            if cs and tag:
                cs_tag[(sym, form, f, int(ln))] = tag
    if java:
        # the oracle's JDK must be the surface's, byte for byte (C20, C42); the
        # surface header is the only witness: JAVA_HOME is never read here
        from lang.java import surface_fingerprint
        try:
            want = f"#jdk\t{surface_fingerprint(doc['surface'])}\t-\t0"
        except ValueError as e:
            want = None
            print(f"error: {e}", file=sys.stderr)
        if want is None or jdk != [want]:
            print(f"error: {oracle_path}: {len(jdk)} #jdk line(s); want exactly one equal to "
                  f"{doc['surface']}'s jdk-fingerprint", file=sys.stderr)
            sys.exit(4)
    if js:
        # C54: the oracle's node and typings must be the surface's, byte for byte;
        # the surface header is the only witness: node is never run here. An Express
        # surface's Node typings are its base's (express-map C49)
        want = surface_binding(surface_base(doc["surface"]) or doc["surface"])
        if want is None or binding != want:
            print(f"error: {oracle_path}: #node/#typings lines {binding!r}; want exactly {want!r} "
                  f"from {doc['surface']}'s node-runtime and typings headers", file=sys.stderr)
            sys.exit(4)
        # express-map C15, C49: one #typings line per Express typing set; an Express map's
        # TSV holds exactly one, equal byte for byte to its surface's header of that set
        lines = [l for v in typing_sets.values() for l in v]
        heads = express_typings(doc["surface"]) if express else {}
        if (any(len(v) > 1 for v in typing_sets.values())
                or express and (len(lines) != 1 or lines[0] not in heads.values())):
            print(f"error: {oracle_path}: Express #typings lines {lines!r}; want one per set"
                  + (f", exactly one of {sorted(heads.values())!r} from {doc['surface']}" if express else ""),
                  file=sys.stderr)
            sys.exit(4)
    if php:
        # php-map C52: the oracle's phar and stubs must be the surface's, byte for byte;
        # the surface header is the only witness: php is never run here
        want = phpstan_binding(doc["surface"])
        if want is None or phpstan != [want]:
            print(f"error: {oracle_path}: #phpstan lines {phpstan!r}; want exactly {want!r} "
                  f"from {doc['surface']}'s phpstan-stubs header", file=sys.stderr)
            sys.exit(4)
    if cs:
        # C68: the oracle's SDK and reference packs must be the surface's, byte for byte; the
        # surface header is the only witness: dotnet is never run here
        want = dotnet_binding(doc["surface"])
        if want is None or dotnet != [want]:
            print(f"error: {oracle_path}: #dotnet lines {dotnet!r}; want exactly {want!r} "
                  f"from {doc['surface']}'s dotnet-ref header", file=sys.stderr)
            sys.exit(4)
        if shadows_sha is not None and shadow_lines != [shadows_sha]:
            print(f"error: {oracle_path}: #shadows {shadow_lines!r} is not --shadows-sha256 {shadows_sha} "
                  "(csharp-map C81)", file=sys.stderr)
            sys.exit(2)
        has_count = True                           # C67: every category in the TOTAL suffix
    counts = "; counted " + " ".join(f"{c}={counted[c]}" for c in categories)
    if cs and any(counted[c] for c in CS_FATAL):
        # C45, C67: a file the parser, the Razor generator or the deadline lost fails the corpus
        print(f"error: {oracle_path}: fatal counts " + " ".join(f"{c}={counted[c]}" for c in CS_FATAL)
              + f" (csharp-map C45){counts}", file=sys.stderr)
        sys.exit(3)
    n = (outside if js or php or cs else counted)["not-in-surface"]
    if n:
        print(f"error: {oracle_path}: {n} uses resolve to ids "
              f"not in {doc['surface']}{counts}", file=sys.stderr)
        sys.exit(3)
    if (php or cs) and not any(oracle.values()):
        # C130: with every site in a test file (or none at all) nothing is measured: refused,
        # never a TOTAL of 0 sites
        print(f"error: {oracle_path}: 0 sites outside test files ({test_sites} in test files)", file=sys.stderr)
        sys.exit(3)
    if js:
        # express-map C18, C26, C41: sites N (inherited K among them), other-map M, and no
        # site outside every surface: N - K + M is the TSV's site count, and a map run on a
        # corpus of its list has a site of its own
        own, inh, oth = per_map["own"], per_map["inherited"], per_map["other"]
        total = sum(len(v) for v in oracle.values()) + oth
        sites_line = f"sites {own}, inherited {inh}, other-map {oth}, outside 0"
        if own - inh + oth != total:
            print(f"error: {oracle_path}: {sites_line}, but {total} site lines", file=sys.stderr)
            sys.exit(3)
        if own == 0:
            print(f"error: {oracle_path}: 0 sites of {doc['surface']} ({sites_line})", file=sys.stderr)
            sys.exit(3)
    inherit_of, by_row = {}, collections.defaultdict(dict)   # Express map: Node id -> X.m; (X.m, form) -> sites
    if express:
        base_surface = load_surface(surface_base(doc["surface"]))
        inherit_of = inherited_rows(surface, base_surface)
        for (sym, form), sites in inherited.items():
            if sym in inherit_of:
                by_row[(inherit_of[sym], form)].update({s: sym for s in sites})
        if sum(shape_count.values()) != per_map["own"]:
            print(f"error: {oracle_path}: shape tags count {sum(shape_count.values())} sites, not {per_map['own']} "
                  "(express-map C56)", file=sys.stderr)
            sys.exit(3)
    rows9 = []
    if c9:
        # C57, C65: the committed 65 rows, by count and sha256, each a Node site of this TSV
        data = pathlib.Path(c9).read_bytes()
        rows9 = [r.split("\t") for r in data.decode("utf-8", "replace").splitlines() if r and not r.startswith("#")]
        if len(rows9) != C9_ROWS:
            print(f"error: {c9}: {len(rows9)} rows, not the {C9_ROWS} C9 rows (express-map C57)", file=sys.stderr)
            sys.exit(3)
        if hashlib.sha256(data).hexdigest() != C9_SHA256:
            print(f"error: {c9}: sha256 {hashlib.sha256(data).hexdigest()} is not the C9 rows' {C9_SHA256} "
                  "(express-map C57)", file=sys.stderr)
            sys.exit(3)
        for r in rows9:
            if not (len(r) == 5 and r[4].isascii() and r[4].isdigit() and (r[0], r[3], int(r[4])) in node_site):
                print(f"error: {c9}: row {chr(9).join(r)!r} matches no Node site of {oracle_path} (express-map C57)",
                      file=sys.stderr)
                sys.exit(3)

    shadows = feed.Shadows(shadows_path, shadows_sha, "recall") if shadows_path else None
    skipped, views_read = set(), set()
    if scan:
        read = json.load(open(scan))["paths"]["scanned"]
        if cs:
            # C87, C88: a scanned shadow is its view, read; other paths normalised. A path in the
            # shadows' directory the manifest does not list, or views with no manifest, exit 2
            if shadows is None and any(f.endswith(CS_VIEWS) for f in checked):
                print(f"error: {oracle_path}: the #file set holds views: give --shadows and --shadows-sha256 "
                      "(csharp-map C87)", file=sys.stderr)
                sys.exit(2)
            kept = []
            for p in read:
                view = shadows.view_of(p) if shadows else None
                if view:
                    views_read.add(view)
                elif shadows and shadows.inside(p):
                    print(f"error: {scan}: {p!r} is in the shadows' directory but not in the manifest (C42)",
                          file=sys.stderr)
                    sys.exit(2)
                else:
                    kept.append(os.path.normpath(p))
            read = kept

        def was_read(f):
            # C116 (7): a _ViewImports.cshtml is a #file that by design gets no shadow; it is read
            # as the views it imports into, never an unread view (review round 1, item 5)
            if cs and f.rsplit("/", 1)[-1] == "_ViewImports.cshtml":
                return True
            return f in views_read or any(p == f or p.endswith("/" + f) for p in read)
        read_set = {f for f in checked if was_read(f)}
        skipped, checked = checked - read_set, read_set

    points = collections.defaultdict(list)          # (api, role) -> [(file, start, end)]
    fpoints = collections.defaultdict(list)         # (api, role, facet) -> [(file, start, end)]
    recs = []                                       # (file, start, end, api, role, facet) of every point
    for line in open(poi_path):
        r = json.loads(line)
        w = r["where"]
        if (js or php or cs) and overlay is None and r["labels"].get("origin") == "overlay":
            # an overlay point is scored only against the TSV its overlay was built from (TJS29;
            # php-map C54); Go's +overlay recall scores its overlay records with no --overlay (H4)
            print(f"error: {poi_path}: an `origin: overlay` record ({shown(w['file'])}:{w['line']}): "
                  "give --overlay <the overlay it was scanned with>", file=sys.stderr)
            sys.exit(2)
        if w.get("test") or w["file"] not in checked:
            continue                                # not comparable: no oracle for it
        if map_only and r["labels"].get("origin") == "overlay":
            continue
        if cs and r["labels"].get("join_only"):
            continue                                # C49 (b): a bound property's read, a join key only
        if cs and any(w["line"] <= x <= (w.get("end_line") or w["line"])
                      for x in extras.get((r["labels"]["api"], w["file"]), ())):
            continue                                # C104 (2): neither a hit nor an over-match
        points[(r["labels"]["api"], r["labels"]["role"])].append(
            (w["file"], w["line"], w.get("end_line") or w["line"]))
        fpoints[(r["labels"]["api"], r["labels"]["role"], r["labels"].get("facet"))].append(
            (w["file"], w["line"], w.get("end_line") or w["line"]))
        recs.append((w["file"], w["line"], w.get("end_line") or w["line"],
                     r["labels"]["api"], r["labels"]["role"], r["labels"].get("facet")))

    # a point of any member of a name group covers a site of any other (common.py)
    alias = {(a, k[2]): set(g) for k, g in name_groups(doc, surface).items() for a in g}
    if java or js or cs:
        # keyed by role AND facet: an entry with two facets of one role must not
        # pool both facets' members into one group (C27(1))
        alias = {(a, k[2], k[3]): set(g) for k, g in name_groups(doc, surface).items() for a in g}
        # C27(1), js-map C34 (1): mapped members of one name along a supertype
        # chain with the same role and facet cover each other: javac names the
        # overload's declaring type (bw.write(s) is Writer.write), jsmap.js the
        # nearest inherited row (C63), the rule its receiver
        if java:
            from lang.java import Index, MEMBER_KINDS
            hierarchy = Index(surface).hierarchy
        elif cs:
            # csharp-map C24: an override's or implementation's site is its surface member's
            from lang.csharp import Index as CsIndex, MEMBER_KINDS
            cidx = CsIndex(surface)

            def hierarchy(api):
                t, _, m = api.rpartition(".")
                return {f"{x}.{m}" for x in cidx.ancestors(t) + cidx.subtypes(t) if f"{x}.{m}" in surface} | {api}
        else:
            from lang.javascript import MEMBER_KINDS
            hierarchy = js_hierarchy(surface)
        labs = {e["api"]: {(lab["role"], lab["facet"]) for lab in labels_of(e)} for e in doc["entries"]}
        for ent in doc["entries"]:
            if surface[ent["api"]].kind not in MEMBER_KINDS:
                continue
            for lab in labels_of(ent):
                key = (ent["api"], lab["role"], lab["facet"])
                alias[key] = alias.get(key, {ent["api"]}) | {
                    h for h in hierarchy(ent["api"]) if (lab["role"], lab["facet"]) in labs.get(h, ())}

    rows, tot = [], collections.Counter()
    for ent in doc["entries"]:
        if "match" in ent:
            continue
        sym = surface[ent["api"]]
        skip = set(ent.get("skip_literal", ())) if js or php or cs else set()
        for lab in labels_of(ent):
            forms = forms_for(sym, lab["role"], lang)
            want = set().union(*(oracle[(sym.id, fm)] for fm in forms))
            lit = set()
            if skip:
                # C121: a call or `new` with a literal at every skip_literal position (C94)
                lit = {s for fm in forms & {"call", "new"} for s in oracle[(sym.id, fm)]
                       if skip <= literal.get((sym.id, *s), set())}
                lit -= set().union(*(oracle[(sym.id, fm)] for fm in forms - {"call", "new"}))
                tot["literal"] += len(lit)
                want -= lit
            tot["unread"] += sum(1 for s in want if s[0] in skipped)
            want = {s for s in want if s[0] not in skipped}
            # a function value is a Go `ref`, a Python `value` (never both)
            values = (oracle[(sym.id, "ref")] | oracle[(sym.id, "value")]
                      if "ref" not in forms and sym.kind in ("func", "method", "function") else set())
            akey = (sym.id, lab["role"], lab["facet"]) if java or js or cs else (sym.id, lab["role"])
            group = alias.get(akey, {sym.id})
            pts = [p for a in group for p in points[(a, lab["role"])]]
            covered = {s for s in want if any(p[0] == s[0] and p[1] <= s[1] <= p[2] for p in pts)}
            # express-map C19, C36, C41: the inherited sites of this Express row, each
            # credited by at most one of the group's points with this label, one to one
            inh = {s: o for fm in forms for s, o in by_row.get((sym.id, fm), {}).items() if s[0] not in skipped}
            tot["unread"] += sum(1 for fm in forms for s in by_row.get((sym.id, fm), {}) if s[0] in skipped)
            if inh:
                fpts = [p for a in group for p in fpoints[(a, lab["role"], lab["facet"])]]
                covered |= one_to_one(set(inh) - want, fpts, covers)
                want = want | set(inh)
            # an over-match is judged against the whole group's sites
            # (less this entry's skipped literal sites: a point there is an over-match)
            gwant = set().union(*(oracle[(a, fm)] - (lit if a == sym.id else set()) for a in group for fm in forms),
                                *(by_row.get((a, fm), {}).keys() for a in group for fm in forms))
            own = points[(sym.id, lab["role"])]
            extra = [p for p in own if not any(p[0] == s[0] and p[1] <= s[1] <= p[2] for s in gwant)]
            rows.append((sym.id, lab["role"], len(want), len(covered), len(extra), len(values),
                         sorted(want - covered)[:3], extra[:3]))
            tot["want"] += len(want); tot["covered"] += len(covered)
            tot["extra"] += len(extra); tot["values"] += len(values)
            tot["points"] += len(own)
            fw = {s for s in want if (inh.get(s, sym.id), *s) in framework}
            tot["framework"] += len(fw); tot["framework_missed"] += len(fw - covered)
            if express:
                # C30, C43: the wanted sites whose tag is claimed
                cl = {s for s in want if (node_site.get((inh[s], *s)) if s in inh else site_tag.get((sym.id, *s)))
                      in CLAIMED}
                tot["claimed"] += len(cl); tot["claimed_found"] += len(cl & covered)
            if cs:
                # C25, C58, C77: the wanted sites whose shape tag is claimed
                cl = {s for fm in forms for s in oracle[(sym.id, fm)]
                      if s in want and cs_tag.get((sym.id, fm, *s)) in CS_CLAIMED}
                tot["claimed"] += len(cl); tot["claimed_found"] += len(cl & covered)

    print(f"{'api':44} {'role':10} {'oracle':>6} {'found':>6} {'recall':>7} {'extra':>6} {'fnval':>6}")
    for api, role, n, c, x, v, _, _ in sorted(rows, key=lambda r: (r[2] and r[3] / r[2], -r[2])):
        rc = f"{100 * c / n:.0f}%" if n else "  -"
        print(f"{api:44} {role:10} {n:6} {c:6} {rc:>7} {x:6} {v:6}")
    r = 100 * tot["covered"] / tot["want"] if tot["want"] else 0
    p = 100 * (tot["points"] - tot["extra"]) / tot["points"] if tot["points"] else 0
    print(f"\nTOTAL oracle sites {tot['want']}, found {tot['covered']} -> recall {r:.1f}%; "
          f"points {tot['points']}, over-match {tot['extra']} -> precision {p:.1f}%; "
          f"function values (invisible to patterns) {tot['values']}"
          + (f"; {tot['unread']} sites in {len(skipped)} files the scan did not read" if skipped else "")
          + (f"; unresolved {unresolved}; skipped literal {tot['literal']}" if js else "")
          + (f"; skipped literal {tot['literal']}; test-file sites {test_sites}" if php or cs else "")
          + (counts if has_count else ""))
    if cs:
        # C104 (2): the #extra lines, whose map points left the base, the over-matches and `points`
        print(f"component-extra {sum(len(v) for v in extras.values())}")
        if map_only:
            c, f = tot["claimed"], tot["claimed_found"]
            print(f"claimed map-alone {f}/{c} ({100 * f / c if c else 0:.1f}%)")   # C94 (2)
        for v in sorted(x for x in skipped if x.endswith(CS_VIEWS)):
            print(f"unread view {shown(v)}")       # C87: its shadow was not scanned
    if js:
        # the C38 sites (a receiver typed by a dependency package) among the
        # wanted sites: missed over total (C42)
        t, m = tot["framework"], tot["framework_missed"]
        print(f"framework {m}/{t} ({100 * m / t if t else 0:.1f}%)")
        print(sites_line)
    if express:
        if map_only:
            c, f = tot["claimed"], tot["claimed_found"]
            print(f"claimed map-alone {f}/{c} ({100 * f / c if c else 0:.1f}%)")
        # C37: an inline-route site no Express call of a callback row precedes in its file
        rowed = {sid for sid in surface if "callback=" in surface[sid].detail}
        lines = [(f, ln) for (sid, f, ln), t in site_tag.items() if t == "inline-route"] + [
            s for sites in inherited.values() for s, t in sites.items() if t == "inline-route"]
        print(f"no-callback-row {sum(1 for f, ln in lines if not any(cl <= ln and cs in rowed for cl, cs in calls[f]))}")
        print("shapes " + " ".join(f"{t}={shape_count[t]}" for t in SHAPES))
    if c9:
        print(c9_line(rows9, recs, inherit_of, node_site, surface_base(doc["surface"]), map_only))
    print("\nmisses / over-matches (first 3 per entry):")
    for api, role, n, c, x, v, miss, ext in rows:
        if miss or ext:
            print(f"  {api} [{role}]")
            for m in miss:
                print(f"      miss  {shown(m[0])}:{m[1]}")
            for e in ext:
                print(f"      extra {shown(e[0])}:{e[1]}")


if __name__ == "__main__":
    main()
