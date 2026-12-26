r"""
PHP pattern construction: one surface item -> Opengrep matching shapes, plus the
synthesized fixture lines that exercise them (php-map 03 `build/lang/php.py`).

The forms, one per surface kind (php-map 03 items 1-5; slice 2):

  function     $F(...) with `(?i)^\?<f>$` on $F: both spellings, every letter case; no
               method, static, dynamic or string callee (probe-1 §1, probe-2 §5). No
               file-text guard (C71). FORMS function "literal" writes `f(...)`/`\f(...)`,
               and `f(...)` only for clone (C135). exit takes EXIT, `$F(...)` with
               `(?i)^exit$`, whatever FORMS says, and die is refused (C139).
  variable     a superglobal read: $V with its name regex, not as a write target's base
               nor in unset, except inside an index or a dynamic property name (C41, C63)
  construct    echo/print with constant propagation off (C81); include/require, with the
               dynamic-operand form under skip_literal [0] (C61, C83); eval, backtick, exit (EXIT, C139)
  method,      the receiver forms over the bases= closure, stopping at a redeclaring
  property     subclass (C44, C84): typed (metavariable-type, a `\T` parameter, typed and
               promoted properties with or without an initialiser, a catch with or without
               finally), ctor (chained or local `new T`, surface producers), static
               `T::m`, `parent::m`; a merged row (`also=property`, C124) gets both
  class        `new T`, `new class extends T`, `class $K extends T`; the unqualified
               branches carry the first-statement guard `p1` (C80, C85), checked by
               `check_guard` (C72)
  stream       a constant at a path= argument, positional or named, or an include/require
               operand, longest stream row first (C18, C45, C90)

A qualified class name `\T` is a metavariable with a case-insensitive regex, as the engine
matches a qualified literal case-sensitively (slice-2 adversarial B4); unqualified literals
already match any case.

Interface, trait and enum rows have no form, and `matching` refuses them. Surface text
reaches rule text only as `re.escape`d regex text or a grammar-checked PHP name (C36, C74).
"""
import re

from common import labels_of, rule_id_part  # noqa: F401 (php-map C50: generate.rule_id's encoder for PHP ids)

EXT = "php"                        # fixture file extension
BASE_SURFACE = None                # the PHP surface is the only one

VIA = ("typed", "ctor")            # the default (03); PHP has no `import` form
VIA_ENUM = VIA
WRITE_ROLES = ("config", "sink")
MEMBER_KINDS = ("method", "property")
CLASS_KINDS = ("class", "interface", "trait", "enum")
INCLUDES = ("include", "include_once", "require", "require_once")
# C46/C65's cost fallback, a generator switch: the cost slice (6) sets it and records the value
FORMS = {"function": "literal", "method": "literal", "guards": False}
STREAM = re.compile(r"^[a-z][a-z0-9.+-]*://[A-Za-z0-9/._-]*$")     # C36: a stream name


def _fields(detail):
    """'returns=a,b;bases=c' -> {'returns': ['a', 'b'], 'bases': ['c']}; '-' -> {}"""
    if detail in ("", "-"):
        return {}
    return {k: v.split(",") for k, _, v in (part.partition("=") for part in detail.split(";"))}


class Index:
    """the surface, per id its kind and detail fields (`bases=`, `returns=`,
    `type=`, `path=`, `added=`, `removed=`)"""

    def __init__(self, surface):
        self.surface = surface
        self.detail = {sid: _fields(s.detail) for sid, s in surface.items()}
        self.bases = {sid: d.get("bases", []) for sid, d in self.detail.items() if d.get("bases")}
        # (class-like id, member name case-folded) -> member id: PHP folds method names'
        # case, and the surface spells each once (slice 1, case folding)
        self.members = {}
        for sid, s in surface.items():
            if s.kind in MEMBER_KINDS and s.owner:
                self.members[(f"{s.pkg}.{s.owner}", s.member.lower())] = sid
        self.children = {}                    # class-like id -> the ids whose bases= list it
        for sid, bases in self.bases.items():
            for b in bases:
                self.children.setdefault(b, []).append(sid)
        self.producers = {}                   # class-like id -> the function and method ids returning it
        for sid, d in self.detail.items():
            if surface[sid].kind in ("function", "method"):
                for r in d.get("returns", ()):
                    self.producers.setdefault(r, []).append(sid)
        self.skip_literal = {}

    def bind_entries(self, entries):
        """the map's entries; generate.py calls this once before any rule is built. An
        entry's `skip_literal` is [0] on an include or require construct, else ValueError
        (C42, C61)"""
        self.skip_literal = {}
        for e in entries:
            if "skip_literal" not in e:
                continue
            api, skip = e["api"], tuple(sorted(e["skip_literal"]))
            s = self.surface.get(api)
            if not (s and s.kind == "construct" and s.name in INCLUDES):
                raise ValueError(f"{api}: skip_literal on an entry that is not an include or require construct (C61)")
            if skip != (0,):
                raise ValueError(f"{api}: skip_literal {list(skip)}: an include has one operand, [0] (C61)")
            self.skip_literal[api] = skip

    def subclasses(self, cls, member):
        """`cls` and its `bases=` descendants that inherit `member`: the walk stops at a
        subclass whose surface has its own row for it, mapped or not, and so at that
        subclass's descendants (C44, C84). `cls` first, then the rest sorted."""
        out, seen, todo = [], {cls}, list(self.children.get(cls, ()))
        while todo:
            c = todo.pop()
            if c in seen:
                continue
            seen.add(c)
            if (c, member.lower()) in self.members or c not in self.surface:
                continue
            out.append(c)
            todo.extend(self.children.get(c, ()))
        return [cls] + sorted(out)

    def stream_names(self):
        """the stream rows' names, read as the id after `stream.` (never Sym.owner or
        member: `stream.compress.zlib://` has dots, C55 (3))"""
        return sorted(sid[len("stream."):] for sid, s in self.surface.items() if s.kind == "stream")

    def owner(self, sid):
        """the class-like id of a member id"""
        s = self.surface[sid]
        return f"{s.pkg}.{s.owner}"

    def parent(self, sid, mapped):
        """the nearest `bases=` ancestor's member of `sid`'s name that is in `mapped`,
        breadth first, or None (C55 (2))"""
        s = self.surface[sid]
        level, seen = list(self.bases.get(self.owner(sid), ())), set()
        while level:
            hits = sorted(m for b in level if (m := self.members.get((b, s.member.lower()))) in mapped)
            if hits:
                return hits[0]
            seen |= set(level)
            level = [b2 for b in level for b2 in self.bases.get(b, ()) if b2 not in seen]
        return None


def _labels(entry):
    return {(lab["role"], lab["facet"]) for lab in labels_of(entry)}


def check_entries(doc, surface):
    """C55: validate.py's language hook. (1) every `bases=` target is a surface id and
    no `bases=` chain is a cycle; (2) a mapped method or property whose nearest mapped
    `bases=` ancestor's member of the same name has other labels needs `differs:`.
    One error string per refusal; validate exits 1. Ids not in the surface were
    reported by validate already and are skipped."""
    idx = Index(surface)
    errs = []
    by_api = {e["api"]: e for e in doc["entries"]}
    for i, ent in enumerate(doc["entries"]):
        api = ent["api"]
        if api not in surface or surface[api].kind not in MEMBER_KINDS or "differs" in ent:
            continue
        parent = idx.parent(api, by_api)
        if parent and _labels(by_api[parent]) != _labels(ent):
            mine = ", ".join(f"{r}/{f}" for r, f in sorted(_labels(ent)))
            theirs = ", ".join(f"{r}/{f}" for r, f in sorted(_labels(by_api[parent])))
            errs.append(f"entries[{i}] {api}: overrides {parent} ({theirs}) with other labels ({mine}); "
                        "carry the parent's labels or give a `differs:` reason (C55 (2))")
    for sid, bases in sorted(idx.bases.items()):
        for b in bases:
            if b not in surface:
                errs.append(f"{sid}: bases={b} is not a surface id (C55 (1))")
        seen, todo = set(), list(bases)
        while todo:
            b = todo.pop()
            if b == sid:
                errs.append(f"{sid}: its bases= chain is a cycle (C55 (1))")
                break
            if b not in seen:
                seen.add(b)
                todo.extend(idx.bases.get(b, ()))
    for url in idx.stream_names():
        if not STREAM.fullmatch(url):
            errs.append(f"stream.{url}: the stream name {url} is outside {STREAM.pattern} (C36, C55 (3))")
    return errs


def qualifier(pkg):
    """PHP code names no module, so every fixture file can hold any item."""
    return pkg


def imports_for(sym, idx):
    """PHP built-ins need no import."""
    return set()


def _function_regex(name):
    return "(?i)^\\\\?" + re.escape(name) + "$"


# ── names written into rule text (C74) ───────────────────────────────────────

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
QNAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\\[A-Za-z_][A-Za-z0-9_]*)*")


def _qname(name, what):
    """`name` as a literal token of rule text: a PHP qualified name of C74's grammar,
    else ValueError (a `$X` would be a metavariable, `...` an ellipsis, C74)"""
    if not QNAME.fullmatch(name):
        raise ValueError(f"{what} {name!r} is outside the PHP name grammar (C74): no literal rule text")
    return name


# ── forms ────────────────────────────────────────────────────────────────────

# a function named by a PHP keyword (8.5's clone): the engine refuses the pattern `\clone(...)`,
# so the literal form writes its unqualified spelling only (C135). 8.4's exit and die were here
# too; since C139 they never reach the literal form (EXIT, _function)
UNQUALIFIED_ONLY = ("clone",)

# PHP's `die` is `exit`, and the engine reads both as one construct. Its literal pattern
# `exit(...)` skips a file that never holds the text `exit`, so a die-only file got no point;
# `$F(...)` with this regex has no such prefilter and matches `exit`, `die`, with or without
# `(...)`. language.exit and the Core.exit function row take it whatever FORMS says (C139)
EXIT = {"patterns": [{"pattern": "$F(...)"}, {"metavariable-regex": {"metavariable": "$F", "regex": "(?i)^exit$"}}]}


def _qualified_spelling(name):
    """whether the literal function form also writes `\\name(...)` (C135)"""
    return name.lower() not in UNQUALIFIED_ONLY


def _function(sym):
    """item 1: `$F(...)` + the name regex, or (FORMS function literal, C46) `f(...)`
    and `\\f(...)`, which the engine matches in any letter case (probe-1 §1); `exit`,
    `clone` gets `f(...)` only (C135). `exit` takes EXIT and `die` is refused (C139)"""
    if sym.name.lower() == "die":
        raise ValueError(f"{sym.id}: the engine reads `die` as `exit`, so no rule can tell the two apart; "
                         "map language.exit or Core.exit, which match both (C139)")
    if sym.name.lower() == "exit":
        return EXIT
    if FORMS["function"] == "literal":
        name = _qname(sym.name, f"{sym.id}: function")
        both = [{"pattern": f"{name}(...)"}] + ([{"pattern": f"\\{name}(...)"}] if _qualified_spelling(name) else [])
        return {"pattern-either": both}
    return {"pattern-either": [{"patterns": [
        {"pattern": "$F(...)"},
        {"metavariable-regex": {"metavariable": "$F", "regex": _function_regex(sym.name)}}]}]}


# every assignment operator, each its own branch: `$L += $R` matches no other (probe-2 §2)
ASSIGN_OPS = ("=", "= &", ".=", "+=", "-=", "*=", "/=", "%=", "**=", "|=", "&=", "^=", "<<=", ">>=", "??=")
VARIABLE = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*")


def _variable(sym):
    """item 2: a superglobal or predefined variable, read (C41, C63): `$V` with the name
    regex, not inside a write target (each assignment operator, destructuring, focused on
    `$L`) nor `unset(...);`, unless it sits in an index or a dynamic property name, which
    is a read anywhere (C41). `++`/`--` are reads (probe-2 §2, rule all-sg)"""
    if not VARIABLE.fullmatch(sym.name):
        raise ValueError(f"{sym.id}: variable {sym.name!r} is outside $[A-Za-z_][A-Za-z0-9_]*")
    writes = [{"pattern": f"$L {op}$R" if op.endswith("&") else f"$L {op} $R"} for op in ASSIGN_OPS]
    writes.append({"pattern": "[..., $L, ...] = $R"})
    name = {"metavariable-regex": {"metavariable": "$V", "regex": "^" + re.escape(sym.name) + "$"}}
    # C41: a line that writes and reads keeps its read. An index, or a dynamic property
    # name, is read wherever it sits, in a write target or an unset argument too
    # (slice-2 review: `$c[$_GET['k']] = 1`, `$this->{$_POST['f']} = 1`, `unset($c[$_GET['k']])`)
    read_in = [{"patterns": [{"pattern": shape}, {"focus-metavariable": "$I"}]}
               for shape in ("$Z[$I]", "$Z->{$I}")]
    return {"pattern-either": [
        {"patterns": [
            {"pattern": "$V"}, name,
            {"pattern-not-inside": {"patterns": [{"pattern-either": writes}, {"focus-metavariable": "$L"}]}},
            {"pattern-not-inside": "unset(...);"}]},
        {"patterns": [{"pattern": "$V"}, name, {"pattern-inside": {"pattern-either": read_in}}]}]}


# an operand that is a single- or double-quoted string with no interpolation (C81)
_PLAIN = {"metavariable-pattern": {"metavariable": "$X", "patterns": [{"pattern-not": '"..."'}]}}


def _construct(sym, idx):
    """item 4: the language constructs (C41, C61, C63, C81; probe-1 §6, probe-2 §1, §3,
    probe-6 §1)"""
    name = sym.name
    if name in ("echo", "print"):
        # a site when some operand is not a plain string literal; with constant propagation
        # off, so a variable or constant holding a literal is a site too (C81)
        shape = "echo ..., $X, ...;" if name == "echo" else "print $X"
        return {"options": {"constant_propagation": False}, "patterns": [{"pattern": shape}, _PLAIN]}
    if name in INCLUDES:
        if idx.skip_literal.get(sym.id) == (0,):
            # C61, C83: a point only when the operand holds a dynamic part (probe-2 §3 `dynamic`)
            return {"patterns": [{"pattern": f"{name} $X"}, {"metavariable-pattern": {"metavariable": "$X", "pattern-either": [
                {"patterns": [{"pattern": "$V"}, {"metavariable-regex": {"metavariable": "$V", "regex": "^\\$"}}]},
                {"patterns": [{"pattern": "$F(...)"},
                              {"metavariable-regex": {"metavariable": "$F", "regex": "(?i)^(?!\\\\?dirname$)"}}]},
                {"pattern": "$C::$M(...)"},
                {"pattern": "$O->$M(...)"}]}}]}
        return {"pattern": f"{name} $X"}
    if name == "eval":
        return {"pattern": "eval(...)"}
    if name == "backtick":
        return {"pattern": "`...`"}
    if name == "exit":
        return EXIT                               # exit and die alike, with or without (...) (C139; probe-1 §6)
    raise ValueError(f"{sym.id}: construct {name!r} has no PHP form")


def _method_tail(name, form=None):
    """a call of method `name` on a receiver: `$M` + `(?i)^name$`, as PHP folds method
    names' case (C65), or (FORMS method literal, C46) the name written, which loses
    other letter cases. `form` overrides FORMS["method"]: the overlay passes "regex" (C138)"""
    if (form or FORMS["method"]) == "literal":
        lit = _name(name, "method")
        return lambda recv: ({"pattern": f"{recv}->{lit}(...)"}, [])
    rx = {"metavariable-regex": {"metavariable": "$M", "regex": "(?i)^" + re.escape(name) + "$"}}
    return lambda recv: ({"pattern": f"{recv}->$M(...)"}, [rx])


def _property_tail(name):
    """a read or write of property `name` on a receiver; property names keep their case"""
    rx = {"metavariable-regex": {"metavariable": "$N", "regex": "^" + re.escape(name) + "$"}}
    return lambda recv: ({"pattern": f"{recv}->$N"}, [rx])


def _name(name, what):
    if not NAME.fullmatch(name):
        raise ValueError(f"{what} {name!r} is outside the PHP name grammar (C74): no literal rule text")
    return name


def _qualified(mv, classes):
    """a `\\T` spelling of any of `classes`, in any letter case, on metavariable `mv`: the
    engine matches a qualified literal (`new \\T`, `\\T::m`, `extends \\T`, `catch (\\T`)
    case-sensitively, while PHP folds class names' case (slice-2 adversarial B4)"""
    return {"metavariable-regex": {"metavariable": mv, "regex": _alt(classes, "\\\\")}}


def _types(classes):
    return [c for name in classes for c in (name, "\\" + name)]


def _receivers(tail, cids, idx, via):
    """the receiver forms of item 3 for one member tail, over `cids` (the bases= closure).
    typed: a parameter or a local the engine types (`metavariable-type`, `T` and `\\T`,
    probe-1 §3), a typed or promoted property, static ones through `self::`/`static::`
    (C64, probe-2 §4), a catch parameter (probe-1 §3); ctor: a chained constructor, a
    local a constructor initialised (`$S = new T(...); ... $S->m()`, C24 (3)), and the
    result of a surface function or method returning one of the classes, assigned or
    chained (probe-1 §3)"""
    names = [_qname(idx.surface[c].name, "class") for c in cids]
    pat, conds = tail("$X")                   # the tail's conditions do not depend on the receiver
    at = lambda recv: tail(recv)[0]           # noqa: E731
    out = []
    if "typed" in via:
        out.append({"patterns": [pat, *conds,
                                 {"metavariable-type": {"metavariable": "$X", "types": _types(names)}}]})
        # C64: a literal type branch (aliases resolve) and one regex branch over ?T, \T, ?\T, and
        # the union of T with null either way round, spaces allowed (`T|null`, `null | T`)
        alt = "(?i)^(?:\\?|null\\s*\\|\\s*)?\\\\?(?:" + "|".join(re.escape(c) for c in names) + ")(?:\\s*\\|\\s*null)?$"
        regex = {"metavariable-regex": {"metavariable": "$T", "regex": alt}}
        same = {"metavariable-comparison": {"comparison": 'str($P) == f"${$Q}"'}}
        for static in ("", "static "):
            lit = [{"pattern-inside": f"{kw} $C {{ ... {static}{c} $P; ... }}"} for c in names for kw in ("class", "trait")]
            rxs = [{"pattern-inside": f"{kw} $C {{ ... {static}$T $P; ... }}"} for kw in ("class", "trait")]
            # an initialiser, or a promoted parameter's default (slice-2 adversarial B1): the engine
            # matches `$T $P = $I0;` only with a modifier written, so one branch per modifier, on
            # the regex branch alone (it covers ?T, \T, T|null and null|T; a literal one per class would
            # multiply by the bases= closure)
            for mod in ("private ", "protected ", "public ") + (() if static else ("var ",)):
                rxs += [{"pattern-inside": f"{kw} $C {{ ... {mod}{static}$T $P = $I0; ... }}"} for kw in ("class", "trait")]
            if static:
                use = [{"pattern-either": [at("self::$P"), at("static::$P")]}, *conds]
            else:
                use = [at("$this->$Q"), same, *conds]
            out.append({"patterns": [{"pattern-either": lit}, *use]})
            out.append({"patterns": [{"pattern-either": rxs}, regex, *use]})
        # a parameter typed `\\T`, `?\\T`, `\\T|null` or `null|\\T` in any letter case, by value or by
        # reference, which metavariable-type misses (B4)
        params = [s.replace("$T $X", p) for p in ("$T $X", "$T &$X")       # by value or by reference
                  for s in ("function $F(..., $T $X, ...) { ... }", "function (..., $T $X, ...) { ... }",
                            "fn(..., $T $X, ...) => $B")]
        out.append({"patterns": [{"pattern-either": [{"pattern-inside": s} for s in params]}, pat, *conds,
                                 {"metavariable-regex": {"metavariable": "$T", "regex":
                                     "(?i)^(?:\\?|null\\s*\\|\\s*)?\\\\(?:" + "|".join(re.escape(c) for c in sorted(names))
                                     + ")(?:\\s*\\|\\s*null)?$"}}]})
        # a catch parameter, with or without a finally clause (slice-2 adversarial B2): the
        # literal unqualified T, through which a `use` alias resolves (probe-2 §4, §6), and the
        # type as $K with a case-insensitive regex, as a qualified literal is case-sensitive (B4)
        fins = ("", " finally { ... }")
        literal = [{"pattern-inside": f"try {{ ... }} catch ({c} $E) {{ ... }}{fin}"} for c in names for fin in fins]
        out.append({"patterns": [{"pattern-either": literal}, at("$E"), *conds]})
        catches = [{"pattern-inside": "try { ... } catch ($K $E) { ... }" + fin} for fin in fins]
        # $K binds a union catch's whole text (`A | \\T`, over lines too), so T may be any member
        member = "(?is)^(?:.*\\|)?\\s*\\\\?(?:" + "|".join(re.escape(c) for c in sorted(names)) + ")\\s*(?:\\|.*)?$"
        out.append({"patterns": [{"pattern-either": catches}, {"metavariable-regex": {"metavariable": "$K", "regex": member}},
                                 at("$E"), *conds]})
    if "ctor" in via:
        out.append({"patterns": [{"pattern-either": [at(f"(new {c}(...))") for c in names]}, *conds]})
        out.append({"patterns": [at("(new $K(...))"), _qualified("$K", names), *conds]})
        # C24 (3): a local the constructor initialised (a pattern, so a typed parameter stays typed-only)
        out.append({"patterns": [{"pattern-either": [{"pattern-inside": f"$S = new {c}(...);\n..."} for c in names]},
                                 at("$S"), *conds]})
        out.append({"patterns": [{"pattern-inside": "$S = new $K(...);\n..."}, _qualified("$K", names), at("$S"), *conds]})
        made = sorted({p for c in cids for p in idx.producers.get(c, ())})
        funcs = sorted({idx.surface[p].name for p in made if idx.surface[p].kind == "function"})
        if funcs:
            out.append({"patterns": [
                {"pattern-either": [{"patterns": [{"pattern-inside": "$S = $G(...);\n..."}, at("$S")]},
                                    at("$G(...)")]},
                {"metavariable-regex": {"metavariable": "$G",
                                        "regex": "(?i)^\\\\?(?:" + "|".join(re.escape(f) for f in funcs) + ")$"}},
                *conds]})
        by_owner = {}                         # a producer method's receiver types -> its names
        for p in made:
            s = idx.surface[p]
            if s.kind == "method":
                owners = tuple(_qname(idx.surface[c].name, "class") for c in idx.subclasses(idx.owner(p), s.member))
                by_owner.setdefault(owners, set()).add(s.member)
        for owners, made_by in sorted(by_owner.items()):
            out.append({"patterns": [
                {"pattern-either": [{"patterns": [{"pattern-inside": "$S = $D->$H(...);\n..."}, at("$S")]},
                                    at("$D->$H(...)")]},
                {"metavariable-type": {"metavariable": "$D", "types": _types(owners)}},
                {"metavariable-regex": {"metavariable": "$H",
                                        "regex": "(?i)^(?:" + "|".join(re.escape(n) for n in sorted(made_by)) + ")$"}},
                *conds]})
    return out


def _member(sym, idx, via):
    """item 3: a method or property, through every receiver form over the bases=
    closure (C44, C84), plus, for a method, the static `T::m`/`\\T::m` calls and
    `parent::m` inside a direct or same-file indirect subclass (C64, probe-2 §6). A
    merged method row (C124: a method and a property of one name, `also=property`) gets
    the property form as well"""
    cids = idx.subclasses(idx.owner(sym.id), sym.member)
    if sym.kind == "property":
        return {"pattern-either": _receivers(_property_tail(sym.member), cids, idx, via)}
    tail = _method_tail(sym.member)
    out = _receivers(tail, cids, idx, via)
    if "property" in idx.detail[sym.id].get("also", ()):
        out += _receivers(_property_tail(sym.member), cids, idx, via)
    names = [_qname(idx.surface[c].name, "class") for c in cids]
    pat, conds = tail("$Y")
    call = pat["pattern"][len("$Y->"):]
    out.append({"patterns": [{"pattern-either": [{"pattern": f"{c}::{call}"} for c in names]}, *conds]})
    out.append({"patterns": [{"pattern": f"$K::{call}"}, _qualified("$K", names), *conds]})
    parents = [{"pattern-inside": f"class $K extends {c} {{ ... }}"} for c in names]
    parents += [{"pattern-inside": f"class $A extends {c} {{ ... }}\n...\nclass $K extends $A {{ ... }}"} for c in names]
    out.append({"patterns": [{"pattern-either": parents}, {"pattern": f"parent::{call}"}, *conds]})
    qualified = [{"pattern-inside": "class $K extends $C { ... }"},
                 {"pattern-inside": "class $A extends $C { ... }\n...\nclass $K extends $A { ... }"}]
    out.append({"patterns": [{"pattern-either": qualified}, _qualified("$C", names), {"pattern": f"parent::{call}"}, *conds]})
    return {"pattern-either": out}


# probe-6 §2's first-statement guard (C71, C80, C85): from \A, the open tag, whitespace,
# comments and declare(...); then `namespace <name>` with `;` or `{`, no braced global
# `namespace {` block, and no `use` naming the class within 4,096 characters. The `use`
# may sit anywhere (after code or a comment on its line, `use/**/T`, a second `use` on a
# line): any word `use` followed by the class name counts, which over-reports only
# (slice-2 review; probe-6's form required `use` at a line start). Anchored at \A, so it
# is tried once per file; every repetition outside the two whole-file lookaheads is
# possessive or bounded (C72, C85)
_GUARD = (r"(?smi)\A<\?php(?:\s++|/\*.*?\*/|//[^\n]*+|#(?!\[)[^\n]*+|declare\s*+\([^)]{0,256}\)\s*+;)*+"
          r"namespace\s++[A-Za-z_\\][A-Za-z0-9_\\]{0,256}+\s*+[;{](?!.*?\bnamespace\s*+\{)"
          r"(?!.*?\buse\b[^;]{0,4096}?\b{NAME}\b).*\z")


def check_guard(rx):
    r"""C72's shape check on a guard regex the generator would emit: ValueError unless it
    is anchored at \A, its `use` clause is bounded, and no whitespace repetition can
    backtrack (a `\s*`/`\s+` that is not possessive, or `^\s`)"""
    if not rx.startswith("(?smi)\\A") or "[^;]{0,4096}?" not in rx:
        raise ValueError(f"guard {rx[:40]!r}…: not anchored at \\A with a bounded use clause (C72, C85)")
    if re.search(r"\\s[*+](?!\+)", rx) or "^\\s" in rx:
        raise ValueError(f"guard {rx[:40]!r}…: a whitespace repetition that is not possessive (C72)")
    return rx


def _guard(name):
    """the p1 guard for class `name`: PHP resolves an unqualified name's first segment
    through `use`, so the `use` clause looks for that segment"""
    return check_guard(_GUARD.replace("{NAME}", re.escape(name.split("\\")[0])))


def _class(sym):
    """item 3, classes (C80): `new T(...)`, `new class(...) extends T`, and a declared
    `class $K extends T`, unqualified and qualified. Only the unqualified branches carry
    the p1 guard (FORMS guards), which drops them in a namespaced file that does not
    import T, where PHP resolves the name into that namespace"""
    name = _qname(sym.name, f"{sym.id}: class")
    ext = lambda rx: [{"pattern": "class $K extends $C { ... }"},  # noqa: E731
                      {"metavariable-regex": {"metavariable": "$C", "regex": rx}}]
    plain = [[{"pattern": f"new {name}(...)"}], [{"pattern": f"new class(...) extends {name} {{ ... }}"}],
             ext("(?i)^" + re.escape(name) + "$")]
    full = [[{"pattern": "new $K(...)"}, _qualified("$K", [name])],
            [{"pattern": "new class(...) extends $C { ... }"}, _qualified("$C", [name])],
            ext("(?i)^\\\\" + re.escape(name) + "$")]
    guard = [{"pattern-not-regex": _guard(name)}] if FORMS["guards"] else []
    return {"pattern-either": [{"patterns": b + guard} for b in plain] + [{"patterns": b} for b in full]}


def _alt(names, prefix=""):
    return "(?i)^" + prefix + "(?:" + "|".join(re.escape(n) for n in sorted(names)) + ")$"


def _stream(sym, idx):
    """item 5: a constant at a `path=` argument whose value starts with the URL, in any
    case, and with none of the longer stream rows that start with it (C18, C62, C90),
    through the engine's constant propagation: a literal, heredoc or nowdoc, a local
    holding one, a top-level `const`, a `self::` constant, and `.` of these. The callee
    is a `path=` function by name, a `path=` method by name on any receiver or class,
    the constructor of a class (and its bases= subclasses that inherit it) whose
    `__construct` has `path=`, or the operand of `include`, `include_once`, `require`
    or `require_once` (C18, C45). A named argument of such a callee counts whatever its name
    (paths.tsv has no parameter names)"""
    url = sym.id[len("stream."):]
    if not STREAM.fullmatch(url):
        raise ValueError(f"{sym.id}: the stream name {url!r} is outside {STREAM.pattern} (C36)")
    longer = sorted(u[len(url):] for u in idx.stream_names() if u != url and u.lower().startswith(url.lower()))
    rx = "(?i)^" + re.escape(url) + "".join(f"(?!{re.escape(rest)})" for rest in longer)
    funcs, methods, ctors = {}, {}, {}       # argument index -> callee names
    for sid in sorted(idx.detail):
        s = idx.surface[sid]
        for i in idx.detail[sid].get("path", ()):
            i = int(i)
            if s.kind == "function":
                funcs.setdefault(i, set()).add(s.name)
            elif s.kind == "method" and s.member.lower() == "__construct":
                ctors.setdefault(i, set()).update(idx.surface[c].name for c in idx.subclasses(idx.owner(sid), s.member))
            elif s.kind == "method":
                methods.setdefault(i, set()).add(s.member)
    if not (funcs or methods or ctors):
        raise ValueError(f"{sym.id}: the surface has no path= row to put a stream at (C45)")
    arg = lambda i: "".join(f"$A{k}, " for k in range(i)) + '"$S", ...'  # noqa: E731
    out = []
    for i, names in sorted(funcs.items()):
        out.append({"patterns": [{"pattern": f"$F({arg(i)})"},
                                 {"metavariable-regex": {"metavariable": "$F", "regex": _alt(names, "\\\\?")}}]})
    for i, names in sorted(methods.items()):
        out.append({"patterns": [{"pattern-either": [{"pattern": f"$X->$M({arg(i)})"}, {"pattern": f"$K::$M({arg(i)})"}]},
                                 {"metavariable-regex": {"metavariable": "$M", "regex": _alt(names)}}]})
    for i, names in sorted(ctors.items()):
        out.append({"patterns": [{"pattern": f"new $K({arg(i)})"},
                                 {"metavariable-regex": {"metavariable": "$K", "regex": _alt(names, "\\\\?")}}]})
    out += [{"pattern": f'{kw} "$S"'} for kw in INCLUDES]   # C45: include/require take a stream at their operand
    # a named argument (slice-2 adversarial B3): paths.tsv gives argument indexes, not parameter
    # names, so any named argument of a path= callee counts (an over-report, never a miss)
    named = '..., $N: "$S", ...'
    if funcs:
        out.append({"patterns": [{"pattern": f"$F({named})"}, {"metavariable-regex": {
            "metavariable": "$F", "regex": _alt(set().union(*funcs.values()), "\\\\?")}}]})
    if methods:
        out.append({"patterns": [{"pattern-either": [{"pattern": f"$X->$M({named})"}, {"pattern": f"$K::$M({named})"}]},
                                 {"metavariable-regex": {"metavariable": "$M", "regex": _alt(set().union(*methods.values()))}}]})
    if ctors:
        out.append({"patterns": [{"pattern": f"new $K({named})"}, {"metavariable-regex": {
            "metavariable": "$K", "regex": _alt(set().union(*ctors.values()), "\\\\?")}}]})
    return {"patterns": [{"pattern-either": out}, {"metavariable-regex": {"metavariable": "$S", "regex": rx}}]}


def matching(sym, labels, idx, via=VIA):
    """the rule body for one (item, label)"""
    if sym.kind == "function":
        return _function(sym)
    if sym.kind == "variable":
        return _variable(sym)
    if sym.kind == "construct":
        return _construct(sym, idx)
    if sym.kind in MEMBER_KINDS:
        return _member(sym, idx, via)
    if sym.kind == "class":
        return _class(sym)
    if sym.kind == "stream":
        return _stream(sym, idx)
    raise ValueError(f"{sym.id}: kind {sym.kind} has no PHP form")


# ── synthesized fixtures ─────────────────────────────────────────────────────

def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None):
    """Fixture material for one (item, label): each body becomes its own function,
    so every point has an anchor. Positives per spelling, and look-alikes the
    rule must not match."""
    if sym.kind == "function" and sym.name.lower() == "exit":
        return [[("exit(1);", {sym.id}, False)], [("die(1);", {sym.id}, False)],
                [("$o = null;", None, False), ("$o->exit('a');", set(), True)]], []
    if sym.kind == "function":
        name = sym.name
        qualified = FORMS["function"] != "literal" or _qualified_spelling(name)
        return [[(f"{name}('a');", {sym.id}, False)],
                *([[(f"\\{name}('a');", {sym.id}, False)]] if qualified else []),
                [("$o = null;", None, False), (f"$o->{name}('a');", set(), True)],
                [(f"$c = '{name}';", None, False), ("$c('a');", set(), True)]], []
    if sym.kind == "variable":
        return [[(f"$v = {sym.name};", {sym.id}, False)],
                [(f"{sym.name} = null;", set(), True)]], []
    if sym.kind in MEMBER_KINDS:
        cls = idx.surface[idx.owner(sym.id)].name
        m = sym.member
        merged = sym.kind == "method" and "property" in idx.detail[sym.id].get("also", ())
        use = ((lambda r, n=m: f"$v = {r}->{n};") if sym.kind == "property"
               else (lambda r, n=m: f"{r}->{n}('a');"))
        other = m.swapcase() if sym.kind == "method" and FORMS["method"] == "regex" else m
        bodies = []
        if "typed" in via:
            bodies += [[(f"$f = function ({cls} $x) {{ {use('$x')} }};", {sym.id}, False)],
                       [(f"$f = function (\\{cls} $x) {{ {use('$x', other)} }};", {sym.id}, False)],
                       [(f"$f = function (Unrelated_q7 $x) {{ {use('$x')} }};", set(), True)]]
            if merged:
                bodies.append([(f"$f = function ({cls} $x) {{ $v = $x->{m}; }};", {sym.id}, False)])
        if "ctor" in via:
            bodies.append([(use(f"(new {cls}('a'))"), {sym.id}, False)])
        return bodies, []
    if sym.kind == "class":
        return [[(f"$o = new {sym.name}('a');", {sym.id}, False)],
                [(f"$o = new \\{sym.name}('a');", {sym.id}, False)],
                [(f"$o = new class('a') extends {sym.name} {{}};", {sym.id}, False)],
                [("$o = new Unrelated_q7('a');", set(), True)]], []
    if sym.kind == "stream":
        url = sym.id[len("stream."):]
        fn = _stream_function(idx)
        return [[(f"$h = {fn}('{url}');", {sym.id}, False)],
                [(f"$h = {fn}('{url.upper()}');", {sym.id}, False)],
                [(f"$h = unrelated_q7('{url}');", set(), True)]], []
    if sym.kind == "construct" and sym.name in INCLUDES:
        bodies = [[(f"{sym.name} $v;", {sym.id}, False)], [(f"{sym.name} $v . '.php';", {sym.id}, False)]]
        literal = [(f"{sym.name} 'a.php';", sym.id in idx.skip_literal),
                   (f"{sym.name} __DIR__ . '/a.php';", sym.id in idx.skip_literal)]
        return bodies + [[(line, set(), True)] if skip else [(line, {sym.id}, False)] for line, skip in literal], []
    if sym.kind == "construct" and sym.name == "exit":
        return [[("exit(1);", {sym.id}, False)], [("die(1);", {sym.id}, False)]], []
    if sym.kind == "construct" and sym.name in ("eval", "backtick"):
        line = {"eval": "eval($v);", "backtick": "$o = `ls $v`;"}[sym.name]
        return [[(line, {sym.id}, False)]], []
    if sym.kind == "construct" and sym.name in ("echo", "print"):
        return [[(f"{sym.name} $v;", {sym.id}, False)],
                [(f"{sym.name} 'a$v' . \"b\";", {sym.id}, False)],
                [(f"{sym.name} 'lit';", set(), True)],
                [(f"{sym.name} \"lit\";", set(), True)]], []
    raise ValueError(f"{sym.id}: kind {sym.kind} has no PHP form")


def _stream_function(idx):
    """the function synth calls with a stream URL: `fopen` if the surface has it with
    path=0, else the first such function"""
    firsts = sorted(idx.surface[s].name for s, d in idx.detail.items()
                    if idx.surface[s].kind == "function" and "0" in d.get("path", ()))
    if not firsts:
        raise ValueError("the surface has no function with path=0 to write a stream fixture on")
    return "fopen" if "fopen" in firsts else firsts[0]


def by_name(items):
    """the role's entries as (sym, via), which name_hits reads; items: [(rule_id, sym, labels, via)]"""
    return [(sym, via) for _, sym, _, via in items]


def name_hits(by, need, file_imports, body, line, idx, write):
    """Apis in `by` whose rule also matches this synthesized fixture line, read from the
    line shapes synth writes: a call whose callee is a function's name, in any case,
    with or without a leading `\\`."""
    out = set()
    for sym, via in by:
        if (sym.kind == "function" and sym.name.lower() == "exit") or (sym.kind == "construct" and sym.name == "exit"):
            if re.search(r"(?i)(?<![\w$>:\\'\"])(?:exit|die)\b", line):     # EXIT: both spellings (C139)
                out.add(sym.id)
        elif sym.kind == "function":
            if re.search(r"(?i)(?<![\w$>:\\])(?<!new )\\?" + re.escape(sym.name) + r"\s*\(", line):
                out.add(sym.id)
        elif sym.kind in MEMBER_KINDS:
            names = {idx.surface[c].name.lower() for c in idx.subclasses(idx.owner(sym.id), sym.member)}
            merged = sym.kind == "method" and "property" in idx.detail[sym.id].get("also", ())
            for form, rx in (("typed", r"function \(\\?([\w\\]+) \$x\) \{ (?:\$v = )?\$x->(\w+)(\(?)"),
                             ("ctor", r"\(new \\?([\w\\]+)\('a'\)\)->(\w+)(\(?)")):
                for cls, m, call in re.findall(rx, line):
                    if form not in via or cls.lower() not in names:
                        continue
                    if sym.kind == "property" or (merged and m == sym.member):
                        hit = m == sym.member              # a property's name keeps its case
                    else:
                        hit = bool(call) and (m.lower() == sym.member.lower() if FORMS["method"] == "regex"
                                              else m == sym.member)
                    if hit:
                        out.add(sym.id)
        elif sym.kind == "class":
            for cls in re.findall(r"(?:\bnew|\bextends) \\?([\w\\]+)", line):
                if cls.lower() == sym.name.lower():
                    out.add(sym.id)
        elif sym.kind == "stream":
            url = sym.id[len("stream."):]
            longer = [u for u in idx.stream_names() if u != url and u.lower().startswith(url.lower())]
            firsts = {idx.surface[s].name.lower() for s, d in idx.detail.items()
                      if idx.surface[s].kind == "function" and "0" in d.get("path", ())}
            for fn, arg in re.findall(r"(?<![\w$>:\\])\\?(\w+)\('([^']*)'", line):
                if (fn.lower() in firsts and arg.lower().startswith(url.lower())
                        and not any(arg.lower().startswith(u.lower()) for u in longer)):
                    out.add(sym.id)
        elif sym.kind == "construct" and sym.name in INCLUDES:
            m = re.match(sym.name + r" (.*);$", line)
            if m and (sym.id not in idx.skip_literal or "$" in m.group(1)):
                out.add(sym.id)
        elif sym.kind == "construct" and sym.name == "eval":
            if re.search(r"(?<![\w$>:\\])" + sym.name + r"\(", line):
                out.add(sym.id)
        elif sym.kind == "construct" and sym.name == "backtick":
            if "`" in line:
                out.add(sym.id)
        elif sym.kind == "construct" and sym.name in ("echo", "print"):
            m = re.match(sym.name + r" (.*);$", line)
            if m and not re.fullmatch(r"'[^'\\]*'|\"[^\"$\\]*\"", m.group(1)):
                out.add(sym.id)
        elif sym.kind == "variable":
            # a read: the name not followed by an assignment operator (synth writes `$V = …`)
            if re.search(re.escape(sym.name) + r"(?![\w\[])(?!\s*=[^=])", line):
                out.add(sym.id)
    return out


def render(imports, items, rid_by_api):
    """PHP source for one fixture file.
    items: [(rule_id, bodies, decls)]; rid_by_api: api -> rule ids in this role file."""
    out = ["<?php", "// GENERATED by build/generate.py — do not edit"]

    def ann(hits):
        ids = sorted({r for a in hits for r in rid_by_api.get(a, [])})
        return f"// ruleid: {', '.join(ids)}" if ids else None

    fn = 0
    for rid, bodies, _ in items:
        for body in bodies:
            fn += 1
            out += ["", f"function _f{fn}()", "{"]
            for line, hits, is_decoy in body:
                a = hits and ann(hits)
                if a:
                    out.append("    " + a)
                if is_decoy:
                    out.append(f"    // ok: {rid}")
                out.append("    " + line)
            out.append("}")
    return "\n".join(out)
