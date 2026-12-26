#!/usr/bin/env python3
"""
Validate maps against schema/map.schema.json, schema/roles.yaml and the surface.

    python3 build/validate.py [maps/go.yaml ...]      # default: every maps/*.yaml

Every error names the offending entry. Exit 1 on any error.
"""
import importlib, json, sys
import jsonschema
import yaml
from common import (ROOT, glob_covers, load_map, load_roles, load_surface, labels_of, parse_callback,
                    surface_header)

SCHEMA = json.loads((ROOT / "schema" / "map.schema.json").read_text())


def validate(path):
    errs = []
    try:
        doc = load_map(path)
    except yaml.YAMLError as e:
        return [f"not valid YAML: {e}".replace("\n", " ")]
    v = jsonschema.Draft202012Validator(SCHEMA)
    for e in sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in e.absolute_path)
        api = None
        if len(e.absolute_path) >= 2 and e.absolute_path[0] == "entries":
            api = (doc["entries"][e.absolute_path[1]] or {}).get("api")
        errs.append(f"schema: {where}{f' ({api})' if api else ''}: {e.message}")
    if errs:                                   # structure broken: stop before semantics
        return errs

    roles = load_roles()["roles"]
    lg = importlib.import_module(f"lang.{doc['lang']}")
    surface = load_surface(doc["surface"])
    packages = surface_header(doc["surface"])[1]      # None for Go
    seen = set()
    for i, ent in enumerate(doc["entries"]):
        api = ent["api"]
        tag = f"entries[{i}] {api}"
        if api in seen:
            errs.append(f"{tag}: duplicate entry — merge roles into one `roles:` list")
        seen.add(api)
        if api not in surface:
            errs.append(f"{tag}: not in surface {doc['surface']}")
        for v in ent.get("via", ()):
            if v not in lg.VIA_ENUM:
                errs.append(f"entries[{i}]: via {v} not valid for {doc['lang']}")
        if "match" in ent and not ent.get("tricky"):
            errs.append(f"{tag}: `match:` override requires `tricky: true` (it needs a hand-written fixture)")
        pairs = set()
        for lab in labels_of(ent):
            r, f = lab["role"], lab["facet"]
            if r not in roles:
                errs.append(f"{tag}: unknown role {r!r} (roles are closed: {', '.join(roles)})")
            elif f not in roles[r]["facets"]:
                errs.append(f"{tag}: facet {f!r} is not a facet of role {r!r} "
                            f"(allowed: {', '.join(roles[r]['facets'])})")
            if (r, f) in pairs:
                errs.append(f"{tag}: role/facet {r}/{f} listed twice")
            pairs.add((r, f))
    hook = getattr(lg, "check_entries", None)          # Java: C27(2) override labels
    if hook:
        errs += hook(doc, surface)
    if doc["lang"] == "javascript" and lg.BASE_SURFACE and doc["surface"] != lg.BASE_SURFACE:
        errs += cross_surface(doc, surface, lg)

    for i, ex in enumerate(doc.get("exclusions") or []):
        pat = ex["match"]
        tag = f"exclusions[{i}] {pat}"
        is_glob = any(c in pat for c in "*?[")
        try:
            hits = [s for s, sym in surface.items()
                    if (glob_covers(pat, sym, packages) if is_glob else s == pat)
                    and ("kinds" not in ex or sym.kind in ex["kinds"])]
        except ValueError as e:                # a Python glob spanning modules
            errs.append(f"{tag}: {e}")
            continue
        if not hits:
            errs.append(f"{tag}: matches no surface symbol (stale or mistyped)")
        if not is_glob and pat in seen:
            errs.append(f"{tag}: symbol is both mapped and explicitly excluded")
    return errs


# the map whose surface is the Node surface: an Express inherited entry's parent labels (C67)
NODE_MAP = ROOT / "maps" / "javascript.yaml"


def cross_surface(doc, surface, lg):
    """express-map C17-C19, C25, C67: a JavaScript map whose surface is not the Node
    surface (lg.BASE_SURFACE). The two surfaces share no id (C18); every `bases=`
    target is in one of them and no `bases=` chain is a cycle (C19); every
    `callback=` value parses (common.parse_callback) and names only ids of the two
    surfaces (C17, C25); an entry on an `inherited` row carries the labels of its
    parent, the same member on the nearest ancestor with an entry in the Node map
    (NODE_MAP), or a `differs:` reason (C19, C67, js-map C34 (2))."""
    errs = []
    base = load_surface(lg.BASE_SURFACE)
    for sid in sorted(set(surface) & set(base)):
        errs.append(f"{sid}: in both {doc['surface']} and the Node surface {lg.BASE_SURFACE} (C18)")
    both = {**base, **surface}
    idx = lg.Index(surface, base)
    for sid, sym in sorted(surface.items()):
        try:
            values, _ = lg.parse_detail(sym.detail)
        except ValueError as e:
            errs.append(f"{sid}: {e}")
            continue
        for b in values.get("bases", ()):
            if b not in both:
                errs.append(f"{sid}: bases={b} is in neither surface (C19)")
        seen, todo = set(), list(idx.bases.get(sid, ()))
        while todo:
            b = todo.pop()
            if b == sid:
                errs.append(f"{sid}: its bases= chain is a cycle (C19)")
                break
            if b not in seen:
                seen.add(b)
                todo.extend(idx.bases.get(b, ()))
        if "callback" in values:
            try:
                runs = parse_callback(",".join(values["callback"]))
            except ValueError as e:
                errs.append(f"{sid}: {e} (C17, C25, C62)")
                continue
            for t in sorted({t for r in runs for ts in r.arities.values() for t in ts} - {"-"}):
                if t not in both:
                    errs.append(f"{sid}: callback type {t} is in neither surface (C17)")
    node = {e["api"]: e for e in load_map(NODE_MAP)["entries"]}
    labels = lambda e: {(lab["role"], lab["facet"]) for lab in labels_of(e)}  # noqa: E731
    shown = lambda pairs: ", ".join(f"{r}/{f}" for r, f in sorted(pairs))     # noqa: E731
    for i, ent in enumerate(doc["entries"]):
        api = ent["api"]
        if api not in surface or "differs" in ent or "inherited" not in lg.parse_detail(surface[api].detail)[1]:
            continue
        owner, _, member = api.rpartition(".")
        parent = next((f"{a}.{member}" for a in idx.ancestors(owner)[1:] if f"{a}.{member}" in node), None)
        if parent and labels(node[parent]) != labels(ent):
            errs.append(f"entries[{i}] {api}: inherits {parent} ({shown(labels(node[parent]))}) from the Node map "
                        f"with other labels ({shown(labels(ent))}); carry the parent's labels or give a `differs:` "
                        "reason (C19, C67)")
    return errs


def main():
    paths = sys.argv[1:] or sorted(str(p) for p in (ROOT / "maps").glob("*.yaml"))
    if not paths:
        sys.exit("error: no maps to validate — nothing was checked")
    bad = 0
    for p in paths:
        errs = validate(p)
        for e in errs:
            print(f"{p}: {e}", file=sys.stderr)
        print(f"{p}: {'FAIL' if errs else 'ok'} ({len(errs)} errors)")
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
