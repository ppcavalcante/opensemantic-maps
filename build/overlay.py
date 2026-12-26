#!/usr/bin/env python3
"""
Per-project overlay: map entries -> rules specific to ONE scanned program.

    python3 build/overlay.py --root corpus/caddy <oracle.tsv> maps/go.yaml [...] > overlay.yaml

The map's rules type a receiver only where its type is written in the same file
(ENGINE-NOTES §9). A variable holding a project function's result
(`tlsConfig := cm.TLSConfig()`), a package var declared in another file, or a
struct field declared in another file is invisible to them — about 6% of the
oracle's sites on caddy. The go/types oracle knows those types; it prints them
as `#fact kind pkgdir name owners` lines (tools/oracle/go, "facts"), only for
names whose EVERY use in the package has the same type.

For every map entry whose owner type has facts in a package, this emits one
rule scoped to that package directory, matching the facts' names:

    ident   $N.Member(...)            $N  in the package's idents of that type
    field   $X.$F.Member(...)         $F  in its fields of that type
    method  $X.$M(...).Member(...)    $M  in its single-result methods/funcs

The overlay is a DERIVED artefact of a target, never committed: it lives next to
the scan results. Its rules carry the map rule's labels plus `overlay: true`,
and feed.py drops an overlay point where a map rule already made the same one.
Recall with the overlay is no longer independent of the oracle (the facts come
from it); the map-only number stays the map's own measurement (D21).
"""
import collections, importlib, pathlib, re, sys
import yaml
from common import ROOT, labels_of, load_map, load_surface, name_groups
from generate import _Dumper, rule_id

KINDS = ("ident", "field", "method")


def load_facts(path):
    """-> {(pkgdir, owner): {kind: {names}}}"""
    facts = collections.defaultdict(lambda: collections.defaultdict(set))
    for line in open(path):
        if not line.startswith("#fact\t"):
            continue
        _, kind, pkgdir, name, owners = line.rstrip("\n").split("\t")
        for o in owners.split(","):
            facts[(pkgdir, o)][kind].add(name)
    return facts


def branches(mem, names, write, call, kinds=KINDS):
    """pattern-either branches for one member over one package's facts."""
    tail = f"{mem} = $V" if write else f"{mem}{call}"
    shape = {"ident": ("$N", "$N.{t}"), "field": ("$F", "$X.$F.{t}"),
             "method": ("$M", "$X.$M(...).{t}")}
    out = []
    for kind in kinds:
        if not names.get(kind) or (write and kind == "method"):
            continue                  # `f().x = v` does not assign a stored value
        mv, pat = shape[kind]
        rx = "^(" + "|".join(sorted(re.escape(n) for n in names[kind])) + ")$"
        out.append({"patterns": [{"pattern": pat.format(t=tail)},
                                 {"metavariable-regex": {"metavariable": mv, "regex": rx}}]})
    return out


def kinds_for(via):
    """The map's `via` limits the overlay too. An entry restricted to `typed`
    (net/http.Request's source fields, D17) says a value of the type is only the
    thing we mean where the type is WRITTEN — a handler parameter; a local `req`
    from http.NewRequest is an OUTBOUND request. Identifier facts cannot tell
    the two apart, so such entries get only field and method facts
    (`c.Request.Header` in gin, `c.Request().Header` in echo: inbound)."""
    if "ctor" in via or "var" in via or "import" in via:
        return KINDS
    return ("field", "method")


def scope(pkgdir, root):
    """`paths:` confining a rule to one package directory. Measured (engine
    1.30.0): `/dir/*.go` stays in dir; but a one-component `/*.go` matches at any
    depth, so the root package must exclude each top-level directory by name.
    A scope ending in .go is one file (a name uniform in it but not its package)."""
    if pkgdir.endswith(".go"):                       # file-scoped fact
        if "/" in pkgdir:
            return {"include": [f"/{pkgdir}"]}
        pkgdir, only = ".", pkgdir
    else:
        only = "*.go"
    if pkgdir != ".":
        return {"include": [f"/{pkgdir}/*.go"]}
    subs = sorted(p.name for p in pathlib.Path(root).iterdir() if p.is_dir() and not p.name.startswith("."))
    return {"include": [f"/{only}"], "exclude": [f"/{d}/" for d in subs]}


def build(oracle, map_paths, root):
    facts = load_facts(oracle)
    by_owner = collections.defaultdict(list)          # owner -> [pkgdir]
    for pkgdir, owner in facts:
        by_owner[owner].append(pkgdir)
    rules = []
    for mp in map_paths:
        doc = load_map(mp)
        lg = importlib.import_module(f"lang.{doc['lang']}")
        surface = load_surface(doc["surface"])
        rel = str(pathlib.Path(mp).resolve().relative_to(ROOT))
        groups = name_groups(doc, surface)
        for ent in doc["entries"]:
            if "match" in ent:
                continue              # a hand-scoped entry (fmt.Fprintf): keep its scope
            sym = surface[ent["api"]]
            if sym.kind not in ("method", "imethod", "field"):
                continue
            owner = f"{sym.pkg}.{sym.owner}"
            for lab in labels_of(ent):
                peers = groups.get((sym.pkg, sym.member, lab["role"], lab["facet"]), [sym.id])
                if sym.id != peers[0]:
                    continue          # the group's name rule already matches any receiver
                write = sym.kind == "field" and lab["role"] in lg.WRITE_ROLES
                call = "" if sym.kind == "field" else "(...)"
                base = rule_id(doc["lang"], lab, sym.id)
                for pkgdir in sorted(by_owner.get(owner, ())):
                    br = branches(sym.member, facts[(pkgdir, owner)], write, call,
                                  kinds_for(ent.get("via", lg.VIA)))
                    if not br:
                        continue
                    body = lg.not_assigned(sym, lab, {"pattern-either": br})
                    meta = {"category": "security", "subcategory": ["audit"],
                            "role": lab["role"], "facet": lab["facet"], "api": sym.id,
                            "pkg": sym.pkg, "symbol_kind": sym.kind, "map": rel,
                            "overlay": True, "overlay_pkg": pkgdir}
                    for k in ("args", "returns"):
                        if k in lab:
                            meta[k] = lab[k]
                    slug = re.sub(r"[^A-Za-z0-9]+", "_", pkgdir).strip("_") or "root"
                    rules.append({
                        "id": f"overlay-{base}--{slug}",
                        "message": f"{lab['role']}/{lab['facet']}: {sym.id} (overlay)",
                        "languages": [doc["lang"]], "severity": "INFO",
                        "metadata": meta, "paths": scope(pkgdir, root),
                        **body})
    if not rules:
        sys.exit("error: no overlay rules — the oracle printed no #fact lines for mapped owners")
    print(f"overlay: {len(rules)} rules over {len({r['metadata']['overlay_pkg'] for r in rules})} "
          f"packages", file=sys.stderr)
    return rules


def main():
    args = sys.argv[1:]
    if len(args) < 4 or args[0] != "--root":
        sys.exit(__doc__)
    rules = build(args[2], args[3:], args[1])
    sys.stdout.write("# GENERATED by build/overlay.py from the target's oracle facts — per-project, not committed\n")
    sys.stdout.write(yaml.dump({"rules": rules}, Dumper=_Dumper, sort_keys=False, width=100))


if __name__ == "__main__":
    main()
