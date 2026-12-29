"""Shared loading for the build: roles, surface, maps. No generation logic here."""
import collections, fnmatch, pathlib, re
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Sym:
    """One surface symbol. `pkg` is the import path (Go) or the declared module
    (a split-module surface); `name` is Name or Owner.Member."""
    __slots__ = ("id", "kind", "since", "deprecated", "detail", "pkg", "name")

    def __init__(self, sid, kind, since, deprecated, detail, packages=None):
        self.id, self.kind, self.since, self.detail = sid, kind, since, detail
        self.deprecated = None if deprecated == "-" else deprecated
        self.pkg, self.name = split_api(sid, packages)

    @property
    def owner(self):                       # "File" for os.File.Write
        return self.name.rsplit(".", 1)[0] if "." in self.name else None

    @property
    def member(self):                      # "Write" for os.File.Write
        return self.name.split(".")[-1]


PKG_NAMES = {}      # import path -> package name, from "# package" surface lines

# member kinds an entry can match by NAME (`via: import`), per map language
NAME_KINDS = {"go": ("method", "imethod", "field"), "python": ("method", "attribute", "property"),
              "java": ("method", "field", "enum-constant"),
              "javascript": ("method", "property", "event"),
              # php-map C29: read only for a `via: import` entry, and PHP's VIA_ENUM has none
              "php": ("method", "property"),
              # csharp-map 03 `build/common.py`: read only for a `via: import` entry, which C#
              # never writes; present so name_groups never raises KeyError on a C# map
              "csharp": ("method", "property", "field", "event")}


def split_api(api, packages=None):
    """'net/http.Client.Do' -> ('net/http', 'Client.Do');
    'gopkg.in/yaml.v3.Unmarshal' -> ('gopkg.in/yaml.v3', 'Unmarshal').
    The package ends at the first '.' after the last '/' that is followed by an
    UPPERCASE letter: exported names always start with one, path elements
    (yaml.v3, go-chi) do not.
    With `packages` (a split-module surface), the package is the LONGEST declared
    module followed by '.': 'os.path.join' -> ('os.path', 'join')."""
    if packages is not None:
        dot = len(api)
        while (dot := api.rfind(".", 0, dot)) > 0:
            if api[:dot] in packages:
                return api[:dot], api[dot + 1:]
        raise ValueError(f"no declared module for {api}")
    slash = api.rfind("/")
    i = slash + 1
    while True:
        dot = api.index(".", i)
        if api[dot + 1:dot + 2].isupper():
            return api[:dot], api[dot + 1:]
        i = dot + 1


def vkey(v):
    """'go1.25' -> ('go', (1, 25, 0)); 'go1' -> ('go', (1, 0, 0)); module
    'v5.3.1' -> ('v', (5, 3, 1)); Python surface 'mypy2.3.1' -> ('mypy', (2, 3, 1));
    Java surface 'jdk27' -> ('jdk', (27,)) (java-map C31); JS/TS surface 'node22' ->
    ('node', (22,)) (js-map 03, `common.py`); Express surface 'express4' -> ('express', (4,))
    (express-map 03 `build/common.py`); PHP surface 'php8.6' -> ('php', (8, 6)) (php-map 03
    `build/common.py`; 'php8' and 'php8.6.1' are refused); C# surface 'netcoreapp3.1' ->
    ('net', (3, 1)) and 'net<n>.0' -> ('net', (n, 0)) for n 5-11, through one pair of capture
    groups (csharp-map C69; any other text starting 'net', such as 'net5', 'net12.0',
    'netstandard2.0' or 'net10.0-windows', is refused).
    Only keys of the same format compare meaningfully (excluded_by refuses others)."""
    for fmt, rx in (("go", r"go(\d+)(?:\.(\d+))?()$"), ("v", r"v(\d+)\.(\d+)\.(\d+)"),
                    ("mypy", r"mypy(\d+)\.(\d+)\.(\d+)$"), ("jdk", r"jdk(\d+)$"),
                    ("node", r"node(\d+)$"), ("express", r"express(\d+)$"), ("php", r"php(\d+)\.(\d+)$"),
                    ("net", r"net(?:coreapp(?=3\.1$)|(?=(?:[5-9]|1[01])\.0$))(\d+)\.(\d+)$")):
        m = re.match(rx, v)
        if m:
            return fmt, tuple(int(g or 0) for g in m.groups())
    raise ValueError(f"bad version {v!r}")


# express-map C61 (c), C62: a `callback=` value, one or more runs joined by `|`, each
# `<first-index>[+]:<arity>=<type>,…[/<arity>=<type>,…]`: the argument index of a
# handler (`+` a rest run from it), then per callback arity 2-5 the type of each of its
# parameters, a surface id (js-map C40's id grammar) or `-` (no surface type)
_CB_TYPE = r"(?:-|[A-Za-z_$][A-Za-z0-9_$-]*(?:/[A-Za-z0-9_$-]+)*(?:\.[A-Za-z0-9_$:%-]+)+)"
_CB_ARITY = rf"[2-5]={_CB_TYPE}(?:,{_CB_TYPE})*"
_CB_RUN = re.compile(rf"(0|[1-9][0-9]*)(\+?):({_CB_ARITY}(?:/{_CB_ARITY})*)")
Run = collections.namedtuple("Run", "first rest arities")     # int, bool, {arity: (type, …)}


def parse_callback(text):
    """`callback=`'s value -> [Run], the one full-match parser validate, generate and
    recall share (C61 (c)). ValueError on any other text: a type off the id grammar, an
    arity outside 2-5, a type list whose length is not its arity (a parameter past the
    callback's), arities not ascending, or runs not in (first, rest) order"""
    runs = []
    for part in text.split("|"):
        m = _CB_RUN.fullmatch(part)
        if not m:
            raise ValueError(f"callback run {part!r} is not <first-index>[+]:<arity>=<type>,…")
        arities = {}
        for a in m.group(3).split("/"):
            n, _, types = a.partition("=")
            types = tuple(types.split(","))
            if len(types) != int(n):
                raise ValueError(f"callback run {part!r}: arity {n} lists {len(types)} parameter types")
            if arities and int(n) <= max(arities):
                raise ValueError(f"callback run {part!r}: arities not ascending")
            arities[int(n)] = types
        run = Run(int(m.group(1)), m.group(2) == "+", arities)
        if runs and (run.first, run.rest) <= (runs[-1].first, runs[-1].rest):
            raise ValueError(f"callback {text!r}: runs not in (first index, rest) order")
        runs.append(run)
    return runs


def format_callback(runs):
    """the inverse of parse_callback: runs in (first, rest) order, arities ascending"""
    return "|".join(f"{r.first}{'+' if r.rest else ''}:" + "/".join(f"{n}={','.join(t)}" for n, t in sorted(r.arities.items()))
                    for r in sorted(runs, key=lambda r: (r.first, r.rest)))


# php-map C50: moved here unchanged from build/lang/javascript.py, which imports it under
# the same name (so overlay_javascript.py's `js.rule_id_part` is this function); lang.php
# re-exports it, and generate.rule_id takes a language module's `rule_id_part` when it has one
def rule_id_part(api):
    """C62: a JS id encoded injectively into [A-Za-z0-9_-]: `.` -> `-`, and `_`
    escapes the rest (`__` `_`, `_s` `/`, `_d` `-`, `_c` `:`, `_p` `%`, `_D` `$`,
    `_x<hex>_` anything else)"""
    esc = {".": "-", "_": "__", "/": "_s", "-": "_d", ":": "_c", "%": "_p", "$": "_D"}
    return "".join(c if c.isascii() and c.isalnum() else esc.get(c, f"_x{ord(c):x}_") for c in api)


def load_roles():
    return yaml.safe_load((ROOT / "schema" / "roles.yaml").read_text())


def load_surface(path):
    """{id: Sym}. A `# split: module` header makes the `# package` lines the
    module list every id is split against, so they must precede every item;
    such surfaces leave PKG_NAMES alone."""
    syms, packages = {}, None
    for n, line in enumerate((ROOT / path).read_text().splitlines(), 1):
        if line == "# split: module":
            packages = set()
        if line.startswith("# package "):
            _, _, pkg, name = line.split()
            if packages is None:
                PKG_NAMES[pkg] = name
            elif syms:                     # items above were split without it
                raise ValueError(f"{path}:{n}: # package after items")
            else:
                packages.add(pkg)
        if not line or line.startswith("#"):
            continue
        sid, kind, since, dep, detail = line.split("\t")
        try:
            syms[sid] = Sym(sid, kind, since, dep, detail, packages)
        except ValueError:
            if packages is None:
                raise
            raise ValueError(f"{path}:{n}: no declared module for {sid}") from None
    return syms


def surface_header(path):
    """('module', packages) for a `# split: module` surface, else ('go', None).
    Reads only the leading comment block. Callers pass the second element on as
    `packages`, so a Go surface always gives None, never an empty set."""
    split, packages = False, set()
    with open(ROOT / path) as f:
        for line in f:
            if not line.startswith("#"):
                break
            line = line.rstrip("\n")
            if line == "# split: module":
                split = True
            elif line.startswith("# package "):
                packages.add(line.split()[2])
    return ("module", frozenset(packages)) if split else ("go", None)


def load_map(path):
    return yaml.safe_load(pathlib.Path(path).read_text())


def labels_of(entry):
    """Normalise the single role/facet form and the roles: list form to a list."""
    if "roles" in entry:
        return entry["roles"]
    return [{k: entry[k] for k in ("role", "facet", "args", "returns", "note") if k in entry}]


def pkg_of_pattern(pat, packages=None):
    """'net/http.*' -> 'net/http'; 'container/*' -> 'container'; 'os.Getpid' -> 'os'.
    With `packages` (a split-module surface): the longest declared module the
    pattern starts with, followed by '.' — 'os.path.*' -> 'os.path' — so a
    glob can never span modules; 'os*' or '*' is refused."""
    if packages is not None:
        mods = [m for m in packages if pat.startswith(m + ".")]
        if not mods:
            raise ValueError(f"{pat}: glob must start with a declared module")
        return max(mods, key=len)
    head = pat.split("*")[0].split("?")[0].split("[")[0]
    if "." in head[head.rfind("/") + 1:]:
        return split_api(head + ("X" if head.endswith(".") else ""))[0]
    return head.rstrip("/.") or pat


def glob_covers(pat, sym, packages):
    """Does glob `pat` match `sym`? On a split-module surface `os.*` would also
    match os.path.join (fnmatch's * spans dots), so the glob's module must be
    the symbol's own."""
    return fnmatch.fnmatchcase(sym.id, pat) and (
        packages is None or pkg_of_pattern(pat, packages) == sym.pkg)


def excluded_by(sym, exclusions, packages=None):
    """The exclusion covering `sym`, or None. A glob covers only symbols that
    existed at its as_of; an exact match covers the symbol unconditionally."""
    for ex in exclusions:
        if "kinds" in ex and sym.kind not in ex["kinds"]:
            continue
        pat = ex["match"]
        if pat == sym.id:
            return ex
        if any(c in pat for c in "*?[") and glob_covers(pat, sym, packages):
            since, as_of = vkey(sym.since), vkey(ex["as_of"])
            if since[0] != as_of[0]:
                raise ValueError(f"{sym.id}: since {sym.since} and as_of {ex['as_of']} "
                                 "are different version formats")
            if since <= as_of:
                return ex
    return None


def name_groups(doc, surface):
    """Entries matched by NAME (`via: import`) that share a member and a label —
    echo's Echo.GET and Group.GET — form a group: {(pkg, member, role, facet):
    sorted [api]}. Each would match every `.GET(`, one site becoming two points,
    so only the group's first api keeps the name shape (generate.py, overlay.py)
    and a point of any member covers a site of any other (recall.py)."""
    groups = {}
    for ent in doc["entries"]:
        s = surface[ent["api"]]
        if "import" in ent.get("via", ()) and s.kind in NAME_KINDS[doc["lang"]]:
            for lab in labels_of(ent):
                groups.setdefault((s.pkg, s.member, lab["role"], lab["facet"]), []).append(s.id)
    return {k: sorted(v) for k, v in groups.items()}
