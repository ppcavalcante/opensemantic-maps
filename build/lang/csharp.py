"""
C# pattern construction (csharp-map 03 `build/lang/csharp.py`): one surface item -> Opengrep
matching shapes, plus the synthesized fixture lines that exercise them.

The forms are C28's, as amended by C48, C49, C51-C53, C55, C56, C71, C89, C91, C94, C103, C104
and C116 (4), each measured on the pinned engine (evidence/probe-1.md, probe-2.md, probe-3.md,
red-team-1.md). One table, TABLE, holds a (form name, writer) pair per form; `matching` writes a
rule from it and `entry_forms` names the forms of a map entry from it, so the two cannot drift
(C121). A writer returns the form's pattern-either branches for one (item, label), or none.

Surface text reaches rule text only as `re.escape`d regex text or as a dotted name matching the
schema's api grammar, each segment an identifier that is not a C# keyword (C44; `_ident`,
`_type_parts`, `_rx`, `_name_rx`); anything else raises ValueError before any rule is written.
"""
import re

from common import labels_of, rule_id_part  # noqa: F401 (rule_id_part: C27, C69, generate.rule_id's encoder)

EXT = "cs"                         # fixture file extension
BASE_SURFACE = None                # the C# surface is the only one

VIA = ("typed", "var", "ctor")     # the default (C69); C# has no `import` form
VIA_ENUM = VIA
WRITE_ROLES = ("config", "sink")
MEMBER_KINDS = ("method", "property", "field", "event")
TYPE_KINDS = ("class", "struct", "interface", "enum", "delegate", "attribute")

# C35's cost fallback, set and recorded by the cost slice: the recovery forms on or off, the
# static spellings as separate branches or as one regex, and the nested member initializers
# (`new Q { q = { m = $V } }`, slice 2 review round 2 item 4) on or off
FORMS = {"recovery": True, "qualified": "branches", "nested-initializer": True}

SEGMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# the schema's csharp api grammar (schema/map.schema.json): dotted identifiers, an optional arity
API = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*(?:`[1-9][0-9]*)?)+")
# C#'s reserved keywords: a segment spelled so cannot be written without `@`
KEYWORDS = frozenset("""abstract as base bool break byte case catch char checked class const continue decimal
default delegate do double else enum event explicit extern false finally fixed float for foreach goto if implicit
in int interface internal is lock long namespace new null object operator out override params private protected
public readonly ref return sbyte sealed short sizeof stackalloc static string struct switch this throw true try
typeof uint ulong unchecked unsafe ushort using virtual void volatile while""".split())
# the keyword each built-in type is mostly written as (C# language specification, Types)
ALIASES = {"System.Boolean": "bool", "System.Byte": "byte", "System.SByte": "sbyte", "System.Char": "char",
           "System.Decimal": "decimal", "System.Double": "double", "System.Single": "float",
           "System.Int16": "short", "System.UInt16": "ushort", "System.Int32": "int", "System.UInt32": "uint",
           "System.Int64": "long", "System.UInt64": "ulong", "System.Object": "object", "System.String": "string"}

def _fields(detail):
    """'bases=a,b;static;protected' -> {'bases': ['a', 'b'], 'static': True, 'protected': True}; '-' -> {}"""
    if detail in ("", "-"):
        return {}
    out = {}
    for part in detail.split(";"):
        k, eq, v = part.partition("=")
        out[k] = v.split(",") if eq else True
    return out


def _memo(idx, key, make):
    """`make()` once per Index and key: synth and name_hits ask the same questions of every
    entry of a role for every line"""
    cache = idx.__dict__.setdefault("_memo", {})
    if key not in cache:
        cache[key] = make()
    return cache[key]


class Index:
    """the surface, per id its kind and detail fields (`bases=`, `returns=`, `type=`, `static`,
    `static-mixed`, `extension`, `protected`, `added=`, `removed=`)"""

    def __init__(self, surface):
        self.surface = surface
        self.detail = {sid: _fields(s.detail) for sid, s in surface.items()}
        self.bases = {sid: d["bases"] for sid, d in self.detail.items() if isinstance(d.get("bases"), list)}
        # (type id, member name) -> member id
        self.members = {(self.owner(sid), s.member): sid for sid, s in surface.items() if s.kind in MEMBER_KINDS}
        self.owned = {}                       # type id -> [(member name, member id)]
        for (o, name), sid in sorted(self.members.items()):
            self.owned.setdefault(o, []).append((name, sid))
        self.children = {}                    # type id -> the ids whose bases= list it
        for sid, bases in self.bases.items():
            for b in bases:
                self.children.setdefault(b, []).append(sid)
        self.producers = {}                   # type id -> the method ids whose returns= holds it
        for sid, d in self.detail.items():
            if surface[sid].kind == "method" and isinstance(d.get("returns"), list):
                for r in d["returns"]:
                    self.producers.setdefault(r, []).append(sid)

    def owner(self, sid):
        """a member's type id"""
        return sid.rsplit(".", 1)[0]

    def parents(self, sid, mapped):
        """the nearest `bases=` ancestors' members of `sid`'s name that are in `mapped`, breadth
        first, all of the nearest level that has one, sorted; [] when none (C26; as php-map C55
        (2), with ties kept: slice 2 review item 12)"""
        member = self.surface[sid].member
        level, seen = list(self.bases.get(self.owner(sid), ())), set()
        while level:
            hits = sorted({m for b in level if (m := self.members.get((b, member))) in mapped})
            if hits:
                return hits
            seen |= set(level)
            level = [b2 for b in level for b2 in self.bases.get(b, ()) if b2 not in seen]
        return []

    def subtypes(self, tid, member=None):
        """`tid` and its `bases=` descendants, `tid` first, then the rest sorted. With `member`,
        the walk stops at a descendant whose surface has its own row for that member (an
        override has its own id, as php-map C44), and so at that descendant's descendants"""
        out, seen, todo = [], {tid}, list(self.children.get(tid, ()))
        while todo:
            c = todo.pop()
            if c in seen:
                continue
            seen.add(c)
            if member is not None and (c, member) in self.members:
                continue
            out.append(c)
            todo.extend(self.children.get(c, ()))
        return [tid] + sorted(out)

    def ancestors(self, tid):
        """`tid` and its `bases=` closure, `tid` first, then the rest sorted"""
        out, todo = set(), list(self.bases.get(tid, ()))
        while todo:
            b = todo.pop()
            if b not in out and b != tid:
                out.add(b)
                todo.extend(self.bases.get(b, ()))
        return [tid] + sorted(out)

    @staticmethod
    def arity(tid):
        """the metadata arity of a type id's last segment: ``List`1`` -> 1, `File` -> 0"""
        last = tid.rsplit(".", 1)[-1]
        return int(last.split("`", 1)[1]) if "`" in last else 0

    def is_static(self, sid):
        d = self.detail.get(sid, {})
        return bool(d.get("static") or d.get("static-mixed"))

    def is_instance(self, sid):
        """a member with an instance spelling: not `static`, or `static-mixed`"""
        d = self.detail.get(sid, {})
        return not d.get("static") or bool(d.get("static-mixed"))

    def is_indexer(self, sid):
        """an indexer: a property with the metadata name `Item` (C53). The surface marks none
        otherwise, so an `IndexerName`-renamed indexer (`String.Chars`) is a plain property"""
        return self.surface[sid].kind == "property" and self.surface[sid].member == "Item"


def _labels(entry):
    return {(lab["role"], lab["facet"]) for lab in labels_of(entry)}


def _shown(pairs):
    return ", ".join(f"{r}/{f}" for r, f in sorted(pairs))


def check_entries(doc, surface):
    """validate.py's language hook (C26, C102). (1) A mapped `interface` or `enum` entry is
    refused: neither kind is mapped (C102). (2) Every `bases=` target is a surface id and no
    `bases=` chain is a cycle. (3) A mapped member needs `differs:` when the member of the same
    name of any of its nearest mapped `bases=` ancestors (all of one breadth-first level) has
    other labels (as php-map C55 (2)). One error
    string per refusal; validate exits 1. Ids not in the surface were reported by validate
    already and are skipped."""
    idx = Index(surface)
    errs = []
    by_api = {e["api"]: e for e in doc["entries"]}
    for i, ent in enumerate(doc["entries"]):
        api = ent["api"]
        if api not in surface:
            continue
        kind = surface[api].kind
        if kind in ("interface", "enum"):
            errs.append(f"entries[{i}] {api}: a mapped {kind} entry: neither kind is mapped; exclude it with a "
                        "reason and classify its members (C102)")
            continue
        if kind not in MEMBER_KINDS or "differs" in ent:
            continue
        other = [p for p in idx.parents(api, by_api) if _labels(by_api[p]) != _labels(ent)]
        if other:
            shown = " and ".join(f"{p} ({_shown(_labels(by_api[p]))})" for p in other)
            errs.append(f"entries[{i}] {api}: inherits {shown} with other labels ({_shown(_labels(ent))}); carry "
                        "the ancestor's labels or give a `differs:` reason (C26)")
    for sid, bases in sorted(idx.bases.items()):
        for b in bases:
            if b not in surface:
                errs.append(f"{sid}: bases={b} is not a surface id (C26)")
        seen, todo = set(), list(bases)
        while todo:
            b = todo.pop()
            if b == sid:
                errs.append(f"{sid}: its bases= chain is a cycle (C26)")
                break
            if b not in seen:
                seen.add(b)
                todo.extend(idx.bases.get(b, ()))
    return errs


def qualifier(pkg):
    """a fixture file can hold any item: C# code names no module the engine checks"""
    return pkg


def imports_for(sym, idx):
    """no form needs a `using`: the short spellings match without one (probe-1 §1 b_nousing)"""
    return set()


# ── surface text -> rule text (C44: `surface-text-escaped`) ──────────────────
# Surface text reaches rule text only through `_ident` (an identifier that is not a keyword),
# `_type_parts`/`spellings`/`_type_texts` (a dotted type id of the schema's api grammar, each
# segment checked by `_ident`) and `_rx`/`_name_rx`/`_type_rx` (`re.escape`d regex text, after
# the grammar check). Every writer below builds its pattern text from those.

def _ident(seg, where):
    """`seg` if it is a plain C# identifier, else ValueError naming `where` (C44)"""
    if not SEGMENT.fullmatch(seg) or seg in KEYWORDS:
        raise ValueError(f"{where}: segment {seg!r} is not a plain C# identifier: no rule text (C44)")
    return seg


def _type_parts(idx, tid):
    """(namespace, [(segment, arity)]) of a surface type id; ValueError for a token outside the
    schema's api grammar, or one that is not a type of the surface (C44)"""
    if not isinstance(tid, str) or not API.fullmatch(tid):
        raise ValueError(f"{tid!r}: a type token outside the api grammar: no rule text (C44)")
    s = idx.surface.get(tid)
    if s is None or s.kind not in TYPE_KINDS:
        raise ValueError(f"{tid}: not a type of the surface: no rule text (C44)")
    for seg in s.pkg.split("."):
        _ident(seg, tid)
    segs = []
    for seg in s.name.split("."):
        base, _, n = seg.partition("`")
        segs.append((_ident(base, tid), int(n or 0)))
    return s.pkg, segs


def _metavars(prefix):
    return lambda i: f"${prefix}{i + 1}"


def spellings(idx, tid, arg=_metavars("G")):
    """a type's (short, qualified) spellings, each generic segment written with its arity's
    type arguments, `arg(i)` for the i-th of the whole id (default the metavariables $G1, $G2,
    ...): ``System.Collections.Generic.Dictionary`2`` -> (`Dictionary<$G1, $G2>`,
    `System.Collections.Generic.Dictionary<$G1, $G2>`)"""
    ns, segs = _type_parts(idx, tid)
    parts, i = [], 0
    for base, n in segs:
        parts.append(f"{base}<{', '.join(arg(i + k) for k in range(n))}>" if n else base)
        i += n
    short = ".".join(parts)
    return short, f"{ns}.{short}"


def _type_texts(idx, tid, arg=_metavars("G")):
    """the spellings a receiver of type `tid` is declared with: the keyword alias (`string`),
    the short and the qualified spelling"""
    short, qual = spellings(idx, tid, arg)
    return ([ALIASES[tid]] if tid in ALIASES else []) + [short, qual]


def _rx(names):
    """an anchored alternation of `names`, each `re.escape`d"""
    return "^(?:" + "|".join(re.escape(n) for n in names) + ")$"


RX_CHARS = 4000      # an alternation longer than this is split: the engine refuses a regex of 34,274 chars (slice 2)


def _rx_chunks(names):
    """`_rx` over consecutive runs of `names`, each regex at most about RX_CHARS long"""
    out, run, size = [], [], 0
    for n in names:
        if run and size + len(re.escape(n)) + 1 > RX_CHARS:
            out.append(_rx(run))
            run, size = [], 0
        run.append(n)
        size += len(re.escape(n)) + 1
    return out + ([_rx(run)] if run else [])


def _name_rx(tid, attribute=False):
    """the regex of a type's written names for a metavariable: optional `global::`, optional
    namespace, the short name, for an attribute with or without its `Attribute` suffix, and a
    generic one with its type-argument list (probe-1 §5, §4)"""
    _check_api(tid)
    ns, _, name = tid.rpartition(".")
    base, _, n = name.partition("`")
    short = base[:-len("Attribute")] if attribute and base.endswith("Attribute") and base != "Attribute" else base
    return ("^(?:global::)?(?:" + re.escape(ns + ".") + ")?" + re.escape(short)
            + ("(?:Attribute)?" if short != base else "") + ("<.*>" if n else "") + "$")


def _check_api(tid):
    if not API.fullmatch(tid):
        raise ValueError(f"{tid!r}: a type token outside the api grammar: no rule text (C44)")


def _either(pats):
    return [{"pattern": p} for p in pats]


# ── form 1: static members ───────────────────────────────────────────────────

GENERIC_ARGS = ("", "<$MA1>", "<$MA1, $MA2>")      # a generic method's type-argument counts (probe-1 §8)


def _tails(sym):
    """what follows a member's name: a call, with 0, 1 or 2 explicit type arguments, or nothing"""
    return [f"{g}(...)" for g in GENERIC_ARGS] if sym.kind == "method" else [""]


def _type_rx(idx, tid):
    """a metavariable regex over a type's written names: its keyword, short or qualified name,
    optionally `global::`, each generic segment with any type arguments"""
    ns, segs = _type_parts(idx, tid)
    name = r"\.".join(re.escape(b) + ("<.*>" if n else "") for b, n in segs)
    return ("^(?:" + (re.escape(ALIASES[tid]) + "|" if tid in ALIASES else "")
            + "(?:global::)?(?:" + re.escape(ns + ".") + ")?" + name + ")$")


def _w_static(sym, lab, idx, via):
    """C28 (1), probe-1 §1: the short, qualified and `global::` spellings, and for a method one
    form per type-argument count. A property, field or event of a generic type is one `$T`
    regex over them, since the engine matches its qualified and `global::` spellings in no
    other way (slice 2); under FORMS["qualified"] == "regex" every member is (which loses
    `using static`). An operator or conversion is written by its metadata name, which no C#
    source spells (C91: no point)"""
    if sym.kind not in MEMBER_KINDS or not idx.is_static(sym.id):
        return []
    m, owner = _ident(sym.member, sym.id), idx.owner(sym.id)
    if FORMS["qualified"] == "regex" or (sym.kind != "method" and "`" in owner):
        return [{"patterns": [{"pattern": f"$T.{m}{t}"}, _mvr("$T", _type_rx(idx, owner))]} for t in _tails(sym)]
    texts = _type_texts(idx, owner)
    return _either(f"{sp}.{m}{t}" for sp in texts + [f"global::{texts[-1]}"] for t in _tails(sym))


# ── forms 2 and 3 (indexers): typed receivers and their recovery ─────────────

def _uses(sym, recv):
    """a member's uses on a receiver text, each with its `?.` branch (C51, C71), an event's
    subscription"""
    m = _ident(sym.member, sym.id)
    if sym.kind == "event":
        return [f"{recv}.{m} += $H"]            # a subscription (probe-3 §2); `?.` cannot be assigned
    if sym.kind == "method":            # one tail per type-argument count (probe-1 §8; slice 2 review item 3)
        return [f"{recv}{d}{m}{g}(...)" for d in (".", "?.") for g in GENERIC_ARGS]
    return [f"{recv}.{m}", f"{recv}?.{m}"]


def _index_uses(sym, recv):
    """an indexer's uses (C91, probe-3 §1): the read, which also hits a write's target"""
    return [f"{recv}[$I]", f"{recv}?[$I]"]


def _receivers(sym, idx, via, uses, types):
    """the branches for an instance member's uses on receivers of `types`: typed (`(T $X)`,
    `(T? $X)` per spelling, C28 (2), C51, C71), `new T(...)` (`via: ctor`, written only when
    `typed`, which also matches it, is off: probe-1 §2 a:25) and the recovery forms (`via: var`,
    FORMS["recovery"])"""
    out = []
    if "typed" in via:
        for t in types:
            for sp in _type_texts(idx, t):
                out += _either(u for recv in (f"({sp} $X)", f"({sp}? $X)") for u in uses(sym, recv))
    if "ctor" in via and "typed" not in via:
        for t in types:
            if idx.surface[t].kind in ("class", "struct"):
                out += _either(uses(sym, f"new {sp}(...)")[0] for sp in _type_texts(idx, t)[-2:])
    if "var" in via and FORMS["recovery"]:
        out += _recovery(sym, idx, uses, types)
    return out


def _recovery(sym, idx, uses, types):
    """probe-1 §2's recovery forms: `var $S = <producer>(...)` from a `returns=` producer of a
    receiver type, matched by the producer's name on any receiver (`$O.$F`, a type's name or an
    expression; one regex of the names, as Java's chained producers, java-map C27 (2)), and the
    `foreach (var $E in ...)` element of a `List<T>`, `IEnumerable<T>` or `T[]` (slice 2,
    tests/csharp/forms/s14-sink.cs). A producer called with type arguments is not matched: a
    method-name metavariable does not match a generic call (probe-1 §8)"""
    names = sorted({_ident(idx.surface[p].member, p) for t in types for p in idx.producers.get(t, ())})
    out = []
    for rx in _rx_chunks(names):
        out.append({"patterns": [{"pattern-inside": "var $S = $O.$F(...);\n...\n"}, _mvr("$F", rx),
                                 {"pattern-either": _either(uses(sym, "$S"))}]})
    each = [{"pattern-inside": f"foreach (var $E in ({c} $L)) {{ ... }}\n"}
            for t in types for sp in _type_texts(idx, t, _metavars("G"))
            for c in (f"List<{sp}>", f"IEnumerable<{sp}>", f"{sp}[]")]
    if each:
        out.append({"patterns": [{"pattern-either": each}, {"pattern-either": _either(uses(sym, "$E"))}]})
    return out


def _w_instance(sym, lab, idx, via):
    """C28 (2): an instance member (or a static-mixed one) on its owner and each `bases=`
    subtype that has no row of its own for the member (C51); an indexer is form `indexer`'s"""
    if sym.kind not in MEMBER_KINDS or not idx.is_instance(sym.id) or idx.is_indexer(sym.id):
        return []
    return _receivers(sym, idx, via, _uses, idx.subtypes(idx.owner(sym.id), sym.member))


def _w_indexer(sym, lab, idx, via):
    """C91, probe-3 §1: an indexer (a property with the metadata name `Item`) read or written
    through `[...]` on a typed or recovered receiver"""
    if not idx.is_indexer(sym.id):
        return []
    return _receivers(sym, idx, via, _index_uses, idx.subtypes(idx.owner(sym.id), sym.member))


CONSTRUCTED = ("class", "struct", "attribute", "delegate")


def _w_construction(sym, lab, idx, via):
    """C28 (3), C53, C91 (probe-1 §3, probe-3 §2): a type's construction under its own id,
    `new T(...)`, `new T { ... }` and `new T(...) { ... }` in each spelling (neither of the first
    two matches `new T(x) { P = y }`, csharp-map slice 2) and the target-typed declaration
    `T $V = new(...) { ... };` (which also matches no initializer); a property, field or
    indexer labelled in WRITE_ROLES, its object- or index-initializer assignment, at the `new`
    expression's first line, on its owner and each subtype that inherits it. A target-typed `new()` passed as an argument has no type to match
    (probe-1 §3 b.cs:8). A binding attribute labelled source takes form 6 only (C104)"""
    if sym.kind in CONSTRUCTED and not _binding_source(sym, lab):
        return _either(p for sp in _type_texts(idx, sym.id)
                       for p in (f"new {sp}(...)", f"new {sp} {{ ... }}", f"new {sp}(...) {{ ... }}",
                                 f"{sp} $V = new(...) {{ ... }};"))
    if not (idx.is_indexer(sym.id) or (sym.kind in ("property", "field") and idx.is_instance(sym.id))):
        return []
    if lab["role"] not in WRITE_ROLES:
        # an initializer member is a write: a member labelled outside WRITE_ROLES is read, not
        # written (C49 (d), NOT_TARGET); the reads on its right-hand side keep their points
        # (slice 2 review round 3 cause C)
        return []
    return _either(p for t, init in _init_sites(sym, idx, "$I", "$V") for sp in _type_texts(idx, t)
                   for p in (f"new {sp} {{ ..., {init}, ... }}", f"new {sp}(...) {{ ..., {init}, ... }}",
                             f"{sp} $W = new(...) {{ ..., {init}, ... }};"))


def _init_sites(sym, idx, key, value):
    """[(a class or struct id, the initializer member that sets sym in it)] for a property, field
    or indexer: an index initializer, `[key] = value`, sets the indexer (C91; review round 2 item
    11), a member initializer, `m = value`, the property or field; nested one level deep,
    `q = { ..., m = value, ... }` sets the object the made type's member q already holds, so q's
    type must hold m (probe q24; slice 2 review item 11, round 3 cause D). The form and synth's
    construction line both read it"""
    m = f"[{key}]" if idx.is_indexer(sym.id) else _ident(sym.member, sym.id)
    holders = idx.subtypes(idx.owner(sym.id), sym.member)
    by_type = _holders_by_type(idx) if FORMS["nested-initializer"] else {}
    nested = [(q, f"{_ident(idx.surface[pid].member, pid)} = {{ ..., {m} = {value}, ... }}")
              for t in holders for pid in by_type.get(t, ())
              for q in idx.subtypes(idx.owner(pid), idx.surface[pid].member)]
    return [(t, init) for t, init in [(t, f"{m} = {value}") for t in holders] + nested
            if idx.surface[t].kind in ("class", "struct")]


def _holders_by_type(idx):
    """{type id: [the instance property and field ids whose one `type=` is it]}, without the
    holders that cannot take a nested initializer: an indexer (`q = { ... }` names no indexer)
    and a property of a struct type (CS1918: its members cannot be assigned through an object
    initializer; a struct-typed field can). Review round 2 items 4 and 13"""
    def make():
        out = {}
        for tid in idx.owned:
            for name, t in _typed_properties(idx, tid):
                pid = idx.members[(tid, name)]
                if idx.is_indexer(pid) or (idx.surface[pid].kind == "property" and idx.surface[t].kind == "struct"):
                    continue
                out.setdefault(t, []).append(pid)
        return {t: sorted(ps) for t, ps in out.items()}
    return _memo(idx, "holders-by-type", make)


# ── forms 4-6: ASP.NET Core's handler classes, attributes and bound data ─────
# The ids below are the framework types C25, C52, C89 and C104 name; each reaches rule text
# only through `_name_rx` (re.escape).

MVC, HTTP, COMP = "Microsoft.AspNetCore.Mvc", "Microsoft.AspNetCore.Http", "Microsoft.AspNetCore.Components"
# C89: a handler's id is its kind's base type; the kind decides which methods are handlers (C25)
HANDLER_BASES = {f"{MVC}.ControllerBase": "controller", f"{MVC}.Controller": "controller",
                 f"{MVC}.RazorPages.PageModel": "page", "Microsoft.AspNetCore.SignalR.Hub": "hub",
                 "Microsoft.AspNetCore.SignalR.Hub`1": "hub", f"{COMP}.ComponentBase": "component"}
# C28 (4), C52: the classes whose members a subclass uses with no receiver; RazorPage only
# inside a view's shadow class
INHERITING = tuple(HANDLER_BASES) + (f"{MVC}.Razor.RazorPage", f"{MVC}.Razor.RazorPage`1")
# C52: the shadow class declares MVC's `Html` injection; C28 (4) writes its bare `Html.` form
SHADOW_MEMBERS = (("Html", f"{MVC}.Rendering.IHtmlHelper`1"),)
# C25: the `Map*` methods whose inline lambda is a handler (C89: under the method's id)
MAP_METHODS = ("Map", "MapGet", "MapPost", "MapPut", "MapDelete", "MapPatch", "MapMethods", "MapFallback")
# C104: the binding attributes labelled source take form 6 only, by kind
BOUND_PARAMETER = tuple(f"{MVC}.From{k}Attribute" for k in ("Query", "Route", "Form", "Body", "Header"))
BOUND_PROPERTY = (f"{MVC}.BindPropertyAttribute", f"{COMP}.SupplyParameterFromQueryAttribute",
                  f"{COMP}.SupplyParameterFromFormAttribute")
COMPONENT_PARAMETER = (f"{COMP}.ParameterAttribute",)
# C49 (e), C94 (1): never request-bound
SERVICE_ATTRIBUTES = (f"{MVC}.FromServicesAttribute",
                      "Microsoft.Extensions.DependencyInjection.FromKeyedServicesAttribute")
UNBOUND_TYPES = ("System.Threading.CancellationToken", f"{HTTP}.HttpResponse")
ROUTE_ATTRIBUTE = f"{COMP}.RouteAttribute"
NON_ACTION = f"{MVC}.NonActionAttribute"
NON_HANDLER = f"{MVC}.RazorPages.NonHandlerAttribute"
HUB_NOT_METHODS = ("OnConnectedAsync", "OnDisconnectedAsync", "Dispose")


def _alt(rxs):
    """one anchored regex matching any of the anchored regexes `rxs`"""
    return "^(?:" + "|".join(r[1:-1] for r in rxs) + ")$"


def _not(rxs):
    """an anchored regex matching anything none of the anchored regexes `rxs` matches; `rxs`
    must not be empty (`^(?!)` would match nothing: slice 2 review item 5)"""
    if not rxs:
        raise ValueError("_not: no regex to exclude")
    return "^(?!" + "|".join(f"(?:{r[1:-1]})$" for r in rxs) + ")"


def _mvr(var, regex):
    return {"metavariable-regex": {"metavariable": var, "regex": regex}}


def _base_rx(tids):
    return _alt([_name_rx(t) for t in tids])


def _attr_spellings(tid):
    """an attribute's written names: short, qualified and `global::`-qualified, with and without
    `Attribute` (`_name_rx` accepts the same; review round 2 item 9)"""
    _check_api(tid)
    ns, _, name = tid.rpartition(".")
    short = name[:-len("Attribute")] if name.endswith("Attribute") and name != "Attribute" else name
    return [s for n in dict.fromkeys((short, name)) for s in (_ident(n, tid), f"{ns}.{n}", f"global::{ns}.{n}")]


def _not_attributed(tid, shape):
    """`pattern-not`s removing `shape` (a method text) when it carries the attribute `tid`"""
    return [{"pattern-not": f"[{a}]\n{shape}\n"} for a in _attr_spellings(tid)]


def _handler_methods(kind):
    """C25: the conditions a public method of a class of this handler kind meets to be a
    handler (probe-1 §6; red-team-1 t2): a controller's public methods minus `[NonAction]`,
    a PageModel's `On<Verb>...` methods minus `[NonHandler]`, a hub's public methods minus its
    lifetime methods; never a static method"""
    shape = "public $RET $M(...) { ... }"
    out = [{"pattern-not": "public static $RET $M(...) { ... }"}]
    if kind == "controller":
        out += _not_attributed(NON_ACTION, shape)
    elif kind == "page":
        out += [_mvr("$M", r"^On[A-Z][A-Za-z0-9_]*$")] + _not_attributed(NON_HANDLER, shape)
    elif kind == "hub":
        out.append(_mvr("$M", _not([_rx(HUB_NOT_METHODS)])))
    return out


def _kind_bases(kind):
    return [b for b, k in HANDLER_BASES.items() if k == kind]


def _typed_properties(idx, tid):
    """[(name, type)] of a type's own instance properties and fields with one surface `type=`"""
    out = []
    for name, pid in idx.owned.get(tid, ()):
        t = idx.detail[pid].get("type")
        if idx.surface[pid].kind in ("property", "field") and idx.is_instance(pid) \
                and isinstance(t, list) and len(t) == 1 and t[0] in idx.surface:
            out.append((name, t[0]))
    return out


RAZOR_PAGES = (f"{MVC}.Razor.RazorPage", f"{MVC}.Razor.RazorPage`1")


def _inherited_props(idx):
    """{inheriting base: {name: type}}: the properties each base and its ancestors declare, the
    base's own first, and for a view base the shadow's members (C52). Per base, since two bases
    declare one name with two types (Hub.Context, RazorPage.Context; slice 2 review item 2)"""
    def make():
        out = {}
        for b in INHERITING:
            if b not in idx.surface:
                continue
            props = out[b] = {}
            for a in idx.ancestors(b):
                for name, t in _typed_properties(idx, a):
                    props.setdefault(name, t)
            if b in RAZOR_PAGES:
                for name, t in SHADOW_MEMBERS:
                    if t in idx.surface:
                        props.setdefault(name, t)
        return out
    return _memo(idx, ("inherited-props",), make)


def _inherited_texts(sym, idx):
    return _memo(idx, ("inherited", sym.id), lambda: _inherited_texts_of(sym, idx))


def _inherited_texts_of(sym, idx):
    """[(written text, bases)] of form 4 (C28 (4), C52; probe-1 §4): a member of an inheriting
    base, bare and with `this.`, in subclasses of the bases that inherit it; and any member
    reached through a property a base inherits, one or two levels deep (`Request.Query`,
    `HttpContext.Request.Query`, the shadow's `Html.`), in subclasses of the bases whose
    property it is"""
    owner, per = idx.owner(sym.id), _inherited_props(idx)
    reach = set(idx.subtypes(owner, sym.member))
    own = [b for b in per if owner in idx.ancestors(b) and b in reach]
    chains = {}
    for b, props in per.items():
        for p1, t1 in sorted(props.items()):
            if t1 in reach:
                chains.setdefault(_ident(p1, sym.id), set()).add(b)
            for a in idx.ancestors(t1):
                for p2, t2 in _typed_properties(idx, a):
                    if t2 in reach:
                        chains.setdefault(f"{_ident(p1, sym.id)}.{_ident(p2, sym.id)}", set()).add(b)
    if not own and not chains:
        return []                       # checked only where written, so each writer's own check is tested
    m = _ident(sym.member, sym.id)
    out = [(t, own) for t in (m, f"this.{m}")] if own else []
    for c, bs in chains.items():
        bases = [b for b in per if b in bs]
        out += [(t, bases) for t in (f"{c}.{m}", f"{c}?.{m}", f"this.{c}.{m}", f"this.{c}?.{m}")]
    return out


def _w_inherited(sym, lab, idx, via):
    """C28 (4), C52: `_inherited_texts`, each group under a `class $_ : $HB` guard on its direct
    base. The class is `$_`, so a point in a method body binds no `$C` (C93 (ii))"""
    if sym.kind not in MEMBER_KINDS or not idx.is_instance(sym.id) or idx.is_indexer(sym.id):
        return []
    # a method: one tail per type-argument count (probe-1 §8; review round 2 item 1)
    tails = _tails(sym) if sym.kind == "method" else [" += $H"] if sym.kind == "event" else [""]
    groups = {}
    for text, bases in _inherited_texts(sym, idx):
        groups.setdefault(tuple(bases), []).extend(text + t for t in tails)
    return [{"patterns": [{"pattern-inside": "class $HC : $HB { ... }\n"}, _mvr("$HB", _base_rx(bases)),
                          _innermost("$HC"), {"pattern-either": _either(texts)}]} for bases, texts in groups.items()]


def _innermost(var):
    """C25, C125: the use's innermost enclosing type is the class bound as `var` (by the form's own
    `pattern-inside`): it is not inside a class, struct, record or interface nested in that class,
    while a class nested at any depth is its own `var` (the engine keeps the bindings of a
    `pattern-not-inside`, probe q40; slice 2 review round 3 cause B)"""
    own = [f"class {var} {{ ... }}\n", f"interface {var} {{ ... }}\n"]
    return {"pattern-not-inside": {"patterns": [
        {"pattern-either": [{"pattern-inside": o} for o in own]},
        {"pattern-either": [{"pattern": "class $NT { ... }\n"}, {"pattern": "interface $NT { ... }\n"}]}]
        + [{"pattern-not": o} for o in own]}}


def _binding_source(sym, lab):
    """C104 (1): a binding attribute labelled source, which takes form 6 only"""
    return lab["role"] == "source" and sym.id in BOUND_PARAMETER + BOUND_PROPERTY + COMPONENT_PARAMETER


FANOUT_KINDS = ("controller", "page", "hub")


def _w_attribute(sym, lab, idx, via):
    """C28 (5), C48, C49 (a); red-team-1 t1: an attribute on a method, focused on its name and
    binding `$M` and `$C`, and on a class, binding `$C`. For a guard, a class attribute on a
    handler class is form `attribute-fanout`'s, and this form takes the other classes only"""
    if sym.kind != "attribute" or _binding_source(sym, lab):
        return []
    a = _mvr("$A", _name_rx(sym.id, attribute=True))
    method = {"patterns": [{"pattern-inside": "class $C { ... }\n"}, _innermost("$C"),
                           {"pattern": "[$A(...)]\n$RET $M(...) { ... }\n"}, a, {"focus-metavariable": "$A"}]}
    method = [method] + _attribute_uses(a)
    if lab["role"] != "guard":
        cls = {"patterns": [{"pattern": "[$A(...)]\nclass $C { ... }\n"}, a, {"focus-metavariable": "$A"}]}
        return method + [cls]
    fan = [b for k in FANOUT_KINDS for b in _kind_bases(k) if b in idx.surface]
    if not fan:                         # no handler class to fan out to: every class (review item 5)
        return method + [{"patterns": [{"pattern": "[$A(...)]\nclass $C { ... }\n"}, a, {"focus-metavariable": "$A"}]}]
    other = {"patterns": [{"pattern-either": [
        {"patterns": [{"pattern": "[$A(...)]\nclass $C : $B { ... }\n"}, _mvr("$B", _not([_name_rx(b) for b in fan]))]},
        {"patterns": [{"pattern": "[$A(...)]\nclass $C { ... }\n"}, {"pattern-not": "[$A(...)]\nclass $C : $B { ... }\n"}]}]},
        a, {"focus-metavariable": "$A"}]}
    return method + [other]


# the member shapes an attribute use is matched on (probe q27: a class wrapper also matches a
# struct and a record; a shape with no modifier matches every modifier; `$T $P => $E;` also
# matches get-only accessor bodies, and `{ get { ... } set { ... } }` also arrow-bodied
# accessors). Not matched: a multi-declarator field, an indexer, a constructor, an operator
MEMBER_SHAPES = ("$T $P { get; set; }", "$T $P { get; }", "$T $P { get; init; }", "$T $P { set; }",
                 "$T $P { get; set; } = $I;", "$T $P { get; } = $I;", "$T $P { get; init; } = $I;",
                 "$T $P => $E;", "$T $P { get { ... } set { ... } }", "$T $P;", "$T $P = $E;")


def _attribute_uses(a):
    """C49 (d), slice 2 review item 8: an attribute on a method with no body (extern, abstract,
    an interface's), on a property, field or event, and on a method's parameter, focused on its
    name and binding `$C` (a member) or `$M` (a parameter); measured in probes q24, q26, q27"""
    owners = ("class $C", "interface $C")
    members = [f"{o} {{ ... [$A(...)] {s} ... }}\n" for o in owners for s in MEMBER_SHAPES]
    return [{"patterns": [{"pattern-either": [{"pattern-inside": f"{o} {{ ... }}\n"} for o in owners]}, _innermost("$C"),
                          {"pattern": "[$A(...)]\n$RET $M(...);\n"}, a, {"focus-metavariable": "$A"}]},
            {"patterns": [{"pattern-either": _either(members)}, a, {"focus-metavariable": "$A"}]},
            {"patterns": [{"pattern-either": _either(["$RET $M(..., [$A(...)] $T $P, ...) { ... }",
                                                      "$RET $M(..., [$A(...)] $T $P, ...);"])},
                          a, {"focus-metavariable": "$A"}]}]


def _w_fanout(sym, lab, idx, via):
    """C55, red-team-1 t9: a guard attribute on a handler class, one point per handler at the
    attribute's line, each binding its handler as `$M` (the rule's message names `$M`, since the
    engine keeps one of several results with one range and one message)"""
    if sym.kind != "attribute" or lab["role"] != "guard":
        return []
    out = []
    for kind in FANOUT_KINDS:
        bases = [b for b in _kind_bases(kind) if b in idx.surface]
        if not bases:
            continue
        wrap = "[$A(...)]\nclass $C : $B {{ ... {} ... }}\n"
        conds = []
        for c in _handler_methods(kind):
            if "pattern-not" in c:
                conds.append({"pattern-not": wrap.format(c["pattern-not"].strip())})
            else:
                conds.append(c)
        out.append({"patterns": [{"pattern": wrap.format("public $RET $M(...) { ... }")},
                                 _mvr("$B", _base_rx(bases))] + conds})
    if not out:
        return []
    return [{"patterns": [{"pattern-either": out}, _mvr("$A", _name_rx(sym.id, attribute=True)),
                          {"focus-metavariable": "$A"}]}]


def _handler_class(tid):
    """the class guard of a handler kind's own id (C89): its direct base written as `tid`"""
    return [{"pattern-inside": "class $C : $B { ... }\n"}, _mvr("$B", _name_rx(tid)), _innermost("$C")]


def _w_handler(sym, lab, idx, via):
    """C25, C48, C49 (a), C89; red-team-1 t2: the handlers of a class whose direct base is
    written as the entry's own type, focused on the method's name and binding `$M` and `$C`;
    a component's entrypoint is its `[Route]` attribute's name, binding `$C`"""
    kind = HANDLER_BASES.get(sym.id)
    if kind is None or lab["role"] != "entrypoint":
        return []
    if kind == "component":
        return [{"patterns": [{"pattern": "[$R(...)]\nclass $C : $B { ... }\n"}, _mvr("$B", _name_rx(sym.id)),
                              _mvr("$R", _name_rx(ROUTE_ATTRIBUTE, attribute=True)), {"focus-metavariable": "$R"}]}]
    return [{"patterns": _handler_class(sym.id) + [{"pattern": "public $RET $M(...) { ... }"}]
             + _handler_methods(kind) + [{"focus-metavariable": "$M"}]}]


def _is_map(sym, idx):
    return sym.kind == "method" and sym.member in MAP_METHODS and idx.owner(sym.id).endswith("EndpointRouteBuilderExtensions")


def _w_map_lambda(sym, lab, idx, via):
    """C25, C49 (a), C89, C116 (4); tests/csharp/forms/s18.cs: an inline lambda or anonymous method passed to a
    `Map*` call on any receiver, at the lambda's first token; a method group is not a handler"""
    if not _is_map(sym, idx) or lab["role"] != "entrypoint":
        return []
    m = _ident(sym.member, sym.id)
    return [{"patterns": [{"pattern": f"$APP.{m}(..., $H)"},
                          {"metavariable-pattern": {"metavariable": "$H", "pattern-either": _either(
                              ["(...) => $BODY", "$P => $BODY", "delegate (...) { ... }"])}},
                          {"focus-metavariable": "$H"}]}]


def _lambda_shapes(param):
    """a lambda whose parameter list holds `param`, expression- or block-bodied, `async` or
    not (an `async` block-bodied lambda needs its own branch: slice 2, tests/csharp/forms/s19.cs)"""
    return [f"{a}(..., {param}, ...) => {b}" for a in ("", "async ") for b in ("$BODY", "{ ... }")]


def _map_rx():
    return _rx(MAP_METHODS)


def _w_bound_parameter(sym, lab, idx, via):
    """C49 (e), C89, C104: a parameter attributed with the entry's binding attribute, on any
    method (binding `$M` and `$C`) or on an inline `Map*` lambda, focused on its name"""
    if sym.id not in BOUND_PARAMETER or lab["role"] != "source":
        return []
    a = _mvr("$A", _name_rx(sym.id, attribute=True))
    return [{"patterns": [{"pattern-inside": "class $C { ... }\n"}, _innermost("$C"),
                          {"pattern-either": _either(f"$RET $M(..., [$A(...)] {p}, ...) {{ ... }}"
                                                     for p in ("$T $P", "params $T $P"))},
                          a, {"focus-metavariable": "$P"}]},
            {"patterns": [{"pattern-either": _either(f"$APP.$MAP(..., {s})" for s in _lambda_shapes("[$A(...)] $T $P"))},
                          _mvr("$MAP", _map_rx()), a, {"focus-metavariable": "$P"}]}]


def _unbound_type():
    """C49 (e), C94 (1): the parameter types that are never request-bound"""
    return _mvr("$T", _not([_name_rx(t)[:-1] + r"\??$" for t in UNBOUND_TYPES]))


def _not_bound(shape, param="$T $P"):
    """`pattern-not`s removing a parameter `param` of `shape` (a text with `@P@` where the
    parameter goes) that carries a binding attribute (its own id's, C89) or a service attribute
    (C49 (e)), in each spelling. An attribute pattern matches the attribute anywhere in the
    parameter's lists, in any order beside others (slice 2 review item 6; evidence in
    tests/csharp/forms/s19-multi.cs); `params $T $P` is a shape of its own (probe q30)"""
    return [{"pattern-not": shape.replace("@P@", f"[{a}(...)] {param}")}
            for t in BOUND_PARAMETER + SERVICE_ATTRIBUTES for a in _attr_spellings(t)]


def _w_handler_parameter(sym, lab, idx, via):
    """C25, C49 (e), C89, C94 (1): a handler's request-bound parameters under the handler's id,
    for a handler base or a `Map*` method labelled source: any parameter, `params` included (an
    action's), with no binding or service attribute among its attributes, and not a
    CancellationToken or HttpResponse"""
    if lab["role"] != "source":
        return []
    type_ok = _unbound_type()
    kind = HANDLER_BASES.get(sym.id)
    if kind in ("controller", "page", "hub"):
        shape = "public $RET $M(..., @P@, ...) { ... }"
        return [{"patterns": _handler_class(sym.id) + [{"pattern-either": [
            {"patterns": [{"pattern": shape.replace("@P@", "$T $P")}] + _not_bound(shape)},
            {"patterns": [{"pattern": shape.replace("@P@", "params $T $P")}] + _not_bound(shape, "params $T $P")}]}]
            + _handler_methods(kind)
            + [type_ok, {"focus-metavariable": "$P"}]}]
    if _is_map(sym, idx):
        m = _ident(sym.member, sym.id)
        shapes = [f"$APP.{m}(..., {s})" for s in _lambda_shapes("@P@")]
        typed = [s.replace("@P@", "$T $P") for s in shapes]
        bare = [f"$APP.{m}(..., {a}$P => {b})" for a in ("", "async ") for b in ("$BODY", "{ ... }")]
        return [{"patterns": [{"pattern-either": [
            {"patterns": [{"pattern-either": _either(typed)}] + [n for s in shapes for n in _not_bound(s)] + [type_ok]},
            # a parenthesized one-parameter lambda also matches `$P => ...`, with no `$T` (slice 2)
            {"patterns": [{"pattern-either": _either(bare)}] + [{"pattern-not": s} for s in typed]}]},
            {"focus-metavariable": "$P"}]}]
    return []


PROPERTIES = ("public $T $P { get; set; }", "public $T $P { get; set; } = $I;", "public $T $P { get; init; }",
              "public $T $P { get; init; } = $I;")


def _w_bound_property(sym, lab, idx, via):
    """C25, C32, C49 (b), C93 (iv); red-team-1 t4: a property attributed with the entry's
    binding attribute, at its declaration (binding `$C` and `$P`), and its reads in the class's
    methods and accessors, which are join-only (C49 (b))"""
    if sym.id not in BOUND_PROPERTY or lab["role"] != "source":
        return []
    a = _mvr("$A", _name_rx(sym.id, attribute=True))
    # MVC's model binding sets public properties only; Blazor's supplied values set a property of
    # any visibility (the .NET 8 Identity template's are private). A shape with no modifier
    # matches every modifier (probe q24; slice 2 review item 7)
    shapes = PROPERTIES if sym.id == f"{MVC}.BindPropertyAttribute" else [p[len("public "):] for p in PROPERTIES]
    decls = [f"class $C {{ ... [$A(...)] {p} ... }}\n" for p in shapes]
    return [{"patterns": [{"pattern-either": _either(decls)}, a, {"focus-metavariable": "$P"}]},
            {"patterns": [{"pattern-either": [{"pattern-inside": d} for d in decls]}, a, _innermost("$C"),
                          {"pattern-inside": "$RET $M(...) { ... }\n"}, {"pattern-either": _either(["$P", "this.$P"])},
                          {"pattern-not-inside": "nameof(...)"}]}]      # C49 (d); review round 2 item 3


def _w_component_parameter(sym, lab, idx, via):
    """C56, C103; probe-3 §3: every `[Parameter]` property of a class with a `[Route]` (a
    `@page` in a shadow), focused on its name, binding `$C`; none for a class with no route"""
    if sym.id not in COMPONENT_PARAMETER or lab["role"] != "source":
        return []
    decls = [f"[$R(...)]\nclass $C {{ ... [$A(...)] {p} ... }}\n" for p in PROPERTIES + ("public $T $P;",)]
    return [{"patterns": [{"pattern-either": _either(decls)}, _mvr("$R", _name_rx(ROUTE_ATTRIBUTE, attribute=True)),
                          _mvr("$A", _name_rx(sym.id, attribute=True)), {"focus-metavariable": "$P"}]}]


# ── forms 7 and 8: extension methods and constructs ──────────────────────────

def _receiver_types(sym, idx):
    """the receiver types an extension method's `extension=` names, with their `bases=`
    subtypes that declare no member of the same name (an instance member wins, C51)"""
    return _memo(idx, ("receivers", sym.id), lambda: _receiver_types_of(sym, idx))


def _receiver_types_of(sym, idx):
    ext = idx.detail.get(sym.id, {}).get("extension")
    if sym.kind != "method" or not isinstance(ext, list):
        return []
    return list(dict.fromkeys(t for r in ext for t in idx.subtypes(r, sym.member)))


def _ext_uses(sym, recv):
    m = _ident(sym.member, sym.id)
    return [f"{recv}{d}{m}{g}(...)" for d in (".", "?.") for g in GENERIC_ARGS]


def _w_extension(sym, lab, idx, via):
    """C28 (7), C51; probe-1 §7: an extension method on a typed or recovered receiver of each
    `extension=` type; its static spelling `Ext.M(x, ...)` is form 1's"""
    types = _receiver_types(sym, idx)
    return _receivers(sym, idx, via, _ext_uses, types) if types else []


# C4, C53, C76; csharp-map slice 2 (tests/csharp/forms/s23-sink.cs): each construct's shapes. `type: T*` is never
# alone (it matches `null`, probe-1 §8). `__makeref(x)` and `&x` are one engine node, and
# `__refvalue(r, T)` also matches `__reftype(r)`: a regex over the whole call, written first,
# keeps the right one and its enclosing context (a regex written second loses the context). A function pointer type is not an engine node:
# its declarations are reached by a regex from the type's first argument, written first.
CALL = r"\s*\((?:[^()]|\([^()]*\))*\)"
# `*x` and `&x` are also the engine's nodes for the operand of `__reftype(x)`, `__refvalue(x, T)`
# and `__makeref(x)` (slice 2's S23)
TYPED_REFERENCE = r"\b__(?:makeref|reftype|refvalue)" + CALL
STACKALLOC = (r"\bstackalloc\s*[A-Za-z_][\w.]*(?:<[^<>;]*>)?\**\s*\[(?:[^\[\]]|\[[^\[\]]*\])*\](?:\s*\{[^{}]*\})?"
              r"|(?<=\bstackalloc\[\] )\{[^{}]*\}|(?<=\bstackalloc\[\])\{[^{}]*\}|(?<=\bstackalloc \[\] )\{[^{}]*\}")
CONSTRUCTS = {
    "csharp.unsafe": [{"pattern": p} for p in ("unsafe class $C { ... }", "unsafe struct $C { ... }",
                                                "unsafe $RET $M(...) { ... }", "unsafe { ... }")],
    # `$S;` also matches a block body; one pattern a declarator count, to three (probes q45, q46;
    # slice 2 review round 3 cause E)
    "csharp.fixed": [{"pattern": p} for p in ("fixed ($T $P = $E) $S;", "fixed ($T $P = $E, $Q = $F) $S;",
                                              "fixed ($T $P = $E, $Q = $F, $R = $G) $S;", "fixed $T $F[$N];")],
    # the engine reads `stackalloc` as an array creation, so these patterns alone also match
    # every `new T[n]`; a regex written first whose range is the node's keeps the stackalloc ones
    # and their context: an explicit type's node starts at `stackalloc`, an implicit one's is its
    # `{ ... }` (probe q39; slice 2 review round 3 cause A)
    "csharp.stackalloc": [{"patterns": [{"pattern-regex": STACKALLOC},
                                        {"pattern-either": _either(["stackalloc $T[$N]", "stackalloc[] { ... }",
                                                                    "stackalloc $T[] { ... }"])}]}],
    "csharp.pointer": [{"pattern": p} for p in ("$T* $P = $E;", "$T* $P;")]
    + [{"patterns": [{"pattern": "$RET $M(..., $T* $P, ...) { ... }"}, {"focus-metavariable": "$P"}]}]
    + [{"patterns": [{"pattern": p}, {"pattern-not-regex": TYPED_REFERENCE}]} for p in ("*$P", "&$X")],
    "csharp.dynamic": [{"pattern": "dynamic $D = $E;"}, {"pattern": "(dynamic $D).$F(...)"}],
    "csharp.__arglist": [{"pattern": "$RET $M(__arglist) { ... }"}, {"pattern": "__arglist(...)"}],
    "csharp.__makeref": [{"patterns": [{"pattern-regex": r"\b__makeref" + CALL}, {"pattern": "__makeref($X)"}]}],
    "csharp.__reftype": [{"patterns": [{"pattern-regex": r"\b__reftype" + CALL}, {"pattern": "__reftype($X)"}]}],
    "csharp.__refvalue": [{"patterns": [{"pattern-regex": r"\b__refvalue" + CALL}, {"pattern": "__refvalue($X, $T)"}]}],
    # a function pointer's declaration range starts at its first modifier when it has one, and
    # otherwise after the type's last `<` (after `]<` with a calling convention); probe q23
    "csharp.function_pointer": [{"patterns": [
        {"pattern-regex": r"(?<=delegate\*<|delegate\* <|delegate\*unmanaged<|delegate\* unmanaged<|delegate\*managed<"
                          r"|delegate\* managed<|\]<)[^;{}]*;"
                          r"|(?:(?:public|private|protected|internal|static|readonly|unsafe|volatile|new)\s+)+"
                          r"delegate\s*\*[^;{}]*;"},
        {"pattern-either": _either(["$T $P = $E;", "$T $P;"])}]}],
}
# `$P->$F` alone matches every member access; a regex written first, whose range is the access's,
# keeps the arrow ones and the enclosing context (a regex over the field name alone loses it).
# The receiver is a dotted name with calls or indexes, or a parenthesized expression, none with
# nested parentheses (probes q23, q37; slice 2 review item 9, round 2 item 12)
ARROW = r"(?:[A-Za-z_][\w.]*(?:\([^()]*\)|\[[^\[\]]*\])*|\([^()]*\))\s*->\s*[A-Za-z_]\w*"
CONSTRUCTS["csharp.pointer"] += [
    {"patterns": [{"pattern-regex": ARROW}, {"pattern": "$P->$F"}]},
    # PointerType in a cast, `sizeof` and a return type (constructs.tsv; probe q37), and an array
    # of pointers, `T*[]` (probe q45; round 3 cause E)
    {"pattern": "($T*) $E"}, {"pattern": "sizeof($T*)"}, {"pattern": "$T*[] $P = $E;"}, {"pattern": "$T*[] $P;"},
    {"patterns": [{"pattern": "$RET $M(..., $T*[] $P, ...) { ... }"}, {"focus-metavariable": "$P"}]},
    {"patterns": [{"pattern-either": _either(["$T* $M(...) { ... }", "$T* $M(...) => $E;", "$T* $M(...);"])},
                  {"focus-metavariable": "$M"}]}]
# FunctionPointerType in a cast: the cast's range, with the parentheses around it when it has
# them, of an operand that is a dotted name, called or indexed once with no nested parentheses
# or brackets (probe q38; round 2 item 12)
OPERAND = r"[A-Za-z_][\w.]*(?:\([^()]*\)|\[[^\[\]]*\])?"
FN_POINTER_CAST = (rf"\(\(\s*delegate\s*\*[^()]*\)\s*{OPERAND}\s*\)"
                   rf"|(?<!\()\(\s*delegate\s*\*[^()]*\)\s*{OPERAND}")
CONSTRUCTS["csharp.function_pointer"].append(
    {"patterns": [{"pattern-regex": FN_POINTER_CAST}, {"pattern": "($T) $E"}]})
# FunctionPointerType as a parameter's type and a return type: `$T` binds the range after the
# type's last `<`, so no metavariable-regex tells it from `int`, and a regex beside the focus
# loses the context (probes q45, q46). The parameter or method name, focused inside its own
# `patterns`, keeps the context, and must lie inside a regex region that ends at the name after
# a function-pointer type (probe q47; slice 2 review round 3 cause E)
FN_POINTER_TYPE = r"\bdelegate\s*\*\s*(?:unmanaged|managed)?\s*(?:\[[^\[\]]*\])?\s*<[^;{}()]*>(?:\s*\[\s*\])*\s*"
CONSTRUCTS["csharp.function_pointer"] += [
    {"patterns": [{"patterns": [{"pattern-either": _either([f"$RET $M(..., $T $P, ...) {b}" for b in
                                                            ("{ ... }", "=> $E;", ";")])},
                                {"focus-metavariable": "$P"}]},
                  {"pattern-inside": {"pattern-regex": FN_POINTER_TYPE + r"[A-Za-z_]\w*(?=\s*[,)=])"}}]},
    {"patterns": [{"patterns": [{"pattern-either": _either(["$T $M(...) { ... }", "$T $M(...) => $E;", "$T $M(...);"])},
                                {"focus-metavariable": "$M"}]},
                  {"pattern-inside": {"pattern-regex": FN_POINTER_TYPE + r"[A-Za-z_]\w*(?=\s*(?:<[^<>()]*>\s*)?\()"}}]}]


def _w_construct(sym, lab, idx, via):
    if sym.kind != "construct":
        return []
    if sym.id not in CONSTRUCTS:
        raise ValueError(f"{sym.id}: a construct with no measured C# form (C76)")
    return CONSTRUCTS[sym.id]


# one table of (form name, writer): `matching` writes and `entry_forms` names through it (C121)
TABLE = (
    ("static", _w_static),
    ("instance", _w_instance),
    ("construction", _w_construction),
    ("indexer", _w_indexer),
    ("inherited", _w_inherited),
    ("attribute", _w_attribute),
    ("attribute-fanout", _w_fanout),
    ("handler", _w_handler),
    ("map-lambda", _w_map_lambda),
    ("bound-parameter", _w_bound_parameter),
    ("handler-parameter", _w_handler_parameter),
    ("bound-property", _w_bound_property),
    ("component-parameter", _w_component_parameter),
    ("extension", _w_extension),
    ("construct", _w_construct),
)
FORM_NAMES = tuple(name for name, _ in TABLE)


def _forms(sym, lab, idx, via):
    """[(form name, its branches)] for one (item, label), the forms with no branch left out"""
    return [(name, bs) for name, write in TABLE if (bs := write(sym, lab, idx, via))]


# C49 (d), probe-2 §1: an assignment's target is also a read to the engine. A property or field
# labelled outside WRITE_ROLES is read, not written, so a use whose range is a target's is removed:
# a simple assignment's left-hand side (a chained one's inner target too) and a deconstruction's
# elements; a compound assignment (`+=`, `??=`) reads its target and keeps it. Every other read
# stays at its own column, on the right-hand side or in the target's receiver or index (probe
# q28; slice 2 review round 2 items 2 and 7, tests/csharp/forms/s14-source.cs, s91-source.cs)
# A nested deconstruction's elements are targets to three levels, one pattern a level (the
# one-level pattern does not reach them, probe q42, q43), and an `out` argument is one: the
# pattern `$F(..., out $GL, ...)` ignores the modifier and also matches `ref`, `in` and plain
# arguments (probe q42), so the `out` operand is found by text, a named group binding `$GL` to
# its range (probe q44; slice 2 review round 3 cause C)
OUT_OPERAND = r"\bout\s+(?P<GL>[A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*|\s*\[[^\[\]]*\])*)"
NOT_TARGET = {"pattern-not": {"patterns": [
    {"pattern-either": [{"pattern": "$GL = $GV"}, {"pattern-inside": "(..., $GL, ...) = $GV"},
                        {"pattern-inside": "(..., (..., $GL, ...), ...) = $GV"},
                        {"pattern-inside": "(..., (..., (..., $GL, ...), ...), ...) = $GV"},
                        {"patterns": [{"pattern-inside": "$GF(...)"}, {"pattern-regex": OUT_OPERAND}]}]},
    {"focus-metavariable": "$GL"}]}}


def matching(sym, labels, idx, via=VIA):
    """the rule body for one (item, label): a pattern-either of every form the table writes
    for it; ValueError when none does"""
    forms = _forms(sym, labels, idx, via)
    if not forms:
        raise ValueError(f"{sym.id}: kind {sym.kind} labelled {labels['role']}/{labels['facet']} has no C# form")
    body = {"pattern-either": [b for _, bs in forms for b in bs]}
    if sym.kind in ("property", "field"):
        # a member named inside `nameof` is read by no one (C49 (d); probe q24; review item 10)
        body = {"patterns": [body] + ([NOT_TARGET] if labels["role"] not in WRITE_ROLES else [])
                + [{"pattern-not-inside": "nameof(...)"}]}
    if any(name == "attribute-fanout" for name, _ in forms):
        # C55's points share the attribute's range: the engine keeps one result per range and
        # message, so the message names the handler (red-team-1 t9). A point with no handler
        # (a method or other class attribute) prints `$M` as written.
        body["message"] = f"{labels['role']}/{labels['facet']}: {sym.id} ($M)"
    return body


def entry_forms(entry, idx):
    """the names of the forms `matching` writes for a map entry, over its labels (C121)"""
    sym = idx.surface[entry["api"]]
    via = tuple(entry.get("via", VIA))
    return {name for lab in labels_of(entry) for name, _ in _forms(sym, lab, idx, via)}


# ── synthesized fixtures ─────────────────────────────────────────────────────
# Every synthesized body is one method `void F<n>(string p, object o)` of the class
# GeneratedFixture: a receiver line is `T x = null; x.M(p);`, a generic type written with `int`
# arguments. A form that needs a class of its own (inherited members, attributes, handlers,
# bound data) writes it as a declaration block after that class. `generate.py` asks
# `name_hits` for the cross-hits of body lines; synth asks the same model, `_hits`, for its
# declaration blocks, describing each line by a probe of what the line declares.

def _int(i):
    return "int"


def _use_line(sym, recv):
    m = sym.member
    if sym.kind == "method":
        return f"{recv}.{m}(p);"
    if sym.kind == "event":
        return f"{recv}.{m} += null;"
    return f"var v = {recv}.{m};"


def _inherited_line(sym, text):
    return f"{text}(p);" if sym.kind == "method" else f"{text} += null;" if sym.kind == "event" else f"var v = {text};"


def _attr_text(idx, tid):
    """an attribute as written in a fixture: its short name without `Attribute`, `int` type arguments"""
    name = spellings(idx, tid, _int)[0]
    base, lt, rest = name.partition("<")
    return (base[:-len("Attribute")] if base.endswith("Attribute") and base != "Attribute" else base) + lt + rest


def _base_text(idx, tid):
    return spellings(idx, tid, _int)[0]


HANDLER_NAMES = {"controller": "Act", "page": "OnGet", "hub": "Send"}
CONSTRUCT_LINES = {
    "csharp.unsafe": ("unsafe { }", ()),
    "csharp.fixed": ("byte[] a = null; fixed (byte* q = a) { }", ("csharp.pointer",)),
    "csharp.stackalloc": ("Span<int> s = stackalloc int[4];", ()),
    "csharp.pointer": ("int* q = null;", ()),
    "csharp.dynamic": ("dynamic d = p;", ()),
    "csharp.__arglist": ("V(__arglist(p));", ()),
    "csharp.__makeref": ("var r = __makeref(p);", ()),
    "csharp.__reftype": ("TypedReference t = default; var r = __reftype(t);", ()),
    "csharp.__refvalue": ("TypedReference t = default; var r = __refvalue(t, int);", ()),
    "csharp.function_pointer": ("delegate*<int, void> f = null;", ()),
}


def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None):
    """Fixture material for one (item, label): bodies (each its own method, so every point has an
    anchor) and declaration blocks; a positive per form and spelling, and look-alikes the rule
    must not match."""
    names = {name for name, _ in _forms(sym, labels, idx, via)}
    role = labels["role"]
    held = _memo(idx, ("by", id(role_apis), role),
                 lambda: (role_apis, _By([(idx.surface[a], v, role) for a, v in role_apis.items()])))
    assert held[0] is role_apis           # the memo holds the dict, so its id is not reused
    by = held[1]
    bodies, decls = [], []

    def decl(lines):
        """a declaration block: [(text, own, decoy, probe)] -> [(text, hits, decoy)]"""
        out = []
        for text, own, decoy, probe in lines:
            hits = ({sym.id} if own else set()) | _hits(by, idx, text.strip(), probe)
            out.append((text, hits, False) if hits else (text, set(), decoy))
        decls.append(out)

    if "static" in names:
        short, qual = spellings(idx, idx.owner(sym.id), _int)
        bodies += [[(_use_line(sym, short), {sym.id}, False)],
                   [(_use_line(sym, qual), {sym.id}, False)],
                   [(_use_line(sym, f"global::{qual}"), {sym.id}, False)],
                   [(_use_line(sym, "Unrelated_q7"), set(), True)],
                   [(_use_line(sym, "o"), set(), True)]]
    for form, use, owners in (("instance", lambda r: _use_line(sym, r), lambda: [idx.owner(sym.id)]),
                              ("indexer", lambda r: f"var v = {r}[p];", lambda: [idx.owner(sym.id)]),
                              ("extension", lambda r: _use_line(sym, r), lambda: _receiver_types(sym, idx)[:1])):
        if form not in names:
            continue
        for owner in owners():
            texts = _type_texts(idx, owner, _int)[-2:]
            if "typed" in via:
                bodies += [[(f"{sp} x = null; {use('x')}", {sym.id}, False)] for sp in texts]
            elif "ctor" in via and idx.surface[owner].kind in ("class", "struct") and form != "indexer":
                bodies += [[(use(f"new {sp}(p)"), {sym.id}, False)] for sp in texts]
            if "var" in via and FORMS["recovery"]:
                bodies.append([(f"List<{texts[0]}> l = null; foreach (var e in l) {{ {use('e')} }}", {sym.id}, False)])
        bodies.append([(f"Unrelated_q7 x = null; {use('x')}", set(), True)])
    if "construction" in names and sym.kind in CONSTRUCTED:
        short, qual = spellings(idx, sym.id, _int)
        bodies += [[(f"var v = new {short}(p);", {sym.id}, False)], [(f"var v = new {qual} {{ }};", {sym.id}, False)],
                   [(f"{short} v = new(p);", {sym.id}, False)], [("var v = new Unrelated_q7(p);", set(), True)]]
    elif "construction" in names:
        made, init = _init_sites(sym, idx, "p", "default")[0]
        init = init.replace("..., ", "").replace(", ...", "")
        short = spellings(idx, made, _int)[0]
        bodies += [[(f"var v = new {short}(p) {{ {init} }};", {sym.id}, False)],
                   [(f"var v = new Unrelated_q7 {{ {init} }};", set(), True)]]
    if "inherited" in names:
        seen = set()
        for text, bases in _inherited_texts(sym, idx):
            key = (text.startswith("this."), text.count(".") > (1 if text.startswith("this.") else 0))
            if key in seen or "?." in text:
                continue
            seen.add(key)
            b, line = bases[0], _inherited_line(sym, text)
            for cls, base, own in ((f"G{n}i{len(decls)}", f" : {_base_text(idx, b)}", True),
                                   (f"G{n}i{len(decls)}x", "", False)):
                decl([(f"class {cls}{base}", False, False, None), ("{", False, False, None),
                      ("    void M(string p)", False, False, None), ("    {", False, False, None),
                      (f"        {line}", own, not own, ("use", b if own else None, text, sym.kind)),
                      ("    }", False, False, None), ("}", False, False, None)])
    if "attribute" in names or "attribute-fanout" in names:
        a = _attr_text(idx, sym.id)
        if "attribute" in names:
            decl([(f"[{a}]", True, False, ("attr", a, "class", None, False)), (f"class G{n}a", False, False, None),
                  ("{", False, False, None), (f"    [{a}]", True, False, ("attr", a, "method", None, False)),
                  ("    void M() { }", False, False, None), ("}", False, False, None)])
            decl([("[Unrelated_q7]", False, True, ("attr", "Unrelated_q7", "class", None, False)),
                  (f"class G{n}ax {{ }}", False, False, None)])
        if "attribute-fanout" in names:
            kind = next(k for k in FANOUT_KINDS if any(b in idx.surface for b in _kind_bases(k)))
            b = next(b for b in _kind_bases(kind) if b in idx.surface)
            decl([(f"[{a}]", True, False, ("attr", a, "class", b, True)), (f"class G{n}f : {_base_text(idx, b)}", False, False, None),
                  ("{", False, False, None),
                  (f"    public void {HANDLER_NAMES[kind]}() {{ }}", False, False, ("method", b, HANDLER_NAMES[kind], True, (), ())),
                  ("}", False, False, None)])
    if "handler" in names:
        kind = HANDLER_BASES[sym.id]
        if kind == "component":
            decl([('[Route("/g")]', True, False, ("attr", "Route", "class", sym.id, False)),
                  (f"class G{n}h : {_base_text(idx, sym.id)} {{ }}", False, False, None)])
            decl([('[Route("/g")]', False, True, ("attr", "Route", "class", None, False)), (f"class G{n}hx {{ }}", False, False, None)])
        else:
            hn = HANDLER_NAMES[kind]
            decl([(f"class G{n}h : {_base_text(idx, sym.id)}", False, False, None), ("{", False, False, None),
                  (f"    public void {hn}() {{ }}", True, False, ("method", sym.id, hn, True, (), ())),
                  (f"    private void {hn}2() {{ }}", False, True, ("method", sym.id, hn + "2", False, (), ())),
                  ("}", False, False, None)])
    if "handler-parameter" in names:
        if _is_map(sym, idx):
            bodies += [[(f'app.{sym.member}("/g", (string q) => q);', {sym.id}, False)],
                       [(f'app.{sym.member}("/g", (CancellationToken q) => q);', set(), True)]]
        else:
            kind = HANDLER_BASES[sym.id]
            hn = HANDLER_NAMES[kind]
            decl([(f"class G{n}p : {_base_text(idx, sym.id)}", False, False, None), ("{", False, False, None),
                  (f"    public void {hn}(string q) {{ }}", True, False, ("method", sym.id, hn, True, (), ((None, "string"),))),
                  (f"    public void {hn}2(CancellationToken q) {{ }}", False, True,
                   ("method", sym.id, hn + "2", True, (), ((None, "CancellationToken"),))),
                  ("}", False, False, None)])
    if "map-lambda" in names:
        bodies += [[(f'app.{sym.member}("/g", (string q) => q);', {sym.id}, False)],
                   [(f'app.{sym.member}("/g", Handler_q7);', set(), True)]]
    if "bound-parameter" in names:
        a = _attr_text(idx, sym.id)
        decl([(f"class G{n}b", False, False, None), ("{", False, False, None),
              (f"    public void M([{a}] string q) {{ }}", True, False, ("method", None, "M", True, (), ((a, "string"),))),
              ("    public void N([Unrelated_q7] string q) { }", False, True,
               ("method", None, "N", True, (), (("Unrelated_q7", "string"),))),
              ("}", False, False, None)])
        bodies.append([(f'app.MapGet("/g", ([{a}] string q) => q);', {sym.id}, False)])
    if "bound-property" in names:
        a = _attr_text(idx, sym.id)
        decl([(f"class G{n}r", False, False, None), ("{", False, False, None),
              (f"    [{a}] public string Q {{ get; set; }}", True, False, ("prop", a, False)),
              ("    public string R { get; set; }", False, True, ("prop", None, False)),
              ("    void M()", False, False, None), ("    {", False, False, None),
              ("        var v = Q;", True, False, ("read", a)),
              ("        var w = R;", False, True, ("read", None)),
              ("    }", False, False, None), ("}", False, False, None)])
    if "component-parameter" in names:
        a = _attr_text(idx, sym.id)
        for cls, route in ((f"G{n}c", True), (f"G{n}cx", False)):
            decl(([('[Route("/g/{Q}")]', False, False, ("attr", "Route", "class", None, False))] if route else [])
                 + [(f"class {cls}", False, False, None), ("{", False, False, None),
                    (f"    [{a}] public string Q {{ get; set; }}", route, not route, ("prop", a, route)),
                    ("}", False, False, None)])
    if "construct" in names:
        line, _ = CONSTRUCT_LINES[sym.id]
        bodies.append([(line, {sym.id}, False)])
        if sym.id == "csharp.pointer":
            bodies.append([("object q = null;", set(), True)])
    return bodies, decls


IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class _By:
    """a role's entries, (sym, via, role), keyed by the names a synthesized line that one of
    their rules matches must hold: a member's name; a type's name (an attribute's also without
    `Attribute`); constructs are candidates for every line. So a line is checked against the
    entries it names, not against the whole role."""

    def __init__(self, entries):
        self.always, self.keyed = [], {}
        for e in entries:
            sym = e[0]
            if sym.kind == "construct":
                self.always.append(e)
                continue
            name = sym.member.split("`")[0]
            keys = {name} | ({name[:-len("Attribute")]} if sym.kind == "attribute" and name.endswith("Attribute") else set())
            for k in keys:
                self.keyed.setdefault(k, []).append(e)

    def candidates(self, *texts):
        seen, out = set(), list(self.always)
        for w in sorted({w for t in texts for w in IDENT.findall(t)}):
            for e in self.keyed.get(w, ()):
                if e[0].id not in seen:
                    seen.add(e[0].id)
                    out.append(e)
        return out


def by_name(items):
    """the role's entries, which name_hits reads; items: [(rule_id, sym, labels, via)]"""
    return _By([(sym, via, lab["role"]) for _, sym, lab, via in items])


NEW_TYPE = re.compile(r"(?<![\w.])new (?P<t>[\w.<>, ]+?)\s*(?:\(p?\))?\s*(?:\{(?P<init>[^}]*)\}|;|\.|\))")
TARGET_TYPED = re.compile(r"^(?P<t>[\w.<>, ]+) v = new\(p\);")
EACH_LINE = re.compile(r"List<(?P<t>.+?)> l = null; foreach \(var e in l\) \{ (?:var v = )?e(?:\??\.(?P<m>\w+)(?P<call>\()?|\[)")
TYPED_LINE = re.compile(r"(?P<t>.+?) x = null; (?:var v = )?x(?:\??\.(?P<m>\w+)(?P<call>\()?|\[)")
NEW_LINE = re.compile(r"new (?P<t>[\w.<>, ]+)\(p\)\.(?P<m>\w+)\(")
MAP_LINE = re.compile(r'^app\.(?P<m>\w+)\("/g", (?P<h>.*)\);$')
LAMBDA_PARAM = re.compile(r"^\((?:\[(?P<a>[\w.<>]+)\] )?(?P<t>[\w.<>]+) q\) => q$")


def _typed_names(idx, types):
    """the spellings synthesized lines declare a receiver of one of `types` with, `int` as every
    type argument, each also nullable"""
    return _memo(idx, ("typed", tuple(types)), lambda: _typed_names_of(idx, types))


def _typed_names_of(idx, types):
    out = set()
    for t in types:
        for sp in _type_texts(idx, t, _int):
            out |= {sp, f"{sp}?"}
    return out


def _type_name_use(idx, types, sym, line):
    """a member used on a receiver spelled as one of `types`' names, alone or as the last name of
    a dotted chain (`HttpContext.Request`, `this.HttpContext.Request`,
    `ControllerContext.HttpContext.Abort()`): the engine types an identifier or dotted name it
    cannot resolve whose last name is a type's by that type, so the typed form matches it
    (csharp-map slice 2, tests/csharp/forms/s16.cs)"""
    def make():
        names = sorted(_type_texts(idx, t, _int)[i] for t in types for i in (-2, -1))
        tail = r"\s*\(" if sym.kind == "method" else r"\s*\+=" if sym.kind == "event" else r"(?![\w(])"
        return re.compile(r"(?<![\w.:])(?:[A-Za-z_][A-Za-z0-9_]*\.)*(?:" + "|".join(re.escape(n) for n in names) + r")\??\."
                          + re.escape(sym.member) + tail)
    return _memo(idx, ("type-name", sym.id), make).search(line) is not None


def _matches(tid, text, attribute=False):
    return text is not None and re.fullmatch(_name_rx(tid, attribute), text) is not None


def _param_bound(params):
    """a parameter list [(attribute text or None, type text)] holds a parameter bound under its
    handler's id (C49 (e), C89, C94 (1))"""
    return any((a is None or not any(_matches(t, a, True) for t in BOUND_PARAMETER + SERVICE_ATTRIBUTES))
               and not any(_matches(t, ty) for t in UNBOUND_TYPES) for a, ty in params)


def _is_handler(kind, name, public, attrs):
    if not public:
        return False
    if kind == "controller":
        return not any(_matches(NON_ACTION, a, True) for a in attrs)
    if kind == "page":
        return re.fullmatch(r"On[A-Z][A-Za-z0-9_]*", name) is not None and not any(_matches(NON_HANDLER, a, True) for a in attrs)
    return kind == "hub" and name not in HUB_NOT_METHODS


def _probe_hits(sym, role, idx, probe):
    """whether one entry's rule matches a declaration line the probe describes"""
    what = probe[0]
    if what == "use":
        _, base, text, kind = probe
        if base is None or sym.kind not in MEMBER_KINDS or not idx.is_instance(sym.id) or idx.is_indexer(sym.id):
            return False
        heads = [text[:i.start()] for i in re.finditer(r"\??\.", text)] + [text]
        for t, bases in _inherited_texts(sym, idx):
            if base not in bases:
                continue
            if sym.kind in ("property", "field") and t in heads:
                return True
            if sym.kind == kind and t == text:
                return True
        return False
    if what == "attr":
        _, text, target, base, fan = probe
        if sym.kind == "attribute" and not _binding_source(sym, {"role": role}) and _matches(sym.id, text, True):
            if target == "method" or role != "guard":
                return True
            return fan if base in [b for k in FANOUT_KINDS for b in _kind_bases(k)] else True
        return (role == "entrypoint" and HANDLER_BASES.get(sym.id) == "component" and target == "class"
                and base == sym.id and _matches(ROUTE_ATTRIBUTE, text, True))
    if what == "method":
        _, base, name, public, attrs, params = probe
        kind = HANDLER_BASES.get(sym.id)
        handler = base == sym.id and kind in HANDLER_NAMES and _is_handler(kind, name, public, attrs)
        if role == "entrypoint":
            return handler
        if role != "source":
            return False
        if sym.id in BOUND_PARAMETER:
            return any(_matches(sym.id, a, True) for a, _ in params)
        return handler and _param_bound(params)
    if what == "prop":
        _, attr, route = probe
        return role == "source" and ((sym.id in BOUND_PROPERTY and _matches(sym.id, attr, True))
                                     or (sym.id in COMPONENT_PARAMETER and route and _matches(sym.id, attr, True)))
    if what == "read":
        return role == "source" and sym.id in BOUND_PROPERTY and _matches(sym.id, probe[1], True)
    return False


def _probe_names(idx, probe):
    """the names a declaration probe holds: its texts and its base type's name"""
    out = [x for x in probe[1:] if isinstance(x, str)]
    for x in probe[1:]:
        if isinstance(x, str) and x in idx.surface:
            out.append(idx.surface[x].member.split("`")[0])
        elif isinstance(x, tuple):
            out += [y for item in x for y in (item if isinstance(item, tuple) else (item,)) if isinstance(y, str)]
    return out


def _hits(by, idx, line, probe=None):
    """the ids in `by` whose rules match this synthesized line"""
    names = _probe_names(idx, probe) if probe is not None else []
    cands = by.candidates(line, *names)
    out = {sym.id for sym, _, role in cands if probe is not None and _probe_hits(sym, role, idx, probe)}
    return out | _line_hits(cands, idx, line)


def name_hits(by, need, file_imports, body, line, idx, write):
    """Apis in `by` whose rule also matches this synthesized body line (`generate.py`'s hook)"""
    return _line_hits(by.candidates(line), idx, line)


def _static_rx(idx, sym):
    """a static member's spellings in synthesized lines: its owner's keyword, short, qualified
    or `global::` name, then the member and a call or nothing"""
    owner = idx.owner(sym.id)
    short, qual = spellings(idx, owner, _int)
    names = [re.escape(s) for s in ([ALIASES[owner]] if owner in ALIASES else []) + [short]]
    call = r"\s*[(<]" if sym.kind == "method" else r"(?![\w(<])"
    return re.compile(r"(?<![\w.:])(?:(?:global::)?" + re.escape(qual) + "|" + "|".join(names) + r")\."
                      + re.escape(sym.member) + call)


def _line_hits(by, idx, line):
    """Apis in `by` whose rule matches a body line, read from the line shapes synth writes: a
    static spelling of the member, a typed receiver `T x = null; x.M(p);` whose T is the
    member's owner, a subtype that inherits it or an extension's receiver, a construction, a
    `Map*` call's handler, a construct's line (`o` is an `object`)"""
    out = set()
    typed = TYPED_LINE.match(line)
    each = EACH_LINE.match(line)
    made = NEW_LINE.search(line)
    news = [(m["t"], m["init"]) for m in NEW_TYPE.finditer(line)]
    target = TARGET_TYPED.match(line)
    mapped = MAP_LINE.match(line)
    lam = mapped and LAMBDA_PARAM.match(mapped["h"])
    for sym, via, role in by:
        if sym.kind == "construct":
            for cid, (text, also) in CONSTRUCT_LINES.items():
                if line == text and (cid == sym.id or sym.id in also):
                    out.add(sym.id)
            continue
        if sym.kind in CONSTRUCTED:
            texts = set(_type_texts(idx, sym.id, _int))
            if not _binding_source(sym, {"role": role}) and (
                    any(t in texts for t, _ in news) or (target and target["t"] in texts)):
                out.add(sym.id)
            if lam and role == "source" and sym.id in BOUND_PARAMETER and mapped["m"] in MAP_METHODS \
                    and _matches(sym.id, lam["a"], True):
                out.add(sym.id)
            continue
        if sym.kind not in MEMBER_KINDS:
            continue
        owner = idx.owner(sym.id)
        if mapped and _is_map(sym, idx) and mapped["m"] == sym.member:
            if role == "entrypoint" and ("=>" in mapped["h"] or mapped["h"].startswith("delegate")):
                out.add(sym.id)
            if role == "source" and lam and _param_bound([(lam["a"], lam["t"])]):
                out.add(sym.id)
        if sym.kind in ("property", "field") and idx.is_instance(sym.id) and not idx.is_indexer(sym.id) and any(
                init is not None and re.search(r"(?<![\w.])" + re.escape(sym.member) + r"\s*=", init)
                and t in _typed_names(idx, _memo(idx, ("subtypes", sym.id), lambda: idx.subtypes(owner, sym.member)))
                for t, init in news):
            out.add(sym.id)
        if idx.is_static(sym.id) and _memo(idx, ("static", sym.id), lambda: _static_rx(idx, sym)).search(line):
            out.add(sym.id)
        ext = _receiver_types(sym, idx)
        if not idx.is_instance(sym.id) and not ext:
            continue
        types = ext or _memo(idx, ("subtypes", sym.id), lambda: idx.subtypes(owner, sym.member))
        for got, ok in ((typed, "typed" in via), (each, "var" in via and FORMS["recovery"])):
            if ok and got and got["t"] in _typed_names(idx, types) and (got["m"] is None) == idx.is_indexer(sym.id) and (
                    got["m"] is None or (got["m"] == sym.member and bool(got["call"]) == (sym.kind == "method"))):
                out.add(sym.id)
        if made and made["m"] == sym.member and sym.kind == "method" and ("typed" in via or "ctor" in via) \
                and made["t"] in _typed_names(idx, types):
            out.add(sym.id)
        if "typed" in via and not idx.is_indexer(sym.id) and _type_name_use(idx, types, sym, line):
            out.add(sym.id)
        if ("typed" in via and sym.kind == "method" and "System.Object" in types
                and re.search(r"(?<![\w.])o\??\." + re.escape(sym.member) + r"\(", line)):
            out.add(sym.id)
    return out


def render(imports, items, rid_by_api):
    """C# source for one fixture file.
    items: [(rule_id, bodies, decls)]; rid_by_api: api -> rule ids in this role file."""
    out = ["// GENERATED by build/generate.py — do not edit", "", "class GeneratedFixture", "{"]

    def ann(hits):
        ids = sorted({r for a in hits for r in rid_by_api.get(a, [])})
        return f"// ruleid: {', '.join(ids)}" if ids else None

    def emit(indent, rid, lines):
        for line, hits, is_decoy in lines:
            a = hits and ann(hits)
            if a:
                out.append(indent + a)
            if is_decoy:
                out.append(f"{indent}// ok: {rid}")
            out.append(indent + line)

    fn = 0
    for rid, bodies, _ in items:
        for body in bodies:
            fn += 1
            out += ["", f"    void F{fn}(string p, object o)", "    {"]
            emit("        ", rid, body)
            out.append("    }")
    out.append("}")
    for rid, _, decls in items:
        for block in decls:
            out.append("")
            emit("", rid, block)
    return "\n".join(out)
