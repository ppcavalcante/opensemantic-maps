"""
Python pattern construction: one surface item -> Opengrep matching shapes, plus
the synthesized fixture lines that exercise them.

Every shape here was measured on the pinned engine (evidence/probe-3.md,
feasibility-1.md T7, probe-5.md; 03-program-design.md C33, C43, C44, C62,
C69-C72). In short, for every spelling S of an item (its id and each `aliases=`
entry, C43):

  function, class   S(...)                         the engine resolves every import spelling
  variable, alias   S                              a call, a reference and an assignment
                                                   target, in every role (C69)
  member m of T     ctor   $X.m inside `$X = C(...)` / `with C(...) as $X:`, and
                           C(...).m, for C in Index.ctors(T, m) (C44); a method
                           constructor is `$R.n(...)` under its module's import,
                           never inside the `$X = $R.n(...)` binding $X (C76)
                    typed  $X.m + metavariable-type for each receiver of T.m;
                           a builtins owner by its short name (C62(2))
                    M.v.m  every public module variable/attribute/property typed
                           a receiver of T.m; S.m on the class object (C62(4))

The receivers of T.m (C75) are T and each public subclass S whose MRO (C3 over
`bases=`, declaration order) resolves m to T: no class before T on it has `X.m`.
                    "...".m  mapped str/bytes members (C62(3))
                    import $X.m in a file importing T's module or a public
                           subclass's module (opt-in; never for builtins, C71)

A bare builtin spelling N (open, eval, str) is two branches: inside a class with
`from $M import N` excluded, and outside any class with that and a module-level
`def N` excluded (C62(1)). A read of an attribute or property outside a WRITE
role is wrapped by `not_assigned`; in a WRITE role the bare `$X.m` matches both
the read and the assignment target (C70). One rule body per (entry, label),
however many alternatives it holds (C72).
"""
import collections, re, sys

EXT = "py"                         # fixture file extension
BASE_SURFACE = None                # the stdlib surface is the only one

VIA = ("ctor", "typed")            # the default; "import" is opt-in (C33)
VIA_ENUM = ("typed", "ctor", "import")

# An attribute is a setting or a steering value when WRITTEN; in these roles
# its bare shape matches both a read and an assignment target (C70).
WRITE_ROLES = ("config", "sink")

MEMBER_KINDS = ("method", "attribute", "property")
CALL_KINDS = ("function", "class", "method")
BUILTINS = "builtins"
LITERAL_OWNERS = ("builtins.str", "builtins.bytes")


def qualifier(pkg):
    """The name code uses for a module: the full dotted module (`import os.path`)."""
    return pkg


def _fields(detail):
    """'returns=a,b;bases=c' -> {'returns': ['a', 'b'], 'bases': ['c']}"""
    return {k: [x for x in v.split(",") if x]
            for k, v in (kv.split("=", 1) for kv in detail.split(";") if "=" in kv)}


def _public(iid):
    """no dotted segment is private (`_x`); dunders are public"""
    return not any(s.startswith("_") and not s.endswith("__") for s in iid.split("."))


def _met(module, imports):
    """An import I meets a guard G when I == G or I starts with G + '.': the
    engine's `import G ...` matches by prefix (probe-3 addendum 2)."""
    return any(i == module or i.startswith(module + ".") for i in imports)


def owner_id(sym):
    return f"{sym.pkg}.{sym.owner}"


# ── the surface index the generator needs ────────────────────────────────────

class Index:
    """Subclasses and MROs (`bases=`), constructors (`returns=`), typed holders
    (`type=`) and spellings (`aliases=`), derived from the surface (C43, C44,
    C62(4), C75)."""

    def __init__(self, surface):
        self.surface = surface
        self.fields = {sid: _fields(s.detail) for sid, s in surface.items()}
        self.children, self.returners, self.holders = (collections.defaultdict(set) for _ in range(3))
        for sid, f in self.fields.items():
            for b in f.get("bases", ()):
                self.children[b].add(sid)
            for r in f.get("returns", ()):
                self.returners[r].add(sid)
            for t in f.get("type", ()):
                self.holders[t].add(sid)
        self._subs, self._ctors, self._holders, self._mro, self._recv = {}, {}, {}, {}, {}
        self._fallback = set()             # classes whose bases= C3 cannot order (C75)

    def module_of(self, iid):
        return self.surface[iid].pkg if iid in self.surface else iid.rpartition(".")[0]

    def spelled(self, iid):
        """[(spelling, module)] for an item: the id, then each alias. A module-level
        item's alias is `<module>.<name>`, or the bare name for builtins; a member
        is spelled through every spelling of its owner (the class object, C62(4))."""
        sym = self.surface[iid]
        if sym.kind in MEMBER_KINDS:
            own = owner_id(sym)
            if own in self.surface:
                return [(f"{sp}.{sym.member}", mod) for sp, mod in self.spelled(own)]
            return [(iid, sym.pkg)]
        out = [(iid, sym.pkg)]
        for a in self.fields[iid].get("aliases", ()):
            if a != iid:
                out.append((a, a.rpartition(".")[0] or BUILTINS))
        return out

    def spellings(self, iid):
        return [sp for sp, _ in self.spelled(iid)]

    def subclasses(self, t):
        """t and every public (transitive) subclass of t, sorted"""
        if t not in self._subs:
            seen, todo = {t}, [t]
            while todo:
                for c in self.children[todo.pop()] - seen:
                    seen.add(c)
                    todo.append(c)
            self._subs[t] = sorted(c for c in seen if c == t or _public(c))
        return self._subs[t]

    def mro(self, c):
        """C75: c's MRO, C3 over `bases=` in declaration order; a class missing
        from the surface has no bases. Where C3 finds no consistent order, a
        left-to-right depth-first walk keeping each class's last occurrence,
        reported once per class on stderr and listed in `mro_fallbacks`."""
        if c in self._mro:
            return self._mro[c]
        self._mro[c] = [c]                                   # a cycle guard, never a result
        bases = self.fields.get(c, {}).get("bases", [])
        seqs = [list(self.mro(b)) for b in bases] + [list(bases)]
        out = [c]
        while seqs := [q for q in seqs if q]:
            head = next((q[0] for q in seqs if not any(q[0] in r[1:] for r in seqs)), None)
            if head is None:
                out = self._depth_first(c)
                self._fallback.add(c)
                print(f"python.py: {c}: bases= has no C3 order; MRO by depth-first fallback: "
                      f"{','.join(out)}", file=sys.stderr)
                break
            out.append(head)
            for q in seqs:
                if q[0] == head:
                    q.pop(0)
        self._mro[c] = out
        return out

    def _depth_first(self, c):
        walk = []

        def visit(x, path):
            walk.append(x)
            for b in self.fields.get(x, {}).get("bases", []):
                if b not in path:                            # a cycle guard
                    visit(b, path | {b})
        visit(c, {c})
        return [x for i, x in enumerate(walk) if x not in walk[i + 1:]]

    @property
    def mro_fallbacks(self):
        """the classes whose MRO so far came from the fallback, sorted"""
        return sorted(self._fallback)

    def receivers(self, t, m):
        """C75: t, then each public subclass of t whose MRO resolves member m to t
        (no class before t on it has the surface id `X.m`), sorted"""
        if (t, m) not in self._recv:
            def resolves(s):
                mro = self.mro(s)
                return t in mro and not any(f"{x}.{m}" in self.surface for x in mro[:mro.index(t)])
            self._recv[t, m] = [s for s in self.subclasses(t) if s == t or resolves(s)]
        return self._recv[t, m]

    def ctors(self, t, m):
        """C44, C75: every function, class or method whose returns= names a
        receiver of t.m, plus those classes themselves, sorted"""
        if (t, m) not in self._ctors:
            recv = self.receivers(t, m)
            self._ctors[t, m] = sorted(c for c in set(recv) | {r for s in recv for r in self.returners[s]}
                                       if c in self.surface
                                       and self.surface[c].kind in ("function", "class", "method"))
        return self._ctors[t, m]

    def typed_holders(self, t, m):
        """C62(4), C75: public module variables, attributes and properties whose
        type= names a receiver of t.m, sorted"""
        if (t, m) not in self._holders:
            self._holders[t, m] = sorted({h for s in self.receivers(t, m) for h in self.holders[s]
                                          if _public(h) and h in self.surface
                                          and self.surface[h].kind in ("variable", "attribute", "property")})
        return self._holders[t, m]

    def guards(self, t):
        """the import guard modules of a member of t: t's module and each public
        subclass's module (C59)"""
        return sorted({self.module_of(s) for s in self.subclasses(t)})

    def module_quals(self, pkg):
        """Qualifiers of pkg's module: a Python module is its own qualifier."""
        return [qualifier(pkg)]

    def owners_of(self, pkg, member):
        """Classes in pkg that have a member named member."""
        return sorted({s.owner for s in self.surface.values()
                       if s.pkg == pkg and s.owner and s.member == member and s.kind in MEMBER_KINDS})


# ── shapes ───────────────────────────────────────────────────────────────────

def _inside(text):
    return {"pattern-inside": text}


def _import_guard(modules):
    """probe-3 addendum: one `import G ...` per guard module covers every import spelling"""
    alts = [_inside(f"import {g}\n...") for g in sorted(modules)]
    return alts[0] if len(alts) == 1 else {"pattern-either": alts}


def _bare(core, name):
    """C62(1): a bare builtin spelling N as two branches: inside `class $K:` with only
    the `from $M import N` exclusion; outside any class with that plus `def N`"""
    from_imp = {"pattern-not-inside": f"from $M import {name}\n..."}
    return [{"patterns": [_inside("class $K:\n    ...")] + core + [from_imp]},
            {"patterns": core + [{"pattern-not-inside": "class $K:\n    ..."}, from_imp,
                                 {"pattern-not-inside": f"def {name}(...):\n    ...\n..."}]}]


def _one(core):
    return core[0] if len(core) == 1 else {"patterns": core}


def _spelled_branches(idx, iid, pattern):
    """one branch per spelling; pattern(sp) -> the pattern text"""
    out = []
    for sp, _ in idx.spelled(iid):
        core = [{"pattern": pattern(sp)}]
        out += _bare(core, sp) if "." not in sp else [_one(core)]
    return out


def _short(t):
    """C62(2): a builtins owner is written by its short name"""
    return t[len(BUILTINS) + 1:] if t.startswith(BUILTINS + ".") else t


def _ctor_branches(idx, t, m, use):
    """C44: `use("$X")` inside `$X = C(...)` / `with C(...) as $X:`, plus the chained
    `use("C(...)")`, for C in Index.ctors(t, m) (C75); a method constructor is
    `$R.n(...)`, carries its module's import guard and never matches inside the
    `$X = $R.n(...)` that binds $X (C76). No builtins method constructor (C71)."""
    out, qual, by_guard = [], [], collections.defaultdict(set)
    for c in idx.ctors(t, m):
        sym = idx.surface[c]
        if sym.kind == "method":
            if sym.pkg != BUILTINS:
                by_guard[sym.pkg].add(sym.member)
            continue
        for sp, _ in idx.spelled(c):
            ins = [_inside(f"$X = {sp}(...)\n..."), _inside(f"with {sp}(...) as $X:\n    ...")]
            if "." in sp:
                qual += ins
                out.append({"pattern": use(f"{sp}(...)")})
            else:
                out += _bare([{"pattern": use("$X")}, {"pattern-either": ins}], sp)
                out += _bare([{"pattern": use(f"{sp}(...)")}], sp)
    if qual:
        out.insert(0, {"patterns": [{"pattern": use("$X")}, {"pattern-either": qual}]})
    for g, names in sorted(by_guard.items()):
        ins = [x for n in sorted(names) for x in (_inside(f"$X = $R.{n}(...)\n..."),
                                                  _inside(f"with $R.{n}(...) as $X:\n    ..."))]
        # C76: never the right-hand side of the assignment that binds $X ($X and
        # $R are bound by then, so a use after an earlier binding still matches)
        own = [{"pattern-not-inside": f"$X = $R.{n}(...)"} for n in sorted(names)]
        out.append({"patterns": [{"pattern": use("$X")}, {"pattern-either": ins}] + own + [_import_guard([g])]})
        chained = [{"pattern": use(f"$R.{n}(...)")} for n in sorted(names)]
        out.append({"patterns": [chained[0] if len(chained) == 1 else {"pattern-either": chained},
                                 _import_guard([g])]})
    return out


def _use(sym):
    """the member expression on a receiver: a call for a method, else the bare access"""
    m = sym.member
    return (lambda r: f"{r}.{m}(...)") if sym.kind == "method" else (lambda r: f"{r}.{m}")


def shapes(sym, labels, idx, via=VIA):
    """Opengrep pattern-either branches for one item under one label."""
    for v in via:
        if v not in VIA_ENUM:
            raise ValueError(f"{sym.id}: via {v} not valid for python")
    k = sym.kind
    if k in ("function", "class"):
        return _spelled_branches(idx, sym.id, lambda sp: f"{sp}(...)")
    if k in ("variable", "alias"):                   # C69: every role
        return _spelled_branches(idx, sym.id, lambda sp: sp)
    if k in MEMBER_KINDS:
        t, use = owner_id(sym), _use(sym)
        out = []
        if "ctor" in via:
            out += _ctor_branches(idx, t, sym.member, use)
        if "typed" in via:
            out += [{"patterns": [{"pattern": use("$X")},
                                  {"metavariable-type": {"metavariable": "$X", "type": _short(s)}}]}
                    for s in idx.receivers(t, sym.member)]
        out += [{"pattern": use(sp)} for h in idx.typed_holders(t, sym.member) for sp in idx.spellings(h)]
        out += [{"pattern": use(sp)} for sp in idx.spellings(t)]     # the class object
        if t in LITERAL_OWNERS:
            out.append({"pattern": use('"..."')})
        if "import" in via and sym.pkg != BUILTINS:                  # C71
            out.append({"patterns": [{"pattern": use("$X")}, _import_guard(idx.guards(t))]})
        return out
    raise ValueError(f"{sym.id}: kind {k}")


def _either(branches):
    return branches[0] if len(branches) == 1 else {"pattern-either": branches}


def matching(sym, labels, idx, via=VIA):
    """The rule's matching body: one per (entry, label), whatever its size (C72).
    A read-guarded `import` branch keeps its import guard OUTSIDE not_assigned, as
    slice 8 measured it: inside, the restore's metavariable-pattern cannot see the
    file's imports and drops every right-hand-side read."""
    branches = shapes(sym, labels, idx, via)
    if not (_read_guarded(sym, labels) and "import" in via and sym.pkg != BUILTINS):
        return not_assigned(sym, labels, _either(branches))
    rest, (core, guard) = branches[:-1], branches[-1]["patterns"]    # shapes puts `import` last
    return {"pattern-either": [not_assigned(sym, labels, _either(rest)),
                               {"patterns": [not_assigned(sym, labels, core), guard]}]}


def _read_guarded(sym, labels):
    return sym.kind in ("attribute", "property") and labels["role"] not in WRITE_ROLES


def not_assigned(sym, labels, main):
    """An attribute READ is not the same attribute ASSIGNED (Go's not_assigned):
    exclude the assignment, then restore reads on its right-hand side. In a WRITE
    role the bare shape stands, matching both (C70)."""
    if not _read_guarded(sym, labels):
        return main
    m = sym.member
    return {"pattern-either": [
        {"patterns": [main, {"pattern-not-inside": f"$GX.{m} = $GV"}]},
        {"patterns": [{"pattern": f"$GY.{m} = $GR"},
                      {"metavariable-pattern": {"metavariable": "$GR", **main}},
                      {"focus-metavariable": "$GR"}]}]}


# ── fixture synthesis ────────────────────────────────────────────────────────
# A fixture body is a list of (line, hits, decoy). `hits` is the set of api ids
# the line should be matched by; render turns it into `# ruleid:` for every rule
# of the role file under test. A `set()` (not None) lets generate.py add the
# name hits of other entries. `decoy` lines get `# ok:` for the entry itself.

def _ctor_pick(idx, t, m):
    """the fixture's constructor of t.m's receivers: the first non-method
    constructor in sorted order, else the first method constructor outside
    builtins (C71), else None"""
    cs = idx.ctors(t, m)
    for c in cs:
        if idx.surface[c].kind != "method":
            return c
    for c in cs:
        if idx.surface[c].pkg != BUILTINS:
            return c
    return None


def _call_spelling(idx, c):
    """how a fixture calls constructor c: a builtin by its bare name, else its id"""
    sps = idx.spelled(c)
    for sp, _ in sps:
        if "." not in sp:
            return sp
    return sps[0][0]


def _receivers(sym, idx, via):
    """[(shape, detail)] the fixture exercises for a member entry"""
    t, out = owner_id(sym), []
    if "ctor" in via:
        c = _ctor_pick(idx, t, sym.member)
        if c:
            out.append(("ctor", c))
    if "typed" in via:
        out.append(("typed", t))
    hs = idx.typed_holders(t, sym.member)
    if hs:
        out.append(("holder", hs[0]))
    out.append(("class", t))
    if t in LITERAL_OWNERS:
        out.append(("literal", t))
    return out


def imports_for(sym, idx):
    """every module a fixture for sym may import, whatever its via: each spelling's
    module, or for a member every receiver's module (a bare builtin needs none)"""
    if sym.kind not in MEMBER_KINDS:
        return {mod for _, mod in idx.spelled(sym.id) if mod != BUILTINS}
    mods = {sym.pkg}
    for shape, d in _receivers(sym, idx, VIA_ENUM):
        if shape == "ctor" and "." not in _call_spelling(idx, d) and idx.surface[d].kind != "method":
            continue                                 # a bare builtin constructor
        if shape != "literal":
            mods.add(idx.module_of(d))
    return mods - {BUILTINS}


def _form_ok(kind, write, rest):
    """the form test of an entry's rule on the text after the matched name"""
    if kind in CALL_KINDS:
        return re.match(r"\s*\(", rest) is not None
    if kind in ("attribute", "property") and not write:
        return re.match(r"\s*=(?!=)", rest) is None
    return True


def _reached(shape, detail, e_sym, e_via, idx, file_imports):
    """does entry E' (e_sym, e_via)'s rule reach a receiver built by `shape`?"""
    t = owner_id(e_sym)
    if shape == "ctor":
        c = idx.surface[detail]
        if "ctor" not in e_via:
            return False
        if c.kind != "method":
            return detail in idx.ctors(t, e_sym.member)
        return c.pkg != BUILTINS and any(
            idx.surface[x].kind == "method" and idx.surface[x].member == c.member
            and idx.surface[x].pkg != BUILTINS and _met(idx.surface[x].pkg, file_imports)
            for x in idx.ctors(t, e_sym.member))
    if shape == "typed":
        return "typed" in e_via and detail in idx.receivers(t, e_sym.member)
    if shape == "holder":
        return detail in idx.typed_holders(t, e_sym.member)
    if shape == "class":
        return detail == t
    if shape == "literal":
        return t in LITERAL_OWNERS
    return False


def _reach_hits(sym, shape, detail, line, role_apis, idx, file_imports, write):
    """QA8-R1: every other entry of the role with the same member name whose rule
    matches the line's form and reaches its receiver"""
    out = set()
    m = re.search(rf"\.{re.escape(sym.member)}(?!\w)", line)
    for api, e_via in role_apis.items():
        e = idx.surface.get(api)
        if api == sym.id or e is None or e.kind not in MEMBER_KINDS or e.member != sym.member:
            continue
        if m and _form_ok(e.kind, write, line[m.end():]) and \
                _reached(shape, detail, e, e_via, idx, file_imports):
            out.add(api)
    return out


def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None):
    """Fixture material for one (item, label). role_apis: {api: via} of the role;
    file_imports: the fixture file's final imports. Returns (bodies, []): each
    body becomes its own `def _f<n>():`, so every point has an anchor."""
    api, k = sym.id, sym.kind
    write = labels["role"] in WRITE_ROLES
    file_imports = file_imports or set()
    bodies = []
    if k in ("function", "class"):
        for sp, _ in idx.spelled(api):
            bodies.append([(f"{sp}()", {api}, False)])
        bodies.append([(f"_ = {idx.spellings(api)[0]}", set(), True)])   # a reference is not a call
        return bodies, []
    if k in ("variable", "alias"):                   # C69
        for sp, _ in idx.spelled(api):
            bodies.append([(f"{sp}()", {api}, False)])
            bodies.append([(f"_ = {sp}", {api}, False)])
            if write:
                bodies.append([(f"{sp} = None", {api}, False)])
        name = api.rpartition(".")[2]
        bodies.append([("d = None", None, False), (f"_ = d.{name}", set(), True)])
        return bodies, []
    if k not in MEMBER_KINDS:
        raise ValueError(f"{api}: kind {k}")
    m = sym.member
    if k == "method":
        uses = [lambda r: f"{r}.{m}()"]
    elif write:                                      # C70: a read and an assignment target
        uses = [lambda r: f"_ = {r}.{m}", lambda r: f"{r}.{m} = None"]
    else:
        uses = [lambda r: f"_ = {r}.{m}"]

    def pos(shape, detail, recv, pre=()):
        for use in uses:
            line = use(recv)
            hits = {api} | _reach_hits(sym, shape, detail, line, role_apis, idx, file_imports, write)
            bodies.append(list(pre) + [(line, hits, False)])

    for shape, d in _receivers(sym, idx, via):
        if shape == "ctor":
            c = idx.surface[d]
            if c.kind == "method":
                pre = [("r = None", None, False), (f"y = r.{c.member}()", set(), False)]
            else:
                pre = [(f"y = {_call_spelling(idx, d)}()", set(), False)]
            pos("ctor", d, "y", pre)
        elif shape == "typed":
            pos("typed", d, "x", [(f"x: {_short(d)}", set(), False)])
            if k != "method" and not write:          # assigning is not reading...
                bodies.append([(f"w: {_short(d)}", set(), False), (f"w.{m} = None", set(), True)])
                # ...but a read on the right of that assignment is
                line = f"v.{m} = v.{m}"
                bodies.append([(f"v: {_short(d)}", set(), False),
                               (line, {api} | _reach_hits(sym, "typed", d, f"_ = v.{m}", role_apis,
                                                          idx, file_imports, write), False)])
        elif shape == "holder":
            pos("holder", d, idx.spellings(d)[0])
        elif shape == "class":
            pos("class", d, idx.spellings(d)[0])
        elif shape == "literal":
            pos("literal", d, '""')
    if "import" in via and sym.pkg != BUILTINS:
        # matched by name in an importing file: a look-alike decoy WOULD match
        for use in uses:
            bodies.append([("z = None", None, False), (use("z"), {api}, False)])
    else:
        for use in uses:
            bodies.append([("z = None", None, False), (use("z"), set(), True)])
    return bodies, []


def by_name(items):
    """The role's entries as name tuples (match_kind, spelling_or_member, module,
    api, kind): a `dotted` tuple per spelling of every item (its id, then each
    `aliases=` entry), and a `member` tuple per `via: import` member entry whose
    owner is not in builtins (C43, C71). items: [(rule_id, sym, labels, via)]."""
    out = []
    for _, sym, _, via in items:
        out.append(("dotted", sym.id, sym.pkg, sym.id, sym.kind))
        for a in _fields(sym.detail).get("aliases", ()):
            if a != sym.id:
                out.append(("dotted", a, a.rpartition(".")[0] or BUILTINS, sym.id, sym.kind))
        if "import" in via and sym.kind in MEMBER_KINDS and sym.pkg != BUILTINS:
            out.append(("member", sym.member, sym.pkg, sym.id, sym.kind))
    return out


def name_hits(by, need, file_imports, body, line, idx, write):
    """Apis in `by` whose rule also matches this fixture line, by the same form test
    as the rule: a `dotted` spelling as a whole dotted name whose module the file
    imports (or builtins); a `member` `.m` in a file meeting one of its guard
    modules. `need` and `body` are unused for Python."""
    out = set()
    for mk, name, mod, api, kind in by:
        if api in out:
            continue
        if mk == "dotted":
            if mod != BUILTINS and not _met(mod, file_imports):
                continue
            rx = rf"(?<![\w.]){re.escape(name)}(?!\w)"
        else:
            if not any(_met(g, file_imports) for g in idx.guards(api.rpartition(".")[0])):
                continue
            rx = rf"\.{re.escape(name)}(?!\w)"
        if any(_form_ok(kind, write, line[x.end():]) for x in re.finditer(rx, line)):
            out.add(api)
    return out


def render(imports, items, rid_by_api):
    """Python source for one fixture file.
    items: [(rule_id, bodies, decls)]; rid_by_api: api -> rule ids in this role file."""
    out = ["# GENERATED by build/generate.py — do not edit"]
    out += [f"import {m}" for m in sorted(imports)]

    def ann(hits):
        ids = sorted({r for a in hits for r in rid_by_api.get(a, [])})
        return f"# ruleid: {', '.join(ids)}" if ids else None

    fn = 0
    for rid, bodies, _ in items:                    # synth writes no top-level declarations
        for body in bodies:
            fn += 1
            out += ["", "", f"def _f{fn}():"]
            for line, hits, is_decoy in body:
                a = hits and ann(hits)
                if a:
                    out.append("    " + a)
                if is_decoy:
                    out.append(f"    # ok: {rid}")
                out.append("    " + line)
    return "\n".join(out)
