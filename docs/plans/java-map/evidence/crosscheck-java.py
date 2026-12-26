#!/usr/bin/env python3
"""
The bundled Java rules' names against the Java map (java-map C7 (4), C28).

    .venv/bin/python docs/plans/java-map/evidence/crosscheck-java.py --map maps/java.yaml \\
        --surface coverage/java-api-surface.txt --rules ../opengrep/tests/semgrep-rules/java

Reads the pattern text of every rule whose `languages` holds java (never its
message, metadata or fix) and takes from it:

  - qualified names (`java.lang.Runtime.getRuntime`), and the types of
    `metavariable-type`;
  - simple names used as a type: a typed metavariable `(X $V)`, `new X(`, and
    `X.m` (a static call or field);
  - member names called on an untyped metavariable (`$X.readObject(`).

Each is resolved against a simple-name index of the surface's types (the surface
is already the union of releases 8-27) into one bucket:

  unique-jdk   one surface id: a type, or `X.m` when X.m is an id
  ambiguous    a simple name of several JDK types (candidates listed)
  absent       no JDK type has the name, or a qualified name the surface lacks
  constant     `X.NAME` (upper case) on a JDK type whose NAME is no id: a C6
               constant, out of the surface by design
  member-only  a member name with no type: no id to classify

It prints each bucket's count, one line per name `<bucket>\\t<name>\\t<candidates
or ->\\t<map disposition>` (the disposition only for unique-jdk), and last `in-scope
names the map cannot classify: N`, N being the unique-jdk names whose id is
unreviewed. Ambiguous and absent names are disposed of by hand (crosscheck-names.md).
Exit 1 on a rules directory with no Java rule, or a map or surface that does not load;
exit 2 on a rule nested too deep to read. A rule file that does not read as YAML (a
directory or a broken link named *.yaml), a file whose `rules` is not a list, and a rule
whose `languages` is neither a list nor a name, are skipped and counted on stderr.
"""
import argparse, collections, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "build"))
import yaml  # noqa: E402
from common import load_map, load_surface  # noqa: E402
from coverage import dispositions  # noqa: E402
from lang.java import TYPE_KINDS  # noqa: E402

BUCKETS = ("unique-jdk", "ambiguous", "absent", "constant", "member-only")
# keys whose values are not pattern code
SKIP = {"id", "message", "metadata", "fix", "fix-regex", "paths", "languages", "severity", "options",
        "focus-metavariable", "metavariable-regex", "metavariable-comparison", "pattern-regex",
        "pattern-not-regex", "min-version", "max-version", "metavariable", "regex", "comparison"}

QUALIFIED = re.compile(r"(?<![\w.$])((?:[a-z][a-z0-9_]*\.)+[A-Z][\w$]*(?:\.[A-Za-z_][\w$]*)*)")
TYPED = re.compile(r"\(\s*([A-Z][\w$]*)\s*(?:<[^()]*?>)?\s*(?:\[\s*\]\s*)*\$\w+\s*\)")
NEW = re.compile(r"\bnew\s+([A-Z][\w$]*)")
STATIC = re.compile(r"(?<![\w.$])([A-Z][\w$]*)\.([A-Za-z_][\w$]*)")
MEMBER = re.compile(r"\$\w+\.([A-Za-z_][\w$]*)\s*\(")
UPPER = re.compile(r"[A-Z][A-Z0-9_]*")


def strings(x, code, types):
    """pattern text into `code`, metavariable-type types into `types`"""
    if isinstance(x, str):
        code.append(x)
    elif isinstance(x, list):
        for i in x:
            strings(i, code, types)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k == "metavariable-type":
                if not isinstance(v, dict):                # not the engine's shape: no type to read
                    continue
                for field in ("type", "types"):            # each a name or a list of names
                    names = v.get(field)
                    for t in names if isinstance(names, list) else [names] if names else []:
                        types.append(re.sub(r"<.*|\[\]", "", str(t)).strip())
            elif k not in SKIP:
                strings(v, code, types)


class TooDeep(Exception):
    pass


def java_rules(root):
    """(the Java rules, the count of rule files skipped: a directory or a broken
    link named *.yaml, unreadable or not YAML); TooDeep on nesting past the
    recursion limit"""
    out, skipped = [], 0
    for f in sorted(pathlib.Path(root).rglob("*.y*ml")):
        try:
            doc = yaml.safe_load(f.read_text())
        except RecursionError:
            raise TooDeep(str(f)) from None
        except (OSError, yaml.YAMLError, UnicodeDecodeError):
            skipped += 1
            continue
        rules = doc.get("rules") if isinstance(doc, dict) else None
        if rules is not None and not isinstance(rules, list):
            skipped += 1                           # `rules: 5`, `rules: {..}`: no rule list
            continue
        for r in rules or []:
            langs = r.get("languages") if isinstance(r, dict) else None
            langs = [langs] if isinstance(langs, str) else langs      # `languages: java` counts too
            if not isinstance(langs, list):
                skipped += 1                       # no rule, or `languages` neither a list nor a name
                continue
            if "java" in [str(l).lower() for l in langs]:
                out.append(r)
    return out, skipped


class Resolver:
    def __init__(self, surface):
        self.surface = surface
        self.simple = collections.defaultdict(set)
        for sid, s in surface.items():
            if s.kind in TYPE_KINDS:
                self.simple[sid.rsplit(".", 1)[-1]].add(sid)

    def qualified(self, name):
        """-> (bucket, shown name, candidates)"""
        if name in self.surface:
            return "unique-jdk", name, name
        owner, _, last = name.rpartition(".")
        if owner in self.surface and self.surface[owner].kind in TYPE_KINDS and UPPER.fullmatch(last):
            return "constant", name, owner
        return "absent", name, None

    def simple_name(self, x, member=None):
        cands = sorted(self.simple.get(x, ()))
        if not cands:
            return "absent", x, None
        if len(cands) > 1:
            return "ambiguous", x, ",".join(cands)
        t = cands[0]
        if member and f"{t}.{member}" in self.surface:
            return "unique-jdk", f"{x}.{member}", f"{t}.{member}"
        if member and UPPER.fullmatch(member):
            return "constant", f"{x}.{member}", t
        return "unique-jdk", x, t


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--map", required=True)
    ap.add_argument("--surface", required=True)
    ap.add_argument("--rules", required=True)
    a = ap.parse_args(argv)
    try:
        doc = load_map(a.map)
        surface = load_surface(a.surface)
        disp = dispositions(doc, surface)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"error: the map or surface does not load: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    try:
        rules, skipped = java_rules(a.rules)
    except TooDeep as e:
        print(f"error: {e}: nesting too deep to read", file=sys.stderr)
        return 2
    if skipped:
        print(f"skipped {skipped} rule files or rules that do not read (not YAML, or no languages list)",
              file=sys.stderr)
    if not rules:
        print(f"error: {a.rules}: no Java rule — nothing to cross-check", file=sys.stderr)
        return 1

    res = Resolver(surface)
    found = {}                                     # (bucket, name) -> candidates
    for r in rules:
        code, types = [], []
        try:
            strings(r, code, types)
        except RecursionError:
            print(f"error: rule {str(r.get('id'))[:80]!r}: nesting too deep to read", file=sys.stderr)
            return 2
        hits = [res.qualified(t) if "." in t else res.simple_name(t) for t in types if t]
        for text in code:
            hits += [res.qualified(m) for m in QUALIFIED.findall(text)]
            hits += [res.simple_name(m) for m in TYPED.findall(text) + NEW.findall(text)]
            hits += [res.simple_name(x, m) for x, m in STATIC.findall(text)]
            hits += [("member-only", m, None) for m in MEMBER.findall(text)]
        for bucket, name, cands in hits:
            found[(bucket, name)] = cands

    for b in BUCKETS:
        print(f"{b}\t{sum(1 for k in found if k[0] == b)}")
    unclassified = 0
    for b, name in sorted(found, key=lambda k: (BUCKETS.index(k[0]), k[1])):
        cands = found[(b, name)]
        state = disp[cands][0] if b == "unique-jdk" else "-"
        unclassified += state == "unreviewed"
        print(f"{b}\t{name}\t{cands or '-'}\t{state}")
    print(f"in-scope names the map cannot classify: {unclassified}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
