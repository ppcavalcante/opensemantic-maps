"""Java (java-map): the JDK fingerprint helpers (C42, C61 (5)), the surface
index, `check_entries` for validate.py (C27(2)), and the pattern shapes behind
generate.py's per-language contract.

Every shape was measured on the pinned engine (ENGINE-NOTES §9b; slice 4's
feasibility.py `Generator`, whose forms these are). For an id, with T written in
each of its names (qualified; java.lang also simple; otherwise simple under an
`import T;`/`import pkg.*;` guard):

  class               new T(...) in four generic forms, new T(...) { ... },
                      super(...); inside `class $C extends T` and `$C(...) {}`,
                      the text `T::new` (C32: {call, ref})
  interface           new T(...) { ... } only; record: new T(...) and `T::new`
                      only; enum: none, so an enum type entry is refused
  annotation          @T(...) (also a marker use)
  method T.m          static (`static`, or `static-mixed` with the instance forms,
                      C66): T.m(...)
                      instance: (S $X).m(...) for each receiver S of T.m
                      (Index.receivers, C27(3)) in nine generic forms, array
                      elements, classic-for and catch scopes; this-calls inside a
                      subclass scope; a producer chained by name (`returns=`);
                      `var $X = new T(...)`; JDK fields holding a receiver
                      (`type=`); Object's final methods by name only
                      both: the text `T::m`
  field, enum-constant  static: T.f; instance: (S $X).f; an inherited field in a
                      subclass scope; an enum constant as a switch label; in a
                      WRITE role also `= $V`, `+= $V`, `-= $V`, `++`, `--`
  merged field+method row (C68): both the method and the field forms

The fingerprint binds the surface (and later the oracle's `#jdk` line) to one
JDK: `vendor=<java.vendor>;runtime=<java.runtime.version>;ct.sym=<sha256 of
lib/ct.sym>;modules=<sha256 of lib/modules>`, compared byte for byte."""
import collections, re

from common import ROOT, labels_of

HEADER = "# jdk-fingerprint: "


def canonical_fingerprint(vendor, runtime, ctsym_sha, modules_sha):
    """the one canonical form both fingerprint writers use; a value that is
    empty or holds `;`, `=` or a non-printable character (tab, newline, a
    control) is refused; a space is kept ("Eclipse Adoptium")"""
    fields = (("vendor", vendor), ("runtime", runtime), ("ct.sym", ctsym_sha), ("modules", modules_sha))
    for k, v in fields:
        if not v or not v.isprintable() or any(c in v for c in ";="):
            raise ValueError(f"fingerprint {k}: {v!r}")
    return ";".join(f"{k}={v}" for k, v in fields)


def surface_fingerprint(path):
    """the `# jdk-fingerprint:` value of the surface at `path` (its leading
    comment block only); ValueError when there is none"""
    with open(ROOT / path, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                break
            if line.startswith(HEADER):
                return line[len(HEADER):].rstrip("\n")
    raise ValueError(f"{path}: no {HEADER.strip()} line")


# ── the surface index the generator needs ────────────────────────────────────

TYPE_KINDS = ("class", "interface", "enum", "record", "annotation")
MEMBER_KINDS = ("method", "field", "enum-constant")


def _detail(detail):
    """'returns=a,b;static' -> ({'returns': ['a', 'b']}, {'static'}): the values,
    and the bare flags (static, static-mixed, inherited, ...)"""
    values, flags = {}, set()
    for part in detail.split(";") if detail != "-" else ():
        k, eq, v = part.partition("=")
        if eq:
            values[k] = [x for x in v.split(",") if x]
        else:
            flags.add(k)
    return values, flags


class Index:
    """Supertypes (`bases=`), producers (`returns=`), holders (`type=`) and the
    bare flags of every surface id (C26), and Java's member lookup over them."""

    def __init__(self, surface):
        self.surface = surface
        self.values, self.flags = {}, {}
        self.children = collections.defaultdict(set)
        self.returners = collections.defaultdict(set)      # type -> methods returning it
        self.holders = collections.defaultdict(set)        # type -> fields typed as it
        for sid, s in surface.items():
            self.values[sid], self.flags[sid] = _detail(s.detail)
            for b in self.values[sid].get("bases", ()):
                self.children[b].add(sid)
            if s.kind == "method":
                for r in self.values[sid].get("returns", ()):
                    self.returners[r].add(sid)
            for t in self.values[sid].get("type", ()):
                if s.kind in MEMBER_KINDS:
                    self.holders[t].add(sid)
        self.entries = frozenset()                       # mapped ids (bind_entries)
        self._lookup, self._subs, self._anc = {}, {}, {}

    def bind_entries(self, entries):
        """the map's entries, which `receivers` skips at (C27(3)); generate.py
        calls this once before any rule is built"""
        self.entries = frozenset(e["api"] for e in entries)

    def kind(self, sid):
        return self.surface[sid].kind if sid in self.surface else None

    def bases(self, t):
        return self.values.get(t, {}).get("bases", [])

    def lookup(self, t):
        """the order Java's member lookup visits t's supertypes: t, its class
        chain, then the interfaces of each class on it, breadth first"""
        if t not in self._lookup:
            chain, x = [t], t
            while True:
                sup = [b for b in self.bases(x) if self.kind(b) not in ("interface", "annotation")]
                if not sup or sup[0] in chain or self.kind(x) == "interface":
                    break
                x = sup[0]
                chain.append(x)
            order, todo = list(chain), collections.deque(chain)
            while todo:
                for b in self.bases(todo.popleft()):
                    if b not in order and (self.kind(b) == "interface" or b not in self.surface):
                        order.append(b)
                        todo.append(b)
            self._lookup[t] = order
        return self._lookup[t]

    def subtypes(self, t):
        """t and every JDK type below it (the reverse `bases=` closure), sorted"""
        if t not in self._subs:
            seen, todo = {t}, [t]
            while todo:
                for c in self.children[todo.pop()] - seen:
                    seen.add(c)
                    todo.append(c)
            self._subs[t] = sorted(seen)
        return self._subs[t]

    def ancestors(self, t):
        """every type above t (the `bases=` closure), t excluded"""
        if t not in self._anc:
            out, todo = set(), [t]
            while todo:
                for b in self.bases(todo.pop()):
                    if b not in out:
                        out.add(b)
                        todo.append(b)
            self._anc[t] = frozenset(out)
        return self._anc[t]

    def closer(self, x, t):
        """does member lookup prefer x's member to t's? x is below t, or x is a
        class and t an interface (a class's method wins). Independent of the
        order `bases=` lists supertypes in (an interface diamond)."""
        return t in self.ancestors(x) or (self.kind(t) == "interface" and self.kind(x) != "interface")

    def receivers(self, t, m, entries=None):
        """C27(3): t, then each JDK subtype S of t whose member lookup meets no
        closer X with an entry X.m (`entries`: mapped ids; default the bound
        entries). A subtype whose own surface id S.m has no entry stays:
        overloads are collapsed, so nearly every subtype declares the name."""
        entries = self.entries if entries is None else entries

        def reaches(s):
            return not any(x != t and f"{x}.{m}" in entries and self.closer(x, t) for x in self.lookup(s))
        return [t] + [s for s in self.subtypes(t) if s != t and reaches(s)]

    def parent(self, api, entries):
        """C27(2): the mapped member api overrides: among the supertypes on its
        owner's lookup with an entry of the same name, the most specific one (no
        other candidate is closer than it); ties go to lookup order. None if none."""
        t, _, m = api.rpartition(".")
        cands = [x for x in self.lookup(t)[1:] if f"{x}.{m}" in entries]
        best = [x for x in cands if not any(y != x and self.closer(y, x) for y in cands)]
        return f"{(best or cands)[0]}.{m}" if cands else None

    def hierarchy(self, api):
        """C27(1): api and every surface id with its member name on a supertype
        (by lookup) or a subtype of its owner"""
        t, _, m = api.rpartition(".")
        return {f"{x}.{m}" for x in self.lookup(t) + self.subtypes(t) if f"{x}.{m}" in self.surface} | {api}


def _label_set(entry):
    return {(lab["role"], lab["facet"]) for lab in labels_of(entry)}


def check_entries(doc, surface):
    """C27(2): one error per member entry that overrides a mapped parent (the
    most specific supertype with an entry of the same member name, Index.parent)
    and whose labels differ from the parent's without a `differs` reason.
    Called by validate.py after its per-entry checks; ids not in the surface
    were already reported there and are skipped."""
    idx = Index(surface)
    by_api = {e["api"]: e for e in doc["entries"]}
    errs = []
    for i, ent in enumerate(doc["entries"]):
        api = ent["api"]
        if api in surface and surface[api].kind == "enum":
            errs.append(f"entries[{i}] {api}: an enum type has no site the oracle records (C32: no "
                        "construction in valid Java); map its constants or methods, or exclude it")
            continue
        if api not in surface or surface[api].kind not in MEMBER_KINDS or "differs" in ent:
            continue
        parent = idx.parent(api, by_api)
        if parent and _label_set(by_api[parent]) != _label_set(ent):
            mine = ", ".join(f"{r}/{f}" for r, f in sorted(_label_set(ent)))
            theirs = ", ".join(f"{r}/{f}" for r, f in sorted(_label_set(by_api[parent])))
            errs.append(f"entries[{i}] {api}: overrides {parent} ({theirs}) with other labels ({mine}); "
                        "carry the parent's labels or give a `differs:` reason (C27(2))")
    return errs


# ── shapes ───────────────────────────────────────────────────────────────────
# The forms of feasibility.py's `Generator` (slice 4), every one measured on the
# pinned engine (ENGINE-NOTES §9b); the receiver types come from the
# entry-based `Index.receivers` (C27(3)) instead of slice 4's name-based closure.
# C65's emission gate: no form family (typed, objname, chain, chain-any,
# holder, this, inhfield, ref) and no (id, family) pair fails 80% precision on
# both corpora (slice-5.md), so none is withheld.

EXT = "java"                           # fixture file extension
BASE_SURFACE = None                    # the JDK surface is the only one
# typed: typed receivers, subclass scopes, inherited fields; var: JDK fields
# holding a receiver (Go's package vars); ctor: chained producers and
# `var $X = new T(...)` (values a call or constructor returns)
VIA = ("typed", "var", "ctor")
VIA_ENUM = VIA
WRITE_ROLES = ("config", "sink")       # a field in these roles: its writes too
# The fixture split (C78, slice-7.md). The engine's rule test costs about the
# role file's lines times the fixture's lines: 100 entries against the
# 394,011-line stress rule file took 59 s. So a role's fixtures are split into
# files of at most FIXTURE_BUDGET // (rule-file lines) entries each, about the
# same time per file whatever the role's size. Go and Python define no such hook.
# The value is tuned to the measured per-file times: slice 16 (C92) lowered it
# from 40,000,000 so that every rule-test file passes well within 200 s.
FIXTURE_BUDGET = 20_000_000


def fixture_items(rule_lines):
    """the most entries one fixture file of a role holds, given the role's rule
    file's line count (generate.py's optional split hook); at least 1"""
    return max(1, FIXTURE_BUDGET // max(1, rule_lines))


JAVA_LANG = "java.lang"
OBJECT = "java.lang.Object"
THROWABLE = "java.lang.Throwable"
CLASS = "java.lang.Class"
OBJECT_FINAL = ("getClass", "notify", "notifyAll", "wait")    # name-only forms: these alone
GENERICS = ("", "<$A>", "<$A, $B>", "<?>", "<? extends $A>", "<? super $A>", "<?, ?>", "<$A, ?>", "<?, $B>")
NEW_GENERICS = ("", "<>", "<$A>", "<$A, $B>")
ANON_GENERICS = ("", "<>", "<$A>")
SUPER_GENERICS = ("", "<$A>", "<$A, $B>")
WRITE_OPS = (" = $V", " += $V", " -= $V", "++", "--")
# C32 gives class, interface, enum and record {call, ref} through constructors;
# these are the forms each kind can have in valid Java. An interface is only
# instantiated anonymously; a record is final; an enum has no construction site
# at all, so check_entries refuses an enum type entry.
CTOR_FORMS = {"class": ("new", "anonymous", "super", "ref"), "interface": ("anonymous",),
              "record": ("new", "ref")}


def _pkg(idx, t):
    return idx.surface[t].pkg if t in idx.surface else t.rpartition(".")[0]


def names(idx, t):
    """[(name, import guards)] for each way code writes type t: the qualified
    name, unguarded; for java.lang the simple (nested) name, unguarded (the
    implicit import); otherwise each simple or partly qualified name, under an
    import that makes it visible (single-type or on-demand)"""
    pkg = _pkg(idx, t)
    rest = t[len(pkg) + 1:].split(".")
    out = [(t, ())]
    if pkg == JAVA_LANG:
        return out + [(".".join(rest), ())]
    for k in range(len(rest)):
        outer, parent = ".".join([pkg] + rest[:k + 1]), ".".join([pkg] + rest[:k])
        out.append((".".join(rest[k:]), (f"import {outer};", f"import {parent}.*;")))
    return out


def plain(idx, t):
    """the names an expression pattern needs: qualified (the engine resolves the
    file's imports) and, for java.lang, the simple name (it does not resolve the
    implicit import, §9b)"""
    return [n for n, g in names(idx, t) if not g]


def _either(pats):
    return [p if isinstance(p, dict) else {"pattern": p} for p in pats]


def shadows(idx, t):
    """C86: the types whose single-type import shadows java.lang type t's simple
    name in a file — every other surface type with the simple name of t's
    top-level type (a nested java.lang type is written through it: `import
    foo.Thread;` hides `Thread.State` too, N9), sorted; [] outside java.lang"""
    if _pkg(idx, t) != JAVA_LANG:
        return []
    if not hasattr(idx, "_by_simple"):
        idx._by_simple = collections.defaultdict(list)
        for s, sym in idx.surface.items():
            if sym.kind in TYPE_KINDS:
                idx._by_simple[s.rpartition(".")[2]].append(s)
    top = t[len(JAVA_LANG) + 1:].split(".")[0]
    return sorted(x for x in idx._by_simple[top] if x != f"{JAVA_LANG}.{top}")


def twins(idx, t):
    """slice 15: the surface types with t's in-package name (top-level and nested
    part) in a subpackage of t's package, sorted. The engine matches an import
    pattern by path prefix (ENGINE-NOTES §9), so t's import guards also hold
    where a twin is imported; [] for java.lang (its simple names are unguarded)"""
    pkg = _pkg(idx, t)
    if pkg == JAVA_LANG:
        return []
    if not hasattr(idx, "_by_rest"):
        idx._by_rest = collections.defaultdict(list)
        for s, sym in idx.surface.items():
            if sym.kind in TYPE_KINDS:
                idx._by_rest[s[len(sym.pkg) + 1:]].append(s)
    rest = t[len(pkg) + 1:]
    return sorted(x for x in idx._by_rest[rest] if _pkg(idx, x).startswith(pkg + "."))


def _not_shadowed(idx, t, n):
    """the pattern-not-inside guards for writing t as n: one per shadowing
    import when n is a java.lang simple name (C86); for another simple or
    partly qualified name, one per import guard under which a subpackage twin
    is visible as n (slice 15: the engine's prefix match would let t's own
    guard hold there); none for the qualified name (it resolves through the
    file's imports)"""
    if n == t:
        return []
    imports = list(shadows(idx, t)) + [i[len("import "):-1] for x in twins(idx, t) + nested_twins(idx, t)
                                       for m, g in names(idx, x) if m == n for i in g]
    return [{"pattern-not-inside": f"import {x};\n...\n"} for x in imports]


def _unshadowed(idx, t, n, pats):
    """`pats`, written with name n of t, as branches; under _not_shadowed's
    guards when there are any (C86)"""
    body, nots = _either(pats), _not_shadowed(idx, t, n)
    return [{"patterns": [{"pattern-either": body}] + nots}] if nots else body


def _scope(idx, t, n, text):
    """a pattern-inside scope written with name n of t, unless shadowed (C86)"""
    nots = _not_shadowed(idx, t, n)
    return {"patterns": [{"pattern-inside": text}] + nots} if nots else {"pattern-inside": text}


def _guarded(guards, pats):
    """`pats` as branches, under one of the import guards when there are any"""
    body = _either(pats)
    if not guards:
        return body
    return [{"patterns": [{"pattern-either": [{"pattern-inside": f"{g}\n...\n"} for g in guards]},
                          {"pattern-either": body}]}]


def parent_twins(idx, t):
    """slice 16: the types t is a subpackage twin of (twins' converse), sorted"""
    pkg = _pkg(idx, t)
    if pkg == JAVA_LANG:
        return []
    twins(idx, t)                       # builds idx._by_rest
    return sorted(y for y in idx._by_rest.get(t[len(pkg) + 1:], ())
                  if y != t and pkg.startswith(_pkg(idx, y) + "."))


def _by_last(idx, pkg, simple):
    """the surface types of package `pkg` whose simple name is `simple`"""
    if not hasattr(idx, "_by_last"):
        idx._by_last = collections.defaultdict(list)
        for s, sym in idx.surface.items():
            if sym.kind in TYPE_KINDS:
                idx._by_last[(sym.pkg, s.rpartition(".")[2])].append(s)
    return idx._by_last[(pkg, simple)]


def nested_twins(idx, t):
    """slice 18 (C96): the types of t's package whose in-package name ends in
    t's (`P.CLinker.VaList` for `P.VaList`), sorted. The engine reads a nested
    type's import as a subpackage's (`import P.VaList;` holds where the file
    imports `P.CLinker.VaList`), so they are twins as twins' are; [] for
    java.lang (its simple names are unguarded)"""
    pkg = _pkg(idx, t)
    if pkg == JAVA_LANG:
        return []
    rest = t[len(pkg) + 1:]
    return sorted(x for x in _by_last(idx, pkg, rest.rpartition(".")[2])
                  if x[len(pkg) + 1:].endswith("." + rest))


def nested_parents(idx, t):
    """slice 18 (C96): the types t is a nested twin of (nested_twins' converse), sorted"""
    pkg = _pkg(idx, t)
    if pkg == JAVA_LANG:
        return []
    rest = t[len(pkg) + 1:]
    return sorted(y for y in _by_last(idx, pkg, rest.rpartition(".")[2])
                  if rest.endswith("." + y[len(pkg) + 1:]))


def _guarded_unshadowed(idx, t, n, guards, pats):
    """`pats`, written with name n of t, under one of n's import `guards`
    (_guarded over _unshadowed). Where t has a same-named type in a subpackage
    or a parent package (slice 15, slice 16), one branch per guard instead, since
    in Java a single-type import shadows the type an on-demand import brings in
    and the engine matches an import pattern by path prefix: under t's own
    single-type import, only a twin's single-type import is excluded (a twin's
    on-demand import does not shadow it); under t's on-demand import, every twin
    import and a parent twin's single-type import are excluded."""
    if not guards:
        return _unshadowed(idx, t, n, pats)
    tw = [i for x in twins(idx, t) + nested_twins(idx, t) for m, g in names(idx, x) if m == n for i in g]
    par = [i for y in parent_twins(idx, t) + nested_parents(idx, t)
           for m, g in names(idx, y) if m == n for i in g if not i.endswith(".*;")]
    if not tw and not par:
        return _guarded(guards, _unshadowed(idx, t, n, pats))
    body, out = _either(pats), []
    for imp in guards:
        demand = imp.endswith(".*;")
        nots = [f"import {s};" for s in shadows(idx, t)] + [i for i in tw if demand or not i.endswith(".*;")]
        nots += par if demand else []
        out.append({"patterns": [{"pattern-inside": f"{imp}\n...\n"}, {"pattern-either": body}]
                    + [{"pattern-not-inside": f"{i}\n...\n"} for i in nots]})
    return out


def _typed(idx, types, use):
    """`use` ("m(...)", "f", "f = $V") on a receiver typed as any of `types`"""
    out = []
    for t in types:
        throwable = t == THROWABLE or THROWABLE in idx.ancestors(t)
        for n, g in names(idx, t):
            # the engine refuses `(_T<$A, $B> $X)`, `(_T<?> $X)` and `(_T<?>[] $A)` when a
            # segment of the name starts with `_` (CORBA's `_…_Stub`, `_…_Tie`; slice-5.md)
            under = any(x.startswith("_") for x in n.split("."))
            pats = [f"({n}{gen} $X).{use}" for gen in (GENERICS[:2] if under else GENERICS)]
            pats += [f"({n}[] $A)[$I].{use}"] + ([] if under else [f"({n}<?>[] $A)[$I].{use}"])
            if not g:
                pats += [{"patterns": [{"pattern-inside": f"for ({n}{gen} $X = $E; ...;{upd}) ...\n"},
                                       {"pattern": f"$X.{use}"}]}
                         for gen in GENERICS[:4] for upd in (" ...", "")]
                if throwable:
                    pats.append({"patterns": [{"pattern-inside": f"catch ({n} $X) {{ ... }}\n"},
                                              {"pattern": f"$X.{use}"}]})
            out += _guarded_unshadowed(idx, t, n, g, pats)
    if CLASS in types:
        out.append({"pattern": f"$T.class.{use}"})
    return out


def _var_new(idx, t, use):
    """`var $X = new T(...); ... $X.use` (a constructor-initialised `var`)"""
    out = []
    for n, g in names(idx, t):
        out += _guarded_unshadowed(idx, t, n, g, [{"patterns": [{"pattern-inside": f"var $X = new {n}{gen}(...);\n...\n"},
                                                                 {"pattern": f"$X.{use}"}]} for gen in NEW_GENERICS])
    return out


def producers(idx, t, m):
    """the names of JDK methods returning a receiver of t.m, sorted; None (any
    name) for Object's final methods; [] for Object's others"""
    if t == OBJECT:
        return None if m in OBJECT_FINAL else []
    recv = set(idx.receivers(t, m))
    return sorted({p.rpartition(".")[2] for r in recv for p in idx.returners[r]})


def _chain(idx, t, m):
    prods = producers(idx, t, m)
    if prods == []:
        return []
    rx = ".*" if prods is None else "^(" + "|".join(prods) + ")$"
    return [{"patterns": [{"pattern": f},
                          {"metavariable-regex": {"metavariable": "$P", "regex": rx}}]}
            for f in (f"$X.$P(...).{m}(...)", f"$P(...).{m}(...)")]


def _scopes(idx, types):
    """pattern-inside scopes of a class or anonymous class whose written
    supertype is one of `types`"""
    scopes = []
    for sub in types:
        for n in plain(idx, sub):
            iface = idx.kind(sub) == "interface"
            for gen in SUPER_GENERICS:
                scopes.append(_scope(idx, sub, n, f"class $C {'implements' if iface else 'extends'} {n}{gen} {{ ... }}\n"))
                if iface:
                    scopes.append(_scope(idx, sub, n, f"class $C extends {n}{gen} {{ ... }}\n"))
            for gen in ANON_GENERICS:
                scopes.append(_scope(idx, sub, n, f"new {n}{gen}(...) {{ ... }}\n"))
    return scopes


def _inside(scopes, pats):
    return [{"patterns": [{"pattern-either": scopes}, {"pattern-either": _either(pats)}]}] if scopes else []


def _this(idx, t, m):
    """super.m / $C.this.m always; m and this.m unless the class declares m"""
    free = [f"super.{m}(...)", f"$C.this.{m}(...)"]
    bare = {"patterns": [{"pattern-not-inside": f"class $D {{ ... $R {m}(...) {{ ... }} ... }}\n"},
                         {"pattern-either": [{"pattern": f"{m}(...)"}, {"pattern": f"this.{m}(...)"}]}]}
    if t == OBJECT:
        return _either(free) + [bare] if m in OBJECT_FINAL else []
    return _inside(_scopes(idx, idx.receivers(t, m)), free + [bare])


def _inherited_field(idx, t, f, ops):
    pats = []
    for op in ops:
        pats += [f"this.{f}{op}", f"super.{f}{op}",
                 {"patterns": [{"pattern": f"{f}{op}"},
                               {"pattern-not-inside": f"$R $M(..., $T {f}, ...) {{ ... }}\n"},
                               {"pattern-not-inside": f"$T {f} = $V;\n...\n"}]}]
    return _inside(_scopes(idx, idx.receivers(t, f)), pats)


def holders(idx, t, m):
    """JDK fields (and merged field+method rows) whose type= is a receiver of t.m, sorted"""
    return sorted({h for r in idx.receivers(t, m) for h in idx.holders[r]})


def _holder(idx, t, m):
    out = []
    for fid in holders(idx, t, m):
        d, _, fn = fid.rpartition(".")
        if _static(idx, fid):
            out += [p for n in plain(idx, d) for p in _unshadowed(idx, d, n, [f"{n}.{fn}.{m}(...)"])]
        if _instance(idx, fid):
            out += _inside(_scopes(idx, idx.subtypes(d)), [f"{x}{fn}.{m}(...)" for x in ("", "this.", "super.")])
    return out


def _reference(idx, t, m):
    """`T::m`: no `::` pattern matches (§9b), so the reference's text in each name
    of T, a simple name under its import guard"""
    out = []
    for n, g in names(idx, t):
        rx = "^" + n.replace(".", "\\.") + "::" + m + "$"
        out += _guarded_unshadowed(idx, t, n, g, [{"patterns": [{"pattern": "$R"},
                                                                 {"metavariable-regex": {"metavariable": "$R", "regex": rx}}]}])
    return out


def _static(idx, sid):
    return bool(idx.flags[sid] & {"static", "static-mixed"})


def _instance(idx, sid):
    return "static" not in idx.flags[sid]


def _is_method(idx, sid):
    return idx.kind(sid) == "method"


def _is_field(idx, sid):
    """a field, an enum constant, or a merged field+method row (C68: its type=)"""
    return idx.kind(sid) in ("field", "enum-constant") or "type" in idx.values[sid] and _is_method(idx, sid)


def shapes(sym, labels, idx, via=VIA):
    """Opengrep pattern-either branches for one surface id under one label."""
    for v in via:
        if v not in VIA_ENUM:
            raise ValueError(f"{sym.id}: via {v} not valid for java")
    k, sid = sym.kind, sym.id
    if k == "annotation":
        return [p for n in plain(idx, sid) for p in _unshadowed(idx, sid, n, [f"@{n}(...)"])]
    if k in CTOR_FORMS:                     # C32's constructor forms the kind can have
        ns, forms, out = plain(idx, sid), CTOR_FORMS[k], []
        if "new" in forms:
            out += [p for n in ns for p in _unshadowed(idx, sid, n, [f"new {n}{gen}(...)" for gen in NEW_GENERICS])]
        if "anonymous" in forms:
            out += [p for n in ns for p in _unshadowed(idx, sid, n, [f"new {n}{gen}(...) {{ ... }}" for gen in ANON_GENERICS])]
        if "super" in forms:
            scopes = [_scope(idx, sid, n, f"class $C extends {n}{gen} {{ ... }}\n") for n in ns for gen in SUPER_GENERICS]
            out.append({"patterns": [{"pattern-either": scopes}, {"pattern-inside": "$C(...) { ... }\n"},
                                     {"pattern": "super(...);"}]})
        if "ref" in forms:
            out += _reference(idx, sid, "new")
        return out
    if k not in MEMBER_KINDS:
        raise ValueError(f"{sid}: kind {k}")
    t, m = sid.rpartition(".")[0], sym.member
    out = []
    if _is_method(idx, sid):                # C66: static-mixed gets both parts
        call = f"{m}(...)"
        if _static(idx, sid):
            out += [p for n in plain(idx, t) for p in _unshadowed(idx, t, n, [f"{n}.{call}"])]
        if _instance(idx, sid) and t == OBJECT and m in OBJECT_FINAL:
            # never overridden: `$X.m` is every receiver, so no typed, holder or
            # `var` forms; the bare call anywhere; any producer chained
            out += [{"pattern": f"$X.{call}"}] + _this(idx, t, m) + _chain(idx, t, m)
        elif _instance(idx, sid):
            if "typed" in via:
                out += _typed(idx, idx.receivers(t, m), call)
                out += _this(idx, t, m)
            if "ctor" in via:
                out += _chain(idx, t, m)
                out += _var_new(idx, t, call)
            if "var" in via:
                out += _holder(idx, t, m)
        out += _reference(idx, t, m)
    if _is_field(idx, sid):                 # C68: a merged row also gets the field forms
        write = labels["role"] in WRITE_ROLES and k != "enum-constant"      # a constant is never assigned
        ops = ("",) + (WRITE_OPS if write else ())
        if _static(idx, sid):
            out += [p for n in plain(idx, t) for p in _unshadowed(idx, t, n, [f"{n}.{m}{op}" for op in ops])]
            if k == "enum-constant":
                out += _case_labels(idx, t, m)
        if _instance(idx, sid) and "typed" in via:
            for op in ops:
                out += _typed(idx, idx.receivers(t, m), f"{m}{op}")
        if k != "enum-constant" and "typed" in via:
            out += _inherited_field(idx, t, m, ops)
    return out


def _case_labels(idx, t, c):
    """an enum constant as a bare switch label: the selector typed as the enum,
    or a producer of it (chain-call), with the focus on the label"""
    sels = [(n, f"switch (({n} $X)) {{ case $L: ... }}\n") for n, g in names(idx, t) if not g]
    prods = producers(idx, t, c) or []
    out = []
    for n, sel in sels:
        out.append({"patterns": [{"pattern": sel}, {"metavariable-regex": {"metavariable": "$L", "regex": f"^{c}$"}},
                                 {"focus-metavariable": "$L"}] + _not_shadowed(idx, t, n)})
    if prods:
        out.append({"patterns": [{"pattern": "switch ($E.$P(...)) { case $L: ... }\n"},
                                 {"metavariable-regex": {"metavariable": "$L", "regex": f"^{c}$"}},
                                 {"metavariable-regex": {"metavariable": "$P", "regex": "^(" + "|".join(prods) + ")$"}},
                                 {"focus-metavariable": "$L"}]})
    return out


def matching(sym, labels, idx, via=VIA):
    """The rule's matching body: one pattern-either per (entry, label)."""
    return {"pattern-either": shapes(sym, labels, idx, via)}


# ── fixture synthesis ────────────────────────────────────────────────────────
# A fixture body is a list of (line, hits, decoy), rendered as one method of the
# fixture class; a declaration (decls) is such a list rendered at the top level,
# each line carrying its own indentation. `hits` is the set of api ids the line
# should be matched by; render turns it into `// ruleid:` for every rule of the
# role file under test. Decoy lines get `// ok:` for the entry itself.

def _in_java_lang(t):
    """a type of package java.lang (not java.lang.reflect …): JDK package
    segments are lower case, type names upper case"""
    return t.startswith(JAVA_LANG + ".") and t[len(JAVA_LANG) + 1:][:1].isupper()


def written(t):
    """how a fixture writes type t: java.lang types by their simple (nested)
    name, every other type by its own simple name, imported single-type"""
    if _in_java_lang(t):
        return t[len(JAVA_LANG) + 1:]
    return t.rpartition(".")[2]


def _import_of(t):
    """the import a fixture needs to write t: the top-level type for java.lang
    (render writes no import for it), else t itself"""
    if _in_java_lang(t):
        return f"{JAVA_LANG}.{written(t).split('.')[0]}"
    return t


def qualifier(t):
    """the simple name an imported type takes in a fixture file; generate.py
    never puts two imports with one qualifier into one file (java.util.List,
    java.awt.List)"""
    return t.rpartition(".")[2]


def _qual(t):
    return qualifier(_import_of(t))


def _sub(idx, t, m):
    """the subtype receiver a fixture exercises: the first receiver of t.m after t
    whose simple name is not t's (one file cannot import both: java.io.OutputStream
    and org.omg.CORBA.portable.OutputStream)"""
    return next((s for s in idx.receivers(t, m)[1:] if _qual(s) != _qual(t)), None)


def _holder_pick(idx, t, m):
    """the holder field a fixture exercises: static first, its declaring type
    t, the sub, or a type of another simple name"""
    mine = {_import_of(x) for x in (t, _sub(idx, t, m)) if x}
    taken = {qualifier(x) for x in mine}
    hs = [h for h in holders(idx, t, m)
          if _import_of(h.rpartition(".")[0]) in mine or _qual(h.rpartition(".")[0]) not in taken]
    static = [h for h in hs if _static(idx, h)]
    return (static or hs or [None])[0]


def imports_for(sym, idx):
    """every type a fixture for sym may write, whatever its via, as imports"""
    sid = sym.id
    if sym.kind not in MEMBER_KINDS:
        return {_import_of(sid)}
    t, m = sid.rpartition(".")[0], sym.member
    types = {t}
    if _is_method(idx, sid) and _instance(idx, sid):
        sub = _sub(idx, t, m)
        h = _holder_pick(idx, t, m)
        types |= {x for x in (sub, h and h.rpartition(".")[0]) if x}
    return {_import_of(x) for x in types}


def _reach(sym, shape, detail, role_apis, idx):
    """the other entries of the role whose rule also matches a positive built by
    `shape` (on a member of sym's name): their receivers, producers or holders
    reach it (C27(3)). role_apis: {api: via}."""
    out, m = set(), sym.member
    for api, e_via in role_apis.items():
        if api == sym.id or api not in idx.surface:
            continue
        e = idx.surface[api]
        if e.kind not in MEMBER_KINDS or e.member != m:
            continue
        t = api.rpartition(".")[0]
        call = _is_method(idx, api) and _instance(idx, api)
        if shape in ("typed", "this") and call and "typed" in e_via and detail in idx.receivers(t, m):
            out.add(api)
        elif shape == "chain" and call and "ctor" in e_via:
            prods = producers(idx, t, m)                 # None: any producer name
            if prods is None or detail in prods:
                out.add(api)
        elif shape == "var-new" and call and "ctor" in e_via and detail == t:
            out.add(api)
        elif shape == "holder" and call and "var" in e_via and detail in holders(idx, t, m):
            out.add(api)
        elif shape in ("field-typed", "inhfield") and _is_field(idx, api) and "typed" in e_via \
                and detail in idx.receivers(t, m):
            out.add(api)
    return out


def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None):
    """Fixture material for one (id, label): (bodies, decls). n makes the
    fixture's own class names unique; file_imports is unused for Java."""
    sid, k = sym.id, sym.kind
    bodies, decls = [], []

    def hit(shape=None, detail=None):
        return {sid} | (_reach(sym, shape, detail, role_apis, idx) if shape else set())

    if k == "annotation":
        w = written(sid)
        decls.append([(f"class Ann{n} {{", None, False), (f"    @{w}", {sid}, False), ("    void a() {}", None, False),
                      (f"    @{w}()", {sid}, False), ("    void b() {}", None, False),
                      (f"    @Decoy{n}", set(), True), ("    void c() {}", None, False), ("}", None, False)])
        decls.append([(f"@interface Decoy{n} {{}}", None, False)])
        return bodies, decls
    if k in CTOR_FORMS:
        w, forms = written(sid), CTOR_FORMS[k]
        if "new" in forms:
            bodies.append([(f"new {w}();", {sid}, False)])
        if "anonymous" in forms:
            bodies.append([(f"new {w}() {{ }};", {sid}, False)])
        if "ref" in forms:
            bodies.append([(f"Object r = {w}::new;", {sid}, False)])
        if "super" in forms:
            decls.append([(f"class Sub{n} extends {w} {{", None, False), (f"    Sub{n}() {{", None, False),
                          ("        super();", {sid}, False), ("    }", None, False), ("}", None, False)])
        bodies.append([(f"Object d = {w}.class;", set(), True)])      # a mention is no site
        return bodies, decls
    if k not in MEMBER_KINDS:
        raise ValueError(f"{sid}: kind {k}")
    t, m = sid.rpartition(".")[0], sym.member
    w = written(t)
    ext = "implements" if idx.kind(t) == "interface" else "extends"
    decoy = []                                   # the decoy class's members
    if _is_method(idx, sid):
        if _static(idx, sid):
            bodies.append([(f"{w}.{m}();", hit(), False)])
            bodies.append([(f"Decoy{n}.{m}();", set(), True)])
            decoy.append(f"static void {m}() {{}}")
        if _instance(idx, sid):
            if "typed" in via:
                bodies.append([(f"{w} x = null;", None, False), (f"x.{m}();", hit("typed", t), False)])
                bodies.append([(f"{w}[] ys = null;", None, False), (f"for ({w} y : ys) {{", None, False),
                               (f"    y.{m}();", hit("typed", t), False), ("}", None, False)])
                sub = _sub(idx, t, m)
                if sub:
                    bodies.append([(f"{written(sub)} s = null;", None, False), (f"s.{m}();", hit("typed", sub), False)])
                if t != OBJECT or m in OBJECT_FINAL:
                    decls.append([(f"class Sub{n} {ext} {w} {{", None, False), (f"    void g{n}() {{", None, False),
                                  (f"        {m}();", hit("this", t), False), ("    }", None, False), ("}", None, False)])
            if "ctor" in via:
                prods = producers(idx, t, m)
                if prods != []:
                    p = "getClass" if prods is None else prods[0]
                    bodies.append([("Object w = null;", None, False), (f"w.{p}().{m}();", hit("chain", p), False)])
                # `new T()` is also a site of T's own entry when the role maps it
                # and T's kind has that form (an interface has only `new T() { }`)
                news = {t} & role_apis.keys() if "new" in CTOR_FORMS.get(idx.kind(t), ()) else set()
                bodies.append([(f"var v = new {w}();", news, False),
                               (f"v.{m}();", hit("var-new", t), False)])
            if "var" in via:
                h = _holder_pick(idx, t, m)
                if h:
                    d, _, fn = h.rpartition(".")
                    # the holder field's own entry reads it on this line: its static
                    # form `D.fn`, or its inherited-field form `fn` in the subclass
                    own = {h} if h in role_apis and (_static(idx, h) or "typed" in role_apis[h]) else set()
                    if _static(idx, h):
                        bodies.append([(f"{written(d)}.{fn}.{m}();", hit("holder", h) | own, False)])
                    else:
                        decls.append([(f"class Holder{n} {'implements' if idx.kind(d) == 'interface' else 'extends'} "
                                       f"{written(d)} {{", None, False), (f"    void h{n}() {{", None, False),
                                      (f"        {fn}.{m}();", hit("holder", h) | own, False), ("    }", None, False),
                                      ("}", None, False)])
            if t != OBJECT or m not in OBJECT_FINAL:    # `$X.m` matches any receiver there
                bodies.append([(f"Decoy{n} d = null;", None, False), (f"d.{m}();", set(), True)])
                decoy.append(f"void {m}() {{}}")
        bodies.append([(f"Object r = {w}::{m};", hit(), False)])
    if _is_field(idx, sid):
        write = labels["role"] in WRITE_ROLES and k != "enum-constant"
        uses = [lambda r: f"Object a = {r}.{m};"] + ([lambda r: f"{r}.{m} = null;"] if write else [])
        if _static(idx, sid):
            for use in uses:
                bodies.append([(use(w), hit(), False)])
                bodies.append([(use(f"Decoy{n}"), set(), True)])
            decoy.append(f"static Object {m};")
            if k == "enum-constant":
                bodies.append([(f"{w} e = null;", None, False), ("switch (e) {", None, False),
                               (f"    case {m}:", hit(), False), ("        break;", None, False),
                               ("    default:", None, False), ("        break;", None, False), ("}", None, False)])
        if _instance(idx, sid) and "typed" in via:
            for use in uses:
                bodies.append([(f"{w} x = null;", None, False), (use("x"), hit("field-typed", t), False)])
                bodies.append([(f"Decoy{n} d = null;", None, False), (use("d"), set(), True)])
            decoy.append(f"Object {m};")
        if k != "enum-constant" and "typed" in via:
            inh = [f"Object a = {m};"] + ([f"{m} = null;"] if write else [])
            decls.append([(f"class Fsub{n} {ext} {w} {{", None, False), (f"    void g{n}() {{", None, False)]
                         + [("        " + line, hit("inhfield", t), False) for line in inh]
                         + [("    }", None, False), ("}", None, False)])
    if decoy:
        decls.append([(f"class Decoy{n} {{", None, False)] + [("    " + d, None, False) for d in sorted(set(decoy))]
                     + [("}", None, False)])
    return bodies, decls


def by_name(items):
    """The role's entries whose rule matches a call by its NAME alone: Object's
    final methods (`$X.m(...)`, a bare `m(...)`, any producer chain), as
    (api, member). items: [(rule_id, sym, labels, via)]."""
    return [(sym.id, sym.member) for _, sym, _, _ in items
            if sym.id.rpartition(".")[0] == OBJECT and sym.member in OBJECT_FINAL and sym.kind == "method"]


def name_hits(by, need, file_imports, body, line, idx, write):
    """Apis in `by` whose name-only forms match this fixture line: any call of
    the member's name. Other cross-entry hits come from synth's reach."""
    return {api for api, m in by if re.search(rf"(?<![\w$]){re.escape(m)}\s*\(", line)}


def render(imports, items, rid_by_api):
    """Java source for one fixture file. items: [(rule_id, bodies, decls)];
    rid_by_api: api -> rule ids in this role file."""
    out = ["// GENERATED by build/generate.py — do not edit", "package fixture;", ""]
    out += [f"import {t};" for t in sorted(imports) if not _in_java_lang(t)]

    def ann(hits):
        ids = sorted({r for a in hits for r in rid_by_api.get(a, [])})
        return f"// ruleid: {', '.join(ids)}" if ids else None

    def emit(lines, pad):
        for line, hits, is_decoy in lines:
            ind = pad + line[:len(line) - len(line.lstrip())]
            a = hits and ann(hits)
            if a:
                out.append(ind + a)
            if is_decoy:
                out.append(f"{ind}// ok: {rid}")
            out.append(pad + line)

    out += ["", "class Fx {"]
    fn = 0
    for rid, bodies, _ in items:
        for body in bodies:
            fn += 1
            out.append(f"    void _f{fn}() {{")
            emit(body, "        ")
            out += ["    }", ""]
    out[-1:] = ["}"] if out[-1] == "" else out[-1:] + ["}"]
    for rid, _, decls in items:
        for decl in decls:
            out.append("")
            emit(decl, "")
    return "\n".join(out)
