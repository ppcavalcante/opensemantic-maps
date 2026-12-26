"""
Go pattern construction: one surface symbol -> Opengrep matching shapes, plus the
synthesized fixture lines that exercise them.

Every shape here was measured against the pinned engine (docs/ENGINE-NOTES.md
§9, "Go pattern shapes"). In short:

  func      q.F(...)                      import aliases resolve
  var       q.V
  method    ($X : *q.T).M(...)            typed metavariable — works only where the
            ($X : q.T).M(...)             type is written in the code (param, var, &T{})
            q.V.M(...)                    package vars of the receiver type
            $X := ctor(...) ... $X.M(...) values returned by a constructor — the engine
                                          does NOT infer stdlib return types
  imethod   as method, typed at the interface
  field     read:  ($X : *q.T).F  + ctor/var forms           (source roles)
            write: q.T{..., F: $V, ...}  ($X : *q.T).F = $V  (config roles)
  type      struct   -> q.T{...}
            func(..) -> a declaration/literal with that signature
            other    -> conversion q.T(...)

Packages sharing a qualifier (crypto/rand vs math/rand, html/ vs text/template)
cannot be told apart by name. Each rule gets `pattern-not-inside: import "<other>"`
for every sibling; it misses files importing both, which the recall oracle counts.
"""
import re

EXT = "go"                                           # fixture file extension
# merged into a framework map's surface for constructor and qualifier lookup:
# a framework type is often built by, or collides with, a stdlib one
BASE_SURFACE = "coverage/go-api-surface.txt"

def qualifier(pkg):
    from common import PKG_NAMES
    if pkg in PKG_NAMES:            # module surfaces record the real package name
        return PKG_NAMES[pkg]
    parts = pkg.split("/")
    if re.fullmatch(r"v\d+", parts[-1]) and len(parts) > 1:
        return parts[-2]
    return parts[-1]


# ── signature text parsing ───────────────────────────────────────────────────

def _split_top(s):
    """Split on top-level commas."""
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _group(s, i=0):
    """Return (inner, end) for the balanced group opening at s[i]."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] in "([":
            depth += 1
        elif s[j] in ")]":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError(f"unbalanced: {s!r}")


def split_sig(detail, method=False):
    """'(*Client)(*Request) (*Response, error)' -> (recv, params[], results[])."""
    s, recv = detail.strip(), None
    if method:
        recv, end = _group(s)
        s = s[end:]
    if s.startswith("["):                     # type parameters
        _, end = _group(s)
        s = s[end:]
    params, end = _group(s)
    rest = s[end:].strip()
    results = _split_top(_group(rest)[0]) if rest.startswith("(") else ([rest] if rest else [])
    return recv, _split_top(params), results


def qualify(typ, pkg):
    """Qualify package-local exported names in a type: '*Request' -> '*http.Request'."""
    q = qualifier(pkg)
    return re.sub(r"(?<![\w.])([A-Z]\w*)", rf"{q}.\1", typ)


# ── the surface index the generator needs ────────────────────────────────────

class Index:
    """Constructors, package vars and qualifier collisions, derived from the surface."""

    def __init__(self, surface):
        self.surface = surface
        self.by_q = {}
        for sym in surface.values():
            self.by_q.setdefault(qualifier(sym.pkg), set()).add(sym.pkg)
        self._ctors = {}

    def siblings(self, pkg):
        return sorted(self.by_q[qualifier(pkg)] - {pkg})

    def ctors(self, pkg, typ):
        """Callee expressions whose first result is typ or *typ, as
        [(callee_pattern, n_results, fixture_call, pkg_of_callee)]."""
        key = (pkg, typ)
        if key in self._ctors:
            return self._ctors[key]
        q = qualifier(pkg)
        want = {f"*{q}.{typ}", f"{q}.{typ}"}
        out = []
        for sym in self.surface.values():
            if sym.kind not in ("func", "method") or sym.deprecated:
                continue
            try:
                recv, _, results = split_sig(sym.detail, method=sym.kind == "method")
            except ValueError:
                continue
            if not results or qualify(results[0], sym.pkg) not in want:
                continue
            sq = qualifier(sym.pkg)
            if sym.kind == "func":
                if "[" in sym.detail.split("(")[0]:
                    continue                      # generic constructor: skip
                out.append((f"{sq}.{sym.name}", len(results), f"{sq}.{sym.name}()", sym.pkg))
            else:
                owner = (recv or "").lstrip("*")
                out.append((f"($Y : *{sq}.{owner}).{sym.member}", len(results),
                            None, sym.pkg))
        out.sort(key=lambda c: (c[3] != pkg, c[0]))   # same-package first, stable
        self._ctors[key] = out
        return out

    def owners_of(self, pkg, member):
        """Types in pkg that have a method or field named member."""
        return sorted({s.owner for s in self.surface.values()
                       if s.pkg == pkg and s.owner and s.member == member
                       and s.kind in ("method", "imethod", "field")})

    def module_quals(self, pkg):
        """Qualifiers of the packages in pkg's module (the first three path
        elements for a host-based path): `echo`, `middleware` for echo/v5."""
        mod = "/".join(pkg.split("/")[:3]) if "." in pkg.split("/")[0] else pkg
        return sorted({q for q, ps in self.by_q.items()
                       if any(p == mod or p.startswith(mod + "/") for p in ps)})

    def vars_of(self, pkg, typ):
        q = qualifier(pkg)
        return sorted(s.name for s in self.surface.values()
                      if s.kind == "var" and s.pkg == pkg
                      and qualify(s.detail, pkg) in (f"*{q}.{typ}", f"{q}.{typ}"))


# ── shapes ───────────────────────────────────────────────────────────────────

def _chained(ctors, member_use):
    """`json.NewDecoder(r).Decode(&v)`: the receiver is the constructor CALL,
    possibly through up to two method hops (`reflect.ValueOf(x).Elem().FieldByName(n)`).
    Only single-result constructors can be chained. An explicit chain, not a
    deep-expression receiver: `<... ctor(...) ...>` also matched
    `wrap(ctor(...)).M()`, where the receiver is no longer the constructed type."""
    out = []
    for callee, n, _, _ in ctors:
        if n == 1:
            out += [{"pattern": f"{callee}(...).{member_use}"},
                    {"pattern": f"{callee}(...).$M1(...).{member_use}"},
                    {"pattern": f"{callee}(...).$M1(...).$M2(...).{member_use}"}]
    return out


def _inside_ctor(ctors, body):
    """pattern-inside alternatives binding $X to a constructor's result."""
    insides = []
    for callee, n, _, _ in ctors:
        lhs = "$X" if n == 1 else "$X, $E" if n == 2 else ", ".join(["$X"] + [f"$E{i}" for i in range(1, n)])
        for op in (":=", "="):
            insides.append({"pattern-inside": f"{lhs} {op} {callee}(...)\n...\n"})
        if n == 1:   # package level: var re = regexp.MustCompile(...) — used in any function below
            insides.append({"pattern-inside": f"var $X = {callee}(...)\n...\n"})
    if not insides:
        return []
    return [{"patterns": [{"pattern-either": insides}, {"pattern": body}]}]


VIA = ("typed", "var", "ctor")          # the default; "import" is opt-in
VIA_ENUM = ("typed", "var", "ctor", "import")   # every value a map may write

# A field is a setting or a steering value when WRITTEN (tls.Config.MinVersion,
# exec.Cmd.Env) and a source when READ (http.Request.Header).
WRITE_ROLES = ("config", "sink")


def _inside_var(q, names, body):
    """pattern-inside alternatives binding $X to a copy of a package var:
    `c := *http.DefaultClient` — the engine infers no type for it."""
    insides = [{"pattern-inside": f"$X {op} {star}{q}.{v}\n...\n"}
               for v in names for star in ("*", "") for op in (":=", "=")]
    if not insides:
        return []
    return [{"patterns": [{"pattern-either": insides}, {"pattern": body}]}]


def shapes(sym, labels, idx, via=VIA):
    """Opengrep pattern-either branches for one symbol under one role.
    `via` restricts the receiver shapes of method/field symbols."""
    q = qualifier(sym.pkg)
    role = labels["role"]
    k = sym.kind
    if k == "func":
        return [{"pattern": f"{q}.{sym.name}(...)"}]
    if k == "var":
        return [{"pattern": f"{q}.{sym.name}"}]
    if k in ("method", "imethod", "field"):
        typ, mem = sym.owner, sym.member
        out = []
        if k == "field" and role in WRITE_ROLES:
            body = f"$X.{mem} = $V"
            out.append({"pattern": f"{q}.{typ}{{..., {mem}: $V, ...}}"})
            if "typed" in via:
                out += [{"pattern": f"($X : *{q}.{typ}).{mem} = $V"},
                        {"pattern": f"($X : {q}.{typ}).{mem} = $V"}]
            if "var" in via:           # middleware.DefaultCSRFConfig.CookieSecure = true
                out += [{"pattern": f"{q}.{v}.{mem} = $V"} for v in idx.vars_of(sym.pkg, typ)]
        else:
            call = "" if k == "field" else "(...)"
            body = f"$X.{mem}{call}"
            if "typed" in via:
                out += [{"pattern": f"($X : *{q}.{typ}).{mem}{call}"},
                        {"pattern": f"($X : {q}.{typ}).{mem}{call}"}]
            if "var" in via:
                out += [{"pattern": f"{q}.{v}.{mem}{call}"} for v in idx.vars_of(sym.pkg, typ)]
        if "import" in via:
            # opt-in: the member by NAME, only in files importing the package.
            # For framework builders (r.PathPrefix(..).Subrouter().HandleFunc)
            # no receiver type is ever visible; the import is the evidence.
            # A package of the same module is not a receiver: Echo.Static must
            # not match middleware.Static(...).
            nots = [{"pattern-not": f"{pq}.{body[len('$X.'):]}"} for pq in idx.module_quals(sym.pkg)]
            # nor a receiver typed as ANOTHER owner of the member: echo's
            # Echo.FileFS registers a route, (*echo.Context).FileFS serves a file
            nots += [{"pattern-not": f"($X : {star}{q}.{o}).{body[len('$X.'):]}"}
                     for o in idx.owners_of(sym.pkg, mem) if o != typ for star in ("*", "")]
            out.append({"patterns": [{"pattern-inside": f'import "{sym.pkg}"\n...\n'}, {"pattern": body}] + nots})
        if "ctor" in via:
            out += _inside_ctor(idx.ctors(sym.pkg, typ), body)
            if not (k == "field" and role in WRITE_ROLES):
                out += _chained(idx.ctors(sym.pkg, typ), body[len("$X."):])
        if "var" in via:
            out += _inside_var(q, idx.vars_of(sym.pkg, typ), body)
        return out
    if k == "type":
        d = sym.detail
        if d.startswith("struct"):
            return [{"pattern": f"{q}.{sym.name}{{...}}"}]
        if d.startswith("func("):
            _, params, _ = split_sig(d[len("func"):])
            ps = ", ".join(f"$P{i} {qualify(t, sym.pkg)}" for i, t in enumerate(params))
            return [{"pattern": f"func $F({ps}) {{ ... }}"},
                    {"pattern": f"func ($S $T) $F({ps}) {{ ... }}"},
                    {"pattern": f"func ($T) $F({ps}) {{ ... }}"},      # unnamed receiver
                    {"pattern": f"func({ps}) {{ ... }}"}]
        if d.startswith("interface"):
            raise ValueError(f"{sym.id}: an interface type has no call shape — map its methods")
        return [{"pattern": f"{q}.{sym.name}(...)"}]
    raise ValueError(f"{sym.id}: no shape for kind {k}")


def matching(sym, labels, idx, via=VIA):
    """The rule's matching body: shapes, guarded against sibling-package imports."""
    branches = shapes(sym, labels, idx, via)
    main = branches[0] if len(branches) == 1 else {"pattern-either": branches}
    # The engine matches an import pattern by PATH PREFIX: `import "math/rand"`
    # also matches `import "math/rand/v2"`. A sibling that prefixes our own path
    # would therefore suppress every match; skip it.
    sibs = idx.siblings(sym.pkg)
    guards = [{"pattern-not-inside": f'import "{s}"\n...\n'} for s in sibs
              if not sym.pkg.startswith(s + "/")]
    # Every rule requires its OWN import. A qualifier is only a name: zerolog's
    # `github.com/rs/zerolog/log` is also `log`, and log.Fatal() matched the
    # stdlib rule on gotify. Safe for every shape: a typed metavariable only
    # matches where the type is written, which needs the import too. It also
    # covers a sibling that PREFIXES our path (math/rand for math/rand/v2),
    # which a not-inside guard cannot exclude — `import "math/rand/v2"` never
    # matches `import "math/rand"`.
    guards.insert(0, {"pattern-inside": f'import "{sym.pkg}"\n...\n'})
    main = not_assigned(sym, labels, main)
    return {"patterns": [main] + guards}


def not_assigned(sym, labels, main):
    """A field READ as a source is not the same field ASSIGNED: `req.Body =
    io.NopCloser(buf)` puts data in, it does not read the request. Exclude the
    assignment, then restore reads on its right-hand side — `r.Body =
    http.MaxBytesReader(w, r.Body, n)` reads the body (reported at the RHS)."""
    if sym.kind != "field" or labels["role"] in WRITE_ROLES:
        return main
    m = sym.member
    # fresh metavariables: $X is bound by the main pattern to a DIFFERENT
    # expression in some shapes (the overlay's `$X.$M(...).Body`)
    return {"pattern-either": [
        {"patterns": [main, {"pattern-not-inside": f"$GX.{m} = $GV"}]},
        {"patterns": [{"pattern": f"$Y.{m} = $R"},
                      {"metavariable-pattern": {"metavariable": "$R", **main}},
                      {"focus-metavariable": "$R"}]}]}


# ── fixture synthesis ────────────────────────────────────────────────────────
# A fixture body is a list of (line, hits, decoy). `hits` is the set of api ids a
# line should be matched by — the renderer turns it into `// ruleid:` for every
# rule of the role file under test, so overlapping entries annotate correctly.
# `decoy` lines get `// ok:` for the entry being synthesized.

def imports_for(sym, idx):
    paths = {sym.pkg}
    if sym.kind == "type" and sym.detail.startswith("func("):
        for m in re.finditer(r"\b([a-z]\w*)\.[A-Z]", qualify(sym.detail, sym.pkg)):
            cands = sorted(idx.by_q.get(m.group(1), ()), key=len)
            if cands:
                paths.add(cands[0])
    return paths


def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None):
    """Fixture material for one (symbol, role). n makes local names unique.
    role_apis: {api: via} of the role. file_imports is unused for Go.
    Returns (bodies, decls): bodies are function bodies, decls are top-level
    declarations as (text, hits)."""
    q = qualifier(sym.pkg)
    role, k, api = labels["role"], sym.kind, sym.id
    decoy = f"decoy{n}"
    bodies, decls = [], []
    if k == "func":
        bodies.append([(f"{q}.{sym.name}()", {api}, False)])
        decls.append((f"type {decoy} struct{{}}\n\nfunc ({decoy}) {sym.name}() {{}}", None))
        bodies.append([(f"var d {decoy}", None, False), (f"d.{sym.name}()", None, True)])
    elif k == "var":
        bodies.append([(f"_ = {q}.{sym.name}", {api}, False)])
        decls.append((f"type {decoy} struct{{ {sym.name} int }}", None))
        bodies.append([(f"var d {decoy}", None, False), (f"_ = d.{sym.name}", None, True)])
    elif k in ("method", "imethod", "field"):
        typ, mem = sym.owner, sym.member
        write = k == "field" and role in WRITE_ROLES
        if write:
            use = lambda x: f"{x}.{mem} = true"
        elif k == "field":
            use = lambda x: f"_ = {x}.{mem}"
        else:
            use = lambda x: f"{x}.{mem}()"
        star = "" if k == "imethod" else "*"
        if "typed" in via:
            bodies.append([(f"var x {star}{q}.{typ}", None, False), (use("x"), {api}, False)])
            if k == "field" and not write:     # assigning the field is not reading it...
                bodies.append([(f"var w {star}{q}.{typ}", None, False),
                               (f"w.{mem} = nil", None, True)])
                # ...but a read on the right of that assignment is
                bodies.append([(f"var v {star}{q}.{typ}", None, False),
                               (f"v.{mem} = v.{mem}", {api}, False)])
        if write:
            lit = f"{sym.pkg}.{typ}"
            bodies.append([(f"_ = {q}.{typ}{{{mem}: true}}", {api} | ({lit} & role_apis.keys()), False)])
        for v in (idx.vars_of(sym.pkg, typ)[:1] if "var" in via else []):
            bodies.append([(use(f"{q}.{v}"), {api}, False)])
        ctors = [c for c in idx.ctors(sym.pkg, typ) if c[2] and c[3] == sym.pkg]
        if ctors and "ctor" in via:
            callee, nres, call, _ = ctors[0]
            ctor_api = f"{sym.pkg}.{callee.split('.', 1)[1]}"
            lhs = "y" if nres == 1 else "y, " + ", ".join("_" for _ in range(nres - 1))
            bodies.append([(f"{lhs} := {call}", {ctor_api}, False), (use("y"), {api}, False)])
            single = [c for c in ctors if c[1] == 1]
            if single and not write:
                callee, _, call, _ = single[0]
                ctor_api = f"{sym.pkg}.{callee.split('.', 1)[1]}"
                bodies.append([(use(call), {api, ctor_api}, False)])
                bodies.append([(use(f"{call}.Hop()"), {api, ctor_api}, False)])
            if single:
                callee, _, call, _ = single[0]
                ctor_api = f"{sym.pkg}.{callee.split('.', 1)[1]}"
                decls.append((f"var pv{n} = {call}", {ctor_api}))
                bodies.append([(use(f"pv{n}"), {api}, False)])
        elif ctors:                            # ctor excluded: the value must NOT match
            callee, nres, call, _ = ctors[0]
            ctor_api = f"{sym.pkg}.{callee.split('.', 1)[1]}"
            lhs = "y" if nres == 1 else "y, " + ", ".join("_" for _ in range(nres - 1))
            bodies.append([(f"{lhs} := {call}", {ctor_api}, False), (use("y"), None, True)])
        if "import" in via:
            # matched by name in an importing file: a look-alike decoy WOULD match,
            # so the positive is an untyped receiver and precision is left to the oracle
            bodies.append([(f"var z interface{{}}", None, False), (use("z"), {api}, False)])
        else:
            if k == "field":
                decls.append((f"type {decoy} struct{{ {mem} bool }}", None))
            else:
                decls.append((f"type {decoy} struct{{}}\n\nfunc ({decoy}) {mem}() {{}}", None))
            bodies.append([(f"var d {decoy}", None, False), (use("d"), None, True)])
    elif k == "type":
        d = sym.detail
        if d.startswith("struct"):
            bodies.append([(f"_ = {q}.{sym.name}{{}}", {api}, False)])
            decls.append((f"type {sym.name} struct{{}}", None))
            bodies.append([(f"_ = {sym.name}{{}}", None, True)])
        elif d.startswith("func("):
            _, params, _ = split_sig(d[len("func"):])
            ps = ", ".join(f"p{i} {qualify(t, sym.pkg)}" for i, t in enumerate(params))
            decls.append((f"func sig{n}({ps}) {{\n}}", {api}))
            decls.append((f"type recv{n} struct{{}}", None))
            decls.append((f"func (recv{n}) sig{n}({ps}) {{\n}}", {api}))
            bodies.append([(f"_ = func({ps}) {{}}", {api}, False)])
            bodies.append([(f"_ = func(p0 int, p1 string) {{}}", None, True)])
        else:
            bodies.append([(f'_ = {q}.{sym.name}("")', {api}, False)])
            decls.append((f"type {decoy} string", None))
            bodies.append([(f'_ = {decoy}("")', None, True)])
    return bodies, decls


def by_name(items):
    """The role's entries matched by NAME (`via: import`), as (pkg, member, api,
    owner). items: [(rule_id, sym, labels, via)]."""
    return [(sym.pkg, sym.member, sym.id, sym.owner) for _, sym, _, via in items
            if "import" in via and sym.kind in ("method", "imethod", "field")]


def name_hits(by, need, file_imports, body, line, idx, write):
    """Apis of name-matched entries (`by`) that also hit this fixture line: an
    import-scoped entry matches its member by NAME, so every line in the role
    that uses `.Member` of that package is its hit too. Go tests the entry's own
    imports (`need`); file_imports and write are unused."""
    # (the engine matches an import pattern by path PREFIX)
    return {a for pkg, mem, a, own in by
            if any(p == pkg or p.startswith(pkg + "/") for p in need)
            and f".{mem}" in line
            and (line.split(f".{mem}", 1)[1][:1] in ("(", "", " ", ")"))
            and not any(f"{pq}.{mem}" in line for pq in idx.module_quals(pkg))
            and not _typed_as_other(body, line, pkg, mem, own, idx)}


def _typed_as_other(body, line, pkg, mem, owner, idx):
    """Is the receiver of `.mem` on this fixture line declared (`var x *q.T`)
    as another owner of mem? The name shape excludes those receivers."""
    m = re.search(rf"(\w+)\.{mem}\b", line)
    if not m:
        return False
    q = qualifier(pkg)
    for text, _, _ in body:
        d = re.fullmatch(rf"var {m.group(1)} \*?{q}\.(\w+)", text)
        if d and d.group(1) != owner and d.group(1) in idx.owners_of(pkg, mem):
            return True
    return False


def render(imports, items, rid_by_api):
    """Go source for one fixture file.
    items: [(rule_id, bodies, decls)]; rid_by_api: api -> rule ids in this role file."""
    out = ["// GENERATED by build/generate.py — do not edit", "package fixture", ""]
    out.append("import (")
    out += [f'\t"{p}"' for p in sorted(imports)]
    out += [")", ""]

    def ann(hits):
        ids = sorted({r for a in hits for r in rid_by_api.get(a, [])})
        return f"// ruleid: {', '.join(ids)}" if ids else None

    fn = 0
    for rid, bodies, decls in items:
        for text, hits in decls:
            a = hits and ann(hits)
            if a:
                out.append(a)
            out += [text, ""]
        for body in bodies:
            fn += 1
            out.append(f"func f{fn}() {{")
            for line, hits, is_decoy in body:
                a = hits and ann(hits)
                if a:
                    out.append("\t" + a)
                if is_decoy:
                    out.append(f"\t// ok: {rid}")
                out.append("\t" + line)
            out += ["}", ""]
    return "\n".join(out)
