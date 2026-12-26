#!/usr/bin/env python3
"""
The superset check (03-program-design.md "rule-superset.py"; 02-architecture.md
C10, C11; C19): existing rules lose no receiver, constructor, typed holder or
fixture line between two surfaces, except C11's allowances.

    rule-superset.py --map maps/python.yaml --old-surface <file> --new-surface <file> \
        --old-fixtures <dir holding generated/ and the hand fixtures> --rules rules/python
    rule-superset.py --self-test        # T52a: synthetic inputs, no engine

Exit 0 on pass; 1 on a non-empty formula_check (checked first), any loss, or no
work done; 2 on bad arguments, unreadable inputs or an engine failure.
"""
import argparse, json, pathlib, re, subprocess, sys, tempfile
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "build"))

from common import Sym, labels_of, load_map, load_surface  # noqa: E402
from generate import rule_id  # noqa: E402
from lang.python import MEMBER_KINDS, Index, _public, _short, owner_id  # noqa: E402

CTOR_KINDS = ("function", "class", "method")
HOLDER_KINDS = ("variable", "attribute", "property")


def _member(idx, api):
    """(t, m) for a member entry present in idx's surface, else None"""
    sym = idx.surface.get(api)
    if sym is None or sym.kind not in MEMBER_KINDS:
        return None
    return owner_id(sym), sym.member


def _ctors_of(idx, recv):
    """Index.ctors's formula (build/lang/python.py L185-192) over a given receiver set"""
    return sorted(c for c in set(recv) | {r for s in recv for r in idx.returners[s]}
                  if c in idx.surface and idx.surface[c].kind in CTOR_KINDS)


def _holders_of(idx, recv):
    """Index.typed_holders's formula (build/lang/python.py L195-201) over a given receiver set"""
    return sorted({h for s in recv for h in idx.holders[s]
                   if _public(h) and h in idx.surface and idx.surface[h].kind in HOLDER_KINDS})


def _reduced(old_idx, api, t, m, allow):
    """old receivers, constructors and typed holders of t.m after removing the
    entry's allowed classes (C19), recomputed with Index's formula"""
    drop = {s for a, s in allow if a == api}
    recv = [s for s in old_idx.receivers(t, m) if s not in drop]
    return {"receivers": recv, "ctors": _ctors_of(old_idx, recv), "typed_holders": _holders_of(old_idx, recv)}


def allowances(map_doc, old_idx, new_idx):
    """C19: (entry `t.m`, class `s`) for each s in old receivers(t, m) minus new
    receivers(t, m) whose new-surface MRO has, before t (s itself and private
    classes included), a class x with an id x.m the old surface lacks"""
    out = set()
    for ent in map_doc["entries"]:
        api = ent["api"]
        tm = _member(old_idx, api)
        if tm is None:
            continue
        t, m = tm
        for s in set(old_idx.receivers(t, m)) - set(new_idx.receivers(t, m)):
            mro = new_idx.mro(s)
            if t in mro and any(f"{x}.{m}" in new_idx.surface and f"{x}.{m}" not in old_idx.surface
                                for x in mro[:mro.index(t)]):
                out.add((api, s))
    return out


def set_losses(map_doc, old_idx, new_idx, allow):
    """Part 1 losses as (entry, set name, element). Entries absent from the old
    surface are not committed ids and are skipped; an entry absent from the new
    surface is a loss of its id."""
    out = []
    for ent in map_doc["entries"]:
        api = ent["api"]
        if api not in old_idx.surface:
            continue
        if api not in new_idx.surface:
            out.append((api, "id", api))
            continue
        tm = _member(old_idx, api)
        if tm is None:
            new_sp = {sp for sp, _ in new_idx.spelled(api)}
            out += [(api, "spelled", sp) for sp, _ in old_idx.spelled(api) if sp not in new_sp]
            continue
        t, m = tm
        old = _reduced(old_idx, api, t, m, allow)
        new = {"receivers": new_idx.receivers(t, m), "ctors": new_idx.ctors(t, m),
               "typed_holders": new_idx.typed_holders(t, m)}
        for name in ("receivers", "ctors", "typed_holders"):
            out += [(api, name, x) for x in sorted(set(old[name]) - set(new[name]))]
    return out


def formula_check(map_doc, idx):
    """(entry, set name) where the recomputation with nothing removed differs from
    Index.ctors/typed_holders; empty means the formula is sound"""
    out = []
    for ent in map_doc["entries"]:
        tm = _member(idx, ent["api"])
        if tm is None:
            continue
        recv = idx.receivers(*tm)
        if _ctors_of(idx, recv) != idx.ctors(*tm):
            out.append((ent["api"], "ctors"))
        if _holders_of(idx, recv) != idx.typed_holders(*tm):
            out.append((ent["api"], "typed_holders"))
    return out


class ScanError(Exception):
    """the engine failed or its output is not the shape scan reads"""


def _pairs(rules_dir, fixtures_dir):
    """[(rule file, [fixture paths])] paired as tools/test-rules.sh pairs them:
    <fixtures>/<base>.* minus *.fixed.*, then <fixtures>/generated/<base>/*"""
    out = []
    for rule in sorted(pathlib.Path(rules_dir).glob("*.yaml")):
        base = rule.stem
        hand = [f for f in pathlib.Path(fixtures_dir).glob(f"{base}.*") if ".fixed." not in f.name]
        gen = [f for f in (pathlib.Path(fixtures_dir) / "generated" / base).glob("*") if f.is_file()]
        out.append((rule, sorted(hand + gen)))
    return out


def _orphans(rule_stems, hand_names, generated_dirs):
    """old fixtures with no rule file to pair with: each hand fixture name
    (`<base>.*`, `*.fixed.*` ignored) and each `generated/<base>/` directory
    whose <base> is not a rule stem, sorted"""
    hand = [n for n in hand_names if ".fixed." not in n and n.split(".")[0] not in rule_stems]
    gen = [f"generated/{d}/" for d in generated_dirs if d not in rule_stems]
    return sorted(hand + gen)


def _engine():
    """the engine binary, resolved by tools/_common.sh's resolve_engine
    ($OPENGREP_BIN, else engine.yaml's bin, else PATH)"""
    r = subprocess.run(["bash", "-c", '. tools/_common.sh && resolve_engine'], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        raise ScanError(f"resolve_engine: {r.stderr.strip()}")
    return r.stdout.strip()


# The engine's annotation syntax (../opengrep src/osemgrep/cli_test/Test_annotation.ml
# L55, L121-127, L294-300): a comment opener, blanks, a keyword and ':'; ids split
# on commas; the expected line is the annotation's line + 1.
_ANNOT = re.compile(r"#[ \t]*(ruleid|ok|todoruleid|todook):(.*)")
_DEEP = ("deepok:", "prook:", "deepruleid:", "proruleid:")
_MISMATCH = "Failing due to rule id mismatch"


def _expected_lines(text):
    """rule id -> expected lines of one fixture, read as the engine reads `ruleid:`"""
    out = {}
    for n, line in enumerate(text.splitlines(), 1):
        m = _ANNOT.search(line)
        if not m or m.group(1) != "ruleid":
            continue
        ids = m.group(2).strip()
        for p in _DEEP:
            if ids.startswith(p):
                ids = ids[len(p):].strip()
        for rid in filter(None, (x.strip() for x in ids.split(","))):
            out.setdefault(rid, set()).add(n + 1)
    return out


def _neutral(text):
    """the fixture with every annotation keyword's ':' turned into '=', same lines"""
    return _ANNOT.sub(lambda m: m.group(0).replace(m.group(1) + ":", m.group(1) + "=", 1), text)


def _test_json(og, rule, target, cwd):
    """one `scan --test --json` run: (JSON, None), or (None, stderr) on the
    engine's rule-id-mismatch exit; any other failure raises ScanError"""
    r = subprocess.run([og, "scan", "--test", "--json", "--config", str(rule), str(target)],
                       cwd=cwd, capture_output=True, text=True)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        if r.returncode == 2 and _MISMATCH in r.stderr:
            return None, r.stderr
        raise ScanError(f"{rule.name} on {target}: exit {r.returncode}, no JSON: {r.stderr.strip()[-2000:]}") from None
    if out.get("config_with_errors") or r.returncode not in (0, 1):
        raise ScanError(f"{rule.name} on {target}: exit {r.returncode}, "
                        f"config_with_errors={out.get('config_with_errors')}")
    for res in out["results"].values():
        for rid, check in res["checks"].items():
            if check.get("errors"):
                raise ScanError(f"{rid} on {target}: {check['errors']}")
    return out, None


def _lines(out, key):
    """rule id -> {line} of one fixture from the engine's JSON (one target per run)"""
    return {rid: set(n for m in check["matches"].values() for n in m[key])
            for res in out["results"].values() for rid, check in res["checks"].items()}


def scan(rules_dir, fixtures_dir):
    """Run `scan --test --json --config <rule> <fixture>` once per paired fixture
    (one engine run each, as tools/test-rules.sh does), in a temp directory.
    Returns (expected, reported): rule id -> {(fixture path relative to
    fixtures_dir, line)}. The engine's JSON: results[<config>].checks[<rule id>]
    .matches[<real path>] = {expected_lines, reported_lines}.

    Expected lines are read from the `ruleid:` annotations, and must equal the
    engine's expected_lines whenever it reports them. When a file has any match,
    the engine requires the rule ids annotated in it to equal the ids reported
    in it, else exits 2 with no JSON (Test_subcommand.ml L853-895): a rule that
    lost every line there, or one that newly matches where it has no annotation.
    Then the run is repeated on a copy with the annotations neutralised (the
    engine skips the check for a file without any), for the reported lines."""
    og, root = _engine(), pathlib.Path(fixtures_dir).resolve()
    expected, reported = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for rule, fixtures in _pairs(rules_dir, fixtures_dir):
            rule = rule.resolve()
            for fx in fixtures:
                rel, text = fx.resolve().relative_to(root).as_posix(), fx.read_text()
                exp = _expected_lines(text)
                out, err = _test_json(og, rule, fx.resolve(), tmp)
                if out is None:
                    copy = pathlib.Path(tmp) / "neutral" / rel
                    copy.parent.mkdir(parents=True, exist_ok=True)
                    copy.write_text(_neutral(text))
                    out, err2 = _test_json(og, rule, copy.resolve(), tmp)
                    if out is None:
                        raise ScanError(f"{rule.name} on neutralised {rel}: {err2.strip()[-2000:]}")
                    first = next((x for x in err.splitlines() if "mismatch - " in x), err.strip())
                    print(f"scan: {rule.name} on {rel}: engine refused ({first.strip()}); "
                          f"reported lines from a neutralised copy")
                else:
                    eng = _lines(out, "expected_lines")
                    bad = sorted(r for r in eng if eng[r] != exp.get(r, set()))
                    if bad:
                        raise ScanError(f"{rule.name} on {rel}: annotation reading differs from the "
                                        f"engine's expected_lines for {bad[:5]}")
                for rid, lines in exp.items():
                    expected.setdefault(rid, set()).update((rel, n) for n in lines)
                for rid, lines in _lines(out, "reported_lines").items():
                    reported.setdefault(rid, set()).update((rel, n) for n in lines)
    return expected, reported


def _fixture_names(idx, iid):
    """how a generated fixture can name item iid (build/lang/python.py synth):
    each spelling, a builtin's short name, and `.member` for a method
    constructor (synth writes it `y = r.member()`, python.py L514)"""
    sym = idx.surface.get(iid)
    names = set(idx.spellings(iid)) if sym else {iid}
    names.add(_short(iid))
    if sym and sym.kind == "method":
        names.add(f".{sym.member}")
    return names


_FN = re.compile(r"def _f\d+\(")


def _block(text, line):
    """the code lines (comments dropped) of the top-level `def _fN` block
    enclosing 1-based `line`, or [] when the line is in no such block"""
    lines = text.splitlines()
    start = next((i for i in range(min(line, len(lines)) - 1, -1, -1)
                  if lines[i] and not lines[i][0].isspace()), None)
    if start is None or not _FN.match(lines[start]):
        return []
    end = next((i for i in range(start + 1, len(lines)) if lines[i] and not lines[i][0].isspace()),
               len(lines))
    return [x for x in lines[start:end] if not x.lstrip().startswith("#")]


def _names(block, names):
    """does any code line of the block name one of `names`? A dotted name is
    matched whole (`mod.S` is not `mod.SS` nor `x.mod.S`); a name `.member`
    stands for a method constructor and matches only synth's whole line
    `<v> = <r>.member()` (python.py L514), not any use of the attribute"""
    for n in names:
        if n.startswith("."):
            rx = rf"^\s*\w+ = \w+{re.escape(n)}\(\)\s*$"
        else:
            rx = rf"(?<![\w.]){re.escape(n)}(?!\w)"
        if any(re.search(rx, x) for x in block):
            return True
    return False


def line_losses(expected, reported, fixtures, generated, excuse):
    """Part 2, pure: every expected (fixture, line) of a rule id that the new rule
    does not report is a loss, unless the fixture is generated and the enclosing
    `def _fN` block names one of excuse[rule id] (C19)"""
    out = []
    for rid, lines in expected.items():
        for fx, ln in sorted(lines - reported.get(rid, set())):
            if fx in generated and excuse.get(rid) and _names(_block(fixtures[fx], ln), excuse[rid]):
                continue
            out.append((rid, fx, ln))
    return sorted(out)


# ── self-test (T52a) ─────────────────────────────────────────────────────────

def _surface(rows):
    """{id: Sym} from (id, kind, detail) rows, split against the module `mod`"""
    return {sid: Sym(sid, kind, "mypy2.3.1", "-", detail, {"mod"}) for sid, kind, detail in rows}


def self_test():
    """T52a. The synthetic class `s` (mod.S) has no subclasses, returners or typed
    holders (Gate 4 C26 N6), so its only constructor is itself."""
    print("self-test: synthetic mod.S has no subclasses, returners or typed holders (C26 N6)")
    T, TM, S = "mod.T", "mod.T.m", "mod.S"
    doc = {"lang": "python", "entries": [{"api": TM, "role": "propagator", "facet": "concat"}]}
    base = [(T, "class", ""), (TM, "method", "")]
    results = []

    def case(name, got, want):
        ok = got == want
        results.append(ok)
        print(f"  {'PASS' if ok else 'FAIL'} {name}" + ("" if ok else f": got {got!r}, want {want!r}"))

    # (a) the new surface drops S from receivers(T, m) with no new override
    old = Index(_surface(base + [(S, "class", f"bases={T}")]))
    new = Index(_surface(base + [(S, "class", "")]))
    allow = allowances(doc, old, new)
    case("drop, no override: allowances == set()", allow, set())
    case("drop, no override: set_losses == {receivers S, ctors S}",
         set(set_losses(doc, old, new, allow)), {(TM, "receivers", S), (TM, "ctors", S)})

    # (b)-(d) the new surface adds an override between S and T (C19)
    X, PX = "mod.X", "mod._X"
    overrides = [
        ("adds s.m", [(S, "class", f"bases={T}")], [(f"{S}.m", "method", "")], {(TM, S)}),
        ("adds private intermediate _x.m", [(PX, "class", f"bases={T}"), (S, "class", f"bases={PX}")],
         [(f"{PX}.m", "method", "")], {(TM, S)}),
        ("adds public intermediate x.m", [(X, "class", f"bases={T}"), (S, "class", f"bases={X}")],
         [(f"{X}.m", "method", "")], {(TM, S), (TM, X)}),
    ]
    for name, classes, added, want in overrides:
        old = Index(_surface(base + classes))
        new = Index(_surface(base + classes + added))
        allow = allowances(doc, old, new)
        case(f"{name}: allowances == {sorted(want)}", allow, want)
        case(f"{name}: set_losses(..., allow) == []", set_losses(doc, old, new, allow), [])

    # Part 1's other loss kinds, on classes other than S (N6 constrains only S)
    T2, T2M, V, T3, T3M, G = "mod.T2", "mod.T2.m", "mod.v", "mod.T3", "mod.T3.m", "mod.g"
    doc2 = {"lang": "python", "entries": [{"api": a, "role": "propagator", "facet": "concat"}
                                          for a in (T2M, T3M, G)]}
    common = [(T2, "class", ""), (T2M, "method", ""), (T3, "class", "")]
    old = Index(_surface(common + [(V, "variable", f"type={T2}"), (T3M, "method", ""),
                                   (G, "function", "aliases=mod.h")]))
    new = Index(_surface(common + [(G, "function", "")]))
    got = set_losses(doc2, old, new, allowances(doc2, old, new))
    case("set_losses reports a dropped typed holder", (T2M, "typed_holders", V) in got, True)
    case("set_losses reports an entry id missing from the new surface", (T3M, "id", T3M) in got, True)
    case("set_losses reports a module-level spelling that disappears", (G, "spelled", "mod.h") in got, True)
    case("set_losses == exactly those three", sorted(got),
         sorted([(T2M, "typed_holders", V), (T3M, "id", T3M), (G, "spelled", "mod.h")]))

    # formula_check: the recomputation formula against Index.ctors/typed_holders
    plain = _surface(base + [(S, "class", f"bases={T}")])
    case("formula_check on an unchanged Index == []", formula_check(doc, Index(plain)), [])

    class Skewed(Index):                     # ctors(T, m) disagrees with the formula
        def ctors(self, t, m):
            return [c for c in super().ctors(t, m) if c != S]
    case("formula_check on a disagreeing ctors == [(t.m, 'ctors')]",
         formula_check(doc, Skewed(plain)), [(TM, "ctors")])

    # line_losses: every expected line is missed; only a generated block naming
    # an excused name is excused
    gen, hand, rid = "generated/poi-propagator/01.py", "poi-propagator.py", "poi-r"
    gen_text = ("import mod\n\n\ndef _f1():\n    y = mod.S()\n    # ruleid: poi-r\n    y.m()\n"
                "\n\ndef _f2():\n    y = mod.T()\n    # ruleid: poi-r\n    y.m()\n")
    hand_text = gen_text                     # the same _fN block: only `generated` separates them
    losses = line_losses({rid: {(gen, 7), (gen, 13), (hand, 7)}}, {rid: set()},
                         {gen: gen_text, hand: hand_text}, {gen}, {rid: {S}})
    case("line_losses excuses a generated def _fN block naming an excused name",
         (rid, gen, 7) in losses, False)
    case("line_losses reports a generated block naming none", (rid, gen, 13) in losses, True)
    case("line_losses reports a hand-fixture line even when it names one", (rid, hand, 7) in losses, True)
    case("line_losses == exactly those two", sorted(losses), [(rid, gen, 13), (rid, hand, 7)])

    # a method constructor `.files` is named only in synth's shape `y = r.files()`
    q = "poi-q"
    mc_text = ("import importlib.resources\n\n\ndef _f1():\n    r = None\n    y = r.files()\n    # ruleid: poi-q\n"
               "    y.m()\n\n\ndef _f2():\n    y = importlib.resources.files()\n    # ruleid: poi-q\n    y.m()\n"
               "\n\ndef _f3():\n    x = None\n    x.files()\n    # ruleid: poi-q\n    x.m()\n")
    f1, f2, f3 = sorted(_expected_lines(mc_text)[q])
    mc = line_losses({q: {(gen, f1), (gen, f2), (gen, f3)}}, {q: set()}, {gen: mc_text}, {gen}, {q: {".files"}})
    case("line_losses excuses a method constructor only in the shape `y = r.files()`",
         mc, [(q, gen, f2), (q, gen, f3)])

    # an old fixture whose rule file is missing from --rules is reported, not dropped
    case("_orphans names hand fixtures and generated dirs with no rule file",
         _orphans({"poi-sink"}, ["poi-sink.py", "poi-sink.prefix.py", "poi-source.py", "poi-source.fixed.py"],
                  ["poi-sink", "poi-config"]),
         ["generated/poi-config/", "poi-source.py"])

    print(f"self-test: {sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--self-test", action="store_true")
    for flag in ("--map", "--old-surface", "--new-surface", "--old-fixtures", "--rules"):
        ap.add_argument(flag, type=pathlib.Path)
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    missing = [f"--{k.replace('_', '-')}" for k in ("map", "old_surface", "new_surface", "old_fixtures", "rules")
               if getattr(a, k) is None]
    if missing:
        ap.error(f"required without --self-test: {', '.join(missing)}")
    try:
        doc = load_map(a.map)
        old_idx = Index(load_surface(a.old_surface.resolve()))
        new_idx = Index(load_surface(a.new_surface.resolve()))
        if not a.old_fixtures.is_dir() or not a.rules.is_dir():
            raise OSError(f"not a directory: {a.old_fixtures if not a.old_fixtures.is_dir() else a.rules}")
    except (OSError, ValueError, KeyError, yaml.YAMLError) as e:
        print(f"error: unreadable input: {e}", file=sys.stderr)
        return 2

    bad = formula_check(doc, old_idx)
    if bad:
        print(f"formula_check: {len(bad)} (entry, set) pairs differ from Index:")
        for p in bad:
            print(f"  {p}")
        return 1

    allow = allowances(doc, old_idx, new_idx)
    print(f"allowances: {len(allow)}")
    for p in sorted(allow):
        print(f"  {p}")

    # Part 1
    compared = [e["api"] for e in doc["entries"] if e["api"] in old_idx.surface]
    members = sum(1 for api in compared if _member(old_idx, api))
    losses1 = set_losses(doc, old_idx, new_idx, allow)
    print(f"part 1: {len(compared)} entries compared ({members} member, {len(compared) - members} "
          f"module-level; {len(doc['entries']) - len(compared)} not in the old surface); {len(losses1)} losses")
    for p in losses1:
        print(f"  loss {p}")

    # Part 2
    excuse, by_api = {}, {e["api"]: e for e in doc["entries"]}
    for api in sorted({api for api, _ in allow}):
        t, m = _member(old_idx, api)
        full = {"ctors": old_idx.ctors(t, m), "typed_holders": old_idx.typed_holders(t, m)}
        red = _reduced(old_idx, api, t, m, allow)
        removed = {s for x, s in allow if x == api}
        for k in full:
            removed |= set(full[k]) - set(red[k])
        names = set().union(*(_fixture_names(old_idx, n) for n in removed))
        for lab in labels_of(by_api[api]):
            excuse[rule_id(doc["lang"], lab, api)] = names
    for rid, names in sorted(excuse.items()):
        print(f"  excuse {rid}: {', '.join(sorted(names))}")
    gen_dir = a.old_fixtures / "generated"
    orphans = _orphans({r.stem for r in a.rules.glob("*.yaml")},
                       [f.name for f in a.old_fixtures.iterdir() if f.is_file()],
                       [d.name for d in gen_dir.iterdir() if d.is_dir()] if gen_dir.is_dir() else [])
    if orphans:
        print(f"part 2: {len(orphans)} old fixtures have no rule file under {a.rules}:")
        for o in orphans:
            print(f"  orphan {o}")
        return 1
    pairs = _pairs(a.rules, a.old_fixtures)
    root = a.old_fixtures.resolve()
    fixtures = {f.resolve().relative_to(root).as_posix(): f.read_text() for _, fs in pairs for f in fs}
    generated = {p for p in fixtures if p.startswith("generated/")}
    try:
        expected, reported = scan(a.rules, a.old_fixtures)
    except ScanError as e:
        print(f"error: engine: {e}", file=sys.stderr)
        return 2
    losses2 = line_losses(expected, reported, fixtures, generated, excuse)
    n_exp = sum(len(v) for v in expected.values())
    print(f"part 2: {len(pairs)} rule files, {len(fixtures)} fixtures scanned ({len(generated)} generated, "
          f"{len(fixtures) - len(generated)} hand), {len(expected)} rule ids with {n_exp} expected lines; "
          f"{len(losses2)} losses")
    for p in losses2:
        print(f"  loss {p}")

    if not compared or not fixtures or not n_exp:
        print("error: no work done (Part 1 compared no entry, or Part 2 scanned no fixture "
              "or found no expected line)", file=sys.stderr)
        return 1
    return 1 if losses1 or losses2 else 0


if __name__ == "__main__":
    sys.exit(main())
