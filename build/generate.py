#!/usr/bin/env python3
"""
maps/<lang>.yaml -> rules/<lang>/poi-<role>.yaml + tests/<lang>/generated/poi-<role>/*.<ext>

    python3 build/generate.py                 # every map under maps/
    python3 build/generate.py --check         # fail if rules/ or fixtures are stale

One rule per (entry, role). The api is in the rule id AND the metadata, so a
point still says which API it is if a consumer drops metadata (Opengrep metadata
is per rule; a pattern-either cannot carry a different api per branch — the
reason one-rule-per-facet was abandoned, DECISIONS.md D11).

Fixtures are synthesized in the same pass because only the generator knows which
rules should fire on which line. Entries marked `tricky: true` get none; they
need a hand-written fixture at tests/<lang>/poi-<role>.<ext>. A language may
define `fixture_items(rule_lines)` to cap the entries per fixture file (Java,
java-map C78); Go and Python do not, so theirs are packed as before.
"""
import importlib, pathlib, re, shutil, sys
import yaml
from common import ROOT, labels_of, load_map, load_surface, name_groups

HEADER = "# GENERATED from {map} by build/generate.py — do not edit\n"


class _Dumper(yaml.SafeDumper):
    # A shared sub-pattern (the read-field guard reuses the matching body) would
    # be written as a YAML anchor/alias; Opengrep rejects those in rules.
    def ignore_aliases(self, data):
        return True


# Plain scalars the engine reads as a boolean or null (YAML 1.1's words, which
# PyYAML quotes itself only in part: not y, Y, n, N) or as a number (OCaml's
# float syntax, underscores ignored: inf, NaN, Infinity, _1, _0x1p3), where
# PyYAML writes them plain. A member named so (InflaterInputStream.inf,
# Float16.NaN, Point.y) would otherwise make a pattern the engine refuses
# ("Expected a string value"; probed in java-map slice-7.md).
_ENGINE_WORDS = set("""y Y yes Yes YES n N no No NO true True TRUE false False FALSE
on On ON off Off OFF null Null NULL ~""".split())


def _engine_non_string(s):
    if s in _ENGINE_WORDS:
        return True
    t = s.replace("_", "")
    if not t or t != t.strip():
        return False
    try:
        float(t)                                  # 1, 1., 1e5, inf, nan, infinity (any case)
        return True
    except ValueError:
        pass
    if t.lstrip("+-")[:2].lower() == "0x":
        try:
            float.fromhex(t)                      # 0x1p3
            return True
        except ValueError:
            pass
    return False


def _str(dumper, s):
    style = "|" if "\n" in s else "'" if _engine_non_string(s) else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", s, style=style)


_Dumper.add_representer(str, _str)


def dump_rules(rules):
    """the YAML text of a rule file's `rules:` list"""
    return yaml.dump({"rules": rules}, Dumper=_Dumper, sort_keys=False, width=100,
                     allow_unicode=True)


# the engine's rule-id alphabet (../opengrep src/rule/Rule_ID.ml; php-map evidence/probe-1.md §8):
# one id outside it refuses the whole rule file
RULE_ID = re.compile(r"[A-Za-z0-9._-]+")


def rule_id(lang, lab, api, stem=None):
    """`poi-<stem or lang>-<role>-<facet>--<api>`. `stem` is the map's stem for a
    JavaScript map over a surface other than the base (express-map C45:
    `poi-javascript-ext-express-…`, so two JS maps labelling one api alike keep
    apart); the api's encoding is chosen by the language, never the stem: a
    language module's `rule_id_part` (JavaScript, PHP: ids hold `:`, `%`, `$`,
    `\\`; js-map C62, php-map C23, C50), else `/` -> `_` and `.` -> `-`.
    ValueError, naming the api, when the id leaves the engine's alphabet (C23)"""
    prefix = stem or lang
    enc = getattr(importlib.import_module(f"lang.{lang}"), "rule_id_part", None)
    part = enc(api) if enc else api.replace('/', '_').replace('.', '-')
    rid = f"poi-{prefix}-{lab['role']}-{lab['facet']}--{part}"
    if not RULE_ID.fullmatch(rid):
        raise ValueError(f"{api}: rule id {rid!r} is outside the engine's alphabet [A-Za-z0-9._-]")
    return rid


def build(map_path, out_root=ROOT):
    doc = load_map(map_path)
    lang = doc["lang"]
    lg = importlib.import_module(f"lang.{lang}")
    surface = load_surface(doc["surface"])
    stem = map_path.stem                      # "go", "go-ext-gorilla-mux", ...
    # constructors and qualifier siblings are looked up across the language's
    # base surface too (Go: the stdlib, for framework maps)
    base = (load_surface(lg.BASE_SURFACE)
            if lg.BASE_SURFACE and doc["surface"] != lg.BASE_SURFACE else {})
    idx = lg.Index({**base, **surface})
    bind = getattr(idx, "bind_entries", None)  # Java: receivers skip mapped overrides (C27(3))
    if bind:
        bind(doc["entries"])
    rel_map = str(map_path.relative_to(ROOT))
    # C45: a JavaScript map over its own surface (the Express map) puts its stem
    # in every rule id; the Node map, Go's framework maps and the rest keep the language
    id_stem = stem if lang == "javascript" and base else None

    groups = name_groups(doc, surface)       # one name shape per group (common.py)

    rules, work = {}, {}          # role -> [rule]; role -> [(rid, sym, lab)]
    for ent in doc["entries"]:
        sym = surface[ent["api"]]
        for lab in labels_of(ent):
            rid = rule_id(lang, lab, sym.id, stem=id_stem)
            via = tuple(ent.get("via", lg.VIA))
            peers = groups.get((sym.pkg, sym.member, lab["role"], lab["facet"]), [sym.id])
            if "import" in via and sym.id != peers[0]:
                via = tuple(v for v in via if v != "import")
            body = ent["match"] if "match" in ent else lg.matching(sym, lab, idx, via)
            meta = {"category": "security", "subcategory": ["audit"],
                    "role": lab["role"], "facet": lab["facet"], "api": sym.id,
                    "pkg": sym.pkg, "symbol_kind": sym.kind, "since": sym.since}
            for k in ("args", "returns"):
                if k in lab:
                    meta[k] = lab[k]
            if sym.deprecated:
                meta["deprecated"] = sym.deprecated
            if lab.get("note") or ent.get("note"):
                meta["note"] = lab.get("note") or ent.get("note")
            meta["map"] = rel_map
            rule = {"id": rid,
                    "message": f"{lab['role']}/{lab['facet']}: {sym.id}",
                    "languages": list(getattr(lg, "LANGUAGES", [lang])), "severity": "INFO", "metadata": meta}
            rule.update(body)
            rules.setdefault(lab["role"], []).append(rule)
            if not ent.get("tricky"):
                work.setdefault(lab["role"], []).append((rid, sym, lab, via))

    out_dir = out_root / "rules" / stem
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    rule_lines = {}
    for role, rs in sorted(rules.items()):
        text = HEADER.format(map=rel_map) + dump_rules(rs)
        (out_dir / f"poi-{role}.yaml").write_text(text)
        rule_lines[role] = text.count("\n")
    # Java: a role's fixtures split into files of at most this many entries,
    # so each rule test stays bounded (C78); Go and Python define no hook
    split = getattr(lg, "fixture_items", None)

    fx_root = out_root / "tests" / stem / "generated"
    if fx_root.exists():
        shutil.rmtree(fx_root)
    n_files = 0
    for role, items in sorted(work.items()):
        role_apis = {sym.id: via for _, sym, _, via in items}
        by = lg.by_name(items)
        rid_by_api = {}
        for rid, sym, _, _ in items:
            rid_by_api.setdefault(sym.id, []).append(rid)
        # Pass 1, pack: entries into files so no two packages sharing a qualifier
        # meet in one file (the sibling-import guard would suppress the positive).
        files = []                # [{"quals": {q: pkg}, "imports": set, "items": [], "n": int}]
        placed = []               # [(file, need)] per item
        cap = split(rule_lines[role]) if split else None
        for rid, sym, lab, via in items:
            need = lg.imports_for(sym, idx)
            quals = {lg.qualifier(p): p for p in need}
            for f in files:
                if (cap is None or f["n"] < cap) and all(f["quals"].get(q, p) == p for q, p in quals.items()):
                    break
            else:
                f = {"quals": {}, "imports": set(), "items": [], "n": 0}
                files.append(f)
            f["quals"].update(quals)
            f["imports"] |= need
            f["n"] += 1
            placed.append((f, need))
        # Pass 2, synthesize and annotate against each file's final imports.
        for n, ((rid, sym, lab, via), (f, need)) in enumerate(zip(items, placed), 1):
            bodies, decls = lg.synth(sym, lab, idx, role_apis, n, via, f["imports"])
            for body in bodies:
                for i, (line, hits, dec) in enumerate(body):
                    if hits is None and not dec:
                        continue
                    extra = lg.name_hits(by, need, f["imports"], body, line, idx,
                                         lab["role"] in lg.WRITE_ROLES)
                    if dec and extra:
                        # a look-alike decoy IS matched by a name-scoped entry in an
                        # importing file — it becomes that entry's positive
                        body[i] = (line, extra, False)
                    elif not dec:
                        body[i] = (line, hits | extra, dec)
            f["items"].append((rid, bodies, decls))
        d = fx_root / f"poi-{role}"
        d.mkdir(parents=True)
        # JS/TS: each fixture once per extension, rendered for it (js-map C41)
        exts = getattr(lg, "EXTS", None)
        for i, f in enumerate(files, 1):
            for ext in exts or (lg.EXT,):
                text = (lg.render(f["imports"], f["items"], rid_by_api, ext) if exts
                        else lg.render(f["imports"], f["items"], rid_by_api))
                (d / f"{i:02d}.{ext}").write_text(text + "\n")
                n_files += 1
    # A tricky entry has no synthesized fixture, so its hand-written one must exist.
    missing = []
    for role, rs in rules.items():
        hands = [ROOT / "tests" / stem / f"poi-{role}.{e}" for e in getattr(lg, "EXTS", (lg.EXT,))]
        text = "".join(h.read_text() for h in hands if h.exists())
        missing += [r["id"] for r in rs if r["id"] not in text
                    and not any(r["id"] == w[0] for w in work.get(role, []))]
    if missing:
        sys.exit("error: tricky entries without a hand-written fixture:\n  " + "\n  ".join(missing))
    total = sum(len(r) for r in rules.values())
    print(f"{rel_map}: {total} rules in {len(rules)} role files; {n_files} fixture files")
    return stem


def check(maps):
    """Regenerate into a temp tree and compare with rules/ and tests/*/generated.
    Any difference means someone hand-edited output or forgot to regenerate."""
    import filecmp, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        bad = []
        for m in maps:
            stem = build(m.resolve(), tmp)
            for sub in (f"rules/{stem}", f"tests/{stem}/generated"):
                a, b = ROOT / sub, tmp / sub
                if not a.exists():
                    bad.append(f"{sub}: missing — run make generate"); continue
                stack = [filecmp.dircmp(a, b)]
                while stack:
                    c = stack.pop()
                    for f in c.left_only + c.right_only + c.diff_files + c.funny_files:
                        bad.append(f"{pathlib.Path(c.left).relative_to(ROOT) / f}")
                    stack += c.subdirs.values()
        if bad:
            sys.exit("error: generated output is stale or hand-edited:\n  " + "\n  ".join(bad)
                     + "\nrun `make generate` and commit the result")
        print("generated output matches maps/")


def main():
    sys.path.insert(0, str(ROOT / "build"))
    args = [a for a in sys.argv[1:] if a != "--check"]
    maps = [ROOT / p for p in args] or sorted((ROOT / "maps").glob("*.yaml"))
    if not maps:
        sys.exit("error: no maps — nothing generated")
    if "--check" in sys.argv:
        return check(maps)
    for m in maps:
        build(m.resolve())


if __name__ == "__main__":
    main()
