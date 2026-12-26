#!/usr/bin/env python3
"""
The bundled JavaScript and TypeScript rules' names against the JS map (js-map
C6 (4), C128 (6), T51; java-map's crosscheck-java.py is the model).

    .venv/bin/python docs/plans/js-map/evidence/crosscheck-javascript.py --map maps/javascript.yaml \\
        --surface coverage/javascript-api-surface.txt \\
        --rules ../opengrep/tests/semgrep-rules/javascript ../opengrep/tests/semgrep-rules/typescript

Reads the pattern text of every rule whose `languages` holds javascript,
typescript, js or ts (never its message, metadata, fix or regexes) and takes
from it, per rule:

  - module names: `require('m')`, `import … from 'm'`, `import 'm'` (`node:m`
    is m);
  - bindings: `$X = require('m')`, `import $X from 'm'`, `import * as $X from
    'm'`, an inline `require('m')`, and the named `import { a as $B } from 'm'`
    and `const { a: $B } = require('m')` (each named member is a name too);
  - names: every `root.member…` chain outside string literals (`$X. ... .m` is
    read as `$X.m`). A bound root is read in its module(s); a literal root
    under globalThis and, when it is a module's name, in that module, the
    reading that takes more of the chain winning (`process.env.X` is the alias
    process.env); a metavariable root bound to no module is read by its first
    member against every module's own members (never globalThis's).

A metavariable-regex that is a plain alternation (`^(exec|execSync)$`) gives
its metavariable those values, as a root, a member or a module string; a
member metavariable with no such values is open, and names every member one
level down (`zlib.*`). Spellings are the surface's own: an id's module and
name, each `aliases=` path, its `global=` name, and a member of an id with such
a spelling under that spelling (`buffer.Buffer.from`).

Classes (C128 (6)), one line each `<class>\\t<name>\\t<rule files>\\t<disposition>`:

  classified  a name that reaches surface ids: one line per id, with its map
              state; an open member's `<spelling>.*`, with its ids' states
  ambiguous   `$ANY.<member>`: a member of an unbound receiver that some
              module has; even one candidate is a guess, since the receiver
              is open; the candidates with their states
  absent      a module that is no surface module (`no surface module`), a
              member a surface module lacks (`surface module <m>`), or a
              member no spelling takes past a global root
              (`globalThis.localStorage.setItem`, `surface module globalThis`;
              the root itself stays classified)

A member of an unbound receiver that no module has is unread: counted, and
listed with --unread (three fields, so no per-name filter takes it). Two
readings are dropped and counted, once per written form, on their own lines:
an open member of an unbound receiver (`$REQ.$F`, nothing on either side to
read) and a member chain after a call's `)` (`new URL(u).searchParams.get`,
`p(...).then`), which starts from no name. The last line is `in-scope names
the map cannot classify: N`, N counting the classified names with an
unreviewed id and the ambiguous names with an unreviewed candidate (C149). An
absent name is no surface id, so no map entry can classify it: it is disposed
of by hand (crosscheck-names.md), and one that is a Node 22-26 API the surface
lacks is a surface gap, a routing update.

Exit 1 on a rules directory with no JavaScript or TypeScript rule, on rules
from which no name is read and nothing is counted, or on a map or surface that
does not load. Exit 2 on a rule nested too deep to read, on a YAML alias (the
walk would expand a shared node at each use), and on a chain whose
metavariable values multiply past MAX_READINGS (values are deduplicated
first). Rule files and rules that do not read, documents that hold no rules,
and symlinks or paths outside the rules root are skipped and counted on stderr.
"""
import argparse, collections, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "build"))
import yaml  # noqa: E402
from common import load_map, load_surface, surface_header  # noqa: E402
from coverage import dispositions  # noqa: E402
from lang.javascript import parse_detail  # noqa: E402

CLASSES = ("classified", "ambiguous", "absent")
JS_LANGS = {"javascript", "typescript", "js", "ts"}
# keys whose values are not pattern code
SKIP = {"id", "message", "metadata", "fix", "fix-regex", "paths", "languages", "severity", "options",
        "focus-metavariable", "metavariable-regex", "metavariable-comparison", "pattern-regex",
        "pattern-not-regex", "min-version", "max-version", "metavariable", "regex", "comparison",
        "mode", "language"}

QUOTED = r"""['"`]([^'"`\n]*)['"`]"""
MODULE = re.compile(r"(?:\brequire\s*\(\s*|\bfrom\s*|\bimport\s*)" + QUOTED)
REQUIRE = re.compile(r"\brequire\s*\(\s*" + QUOTED + r"\s*\)")
BIND_REQUIRE = re.compile(r"(?<![\w$.])(?:(?:const|let|var)\s+)?(\$?[A-Za-z_]\w*)\s*=\s*require\s*\(\s*" + QUOTED + r"\s*\)")
BIND_IMPORT = re.compile(r"\bimport\s+(?:\*\s+as\s+)?(\$?[A-Za-z_]\w*)\s*(?:,\s*\{[^}]*\}\s*)?from\s*" + QUOTED)
NAMED_IMPORT = re.compile(r"\bimport\s+(?:\$?[A-Za-z_]\w*\s*,\s*)?\{([^}]*)\}\s*from\s*" + QUOTED)
NAMED_REQUIRE = re.compile(r"\{([^}]*)\}\s*=\s*require\s*\(\s*" + QUOTED + r"\s*\)")
# a name and its members; `$X. ... .m` (a member at any depth) is read as `$X.m`
CHAIN = re.compile(r"(?<![\w$.])(\$?[A-Za-z_]\w*)((?:\s*\.\s*(?:\.\.\.\s*\.\s*)?[A-Za-z_$]\w*)*)")
# a member chain after a call's `)`: no name to read it from (counted, not read)
AFTER_CALL = re.compile(r"\)\s*((?:\.\s*(?:\.\.\.\s*\.\s*)?[A-Za-z_$]\w*\s*)+)")
GLOBAL = "globalThis"
WILD = "*"                             # an open member: every member one level down


def strings(x, code):
    """the pattern text of a rule, outside the keys in SKIP"""
    if isinstance(x, str):
        code.append(x)
    elif isinstance(x, list):
        for i in x:
            strings(i, code)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in SKIP:
                strings(v, code)


class TooDeep(Exception):
    pass


class AliasRefused(Exception):
    pass


class NoAliasLoader(yaml.SafeLoader):
    """safe_load, refusing any alias: the walk would expand a shared node at
    each use, so a few aliases grow exponentially"""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise AliasRefused(f"YAML alias at {self.peek_event().start_mark}")
        return super().compose_node(parent, index)


def js_rules(roots):
    """([(rule file shown as <rules dir name>/<path>, rule)], the count of rule
    files or rules skipped: a symlink or a path outside the rules root, a
    directory named *.yaml, a file
    that does not read as YAML, a document that is empty, no mapping or has no
    `rules` key, a `rules` that is no list, a rule with no languages list or
    name); TooDeep on nesting past the recursion limit"""
    out, skipped = [], 0
    for root in roots:
        root = pathlib.Path(root)
        top = root.resolve()
        for f in sorted(root.rglob("*.y*ml")):
            if f.is_symlink() or not f.resolve().is_relative_to(top):
                skipped += 1                       # a link, or a path that leaves the rules root
                continue
            try:
                doc = yaml.load(f.read_text(), Loader=NoAliasLoader)
            except RecursionError:
                raise TooDeep(str(f)) from None
            except AliasRefused as e:
                raise AliasRefused(f"{f}: {e}") from None
            except (OSError, yaml.YAMLError, UnicodeDecodeError):
                skipped += 1
                continue
            if not isinstance(doc, dict) or "rules" not in doc:
                skipped += 1                       # empty, not a mapping, or no `rules` key
                continue
            rules = doc["rules"]
            if not isinstance(rules, list):
                skipped += 1
                continue
            shown = f"{root.name}/{f.relative_to(root).as_posix()}"
            for r in rules or []:
                langs = r.get("languages") if isinstance(r, dict) else None
                langs = [langs] if isinstance(langs, str) else langs
                if not isinstance(langs, list):
                    skipped += 1
                    continue
                if JS_LANGS & {str(l).lower() for l in langs}:
                    out.append((shown, r))
    return out, skipped


def is_mv(x):
    """a metavariable: `$` and capitals (`$X`, `$VM_1`); `$location` is a
    JavaScript identifier"""
    return re.fullmatch(r"\$[A-Z_][A-Z0-9_]*", x) is not None


def module_name(m):
    return m[len("node:"):] if m.startswith("node:") else m


class Resolver:
    """the surface's spellings: (module, path) -> the ids it names. An id is
    spelled by its own module and name, by each `aliases=` path, by its
    `global=` name under globalThis, and a member of an id with such a
    spelling by that spelling with the member path appended
    (`buffer.Buffer.from` for globalThis.Buffer.from, aliases=buffer.Buffer)."""

    def __init__(self, surface, modules):
        self.surface = surface
        self.modules = set(modules)
        self.spell = collections.defaultdict(set)
        extra = {}
        for sid, s in surface.items():
            self.spell[(s.pkg, s.name)].add(sid)
            values, _ = parse_detail(s.detail)
            sp = [(GLOBAL, g) for g in values.get("global", ())]
            sp += [tuple(a.partition(".")[::2]) for a in values.get("aliases", ())]
            if sp:
                extra[sid] = sp
        for sid, s in surface.items():
            parts = s.name.split(".")
            for i in range(1, len(parts) + 1):
                rest = ".".join(parts[i:])
                for m, p in extra.get(f"{s.pkg}.{'.'.join(parts[:i])}", ()):
                    self.spell[(m, f"{p}.{rest}" if rest else p)].add(sid)
        self.members = collections.defaultdict(set)
        for (m, p), ids in self.spell.items():
            if m != GLOBAL and "." not in p:
                self.members[p] |= ids

    def unbound(self, member):
        """the reading of a member of a receiver bound to no module: every
        module's own member of that name (never globalThis's), as one ambiguous
        name, or unread when no module has one"""
        ids = self.members.get(member)
        return [("ambiguous", f"$ANY.{member}", frozenset(ids))] if ids else [("unread", member)]

    def longest(self, module, parts):
        """(how many of `parts` the longest spelling under `module` takes, its ids)"""
        for i in range(len(parts), 0, -1):
            ids = self.spell.get((module, ".".join(parts[:i])))
            if ids:
                return i, ids
        return 0, set()

    def written(self, root, members):
        """the readings of a literal name: the global one (`process.env` under
        globalThis) and, for a module's name with members, the module one; the
        reading that takes more of the written name wins. A module's name whose
        members no reading takes past the root is that module's absent member."""
        if members and members[-1] == WILD:
            if root in self.modules:
                return self.wild(root, members[:-1])
            return self.wild(GLOBAL, [root] + members[:-1])
        best, ids = 0, set()
        readings = [self.longest(GLOBAL, [root] + members)]
        if root in self.modules and members:
            n, got = self.longest(root, members)
            readings.append((n + 1 if n else 0, got))
        for n, got in readings:
            if n > best:
                best, ids = n, set(got)
            elif n == best and n:
                ids |= got
        if root in self.modules and members and best <= 1:
            return [("absent", f"{root}.{members[0]}", root)]
        out = [("ids", frozenset(ids))] if ids else []
        if best == 1 and members:
            # a global whose member no spelling takes (`localStorage.setItem`):
            # the root is named, and the member is absent under globalThis
            out.append(("absent", f"{GLOBAL}.{root}.{members[0]}", GLOBAL))
        return out

    def bound(self, module, members):
        """the reading of a member of a binding of `module`"""
        if module not in self.modules or not members:
            return []
        if members[-1] == WILD:
            return self.wild(module, members[:-1])
        n, ids = self.longest(module, members)
        return [("ids", frozenset(ids))] if n else [("absent", f"{module}.{members[0]}", module)]

    def wild(self, module, prefix):
        """an open member (a metavariable with no plain values) under a spelling:
        every id spelled one member below it, as one name `<spelling>.*`"""
        head = ".".join(prefix)
        ids = {i for (m, p), got in self.spell.items() if m == module
               and p.rpartition(".")[0] == head and "." not in p[len(head) + 1 if head else 0:]
               for i in got}
        return [("wild", ".".join([module] + list(prefix) + [WILD]), frozenset(ids))] if ids else []


def alternation(rx):
    """the values of a regex that is a plain alternation of names
    (`^(exec|execSync)$`, `(unescape|decodeURI)`), else None"""
    r = str(rx).strip()
    r = r[1:] if r.startswith("^") else r
    r = r[:-1] if r.endswith("$") else r
    if r.startswith("(") and r.endswith(")") and r.count("(") == 1:
        r = r[1:-1]
    items = [i.strip("^$") for i in r.split("|")]
    return items if all(re.fullmatch(r"[\w@./-]+", i) for i in items) else None


def regex_values(x, out):
    """{metavariable: [values]} from every metavariable-regex in a rule whose
    regex is a plain alternation"""
    if isinstance(x, list):
        for i in x:
            regex_values(i, out)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k == "metavariable-regex" and isinstance(v, dict):
                values = alternation(v.get("regex", ""))
                if values:
                    have = out.setdefault(str(v.get("metavariable")), [])
                    have.extend(x for x in dict.fromkeys(values) if x not in have)   # no duplicates
            else:
                regex_values(v, out)
    return out


MAX_READINGS = 1000                    # member lists one chain may expand to


class TooMany(Exception):
    pass


def expand(members, values, fan=1):
    """each member list a metavariable member's values give; an open
    metavariable member ends the list with WILD. TooMany when the values'
    product, times `fan` (the receiver's values or the modules its binding is
    over), is over MAX_READINGS."""
    n = fan
    for x in members:
        if is_mv(x) and x in values:
            n *= len(values[x])
        elif is_mv(x):
            break
    if n > MAX_READINGS:
        raise TooMany(f"{'.'.join(members)}: {n} readings, over {MAX_READINGS}")
    return _expand(members, values)


def _expand(members, values):
    for i, x in enumerate(members):
        if is_mv(x):
            if x not in values:
                return [members[:i] + [WILD]]
            return [y for v in values[x] for y in _expand(members[:i] + [v] + members[i + 1:], values)]
    return [members]


def rule_names(rule, res):
    """the readings of one rule's names: ("ids", ids), ("wild", name, ids),
    ("ambiguous", name, ids), ("absent", name, the surface module or None) or
    ("unread", member)"""
    code = []
    strings(rule, code)
    text = "\n".join(code)
    values = regex_values(rule, {})

    def modules(m):
        return [module_name(v) for v in values.get(m, ())] if is_mv(m) else [module_name(m)]
    binds = collections.defaultdict(set)          # a name -> {(module, member path)}
    for rx in (BIND_REQUIRE, BIND_IMPORT):
        for v, m in rx.findall(text):
            binds[v] |= {(x, ()) for x in modules(m)}
    named = []
    for rx, sep in ((NAMED_IMPORT, " as "), (NAMED_REQUIRE, ":")):
        for items, m in rx.findall(text):
            for item in filter(None, (i.strip() for i in items.split(","))):
                member, _, local = (x.strip() for x in item.partition(sep))
                if re.fullmatch(r"[A-Za-z_]\w*", member):
                    for x in modules(m):
                        binds[local or member].add((x, (member,)))
                        named.append((x, member))
    out = [("absent", m, None) for m in sorted({x for m in MODULE.findall(text) for x in modules(m)})
           if m not in res.modules]
    inline = []                       # `require('m')` -> a root bound to m

    def placeholder(mo):
        inline.append(mo.group(1))
        binds[f"__require{len(inline) - 1}__"] |= {(x, ()) for x in modules(inline[-1])}
        return f"__require{len(inline) - 1}__"
    plain = re.sub(QUOTED, '""', REQUIRE.sub(placeholder, text))
    for m, member in named:
        out += res.bound(m, [member])
    for chain in AFTER_CALL.findall(plain):
        out.append(("dropped-call", ".".join(x for x in re.sub(r"\s+", "", chain).split(".") if x)))
    for root, rest in CHAIN.findall(plain):
        raw = [x for x in re.sub(r"\s+", "", rest).split(".") if x]
        if is_mv(root) and root not in binds and root not in values and raw and is_mv(raw[0]) \
                and raw[0] not in values:
            out.append(("dropped-open", f"{root}.{raw[0]}"))      # nothing to read on either side
            continue
        fan = len(binds[root]) if root in binds else len(values[root]) if is_mv(root) and root in values else 1
        for members in expand(raw, values, fan):
            if root in binds:
                got = [x for m, head in sorted(binds[root]) for x in res.bound(m, list(head) + members)]
                # a binding over several modules names the member of each module
                # that has it; it is absent only when none has it
                out += [x for x in got if x[0] != "absent"] or got
            elif not is_mv(root):
                out += res.written(root, members)
            elif root in values:
                out += [x for v in values[root] for x in res.written(v, members)]
            elif members and members[0] != WILD:
                out += res.unbound(members[0])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--map", required=True)
    ap.add_argument("--surface", required=True)
    ap.add_argument("--rules", required=True, nargs="+")
    ap.add_argument("--unread", action="store_true",
                    help="list each unread member: `unread\\t<member> (<n> surface ids end in it)\\t<rule files>`")
    a = ap.parse_args(argv)
    try:
        doc = load_map(a.map)
        surface = load_surface(a.surface)
        disp = dispositions(doc, surface)
        res = Resolver(surface, surface_header(a.surface)[1])
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"error: the map or surface does not load: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    try:
        rules, skipped = js_rules(a.rules)
        readings = [(shown, rule_names(r, res)) for shown, r in rules]
    except (TooDeep, RecursionError) as e:
        print(f"error: {e}: nesting too deep to read", file=sys.stderr)
        return 2
    except TooMany as e:
        print(f"error: {e}: too many readings", file=sys.stderr)
        return 2
    except AliasRefused as e:
        print(f"error: {e}: a YAML alias is refused", file=sys.stderr)
        return 2
    if skipped:
        print(f"skipped {skipped} rule files or rules that do not read (not YAML, no rules, no languages list, "
              "or a link or path outside the rules root)",
              file=sys.stderr)
    if not rules:
        print(f"error: {' '.join(a.rules)}: no JavaScript or TypeScript rule — nothing to cross-check",
              file=sys.stderr)
        return 1
    found = collections.defaultdict(set)              # (class, name, disposition) -> rule files
    unread, open_ = collections.defaultdict(set), set()
    dropped_open, dropped_call = set(), set()
    for shown, got in readings:
        for reading in got:
            if reading[0] == "ids":
                for sid in reading[1]:
                    found[("classified", sid, disp[sid][0])].add(shown)
                    if disp[sid][0] == "unreviewed":
                        open_.add(("classified", sid))
            elif reading[0] == "wild":
                _, name, ids = reading
                states = collections.Counter(disp[i][0] for i in ids)
                found[("classified", name, f"{len(ids)} ids: mapped {states['mapped']}, "
                       f"excluded {states['excluded']}, unreviewed {states['unreviewed']}")].add(shown)
                if states["unreviewed"]:
                    open_.add(("classified", name))
            elif reading[0] == "ambiguous":
                _, name, ids = reading
                found[("ambiguous", name, ",".join(f"{i}={disp[i][0]}" for i in sorted(ids)))].add(shown)
                if any(disp[i][0] == "unreviewed" for i in ids):
                    open_.add(("ambiguous", name))
            elif reading[0] == "unread":
                unread[reading[1]].add(shown)
            elif reading[0] == "dropped-open":
                dropped_open.add(reading[1])
            elif reading[0] == "dropped-call":
                dropped_call.add(reading[1])
            else:
                _, name, module = reading
                found[("absent", name, f"surface module {module}" if module else "no surface module")].add(shown)
    if not (found or unread or dropped_open or dropped_call):
        print(f"error: {' '.join(a.rules)}: {len(rules)} rules, but no name read and none counted — "
              "nothing was cross-checked", file=sys.stderr)
        return 1
    for c in CLASSES:
        print(f"{c}\t{sum(1 for k in found if k[0] == c)}")
    print(f"absent of a surface module\t{sum(1 for k in found if k[0] == 'absent' and k[2] != 'no surface module')}")
    print(f"unread: members of an unbound receiver no module has\t{len(unread)}")
    print(f"dropped: open members of an unbound receiver\t{len(dropped_open)}")
    print(f"dropped: members after a call result\t{len(dropped_call)}")
    for c, name, state in sorted(found, key=lambda k: (CLASSES.index(k[0]), k[1])):
        print(f"{c}\t{name}\t{','.join(sorted(found[(c, name, state)]))}\t{state}")
    if a.unread:
        tails = collections.Counter(sid.rpartition(".")[2] for sid in surface)
        for member in sorted(unread):
            print(f"unread\t{member} ({tails[member]} surface ids end in it)\t{','.join(sorted(unread[member]))}")
    print(f"in-scope names the map cannot classify: {len(open_)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
